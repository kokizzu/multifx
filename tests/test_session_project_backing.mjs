import test from "node:test";
import assert from "node:assert/strict";

import { makeWavHeader, inspectPcm16WavBlob } from "../web/session_recorder_wav.mjs";
import { createSessionTakeFileNames } from "../web/session_recorder_manifest.mjs";
import {
  createSessionProjectDocument,
  createSessionProjectDocumentV2,
  parseSessionProjectDocument,
  serializeSessionProjectDocument,
  SESSION_PROJECT_LIMITS,
} from "../web/session_project_document.mjs";
import { renderSessionMixWav } from "../web/session_project_mix.mjs";

const SAMPLE_RATE = 48000;
const SESSION_ID = "0f28e51b-a7ca-4a87-972b-2bbf43679840";
const TAKE_ID = "4c9dc3f4-6b95-4fd8-8b0b-0c1d9b57c42e";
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

function makeFixture({ frames = 4, backingFrames = 3, backingGain = 0.5,
  backingMuted = false } = {}) {
  const takeManifest = createSessionTakeFileNames(
    "2026-12-21T12-34-56.789Z", TAKE_ID,
  ).manifest;
  const knownTakes = new Map([[TAKE_ID, {
    takeId: TAKE_ID,
    manifestFilename: takeManifest,
    sampleRate: SAMPLE_RATE,
    frames,
  }]]);
  const backingBlob = makePcm16Wav(
    Array.from({ length: backingFrames * 2 }, (_, index) =>
      index % 2 === 0 ? 1000 + Math.floor(index / 2) * 1000
        : -1000 - Math.floor(index / 2) * 1000),
    2,
  );
  const knownBackings = new Map([[BACKING_ID, {
    sourceId: BACKING_ID,
    fileName: "backing.wav",
    byteLength: backingBlob.size,
    sampleRate: SAMPLE_RATE,
    channels: 2,
    frames: backingFrames,
  }]]);
  const document = createSessionProjectDocumentV2({
    sessionId: SESSION_ID,
    sampleRate: SAMPLE_RATE,
    takeIds: [TAKE_ID],
    segments: [{ takeId: TAKE_ID, trackId: "guitar-1", timelineStartFrame: 0,
      sourceStartFrame: 0, frames }],
    backingTrack: {
      sourceIds: [BACKING_ID],
      gain: backingGain,
      muted: backingMuted,
      segments: [{ sourceId: BACKING_ID, timelineStartFrame: 1,
        sourceStartFrame: 0, frames: backingFrames }],
    },
  }, knownTakes, knownBackings);
  const takeFiles = new Map([[TAKE_ID, {
    manifestFilename: takeManifest,
    processedBlob: makePcm16Wav(Array.from({ length: frames * 2 }, (_, index) =>
      index % 2 === 0 ? 10000 : -10000), 2),
  }]]);
  const backingFiles = new Map([[BACKING_ID, {
    fileName: "backing.wav",
    blob: backingBlob,
  }]]);
  return { knownTakes, knownBackings, document, takeFiles, backingFiles };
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

test("v2 session documents round-trip a separate bounded backing lane and settings", () => {
  const fixture = makeFixture();
  const serialized = serializeSessionProjectDocument(
    fixture.document, fixture.knownTakes, fixture.knownBackings,
  );
  const parsed = parseSessionProjectDocument(
    serialized, fixture.knownTakes, fixture.knownBackings,
  );

  assert.deepEqual(parsed, fixture.document);
  assert.equal(parsed.schema_version, 2);
  assert.equal(parsed.backing_track.gain, 0.5);
  assert.equal(parsed.backing_track.muted, false);
  assert.equal(parsed.duration_frames, 4);
  assert.deepEqual(parsed.backing_track.sources, [{
    source_id: BACKING_ID,
    file_name: "backing.wav",
    byte_length: fixture.knownBackings.get(BACKING_ID).byteLength,
    sample_rate_hz: SAMPLE_RATE,
    channels: 2,
    frames: 3,
  }]);
  assert.equal(Object.isFrozen(parsed.backing_track), true);
  assert.equal(Object.isFrozen(parsed.backing_track.sources), true);
  assert.equal(Object.isFrozen(parsed.backing_track.segments), true);
});

test("keeps version-one session documents unchanged and accepts v2 migration inputs", () => {
  const legacy = createSessionProjectDocument({
    sessionId: SESSION_ID,
    sampleRate: SAMPLE_RATE,
    takeIds: [TAKE_ID],
    segments: [{ takeId: TAKE_ID, trackId: "guitar-1", timelineStartFrame: 0,
      sourceStartFrame: 0, frames: 4 }],
  }, new Map([[TAKE_ID, {
    takeId: TAKE_ID,
    manifestFilename: createSessionTakeFileNames(
      "2026-12-21T12-34-56.789Z", TAKE_ID,
    ).manifest,
    sampleRate: SAMPLE_RATE,
    frames: 4,
  }]]));
  const parsed = parseSessionProjectDocument(JSON.stringify(legacy), new Map([[TAKE_ID, {
    takeId: TAKE_ID,
    manifestFilename: legacy.takes[0].manifest_filename,
    sampleRate: SAMPLE_RATE,
    frames: 4,
  }]]));

  assert.equal(parsed.schema_version, 1);
  assert.deepEqual(parsed, legacy);
  assert.equal(Object.hasOwn(parsed, "backing_track"), false);
});

test("mixes local take data with an independent backing WAV lane", async () => {
  const fixture = makeFixture();
  const mixed = await renderSessionMixWav({
    ...fixture,
    startFrame: 0,
    endFrame: fixture.document.duration_frames,
  });
  const output = await readStereoFrames(mixed.wav, 4);

  assert.deepEqual(mixed.trackIds, ["guitar-1", "backing"]);
  assert.deepEqual(mixed.appliedTrackGains, { "guitar-1": 0.5, backing: 0.25 });
  assert.deepEqual(output, [
    [5000, -5000],
    [5250, -5250],
    [5500, -5500],
    [5750, -5750],
  ]);
  assert.equal(mixed.callbackDspPercent, 0);
  assert.equal(mixed.callbackAudioBufferBytes, 0);
  assert.equal(mixed.callbackEndpointConversions, 0);
});

test("backing mute removes its contribution and does not attenuate the guitar lane", async () => {
  const fixture = makeFixture({ backingMuted: true });
  const mixed = await renderSessionMixWav({
    ...fixture,
    startFrame: 0,
    endFrame: fixture.document.duration_frames,
  });

  assert.deepEqual(mixed.trackIds, ["guitar-1"]);
  assert.deepEqual(mixed.appliedTrackGains, { "guitar-1": 1, backing: 0 });
  assert.deepEqual(await readStereoFrames(mixed.wav, 4), [
    [10000, -10000], [10000, -10000], [10000, -10000], [10000, -10000],
  ]);
});

test("zero backing gain leaves guitar at unity and does not read the backing file", async () => {
  const fixture = makeFixture({ backingGain: 0 });
  fixture.backingFiles = new Map();
  const mixed = await renderSessionMixWav({
    ...fixture,
    startFrame: 0,
    endFrame: fixture.document.duration_frames,
  });

  assert.deepEqual(mixed.trackIds, ["guitar-1"]);
  assert.deepEqual(mixed.appliedTrackGains, { "guitar-1": 1, backing: 0 });
  assert.deepEqual(await readStereoFrames(mixed.wav, 4), [
    [10000, -10000], [10000, -10000], [10000, -10000], [10000, -10000],
  ]);
});

test("an explicit zero backing override leaves guitar at unity without a backing read", async () => {
  const fixture = makeFixture();
  fixture.backingFiles = new Map();
  const mixed = await renderSessionMixWav({
    ...fixture,
    trackGains: { backing: 0 },
    startFrame: 0,
    endFrame: fixture.document.duration_frames,
  });

  assert.deepEqual(mixed.trackIds, ["guitar-1"]);
  assert.deepEqual(mixed.appliedTrackGains, { "guitar-1": 1, backing: 0 });
  assert.deepEqual(await readStereoFrames(mixed.wav, 4), [
    [10000, -10000], [10000, -10000], [10000, -10000], [10000, -10000],
  ]);
});

test("allows backing overlap with guitar lanes but rejects overlap within backing", () => {
  const fixture = makeFixture();
  assert.equal(fixture.document.backing_track.segments[0].timeline_start_frame, 1);
  const invalid = structuredClone(fixture.document);
  invalid.backing_track.segments.push({
    source_id: BACKING_ID,
    timeline_start_frame: 2,
    source_start_frame: 0,
    frames: 1,
  });
  assert.throws(() => serializeSessionProjectDocument(
    invalid, fixture.knownTakes, fixture.knownBackings,
  ), /nonoverlapping within the backing lane/u);
});

test("rejects unverified backing sources, paths, mismatched metadata, and invalid controls", () => {
  const fixture = makeFixture();
  const unknown = structuredClone(fixture.document);
  unknown.backing_track.segments[0].source_id = "935c3c7e-17b4-4c93-92fd-0cbcc16173f1";
  assert.throws(() => serializeSessionProjectDocument(
    unknown, fixture.knownTakes, fixture.knownBackings,
  ), /unknown backing source/u);

  const unsafeName = structuredClone(fixture.document);
  unsafeName.backing_track.sources[0].file_name = "../backing.wav";
  assert.throws(() => serializeSessionProjectDocument(
    unsafeName, fixture.knownTakes, fixture.knownBackings,
  ), /basename/u);

  const invalidGain = structuredClone(fixture.document);
  invalidGain.backing_track.gain = 2.01;
  assert.throws(() => serializeSessionProjectDocument(
    invalidGain, fixture.knownTakes, fixture.knownBackings,
  ), /gain/u);

  const wrongRateIndex = new Map(fixture.knownBackings);
  wrongRateIndex.set(BACKING_ID, {
    ...wrongRateIndex.get(BACKING_ID), sampleRate: 44100,
  });
  assert.throws(() => serializeSessionProjectDocument(
    fixture.document, fixture.knownTakes, wrongRateIndex,
  ), /sample rate/u);
});

test("enforces per-file, aggregate, source-count, and segment bounds", () => {
  assert.equal(SESSION_PROJECT_LIMITS.maximumBackingSources, 8);
  assert.equal(SESSION_PROJECT_LIMITS.maximumBackingSourceBytes, 128 * 1024 * 1024);
  assert.equal(SESSION_PROJECT_LIMITS.maximumBackingTotalBytes, 512 * 1024 * 1024);

  const fixture = makeFixture();
  const tooManySources = structuredClone(fixture.document);
  tooManySources.backing_track.sources = Array.from({ length: 9 }, (_, index) => ({
    source_id: `00000000-0000-4000-8000-${String(index + 1).padStart(12, "0")}`,
    file_name: `backing-${index}.wav`,
    byte_length: 46,
    sample_rate_hz: SAMPLE_RATE,
    channels: 1,
    frames: 1,
  }));
  assert.throws(() => serializeSessionProjectDocument(
    tooManySources, fixture.knownTakes, fixture.knownBackings,
  ), /at most 8 backing WAV sources/u);

  const oversizedBacking = new Map(fixture.knownBackings);
  oversizedBacking.set(BACKING_ID, {
    ...oversizedBacking.get(BACKING_ID),
    byteLength: SESSION_PROJECT_LIMITS.maximumBackingSourceBytes + 1,
  });
  assert.throws(() => serializeSessionProjectDocument(
    fixture.document, fixture.knownTakes, oversizedBacking,
  ), /Known backing WAV byte length/u);

  const sourceIds = Array.from({ length: 5 }, (_, index) =>
    `00000000-0000-4000-8000-${String(index + 1).padStart(12, "0")}`);
  const largeBackings = new Map(sourceIds.map((sourceId, index) => [sourceId, {
    sourceId,
    fileName: `large-${index}.wav`,
    byteLength: SESSION_PROJECT_LIMITS.maximumBackingSourceBytes,
    sampleRate: SAMPLE_RATE,
    channels: 1,
    frames: 1,
  }]));
  assert.throws(() => createSessionProjectDocumentV2({
    sessionId: SESSION_ID,
    sampleRate: SAMPLE_RATE,
    takeIds: [TAKE_ID],
    segments: [{ takeId: TAKE_ID, trackId: "guitar-1", timelineStartFrame: 0,
      sourceStartFrame: 0, frames: 4 }],
    backingTrack: {
      sourceIds,
      gain: 1,
      muted: false,
      segments: sourceIds.map((sourceId, index) => ({
        sourceId,
        timelineStartFrame: index,
        sourceStartFrame: 0,
        frames: 1,
      })),
    },
  }, fixture.knownTakes, largeBackings), /aggregate local-file limit/u);
});

test("rejects a backing attachment whose file name, size, or WAV metadata changed", async () => {
  const fixture = makeFixture();
  const wrongName = new Map(fixture.backingFiles);
  wrongName.set(BACKING_ID, {
    fileName: "other.wav",
    blob: fixture.backingFiles.get(BACKING_ID).blob,
  });
  await assert.rejects(renderSessionMixWav({
    ...fixture, backingFiles: wrongName, startFrame: 0, endFrame: 4,
  }), /does not match/u);

  const wrongAudio = new Map(fixture.backingFiles);
  wrongAudio.set(BACKING_ID, {
    fileName: "backing.wav",
    blob: makePcm16Wav([1, 2, 3, 4], 1, 44100),
  });
  await assert.rejects(renderSessionMixWav({
    ...fixture, backingFiles: wrongAudio, startFrame: 0, endFrame: 4,
  }), /does not match/u);
});

test("mixes backing samples across the fixed 4096-frame render boundary", async () => {
  const frames = 4098;
  const fixture = makeFixture({ frames, backingFrames: frames, backingGain: 1 });
  const longBacking = makePcm16Wav(new Array(frames * 2).fill(300), 2);
  const knownBackings = new Map([[BACKING_ID, {
    ...fixture.knownBackings.get(BACKING_ID),
    byteLength: longBacking.size,
    frames,
  }]]);
  const document = createSessionProjectDocumentV2({
    sessionId: SESSION_ID,
    sampleRate: SAMPLE_RATE,
    takeIds: [TAKE_ID],
    segments: [{ takeId: TAKE_ID, trackId: "guitar-1", timelineStartFrame: 0,
      sourceStartFrame: 0, frames }],
    backingTrack: {
      sourceIds: [BACKING_ID], gain: 1, muted: false,
      segments: [{ sourceId: BACKING_ID, timelineStartFrame: 0,
        sourceStartFrame: 0, frames }],
    },
  }, fixture.knownTakes, knownBackings);
  const takeFiles = new Map([[TAKE_ID, {
    manifestFilename: fixture.knownTakes.get(TAKE_ID).manifestFilename,
    processedBlob: makePcm16Wav(new Array(frames * 2).fill(1000), 2),
  }]]);
  const mixed = await renderSessionMixWav({
    document,
    knownTakes: fixture.knownTakes,
    knownBackings,
    takeFiles,
    backingFiles: new Map([[BACKING_ID, { fileName: "backing.wav", blob: longBacking }]]),
    startFrame: 0,
    endFrame: frames,
  });
  const samples = await readStereoFrames(mixed.wav, frames);

  assert.equal(samples[4095][0], 650);
  assert.equal(samples[4096][0], 650);
  assert.equal(samples[4097][0], 650);
});
