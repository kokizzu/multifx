import test from "node:test";
import assert from "node:assert/strict";

import { createSessionTakeFileNames } from "../web/session_recorder_manifest.mjs";
import {
  createSessionProjectDocument,
  createSessionProjectDocumentV2,
  SESSION_PROJECT_LIMITS,
} from "../web/session_project_document.mjs";
import {
  eraseSessionBackingInterval,
  eraseSessionProjectInterval,
  punchSessionBackingSource,
  punchSessionProjectTake,
} from "../web/session_project_edit.mjs";

const sessionId = "0f28e51b-a7ca-4a87-972b-2bbf43679840";
const takeIds = [
  "4c9dc3f4-6b95-4fd8-8b0b-0c1d9b57c42e",
  "935c3c7e-17b4-4c93-92fd-0cbcc16173f1",
  "af2c44e5-c1aa-4635-8c43-35f3e2bba8c1",
  "bfbf97df-d4ea-4c5e-bc81-66d88342af49",
];

function createTakeIndex(ids = takeIds, frames = 10_000) {
  return new Map(ids.map((takeId, index) => {
    const hour = String(12 + Math.floor(index / 60)).padStart(2, "0");
    const minute = String(index % 60).padStart(2, "0");
    const names = createSessionTakeFileNames(
      `2026-12-20T${hour}-${minute}-56.789Z`, takeId,
    );
    return [takeId, {
      takeId,
      manifestFilename: names.manifest,
      sampleRate: 48_000,
      frames: typeof frames === "function" ? frames(index) : frames,
    }];
  }));
}

const knownTakes = createTakeIndex();

function makeDocument(segments, ids = [...new Set(segments.map((segment) => segment.takeId))],
  takeIndex = knownTakes) {
  return createSessionProjectDocument({
    sessionId,
    sampleRate: 48_000,
    takeIds: ids,
    segments,
  }, takeIndex);
}

function threeLaneDocument() {
  return makeDocument([
    { takeId: takeIds[0], trackId: "guitar-1", timelineStartFrame: 1_000,
      sourceStartFrame: 500, frames: 100 },
    { takeId: takeIds[1], trackId: "guitar-1", timelineStartFrame: 1_200,
      sourceStartFrame: 200, frames: 200 },
    { takeId: takeIds[2], trackId: "guitar-2", timelineStartFrame: 1_100,
      sourceStartFrame: 20, frames: 500 },
  ]);
}

test("erase clips an interval on one track and advances the right source offset", () => {
  const original = threeLaneDocument();
  const edited = eraseSessionProjectInterval(original, {
    trackId: "guitar-1",
    startFrame: 1_040,
    endFrame: 1_260,
  }, knownTakes);

  assert.deepEqual(edited.segments, [
    { take_id: takeIds[0], track_id: "guitar-1", timeline_start_frame: 1_000,
      source_start_frame: 500, frames: 40 },
    { take_id: takeIds[1], track_id: "guitar-1", timeline_start_frame: 1_260,
      source_start_frame: 260, frames: 140 },
    { take_id: takeIds[2], track_id: "guitar-2", timeline_start_frame: 1_100,
      source_start_frame: 20, frames: 500 },
  ]);
  assert.deepEqual(original.segments[0], {
    take_id: takeIds[0], track_id: "guitar-1", timeline_start_frame: 1_000,
    source_start_frame: 500, frames: 100,
  });
});

test("erase removes a fully covered take reference and leaves other tracks untouched", () => {
  const original = threeLaneDocument();
  const edited = eraseSessionProjectInterval(original, {
    trackId: "guitar-1",
    startFrame: 1_190,
    endFrame: 1_410,
  }, knownTakes);

  assert.deepEqual(edited.takes.map((take) => take.take_id), [takeIds[0], takeIds[2]].sort());
  assert.deepEqual(edited.segments, [original.segments[0], original.segments[2]]);
});

test("punch replaces overlap with a new take and preserves left and right source ranges", () => {
  const original = threeLaneDocument();
  const edited = punchSessionProjectTake(original, {
    takeId: takeIds[3],
    trackId: "guitar-1",
    timelineStartFrame: 1_050,
    sourceStartFrame: 300,
    frames: 200,
  }, knownTakes);

  assert.deepEqual(edited.segments, [
    { take_id: takeIds[0], track_id: "guitar-1", timeline_start_frame: 1_000,
      source_start_frame: 500, frames: 50 },
    { take_id: takeIds[3], track_id: "guitar-1", timeline_start_frame: 1_050,
      source_start_frame: 300, frames: 200 },
    { take_id: takeIds[1], track_id: "guitar-1", timeline_start_frame: 1_250,
      source_start_frame: 250, frames: 150 },
    { take_id: takeIds[2], track_id: "guitar-2", timeline_start_frame: 1_100,
      source_start_frame: 20, frames: 500 },
  ]);
  assert.equal(edited.takes.length, 4);
  assert.equal(Object.isFrozen(edited), true);
  assert.equal(Object.isFrozen(edited.segments), true);
});

test("punch can fill a gap without changing another track or any existing source position", () => {
  const original = makeDocument([
    { takeId: takeIds[0], trackId: "guitar-1", timelineStartFrame: 100,
      sourceStartFrame: 700, frames: 100 },
    { takeId: takeIds[1], trackId: "guitar-1", timelineStartFrame: 300,
      sourceStartFrame: 900, frames: 100 },
    { takeId: takeIds[2], trackId: "guitar-2", timelineStartFrame: 100,
      sourceStartFrame: 200, frames: 500 },
  ]);
  const edited = punchSessionProjectTake(original, {
    takeId: takeIds[3],
    trackId: "guitar-1",
    timelineStartFrame: 200,
    sourceStartFrame: 10,
    frames: 50,
  }, knownTakes);

  assert.deepEqual(edited.segments.filter((segment) => segment.track_id === "guitar-1"), [
    { take_id: takeIds[0], track_id: "guitar-1", timeline_start_frame: 100,
      source_start_frame: 700, frames: 100 },
    { take_id: takeIds[3], track_id: "guitar-1", timeline_start_frame: 200,
      source_start_frame: 10, frames: 50 },
    { take_id: takeIds[1], track_id: "guitar-1", timeline_start_frame: 300,
      source_start_frame: 900, frames: 100 },
  ]);
  assert.deepEqual(edited.segments.find((segment) => segment.track_id === "guitar-2"),
    original.segments.find((segment) => segment.track_id === "guitar-2"));
});

test("editing a v2 session preserves the validated backing lane", () => {
  const backingId = "05a1e8ea-6f23-4f5a-8c34-739b0a39a950";
  const knownBackings = new Map([[backingId, {
    sourceId: backingId,
    fileName: "backing.wav",
    byteLength: 48_044,
    sampleRate: 48_000,
    channels: 1,
    frames: 24_000,
  }]]);
  const document = createSessionProjectDocumentV2({
    sessionId,
    sampleRate: 48_000,
    takeIds: [takeIds[0]],
    segments: [{ takeId: takeIds[0], trackId: "guitar-1", timelineStartFrame: 0,
      sourceStartFrame: 0, frames: 100 }],
    backingTrack: {
      sourceIds: [backingId],
      gain: 0.5,
      muted: false,
      segments: [{ sourceId: backingId, timelineStartFrame: 200,
        sourceStartFrame: 300, frames: 400 }],
    },
  }, knownTakes, knownBackings);
  const edited = punchSessionProjectTake(document, {
    takeId: takeIds[1],
    trackId: "guitar-1",
    timelineStartFrame: 0,
    sourceStartFrame: 400,
    frames: 100,
  }, knownTakes, knownBackings);

  assert.deepEqual(edited.backing_track, document.backing_track);
  assert.equal(edited.duration_frames, document.duration_frames);
});

test("backing erase preserves the surrounding source offsets and guitar tracks", () => {
  const backingIds = [
    "05a1e8ea-6f23-4f5a-8c34-739b0a39a950",
    "f0bf88d0-184f-4a10-8cc8-421c38889b1a",
  ];
  const knownBackings = new Map(backingIds.map((sourceId, index) => [sourceId, {
    sourceId,
    fileName: `backing-${index + 1}.wav`,
    byteLength: 48_044,
    sampleRate: 48_000,
    channels: index === 0 ? 1 : 2,
    frames: 24_000,
  }]));
  const document = createSessionProjectDocumentV2({
    sessionId,
    sampleRate: 48_000,
    takeIds: [takeIds[0], takeIds[2]],
    segments: [
      { takeId: takeIds[0], trackId: "guitar-1", timelineStartFrame: 0,
        sourceStartFrame: 100, frames: 500 },
      { takeId: takeIds[2], trackId: "guitar-2", timelineStartFrame: 0,
        sourceStartFrame: 200, frames: 600 },
    ],
    backingTrack: {
      sourceIds: backingIds,
      gain: 0.7,
      muted: false,
      segments: [
        { sourceId: backingIds[0], timelineStartFrame: 100,
          sourceStartFrame: 300, frames: 500 },
        { sourceId: backingIds[1], timelineStartFrame: 700,
          sourceStartFrame: 1_000, frames: 400 },
      ],
    },
  }, knownTakes, knownBackings);

  const edited = eraseSessionBackingInterval(document, {
    startFrame: 250,
    endFrame: 850,
  }, knownTakes, knownBackings);

  assert.deepEqual(edited.segments, document.segments);
  assert.deepEqual(edited.backing_track.segments, [
    { source_id: backingIds[0], timeline_start_frame: 100,
      source_start_frame: 300, frames: 150 },
    { source_id: backingIds[1], timeline_start_frame: 850,
      source_start_frame: 1_150, frames: 250 },
  ]);
  assert.equal(edited.backing_track.gain, 0.7);
  assert.equal(edited.backing_track.muted, false);
  assert.equal(edited.duration_frames, 1_100);
});

test("backing punch replaces overlaps without moving guitar lanes", () => {
  const backingIds = [
    "05a1e8ea-6f23-4f5a-8c34-739b0a39a950",
    "f0bf88d0-184f-4a10-8cc8-421c38889b1a",
  ];
  const knownBackings = new Map(backingIds.map((sourceId, index) => [sourceId, {
    sourceId,
    fileName: `backing-${index + 1}.wav`,
    byteLength: 48_044,
    sampleRate: 48_000,
    channels: 2,
    frames: 24_000,
  }]));
  const document = createSessionProjectDocumentV2({
    sessionId,
    sampleRate: 48_000,
    takeIds: [takeIds[0]],
    segments: [{ takeId: takeIds[0], trackId: "guitar-1", timelineStartFrame: 0,
      sourceStartFrame: 0, frames: 800 }],
    backingTrack: {
      sourceIds: backingIds,
      gain: 1,
      muted: true,
      segments: [
        { sourceId: backingIds[0], timelineStartFrame: 100,
          sourceStartFrame: 500, frames: 500 },
        { sourceId: backingIds[1], timelineStartFrame: 1_000,
          sourceStartFrame: 1_500, frames: 100 },
      ],
    },
  }, knownTakes, knownBackings);

  const edited = punchSessionBackingSource(document, {
    sourceId: backingIds[1],
    timelineStartFrame: 250,
    sourceStartFrame: 2_000,
    frames: 200,
  }, knownTakes, knownBackings);

  assert.deepEqual(edited.segments, document.segments);
  assert.deepEqual(edited.backing_track.segments, [
    { source_id: backingIds[0], timeline_start_frame: 100,
      source_start_frame: 500, frames: 150 },
    { source_id: backingIds[1], timeline_start_frame: 250,
      source_start_frame: 2_000, frames: 200 },
    { source_id: backingIds[0], timeline_start_frame: 450,
      source_start_frame: 850, frames: 150 },
    { source_id: backingIds[1], timeline_start_frame: 1_000,
      source_start_frame: 1_500, frames: 100 },
  ]);
  assert.equal(edited.backing_track.gain, 1);
  assert.equal(edited.backing_track.muted, true);
  assert.equal(Object.isFrozen(edited.backing_track.segments), true);
});

test("removing a complete backing source prunes only its reference and never mutates v1", () => {
  const backingId = "05a1e8ea-6f23-4f5a-8c34-739b0a39a950";
  const knownBackings = new Map([[backingId, {
    sourceId: backingId,
    fileName: "backing.wav",
    byteLength: 48_044,
    sampleRate: 48_000,
    channels: 1,
    frames: 24_000,
  }]]);
  const v2 = createSessionProjectDocumentV2({
    sessionId,
    sampleRate: 48_000,
    takeIds: [takeIds[0]],
    segments: [{ takeId: takeIds[0], trackId: "guitar-1", timelineStartFrame: 0,
      sourceStartFrame: 0, frames: 100 }],
    backingTrack: {
      sourceIds: [backingId],
      gain: 1,
      muted: false,
      segments: [{ sourceId: backingId, timelineStartFrame: 300,
        sourceStartFrame: 700, frames: 200 }],
    },
  }, knownTakes, knownBackings);
  const erased = eraseSessionBackingInterval(v2, {
    startFrame: 0,
    endFrame: 1_000,
  }, knownTakes, knownBackings);

  assert.deepEqual(erased.backing_track.sources, []);
  assert.deepEqual(erased.backing_track.segments, []);
  assert.equal(erased.duration_frames, 100);
  assert.throws(() => punchSessionBackingSource(v2, {
    sourceId: "f0bf88d0-184f-4a10-8cc8-421c38889b1a",
    timelineStartFrame: 0,
    sourceStartFrame: 0,
    frames: 1,
  }, knownTakes, knownBackings), /already be attached/u);
  assert.throws(() => punchSessionBackingSource(v2, {
    sourceId: backingId,
    timelineStartFrame: 0,
    sourceStartFrame: 23_999,
    frames: 2,
  }, knownTakes, knownBackings), /exceeds its attached source WAV/u);

  const v1 = threeLaneDocument();
  assert.throws(() => eraseSessionBackingInterval(v1, {
    startFrame: 0,
    endFrame: 1,
  }, knownTakes), /v2 session/u);
  assert.throws(() => punchSessionBackingSource(v1, {
    sourceId: backingId,
    timelineStartFrame: 0,
    sourceStartFrame: 0,
    frames: 1,
  }, knownTakes), /v2 session/u);
});

test("rejects invalid ranges, unknown takes and source overruns without mutating input", () => {
  const document = threeLaneDocument();
  const snapshot = structuredClone(document);
  assert.throws(() => eraseSessionProjectInterval(document, {
    trackId: "guitar-1", startFrame: 9, endFrame: 9,
  }, knownTakes), /endFrame/u);
  assert.throws(() => punchSessionProjectTake(document, {
    takeId: "00000000-0000-4000-8000-000000000099",
    trackId: "guitar-1", timelineStartFrame: 0, sourceStartFrame: 0, frames: 1,
  }, knownTakes), /unknown take/u);
  assert.throws(() => punchSessionProjectTake(document, {
    takeId: takeIds[0], trackId: "guitar-1", timelineStartFrame: 0,
    sourceStartFrame: 9_999, frames: 2,
  }, knownTakes), /source take/u);
  assert.deepEqual(document, snapshot);
});

test("revalidates source documents and preserves document bounds on failed edits", () => {
  const malformed = structuredClone(threeLaneDocument());
  malformed.segments[0].timeline_start_frame = -1;
  assert.throws(() => eraseSessionProjectInterval(malformed, {
    trackId: "guitar-1", startFrame: 1, endFrame: 2,
  }, knownTakes), /outside its supported range/u);

  const maxIds = Array.from({ length: SESSION_PROJECT_LIMITS.maximumTakes + 1 },
    (_, index) => `00000000-0000-4000-8000-${index.toString(16).padStart(12, "0")}`);
  const takeIndex = createTakeIndex(maxIds);
  const full = makeDocument(maxIds.slice(0, SESSION_PROJECT_LIMITS.maximumTakes).map(
    (takeId, index) => ({
      takeId,
      trackId: "guitar-1",
      timelineStartFrame: index * 200,
      sourceStartFrame: 0,
      frames: 100,
    })), maxIds.slice(0, SESSION_PROJECT_LIMITS.maximumTakes), takeIndex);
  assert.throws(() => punchSessionProjectTake(full, {
    takeId: maxIds[SESSION_PROJECT_LIMITS.maximumTakes],
    trackId: "guitar-1",
    timelineStartFrame: 50,
    sourceStartFrame: 0,
    frames: 10,
  }, takeIndex), /from one to/u);

  const maxSegmentIds = Array.from({ length: 32 }, (_, index) =>
    `10000000-0000-4000-8000-${index.toString(16).padStart(12, "0")}`);
  const maxSegmentIndex = createTakeIndex(maxSegmentIds);
  const segments = [];
  for (const [index, takeId] of maxSegmentIds.entries()) {
    const start = index * 1_000;
    if (index === 0) {
      segments.push(
        { takeId, trackId: "guitar-1", timelineStartFrame: start,
          sourceStartFrame: 0, frames: 300 },
        { takeId, trackId: "guitar-1", timelineStartFrame: start + 400,
          sourceStartFrame: 300, frames: 300 },
      );
    } else if (index < SESSION_PROJECT_LIMITS.maximumSegments - maxSegmentIds.length) {
      segments.push(
        { takeId, trackId: "guitar-1", timelineStartFrame: start,
          sourceStartFrame: 0, frames: 300 },
        { takeId, trackId: "guitar-1", timelineStartFrame: start + 400,
          sourceStartFrame: 300, frames: 300 },
      );
    } else {
      segments.push({ takeId, trackId: "guitar-1", timelineStartFrame: start,
        sourceStartFrame: 0, frames: 700 });
    }
  }
  const segmentBounded = makeDocument(segments, maxSegmentIds, maxSegmentIndex);
  assert.equal(segmentBounded.segments.length, SESSION_PROJECT_LIMITS.maximumSegments);
  const before = structuredClone(segmentBounded);
  assert.throws(() => punchSessionProjectTake(segmentBounded, {
    takeId: maxSegmentIds[0],
    trackId: "guitar-1",
    timelineStartFrame: 250,
    sourceStartFrame: 50,
    frames: 100,
  }, maxSegmentIndex), /from one to/u);
  assert.deepEqual(segmentBounded, before);
});
