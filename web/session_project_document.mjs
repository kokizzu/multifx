import { createSessionTakeFileNames } from "./session_recorder_manifest.mjs";

const FORMAT = "multifx.session-project";
const VERSION = 1;
const MAX_DOCUMENT_BYTES = 16 * 1024;
const MAX_TAKES = 32;
const MAX_SEGMENTS = 48;
const MAX_TAKE_SECONDS = 300;
const MAX_SESSION_SECONDS = 24 * 60 * 60;
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const TRACK_ORDER = new Map([["guitar-1", 0], ["guitar-2", 1]]);
const TAKE_FILENAME_PATTERN = /^multifx-session-(\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}\.\d{3}Z)-([0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})\.json$/i;

function assertRecord(value, label) {
  if (value === null || typeof value !== "object" || Array.isArray(value) ||
      Object.getPrototypeOf(value) !== Object.prototype) {
    throw new TypeError(`${label} must be a JSON object.`);
  }
}

function assertExactFields(value, fields, label) {
  assertRecord(value, label);
  const actual = Object.keys(value);
  if (actual.length !== fields.length ||
      fields.some((field) => !Object.hasOwn(value, field))) {
    throw new TypeError(`${label} has missing or unsupported fields.`);
  }
}

function assertInteger(value, label, minimum, maximum) {
  if (!Number.isSafeInteger(value) || value < minimum || value > maximum) {
    throw new RangeError(`${label} is outside its supported range.`);
  }
}

function assertUuid(value, label) {
  if (typeof value !== "string" || !UUID_PATTERN.test(value) ||
      value !== value.toLowerCase()) {
    throw new TypeError(`${label} must be a lowercase UUID.`);
  }
}

function assertCanonicalTakeFilename(filename, takeId, label) {
  if (typeof filename !== "string") {
    throw new TypeError(`${label} must be a canonical local take manifest filename.`);
  }
  const match = TAKE_FILENAME_PATTERN.exec(filename);
  if (!match || match[2].toLowerCase() !== takeId) {
    throw new TypeError(`${label} does not match its stable take ID.`);
  }
  if (createSessionTakeFileNames(match[1], takeId).manifest !== filename) {
    throw new TypeError(`${label} is not a canonical local take manifest filename.`);
  }
}

function takeMetadata(takeIndex, takeId) {
  if (!(takeIndex instanceof Map)) {
    throw new TypeError("A verified take index is required to validate session references.");
  }
  const metadata = takeIndex.get(takeId);
  if (metadata === undefined) {
    throw new TypeError(`Session references unknown take ${takeId}.`);
  }
  assertExactFields(metadata, ["takeId", "manifestFilename", "sampleRate", "frames"],
    "Known take metadata");
  assertUuid(metadata.takeId, "Known take ID");
  if (metadata.takeId !== takeId) {
    throw new TypeError("Known take index key does not match its take ID.");
  }
  assertCanonicalTakeFilename(metadata.manifestFilename, takeId,
    "Known take manifest filename");
  assertInteger(metadata.sampleRate, "Known take sample rate", 8000, 192000);
  assertInteger(metadata.frames, "Known take frame count", 1,
    Math.floor(metadata.sampleRate * MAX_TAKE_SECONDS));
  return metadata;
}

function compareTakes(left, right) {
  return left.take_id.localeCompare(right.take_id);
}

function compareSegments(left, right) {
  const trackDifference = TRACK_ORDER.get(left.track_id) - TRACK_ORDER.get(right.track_id);
  if (trackDifference !== 0) return trackDifference;
  if (left.timeline_start_frame !== right.timeline_start_frame) {
    return left.timeline_start_frame - right.timeline_start_frame;
  }
  return left.take_id.localeCompare(right.take_id);
}

function canonicalizeTakes(takes, sampleRate, takeIndex) {
  if (!Array.isArray(takes) || takes.length < 1 || takes.length > MAX_TAKES) {
    throw new RangeError(`A session must reference from one to ${MAX_TAKES} takes.`);
  }
  const seen = new Set();
  const normalized = [];
  for (const take of takes) {
    assertExactFields(take, ["take_id", "manifest_filename", "frames"],
      "Session take reference");
    assertUuid(take.take_id, "Take reference ID");
    assertCanonicalTakeFilename(take.manifest_filename, take.take_id,
      "Take reference manifest filename");
    const metadata = takeMetadata(takeIndex, take.take_id);
    if (metadata.sampleRate !== sampleRate) {
      throw new TypeError("All takes in a session must use the session sample rate.");
    }
    if (metadata.manifestFilename !== take.manifest_filename ||
        metadata.frames !== take.frames) {
      throw new TypeError("Take reference metadata does not match its verified manifest.");
    }
    if (seen.has(take.take_id)) {
      throw new TypeError("A session cannot list the same take more than once.");
    }
    seen.add(take.take_id);
    normalized.push({
      take_id: take.take_id,
      manifest_filename: metadata.manifestFilename,
      frames: metadata.frames,
    });
  }
  normalized.sort(compareTakes);
  return normalized;
}

function canonicalizeSegments(segments, takes, sampleRate) {
  if (!Array.isArray(segments) || segments.length < 1 || segments.length > MAX_SEGMENTS) {
    throw new RangeError(`A session must contain from one to ${MAX_SEGMENTS} timeline segments.`);
  }
  const takeById = new Map(takes.map((take) => [take.take_id, take]));
  const usedTakeIds = new Set();
  const normalized = [];
  const maximumFrames = sampleRate * MAX_SESSION_SECONDS;

  for (const segment of segments) {
    assertExactFields(segment, [
      "take_id", "track_id", "timeline_start_frame", "source_start_frame", "frames",
    ], "Session timeline segment");
    assertUuid(segment.take_id, "Timeline take ID");
    const take = takeById.get(segment.take_id);
    if (!take) throw new TypeError(`Timeline segment references unlisted take ${segment.take_id}.`);
    if (!TRACK_ORDER.has(segment.track_id)) {
      throw new TypeError("Session segment track ID is unsupported.");
    }
    assertInteger(segment.timeline_start_frame, "Timeline segment start frame", 0,
      maximumFrames - 1);
    assertInteger(segment.source_start_frame, "Take source start frame", 0, take.frames - 1);
    assertInteger(segment.frames, "Timeline segment frame count", 1, take.frames);
    if (segment.source_start_frame + segment.frames > take.frames) {
      throw new RangeError("Timeline segment exceeds its source take.");
    }
    const endFrame = segment.timeline_start_frame + segment.frames;
    if (!Number.isSafeInteger(endFrame) || endFrame > maximumFrames) {
      throw new RangeError("Timeline segment exceeds the session duration limit.");
    }
    usedTakeIds.add(segment.take_id);
    normalized.push({
      take_id: segment.take_id,
      track_id: segment.track_id,
      timeline_start_frame: segment.timeline_start_frame,
      source_start_frame: segment.source_start_frame,
      frames: segment.frames,
    });
  }

  if (usedTakeIds.size !== takes.length) {
    throw new TypeError("Every listed take must contribute at least one timeline segment.");
  }
  normalized.sort(compareSegments);
  const trackEnds = new Map();
  for (const segment of normalized) {
    const previousEnd = trackEnds.get(segment.track_id) ?? 0;
    if (segment.timeline_start_frame < previousEnd) {
      throw new TypeError(
        "Stored timeline segments must be nonoverlapping within each normalized track.",
      );
    }
    trackEnds.set(segment.track_id, segment.timeline_start_frame + segment.frames);
  }
  return normalized;
}

function freezeDocument(document) {
  const takes = document.takes.map((take) => Object.freeze(take));
  const segments = document.segments.map((segment) => Object.freeze(segment));
  return Object.freeze({
    ...document,
    takes: Object.freeze(takes),
    segments: Object.freeze(segments),
  });
}

function validateDocument(document, takeIndex) {
  assertExactFields(document, [
    "format", "schema_version", "session_id", "sample_rate_hz",
    "duration_frames", "takes", "segments",
  ], "Session project document");
  if (document.format !== FORMAT || document.schema_version !== VERSION) {
    throw new TypeError("Session project format or version is unsupported.");
  }
  assertUuid(document.session_id, "Session ID");
  assertInteger(document.sample_rate_hz, "Session sample rate", 8000, 192000);
  assertInteger(document.duration_frames, "Session duration", 1,
    document.sample_rate_hz * MAX_SESSION_SECONDS);
  const takes = canonicalizeTakes(document.takes, document.sample_rate_hz, takeIndex);
  const segments = canonicalizeSegments(document.segments, takes, document.sample_rate_hz);
  const durationFrames = Math.max(...segments.map((segment) =>
    segment.timeline_start_frame + segment.frames));
  if (durationFrames !== document.duration_frames) {
    throw new TypeError("Session duration does not match its normalized timeline segments.");
  }
  return freezeDocument({
    format: FORMAT,
    schema_version: VERSION,
    session_id: document.session_id,
    sample_rate_hz: document.sample_rate_hz,
    duration_frames: durationFrames,
    takes,
    segments,
  });
}

export const SESSION_PROJECT_LIMITS = Object.freeze({
  maximumDocumentBytes: MAX_DOCUMENT_BYTES,
  maximumTakes: MAX_TAKES,
  maximumSegments: MAX_SEGMENTS,
  maximumTakeSeconds: MAX_TAKE_SECONDS,
  maximumSessionSeconds: MAX_SESSION_SECONDS,
  trackIds: Object.freeze([...TRACK_ORDER.keys()]),
});

// knownTakes must contain metadata from take manifests already validated by
// restoreSessionTakeFiles. Segments describe the normalized post-punch timeline:
// a source take can back several split segments, while its WAV stays untouched.
// This document neither opens nor copies audio files and does not render them.
export function createSessionProjectDocument(options, knownTakes) {
  assertExactFields(options, ["sessionId", "sampleRate", "takeIds", "segments"],
    "Session project options");
  const { sessionId, sampleRate, takeIds, segments } = options;
  assertUuid(sessionId, "Session ID");
  assertInteger(sampleRate, "Session sample rate", 8000, 192000);
  if (!Array.isArray(takeIds) || takeIds.length < 1 || takeIds.length > MAX_TAKES) {
    throw new RangeError(`A session must reference from one to ${MAX_TAKES} takes.`);
  }
  if (!Array.isArray(segments) || segments.length < 1 || segments.length > MAX_SEGMENTS) {
    throw new RangeError(`A session must contain from one to ${MAX_SEGMENTS} timeline segments.`);
  }
  const takes = takeIds.map((takeId) => {
    assertUuid(takeId, "Take reference ID");
    const metadata = takeMetadata(knownTakes, takeId);
    return {
      take_id: takeId,
      manifest_filename: metadata.manifestFilename,
      frames: metadata.frames,
    };
  });
  const normalizedTakes = canonicalizeTakes(takes, sampleRate, knownTakes);
  const normalizedSegments = segments.map((segment) => {
    assertExactFields(segment, [
      "takeId", "trackId", "timelineStartFrame", "sourceStartFrame", "frames",
    ], "Session segment placement");
    return {
      take_id: segment.takeId,
      track_id: segment.trackId,
      timeline_start_frame: segment.timelineStartFrame,
      source_start_frame: segment.sourceStartFrame,
      frames: segment.frames,
    };
  });
  const canonicalSegments = canonicalizeSegments(
    normalizedSegments, normalizedTakes, sampleRate,
  );
  const durationFrames = Math.max(...canonicalSegments.map((segment) =>
    segment.timeline_start_frame + segment.frames));
  return validateDocument({
    format: FORMAT,
    schema_version: VERSION,
    session_id: sessionId,
    sample_rate_hz: sampleRate,
    duration_frames: durationFrames,
    takes: normalizedTakes,
    segments: canonicalSegments,
  }, knownTakes);
}

export function serializeSessionProjectDocument(document, knownTakes) {
  const validated = validateDocument(document, knownTakes);
  const text = JSON.stringify(validated, null, 2);
  if (new TextEncoder().encode(text).byteLength > MAX_DOCUMENT_BYTES) {
    throw new RangeError("Session project document exceeds the size limit.");
  }
  return text;
}

export function parseSessionProjectDocument(text, knownTakes) {
  if (typeof text !== "string" ||
      new TextEncoder().encode(text).byteLength > MAX_DOCUMENT_BYTES) {
    throw new RangeError("Session project document is missing or exceeds the size limit.");
  }
  let document;
  try {
    document = JSON.parse(text);
  } catch {
    throw new TypeError("Session project document is not valid JSON.");
  }
  return validateDocument(document, knownTakes);
}
