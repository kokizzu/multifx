import test from "node:test";
import assert from "node:assert/strict";

import {
  createSessionProjectFromTake,
  parseSessionProjectFrameRange,
  renderCurrentSessionProjectWav,
  renderSessionProjectWav,
} from "../web/session_project_editor.mjs";
import { createSessionProjectDocumentV2 } from "../web/session_project_document.mjs";
import {
  createSessionProjectEditorLocalizer,
} from "../web/session_project_editor_localization.mjs";
import {
  createSessionTakeFileNames,
  createSessionTakeManifest,
  restoreSessionTakeFiles,
} from "../web/session_recorder_manifest.mjs";
import {
  completeSessionToneSnapshot,
  createSessionToneSnapshot,
} from "../web/session_tone_snapshot.mjs";
import { encodePcm16Samples, makeWavHeader } from "../web/session_recorder_wav.mjs";

const SESSION_ID = "0f28e51b-a7ca-4a87-972b-2bbf43679840";
const TAKE_ID = "4c9dc3f4-6b95-4fd8-8b0b-0c1d9b57c42e";
const SAMPLE_RATE = 48_000;
const FRAMES = 4;

test("session editor localization prefers saved language and safely falls back to English", () => {
  const values = new Map();
  const storage = {
    getItem: (key) => values.get(key) ?? null,
    setItem: (key, value) => values.set(key, value),
  };
  const localizer = createSessionProjectEditorLocalizer({
    storage,
    systemLanguages: ["id-ID", "en-US"],
  });

  assert.equal(localizer.current, "id");
  assert.equal(localizer.get("page.heading"), "Editor sesi lokal");
  assert.equal(localizer.select("en"), true);
  assert.equal(values.get("multifx.locale.selected.v1"), "en");
  assert.equal(localizer.current, "en");
  assert.equal(localizer.get("page.heading"), "Local session editor");
  assert.equal(localizer.select("fr"), false);
  assert.equal(localizer.current, "en");
  assert.equal(localizer.translate("An unknown editor message."),
    "An unknown editor message.");
});

test("session editor translates validation and status messages with English fallback", () => {
  const localizer = createSessionProjectEditorLocalizer({
    systemLanguages: ["id"],
  });

  assert.equal(localizer.translate("Start must be a nonnegative integer frame."),
    "Frame awal harus berupa bilangan bulat nonnegatif.");
  assert.equal(localizer.translate("Validated one 48000 Hz take · 4 frames."),
    "Satu rekaman 48000 Hz tervalidasi · 4 frame.");
  assert.equal(localizer.translate("Edit is still unsaved: End must be a nonnegative integer frame."),
    "Perubahan belum tersimpan: Frame akhir harus berupa bilangan bulat nonnegatif.");
  assert.equal(localizer.select("en"), true);
  assert.equal(localizer.translate("End must be a nonnegative integer frame."),
    "End must be a nonnegative integer frame.");
});

function namedBlob(blob, name) {
  Object.defineProperty(blob, "name", { value: name, configurable: true });
  return blob;
}

function makeWav(values, channels) {
  return new Blob([
    makeWavHeader(channels, SAMPLE_RATE, FRAMES),
    encodePcm16Samples(Float32Array.from(values)),
  ], { type: "audio/wav" });
}

async function makeValidatedTake() {
  const names = createSessionTakeFileNames("2026-12-21T12-34-56.789Z", TAKE_ID);
  const recording = {
    frames: FRAMES,
    sampleRate: SAMPLE_RATE,
    dryChannels: 1,
    channels: 2,
    droppedFrames: 0,
  };
  const toneText = completeSessionToneSnapshot(createSessionToneSnapshot({
    takeId: TAKE_ID,
    capturedAt: "2026-12-21T12:30:00.000Z",
    sampleRate: SAMPLE_RATE,
    dryChannels: 1,
    processedChannels: 2,
    scene: { name: "Editor test", enabled: [true, false], outputDsp: {} },
  }), recording);
  const manifest = createSessionTakeManifest({
    takeId: TAKE_ID,
    files: {
      dryWav: names.dryWav,
      processedWav: names.processedWav,
      toneSnapshot: names.toneSnapshot,
    },
    recording,
    toneSnapshotText: toneText,
  });
  return restoreSessionTakeFiles([
    namedBlob(new Blob([manifest.manifestText]), names.manifest),
    namedBlob(makeWav([0.01, -0.02, 0.03, -0.04], 1), names.dryWav),
    namedBlob(makeWav([0.01, -0.01, 0.02, -0.02, 0.03, -0.03, 0.04, -0.04], 2),
      names.processedWav),
    namedBlob(new Blob([toneText]), names.toneSnapshot),
  ]);
}

async function makeNativeValidatedTake() {
  const names = createSessionTakeFileNames("2026-12-21T12-34-57.789Z", TAKE_ID);
  const recording = {
    frames: FRAMES,
    sampleRate: SAMPLE_RATE,
    dryChannels: 1,
    channels: 2,
    droppedFrames: 0,
  };
  const manifest = createSessionTakeManifest({
    takeId: TAKE_ID,
    files: {
      dryWav: names.dryWav,
      processedWav: names.processedWav,
      toneSnapshot: null,
    },
    recording,
    toneSnapshotText: null,
  });
  return restoreSessionTakeFiles([
    namedBlob(new Blob([manifest.manifestText]), manifest.manifestFilename),
    namedBlob(makeWav([0.01, -0.02, 0.03, -0.04], 1), names.dryWav),
    namedBlob(makeWav([0.01, -0.01, 0.02, -0.02, 0.03, -0.03, 0.04, -0.04], 2),
      names.processedWav),
  ]);
}

test("validated take creates a full-range guitar-1 project with its four attachments", async () => {
  const take = await makeValidatedTake();
  const project = createSessionProjectFromTake(take, SESSION_ID);

  assert.equal(project.document.session_id, SESSION_ID);
  assert.equal(project.document.sample_rate_hz, SAMPLE_RATE);
  assert.deepEqual(project.document.segments, [{
    take_id: TAKE_ID,
    track_id: "guitar-1",
    timeline_start_frame: 0,
    source_start_frame: 0,
    frames: FRAMES,
  }]);
  assert.equal(project.takeFiles.length, 1);
  assert.equal(project.takeFiles[0].takeId, TAKE_ID);
  assert.strictEqual(project.takeFiles[0].processedBlob, take.processedBlob);
  assert.deepEqual(project.backingFiles, []);
});

test("native take without tone metadata creates a full-range project with honest omission", async () => {
  const take = await makeNativeValidatedTake();
  const project = createSessionProjectFromTake(take, SESSION_ID);

  assert.equal(project.document.session_id, SESSION_ID);
  assert.deepEqual(project.document.segments, [{
    take_id: TAKE_ID,
    track_id: "guitar-1",
    timeline_start_frame: 0,
    source_start_frame: 0,
    frames: FRAMES,
  }]);
  assert.equal(project.takeFiles.length, 1);
  assert.strictEqual(project.takeFiles[0].toneBlob, null);
  assert.strictEqual(project.takeFiles[0].processedBlob, take.processedBlob);
});

test("frame range parser uses ordered half-open integer frames within the session", () => {
  assert.deepEqual(parseSessionProjectFrameRange("1", "3", FRAMES), {
    startFrame: 1,
    endFrame: 3,
  });
  assert.throws(() => parseSessionProjectFrameRange("3", "2", FRAMES), /after/);
  assert.throws(() => parseSessionProjectFrameRange("0.5", "2", FRAMES), /integer/);
  assert.throws(() => parseSessionProjectFrameRange("0", "5", FRAMES), /duration/);
  assert.throws(() => parseSessionProjectFrameRange("", "2", FRAMES), /integer/);
});

test("project creation rejects a take that did not pass the manifest importer", () => {
  assert.throws(() => createSessionProjectFromTake({ takeId: TAKE_ID }, SESSION_ID));
});

test("project export rejects a revision change during offline rendering", async () => {
  const loaded = { document: { session_id: SESSION_ID }, updatedAt: 1 };
  let storedUpdatedAt = loaded.updatedAt;
  let finishRender;
  let renderStarted;
  const started = new Promise((resolve) => { renderStarted = resolve; });
  const renderGate = new Promise((resolve) => { finishRender = resolve; });
  let renderCalls = 0;
  const pending = renderCurrentSessionProjectWav({
    store: { load: async () => ({ updatedAt: storedUpdatedAt }) },
    loaded,
    range: { startFrame: 0, endFrame: 1 },
    render: async () => {
      renderCalls += 1;
      renderStarted();
      await renderGate;
      return { wav: new Blob(["rendered"]) };
    },
  });
  await started;
  storedUpdatedAt = 2;
  finishRender();
  await assert.rejects(pending, (error) =>
    error.code === "SESSION_PROJECT_REVISION_CHANGED" && /changed since it was loaded/u.test(
      error.message,
    ));
  assert.equal(renderCalls, 1, "The renderer should run once before the post-render check.");
});

test("project export mixes attached guitar and backing lanes over a bounded frame range", async () => {
  const take = await makeValidatedTake();
  const backingId = "05a1e8ea-6f23-4f5a-8c34-739b0a39a950";
  const backingBlob = makeWav([0.01, -0.01, 0.012, -0.012], 1);
  const knownTakes = new Map([[TAKE_ID, {
    takeId: TAKE_ID,
    manifestFilename: take.manifestBlob.name,
    sampleRate: SAMPLE_RATE,
    frames: FRAMES,
  }]]);
  const knownBackings = new Map([[backingId, {
    sourceId: backingId,
    fileName: "editor-export-backing.wav",
    byteLength: backingBlob.size,
    sampleRate: SAMPLE_RATE,
    channels: 1,
    frames: FRAMES,
  }]]);
  const document = createSessionProjectDocumentV2({
    sessionId: SESSION_ID,
    sampleRate: SAMPLE_RATE,
    takeIds: [TAKE_ID],
    segments: [
      { takeId: TAKE_ID, trackId: "guitar-1", timelineStartFrame: 0,
        sourceStartFrame: 0, frames: FRAMES },
      { takeId: TAKE_ID, trackId: "guitar-2", timelineStartFrame: 0,
        sourceStartFrame: 0, frames: FRAMES },
    ],
    backingTrack: {
      sourceIds: [backingId],
      gain: 1,
      muted: false,
      segments: [{ sourceId: backingId, timelineStartFrame: 0,
        sourceStartFrame: 0, frames: FRAMES }],
    },
  }, knownTakes, knownBackings);
  const loaded = {
    document,
    takeFiles: new Map([[TAKE_ID, {
      manifestFilename: take.manifestBlob.name,
      processedBlob: take.processedBlob,
    }]]),
    backingFiles: new Map([[backingId, {
      fileName: "editor-export-backing.wav",
      blob: backingBlob,
    }]]),
  };

  const result = await renderSessionProjectWav(loaded, { startFrame: 1, endFrame: 3 });
  assert.equal(result.sampleRate, SAMPLE_RATE);
  assert.equal(result.channels, 2);
  assert.equal(result.frames, 2);
  assert.equal(result.wav.size, 44 + 2 * 2 * 2);
  assert.deepEqual(result.trackIds, ["guitar-1", "guitar-2", "backing"]);
  assert.deepEqual(result.appliedTrackGains, {
    "guitar-1": 1 / 3,
    "guitar-2": 1 / 3,
    backing: 1 / 3,
  });
  const bytes = new Uint8Array(await result.wav.slice(44).arrayBuffer());
  const samples = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  assert.deepEqual([
    samples.getInt16(0, true), samples.getInt16(2, true),
    samples.getInt16(4, true), samples.getInt16(6, true),
  ], [327, -545, 787, -525]);
  assert.equal(result.callbackDspPercent, 0);
  assert.equal(result.callbackAudioBufferBytes, 0);
  assert.equal(result.callbackEndpointConversions, 0);
});
