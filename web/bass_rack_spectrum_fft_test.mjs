import test from "node:test";
import assert from "node:assert/strict";

import {
  analyzeBassRackSpectrum,
  BASS_RACK_FRAME_RECORD_STRIDE,
  BASS_RACK_SPECTRUM_BIN_COUNT,
  BASS_RACK_SPECTRUM_FLOOR_DBFS,
  BASS_RACK_SPECTRUM_FFT_SIZE,
  createBassRackSpectrumWorkspace,
} from "./bass_rack_spectrum_fft.mjs";

const FRAME_COUNT = BASS_RACK_SPECTRUM_FFT_SIZE;
const STRIDE = BASS_RACK_FRAME_RECORD_STRIDE;
const SAMPLE_RATE_HZ = 48000;

function makeRecords({
  sampleRateHz = SAMPLE_RATE_HZ,
  bin = 64,
  preLeft = 0.5,
  preRight = preLeft,
  postLeft = preLeft,
  postRight = preRight,
  gainReductionDb = [0, 0, 0],
} = {}) {
  const records = new Float32Array(FRAME_COUNT * STRIDE);
  for (let frame = 0; frame < FRAME_COUNT; frame += 1) {
    const phase = 2 * Math.PI * bin * frame / FRAME_COUNT;
    const offset = frame * STRIDE;
    records[offset] = preLeft * Math.sin(phase);
    records[offset + 1] = preRight * Math.sin(phase);
    records[offset + 2] = postLeft * Math.sin(phase);
    records[offset + 3] = postRight * Math.sin(phase);
    records[offset + 4] = gainReductionDb[0];
    records[offset + 5] = gainReductionDb[1];
    records[offset + 6] = gainReductionDb[2];
  }
  return records;
}

function maxBin(values) {
  let best = 0;
  for (let bin = 1; bin < values.length; bin += 1) {
    if (values[bin] > values[best]) best = bin;
  }
  return best;
}

function assertNear(actual, expected, tolerance, message) {
  assert.ok(Number.isFinite(actual), `${message}: actual must be finite`);
  assert.ok(Math.abs(actual - expected) <= tolerance,
    `${message}: expected ${expected}, received ${actual}`);
}

test("reports a Hann-windowed known-bin tone and sample-rate-aware frequencies", () => {
  const workspace = createBassRackSpectrumWorkspace();
  const records = makeRecords({
    sampleRateHz: SAMPLE_RATE_HZ,
    bin: 64,
    preLeft: 0.5,
    preRight: 0.5,
    postLeft: 0.25,
    postRight: 0.25,
  });

  const result = analyzeBassRackSpectrum(records, SAMPLE_RATE_HZ, workspace);
  assert.equal(result, workspace, "analysis should reuse the workspace result object");
  assert.equal(result.memoryBytes, 110656,
    "workspace memoryBytes should count the bounded typed-array backing stores");
  assert.equal(result.preDbfs.length, BASS_RACK_SPECTRUM_BIN_COUNT);
  assert.equal(result.postDbfs.length, BASS_RACK_SPECTRUM_BIN_COUNT);
  assert.equal(result.binFrequenciesHz.length, BASS_RACK_SPECTRUM_BIN_COUNT);
  assert.equal(maxBin(result.preDbfs), 64);
  assert.equal(maxBin(result.postDbfs), 64);
  assertNear(result.preDbfs[64], 20 * Math.log10(0.5), 0.03,
    "a 0.5 peak sine should read near -6.02 dBFS");
  assertNear(result.postDbfs[64], 20 * Math.log10(0.25), 0.03,
    "a 0.25 peak sine should read near -12.04 dBFS");
  assert.equal(result.sampleRateHz, SAMPLE_RATE_HZ);
  assert.equal(result.binSpacingHz, SAMPLE_RATE_HZ / FRAME_COUNT);
  assertNear(result.binFrequenciesHz[64], 64 * SAMPLE_RATE_HZ / FRAME_COUNT,
    0.001, "bin frequency should derive from the active sample rate");
});

test("silence produces the finite documented dBFS floor", () => {
  const workspace = createBassRackSpectrumWorkspace();
  const records = new Float32Array(FRAME_COUNT * STRIDE);
  const result = analyzeBassRackSpectrum(records, SAMPLE_RATE_HZ, workspace);

  assert.ok(result.preDbfs.every((value) => value === BASS_RACK_SPECTRUM_FLOOR_DBFS));
  assert.ok(result.postDbfs.every((value) => value === BASS_RACK_SPECTRUM_FLOOR_DBFS));
  assert.ok(result.gainReductionDb.every((value) => value === 0));
  assert.ok(result.preDbfs.every(Number.isFinite));
  assert.ok(result.postDbfs.every(Number.isFinite));
});

test("averages stereo power so anti-phase channels do not cancel", () => {
  const workspace = createBassRackSpectrumWorkspace();
  const records = makeRecords({
    bin: 97,
    preLeft: 0.4,
    preRight: -0.4,
    postLeft: 0.4,
    postRight: -0.4,
  });
  const result = analyzeBassRackSpectrum(records, SAMPLE_RATE_HZ, workspace);

  assert.equal(maxBin(result.preDbfs), 97);
  assertNear(result.preDbfs[97], 20 * Math.log10(0.4), 0.03,
    "anti-phase stereo should retain the same per-channel spectral power");
});

test("reports a known gain delta and window-mean Low/Mid/High gain reduction", () => {
  const workspace = createBassRackSpectrumWorkspace();
  const records = makeRecords({
    bin: 128,
    preLeft: 0.8,
    preRight: 0.8,
    postLeft: 0.2,
    postRight: 0.2,
    gainReductionDb: [3.25, 6.5, 0.75],
  });
  const result = analyzeBassRackSpectrum(records, SAMPLE_RATE_HZ, workspace);

  assertNear(result.postDbfs[128] - result.preDbfs[128], 20 * Math.log10(0.25), 0.03,
    "the processed spectrum should report the known 12 dB amplitude-level delta");
  assert.deepEqual([...result.gainReductionDb], [3.25, 6.5, 0.75]);
});

test("reuses result arrays and updates bin frequencies when sample rate changes", () => {
  const workspace = createBassRackSpectrumWorkspace();
  const preDbfs = workspace.preDbfs;
  const postDbfs = workspace.postDbfs;
  const binFrequenciesHz = workspace.binFrequenciesHz;
  const gainReductionDb = workspace.gainReductionDb;
  const records = makeRecords({ bin: 32, preLeft: 0.5, preRight: 0.5 });

  const first = analyzeBassRackSpectrum(records, SAMPLE_RATE_HZ, workspace);
  const firstFrequency = first.binFrequenciesHz[32];
  const second = analyzeBassRackSpectrum(records, 44100, workspace);

  assert.equal(first, second);
  assert.equal(second.preDbfs, preDbfs);
  assert.equal(second.postDbfs, postDbfs);
  assert.equal(second.binFrequenciesHz, binFrequenciesHz);
  assert.equal(second.gainReductionDb, gainReductionDb);
  assert.notEqual(second.binFrequenciesHz[32], firstFrequency);
  assertNear(second.binFrequenciesHz[32], 32 * 44100 / FRAME_COUNT, 0.001,
    "the same bin should be relabeled at the new sample rate");
});

test("all reported spectrum values stay finite for finite input above 0 dBFS", () => {
  const workspace = createBassRackSpectrumWorkspace();
  const records = makeRecords({
    bin: 211,
    preLeft: 2,
    preRight: 2,
    postLeft: 3,
    postRight: 3,
  });
  const result = analyzeBassRackSpectrum(records, 96000, workspace);

  assert.ok(result.preDbfs.every(Number.isFinite));
  assert.ok(result.postDbfs.every(Number.isFinite));
  assert.ok(result.binFrequenciesHz.every(Number.isFinite));
  assert.ok(result.preDbfs[211] > 0);
  assert.ok(result.postDbfs[211] > result.preDbfs[211]);
  assert.equal(result.binFrequenciesHz[211], 211 * 96000 / FRAME_COUNT);

  const extremeRecords = new Float64Array(FRAME_COUNT * STRIDE);
  const extremePeak = Number.MAX_VALUE * 0.5;
  for (let frame = 0; frame < FRAME_COUNT; frame += 1) {
    const value = extremePeak * Math.sin(2 * Math.PI * 19 * frame / FRAME_COUNT);
    const offset = frame * STRIDE;
    extremeRecords[offset] = value;
    extremeRecords[offset + 1] = value;
    extremeRecords[offset + 2] = value;
    extremeRecords[offset + 3] = value;
  }
  const extreme = analyzeBassRackSpectrum(extremeRecords, 48000, workspace);
  assert.ok(extreme.preDbfs.every(Number.isFinite));
  assert.ok(extreme.postDbfs.every(Number.isFinite));
  assert.ok(extreme.preDbfs[19] > 3000,
    "finite Float64 peaks should not overflow the FFT's intermediate power values");
});

test("rejects invalid input before changing the last completed result", () => {
  const workspace = createBassRackSpectrumWorkspace();
  const records = makeRecords({ bin: 81, preLeft: 0.3, preRight: 0.3 });
  const completed = analyzeBassRackSpectrum(records, SAMPLE_RATE_HZ, workspace);
  const previousPre = [...completed.preDbfs];
  const previousPost = [...completed.postDbfs];
  const previousFrequency = [...completed.binFrequenciesHz];
  const previousGainReduction = [...completed.gainReductionDb];
  const previousSampleRate = completed.sampleRateHz;

  assert.throws(() => analyzeBassRackSpectrum([], SAMPLE_RATE_HZ, workspace), TypeError);
  assert.throws(() => analyzeBassRackSpectrum(
    new Float32Array(FRAME_COUNT * STRIDE - 1), SAMPLE_RATE_HZ, workspace,
  ), RangeError);
  assert.throws(() => analyzeBassRackSpectrum(records, Number.NaN, workspace), RangeError);
  assert.throws(() => analyzeBassRackSpectrum(records, 7999, workspace), RangeError);
  assert.throws(() => analyzeBassRackSpectrum(records, 192001, workspace), RangeError);
  assert.throws(() => analyzeBassRackSpectrum(records, SAMPLE_RATE_HZ, {}), TypeError);

  const nonFiniteSample = records.slice();
  nonFiniteSample[STRIDE + 2] = Number.NaN;
  assert.throws(() => analyzeBassRackSpectrum(
    nonFiniteSample, SAMPLE_RATE_HZ, workspace,
  ), RangeError);
  const nonFiniteMeter = records.slice();
  nonFiniteMeter[STRIDE + 6] = Number.POSITIVE_INFINITY;
  assert.throws(() => analyzeBassRackSpectrum(
    nonFiniteMeter, SAMPLE_RATE_HZ, workspace,
  ), RangeError);

  assert.deepEqual([...completed.preDbfs], previousPre);
  assert.deepEqual([...completed.postDbfs], previousPost);
  assert.deepEqual([...completed.binFrequenciesHz], previousFrequency);
  assert.deepEqual([...completed.gainReductionDb], previousGainReduction);
  assert.equal(completed.sampleRateHz, previousSampleRate);
});
