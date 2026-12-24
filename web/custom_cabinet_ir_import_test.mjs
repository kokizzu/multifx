import assert from "node:assert/strict";
import test from "node:test";
import { parseThreeBandDriveCabinetIR } from "./custom_cabinet_ir_import.mjs";

const SAMPLE_RATE_HZ = 48000;

function chunk(id, payload) {
  const bytes = new Uint8Array(8 + payload.byteLength + (payload.byteLength & 1));
  const view = new DataView(bytes.buffer);
  for (let index = 0; index < 4; index += 1) {
    view.setUint8(index, id.charCodeAt(index));
  }
  view.setUint32(4, payload.byteLength, true);
  bytes.set(payload, 8);
  return bytes;
}

function concatenate(parts) {
  const length = parts.reduce((sum, part) => sum + part.byteLength, 0);
  const result = new Uint8Array(length);
  let offset = 0;
  for (const part of parts) {
    result.set(part, offset);
    offset += part.byteLength;
  }
  return result;
}

function makeFormatChunk({
  formatCode = 1,
  channels = 1,
  sampleRateHz = SAMPLE_RATE_HZ,
  bitsPerSample = 16,
  byteRate,
  blockAlign,
  chunkSize = 16,
} = {}) {
  const payload = new Uint8Array(chunkSize);
  if (chunkSize < 16) return payload;
  const view = new DataView(payload.buffer);
  const bytesPerSample = bitsPerSample / 8;
  const actualBlockAlign = blockAlign ?? bytesPerSample * channels;
  view.setUint16(0, formatCode, true);
  view.setUint16(2, channels, true);
  view.setUint32(4, sampleRateHz, true);
  view.setUint32(8, byteRate ?? sampleRateHz * actualBlockAlign, true);
  view.setUint16(12, actualBlockAlign, true);
  view.setUint16(14, bitsPerSample, true);
  return payload;
}

function encodeSamples(samples, formatCode, bitsPerSample) {
  const bytesPerSample = bitsPerSample / 8;
  const payload = new Uint8Array(samples.length * bytesPerSample);
  const view = new DataView(payload.buffer);
  samples.forEach((sample, index) => {
    const offset = index * bytesPerSample;
    if (formatCode === 3) {
      view.setFloat32(offset, sample, true);
    } else if (bitsPerSample === 16) {
      view.setInt16(offset, sample, true);
    } else if (bitsPerSample === 24) {
      const encoded = sample < 0 ? sample + 0x1000000 : sample;
      view.setUint8(offset, encoded & 0xff);
      view.setUint8(offset + 1, (encoded >>> 8) & 0xff);
      view.setUint8(offset + 2, (encoded >>> 16) & 0xff);
    } else {
      view.setInt32(offset, sample, true);
    }
  });
  return payload;
}

function makeWav({
  formatCode = 1,
  channels = 1,
  sampleRateHz = SAMPLE_RATE_HZ,
  bitsPerSample = 16,
  samples = [0, 16384, -8192],
  formatChunkSize = 16,
  byteRate,
  blockAlign,
  extraChunks = [],
  chunks = null,
  dataPayload = null,
} = {}) {
  const format = chunk("fmt ", makeFormatChunk({
    formatCode, channels, sampleRateHz, bitsPerSample,
    byteRate, blockAlign, chunkSize: formatChunkSize,
  }));
  const bytesPerSample = bitsPerSample / 8;
  const data = chunk("data", dataPayload ??
    encodeSamples(samples, formatCode, bitsPerSample));
  const waveChunks = chunks ?? [format, ...extraChunks, data];
  const body = concatenate([
    new Uint8Array([87, 65, 86, 69]),
    ...waveChunks,
  ]);
  const result = new Uint8Array(8 + body.byteLength);
  const view = new DataView(result.buffer);
  result.set([82, 73, 70, 70], 0);
  view.setUint32(4, body.byteLength, true);
  result.set(body, 8);
  return result;
}

function expectWavError(input, sampleRateHz, pattern) {
  assert.throws(
    () => parseThreeBandDriveCabinetIR(input, sampleRateHz),
    pattern,
  );
}

test("decodes mono PCM16 without normalization or trimming", () => {
  const wav = makeWav({ samples: [-32768, 0, 16384, 32767] });
  const parsed = parseThreeBandDriveCabinetIR(wav, SAMPLE_RATE_HZ);
  assert.equal(parsed.sampleRateHz, SAMPLE_RATE_HZ);
  assert.ok(parsed.coefficients instanceof Float32Array);
  assert.deepEqual(Array.from(parsed.coefficients), [
    -1, 0, 0.5, 32767 / 32768,
  ]);
});

test("decodes signed mono PCM24 and PCM32", () => {
  const pcm24 = parseThreeBandDriveCabinetIR(makeWav({
    bitsPerSample: 24,
    samples: [-8388608, 0, 4194304, 8388607],
  }), SAMPLE_RATE_HZ);
  assert.deepEqual(Array.from(pcm24.coefficients), [
    -1, 0, 0.5, 8388607 / 8388608,
  ]);

  const pcm32 = parseThreeBandDriveCabinetIR(makeWav({
    bitsPerSample: 32,
    samples: [-2147483648, 0, 1073741824, 2147483647],
  }), SAMPLE_RATE_HZ);
  assert.deepEqual(Array.from(pcm32.coefficients), [
    -1, 0, 0.5, Math.fround(2147483647 / 2147483648),
  ]);
});

test("decodes mono IEEE float32 with finite coefficients preserved exactly", () => {
  const values = [0.25, -0.5, 1.25, 16];
  const parsed = parseThreeBandDriveCabinetIR(makeWav({
    formatCode: 3,
    bitsPerSample: 32,
    samples: values,
  }), SAMPLE_RATE_HZ);
  assert.deepEqual(Array.from(parsed.coefficients), values);
});

test("accepts a Uint8Array view and odd-sized ancillary chunks", () => {
  const wav = makeWav({
    samples: [0, 8192],
    extraChunks: [chunk("JUNK", new Uint8Array([1, 2, 3]))],
  });
  const wrapped = new Uint8Array(wav.byteLength + 6);
  wrapped.set(wav, 3);
  const parsed = parseThreeBandDriveCabinetIR(
    new Uint8Array(wrapped.buffer, 3, wav.byteLength), SAMPLE_RATE_HZ,
  );
  assert.deepEqual(Array.from(parsed.coefficients), [0, 0.25]);
});

test("rejects invalid input types and audio sample rates", () => {
  assert.throws(() => parseThreeBandDriveCabinetIR([], SAMPLE_RATE_HZ), TypeError);
  assert.throws(() => parseThreeBandDriveCabinetIR(new Uint8Array(), 7999), RangeError);
  assert.throws(() => parseThreeBandDriveCabinetIR(new Uint8Array(), 48000.5), RangeError);
});

test("rejects a file over the 1 MiB cap before decoding", () => {
  expectWavError(new Uint8Array(1024 * 1024 + 1), SAMPLE_RATE_HZ,
    /exceeds the 1 MiB import limit/);
});

test("rejects truncated, non-RIFF, and mismatched-length containers", () => {
  expectWavError(new Uint8Array([1, 2, 3]), SAMPLE_RATE_HZ, /file is truncated/);
  expectWavError(new Uint8Array(12), SAMPLE_RATE_HZ, /RIFF\/WAVE container/);
  const wav = makeWav();
  wav[0] = 70;
  expectWavError(wav, SAMPLE_RATE_HZ, /RIFF\/WAVE container/);
  const mismatchedLength = makeWav();
  new DataView(mismatchedLength.buffer).setUint32(4, 4, true);
  expectWavError(mismatchedLength, SAMPLE_RATE_HZ, /RIFF length does not match/);
});

test("rejects a chunk extending beyond the RIFF boundary", () => {
  const wav = makeWav();
  const view = new DataView(wav.buffer);
  const dataSizeOffset = 12 + chunk("fmt ", makeFormatChunk()).byteLength + 4;
  view.setUint32(dataSizeOffset, 0xfffffff0, true);
  expectWavError(wav, SAMPLE_RATE_HZ, /extends past the RIFF boundary/);
});

test("rejects duplicate format and data chunks", () => {
  const format = chunk("fmt ", makeFormatChunk());
  const data = chunk("data", encodeSamples([0], 1, 16));
  expectWavError(makeWav({ chunks: [format, format, data] }), SAMPLE_RATE_HZ,
    /duplicate format chunks/);
  expectWavError(makeWav({ chunks: [format, data, data] }), SAMPLE_RATE_HZ,
    /duplicate data chunks/);
});

test("rejects non-mono and unsupported sample encodings", () => {
  expectWavError(makeWav({ channels: 2, samples: [0, 1] }), SAMPLE_RATE_HZ,
    /exactly one mono channel/);
  expectWavError(makeWav({ bitsPerSample: 8, dataPayload: new Uint8Array([0]) }), SAMPLE_RATE_HZ,
    /PCM16\/24\/32 or IEEE float32/);
  expectWavError(makeWav({ formatCode: 3, bitsPerSample: 64, samples: [0] }),
    SAMPLE_RATE_HZ, /PCM16\/24\/32 or IEEE float32/);
});

test("rejects inconsistent format metadata and rate mismatch without resampling", () => {
  expectWavError(makeWav({ sampleRateHz: 44100 }), SAMPLE_RATE_HZ,
    /does not match the audio rate/);
  expectWavError(makeWav({ blockAlign: 4 }), SAMPLE_RATE_HZ,
    /inconsistent byte-rate or block alignment/);
  expectWavError(makeWav({ byteRate: 1 }), SAMPLE_RATE_HZ,
    /inconsistent byte-rate or block alignment/);
});

test("rejects missing, empty, and sample-unaligned data", () => {
  const format = chunk("fmt ", makeFormatChunk());
  expectWavError(makeWav({ chunks: [format] }), SAMPLE_RATE_HZ,
    /missing its data chunk/);
  expectWavError(makeWav({ samples: [] }), SAMPLE_RATE_HZ,
    /nonempty, sample-aligned/);
  expectWavError(makeWav({ dataPayload: new Uint8Array([0]) }), SAMPLE_RATE_HZ,
    /nonempty, sample-aligned/);
});

test("rejects a missing or short format chunk", () => {
  const data = chunk("data", encodeSamples([0], 1, 16));
  expectWavError(makeWav({ chunks: [data] }), SAMPLE_RATE_HZ,
    /missing its format chunk/);
  const shortFormat = chunk("fmt ", new Uint8Array(4));
  expectWavError(makeWav({ chunks: [shortFormat, data] }), SAMPLE_RATE_HZ,
    /format chunk is shorter than 16 bytes/);
});

test("rejects more than 512 taps, non-finite floats, and coefficients above 16", () => {
  expectWavError(makeWav({ samples: Array(513).fill(0) }), SAMPLE_RATE_HZ,
    /no more than 512 impulse samples/);
  expectWavError(makeWav({
    formatCode: 3, bitsPerSample: 32, samples: [0, Number.NaN],
  }), SAMPLE_RATE_HZ, /non-finite float coefficient/);
  expectWavError(makeWav({
    formatCode: 3, bitsPerSample: 32, samples: [16.01],
  }), SAMPLE_RATE_HZ, /exceeds the supported magnitude of 16/);
});
