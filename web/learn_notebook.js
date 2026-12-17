export const NOTEBOOK_FORMAT = "multifx.learn-notebook";
export const NOTEBOOK_SCHEMA_VERSION = 1;
export const NOTEBOOK_STORAGE_KEY = "multifx.learn-notebook.v1";
export const MAX_NOTEBOOK_ENTRIES = 200;
export const MAX_NOTEBOOK_BYTES = 512 * 1024;

const MAX_SONG_LENGTH = 120;
const MAX_ARTIST_LENGTH = 120;
const MAX_URL_LENGTH = 2048;
const MAX_PARTS = 32;
const MAX_PART_TITLE_LENGTH = 80;
const MAX_PART_NOTE_LENGTH = 500;
const MAX_NOTES_LENGTH = 5000;
const MAX_PRESET_LENGTH = 120;
const PROGRESS_STATES = new Set(["planned", "in-progress", "learned"]);
const PROGRESS_LABELS = Object.freeze({
  planned: "Planned",
  "in-progress": "Learning",
  learned: "Learned",
});

let generatedIdCounter = 0;

function isRecord(value) {
  if (value === null || typeof value !== "object" || Array.isArray(value)) return false;
  const prototype = Object.getPrototypeOf(value);
  return prototype === Object.prototype || prototype === null;
}

function requireRecord(value, label) {
  if (!isRecord(value)) throw new Error(`${label} must be an object.`);
}

function requireExactKeys(value, keys, label) {
  requireRecord(value, label);
  const actual = Object.keys(value).sort();
  const expected = [...keys].sort();
  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    throw new Error(`${label} has missing or unsupported fields.`);
  }
}

function boundedText(value, label, maximum, { required = false } = {}) {
  if (typeof value !== "string") throw new Error(`${label} must be text.`);
  const normalized = value.trim();
  if ((required && !normalized) || normalized.length > maximum) {
    throw new Error(`${label} must contain ${required ? "1–" : "no more than "}${maximum} characters.`);
  }
  return normalized;
}

export function validateLessonUrl(value) {
  const input = boundedText(value, "Lesson URL", MAX_URL_LENGTH);
  if (!input) return "";
  let url;
  try {
    url = new URL(input);
  } catch {
    throw new Error("Lesson URL must be a complete HTTP or HTTPS link.");
  }
  if (!new Set(["http:", "https:"]).has(url.protocol) ||
      url.username !== "" || url.password !== "" || url.hostname === "" ||
      url.href.length > MAX_URL_LENGTH) {
    throw new Error("Lesson URL must use HTTP or HTTPS and contain no embedded credentials.");
  }
  return url.href;
}

export function parseTimestamp(value) {
  const input = boundedText(value, "Part timestamp", 16);
  if (!input) return null;
  const match = /^(?:(\d{1,2}):)?(\d{1,3}):(\d{2})$/.exec(input);
  if (!match) throw new Error("Use mm:ss or hh:mm:ss for a part timestamp.");

  let seconds;
  if (match[1] === undefined) {
    const minutes = Number(match[2]);
    const remainder = Number(match[3]);
    if (remainder > 59) throw new Error("Part timestamp seconds must be below 60.");
    seconds = minutes * 60 + remainder;
  } else {
    const hours = Number(match[1]);
    const minutes = Number(match[2]);
    const remainder = Number(match[3]);
    if (minutes > 59 || remainder > 59) {
      throw new Error("Part timestamp minutes and seconds must be below 60.");
    }
    seconds = hours * 3600 + minutes * 60 + remainder;
  }
  if (seconds > 36000) throw new Error("Part timestamp cannot exceed ten hours.");
  return seconds;
}

function formatTimestamp(seconds) {
  if (seconds === null) return "Time not set";
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const remainder = seconds % 60;
  const two = (number) => String(number).padStart(2, "0");
  return hours > 0 ? `${hours}:${two(minutes)}:${two(remainder)}`
    : `${minutes}:${two(remainder)}`;
}

function validatePart(value, index) {
  requireExactKeys(value, ["label", "timestampSeconds", "note"], `Part ${index + 1}`);
  const label = boundedText(value.label, `Part ${index + 1} title`, MAX_PART_TITLE_LENGTH,
    { required: true });
  const timestampSeconds = value.timestampSeconds;
  if (timestampSeconds !== null &&
      (!Number.isInteger(timestampSeconds) || timestampSeconds < 0 || timestampSeconds > 36000)) {
    throw new Error(`Part ${index + 1} timestamp must be between 0 and 36,000 seconds.`);
  }
  const note = boundedText(value.note, `Part ${index + 1} note`, MAX_PART_NOTE_LENGTH);
  return { label, timestampSeconds, note };
}

function validateEntry(value, index) {
  const label = `Lesson ${index + 1}`;
  requireExactKeys(value, ["id", "song", "artist", "lessonUrl", "parts", "notes",
    "favorite", "progress", "presetLabel"], label);
  if (typeof value.id !== "string" || !/^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$/.test(value.id)) {
    throw new Error(`${label} ID is invalid.`);
  }
  if (!Array.isArray(value.parts) || value.parts.length > MAX_PARTS) {
    throw new Error(`${label} may contain at most ${MAX_PARTS} parts.`);
  }
  if (typeof value.favorite !== "boolean" || !PROGRESS_STATES.has(value.progress)) {
    throw new Error(`${label} favorite or progress value is invalid.`);
  }
  return {
    id: value.id,
    song: boundedText(value.song, `${label} song`, MAX_SONG_LENGTH, { required: true }),
    artist: boundedText(value.artist, `${label} artist`, MAX_ARTIST_LENGTH),
    lessonUrl: validateLessonUrl(value.lessonUrl),
    parts: value.parts.map(validatePart),
    notes: boundedText(value.notes, `${label} notes`, MAX_NOTES_LENGTH),
    favorite: value.favorite,
    progress: value.progress,
    presetLabel: boundedText(value.presetLabel, `${label} preset label`, MAX_PRESET_LENGTH),
  };
}

function validateEntries(value) {
  if (!Array.isArray(value) || value.length > MAX_NOTEBOOK_ENTRIES) {
    throw new Error(`A notebook may contain at most ${MAX_NOTEBOOK_ENTRIES} lessons.`);
  }
  const entries = value.map(validateEntry);
  const ids = new Set(entries.map((entry) => entry.id));
  if (ids.size !== entries.length) throw new Error("Lesson IDs must be unique.");
  return entries;
}

function makeNotebook(entries) {
  return {
    format: NOTEBOOK_FORMAT,
    schemaVersion: NOTEBOOK_SCHEMA_VERSION,
    entries: validateEntries(entries),
  };
}

export function parseNotebookJson(jsonText) {
  if (typeof jsonText !== "string" ||
      new TextEncoder().encode(jsonText).byteLength > MAX_NOTEBOOK_BYTES) {
    throw new Error("Notebook file is larger than the 512 KiB import limit.");
  }
  let value;
  try {
    value = JSON.parse(jsonText);
  } catch {
    throw new Error("Notebook file is not valid JSON.");
  }
  requireExactKeys(value, ["format", "schemaVersion", "entries"], "Notebook file");
  if (value.format !== NOTEBOOK_FORMAT || value.schemaVersion !== NOTEBOOK_SCHEMA_VERSION) {
    throw new Error("Notebook file format or schema version is unsupported.");
  }
  return makeNotebook(value.entries);
}

export function serializeNotebook(value) {
  const notebook = isRecord(value) && Object.hasOwn(value, "format")
    ? parseNotebookJson(JSON.stringify(value))
    : makeNotebook(value?.entries ?? []);
  const json = `${JSON.stringify(notebook, null, 2)}\n`;
  if (new TextEncoder().encode(json).byteLength > MAX_NOTEBOOK_BYTES) {
    throw new Error("Notebook is larger than the 512 KiB export limit.");
  }
  return json;
}

function createEntryId(entries) {
  let id;
  do {
    generatedIdCounter += 1;
    const nonce = globalThis.crypto?.randomUUID?.();
    id = nonce ? `lesson-${nonce}`
      : `lesson-${Date.now().toString(36)}-${generatedIdCounter.toString(36)}`;
  } while (entries.some((entry) => entry.id === id));
  return id;
}

function loadNotebook(storage) {
  let saved;
  try {
    saved = storage.getItem(NOTEBOOK_STORAGE_KEY);
  } catch {
    return { entries: [], blocked: true, error: "Local notebook storage is unavailable in this browser." };
  }
  if (saved === null) return { entries: [], blocked: false, error: "" };
  try {
    return { entries: parseNotebookJson(saved).entries, blocked: false, error: "" };
  } catch {
    return {
      entries: [],
      blocked: true,
      error: "Saved notebook data is invalid. Export a backup or validate a replacement before saving.",
    };
  }
}

function node(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function button(text, action, className = "button") {
  const element = node("button", className, text);
  element.type = "button";
  if (action) element.dataset.action = action;
  return element;
}

function formMarkup(root) {
  root.innerHTML = `
    <div class="section-heading">
      <div><p class="eyebrow">LEARN · PERSONAL NOTES</p><h2 id="learn-title">Lesson notebook</h2></div>
      <span class="local-badge">Saved only in this browser</span>
    </div>
    <p class="hint" id="learn-help">Keep your own song notes, lesson links, parts, timestamps, and practice progress. This notebook contains no lesson catalog, media, or ToneBank content. It does not change or load presets.</p>
    <div class="learn-toolbar">
      <label class="learn-field" for="learn-search"><span>Search your entries</span>
        <input id="learn-search" type="search" autocomplete="off" aria-controls="learn-entry-list">
      </label>
      <label class="learn-favorite-filter"><input id="learn-favorites-only" type="checkbox"> Favorites only</label>
      <button class="button button-primary" id="learn-new-entry" type="button">Add lesson notes</button>
    </div>
    <form class="learn-entry-form" id="learn-entry-form" hidden aria-describedby="learn-help">
      <h3 id="learn-form-title">New lesson note</h3>
      <div class="learn-form-grid">
        <label class="learn-field" for="learn-song-title"><span>Song title <span aria-hidden="true">*</span></span>
          <input id="learn-song-title" name="song" type="text" maxlength="120" required autocomplete="off">
        </label>
        <label class="learn-field" for="learn-artist"><span>Artist</span>
          <input id="learn-artist" name="artist" type="text" maxlength="120" autocomplete="off">
        </label>
        <label class="learn-field" for="learn-lesson-url"><span>External lesson URL (optional)</span>
          <input id="learn-lesson-url" name="lessonUrl" type="url" maxlength="2048" inputmode="url" autocomplete="url" placeholder="https://…">
        </label>
        <label class="learn-field" for="learn-progress"><span>My progress</span>
          <select id="learn-progress" name="progress">
            <option value="planned">Planned</option>
            <option value="in-progress">Learning</option>
            <option value="learned">Learned</option>
          </select>
        </label>
        <label class="learn-field" for="learn-preset-label"><span>My preset label (optional)</span>
          <input id="learn-preset-label" name="presetLabel" type="text" maxlength="120" autocomplete="off">
        </label>
        <label class="learn-field learn-notes-field" for="learn-notes"><span>My notes</span>
          <textarea id="learn-notes" name="notes" maxlength="5000" rows="4"></textarea>
        </label>
      </div>
      <fieldset class="learn-parts-fieldset">
        <legend>Song parts and timestamps</legend>
        <div class="learn-part-form">
          <label class="learn-field" for="learn-part-title"><span>Part</span>
            <input id="learn-part-title" type="text" maxlength="80" autocomplete="off" placeholder="Intro, verse, solo…">
          </label>
          <label class="learn-field" for="learn-part-time"><span>Time (mm:ss or hh:mm:ss)</span>
            <input id="learn-part-time" type="text" maxlength="16" inputmode="numeric" autocomplete="off" placeholder="1:23">
          </label>
          <label class="learn-field learn-part-note-field" for="learn-part-note"><span>Part note</span>
            <input id="learn-part-note" type="text" maxlength="500" autocomplete="off">
          </label>
          <button class="button" id="learn-add-part" type="button">Add part</button>
        </div>
        <ul class="learn-edit-parts" id="learn-edit-parts" aria-label="Parts in this entry"></ul>
      </fieldset>
      <div class="learn-form-actions">
        <button class="button button-primary" id="learn-save-entry" type="submit">Save locally</button>
        <button class="button" id="learn-cancel-entry" type="button">Cancel</button>
      </div>
    </form>
    <details class="learn-data-tools">
      <summary>Import or export your notebook</summary>
      <p class="hint">Files are validated in this browser before any changes. Import replaces the current notebook only after review and confirmation. Links in entries are never opened during import.</p>
      <div class="learn-data-actions">
        <button class="button" id="learn-export" type="button">Export JSON</button>
        <label class="learn-field" for="learn-import-file"><span>Choose notebook JSON</span>
          <input id="learn-import-file" type="file" accept="application/json,.json">
        </label>
        <button class="button" id="learn-validate-import" type="button" disabled>Validate import</button>
        <button class="button" id="learn-apply-import" type="button" disabled>Replace notebook</button>
        <button class="button button-danger" id="learn-delete-all" type="button">Delete all notes</button>
      </div>
      <p class="learn-import-preview" id="learn-import-preview" data-state="empty" role="status" aria-live="polite">No file selected.</p>
    </details>
    <p id="learn-status" class="status learn-status" role="status" aria-live="polite"></p>
    <div class="learn-list-heading"><h3 id="learn-list-title">My lesson entries</h3><output id="learn-count" aria-live="polite">0 entries</output></div>
    <ul class="learn-entry-list" id="learn-entry-list" aria-labelledby="learn-list-title"></ul>
  `;
}

export function mountLearnNotebook(root = document.querySelector("#learn-notebook"), storage) {
  if (!root) return null;
  if (root.dataset.learnMounted === "true") return root.__learnNotebookController;
  root.dataset.learnMounted = "true";
  formMarkup(root);

  if (storage === undefined) {
    try {
      storage = window.localStorage;
    } catch {
      storage = {
        getItem() { throw new Error("Local browser storage is unavailable."); },
        setItem() { throw new Error("Local browser storage is unavailable."); },
      };
    }
  }

  const byId = (id) => root.querySelector(`#${id}`);
  const loaded = loadNotebook(storage);
  let entries = loaded.entries;
  let storageBlocked = loaded.blocked;
  let editingId = "";
  let draftParts = [];
  let pendingImport = null;
  const status = byId("learn-status");
  const entryList = byId("learn-entry-list");
  const form = byId("learn-entry-form");
  const importPreview = byId("learn-import-preview");

  function setStatus(message, state = "") {
    status.textContent = message;
    if (state) status.dataset.state = state;
    else delete status.dataset.state;
  }

  function commit(nextEntries, { replace = false, imported = false } = {}) {
    let validated;
    let serialized;
    try {
      validated = validateEntries(nextEntries);
      serialized = serializeNotebook({ entries: validated });
    } catch (error) {
      setStatus(error.message, "error");
      return false;
    }
    try {
      storage.setItem(NOTEBOOK_STORAGE_KEY, serialized);
    } catch {
      setStatus("Could not save in local browser storage. Your current saved notes are unchanged.", "error");
      return false;
    }
    entries = validated;
    storageBlocked = false;
    renderEntries();
    if (imported) setStatus(`Replaced the notebook with ${entries.length} validated entr${entries.length === 1 ? "y" : "ies"}.`, "ready");
    else if (replace) setStatus("Saved the edited lesson entry in this browser.", "ready");
    else setStatus("Saved locally in this browser.", "ready");
    return true;
  }

  function renderParts() {
    const list = byId("learn-edit-parts");
    list.replaceChildren();
    draftParts.forEach((part, index) => {
      const item = node("li", "learn-edit-part");
      const description = node("span", "", `${part.label} · ${formatTimestamp(part.timestampSeconds)}`);
      if (part.note) description.append(document.createTextNode(` · ${part.note}`));
      const remove = button("Remove part");
      remove.dataset.removePart = String(index);
      remove.setAttribute("aria-label", `Remove ${part.label} part`);
      item.append(description, remove);
      list.append(item);
    });
  }

  function renderEntries() {
    const query = byId("learn-search").value.trim().toLocaleLowerCase();
    const favoritesOnly = byId("learn-favorites-only").checked;
    const visible = entries.filter((entry) => {
      if (favoritesOnly && !entry.favorite) return false;
      const searchable = [entry.song, entry.artist, entry.notes, entry.presetLabel,
        ...entry.parts.flatMap((part) => [part.label, part.note])].join(" ").toLocaleLowerCase();
      return !query || searchable.includes(query);
    });
    entryList.replaceChildren();
    if (visible.length === 0) {
      entryList.append(node("li", "learn-empty", entries.length === 0
        ? "No lesson notes yet. Add a song and the parts you want to practice."
        : "No entries match this search and filter."));
    }
    for (const entry of visible) {
      const item = node("li", "learn-entry");
      item.dataset.entryId = entry.id;
      const heading = node("div", "learn-entry-heading");
      const title = node("h4", "", entry.song);
      const artist = entry.artist ? node("p", "learn-entry-artist", entry.artist) : null;
      const progress = node("span", "learn-progress", PROGRESS_LABELS[entry.progress]);
      heading.append(title, progress);
      const content = node("div", "learn-entry-content");
      if (artist) content.append(artist);
      if (entry.presetLabel) {
        const preset = node("p", "learn-entry-preset");
        preset.append(node("strong", "", "Preset label: "), document.createTextNode(entry.presetLabel));
        content.append(preset);
      }
      if (entry.notes) content.append(node("p", "learn-entry-notes", entry.notes));
      if (entry.parts.length > 0) {
        const parts = node("ul", "learn-entry-parts");
        for (const part of entry.parts) {
          const row = node("li", "");
          row.append(node("strong", "", part.label), document.createTextNode(` · ${formatTimestamp(part.timestampSeconds)}`));
          if (part.note) row.append(document.createTextNode(` · ${part.note}`));
          parts.append(row);
        }
        content.append(parts);
      }
      const actions = node("div", "learn-entry-actions");
      const favorite = button(entry.favorite ? "Remove favorite" : "Add favorite");
      favorite.dataset.action = "favorite";
      favorite.setAttribute("aria-pressed", String(entry.favorite));
      favorite.setAttribute("aria-label", `${entry.favorite ? "Remove" : "Add"} ${entry.song} ${entry.favorite ? "from" : "to"} favorites`);
      const edit = button("Edit");
      edit.dataset.action = "edit";
      edit.setAttribute("aria-label", `Edit notes for ${entry.song}`);
      const remove = button("Delete");
      remove.classList.add("button-danger");
      remove.dataset.action = "delete";
      remove.setAttribute("aria-label", `Delete notes for ${entry.song}`);
      actions.append(favorite, edit);
      if (entry.lessonUrl) {
        const open = button("Open lesson link");
        open.dataset.action = "open-lesson";
        open.setAttribute("aria-label", `Open lesson link for ${entry.song} in a new tab`);
        actions.append(open);
      }
      actions.append(remove);
      item.append(heading, content, actions);
      entryList.append(item);
    }
    const count = byId("learn-count");
    count.textContent = `${visible.length} ${visible.length === 1 ? "entry" : "entries"}`;
  }

  function clearForm() {
    form.reset();
    byId("learn-progress").value = "planned";
    editingId = "";
    draftParts = [];
    byId("learn-form-title").textContent = "New lesson note";
    renderParts();
  }

  function showForm(entry = null) {
    clearForm();
    if (entry) {
      editingId = entry.id;
      byId("learn-form-title").textContent = "Edit lesson note";
      byId("learn-song-title").value = entry.song;
      byId("learn-artist").value = entry.artist;
      byId("learn-lesson-url").value = entry.lessonUrl;
      byId("learn-progress").value = entry.progress;
      byId("learn-preset-label").value = entry.presetLabel;
      byId("learn-notes").value = entry.notes;
      draftParts = entry.parts.map((part) => ({ ...part }));
    }
    form.hidden = false;
    byId("learn-song-title").focus();
  }

  function closeForm() {
    clearForm();
    form.hidden = true;
  }

  function currentFormEntry() {
    const base = {
      id: editingId || createEntryId(entries),
      song: byId("learn-song-title").value,
      artist: byId("learn-artist").value,
      lessonUrl: byId("learn-lesson-url").value,
      parts: draftParts,
      notes: byId("learn-notes").value,
      favorite: editingId ? entries.find((entry) => entry.id === editingId)?.favorite ?? false : false,
      progress: byId("learn-progress").value,
      presetLabel: byId("learn-preset-label").value,
    };
    return validateEntry(base, 0);
  }

  byId("learn-new-entry").addEventListener("click", () => {
    showForm();
    setStatus("Enter your own song notes. Nothing is searched or downloaded.");
  });
  byId("learn-cancel-entry").addEventListener("click", closeForm);
  byId("learn-search").addEventListener("input", renderEntries);
  byId("learn-favorites-only").addEventListener("change", renderEntries);

  byId("learn-add-part").addEventListener("click", () => {
    try {
      if (draftParts.length >= MAX_PARTS) throw new Error(`A lesson may contain at most ${MAX_PARTS} parts.`);
      const part = validatePart({
        label: byId("learn-part-title").value,
        timestampSeconds: parseTimestamp(byId("learn-part-time").value),
        note: byId("learn-part-note").value,
      }, draftParts.length);
      draftParts.push(part);
      byId("learn-part-title").value = "";
      byId("learn-part-time").value = "";
      byId("learn-part-note").value = "";
      renderParts();
      setStatus("Added this part to the unsaved entry.", "ready");
    } catch (error) {
      setStatus(error.message, "error");
    }
  });
  byId("learn-edit-parts").addEventListener("click", (event) => {
    const remove = event.target.closest("[data-remove-part]");
    if (!remove) return;
    draftParts.splice(Number(remove.dataset.removePart), 1);
    renderParts();
  });

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (storageBlocked) {
      setStatus(loaded.error || "Local storage is unavailable; validate a replacement notebook first.", "error");
      return;
    }
    try {
      const updated = currentFormEntry();
      const nextEntries = editingId
        ? entries.map((entry) => entry.id === editingId ? updated : entry)
        : [updated, ...entries];
      if (commit(nextEntries, { replace: Boolean(editingId) })) closeForm();
    } catch (error) {
      setStatus(error.message, "error");
    }
  });

  entryList.addEventListener("click", (event) => {
    const action = event.target.closest("[data-action]");
    if (!action) return;
    const item = action.closest("[data-entry-id]");
    const entry = entries.find((candidate) => candidate.id === item?.dataset.entryId);
    if (!entry) return;
    if (action.dataset.action === "edit") {
      showForm(entry);
      return;
    }
    if (action.dataset.action === "open-lesson") {
      window.open(entry.lessonUrl, "_blank", "noopener,noreferrer");
      return;
    }
    if (storageBlocked) {
      setStatus(loaded.error || "Local storage is unavailable; validate a replacement notebook first.", "error");
      return;
    }
    if (action.dataset.action === "favorite") {
      commit(entries.map((candidate) => candidate.id === entry.id
        ? { ...candidate, favorite: !candidate.favorite } : candidate), { replace: true });
    } else if (action.dataset.action === "delete" &&
        window.confirm(`Delete your notes for “${entry.song}”?`)) {
      commit(entries.filter((candidate) => candidate.id !== entry.id), { replace: true });
    }
  });

  byId("learn-export").addEventListener("click", () => {
    try {
      const content = serializeNotebook({ entries });
      const objectUrl = URL.createObjectURL(new Blob([content], { type: "application/json" }));
      const anchor = document.createElement("a");
      anchor.href = objectUrl;
      anchor.download = "multifx-learn-notebook.json";
      anchor.hidden = true;
      document.body.append(anchor);
      anchor.click();
      anchor.remove();
      setTimeout(() => URL.revokeObjectURL(objectUrl), 0);
      setStatus("Prepared a local notebook JSON download.", "ready");
    } catch (error) {
      setStatus(error.message, "error");
    }
  });

  byId("learn-import-file").addEventListener("change", () => {
    pendingImport = null;
    byId("learn-apply-import").disabled = true;
    byId("learn-validate-import").disabled = byId("learn-import-file").files.length === 0;
    importPreview.textContent = "Choose Validate import to inspect this file. No notebook data has changed.";
    importPreview.dataset.state = "pending";
  });
  byId("learn-validate-import").addEventListener("click", async () => {
    pendingImport = null;
    byId("learn-apply-import").disabled = true;
    const file = byId("learn-import-file").files[0];
    try {
      if (!file) throw new Error("Choose a notebook JSON file first.");
      if (file.size > MAX_NOTEBOOK_BYTES) throw new Error("Notebook file is larger than the 512 KiB import limit.");
      const parsed = parseNotebookJson(await file.text());
      pendingImport = parsed;
      importPreview.textContent = `Valid notebook: ${parsed.entries.length} ${parsed.entries.length === 1 ? "entry" : "entries"}. Review the count, then choose Replace notebook to apply it.`;
      importPreview.dataset.state = "valid";
      byId("learn-apply-import").disabled = false;
      setStatus("Import validated locally; saved notes are unchanged until you confirm replacement.", "ready");
    } catch (error) {
      importPreview.textContent = error.message;
      importPreview.dataset.state = "error";
      setStatus("Import rejected. The current notebook was not changed.", "error");
    }
  });
  byId("learn-apply-import").addEventListener("click", () => {
    if (!pendingImport) return;
    if (!window.confirm(`Replace this notebook with ${pendingImport.entries.length} validated ${pendingImport.entries.length === 1 ? "entry" : "entries"}?`)) {
      setStatus("Import canceled. The current notebook is unchanged.");
      return;
    }
    byId("learn-search").value = "";
    byId("learn-favorites-only").checked = false;
    if (commit(pendingImport.entries, { imported: true })) {
      pendingImport = null;
      byId("learn-import-file").value = "";
      byId("learn-validate-import").disabled = true;
      byId("learn-apply-import").disabled = true;
      importPreview.textContent = "Imported notebook is saved in this browser.";
      importPreview.dataset.state = "applied";
      closeForm();
    }
  });
  byId("learn-delete-all").addEventListener("click", () => {
    if (entries.length === 0) {
      setStatus("There are no saved entries to delete.");
      return;
    }
    if (!storageBlocked && window.confirm(`Delete all ${entries.length} lesson entries from this browser?`)) {
      commit([], { replace: true });
      closeForm();
    }
  });

  renderParts();
  renderEntries();
  if (loaded.error) setStatus(loaded.error, "error");
  root.__learnNotebookController = Object.freeze({
    get entries() { return entries.map((entry) => ({ ...entry, parts: entry.parts.map((part) => ({ ...part })) })); },
    get storageBlocked() { return storageBlocked; },
  });
  return root.__learnNotebookController;
}

if (typeof document !== "undefined") {
  const root = document.querySelector("#learn-notebook");
  if (root) mountLearnNotebook(root);
}
