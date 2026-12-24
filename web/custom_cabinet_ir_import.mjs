const MAX_WAV_BYTES = 1024 * 1024;
const MAX_TAPS = 512;
const MAX_COEFFICIENT_MAGNITUDE = 16;
const MIN_SAMPLE_RATE_HZ = 8000;
const MAX_SAMPLE_RATE_HZ = 192000;

function readFourCC(view, offset) {
  return String.fromCharCode(
    view.getUint8(offset),
    view.getUint8(offset + 1),
    view.getUint8(offset + 2),
    view.getUint8(offset + 3),
  );
}

function bytesView(input) {
  if (input instanceof ArrayBuffer) return new Uint8Array(input);
  if (input instanceof Uint8Array) {
    return new Uint8Array(input.buffer, input.byteOffset, input.byteLength);
  }
  throw new TypeError("Cabinet impulse input must be an ArrayBuffer or Uint8Array.");
}

function wavError(message) {
  throw new Error(`Cabinet impulse WAV ${message}`);
}

function parseFormat(view, offset, size, expectedSampleRateHz) {
  if (size < 16) wavError("format chunk is shorter than 16 bytes.");
  const formatCode = view.getUint16(offset, true);
  const channels = view.getUint16(offset + 2, true);
  const sampleRateHz = view.getUint32(offset + 4, true);
  const byteRate = view.getUint32(offset + 8, true);
  const blockAlign = view.getUint16(offset + 12, true);
  const bitsPerSample = view.getUint16(offset + 14, true);
  if (channels !== 1) wavError("must contain exactly one mono channel.");
  if (sampleRateHz < MIN_SAMPLE_RATE_HZ ||
      sampleRateHz > MAX_SAMPLE_RATE_HZ) {
    wavError("sample rate must be between 8000 and 192000 Hz.");
  }
  if (sampleRateHz !== expectedSampleRateHz) {
    wavError(`sample rate ${sampleRateHz} Hz does not match the audio rate ${expectedSampleRateHz} Hz; resampling is not performed.`);
  }

  const isPcm = formatCode === 1 && [16, 24, 32].includes(bitsPerSample);
  const isFloat = formatCode === 3 && bitsPerSample === 32;
  if (!isPcm && !isFloat) {
    wavError("must use mono PCM16/24/32 or IEEE float32 encoding.");
  }
  const bytesPerSample = bitsPerSample / 8;
  if (blockAlign !== bytesPerSample ||
      byteRate !== sampleRateHz * blockAlign) {
    wavError("format chunk has inconsistent byte-rate or block alignment.");
  }
  return { formatCode, sampleRateHz, bitsPerSample, bytesPerSample, blockAlign };
}

function decodePcm24(view, offset) {
  const encoded = view.getUint8(offset) |
    (view.getUint8(offset + 1) << 8) |
    (view.getUint8(offset + 2) << 16);
  const signed = encoded & 0x800000
    ? encoded - 0x1000000
    : encoded;
  return signed / 0x800000;
}

function decodeSample(view, offset, format) {
  if (format.formatCode === 3) return view.getFloat32(offset, true);
  if (format.bitsPerSample === 16) {
    return view.getInt16(offset, true) / 0x8000;
  }
  if (format.bitsPerSample === 24) return decodePcm24(view, offset);
  return view.getInt32(offset, true) / 0x80000000;
}

/**
 * Read a bounded mono WAV impulse without normalization, trimming, or
 * resampling. Native ThreeBandDrive validates its 180 Hz group-delay
 * alignment before the coefficients are installed.
 */
export function parseThreeBandDriveCabinetIR(input, expectedSampleRateHz) {
  if (!Number.isInteger(expectedSampleRateHz) ||
      expectedSampleRateHz < MIN_SAMPLE_RATE_HZ ||
      expectedSampleRateHz > MAX_SAMPLE_RATE_HZ) {
    throw new RangeError("Expected audio sample rate must be an integer from 8000 to 192000 Hz.");
  }
  const bytes = bytesView(input);
  if (bytes.byteLength > MAX_WAV_BYTES) {
    wavError("file exceeds the 1 MiB import limit.");
  }
  if (bytes.byteLength < 12) wavError("file is truncated.");
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (readFourCC(view, 0) !== "RIFF" || readFourCC(view, 8) !== "WAVE") {
    wavError("must use a RIFF/WAVE container.");
  }
  const riffSize = view.getUint32(4, true);
  const riffEnd = 8 + riffSize;
  if (riffSize < 4 || riffEnd !== bytes.byteLength) {
    wavError("RIFF length does not match the file length.");
  }

  let format = null;
  let data = null;
  let offset = 12;
  while (offset < riffEnd) {
    if (offset + 8 > riffEnd) wavError("contains a truncated chunk header.");
    const chunkId = readFourCC(view, offset);
    const chunkSize = view.getUint32(offset + 4, true);
    const chunkStart = offset + 8;
    const chunkEnd = chunkStart + chunkSize;
    const nextChunk = chunkEnd + (chunkSize & 1);
    if (chunkEnd > riffEnd || nextChunk > riffEnd) {
      wavError(`chunk '${chunkId}' extends past the RIFF boundary.`);
    }
    if (chunkId === "fmt ") {
      if (format !== null) wavError("contains duplicate format chunks.");
      format = parseFormat(view, chunkStart, chunkSize, expectedSampleRateHz);
    } else if (chunkId === "data") {
      if (data !== null) wavError("contains duplicate data chunks.");
      data = { offset: chunkStart, size: chunkSize };
    }
    offset = nextChunk;
  }
  if (offset !== riffEnd) wavError("contains an invalid chunk boundary.");
  if (format === null) wavError("is missing its format chunk.");
  if (data === null) wavError("is missing its data chunk.");
  if (data.size === 0 || data.size % format.blockAlign !== 0) {
    wavError("must contain a nonempty, sample-aligned data chunk.");
  }
  const tapCount = data.size / format.blockAlign;
  if (tapCount > MAX_TAPS) {
    wavError("must contain no more than 512 impulse samples.");
  }

  const coefficients = new Float32Array(tapCount);
  for (let tap = 0; tap < tapCount; tap += 1) {
    const coefficient = decodeSample(
      view, data.offset + tap * format.bytesPerSample, format,
    );
    if (!Number.isFinite(coefficient)) {
      wavError(`contains a non-finite float coefficient at tap ${tap}.`);
    }
    if (Math.abs(coefficient) > MAX_COEFFICIENT_MAGNITUDE) {
      wavError(`coefficient ${tap} exceeds the supported magnitude of 16.`);
    }
    coefficients[tap] = coefficient;
  }
  return { sampleRateHz: format.sampleRateHz, coefficients };
}
