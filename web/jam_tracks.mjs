import { CHROMATIC_KEYS, JAM_SCALES } from "./jam_fretboard.js";
import {
  JAM_CATALOGUE_MAX_BYTES,
  JAM_CATALOGUE_MAX_ENTRIES,
  parseJamCatalogueJson,
  readJamCatalogue,
  serializeJamCatalogue,
  writeJamCatalogue,
} from "./jam_catalogue.mjs";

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
  catalogueStorage = globalThis.localStorage,
  createDownloadURL = (blob) => URL.createObjectURL(blob),
  revokeDownloadURL = (url) => URL.revokeObjectURL(url),
} = {}) {
  if (!root || !keySelect || !scaleSelect) {
    throw new Error("JAM tracks require a root and the existing key/scale selectors.");
  }
  instances.get(root)?.destroy();

  const tracks = [];
  let catalogueEntries = [];
  let catalogueReadError = null;
  try {
    catalogueEntries = readJamCatalogue(catalogueStorage);
  } catch (error) {
    catalogueReadError = error;
  }
  let nextTrackId = 1;
  let nextCatalogueId = 1;
  let catalogueVisibleLimit = 100;
  let currentTrackId = null;
  let disposed = false;
  const catalogueDownloadTimers = new Map();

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

  const catalogueSection = create("section", "jam-catalogue");
  catalogueSection.setAttribute("aria-label", "Local JAM metadata catalogue");
  const catalogueHeading = create("h4", "jam-catalogue-heading", "Local metadata catalogue");
  const catalogueHelp = create(
    "p",
    "hint",
    "Stores metadata only in this browser. Audio is never stored here; attach each local file yourself when you want to play it. Imported HTTPS references are inert text and are never fetched.",
  );
  const catalogueTools = create("div", "jam-catalogue-tools");
  const catalogueImportInput = create("input", "");
  catalogueImportInput.id = "jam-catalogue-import";
  catalogueImportInput.type = "file";
  catalogueImportInput.accept = ".json,application/json";
  const catalogueImportLabel = labeledControl("Import user catalogue JSON", catalogueImportInput);
  const catalogueSearch = create("input", "");
  catalogueSearch.id = "jam-catalogue-search";
  catalogueSearch.type = "search";
  catalogueSearch.autocomplete = "off";
  catalogueSearch.placeholder = "Search saved metadata";
  catalogueSearch.setAttribute("aria-label", "Search local catalogue metadata");
  const catalogueSearchLabel = labeledControl("Search saved metadata", catalogueSearch);
  const catalogueExportButton = create("button", "button", "Export catalogue JSON");
  catalogueExportButton.id = "jam-catalogue-export";
  catalogueExportButton.type = "button";
  catalogueExportButton.disabled = catalogueEntries.length === 0;
  catalogueTools.append(catalogueImportLabel, catalogueExportButton);
  const catalogueList = create("ul", "jam-catalogue-list");
  catalogueList.id = "jam-catalogue-list";
  catalogueList.setAttribute("aria-label", "Saved local JAM metadata");
  const catalogueSummary = create("p", "jam-catalogue-details", "");
  catalogueSummary.setAttribute("aria-live", "polite");
  const catalogueMoreButton = create("button", "button", "Show 100 more entries");
  catalogueMoreButton.id = "jam-catalogue-show-more";
  catalogueMoreButton.type = "button";
  catalogueMoreButton.hidden = true;
  catalogueSection.append(
    catalogueHeading,
    catalogueHelp,
    catalogueTools,
    catalogueSearchLabel,
    catalogueSummary,
    catalogueList,
    catalogueMoreButton,
  );
  root.append(catalogueSection);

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

  const status = create(
    "p",
    "jam-track-status",
    catalogueReadError
      ? "Could not read the saved JAM catalogue. Import a valid JSON catalogue to replace the unreadable copy."
      : "No local backing tracks loaded.",
  );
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

  function renderCatalogueRows() {
    catalogueExportButton.disabled = catalogueEntries.length === 0;
    const query = catalogueSearch.value.trim().toLocaleLowerCase();
    const matches = query
      ? catalogueEntries.filter((entry) => [
        entry.id,
        entry.title,
        entry.creator,
        entry.style,
        entry.key,
        entry.mode,
        entry.bpm === null ? "" : String(entry.bpm),
        entry.suggestedScale,
        entry.fileNameHint,
      ].some((value) => value.toLocaleLowerCase().includes(query)))
      : catalogueEntries;
    const visible = matches.slice(0, catalogueVisibleLimit);
    catalogueSummary.textContent = `Showing ${visible.length} of ${matches.length} matches (${catalogueEntries.length} saved).`;
    catalogueMoreButton.hidden = visible.length >= matches.length;
    catalogueList.replaceChildren();
    if (matches.length === 0) {
      catalogueList.append(create("li", "jam-track-empty", catalogueEntries.length
        ? "No catalogue entries match this search."
        : "No saved metadata. Add it from a loaded local track or import your own JSON file."));
      return;
    }
    for (const entry of visible) {
      const row = create("li", "jam-catalogue-row");
      row.dataset.catalogueId = entry.id;
      const title = create("h5", "jam-catalogue-title", entry.title);
      const details = [entry.creator, entry.style, entry.key ? CHROMATIC_KEYS.find((item) => String(item.value) === entry.key)?.name : "", entry.bpm ? `${entry.bpm} BPM` : ""]
        .filter(Boolean)
        .join(" · ");
      row.append(title, create("p", "jam-catalogue-details", details || "No optional metadata"));
      if (entry.suggestedScale) {
        const scaleName = JAM_SCALES.find((scale) => scale.id === entry.suggestedScale)?.name || entry.suggestedScale;
        row.append(create("p", "jam-catalogue-details", `Suggested guide: ${scaleName}`));
      }
      if (entry.fileNameHint) {
        row.append(create("p", "jam-catalogue-details", `File hint: ${entry.fileNameHint} · choose a file to attach it`));
      }
      if (entry.referenceUrl) {
        row.append(create("p", "jam-catalogue-details", `Reference (not opened): ${entry.referenceUrl}`));
      }

      const actions = create("div", "jam-catalogue-actions");
      const attachButton = create("button", "button", "Attach local audio");
      attachButton.type = "button";
      attachButton.dataset.action = "attach-catalogue-audio";
      const attachInput = create("input", "");
      attachInput.type = "file";
      attachInput.accept = "audio/*,.mp3,.wav,.flac,.aif,.aiff,.ogg,.oga,.opus,.m4a,.aac";
      attachInput.hidden = true;
      attachButton.addEventListener("click", () => attachInput.click());
      attachInput.addEventListener("change", () => {
        const file = attachInput.files?.[0];
        attachInput.value = "";
        if (!file) return;
        if (!isAudioFile(file)) {
          updateStatus("That local file is unsupported, empty, or larger than 512 MiB.");
          return;
        }
        if (tracks.length >= MAX_TRACKS) {
          updateStatus("The page session already has the 50-track limit.");
          return;
        }
        const track = {
          id: nextTrackId++,
          file,
          url: createObjectURL(file),
          catalogueEntryId: entry.id,
          metadata: {
            style: entry.style,
            key: entry.key,
            scale: entry.suggestedScale,
            tempo: entry.bpm === null ? "" : String(entry.bpm),
          },
        };
        createTrackRow(track);
        tracks.push(track);
        rebuildFilters();
        updateStatus(`Attached ${file.name} from your local device. Playback has not started.`);
      });

      const removeButton = create("button", "button", "Remove metadata");
      removeButton.type = "button";
      removeButton.addEventListener("click", () => {
        const next = catalogueEntries.filter((item) => item.id !== entry.id);
        try {
          catalogueEntries = writeJamCatalogue(catalogueStorage, next);
          renderCatalogueRows();
          updateStatus(`Removed “${entry.title}” from the local metadata catalogue. Attached session tracks remain loaded.`);
        } catch {
          updateStatus("Could not save the catalogue change. The previous saved catalogue was kept.");
        }
      });
      actions.append(attachButton, attachInput, removeButton);
      row.append(actions);
      catalogueList.append(row);
    }
  }

  function saveTrackMetadata(track) {
    const existing = track.catalogueEntryId
      ? catalogueEntries.find((entry) => entry.id === track.catalogueEntryId)
      : null;
    let id = existing?.id;
    if (!id) {
      do {
        id = `track-${Date.now().toString(36)}-${(nextCatalogueId++).toString(36)}`;
      } while (catalogueEntries.some((entry) => entry.id === id));
    }
    const title = track.file.name.replace(/\.[^.]+$/u, "").trim();
    const style = track.metadata.style.trim();
    if (!title || !style) {
      updateStatus("Enter a title in the audio filename and a style before saving this track to the catalogue.");
      return;
    }
    if ([...title].length > 240) {
      updateStatus("The saved title must be at most 240 characters. Shorten the audio filename first.");
      return;
    }
    const entry = {
      id,
      title,
      creator: "",
      style,
      key: track.metadata.key,
      mode: "",
      bpm: track.metadata.tempo === "" ? null : Number(track.metadata.tempo),
      suggestedScale: track.metadata.scale,
      referenceUrl: "",
      fileNameHint: track.file.name,
    };
    const next = existing
      ? catalogueEntries.map((item) => item.id === id ? entry : item)
      : [...catalogueEntries, entry];
    if (next.length > JAM_CATALOGUE_MAX_ENTRIES) {
      updateStatus(`The local catalogue is limited to ${JAM_CATALOGUE_MAX_ENTRIES} entries.`);
      return;
    }
    try {
      catalogueEntries = writeJamCatalogue(catalogueStorage, next);
      track.catalogueEntryId = id;
      track.saveButton.textContent = "Update catalogue entry";
      renderCatalogueRows();
      updateStatus(`Saved “${title}” metadata locally. The audio file itself was not saved.`);
    } catch {
      updateStatus("Could not save the catalogue. The previous saved catalogue was kept.");
    }
  }

  function importCatalogueFile() {
    const file = catalogueImportInput.files?.[0];
    catalogueImportInput.value = "";
    if (!file) return;
    if (file.size > JAM_CATALOGUE_MAX_BYTES) {
      updateStatus(`Catalogue JSON must not exceed ${JAM_CATALOGUE_MAX_BYTES} bytes.`);
      return;
    }
    void file.text().then((text) => {
      let imported;
      try {
        imported = parseJamCatalogueJson(text);
      } catch (error) {
        updateStatus(error.message);
        return;
      }
      const combined = catalogueReadError ? imported : [...catalogueEntries];
      if (!catalogueReadError) {
        const byId = new Map(combined.map((entry) => [entry.id, entry]));
        for (const entry of imported) byId.set(entry.id, entry);
        if (byId.size > JAM_CATALOGUE_MAX_ENTRIES) {
          updateStatus(`Merged catalogue would exceed ${JAM_CATALOGUE_MAX_ENTRIES} entries.`);
          return;
        }
        combined.splice(0, combined.length, ...byId.values());
      }
      try {
        catalogueEntries = writeJamCatalogue(catalogueStorage, combined);
        catalogueReadError = null;
        renderCatalogueRows();
        updateStatus(`Imported ${imported.length} metadata entr${imported.length === 1 ? "y" : "ies"}; matching IDs were updated. Audio was not imported or attached.`);
      } catch {
        updateStatus("Could not save the imported catalogue. The previous saved catalogue was kept.");
      }
    }).catch(() => updateStatus("Could not read that local catalogue file."));
  }

  function exportCatalogue() {
    let url;
    try {
      const json = serializeJamCatalogue(catalogueEntries);
      url = createDownloadURL(new Blob([json], { type: "application/json;charset=utf-8" }));
    } catch {
      updateStatus("Could not prepare the catalogue export.");
      return;
    }
    const anchor = create("a", "");
    anchor.href = url;
    anchor.download = "multifx-jam-catalogue.json";
    anchor.hidden = true;
    root.append(anchor);
    anchor.click();
    anchor.remove();
    const timer = window.setTimeout(() => {
      catalogueDownloadTimers.delete(timer);
      revokeDownloadURL(url);
    }, 0);
    catalogueDownloadTimers.set(timer, url);
    updateStatus(`Exported ${catalogueEntries.length} metadata entries. Audio files were not included.`);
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
    if (track.saveButton) track.saveButton.disabled = !track.metadata.style.trim();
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
    const saveButton = create(
      "button",
      "button",
      track.catalogueEntryId ? "Update catalogue entry" : "Save metadata",
    );
    saveButton.type = "button";
    saveButton.dataset.action = "save-catalogue";
    saveButton.disabled = !track.metadata.style.trim();
    const removeButton = create("button", "button", "Remove");
    removeButton.type = "button";
    removeButton.dataset.action = "remove";
    actions.append(playButton, suggestButton, saveButton, removeButton);
    row.append(title, metaControls, actions);

    for (const control of [style, key, scale, tempo]) {
      control.addEventListener("change", () => setTrackMetadata(track, control.dataset.field, control.value));
    }
    playButton.addEventListener("click", () => { void playTrack(track); });
    suggestButton.addEventListener("click", () => setGuideSuggestion(track));
    saveButton.addEventListener("click", () => saveTrackMetadata(track));
    removeButton.addEventListener("click", () => removeTrack(track));
    track.row = row;
    track.suggestButton = suggestButton;
    track.saveButton = saveButton;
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
  catalogueImportInput.addEventListener("change", importCatalogueFile);
  catalogueExportButton.addEventListener("click", exportCatalogue);
  catalogueSearch.addEventListener("input", () => {
    catalogueVisibleLimit = 100;
    renderCatalogueRows();
  });
  catalogueMoreButton.addEventListener("click", () => {
    catalogueVisibleLimit = Math.min(JAM_CATALOGUE_MAX_ENTRIES, catalogueVisibleLimit + 100);
    renderCatalogueRows();
  });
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
  renderCatalogueRows();
  const onBeforeUnload = () => clearTracks();
  window.addEventListener("beforeunload", onBeforeUnload, { once: true });

  const api = Object.freeze({
    get tracks() { return tracks.map((track) => ({ id: track.id, name: track.file.name, ...track.metadata })); },
    destroy() {
      if (disposed) return;
      disposed = true;
      window.removeEventListener("beforeunload", onBeforeUnload);
      for (const [timer, url] of catalogueDownloadTimers) {
        window.clearTimeout(timer);
        revokeDownloadURL(url);
      }
      catalogueDownloadTimers.clear();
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
