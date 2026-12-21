import assert from "node:assert/strict";
import test from "node:test";

import {
  JAM_CATALOGUE_MAX_BYTES,
  JAM_CATALOGUE_MAX_ENTRIES,
  JAM_CATALOGUE_STORAGE_KEY,
  JAM_CATALOGUE_VERSION,
  parseJamCatalogueJson,
  readJamCatalogue,
  serializeJamCatalogue,
  writeJamCatalogue,
} from "../web/jam_catalogue.mjs";

class MemoryStorage {
  constructor(initial = null) {
    this.values = new Map();
    if (initial !== null) this.values.set(JAM_CATALOGUE_STORAGE_KEY, initial);
  }

  getItem(key) {
    return this.values.has(key) ? this.values.get(key) : null;
  }

  setItem(key, value) {
    this.values.set(key, String(value));
  }

  removeItem(key) {
    this.values.delete(key);
  }
}

const normalizedEntry = {
  id: "jam-001",
  title: "Night drive",
  creator: "Example artist",
  style: "Rock",
  key: "6",
  mode: "Dorian",
  bpm: 122,
  suggestedScale: "dorian",
  referenceUrl: "https://example.com/track/1",
  fileNameHint: "night-drive.wav",
};

function documentFor(entries) {
  return JSON.stringify({ version: JAM_CATALOGUE_VERSION, entries });
}

function entryWith(overrides = {}) {
  return { ...normalizedEntry, ...overrides };
}

test("strict v1 JSON round-trips into the stable normalized entry shape", () => {
  const parsed = parseJamCatalogueJson(documentFor([{
    id: "round-trip",
    title: "  Chord changes  ",
    style: "  jazz  ",
    key: "0",
    bpm: null,
  }]));
  assert.deepEqual(parsed, [{
    id: "round-trip",
    title: "Chord changes",
    creator: "",
    style: "jazz",
    key: "0",
    mode: "",
    bpm: null,
    suggestedScale: "",
    referenceUrl: "",
    fileNameHint: "",
  }]);

  const serialized = serializeJamCatalogue(parsed);
  assert.deepEqual(parseJamCatalogueJson(serialized), parsed);
  const storage = new MemoryStorage();
  assert.deepEqual(writeJamCatalogue(storage, parsed), parsed);
  assert.deepEqual(readJamCatalogue(storage), parsed);
});

test("accepts fretboard keys and documented suggested scale ids", () => {
  const keys = Array.from({ length: 12 }, (_, value) => String(value));
  const scales = [
    "major", "natural-minor", "major-pentatonic", "minor-pentatonic",
    "dorian", "mixolydian", "minor-blues",
  ];
  assert.deepEqual(
    parseJamCatalogueJson(documentFor(keys.map((key, index) => entryWith({
      id: `key-${key}`,
      key,
      suggestedScale: scales[index % scales.length],
    })))).map(({ key }) => key),
    keys,
  );
});

test("rejects malformed JSON, unsupported document shapes, fields, and types", () => {
  const invalidDocuments = [
    "{",
    "[]",
    JSON.stringify({ version: 2, entries: [] }),
    JSON.stringify({ version: 1, entries: [], extra: true }),
    JSON.stringify({ version: 1 }),
    JSON.stringify({ version: 1, entries: {} }),
    documentFor([null]),
    documentFor([entryWith({ extra: true })]),
    documentFor([entryWith({ id: "one" }), entryWith({ id: "one" })]),
    documentFor([entryWith({ title: " " })]),
    documentFor([entryWith({ style: "" })]),
    documentFor([entryWith({ key: 12 })]),
    documentFor([entryWith({ key: "C" })]),
    documentFor([entryWith({ bpm: "120" })]),
    documentFor([entryWith({ bpm: 120.5 })]),
    documentFor([entryWith({ suggestedScale: "unknown" })]),
    documentFor([entryWith({ creator: null })]),
    documentFor([entryWith({ mode: null })]),
    documentFor([entryWith({ referenceUrl: null })]),
    documentFor([entryWith({ fileNameHint: null })]),
  ];

  for (const value of invalidDocuments) {
    assert.throws(() => parseJamCatalogueJson(value), /Invalid JAM catalogue/u);
  }
  assert.throws(() => parseJamCatalogueJson({}), /JSON input must be text/u);
  assert.throws(() => serializeJamCatalogue({}), /entries must be an array/u);
});

test("enforces field boundaries and accepts their maximum values", () => {
  const maximumEntry = entryWith({
    id: "a".repeat(96),
    title: "t".repeat(240),
    creator: "c".repeat(160),
    style: "s".repeat(40),
    key: "11",
    mode: "m".repeat(40),
    bpm: 300,
    referenceUrl: `https://example.com/${"p".repeat(2028)}`,
    fileNameHint: `${"f".repeat(251)}.wav`,
  });
  assert.equal(parseJamCatalogueJson(documentFor([maximumEntry])).length, 1);
  assert.equal(parseJamCatalogueJson(documentFor([entryWith({ bpm: 20 })])).length, 1);

  const overMaximum = [
    entryWith({ id: `${"a".repeat(96)}a` }),
    entryWith({ title: "t".repeat(241) }),
    entryWith({ creator: "c".repeat(161) }),
    entryWith({ style: "s".repeat(41) }),
    entryWith({ mode: "m".repeat(41) }),
    entryWith({ bpm: 19 }),
    entryWith({ bpm: 301 }),
    entryWith({ referenceUrl: `https://example.com/${"p".repeat(2029)}` }),
    entryWith({ fileNameHint: "f".repeat(256) }),
    entryWith({ fileNameHint: "../track.wav" }),
    entryWith({ fileNameHint: "folder\\track.wav" }),
    entryWith({ fileNameHint: "track.wav:stream" }),
  ];
  for (const entry of overMaximum) {
    assert.throws(() => serializeJamCatalogue([entry]), /Invalid JAM catalogue/u);
  }
  assert.throws(() => serializeJamCatalogue([entryWith({ id: "bad id" })]), /id must use/u);
  assert.throws(() => serializeJamCatalogue([entryWith({ title: "bad\nline" })]), /control character/u);
});

test("rejects non-HTTPS or credential-bearing reference URLs", () => {
  for (const referenceUrl of [
    "http://example.com/track",
    "javascript:alert(1)",
    "https://user:password@example.com/track",
    "https://example.com/a b",
    "https://",
  ]) {
    assert.throws(
      () => serializeJamCatalogue([entryWith({ referenceUrl })]),
      /Invalid JAM catalogue/u,
    );
  }
});

test("enforces entry count and measures JSON limits in UTF-8 bytes", () => {
  const atEntryLimit = Array.from({ length: JAM_CATALOGUE_MAX_ENTRIES }, (_, index) => ({
    id: `entry-${index}`,
    title: "x",
    style: "x",
  }));
  assert.equal(
    parseJamCatalogueJson(serializeJamCatalogue(atEntryLimit)).length,
    JAM_CATALOGUE_MAX_ENTRIES,
  );
  assert.throws(
    () => serializeJamCatalogue([
      ...atEntryLimit,
      { id: "too-many", title: "x", style: "x" },
    ]),
    /at most 2000 items/u,
  );

  const unicodeText = documentFor([entryWith({ title: "界".repeat(200) })]);
  assert.ok(new TextEncoder().encode(unicodeText).byteLength > unicodeText.length);
  assert.equal(parseJamCatalogueJson(unicodeText).length, 1);

  const byteHeavy = Array.from({ length: 256 }, (_, index) => entryWith({
    id: `utf8-${index}`,
    referenceUrl: `https://example.com/${"界".repeat(660)}`,
  }));
  const oversizedUtf8 = documentFor(byteHeavy);
  assert.ok(oversizedUtf8.length < JAM_CATALOGUE_MAX_BYTES);
  assert.ok(new TextEncoder().encode(oversizedUtf8).byteLength > JAM_CATALOGUE_MAX_BYTES);
  assert.throws(() => parseJamCatalogueJson(oversizedUtf8), /UTF-8 bytes/u);
  assert.throws(() => serializeJamCatalogue(byteHeavy), /UTF-8 bytes/u);
});

test("invalid writes preserve the existing stored catalogue", () => {
  const original = serializeJamCatalogue([entryWith({ id: "existing" })]);
  const storage = new MemoryStorage(original);
  assert.throws(
    () => writeJamCatalogue(storage, [entryWith({ id: "bad/id" })]),
    /Invalid JAM catalogue/u,
  );
  assert.equal(storage.getItem(JAM_CATALOGUE_STORAGE_KEY), original);
});

test("restores storage if an adapter throws after mutating the stored value", () => {
  const original = serializeJamCatalogue([entryWith({ id: "existing" })]);
  const storage = new MemoryStorage(original);
  const setItem = storage.setItem.bind(storage);
  let failOnce = true;
  storage.setItem = (key, value) => {
    setItem(key, value);
    if (failOnce) {
      failOnce = false;
      throw new Error("simulated quota failure after mutation");
    }
  };

  assert.throws(
    () => writeJamCatalogue(storage, [entryWith({ id: "replacement" })]),
    /Could not save the local JAM catalogue/u,
  );
  assert.equal(storage.getItem(JAM_CATALOGUE_STORAGE_KEY), original);
  assert.deepEqual(readJamCatalogue(storage), [entryWith({ id: "existing" })]);
});

test("missing and malformed storage values are handled without mutation", () => {
  const storage = new MemoryStorage();
  assert.deepEqual(readJamCatalogue(storage), []);
  storage.setItem(JAM_CATALOGUE_STORAGE_KEY, "not JSON");
  const before = storage.getItem(JAM_CATALOGUE_STORAGE_KEY);
  assert.throws(() => readJamCatalogue(storage), /Invalid JAM catalogue/u);
  assert.equal(storage.getItem(JAM_CATALOGUE_STORAGE_KEY), before);
});
