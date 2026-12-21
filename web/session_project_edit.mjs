import {
  createSessionProjectDocument,
  createSessionProjectDocumentV2,
  parseSessionProjectDocument,
  serializeSessionProjectDocument,
  SESSION_PROJECT_LIMITS,
} from "./session_project_document.mjs";

function assertExactObject(value, fields, label) {
  if (value === null || typeof value !== "object" || Array.isArray(value) ||
      Object.getPrototypeOf(value) !== Object.prototype) {
    throw new TypeError(`${label} must be a plain object.`);
  }
  const keys = Object.keys(value);
  if (keys.length !== fields.length || fields.some((field) => !Object.hasOwn(value, field))) {
    throw new TypeError(`${label} has missing or unsupported fields.`);
  }
}

function assertFrame(value, label, maximum) {
  if (!Number.isSafeInteger(value) || value < 0 || value > maximum) {
    throw new RangeError(`${label} is outside its supported range.`);
  }
}

function normalizeDocument(document, knownTakes, knownBackings) {
  // Parse after serialization so an edit never trusts a hand-built or stale
  // object and all manifest and schema bounds are checked before calculation.
  return parseSessionProjectDocument(
    serializeSessionProjectDocument(document, knownTakes, knownBackings),
    knownTakes,
    knownBackings,
  );
}

function toPlacement(segment) {
  return {
    takeId: segment.take_id,
    trackId: segment.track_id,
    timelineStartFrame: segment.timeline_start_frame,
    sourceStartFrame: segment.source_start_frame,
    frames: segment.frames,
  };
}

function toBackingPlacement(segment) {
  return {
    sourceId: segment.source_id,
    timelineStartFrame: segment.timeline_start_frame,
    sourceStartFrame: segment.source_start_frame,
    frames: segment.frames,
  };
}

function rebuildDocument(document, segments, knownTakes, knownBackings) {
  const takeIds = [...new Set(segments.map((segment) => segment.take_id))];
  const guitarSegments = segments.map(toPlacement);
  if (document.schema_version === 1) {
    return createSessionProjectDocument({
      sessionId: document.session_id,
      sampleRate: document.sample_rate_hz,
      takeIds,
      segments: guitarSegments,
    }, knownTakes);
  }

  const backing = document.backing_track;
  return createSessionProjectDocumentV2({
    sessionId: document.session_id,
    sampleRate: document.sample_rate_hz,
    takeIds,
    segments: guitarSegments,
    backingTrack: {
      sourceIds: backing.sources.map((source) => source.source_id),
      gain: backing.gain,
      muted: backing.muted,
      segments: backing.segments.map((segment) => ({
        sourceId: segment.source_id,
        timelineStartFrame: segment.timeline_start_frame,
        sourceStartFrame: segment.source_start_frame,
        frames: segment.frames,
      })),
    },
  }, knownTakes, knownBackings);
}

function rebuildBackingDocument(document, backingSegments, knownTakes, knownBackings) {
  if (document.schema_version !== 2) {
    throw new TypeError("Backing timeline edits require a v2 session document.");
  }
  const backing = document.backing_track;
  const usedSourceIds = [...new Set(backingSegments.map((segment) => segment.source_id))];
  return createSessionProjectDocumentV2({
    sessionId: document.session_id,
    sampleRate: document.sample_rate_hz,
    takeIds: document.takes.map((take) => take.take_id),
    segments: document.segments.map(toPlacement),
    backingTrack: {
      sourceIds: usedSourceIds,
      gain: backing.gain,
      muted: backing.muted,
      segments: backingSegments.map(toBackingPlacement),
    },
  }, knownTakes, knownBackings);
}

function retainOutsideInterval(segment, startFrame, endFrame) {
  const segmentEnd = segment.timeline_start_frame + segment.frames;
  if (segmentEnd <= startFrame || segment.timeline_start_frame >= endFrame) {
    return [segment];
  }

  const retained = [];
  if (segment.timeline_start_frame < startFrame) {
    retained.push({
      ...segment,
      frames: startFrame - segment.timeline_start_frame,
    });
  }
  if (segmentEnd > endFrame) {
    const rightTimelineStart = Math.max(segment.timeline_start_frame, endFrame);
    retained.push({
      ...segment,
      timeline_start_frame: rightTimelineStart,
      source_start_frame: segment.source_start_frame +
        rightTimelineStart - segment.timeline_start_frame,
      frames: segmentEnd - rightTimelineStart,
    });
  }
  return retained;
}

function assertTrackId(trackId) {
  if (!SESSION_PROJECT_LIMITS.trackIds.includes(trackId)) {
    throw new TypeError("Session edit track ID is unsupported.");
  }
}

// Remove [startFrame, endFrame) from one guitar lane without rippling the
// rest of the timeline. Any surviving right-hand range keeps the same source
// take and advances source_start_frame by the number of removed source frames.
// The returned validated document and its arrays are immutable.
export function eraseSessionProjectInterval(document, options, knownTakes, knownBackings) {
  assertExactObject(options, ["trackId", "startFrame", "endFrame"],
    "Session interval edit");
  const validated = normalizeDocument(document, knownTakes, knownBackings);
  assertTrackId(options.trackId);
  const maximumFrames = validated.sample_rate_hz *
    SESSION_PROJECT_LIMITS.maximumSessionSeconds;
  assertFrame(options.startFrame, "Session edit start frame", maximumFrames);
  assertFrame(options.endFrame, "Session edit end frame", maximumFrames);
  if (options.endFrame <= options.startFrame) {
    throw new RangeError("Session edit endFrame must be after startFrame.");
  }

  const segments = [];
  for (const segment of validated.segments) {
    if (segment.track_id !== options.trackId) {
      segments.push(segment);
      continue;
    }
    segments.push(...retainOutsideInterval(segment, options.startFrame, options.endFrame));
  }
  return rebuildDocument(validated, segments, knownTakes, knownBackings);
}

// Place a take range on a guitar lane, replacing any overlapping timeline
// frames while retaining unaffected and split source ranges. The input take
// must already be present in the verified take manifest index.
export function punchSessionProjectTake(document, options, knownTakes, knownBackings) {
  assertExactObject(options, [
    "takeId", "trackId", "timelineStartFrame", "sourceStartFrame", "frames",
  ], "Session punch edit");
  const validated = normalizeDocument(document, knownTakes, knownBackings);
  assertTrackId(options.trackId);
  const maximumFrames = validated.sample_rate_hz *
    SESSION_PROJECT_LIMITS.maximumSessionSeconds;
  assertFrame(options.timelineStartFrame, "Punch timeline start frame", maximumFrames - 1);
  assertFrame(options.sourceStartFrame, "Punch take source start frame", Number.MAX_SAFE_INTEGER);
  if (!Number.isSafeInteger(options.frames) || options.frames < 1) {
    throw new RangeError("Punch frame count is outside its supported range.");
  }
  const timelineEndFrame = options.timelineStartFrame + options.frames;
  if (!Number.isSafeInteger(timelineEndFrame) || timelineEndFrame > maximumFrames) {
    throw new RangeError("Punch range exceeds the session duration limit.");
  }

  const segments = [];
  for (const segment of validated.segments) {
    if (segment.track_id !== options.trackId) {
      segments.push(segment);
      continue;
    }
    segments.push(...retainOutsideInterval(
      segment,
      options.timelineStartFrame,
      timelineEndFrame,
    ));
  }
  segments.push({
    take_id: options.takeId,
    track_id: options.trackId,
    timeline_start_frame: options.timelineStartFrame,
    source_start_frame: options.sourceStartFrame,
    frames: options.frames,
  });
  return rebuildDocument(validated, segments, knownTakes, knownBackings);
}

// Remove [startFrame, endFrame) from the separate v2 backing lane without
// rippling later audio. Fully unused source references are removed from the
// returned document; the caller may retain or release their stored WAV blobs.
export function eraseSessionBackingInterval(document, options, knownTakes, knownBackings) {
  assertExactObject(options, ["startFrame", "endFrame"], "Backing interval edit");
  const validated = normalizeDocument(document, knownTakes, knownBackings);
  if (validated.schema_version !== 2) {
    throw new TypeError("Backing timeline edits require a v2 session document.");
  }
  const maximumFrames = validated.sample_rate_hz *
    SESSION_PROJECT_LIMITS.maximumSessionSeconds;
  assertFrame(options.startFrame, "Backing edit start frame", maximumFrames);
  assertFrame(options.endFrame, "Backing edit end frame", maximumFrames);
  if (options.endFrame <= options.startFrame) {
    throw new RangeError("Backing edit endFrame must be after startFrame.");
  }
  const backingSegments = [];
  for (const segment of validated.backing_track.segments) {
    backingSegments.push(...retainOutsideInterval(
      segment, options.startFrame, options.endFrame,
    ));
  }
  return rebuildBackingDocument(validated, backingSegments, knownTakes, knownBackings);
}

// Replace one existing backing-lane interval from an already attached WAV.
// The backing mix settings and both guitar timelines remain unchanged.
export function punchSessionBackingSource(document, options, knownTakes, knownBackings) {
  assertExactObject(options, [
    "sourceId", "timelineStartFrame", "sourceStartFrame", "frames",
  ], "Backing punch edit");
  const validated = normalizeDocument(document, knownTakes, knownBackings);
  if (validated.schema_version !== 2) {
    throw new TypeError("Backing timeline edits require a v2 session document.");
  }
  const source = validated.backing_track.sources.find((entry) =>
    entry.source_id === options.sourceId);
  if (!source) {
    throw new TypeError("Backing punch source must already be attached to the session.");
  }
  const maximumFrames = validated.sample_rate_hz *
    SESSION_PROJECT_LIMITS.maximumSessionSeconds;
  assertFrame(options.timelineStartFrame, "Backing punch timeline start frame", maximumFrames - 1);
  assertFrame(options.sourceStartFrame, "Backing punch source start frame", source.frames - 1);
  if (!Number.isSafeInteger(options.frames) || options.frames < 1 ||
      options.sourceStartFrame + options.frames > source.frames) {
    throw new RangeError("Backing punch range exceeds its attached source WAV.");
  }
  const timelineEndFrame = options.timelineStartFrame + options.frames;
  if (!Number.isSafeInteger(timelineEndFrame) || timelineEndFrame > maximumFrames) {
    throw new RangeError("Backing punch range exceeds the session duration limit.");
  }

  const backingSegments = [];
  for (const segment of validated.backing_track.segments) {
    backingSegments.push(...retainOutsideInterval(
      segment, options.timelineStartFrame, timelineEndFrame,
    ));
  }
  backingSegments.push({
    source_id: options.sourceId,
    timeline_start_frame: options.timelineStartFrame,
    source_start_frame: options.sourceStartFrame,
    frames: options.frames,
  });
  return rebuildBackingDocument(validated, backingSegments, knownTakes, knownBackings);
}
