import {
  createSessionProjectDocumentV2,
} from "./session_project_document.mjs";
import {
  createSessionTakeFileNames,
  createSessionTakeManifest,
} from "./session_recorder_manifest.mjs";
import {
  completeSessionToneSnapshot,
  createSessionToneSnapshot,
} from "./session_tone_snapshot.mjs";
import { encodePcm16Samples, makeWavHeader } from "./session_recorder_wav.mjs";
import { createSessionProjectStore } from "./session_project_store.mjs";

function namedBlob(blob, name) {
  Object.defineProperty(blob, "name", { value: name, configurable: true });
  return blob;
}

function wav(values, channels, sampleRate) {
  return new Blob([
    makeWavHeader(channels, sampleRate, values.length / channels),
    encodePcm16Samples(Int16Array.from(values)),
  ], { type: "audio/wav" });
}

function assert(condition, label) {
  if (!condition) throw new Error(label);
}

async function run() {
  const sampleRate = 48000;
  const sessionId = "0f28e51b-a7ca-4a87-972b-2bbf43679840";
  const takeId = "4c9dc3f4-6b95-4fd8-8b0b-0c1d9b57c42e";
  const backingId = "af2c44e5-c1aa-4635-8c43-35f3e2bba8c1";
  const databaseName = `multifx-session-store-browser-test-${crypto.randomUUID()}`;
  const store = createSessionProjectStore({ databaseName });
  const names = createSessionTakeFileNames("2026-12-21T12-34-56.789Z", takeId);
  const frames = 4;
  const dryChannels = 1;
  const processedChannels = 2;
  const recording = {
    frames, sampleRate, dryChannels, channels: processedChannels, droppedFrames: 0,
  };
  const toneStart = createSessionToneSnapshot({
    takeId,
    capturedAt: "2026-12-21T12:30:00.000Z",
    sampleRate,
    dryChannels,
    processedChannels,
    scene: { name: "Browser storage check", enabled: [true, false], outputDsp: {} },
  });
  const toneText = completeSessionToneSnapshot(toneStart, recording);
  const manifest = createSessionTakeManifest({
    takeId,
    files: {
      dryWav: names.dryWav,
      processedWav: names.processedWav,
      toneSnapshot: names.toneSnapshot,
    },
    recording,
    toneSnapshotText: toneText,
  });
  const takeFiles = [{
    takeId,
    manifestBlob: namedBlob(new Blob([manifest.manifestText]), names.manifest),
    dryBlob: namedBlob(wav([100, -200, 300, -400], 1, sampleRate), names.dryWav),
    processedBlob: namedBlob(
      wav([100, -100, 200, -200, 300, -300, 400, -400], 2, sampleRate),
      names.processedWav,
    ),
    toneBlob: namedBlob(new Blob([toneText]), names.toneSnapshot),
  }];
  const backingBlob = wav([1000, -1000, 1200, -1200, 1400, -1400], 2, sampleRate);
  const backingFiles = [{ sourceId: backingId, fileName: "backing.wav", blob: backingBlob }];
  const document = createSessionProjectDocumentV2({
    sessionId,
    sampleRate,
    takeIds: [takeId],
    segments: [{
      takeId,
      trackId: "guitar-1",
      timelineStartFrame: 0,
      sourceStartFrame: 0,
      frames,
    }],
    backingTrack: {
      sourceIds: [backingId],
      gain: 0.5,
      muted: false,
      segments: [{
        sourceId: backingId,
        timelineStartFrame: 1,
        sourceStartFrame: 0,
        frames: 3,
      }],
    },
  }, new Map([[takeId, {
    takeId,
    manifestFilename: names.manifest,
    sampleRate,
    frames,
  }]]), new Map([[backingId, {
    sourceId: backingId,
    fileName: "backing.wav",
    byteLength: backingBlob.size,
    sampleRate,
    channels: 2,
    frames: 3,
  }]]));

  const index = await store.save({ document, takeFiles, backingFiles });
  const restored = await store.load(sessionId);
  assert(index.sessionId === sessionId, "save returned the wrong session ID");
  assert(restored?.document.schema_version === 2, "the saved v2 document did not reload");
  assert(restored.takeFiles.get(takeId)?.manifestBlob.size === takeFiles[0].manifestBlob.size,
    "the take manifest did not persist");
  assert(restored.takeFiles.get(takeId)?.dryBlob.size === takeFiles[0].dryBlob.size,
    "the dry WAV did not persist");
  assert(restored.takeFiles.get(takeId)?.processedBlob.size === takeFiles[0].processedBlob.size,
    "the processed WAV did not persist");
  assert(restored.backingFiles.get(backingId)?.blob.size === backingBlob.size,
    "the backing WAV did not persist");
  assert(restored.callbackDspPercent === 0 && restored.callbackAudioBufferBytes === 0 &&
    restored.callbackEndpointConversions === 0, "session storage entered the audio route");
  assert((await store.list()).length === 1, "session index did not persist");

  const invalidTone = namedBlob(new Blob(["invalid tone snapshot"]), names.toneSnapshot);
  let rejected = false;
  try {
    await store.save({
      document,
      takeFiles: [{ ...takeFiles[0], toneBlob: invalidTone }],
      backingFiles,
    });
  } catch {
    rejected = true;
  }
  assert(rejected, "an invalid replacement was accepted");
  const afterRejectedSave = await store.load(sessionId);
  assert(afterRejectedSave?.takeFiles.get(takeId)?.toneBlob.size ===
    new TextEncoder().encode(toneText).byteLength,
    "a rejected save replaced the existing session");
  const editedDocument = structuredClone(document);
  editedDocument.backing_track.gain = 0.75;
  const editedIndex = await store.saveIfUnchanged({
    document: editedDocument,
    takeFiles,
    backingFiles,
    expectedUpdatedAt: index.updatedAt,
  });
  assert(editedIndex.updatedAt > index.updatedAt,
    "a successful compare-and-save did not advance the revision");
  assert((await store.load(sessionId))?.document.backing_track.gain === 0.75,
    "the compare-and-save edit did not persist");
  const staleDocument = structuredClone(document);
  staleDocument.backing_track.gain = 0.25;
  rejected = false;
  try {
    await store.saveIfUnchanged({
      document: staleDocument,
      takeFiles,
      backingFiles,
      expectedUpdatedAt: index.updatedAt,
    });
  } catch (error) {
    rejected = String(error).includes("changed since it was loaded");
  }
  assert(rejected, "a stale compare-and-save was not rejected");
  assert((await store.load(sessionId))?.document.backing_track.gain === 0.75,
    "a stale compare-and-save replaced the newer edit");
  const appendedTakeId = "935c3c7e-17b4-4c93-92fd-0cbcc16173f1";
  const appendedNames = createSessionTakeFileNames(
    "2026-12-21T12-35-56.789Z", appendedTakeId,
  );
  const appendedToneText = completeSessionToneSnapshot(createSessionToneSnapshot({
    takeId: appendedTakeId,
    capturedAt: "2026-12-21T12:35:00.000Z",
    sampleRate,
    dryChannels: 1,
    processedChannels: 2,
    scene: { name: "Appended browser take", enabled: [true, true], outputDsp: {} },
  }), recording);
  const appendedManifest = createSessionTakeManifest({
    takeId: appendedTakeId,
    files: {
      dryWav: appendedNames.dryWav,
      processedWav: appendedNames.processedWav,
      toneSnapshot: appendedNames.toneSnapshot,
    },
    recording,
    toneSnapshotText: appendedToneText,
  });
  const appendedTake = {
    takeId: appendedTakeId,
    manifestBlob: namedBlob(new Blob([appendedManifest.manifestText]),
      appendedNames.manifest),
    dryBlob: namedBlob(wav([-100, 200, -300, 400], 1, sampleRate),
      appendedNames.dryWav),
    processedBlob: namedBlob(
      wav([-100, 100, -200, 200, -300, 300, -400, 400], 2, sampleRate),
      appendedNames.processedWav,
    ),
    toneBlob: namedBlob(new Blob([appendedToneText]), appendedNames.toneSnapshot),
  };
  const attached = await store.appendTakeToTrack({
    sessionId,
    trackId: "guitar-2",
    take: appendedTake,
  });
  const appendedSegment = attached.document.segments.find((segment) =>
    segment.take_id === appendedTakeId);
  assert(appendedSegment?.track_id === "guitar-2" &&
    appendedSegment.timeline_start_frame === frames &&
    appendedSegment.frames === frames, "the recorded take was not appended to Guitar 2");
  assert(attached.takeFiles.has(appendedTakeId),
    "the aligned recorder files were not attached to the project");
  const reopenedStore = createSessionProjectStore({ databaseName });
  const reloaded = await reopenedStore.load(sessionId);
  assert(reloaded?.document.segments.some((segment) =>
    segment.take_id === appendedTakeId && segment.track_id === "guitar-2"),
  "the appended guitar lane did not survive an IndexedDB reload");
  assert(reloaded.takeFiles.get(appendedTakeId)?.manifestBlob.name ===
    appendedNames.manifest &&
    reloaded.takeFiles.get(appendedTakeId)?.dryBlob.size === appendedTake.dryBlob.size &&
    reloaded.takeFiles.get(appendedTakeId)?.processedBlob.size ===
      appendedTake.processedBlob.size &&
    reloaded.takeFiles.get(appendedTakeId)?.toneBlob.size === appendedTake.toneBlob.size,
  "the manifest, paired WAVs, or tone snapshot did not survive an IndexedDB reload");
  assert(reloaded.backingFiles.get(backingId)?.blob.size === backingBlob.size,
    "the existing backing WAV did not survive recorder-take attachment");
  assert(await store.delete(sessionId), "saved session could not be deleted");
  assert(await store.load(sessionId) === null, "deleted session remained readable");
  await new Promise((resolve, reject) => {
    const request = indexedDB.deleteDatabase(databaseName);
    request.onsuccess = () => resolve();
    request.onerror = () => reject(request.error);
    request.onblocked = () => reject(new Error("Session browser test database stayed open."));
  });
  return {
    status: "passed",
    checks: 22,
    persistence: "IndexedDB reopen, recorder take attachment to a guitar lane, paired WAVs and tone snapshot, atomic rejection and stale-write protection",
    callbackDspPercent: restored.callbackDspPercent,
    callbackAudioBufferBytes: restored.callbackAudioBufferBytes,
    callbackEndpointConversions: restored.callbackEndpointConversions,
    validationWavHeaderBytesPeak: restored.validationWavHeaderBytesPeak,
    assetBytes: restored.assetBytes,
  };
}

run().then((result) => {
  const output = document.querySelector("#browser-test-result");
  output.dataset.status = "passed";
  output.textContent = JSON.stringify(result);
}).catch((error) => {
  const output = document.querySelector("#browser-test-result");
  output.dataset.status = "failed";
  output.textContent = JSON.stringify({ status: "failed", error: String(error) });
});
