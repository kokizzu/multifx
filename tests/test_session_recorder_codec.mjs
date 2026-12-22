import test from "node:test";
import assert from "node:assert/strict";

import {
  createSessionRecorderBuffer,
  SESSION_RECORDER_HEADER as H,
  SESSION_RECORDER_STATE as S,
  abortSessionRecorderBlock,
  completeSessionRecorderBlock,
  dropSessionRecorderBlock,
  reserveSessionRecorderBlock,
  writeSessionRecorderBlock,
} from "../web/session_recorder_ring.mjs";
import {
  encodePcm16Samples,
  makeWavHeader,
  trimSessionRecorderPair,
} from "../web/session_recorder_wav.mjs";

function recordingBuffer(options) {
  const ring = createSessionRecorderBuffer(options);
  Atomics.store(ring.control, H.STATE, S.RECORDING);
  return ring;
}

function wavU16(bytes, offset) {
  return new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength)
    .getUint16(offset, true);
}

function wavU32(bytes, offset) {
  return new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength)
    .getUint32(offset, true);
}

function pcm16Wav(samples, channels, sampleRate) {
  const frames = samples.length / channels;
  return new Blob([
    makeWavHeader(channels, sampleRate, frames),
    encodePcm16Samples(samples),
  ], { type: "audio/wav" });
}

function assertTrimmedWavHeader(bytes, channels, sampleRate, frames) {
  assert.equal(bytes.length, 44 + frames * channels * 2);
  assert.equal(String.fromCharCode(...bytes.subarray(0, 4)), "RIFF");
  assert.equal(wavU32(bytes, 4), bytes.length - 8);
  assert.equal(String.fromCharCode(...bytes.subarray(8, 12)), "WAVE");
  assert.equal(String.fromCharCode(...bytes.subarray(12, 16)), "fmt ");
  assert.equal(wavU16(bytes, 20), 1);
  assert.equal(wavU16(bytes, 22), channels);
  assert.equal(wavU32(bytes, 24), sampleRate);
  assert.equal(wavU32(bytes, 28), sampleRate * channels * 2);
  assert.equal(wavU16(bytes, 32), channels * 2);
  assert.equal(wavU16(bytes, 34), 16);
  assert.equal(String.fromCharCode(...bytes.subarray(36, 40)), "data");
  assert.equal(wavU32(bytes, 40), frames * channels * 2);
}

test("allocates a bounded mono or stereo SharedArrayBuffer ring", () => {
  const ring = createSessionRecorderBuffer({
    channels: 2,
    capacityFrames: 1024,
    maxFrames: 48000 * 300,
  });
  assert.equal(ring.samples.length, 2048);
  assert.equal(ring.bytes, H.WORDS * Int32Array.BYTES_PER_ELEMENT +
    2048 * Float32Array.BYTES_PER_ELEMENT);
  assert.equal(Atomics.load(ring.control, H.STATE), S.IDLE);
  assert.equal(Atomics.load(ring.control, H.CHANNELS), 2);
  assert.equal(Atomics.load(ring.control, H.DRY_CHANNELS), 0);
  assert.equal(Atomics.load(ring.control, H.CAPACITY_FRAMES), 1024);
  assert.equal(Atomics.load(ring.control, H.MAX_FRAMES), 14_400_000);
});

test("keeps dry input and processed output in one aligned interleaved ring", () => {
  const ring = recordingBuffer({
    channels: 2, dryChannels: 1, capacityFrames: 4, maxFrames: 8,
  });
  const inputChannels = [Float32Array.of(0.125, 0.25, 0.375)];
  const outputChannels = [
    Float32Array.of(1, 2, 3),
    Float32Array.of(-1, -2, -3),
  ];
  assert.equal(writeSessionRecorderBlock(
    ring.control, ring.samples, outputChannels, 3, inputChannels,
  ), 3);
  assert.deepEqual([...ring.samples.slice(0, 9)], [
    0.125, 1, -1,
    0.25, 2, -2,
    0.375, 3, -3,
  ]);
  assert.equal(ring.totalChannels, 3);
  assert.equal(ring.bytes, H.WORDS * Int32Array.BYTES_PER_ELEMENT +
    4 * 3 * Float32Array.BYTES_PER_ELEMENT);
  assert.equal(Atomics.load(ring.control, H.CAPTURED_FRAMES), 3);
  assert.equal(Atomics.load(ring.control, H.WRITE_FRAME), 3);
});

test("copies dry input before effects and publishes only after processed output", () => {
  const ring = recordingBuffer({
    channels: 2, dryChannels: 1, capacityFrames: 4, maxFrames: 8,
  });
  const pending = { active: false };
  const inputChannels = [Float32Array.of(0.125, 0.25, 0.375)];
  assert.equal(reserveSessionRecorderBlock(
    ring.control, ring.samples, inputChannels, 3, pending,
  ), 3);
  assert.deepEqual([...ring.samples.slice(0, 9)], [
    0.125, 0, 0,
    0.25, 0, 0,
    0.375, 0, 0,
  ]);
  assert.equal(Atomics.load(ring.control, H.WRITE_FRAME), 0);
  assert.equal(Atomics.load(ring.control, H.CAPTURED_FRAMES), 0);

  const outputChannels = [
    Float32Array.of(1, 2, 3),
    Float32Array.of(-1, -2, -3),
  ];
  assert.equal(completeSessionRecorderBlock(
    ring.control, ring.samples, outputChannels, pending,
  ), 3);
  assert.deepEqual([...ring.samples.slice(0, 9)], [
    0.125, 1, -1,
    0.25, 2, -2,
    0.375, 3, -3,
  ]);
  assert.equal(Atomics.load(ring.control, H.WRITE_FRAME), 3);
  assert.equal(Atomics.load(ring.control, H.CAPTURED_FRAMES), 3);
  assert.equal(pending.active, false);
});

test("abandons an unpublished dry reservation without exposing partial frames", () => {
  const ring = recordingBuffer({
    channels: 1, dryChannels: 1, capacityFrames: 4, maxFrames: 8,
  });
  const pending = { active: false };
  assert.equal(reserveSessionRecorderBlock(
    ring.control, ring.samples, [Float32Array.of(0.1, 0.2)], 2, pending,
  ), 2);
  assert.equal(abortSessionRecorderBlock(ring.control, pending), 2);
  assert.equal(Atomics.load(ring.control, H.WRITE_FRAME), 0);
  assert.equal(Atomics.load(ring.control, H.CAPTURED_FRAMES), 0);
  assert.equal(Atomics.load(ring.control, H.DROPPED_FRAMES), 2);
  assert.equal(Atomics.load(ring.control, H.STATE), S.SEALED);
});

test("a stop that seals a pending block prevents partial-pair publication", () => {
  const ring = recordingBuffer({
    channels: 1, dryChannels: 1, capacityFrames: 4, maxFrames: 8,
  });
  const pending = { active: false };
  assert.equal(reserveSessionRecorderBlock(
    ring.control, ring.samples, [Float32Array.of(0.1, 0.2)], 2, pending,
  ), 2);
  Atomics.store(ring.control, H.STATE, S.SEALED);
  assert.equal(completeSessionRecorderBlock(
    ring.control, ring.samples, [Float32Array.of(1, 2)], pending,
  ), 0);
  assert.equal(Atomics.load(ring.control, H.WRITE_FRAME), 0);
  assert.equal(Atomics.load(ring.control, H.CAPTURED_FRAMES), 0);
  assert.equal(Atomics.load(ring.control, H.DROPPED_FRAMES), 0);
  assert.equal(Atomics.load(ring.control, H.STATE), S.SEALED);
  assert.equal(pending.active, false);
});

test("two-phase capture wraps while publishing only the available overflow prefix", () => {
  const ring = recordingBuffer({
    channels: 1, dryChannels: 1, capacityFrames: 4, maxFrames: 8,
  });
  const pending = { active: false };
  assert.equal(reserveSessionRecorderBlock(
    ring.control, ring.samples, [Float32Array.of(1, 2, 3)], 3, pending,
  ), 3);
  assert.equal(completeSessionRecorderBlock(
    ring.control, ring.samples, [Float32Array.of(10, 20, 30)], pending,
  ), 3);

  Atomics.store(ring.control, H.READ_FRAME, 1);
  assert.equal(reserveSessionRecorderBlock(
    ring.control, ring.samples, [Float32Array.of(4, 5, 6)], 3, pending,
  ), 2);
  assert.equal(Atomics.load(ring.control, H.WRITE_FRAME), 3);
  assert.equal(Atomics.load(ring.control, H.CAPTURED_FRAMES), 3);
  assert.equal(completeSessionRecorderBlock(
    ring.control, ring.samples, [Float32Array.of(40, 50, 60)], pending,
  ), 2);
  assert.deepEqual([...ring.samples], [5, 50, 2, 20, 3, 30, 4, 40]);
  assert.equal(Atomics.load(ring.control, H.WRITE_FRAME), 5);
  assert.equal(Atomics.load(ring.control, H.CAPTURED_FRAMES), 5);
  assert.equal(Atomics.load(ring.control, H.DROPPED_FRAMES), 1);
  assert.equal(Atomics.load(ring.control, H.STATE), S.SEALED);
});

test("invalid capacity and unprocessable blocks seal without publishing frames", () => {
  const invalidRing = recordingBuffer({
    channels: 1, dryChannels: 1, capacityFrames: 4, maxFrames: 8,
  });
  Atomics.store(invalidRing.control, H.CAPACITY_FRAMES, 3);
  assert.equal(reserveSessionRecorderBlock(
    invalidRing.control, invalidRing.samples, [Float32Array.of(0.1, 0.2)],
    2, { active: false },
  ), 0);
  assert.equal(Atomics.load(invalidRing.control, H.WRITE_FRAME), 0);
  assert.equal(Atomics.load(invalidRing.control, H.CAPTURED_FRAMES), 0);
  assert.equal(Atomics.load(invalidRing.control, H.DROPPED_FRAMES), 2);
  assert.equal(Atomics.load(invalidRing.control, H.STATE), S.SEALED);

  const droppedRing = recordingBuffer({ channels: 1, capacityFrames: 4, maxFrames: 8 });
  assert.equal(dropSessionRecorderBlock(droppedRing.control, 3), 3);
  assert.equal(Atomics.load(droppedRing.control, H.WRITE_FRAME), 0);
  assert.equal(Atomics.load(droppedRing.control, H.CAPTURED_FRAMES), 0);
  assert.equal(Atomics.load(droppedRing.control, H.DROPPED_FRAMES), 3);
  assert.equal(Atomics.load(droppedRing.control, H.STATE), S.SEALED);
});

test("writes interleaved blocks across ring wrap", () => {
  const ring = recordingBuffer({ channels: 2, capacityFrames: 4, maxFrames: 8 });
  assert.equal(writeSessionRecorderBlock(ring.control, ring.samples, [
    Float32Array.of(1, 2),
    Float32Array.of(-1, -2),
  ], 2), 2);
  assert.deepEqual([...ring.samples.slice(0, 4)], [1, -1, 2, -2]);

  // Simulate the consumer freeing one frame before the next producer block.
  Atomics.store(ring.control, H.READ_FRAME, 1);
  assert.equal(writeSessionRecorderBlock(ring.control, ring.samples, [
    Float32Array.of(3, 4, 5),
    Float32Array.of(-3, -4, -5),
  ], 3), 3);
  assert.deepEqual([...ring.samples], [5, -5, 2, -2, 3, -3, 4, -4]);
  assert.equal(Atomics.load(ring.control, H.WRITE_FRAME), 5);
  assert.equal(Atomics.load(ring.control, H.CAPTURED_FRAMES), 5);
  assert.equal(Atomics.load(ring.control, H.DROPPED_FRAMES), 0);
});

test("seals on overflow after a contiguous prefix and records the dropped frames", () => {
  const ring = recordingBuffer({ channels: 1, capacityFrames: 4, maxFrames: 20 });
  assert.equal(writeSessionRecorderBlock(ring.control, ring.samples, [
    Float32Array.of(1, 2, 3),
  ], 3), 3);
  assert.equal(writeSessionRecorderBlock(ring.control, ring.samples, [
    Float32Array.of(4, 5),
  ], 2), 1);
  assert.equal(Atomics.load(ring.control, H.WRITE_FRAME), 4);
  assert.equal(Atomics.load(ring.control, H.CAPTURED_FRAMES), 4);
  assert.equal(Atomics.load(ring.control, H.DROPPED_FRAMES), 1);
  assert.equal(Atomics.load(ring.control, H.STATE), S.SEALED);
  assert.equal(writeSessionRecorderBlock(ring.control, ring.samples, [
    Float32Array.of(6, 7),
  ], 2), 0);
  assert.equal(Atomics.load(ring.control, H.CAPTURED_FRAMES), 4);
  assert.equal(Atomics.load(ring.control, H.DROPPED_FRAMES), 1);
});

test("truncates dry and processed streams at the same first missing frame", () => {
  const ring = recordingBuffer({
    channels: 1, dryChannels: 1, capacityFrames: 4, maxFrames: 20,
  });
  assert.equal(writeSessionRecorderBlock(
    ring.control, ring.samples, [Float32Array.of(10, 20, 30)], 3,
    [Float32Array.of(1, 2, 3)],
  ), 3);
  assert.equal(writeSessionRecorderBlock(
    ring.control, ring.samples, [Float32Array.of(40, 50)], 2,
    [Float32Array.of(4, 5)],
  ), 1);
  assert.deepEqual([...ring.samples], [1, 10, 2, 20, 3, 30, 4, 40]);
  assert.equal(Atomics.load(ring.control, H.CAPTURED_FRAMES), 4);
  assert.equal(Atomics.load(ring.control, H.DROPPED_FRAMES), 1);
  assert.equal(Atomics.load(ring.control, H.WRITE_FRAME), 4);
  assert.equal(Atomics.load(ring.control, H.STATE), S.SEALED);
});

test("seals at maxFrames without counting the intentionally unrecorded tail as overflow", () => {
  const ring = recordingBuffer({ channels: 1, capacityFrames: 4, maxFrames: 3 });
  assert.equal(writeSessionRecorderBlock(ring.control, ring.samples, [
    Float32Array.of(1, 2, 3, 4, 5),
  ], 5), 3);
  assert.equal(Atomics.load(ring.control, H.CAPTURED_FRAMES), 3);
  assert.equal(Atomics.load(ring.control, H.DROPPED_FRAMES), 0);
  assert.equal(Atomics.load(ring.control, H.STATE), S.SEALED);
  assert.equal(writeSessionRecorderBlock(ring.control, ring.samples, [
    Float32Array.of(6),
  ], 1), 0);
});

test("PCM16 output is finite, clipped, little-endian, and within quantization error", () => {
  const values = Float32Array.of(0, 1, -1, 0.5, -0.5, 2, -2, NaN, Infinity);
  const encoded = encodePcm16Samples(values);
  assert.equal(encoded.length, values.length * 2);
  assert.deepEqual([...encoded.slice(0, 10)], [
    0, 0,
    255, 127,
    0, 128,
    0, 64,
    0, 192,
  ]);
  assert.deepEqual([...encoded.slice(10)], [
    255, 127,
    0, 128,
    0, 0,
    0, 0,
  ]);

  for (let index = 0; index < values.length; index += 1) {
    const signed = new DataView(encoded.buffer, encoded.byteOffset, encoded.byteLength)
      .getInt16(index * 2, true);
    const decoded = signed < 0 ? signed / 32768 : signed / 32767;
    const expected = Number.isFinite(values[index])
      ? Math.max(-1, Math.min(1, values[index]))
      : 0;
    assert.ok(Math.abs(decoded - expected) <= 1 / 32768 + Number.EPSILON);
  }
});

test("chunked PCM encoding forms a valid RIFF/WAVE file without a full-take copy", async () => {
  const samples = Float32Array.of(0.25, -0.25, 0.5, -0.5, 0.75, -0.75);
  const channels = 2;
  const sampleRate = 48000;
  const frames = samples.length / channels;
  const header = makeWavHeader(channels, sampleRate, frames);
  const firstChunk = encodePcm16Samples(samples.subarray(0, 2));
  const secondChunk = encodePcm16Samples(samples.subarray(2));
  const blob = new Blob([header, firstChunk, secondChunk], { type: "audio/wav" });
  const bytes = new Uint8Array(await blob.arrayBuffer());

  assert.equal(blob.type, "audio/wav");
  assert.equal(bytes.length, 44 + samples.length * 2);
  assert.equal(String.fromCharCode(...bytes.subarray(0, 4)), "RIFF");
  assert.equal(wavU32(bytes, 4), bytes.length - 8);
  assert.equal(String.fromCharCode(...bytes.subarray(8, 12)), "WAVE");
  assert.equal(String.fromCharCode(...bytes.subarray(12, 16)), "fmt ");
  assert.equal(wavU32(bytes, 16), 16);
  assert.equal(wavU16(bytes, 20), 1);
  assert.equal(wavU16(bytes, 22), channels);
  assert.equal(wavU32(bytes, 24), sampleRate);
  assert.equal(wavU32(bytes, 28), sampleRate * channels * 2);
  assert.equal(wavU16(bytes, 32), channels * 2);
  assert.equal(wavU16(bytes, 34), 16);
  assert.equal(String.fromCharCode(...bytes.subarray(36, 40)), "data");
  assert.equal(wavU32(bytes, 40), samples.length * 2);
  assert.deepEqual([...bytes.subarray(44)], [
    ...encodePcm16Samples(samples),
  ]);
});

test("trims a mono take on exact inclusive-start/exclusive-end frame boundaries", async () => {
  const sampleRate = 48000;
  const dryBlob = pcm16Wav(Float32Array.of(-1, -0.5, 0, 0.5, 1), 1, sampleRate);
  const processedBlob = pcm16Wav(Float32Array.of(0.1, 0.2, 0.3, 0.4, 0.5), 1, sampleRate);
  const originalDry = new Uint8Array(await dryBlob.arrayBuffer());
  const originalProcessed = new Uint8Array(await processedBlob.arrayBuffer());

  const trimmed = await trimSessionRecorderPair({
    dryBlob,
    processedBlob,
    dryChannels: 1,
    channels: 1,
    sampleRate,
    frames: 5,
  }, 1, 4);
  const dry = new Uint8Array(await trimmed.dryBlob.arrayBuffer());
  const processed = new Uint8Array(await trimmed.processedBlob.arrayBuffer());

  assert.equal(trimmed.frames, 3);
  assert.equal(trimmed.sampleRate, sampleRate);
  assert.equal(trimmed.dryChannels, 1);
  assert.equal(trimmed.channels, 1);
  assertTrimmedWavHeader(dry, 1, sampleRate, 3);
  assertTrimmedWavHeader(processed, 1, sampleRate, 3);
  assert.deepEqual([...dry.subarray(44)], [...originalDry.subarray(46, 52)]);
  assert.deepEqual([...processed.subarray(44)], [...originalProcessed.subarray(46, 52)]);
  assert.deepEqual(new Uint8Array(await dryBlob.arrayBuffer()), originalDry);
  assert.deepEqual(new Uint8Array(await processedBlob.arrayBuffer()), originalProcessed);
});

test("trims a stereo take without splitting interleaved frames", async () => {
  const sampleRate = 44100;
  const dryBlob = pcm16Wav(Float32Array.of(
    0.01, -0.01, 0.02, -0.02, 0.03, -0.03, 0.04, -0.04,
  ), 2, sampleRate);
  const processedBlob = pcm16Wav(Float32Array.of(
    0.11, -0.11, 0.12, -0.12, 0.13, -0.13, 0.14, -0.14,
  ), 2, sampleRate);
  const originalDry = new Uint8Array(await dryBlob.arrayBuffer());
  const originalProcessed = new Uint8Array(await processedBlob.arrayBuffer());

  const trimmed = await trimSessionRecorderPair({
    dryBlob,
    processedBlob,
    dryChannels: 2,
    channels: 2,
    sampleRate,
    frames: 4,
  }, 1, 3);
  const dry = new Uint8Array(await trimmed.dryBlob.arrayBuffer());
  const processed = new Uint8Array(await trimmed.processedBlob.arrayBuffer());

  assert.equal(trimmed.frames, 2);
  assertTrimmedWavHeader(dry, 2, sampleRate, 2);
  assertTrimmedWavHeader(processed, 2, sampleRate, 2);
  assert.deepEqual([...dry.subarray(44)], [...originalDry.subarray(48, 56)]);
  assert.deepEqual([...processed.subarray(44)], [...originalProcessed.subarray(48, 56)]);
});

test("uses one shared frame range with independent dry and processed channel counts", async () => {
  const sampleRate = 48000;
  const dryBlob = pcm16Wav(Float32Array.of(0.1, 0.2, 0.3, 0.4), 1, sampleRate);
  const processedBlob = pcm16Wav(Float32Array.of(
    0.11, -0.11, 0.22, -0.22, 0.33, -0.33, 0.44, -0.44,
  ), 2, sampleRate);
  const originalDry = new Uint8Array(await dryBlob.arrayBuffer());
  const originalProcessed = new Uint8Array(await processedBlob.arrayBuffer());

  const trimmed = await trimSessionRecorderPair({
    dryBlob,
    processedBlob,
    dryChannels: 1,
    channels: 2,
    sampleRate,
    frames: 4,
  }, 1, 3);
  const dry = new Uint8Array(await trimmed.dryBlob.arrayBuffer());
  const processed = new Uint8Array(await trimmed.processedBlob.arrayBuffer());

  assert.equal(trimmed.frames, 2);
  assert.equal(trimmed.dryChannels, 1);
  assert.equal(trimmed.channels, 2);
  assertTrimmedWavHeader(dry, 1, sampleRate, 2);
  assertTrimmedWavHeader(processed, 2, sampleRate, 2);
  assert.deepEqual([...dry.subarray(44)], [...originalDry.subarray(46, 50)]);
  assert.deepEqual([...processed.subarray(44)], [...originalProcessed.subarray(48, 56)]);
});

test("rejects empty, reversed, and out-of-range paired frame selections", async () => {
  const source = pcm16Wav(Float32Array.of(0.1, 0.2, 0.3, 0.4), 1, 48000);
  const pair = {
    dryBlob: source,
    processedBlob: source,
    dryChannels: 1,
    channels: 1,
    sampleRate: 48000,
    frames: 4,
  };
  for (const [startFrame, endFrame] of [
    [0, 0], [2, 2], [3, 2], [-1, 2], [0, 5], [4, 5],
  ]) {
    await assert.rejects(
      trimSessionRecorderPair(pair, startFrame, endFrame),
      /frame selection|range/,
      `range [${startFrame}, ${endFrame})`,
    );
  }
  await assert.rejects(trimSessionRecorderPair({
    ...pair,
    processedBlob: pcm16Wav(Float32Array.of(0.1, 0.2), 1, 48000),
  }, 0, 2), /metadata|size|frame/);
});

test("rejects unsupported rings, WAV metadata, and unbounded sample input", () => {
  assert.throws(() => createSessionRecorderBuffer({
    channels: 3, capacityFrames: 4, maxFrames: 4,
  }), /one or two channels/);
  assert.throws(() => createSessionRecorderBuffer({
    channels: 2, capacityFrames: 3, maxFrames: 4,
  }), /power of two/);
  assert.throws(() => createSessionRecorderBuffer({
    channels: 2, dryChannels: 3, capacityFrames: 4, maxFrames: 4,
  }), /zero, one, or two dry channels/);
  assert.throws(() => createSessionRecorderBuffer({
    channels: 1, capacityFrames: 4, maxFrames: 0,
  }), /maxFrames/);
  assert.throws(() => makeWavHeader(3, 48000, 12), /one or two channels/);
  assert.throws(() => makeWavHeader(1, 7999, 12), /sampleRate/);
  assert.throws(() => makeWavHeader(2, 48000, 0x7fffffff), /RIFF size limit/);
  assert.throws(() => encodePcm16Samples(new DataView(new ArrayBuffer(8))), /typed array/);
  assert.throws(() => encodePcm16Samples("samples"), /typed array/);
});
