import { inspectPcm16WavBlob, makeWavHeader } from "./session_recorder_wav.mjs";
import {
  serializeSessionProjectDocument,
  SESSION_PROJECT_LIMITS,
} from "./session_project_document.mjs";

const MAX_EXPORT_SECONDS = 300;
const RENDER_CHUNK_FRAMES = 4096;
const RENDER_CHANNELS = 2;
const PCM16_BYTES_PER_SAMPLE = 2;
const WAV_HEADER_BYTES = 44;

export const SESSION_RENDER_LIMITS = Object.freeze({
  maximumExportSeconds: MAX_EXPORT_SECONDS,
  chunkFrames: RENDER_CHUNK_FRAMES,
  outputChannels: RENDER_CHANNELS,
  maximumPerBlockAudioWorkspaceBytes: RENDER_CHUNK_FRAMES * RENDER_CHANNELS *
    PCM16_BYTES_PER_SAMPLE * 2,
});

function assertRenderInputs({ document, knownTakes, takeFiles, trackId,
  startFrame, endFrame }) {
  if (!(takeFiles instanceof Map)) {
    throw new TypeError("A map of validated session take files is required.");
  }
  if (!SESSION_PROJECT_LIMITS.trackIds.includes(trackId)) {
    throw new TypeError("Session track ID is unsupported.");
  }

  // The serializer performs the strict schema, reference, overlap, and bound
  // checks. Parse its canonical result so rendering never trusts unchecked
  // caller-owned segment objects.
  const validatedDocument = JSON.parse(
    serializeSessionProjectDocument(document, knownTakes),
  );
  if (!Number.isSafeInteger(startFrame) || !Number.isSafeInteger(endFrame) ||
      startFrame < 0 || startFrame >= endFrame) {
    throw new RangeError("Requested frame range must be a non-empty session range.");
  }
  const frames = endFrame - startFrame;
  if (frames > validatedDocument.sample_rate_hz * MAX_EXPORT_SECONDS) {
    throw new RangeError("Session track export exceeds the duration limit.");
  }
  if (endFrame > validatedDocument.duration_frames) {
    throw new RangeError("Requested frame range exceeds the session duration.");
  }

  const trackSegments = validatedDocument.segments.filter(
    (segment) => segment.track_id === trackId,
  );
  if (trackSegments.length === 0) {
    throw new TypeError("Selected session track contains no timeline segments.");
  }
  const selectedSegments = trackSegments.filter((segment) =>
    segment.timeline_start_frame < endFrame &&
    segment.timeline_start_frame + segment.frames > startFrame,
  );
  const references = new Map(validatedDocument.takes.map((take) =>
    [take.take_id, take]));
  return { validatedDocument, references, selectedSegments, frames };
}

async function inspectSelectedWavs(selectedSegments, references, takeFiles,
  sampleRate) {
  const inspected = new Map();
  for (const segment of selectedSegments) {
    if (inspected.has(segment.take_id)) continue;
    const takeFile = takeFiles.get(segment.take_id);
    if (takeFile === undefined || takeFile === null ||
        typeof takeFile !== "object" || Array.isArray(takeFile)) {
      throw new TypeError(`Session is missing processed WAV for take ${segment.take_id}.`);
    }
    if (takeFile.manifestFilename !== references.get(segment.take_id).manifest_filename) {
      throw new TypeError(`Session take manifest does not match take ${segment.take_id}.`);
    }
    const blob = takeFile.processedBlob;
    if (!(blob instanceof Blob)) {
      throw new TypeError(`Session is missing processed WAV for take ${segment.take_id}.`);
    }
    const reference = references.get(segment.take_id);
    const info = await inspectPcm16WavBlob(blob);
    if (info.sampleRate !== sampleRate) {
      throw new TypeError("Processed WAV sample rate does not match the session.");
    }
    if (info.frames !== reference.frames) {
      throw new TypeError("Processed WAV frame metadata does not match its session take.");
    }
    inspected.set(segment.take_id, { blob, channels: info.channels });
  }
  return inspected;
}

function copyMonoToStereo(sourceBytes, destinationBytes, destinationOffset,
  frameCount) {
  for (let frame = 0; frame < frameCount; frame += 1) {
    const sourceOffset = frame * PCM16_BYTES_PER_SAMPLE;
    const targetOffset = destinationOffset + frame * RENDER_CHANNELS *
      PCM16_BYTES_PER_SAMPLE;
    destinationBytes[targetOffset] = sourceBytes[sourceOffset];
    destinationBytes[targetOffset + 1] = sourceBytes[sourceOffset + 1];
    destinationBytes[targetOffset + 2] = sourceBytes[sourceOffset];
    destinationBytes[targetOffset + 3] = sourceBytes[sourceOffset + 1];
  }
}

/**
 * Reassemble one stereo track from already-processed PCM16 take files.
 * Segment placement and source ranges come from the validated session project;
 * gaps become silence, mono sources are duplicated, and stereo bytes are kept
 * unchanged. The operation is offline and never runs the live DSP chain.
 * `takeFiles` maps each selected take ID to `{ manifestFilename,
 * processedBlob }`, using `manifestBlob.name` and `processedBlob` from the
 * `restoreSessionTakeFiles` result for that exact take.
 */
export async function renderSessionTrackWav({
  document,
  knownTakes,
  takeFiles,
  trackId,
  startFrame,
  endFrame,
}) {
  const {
    validatedDocument,
    references,
    selectedSegments,
    frames,
  } = assertRenderInputs({
    document, knownTakes, takeFiles, trackId, startFrame, endFrame,
  });
  const sampleRate = validatedDocument.sample_rate_hz;
  const inspected = await inspectSelectedWavs(
    selectedSegments, references, takeFiles, sampleRate,
  );
  const parts = [makeWavHeader(RENDER_CHANNELS, sampleRate, frames)];

  for (let blockStart = startFrame; blockStart < endFrame;
    blockStart += RENDER_CHUNK_FRAMES) {
    const blockEnd = Math.min(endFrame, blockStart + RENDER_CHUNK_FRAMES);
    const blockFrames = blockEnd - blockStart;
    const destination = new Uint8Array(
      blockFrames * RENDER_CHANNELS * PCM16_BYTES_PER_SAMPLE,
    );

    for (const segment of selectedSegments) {
      const overlapStart = Math.max(blockStart, segment.timeline_start_frame);
      const overlapEnd = Math.min(
        blockEnd, segment.timeline_start_frame + segment.frames,
      );
      if (overlapStart >= overlapEnd) continue;

      const segmentFrames = overlapEnd - overlapStart;
      const sourceStart = segment.source_start_frame +
        overlapStart - segment.timeline_start_frame;
      const { blob, channels } = inspected.get(segment.take_id);
      const sourceBytesPerFrame = channels * PCM16_BYTES_PER_SAMPLE;
      const sourceByteStart = WAV_HEADER_BYTES + sourceStart * sourceBytesPerFrame;
      const sourceByteEnd = sourceByteStart + segmentFrames * sourceBytesPerFrame;
      const source = new Uint8Array(
        await blob.slice(sourceByteStart, sourceByteEnd).arrayBuffer(),
      );
      const destinationOffset = (overlapStart - blockStart) *
        RENDER_CHANNELS * PCM16_BYTES_PER_SAMPLE;
      if (channels === RENDER_CHANNELS) {
        destination.set(source, destinationOffset);
      } else {
        copyMonoToStereo(source, destination, destinationOffset, segmentFrames);
      }
    }
    parts.push(destination);
  }

  const wav = new Blob(parts, { type: "audio/wav" });
  return Object.freeze({
    wav,
    trackId,
    sampleRate,
    channels: RENDER_CHANNELS,
    startFrame,
    endFrame,
    frames,
    wavBytes: wav.size,
    callbackDspPercent: 0,
    callbackAudioBufferBytes: 0,
    callbackEndpointConversions: 0,
  });
}
