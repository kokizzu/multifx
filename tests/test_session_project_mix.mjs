import test from "node:test";
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { open } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { makeWavHeader, inspectPcm16WavBlob } from "../web/session_recorder_wav.mjs";
import {
  createSessionProjectDocument,
  createSessionProjectDocumentV2,
} from "../web/session_project_document.mjs";
import {
  renderSessionMixWav,
  SESSION_MIX_LIMITS,
} from "../web/session_project_mix.mjs";
import { createSessionTakeFileNames } from "../web/session_recorder_manifest.mjs";

const SAMPLE_RATE = 48000;
const SESSION_ID = "0f28e51b-a7ca-4a87-972b-2bbf43679840";
const TAKE_IDS = [
  "4c9dc3f4-6b95-4fd8-8b0b-0c1d9b57c42e",
  "935c3c7e-17b4-4c93-92fd-0cbcc16173f1",
];
const BACKING_ID = "af2c44e5-c1aa-4635-8c43-35f3e2bba8c1";

function makePcm16Wav(values, channels, sampleRate = SAMPLE_RATE) {
  const frames = values.length / channels;
  assert.equal(Number.isInteger(frames), true);
  const bytes = new Uint8Array(values.length * 2);
  const view = new DataView(bytes.buffer);
  for (let index = 0; index < values.length; index += 1) {
    view.setInt16(index * 2, values[index], true);
  }
  return new Blob([makeWavHeader(channels, sampleRate, frames), bytes], {
    type: "audio/wav",
  });
}

function createFixture({ frames1 = 6, frames2 = 5 } = {}) {
  const knownTakes = new Map(TAKE_IDS.map((takeId, index) => [takeId, {
    takeId,
    manifestFilename: createSessionTakeFileNames(
      `2026-12-20T12-3${index}-56.789Z`, takeId,
    ).manifest,
    sampleRate: SAMPLE_RATE,
    frames: index === 0 ? frames1 : frames2,
  }]));
  const segments = [{
    takeId: TAKE_IDS[0], trackId: "guitar-1", timelineStartFrame: 0,
    sourceStartFrame: 0, frames: frames1,
  }];
  if (frames2 > 1) {
    segments.push({
      takeId: TAKE_IDS[1], trackId: "guitar-2", timelineStartFrame: 2,
      sourceStartFrame: 1, frames: Math.min(3, frames2 - 1),
    });
  } else {
    segments.push({
      takeId: TAKE_IDS[1], trackId: "guitar-2", timelineStartFrame: frames1,
      sourceStartFrame: 0, frames: frames2,
    });
  }
  const document = createSessionProjectDocument({
    sessionId: SESSION_ID,
    sampleRate: SAMPLE_RATE,
    takeIds: TAKE_IDS,
    segments,
  }, knownTakes);
  const makeTakeFiles = (blobs) => new Map(blobs.map(([takeId, processedBlob]) => [takeId, {
    manifestFilename: knownTakes.get(takeId).manifestFilename,
    processedBlob,
  }]));
  return { knownTakes, document, makeTakeFiles };
}

async function readStereoFrames(blob, frames) {
  const info = await inspectPcm16WavBlob(blob);
  assert.equal(info.channels, 2);
  const bytes = new Uint8Array(await blob.slice(44, 44 + frames * 4).arrayBuffer());
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  return Array.from({ length: frames }, (_, frame) => [
    view.getInt16(frame * 4, true),
    view.getInt16(frame * 4 + 2, true),
  ]);
}

test("mixes frame-aligned local tracks, source offsets, gaps, and a half-open range", async () => {
  const fixture = createFixture();
  const takeFiles = fixture.makeTakeFiles([
    [TAKE_IDS[0], makePcm16Wav([1000, 2000, 3000, 4000, 5000, 6000], 1)],
    [TAKE_IDS[1], makePcm16Wav([
      111, 111, 1000, -1000, 2000, -2000, 3000, -3000, 444, 444,
    ], 2)],
  ]);

  const mixed = await renderSessionMixWav({
    ...fixture,
    takeFiles,
    trackGains: { "guitar-1": 0.5, "guitar-2": 0.5 },
    startFrame: 1,
    endFrame: 5,
  });

  assert.equal(mixed.startFrame, 1);
  assert.equal(mixed.endFrame, 5);
  assert.equal(mixed.frames, 4);
  assert.equal(mixed.wavBytes, 44 + 4 * 4);
  assert.deepEqual(mixed.trackIds, ["guitar-1", "guitar-2"]);
  assert.deepEqual(mixed.appliedTrackGains, { "guitar-1": 0.5, "guitar-2": 0.5 });
  assert.deepEqual(await readStereoFrames(mixed.wav, 4), [
    [1000, 1000],
    [2000, 1000],
    [3000, 1000],
    [4000, 1000],
  ]);
  assert.equal(mixed.callbackDspPercent, 0);
  assert.equal(mixed.callbackAudioBufferBytes, 0);
  assert.equal(mixed.callbackEndpointConversions, 0);
});

test("keeps the mix sample-aligned across the fixed processing chunk boundary", async () => {
  const frames = 4097;
  const knownTakes = new Map(TAKE_IDS.map((takeId, index) => [takeId, {
    takeId,
    manifestFilename: createSessionTakeFileNames(
      `2026-12-20T12-3${index}-56.789Z`, takeId,
    ).manifest,
    sampleRate: SAMPLE_RATE,
    frames,
  }]));
  const document = createSessionProjectDocument({
    sessionId: SESSION_ID,
    sampleRate: SAMPLE_RATE,
    takeIds: TAKE_IDS,
    segments: TAKE_IDS.map((takeId, index) => ({
      takeId,
      trackId: index === 0 ? "guitar-1" : "guitar-2",
      timelineStartFrame: 0,
      sourceStartFrame: 0,
      frames,
    })),
  }, knownTakes);
  const takeFiles = new Map(TAKE_IDS.map((takeId, index) => [takeId, {
    manifestFilename: knownTakes.get(takeId).manifestFilename,
    processedBlob: makePcm16Wav(
      new Array(frames).fill(index === 0 ? 1000 : -500), 1,
    ),
  }]));

  const mixed = await renderSessionMixWav({
    document, knownTakes, takeFiles, startFrame: 0, endFrame: frames,
  });
  const output = await readStereoFrames(mixed.wav, frames);
  assert.equal(mixed.frames, frames);
  assert.equal(mixed.wavBytes, 44 + frames * 4);
  assert.deepEqual(output[4095], [250, 250]);
  assert.deepEqual(output[4096], [250, 250]);
});

test("defaults to unity for one active track and equal headroom for two", async () => {
  const fixture = createFixture();
  const takeFiles = fixture.makeTakeFiles([
    [TAKE_IDS[0], makePcm16Wav([12000, 12000, 12000, 12000, 12000, 12000], 1)],
    [TAKE_IDS[1], makePcm16Wav([30000, 30000, 30000, 30000, 30000], 1)],
  ]);

  const mixed = await renderSessionMixWav({
    ...fixture, takeFiles, startFrame: 0, endFrame: 6,
  });
  assert.deepEqual(mixed.appliedTrackGains, { "guitar-1": 0.5, "guitar-2": 0.5 });
  assert.deepEqual((await readStereoFrames(mixed.wav, 6))[0], [6000, 6000]);

  const singleTrackFixture = createFixture({ frames1: 6, frames2: 1 });
  const singleTrackDocument = createSessionProjectDocument({
    sessionId: SESSION_ID,
    sampleRate: SAMPLE_RATE,
    takeIds: TAKE_IDS,
    segments: [
      { takeId: TAKE_IDS[0], trackId: "guitar-1", timelineStartFrame: 0,
        sourceStartFrame: 0, frames: 6 },
      { takeId: TAKE_IDS[1], trackId: "guitar-2", timelineStartFrame: 6,
        sourceStartFrame: 0, frames: 1 },
    ],
  }, singleTrackFixture.knownTakes);
  const single = await renderSessionMixWav({
    ...singleTrackFixture,
    document: singleTrackDocument,
    takeFiles,
    startFrame: 0,
    endFrame: 2,
  });
  assert.deepEqual(single.trackIds, ["guitar-1"]);
  assert.deepEqual(single.appliedTrackGains, { "guitar-1": 1 });
  assert.deepEqual((await readStereoFrames(single.wav, 2))[0], [12000, 12000]);

  const zeroTrack = await renderSessionMixWav({
    ...fixture,
    takeFiles: fixture.makeTakeFiles([
      [TAKE_IDS[1], makePcm16Wav([30000, 30000, 30000, 30000, 30000], 1)],
    ]),
    trackGains: { "guitar-1": 0 },
    startFrame: 0,
    endFrame: 6,
  });
  assert.deepEqual(zeroTrack.trackIds, ["guitar-2"]);
  assert.deepEqual(zeroTrack.appliedTrackGains, { "guitar-1": 0, "guitar-2": 1 });
  assert.deepEqual((await readStereoFrames(zeroTrack.wav, 6)).slice(0, 3), [
    [0, 0], [0, 0], [30000, 30000],
  ]);
});

test("bounds gains, clips safely, and reports workspace and clipping", async () => {
  const fixture = createFixture();
  const takeFiles = fixture.makeTakeFiles([
    [TAKE_IDS[0], makePcm16Wav([30000, 30000, 30000, 30000, 30000, 30000], 1)],
    [TAKE_IDS[1], makePcm16Wav([30000, 30000, 30000, 30000, 30000], 1)],
  ]);
  const mixed = await renderSessionMixWav({
    ...fixture,
    takeFiles,
    trackGains: { "guitar-1": 1.5, "guitar-2": 1.5 },
    startFrame: 2,
    endFrame: 5,
  });
  assert.equal(mixed.clippedSamples, 6);
  assert.deepEqual(await readStereoFrames(mixed.wav, 3), [
    [32767, 32767], [32767, 32767], [32767, 32767],
  ]);
  assert.equal(
    SESSION_MIX_LIMITS.maximumPerBlockAudioWorkspaceBytes,
    65536,
  );

  await assert.rejects(renderSessionMixWav({
    ...fixture, takeFiles, trackGains: { "guitar-1": 2.1 },
    startFrame: 0, endFrame: 1,
  }), /gain/u);
  await assert.rejects(renderSessionMixWav({
    ...fixture, takeFiles, trackGains: { "guitar-1": Number.NaN },
    startFrame: 0, endFrame: 1,
  }), /gain/u);
  await assert.rejects(renderSessionMixWav({
    ...fixture, takeFiles, trackGains: { unknown: 0.5 },
    startFrame: 0, endFrame: 1,
  }), /track ID/u);
});

test("rejects a range with no contributing tracks and invalid local take metadata", async () => {
  const fixture = createFixture();
  const takeFiles = fixture.makeTakeFiles([
    [TAKE_IDS[0], makePcm16Wav([1, 2, 3, 4, 5, 6], 1)],
    [TAKE_IDS[1], makePcm16Wav([0, 0, 0, 0, 0], 1)],
  ]);
  const gappedDocument = createSessionProjectDocument({
    sessionId: SESSION_ID,
    sampleRate: SAMPLE_RATE,
    takeIds: TAKE_IDS,
    segments: [
      { takeId: TAKE_IDS[0], trackId: "guitar-1", timelineStartFrame: 0,
        sourceStartFrame: 0, frames: 1 },
      { takeId: TAKE_IDS[1], trackId: "guitar-2", timelineStartFrame: 5,
        sourceStartFrame: 0, frames: 1 },
    ],
  }, fixture.knownTakes);
  await assert.rejects(renderSessionMixWav({
    ...fixture, document: gappedDocument, takeFiles, startFrame: 2, endFrame: 4,
  }), /no timeline segments/u);
  await assert.rejects(renderSessionMixWav({
    ...fixture, takeFiles: new Map(), startFrame: 0, endFrame: 2,
  }), /missing processed WAV/u);
  await assert.rejects(renderSessionMixWav({
    ...fixture, takeFiles, startFrame: 0, endFrame: 0,
  }), /frame range/u);

  const wrongRate = fixture.makeTakeFiles([
    [TAKE_IDS[0], makePcm16Wav([1, 2, 3, 4, 5, 6], 1)],
    [TAKE_IDS[1], makePcm16Wav([0, 0, 0, 0, 0], 1, 44100)],
  ]);
  await assert.rejects(renderSessionMixWav({
    ...fixture, takeFiles: wrongRate, startFrame: 0, endFrame: 3,
  }), /sample rate/u);
});

function decodeFirstStereoPcm24Frames(bytes, frames) {
  const samples = new Int16Array(frames * 2);
  for (let index = 0; index < samples.length; index += 1) {
    const offset = index * 3;
    let sample = bytes[offset] | (bytes[offset + 1] << 8) | (bytes[offset + 2] << 16);
    if (sample & 0x800000) sample |= ~0xffffff;
    samples[index] = sample >> 8;
  }
  return samples;
}

const projectRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const guitarFixture = process.env.MULTIFX_GUITAR_FIXTURE ?? path.join(
  projectRoot,
  "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav",
);

test("mixes a local prerecorded Guitar-TECHS DI take with a distinct backing WAV lane", {
  skip: !existsSync(guitarFixture),
}, async () => {
  const handle = await open(guitarFixture, "r");
  const frameCount = 512;
  let guitarPcm;
  try {
    const prefix = Buffer.alloc(65536);
    const headerRead = await handle.read(prefix, 0, prefix.length, 0);
    assert.ok(headerRead.bytesRead >= 44);
    assert.equal(prefix.toString("ascii", 0, 4), "RIFF");
    assert.equal(prefix.toString("ascii", 8, 12), "WAVE");
    let channels;
    let sampleRate;
    let bits;
    let dataOffset;
    for (let offset = 12; offset + 8 <= headerRead.bytesRead;) {
      const tag = prefix.toString("ascii", offset, offset + 4);
      const chunkBytes = prefix.readUInt32LE(offset + 4);
      const chunkData = offset + 8;
      if (tag === "fmt ") {
        assert.equal(prefix.readUInt16LE(chunkData), 1);
        channels = prefix.readUInt16LE(chunkData + 2);
        sampleRate = prefix.readUInt32LE(chunkData + 4);
        bits = prefix.readUInt16LE(chunkData + 14);
      } else if (tag === "data") {
        dataOffset = chunkData;
        break;
      }
      offset = chunkData + chunkBytes + (chunkBytes & 1);
    }
    assert.equal(channels, 2);
    assert.equal(sampleRate, SAMPLE_RATE);
    assert.equal(bits, 24);
    assert.ok(Number.isSafeInteger(dataOffset));
    const pcm24 = Buffer.alloc(frameCount * channels * 3);
    const read = await handle.read(pcm24, 0, pcm24.length, dataOffset);
    assert.equal(read.bytesRead, pcm24.length);
    guitarPcm = decodeFirstStereoPcm24Frames(pcm24, frameCount);
  } finally {
    await handle.close();
  }

  const takeIds = TAKE_IDS;
  const knownTakes = new Map(takeIds.map((takeId, index) => [takeId, {
    takeId,
    manifestFilename: createSessionTakeFileNames(
      `2026-12-20T12-3${index}-56.789Z`, takeId,
    ).manifest,
    sampleRate: SAMPLE_RATE,
    frames: frameCount,
  }]));
  const backing = new Int16Array(frameCount);
  backing.fill(400);
  const backingBlob = makePcm16Wav([...backing], 1);
  const knownBackings = new Map([[BACKING_ID, {
    sourceId: BACKING_ID,
    fileName: "local-backing.wav",
    byteLength: backingBlob.size,
    sampleRate: SAMPLE_RATE,
    channels: 1,
    frames: frameCount,
  }]]);
  const document = createSessionProjectDocumentV2({
    sessionId: SESSION_ID,
    sampleRate: SAMPLE_RATE,
    takeIds: [takeIds[0]],
    segments: [{ takeId: takeIds[0], trackId: "guitar-1", timelineStartFrame: 0,
      sourceStartFrame: 0, frames: frameCount }],
    backingTrack: {
      sourceIds: [BACKING_ID],
      gain: 1,
      muted: false,
      segments: [{ sourceId: BACKING_ID, timelineStartFrame: 64,
        sourceStartFrame: 0, frames: frameCount - 64 }],
    },
  }, knownTakes, knownBackings);
  const takeFiles = new Map([[takeIds[0], {
    manifestFilename: knownTakes.get(takeIds[0]).manifestFilename,
    processedBlob: makePcm16Wav([...guitarPcm], 2),
  }]]);
  const backingFiles = new Map([[BACKING_ID, {
    fileName: "local-backing.wav",
    blob: backingBlob,
  }]]);
  const mixed = await renderSessionMixWav({
    document, knownTakes, knownBackings, takeFiles, backingFiles,
    startFrame: 0, endFrame: frameCount,
  });
  const frames = await readStereoFrames(mixed.wav, frameCount);
  assert.deepEqual(frames[0], [Math.round(guitarPcm[0] * 0.5), Math.round(guitarPcm[1] * 0.5)]);
  assert.deepEqual(frames[64], [
    Math.round(guitarPcm[128] * 0.5 + 200),
    Math.round(guitarPcm[129] * 0.5 + 200),
  ]);
  assert.equal(mixed.frames, frameCount);
});
