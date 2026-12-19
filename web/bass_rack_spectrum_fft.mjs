/**
 * Reusable, allocation-free (after workspace creation) stereo spectrum analysis
 * for Bass Rack telemetry records. The input contains 2048 frames laid out as
 * [preL, preR, postL, postR, grLow, grMid, grHigh].
 */

export const BASS_RACK_SPECTRUM_FFT_SIZE = 2048;
export const BASS_RACK_SPECTRUM_BIN_COUNT = BASS_RACK_SPECTRUM_FFT_SIZE / 2 + 1;
export const BASS_RACK_FRAME_RECORD_STRIDE = 7;
export const BASS_RACK_SPECTRUM_FLOOR_DBFS = -120;

const MIN_SAMPLE_RATE_HZ = 8000;
const MAX_SAMPLE_RATE_HZ = 192000;
const TWO_PI = 2 * Math.PI;
const workspaces = new WeakMap();

function makeWorkspaceState() {
  const fftSize = BASS_RACK_SPECTRUM_FFT_SIZE;
  const binCount = BASS_RACK_SPECTRUM_BIN_COUNT;
  const window = new Float64Array(fftSize);
  const bitReverse = new Uint16Array(fftSize);
  const twiddleCos = new Float64Array(fftSize / 2);
  const twiddleSin = new Float64Array(fftSize / 2);
  const real = new Float64Array(fftSize);
  const imaginary = new Float64Array(fftSize);
  const prePower = new Float64Array(binCount);
  const postPower = new Float64Array(binCount);
  const preDbfs = new Float64Array(binCount);
  const postDbfs = new Float64Array(binCount);
  const binFrequenciesHz = new Float64Array(binCount);
  const gainReductionDb = new Float64Array(3);

  let windowSum = 0;
  for (let index = 0; index < fftSize; index += 1) {
    const value = 0.5 - 0.5 * Math.cos(TWO_PI * index / (fftSize - 1));
    window[index] = value;
    windowSum += value;
  }

  let reverse = 0;
  for (let index = 0; index < fftSize; index += 1) {
    bitReverse[index] = reverse;
    let bit = fftSize >> 1;
    while ((reverse & bit) !== 0) {
      reverse ^= bit;
      bit >>= 1;
    }
    reverse ^= bit;
  }

  for (let index = 0; index < fftSize / 2; index += 1) {
    const angle = TWO_PI * index / fftSize;
    twiddleCos[index] = Math.cos(angle);
    twiddleSin[index] = Math.sin(angle);
  }

  // Counts typed-array backing stores only; JS object/runtime overhead is excluded.
  const memoryBytes = window.byteLength + bitReverse.byteLength
    + twiddleCos.byteLength + twiddleSin.byteLength
    + real.byteLength + imaginary.byteLength
    + prePower.byteLength + postPower.byteLength
    + preDbfs.byteLength + postDbfs.byteLength
    + binFrequenciesHz.byteLength + gainReductionDb.byteLength;

  return {
    window,
    bitReverse,
    twiddleCos,
    twiddleSin,
    real,
    imaginary,
    prePower,
    postPower,
    preDbfs,
    postDbfs,
    binFrequenciesHz,
    gainReductionDb,
    windowSum,
    memoryBytes,
    sampleRateHz: 0,
    binSpacingHz: 0,
  };
}

/** Create one reusable output and scratch workspace. */
export function createBassRackSpectrumWorkspace() {
  const state = makeWorkspaceState();
  const workspace = {};
  Object.defineProperties(workspace, {
    preDbfs: { enumerable: true, value: state.preDbfs },
    postDbfs: { enumerable: true, value: state.postDbfs },
    binFrequenciesHz: { enumerable: true, value: state.binFrequenciesHz },
    gainReductionDb: { enumerable: true, value: state.gainReductionDb },
    sampleRateHz: { enumerable: true, get: () => state.sampleRateHz },
    binSpacingHz: { enumerable: true, get: () => state.binSpacingHz },
    memoryBytes: { enumerable: true, value: state.memoryBytes },
  });
  Object.freeze(workspace);
  workspaces.set(workspace, state);
  return workspace;
}

function transformInPlace(state) {
  const real = state.real;
  const imaginary = state.imaginary;
  const bitReverse = state.bitReverse;
  const twiddleCos = state.twiddleCos;
  const twiddleSin = state.twiddleSin;
  const fftSize = BASS_RACK_SPECTRUM_FFT_SIZE;

  for (let index = 0; index < fftSize; index += 1) {
    const reversed = bitReverse[index];
    if (reversed > index) {
      let value = real[index];
      real[index] = real[reversed];
      real[reversed] = value;
      value = imaginary[index];
      imaginary[index] = imaginary[reversed];
      imaginary[reversed] = value;
    }
  }

  for (let size = 2; size <= fftSize; size <<= 1) {
    const half = size >> 1;
    const twiddleStride = fftSize / size;
    for (let start = 0; start < fftSize; start += size) {
      for (let offset = 0; offset < half; offset += 1) {
        const even = start + offset;
        const odd = even + half;
        const twiddle = offset * twiddleStride;
        const cosine = twiddleCos[twiddle];
        const sine = twiddleSin[twiddle];
        const oddReal = real[odd];
        const oddImaginary = imaginary[odd];
        const transformedReal = oddReal * cosine + oddImaginary * sine;
        const transformedImaginary = oddImaginary * cosine - oddReal * sine;
        const evenReal = real[even];
        const evenImaginary = imaginary[even];
        real[even] = evenReal + transformedReal;
        imaginary[even] = evenImaginary + transformedImaginary;
        real[odd] = evenReal - transformedReal;
        imaginary[odd] = evenImaginary - transformedImaginary;
      }
    }
  }
}

function transformChannel(state, records, channelOffset, destinationPower, inputScale) {
  const real = state.real;
  const imaginary = state.imaginary;
  const window = state.window;
  const stride = BASS_RACK_FRAME_RECORD_STRIDE;
  for (let frame = 0; frame < BASS_RACK_SPECTRUM_FFT_SIZE; frame += 1) {
    real[frame] = (records[frame * stride + channelOffset] / inputScale) * window[frame];
    imaginary[frame] = 0;
  }

  transformInPlace(state);
  for (let bin = 0; bin < BASS_RACK_SPECTRUM_BIN_COUNT; bin += 1) {
    const realPart = real[bin];
    const imaginaryPart = imaginary[bin];
    destinationPower[bin] += realPart * realPart + imaginaryPart * imaginaryPart;
  }
}

function spectrumDbfs(power, windowSum, bin, inputScale) {
  if (!(power > 0)) return BASS_RACK_SPECTRUM_FLOOR_DBFS;
  const oneSidedScale = bin === 0 || bin === BASS_RACK_SPECTRUM_FFT_SIZE / 2 ? 1 : 2;
  const normalizedAmplitude = oneSidedScale * Math.sqrt(power / 2) / windowSum;
  const dbfs = 20 * Math.log10(inputScale) + 20 * Math.log10(normalizedAmplitude);
  return dbfs < BASS_RACK_SPECTRUM_FLOOR_DBFS
    ? BASS_RACK_SPECTRUM_FLOOR_DBFS
    : dbfs;
}

/**
 * Analyze one full 2048-frame record window. Stereo channels are transformed
 * separately and their powers averaged, avoiding cancellation for anti-phase
 * material. Valid calls reuse all workspace storage and allocate no arrays.
 * The returned Float64 dBFS spectra use peak-amplitude normalization, with a
 * -120 dBFS silence floor. Input scaling keeps all finite Float64 samples safe
 * from intermediate FFT power overflow. Gain-reduction values are averaged.
 */
export function analyzeBassRackSpectrum(frameRecords, sampleRateHz, workspace) {
  const state = workspace !== null && typeof workspace === "object"
    ? workspaces.get(workspace)
    : undefined;
  if (state === undefined) throw new TypeError("workspace must come from createBassRackSpectrumWorkspace()");
  if (!(frameRecords instanceof Float32Array) && !(frameRecords instanceof Float64Array)) {
    throw new TypeError("frameRecords must be a Float32Array or Float64Array");
  }
  const expectedLength = BASS_RACK_SPECTRUM_FFT_SIZE * BASS_RACK_FRAME_RECORD_STRIDE;
  if (frameRecords.length !== expectedLength) {
    throw new RangeError(`frameRecords must contain exactly ${expectedLength} values`);
  }
  if (!Number.isFinite(sampleRateHz)
      || sampleRateHz < MIN_SAMPLE_RATE_HZ
      || sampleRateHz > MAX_SAMPLE_RATE_HZ) {
    throw new RangeError(`sampleRateHz must be between ${MIN_SAMPLE_RATE_HZ} and ${MAX_SAMPLE_RATE_HZ}`);
  }

  let preScale = 0;
  let postScale = 0;
  for (let frame = 0; frame < BASS_RACK_SPECTRUM_FFT_SIZE; frame += 1) {
    const offset = frame * BASS_RACK_FRAME_RECORD_STRIDE;
    for (let field = 0; field < BASS_RACK_FRAME_RECORD_STRIDE; field += 1) {
      if (!Number.isFinite(frameRecords[offset + field])) {
        throw new RangeError(`frameRecords[${offset + field}] must be finite`);
      }
    }
    const preLeft = Math.abs(frameRecords[offset]);
    const preRight = Math.abs(frameRecords[offset + 1]);
    const postLeft = Math.abs(frameRecords[offset + 2]);
    const postRight = Math.abs(frameRecords[offset + 3]);
    if (preLeft > preScale) preScale = preLeft;
    if (preRight > preScale) preScale = preRight;
    if (postLeft > postScale) postScale = postLeft;
    if (postRight > postScale) postScale = postRight;
  }
  if (preScale === 0) preScale = 1;
  if (postScale === 0) postScale = 1;

  /* The validation above preserves the previous result if any field is invalid. */
  state.prePower.fill(0);
  state.postPower.fill(0);
  let lowGainReduction = 0;
  let midGainReduction = 0;
  let highGainReduction = 0;
  for (let frame = 0; frame < BASS_RACK_SPECTRUM_FFT_SIZE; frame += 1) {
    const offset = frame * BASS_RACK_FRAME_RECORD_STRIDE;
    lowGainReduction += frameRecords[offset + 4];
    midGainReduction += frameRecords[offset + 5];
    highGainReduction += frameRecords[offset + 6];
  }
  const frameScale = 1 / BASS_RACK_SPECTRUM_FFT_SIZE;
  state.gainReductionDb[0] = lowGainReduction * frameScale;
  state.gainReductionDb[1] = midGainReduction * frameScale;
  state.gainReductionDb[2] = highGainReduction * frameScale;

  transformChannel(state, frameRecords, 0, state.prePower, preScale);
  transformChannel(state, frameRecords, 1, state.prePower, preScale);
  transformChannel(state, frameRecords, 2, state.postPower, postScale);
  transformChannel(state, frameRecords, 3, state.postPower, postScale);

  const binSpacingHz = sampleRateHz / BASS_RACK_SPECTRUM_FFT_SIZE;
  for (let bin = 0; bin < BASS_RACK_SPECTRUM_BIN_COUNT; bin += 1) {
    state.preDbfs[bin] = spectrumDbfs(state.prePower[bin], state.windowSum, bin, preScale);
    state.postDbfs[bin] = spectrumDbfs(state.postPower[bin], state.windowSum, bin, postScale);
    state.binFrequenciesHz[bin] = bin * binSpacingHz;
  }
  state.sampleRateHz = sampleRateHz;
  state.binSpacingHz = binSpacingHz;
  return workspace;
}
