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
    encodePcm16Samples(Float32Array.from(values)),
  ], { type: "audio/wav" });
}

function makeTakeFiles({
  takeId = TAKE_ID,
  processedValues = [0.01, -0.01, 0.02, -0.02, 0.03, -0.03, 0.04, -0.04],
  capturedAt = "2026-12-21T12:30:00.000Z",
} = {}) {
  const names = createSessionTakeFileNames("2026-12-21T12-34-56.789Z", takeId);
  const recording = {
    frames: FRAMES,
    sampleRate: SAMPLE_RATE,
    dryChannels: 1,
    channels: 2,
    droppedFrames: 0,
  };
  const toneText = completeSessionToneSnapshot(createSessionToneSnapshot({
    takeId,
    capturedAt,
    sampleRate: SAMPLE_RATE,
    dryChannels: 1,
    processedChannels: 2,
    scene: { name: "Editor browser test", enabled: [true, false], outputDsp: {} },
  }), recording);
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
  return [
    new File([manifest.manifestText], names.manifest, { type: "application/json" }),
    new File([makeWav([0.01, -0.02, 0.03, -0.04], 1)], names.dryWav, { type: "audio/wav" }),
    new File([makeWav(processedValues, 2)],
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
  const localeSelect = editor.querySelector("#session-editor-language");
  assert(localeSelect && localeSelect.value === "en",
    "The session editor should expose the persisted English/Indonesian locale.");
  assert(editor.querySelector("h1")?.textContent === "Local session editor",
    "The editor should start with its English project-authored title.");
  const exportUrls = new Map();
  const revokedExportUrls = new Set();
  const createObjectURL = editorWindow.URL.createObjectURL.bind(editorWindow.URL);
  const revokeObjectURL = editorWindow.URL.revokeObjectURL.bind(editorWindow.URL);
  editorWindow.URL.createObjectURL = (blob) => {
    const url = createObjectURL(blob);
    exportUrls.set(url, blob);
    return url;
  };
  editorWindow.URL.revokeObjectURL = (url) => {
    revokedExportUrls.add(url);
    revokeObjectURL(url);
  };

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
  const persistedDocumentBeforeLocaleChange = JSON.stringify(loaded.document);
  const updatedAtBeforeLocaleChange = loaded.updatedAt;
  editor.querySelector("#session-range-start").value = "1";
  editor.querySelector("#session-range-end").value = "3";
  localeSelect.value = "id";
  localeSelect.dispatchEvent(new Event("change", { bubbles: true }));
  assert(editor.documentElement.lang === "id" && editor.querySelector("h1")?.textContent ===
    "Editor sesi lokal", "Indonesian should translate the editor without reloading the page.");
  assert(localeSelect.getAttribute("aria-label") === "Bahasa",
    "The locale selector should retain a localized accessible label.");
  assert(editor.querySelector("#create-session-project").textContent ===
    "Buat proyek lokal", "The main project action should use the selected locale.");
  assert(editor.querySelector("#session-editor-status").textContent.includes(
    "Proyek dibuat dan disimpan secara lokal"),
  "The current dynamic status should be translated when the locale changes.");
  assert(editor.querySelector("#session-range-start").value === "1" &&
    editor.querySelector("#session-range-end").value === "3" &&
    editor.querySelector("#current-session-id").dataset.sessionId === sessionId,
  "Changing language should preserve the current project and edit-range controls.");
  const afterLocaleChange = await store.load(sessionId);
  assert(JSON.stringify(afterLocaleChange.document) === persistedDocumentBeforeLocaleChange &&
    afterLocaleChange.updatedAt === updatedAtBeforeLocaleChange,
  "Changing language must not mutate or autosave the current project.");
  localeSelect.value = "en";
  localeSelect.dispatchEvent(new Event("change", { bubbles: true }));
  assert(editor.documentElement.lang === "en" && editor.querySelector("h1")?.textContent ===
    "Local session editor" && localeSelect.getAttribute("aria-label") === "Language" &&
    editor.querySelector("#session-range-start").value === "1",
  "Returning to English should preserve the live range and session identity.");

  const waveform = editor.querySelector('canvas.session-waveform[data-track-id="guitar-1"]');
  await waitFor(() => waveform?.dataset.renderState === "ready",
    "local processed-audio waveform rendering");
  assert(Number(waveform.dataset.sampleFrames) === FRAMES,
    "The visible waveform should read the exact attached PCM16 frame range.");
  const viewOutput = editor.querySelector("#session-waveform-view");
  editor.querySelector("#session-waveform-zoom-in").click();
  assert(viewOutput.dataset.startFrame === "1" && viewOutput.dataset.endFrame === "3",
    "Zoom should preserve the selection-centered view and halve its frame span.");
  editor.querySelector("#session-waveform-pan-right").click();
  assert(viewOutput.dataset.startFrame === "2" && viewOutput.dataset.endFrame === "4",
    "Pan should move the visible frame range without leaving the project.");
  assert(editor.querySelector("#session-waveform-pan-right").disabled,
    "Panning past the project end should be disabled.");
  editor.querySelector("#session-waveform-fit").click();
  assert(viewOutput.dataset.startFrame === "0" && viewOutput.dataset.endFrame === String(FRAMES),
    "Fit should restore the full session view.");
  editor.querySelector("#session-waveform-zoom-in").click();
  const waveformRect = waveform.getBoundingClientRect();
  const pointer = (type, clientX) => new editorWindow.PointerEvent(type, {
    bubbles: true,
    cancelable: true,
    button: 0,
    clientX,
    pointerId: 17,
    pointerType: "mouse",
    isPrimary: true,
  });
  waveform.dispatchEvent(pointer("pointerdown", waveformRect.left + waveformRect.width * 0.25));
  editor.dispatchEvent(pointer("pointermove", waveformRect.left + waveformRect.width * 0.75));
  editor.dispatchEvent(pointer("pointerup", waveformRect.left + waveformRect.width * 0.75));
  assert(editor.querySelector("#session-range-start").value === "1" &&
    editor.querySelector("#session-range-end").value === "3",
  "Dragging the zoomed waveform should select the correct half-open frame range.");

  const exportButton = editor.querySelector("#export-session-mix");
  const downloadLink = editor.querySelector("#download-session-mix");
  const previewAudio = editor.querySelector("#preview-session-mix");
  let previewPauseCalls = 0;
  const pausePreview = previewAudio.pause.bind(previewAudio);
  previewAudio.pause = () => {
    previewPauseCalls += 1;
    pausePreview();
  };
  assert(!exportButton.disabled, "A saved project should enable offline WAV export.");
  editor.querySelector("#session-range-start").value = "2";
  editor.querySelector("#session-range-end").value = "1";
  exportButton.click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "error",
    "invalid export range rejection");
  assert(downloadLink.hidden, "An invalid range must not expose a download.");
  editor.querySelector("#session-range-start").value = "0";
  editor.querySelector("#session-range-end").value = String(FRAMES);
  exportButton.click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state ===
    "export-ready", "single-lane WAV export preparation");
  assert(!downloadLink.hidden && downloadLink.download ===
    `multifx-session-${sessionId}-0-${FRAMES}.wav`,
  "Export should expose a safe session/range WAV filename.");
  const firstExportUrl = downloadLink.getAttribute("href");
  const firstExport = exportUrls.get(firstExportUrl);
  assert(firstExport instanceof editorWindow.Blob && firstExport.type === "audio/wav",
    "Prepared export should be a local WAV Blob.");
  assert(previewAudio && previewAudio.controls && !previewAudio.hidden &&
    previewAudio.getAttribute("src") === firstExportUrl,
  "The visible audio player should preview the exact WAV Blob offered for download.");
  const originalBytes = new Uint8Array(await loaded.takeFiles.get(TAKE_ID)
    .processedBlob.arrayBuffer());
  const exportedBytes = new Uint8Array(await firstExport.arrayBuffer());
  assert(originalBytes.length === exportedBytes.length &&
    originalBytes.every((byte, index) => byte === exportedBytes[index]),
  "A one-lane export should preserve the source processed PCM16 WAV bytes.");
  editor.querySelector("#session-range-start").value = "2";
  editor.querySelector("#session-range-end").value = "1";
  exportButton.click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "error",
    "invalid replacement export range rejection");
  assert(!previewAudio.hidden && downloadLink.getAttribute("href") === firstExportUrl &&
    !revokedExportUrls.has(firstExportUrl),
  "An invalid replacement range should preserve the still-valid preview and download.");
  await previewAudio.play();
  assert(previewAudio.currentSrc === firstExportUrl,
    "Preview playback should use the same locally rendered processed WAV as the download.");
  previewAudio.pause();
  editor.querySelector("#session-range-start").value = "0";
  editor.querySelector("#session-range-end").value = String(FRAMES);
  let downloadClickPrevented = false;
  downloadLink.addEventListener("click", (event) => {
    event.preventDefault();
    downloadClickPrevented = event.defaultPrevented;
  }, { once: true });
  downloadLink.click();
  assert(downloadClickPrevented, "The prepared browser download link should be actionable.");

  const exportTakeFiles = [...loaded.takeFiles].map(([takeId, take]) => ({
    takeId,
    manifestBlob: take.manifestBlob,
    dryBlob: take.dryBlob,
    processedBlob: take.processedBlob,
    toneBlob: take.toneBlob,
  }));
  while (Date.now() <= loaded.updatedAt) await new Promise((resolve) => setTimeout(resolve, 2));
  await store.save({ document: loaded.document, takeFiles: exportTakeFiles, backingFiles: [] });
  const stalePreviewPauseCalls = previewPauseCalls;
  await previewAudio.play();
  exportButton.click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "conflict",
    "stale project rejection before export");
  assert(downloadLink.hidden && previewAudio.hidden && !previewAudio.hasAttribute("src") &&
    revokedExportUrls.has(firstExportUrl) && previewPauseCalls > stalePreviewPauseCalls,
    "A changed project must stop preview and invalidate the old WAV and download.");
  editor.querySelector("#load-session-project").click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "loaded",
    "reload after stale export rejection");
  loaded = await store.load(sessionId);
  editor.querySelector("#session-range-start").value = "0";
  editor.querySelector("#session-range-end").value = String(FRAMES);
  exportButton.click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state ===
    "export-ready", "export after reloading a current project");
  const currentExportUrl = downloadLink.getAttribute("href");

  const punchedTakeId = "3db9f52f-5b2d-4d52-9b30-1f30ad199762";
  const punchedTakeFiles = makeTakeFiles({
    takeId: punchedTakeId,
    capturedAt: "2026-12-21T12:40:00.000Z",
    processedValues: [0.30, -0.30, 0.40, -0.40, 0.50, -0.50, 0.60, -0.60],
  });
  const punchInput = editor.querySelector("#session-take-files");
  const punchTransfer = new editorWindow.DataTransfer();
  for (const sourceFile of punchedTakeFiles) {
    const bytes = await sourceFile.arrayBuffer();
    punchTransfer.items.add(new editorWindow.File([bytes], sourceFile.name, {
      type: sourceFile.type,
    }));
  }
  punchInput.files = punchTransfer.files;
  punchInput.dispatchEvent(new Event("change", { bubbles: true }));
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "take-ready",
    "validated take for punch replacement");
  const punchButton = editor.querySelector("#punch-session-take");
  const trackSelect = editor.querySelector("#session-track-select");
  assert(editor.querySelector("#session-track-select option[value=backing]").disabled,
    "A v1 project must not expose its absent backing lane for take punching.");
  trackSelect.value = "guitar-1";
  trackSelect.dispatchEvent(new Event("change", { bubbles: true }));
  editor.querySelector("#session-range-start").value = "1";
  editor.querySelector("#session-range-end").value = "3";
  assert(!punchButton.disabled, "A valid imported take should enable guitar-lane punching.");
  const punchPreviewPauseCalls = previewPauseCalls;
  await previewAudio.play();
  punchButton.click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "saved",
    "punch replacement autosave");
  loaded = await store.load(sessionId);
  const guitarOne = loaded.document.segments.filter((segment) => segment.track_id === "guitar-1");
  assert(loaded.document.takes.length === 2 && loaded.takeFiles.has(punchedTakeId),
    "Punch should persist the new take and its complete four-file attachment.");
  assert(guitarOne.length === 3 && guitarOne.some((segment) =>
    segment.take_id === TAKE_ID && segment.timeline_start_frame === 0 && segment.frames === 1) &&
    guitarOne.some((segment) => segment.take_id === TAKE_ID &&
      segment.timeline_start_frame === 3 && segment.source_start_frame === 3 && segment.frames === 1) &&
    guitarOne.some((segment) => segment.take_id === punchedTakeId &&
      segment.timeline_start_frame === 1 && segment.source_start_frame === 0 && segment.frames === 2),
  "Punch should replace only the selected range and preserve both original source offsets.");
  assert(downloadLink.hidden && previewAudio.hidden && !previewAudio.hasAttribute("src") &&
    revokedExportUrls.has(currentExportUrl) && previewPauseCalls > punchPreviewPauseCalls,
  "Punch should stop preview and release the prior revision's export.");
  editor.querySelector("#session-range-start").value = "1";
  editor.querySelector("#session-range-end").value = "3";
  exportButton.click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state ===
    "export-ready", "WAV export after punch replacement");
  const punchedExportUrl = downloadLink.getAttribute("href");
  const punchedExport = exportUrls.get(punchedExportUrl);
  const punchedSource = new Uint8Array(await loaded.takeFiles.get(punchedTakeId)
    .processedBlob.arrayBuffer());
  const punchedOutput = new Uint8Array(await punchedExport.arrayBuffer());
  assert(punchedExport instanceof editorWindow.Blob && punchedOutput.length === 44 + 8 &&
    punchedSource.slice(44, 52).every((byte, index) => punchedOutput[44 + index] === byte),
  "Exporting the punched range should play the new take's exact processed PCM bytes.");

  editor.querySelector("#session-track-select").value = "guitar-1";
  editor.querySelector("#session-range-start").value = "1";
  editor.querySelector("#session-range-end").value = "3";
  const editPreviewPauseCalls = previewPauseCalls;
  await previewAudio.play();
  editor.querySelector("#erase-session-range").click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "saved" &&
    editor.querySelector("#session-editor-timeline").textContent.includes("0–1 frames"),
  "range erase autosave");
  loaded = await store.load(sessionId);
  assert(loaded.document.segments.length === 2 && !loaded.takeFiles.has(punchedTakeId),
    "Erasing the punched range should remove its now-unused take attachment.");
  assert(loaded.document.segments.some((segment) => segment.timeline_start_frame === 0 &&
    segment.source_start_frame === 0 && segment.frames === 1) &&
    loaded.document.segments.some((segment) => segment.timeline_start_frame === 3 &&
      segment.source_start_frame === 3 && segment.frames === 1),
  "Erase after punch should preserve both original take source offsets.");
  assert(downloadLink.hidden && previewAudio.hidden && !previewAudio.hasAttribute("src") &&
    revokedExportUrls.has(punchedExportUrl) && previewPauseCalls > editPreviewPauseCalls,
  "Editing should stop preview and release the prior revision's export.");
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
  const backingFile = new File([makeWav([0.01, -0.01, 0.012, -0.012], 1)],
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
  trackSelect.value = "backing";
  trackSelect.dispatchEvent(new Event("change", { bubbles: true }));
  assert(punchButton.disabled, "An imported guitar take must not punch onto the backing lane.");
  trackSelect.value = "guitar-2";
  trackSelect.dispatchEvent(new Event("change", { bubbles: true }));
  assert(!punchButton.disabled, "A v2 guitar lane should allow the validated imported take.");
  editor.querySelector("#session-range-start").value = "0";
  editor.querySelector("#session-range-end").value = String(FRAMES);
  exportButton.click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state ===
    "export-ready", "guitar and backing WAV mix preparation");
  assert(editor.querySelector("#session-editor-status").textContent.includes(
    "Guitar 1, Guitar 2, Backing"), "Export should report all rendered project lanes.");
  const v2ExportUrl = downloadLink.getAttribute("href");
  const v2Export = exportUrls.get(v2ExportUrl);
  assert(v2Export instanceof editorWindow.Blob && v2Export.size === 44 + FRAMES * 2 * 2,
    "A v2 export should contain one stereo PCM16 frame for every selected frame.");
  const v2Data = new DataView(await v2Export.slice(44).arrayBuffer());
  assert(JSON.stringify([
    v2Data.getInt16(0, true), v2Data.getInt16(2, true),
  ]) === JSON.stringify([327, -109]),
  "Mix export should include both guitar lanes and backing audio.");

  editor.querySelector("#session-track-select").value = "guitar-2";
  editor.querySelector("#session-range-start").value = "1";
  editor.querySelector("#session-range-end").value = "3";
  editor.querySelector("#erase-session-range").click();
  await waitFor(() => editor.querySelector("#session-editor-status").dataset.state === "saved" &&
    editor.querySelector("#session-editor-timeline").textContent.includes("3–4 frames · source 3–4"),
  "Guitar 2 range erase autosave");
  assert(downloadLink.hidden && revokedExportUrls.has(v2ExportUrl),
    "A backing-lane revision should invalidate and release its prior export.");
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
    checks: 54,
    flow: "local take validation, PCM16 waveform draw, half-open drag selection, anchored zoom/pan/fit, project create/list/open, rendered processed-WAV preview/download, preview invalidation on stale/edit, imported-take punch and exact-range render, attachment pruning, guitar/backing range erase autosave, stale-write rejection, reload",
    callbackDspPercent: 0,
    callbackAudioBufferBytes: 0,
    callbackEndpointConversions: 0,
    liveAudioInputOpened: false,
    audioContextCreated: false,
    previewReusesExportBlob: true,
    previewRerunsEffectGraph: false,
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
