import test from "node:test";
import assert from "node:assert/strict";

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

const takeId = "4c9dc3f4-6b95-4fd8-8b0b-0c1d9b57c42e";
const timestamp = "2026-12-20T12-34-56.789Z";
const sampleRate = 48000;
const frames = 4;
const dryChannels = 1;
const processedChannels = 2;
const droppedFrames = 0;

function namedBlob(blob, name) {
  Object.defineProperty(blob, "name", { value: name, configurable: true });
  return blob;
}

function wav(samples, channels, rate = sampleRate) {
  return new Blob([
    makeWavHeader(channels, rate, samples.length / channels),
    encodePcm16Samples(samples),
  ], { type: "audio/wav" });
}

function toneSnapshot(overrides = {}) {
  const start = createSessionToneSnapshot({
    takeId,
    capturedAt: "2026-12-20T12:30:00.000Z",
    sampleRate,
    dryChannels,
    processedChannels,
    scene: {
      name: "Local test scene",
      enabled: [true, false],
      outputDsp: {},
    },
  });
  return completeSessionToneSnapshot(start, {
    frames,
    sampleRate,
    dryChannels,
    channels: processedChannels,
    droppedFrames,
    ...overrides,
  });
}

function validTake() {
  const names = createSessionTakeFileNames(timestamp, takeId);
  const dryBlob = namedBlob(wav(Float32Array.of(0.1, 0.2, 0.3, 0.4), dryChannels), names.dryWav);
  const processedBlob = namedBlob(wav(Float32Array.of(
    0.11, -0.11, 0.22, -0.22, 0.33, -0.33, 0.44, -0.44,
  ), processedChannels), names.processedWav);
  const toneSnapshotText = toneSnapshot();
  const recording = {
    frames,
    sampleRate,
    dryChannels,
    channels: processedChannels,
    droppedFrames,
  };
  const { manifestText, manifestFilename } = createSessionTakeManifest({
    takeId,
    files: {
      dryWav: names.dryWav,
      processedWav: names.processedWav,
      toneSnapshot: names.toneSnapshot,
    },
    recording,
    toneSnapshotText,
  });
  const manifestBlob = namedBlob(
    new Blob([manifestText], { type: "application/json" }), manifestFilename,
  );
  const toneBlob = namedBlob(
    new Blob([toneSnapshotText], { type: "application/json" }), names.toneSnapshot,
  );
  return {
    names,
    manifestText,
    manifestBlob,
    dryBlob,
    processedBlob,
    toneBlob,
    toneSnapshotText,
    recording,
  };
}

function withManifest(take, changes) {
  const manifest = JSON.parse(take.manifestText);
  changes(manifest);
  return namedBlob(
    new Blob([JSON.stringify(manifest)], { type: "application/json" }),
    take.manifestBlob.name,
  );
}

test("single-take manifest restores the original file-backed pair and tone sidecar", async () => {
  const take = validTake();
  const restored = await restoreSessionTakeFiles([
    take.manifestBlob,
    take.dryBlob,
    take.processedBlob,
    take.toneBlob,
  ]);

  assert.equal(restored.takeId, takeId);
  assert.equal(restored.frames, frames);
  assert.equal(restored.sampleRate, sampleRate);
  assert.equal(restored.dryChannels, dryChannels);
  assert.equal(restored.channels, processedChannels);
  assert.equal(restored.droppedFrames, 0);
  assert.equal(restored.truncated, false);
  assert.equal(restored.dryBlob, take.dryBlob);
  assert.equal(restored.processedBlob, take.processedBlob);
  assert.equal(restored.toneBlob, take.toneBlob);
  assert.equal(restored.manifestBlob, take.manifestBlob);
  assert.equal(restored.toneSnapshotText, take.toneSnapshotText);
  assert.equal(restored.totalWavBytes, take.dryBlob.size + take.processedBlob.size);
});

test("version 2 take manifest restores a native paired capture without a tone sidecar", async () => {
  const take = validTake();
  const recording = {
    frames,
    sampleRate,
    dryChannels,
    channels: processedChannels,
    droppedFrames,
  };
  const created = createSessionTakeManifest({
    takeId,
    files: {
      dryWav: take.names.dryWav,
      processedWav: take.names.processedWav,
      toneSnapshot: null,
    },
    recording,
    toneSnapshotText: null,
  });
  const manifest = JSON.parse(created.manifestText);
  assert.equal(manifest.schema_version, 2);
  assert.equal(manifest.files.tone_snapshot, null);
  const manifestBlob = namedBlob(
    new Blob([created.manifestText], { type: "application/json" }),
    created.manifestFilename,
  );
  const restored = await restoreSessionTakeFiles([
    manifestBlob, take.dryBlob, take.processedBlob,
  ]);

  assert.equal(restored.takeId, takeId);
  assert.equal(restored.frames, frames);
  assert.equal(restored.sampleRate, sampleRate);
  assert.equal(restored.dryChannels, dryChannels);
  assert.equal(restored.channels, processedChannels);
  assert.equal(restored.toneBlob, null);
  assert.equal(restored.toneSnapshotText, null);
  assert.equal(restored.dryBlob, take.dryBlob);
  assert.equal(restored.processedBlob, take.processedBlob);
});

test("take file names are canonical local basenames tied to the take UUID", () => {
  assert.deepEqual(createSessionTakeFileNames(timestamp, takeId), {
    manifest: `multifx-session-${timestamp}-${takeId}.json`,
    dryWav: `multifx-dry-${timestamp}-${takeId}.wav`,
    processedWav: `multifx-processed-${timestamp}-${takeId}.wav`,
    toneSnapshot: `multifx-tone-${timestamp}-${takeId}.json`,
  });
  assert.throws(() => createSessionTakeFileNames(`../${timestamp}`, takeId), /timestamp|file/i);
  assert.throws(() => createSessionTakeFileNames(timestamp, "not-a-uuid"), /UUID/i);
});

test("rejects paths and mismatched manifest file references before restoring", async () => {
  const take = validTake();
  const manifestBlob = withManifest(take, (manifest) => {
    manifest.files.dry_wav = `../${take.names.dryWav}`;
  });
  await assert.rejects(restoreSessionTakeFiles([
    manifestBlob, take.dryBlob, take.processedBlob, take.toneBlob,
  ]), /filename|path|manifest/i);

  const mismatch = validTake();
  const wrongIdFile = namedBlob(mismatch.dryBlob, `multifx-dry-${timestamp}-aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa.wav`);
  await assert.rejects(restoreSessionTakeFiles([
    mismatch.manifestBlob, wrongIdFile, mismatch.processedBlob, mismatch.toneBlob,
  ]), /file|name|manifest/i);
});

test("rejects oversized and malformed manifests without reading audio payloads", async () => {
  const take = validTake();
  const oversized = namedBlob(
    new Blob([" ".repeat(16 * 1024 + 1)], { type: "application/json" }),
    take.manifestBlob.name,
  );
  await assert.rejects(restoreSessionTakeFiles([
    oversized, take.dryBlob, take.processedBlob, take.toneBlob,
  ]), /size|large|manifest/i);

  const malformed = namedBlob(
    new Blob(["{"], { type: "application/json" }), take.manifestBlob.name,
  );
  await assert.rejects(restoreSessionTakeFiles([
    malformed, take.dryBlob, take.processedBlob, take.toneBlob,
  ]), /JSON|manifest|parse/i);

  const oversizedTone = namedBlob(
    new Blob([" ".repeat(128 * 1024 + 1)], { type: "application/json" }),
    take.toneBlob.name,
  );
  await assert.rejects(restoreSessionTakeFiles([
    take.manifestBlob, take.dryBlob, take.processedBlob, oversizedTone,
  ]), /size|large|snapshot/i);
});

test("rejects tone ID, sample metadata, and capture metadata mismatches", async () => {
  const take = validTake();
  const alteredTone = JSON.parse(take.toneSnapshotText);
  alteredTone.take_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
  const toneBlob = namedBlob(
    new Blob([JSON.stringify(alteredTone)], { type: "application/json" }),
    take.toneBlob.name,
  );
  await assert.rejects(restoreSessionTakeFiles([
    take.manifestBlob, take.dryBlob, take.processedBlob, toneBlob,
  ]), /tone|take ID|metadata/i);

  const framesMismatch = withManifest(take, (manifest) => {
    manifest.audio.frames += 1;
  });
  await assert.rejects(restoreSessionTakeFiles([
    framesMismatch, take.dryBlob, take.processedBlob, take.toneBlob,
  ]), /frame|metadata|tone|WAV/i);

  const captureMismatch = JSON.parse(take.toneSnapshotText);
  captureMismatch.capture.truncated = true;
  const captureBlob = namedBlob(
    new Blob([JSON.stringify(captureMismatch)], { type: "application/json" }),
    take.toneBlob.name,
  );
  await assert.rejects(restoreSessionTakeFiles([
    take.manifestBlob, take.dryBlob, take.processedBlob, captureBlob,
  ]), /capture|truncated|metadata/i);
});

test("rejects non-canonical PCM16 headers and a mismatched WAV channel layout", async () => {
  const take = validTake();
  const badHeader = new Uint8Array(await take.dryBlob.arrayBuffer());
  badHeader[34] = 24;
  const badDry = namedBlob(new Blob([badHeader], { type: "audio/wav" }), take.dryBlob.name);
  await assert.rejects(restoreSessionTakeFiles([
    take.manifestBlob, badDry, take.processedBlob, take.toneBlob,
  ]), /WAV|header|PCM16/i);

  const wrongChannels = namedBlob(
    wav(Float32Array.of(0.1, 0.2, 0.3, 0.4), 1), take.processedBlob.name,
  );
  await assert.rejects(restoreSessionTakeFiles([
    take.manifestBlob, take.dryBlob, wrongChannels, take.toneBlob,
  ]), /WAV|channel|metadata/i);

  const wrongRate = namedBlob(
    wav(Float32Array.of(0.11, -0.11, 0.22, -0.22, 0.33, -0.33, 0.44, -0.44), 2, 44100),
    take.processedBlob.name,
  );
  await assert.rejects(restoreSessionTakeFiles([
    take.manifestBlob, take.dryBlob, wrongRate, take.toneBlob,
  ]), /WAV|sample rate|metadata/i);

  const wrongFrameCount = namedBlob(
    wav(Float32Array.of(0.11, -0.11, 0.22, -0.22, 0.33, -0.33), 2),
    take.processedBlob.name,
  );
  await assert.rejects(restoreSessionTakeFiles([
    take.manifestBlob, take.dryBlob, wrongFrameCount, take.toneBlob,
  ]), /WAV|frame|metadata/i);
});

test("rejects duplicate or extra selected files", async () => {
  const take = validTake();
  await assert.rejects(restoreSessionTakeFiles([
    take.manifestBlob, take.dryBlob, take.processedBlob, take.toneBlob,
    namedBlob(take.dryBlob, take.names.dryWav + "-duplicate"),
  ]), /exactly one|duplicate|selection/i);
});
