import {
  createSessionProjectDocument,
  SESSION_PROJECT_LIMITS,
} from "./session_project_document.mjs";
import {
  eraseSessionBackingInterval,
  eraseSessionProjectInterval,
  punchSessionProjectTake,
} from "./session_project_edit.mjs";
import { restoreSessionTakeFiles } from "./session_recorder_manifest.mjs";
import { inspectPcm16WavBlob } from "./session_recorder_wav.mjs";
import { createSessionProjectStore } from "./session_project_store.mjs";
import { renderSessionMixWav } from "./session_project_mix.mjs";

const TRACK_LABELS = Object.freeze({
  "guitar-1": "Guitar 1",
  "guitar-2": "Guitar 2",
  [SESSION_PROJECT_LIMITS.backingTrackId]: "Backing",
});

/** Build a v1 project containing the complete validated take on Guitar 1. */
export function createSessionProjectFromTake(take, sessionId = globalThis.crypto.randomUUID()) {
  if (take === null || typeof take !== "object" ||
      typeof take.takeId !== "string" || !Number.isSafeInteger(take.frames) ||
      !Number.isSafeInteger(take.sampleRate) ||
      !(take.manifestBlob instanceof Blob) || !(take.dryBlob instanceof Blob) ||
      !(take.processedBlob instanceof Blob) || !(take.toneBlob instanceof Blob) ||
      typeof take.manifestBlob.name !== "string" || typeof take.dryBlob.name !== "string" ||
      typeof take.processedBlob.name !== "string" || typeof take.toneBlob.name !== "string") {
    throw new TypeError("Create a session project from one validated local take first.");
  }
  const knownTakes = new Map([[take.takeId, {
    takeId: take.takeId,
    manifestFilename: take.manifestBlob.name,
    sampleRate: take.sampleRate,
    frames: take.frames,
  }]]);
  const document = createSessionProjectDocument({
    sessionId,
    sampleRate: take.sampleRate,
    takeIds: [take.takeId],
    segments: [{
      takeId: take.takeId,
      trackId: "guitar-1",
      timelineStartFrame: 0,
      sourceStartFrame: 0,
      frames: take.frames,
    }],
  }, knownTakes);
  return Object.freeze({
    document,
    takeFiles: Object.freeze([Object.freeze({
      takeId: take.takeId,
      manifestBlob: take.manifestBlob,
      dryBlob: take.dryBlob,
      processedBlob: take.processedBlob,
      toneBlob: take.toneBlob,
    })]),
    backingFiles: Object.freeze([]),
  });
}

/** Parse an ordered, half-open [start, end) integer-frame interval. */
export function parseSessionProjectFrameRange(startText, endText, durationFrames) {
  if (!Number.isSafeInteger(durationFrames) || durationFrames < 1) {
    throw new RangeError("Session duration must be a positive frame count.");
  }
  const parseFrame = (value, label) => {
    if (typeof value !== "string" || !/^(0|[1-9][0-9]*)$/u.test(value)) {
      throw new RangeError(`${label} must be a nonnegative integer frame.`);
    }
    const frame = Number(value);
    if (!Number.isSafeInteger(frame)) {
      throw new RangeError(`${label} must be a safe integer frame.`);
    }
    return frame;
  };
  const startFrame = parseFrame(startText, "Start");
  const endFrame = parseFrame(endText, "End");
  if (endFrame <= startFrame) {
    throw new RangeError("End frame must be after start frame.");
  }
  if (endFrame > durationFrames) {
    throw new RangeError("The frame range cannot exceed the session duration.");
  }
  return Object.freeze({ startFrame, endFrame });
}

function requireElement(root, id) {
  const element = root.querySelector(`#${id}`);
  if (!element) throw new Error(`Session editor is missing #${id}.`);
  return element;
}

function takeInputs(loaded, document = loaded.document) {
  const required = new Set(document.takes.map((take) => take.take_id));
  return [...loaded.takeFiles]
    .filter(([takeId]) => required.has(takeId))
    .map(([takeId, files]) => ({
      takeId,
      manifestBlob: files.manifestBlob,
      dryBlob: files.dryBlob,
      processedBlob: files.processedBlob,
      toneBlob: files.toneBlob,
    }));
}

function backingInputs(loaded, document = loaded.document) {
  const required = new Set(document.schema_version === 2
    ? document.backing_track.sources.map((source) => source.source_id)
    : []);
  return [...loaded.backingFiles]
    .filter(([sourceId]) => required.has(sourceId))
    .map(([sourceId, file]) => ({
      sourceId,
      fileName: file.fileName,
      blob: file.blob,
    }));
}

async function validateProjectAttachments(loaded) {
  const document = loaded.document;
  const knownTakes = new Map(document.takes.map((take) => {
    const attached = loaded.takeFiles.get(take.take_id);
    if (!attached) throw new TypeError("A project take attachment is missing.");
    return [take.take_id, {
      takeId: take.take_id,
      manifestFilename: attached.manifestFilename,
      sampleRate: document.sample_rate_hz,
      frames: take.frames,
    }];
  }));
  const knownBackings = new Map();
  for (const source of document.backing_track?.sources ?? []) {
    const attached = loaded.backingFiles.get(source.source_id);
    if (!attached) throw new TypeError("A project backing attachment is missing.");
    const wav = await inspectPcm16WavBlob(attached.blob);
    knownBackings.set(source.source_id, {
      sourceId: source.source_id,
      fileName: attached.fileName,
      byteLength: attached.blob.size,
      sampleRate: wav.sampleRate,
      channels: wav.channels,
      frames: wav.frames,
    });
  }
  return { knownTakes, knownBackings };
}

/** Render the validated project mix offline to stereo PCM16 WAV. */
export async function renderSessionProjectWav(loaded, { startFrame, endFrame }) {
  if (loaded === null || typeof loaded !== "object" ||
      loaded.document === null || typeof loaded.document !== "object" ||
      !(loaded.takeFiles instanceof Map) || !(loaded.backingFiles instanceof Map)) {
    throw new TypeError("A loaded session project with its local attachments is required.");
  }
  const { knownTakes, knownBackings } = await validateProjectAttachments(loaded);
  return renderSessionMixWav({
    document: loaded.document,
    knownTakes,
    knownBackings,
    takeFiles: loaded.takeFiles,
    backingFiles: loaded.backingFiles,
    startFrame,
    endFrame,
  });
}

/** Keep an offline export bound to one saved project revision. */
export async function renderCurrentSessionProjectWav({
  store,
  loaded,
  range,
  render = renderSessionProjectWav,
}) {
  if (!store || typeof store.load !== "function" ||
      loaded === null || typeof loaded !== "object" ||
      loaded.document === null || typeof loaded.document !== "object" ||
      typeof render !== "function") {
    throw new TypeError("A project store, loaded session project, and renderer are required.");
  }
  const requireCurrentRevision = async () => {
    const latest = await store.load(loaded.document.session_id);
    if (!latest || latest.updatedAt !== loaded.updatedAt) {
      const error = new Error(
        "The project changed since it was loaded. Reload it before exporting.",
      );
      error.code = "SESSION_PROJECT_REVISION_CHANGED";
      throw error;
    }
  };
  await requireCurrentRevision();
  const result = await render(loaded, range);
  await requireCurrentRevision();
  return result;
}

function laneSegments(document, trackId) {
  return trackId === SESSION_PROJECT_LIMITS.backingTrackId
    ? document.backing_track?.segments ?? []
    : document.segments.filter((segment) => segment.track_id === trackId);
}

function segmentLines(document, trackId) {
  const segments = laneSegments(document, trackId);
  return segments.map((segment) => {
    const start = segment.timeline_start_frame;
    const end = start + segment.frames;
    const sourceStart = segment.source_start_frame;
    return `${start}–${end} frames · source ${sourceStart}–${sourceStart + segment.frames}`;
  });
}

/** Bind the standalone local-only editor page to its controls. */
export function mountSessionProjectEditor(root, {
  store = createSessionProjectStore(),
  sessionIdFactory = () => globalThis.crypto.randomUUID(),
} = {}) {
  const takeInput = requireElement(root, "session-take-files");
  const createButton = requireElement(root, "create-session-project");
  const projectSelect = requireElement(root, "session-project-list");
  const loadButton = requireElement(root, "load-session-project");
  const trackSelect = requireElement(root, "session-track-select");
  const startInput = requireElement(root, "session-range-start");
  const endInput = requireElement(root, "session-range-end");
  const eraseButton = requireElement(root, "erase-session-range");
  const punchButton = requireElement(root, "punch-session-take");
  const exportButton = requireElement(root, "export-session-mix");
  const downloadLink = requireElement(root, "download-session-mix");
  const retryButton = requireElement(root, "retry-session-save");
  const status = requireElement(root, "session-editor-status");
  const summary = requireElement(root, "session-editor-summary");
  const timeline = requireElement(root, "session-editor-timeline");
  const current = requireElement(root, "current-session-id");
  const refreshButton = requireElement(root, "refresh-session-projects");

  const state = {
    take: null,
    loaded: null,
    document: null,
    dirty: false,
    conflict: false,
    busy: false,
    exportUrl: "",
    pendingTakeFiles: [],
  };

  function clearExport() {
    const view = root.ownerDocument.defaultView;
    if (state.exportUrl) view.URL.revokeObjectURL(state.exportUrl);
    state.exportUrl = "";
    downloadLink.removeAttribute("href");
    downloadLink.removeAttribute("download");
    downloadLink.hidden = true;
  }

  function setStatus(message, stateName = "info") {
    status.textContent = message;
    status.dataset.state = stateName;
  }

  function renderTimeline(document) {
    timeline.replaceChildren();
    if (!document) {
      summary.textContent = "No session project is open.";
      current.dataset.sessionId = "";
      current.textContent = "No project loaded";
      startInput.value = "0";
      endInput.value = "0";
      trackSelect.disabled = true;
      startInput.disabled = true;
      endInput.disabled = true;
      eraseButton.disabled = true;
      punchButton.disabled = true;
      exportButton.disabled = true;
      downloadLink.hidden = true;
      retryButton.hidden = true;
      return;
    }

    const duration = document.duration_frames;
    summary.textContent = `Session ${document.session_id} · ${document.sample_rate_hz} Hz · ` +
      `${duration} frames (${(duration / document.sample_rate_hz).toFixed(3)} s) · ` +
      `${document.schema_version === 2 ? "v2 with backing lane" : "v1"}`;
    current.dataset.sessionId = document.session_id;
    current.textContent = document.session_id;
    for (const [trackId, label] of Object.entries(TRACK_LABELS)) {
      const section = root.ownerDocument.createElement("section");
      section.className = "session-lane";
      const heading = root.ownerDocument.createElement("h2");
      heading.textContent = label;
      section.append(heading);
      const list = root.ownerDocument.createElement("ol");
      const lines = segmentLines(document, trackId);
      if (lines.length === 0) {
        const item = root.ownerDocument.createElement("li");
        item.textContent = "Empty";
        list.append(item);
      } else {
        for (const line of lines) {
          const item = root.ownerDocument.createElement("li");
          item.textContent = line;
          list.append(item);
        }
      }
      section.append(list);
      timeline.append(section);
    }
    if (endInput.value === "0" || Number(endInput.value) > duration) {
      startInput.value = "0";
      endInput.value = String(duration);
    }
    const backingOption = trackSelect.querySelector(
      `option[value="${SESSION_PROJECT_LIMITS.backingTrackId}"]`,
    );
    if (backingOption) {
      backingOption.disabled = document.schema_version !== 2;
      if (backingOption.disabled && trackSelect.value === backingOption.value) {
        trackSelect.value = "guitar-1";
      }
    }
    takeInput.disabled = state.busy;
    createButton.disabled = state.busy || state.take === null;
    loadButton.disabled = state.busy || projectSelect.options.length === 0;
    trackSelect.disabled = state.busy;
    startInput.disabled = state.busy;
    endInput.disabled = state.busy;
    eraseButton.disabled = state.busy || state.dirty || state.conflict;
    punchButton.disabled = state.busy || state.take === null || !state.loaded ||
      state.dirty || state.conflict ||
      (state.loaded && state.take && state.loaded.takeFiles.has(state.take.takeId)) ||
      trackSelect.value === SESSION_PROJECT_LIMITS.backingTrackId;
    exportButton.disabled = state.busy || state.conflict || state.dirty;
    retryButton.hidden = !state.dirty || state.conflict || state.busy;
  }

  async function refreshProjects(selectSessionId = "") {
    const projects = await store.list();
    projectSelect.replaceChildren();
    for (const project of projects) {
      const option = root.ownerDocument.createElement("option");
      option.value = project.sessionId;
      option.textContent = `${project.sessionId} · ${project.durationFrames} frames · ` +
        `${project.takeCount} take(s)`;
      projectSelect.append(option);
    }
    if (selectSessionId) projectSelect.value = selectSessionId;
    loadButton.disabled = projects.length === 0 || state.busy;
    return projects;
  }

  async function loadSelectedProject() {
    if (!projectSelect.value) return;
    const loaded = await store.load(projectSelect.value);
    if (!loaded) throw new Error("Selected session project no longer exists.");
    clearExport();
    state.loaded = loaded;
    state.document = loaded.document;
    state.pendingTakeFiles = [];
    state.dirty = false;
    state.conflict = false;
    startInput.value = "0";
    endInput.value = String(loaded.document.duration_frames);
    renderTimeline(state.document);
    setStatus("Project loaded from this browser's local storage.", "loaded");
  }

  async function saveDraft() {
    if (!state.loaded || !state.document || !state.dirty) return;
    try {
      const takeFiles = takeInputs(state.loaded, state.document);
      const savedTakeIds = new Set(takeFiles.map((take) => take.takeId));
      const requiredTakeIds = new Set(state.document.takes.map((take) => take.take_id));
      for (const take of state.pendingTakeFiles) {
        if (requiredTakeIds.has(take.takeId) && !savedTakeIds.has(take.takeId)) {
          takeFiles.push(take);
          savedTakeIds.add(take.takeId);
        }
      }
      await store.saveIfUnchanged({
        document: state.document,
        takeFiles,
        backingFiles: backingInputs(state.loaded, state.document),
        expectedUpdatedAt: state.loaded.updatedAt,
      });
      const refreshed = await store.load(state.document.session_id);
      if (!refreshed) throw new Error("Saved project disappeared from local storage.");
      state.loaded = refreshed;
      state.document = refreshed.document;
      state.dirty = false;
      state.conflict = false;
      state.pendingTakeFiles = [];
      await refreshProjects(refreshed.document.session_id);
      renderTimeline(state.document);
      setStatus("Edit saved locally.", "saved");
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      state.conflict = message.includes("changed since it was loaded");
      renderTimeline(state.document);
      if (state.conflict) {
        setStatus("This project changed in another tab. Reload it before making more edits.",
          "conflict");
      } else {
        setStatus(`Edit is still unsaved: ${message}`, "error");
      }
    }
  }

  takeInput.addEventListener("change", async () => {
    state.take = null;
    createButton.disabled = true;
    try {
      state.take = await restoreSessionTakeFiles([...takeInput.files]);
      if (state.loaded?.takeFiles.has(state.take.takeId)) {
        state.take = null;
        throw new TypeError("That take is already attached to this project; import a different take.");
      }
      createButton.disabled = false;
      renderTimeline(state.document);
      setStatus(`Validated one ${state.take.sampleRate} Hz take · ${state.take.frames} frames.`,
        "take-ready");
    } catch (error) {
      renderTimeline(state.document);
      setStatus(error instanceof Error ? error.message : String(error), "error");
    }
  });

  trackSelect.addEventListener("change", () => renderTimeline(state.document));

  punchButton.addEventListener("click", async () => {
    if (!state.loaded || !state.document || !state.take || state.busy ||
        state.dirty || state.conflict) return;
    const importedTake = state.take;
    try {
      if (trackSelect.value === SESSION_PROJECT_LIMITS.backingTrackId) {
        throw new TypeError("Punch an imported processed take onto Guitar 1 or Guitar 2.");
      }
      if (state.loaded.takeFiles.has(importedTake.takeId)) {
        throw new TypeError("That take is already attached to this project; import a different take.");
      }
      if (importedTake.sampleRate !== state.document.sample_rate_hz) {
        throw new TypeError("The imported take sample rate must match the session project.");
      }
      const range = parseSessionProjectFrameRange(
        startInput.value, endInput.value, state.document.duration_frames,
      );
      const frames = range.endFrame - range.startFrame;
      if (frames > importedTake.frames) {
        throw new RangeError("The imported take is shorter than the selected punch range.");
      }

      state.busy = true;
      refreshButton.disabled = true;
      renderTimeline(state.document);
      setStatus("Validating the imported take and replacing the selected guitar range…", "saving");
      const { knownTakes, knownBackings } = await validateProjectAttachments(state.loaded);
      knownTakes.set(importedTake.takeId, {
        takeId: importedTake.takeId,
        manifestFilename: importedTake.manifestBlob.name,
        sampleRate: importedTake.sampleRate,
        frames: importedTake.frames,
      });
      state.document = punchSessionProjectTake(state.document, {
        takeId: importedTake.takeId,
        trackId: trackSelect.value,
        timelineStartFrame: range.startFrame,
        sourceStartFrame: 0,
        frames,
      }, knownTakes, knownBackings);
      state.pendingTakeFiles = [{
        takeId: importedTake.takeId,
        manifestBlob: importedTake.manifestBlob,
        dryBlob: importedTake.dryBlob,
        processedBlob: importedTake.processedBlob,
        toneBlob: importedTake.toneBlob,
      }];
      state.dirty = true;
      clearExport();
      renderTimeline(state.document);
      setStatus("Saving the punched take range…", "saving");
      await saveDraft();
    } catch (error) {
      setStatus(error instanceof Error ? error.message : String(error), "error");
    } finally {
      state.busy = false;
      refreshButton.disabled = false;
      loadButton.disabled = projectSelect.options.length === 0;
      renderTimeline(state.document);
    }
  });

  createButton.addEventListener("click", async () => {
    if (!state.take) return;
    createButton.disabled = true;
    try {
      const project = createSessionProjectFromTake(state.take, sessionIdFactory());
      await store.save(project);
      await refreshProjects(project.document.session_id);
      await loadSelectedProject();
      setStatus("Project created and saved locally. Editing stays outside audio playback.",
        "saved");
    } catch (error) {
      setStatus(error instanceof Error ? error.message : String(error), "error");
    } finally {
      createButton.disabled = state.take === null;
    }
  });

  refreshButton.addEventListener("click", async () => {
    try {
      await refreshProjects(state.document?.session_id ?? "");
      setStatus("Local project list refreshed.", "loaded");
    } catch (error) {
      setStatus(error instanceof Error ? error.message : String(error), "error");
    }
  });

  loadButton.addEventListener("click", async () => {
    try {
      await loadSelectedProject();
    } catch (error) {
      setStatus(error instanceof Error ? error.message : String(error), "error");
    }
  });

  eraseButton.addEventListener("click", async () => {
    if (!state.loaded || !state.document || state.conflict) return;
    if (state.busy) return;
    try {
      const range = parseSessionProjectFrameRange(
        startInput.value, endInput.value, state.document.duration_frames,
      );
      if (laneSegments(state.document, trackSelect.value).length === 0) {
        setStatus("The selected lane is empty; choose a lane with recorded segments.", "error");
        return;
      }
      state.busy = true;
      refreshButton.disabled = true;
      renderTimeline(state.document);
      setStatus("Validating attached sources and applying the range…", "saving");
      const { knownTakes, knownBackings } = await validateProjectAttachments(state.loaded);
      const trackId = trackSelect.value;
      const nextDocument = trackId === SESSION_PROJECT_LIMITS.backingTrackId
        ? eraseSessionBackingInterval(state.document, range, knownTakes, knownBackings)
        : eraseSessionProjectInterval(
          state.document, { trackId, ...range }, knownTakes, knownBackings,
        );
      state.document = nextDocument;
      state.dirty = true;
      clearExport();
      renderTimeline(state.document);
      setStatus("Saving selected range…", "saving");
      await saveDraft();
    } catch (error) {
      setStatus(error instanceof Error ? error.message : String(error), "error");
    } finally {
      state.busy = false;
      refreshButton.disabled = false;
      loadButton.disabled = projectSelect.options.length === 0;
      renderTimeline(state.document);
    }
  });

  retryButton.addEventListener("click", async () => {
    if (state.busy) return;
    state.busy = true;
    refreshButton.disabled = true;
    renderTimeline(state.document);
    await saveDraft();
    state.busy = false;
    refreshButton.disabled = false;
    loadButton.disabled = projectSelect.options.length === 0;
    renderTimeline(state.document);
  });

  exportButton.addEventListener("click", async () => {
    if (!state.loaded || !state.document || state.busy || state.dirty || state.conflict) return;
    let range;
    try {
      range = parseSessionProjectFrameRange(
        startInput.value, endInput.value, state.document.duration_frames,
      );
    } catch (error) {
      setStatus(error instanceof Error ? error.message : String(error), "error");
      return;
    }
    state.busy = true;
    refreshButton.disabled = true;
    clearExport();
    renderTimeline(state.document);
    setStatus("Rendering an offline stereo mix from the local session WAVs…", "rendering");
    try {
      const result = await renderCurrentSessionProjectWav({
        store,
        loaded: state.loaded,
        range,
      });
      const view = root.ownerDocument.defaultView;
      state.exportUrl = view.URL.createObjectURL(result.wav);
      downloadLink.href = state.exportUrl;
      downloadLink.download = `multifx-session-${state.document.session_id}-` +
        `${result.startFrame}-${result.endFrame}.wav`;
      downloadLink.hidden = false;
      const tracks = result.trackIds.map((trackId) => TRACK_LABELS[trackId] ?? trackId);
      setStatus(`Prepared ${result.frames} frames at ${result.sampleRate} Hz · ` +
        `${result.wavBytes} bytes · ${tracks.join(", ")}. Download the WAV below.`,
      "export-ready");
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      if (error?.code === "SESSION_PROJECT_REVISION_CHANGED") state.conflict = true;
      setStatus(message, state.conflict ? "conflict" : "error");
    } finally {
      state.busy = false;
      refreshButton.disabled = false;
      loadButton.disabled = projectSelect.options.length === 0;
      renderTimeline(state.document);
    }
  });

  root.ownerDocument.defaultView.addEventListener("pagehide", clearExport, { once: true });

  const databaseName = new URLSearchParams(root.ownerDocument.defaultView.location.search)
    .get("db");
  if (databaseName) store = createSessionProjectStore({ databaseName });
  loadButton.disabled = true;
  createButton.disabled = true;
  renderTimeline(null);
  setStatus("Opening local project storage…", "loading");
  refreshProjects().then(() => {
    root.dataset.ready = "true";
    setStatus("Ready. Session files stay in this browser; no audio device is opened.", "ready");
  }).catch((error) => {
    setStatus(error instanceof Error ? error.message : String(error), "error");
  });

  return Object.freeze({
    refresh: refreshProjects,
    load: loadSelectedProject,
  });
}

if (typeof document !== "undefined") {
  const editorRoot = document.querySelector("#session-project-editor");
  if (editorRoot) mountSessionProjectEditor(editorRoot);
}
