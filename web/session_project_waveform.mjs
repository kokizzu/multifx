export const SESSION_PROJECT_WAVEFORM_LIMITS = Object.freeze({
  chunkFrames: 16_384,
  maximumColumns: 2_048,
});

function requireDuration(durationFrames) {
  if (!Number.isSafeInteger(durationFrames) || durationFrames < 1) {
    throw new RangeError("Session duration must be a positive frame count.");
  }
}

function requireViewport(viewport, durationFrames) {
  requireDuration(durationFrames);
  if (viewport === null || typeof viewport !== "object" ||
      !Number.isSafeInteger(viewport.startFrame) ||
      !Number.isSafeInteger(viewport.endFrame) || viewport.startFrame < 0 ||
      viewport.endFrame > durationFrames || viewport.endFrame <= viewport.startFrame) {
    throw new RangeError("Waveform viewport must be a non-empty frame range in the session.");
  }
  return viewport;
}

export function createSessionProjectViewport(durationFrames) {
  requireDuration(durationFrames);
  return Object.freeze({ startFrame: 0, endFrame: durationFrames });
}

export function zoomSessionProjectViewport(viewport, durationFrames, {
  factor,
  anchorFrame = (viewport.startFrame + viewport.endFrame) / 2,
} = {}) {
  requireViewport(viewport, durationFrames);
  if (!Number.isFinite(factor) || factor <= 0 || !Number.isFinite(anchorFrame)) {
    throw new RangeError("Waveform zoom factor and anchor must be finite and positive.");
  }
  const currentSpan = viewport.endFrame - viewport.startFrame;
  const nextSpan = Math.max(1, Math.min(durationFrames, Math.round(currentSpan / factor)));
  const anchor = Math.max(viewport.startFrame, Math.min(viewport.endFrame, anchorFrame));
  const relativeAnchor = (anchor - viewport.startFrame) / currentSpan;
  let startFrame = Math.round(anchor - relativeAnchor * nextSpan);
  startFrame = Math.max(0, Math.min(durationFrames - nextSpan, startFrame));
  return Object.freeze({ startFrame, endFrame: startFrame + nextSpan });
}

export function panSessionProjectViewport(viewport, durationFrames, frameDelta) {
  requireViewport(viewport, durationFrames);
  if (!Number.isFinite(frameDelta)) {
    throw new RangeError("Waveform pan distance must be finite.");
  }
  const span = viewport.endFrame - viewport.startFrame;
  const startFrame = Math.max(0, Math.min(durationFrames - span,
    Math.round(viewport.startFrame + frameDelta)));
  return Object.freeze({ startFrame, endFrame: startFrame + span });
}

export function sessionProjectFrameAtClientX(clientX, rect, viewport, durationFrames) {
  requireViewport(viewport, durationFrames);
  if (!Number.isFinite(clientX) || rect === null || typeof rect !== "object" ||
      !Number.isFinite(rect.left) || !Number.isFinite(rect.width) || rect.width <= 0) {
    throw new RangeError("A finite pointer position and non-empty waveform bounds are required.");
  }
  const ratio = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
  return viewport.startFrame + ratio * (viewport.endFrame - viewport.startFrame);
}

function orderedFrameRange(first, second, durationFrames) {
  requireDuration(durationFrames);
  if (!Number.isFinite(first) || !Number.isFinite(second)) {
    throw new RangeError("Waveform selection positions must be finite.");
  }
  const startFrame = Math.max(0, Math.min(durationFrames - 1,
    Math.floor(Math.min(first, second))));
  const endFrame = Math.max(startFrame + 1, Math.min(durationFrames,
    Math.ceil(Math.max(first, second))));
  return Object.freeze({ startFrame, endFrame });
}

export function sessionProjectRangeFromClientX(
  firstClientX, secondClientX, rect, viewport, durationFrames,
) {
  const first = sessionProjectFrameAtClientX(
    firstClientX, rect, viewport, durationFrames,
  );
  const second = sessionProjectFrameAtClientX(
    secondClientX, rect, viewport, durationFrames,
  );
  return orderedFrameRange(first, second, durationFrames);
}

export function createSessionProjectWaveformEnvelope(columns) {
  if (!Number.isSafeInteger(columns) || columns < 1 ||
      columns > SESSION_PROJECT_WAVEFORM_LIMITS.maximumColumns) {
    throw new RangeError(`Waveform columns must be from 1 through ${SESSION_PROJECT_WAVEFORM_LIMITS.maximumColumns}.`);
  }
  const minimum = new Float32Array(columns);
  const maximum = new Float32Array(columns);
  const sampleFrames = new Uint32Array(columns);
  minimum.fill(Number.POSITIVE_INFINITY);
  maximum.fill(Number.NEGATIVE_INFINITY);
  return { columns, minimum, maximum, sampleFrames };
}

/** Accumulate one bounded little-endian PCM16 chunk without retaining the audio. */
export function addSessionProjectWaveformPcm16(envelope, bytes, {
  channels,
  timelineStartFrame,
  viewStartFrame,
  viewEndFrame,
} = {}) {
  if (envelope === null || typeof envelope !== "object" ||
      !Number.isSafeInteger(envelope.columns) ||
      !(envelope.minimum instanceof Float32Array) ||
      !(envelope.maximum instanceof Float32Array) ||
      !(envelope.sampleFrames instanceof Uint32Array) ||
      envelope.minimum.length !== envelope.columns ||
      envelope.maximum.length !== envelope.columns ||
      envelope.sampleFrames.length !== envelope.columns) {
    throw new TypeError("A session waveform envelope is required.");
  }
  if (!(bytes instanceof Uint8Array) || (channels !== 1 && channels !== 2) ||
      !Number.isSafeInteger(timelineStartFrame) || timelineStartFrame < 0 ||
      !Number.isSafeInteger(viewStartFrame) || viewStartFrame < 0 ||
      !Number.isSafeInteger(viewEndFrame) || viewEndFrame <= viewStartFrame ||
      bytes.byteLength % (channels * 2) !== 0) {
    throw new RangeError("Waveform PCM16 chunk metadata or frame layout is invalid.");
  }
  const viewSpan = viewEndFrame - viewStartFrame;
  const data = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const frames = bytes.byteLength / (channels * 2);
  for (let frame = 0; frame < frames; frame += 1) {
    const timelineFrame = timelineStartFrame + frame;
    if (timelineFrame < viewStartFrame || timelineFrame >= viewEndFrame) continue;
    const column = Math.min(envelope.columns - 1,
      Math.floor((timelineFrame - viewStartFrame) * envelope.columns / viewSpan));
    let minimum = Number.POSITIVE_INFINITY;
    let maximum = Number.NEGATIVE_INFINITY;
    const firstSample = frame * channels * 2;
    for (let channel = 0; channel < channels; channel += 1) {
      const sample = data.getInt16(firstSample + channel * 2, true) / 32768;
      minimum = Math.min(minimum, sample);
      maximum = Math.max(maximum, sample);
    }
    envelope.minimum[column] = Math.min(envelope.minimum[column], minimum);
    envelope.maximum[column] = Math.max(envelope.maximum[column], maximum);
    envelope.sampleFrames[column] += 1;
  }
}
