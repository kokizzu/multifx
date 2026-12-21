import { CHROMATIC_KEYS, JAM_SCALES } from "./jam_fretboard.js";

export const JAM_CATALOGUE_VERSION = 1;
export const JAM_CATALOGUE_MAX_BYTES = 512 * 1024;
export const JAM_CATALOGUE_MAX_ENTRIES = 2000;
export const JAM_CATALOGUE_STORAGE_KEY = "multifx.jam.catalogue.v1";

const ROOT_FIELDS = new Set(["version", "entries"]);
const ENTRY_FIELDS = new Set([
  "id",
  "title",
  "creator",
  "style",
  "key",
  "mode",
  "bpm",
  "suggestedScale",
  "referenceUrl",
  "fileNameHint",
]);
const CANONICAL_KEYS = new Set(CHROMATIC_KEYS.map(({ value }) => String(value)));
const KNOWN_SCALES = new Set(JAM_SCALES.map(({ id }) => id));
const ID_PATTERN = /^[A-Za-z0-9][A-Za-z0-9._:-]{0,95}$/;
const CONTROL_CHARACTERS = /[\u0000-\u001f\u007f-\u009f]/u;

function fail(message) {
  throw new Error(`Invalid JAM catalogue: ${message}`);
}

function isPlainRecord(value) {
  if (value === null || typeof value !== "object" || Array.isArray(value)) return false;
  const prototype = Object.getPrototypeOf(value);
  return prototype === Object.prototype || prototype === null;
}

function rejectUnknownFields(record, fields, label) {
  for (const field of Object.keys(record)) {
    if (!fields.has(field)) fail(`${label} contains unsupported field "${field}".`);
  }
}

function codePointLength(value) {
  return [...value].length;
}

function boundedText(value, field, { required = false, maximum, allowEmpty = true } = {}) {
  if (value === undefined) {
    if (required) fail(`${field} is required.`);
    return "";
  }
  if (value === null) fail(`${field} must be a string.`);
  if (typeof value !== "string") fail(`${field} must be a string.`);
  if (CONTROL_CHARACTERS.test(value)) fail(`${field} contains a control character.`);
  const normalized = value.trim();
  const length = codePointLength(normalized);
  if (required && length === 0) fail(`${field} must not be empty.`);
  if (!allowEmpty && length === 0) fail(`${field} must not be empty.`);
  if (length > maximum) fail(`${field} must be at most ${maximum} characters.`);
  return normalized;
}

function normalizeEntry(entry, index) {
  if (!isPlainRecord(entry)) fail(`entry ${index + 1} must be an object.`);
  rejectUnknownFields(entry, ENTRY_FIELDS, `entry ${index + 1}`);

  const id = boundedText(entry.id, `entry ${index + 1} id`, {
    required: true,
    maximum: 96,
    allowEmpty: false,
  });
  if (!ID_PATTERN.test(id)) {
    fail(`entry ${index + 1} id must use letters, digits, dot, underscore, colon, or hyphen.`);
  }

  const title = boundedText(entry.title, `entry ${index + 1} title`, {
    required: true,
    maximum: 240,
    allowEmpty: false,
  });
  const creator = boundedText(entry.creator, `entry ${index + 1} creator`, { maximum: 160 });
  const style = boundedText(entry.style, `entry ${index + 1} style`, {
    required: true,
    maximum: 40,
    allowEmpty: false,
  });
  const key = boundedText(entry.key, `entry ${index + 1} key`, { maximum: 2 });
  if (key && !CANONICAL_KEYS.has(key)) {
    fail(`entry ${index + 1} key must be a canonical string from 0 (C) through 11 (B).`);
  }
  const mode = boundedText(entry.mode, `entry ${index + 1} mode`, { maximum: 40 });
  let bpm = null;
  if (entry.bpm !== undefined && entry.bpm !== null) {
    if (!Number.isInteger(entry.bpm) || entry.bpm < 20 || entry.bpm > 300) {
      fail(`entry ${index + 1} BPM must be an integer from 20 through 300 or null.`);
    }
    bpm = entry.bpm;
  }
  const suggestedScale = boundedText(
    entry.suggestedScale,
    `entry ${index + 1} suggestedScale`,
    { maximum: 40 },
  );
  if (suggestedScale && !KNOWN_SCALES.has(suggestedScale)) {
    fail(`entry ${index + 1} suggestedScale is not supported by the JAM guide.`);
  }

  const referenceUrl = boundedText(entry.referenceUrl, `entry ${index + 1} referenceUrl`, {
    maximum: 2048,
  });
  if (referenceUrl) {
    if (/\s/u.test(referenceUrl)) fail(`entry ${index + 1} referenceUrl must not contain whitespace.`);
    let parsed;
    try {
      parsed = new URL(referenceUrl);
    } catch {
      fail(`entry ${index + 1} referenceUrl must be a valid HTTPS URL.`);
    }
    if (parsed.protocol !== "https:" || !parsed.hostname || parsed.username || parsed.password) {
      fail(`entry ${index + 1} referenceUrl must be HTTPS and must not contain credentials.`);
    }
  }

  const fileNameHint = boundedText(entry.fileNameHint, `entry ${index + 1} fileNameHint`, {
    maximum: 255,
  });
  if (fileNameHint && (fileNameHint === "." || fileNameHint === ".." || /[\\/:]/u.test(fileNameHint))) {
    fail(`entry ${index + 1} fileNameHint must be a basename without a path.`);
  }

  return {
    id,
    title,
    creator,
    style,
    key,
    mode,
    bpm,
    suggestedScale,
    referenceUrl,
    fileNameHint,
  };
}

function normalizeEntries(entries) {
  if (!Array.isArray(entries)) fail("entries must be an array.");
  if (entries.length > JAM_CATALOGUE_MAX_ENTRIES) {
    fail(`entries must contain at most ${JAM_CATALOGUE_MAX_ENTRIES} items.`);
  }
  const ids = new Set();
  return entries.map((entry, index) => {
    const normalized = normalizeEntry(entry, index);
    if (ids.has(normalized.id)) fail(`duplicate entry id "${normalized.id}".`);
    ids.add(normalized.id);
    return normalized;
  });
}

function utf8ByteLength(text) {
  return new TextEncoder().encode(text).byteLength;
}

function validateByteLimit(text) {
  if (utf8ByteLength(text) > JAM_CATALOGUE_MAX_BYTES) {
    fail(`JSON must not exceed ${JAM_CATALOGUE_MAX_BYTES} UTF-8 bytes.`);
  }
}

export function parseJamCatalogueJson(text) {
  if (typeof text !== "string") fail("JSON input must be text.");
  validateByteLimit(text);
  let document;
  try {
    document = JSON.parse(text);
  } catch {
    fail("JSON syntax is malformed.");
  }
  if (!isPlainRecord(document)) fail("root must be an object.");
  rejectUnknownFields(document, ROOT_FIELDS, "root");
  if (document.version !== JAM_CATALOGUE_VERSION) {
    fail(`version must be ${JAM_CATALOGUE_VERSION}.`);
  }
  return normalizeEntries(document.entries);
}

export function serializeJamCatalogue(entries) {
  const normalized = normalizeEntries(entries);
  const text = JSON.stringify({ version: JAM_CATALOGUE_VERSION, entries: normalized }, null, 2);
  validateByteLimit(text);
  return text;
}

function requireStorage(storage) {
  if (!storage || typeof storage.getItem !== "function" ||
      typeof storage.setItem !== "function") {
    throw new Error("Could not access the local JAM catalogue storage.");
  }
}

export function readJamCatalogue(storage = globalThis.localStorage) {
  requireStorage(storage);
  let stored;
  try {
    stored = storage.getItem(JAM_CATALOGUE_STORAGE_KEY);
  } catch (error) {
    throw new Error("Could not read the local JAM catalogue.", { cause: error });
  }
  if (stored === null) return [];
  if (typeof stored !== "string") {
    throw new Error("Could not read the local JAM catalogue: storage returned non-text data.");
  }
  return parseJamCatalogueJson(stored);
}

export function writeJamCatalogue(storage, entries) {
  requireStorage(storage);
  // Validate and size the complete document before touching storage.
  const text = serializeJamCatalogue(entries);
  let previous;
  try {
    previous = storage.getItem(JAM_CATALOGUE_STORAGE_KEY);
  } catch (error) {
    throw new Error("Could not read the current local JAM catalogue before saving.", {
      cause: error,
    });
  }
  try {
    storage.setItem(JAM_CATALOGUE_STORAGE_KEY, text);
  } catch (error) {
    // The standard Web Storage setItem operation is atomic: on quota/security
    // failure the previous value remains intact. Verify that contract for
    // injected storage adapters too, and repair a partial write if possible.
    try {
      const current = storage.getItem(JAM_CATALOGUE_STORAGE_KEY);
      if (current !== previous) {
        if (previous === null && typeof storage.removeItem === "function") {
          storage.removeItem(JAM_CATALOGUE_STORAGE_KEY);
        } else if (previous !== null) {
          storage.setItem(JAM_CATALOGUE_STORAGE_KEY, previous);
        }
      }
    } catch {
      // The original write error is more useful; built-in Web Storage is
      // atomic and does not take this recovery branch.
    }
    throw new Error("Could not save the local JAM catalogue.", { cause: error });
  }
  return parseJamCatalogueJson(text);
}
