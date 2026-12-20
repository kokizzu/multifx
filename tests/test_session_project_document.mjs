import test from "node:test";
import assert from "node:assert/strict";

import { createSessionTakeFileNames } from "../web/session_recorder_manifest.mjs";
import {
  createSessionProjectDocument,
  parseSessionProjectDocument,
  serializeSessionProjectDocument,
  SESSION_PROJECT_LIMITS,
} from "../web/session_project_document.mjs";

const sessionId = "0f28e51b-a7ca-4a87-972b-2bbf43679840";
const takeIds = [
  "4c9dc3f4-6b95-4fd8-8b0b-0c1d9b57c42e",
  "935c3c7e-17b4-4c93-92fd-0cbcc16173f1",
  "af2c44e5-c1aa-4635-8c43-35f3e2bba8c1",
];
const frameCounts = [48000, 96000, 44100];
const knownTakes = new Map(takeIds.map((takeId, index) => {
  const names = createSessionTakeFileNames(
    `2026-12-20T12-3${index}-56.789Z`, takeId,
  );
  return [takeId, {
    takeId,
    manifestFilename: names.manifest,
    sampleRate: 48000,
    frames: frameCounts[index],
  }];
}));

function splitPunchSegments() {
  return [
    { takeId: takeIds[0], trackId: "guitar-1", timelineStartFrame: 0,
      sourceStartFrame: 0, frames: 24000 },
    { takeId: takeIds[1], trackId: "guitar-1", timelineStartFrame: 24000,
      sourceStartFrame: 0, frames: 48000 },
    { takeId: takeIds[0], trackId: "guitar-1", timelineStartFrame: 72000,
      sourceStartFrame: 24000, frames: 24000 },
    { takeId: takeIds[2], trackId: "guitar-2", timelineStartFrame: 0,
      sourceStartFrame: 0, frames: 44100 },
  ];
}

function validDocument() {
  return createSessionProjectDocument({
    sessionId,
    sampleRate: 48000,
    takeIds,
    segments: splitPunchSegments(),
  }, knownTakes);
}

test("session document round-trips two tracks and normalized post-punch source ranges", () => {
  const document = validDocument();
  const text = serializeSessionProjectDocument(document, knownTakes);
  const restored = parseSessionProjectDocument(text, knownTakes);

  assert.deepEqual(restored, document);
  assert.equal(document.duration_frames, 96000);
  assert.deepEqual(document.takes.map((take) => take.take_id), [...takeIds].sort());
  assert.deepEqual(document.segments.map((segment) => segment.track_id), [
    "guitar-1", "guitar-1", "guitar-1", "guitar-2",
  ]);
  assert.deepEqual(document.segments.map((segment) => segment.timeline_start_frame), [
    0, 24000, 72000, 0,
  ]);
  assert.deepEqual(document.segments.slice(0, 3).map((segment) => segment.source_start_frame), [
    0, 0, 24000,
  ]);
  assert.equal(document.segments[0].take_id, document.segments[2].take_id);
  assert.equal(Object.isFrozen(document), true);
  assert.equal(Object.isFrozen(document.takes), true);
  assert.equal(Object.isFrozen(document.segments), true);
});

test("rejects unknown, duplicate, unlisted, mismatched, and unsafe take references", () => {
  const unknownId = "bfbf97df-d4ea-4c5e-bc81-66d88342af49";
  assert.throws(() => createSessionProjectDocument({
    sessionId,
    sampleRate: 48000,
    takeIds: [unknownId],
    segments: [{ takeId: unknownId, trackId: "guitar-1", timelineStartFrame: 0,
      sourceStartFrame: 0, frames: 1 }],
  }, knownTakes), /unknown take/u);

  assert.throws(() => createSessionProjectDocument({
    sessionId,
    sampleRate: 48000,
    takeIds: [takeIds[0], takeIds[0]],
    segments: [{ takeId: takeIds[0], trackId: "guitar-1", timelineStartFrame: 0,
      sourceStartFrame: 0, frames: 1 }],
  }, knownTakes), /same take more than once/u);

  assert.throws(() => createSessionProjectDocument({
    sessionId,
    sampleRate: 48000,
    takeIds: [takeIds[0]],
    segments: [{ takeId: takeIds[1], trackId: "guitar-1", timelineStartFrame: 0,
      sourceStartFrame: 0, frames: 1 }],
  }, knownTakes), /unlisted take/u);

  const document = validDocument();
  const mismatchedFile = structuredClone(document);
  mismatchedFile.takes.find((take) => take.take_id === takeIds[0]).manifest_filename =
    knownTakes.get(takeIds[1]).manifestFilename;
  assert.throws(() => serializeSessionProjectDocument(mismatchedFile, knownTakes),
    /stable take ID|verified manifest/u);

  const mismatchedFrames = structuredClone(document);
  mismatchedFrames.takes.find((take) => take.take_id === takeIds[0]).frames += 1;
  assert.throws(() => serializeSessionProjectDocument(mismatchedFrames, knownTakes),
    /verified manifest/u);

  const unsafeFile = structuredClone(document);
  unsafeFile.takes[0].manifest_filename = `../${unsafeFile.takes[0].manifest_filename}`;
  assert.throws(() => serializeSessionProjectDocument(unsafeFile, knownTakes),
    /canonical local take manifest filename|stable take ID/u);
});

test("rejects unsupported track IDs and mismatched sample rates without resampling", () => {
  assert.deepEqual(SESSION_PROJECT_LIMITS.trackIds, ["guitar-1", "guitar-2"]);
  assert.throws(() => createSessionProjectDocument({
    sessionId,
    sampleRate: 48000,
    takeIds: [takeIds[0]],
    segments: [{ takeId: takeIds[0], trackId: "backing", timelineStartFrame: 0,
      sourceStartFrame: 0, frames: 100 }],
  }, knownTakes), /track ID/u);

  const incompatibleRateIndex = new Map(knownTakes);
  incompatibleRateIndex.set(takeIds[2], {
    ...knownTakes.get(takeIds[2]),
    sampleRate: 44100,
  });
  assert.throws(() => createSessionProjectDocument({
    sessionId,
    sampleRate: 48000,
    takeIds: [takeIds[2]],
    segments: [{ takeId: takeIds[2], trackId: "guitar-1", timelineStartFrame: 0,
      sourceStartFrame: 0, frames: 44100 }],
  }, incompatibleRateIndex), /sample rate/u);
});

test("accepts punch-split source takes but rejects overlapping normalized segments", () => {
  const document = validDocument();
  assert.equal(document.segments[0].take_id, document.segments[2].take_id);
  assert.equal(document.segments[2].source_start_frame, 24000);

  const overlapping = structuredClone(document);
  overlapping.segments[1].timeline_start_frame = 12000;
  assert.throws(() => serializeSessionProjectDocument(overlapping, knownTakes),
    /nonoverlapping within each normalized track/u);

  const sourceOverflow = structuredClone(document);
  sourceOverflow.segments[0].source_start_frame = 47000;
  assert.throws(() => serializeSessionProjectDocument(sourceOverflow, knownTakes),
    /exceeds its source take/u);
});

test("checks timeline bounds and derives duration from normalized segments", () => {
  const maxTimelineFrames = 48000 * SESSION_PROJECT_LIMITS.maximumSessionSeconds;
  assert.throws(() => createSessionProjectDocument({
    sessionId,
    sampleRate: 48000,
    takeIds: [takeIds[0]],
    segments: [{ takeId: takeIds[0], trackId: "guitar-1",
      timelineStartFrame: maxTimelineFrames - 100, sourceStartFrame: 0, frames: 48000 }],
  }, knownTakes), /duration limit/u);

  const wrongDuration = structuredClone(validDocument());
  wrongDuration.duration_frames += 1;
  assert.throws(() => serializeSessionProjectDocument(wrongDuration, knownTakes),
    /duration/u);
});

test("rejects unsupported versions, excessive entries, and oversized documents", () => {
  const document = validDocument();
  const unsupported = structuredClone(document);
  unsupported.schema_version = 2;
  assert.throws(() => serializeSessionProjectDocument(unsupported, knownTakes),
    /unsupported/u);

  const tooManyTakes = structuredClone(document);
  tooManyTakes.takes = Array.from({ length: SESSION_PROJECT_LIMITS.maximumTakes + 1 },
    () => document.takes[0]);
  assert.throws(() => parseSessionProjectDocument(JSON.stringify(tooManyTakes), knownTakes),
    /from one to/u);

  const tooManySegments = structuredClone(document);
  tooManySegments.segments = Array.from({ length: SESSION_PROJECT_LIMITS.maximumSegments + 1 },
    () => document.segments[0]);
  assert.throws(() => parseSessionProjectDocument(JSON.stringify(tooManySegments), knownTakes),
    /from one to/u);

  assert.throws(() => parseSessionProjectDocument(
    " ".repeat(SESSION_PROJECT_LIMITS.maximumDocumentBytes + 1), knownTakes,
  ), /size limit/u);
});

test("maximum take and segment counts remain inside the byte bound", () => {
  const takeIdsAtLimit = Array.from({ length: SESSION_PROJECT_LIMITS.maximumTakes },
    (_, index) => `00000000-0000-4000-8000-${index.toString(16).padStart(12, "0")}`);
  const takeIndexAtLimit = new Map(takeIdsAtLimit.map((takeId) => [takeId, {
    takeId,
    manifestFilename: createSessionTakeFileNames("2026-12-20T12-34-56.789Z", takeId).manifest,
    sampleRate: 48000,
    frames: 48000,
  }]));
  const segmentsAtLimit = [];
  for (const [index, takeId] of takeIdsAtLimit.entries()) {
    const timelineStartFrame = index * 48000;
    if (index < SESSION_PROJECT_LIMITS.maximumSegments - takeIdsAtLimit.length) {
      segmentsAtLimit.push(
        { takeId, trackId: "guitar-1", timelineStartFrame,
          sourceStartFrame: 0, frames: 24000 },
        { takeId, trackId: "guitar-1", timelineStartFrame: timelineStartFrame + 24000,
          sourceStartFrame: 24000, frames: 24000 },
      );
    } else {
      segmentsAtLimit.push({ takeId, trackId: "guitar-1", timelineStartFrame,
        sourceStartFrame: 0, frames: 48000 });
    }
  }
  const document = createSessionProjectDocument({
    sessionId,
    sampleRate: 48000,
    takeIds: takeIdsAtLimit,
    segments: segmentsAtLimit,
  }, takeIndexAtLimit);
  const text = serializeSessionProjectDocument(document, takeIndexAtLimit);

  assert.equal(document.takes.length, SESSION_PROJECT_LIMITS.maximumTakes);
  assert.equal(document.segments.length, SESSION_PROJECT_LIMITS.maximumSegments);
  assert.ok(new TextEncoder().encode(text).byteLength <=
    SESSION_PROJECT_LIMITS.maximumDocumentBytes);
});
