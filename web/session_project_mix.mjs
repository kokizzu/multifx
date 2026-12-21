import { inspectPcm16WavBlob, makeWavHeader } from "./session_recorder_wav.mjs";
import {
  serializeSessionProjectDocument,
  SESSION_PROJECT_LIMITS,
} from "./session_project_document.mjs";

const MAX_EXPORT_SECONDS = 300;
const MIX_CHUNK_FRAMES = 4096;
const OUTPUT_CHANNELS = 2;
const PCM16_BYTES_PER_SAMPLE = 2;
const WAV_HEADER_BYTES = 44;
const MAX_TRACK_GAIN = 2;

export const SESSION_MIX_LIMITS = Object.freeze({
  maximumExportSeconds: MAX_EXPORT_SECONDS,
  chunkFrames: MIX_CHUNK_FRAMES,
  maximumActiveTracks: SESSION_PROJECT_LIMITS.trackIds.length + 1,
  minimumTrackGain: 0,
  maximumTrackGain: MAX_TRACK_GAIN,
  outputChannels: OUTPUT_CHANNELS,
  // Each block has a 32 KiB Int32 accumulator, at most 16 KiB of source PCM,
  // and at most 16 KiB of encoded PCM. Completed WAV data is separate output
  // storage and is bounded by maximumExportSeconds and the session sample rate.
  maximumPerBlockAudioWorkspaceBytes: MIX_CHUNK_FRAMES * OUTPUT_CHANNELS *
    (4 + PCM16_BYTES_PER_SAMPLE * 2),
});

function assertMixInputs({ document, knownTakes, knownBackings, takeFiles,
  backingFiles, trackGains, startFrame, endFrame }) {
  if (!(takeFiles instanceof Map)) {
    throw new TypeError("A map of validated session take files is required.");
  }
  if (trackGains !== undefined && (trackGains === null ||
      typeof trackGains !== "object" || Array.isArray(trackGains) ||
      Object.getPrototypeOf(trackGains) !== Object.prototype)) {
    throw new TypeError("Session track gains must be a plain object.");
  }

  const validatedDocument = JSON.parse(
    serializeSessionProjectDocument(document, knownTakes, knownBackings),
  );
  if (!Number.isSafeInteger(startFrame) || !Number.isSafeInteger(endFrame) ||
      startFrame < 0 || startFrame >= endFrame) {
    throw new RangeError("Requested frame range must be a non-empty session range.");
  }
  const frames = endFrame - startFrame;
  if (frames > validatedDocument.sample_rate_hz * MAX_EXPORT_SECONDS) {
    throw new RangeError("Session mix export exceeds the duration limit.");
  }
  if (endFrame > validatedDocument.duration_frames) {
    throw new RangeError("Requested frame range exceeds the session duration.");
  }

  const selectedSegments = validatedDocument.segments.filter((segment) =>
    segment.timeline_start_frame < endFrame &&
    segment.timeline_start_frame + segment.frames > startFrame,
  );
  const selectedBackingSegments = validatedDocument.schema_version === 2
    ? validatedDocument.backing_track.segments.filter((segment) =>
      segment.timeline_start_frame < endFrame &&
      segment.timeline_start_frame + segment.frames > startFrame)
    : [];
  if (selectedSegments.length === 0 && selectedBackingSegments.length === 0) {
    throw new TypeError("Requested frame range contains no timeline segments.");
  }
  const guitarTrackIds = SESSION_PROJECT_LIMITS.trackIds.filter((trackId) =>
    selectedSegments.some((segment) => segment.track_id === trackId),
  );
  const backingSelected = selectedBackingSegments.length > 0;
  const suppliedGains = trackGains ?? {};
  for (const trackId of Object.keys(suppliedGains)) {
    if (!SESSION_PROJECT_LIMITS.trackIds.includes(trackId) &&
        !(validatedDocument.schema_version === 2 && trackId === "backing")) {
      throw new TypeError("Session track gain uses an unsupported track ID.");
    }
    const gain = suppliedGains[trackId];
    if (!Number.isFinite(gain) || gain < 0 || gain > MAX_TRACK_GAIN) {
      throw new RangeError("Session track gain is outside its supported range.");
    }
  }
  const requestedBackingGain = Object.hasOwn(suppliedGains, "backing")
    ? suppliedGains.backing
    : validatedDocument.backing_track?.gain ?? 0;
  const backingActive = backingSelected &&
    !validatedDocument.backing_track?.muted && requestedBackingGain > 0;
  const activeGuitarTrackIds = guitarTrackIds.filter((trackId) =>
    !Object.hasOwn(suppliedGains, trackId) || suppliedGains[trackId] > 0,
  );
  const trackIds = [...activeGuitarTrackIds, ...(backingActive ? ["backing"] : [])];

  return {
    validatedDocument,
    references: new Map(validatedDocument.takes.map((take) =>
      [take.take_id, take])),
    selectedSegments,
    selectedBackingSegments,
    backingReferences: new Map((validatedDocument.backing_track?.sources ?? [])
      .map((source) => [source.source_id, source])),
    backingFiles,
    trackIds,
    guitarTrackIds,
    backingActive,
    suppliedGains,
    frames,
  };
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
    const reference = references.get(segment.take_id);
    if (takeFile.manifestFilename !== reference.manifest_filename) {
      throw new TypeError(`Session take manifest does not match take ${segment.take_id}.`);
    }
    if (!(takeFile.processedBlob instanceof Blob)) {
      throw new TypeError(`Session is missing processed WAV for take ${segment.take_id}.`);
    }
    const info = await inspectPcm16WavBlob(takeFile.processedBlob);
    if (info.sampleRate !== sampleRate) {
      throw new TypeError("Processed WAV sample rate does not match the session.");
    }
    if (info.frames !== reference.frames) {
      throw new TypeError("Processed WAV frame metadata does not match its session take.");
    }
    inspected.set(segment.take_id, {
      blob: takeFile.processedBlob,
      channels: info.channels,
    });
  }
  return inspected;
}

async function inspectSelectedBackingWavs(selectedSegments, references,
  backingFiles, sampleRate) {
  if (!(backingFiles instanceof Map)) {
    throw new TypeError("A map of verified local backing WAV attachments is required.");
  }
  const inspected = new Map();
  for (const segment of selectedSegments) {
    if (inspected.has(segment.source_id)) continue;
    const reference = references.get(segment.source_id);
    const attachment = backingFiles.get(segment.source_id);
    if (attachment === undefined || attachment === null ||
        typeof attachment !== "object" || Array.isArray(attachment) ||
        Object.getPrototypeOf(attachment) !== Object.prototype ||
        Object.keys(attachment).length !== 2 ||
        !Object.hasOwn(attachment, "fileName") || !Object.hasOwn(attachment, "blob") ||
        attachment.fileName !== reference.file_name ||
        !(attachment.blob instanceof Blob) ||
        attachment.blob.size !== reference.byte_length) {
      throw new TypeError("Backing WAV attachment does not match its stored local metadata.");
    }
    let info;
    try {
      info = await inspectPcm16WavBlob(attachment.blob);
    } catch {
      throw new TypeError("Backing WAV attachment does not match its stored local metadata.");
    }
    if (info.sampleRate !== sampleRate ||
        info.sampleRate !== reference.sample_rate_hz ||
        info.channels !== reference.channels || info.frames !== reference.frames ||
        info.encoding !== "pcm_s16le") {
      throw new TypeError("Backing WAV attachment does not match its stored local metadata.");
    }
    inspected.set(segment.source_id, {
      blob: attachment.blob,
      channels: info.channels,
    });
  }
  return inspected;
}

function roundSample(value) {
  return value < 0 ? -Math.round(-value) : Math.round(value);
}

/**
 * Render an explicitly selected, half-open session frame range into a stereo
 * PCM16 WAV. Timeline and source offsets are integer frames; gaps are silence,
 * mono takes are copied to both output channels, and stereo takes keep their
 * channel order. A v2 document can include a separate local WAV backing lane.
 * Per-track gain is applied in one offline pass over already processed takes,
 * so this function does not run or reconfigure live DSP.
 *
 * Omitted gains default to unity for one audible track and equal headroom
 * across audible tracks. Explicit gains are finite values from 0 through 2;
 * muted or zero-gain lanes do not attenuate other default-gain tracks or read
 * their audio. No normalization or limiter is applied; output is saturated
 * safely and the number of clipped channel samples is reported. `takeFiles`
 * maps take IDs to `{ manifestFilename, processedBlob }` values from the local
 * take restore flow; `backingFiles` maps backing source IDs to `{ fileName,
 * blob }` attachments.
 */
export async function renderSessionMixWav({
  document,
  knownTakes,
  knownBackings,
  takeFiles,
  backingFiles,
  trackGains,
  startFrame,
  endFrame,
}) {
  const {
    validatedDocument,
    references,
    selectedSegments,
    selectedBackingSegments,
    backingReferences,
    backingActive,
    trackIds,
    guitarTrackIds,
    suppliedGains,
    frames,
  } = assertMixInputs({
    document, knownTakes, knownBackings, takeFiles, backingFiles, trackGains,
    startFrame, endFrame,
  });
  const sampleRate = validatedDocument.sample_rate_hz;
  const defaultGain = trackIds.length === 0 ? 0 : 1 / trackIds.length;
  const appliedTrackGains = Object.fromEntries([
    ...guitarTrackIds.map((trackId) => [
      trackId,
      Object.hasOwn(suppliedGains, trackId) ? suppliedGains[trackId] : defaultGain,
    ]),
    ...(selectedBackingSegments.length > 0 ? [[
      "backing",
      !backingActive ? 0 : Object.hasOwn(suppliedGains, "backing")
        ? suppliedGains.backing
        : defaultGain * validatedDocument.backing_track.gain,
    ]] : []),
  ]);
  const activeSegments = selectedSegments.filter((segment) =>
    appliedTrackGains[segment.track_id] > 0,
  );
  const inspected = await inspectSelectedWavs(
    activeSegments, references, takeFiles, sampleRate,
  );
  const inspectedBacking = backingActive
    ? await inspectSelectedBackingWavs(
      selectedBackingSegments, backingReferences, backingFiles, sampleRate,
    )
    : new Map();
  const parts = [makeWavHeader(OUTPUT_CHANNELS, sampleRate, frames)];
  let clippedSamples = 0;

  for (let blockStart = startFrame; blockStart < endFrame;
    blockStart += MIX_CHUNK_FRAMES) {
    const blockEnd = Math.min(endFrame, blockStart + MIX_CHUNK_FRAMES);
    const blockFrames = blockEnd - blockStart;
    const accumulator = new Int32Array(blockFrames * OUTPUT_CHANNELS);

    for (const segment of activeSegments) {
      const overlapStart = Math.max(blockStart, segment.timeline_start_frame);
      const overlapEnd = Math.min(
        blockEnd, segment.timeline_start_frame + segment.frames,
      );
      if (overlapStart >= overlapEnd) continue;

      const overlapFrames = overlapEnd - overlapStart;
      const sourceStart = segment.source_start_frame + overlapStart -
        segment.timeline_start_frame;
      const source = inspected.get(segment.take_id);
      const sourceBytesPerFrame = source.channels * PCM16_BYTES_PER_SAMPLE;
      const sourceByteStart = WAV_HEADER_BYTES + sourceStart * sourceBytesPerFrame;
      const sourceByteEnd = sourceByteStart + overlapFrames * sourceBytesPerFrame;
      const sourceBytes = new Uint8Array(
        await source.blob.slice(sourceByteStart, sourceByteEnd).arrayBuffer(),
      );
      const sourceView = new DataView(
        sourceBytes.buffer, sourceBytes.byteOffset, sourceBytes.byteLength,
      );
      const gain = appliedTrackGains[segment.track_id];
      const destinationFrame = overlapStart - blockStart;
      for (let frame = 0; frame < overlapFrames; frame += 1) {
        const sourceOffset = frame * sourceBytesPerFrame;
        const destinationOffset = (destinationFrame + frame) * OUTPUT_CHANNELS;
        const left = sourceView.getInt16(sourceOffset, true);
        const right = source.channels === OUTPUT_CHANNELS
          ? sourceView.getInt16(sourceOffset + PCM16_BYTES_PER_SAMPLE, true)
          : left;
        accumulator[destinationOffset] += roundSample(left * gain);
        accumulator[destinationOffset + 1] += roundSample(right * gain);
      }
    }

    if (backingActive) {
      for (const segment of selectedBackingSegments) {
        const overlapStart = Math.max(blockStart, segment.timeline_start_frame);
        const overlapEnd = Math.min(
          blockEnd, segment.timeline_start_frame + segment.frames,
        );
        if (overlapStart >= overlapEnd) continue;

        const overlapFrames = overlapEnd - overlapStart;
        const sourceStart = segment.source_start_frame + overlapStart -
          segment.timeline_start_frame;
        const source = inspectedBacking.get(segment.source_id);
        const sourceBytesPerFrame = source.channels * PCM16_BYTES_PER_SAMPLE;
        const sourceByteStart = WAV_HEADER_BYTES + sourceStart * sourceBytesPerFrame;
        const sourceByteEnd = sourceByteStart + overlapFrames * sourceBytesPerFrame;
        const sourceBytes = new Uint8Array(
          await source.blob.slice(sourceByteStart, sourceByteEnd).arrayBuffer(),
        );
        const sourceView = new DataView(
          sourceBytes.buffer, sourceBytes.byteOffset, sourceBytes.byteLength,
        );
        const gain = appliedTrackGains.backing;
        const destinationFrame = overlapStart - blockStart;
        for (let frame = 0; frame < overlapFrames; frame += 1) {
          const sourceOffset = frame * sourceBytesPerFrame;
          const destinationOffset = (destinationFrame + frame) * OUTPUT_CHANNELS;
          const left = sourceView.getInt16(sourceOffset, true);
          const right = source.channels === OUTPUT_CHANNELS
            ? sourceView.getInt16(sourceOffset + PCM16_BYTES_PER_SAMPLE, true)
            : left;
          accumulator[destinationOffset] += roundSample(left * gain);
          accumulator[destinationOffset + 1] += roundSample(right * gain);
        }
      }
    }

    const output = new Uint8Array(
      blockFrames * OUTPUT_CHANNELS * PCM16_BYTES_PER_SAMPLE,
    );
    const outputView = new DataView(output.buffer);
    for (let sampleIndex = 0; sampleIndex < accumulator.length; sampleIndex += 1) {
      const sum = accumulator[sampleIndex];
      const clipped = Math.max(-32768, Math.min(32767, sum));
      if (clipped !== sum) clippedSamples += 1;
      outputView.setInt16(sampleIndex * PCM16_BYTES_PER_SAMPLE, clipped, true);
    }
    parts.push(output);
  }

  const wav = new Blob(parts, { type: "audio/wav" });
  return Object.freeze({
    wav,
    sampleRate,
    channels: OUTPUT_CHANNELS,
    startFrame,
    endFrame,
    frames,
    wavBytes: wav.size,
    trackIds: Object.freeze(trackIds),
    appliedTrackGains: Object.freeze(appliedTrackGains),
    clippedSamples,
    maximumPerBlockAudioWorkspaceBytes:
      SESSION_MIX_LIMITS.maximumPerBlockAudioWorkspaceBytes,
    callbackDspPercent: 0,
    callbackAudioBufferBytes: 0,
    callbackEndpointConversions: 0,
  });
}
