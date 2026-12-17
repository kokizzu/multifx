import { CHROMATIC_KEYS, JAM_SCALES } from "./jam_fretboard.js";

const MAX_TRACKS = 50;
const MAX_FILE_BYTES = 512 * 1024 * 1024;
const AUDIO_EXTENSIONS = /\.(?:mp3|wav|flac|aif|aiff|ogg|oga|opus|m4a|aac)$/i;
const instances = new WeakMap();

function create(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function labeledControl(labelText, control, className = "jam-track-control") {
  const label = create("label", className, labelText);
  label.append(control);
  return label;
}

function appendOptions(select, options, placeholder) {
  const blank = create("option", "", placeholder);
  blank.value = "";
  select.append(blank);
  for (const item of options) {
    const option = create("option", "", item.name);
    option.value = String(item.value ?? item.id);
    select.append(option);
  }
}

function isAudioFile(file) {
  return Boolean(file)
    && Number.isFinite(file.size)
    && file.size > 0
    && file.size <= MAX_FILE_BYTES
    && (String(file.type || "").toLowerCase().startsWith("audio/")
      || AUDIO_EXTENSIONS.test(String(file.name || "")));
}

function safeTempo(value) {
  if (value === "") return "";
  const tempo = Number(value);
  return Number.isInteger(tempo) && tempo >= 20 && tempo <= 300 ? String(tempo) : null;
}

function optionForValue(select, value) {
  return [...select.options].find((option) => option.value === String(value));
}

function dispatchChange(control) {
  control.dispatchEvent(new Event("change", { bubbles: true }));
}

export function mountJamTracks(root, {
  keySelect = document.querySelector("#jam-key"),
  scaleSelect = document.querySelector("#jam-scale"),
  createObjectURL = (file) => URL.createObjectURL(file),
  revokeObjectURL = (url) => URL.revokeObjectURL(url),
} = {}) {
  if (!root || !keySelect || !scaleSelect) {
    throw new Error("JAM tracks require a root and the existing key/scale selectors.");
  }
  instances.get(root)?.destroy();

  const tracks = [];
  let nextTrackId = 1;
  let currentTrackId = null;
  let disposed = false;

  root.replaceChildren();
  root.classList.add("jam-track-library");

  const heading = create("div", "jam-track-heading");
  heading.append(create("h3", "", "Backing tracks"));
  heading.append(create(
    "p",
    "hint",
    "Add audio files from your device and enter their style, key, scale, and tempo. Files stay in this page session; nothing is uploaded. Key and tempo filters do not transpose or time-stretch playback.",
  ));
  root.append(heading);

  const fileInput = create("input", "");
  fileInput.id = "jam-track-files";
  fileInput.type = "file";
  fileInput.multiple = true;
  fileInput.accept = "audio/*,.mp3,.wav,.flac,.aif,.aiff,.ogg,.oga,.opus,.m4a,.aac";
  fileInput.setAttribute("aria-describedby", "jam-track-file-help");
  const fileLabel = labeledControl("Add local audio files", fileInput);
  const fileHelp = create(
    "p",
    "hint",
    "Supported file types depend on your browser. Up to 50 tracks, 512 MiB each. Adding a track does not start playback.",
  );
  fileHelp.id = "jam-track-file-help";
  const clearButton = create("button", "button", "Clear list");
  clearButton.id = "jam-track-clear";
  clearButton.type = "button";
  clearButton.disabled = true;
  const importRow = create("div", "jam-track-import");
  importRow.append(fileLabel, fileHelp, clearButton);
  root.append(importRow);

  const filters = create("div", "jam-track-filters");
  filters.setAttribute("aria-label", "Filter backing tracks");
  const styleFilter = create("select", "");
  styleFilter.id = "jam-track-filter-style";
  styleFilter.append(create("option", "", "All styles"));
  styleFilter.value = "";
  const keyFilter = create("select", "");
  keyFilter.id = "jam-track-filter-key";
  keyFilter.append(create("option", "", "All keys"));
  keyFilter.value = "";
  const minTempoFilter = create("input", "");
  minTempoFilter.id = "jam-track-filter-min-bpm";
  minTempoFilter.type = "number";
  minTempoFilter.min = "20";
  minTempoFilter.max = "300";
  minTempoFilter.step = "1";
  minTempoFilter.inputMode = "numeric";
  minTempoFilter.placeholder = "20";
  const maxTempoFilter = create("input", "");
  maxTempoFilter.id = "jam-track-filter-max-bpm";
  maxTempoFilter.type = "number";
  maxTempoFilter.min = "20";
  maxTempoFilter.max = "300";
  maxTempoFilter.step = "1";
  maxTempoFilter.inputMode = "numeric";
  maxTempoFilter.placeholder = "300";
  filters.append(
    labeledControl("Style", styleFilter),
    labeledControl("Key", keyFilter),
    labeledControl("Minimum BPM", minTempoFilter),
    labeledControl("Maximum BPM", maxTempoFilter),
  );
  root.append(filters);

  const player = create("audio", "jam-track-player");
  player.id = "jam-track-player";
  player.controls = true;
  player.preload = "metadata";
  player.volume = 0.8;
  player.setAttribute("aria-label", "Local backing-track player");
  root.append(player);

  const playbackControls = create("div", "jam-track-playback-controls");
  const volume = create("input", "");
  volume.id = "jam-track-volume";
  volume.type = "range";
  volume.min = "0";
  volume.max = "1";
  volume.step = "0.01";
  volume.value = "0.8";
  const volumeOutput = create("output", "", "80%");
  volumeOutput.id = "jam-track-volume-value";
  volumeOutput.htmlFor = volume.id;
  const volumeLabel = labeledControl("Backing volume", volume);
  volumeLabel.append(volumeOutput);

  const loopTrack = create("input", "");
  loopTrack.id = "jam-track-loop";
  loopTrack.type = "checkbox";
  playbackControls.append(volumeLabel);
  playbackControls.append(labeledControl("Loop whole track", loopTrack, "jam-track-check"));

  const abFieldset = create("fieldset", "jam-track-ab");
  const abLegend = create("legend", "", "Repeat a section");
  const abControls = create("div", "jam-track-ab-controls");
  const aPoint = create("input", "");
  aPoint.id = "jam-track-ab-start";
  aPoint.type = "number";
  aPoint.min = "0";
  aPoint.step = "0.1";
  aPoint.placeholder = "0.0";
  aPoint.inputMode = "decimal";
  const bPoint = create("input", "");
  bPoint.id = "jam-track-ab-end";
  bPoint.type = "number";
  bPoint.min = "0.1";
  bPoint.step = "0.1";
  bPoint.placeholder = "30.0";
  bPoint.inputMode = "decimal";
  const setA = create("button", "button", "Set A at playhead");
  setA.type = "button";
  setA.id = "jam-track-set-a";
  const setB = create("button", "button", "Set B at playhead");
  setB.type = "button";
  setB.id = "jam-track-set-b";
  const repeatAB = create("input", "");
  repeatAB.id = "jam-track-loop-ab";
  repeatAB.type = "checkbox";
  repeatAB.disabled = true;
  const repeatABLabel = labeledControl("Repeat A–B", repeatAB, "jam-track-check");
  const aLabel = labeledControl("A (seconds)", aPoint);
  const bLabel = labeledControl("B (seconds)", bPoint);
  abControls.append(aLabel, setA, bLabel, setB, repeatABLabel);
  abFieldset.append(abLegend, abControls);
  playbackControls.append(abFieldset);
  root.append(playbackControls);

  const status = create("p", "jam-track-status", "No local backing tracks loaded.");
  status.id = "jam-track-status";
  status.setAttribute("role", "status");
  status.setAttribute("aria-live", "polite");
  root.append(status);

  const trackList = create("ol", "jam-track-list");
  trackList.id = "jam-track-list";
  trackList.setAttribute("aria-label", "Local backing tracks");
  const emptyState = create("li", "jam-track-empty", "Choose one or more local audio files to build your session list.");
  trackList.append(emptyState);
  root.append(trackList);

  function updateStatus(message) {
    status.textContent = message;
  }

  function visibleTracks() {
    const styleValue = styleFilter.value.trim().toLocaleLowerCase();
    const keyValue = keyFilter.value;
    const minimum = minTempoFilter.value === "" ? null : Number(minTempoFilter.value);
    const maximum = maxTempoFilter.value === "" ? null : Number(maxTempoFilter.value);
    if (minimum !== null && maximum !== null && minimum > maximum) return [];
    return tracks.filter((track) => {
      if (styleValue && track.metadata.style.toLocaleLowerCase() !== styleValue) return false;
      if (keyValue && track.metadata.key !== keyValue) return false;
      if (minimum !== null && (track.metadata.tempo === "" || Number(track.metadata.tempo) < minimum)) return false;
      if (maximum !== null && (track.metadata.tempo === "" || Number(track.metadata.tempo) > maximum)) return false;
      return true;
    });
  }

  function renderTrackRows() {
    const shown = visibleTracks();
    clearButton.disabled = tracks.length === 0;
    trackList.replaceChildren();
    if (shown.length === 0) {
      trackList.append(create("li", "jam-track-empty", tracks.length
        ? "No tracks match these filters."
        : "Choose one or more local audio files to build your session list."));
      return;
    }
    for (const track of shown) trackList.append(track.row);
  }

  function rebuildFilters() {
    const oldStyle = styleFilter.value;
    const oldKey = keyFilter.value;
    styleFilter.replaceChildren(create("option", "", "All styles"));
    const styles = [...new Set(tracks.map((track) => track.metadata.style.trim()).filter(Boolean))]
      .sort((left, right) => left.localeCompare(right));
    for (const style of styles) {
      const option = create("option", "", style);
      option.value = style;
      styleFilter.append(option);
    }
    styleFilter.value = styles.includes(oldStyle) ? oldStyle : "";

    keyFilter.replaceChildren(create("option", "", "All keys"));
    for (const key of CHROMATIC_KEYS) {
      const option = create("option", "", key.name);
      option.value = String(key.value);
      keyFilter.append(option);
    }
    keyFilter.value = CHROMATIC_KEYS.some((key) => String(key.value) === oldKey) ? oldKey : "";
    renderTrackRows();
  }

  function setTrackMetadata(track, field, value) {
    if (field === "style") {
      track.metadata.style = String(value).trim().slice(0, 40);
    } else if (field === "key") {
      const valid = value === "" || CHROMATIC_KEYS.some((key) => String(key.value) === value);
      if (!valid) return;
      track.metadata.key = value;
    } else if (field === "scale") {
      const valid = value === "" || JAM_SCALES.some((scale) => scale.id === value);
      if (!valid) return;
      track.metadata.scale = value;
    } else if (field === "tempo") {
      const parsed = safeTempo(String(value));
      if (parsed === null) {
        updateStatus("Tempo must be a whole number from 20 to 300 BPM.");
        return;
      }
      track.metadata.tempo = parsed;
    }
    updateSuggestionButton(track);
    rebuildFilters();
  }

  function updateSuggestionButton(track) {
    track.suggestButton.disabled = !track.metadata.key || !track.metadata.scale;
  }

  function setGuideSuggestion(track) {
    if (!track.metadata.key || !track.metadata.scale) {
      updateStatus("Enter both a key and scale for this track first.");
      return;
    }
    const keyOption = optionForValue(keySelect, track.metadata.key);
    const scaleOption = optionForValue(scaleSelect, track.metadata.scale);
    if (!keyOption || !scaleOption) {
      updateStatus("The current scale guide does not support this track's key or scale.");
      return;
    }
    keySelect.value = track.metadata.key;
    scaleSelect.value = track.metadata.scale;
    dispatchChange(keySelect);
    dispatchChange(scaleSelect);
    const key = CHROMATIC_KEYS.find((item) => String(item.value) === track.metadata.key)?.name;
    const scale = JAM_SCALES.find((item) => item.id === track.metadata.scale)?.name;
    updateStatus(`Scale guide updated to ${key} ${scale} from user-entered track metadata. No key detection is performed.`);
  }

  function releaseTrack(track) {
    if (!track.url) return;
    if (currentTrackId === track.id) {
      player.pause();
      player.removeAttribute("src");
      player.load();
      currentTrackId = null;
      aPoint.value = "";
      bPoint.value = "";
      repeatAB.checked = false;
      player.loop = false;
      updateABAvailability();
    }
    const url = track.url;
    track.url = "";
    revokeObjectURL(url);
  }

  function removeTrack(track) {
    releaseTrack(track);
    const index = tracks.indexOf(track);
    if (index >= 0) tracks.splice(index, 1);
    rebuildFilters();
    updateStatus(`Removed ${track.file.name}.`);
  }

  function createTrackRow(track) {
    const row = create("li", "jam-track-row");
    row.dataset.trackId = String(track.id);
    const title = create("h4", "jam-track-title", track.file.name);
    const metaControls = create("div", "jam-track-metadata");

    const style = create("input", "");
    style.type = "text";
    style.maxLength = 40;
    style.autocomplete = "off";
    style.value = "";
    style.dataset.field = "style";
    const key = create("select", "");
    key.dataset.field = "key";
    appendOptions(key, CHROMATIC_KEYS, "No key");
    const scale = create("select", "");
    scale.dataset.field = "scale";
    appendOptions(scale, JAM_SCALES.map(({ id, name }) => ({ id, name })), "No scale");
    const tempo = create("input", "");
    tempo.type = "number";
    tempo.min = "20";
    tempo.max = "300";
    tempo.step = "1";
    tempo.inputMode = "numeric";
    tempo.placeholder = "BPM";
    tempo.dataset.field = "tempo";

    metaControls.append(
      labeledControl("Style", style),
      labeledControl("Key", key),
      labeledControl("Scale", scale),
      labeledControl("Tempo (BPM)", tempo),
    );

    const actions = create("div", "jam-track-actions");
    const playButton = create("button", "button", "Play");
    playButton.type = "button";
    playButton.dataset.action = "play";
    const suggestButton = create("button", "button", "Use key and scale");
    suggestButton.type = "button";
    suggestButton.dataset.action = "suggest";
    suggestButton.disabled = true;
    const removeButton = create("button", "button", "Remove");
    removeButton.type = "button";
    removeButton.dataset.action = "remove";
    actions.append(playButton, suggestButton, removeButton);
    row.append(title, metaControls, actions);

    for (const control of [style, key, scale, tempo]) {
      control.addEventListener("change", () => setTrackMetadata(track, control.dataset.field, control.value));
    }
    playButton.addEventListener("click", () => { void playTrack(track); });
    suggestButton.addEventListener("click", () => setGuideSuggestion(track));
    removeButton.addEventListener("click", () => removeTrack(track));
    track.row = row;
    track.suggestButton = suggestButton;
    track.controls = { style, key, scale, tempo };
  }

  async function playTrack(track) {
    if (disposed || !tracks.includes(track)) return;
    currentTrackId = track.id;
    player.pause();
    player.src = track.url;
    player.loop = loopTrack.checked;
    aPoint.value = "";
    bPoint.value = "";
    repeatAB.checked = false;
    updateABAvailability();
    player.load();
    try {
      await player.play();
      updateStatus(`Playing ${track.file.name}. Use “Use key and scale” to update the guide from its metadata.`);
    } catch {
      updateStatus(`Could not play ${track.file.name}. This browser may not support the audio format.`);
    }
  }

  function validABRange() {
    if (!Number.isFinite(player.duration) || player.duration <= 0) return false;
    const a = Number(aPoint.value);
    const b = Number(bPoint.value);
    return aPoint.value !== "" && bPoint.value !== ""
      && Number.isFinite(a) && Number.isFinite(b)
      && a >= 0 && b > a && b <= player.duration;
  }

  function updateABAvailability() {
    const durationReady = currentTrackId !== null && Number.isFinite(player.duration) && player.duration > 0;
    setA.disabled = !durationReady;
    setB.disabled = !durationReady;
    repeatAB.disabled = !validABRange();
    if (!validABRange()) repeatAB.checked = false;
  }

  function onFileInput() {
    const files = [...fileInput.files];
    let added = 0;
    let rejected = 0;
    for (const file of files) {
      if (!isAudioFile(file) || tracks.length >= MAX_TRACKS) {
        rejected += 1;
        continue;
      }
      const url = createObjectURL(file);
      const track = {
        id: nextTrackId++,
        file,
        url,
        metadata: { style: "", key: "", scale: "", tempo: "" },
      };
      createTrackRow(track);
      tracks.push(track);
      added += 1;
    }
    fileInput.value = "";
    rebuildFilters();
    if (rejected) {
      updateStatus(`${added} track${added === 1 ? "" : "s"} added; ${rejected} file${rejected === 1 ? " was" : "s were"} rejected (unsupported, empty, over 512 MiB, or the 50-track limit).`);
    } else if (added) {
      updateStatus(`${added} local track${added === 1 ? "" : "s"} added. Add style, key, scale, and tempo metadata to filter them.`);
    }
  }

  function clearTracks() {
    for (const track of [...tracks]) releaseTrack(track);
    tracks.length = 0;
    rebuildFilters();
    updateStatus("Cleared all local backing tracks.");
  }

  function updateABOnTime() {
    if (repeatAB.checked && validABRange() && player.currentTime >= Number(bPoint.value)) {
      player.currentTime = Number(aPoint.value);
    }
  }

  fileInput.addEventListener("change", onFileInput);
  clearButton.addEventListener("click", clearTracks);
  for (const filter of [styleFilter, keyFilter, minTempoFilter, maxTempoFilter]) {
    filter.addEventListener("input", renderTrackRows);
    filter.addEventListener("change", renderTrackRows);
  }
  volume.addEventListener("input", () => {
    player.volume = Number(volume.value);
    volumeOutput.textContent = `${Math.round(player.volume * 100)}%`;
  });
  loopTrack.addEventListener("change", () => {
    player.loop = loopTrack.checked && !repeatAB.checked;
    if (loopTrack.checked) {
      repeatAB.checked = false;
      updateStatus("Whole-track loop enabled.");
    }
  });
  for (const control of [aPoint, bPoint]) {
    control.addEventListener("input", updateABAvailability);
    control.addEventListener("change", updateABAvailability);
  }
  setA.addEventListener("click", () => {
    if (Number.isFinite(player.currentTime)) aPoint.value = player.currentTime.toFixed(1);
    updateABAvailability();
  });
  setB.addEventListener("click", () => {
    if (Number.isFinite(player.currentTime)) bPoint.value = player.currentTime.toFixed(1);
    updateABAvailability();
  });
  repeatAB.addEventListener("change", () => {
    if (repeatAB.checked && !validABRange()) {
      repeatAB.checked = false;
      updateStatus("Set a valid A–B range within the selected track first.");
      return;
    }
    if (repeatAB.checked) {
      loopTrack.checked = false;
      player.loop = false;
      if (player.currentTime < Number(aPoint.value) || player.currentTime >= Number(bPoint.value)) {
        player.currentTime = Number(aPoint.value);
      }
      updateStatus("Repeating the selected A–B range.");
    }
  });
  player.addEventListener("loadedmetadata", updateABAvailability);
  player.addEventListener("durationchange", updateABAvailability);
  player.addEventListener("timeupdate", updateABOnTime);
  const onBeforeUnload = () => clearTracks();
  window.addEventListener("beforeunload", onBeforeUnload, { once: true });

  const api = Object.freeze({
    get tracks() { return tracks.map((track) => ({ id: track.id, name: track.file.name, ...track.metadata })); },
    destroy() {
      if (disposed) return;
      disposed = true;
      window.removeEventListener("beforeunload", onBeforeUnload);
      clearTracks();
      root.replaceChildren();
      instances.delete(root);
    },
  });
  instances.set(root, api);
  return api;
}

function autoMount() {
  const root = document.querySelector("#jam-tracks");
  if (!root || instances.has(root)) return;
  const status = root.querySelector("[data-jam-tracks-status]");
  try {
    mountJamTracks(root, {
      keySelect: document.querySelector("#jam-key"),
      scaleSelect: document.querySelector("#jam-scale"),
    });
  } catch (error) {
    if (status) status.textContent = `Backing-track player unavailable: ${error.message}`;
    else console.error("JAM backing-track player could not start.", error);
  }
}

if (typeof document !== "undefined") {
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", autoMount, { once: true });
  else autoMount();
}
