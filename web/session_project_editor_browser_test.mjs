import { createSessionProjectStore } from "./session_project_store.mjs";
import { createSessionProjectDocumentV2 } from "./session_project_document.mjs";
import {
  createSessionTakeFileNames,
  createSessionTakeManifest,
} from "./session_recorder_manifest.mjs";
import {
  completeSessionToneSnapshot,
  createSessionToneSnapshot,
} from "./session_tone_snapshot.mjs";
import { encodePcm16Samples, makeWavHeader } from "./session_recorder_wav.mjs";

const TAKE_ID = "4c9dc3f4-6b95-4fd8-8b0b-0c1d9b57c42e";
const SAMPLE_RATE = 48_000;
const FRAMES = 4;

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function makeWav(values, channels) {
  return new Blob([
    makeWavHeader(channels, SAMPLE_RATE, FRAMES),
    encodePcm16Samples(Int16Array.from(values)),
  ], { type: "audio/wav" });
}

function makeTakeFiles() {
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
    scene: { name: "Editor browser test", enabled: [true, false], outputDsp: {} },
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
  return [
    new File([manifest.manifestText], names.manifest, { type: "application/json" }),
    new File([makeWav([100, -200, 300, -400], 1)], names.dryWav, { type: "audio/wav" }),
    new File([makeWav([100, -100, 200, -200, 300, -300, 400, -400], 2)],
      names.processedWav, { type: "audio/wav" }),
    new File([toneText], names.toneSnapshot, { type: "application/json" }),
  ];
}

function waitFor(predicate, label, timeoutMs = 5000) {
  const started = performance.now();
  return new Promise((resolve, reject) => {
    const check = () => {
      if (predicate()) {
        resolve();
      } else if (performance.now() - started > timeoutMs) {
        reject(new Error(`Timed out waiting for ${label}.`));
      } else {
        setTimeout(check, 5);
      }
    };
    check();
  });
}

async function run() {
  const databaseName = `multifx-session-editor-browser-${crypto.randomUUID()}`;
  const iframe = document.createElement("iframe");
  iframe.title = "Session editor under test";
  iframe.src = `/web/session_project_editor.html?db=${encodeURIComponent(databaseName)}`;
  document.body.append(iframe);
  await new Promise((resolve, reject) => {
    iframe.addEventListener("load", resolve, { once: true });
    iframe.addEventListener("error", () => reject(new Error("Editor page failed to load.")),
      { once: true });
  });

  const editorWindow = iframe.contentWindow;
  const editor = iframe.contentDocument;
  assert(editorWindow && editor, "Session editor frame is unavailable.");
  const root = editor.querySelector("#session-project-editor");
  await waitFor(() => root?.dataset.ready === "true", "editor IndexedDB readiness");

  const input = editor.querySelector("#session-take-files");
  const transfer = new editorWindow.DataTransfer();
  for (const sourceFile of makeTakeFiles()) {
    const bytes = await sourceFile.arrayBuffer();
    transfer.items.add(new editorWindow.File([bytes], sourceFile.name, {
      type: sourceFile.type,
    }));
  }
  input.files = transfer.files;
  input.dispatchEvent(new Event("change", { bubbles: true }));
  try {
    await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "take-ready",
      "validated local take");
  } catch {
    const status = editor.querySelector("#session-editor-status");
    throw new Error(`Take validation failed: ${status.dataset.state}: ${status.textContent}`);
  }
  editor.querySelector("#create-session-project").click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "saved",
    "initial project save");

  const sessionId = editor.querySelector("#current-session-id").dataset.sessionId;
  assert(sessionId.length > 0, "Created project ID was not rendered.");
  const store = createSessionProjectStore({ databaseName });
  let loaded = await store.load(sessionId);
  assert(loaded?.document.segments.length === 1, "Initial take segment was not persisted.");

  editor.querySelector("#session-track-select").value = "guitar-1";
  editor.querySelector("#session-range-start").value = "1";
  editor.querySelector("#session-range-end").value = "3";
  editor.querySelector("#erase-session-range").click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "saved" &&
    editor.querySelector("#session-editor-timeline").textContent.includes("0–1 frames"),
  "range erase autosave");
  loaded = await store.load(sessionId);
  assert(loaded.document.segments.length === 2, "Half-open range edit was not persisted.");
  assert(loaded.document.segments[1].source_start_frame === 3,
    "Right segment source offset was not preserved.");
  const beforeConflict = loaded.document;

  while (Date.now() <= loaded.updatedAt) await new Promise((resolve) => setTimeout(resolve, 2));
  const files = [...loaded.takeFiles].map(([takeId, take]) => ({
    takeId,
    manifestBlob: take.manifestBlob,
    dryBlob: take.dryBlob,
    processedBlob: take.processedBlob,
    toneBlob: take.toneBlob,
  }));
  await store.save({ document: loaded.document, takeFiles: files, backingFiles: [] });
  editor.querySelector("#session-range-start").value = "0";
  editor.querySelector("#session-range-end").value = "1";
  editor.querySelector("#erase-session-range").click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "conflict",
    "stale editor conflict detection");
  const afterConflict = await store.load(sessionId);
  assert(JSON.stringify(afterConflict.document) === JSON.stringify(beforeConflict),
    "Stale editor replaced a newer project revision.");
  editor.querySelector("#load-session-project").click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "loaded",
    "reload after conflict");
  loaded = await store.load(sessionId);

  const backingId = "05a1e8ea-6f23-4f5a-8c34-739b0a39a950";
  const backingFile = new File([makeWav([1000, -1000, 1200, -1200], 1)],
    "editor-backing.wav", { type: "audio/wav" });
  const knownTakes = new Map([[TAKE_ID, {
    takeId: TAKE_ID,
    manifestFilename: loaded.takeFiles.get(TAKE_ID).manifestFilename,
    sampleRate: SAMPLE_RATE,
    frames: FRAMES,
  }]]);
  const knownBackings = new Map([[backingId, {
    sourceId: backingId,
    fileName: backingFile.name,
    byteLength: backingFile.size,
    sampleRate: SAMPLE_RATE,
    channels: 1,
    frames: FRAMES,
  }]]);
  const backingDocument = createSessionProjectDocumentV2({
    sessionId: crypto.randomUUID(),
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
  await store.save({
    document: backingDocument,
    takeFiles: files,
    backingFiles: [{ sourceId: backingId, fileName: backingFile.name, blob: backingFile }],
  });
  editor.querySelector("#refresh-session-projects").click();
  await waitFor(() => editor.querySelector("#session-project-list").options.length === 2,
    "v2 project appearing in the browser list");
  editor.querySelector("#session-project-list").value = backingDocument.session_id;
  editor.querySelector("#load-session-project").click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "loaded" &&
    editor.querySelector("#session-track-select option[value=backing]").disabled === false,
  "v2 backing lane load");
  editor.querySelector("#session-track-select").value = "guitar-2";
  editor.querySelector("#session-range-start").value = "1";
  editor.querySelector("#session-range-end").value = "3";
  editor.querySelector("#erase-session-range").click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "saved" &&
    editor.querySelector("#session-editor-timeline").textContent.includes("3–4 frames · source 3–4"),
  "Guitar 2 range erase autosave");
  const guitarSaved = await store.load(backingDocument.session_id);
  assert(guitarSaved.document.segments.find((segment) => segment.track_id === "guitar-1")
    .frames === FRAMES, "Guitar 2 edit changed Guitar 1.");
  assert(guitarSaved.document.segments.filter((segment) => segment.track_id === "guitar-2")
    .length === 2, "Guitar 2 edit did not split its own lane.");

  editor.querySelector("#session-track-select").value = "backing";
  editor.querySelector("#session-range-start").value = "1";
  editor.querySelector("#session-range-end").value = "3";
  editor.querySelector("#erase-session-range").click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "saved" &&
    editor.querySelector("#session-editor-timeline").textContent.includes("3–4 frames · source 3–4"),
  "backing lane range erase autosave");
  const backingSaved = await store.load(backingDocument.session_id);
  assert(backingSaved.document.backing_track.segments.length === 2,
    "Backing lane split did not persist.");
  assert(backingSaved.document.backing_track.segments[1].source_start_frame === 3,
    "Backing source offset was not preserved.");

  await store.delete(sessionId);
  await store.delete(backingDocument.session_id);
  iframe.remove();
  return {
    status: "passed",
    checks: 15,
    flow: "local four-file take validation, project create/list/open, guitar and backing range erase autosave, stale-write rejection, reload",
    callbackDspPercent: 0,
    callbackAudioBufferBytes: 0,
    callbackEndpointConversions: 0,
    audioDeviceOpened: false,
    filesUploaded: false,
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
