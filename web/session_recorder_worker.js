import {
  SESSION_RECORDER_HEADER,
  SESSION_RECORDER_STATE,
} from "./session_recorder_ring.mjs";
import { encodePcm16Samples, makeWavHeader } from "./session_recorder_wav.mjs";

const CHUNK_FRAMES = 4096;
const DRAIN_POLL_MS = 2;
const HEADER = SESSION_RECORDER_HEADER;
const STATE = SESSION_RECORDER_STATE;

let recording = null;

self.onmessage = (event) => {
  if (event.data?.type !== "start" || recording) return;
  const { buffer, sampleRate, channels } = event.data;
  if (!(buffer instanceof SharedArrayBuffer)) {
    self.postMessage({ type: "error", message: "The processed-take shared buffer is unavailable." });
    return;
  }
  const control = new Int32Array(buffer, 0, HEADER.WORDS);
  const capacityFrames = Atomics.load(control, HEADER.CAPACITY_FRAMES);
  const maxFrames = Atomics.load(control, HEADER.MAX_FRAMES);
  const actualChannels = Atomics.load(control, HEADER.CHANNELS);
  const expectedBytes = Int32Array.BYTES_PER_ELEMENT * HEADER.WORDS +
    capacityFrames * actualChannels * Float32Array.BYTES_PER_ELEMENT;
  if ((actualChannels !== 1 && actualChannels !== 2) || actualChannels !== channels ||
      !Number.isSafeInteger(capacityFrames) || capacityFrames < 2 ||
      capacityFrames > (1 << 20) || (capacityFrames & (capacityFrames - 1)) !== 0 ||
      !Number.isSafeInteger(maxFrames) || maxFrames < 1 || maxFrames > 0x7fffffff ||
      maxFrames * actualChannels * 2 + 36 > 0xffffffff ||
      buffer.byteLength !== expectedBytes ||
      !Number.isInteger(sampleRate) || sampleRate < 8000 || sampleRate > 192000) {
    self.postMessage({ type: "error", message: "The processed-take format is unsupported." });
    return;
  }
  recording = {
    buffer,
    control,
    samples: new Float32Array(buffer, Int32Array.BYTES_PER_ELEMENT * HEADER.WORDS),
    channels,
    sampleRate,
    capacityFrames,
    chunks: [],
    drainedFrames: 0,
  };
  drain();
};

function drain() {
  const current = recording;
  if (!current) return;
  const { control, samples, capacityFrames, channels } = current;
  const read = Atomics.load(control, HEADER.READ_FRAME);
  const write = Atomics.load(control, HEADER.WRITE_FRAME);
  const available = Math.max(0, write - read);
  if (available > 0) {
    const frames = Math.min(available, CHUNK_FRAMES);
    const chunkSamples = new Float32Array(frames * channels);
    for (let frame = 0; frame < frames; frame += 1) {
      const ringFrame = (read + frame) % capacityFrames;
      const ringOffset = ringFrame * channels;
      const chunkOffset = frame * channels;
      for (let channel = 0; channel < channels; channel += 1) {
        chunkSamples[chunkOffset + channel] = samples[ringOffset + channel];
      }
    }
    current.chunks.push(encodePcm16Samples(chunkSamples));
    current.drainedFrames += frames;
    Atomics.store(control, HEADER.READ_FRAME, read + frames);
  }

  const latestWrite = Atomics.load(control, HEADER.WRITE_FRAME);
  const latestRead = Atomics.load(control, HEADER.READ_FRAME);
  if (Atomics.load(control, HEADER.STATE) === STATE.SEALED &&
      latestRead >= latestWrite) {
    completeRecording(current);
    return;
  }
  setTimeout(drain, available > CHUNK_FRAMES ? 0 : DRAIN_POLL_MS);
}

function completeRecording(current) {
  if (recording !== current) return;
  const frames = Atomics.load(current.control, HEADER.CAPTURED_FRAMES);
  const droppedFrames = Atomics.load(current.control, HEADER.DROPPED_FRAMES);
  if (frames <= 0 || current.drainedFrames !== frames) {
    self.postMessage({
      type: "error",
      message: "No complete processed audio was available to export.",
      frames,
      drainedFrames: current.drainedFrames,
      droppedFrames,
    });
    recording = null;
    return;
  }
  const header = makeWavHeader(current.channels, current.sampleRate, frames);
  const blob = new Blob([header, ...current.chunks], { type: "audio/wav" });
  self.postMessage({
    type: "complete",
    blob,
    frames,
    channels: current.channels,
    sampleRate: current.sampleRate,
    droppedFrames,
    ringBytes: current.buffer.byteLength,
    wavBytes: blob.size,
    truncated: droppedFrames > 0,
  });
  recording = null;
}
