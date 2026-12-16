const PCM16_MAX_DATA_BYTES = 0xffffffff;
const PCM16_MAX_RIFF_BYTES = 0xffffffff;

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
