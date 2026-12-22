export const SESSION_RECORDER_HEADER = Object.freeze({
  WRITE_FRAME: 0,
  READ_FRAME: 1,
  STATE: 2,
  DROPPED_FRAMES: 3,
  CAPTURED_FRAMES: 4,
  MAX_FRAMES: 5,
  CAPACITY_FRAMES: 6,
  CHANNELS: 7,
  DRY_CHANNELS: 8,
  WORDS: 9,
});

export const SESSION_RECORDER_STATE = Object.freeze({
  IDLE: 0,
  RECORDING: 1,
  SEALED: 2,
});

const HEADER_BYTES = SESSION_RECORDER_HEADER.WORDS * Int32Array.BYTES_PER_ELEMENT;
const MAX_CAPACITY_FRAMES = 1 << 20;
const MAX_CAPTURE_FRAMES = 0x7fffffff;

function isPowerOfTwo(value) {
  return Number.isSafeInteger(value) && value >= 2 &&
    value <= MAX_CAPACITY_FRAMES && (value & (value - 1)) === 0;
}

function validateChannels(channels) {
  if (channels !== 1 && channels !== 2) {
    throw new RangeError("Session recording supports one or two channels.");
  }
}

/**
 * Allocate the bounded single-producer/single-consumer float ring shared by
 * the AudioWorklet and a non-realtime writer worker. Each frame stores dry
 * input channels followed by final processed-output channels as Float32.
 */
export function createSessionRecorderBuffer({
  channels,
  dryChannels = 0,
  capacityFrames = 65536,
  maxFrames,
}) {
  validateChannels(channels);
  if (dryChannels !== 0 && dryChannels !== 1 && dryChannels !== 2) {
    throw new RangeError("Session recording supports zero, one, or two dry channels.");
  }
  if (typeof SharedArrayBuffer === "undefined") {
    throw new Error("SharedArrayBuffer is required for callback-safe session recording.");
  }
  if (!isPowerOfTwo(capacityFrames)) {
    throw new RangeError("Session recorder capacity must be a power of two from 2 to 1,048,576 frames.");
  }
  if (!Number.isSafeInteger(maxFrames) || maxFrames < 1 || maxFrames > MAX_CAPTURE_FRAMES) {
    throw new RangeError("Session recorder maxFrames must be an integer from 1 to 2,147,483,647.");
  }
  const totalChannels = dryChannels + channels;
  const sampleCount = capacityFrames * totalChannels;
  const dataBytes = sampleCount * Float32Array.BYTES_PER_ELEMENT;
  const byteLength = HEADER_BYTES + dataBytes;
  if (!Number.isSafeInteger(byteLength)) {
    throw new RangeError("Session recorder ring size exceeds safe allocation limits.");
  }
  const buffer = new SharedArrayBuffer(byteLength);
  const control = new Int32Array(buffer, 0, SESSION_RECORDER_HEADER.WORDS);
  const samples = new Float32Array(buffer, HEADER_BYTES, sampleCount);
  control[SESSION_RECORDER_HEADER.STATE] = SESSION_RECORDER_STATE.IDLE;
  control[SESSION_RECORDER_HEADER.MAX_FRAMES] = maxFrames;
  control[SESSION_RECORDER_HEADER.CAPACITY_FRAMES] = capacityFrames;
  control[SESSION_RECORDER_HEADER.CHANNELS] = channels;
  control[SESSION_RECORDER_HEADER.DRY_CHANNELS] = dryChannels;
  return {
    buffer,
    control,
    samples,
    channels,
    dryChannels,
    totalChannels,
    capacityFrames,
    maxFrames,
    bytes: byteLength,
  };
}

/**
 * Copy the input and final-output blocks into one aligned SPSC ring without
 * allocation. The ring stores dry channels first and processed channels
 * second. The caller owns start/stop notifications; this function seals the
 * ring once maxFrames have been captured. It writes only the space currently available
 * and accounts for any remainder in DROPPED_FRAMES rather than blocking audio.
 * Any overflow seals the capture at the first missing frame so the worker
 * cannot append later samples and silently compress the recorded timeline.
 *
 * @returns number of frames copied into the ring
 */
export function writeSessionRecorderBlock(
  control, samples, outputChannels, frames, inputChannels = null,
) {
  if (!(control instanceof Int32Array) || !(samples instanceof Float32Array) ||
      !Array.isArray(outputChannels) || !Number.isInteger(frames) || frames <= 0 ||
      control.length < SESSION_RECORDER_HEADER.WORDS) {
    return 0;
  }

  const h = SESSION_RECORDER_HEADER;
  if (Atomics.load(control, h.STATE) !== SESSION_RECORDER_STATE.RECORDING) return 0;

  const channels = Atomics.load(control, h.CHANNELS);
  const dryChannels = Atomics.load(control, h.DRY_CHANNELS);
  const capacityFrames = Atomics.load(control, h.CAPACITY_FRAMES);
  const maxFrames = Atomics.load(control, h.MAX_FRAMES);
  const totalChannels = channels + dryChannels;
  if ((channels !== 1 && channels !== 2) || !isPowerOfTwo(capacityFrames) ||
      (dryChannels !== 0 && dryChannels !== 1 && dryChannels !== 2) ||
      samples.length < capacityFrames * totalChannels || outputChannels.length === 0 ||
      (inputChannels !== null && !Array.isArray(inputChannels))) {
    return 0;
  }

  const writeFrame = Atomics.load(control, h.WRITE_FRAME);
  const readFrame = Atomics.load(control, h.READ_FRAME);
  const capturedFrames = Atomics.load(control, h.CAPTURED_FRAMES);
  const usedFrames = writeFrame - readFrame;
  const remainingFrames = maxFrames - capturedFrames;
  if (usedFrames < 0 || usedFrames > capacityFrames || remainingFrames <= 0) {
    Atomics.store(control, h.STATE, SESSION_RECORDER_STATE.SEALED);
    return 0;
  }

  const wantedFrames = Math.min(frames, remainingFrames);
  const storedFrames = Math.min(wantedFrames, capacityFrames - usedFrames);
  const droppedFrames = wantedFrames - storedFrames;
  if (storedFrames > 0) {
    const mask = capacityFrames - 1;
    for (let frame = 0; frame < storedFrames; frame += 1) {
      const ringFrame = (writeFrame + frame) & mask;
      const ringOffset = ringFrame * totalChannels;
      for (let channel = 0; channel < dryChannels; channel += 1) {
        const source = inputChannels?.[channel] || inputChannels?.[0];
        samples[ringOffset + channel] = source ? source[frame] : 0;
      }
      for (let channel = 0; channel < channels; channel += 1) {
        const source = outputChannels[channel] || outputChannels[0];
        samples[ringOffset + dryChannels + channel] = source ? source[frame] : 0;
      }
    }
    Atomics.store(control, h.CAPTURED_FRAMES, capturedFrames + storedFrames);
    Atomics.store(control, h.WRITE_FRAME, writeFrame + storedFrames);
  }
  if (droppedFrames > 0) Atomics.add(control, h.DROPPED_FRAMES, droppedFrames);
  if (droppedFrames > 0 || capturedFrames + storedFrames >= maxFrames) {
    Atomics.store(control, h.STATE, SESSION_RECORDER_STATE.SEALED);
  }
  return storedFrames;
}

/** Reserve a paired block and copy dry input before the effect chain runs. */
export function reserveSessionRecorderBlock(
  control, samples, inputChannels, frames, pending,
) {
  if (!(control instanceof Int32Array) || !(samples instanceof Float32Array) ||
      !pending || typeof pending !== "object" ||
      (inputChannels !== null && !Array.isArray(inputChannels)) ||
      !Number.isInteger(frames) || frames <= 0 ||
      control.length < SESSION_RECORDER_HEADER.WORDS) return 0;

  pending.active = false;
  const h = SESSION_RECORDER_HEADER;
  if (Atomics.load(control, h.STATE) !== SESSION_RECORDER_STATE.RECORDING) return 0;

  const channels = Atomics.load(control, h.CHANNELS);
  const dryChannels = Atomics.load(control, h.DRY_CHANNELS);
  const capacityFrames = Atomics.load(control, h.CAPACITY_FRAMES);
  const maxFrames = Atomics.load(control, h.MAX_FRAMES);
  const totalChannels = channels + dryChannels;
  if ((channels !== 1 && channels !== 2) ||
      (dryChannels !== 0 && dryChannels !== 1 && dryChannels !== 2) ||
      !isPowerOfTwo(capacityFrames) || maxFrames <= 0 ||
      samples.length < capacityFrames * totalChannels) {
    Atomics.add(control, h.DROPPED_FRAMES, frames);
    Atomics.store(control, h.STATE, SESSION_RECORDER_STATE.SEALED);
    return 0;
  }

  const writeFrame = Atomics.load(control, h.WRITE_FRAME);
  const readFrame = Atomics.load(control, h.READ_FRAME);
  const capturedFrames = Atomics.load(control, h.CAPTURED_FRAMES);
  const usedFrames = writeFrame - readFrame;
  const remainingFrames = maxFrames - capturedFrames;
  if (usedFrames < 0 || usedFrames > capacityFrames || capturedFrames < 0 ||
      capturedFrames > maxFrames) {
    Atomics.add(control, h.DROPPED_FRAMES, frames);
    Atomics.store(control, h.STATE, SESSION_RECORDER_STATE.SEALED);
    return 0;
  }
  if (remainingFrames <= 0) {
    Atomics.store(control, h.STATE, SESSION_RECORDER_STATE.SEALED);
    return 0;
  }

  const wantedFrames = Math.min(frames, remainingFrames);
  const storedFrames = Math.min(wantedFrames, capacityFrames - usedFrames);
  pending.writeFrame = writeFrame;
  pending.capturedFrames = capturedFrames;
  pending.wantedFrames = wantedFrames;
  pending.storedFrames = storedFrames;
  pending.maxFrames = maxFrames;
  pending.channels = channels;
  pending.dryChannels = dryChannels;
  pending.capacityFrames = capacityFrames;
  pending.active = true;

  const mask = capacityFrames - 1;
  for (let frame = 0; frame < storedFrames; frame += 1) {
    const ringFrame = (writeFrame + frame) & mask;
    const ringOffset = ringFrame * totalChannels;
    for (let channel = 0; channel < dryChannels; channel += 1) {
      const source = inputChannels?.[channel] || inputChannels?.[0];
      samples[ringOffset + channel] = source ? source[frame] : 0;
    }
  }
  return storedFrames;
}

/** Write processed samples, then publish the complete aligned pair. */
export function completeSessionRecorderBlock(
  control, samples, outputChannels, pending,
) {
  if (!pending?.active) return 0;
  const h = SESSION_RECORDER_HEADER;
  const storedFrames = pending.storedFrames;
  const wantedFrames = pending.wantedFrames;
  const channels = pending.channels;
  const dryChannels = pending.dryChannels;
  const capacityFrames = pending.capacityFrames;
  const totalChannels = channels + dryChannels;
  const ringStillValid = control instanceof Int32Array &&
    samples instanceof Float32Array && Array.isArray(outputChannels) &&
    control.length >= h.WORDS && channels >= 1 && channels <= 2 &&
    dryChannels >= 0 && dryChannels <= 2 && isPowerOfTwo(capacityFrames) &&
    samples.length >= capacityFrames * totalChannels &&
    Atomics.load(control, h.STATE) === SESSION_RECORDER_STATE.RECORDING &&
    Atomics.load(control, h.WRITE_FRAME) === pending.writeFrame &&
    Atomics.load(control, h.CAPTURED_FRAMES) === pending.capturedFrames;
  if (!ringStillValid || outputChannels.length === 0) {
    abortSessionRecorderBlock(control, pending);
    return 0;
  }

  const mask = capacityFrames - 1;
  for (let frame = 0; frame < storedFrames; frame += 1) {
    const ringFrame = (pending.writeFrame + frame) & mask;
    const ringOffset = ringFrame * totalChannels + dryChannels;
    for (let channel = 0; channel < channels; channel += 1) {
      const source = outputChannels[channel] || outputChannels[0];
      samples[ringOffset + channel] = source ? source[frame] : 0;
    }
  }

  const droppedFrames = wantedFrames - storedFrames;
  const capturedFrames = pending.capturedFrames + storedFrames;
  Atomics.store(control, h.CAPTURED_FRAMES, capturedFrames);
  Atomics.store(control, h.WRITE_FRAME, pending.writeFrame + storedFrames);
  if (droppedFrames > 0) Atomics.add(control, h.DROPPED_FRAMES, droppedFrames);
  if (droppedFrames > 0 || capturedFrames >= pending.maxFrames) {
    Atomics.store(control, h.STATE, SESSION_RECORDER_STATE.SEALED);
  }
  pending.active = false;
  return storedFrames;
}

/** Abandon an unpublished reservation and count its frames as dropped. */
export function abortSessionRecorderBlock(control, pending) {
  if (!pending?.active) return 0;
  const droppedFrames = pending.wantedFrames;
  if (control instanceof Int32Array &&
      control.length >= SESSION_RECORDER_HEADER.WORDS &&
      Atomics.load(control, SESSION_RECORDER_HEADER.STATE) ===
        SESSION_RECORDER_STATE.RECORDING) {
    if (droppedFrames > 0) {
      Atomics.add(control, SESSION_RECORDER_HEADER.DROPPED_FRAMES, droppedFrames);
    }
    Atomics.store(control, SESSION_RECORDER_HEADER.STATE, SESSION_RECORDER_STATE.SEALED);
  }
  pending.active = false;
  return droppedFrames;
}

/** Count a block that cannot be processed and seal the paired capture. */
export function dropSessionRecorderBlock(control, frames) {
  if (!(control instanceof Int32Array) ||
      control.length < SESSION_RECORDER_HEADER.WORDS ||
      !Number.isInteger(frames) || frames <= 0 ||
      Atomics.load(control, SESSION_RECORDER_HEADER.STATE) !==
        SESSION_RECORDER_STATE.RECORDING) return 0;
  const h = SESSION_RECORDER_HEADER;
  const remainingFrames = Atomics.load(control, h.MAX_FRAMES) -
    Atomics.load(control, h.CAPTURED_FRAMES);
  const droppedFrames = Math.max(0, Math.min(frames, remainingFrames));
  if (droppedFrames > 0) Atomics.add(control, h.DROPPED_FRAMES, droppedFrames);
  Atomics.store(control, h.STATE, SESSION_RECORDER_STATE.SEALED);
  return droppedFrames;
}
