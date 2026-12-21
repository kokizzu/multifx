import test from "node:test";
import assert from "node:assert/strict";

import {
  createSessionProjectFromTake,
  parseSessionProjectFrameRange,
} from "../web/session_project_editor.mjs";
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

function namedBlob(blob, name) {
  Object.defineProperty(blob, "name", { value: name, configurable: true });
  return blob;
}

function makeWav(values, channels) {
  return new Blob([
    makeWavHeader(channels, SAMPLE_RATE, FRAMES),
    encodePcm16Samples(Int16Array.from(values)),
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
    namedBlob(makeWav([100, -200, 300, -400], 1), names.dryWav),
    namedBlob(makeWav([100, -100, 200, -200, 300, -300, 400, -400], 2),
      names.processedWav),
    namedBlob(new Blob([toneText]), names.toneSnapshot),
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
