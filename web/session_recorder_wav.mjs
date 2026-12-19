const PCM16_MAX_DATA_BYTES = 0xffffffff;
const PCM16_MAX_RIFF_BYTES = 0xffffffff;
const SESSION_RECORDER_MAX_SECONDS = 300;

function assertInteger(value, name, minimum, maximum) {
  if (!Number.isSafeInteger(value) || value < minimum || value > maximum) {
    throw new RangeError(`${name} must be an integer from ${minimum} to ${maximum}.`);
  }
}

function assertChannels(channels) {
  if (channels !== 1 && channels !== 2) {
    throw new RangeError("PCM16 WAV supports one or two channels.");
  }
}

/** Build a 44-byte RIFF/WAVE header for interleaved little-endian PCM16. */
export function makeWavHeader(channels, sampleRate, frames) {
  assertChannels(channels);
  assertInteger(sampleRate, "sampleRate", 8000, 192000);
  assertInteger(frames, "frames", 0, 0x7fffffff);
  const dataBytes = frames * channels * 2;
  if (!Number.isSafeInteger(dataBytes) || dataBytes > PCM16_MAX_DATA_BYTES ||
      dataBytes + 36 > PCM16_MAX_RIFF_BYTES) {
    throw new RangeError("PCM16 WAV exceeds the RIFF size limit.");
  }

  const header = new Uint8Array(44);
  const view = new DataView(header.buffer);
  const writeTag = (offset, tag) => {
    for (let index = 0; index < tag.length; index += 1) {
      header[offset + index] = tag.charCodeAt(index);
    }
  };
  const blockAlign = channels * 2;

  writeTag(0, "RIFF");
  view.setUint32(4, 36 + dataBytes, true);
  writeTag(8, "WAVE");
  writeTag(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, channels, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * blockAlign, true);
  view.setUint16(32, blockAlign, true);
  view.setUint16(34, 16, true);
  writeTag(36, "data");
  view.setUint32(40, dataBytes, true);
  return header;
}

function readTag(header, offset, tag) {
  for (let index = 0; index < tag.length; index += 1) {
    if (header[offset + index] !== tag.charCodeAt(index)) return false;
  }
  return true;
}

async function validatePcm16WavBlob(blob, channels, sampleRate, frames) {
  if (!(blob instanceof Blob)) {
    throw new TypeError("A PCM16 WAV Blob is required for range export.");
  }
  assertChannels(channels);
  assertInteger(sampleRate, "sampleRate", 8000, 192000);
  assertInteger(frames, "frames", 1, 0x7fffffff);
  const dataBytes = frames * channels * 2;
  if (!Number.isSafeInteger(dataBytes) || dataBytes > PCM16_MAX_DATA_BYTES ||
      dataBytes + 36 > PCM16_MAX_RIFF_BYTES || blob.size !== 44 + dataBytes) {
    throw new RangeError("PCM16 WAV size does not match its frame metadata.");
  }
  const headerBytes = new Uint8Array(await blob.slice(0, 44).arrayBuffer());
  const header = new DataView(headerBytes.buffer, headerBytes.byteOffset, headerBytes.byteLength);
  if (headerBytes.length !== 44 || !readTag(headerBytes, 0, "RIFF") ||
      header.getUint32(4, true) !== 36 + dataBytes ||
      !readTag(headerBytes, 8, "WAVE") || !readTag(headerBytes, 12, "fmt ") ||
      header.getUint32(16, true) !== 16 || header.getUint16(20, true) !== 1 ||
      header.getUint16(22, true) !== channels ||
      header.getUint32(24, true) !== sampleRate ||
      header.getUint32(28, true) !== sampleRate * channels * 2 ||
      header.getUint16(32, true) !== channels * 2 ||
      header.getUint16(34, true) !== 16 || !readTag(headerBytes, 36, "data") ||
      header.getUint32(40, true) !== dataBytes) {
    throw new Error("PCM16 WAV header does not match its frame metadata.");
  }
}

/** Read canonical PCM16 WAV metadata without decoding or copying its sample data. */
export async function inspectPcm16WavBlob(blob) {
  if (!(blob instanceof Blob) || blob.size < 44) {
    throw new TypeError("A complete PCM16 WAV Blob is required.");
  }
  const headerBytes = new Uint8Array(await blob.slice(0, 44).arrayBuffer());
  const header = new DataView(headerBytes.buffer, headerBytes.byteOffset, headerBytes.byteLength);
  if (headerBytes.length !== 44 || !readTag(headerBytes, 0, "RIFF") ||
      !readTag(headerBytes, 8, "WAVE") || !readTag(headerBytes, 12, "fmt ") ||
      !readTag(headerBytes, 36, "data") || header.getUint32(16, true) !== 16 ||
      header.getUint16(20, true) !== 1 || header.getUint16(34, true) !== 16) {
    throw new Error("WAV must use the canonical PCM16 RIFF layout.");
  }
  const channels = header.getUint16(22, true);
  const sampleRate = header.getUint32(24, true);
  const blockAlign = header.getUint16(32, true);
  const dataBytes = header.getUint32(40, true);
  assertChannels(channels);
  assertInteger(sampleRate, "sampleRate", 8000, 192000);
  if (blockAlign !== channels * 2 || dataBytes % blockAlign !== 0 ||
      dataBytes + 36 > PCM16_MAX_RIFF_BYTES || blob.size !== 44 + dataBytes ||
      header.getUint32(4, true) !== 36 + dataBytes ||
      header.getUint32(28, true) !== sampleRate * blockAlign) {
    throw new Error("PCM16 WAV lengths or block layout do not match the file size.");
  }
  const frames = dataBytes / blockAlign;
  if (!Number.isSafeInteger(frames) || frames < 1 ||
      frames > sampleRate * SESSION_RECORDER_MAX_SECONDS) {
    throw new RangeError("PCM16 WAV exceeds the supported take duration.");
  }
  await validatePcm16WavBlob(blob, channels, sampleRate, frames);
  return Object.freeze({ channels, sampleRate, frames, encoding: "pcm_s16le" });
}

async function trimPcm16WavBlob(blob, {
  channels,
  sampleRate,
  frames,
  startFrame,
  endFrame,
}) {
  if (!Number.isSafeInteger(startFrame) || !Number.isSafeInteger(endFrame) ||
      startFrame < 0 || endFrame > frames || startFrame >= endFrame) {
    throw new RangeError("Frame selection must be a non-empty range within the captured take.");
  }
  await validatePcm16WavBlob(blob, channels, sampleRate, frames);
  const bytesPerFrame = channels * 2;
  const dataStart = 44 + startFrame * bytesPerFrame;
  const dataEnd = 44 + endFrame * bytesPerFrame;
  return new Blob([
    makeWavHeader(channels, sampleRate, endFrame - startFrame),
    blob.slice(dataStart, dataEnd),
  ], { type: "audio/wav" });
}

/** Return sample-aligned WAV slices for a captured dry/processed pair. */
export async function trimSessionRecorderPair(result, startFrame, endFrame) {
  if (!result || !Number.isSafeInteger(result.frames) || result.frames < 1 ||
      (result.dryChannels !== 1 && result.dryChannels !== 2) ||
      (result.channels !== 1 && result.channels !== 2)) {
    throw new RangeError("Paired take metadata must describe mono/stereo frame streams.");
  }
  if (!Number.isSafeInteger(startFrame) || !Number.isSafeInteger(endFrame) ||
      startFrame < 0 || endFrame > result.frames || startFrame >= endFrame) {
    throw new RangeError("Frame selection must be a non-empty range within the captured take.");
  }
  const selection = { sampleRate: result.sampleRate, frames: result.frames, startFrame, endFrame };
  const [dryBlob, processedBlob] = await Promise.all([
    trimPcm16WavBlob(result.dryBlob, { ...selection, channels: result.dryChannels }),
    trimPcm16WavBlob(result.processedBlob, { ...selection, channels: result.channels }),
  ]);
  const frames = endFrame - startFrame;
  return {
    dryBlob,
    processedBlob,
    dryChannels: result.dryChannels,
    channels: result.channels,
    sampleRate: result.sampleRate,
    frames,
    startFrame,
    endFrame,
    dryWavBytes: dryBlob.size,
    processedWavBytes: processedBlob.size,
    totalWavBytes: dryBlob.size + processedBlob.size,
  };
}

/** Encode one interleaved float sample chunk as little-endian signed PCM16. */
export function encodePcm16Samples(samples) {
  if (!ArrayBuffer.isView(samples) || samples instanceof DataView ||
      typeof samples.length !== "number" || !Number.isSafeInteger(samples.length) ||
      samples.length > 0x7fffffff / 2) {
    throw new TypeError("PCM16 encoder expects a bounded numeric typed array.");
  }
  const bytes = new Uint8Array(samples.length * 2);
  for (let index = 0; index < samples.length; index += 1) {
    const raw = Number(samples[index]);
    const finite = Number.isFinite(raw) ? raw : 0;
    const sample = Math.max(-1, Math.min(1, finite));
    const integer = sample < 0
      ? Math.round(sample * 32768)
      : Math.round(sample * 32767);
    const offset = index * 2;
    bytes[offset] = integer & 0xff;
    bytes[offset + 1] = (integer >> 8) & 0xff;
  }
  return bytes;
}
