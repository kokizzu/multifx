import {
  parseSessionProjectDocument,
  serializeSessionProjectDocument,
  SESSION_PROJECT_LIMITS,
} from "./session_project_document.mjs";
import { punchSessionProjectTake } from "./session_project_edit.mjs";
import { restoreSessionTakeFiles } from "./session_recorder_manifest.mjs";
import { inspectPcm16WavBlob } from "./session_recorder_wav.mjs";

const DATABASE_NAME = "multifx-browser-session-projects";
const DATABASE_VERSION = 1;
const PROJECT_STORE = "projects";
const PROJECT_INDEX_STORE = "project_index";
const MAX_PROJECTS = 16;
const MAX_DOCUMENT_BYTES = 16 * 1024;
const MAX_PROJECT_ASSET_BYTES = 1024 * 1024 * 1024;
const MAX_TOTAL_STORAGE_BYTES = 1024 * 1024 * 1024;
const MAX_BACKING_SOURCE_BYTES = 128 * 1024 * 1024;
const MAX_BACKING_TOTAL_BYTES = 512 * 1024 * 1024;
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;
const TAKE_INPUT_FIELDS = [
  "takeId", "manifestBlob", "dryBlob", "processedBlob", "toneBlob",
];
const STORED_TAKE_FIELDS = [
  "takeId", "manifestFilename", "dryFilename", "processedFilename", "toneFilename",
  "manifestBlob", "dryBlob", "processedBlob", "toneBlob",
];
const BACKING_INPUT_FIELDS = ["sourceId", "fileName", "blob"];
const STORED_BACKING_FIELDS = ["sourceId", "fileName", "blob"];
const PROJECT_FIELDS = [
  "schemaVersion", "sessionId", "documentText", "takes", "backingFiles",
  "assetBytes", "updatedAt",
];
const INDEX_FIELDS = [
  "schemaVersion", "sessionId", "updatedAt", "sampleRateHz", "durationFrames",
  "takeCount", "backingSourceCount", "assetBytes",
];

function exactFields(value, fields, label) {
  if (value === null || typeof value !== "object" || Array.isArray(value) ||
      Object.getPrototypeOf(value) !== Object.prototype ||
      Object.keys(value).length !== fields.length ||
      fields.some((field) => !Object.hasOwn(value, field))) {
    throw new TypeError(`${label} has missing or unsupported fields.`);
  }
}

function assertUuid(value, label) {
  if (typeof value !== "string" || !UUID_PATTERN.test(value)) {
    throw new TypeError(`${label} must be a lowercase UUID.`);
  }
}

function assertBlob(value, label) {
  if (!(value instanceof Blob)) throw new TypeError(`${label} must be a Blob.`);
}

function namedBlob(blob, name, label) {
  assertBlob(blob, label);
  if (typeof name !== "string" || name.length < 1 || name.length > 255 ||
      /[\\/:*?"<>|\u0000-\u001f]/u.test(name)) {
    throw new TypeError(`${label} filename is invalid.`);
  }
  const view = blob.slice(0, blob.size, blob.type);
  Object.defineProperty(view, "name", { value: name, configurable: true });
  return view;
}

function sameIdSet(expected, actual, label) {
  if (!Array.isArray(expected) || !Array.isArray(actual) ||
      expected.length !== actual.length || new Set(expected).size !== expected.length ||
      new Set(actual).size !== actual.length || expected.some((id) => !actual.includes(id))) {
    throw new TypeError(`${label} must match the project document exactly.`);
  }
}

function openDatabase(databaseName, indexedDBFactory) {
  if (!indexedDBFactory || typeof indexedDBFactory.open !== "function") {
    return Promise.reject(new Error("This browser does not provide local IndexedDB storage."));
  }
  return new Promise((resolve, reject) => {
    const request = indexedDBFactory.open(databaseName, DATABASE_VERSION);
    let settled = false;
    request.onupgradeneeded = () => {
      const database = request.result;
      if (!database.objectStoreNames.contains(PROJECT_STORE)) {
        database.createObjectStore(PROJECT_STORE, { keyPath: "sessionId" });
      }
      if (!database.objectStoreNames.contains(PROJECT_INDEX_STORE)) {
        database.createObjectStore(PROJECT_INDEX_STORE, { keyPath: "sessionId" });
      }
    };
    request.onerror = () => {
      settled = true;
      reject(request.error ?? new Error("Could not open local session storage."));
    };
    request.onblocked = () => {
      settled = true;
      reject(new Error("Local session storage is blocked by another page."));
    };
    request.onsuccess = () => {
      if (settled) {
        request.result.close();
        return;
      }
      resolve(request.result);
    };
  });
}

async function withDatabase(databaseName, indexedDBFactory, callback) {
  const database = await openDatabase(databaseName, indexedDBFactory);
  try {
    return await callback(database);
  } finally {
    database.close();
  }
}

function normalizeTake(input) {
  exactFields(input, TAKE_INPUT_FIELDS, "Session take attachment");
  assertUuid(input.takeId, "Take ID");
  const selectedFiles = [input.manifestBlob, input.dryBlob, input.processedBlob];
  if (input.toneBlob !== null) selectedFiles.push(input.toneBlob);
  const restoredPromise = restoreSessionTakeFiles(selectedFiles);
  return restoredPromise.then((restored) => {
    if (restored.takeId !== input.takeId) {
      throw new TypeError("Session take attachment does not match its manifest ID.");
    }
    const take = {
      takeId: restored.takeId,
      manifestFilename: restored.manifestBlob.name,
      dryFilename: restored.dryBlob.name,
      processedFilename: restored.processedBlob.name,
      toneFilename: restored.toneBlob?.name ?? null,
      manifestBlob: restored.manifestBlob,
      dryBlob: restored.dryBlob,
      processedBlob: restored.processedBlob,
      toneBlob: restored.toneBlob,
    };
    return {
      take,
      metadata: {
        takeId: restored.takeId,
        manifestFilename: restored.manifestBlob.name,
        sampleRate: restored.sampleRate,
        frames: restored.frames,
      },
    };
  });
}

async function normalizeBacking(input) {
  exactFields(input, BACKING_INPUT_FIELDS, "Backing WAV attachment");
  assertUuid(input.sourceId, "Backing source ID");
  assertBlob(input.blob, "Backing WAV");
  if (!Number.isSafeInteger(input.blob.size) || input.blob.size < 44 ||
      input.blob.size > MAX_BACKING_SOURCE_BYTES) {
    throw new RangeError("Backing WAV is empty or exceeds the per-source byte limit.");
  }
  const metadata = await inspectPcm16WavBlob(input.blob);
  return {
    stored: { sourceId: input.sourceId, fileName: input.fileName, blob: input.blob },
    metadata: {
      sourceId: input.sourceId,
      fileName: input.fileName,
      byteLength: input.blob.size,
      sampleRate: metadata.sampleRate,
      channels: metadata.channels,
      frames: metadata.frames,
    },
  };
}

async function prepareProject({ document, takeFiles, backingFiles }, updatedAt) {
  if (!Array.isArray(takeFiles) || takeFiles.length < 1 || takeFiles.length > 32 ||
      !Array.isArray(backingFiles) || backingFiles.length > 8) {
    throw new RangeError("Session attachments exceed their supported take or backing-source count.");
  }
  const normalizedTakes = await Promise.all(takeFiles.map(normalizeTake));
  const takeIds = normalizedTakes.map(({ take }) => take.takeId);
  const knownTakes = new Map(normalizedTakes.map(({ metadata }) => [metadata.takeId, metadata]));
  const normalizedBackings = await Promise.all(backingFiles.map(normalizeBacking));
  const backingIds = normalizedBackings.map(({ stored }) => stored.sourceId);
  const knownBackings = new Map(normalizedBackings.map(({ metadata }) => [
    metadata.sourceId, metadata,
  ]));
  const documentTakeIds = document?.takes?.map((take) => take?.take_id);
  const documentBackingIds = document?.schema_version === 2
    ? document.backing_track?.sources?.map((source) => source?.source_id) ?? []
    : [];
  sameIdSet(documentTakeIds ?? [], takeIds, "Take attachments");
  sameIdSet(documentBackingIds, backingIds, "Backing attachments");

  const documentText = serializeSessionProjectDocument(document, knownTakes, knownBackings);
  const validatedDocument = parseSessionProjectDocument(
    documentText, knownTakes, knownBackings,
  );
  let assetBytes = new TextEncoder().encode(documentText).byteLength;
  const takes = normalizedTakes.map(({ take }) => {
    assetBytes += take.manifestBlob.size + take.dryBlob.size + take.processedBlob.size +
      (take.toneBlob?.size ?? 0);
    return take;
  });
  const storedBackings = normalizedBackings.map(({ stored }) => {
    assetBytes += stored.blob.size;
    return stored;
  });
  if (!Number.isSafeInteger(assetBytes) || assetBytes > MAX_PROJECT_ASSET_BYTES) {
    throw new RangeError("Session project assets exceed the local storage limit.");
  }
  if (validatedDocument.schema_version === 2) {
    const backingBytes = validatedDocument.backing_track.sources.reduce(
      (total, source) => total + source.byte_length, 0,
    );
    if (!Number.isSafeInteger(backingBytes) || backingBytes > MAX_BACKING_TOTAL_BYTES) {
      throw new RangeError("Backing WAV attachments exceed the aggregate byte limit.");
    }
  }
  const record = {
    schemaVersion: 1,
    sessionId: validatedDocument.session_id,
    documentText,
    takes,
    backingFiles: storedBackings,
    assetBytes,
    updatedAt,
  };
  return { record, document: validatedDocument };
}

function projectIndex(record, document) {
  return {
    schemaVersion: 1,
    sessionId: record.sessionId,
    updatedAt: record.updatedAt,
    sampleRateHz: document.sample_rate_hz,
    durationFrames: document.duration_frames,
    takeCount: record.takes.length,
    backingSourceCount: record.backingFiles.length,
    assetBytes: record.assetBytes,
  };
}

function saveRecord(database, record, indexRecord, expectedUpdatedAt) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(
      [PROJECT_STORE, PROJECT_INDEX_STORE], "readwrite",
    );
    const projects = transaction.objectStore(PROJECT_STORE);
    const index = transaction.objectStore(PROJECT_INDEX_STORE);
    let currentRows;
    let failure = null;
    let queued = false;
    const queueWrite = () => {
      if (queued || currentRows === undefined) return;
      queued = true;
      let indexes;
      try {
        indexes = currentRows.map(validateIndexRecord);
      } catch (error) {
        failure = error;
        transaction.abort();
        return;
      }
      const existing = indexes.find((row) => row.sessionId === record.sessionId);
      if (expectedUpdatedAt !== undefined &&
          (!existing || existing.updatedAt !== expectedUpdatedAt)) {
        failure = new Error("Session changed since it was loaded; reload before saving.");
        transaction.abort();
        return;
      }
      if (!existing && indexes.length >= MAX_PROJECTS) {
        failure = new RangeError(`Local session storage keeps at most ${MAX_PROJECTS} projects.`);
        transaction.abort();
        return;
      }
      const storedBytes = indexes.reduce((total, row) => total + row.assetBytes, 0);
      const replacedBytes = existing?.assetBytes ?? 0;
      if (storedBytes - replacedBytes + record.assetBytes > MAX_TOTAL_STORAGE_BYTES) {
        failure = new RangeError("Local session projects exceed the aggregate storage limit.");
        transaction.abort();
        return;
      }
      projects.put(record);
      index.put(indexRecord);
    };
    const rowsRequest = index.getAll();
    rowsRequest.onsuccess = () => {
      currentRows = rowsRequest.result;
      queueWrite();
    };
    rowsRequest.onerror = () => {
      failure = rowsRequest.error ?? new Error("Could not read local session indexes.");
      transaction.abort();
    };
    transaction.oncomplete = () => resolve(indexRecord);
    transaction.onerror = () => reject(failure ?? transaction.error ??
      new Error("Could not save the local session project."));
    transaction.onabort = () => reject(failure ?? transaction.error ??
      new Error("Local session saving was cancelled."));
  });
}

function readProject(database, sessionId) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(PROJECT_STORE, "readonly");
    const request = transaction.objectStore(PROJECT_STORE).get(sessionId);
    let value = null;
    request.onsuccess = () => { value = request.result ?? null; };
    request.onerror = () => reject(request.error ?? new Error("Could not read the local session project."));
    transaction.oncomplete = () => resolve(value);
    transaction.onerror = () => reject(transaction.error ?? new Error("Could not read the local session project."));
    transaction.onabort = () => reject(transaction.error ?? new Error("Local session reading was cancelled."));
  });
}

function readIndex(database) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(PROJECT_INDEX_STORE, "readonly");
    const request = transaction.objectStore(PROJECT_INDEX_STORE).getAll();
    let values = [];
    request.onsuccess = () => { values = request.result; };
    request.onerror = () => reject(request.error ?? new Error("Could not list local session projects."));
    transaction.oncomplete = () => resolve(values);
    transaction.onerror = () => reject(transaction.error ?? new Error("Could not list local session projects."));
    transaction.onabort = () => reject(transaction.error ?? new Error("Local session listing was cancelled."));
  });
}

function deleteProject(database, sessionId) {
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(
      [PROJECT_STORE, PROJECT_INDEX_STORE], "readwrite",
    );
    const projects = transaction.objectStore(PROJECT_STORE);
    const index = transaction.objectStore(PROJECT_INDEX_STORE);
    const request = index.get(sessionId);
    let existed = false;
    request.onsuccess = () => {
      existed = request.result !== undefined;
      projects.delete(sessionId);
      index.delete(sessionId);
    };
    request.onerror = () => reject(request.error ?? new Error("Could not inspect the local session project."));
    transaction.oncomplete = () => resolve(existed);
    transaction.onerror = () => reject(transaction.error ?? new Error("Could not delete the local session project."));
    transaction.onabort = () => reject(transaction.error ?? new Error("Local session deletion was cancelled."));
  });
}

function validateIndexRecord(value) {
  exactFields(value, INDEX_FIELDS, "Local session index record");
  assertUuid(value.sessionId, "Session ID");
  if (value.schemaVersion !== 1 || !Number.isSafeInteger(value.updatedAt) ||
      !Number.isSafeInteger(value.sampleRateHz) || value.sampleRateHz < 8000 ||
      value.sampleRateHz > 192000 || !Number.isSafeInteger(value.durationFrames) ||
      value.durationFrames < 1 || !Number.isSafeInteger(value.takeCount) ||
      value.takeCount < 1 || value.takeCount > 32 ||
      !Number.isSafeInteger(value.backingSourceCount) || value.backingSourceCount < 0 ||
      value.backingSourceCount > 8 || !Number.isSafeInteger(value.assetBytes) ||
      value.assetBytes < 1 || value.assetBytes > MAX_PROJECT_ASSET_BYTES) {
    throw new TypeError("Local session index record is invalid.");
  }
  return Object.freeze({ ...value });
}

function validateStoredProjectShape(value) {
  exactFields(value, PROJECT_FIELDS, "Local session project");
  assertUuid(value.sessionId, "Session ID");
  if (value.schemaVersion !== 1 || typeof value.documentText !== "string" ||
      !Array.isArray(value.takes) || !Array.isArray(value.backingFiles) ||
      value.takes.length < 1 || value.takes.length > 32 ||
      value.backingFiles.length > 8 ||
      value.documentText.length > MAX_DOCUMENT_BYTES ||
      new TextEncoder().encode(value.documentText).byteLength > MAX_DOCUMENT_BYTES ||
      !Number.isSafeInteger(value.assetBytes) || value.assetBytes < 1 ||
      value.assetBytes > MAX_PROJECT_ASSET_BYTES || !Number.isSafeInteger(value.updatedAt)) {
    throw new TypeError("Stored local session project is invalid.");
  }
  for (const take of value.takes) {
    exactFields(take, STORED_TAKE_FIELDS, "Stored take attachment");
    for (const field of ["manifestBlob", "dryBlob", "processedBlob"]) {
      assertBlob(take[field], `Stored ${field}`);
    }
    if (take.toneBlob === null) {
      if (take.toneFilename !== null) {
        throw new TypeError("A missing stored tone snapshot cannot have a filename.");
      }
    } else {
      assertBlob(take.toneBlob, "Stored tone snapshot");
      if (typeof take.toneFilename !== "string") {
        throw new TypeError("A stored tone snapshot must have a filename.");
      }
    }
  }
  for (const backing of value.backingFiles) {
    exactFields(backing, STORED_BACKING_FIELDS, "Stored backing attachment");
    assertUuid(backing.sourceId, "Backing source ID");
    assertBlob(backing.blob, "Stored backing WAV");
  }
}

async function restoreRecord(value) {
  validateStoredProjectShape(value);
  let rawDocument;
  try {
    rawDocument = JSON.parse(value.documentText);
  } catch {
    throw new TypeError("Stored session document is not valid JSON.");
  }
  const takeFiles = value.takes.map((take) => ({
    takeId: take.takeId,
    manifestBlob: namedBlob(take.manifestBlob, take.manifestFilename, "Stored manifest"),
    dryBlob: namedBlob(take.dryBlob, take.dryFilename, "Stored dry WAV"),
    processedBlob: namedBlob(take.processedBlob, take.processedFilename, "Stored processed WAV"),
    toneBlob: take.toneBlob === null
      ? null : namedBlob(take.toneBlob, take.toneFilename, "Stored tone snapshot"),
  }));
  const backingFiles = value.backingFiles.map((backing) => ({ ...backing }));
  const prepared = await prepareProject({
    document: rawDocument,
    takeFiles,
    backingFiles,
  }, value.updatedAt);
  if (prepared.record.sessionId !== value.sessionId ||
      prepared.record.documentText !== value.documentText ||
      prepared.record.assetBytes !== value.assetBytes) {
    throw new TypeError("Stored session index metadata does not match its validated assets.");
  }
  return prepared;
}

function loadedProject(record, document) {
  const takeFiles = new Map(record.takes.map((take) => [take.takeId, {
    manifestFilename: take.manifestFilename,
    manifestBlob: take.manifestBlob,
    dryFilename: take.dryFilename,
    dryBlob: take.dryBlob,
    processedFilename: take.processedFilename,
    processedBlob: take.processedBlob,
    toneFilename: take.toneFilename,
    toneBlob: take.toneBlob,
  }]));
  const backingFiles = new Map(record.backingFiles.map((backing) => [backing.sourceId, {
    fileName: backing.fileName,
    blob: backing.blob,
  }]));
  return Object.freeze({
    document,
    documentText: record.documentText,
    takeFiles,
    backingFiles,
    assetBytes: record.assetBytes,
    updatedAt: record.updatedAt,
    callbackDspPercent: 0,
    callbackAudioBufferBytes: 0,
    callbackEndpointConversions: 0,
    validationWavHeaderBytesPeak: 32 * 2 * 44,
  });
}

async function appendTakeToProjectLane(store, input) {
  exactFields(input, ["sessionId", "trackId", "take"],
    "Session recorder take attachment");
  assertUuid(input.sessionId, "Session ID");
  if (!SESSION_PROJECT_LIMITS.trackIds.includes(input.trackId)) {
    throw new TypeError("Take attachment trackId must be guitar-1 or guitar-2.");
  }

  const normalized = await normalizeTake(input.take);
  const current = await store.load(input.sessionId);
  if (!current) throw new TypeError("Selected session project does not exist.");
  if (current.takeFiles.has(normalized.take.takeId)) {
    throw new TypeError("That take is already attached to this project.");
  }
  if (current.document.takes.length >= SESSION_PROJECT_LIMITS.maximumTakes) {
    throw new RangeError("The session project already has the maximum number of takes.");
  }
  if (normalized.metadata.sampleRate !== current.document.sample_rate_hz) {
    throw new TypeError("The recorded take sample rate must match the session project.");
  }

  const knownTakes = new Map(current.document.takes.map((reference) => {
    const attached = current.takeFiles.get(reference.take_id);
    if (!attached) throw new TypeError("A project take attachment is missing.");
    return [reference.take_id, {
      takeId: reference.take_id,
      manifestFilename: attached.manifestFilename,
      sampleRate: current.document.sample_rate_hz,
      frames: reference.frames,
    }];
  }));
  const knownBackings = new Map();
  for (const source of current.document.backing_track?.sources ?? []) {
    const attached = current.backingFiles.get(source.source_id);
    if (!attached) throw new TypeError("A project backing attachment is missing.");
    knownBackings.set(source.source_id, {
      sourceId: source.source_id,
      fileName: attached.fileName,
      byteLength: attached.blob.size,
      sampleRate: source.sample_rate_hz,
      channels: source.channels,
      frames: source.frames,
    });
  }
  knownTakes.set(normalized.metadata.takeId, normalized.metadata);

  const timelineStartFrame = current.document.duration_frames;
  const document = punchSessionProjectTake(current.document, {
    takeId: normalized.take.takeId,
    trackId: input.trackId,
    timelineStartFrame,
    sourceStartFrame: 0,
    frames: normalized.metadata.frames,
  }, knownTakes, knownBackings);
  const takeFiles = current.document.takes.map((reference) => {
    const attached = current.takeFiles.get(reference.take_id);
    return {
      takeId: reference.take_id,
      manifestBlob: attached.manifestBlob,
      dryBlob: attached.dryBlob,
      processedBlob: attached.processedBlob,
      toneBlob: attached.toneBlob,
    };
  });
  takeFiles.push({
    takeId: normalized.take.takeId,
    manifestBlob: normalized.take.manifestBlob,
    dryBlob: normalized.take.dryBlob,
    processedBlob: normalized.take.processedBlob,
    toneBlob: normalized.take.toneBlob,
  });
  const backingFiles = [...current.backingFiles].map(([sourceId, attached]) => ({
    sourceId,
    fileName: attached.fileName,
    blob: attached.blob,
  }));

  await store.saveIfUnchanged({
    document,
    takeFiles,
    backingFiles,
    expectedUpdatedAt: current.updatedAt,
  });
  const reloaded = await store.load(input.sessionId);
  const segments = reloaded?.document.segments.filter((segment) =>
    segment.take_id === normalized.take.takeId) ?? [];
  const restoredTake = reloaded?.takeFiles.get(normalized.take.takeId);
  if (!reloaded || !restoredTake || segments.length !== 1 ||
      segments[0].track_id !== input.trackId ||
      segments[0].timeline_start_frame !== timelineStartFrame ||
      segments[0].source_start_frame !== 0 ||
      segments[0].frames !== normalized.metadata.frames ||
      restoredTake.manifestBlob.size !== normalized.take.manifestBlob.size ||
      restoredTake.dryBlob.size !== normalized.take.dryBlob.size ||
      restoredTake.processedBlob.size !== normalized.take.processedBlob.size ||
      (restoredTake.toneBlob?.size ?? 0) !== (normalized.take.toneBlob?.size ?? 0)) {
    throw new TypeError("The attached take did not survive session reload validation.");
  }
  return reloaded;
}

export function createSessionProjectStore({
  databaseName = DATABASE_NAME,
  indexedDBFactory = globalThis.indexedDB,
} = {}) {
  if (typeof databaseName !== "string" || databaseName.length < 1 ||
      databaseName.length > 96) {
    throw new TypeError("Session database name is invalid.");
  }
  const store = {
    async save(input) {
      exactFields(input, ["document", "takeFiles", "backingFiles"], "Session save request");
      const prepared = await prepareProject(input, Date.now());
      const index = projectIndex(prepared.record, prepared.document);
      return withDatabase(databaseName, indexedDBFactory, (database) =>
        saveRecord(database, prepared.record, index));
    },
    async saveIfUnchanged(input) {
      exactFields(input, [
        "document", "takeFiles", "backingFiles", "expectedUpdatedAt",
      ], "Session compare-and-save request");
      if (!Number.isSafeInteger(input.expectedUpdatedAt) || input.expectedUpdatedAt < 0 ||
          input.expectedUpdatedAt >= Number.MAX_SAFE_INTEGER) {
        throw new RangeError("Session expected update time is invalid.");
      }
      const updatedAt = Math.max(Date.now(), input.expectedUpdatedAt + 1);
      const prepared = await prepareProject(input, updatedAt);
      const index = projectIndex(prepared.record, prepared.document);
      return withDatabase(databaseName, indexedDBFactory, (database) =>
        saveRecord(database, prepared.record, index, input.expectedUpdatedAt));
    },
    // Attach a validated recorder bundle at the current session end and reload it.
    async appendTakeToTrack(input) {
      return appendTakeToProjectLane(store, input);
    },
    async load(sessionId) {
      assertUuid(sessionId, "Session ID");
      return withDatabase(databaseName, indexedDBFactory, async (database) => {
        const record = await readProject(database, sessionId);
        if (record === null) return null;
        const prepared = await restoreRecord(record);
        return loadedProject(prepared.record, prepared.document);
      });
    },
    async list() {
      return withDatabase(databaseName, indexedDBFactory, async (database) => {
        const rows = await readIndex(database);
        if (!Array.isArray(rows) || rows.length > MAX_PROJECTS) {
          throw new TypeError("Local session index is invalid.");
        }
        const indexes = rows.map(validateIndexRecord);
        if (indexes.reduce((total, row) => total + row.assetBytes, 0) >
            MAX_TOTAL_STORAGE_BYTES) {
          throw new TypeError("Local session index exceeds its aggregate storage limit.");
        }
        return Object.freeze(indexes.sort((left, right) =>
          right.updatedAt - left.updatedAt || left.sessionId.localeCompare(right.sessionId)));
      });
    },
    async delete(sessionId) {
      assertUuid(sessionId, "Session ID");
      return withDatabase(databaseName, indexedDBFactory, (database) =>
        deleteProject(database, sessionId));
    },
  };
  return Object.freeze(store);
}

export const SESSION_PROJECT_STORE_LIMITS = Object.freeze({
  databaseVersion: DATABASE_VERSION,
  maximumProjects: MAX_PROJECTS,
  maximumProjectAssetBytes: MAX_PROJECT_ASSET_BYTES,
  maximumTotalStorageBytes: MAX_TOTAL_STORAGE_BYTES,
  maximumBackingSourceBytes: MAX_BACKING_SOURCE_BYTES,
  maximumBackingTotalBytes: MAX_BACKING_TOTAL_BYTES,
  maximumWavHeaderValidationWorkspaceBytes: 32 * 2 * 44,
  callbackDspPercent: 0,
  callbackAudioBufferBytes: 0,
  callbackEndpointConversions: 0,
});
