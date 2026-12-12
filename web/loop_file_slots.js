export const PHRASE_LOOP_SLOT_COUNT = 8;
export const PHRASE_LOOP_MAX_FRAMES = 192_000;
export const PHRASE_LOOP_MAX_CHANNELS = 2;
export const PHRASE_LOOP_MAX_WAV_BYTES =
  44 + PHRASE_LOOP_MAX_FRAMES * PHRASE_LOOP_MAX_CHANNELS * 4 + 4096;

const DATABASE_NAME = "tabletfx-phrase-loop-files-v1";
const STORE_NAME = "slots";
const RIFF = 0x52494646;
const WAVE = 0x57415645;
const FMT = 0x666d7420;
const DATA = 0x64617461;

export function encodePhraseLoopWav(samples, sampleRate, channels) {
  if (!(samples instanceof Float32Array) || !Number.isInteger(sampleRate) ||
      sampleRate < 8000 || sampleRate > 192000 ||
      !Number.isInteger(channels) || channels < 1 || channels > 2 ||
      samples.length === 0 || samples.length % channels !== 0 ||
      samples.length / channels > PHRASE_LOOP_MAX_FRAMES) {
    throw new Error("Phrase Looper WAV data is outside the project slot limits.");
  }

  const byteLength = 44 + samples.byteLength;
  if (byteLength > PHRASE_LOOP_MAX_WAV_BYTES || byteLength - 8 > 0xffffffff) {
    throw new Error("Phrase Looper WAV exceeds the bounded project slot size.");
  }
  const buffer = new ArrayBuffer(byteLength);
  const view = new DataView(buffer);
  view.setUint32(0, RIFF, false);
  view.setUint32(4, byteLength - 8, true);
  view.setUint32(8, WAVE, false);
  view.setUint32(12, FMT, false);
  view.setUint32(16, 16, true);
  view.setUint16(20, 3, true);
  view.setUint16(22, channels, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * channels * 4, true);
  view.setUint16(32, channels * 4, true);
  view.setUint16(34, 32, true);
  view.setUint32(36, DATA, false);
  view.setUint32(40, samples.byteLength, true);
  for (let index = 0; index < samples.length; index += 1) {
    const sample = samples[index];
    if (!Number.isFinite(sample) || Math.abs(sample) > 16) {
      throw new Error("Phrase Looper WAV contains a non-finite or out-of-range sample.");
    }
    view.setFloat32(44 + index * 4, sample, true);
  }
  return buffer;
}

export function decodePhraseLoopWav(buffer, expected = {}) {
  if (!(buffer instanceof ArrayBuffer) || buffer.byteLength < 44 ||
      buffer.byteLength > PHRASE_LOOP_MAX_WAV_BYTES) {
    throw new Error("Phrase Looper slot is not a bounded WAV file.");
  }
  const view = new DataView(buffer);
  if (view.getUint32(0, false) !== RIFF || view.getUint32(8, false) !== WAVE ||
      view.getUint32(4, true) + 8 !== buffer.byteLength) {
    throw new Error("Phrase Looper slot has an invalid RIFF/WAVE header.");
  }

  let format = null;
  let dataOffset = -1;
  let dataLength = 0;
  for (let offset = 12; offset < buffer.byteLength;) {
    if (offset + 8 > buffer.byteLength) {
      throw new Error("Phrase Looper slot has a truncated chunk header.");
    }
    const id = view.getUint32(offset, false);
    const length = view.getUint32(offset + 4, true);
    const body = offset + 8;
    const end = body + length;
    const next = end + (length & 1);
    if (end > buffer.byteLength || next > buffer.byteLength) {
      throw new Error("Phrase Looper slot has a truncated WAV chunk.");
    }
    if (id === FMT) {
      if (format !== null || length < 16) {
        throw new Error("Phrase Looper slot must have one valid format chunk.");
      }
      format = {
        encoding: view.getUint16(body, true),
        channels: view.getUint16(body + 2, true),
        sampleRate: view.getUint32(body + 4, true),
        byteRate: view.getUint32(body + 8, true),
        blockAlign: view.getUint16(body + 12, true),
        bitsPerSample: view.getUint16(body + 14, true),
      };
    } else if (id === DATA) {
      if (dataOffset >= 0) {
        throw new Error("Phrase Looper slot must have one data chunk.");
      }
      dataOffset = body;
      dataLength = length;
    }
    offset = next;
  }

  if (!format || dataOffset < 0 || format.encoding !== 3 ||
      format.bitsPerSample !== 32 || format.channels < 1 ||
      format.channels > PHRASE_LOOP_MAX_CHANNELS || format.sampleRate < 8000 ||
      format.sampleRate > 192000 || format.blockAlign !== format.channels * 4 ||
      format.byteRate !== format.sampleRate * format.blockAlign ||
      dataLength === 0 || dataLength % format.blockAlign !== 0) {
    throw new Error("Phrase Looper slots require interleaved 32-bit float WAV audio.");
  }
  const frames = dataLength / format.blockAlign;
  if (frames > PHRASE_LOOP_MAX_FRAMES ||
      (Number.isInteger(expected.channels) &&
       format.channels !== expected.channels) ||
      (Number.isInteger(expected.sampleRate) &&
       format.sampleRate !== expected.sampleRate)) {
    throw new Error("Phrase Looper slot channel, rate, or frame limit does not match this processor.");
  }

  const sampleCount = frames * format.channels;
  const samples = expected.copySamples === false
    ? (dataOffset % Float32Array.BYTES_PER_ELEMENT === 0
      ? new Float32Array(buffer, dataOffset, sampleCount)
      : null)
    : new Float32Array(sampleCount);
  for (let index = 0; index < sampleCount; index += 1) {
    const sample = view.getFloat32(dataOffset + index * 4, true);
    if (!Number.isFinite(sample) || Math.abs(sample) > 16) {
      throw new Error("Phrase Looper slot contains a non-finite or out-of-range sample.");
    }
    if (samples) samples[index] = sample;
  }
  return {
    samples,
    frames,
    channels: format.channels,
    sampleRate: format.sampleRate,
    dataOffset,
    sampleCount,
  };
}

let databasePromise;

function openDatabase() {
  if (!globalThis.indexedDB) {
    return Promise.reject(new Error("This browser does not provide local loop-slot storage."));
  }
  if (databasePromise) return databasePromise;
  databasePromise = new Promise((resolve, reject) => {
    const request = indexedDB.open(DATABASE_NAME, 1);
    request.onupgradeneeded = () => {
      if (!request.result.objectStoreNames.contains(STORE_NAME)) {
        request.result.createObjectStore(STORE_NAME);
      }
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error || new Error("Could not open loop-slot storage."));
  });
  return databasePromise;
}

function validateSlot(slot) {
  if (!Number.isInteger(slot) || slot < 1 || slot > PHRASE_LOOP_SLOT_COUNT) {
    throw new Error("Choose a Phrase Looper slot from 1 to 8.");
  }
}

export async function readPhraseLoopSlot(slot) {
  validateSlot(slot);
  const database = await openDatabase();
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(STORE_NAME, "readonly");
    const request = transaction.objectStore(STORE_NAME).get(slot);
    request.onsuccess = () => resolve(request.result || null);
    request.onerror = () => reject(request.error || new Error("Could not read the selected loop slot."));
  });
}

export async function writePhraseLoopSlot(slot, record) {
  validateSlot(slot);
  if (!record || !(record.wav instanceof ArrayBuffer) ||
      record.wav.byteLength > PHRASE_LOOP_MAX_WAV_BYTES) {
    throw new Error("Phrase Looper slot record is invalid or too large.");
  }
  const database = await openDatabase();
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(STORE_NAME, "readwrite");
    transaction.objectStore(STORE_NAME).put(record, slot);
    transaction.oncomplete = () => resolve();
    transaction.onerror = () => reject(transaction.error || new Error("Could not save the selected loop slot."));
    transaction.onabort = () => reject(transaction.error || new Error("Loop slot save was cancelled."));
  });
}

export async function deletePhraseLoopSlot(slot) {
  validateSlot(slot);
  const database = await openDatabase();
  return new Promise((resolve, reject) => {
    const transaction = database.transaction(STORE_NAME, "readwrite");
    transaction.objectStore(STORE_NAME).delete(slot);
    transaction.oncomplete = () => resolve();
    transaction.onerror = () => reject(transaction.error || new Error("Could not clear the selected loop slot."));
    transaction.onabort = () => reject(transaction.error || new Error("Loop slot removal was cancelled."));
  });
}
