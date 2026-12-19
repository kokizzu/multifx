export const BASS_RACK_SNAPSHOT_HEADER = Object.freeze({
  MAGIC: 0,
  VERSION: 1,
  CAPACITY_FRAMES: 2,
  WRITE_FRAME: 3,
  READ_FRAME: 4,
  DROPPED_BLOCKS: 5,
  INVALID_BLOCKS: 6,
  WORDS: 8,
});

export const BASS_RACK_SNAPSHOT_FRAME_STRIDE = 7;
export const BASS_RACK_SNAPSHOT_DEFAULT_CAPACITY = 8192;
export const BASS_RACK_SNAPSHOT_DEFAULT_MAX_BLOCK_FRAMES = 4096;
export const BASS_RACK_SNAPSHOT_HEADER_BYTES =
  BASS_RACK_SNAPSHOT_HEADER.WORDS * Int32Array.BYTES_PER_ELEMENT;

const MAGIC = 0x42525352; // "BRSR"
const VERSION = 1;
const HEADER_BYTES = BASS_RACK_SNAPSHOT_HEADER_BYTES;
const MAX_CAPACITY_FRAMES = 1 << 18;
const MAX_BLOCK_FRAMES = 1 << 16;
const STRIDE = BASS_RACK_SNAPSHOT_FRAME_STRIDE;
const H = BASS_RACK_SNAPSHOT_HEADER;

function isPowerOfTwo(value) {
  return Number.isSafeInteger(value) && value >= 2 &&
    value <= MAX_CAPACITY_FRAMES && (value & (value - 1)) === 0;
}

function unsignedDistance(writeFrame, readFrame) {
  return (writeFrame - readFrame) >>> 0;
}

function validateSharedBuffer(buffer) {
  if (typeof SharedArrayBuffer === "undefined" ||
      !(buffer instanceof SharedArrayBuffer)) {
    throw new TypeError("Bass Rack snapshots require a SharedArrayBuffer.");
  }
  if (buffer.byteLength < HEADER_BYTES) {
    throw new RangeError("Bass Rack snapshot buffer is shorter than its header.");
  }

  const control = new Int32Array(buffer, 0, H.WORDS);
  const magic = Atomics.load(control, H.MAGIC);
  const version = Atomics.load(control, H.VERSION);
  const capacityFrames = Atomics.load(control, H.CAPACITY_FRAMES);
  if (magic !== MAGIC || version !== VERSION || !isPowerOfTwo(capacityFrames)) {
    throw new RangeError("Bass Rack snapshot buffer has an invalid header.");
  }

  const expectedBytes = HEADER_BYTES +
    capacityFrames * STRIDE * Float32Array.BYTES_PER_ELEMENT;
  if (buffer.byteLength !== expectedBytes) {
    throw new RangeError("Bass Rack snapshot buffer has an invalid data length.");
  }

  return {
    buffer,
    control,
    samples: new Float32Array(buffer, HEADER_BYTES, capacityFrames * STRIDE),
    capacityFrames,
    mask: capacityFrames - 1,
  };
}

function validWasmSpan(heap, byteOffset, frameCount, channels) {
  if (!(heap instanceof Float32Array) ||
      !Number.isSafeInteger(byteOffset) || byteOffset < 0 || byteOffset % 4 !== 0 ||
      !Number.isSafeInteger(frameCount) || frameCount < 1 ||
      (channels !== 1 && channels !== 2)) {
    return false;
  }
  const firstSample = byteOffset / Float32Array.BYTES_PER_ELEMENT;
  const sampleCount = frameCount * channels;
  return Number.isSafeInteger(sampleCount) &&
    firstSample + sampleCount <= heap.length;
}

/**
 * Create the fixed-size SPSC transport shared by an AudioWorklet producer and
 * a non-realtime Dedicated Worker consumer. Each record is
 * [preL, preR, postL, postR, grLow, grMid, grHigh]. Capacity is a power of two
 * from 2 through 262,144 records (28 bytes per record plus a 32-byte header).
 */
export function createBassRackSnapshotBuffer(
  capacityFrames = BASS_RACK_SNAPSHOT_DEFAULT_CAPACITY,
) {
  const byteLength = bassRackSnapshotBufferByteLength(capacityFrames);
  const buffer = new SharedArrayBuffer(byteLength);
  const control = new Int32Array(buffer, 0, H.WORDS);
  control[H.MAGIC] = MAGIC;
  control[H.VERSION] = VERSION;
  control[H.CAPACITY_FRAMES] = capacityFrames;
  control[H.WRITE_FRAME] = 0;
  control[H.READ_FRAME] = 0;
  control[H.DROPPED_BLOCKS] = 0;
  control[H.INVALID_BLOCKS] = 0;
  return buffer;
}

/** Return the exact shared-buffer byte size for a supported frame capacity. */
export function bassRackSnapshotBufferByteLength(
  capacityFrames = BASS_RACK_SNAPSHOT_DEFAULT_CAPACITY,
) {
  if (typeof SharedArrayBuffer === "undefined") {
    throw new Error("SharedArrayBuffer is required for Bass Rack snapshots.");
  }
  if (!isPowerOfTwo(capacityFrames)) {
    throw new RangeError(
      "Bass Rack snapshot capacity must be a power of two from 2 to 262,144 frames.",
    );
  }
  return HEADER_BYTES + capacityFrames * STRIDE * Float32Array.BYTES_PER_ELEMENT;
}

/**
 * SPSC audio producer. Construct once on the Worklet message handler. The
 * two-step API supports in-place WASM processing: capturePreBlock() snapshots
 * the pre-effect signal into fixed scratch, then commitPostBlock() appends the
 * post-effect signal and GR values and publishes the entire block with one
 * atomic write-cursor store. The producer never waits or overwrites unread
 * records; if the complete block will not fit, it drops and counts that block.
 *
 * WASM offsets are byte offsets (the usual C/C++ pointer representation),
 * aligned to Float32. Mono samples are duplicated to L/R; stereo channels are
 * preserved. Non-finite audio samples are stored as zero. Non-finite GR or an
 * invalid view/layout rejects the whole transaction and increments
 * invalidBlocks. The worklet is the sole producer; do not call either method
 * concurrently or interleave transactions from multiple callbacks. Call
 * dispose() from the message handler when stopping; this releases local typed
 * array references. SharedArrayBuffer storage is reclaimed only after all
 * producer, consumer, and owner references are dropped.
 */
export class BassRackSnapshotProducer {
  constructor(
    buffer,
    {
      maxBlockFrames = BASS_RACK_SNAPSHOT_DEFAULT_MAX_BLOCK_FRAMES,
      preScratch = null,
    } = {},
  ) {
    const ring = validateSharedBuffer(buffer);
    if (!Number.isSafeInteger(maxBlockFrames) || maxBlockFrames < 1 ||
        maxBlockFrames > MAX_BLOCK_FRAMES) {
      throw new RangeError("Bass Rack maxBlockFrames must be from 1 to 65,536.");
    }
    if (preScratch !== null && (!(preScratch instanceof Float32Array) ||
        preScratch.length !== maxBlockFrames * 2)) {
      throw new RangeError(
        "Bass Rack preScratch must be a Float32Array with two samples per maximum frame.",
      );
    }
    this.buffer = ring.buffer;
    this.control = ring.control;
    this.samples = ring.samples;
    this.capacityFrames = ring.capacityFrames;
    this.mask = ring.mask;
    this.maxBlockFrames = maxBlockFrames;
    this.preScratch = preScratch || new Float32Array(maxBlockFrames * 2);
    this.pendingFrames = 0;
    this.pendingChannels = 0;
    this.pending = false;
    this.disposed = false;
  }

  get droppedBlocks() {
    if (this.disposed) return 0;
    return Atomics.load(this.control, H.DROPPED_BLOCKS) >>> 0;
  }

  get invalidBlocks() {
    if (this.disposed) return 0;
    return Atomics.load(this.control, H.INVALID_BLOCKS) >>> 0;
  }

  capturePreBlock(heap, preOffset, frameCount, channels) {
    if (this.disposed) return false;
    if (this.pending || frameCount > this.maxBlockFrames ||
        !validWasmSpan(heap, preOffset, frameCount, channels)) {
      Atomics.add(this.control, H.INVALID_BLOCKS, 1);
      this.pending = false;
      return false;
    }

    const source = preOffset / Float32Array.BYTES_PER_ELEMENT;
    for (let frame = 0; frame < frameCount; frame += 1) {
      const sourceOffset = source + frame * channels;
      const left = heap[sourceOffset];
      const right = channels === 1 ? left : heap[sourceOffset + 1];
      const scratchOffset = frame * 2;
      this.preScratch[scratchOffset] = Number.isFinite(left) ? left : 0;
      this.preScratch[scratchOffset + 1] = Number.isFinite(right) ? right : 0;
    }

    this.pendingFrames = frameCount;
    this.pendingChannels = channels;
    this.pending = true;
    return true;
  }

  commitPostBlock(
    heap,
    postOffset,
    frameCount,
    channels,
    grLow,
    grMid,
    grHigh,
  ) {
    if (this.disposed) return false;
    if (!this.pending) return false;
    if (frameCount !== this.pendingFrames || channels !== this.pendingChannels ||
        !validWasmSpan(heap, postOffset, frameCount, channels) ||
        !Number.isFinite(grLow) || !Number.isFinite(grMid) ||
        !Number.isFinite(grHigh)) {
      this.pending = false;
      this.pendingFrames = 0;
      this.pendingChannels = 0;
      Atomics.add(this.control, H.INVALID_BLOCKS, 1);
      return false;
    }

    const writeFrame = Atomics.load(this.control, H.WRITE_FRAME) >>> 0;
    const readFrame = Atomics.load(this.control, H.READ_FRAME) >>> 0;
    const usedFrames = unsignedDistance(writeFrame, readFrame);
    if (usedFrames > this.capacityFrames) {
      this.pending = false;
      this.pendingFrames = 0;
      this.pendingChannels = 0;
      Atomics.add(this.control, H.INVALID_BLOCKS, 1);
      return false;
    }
    if (frameCount > this.capacityFrames - usedFrames) {
      this.pending = false;
      this.pendingFrames = 0;
      this.pendingChannels = 0;
      Atomics.add(this.control, H.DROPPED_BLOCKS, 1);
      return false;
    }

    const source = postOffset / Float32Array.BYTES_PER_ELEMENT;
    for (let frame = 0; frame < frameCount; frame += 1) {
      const ringFrame = (writeFrame + frame) & this.mask;
      const ringOffset = ringFrame * STRIDE;
      const scratchOffset = frame * 2;
      const sourceOffset = source + frame * channels;
      const postLeft = heap[sourceOffset];
      const postRight = channels === 1 ? postLeft : heap[sourceOffset + 1];
      this.samples[ringOffset] = this.preScratch[scratchOffset];
      this.samples[ringOffset + 1] = this.preScratch[scratchOffset + 1];
      this.samples[ringOffset + 2] = Number.isFinite(postLeft) ? postLeft : 0;
      this.samples[ringOffset + 3] = Number.isFinite(postRight) ? postRight : 0;
      this.samples[ringOffset + 4] = grLow;
      this.samples[ringOffset + 5] = grMid;
      this.samples[ringOffset + 6] = grHigh;
    }

    this.pending = false;
    this.pendingFrames = 0;
    this.pendingChannels = 0;
    Atomics.store(this.control, H.WRITE_FRAME, (writeFrame + frameCount) | 0);
    return true;
  }

  dispose() {
    if (this.disposed) return;
    this.disposed = true;
    this.pending = false;
    this.pendingFrames = 0;
    this.pendingChannels = 0;
    this.preScratch = null;
    this.samples = null;
    this.control = null;
    this.buffer = null;
  }
}

/**
 * SPSC non-realtime consumer. Construct once in the Dedicated Worker. It is
 * the sole writer of READ_FRAME. readNewest() copies up to maxFrames of the
 * newest published records into a caller-owned, non-shared Float32Array, then
 * advances READ_FRAME to the sampled write cursor, discarding any stale prefix.
 * The destination is complete when the method returns; callers must not read
 * it concurrently while readNewest() is running. Call dispose() after the
 * worker no longer reads; it drops local references, while shared storage is
 * reclaimed only after every owner releases it.
 */
export class BassRackSnapshotConsumer {
  constructor(buffer) {
    const ring = validateSharedBuffer(buffer);
    this.buffer = ring.buffer;
    this.control = ring.control;
    this.samples = ring.samples;
    this.capacityFrames = ring.capacityFrames;
    this.mask = ring.mask;
    this.lastDiscardedFrames = 0;
    this.disposed = false;
  }

  get availableFrames() {
    if (this.disposed) return 0;
    const writeFrame = Atomics.load(this.control, H.WRITE_FRAME) >>> 0;
    const readFrame = Atomics.load(this.control, H.READ_FRAME) >>> 0;
    const available = unsignedDistance(writeFrame, readFrame);
    if (available > this.capacityFrames) {
      throw new RangeError("Bass Rack snapshot cursors exceed ring capacity.");
    }
    return available;
  }

  get droppedBlocks() {
    if (this.disposed) return 0;
    return Atomics.load(this.control, H.DROPPED_BLOCKS) >>> 0;
  }

  get invalidBlocks() {
    if (this.disposed) return 0;
    return Atomics.load(this.control, H.INVALID_BLOCKS) >>> 0;
  }

  readNewest(output, maxFrames = output?.length / STRIDE) {
    if (this.disposed) return 0;
    if (!(output instanceof Float32Array) || output.buffer === this.buffer ||
        typeof SharedArrayBuffer !== "undefined" &&
          output.buffer instanceof SharedArrayBuffer ||
        output.length % STRIDE !== 0 || !Number.isSafeInteger(maxFrames) ||
        maxFrames < 1 || maxFrames > output.length / STRIDE) {
      throw new RangeError(
        "Bass Rack destination must be an ordinary Float32Array with whole records and a valid frame limit.",
      );
    }

    const writeFrame = Atomics.load(this.control, H.WRITE_FRAME) >>> 0;
    const readFrame = Atomics.load(this.control, H.READ_FRAME) >>> 0;
    const available = unsignedDistance(writeFrame, readFrame);
    if (available > this.capacityFrames) {
      throw new RangeError("Bass Rack snapshot cursors exceed ring capacity.");
    }
    const copiedFrames = Math.min(available, maxFrames);
    if (copiedFrames === 0) {
      this.lastDiscardedFrames = 0;
      return 0;
    }

    const firstFrame = (writeFrame - copiedFrames) >>> 0;
    for (let frame = 0; frame < copiedFrames; frame += 1) {
      const ringOffset = ((firstFrame + frame) & this.mask) * STRIDE;
      const outputOffset = frame * STRIDE;
      output[outputOffset] = this.samples[ringOffset];
      output[outputOffset + 1] = this.samples[ringOffset + 1];
      output[outputOffset + 2] = this.samples[ringOffset + 2];
      output[outputOffset + 3] = this.samples[ringOffset + 3];
      output[outputOffset + 4] = this.samples[ringOffset + 4];
      output[outputOffset + 5] = this.samples[ringOffset + 5];
      output[outputOffset + 6] = this.samples[ringOffset + 6];
    }

    this.lastDiscardedFrames = available - copiedFrames;
    Atomics.store(this.control, H.READ_FRAME, writeFrame | 0);
    return copiedFrames;
  }

  dispose() {
    if (this.disposed) return;
    this.disposed = true;
    this.samples = null;
    this.control = null;
    this.buffer = null;
    this.lastDiscardedFrames = 0;
  }
}
