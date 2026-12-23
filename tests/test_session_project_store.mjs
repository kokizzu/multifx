import test from "node:test";
import assert from "node:assert/strict";

import {
  createSessionProjectDocument,
  createSessionProjectDocumentV2,
} from "../web/session_project_document.mjs";
import {
  completeSessionToneSnapshot,
  createSessionToneSnapshot,
} from "../web/session_tone_snapshot.mjs";
import {
  createSessionTakeFileNames,
  createSessionTakeManifest,
} from "../web/session_recorder_manifest.mjs";
import { encodePcm16Samples, makeWavHeader } from "../web/session_recorder_wav.mjs";
import {
  createSessionProjectStore,
  SESSION_PROJECT_STORE_LIMITS,
} from "../web/session_project_store.mjs";

const SAMPLE_RATE = 48000;
const SESSION_ID = "0f28e51b-a7ca-4a87-972b-2bbf43679840";
const TAKE_ID = "4c9dc3f4-6b95-4fd8-8b0b-0c1d9b57c42e";
const BACKING_ID = "af2c44e5-c1aa-4635-8c43-35f3e2bba8c1";
let databaseSequence = 0;

class MemoryRequest {
  result;
  error;
  onsuccess;
  onerror;
}

class MemoryTransaction {
  pending = 0;
  aborted = false;
  completed = false;
  finishScheduled = false;
  error = null;

  constructor(database, names, mode) {
    this.database = database;
    this.names = names;
    this.mode = mode;
    this.oncomplete = null;
    this.onerror = null;
    this.onabort = null;
    this.snapshots = mode === "readwrite"
      ? new Map(names.map((name) => [name, new Map(database.stores.get(name))]))
      : null;
  }

  objectStore(name) {
    assert.ok(this.names.includes(name));
    const store = this.database.stores.get(name);
    const keyPath = this.database.keyPaths.get(name);
    const request = (action) => {
      const result = new MemoryRequest();
      this.pending += 1;
      queueMicrotask(() => {
        if (this.aborted) {
          this.pending -= 1;
          this.#finishIfReady();
          return;
        }
        try {
          result.result = action();
          result.onsuccess?.({ target: result });
        } catch (error) {
          result.error = error;
          this.error = error;
          this.aborted = true;
          this.#rollback();
          result.onerror?.({ target: result });
        }
        this.pending -= 1;
        this.#finishIfReady();
      });
      return result;
    };
    return {
      count: () => request(() => store.size),
      get: (key) => request(() => {
        const value = store.get(key);
        return value === undefined ? undefined : structuredClone(value);
      }),
      getAll: () => request(() => [...store.values()].map((value) => structuredClone(value))),
      put: (value) => request(() => {
        if (this.mode !== "readwrite") throw new Error("Read-only transaction.");
        const copy = structuredClone(value);
        store.set(copy[keyPath], copy);
        return copy[keyPath];
      }),
      delete: (key) => request(() => {
        if (this.mode !== "readwrite") throw new Error("Read-only transaction.");
        store.delete(key);
      }),
    };
  }

  abort() {
    if (this.completed || this.aborted) return;
    this.aborted = true;
    this.#rollback();
    this.#finishIfReady();
  }

  #rollback() {
    if (!this.snapshots) return;
    for (const [name, snapshot] of this.snapshots) {
      this.database.stores.set(name, new Map(snapshot));
    }
  }

  #finishIfReady() {
    if (this.pending !== 0 || this.finishScheduled || this.completed) return;
    this.finishScheduled = true;
    queueMicrotask(() => {
      this.finishScheduled = false;
      if (this.pending !== 0 || this.completed) return;
      this.completed = true;
      if (this.aborted) this.onabort?.({ target: this });
      else this.oncomplete?.({ target: this });
    });
  }
}

class MemoryDatabase {
  constructor(state) {
    this.stores = state.stores;
    this.keyPaths = state.keyPaths;
    this.objectStoreNames = {
      contains: (name) => this.stores.has(name),
    };
  }

  createObjectStore(name, { keyPath }) {
    this.stores.set(name, new Map());
    this.keyPaths.set(name, keyPath);
    return {};
  }

  transaction(names, mode) {
    return new MemoryTransaction(this, Array.isArray(names) ? names : [names], mode);
  }

  close() {}
}

class MemoryIndexedDBFactory {
  databases = new Map();

  open(name, version) {
    const request = { result: null, error: null };
    queueMicrotask(() => {
      let state = this.databases.get(name);
      const upgraded = !state || state.version < version;
      if (!state) {
        state = { version, stores: new Map(), keyPaths: new Map() };
        this.databases.set(name, state);
      } else if (upgraded) {
        state.version = version;
      }
      request.result = new MemoryDatabase(state);
      if (upgraded) request.onupgradeneeded?.({ target: request });
      request.onsuccess?.({ target: request });
    });
    return request;
  }
}

function testDatabaseName() {
  databaseSequence += 1;
  return `multifx-session-project-test-${databaseSequence}`;
}

function namedBlob(blob, name) {
  Object.defineProperty(blob, "name", { value: name, configurable: true });
  return blob;
}

function makePcm16Wav(values, channels, sampleRate = SAMPLE_RATE) {
  const frames = values.length / channels;
  assert.equal(Number.isInteger(frames), true);
  return new Blob([
    makeWavHeader(channels, sampleRate, frames), encodePcm16Samples(Int16Array.from(values)),
  ], { type: "audio/wav" });
}

function makeTake(takeId = TAKE_ID, timestamp = "2026-12-21T12-34-56.789Z") {
  const names = createSessionTakeFileNames(timestamp, takeId);
  const frames = 4;
  const dryChannels = 1;
  const processedChannels = 2;
  const recording = {
    frames,
    sampleRate: SAMPLE_RATE,
    dryChannels,
    channels: processedChannels,
    droppedFrames: 0,
  };
  const startedTone = createSessionToneSnapshot({
    takeId,
    capturedAt: "2026-12-21T12:30:00.000Z",
    sampleRate: SAMPLE_RATE,
    dryChannels,
    processedChannels,
    scene: { name: "Store test", enabled: [true, false], outputDsp: {} },
  });
  const toneSnapshotText = completeSessionToneSnapshot(startedTone, recording);
  const manifest = createSessionTakeManifest({
    takeId,
    files: {
      dryWav: names.dryWav,
      processedWav: names.processedWav,
      toneSnapshot: names.toneSnapshot,
    },
    recording,
    toneSnapshotText,
  });
  return {
    takeId,
    manifestBlob: namedBlob(new Blob([manifest.manifestText]), names.manifest),
    dryBlob: namedBlob(makePcm16Wav([100, -200, 300, -400], 1), names.dryWav),
    processedBlob: namedBlob(
      makePcm16Wav([100, -100, 200, -200, 300, -300, 400, -400], 2),
      names.processedWav,
    ),
    toneBlob: namedBlob(new Blob([toneSnapshotText]), names.toneSnapshot),
  };
}

function makeToneFreeTake(takeId = TAKE_ID,
                          timestamp = "2026-12-21T12-34-57.789Z") {
  const names = createSessionTakeFileNames(timestamp, takeId);
  const frames = 4;
  const recording = {
    frames,
    sampleRate: SAMPLE_RATE,
    dryChannels: 1,
    channels: 2,
    droppedFrames: 0,
  };
  const manifest = createSessionTakeManifest({
    takeId,
    files: {
      dryWav: names.dryWav,
      processedWav: names.processedWav,
      toneSnapshot: null,
    },
    recording,
    toneSnapshotText: null,
  });
  return {
    takeId,
    manifestBlob: namedBlob(new Blob([manifest.manifestText]), manifest.manifestFilename),
    dryBlob: namedBlob(makePcm16Wav([100, -200, 300, -400], 1), names.dryWav),
    processedBlob: namedBlob(
      makePcm16Wav([100, -100, 200, -200, 300, -300, 400, -400], 2),
      names.processedWav,
    ),
    toneBlob: null,
  };
}

function makeFixture({ sessionId = SESSION_ID, includeBacking = true } = {}) {
  const take = makeTake();
  const knownTakes = new Map([[TAKE_ID, {
    takeId: TAKE_ID,
    manifestFilename: take.manifestBlob.name,
    sampleRate: SAMPLE_RATE,
    frames: 4,
  }]]);
  const backingBlob = makePcm16Wav([1000, -1000, 1200, -1200, 1400, -1400], 2);
  const backingFile = { sourceId: BACKING_ID, fileName: "backing.wav", blob: backingBlob };
  const knownBackings = new Map([[BACKING_ID, {
    sourceId: BACKING_ID,
    fileName: backingFile.fileName,
    byteLength: backingBlob.size,
    sampleRate: SAMPLE_RATE,
    channels: 2,
    frames: 3,
  }]]);
  const document = includeBacking
    ? createSessionProjectDocumentV2({
      sessionId,
      sampleRate: SAMPLE_RATE,
      takeIds: [TAKE_ID],
      segments: [{ takeId: TAKE_ID, trackId: "guitar-1", timelineStartFrame: 0,
        sourceStartFrame: 0, frames: 4 }],
      backingTrack: {
        sourceIds: [BACKING_ID], gain: 0.5, muted: false,
        segments: [{ sourceId: BACKING_ID, timelineStartFrame: 1,
          sourceStartFrame: 0, frames: 3 }],
      },
    }, knownTakes, knownBackings)
    : createSessionProjectDocument({
      sessionId,
      sampleRate: SAMPLE_RATE,
      takeIds: [TAKE_ID],
      segments: [{ takeId: TAKE_ID, trackId: "guitar-1", timelineStartFrame: 0,
        sourceStartFrame: 0, frames: 4 }],
    }, knownTakes);
  return {
    document,
    takeFiles: [take],
    backingFiles: includeBacking ? [backingFile] : [],
    take,
    backingFile,
  };
}

async function withStore(t, run) {
  const databaseName = testDatabaseName();
  const indexedDBFactory = new MemoryIndexedDBFactory();
  return run(createSessionProjectStore({ databaseName, indexedDBFactory }), indexedDBFactory);
}

test("local store persists a validated v2 document, paired takes, tone snapshot, and backing WAV", async (t) => {
  await withStore(t, async (store, indexedDBFactory) => {
    const fixture = makeFixture();
    const saved = await store.save({
      document: fixture.document,
      takeFiles: fixture.takeFiles,
      backingFiles: fixture.backingFiles,
    });
    const reopened = createSessionProjectStore({
      databaseName: `multifx-session-project-test-${databaseSequence}`,
      indexedDBFactory,
    });
    const restored = await reopened.load(SESSION_ID);

    assert.equal(saved.sessionId, SESSION_ID);
    assert.equal(saved.takeCount, 1);
    assert.equal(saved.backingSourceCount, 1);
    assert.equal(restored.document.schema_version, 2);
    assert.deepEqual(restored.document, fixture.document);
    assert.equal(restored.takeFiles.get(TAKE_ID).processedBlob.size,
      fixture.take.processedBlob.size);
    assert.equal(restored.takeFiles.get(TAKE_ID).toneBlob.name,
      fixture.take.toneBlob.name);
    assert.equal(restored.backingFiles.get(BACKING_ID).blob.size,
      fixture.backingFile.blob.size);
    assert.equal(restored.assetBytes, saved.assetBytes);
    assert.equal(restored.callbackDspPercent, 0);
    assert.equal(restored.callbackAudioBufferBytes, 0);
    assert.equal(restored.callbackEndpointConversions, 0);
    assert.equal(restored.validationWavHeaderBytesPeak, 32 * 2 * 44);
    assert.deepEqual(await reopened.list(), [saved]);
  });
});

test("local store persists and reloads native paired takes without fabricated tone metadata", async (t) => {
  await withStore(t, async (store, indexedDBFactory) => {
    const take = makeToneFreeTake();
    const knownTakes = new Map([[take.takeId, {
      takeId: take.takeId,
      manifestFilename: take.manifestBlob.name,
      sampleRate: SAMPLE_RATE,
      frames: 4,
    }]]);
    const document = createSessionProjectDocument({
      sessionId: SESSION_ID,
      sampleRate: SAMPLE_RATE,
      takeIds: [take.takeId],
      segments: [{ takeId: take.takeId, trackId: "guitar-1", timelineStartFrame: 0,
        sourceStartFrame: 0, frames: 4 }],
    }, knownTakes);
    const saved = await store.save({
      document,
      takeFiles: [take],
      backingFiles: [],
    });
    const reopened = createSessionProjectStore({
      databaseName: `multifx-session-project-test-${databaseSequence}`,
      indexedDBFactory,
    });
    const restored = await reopened.load(SESSION_ID);
    const attached = restored.takeFiles.get(TAKE_ID);

    assert.ok(attached);
    assert.equal(attached.toneBlob, null);
    assert.equal(attached.toneFilename, null);
    assert.equal(attached.dryBlob.size, take.dryBlob.size);
    assert.equal(attached.processedBlob.size, take.processedBlob.size);
    const documentBytes = new TextEncoder().encode(restored.documentText).byteLength;
    assert.equal(saved.assetBytes,
      documentBytes + take.manifestBlob.size + take.dryBlob.size + take.processedBlob.size);
  });
});

test("compare-and-save rejects a stale session without replacing the newer edit", async (t) => {
  await withStore(t, async (store) => {
    const fixture = makeFixture();
    const original = await store.save({
      document: fixture.document,
      takeFiles: fixture.takeFiles,
      backingFiles: fixture.backingFiles,
    });
    const editedDocument = structuredClone(fixture.document);
    editedDocument.backing_track.gain = 0.75;
    const edited = await store.saveIfUnchanged({
      document: editedDocument,
      takeFiles: fixture.takeFiles,
      backingFiles: fixture.backingFiles,
      expectedUpdatedAt: original.updatedAt,
    });
    assert.ok(edited.updatedAt > original.updatedAt);
    assert.equal((await store.load(SESSION_ID)).document.backing_track.gain, 0.75);

    const staleDocument = structuredClone(fixture.document);
    staleDocument.backing_track.gain = 0.25;
    await assert.rejects(store.saveIfUnchanged({
      document: staleDocument,
      takeFiles: fixture.takeFiles,
      backingFiles: fixture.backingFiles,
      expectedUpdatedAt: original.updatedAt,
    }), /changed since it was loaded/u);
    assert.equal((await store.load(SESSION_ID)).document.backing_track.gain, 0.75);
    await assert.rejects(store.saveIfUnchanged({
      document: staleDocument,
      takeFiles: fixture.takeFiles,
      backingFiles: fixture.backingFiles,
      expectedUpdatedAt: Number.MAX_SAFE_INTEGER,
    }), /expected update time is invalid/u);
  });
});

test("attaching a validated recorder take appends it to the selected guitar lane and reloads all files", async (t) => {
  await withStore(t, async (store, indexedDBFactory) => {
    const fixture = makeFixture();
    await store.save({
      document: fixture.document,
      takeFiles: fixture.takeFiles,
      backingFiles: fixture.backingFiles,
    });
    const appendedTake = makeTake(
      "935c3c7e-17b4-4c93-92fd-0cbcc16173f1",
      "2026-12-21T12-35-56.789Z",
    );

    const attached = await store.appendTakeToTrack({
      sessionId: SESSION_ID,
      trackId: "guitar-2",
      take: appendedTake,
    });

    assert.equal(attached.document.session_id, SESSION_ID);
    assert.equal(attached.document.duration_frames, 8);
    assert.deepEqual(attached.document.segments.filter((segment) =>
      segment.track_id === "guitar-1"), fixture.document.segments);
    assert.deepEqual(attached.document.segments.filter((segment) =>
      segment.track_id === "guitar-2"), [{
      take_id: appendedTake.takeId,
      track_id: "guitar-2",
      timeline_start_frame: 4,
      source_start_frame: 0,
      frames: 4,
    }]);
    assert.equal(attached.document.backing_track.gain, fixture.document.backing_track.gain);
    assert.equal(attached.document.backing_track.sources.length, 1);
    assert.equal(attached.takeFiles.size, 2);
    const restoredTake = attached.takeFiles.get(appendedTake.takeId);
    assert.equal(restoredTake.manifestBlob.name, appendedTake.manifestBlob.name);
    assert.equal(restoredTake.dryBlob.size, appendedTake.dryBlob.size);
    assert.equal(restoredTake.processedBlob.size, appendedTake.processedBlob.size);
    assert.equal(await restoredTake.toneBlob.text(), await appendedTake.toneBlob.text());
    assert.equal(attached.backingFiles.get(BACKING_ID).blob.size,
      fixture.backingFile.blob.size);

    const reopened = createSessionProjectStore({
      databaseName: `multifx-session-project-test-${databaseSequence}`,
      indexedDBFactory,
    });
    const reloaded = await reopened.load(SESSION_ID);
    assert.deepEqual(reloaded.document, attached.document);
    assert.equal(reloaded.takeFiles.get(appendedTake.takeId).dryBlob.size,
      appendedTake.dryBlob.size);
    assert.equal(reloaded.takeFiles.get(appendedTake.takeId).processedBlob.size,
      appendedTake.processedBlob.size);
    assert.equal(await reloaded.takeFiles.get(appendedTake.takeId).toneBlob.text(),
      await appendedTake.toneBlob.text());
    assert.equal(reloaded.backingFiles.get(BACKING_ID).blob.size,
      fixture.backingFile.blob.size);
  });
});

test("take attachment preserves an existing v1 session without a backing lane", async (t) => {
  await withStore(t, async (store) => {
    const fixture = makeFixture({ includeBacking: false });
    await store.save({
      document: fixture.document,
      takeFiles: fixture.takeFiles,
      backingFiles: [],
    });
    const appendedTake = makeTake(
      "935c3c7e-17b4-4c93-92fd-0cbcc16173f1",
      "2026-12-21T12-35-56.789Z",
    );

    const attached = await store.appendTakeToTrack({
      sessionId: SESSION_ID,
      trackId: "guitar-1",
      take: appendedTake,
    });

    assert.equal(attached.document.schema_version, 1);
    assert.equal(Object.hasOwn(attached.document, "backing_track"), false);
    assert.deepEqual(attached.document.segments.map((segment) => ({
      takeId: segment.take_id,
      trackId: segment.track_id,
      timelineStartFrame: segment.timeline_start_frame,
      sourceStartFrame: segment.source_start_frame,
      frames: segment.frames,
    })), [
      { takeId: TAKE_ID, trackId: "guitar-1", timelineStartFrame: 0,
        sourceStartFrame: 0, frames: 4 },
      { takeId: appendedTake.takeId, trackId: "guitar-1", timelineStartFrame: 4,
        sourceStartFrame: 0, frames: 4 },
    ]);
    assert.equal(attached.takeFiles.size, 2);
    assert.equal(attached.backingFiles.size, 0);
  });
});

test("take attachment rejects an invalid lane or duplicate without changing the saved project", async (t) => {
  await withStore(t, async (store) => {
    const fixture = makeFixture({ includeBacking: false });
    const originalIndex = await store.save({
      document: fixture.document,
      takeFiles: fixture.takeFiles,
      backingFiles: [],
    });
    const newTake = makeTake(
      "935c3c7e-17b4-4c93-92fd-0cbcc16173f1",
      "2026-12-21T12-35-56.789Z",
    );

    await assert.rejects(store.appendTakeToTrack({
      sessionId: SESSION_ID,
      trackId: "backing",
      take: newTake,
    }), /guitar-1 or guitar-2/u);
    await assert.rejects(store.appendTakeToTrack({
      sessionId: SESSION_ID,
      trackId: "guitar-2",
      take: fixture.take,
    }), /already attached/u);
    const invalidTake = {
      ...newTake,
      toneBlob: namedBlob(new Blob(["invalid tone snapshot"]), newTake.toneBlob.name),
    };
    await assert.rejects(store.appendTakeToTrack({
      sessionId: SESSION_ID,
      trackId: "guitar-2",
      take: invalidTake,
    }), /tone snapshot|recording metadata/iu);
    const afterRejectedAttachment = await store.load(SESSION_ID);
    assert.equal(afterRejectedAttachment.updatedAt, originalIndex.updatedAt);
    assert.deepEqual(afterRejectedAttachment.document, fixture.document);
    assert.equal(afterRejectedAttachment.takeFiles.size, 1);
  });
});

test("v1 projects restore without backing references or fabricated tone graphs", async (t) => {
  await withStore(t, async (store) => {
    const fixture = makeFixture({ includeBacking: false });
    await store.save({
      document: fixture.document,
      takeFiles: fixture.takeFiles,
      backingFiles: [],
    });
    const restored = await store.load(SESSION_ID);
    assert.equal(restored.document.schema_version, 1);
    assert.equal(Object.hasOwn(restored.document, "backing_track"), false);
    assert.equal(restored.backingFiles.size, 0);
  });
});

test("invalid, mismatched, and orphaned files cannot replace an existing session", async (t) => {
  await withStore(t, async (store) => {
    assert.equal(SESSION_PROJECT_STORE_LIMITS.maximumWavHeaderValidationWorkspaceBytes, 2816);
    const fixture = makeFixture();
    await store.save({
      document: fixture.document,
      takeFiles: fixture.takeFiles,
      backingFiles: fixture.backingFiles,
    });
    const invalidTake = {
      ...fixture.take,
      toneBlob: namedBlob(new Blob(["not the recorded tone snapshot"]),
        fixture.take.toneBlob.name),
    };
    await assert.rejects(store.save({
      document: fixture.document,
      takeFiles: [invalidTake],
      backingFiles: fixture.backingFiles,
    }), /Tone snapshot|recording metadata/u);
    await assert.rejects(store.save({
      document: fixture.document,
      takeFiles: [...fixture.takeFiles, makeTake(
        "935c3c7e-17b4-4c93-92fd-0cbcc16173f1",
        "2026-12-21T12-35-56.789Z",
      )],
      backingFiles: fixture.backingFiles,
    }), /match the project document exactly/u);
    const restored = await store.load(SESSION_ID);
    assert.equal(restored.takeFiles.get(TAKE_ID).toneBlob.size,
      fixture.take.toneBlob.size);
    assert.deepEqual(restored.document, fixture.document);
  });
});

test("store enforces its project-count bound and keeps existing projects listable", async (t) => {
  await withStore(t, async (store) => {
    const take = makeTake();
    const takeFiles = [take];
    for (let index = 1; index <= 16; index += 1) {
      const sessionId = `00000000-0000-4000-8000-${String(index).padStart(12, "0")}`;
      const fixture = makeFixture({ sessionId, includeBacking: false });
      await store.save({ document: fixture.document, takeFiles, backingFiles: [] });
    }
    const overflow = makeFixture({
      sessionId: "00000000-0000-4000-8000-000000000017",
      includeBacking: false,
    });
    await assert.rejects(store.save({
      document: overflow.document, takeFiles, backingFiles: [],
    }), /at most 16 projects/u);
    assert.equal((await store.list()).length, 16);
    assert.equal(await store.delete("00000000-0000-4000-8000-000000000001"), true);
    assert.equal(await store.delete("00000000-0000-4000-8000-000000000001"), false);
    assert.equal((await store.list()).length, 15);
  });
});

test("store rejects aggregate over-quota saves before writing either project or index", async (t) => {
  await withStore(t, async (store, indexedDBFactory) => {
    const databaseName = `multifx-session-project-test-${databaseSequence}`;
    await store.list();
    const state = indexedDBFactory.databases.get(databaseName);
    state.stores.get("project_index").set("00000000-0000-4000-8000-000000000099", {
      schemaVersion: 1,
      sessionId: "00000000-0000-4000-8000-000000000099",
      updatedAt: 1,
      sampleRateHz: SAMPLE_RATE,
      durationFrames: 1,
      takeCount: 1,
      backingSourceCount: 0,
      assetBytes: SESSION_PROJECT_STORE_LIMITS.maximumTotalStorageBytes,
    });
    const fixture = makeFixture({ includeBacking: false });
    await assert.rejects(store.save({
      document: fixture.document,
      takeFiles: fixture.takeFiles,
      backingFiles: [],
    }), /aggregate storage limit/u);
    assert.equal((await store.list()).length, 1);
    assert.equal(await store.load(SESSION_ID), null);
  });
});
