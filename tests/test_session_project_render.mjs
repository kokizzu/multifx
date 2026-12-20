import test from "node:test";
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { open } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { makeWavHeader, inspectPcm16WavBlob } from "../web/session_recorder_wav.mjs";
import {
  createSessionProjectDocument,
} from "../web/session_project_document.mjs";
import {
  renderSessionTrackWav,
  SESSION_RENDER_LIMITS,
} from "../web/session_project_render.mjs";
import { createSessionTakeFileNames } from "../web/session_recorder_manifest.mjs";

const SAMPLE_RATE = 48000;
const sessionId = "0f28e51b-a7ca-4a87-972b-2bbf43679840";
const takeIds = [
  "4c9dc3f4-6b95-4fd8-8b0b-0c1d9b57c42e",
  "935c3c7e-17b4-4c93-92fd-0cbcc16173f1",
  "af2c44e5-c1aa-4635-8c43-35f3e2bba8c1",
  "bfbf97df-d4ea-4c5e-bc81-66d88342af49",
];

function makePcm16Wav(values, channels, sampleRate = SAMPLE_RATE) {
  const frames = values.length / channels;
  assert.equal(Number.isInteger(frames), true);
  const data = new Uint8Array(values.length * 2);
  const view = new DataView(data.buffer);
  for (let index = 0; index < values.length; index += 1) {
    view.setInt16(index * 2, values[index], true);
  }
  return new Blob([makeWavHeader(channels, sampleRate, frames), data], {
    type: "audio/wav",
  });
}

function createKnownTakes(frames = 8) {
  return new Map(takeIds.map((takeId, index) => [takeId, {
    takeId,
    manifestFilename: createSessionTakeFileNames(
      `2026-12-20T12-3${index}-56.789Z`, takeId,
    ).manifest,
    sampleRate: SAMPLE_RATE,
    frames,
  }]));
}

function createTakeFiles(knownTakes, blobs) {
  return new Map([...blobs].map(([takeId, processedBlob]) => [takeId, {
    manifestFilename: knownTakes.get(takeId).manifestFilename,
    processedBlob,
  }]));
}

function createSession(knownTakes) {
  return createSessionProjectDocument({
    sessionId,
    sampleRate: SAMPLE_RATE,
    takeIds,
    segments: [
      { takeId: takeIds[0], trackId: "guitar-1", timelineStartFrame: 0,
        sourceStartFrame: 1, frames: 4 },
      { takeId: takeIds[1], trackId: "guitar-1", timelineStartFrame: 6,
        sourceStartFrame: 2, frames: 3 },
      { takeId: takeIds[2], trackId: "guitar-2", timelineStartFrame: 2,
        sourceStartFrame: 0, frames: 3 },
      { takeId: takeIds[3], trackId: "guitar-2", timelineStartFrame: 10,
        sourceStartFrame: 0, frames: 1 },
    ],
  }, knownTakes);
}

async function readStereoPcm16Frames(blob, frames) {
  const info = await inspectPcm16WavBlob(blob);
  assert.equal(info.channels, 2);
  const bytes = new Uint8Array(await blob.slice(44, 44 + frames * 4).arrayBuffer());
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  return Array.from({ length: frames }, (_, frame) => [
    view.getInt16(frame * 4, true),
    view.getInt16(frame * 4 + 2, true),
  ]);
}

test("renders split mono/stereo punch segments with silent gaps on one selected track", async () => {
  const knownTakes = createKnownTakes();
  const document = createSession(knownTakes);
  const takeFiles = createTakeFiles(knownTakes, new Map([
    [takeIds[0], makePcm16Wav([100, 200, 300, 400, 500, 600, 700, 800], 1)],
    [takeIds[1], makePcm16Wav([
      0, 1, 10, 11, 20, 21, 30, 31, 40, 41, 50, 51, 60, 61, 70, 71,
    ], 2)],
  ]));

  const rendered = await renderSessionTrackWav({
    document,
    knownTakes,
    takeFiles,
    trackId: "guitar-1",
    startFrame: 0,
    endFrame: 11,
  });

  assert.equal(rendered.trackId, "guitar-1");
  assert.equal(rendered.channels, 2);
  assert.equal(rendered.startFrame, 0);
  assert.equal(rendered.endFrame, 11);
  assert.equal(rendered.wavBytes, 44 + 11 * 4);
  assert.deepEqual(await readStereoPcm16Frames(rendered.wav, 11), [
    [200, 200], [300, 300], [400, 400], [500, 500],
    [0, 0], [0, 0], [20, 21], [30, 31], [40, 41], [0, 0], [0, 0],
  ]);
});

test("renders another track and a nonzero half-open timeline range independently", async () => {
  const knownTakes = createKnownTakes();
  const document = createSession(knownTakes);
  const takeFiles = createTakeFiles(knownTakes, new Map([
    [takeIds[2], makePcm16Wav([-100, -200, -300, -400, -500, -600, -700, -800], 1)],
    [takeIds[3], makePcm16Wav([900, 800, 700, 600, 500, 400, 300, 200], 1)],
  ]));

  const rendered = await renderSessionTrackWav({
    document,
    knownTakes,
    takeFiles,
    trackId: "guitar-2",
    startFrame: 1,
    endFrame: 11,
  });

  assert.deepEqual(await readStereoPcm16Frames(rendered.wav, 10), [
    [0, 0], [-100, -100], [-200, -200], [-300, -300],
    [0, 0], [0, 0], [0, 0], [0, 0], [0, 0], [900, 900],
  ]);
});

test("preserves segment samples across the fixed render-chunk boundary", async () => {
  const frames = SESSION_RENDER_LIMITS.chunkFrames + 17;
  const knownTakes = new Map([[takeIds[0], {
    takeId: takeIds[0],
    manifestFilename: createSessionTakeFileNames(
      "2026-12-20T12-30-56.789Z", takeIds[0],
    ).manifest,
    sampleRate: SAMPLE_RATE,
    frames,
  }]]);
  const values = Array.from({ length: frames }, (_, frame) => frame - 2048);
  const document = createSessionProjectDocument({
    sessionId,
    sampleRate: SAMPLE_RATE,
    takeIds: [takeIds[0]],
    segments: [{ takeId: takeIds[0], trackId: "guitar-1",
      timelineStartFrame: 0, sourceStartFrame: 0, frames }],
  }, knownTakes);
  const takeFiles = createTakeFiles(knownTakes, new Map([
    [takeIds[0], makePcm16Wav(values, 1)],
  ]));

  const rendered = await renderSessionTrackWav({
    document, knownTakes, takeFiles, trackId: "guitar-1",
    startFrame: 0, endFrame: frames,
  });
  const samples = await readStereoPcm16Frames(rendered.wav, frames);
  for (const frame of [0, 1, 4095, 4096, 4097, frames - 1]) {
    assert.deepEqual(samples[frame], [values[frame], values[frame]]);
  }
  assert.equal(SESSION_RENDER_LIMITS.maximumPerBlockAudioWorkspaceBytes, 32768);
});

test("rejects invalid ranges, absent tracks, missing audio, and audio metadata mismatches", async () => {
  const knownTakes = createKnownTakes();
  const document = createSession(knownTakes);
  const mono = makePcm16Wav([100, 200, 300, 400, 500, 600, 700, 800], 1);
  const takeFiles = createTakeFiles(knownTakes, new Map([[takeIds[0], mono]]));
  const base = { document, knownTakes, takeFiles, trackId: "guitar-1" };

  await assert.rejects(renderSessionTrackWav({ ...base, trackId: "backing-1",
    startFrame: 0, endFrame: 1 }), /track ID/u);
  await assert.rejects(renderSessionTrackWav({ ...base, startFrame: 0, endFrame: 0 }),
    /frame range/u);
  await assert.rejects(renderSessionTrackWav({ ...base, startFrame: 0, endFrame: 12 }),
    /frame range/u);
  await assert.rejects(renderSessionTrackWav({ ...base, startFrame: 0,
    endFrame: SAMPLE_RATE * SESSION_RENDER_LIMITS.maximumExportSeconds + 1 }),
  /duration limit/u);
  await assert.rejects(renderSessionTrackWav({
    ...base, takeFiles: new Map(), startFrame: 0, endFrame: 1,
  }), /missing processed WAV/u);
  await assert.rejects(renderSessionTrackWav({
    ...base, takeFiles: new Map([[takeIds[0], null]]),
    startFrame: 0, endFrame: 1,
  }), /missing processed WAV/u);

  const singleTrackDocument = createSessionProjectDocument({
    sessionId,
    sampleRate: SAMPLE_RATE,
    takeIds: [takeIds[0]],
    segments: [{ takeId: takeIds[0], trackId: "guitar-1",
      timelineStartFrame: 0, sourceStartFrame: 0, frames: 4 }],
  }, knownTakes);
  await assert.rejects(renderSessionTrackWav({
    ...base, document: singleTrackDocument, trackId: "guitar-2",
    startFrame: 0, endFrame: 1,
  }), /contains no timeline segments/u);

  const shortTake = createTakeFiles(knownTakes, new Map([
    [takeIds[0], makePcm16Wav([1, 2, 3, 4, 5, 6], 1)],
  ]));
  await assert.rejects(renderSessionTrackWav({ ...base, takeFiles: shortTake,
    startFrame: 0, endFrame: 1 }), /frame metadata/u);

  const wrongRate = createTakeFiles(knownTakes, new Map([[takeIds[0], makePcm16Wav(
    [100, 200, 300, 400, 500, 600, 700, 800], 1, 44100,
  )]]));
  await assert.rejects(renderSessionTrackWav({ ...base, takeFiles: wrongRate,
    startFrame: 0, endFrame: 1 }), /sample rate/u);

  const wrongManifest = createTakeFiles(knownTakes, new Map([[takeIds[0], mono]]));
  wrongManifest.get(takeIds[0]).manifestFilename =
    knownTakes.get(takeIds[1]).manifestFilename;
  await assert.rejects(renderSessionTrackWav({ ...base, takeFiles: wrongManifest,
    startFrame: 0, endFrame: 1 }), /manifest does not match/u);
});

const projectRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const guitarFixture = process.env.MULTIFX_GUITAR_FIXTURE ?? path.join(
  projectRoot,
  "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav",
);

test("reconstructs samples from the local prerecorded Guitar-TECHS DI fixture", {
  skip: !existsSync(guitarFixture),
}, async () => {
  const handle = await open(guitarFixture, "r");
  let pcm16Data;
  let frames;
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
    let dataBytes;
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
        dataBytes = chunkBytes;
        break;
      }
      offset = chunkData + chunkBytes + (chunkBytes & 1);
    }
    assert.equal(channels, 2);
    assert.equal(sampleRate, SAMPLE_RATE);
    assert.equal(bits, 24);
    assert.ok(Number.isSafeInteger(dataOffset));
    assert.ok(dataBytes >= 2048 * channels * 3);

    frames = 2048;
    const pcm24 = Buffer.alloc(frames * channels * 3);
    const read = await handle.read(pcm24, 0, pcm24.length, dataOffset);
    assert.equal(read.bytesRead, pcm24.length);
    pcm16Data = new Uint8Array(frames * channels * 2);
    const output = new DataView(pcm16Data.buffer);
    for (let index = 0; index < frames * channels; index += 1) {
      const offset = index * 3;
      let sample = pcm24[offset] | (pcm24[offset + 1] << 8) | (pcm24[offset + 2] << 16);
      if (sample & 0x800000) sample |= ~0xffffff;
      output.setInt16(index * 2, sample >> 8, true);
    }
  } finally {
    await handle.close();
  }

  const knownTakes = new Map([[takeIds[0], {
    takeId: takeIds[0],
    manifestFilename: createSessionTakeFileNames(
      "2026-12-20T12-30-56.789Z", takeIds[0],
    ).manifest,
    sampleRate: SAMPLE_RATE,
    frames,
  }]]);
  const document = createSessionProjectDocument({
    sessionId,
    sampleRate: SAMPLE_RATE,
    takeIds: [takeIds[0]],
    segments: [{ takeId: takeIds[0], trackId: "guitar-1",
      timelineStartFrame: 0, sourceStartFrame: 0, frames }],
  }, knownTakes);
  const takeFiles = createTakeFiles(knownTakes, new Map([[takeIds[0], new Blob([
    makeWavHeader(2, SAMPLE_RATE, frames), pcm16Data,
  ], { type: "audio/wav" })]]));
  const rendered = await renderSessionTrackWav({
    document, knownTakes, takeFiles, trackId: "guitar-1",
    startFrame: 0, endFrame: frames,
  });
  const renderedSamples = new Uint8Array(
    await rendered.wav.slice(44).arrayBuffer(),
  );
  assert.deepEqual(renderedSamples, pcm16Data);
});
