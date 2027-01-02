import createWasmModule from "../build/web/tabletfx_wasm.js";
import { validDriveScene } from "./scene_drives.mjs";
import { ChromaticTransfer } from "./chromatic_transfer.mjs";
import { validNumericStage, NUMERIC_KEYS, NUMERIC_SCHEMAS, BROWSER_PRESET_EFFECT_INDEX, multiDelaySettings, numericStageControls } from "./preset_process_order.mjs";
import {
  abortSessionRecorderBlock,
  completeSessionRecorderBlock,
  dropSessionRecorderBlock,
  reserveSessionRecorderBlock,
  SESSION_RECORDER_HEADER,
  SESSION_RECORDER_STATE,
} from "./session_recorder_ring.mjs";
import { BassRackSnapshotProducer } from "./bass_rack_snapshot_ring.mjs";
import {
  buildPresetProcessOrder, activeRigSignalOrder, moveRigBlock, rigProcessOrder,
  canApplyPresetProcessOrder,
} from "./preset_process_order.mjs";

const SESSION_HEADER = SESSION_RECORDER_HEADER;
const SESSION_STATE = SESSION_RECORDER_STATE;

const EFFECTS = [
  "input-trim", "volume-pedal", "high-pass", "low-pass", "noise-gate",
  "pedal-compressor", "compressor", "wah", "envelope-wah", "clean-boost",
  "transparent-overdrive",
  "mid-focused-overdrive", "high-gain-distortion", "round-fuzz", "soft-drive", "tremolo", "chorus", "flanger", "phaser", "vibrato", "three-band-eq", "delay", "poly-pitch-shifter",
  "optical-compressor", "fet-compressor", "guitar-graphic-eq", "bass-graphic-eq", "shelf-tilt-eq",
  "room-reverb", "hall-reverb", "plate-reverb", "spring-reverb", "auto-swell", "rotary-speaker", "ring-modulator", "rhythmic-slicer", "step-filter", "notch-filter", "reverse-delay", "ducking-delay", "modulated-delay", "filtered-delay", "sweep-delay", "formant-filter", "harmonic-resonator", "multiband-compressor", "bit-crusher", "dimension-chorus", "triple-double-chorus", "four-band-resonator", "diatonic-harmonizer", "pitch-arpeggiator", "mono-guitar-synth", "note-generator", "grain-delay", "pitch-feedback-delay", "feedback-generator", "shimmer-reverb", "convolution-reverb", "five-band-parametric-eq", "phrase-looper", "enhancer", "resonant-delay", "harmonic-tremolo", "auto-swell-delay", "shuffling-looper", "ten-tap-delay", "auto-pan", "megatap-delay", "de-esser", "dual-engine-distortion", "vibe", "multi-delay", "porta-preamp", "pitch-sequence", "rhythm-tap-delay", "plex-delay", "celestial-reverb", "fractal-three-voice-synth", "cloud-reverb", "three-stage-distortion", "manual-thru-zero-flanger", "octobot", "am-ring-mod", "tape-echo", "output-level", "peak-limiter",
];
EFFECTS.splice(EFFECTS.indexOf("output-level"), 0, "octave-fuzz");
EFFECTS.splice(EFFECTS.indexOf("output-level"), 0, "stereo-crossover");
EFFECTS.splice(EFFECTS.indexOf("output-level"), 0, "asheville-pattrn");
EFFECTS.splice(EFFECTS.indexOf("output-level"), 0, "rock-box-dist");
EFFECTS.splice(EFFECTS.indexOf("output-level"), 0, "rock-box-boost");
EFFECTS.splice(EFFECTS.indexOf("output-level"), 0, "stereo-panner");
EFFECTS.splice(EFFECTS.indexOf("output-level"), 0, "poly-sustain");
EFFECTS.splice(EFFECTS.indexOf("output-level"), 0, "step-filter-delay");
EFFECTS.splice(EFFECTS.indexOf("output-level"), 0, "volume-pan");
EFFECTS.push("stereo-filter");
EFFECTS.push("step-tremolo");
EFFECTS.push("deluxe-looper");
EFFECTS.push("chromatic-pitch-delay");
EFFECTS.push("cabinet-ir");
EFFECTS.push("octave-divider");
EFFECTS.push("double-take");
EFFECTS.push("eq5-graphic");
EFFECTS.push("optical-tremolo");
EFFECTS.push("fractal-bias-trem");
EFFECTS.push("vibratone");
EFFECTS.push("uni-verse-vibe");
EFFECTS.push("four-osc-generator");
EFFECTS.push("poly-detune");
EFFECTS.push("pedal-detune");
EFFECTS.push("mutant-filter");
EFFECTS.push("fractal-chromatic-pitch");
EFFECTS.push("xr1-global-eq");
EFFECTS.push("stadium-seven-band-peq");
EFFECTS.push("fractal-diatonic-harmonizer");
EFFECTS.push("tone-master-pro-3d-chorus");
EFFECTS.push("fractal-surround-delay");
EFFECTS.push("fender-memory-delay");
EFFECTS.push("tone-master-small-hall");
EFFECTS.push("tone-master-modulated-large-hall");
EFFECTS.push("pitch-ring-mod");
EFFECTS.push("resonator");
EFFECTS.push("studio-pan-delay");
EFFECTS.push("essex-vibe");
EFFECTS.push("euclidean-delay");
EFFECTS.push("synth-texture-reverb");
EFFECTS.push("prime-drum-machine");
EFFECTS.push("fast-hard-gate");
EFFECTS.push("plex-verb");
EFFECTS.push("muff-fuzz");
EFFECTS.push("glooper");
EFFECTS.push("ladder-filter");
EFFECTS.push("stereo-harmonic-tremolo");
EFFECTS.push("ratchet");
EFFECTS.push("nonlinear-reverb");
EFFECTS.push("heliosphere-delay");
  EFFECTS.push("dynamic-bloom");
  EFFECTS.push("crystal-echoes");
  EFFECTS.push("crisscross-delay");
  EFFECTS.push("tesselator-delay");
EFFECTS.push("acoustic-simulator");
  EFFECTS.push("porta-box424");
  EFFECTS.push("prime-eleven-reverb");
  EFFECTS.push("reverse-reverb");
  EFFECTS.push("barber-pole-phaser");
  EFFECTS.push("fractal-custom-shifter");
  EFFECTS.push("prime-bbd-delay");
  EFFECTS.push("feedbacker");
EFFECTS.push("project-shimmer-verb");
EFFECTS.push("xr1-wow-flutter");
EFFECTS.push("mice-distortion");
EFFECTS.push("twelve-string-doubler");
EFFECTS.push("audio-driven-synth");
EFFECTS.push("tone-master-tube-bias-tremolo");
EFFECTS.push("spectral-reverb");
EFFECTS.push("chamber-reverb");
EFFECTS.push("greer-lightspeed");
EFFECTS.push("gate-expander");
EFFECTS.push("adaptive-noise-reducer");
EFFECTS.push("grunt-boost");
EFFECTS.push("treble-booster");
EFFECTS.push("dattorro-reverb");
EFFECTS.push("three-band-drive");
EFFECTS.push("reel-distorted");
EFFECTS.push("brit-viceroy");
EFFECTS.push("bass-attack-softener");
EFFECTS.push("pick-burst");
const EFFECTS_REQUIRING_MEMORY_REPORT_ON_ENABLE = new Set([
  "fractal-chromatic-harmonizer", "fractal-chromatic-pitch",
  "fractal-diatonic-harmonizer", "fractal-custom-shifter",
  "studio-pan-delay", "euclidean-delay", "synth-texture-reverb",
  "ladder-filter", "stereo-harmonic-tremolo", "ratchet",
  "nonlinear-reverb", "heliosphere-delay", "dynamic-bloom",
  "crystal-echoes", "crisscross-delay", "tesselator-delay",
  "acoustic-simulator", "porta-box424", "prime-eleven-reverb",
  "reverse-reverb", "barber-pole-phaser", "plex-verb",
  "project-shimmer-verb", "gate-expander", "adaptive-noise-reducer",
  "rock-box-dist", "rock-box-boost",
]);
const EFFECTS_REQUIRING_LAZY_PREPARATION = [
  112, 115, 123, 125, 126, 127, 129, 130, 131, 132, 133, 134,
  135, 136, 137, 138, 139, 146, 149, 150, 151, 152, 153, 154,
  155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165,
];
const EFFECT_PIPELINE_EFFECT_COUNT = 96;
const OUTPUT_LEVEL_INDEX = 94;
const PEAK_LIMITER_INDEX = 95;
const FOUR_OSC_GENERATOR_INDEX = EFFECTS.indexOf("four-osc-generator");
const MULTIBAND_COMPRESSOR_INDEX = EFFECTS.indexOf("multiband-compressor");
const MAX_BLOCK_FRAMES = 8192;
const MBC_PROFILE_PARAMETER_COUNT = 38;

function readMbcProfileBank(module) {
  const count = Number(module._tf_mbc_profile_count());
  if (!Number.isInteger(count) || count !== 8) {
    throw new Error(`Expected eight compiled MBC profiles; received ${count}.`);
  }
  const pointer = module._malloc(
    MBC_PROFILE_PARAMETER_COUNT * Float32Array.BYTES_PER_ELEMENT,
  );
  if (!pointer) throw new Error("Could not allocate the small MBC profile snapshot buffer.");
  try {
    const valuesOffset = pointer / Float32Array.BYTES_PER_ELEMENT;
    const profiles = [];
    for (let index = 0; index < count; index += 1) {
      const idPointer = module._tf_mbc_profile_id(index);
      const namePointer = module._tf_mbc_profile_name(index);
      if (!idPointer || !namePointer ||
          module._tf_mbc_profile_copy(
            index, pointer, MBC_PROFILE_PARAMETER_COUNT,
          ) !== MBC_PROFILE_PARAMETER_COUNT) {
        throw new Error(`Could not read MBC profile ${index}.`);
      }
      const values = Array.from(module.HEAPF32.subarray(
        valuesOffset, valuesOffset + MBC_PROFILE_PARAMETER_COUNT,
      ));
      if (values.length !== MBC_PROFILE_PARAMETER_COUNT ||
          values.some((value) => !Number.isFinite(value))) {
        throw new Error(`MBC profile ${index} contains invalid parameter data.`);
      }
      profiles.push({
        id: module.UTF8ToString(idPointer),
        name: module.UTF8ToString(namePointer),
        values,
      });
    }
    return profiles;
  } finally {
    module._free(pointer);
  }
}
const STATS_HEADER_WORDS = 2;
const STATS_RING_BLOCKS = 512;
const STATS_EFFECT_SLOTS = EFFECTS.length + 26;
const COMPRESSOR_GAIN_REDUCTION_READ_INTERVAL_BLOCKS = 16;
const METER_INPUT_PEAK = EFFECTS.length + 2;
const METER_INPUT_RMS = EFFECTS.length + 3;
const METER_OUTPUT_PEAK = EFFECTS.length + 4;
const METER_OUTPUT_RMS = EFFECTS.length + 5;
const METER_OUTPUT_CORRELATION = EFFECTS.length + 25;
const METER_FLAGS = EFFECTS.length + 6;
const METER_INPUT_INVALID = EFFECTS.length + 7;
const METER_OUTPUT_INVALID = EFFECTS.length + 8;
const TUNER_GENERATION = EFFECTS.length + 9;
const TUNER_NOTE = EFFECTS.length + 10;
const TUNER_VALID = EFFECTS.length + 11;
const TUNER_FREQUENCY = EFFECTS.length + 12;
const TUNER_CENTS = EFFECTS.length + 13;
const TUNER_CONFIDENCE = EFFECTS.length + 14;
const TUNER_TIME = EFFECTS.length + 15;
const XR1_GLOBAL_OUTPUT_EQ_TIME = EFFECTS.length + 16;
const COMPRESSOR_GAIN_REDUCTION_SLOT_BASE = EFFECTS.length + 17;
const COMPRESSOR_GAIN_REDUCTION_TIME = EFFECTS.length + 22;
const OUTPUT_DSP_TIME = EFFECTS.length + 23;
const NAM_PROCESS_TIME = EFFECTS.length + 24;
const COMPRESSOR_GAIN_REDUCTION_EFFECT_IDS = [5, 6, 23, 24, 45];
const MULTIBAND_COMPRESSOR_PARAMETER_IDS = [
  "low_mid_crossover_hz", "mid_high_crossover_hz", "crossover_slope",
  "auto_attack_release",
  ...["low", "mid", "high"].flatMap((band) => [
    `${band}_threshold_db`, `${band}_ratio`, `${band}_knee_db`,
    `${band}_attack_ms`, `${band}_release_ms`, `${band}_level_db`,
    `${band}_detector`, `${band}_muted`,
  ]),
  "output_level_db", "balance_percent", "bypass_mode", "cross_band_link",
  "low_band_audio_high_pass", "peak_maximize", "mix",
  "low_harmonic_mode", "mid_harmonic_mode", "high_harmonic_mode",
];
const MULTIBAND_COMPRESSOR_DEFAULT_VALUES = [
  250, 2500, 1, 0,
  -24, 2, 6, 10, 100, 0, 1, 0,
  -24, 2, 6, 10, 100, 0, 1, 0,
  -24, 2, 6, 10, 100, 0, 1, 0,
  0, 0, 0, 0, 0, 0, 1, 0, 0, 0,
];
const DEFAULT_OUTPUT_DSP_SETTINGS = {
  modulation: {
    enabled: false,
    type: "chorus",
    voices: {
      chorus: { rate_hz: 1, depth_percent: 35, level_percent: 35 },
      tremolo: { rate_hz: 4, depth_percent: 55, level_percent: 100 },
      phaser: { rate_hz: 0.6, depth_percent: 55, level_percent: 65 },
      flanger: { rate_hz: 0.25, depth_percent: 35, level_percent: 35 },
    },
  },
  delay: { enabled: false, time_ms: 320, feedback_percent: 25, mix_percent: 18 },
  reverb: {
    enabled: false,
    mode: "room",
    time_seconds: 1.5,
    predelay_ms: 12,
    color_percent: 40,
    mix_percent: 15,
  },
  spread: {
    enabled: false,
    offset_ms: 15,
    wobble_percent: 25,
    crossover_hz: 130,
    mix_percent: 100,
    wobble_enabled: true,
    crossover_enabled: true,
    diffuse_enabled: true,
  },
};

const NAM_POST_PROCESSING_KEYS = [
  "normalization_enabled", "normalization_trim_db", "amp_eq_enabled",
  "amp_eq_bass_db", "amp_eq_mid_db", "amp_eq_treble_db",
  "amp_eq_low_cut_enabled", "amp_eq_low_cut_hz",
  "amp_eq_high_cut_enabled", "amp_eq_high_cut_hz",
  "amp_eq_low_mid_hz", "amp_eq_low_mid_db", "amp_eq_low_mid_q",
  "amp_eq_presence_hz", "amp_eq_presence_db", "amp_eq_presence_q",
  "amp_eq_depth_db", "amp_eq_depth_hz",
];
const NAM_POST_PROCESSING_DEFAULTS = Object.freeze({
  normalization_enabled: false,
  normalization_trim_db: 0,
  amp_eq_enabled: false,
  amp_eq_bass_db: 0,
  amp_eq_mid_db: 0,
  amp_eq_treble_db: 0,
  amp_eq_low_cut_enabled: false,
  amp_eq_low_cut_hz: 80,
  amp_eq_high_cut_enabled: false,
  amp_eq_high_cut_hz: 8000,
  amp_eq_low_mid_hz: 250,
  amp_eq_low_mid_db: 0,
  amp_eq_low_mid_q: 1,
  amp_eq_presence_hz: 3000,
  amp_eq_presence_db: 0,
  amp_eq_presence_q: 1,
  amp_eq_depth_db: 0,
  amp_eq_depth_hz: 100,
});
const NAM_POST_PROCESSING_BOUNDS = Object.freeze({
  normalization_trim_db: [-24, 24],
  amp_eq_bass_db: [-12, 12],
  amp_eq_mid_db: [-12, 12],
  amp_eq_treble_db: [-12, 12],
  amp_eq_low_cut_hz: [20, 500],
  amp_eq_high_cut_hz: [2000, 20000],
  amp_eq_low_mid_hz: [80, 2000],
  amp_eq_low_mid_db: [-12, 12],
  amp_eq_low_mid_q: [0.3, 4],
  amp_eq_presence_hz: [400, 12000],
  amp_eq_presence_db: [-12, 12],
  amp_eq_presence_q: [0.3, 4],
  amp_eq_depth_db: [-6, 6],
  amp_eq_depth_hz: [40, 250],
});

function validNamPostProcessingSettings(value) {
  if (value === null || typeof value !== "object" || Array.isArray(value) ||
      Object.keys(value).length !== NAM_POST_PROCESSING_KEYS.length ||
      NAM_POST_PROCESSING_KEYS.some((key) =>
        !Object.prototype.hasOwnProperty.call(value, key))) return false;
  for (const key of NAM_POST_PROCESSING_KEYS) {
    const setting = value[key];
    if (typeof NAM_POST_PROCESSING_DEFAULTS[key] === "boolean") {
      if (typeof setting !== "boolean") return false;
      continue;
    }
    const bounds = NAM_POST_PROCESSING_BOUNDS[key];
    if (typeof setting !== "number" || !Number.isFinite(setting) ||
        setting < bounds[0] || setting > bounds[1]) return false;
  }
  return true;
}

function namPostProcessingValues(value, toneTiltGainDb) {
  return new Float32Array([
    value.normalization_enabled ? 1 : 0,
    value.normalization_trim_db,
    value.amp_eq_enabled ? 1 : 0,
    value.amp_eq_bass_db,
    value.amp_eq_mid_db,
    value.amp_eq_treble_db,
    value.amp_eq_low_cut_enabled ? 1 : 0,
    value.amp_eq_low_cut_hz,
    value.amp_eq_high_cut_enabled ? 1 : 0,
    value.amp_eq_high_cut_hz,
    value.amp_eq_low_mid_hz,
    value.amp_eq_low_mid_db,
    value.amp_eq_low_mid_q,
    value.amp_eq_presence_hz,
    value.amp_eq_presence_db,
    value.amp_eq_presence_q,
    value.amp_eq_depth_db,
    value.amp_eq_depth_hz,
    toneTiltGainDb,
  ]);
}

function equalNamPostProcessingSettings(left, right) {
  return NAM_POST_PROCESSING_KEYS.every((key) => left[key] === right[key]);
}

function configureMultiDelay(module, chain, parameters = {}) {
  const defaults = [
    { timeMs: 250, timeMode: 0, division: 4, feedback: 0, crossFeedback: 0, level: 1, pan: 0.1, chorusRateHz: 0.5, chorusDepthMs: 0, bandpassFrequencyHz: 1000, bandpassQ: 1, combTimeMs: 2, combFeedback: 0.5 },
    { timeMs: 375, timeMode: 0, division: 3, feedback: 0, crossFeedback: 0, level: 1, pan: 0.35, chorusRateHz: 0.5, chorusDepthMs: 0, bandpassFrequencyHz: 1000, bandpassQ: 1, combTimeMs: 2, combFeedback: 0.5 },
    { timeMs: 500, timeMode: 0, division: 2, feedback: 0, crossFeedback: 0, level: 1, pan: 0.65, chorusRateHz: 0.5, chorusDepthMs: 0, bandpassFrequencyHz: 1000, bandpassQ: 1, combTimeMs: 2, combFeedback: 0.5 },
    { timeMs: 750, timeMode: 0, division: 0, feedback: 0, crossFeedback: 0, level: 1, pan: 0.9, chorusRateHz: 0.5, chorusDepthMs: 0, bandpassFrequencyHz: 1000, bandpassQ: 1, combTimeMs: 2, combFeedback: 0.5 },
  ];
  const lines = Array.isArray(parameters.lines) ? parameters.lines : defaults;
  for (let index = 0; index < 4; index += 1) {
    const line = lines[index] || defaults[index];
    module._tf_chain_set_multi_delay_line(
      chain, index, Number(line.timeMs), Number(line.timeMode),
      Number(line.division), Number(line.feedback), Number(line.crossFeedback),
      Number(line.level), Number(line.pan),
    );
    module._tf_chain_set_multi_delay_chorus_lfo(
      chain, index, Number(line.chorusRateHz ?? 0.5),
      Number(line.chorusDepthMs ?? 0),
    );
  }
  const chorus = parameters.chorus || {};
  module._tf_chain_set_multi_delay_chorus_master(
    chain, Number(chorus.masterRateScale ?? 1),
    Number(chorus.masterDepthScale ?? 1),
  );
  module._tf_chain_set_multi_delay_global(
    chain, Number(parameters.tempoBpm ?? 120), Number(parameters.lowCutHz ?? 20),
    Number(parameters.highCutHz ?? 20000),
    Number(parameters.lowCutSlopeDbPerOctave ?? 6),
    Number(parameters.highCutSlopeDbPerOctave ?? 6),
    Number(parameters.inputGainDb ?? 0),
    Number(parameters.mix ?? 0.25), Number(parameters.levelDb ?? 0),
    Number(parameters.globalMixEnabled ?? 0),
    Number(parameters.globalMixOffset ?? 0),
    Number(parameters.killDry ?? 0),
  );
  module._tf_chain_set_multi_delay_input_select(
    chain, Number(parameters.inputSelect ?? 2),
  );
  module._tf_chain_set_multi_delay_topology(
    chain, Number(parameters.topology ?? 0),
    Number(parameters.seriesFeedback ?? 0),
    Number(parameters.seriesFeedbackSend ?? 3),
    Number(parameters.seriesFeedbackReturn ?? 0),
    Number(parameters.masterTime ?? 1),
    Number(parameters.masterFeedback ?? 1),
    Number(parameters.motorSpeed ?? 1),
  );
  const defaultTimeLfo = {
    waveform: 0, phaseDegrees: 90, rateHz: 0.5,
    tempoSync: 0, division: 4, depthMs: 0,
  };
  const timeLfo = Array.isArray(parameters.timeLfo) ? parameters.timeLfo : [];
  for (let index = 0; index < 2; index += 1) {
    const lfo = timeLfo[index] || defaultTimeLfo;
    module._tf_chain_set_multi_delay_time_lfo(
      chain, index, Number(lfo.waveform ?? 0), Number(lfo.phaseDegrees ?? 90),
      Number(lfo.rateHz ?? 0.5), Number(lfo.tempoSync ?? 0),
      Number(lfo.division ?? 4), Number(lfo.depthMs ?? 0),
    );
  }
  const ringMod = parameters.ringMod || {};
  const frequenciesHz = Array.isArray(ringMod.frequenciesHz)
    ? ringMod.frequenciesHz : [440, 440, 440, 440];
  const mixes = Array.isArray(ringMod.mixes)
    ? ringMod.mixes : [0, 0, 0, 0];
  module._tf_chain_set_multi_delay_ring_mod(
    chain,
    ...Array.from({ length: 4 }, (_, index) =>
      Number(frequenciesHz[index] ?? 440)),
    ...Array.from({ length: 4 }, (_, index) =>
      Number(mixes[index] ?? 0)),
    Number(ringMod.masterFrequencyScale ?? 1),
    Number(ringMod.masterMix ?? 0),
  );
  const bandpass = parameters.bandpass || {};
  const bandpassFrequenciesHz = Array.isArray(bandpass.frequenciesHz)
    ? bandpass.frequenciesHz : [1000, 1000, 1000, 1000];
  const bandpassQ = Array.isArray(bandpass.q)
    ? bandpass.q : [1, 1, 1, 1];
  module._tf_chain_set_multi_delay_bandpass(
    chain,
    ...Array.from({ length: 4 }, (_, index) =>
      Number(bandpassFrequenciesHz[index] ?? 1000)),
    ...Array.from({ length: 4 }, (_, index) =>
      Number(bandpassQ[index] ?? 1)),
    Number(bandpass.masterFrequencyScale ?? 1),
    Number(bandpass.masterQScale ?? 0),
  );
  const filterLfo = bandpass.lfo || {};
  module._tf_chain_set_multi_delay_filter_lfo(
    chain,
    Number(filterLfo.waveform ?? 0),
    Number(filterLfo.phaseDegrees ?? 90),
    Number(filterLfo.rateHz ?? 0.5),
    Number(filterLfo.tempoSync ?? 0),
    Number(filterLfo.division ?? 4),
    Number(filterLfo.depthOctaves ?? 0),
  );
  const comb = parameters.comb || {};
  const combTimesMs = Array.isArray(comb.timesMs)
    ? comb.timesMs : lines.map((line, index) =>
      Number(line?.combTimeMs ?? defaults[index].combTimeMs));
  const combFeedbacks = Array.isArray(comb.feedbacks)
    ? comb.feedbacks : lines.map((line, index) =>
      Number(line?.combFeedback ?? defaults[index].combFeedback));
  module._tf_chain_set_multi_delay_comb(
    chain,
    Number(comb.type ?? 0),
    ...Array.from({ length: 4 }, (_, index) =>
      Number(combTimesMs[index] ?? 2)),
    ...Array.from({ length: 4 }, (_, index) =>
      Number(combFeedbacks[index] ?? 0.5)),
    Number(comb.masterTimeScale ?? 1),
    Number(comb.masterDepth ?? 0),
  );
  const ducker = parameters.ducker || {};
  module._tf_chain_set_multi_delay_ducker(
    chain,
    Number(ducker.thresholdDb ?? -30),
    Number(ducker.attenuationDb ?? 0),
    Number(ducker.releaseMs ?? 250),
  );
  const diffusor = parameters.diffusorOutput || {};
  const diffusorFrequenciesHz = Array.isArray(diffusor.frequenciesHz)
    ? diffusor.frequenciesHz : [1000, 1000];
  const diffusorQ = Array.isArray(diffusor.q) ? diffusor.q : [0, 0];
  module._tf_chain_set_multi_delay_diffusor_filters(
    chain,
    Number(diffusorFrequenciesHz[0] ?? 1000),
    Number(diffusorFrequenciesHz[1] ?? 1000),
    Number(diffusorQ[0] ?? 0),
    Number(diffusorQ[1] ?? 0),
    Number(diffusor.masterFrequencyScale ?? 1),
    Number(diffusor.masterQScale ?? 1),
    Number(diffusor.stereoSpread ?? 0),
  );
  const diffusorFilterLfo = diffusor.lfo || {};
  module._tf_chain_set_multi_delay_diffusor_filter_lfo(
    chain,
    Number(diffusorFilterLfo.waveform ?? 0),
    Number(diffusorFilterLfo.phaseDegrees ?? 90),
    Number(diffusorFilterLfo.rateHz ?? 0.5),
    Number(diffusorFilterLfo.tempoSync ?? 0),
    Number(diffusorFilterLfo.division ?? 4),
    Number(diffusorFilterLfo.depthOctaves ?? 0),
  );
  const diffusorEnvelope = diffusor.envelope || {};
  module._tf_chain_set_multi_delay_diffusor_envelope(
    chain,
    Number(diffusorEnvelope.enabled ?? 0),
    Number(diffusorEnvelope.thresholdDb ?? -70),
    Number(diffusorEnvelope.attackMs ?? 400),
    Number(diffusorEnvelope.releaseMs ?? 15),
  );
  const echoDrive = parameters.echoDrive || {};
  module._tf_chain_set_multi_delay_echo_drive(
    chain, Number(echoDrive.enabled ?? 0), Number(echoDrive.driveDb ?? 6),
  );
}

function configurePrimeBbdDelay(module, chain, parameters = [0, 350, 0.35, 0.25]) {
  const values = Array.isArray(parameters) && parameters.length === 4
    ? parameters
    : [0, 350, 0.35, 0.25];
  module._tf_chain_set_prime_bbd_delay(
    chain, Number(values[0]), Number(values[1]),
    Number(values[2]), Number(values[3]),
  );
}

function configureFeedbacker(
  module, chain,
  parameters = [1, 0.18, 35, 750, 0, 0.85, -54, -32, 12, 0],
) {
  const defaults = [1, 0.18, 35, 750, 0, 0.85, -54, -32, 12, 0];
  const values = Array.isArray(parameters) && parameters.length === defaults.length
    ? parameters
    : defaults;
  module._tf_chain_set_feedbacker(chain, ...values.map(Number));
}

function configurePrimeGlobalEq(module, chain, parameters = {}) {
  const defaultBands = [
    { frequencyHz: 90, gainDb: 0, quality: 1 },
    { frequencyHz: 350, gainDb: 0, quality: 1 },
    { frequencyHz: 2500, gainDb: 0, quality: 1 },
    { frequencyHz: 8000, gainDb: 0, quality: 1 },
  ];
  const configureBus = (busIndex, key) => {
    const bus = parameters[key] || {};
    const bands = defaultBands.map((defaults, index) => {
      const band = bus.bands?.[index] || {};
      return [
        Number(band.frequencyHz ?? defaults.frequencyHz),
        Number(band.gainDb ?? defaults.gainDb),
        Number(band.quality ?? defaults.quality),
      ];
    });
    module._tf_chain_set_prime_global_eq_bus(
      chain, busIndex, bus.eqOn ? 1 : 0, Number(bus.levelDb ?? 0),
      Number(bus.lowBandMode ?? 0), Number(bus.highBandMode ?? 0),
      ...bands[0], ...bands[1], ...bands[2], ...bands[3],
    );
  };
  configureBus(0, "xlr");
  configureBus(1, "quarterInch");
  module._tf_chain_set_prime_global_eq_output_bus(
    chain, parameters.browserProfile === "xlr" ? 0 : 1,
  );
}

function configurePlexDelay(module, chain, parameters = {}) {
  const defaults = [
    [45, 0, 9, 1, -0.85], [70, 0, 8, 1, -0.6],
    [110, 0, 7, 1, -0.35], [150, 0, 6, 1, -0.1],
    [220, 0, 4, 1, 0.1], [300, 0, 3, 1, 0.35],
    [450, 0, 2, 1, 0.6], [600, 0, 0, 1, 0.85],
  ];
  const lines = Array.isArray(parameters.lines) && parameters.lines.length === 8
    ? parameters.lines : defaults.map(([timeMs, timeMode, division, level, pan]) =>
      ({ timeMs, timeMode, division, level, pan }));
  module._tf_chain_set_plex_delay_global(
    chain, parameters.activeLines ?? 8, parameters.tempoBpm ?? 120,
    parameters.masterTime ?? 1, parameters.masterLevel ?? 1,
    parameters.masterPan ?? 1, parameters.decaySeconds ?? 3,
    parameters.diffusion ?? 0.5, parameters.lowCutHz ?? 20,
    parameters.highCutHz ?? 20000, parameters.preDelayMs ?? 0,
    parameters.stackMode ?? 0, parameters.inputGainDb ?? 0,
    parameters.mix ?? 0.25, parameters.levelDb ?? 0,
    parameters.balance ?? 0, parameters.inputSelect ?? 0,
    parameters.inputDiffusionMix ?? 0,
    parameters.inputDiffusionTimeMs ?? 10,
    parameters.killDry ? 1 : 0,
    Number(parameters.globalMixEnabled ?? false),
    Number(parameters.globalMixOffsetPercentagePoints ?? 0),
    Number(parameters.bypassMode ?? 1),
  );
  module._tf_chain_set_plex_delay_advanced(
    chain, Number(parameters.wetFilterType ?? 0),
    Number(parameters.wetFilterFrequencyHz ?? 2000),
    Number(parameters.wetFilterQ ?? 0.707),
    Number(parameters.wetFilterGainDb ?? 0),
    Number(parameters.filterLfoEnabled ?? false),
    Number(parameters.filterLfoType ?? 0),
    Number(parameters.filterLfoRateHz ?? 0.5),
    Number(parameters.filterModFrequencyHz ?? 2000),
    Number(parameters.envelopeEnabled ?? false),
    Number(parameters.envelopeThresholdDb ?? -70),
    Number(parameters.envelopeAttackMs ?? 400),
    Number(parameters.envelopeReleaseMs ?? 15),
    Number(parameters.duckerAttenuationDb ?? 0),
    Number(parameters.duckerThresholdDb ?? -30),
    Number(parameters.duckerReleaseMs ?? 200),
    Number(parameters.stereoSpread ?? 1),
    Number(parameters.delayLfoEnabled ?? false),
    Number(parameters.delayLfoRateHz ?? 0.5),
    Number(parameters.delayLfoDepthMs ?? 0),
    Number(parameters.delayLfoTempoSync ?? false),
    Number(parameters.delayLfoDivision ?? 4),
  );
  module._tf_chain_set_plex_shift(
    chain, Number(parameters.pitchShiftEnabled ?? false),
    Number(parameters.masterPitch ?? 1),
    Number(parameters.masterDetune ?? 1),
    Number(parameters.pitchDirection ?? 0),
    Number(parameters.pitchGranuleLengthMs ?? 5.333),
  );
  lines.forEach((line, index) => {
    module._tf_chain_set_plex_delay_line(
      chain, index, Number(line.timeMs), Number(line.timeMode),
      Number(line.division), Number(line.level), Number(line.pan),
    );
    module._tf_chain_set_plex_shift_line(
      chain, index, Number(line.pitchShiftSemitones ?? 0),
      Number(line.pitchDetuneCents ?? 0),
    );
  });
}

const wasmModulePromise = createWasmModule({ noInitialRun: true });

const timerResolutionEstimateMs = (() => {
  if (!globalThis.performance || typeof globalThis.performance.now !== "function") {
    return Number.POSITIVE_INFINITY;
  }
  let previous = globalThis.performance.now();
  let minimumStep = Number.POSITIVE_INFINITY;
  let observedSteps = 0;
  for (let attempt = 0; attempt < 4096 && observedSteps < 32; attempt += 1) {
    const current = globalThis.performance.now();
    if (current > previous) {
      minimumStep = Math.min(minimumStep, current - previous);
      previous = current;
      observedSteps += 1;
    }
  }
  return minimumStep;
})();
const hasHighResolutionTimer = timerResolutionEstimateMs < 0.5;
const highResolutionNow = hasHighResolutionTimer
  ? globalThis.performance.now.bind(globalThis.performance)
  : Date.now;

function nowMs() {
  return highResolutionNow();
}

function configureOutputDsp(module, chain, settings = DEFAULT_OUTPUT_DSP_SETTINGS) {
  const modulation = settings?.modulation || DEFAULT_OUTPUT_DSP_SETTINGS.modulation;
  const voices = modulation.voices || {};
  const chorus = voices.chorus || { rate_hz: 1, depth_percent: 35, level_percent: 35 };
  const tremolo = voices.tremolo || { rate_hz: 4, depth_percent: 55, level_percent: 100 };
  const phaser = voices.phaser || { rate_hz: 0.6, depth_percent: 55, level_percent: 65 };
  const flanger = voices.flanger || { rate_hz: 0.25, depth_percent: 35, level_percent: 35 };
  const delay = settings?.delay || DEFAULT_OUTPUT_DSP_SETTINGS.delay;
  const reverb = settings?.reverb || DEFAULT_OUTPUT_DSP_SETTINGS.reverb;
  const spread = settings?.spread || DEFAULT_OUTPUT_DSP_SETTINGS.spread;
  const type = ["chorus", "tremolo", "phaser", "flanger"].indexOf(modulation.type);
  const reverbMode = ["room", "plate", "large", "spring"].indexOf(reverb.mode);
  if (type < 0 || reverbMode < 0) return 0;
  return module._tf_chain_set_output_dsp(
    chain,
    modulation.enabled ? 1 : 0,
    type,
    Number(chorus.rate_hz), Number(chorus.depth_percent), Number(chorus.level_percent),
    Number(tremolo.rate_hz), Number(tremolo.depth_percent), Number(tremolo.level_percent),
    Number(phaser.rate_hz), Number(phaser.depth_percent), Number(phaser.level_percent),
    Number(flanger.rate_hz), Number(flanger.depth_percent), Number(flanger.level_percent),
    delay.enabled ? 1 : 0,
    Number(delay.time_ms ?? 320),
    Number(delay.feedback_percent ?? 25),
    Number(delay.mix_percent ?? 18),
    reverb.enabled ? 1 : 0,
    reverbMode,
    Number(reverb.time_seconds ?? 1.5),
    Number(reverb.predelay_ms ?? 12),
    Number(reverb.color_percent ?? 40),
    Number(reverb.mix_percent ?? 15),
    spread.enabled ? 1 : 0,
    Number(spread.offset_ms ?? 15),
    Number(spread.wobble_percent ?? 25),
    Number(spread.crossover_hz ?? 130),
    Number(spread.mix_percent ?? 100),
    spread.wobble_enabled ? 1 : 0,
    spread.crossover_enabled ? 1 : 0,
    spread.diffuse_enabled ? 1 : 0,
  );
}

function validOutputDspSettings(settings, channels) {
  const exactKeys = (record, keys) => record !== null &&
    typeof record === "object" && !Array.isArray(record) &&
    Object.keys(record).length === keys.length &&
    keys.every((key) => Object.prototype.hasOwnProperty.call(record, key));
  if (!exactKeys(settings, ["modulation", "delay", "reverb", "spread"]) ||
      !exactKeys(settings.modulation, ["enabled", "type", "voices"]) ||
      !exactKeys(settings.modulation.voices, ["chorus", "tremolo", "phaser", "flanger"]) ||
      !exactKeys(settings.delay, ["enabled", "time_ms", "feedback_percent", "mix_percent"]) ||
      !exactKeys(settings.reverb, ["enabled", "mode", "time_seconds", "predelay_ms", "color_percent", "mix_percent"]) ||
      !exactKeys(settings.spread, ["enabled", "offset_ms", "wobble_percent", "crossover_hz", "mix_percent", "wobble_enabled", "crossover_enabled", "diffuse_enabled"])) {
    return false;
  }
  const modulation = settings.modulation;
  if (typeof modulation.enabled !== "boolean" ||
      !["chorus", "tremolo", "phaser", "flanger"].includes(modulation.type)) {
    return false;
  }
  for (const type of ["chorus", "tremolo", "phaser", "flanger"]) {
    const voice = modulation.voices[type];
    if (!exactKeys(voice, ["rate_hz", "depth_percent", "level_percent"]) ||
        typeof voice.rate_hz !== "number" || !Number.isFinite(voice.rate_hz) ||
        voice.rate_hz < 0.05 || voice.rate_hz > 10 ||
        typeof voice.depth_percent !== "number" || !Number.isFinite(voice.depth_percent) ||
        voice.depth_percent < 0 || voice.depth_percent > 100 ||
        typeof voice.level_percent !== "number" || !Number.isFinite(voice.level_percent) ||
        voice.level_percent < 0 || voice.level_percent > 100) return false;
  }
  const delay = settings.delay;
  const validDelay = typeof delay.enabled === "boolean" &&
    typeof delay.time_ms === "number" && Number.isFinite(delay.time_ms) &&
    delay.time_ms >= 1 && delay.time_ms <= 2000 &&
    typeof delay.feedback_percent === "number" &&
    Number.isFinite(delay.feedback_percent) &&
    delay.feedback_percent >= 0 && delay.feedback_percent <= 95 &&
    typeof delay.mix_percent === "number" && Number.isFinite(delay.mix_percent) &&
    delay.mix_percent >= 0 && delay.mix_percent <= 100;
  const reverb = settings.reverb;
  const spread = settings.spread;
  return validDelay && typeof reverb.enabled === "boolean" &&
    ["room", "plate", "large", "spring"].includes(reverb.mode) &&
    typeof reverb.time_seconds === "number" && Number.isFinite(reverb.time_seconds) &&
    reverb.time_seconds >= 0.2 && reverb.time_seconds <= 10 &&
    typeof reverb.predelay_ms === "number" && Number.isFinite(reverb.predelay_ms) &&
    reverb.predelay_ms >= 0 && reverb.predelay_ms <= 100 &&
    typeof reverb.color_percent === "number" && Number.isFinite(reverb.color_percent) &&
    reverb.color_percent >= 0 && reverb.color_percent <= 100 &&
    typeof reverb.mix_percent === "number" && Number.isFinite(reverb.mix_percent) &&
    reverb.mix_percent >= 0 && reverb.mix_percent <= 100 &&
    typeof spread.enabled === "boolean" &&
    typeof spread.offset_ms === "number" && Number.isFinite(spread.offset_ms) &&
    spread.offset_ms >= -24 && spread.offset_ms <= 24 &&
    typeof spread.wobble_percent === "number" &&
    Number.isFinite(spread.wobble_percent) &&
    spread.wobble_percent >= 0 && spread.wobble_percent <= 100 &&
    typeof spread.crossover_hz === "number" &&
    Number.isFinite(spread.crossover_hz) &&
    spread.crossover_hz >= 32.5 && spread.crossover_hz <= 520 &&
    typeof spread.mix_percent === "number" &&
    Number.isFinite(spread.mix_percent) &&
    spread.mix_percent >= 0 && spread.mix_percent <= 100 &&
    typeof spread.wobble_enabled === "boolean" &&
    typeof spread.crossover_enabled === "boolean" &&
    typeof spread.diffuse_enabled === "boolean" &&
    (!spread.enabled || channels === 2);
}

const MONO_GUITAR_SYNTH_WAVEFORMS = [
  "sine", "triangle", "sawtooth", "square", "pwm", "organ", "fm-keys", "fm-bass", "fm-bell", "fm-four-operator",
];
const MONO_GUITAR_SYNTH_FM_ALGORITHMS = Array.from(
  { length: 12 }, (_, index) => `routing-${index + 1}`,
);
const MONO_GUITAR_SYNTH_DIVISIONS = [
  "free", "whole", "half", "dotted-half", "quarter", "dotted-quarter",
  "quarter-triplet", "eighth", "dotted-eighth", "eighth-triplet",
  "sixteenth", "dotted-sixteenth", "sixteenth-triplet", "thirty-second",
];
const MONO_GUITAR_SYNTH_STEP_IDS = Array.from({ length: 16 }, (_, index) =>
  `arp_step_${index + 1}_semitones`);
const MONO_GUITAR_SYNTH_PARAMETER_KEYS = [
  "waveform", "mix", "level", "gate_threshold_db", "attack_ms",
  "release_ms", "portamento_ms", "arpeggiator_enabled", "arpeggiator_steps",
  "arpeggiator_division", "arpeggiator_tempo_bpm", "arpeggiator_gate_percent",
  "arpeggiator_release_ms", "arpeggiator_free_step_ms",
  ...MONO_GUITAR_SYNTH_STEP_IDS,
];
const MONO_GUITAR_SYNTH_V3_PARAMETER_KEYS = [
  ...MONO_GUITAR_SYNTH_PARAMETER_KEYS,
  "fm_algorithm", "fm_index",
  ...Array.from({ length: 4 }, (_, index) => `fm_op${index + 1}_ratio`),
  ...Array.from({ length: 4 }, (_, index) => `fm_op${index + 1}_level`),
  ...Array.from({ length: 4 }, (_, index) => `fm_op${index + 1}_feedback`),
];
const MONO_GUITAR_SYNTH_PARAMETER_RANGES = [
  ["mix", 0, 1], ["level", 0, 2],
  ["gate_threshold_db", -90, 0], ["attack_ms", 0, 2000],
  ["release_ms", 0, 5000], ["portamento_ms", 0, 250],
  ["arpeggiator_steps", 1, 16],
  ["arpeggiator_tempo_bpm", 30, 300],
  ["arpeggiator_gate_percent", 5, 100],
  ["arpeggiator_release_ms", 1, 100],
  ["arpeggiator_free_step_ms", 10, 2000],
  ...MONO_GUITAR_SYNTH_STEP_IDS.map((id) => [id, -24, 24]),
];
const MONO_GUITAR_SYNTH_V3_PARAMETER_RANGES = [
  ...MONO_GUITAR_SYNTH_PARAMETER_RANGES,
  ["fm_index", 0, 4],
  ...Array.from({ length: 4 }, (_, index) => {
    const operator = index + 1;
    return [
      [`fm_op${operator}_ratio`, 0.25, 8],
      [`fm_op${operator}_level`, 0, 1],
      [`fm_op${operator}_feedback`, 0, 0.75],
    ];
  }).flat(),
];

function monoGuitarSynthValuesFromPresetParameters(parameters) {
  const versionThree = parameters !== null && typeof parameters === "object" &&
    !Array.isArray(parameters) &&
    Object.keys(parameters).length === MONO_GUITAR_SYNTH_V3_PARAMETER_KEYS.length;
  const keys = versionThree
    ? MONO_GUITAR_SYNTH_V3_PARAMETER_KEYS : MONO_GUITAR_SYNTH_PARAMETER_KEYS;
  const waveforms = versionThree
    ? MONO_GUITAR_SYNTH_WAVEFORMS : MONO_GUITAR_SYNTH_WAVEFORMS.slice(0, 9);
  if (parameters === null || typeof parameters !== "object" ||
      Array.isArray(parameters) ||
      Object.keys(parameters).length !== keys.length ||
      keys.some((key) =>
        !Object.prototype.hasOwnProperty.call(parameters, key)) ||
      !waveforms.includes(parameters.waveform) ||
      typeof parameters.arpeggiator_enabled !== "boolean" ||
      !MONO_GUITAR_SYNTH_DIVISIONS.includes(parameters.arpeggiator_division) ||
      (versionThree && !MONO_GUITAR_SYNTH_FM_ALGORITHMS.includes(
        parameters.fm_algorithm,
      )) ||
      !(versionThree
        ? MONO_GUITAR_SYNTH_V3_PARAMETER_RANGES
        : MONO_GUITAR_SYNTH_PARAMETER_RANGES).every(([key, minimum, maximum]) => {
        const value = parameters[key];
        return typeof value === "number" && Number.isFinite(value) &&
          value >= minimum && value <= maximum &&
          ((key !== "arpeggiator_steps" &&
            !MONO_GUITAR_SYNTH_STEP_IDS.includes(key)) ||
           Number.isInteger(value));
      })) {
    return null;
  }
  const values = [
    MONO_GUITAR_SYNTH_WAVEFORMS.indexOf(parameters.waveform),
    parameters.mix,
    parameters.level,
    parameters.gate_threshold_db,
    parameters.attack_ms,
    parameters.release_ms,
    parameters.portamento_ms,
    Number(parameters.arpeggiator_enabled),
    parameters.arpeggiator_steps,
    MONO_GUITAR_SYNTH_DIVISIONS.indexOf(parameters.arpeggiator_division),
    parameters.arpeggiator_tempo_bpm,
    parameters.arpeggiator_gate_percent,
    parameters.arpeggiator_release_ms,
    parameters.arpeggiator_free_step_ms,
    ...MONO_GUITAR_SYNTH_STEP_IDS.map((key) => parameters[key]),
  ];
  return versionThree
    ? [
      ...values,
      MONO_GUITAR_SYNTH_FM_ALGORITHMS.indexOf(parameters.fm_algorithm),
      parameters.fm_index,
      ...Array.from({ length: 4 }, (_, index) =>
        parameters[`fm_op${index + 1}_ratio`]),
      ...Array.from({ length: 4 }, (_, index) =>
        parameters[`fm_op${index + 1}_level`]),
      ...Array.from({ length: 4 }, (_, index) =>
        parameters[`fm_op${index + 1}_feedback`]),
    ]
    : [...values, 0, 1, 1, 2, 3, 4, 1, 0.75, 0.5, 0.25, 0, 0, 0, 0];
}

class TabletFxProcessor extends AudioWorkletProcessor {
  constructor(options) {
    super();
    const config = options.processorOptions || {};
    this.channels = Math.max(1, Math.min(2, config.channels || 1));
    this.active = false;
    this.ready = false;
    this.disposed = false;
    this.chain = 0;
    this.module = null;
    const initialPresetProcessOrder = buildPresetProcessOrder(
      config.presetStageOrder ?? [], EFFECTS.length,
      EFFECT_PIPELINE_EFFECT_COUNT, FOUR_OSC_GENERATOR_INDEX,
    );
    this.rigOrder = config.rigOrder ?? (initialPresetProcessOrder ?
      activeRigSignalOrder(config.presetStageOrder ?? []) : []);
    const sessionOrder = rigProcessOrder(this.rigOrder);
    this.rigMove = null;
    this.moveDry = new Float32Array(256 * this.channels);
    this.presetStageOrderValid = initialPresetProcessOrder !== null && sessionOrder !== null;
    this.presetStageOrder = initialPresetProcessOrder?.stageOrder ?? [];
    this.pipelineProcessOrder = sessionOrder?.pipelineOrder ?? [];
    this.extraProcessOrder = sessionOrder?.extraOrder ?? [];
    this.namSlots = Array.from({ length: 2 }, () => ({
      loaded: false,
      enabled: false,
      modelQuality: "full",
      slimmableQualityApplied: false,
      inputCompensationDb: 0,
      toneTiltGainDb: 0,
      postProcessing: { ...NAM_POST_PROCESSING_DEFAULTS },
    }));
    this.pendingLooperLayerImport = null;
    this.pendingLooperSlotImport = null;
    this.completedLooperSlotImport = null;
    this.inputIndex = 0;
    this.workIndex = 0;
    this.outputIndex = 0;
    this.bassRackProducer = null;
    this.stats = config.statsBuffer ? new Int32Array(config.statsBuffer) : null;
    this.statsFloats = config.statsBuffer ? new Float32Array(config.statsBuffer) : null;
    this.capture = config.captureBuffer ? new Float32Array(config.captureBuffer) : null;
    this.captureControl = config.captureControl ? new Int32Array(config.captureControl) : null;
    this.captureInput = config.captureInputBuffer
      ? new Float32Array(config.captureInputBuffer) : null;
    this.captureInputControl = config.captureInputControl
      ? new Int32Array(config.captureInputControl) : null;
    this.captureOffset = 0;
    this.captureInputOffset = 0;
    this.captureComplete = false;
    this.captureInputComplete = false;
    this.captureStartOnInput = false;
    this.captureStarted = true;
    this.resetChainAtCaptureStart = false;
    this.sessionRecorderControl = null;
    this.sessionRecorderSamples = null;
    this.sessionRecorderActive = false;
    this.sessionRecorderPendingBlock = {
      active: false,
      writeFrame: 0,
      capturedFrames: 0,
      wantedFrames: 0,
      storedFrames: 0,
      maxFrames: 0,
      channels: 0,
      dryChannels: 0,
      capacityFrames: 0,
    };
    this.primeRigWidthPercent = Number(config.primeRigWidthPercent ?? 100);
    this.threeBandDriveCabinetIRTapCount = 0;
    this.threeBandDriveCabinetIREnabled = false;
    this.outputDspSettings = config.parameters?.outputDsp ||
      DEFAULT_OUTPUT_DSP_SETTINGS;
    this.multibandCompressorValues =
      MULTIBAND_COMPRESSOR_DEFAULT_VALUES.slice();
    this.testScheduledEffectEnable = null;
    this.tunerGeneration = 0;
    this.tunerReading = { valid: false, midiNote: -1, frequencyHz: 0, cents: 0, confidence: 0 };
    this.enabled = config.enabled || Array.from(
      { length: EFFECTS.length }, (_, index) => [0, 1, 6, OUTPUT_LEVEL_INDEX,
        PEAK_LIMITER_INDEX].includes(index),
    );
    this.sceneRollbackEnabled = new Uint8Array(EFFECTS.length);
    this.phaseInvert = config.phaseInvert
      ? Uint8Array.from(config.phaseInvert, (value) => value ? 1 : 0)
      : new Uint8Array(EFFECTS.length);
    const requestedBlockMix = config.blockMixPercentages;
    this.blockMixPercentages = (Array.isArray(requestedBlockMix) ||
        ArrayBuffer.isView(requestedBlockMix)) &&
        requestedBlockMix.length === EFFECTS.length
      ? Uint8Array.from(requestedBlockMix, (value) => {
        const percent = Number(value);
        return Number.isFinite(percent)
          ? Math.max(0, Math.min(100, Math.round(percent)))
          : 100;
      })
      : new Uint8Array(EFFECTS.length).fill(100);
    this.initialMix = Number.isFinite(config.mix) ? config.mix : 1;

    this.port.onmessage = (event) => this.onMessage(event.data);
    wasmModulePromise.then((module) => {
      if (this.disposed) return;
      this.module = module;
      if (!this.presetStageOrderValid) {
        this.port.postMessage({
          type: "error",
          message: "The browser preset stage order is invalid for this audio chain.",
        });
        return;
      }
      this.chain = module._tf_chain_create(sampleRate, this.channels, MAX_BLOCK_FRAMES);
      if (!this.chain) {
        this.port.postMessage({ type: "error", message: "Could not allocate the audio chain." });
        return;
      }
      if (module._tf_chain_set_prime_rig_width(
        this.chain, this.primeRigWidthPercent,
      ) !== 1) {
        this.port.postMessage({
          type: "error", message: "WASM rejected the project Rig Width setting.",
        });
        return;
      }
      const chainEffectCount = module._tf_chain_effect_count(this.chain);
      if (chainEffectCount !== EFFECTS.length) {
        this.port.postMessage({
          type: "error",
          message: `The WASM chain exposes ${chainEffectCount} effect slots; the picker defines ${EFFECTS.length}.`,
        });
        return;
      }
      const channelConversionTest = module._tf_channel_conversion_self_test();
      if (channelConversionTest !== 0) {
        this.port.postMessage({
          type: "error",
          message: `WASM channel conversion self-test failed (${channelConversionTest}).`,
        });
        return;
      }
      const parallelRoutingTest = module._tf_parallel_mixer_self_test();
      if (parallelRoutingTest !== 0) {
        this.port.postMessage({
          type: "error",
          message: `WASM parallel routing self-test failed (${parallelRoutingTest}).`,
        });
        return;
      }
      const indexCapacitySelfTest =
        module._tf_chain_index_capacity_self_test(this.chain);
      if (indexCapacitySelfTest !== 0) {
        this.port.postMessage({
          type: "error",
          message: `WASM effect-index capacity self-test failed (${indexCapacitySelfTest}).`,
        });
        return;
      }
      const primeRigWidthSelfTest =
        module._tf_chain_prime_rig_width_self_test(this.chain);
      if (primeRigWidthSelfTest !== 0) {
        this.port.postMessage({
          type: "error",
          message: `WASM Prime Rig Width self-test failed (${primeRigWidthSelfTest}).`,
        });
        return;
      }
      const cabinetIrCoefficients = config.threeBandDriveCabinetIR;
      const cabinetIrEnabled = config.threeBandDriveCabinetIREnabled ??
        (cabinetIrCoefficients !== null && cabinetIrCoefficients !== undefined);
      if (typeof cabinetIrEnabled !== "boolean" ||
          (cabinetIrEnabled &&
           (cabinetIrCoefficients === null ||
            cabinetIrCoefficients === undefined))) {
        throw new Error("Three-Band Drive cabinet FIR enable state does not match its stored taps.");
      }
      if (cabinetIrCoefficients !== null && cabinetIrCoefficients !== undefined) {
        if (!(cabinetIrCoefficients instanceof Float32Array) ||
            cabinetIrCoefficients.length < 1 ||
            cabinetIrCoefficients.length > 512) {
          throw new Error("Three-Band Drive cabinet IR must contain 1–512 Float32 taps.");
        }
        const byteLength = cabinetIrCoefficients.byteLength;
        const pointer = module._malloc(byteLength);
        if (!pointer) {
          throw new Error("WASM could not allocate temporary memory for the cabinet IR.");
        }
        try {
          module.HEAPF32.set(cabinetIrCoefficients, pointer >>> 2);
          const accepted = module._tf_chain_set_three_band_drive_custom_cabinet_ir(
            this.chain, pointer, cabinetIrCoefficients.length,
          );
          if (accepted !== 1) {
            throw new Error("Three-Band Drive rejected this cabinet IR; the 180 Hz group-delay check or supported coefficient bounds failed.");
          }
          this.threeBandDriveCabinetIRTapCount = cabinetIrCoefficients.length;
        } finally {
          module._free(pointer);
        }
        if (!cabinetIrEnabled &&
            module._tf_chain_set_three_band_drive_custom_cabinet_ir_enabled(
              this.chain, 0,
            ) !== 1) {
          throw new Error("Three-Band Drive could not preserve the preset's disabled FIR state.");
        }
      }
      this.threeBandDriveCabinetIREnabled = cabinetIrEnabled;
      this.inputIndex = module._tf_chain_input_buffer(this.chain) >>> 2;
      this.workIndex = module._tf_chain_work_buffer(this.chain) >>> 2;
      this.outputIndex = module._tf_chain_output_buffer(this.chain) >>> 2;
      for (let i = 0; i < EFFECTS.length; i += 1) {
        // Tremolo reads Start Phase on the rising enable edge.
        if (i !== BROWSER_PRESET_EFFECT_INDEX.tremolo)
          module._tf_chain_set_enabled(this.chain, i, this.enabled[i] ? 1 : 0);
        if (!module._tf_chain_set_block_mix_percent(
          this.chain, i, this.blockMixPercentages[i],
        )) {
          this.port.postMessage({ type: "block-mix-error", index: i });
        }
        if (this.phaseInvert[i] &&
            !module._tf_chain_set_phase_invert(this.chain, i, 1)) {
          this.port.postMessage({ type: "phase-invert-error", index: i });
        }
      }
      module._tf_chain_set_mix(this.chain, this.initialMix);
      const parameters = config.parameters || {};
      if (module._tf_chain_set_lfo1_rate_hz(
        this.chain, Number(parameters.lfo1RateHz ?? 0.8),
      ) !== 1) {
        throw new Error("WASM rejected the shared LFO1 rate.");
      }
      module._tf_chain_set_global_bypass(this.chain, config.globalBypass ? 1 : 0);
      module._tf_chain_set_input_mute(this.chain, config.inputMuted ? 1 : 0);
      module._tf_chain_set_panic_mute(this.chain, config.panicMuted ? 1 : 0);
      module._tf_chain_set_tuner_reference(this.chain, config.tunerReferenceHz ?? 440);
      module._tf_chain_set_tuner_muted(this.chain, config.tunerMuted ? 1 : 0);
      module._tf_chain_set_input_gain(this.chain, parameters.inputGainDb ?? 0);
      module._tf_chain_set_output_gain(this.chain, parameters.outputGainDb ?? 0);
      const inputGateThresholdDb = Number(parameters.inputGateThresholdDb ?? -62);
      if (module._tf_chain_set_input_gate_threshold_db(
        this.chain, inputGateThresholdDb,
      ) !== 1 || module._tf_chain_set_input_gate_enabled(
        this.chain, parameters.inputGateEnabled ? 1 : 0,
      ) !== 1) {
        throw new Error("WASM rejected the global input-gate settings.");
      }
      const cabinetIrFilters = parameters.cabinetIrFilters || [0, 80, 0, 12000];
      module._tf_chain_set_cabinet_ir_filters(
        this.chain,
        Number(cabinetIrFilters[0]) ? 1 : 0,
        Number(cabinetIrFilters[1] ?? 80),
        Number(cabinetIrFilters[2]) ? 1 : 0,
        Number(cabinetIrFilters[3] ?? 12000),
      );
      configurePrimeGlobalEq(module, this.chain, parameters.primeGlobalEq || {});
      const compressor = parameters.compressor || [-18, 3, 6, 8, 100, 0, 1];
      module._tf_chain_set_compressor(this.chain, ...compressor);
      module._tf_chain_set_compressor_sidechain_source(
        this.chain, Number(parameters.compressorSidechainSource ?? 0) | 0,
      );
      const opticalCompressor = parameters.opticalCompressor || [-24, 3, 6, 10, 80, 600, 10, 0];
      module._tf_chain_set_optical_compressor(this.chain, ...opticalCompressor);
      module._tf_chain_set_optical_compressor_sidechain_source(
        this.chain, Number(parameters.opticalCompressorSidechainSource ?? 0) | 0,
      );
      module._tf_chain_set_fet_compressor_sidechain_source(
        this.chain, Number(parameters.fetCompressorSidechainSource ?? 0) | 0,
      );
      const fetCompressor = parameters.fetCompressor || [-24, 8, 2, 0.1, 50, 0];
      module._tf_chain_set_fet_compressor(this.chain, ...fetCompressor);
      const guitarGraphicEQDefaults = [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0];
      const guitarGraphicEQInput = parameters.guitarGraphicEQ || [];
      const guitarGraphicEQ = guitarGraphicEQDefaults.map((fallback, index) =>
        Number(guitarGraphicEQInput[index] ?? fallback));
      module._tf_chain_set_guitar_graphic_eq(this.chain, ...guitarGraphicEQ);
      const bassGraphicEQ = parameters.bassGraphicEQ || [1, 0, 0, 0, 0, 0, 0, 0];
      module._tf_chain_set_bass_graphic_eq(this.chain, ...bassGraphicEQ);
      const shelfTiltEQ = parameters.shelfTiltEQ || [0, 1000, 0];
      module._tf_chain_set_shelf_tilt_eq(this.chain, ...shelfTiltEQ);
       const roomReverb = parameters.roomReverb || [0, 0.8, 10, 6000, 0.2, 0, 0, 0, -36, -96, 3, 0.5, 80, 20, 68, 0, 0, 0, 500, 0.8, 0.8, 0];
       module._tf_chain_set_room_reverb(this.chain, ...roomReverb);
       const hallReverb = parameters.hallReverb || [3.2, 32, 9000, 100, 0.25, 0, 0, 0, 0, 0, -36, 12, 5, 250, 72, 100, 0, 0, 0, 0];
       const hallReverbDiffuse = Number.isFinite(hallReverb[14]) ? hallReverb[14] : 72;
       const hallReverbSize = Number.isFinite(hallReverb[15]) ? hallReverb[15] : 100;
       const hallReverbLowEq = Number.isFinite(hallReverb[16]) ? hallReverb[16] : 0;
       const hallReverbHighEq = Number.isFinite(hallReverb[17]) ? hallReverb[17] : 0;
       const hallReverbDispersion = Number.isFinite(hallReverb[18]) ? hallReverb[18] : 0;
       const hallReverbModulationDepth = Number.isFinite(hallReverb[19]) ? hallReverb[19] : 0;
       module._tf_chain_set_hall_reverb(this.chain, ...hallReverb.slice(0, 14), hallReverbDiffuse, hallReverbSize, hallReverbLowEq, hallReverbHighEq, hallReverbDispersion, hallReverbModulationDepth);
        const plateReverb = parameters.plateReverb || [1.8, 0, 7500, 0.82, 0.5, 0.2, 0, 0, 0, 0, 0];
        module._tf_chain_set_plate_reverb(this.chain, ...plateReverb);
       const springReverb = parameters.springReverb || [2.4, 0, 8000, 0.35, 0.2, 0, 0, 3, 0, 0.35, 0];
       module._tf_chain_set_spring_reverb(this.chain, ...springReverb);
       const autoSwell = parameters.autoSwell || [-36, 250, 250, 6, 6, 1];
       module._tf_chain_set_auto_swell(this.chain, ...autoSwell);
        module._tf_chain_set_auto_swell_sidechain_source(
          this.chain, Number(parameters.autoSwellSidechainSource ?? 0) | 0,
        );
        const rotarySpeaker = parameters.rotarySpeaker || [6, 0, 120, 1, 0, 0.12, 0,
          0.75, 1, 0.55, 0.5, 0.72, 800, 450, 0, 0, 0.25, 1, 1, 1, 0, 0, 0];
        module._tf_chain_set_rotary_speaker(this.chain, ...rotarySpeaker);
       const ringModulator = Array.from(
         parameters.ringModulator || [0, 440, 1, 20000, 1, 0, 0],
       );
       const ringModValues = ringModulator.length === 4
         ? [0, ...ringModulator, 0, 0]
         : ringModulator.length === 5
           ? [...ringModulator, 0, 0]
           : ringModulator.length === 6
             ? [...ringModulator, 0]
             : ringModulator;
       const [ringModType, ringModFrequencyHz, ringModMultiplier,
         ringModHighCutHz, ringModMix, ringModPitchTracking,
         ringModTrackingMode] = ringModValues;
       module._tf_chain_set_ring_modulator(
         this.chain, Math.max(0, Math.min(2, Math.trunc(ringModType))),
         ringModFrequencyHz, ringModMultiplier, ringModHighCutHz, ringModMix,
         Math.max(0, Math.min(1, Math.trunc(ringModPitchTracking))),
         Math.max(0, Math.min(1, Math.trunc(ringModTrackingMode))),
       );
        const rhythmicSlicer = parameters.rhythmicSlicer || [
          1, 120, 8, 8, 1, 0.15, 1, 1, 0,
          1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0,
        ];
        module._tf_chain_set_rhythmic_slicer(this.chain, ...rhythmicSlicer);
       const stepFilter = parameters.stepFilter || [
         1, 120, 8, 8, 0, 120, 6000, 0.707, 1, 0.15, 4, 1, 0,
         0, 0.72, 0.18, 0.88, 0.32, 0.62, 0.08, 0.96,
         0.24, 0.78, 0.12, 0.9, 0.38, 0.68, 0.04, 0.84,
       ];
       module._tf_chain_set_step_filter(this.chain, ...stepFilter);
       const ashevillePattrn = parameters.ashevillePattrn || [
         0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0.5, 0.75, 3, 0.5, 10,
       ];
       module._tf_chain_set_asheville_pattrn(this.chain, ...ashevillePattrn);
      module._tf_chain_set_drive(this.chain, parameters.drive || 3);
      const eq = parameters.eq || [120, 0, 0.707, 800, 0, 0.707, 5000, 0, 0.707];
      module._tf_chain_set_eq(this.chain, ...eq);
       const fiveBandEq = parameters.fiveBandEq || [
         100, 0, 0.707, 0, 12, 350, 0, 0.707, 0, 12,
         1000, 0, 0.707, 0, 12, 3500, 0, 0.707, 0, 12,
         8000, 0, 0.707, 0, 12, 0,
       ];
       module._tf_chain_set_five_band_eq(this.chain, ...fiveBandEq);
       const fiveBandEqBandEnabled = Array.isArray(parameters.fiveBandEqBandEnabled)
         ? parameters.fiveBandEqBandEnabled
         : [true, true, true, true, true];
       for (let band = 0; band < 5; band += 1) {
         if (fiveBandEqBandEnabled[band] === false ||
             Number(fiveBandEqBandEnabled[band]) === 0) {
           module._tf_chain_set_five_band_eq_band_enabled(
             this.chain, band, 0,
           );
         }
       }
      const delay = parameters.delay || [350, 0.25, 0.25];
      module._tf_chain_set_delay(this.chain, ...delay);
      const delayStereoWetWidth = Number(
        parameters.delayStereoWetWidth ?? 1,
      );
      module._tf_chain_set_delay_stereo_wet_width(
        this.chain,
        Number.isFinite(delayStereoWetWidth) ? delayStereoWetWidth : 1,
      );
      const delayRepeatFilters = parameters.delayRepeatFilters || [0, 120, 6000];
      module._tf_chain_set_delay_repeat_filters(
        this.chain, delayRepeatFilters[0], delayRepeatFilters[1],
        delayRepeatFilters[2],
      );
      const delayGlobalMix = parameters.delayGlobalMix || [0, 0];
      module._tf_chain_set_delay_global_mix(
        this.chain, delayGlobalMix[0], delayGlobalMix[1],
      );
       module._tf_chain_set_delay_trails_on_bypass(
         this.chain, parameters.delayTrailsOnBypass ? 1 : 0,
       );
      module._tf_chain_set_delay_bbd_style(this.chain, parameters.delayBbd ? 1 : 0);
      module._tf_chain_set_delay_bbd_mode(this.chain, parameters.delayBbdMode ? 1 : 0);
      const tape = parameters.delayTape || [0, 0.45, 0.35, 0.3, 0.08, 6];
      module._tf_chain_set_delay_tape_echo(this.chain, ...tape);
      const delayTempo = parameters.delayTempo || [0, 120, 4];
      if (delayTempo[0]) {
        module._tf_chain_set_delay_tempo(this.chain, delayTempo[1], delayTempo[2],
          delay[1], delay[2]);
      }
      if (parameters.delayDualEnabled) {
        const dual = parameters.delayDual || [350, 0.25, 0.25, 525, 0.25, 0.25];
        module._tf_chain_set_delay_dual(this.chain, ...dual);
      }
      const multiTap = parameters.delayMultiTap || [250, 0.65, -0.55, 500, 0.45, 0.55,
        750, 0.30, -0.25, 1000, 0.20, 0.25];
      for (let tap = 0; tap < 4; tap += 1) {
        const offset = tap * 3;
        module._tf_chain_set_delay_multitap_tap(this.chain, tap, ...multiTap.slice(offset, offset + 3));
      }
      if (parameters.delayMultiTapEnabled) {
        module._tf_chain_set_delay_multitap(this.chain, 1, delay[1], delay[2]);
      }
      if (parameters.delayPingPong) {
        module._tf_chain_set_delay_ping_pong(this.chain, 1);
      }
      const tapeHeads = parameters.delayTapeHeads || [110, 15];
      if (parameters.delayTapeHeadsEnabled) {
        module._tf_chain_set_delay_tape_heads(this.chain, 1, tapeHeads[0], tapeHeads[1]);
      }
      const pitchExpression = parameters.pitchExpression || {};
      if (pitchExpression.enabled) {
        module._tf_chain_set_pitch_expression(
          this.chain,
          Number(pitchExpression.targetSemitones ?? 12),
          Number(pitchExpression.position ?? 0),
        );
      } else {
        module._tf_chain_set_pitch(this.chain, parameters.pitchSemitones ?? 0);
      }
      module._tf_chain_set_pitch_mix(this.chain, parameters.pitchMix ?? 1);
      module._tf_chain_set_pitch_level(this.chain, parameters.pitchLevelDb ?? 0);
      const pitchGlobalMix = parameters.pitchGlobalMix || [0, 0];
      module._tf_chain_set_pitch_global_mix(
        this.chain,
        Number(pitchGlobalMix[0] ?? 0),
        Number(pitchGlobalMix[1] ?? 0),
      );
      const filters = parameters.filters || [80, 12000];
      this.cutoffs = filters.slice();
      module._tf_chain_set_filters(this.chain, ...filters);
      const pedalCompressor = parameters.pedalCompressor || [0.45, 0.45, 0.25, 0];
      module._tf_chain_set_pedal_compressor(this.chain, ...pedalCompressor);
      module._tf_chain_set_pedal_compressor_sidechain_source(
        this.chain, Number(parameters.pedalCompressorSidechainSource ?? 0) | 0,
      );
      const noiseGate = parameters.noiseGate || [-60, -72, 3, 2, 20, 80];
      module._tf_chain_set_noise_gate(this.chain, ...noiseGate);
      const prePedalPitch = parameters.prePedalPitch || [0, 0, 100, 50, 0];
      module._tf_chain_set_pre_pedal_pitch(this.chain, ...prePedalPitch);
      module._tf_chain_set_noise_gate_sidechain_source(
        this.chain, Number(parameters.noiseGateSidechainSource ?? 0) | 0,
      );
      const fastHardGate = parameters.fastHardGate || [-55, -96, 4, 0.2, 35, 30];
      module._tf_chain_set_fast_hard_gate(this.chain, ...fastHardGate);
      module._tf_chain_set_fast_hard_gate_sidechain_source(
        this.chain, Number(parameters.fastHardGateSidechainSource ?? 0) | 0,
      );
      const gateExpander = parameters.gateExpander || [2, -45, 2, -72, 2, 100, 20, 6, 1, 0, 20, 20000];
      module._tf_chain_set_gate_expander(this.chain, ...gateExpander);
      module._tf_chain_set_gate_expander_sidechain_source(
        this.chain, Number(parameters.gateExpanderSidechainSource ?? 0) | 0,
      );
      const adaptiveNoiseReducer = parameters.adaptiveNoiseReducer || [0, 75, -36, 250];
      module._tf_chain_set_adaptive_noise_reducer(this.chain, ...adaptiveNoiseReducer);
      module._tf_chain_set_grunt_boost(
        this.chain, Number(parameters.gruntBoostDb ?? 0),
      );
      this.configureTrebleBooster(parameters.trebleBooster ||
        [500, 6, 0, 1, 10]);
      this.configureDattorroReverb(parameters.dattorroReverb ||
        [0, 1.5, 12, 40, 15]);
      if (parameters.bassAttackSoftener) {
        module._tf_chain_set_bass_attack_softener(this.chain, ...parameters.bassAttackSoftener);
      }
      this.configureThreeBandDrive(parameters.threeBandDrive ||
        [180, 2500, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
      this.configureReelDistorted(parameters.reelDistorted ||
        [0.24, 0.55, 0.4, 0, 0, 0]);
      this.configureBritViceroy(parameters.britViceroy ||
        [0.45, 0, 0, 0, 0, 0.75, 0]);
      const plexVerb = parameters.plexVerb || [0.5, 3, 25, 0];
      module._tf_chain_set_plex_verb(this.chain, ...plexVerb);
       const shimmerVerb = parameters.shimmerVerb || [1, 3, 3, 0, 0, 0, 0];
       module._tf_chain_set_shimmer_verb(this.chain, ...shimmerVerb);
        const xr1WowFlutter = parameters.xr1WowFlutter || [0.31, 0.25, 6.2, 0.10, 25];
        module._tf_chain_set_xr1_wow_flutter(this.chain, ...xr1WowFlutter);
      const muffFuzz = parameters.muffFuzz || [0.65, 0, 0.5, 0, 0.5];
      module._tf_chain_set_muff_fuzz(this.chain, ...muffFuzz);
      const glooper = parameters.glooper || [1, 0.5, 0, 0, 0, 1, 0.5, 0, 0, 0, 2, 2, 0];
      module._tf_chain_set_glooper(this.chain, ...glooper);
      const ladderFilter = parameters.ladderFilter || [0, 1, 0, 0, 1000, 220, 2400, 0.2, 0, 0, 1, 0.5, 0, 50, 0.5, 5, 80, 0.2, 5, 10];
      module._tf_chain_set_ladder_filter(this.chain, ...ladderFilter);
      const volumePedal = parameters.volumePedal || [1, -96, 0, 1];
      module._tf_chain_set_volume_pedal(this.chain, ...volumePedal);
      this.configureVolumePan(parameters.volumePan ||
        [1, -96, 0, 0, 0, 0, -100, 100, 0, 0, 0]);
      this.configureStereoFilter(parameters.stereoFilter ||
        [1, 1000, 2, 0.707, 0, 0, 0, -100, 100, 0, 5, 0.5, 0.5, 0, 0, 0, 0, 0.5, 50, 4000, 0, 0, 1, 0, 120, 1, -36, 5, 80, 0, 0.25, 0, 0, 4, 50, 0, 1, 0, 0]);
      const wah = parameters.wah || [0.5, 350, 2200, 4, 0];
      module._tf_chain_set_wah(this.chain, ...wah);
      const envelopeWah = parameters.envelopeWah || [0.5, 350, 2200, 4, 0, 5, 80, 5, 0, 1, 0];
      module._tf_chain_set_envelope_wah(this.chain, ...envelopeWah);
      module._tf_chain_set_clean_boost(this.chain, parameters.cleanBoostDb ?? 0);
      const overdrive = parameters.overdrive || [0.15, -3, 0.35];
      module._tf_chain_set_overdrive(this.chain, ...overdrive);
      const midOverdrive = parameters.midOverdrive || [0.18, 6, -4, 0.4];
      module._tf_chain_set_mid_overdrive(this.chain, ...midOverdrive);
      const highGainDistortion = parameters.highGainDistortion || [0.75, 100, 9000, 5200, -9, 1];
      module._tf_chain_set_high_gain_distortion(this.chain, ...highGainDistortion);
      const roundFuzz = parameters.roundFuzz || [0.55, -6, 0.85];
      module._tf_chain_set_round_fuzz(this.chain, ...roundFuzz);
      const tremolo = parameters.tremolo || [5, 0.5, 0, 0, 120, 1, 0, 50, 0, 0, 0, 50];
      module._tf_chain_set_tremolo(
        this.chain, ...tremolo.slice(0, 8), Number(tremolo[8] ?? 0),
        Number(tremolo[9] ?? 0), Number(tremolo[10] ?? 0),
        Number(tremolo[11] ?? 50),
      );
      const tremoloIndex = BROWSER_PRESET_EFFECT_INDEX.tremolo;
      module._tf_chain_set_enabled(this.chain, tremoloIndex, this.enabled[tremoloIndex] ? 1 : 0);
      const harmonicTremolo = parameters.harmonicTremolo ||
        [3, 0.65, 700, 0, 0, 120, 1, 1, 10, 0];
      module._tf_chain_set_harmonic_tremolo(this.chain, ...harmonicTremolo);
      const autoSwellDelay = parameters.autoSwellDelay ||
        [350, 0.25, 0.25, 0, 4, 120, 300, 0.15, 0.7, -36, 1, 0, 0];
      module._tf_chain_set_auto_swell_delay(this.chain, ...autoSwellDelay);
       const shufflingLooper = parameters.shufflingLooper ||
          [8, 8, 0.5, 0, 0, 0, 0, 0, 0.7, 0, 0, -12, 12, 0, 120];
       module._tf_chain_set_shuffling_looper_options(this.chain, ...shufflingLooper);
      const tenTapDelay = parameters.tenTapDelay ||
        [4, 220, 120, 0, 30, 0, 50, 100, 1, 100, 0, 20000, 0.25, 0, 0,
          0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0];
      module._tf_chain_set_ten_tap_delay_options(
        this.chain, ...tenTapDelay.slice(0, 15),
        Number(tenTapDelay[25] ?? 0), Number(tenTapDelay[26] ?? 0));
      tenTapDelay.slice(15, 25).forEach((level, index) => {
        module._tf_chain_set_ten_tap_delay_level(this.chain, index, level);
      });
      const autoPan = parameters.autoPan || [0.5, 0.75, 1, 0, 120, 5];
      module._tf_chain_set_auto_pan(this.chain, ...autoPan);
      const stereoPanner = parameters.stereoPanner ||
        [0.5, 100, 0, 0, 120, 5, 50, 50, 180, 0, 0, 0, 0, 10];
      module._tf_chain_set_stereo_panner(this.chain, ...stereoPanner);
      const megatapDelay = parameters.megatapDelay ||
        [1000, 16, 1, 0, 2, 1, 0, 1, 100, 0, 0, 0, 16, 20, 20000,
          0, 10, 0.5, 0, -70, 400, 15, 0, 0.25, 0, 0, 0, 0, 0];
      module._tf_chain_set_megatap_delay(this.chain, ...megatapDelay);
      const deEsser = parameters.deEsser || [6500, 1.5, -30, 12, 2, 80];
      module._tf_chain_set_de_esser(this.chain, ...deEsser);
      const dualEngineDistortion = parameters.dualEngineDistortion ||
        [0.25, 0.7, 0.6, 0.5, 0.5, 0, 0, 0];
      module._tf_chain_set_dual_engine_distortion(
        this.chain, ...dualEngineDistortion);
      const vibe = parameters.vibe || [1.5, 0.7, 0.2, 2, 0.5, 1, 0, 4, 120];
      module._tf_chain_set_vibe(this.chain, ...vibe);
      configureMultiDelay(module, this.chain, parameters.multiDelay);
      configurePrimeBbdDelay(
        module, this.chain, parameters.primeBbdDelay || [0, 350, 0.35, 0.25],
      );
      const portaPreamp = parameters.portaPreamp || [6, 3, 0, 0, 0];
      module._tf_chain_set_porta_preamp(this.chain, ...portaPreamp);
      this.configurePitchSequence(parameters.pitchSequence || [
        0, 7, 12, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
        0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
        4, 0, 0, 4, 250, 120, 15, 7, 40, 80, 1, 1,
      ]);
      this.configureRhythmTapDelay(parameters.rhythmTapDelay || [
        4, 120, 0, 25, 0, 50, 1, 100, 0, 20000, 0.25, 0, 0,
        220, 220, 220, 220, 220, 220, 220, 220, 220, 220,
        0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
        0, 0, 0, 0,
      ]);
      configurePlexDelay(module, this.chain, parameters.plexDelay);
      this.configureCelestialReverb(parameters.celestialReverb ||
        [0.25, 3, 12, 7, 2, 9000, 0.5, 0]);
      this.configureCloudReverb(parameters.cloudReverb ||
        [0.25, 0.5, 7, 0.8, 9000, 80, 0.3, 0.15, 0]);
      this.configureMercatorDistortion(parameters.mercatorDistortion ||
        [0.45, 0.45, 0, 0, 0, 0, 0, 0]);
      this.configureManualThruZeroFlanger(parameters.manualThruZeroFlanger ||
        [0.34, 8, 5, 0.5, 0, 3, 0.5, 10, 2, 0.25, 5, 0, 180, 0, 1, 50, 0, 0, 0, 0,
          0, 120, 4, 0]);
      this.configureOctobot(parameters.octobot || [0.65, 0.2, 0.25]);
      this.configureAmRingMod(parameters.amRingMod || [440, 0.5, 1, 0]);
      this.configureTapeEcho(parameters.tapeEcho ||
        [0, 350, 120, 4, 0.35, 0.25, 0.25, 0.35, 0, 0.15, 0,
          0, 350, 350, 4, 4]);
      this.configureOctaveFuzz(parameters.octaveFuzz || [0.55, 0.75, 1]);
      this.configureDoubleTake(parameters.doubleTake || [2, 0.25, 0.55, 0.85, 0.15, 0]);
      this.configureEQ5Graphic(parameters.eq5Graphic || [0, 0, 0, 0, 0, 0]);
      this.configureXR1GlobalEQ(parameters.xr1GlobalEq || [
        0, 0, 0, 80, 0.707, 0,
        0, 0, 0, 250, 0.707, 0,
        0, 0, 0, 750, 0.707, 0,
        0, 0, 0, 2200, 0.707, 0,
        0, 0, 0, 6600, 0.707, 0,
        0,
      ]);
      this.configureXR1GlobalOutputEQ(parameters.xr1GlobalOutputEq || [
        0, 0, 0, 80, 0.707, 0,
        0, 0, 0, 250, 0.707, 0,
        0, 0, 0, 750, 0.707, 0,
        0, 0, 0, 2200, 0.707, 0,
        0, 0, 0, 6600, 0.707, 0,
        1,
      ]);
      this.configureStadiumSevenBandPeq(parameters.stadiumSevenBandPeq || [
        1, 0, 63, 0, 0.707, 12,
        1, 0, 160, 0, 0.707, 12,
        1, 0, 400, 0, 0.707, 12,
        1, 0, 1000, 0, 0.707, 12,
        1, 0, 2500, 0, 0.707, 12,
        1, 0, 6300, 0, 0.707, 12,
        1, 0, 12500, 0, 0.707, 12,
      ]);
      this.configureOpticalTremolo(parameters.opticalTremolo ||
        [0, 4.5, 0.5, 0, 0, 120, 1, 50, 50, 0, 0, 0, -36, 0, 1, 0, 0, 0]);
      this.configureFractalBiasTrem(parameters.fractalBiasTrem ||
        [4.5, 0.35, 0, 0, 120, 1, 0, -36, 0, 0.18, 1, 0, 0, 0]);
      this.configureVibratone(parameters.vibratone ||
        [0, 0.8, 0, 6.5, 0.85, 0, 650, 0.5, 0]);
      this.configureUniVerseVibe(parameters.uniVerseVibe ||
        [1.5, 0.65, 1, 0, 4, 120, 0, 0]);
      this.configureStereoCrossover(parameters.stereoCrossover || {
        frequencyHz: 500, frequencyMultiplier: "x1",
        lowLevelLeftDb: 0, lowLevelRightDb: 0,
        highLevelLeftDb: 0, highLevelRightDb: 0,
        lowPanLeft: -1, highPanLeft: -1,
        lowPanRight: 1, highPanRight: 1,
        levelDb: 0, balance: 0,
      });
      this.configureRockBoxDist(parameters.rockBoxDistortion ||
        [0.5, 0.5, 0, 10]);
      this.configureRockBoxBoost(parameters.rockBoxBoost || [0, 0, 10]);
      this.configureMiceDistortion(parameters.miceDistortion ||
        [0.35, 0.25, 0, 1, 10]);
      this.configureTwelveStringDoubler(parameters.twelveStringDoubler ||
        [0, 12, 0.5, 0.4]);
      this.configureAudioDrivenSynth(parameters.audioDrivenSynth ||
        [5, 1.5, 180, 180, 8000, 1.5, 9, 0.25, 10]);
      this.configureToneMasterTubeBiasTremolo(
        parameters.toneMasterTubeBiasTremolo || [4, 0.55, 0, 0, 120, 4]);
      this.configurePolySustain(parameters.polySustain || [0, 222, 2000, 1, 0, 0]);
      const chorus = parameters.chorus || [0.8, 15, 7, 0.3, 0, 120, 1];
      const chorusTone = parameters.chorusTone || [0, 0, 1, 0];
      const chorusGlobalMix = parameters.chorusGlobalMix || [0, 0];
      module._tf_chain_set_chorus(
        this.chain, ...chorus, ...chorusTone, ...chorusGlobalMix,
      );
      module._tf_chain_set_chorus_lfo1_sync(
        this.chain, Number(parameters.chorusLfo1Sync ?? 0) >= 0.5 ? 1 : 0,
      );
      module._tf_chain_set_chorus_lfo_phase(
        this.chain, Number(parameters.chorusLfoPhaseDegrees ?? 180),
      );
      module._tf_chain_set_chorus_right_delay_width(
        this.chain, Number(parameters.chorusRightDelayWidthPercent ?? 0),
      );
      const dimensionChorus = parameters.dimensionChorus || [0, 0, 0.5, 0];
      module._tf_chain_set_dimension_chorus(this.chain, ...dimensionChorus);
       module._tf_chain_set_tone_master_pro_3d_chorus(
         this.chain, parameters.toneMasterPro3DChorus ?? 0,
       );
      const fractalSurroundDelay = parameters.fractalSurroundDelay ||
        [375, 100, 100, 35, 35, 100, 50, 100, 25, 0, 0, 0];
      module._tf_chain_set_fractal_surround_delay(
        this.chain, ...fractalSurroundDelay,
      );
      const tripleDoubleChorus = parameters.tripleDoubleChorus ||
        [0, 0, 0.8, 7, 5, 8, 0.1, 0.2, 1];
      module._tf_chain_set_triple_double_chorus(this.chain, ...tripleDoubleChorus);
      this.configureFourBandResonator(parameters.fourBandResonator ||
        [0, 0, 1, 110, 164.81, 220, 329.63, 110,
          0.75, 0.75, 0.75, 0.75, 2, 2, 2, 2, 0.5, 0.5, 0.5, 0.5,
          -0.75, -0.25, 0.25, 0.75, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0.5, 0, 0]);
      const diatonicHarmonizer = parameters.diatonicHarmonizer ||
        [0.35, 2, 0, 0, 8000, 0, 0.2, 0, 120];
      module._tf_chain_set_diatonic_harmonizer(this.chain, ...diatonicHarmonizer);
      const diatonicCustomScale = parameters.diatonicHarmonizerCustomScale ||
        [7, 0, 2, 4, 5, 7, 9, 11, 0];
      module._tf_chain_set_diatonic_custom_scale(this.chain, ...diatonicCustomScale);
      this.configurePitchArpeggiator(parameters.pitchArpeggiator ||
        [1, 1, 1, 0, 0, 4, 0, 7, 120, 250, 0, 0, 0, 0,
          0, 2, 4, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -90]);
      this.configureMonoGuitarSynth(parameters.monoGuitarSynth ||
        [2, 0.75, 0.6, -54, 8, 180, 8]);
      this.configureNoteGenerator(parameters.noteGenerator ||
        [1, 0, 60, 0, 0.5, 0, 60, 0, 0.5, 0, 60, 0, 0.5, 0.5]);
      this.configureFourOscGenerator(parameters.fourOscGenerator ||
        [0, 48, 0, 0.15, 0, 55, 0, 0.15, 0, 60, 0, 0.15,
          0, 64, 0, 0.15, 0.35]);
      this.configurePolyDetune(parameters.polyDetune ||
        [2, 0.25, 0.75, 0.75, 0.25, 0]);
      this.configurePedalDetune(parameters.pedalDetune || [0, 0.5]);
      this.configureMutantFilter(parameters.mutantFilter ||
        [1, 0.5, 350, 2200, 4, 0, 5, 80, 5, 0]);
      this.chromaticTransfer = new ChromaticTransfer(module);
      this.configureFractalChromaticPitch(
         parameters.fractalChromaticPitch || [
           -12, 0, 0.20, -0.65, 0, 0, 0,
           7, 0, 0.20, -0.20, 0, 0, 0,
           12, 0, 0.20, 0.20, 0, 0, 0,
           -5, 0, 0.20, 0.65, 0, 0, 0,
           1, 0, 0.35, 0, 0.5, 120, 0, 0,
            1, 1, 1, 1,
            0, 0, 0, 0,
           0, 0, 1, 1, 1, 1,
        ],
      );
      this.configureFractalDiatonicHarmonizer(parameters.fractalDiatonicHarmonizer || {
        voiceCount: 2, key: 0, scale: 0, mix: 0.5, glideMs: 0, learn: false,
        customScaleCount: 7, customScaleNotes: [0, 2, 4, 5, 7, 9, 11, 0],
        voices: [
          { harmonySteps: 2, detuneCents: 0, level: 0.4, pan: -0.3, delayMs: 0, feedback: 0 },
          { harmonySteps: 4, detuneCents: 0, level: 0.4, pan: 0.3, delayMs: 0, feedback: 0 },
          { harmonySteps: 0, detuneCents: 0, level: 0, pan: -0.7, delayMs: 0, feedback: 0 },
          { harmonySteps: 0, detuneCents: 0, level: 0, pan: 0.7, delayMs: 0, feedback: 0 },
        ],
      });
      this.configureFractalThreeVoiceSynth(parameters.fractalThreeVoiceSynth ||
        [3, 2, 440, 0, 0, 0.5, 0, 12000, 0.707, 5, 0.25,
          3, 2, 440, 12, 0, 0.5, -0.35, 12000, 0.707, 10, 0.2,
          3, 2, 440, -12, 0, 0.5, 0.35, 12000, 0.707, 20, 0.2, 0, 0, 0.5, 0, 0, 0, 0]);
      // These synchronous setters copy at most 17 floats into the DSP.
      this.controlBuffer = module._malloc(17 * Float32Array.BYTES_PER_ELEMENT);
      if (!this.controlBuffer) throw new Error("Could not reserve control storage.");
      this.configureEnhancer(parameters.enhancer ||
        [0, 1, 0.25, 120, 12000, 7, 0, 0, 1, 0, 1]);
      this.configureResonantDelay(parameters.resonantDelay ||
        [350, 0.35, 800, 2, 0.25]);
      const grainDelay = parameters.grainDelay || [350, 0.25, 0.25, 80, 2, 0, 0];
      module._tf_chain_set_grain_delay(this.chain, ...grainDelay);
      this.configurePitchFeedbackDelay(parameters.pitchFeedbackDelay ||
        [350, 0.35, 0.25, 7]);
      this.configureChromaticPitchDelay(parameters.chromaticPitchDelay ||
        [0, 350, 0.25, 0.65, 0.25, 0, 120, 4, 0]);
      if (parameters.shimmerReverb) this.configureShimmerReverb(parameters.shimmerReverb);
      this.configureFeedbackGenerator(parameters.feedbackGenerator ||
        [1, 0.35, 15, 600, 0, 1, -48]);
      configureFeedbacker(module, this.chain, parameters.feedbacker ||
        [1, 0.18, 35, 750, 0, 0.85, -54, -32, 12, 0]);
      const convolutionReverb = parameters.convolutionReverb || [0.25, 0, 0, 0, 0];
      module._tf_chain_set_convolution_reverb(this.chain, ...convolutionReverb);
      const flanger = parameters.flanger || [0.25, 2, 1, 0.35, 0, 0.35, 180, 0, 120, 4, 0, 0.35];
      const flangerGlobalMix = parameters.flangerGlobalMix || [0, 0];
      const flangerAutoDepth = Number(parameters.flangerAutoDepth ?? 0);
      const flangerLfoQuantize = Number(parameters.flangerLfoQuantize ?? 0);
      const flangerLfoHighCut = Number(parameters.flangerLfoHighCut ?? 50);
      const flangerLfoWaveform = Number(parameters.flangerLfoWaveform ?? 0);
      module._tf_chain_set_flanger(this.chain, ...flanger, ...flangerGlobalMix,
        flangerAutoDepth, flangerLfoQuantize, flangerLfoHighCut,
        flangerLfoWaveform);
      const phaser = Array.from(
        parameters.phaser || [0.5, 250, 1600, 0.2, 4, 0.5, 0, 120, 4, 1, 0, 0],
      );
      const phaserWithStereo = phaser.length === 9 ? [...phaser, 1] : phaser;
      const phaserWithGlobalMix = phaserWithStereo.length === 10
        ? [...phaserWithStereo, 0, 0]
        : phaserWithStereo.length === 11 ? [...phaserWithStereo, 0] : phaserWithStereo;
      module._tf_chain_set_phaser(this.chain, ...phaserWithGlobalMix);
      const notchFilter = parameters.notchFilter || [1000, 4, 1];
      module._tf_chain_set_notch_filter(this.chain, ...notchFilter);
      const reverseDelay = parameters.reverseDelay ||
        [350, 0.25, 0.35, 10, 0, 4, 120, 0, 0, 0, 0];
      module._tf_chain_set_reverse_delay(this.chain, ...reverseDelay);
      module._tf_chain_set_reverse_delay_run(this.chain,
        parameters.reverseDelayRun === false ? 0 : 1);
      const duckingDelay = parameters.duckingDelay ||
        [350, 0.25, 0.25, -30, 12, 250, 0, 0, 120, 4, 0, 0, 0.8, 0, 0];
      module._tf_chain_set_ducking_delay(this.chain, ...duckingDelay);
      const modulatedDelay = parameters.modulatedDelay || [350, 0.25, 0.25, 0.8, 2, 0, 180, -24];
      module._tf_chain_set_modulated_delay(this.chain, ...modulatedDelay);
      const fenderMemoryDelay = parameters.memoryDelay ||
        [350, 0.25, 0.25, 0.8, 2, 0, 0, -24, 0, 0, 0, 0, 350, 0];
      module._tf_chain_set_fender_memory_delay(
        this.chain, ...fenderMemoryDelay,
      );
      const filteredDelay = parameters.filteredDelay || [350, 0.25, 0.25, 120, 6000, 0, 120, 4];
      module._tf_chain_set_filtered_delay(this.chain, ...filteredDelay);
      const sweepDelay = parameters.sweepDelay || [350, 0.25, 0.25, 250, 6000, 1.2, 0.5, 0, 90, 1, 0, 120, 4];
      module._tf_chain_set_sweep_delay(this.chain, ...sweepDelay);
      const formantFilter = parameters.formantFilter ||
        [0, 4, 1, 0, 0, 0, 1, 4, 0, 0, 0, 0, 0.5, 0, 100, 0, 0];
      module._tf_chain_set_formant_filter(this.chain, ...formantFilter);
      const harmonicResonator = parameters.harmonicResonator || [110, 1.2, 0.55, 0.5];
      module._tf_chain_set_harmonic_resonator(this.chain, ...harmonicResonator);
      const multiband = parameters.multibandCompressor ||
        MULTIBAND_COMPRESSOR_DEFAULT_VALUES;
      this.configureMultiband(multiband);
      const bitCrusher = parameters.bitCrusher || [16, 1, 1];
      module._tf_chain_set_bit_crusher(this.chain, ...bitCrusher);
      const vibrato = parameters.vibrato || [5, 0.35, 1];
      module._tf_chain_set_vibrato(this.chain, ...vibrato);
      const limiter = parameters.limiter || [-1, 80];
      module._tf_chain_set_limiter(this.chain, ...limiter);
      this.configureToneMasterSmallHall(parameters.toneMasterSmallHall ||
        [0.25, 3.2, 0, 0.6, 0.3, 0.15, 0, 0, 0]);
      this.configureToneMasterModulatedLargeHall(
        parameters.toneMasterModulatedLargeHall ||
        [0.28, 6.5, 1, 0.74, 0.23, 0.2, -1.5, -0.5, 0],
      );
      this.configurePitchRingMod(
        parameters.pitchRingMod || [1, 110, 0.55, 0.5, 0],
      );
      this.configureResonator(
        parameters.resonator || [
          0, 0, 1, 110, 164.81, 220, 329.63, 110,
          0.55, 0.55, 0.55, 0.55,
          2, 2, 2, 2,
          0.4, 0.4, 0.4, 0.4,
          -0.75, -0.25, 0.25, 0.75,
          1, 1, 1, 1, 0,
          0.8, 1, 1, 1, 0.35, 0, 0, 0, 0, 0,
        ],
      );
      this.configureStudioPanDelay(
        parameters.studioPanDelay || [350, 0.25, 0.25, 0.5, 0.75, 0, 0, 0, 0, 120, 4, 0.8, 0, 0, 0],
      );
      this.configureEssexVibe(
        parameters.essexVibe || [0.8, 0.65, 0, 2, 0, 1, 0, 120, 1],
      );
      this.configureEuclideanDelay(
        parameters.euclideanDelay ||
          [125, 8, 3, 0, 0.25, 0.25, 0, 20, 20000, 0],
      );
      this.configurePrimeDrumMachine(
        parameters.primeDrumMachine ||
          [120, 0.25, 1, 0.65, 0, 0.75, 0.65, 0.35, 0.30, 0, 0.5, 0, 0.12, 0, 1, 0],
      );
      const initialOutputDspSettings = parameters.outputDsp ||
        DEFAULT_OUTPUT_DSP_SETTINGS;
      if (configureOutputDsp(
        module, this.chain, initialOutputDspSettings,
      ) !== 1) {
        this.port.postMessage({
          type: "error",
          message: "The saved post-chain output DSP settings are invalid.",
        });
        return;
      }
      this.outputDspSettings = initialOutputDspSettings;
      const effectPreparationStartedAt = nowMs();
      const wasmMemoryBeforeEffectPreparation = module.HEAPF32.buffer.byteLength;
      for (const index of EFFECTS_REQUIRING_LAZY_PREPARATION) {
        if (module._tf_chain_set_enabled(this.chain, index, 1) !== 1 ||
            module._tf_chain_set_enabled(this.chain, index, 0) !== 1 ||
            module._tf_chain_set_enabled(
              this.chain, index, this.enabled[index] ? 1 : 0,
            ) !== 1) {
          this.port.postMessage({
            type: "error",
            message: `Could not prepare effect ${index} before audio playback.`,
          });
          return;
        }
      }
      const effectPreparation = {
        count: EFFECTS_REQUIRING_LAZY_PREPARATION.length,
        elapsedMs: nowMs() - effectPreparationStartedAt,
        chainMemoryBytes: module._tf_chain_memory_bytes(this.chain),
        wasmMemoryBeforeBytes: wasmMemoryBeforeEffectPreparation,
        wasmMemoryBytes: module.HEAPF32.buffer.byteLength,
        wasmMemoryGrowthBytes:
          module.HEAPF32.buffer.byteLength - wasmMemoryBeforeEffectPreparation,
      };
      const effectMemoryBytes = [];
      for (let i = 0; i < EFFECTS.length; i += 1) {
        effectMemoryBytes.push(module._tf_chain_effect_memory_bytes(this.chain, i));
      }
      this.port.postMessage({
        type: "ready",
        sampleRate,
        maxBlockFrames: MAX_BLOCK_FRAMES,
        effectPreparation,
        memoryBytes: module._tf_chain_memory_bytes(this.chain),
        wasmMemoryBytes: module.HEAPF32.buffer.byteLength,
        effects: EFFECTS,
        multibandProfiles: readMbcProfileBank(module),
        channelConversionTest: true,
        parallelRoutingTest: true,
        indexCapacitySelfTest,
        effectMemoryBytes,
        threeBandDriveCabinetIRTapCount:
          this.threeBandDriveCabinetIRTapCount,
        threeBandDriveCabinetIREnabled:
          this.threeBandDriveCabinetIREnabled,
        threeBandDriveLatencyFrames:
          module._tf_chain_three_band_drive_latency_frames(this.chain),
        threeBandDriveTargetLatencyFrames:
          module._tf_chain_three_band_drive_target_latency_frames(this.chain),
        tunerMemoryBytes: module._tf_chain_tuner_memory_bytes(this.chain),
        outputDspMemoryBytes: module._tf_chain_output_dsp_memory_bytes(this.chain),
        primeRigWidthMemoryBytes:
          module._tf_chain_prime_rig_width_memory_bytes(this.chain),
        primeRigWidthSelfTest,
        namMemoryLowerBoundBytes:
          module._tf_chain_nam_memory_lower_bound_bytes(this.chain),
        timerResolutionEstimateMs: Number.isFinite(timerResolutionEstimateMs)
          ? timerResolutionEstimateMs : null,
        xr1GlobalOutputEQMemoryBytes:
          module._tf_chain_xr1_global_output_eq_memory_bytes(this.chain),
        timerResolution: hasHighResolutionTimer ? "high-resolution" : "millisecond-fallback",
      });
      this.ready = true;
    }).catch((error) => {
      this.port.postMessage({ type: "error", message: String(error) });
    }).finally(() => {
      if (!this.ready) this.chromaticTransfer?.dispose();
    });
  }

  mergeMultibandCompressorParameters(
    parameters, schemaVersion = undefined, schemaKind = "",
  ) {
    if (parameters === null || typeof parameters !== "object" ||
        Array.isArray(parameters)) {
      return null;
    }
    const keys = Object.keys(parameters);
    const hasExactKeys = (expected) => keys.length === expected.length &&
      expected.every((key) => Object.prototype.hasOwnProperty.call(
        parameters, key,
      ));
    const fullShapeRequired =
      (schemaKind === "preset" && schemaVersion >= 11) ||
      (schemaKind === "scene" && schemaVersion >= 18);
    const fullShapeAllowed = !schemaKind || (
      schemaKind === "preset" ? schemaVersion >= 11
        : schemaVersion >= 18
    );
    const hasFullShape = hasExactKeys(MULTIBAND_COMPRESSOR_PARAMETER_IDS);
    if ((fullShapeRequired && !hasFullShape) ||
        (hasFullShape && !fullShapeAllowed)) {
      return null;
    }
    const values = this.multibandCompressorValues?.length === 38
      ? this.multibandCompressorValues.slice()
      : MULTIBAND_COMPRESSOR_DEFAULT_VALUES.slice();

    if (hasFullShape) {
      const numberFields = [
        ["low_mid_crossover_hz", 0, 50, 5000],
        ["mid_high_crossover_hz", 1, 100, 10000],
        ["output_level_db", 28, -24, 12],
        ["balance_percent", 29, -100, 100],
        ["cross_band_link", 31, 0, 1],
        ["mix", 34, 0, 1],
      ];
      for (let band = 0; band < 3; band += 1) {
        const prefix = ["low", "mid", "high"][band];
        const offset = 4 + band * 8;
        numberFields.push(
          [`${prefix}_threshold_db`, offset, -60, 0],
          [`${prefix}_ratio`, offset + 1, 1, 20],
          [`${prefix}_knee_db`, offset + 2, 0, 18],
          [`${prefix}_attack_ms`, offset + 3, 0.1, 200],
          [`${prefix}_release_ms`, offset + 4, 5, 2000],
          [`${prefix}_level_db`, offset + 5, -24, 24],
        );
      }
      for (const [key, index, minimum, maximum] of numberFields) {
        const value = parameters[key];
        if (typeof value !== "number" || !Number.isFinite(value) ||
            value < minimum || value > maximum) {
          return null;
        }
        values[index] = value;
      }
      if (parameters.low_mid_crossover_hz + 10 >
          parameters.mid_high_crossover_hz) {
        return null;
      }

      const slope = ["12db-per-octave", "24db-per-octave"].indexOf(
        parameters.crossover_slope,
      );
      const bypassMode = ["thru", "mute"].indexOf(parameters.bypass_mode);
      if (slope < 0 || bypassMode < 0) return null;
      values[2] = slope;
      values[30] = bypassMode;

      const booleanFields = [
        ["auto_attack_release", 3],
        ["low_band_audio_high_pass", 32],
        ["peak_maximize", 33],
      ];
      for (let band = 0; band < 3; band += 1) {
        booleanFields.push([
          `${["low", "mid", "high"][band]}_muted`, 11 + band * 8,
        ]);
      }
      for (const [key, index] of booleanFields) {
        if (typeof parameters[key] !== "boolean") return null;
        values[index] = parameters[key] ? 1 : 0;
      }

      for (let band = 0; band < 3; band += 1) {
        const prefix = ["low", "mid", "high"][band];
        const detector = ["rms", "peak"].indexOf(
          parameters[`${prefix}_detector`],
        );
        const harmonicMode = ["clean", "dist2", "dist3"].indexOf(
          parameters[`${prefix}_harmonic_mode`],
        );
        if (detector < 0 || harmonicMode < 0) return null;
        values[10 + band * 8] = detector;
        values[35 + band] = harmonicMode;
      }
      return values;
    }

    const legacyShapes = [
      ["peak_maximize"],
      ["peak_maximize", "mix"],
      ["peak_maximize", "mix", "low_harmonic_mode",
        "mid_harmonic_mode", "high_harmonic_mode"],
    ];
    if (!legacyShapes.some(hasExactKeys) ||
        typeof parameters.peak_maximize !== "boolean") {
      return null;
    }
    values[33] = parameters.peak_maximize ? 1 : 0;
    values[34] = Object.prototype.hasOwnProperty.call(parameters, "mix")
      ? parameters.mix : 1;
    if (typeof values[34] !== "number" || !Number.isFinite(values[34]) ||
        values[34] < 0 || values[34] > 1) {
      return null;
    }
    const harmonicKeys = [
      "low_harmonic_mode", "mid_harmonic_mode", "high_harmonic_mode",
    ];
    const hasHarmonics = hasExactKeys([
      "peak_maximize", "mix", ...harmonicKeys,
    ]);
    for (let band = 0; band < 3; band += 1) {
      const mode = hasHarmonics
        ? ["clean", "dist2", "dist3"].indexOf(parameters[harmonicKeys[band]])
        : 0;
      if (mode < 0) return null;
      values[35 + band] = mode;
    }
    return values;
  }

  multibandCompressorParametersFromValues(values) {
    if (!Array.isArray(values) || values.length !== 38) return null;
    const parameters = {
      low_mid_crossover_hz: values[0],
      mid_high_crossover_hz: values[1],
      crossover_slope: values[2] === 0
        ? "12db-per-octave" : "24db-per-octave",
      auto_attack_release: Boolean(values[3]),
      output_level_db: values[28],
      balance_percent: values[29],
      bypass_mode: values[30] === 1 ? "mute" : "thru",
      cross_band_link: values[31],
      low_band_audio_high_pass: Boolean(values[32]),
      peak_maximize: Boolean(values[33]),
      mix: values[34],
    };
    const bandNames = ["low", "mid", "high"];
    const harmonicNames = ["clean", "dist2", "dist3"];
    for (let band = 0; band < 3; band += 1) {
      const prefix = bandNames[band];
      const offset = 4 + band * 8;
      parameters[`${prefix}_threshold_db`] = values[offset];
      parameters[`${prefix}_ratio`] = values[offset + 1];
      parameters[`${prefix}_knee_db`] = values[offset + 2];
      parameters[`${prefix}_attack_ms`] = values[offset + 3];
      parameters[`${prefix}_release_ms`] = values[offset + 4];
      parameters[`${prefix}_level_db`] = values[offset + 5];
      parameters[`${prefix}_detector`] = values[offset + 6] === 1
        ? "peak" : "rms";
      parameters[`${prefix}_muted`] = Boolean(values[offset + 7]);
      parameters[`${prefix}_harmonic_mode`] =
        harmonicNames[values[35 + band]] || "clean";
    }
    return parameters;
  }

  configureMultiband(values) {
    if (!this.chain || !Array.isArray(values) ||
        (values.length !== 31 && values.length !== 32 &&
         values.length !== 33 && values.length !== 34 &&
         values.length !== 35 && values.length !== 38)) return;
    const configuredValues = this.multibandCompressorValues?.length === 38
      ? this.multibandCompressorValues.slice()
      : MULTIBAND_COMPRESSOR_DEFAULT_VALUES.slice();
    values.forEach((value, index) => {
      configuredValues[index] = value;
    });
    this.multibandCompressorValues = configuredValues;
    this.module._tf_chain_set_multiband_crossover(
      this.chain, configuredValues[0], configuredValues[1],
      configuredValues[2], configuredValues[3], configuredValues[28],
      configuredValues[29], configuredValues[30], configuredValues[31]);
    this.module._tf_chain_set_multiband_low_band_audio_high_pass(
      this.chain, configuredValues[32]);
    this.module._tf_chain_set_multiband_peak_maximize(
      this.chain, configuredValues[33]);
    this.module._tf_chain_set_multiband_mix(
      this.chain, configuredValues[34]);
    for (let band = 0; band < 3; band += 1) {
      const offset = 4 + band * 8;
      this.module._tf_chain_set_multiband_band(
        this.chain, band,
        configuredValues[offset], configuredValues[offset + 1],
        configuredValues[offset + 2], configuredValues[offset + 3],
        configuredValues[offset + 4], configuredValues[offset + 5],
        configuredValues[offset + 6], configuredValues[offset + 7]);
      this.module._tf_chain_set_multiband_harmonic_mode(
        this.chain, band, configuredValues[35 + band]);
    }
  }

  configureBitCrusher(values) {
    if (!this.chain || !Array.isArray(values) || values.length !== 3) return;
    this.module._tf_chain_set_bit_crusher(this.chain, ...values);
  }

  configureFourBandResonator(values) {
    if (!this.module || !this.chain || !this.inputIndex || !Array.isArray(values) ||
        (values.length !== 35 && values.length !== 36 && values.length !== 40)) return;
    // The setter copies synchronously between render calls. process() refills
    // the input buffer before every begin, so no per-edit WASM allocation.
    this.module.HEAPF32.set(values, this.inputIndex);
    this.module._tf_chain_set_four_band_resonator(this.chain, this.inputIndex * 4, values.length);
  }

  configureDiatonicHarmonizer(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 9) {
      return;
    }
    this.module._tf_chain_set_diatonic_harmonizer(this.chain, ...values);
    return true;
  }

  configureDiatonicCustomScale(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 9) {
      return;
    }
    this.module._tf_chain_set_diatonic_custom_scale(this.chain, ...values);
  }

  configureGrainDelay(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 7) {
      return;
    }
    this.module._tf_chain_set_grain_delay(this.chain, ...values);
    return true;
  }

  configurePitchFeedbackDelay(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 4) {
      return;
    }
    this.module._tf_chain_set_pitch_feedback_delay(this.chain, ...values);
    return true;
  }

  configureChromaticPitchDelay(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 9) {
      return;
    }
    this.module._tf_chain_set_chromatic_pitch_delay(this.chain, ...values);
  }

  configureFeedbackGenerator(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 7) {
      return;
    }
    this.module._tf_chain_set_feedback_generator(this.chain, ...values);
    return true;
  }

  configureFeedbacker(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 10) {
      return;
    }
    configureFeedbacker(this.module, this.chain, values);
  }

  retriggerFeedbacker() {
    if (!this.module || !this.chain) return;
    this.module._tf_chain_retrigger_feedbacker(this.chain);
  }

  configureShimmerReverb(values) {
    if (!this.module || !this.chain || !this.inputIndex || !Array.isArray(values) || values.length !== 10)
      return;
    // Configuration runs before the next audio block fills this preallocated buffer.
    this.module.HEAPF32.set(values, this.inputIndex);
    this.module._tf_chain_set_shimmer_reverb(this.chain, this.inputIndex * 4);
    return true;
  }

  configureCelestialReverb(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 8) {
      return;
    }
    this.celestialBuffer ||= this.module._malloc(8 * Float32Array.BYTES_PER_ELEMENT);
    if (!this.celestialBuffer) throw new Error("Could not allocate Celestial settings.");
    this.module.HEAPF32.set(values, this.celestialBuffer >>> 2);
    this.module._tf_chain_set_celestial_reverb(this.chain, this.celestialBuffer);
  }

  configureCloudReverb(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 9) {
      return;
    }
    this.cloudBuffer ||= this.module._malloc(9 * Float32Array.BYTES_PER_ELEMENT);
    if (!this.cloudBuffer) throw new Error("Could not allocate Cloud settings.");
    this.module.HEAPF32.set(values, this.cloudBuffer >>> 2);
    this.module._tf_chain_set_cloud_reverb(this.chain, this.cloudBuffer);
  }

  configureMercatorDistortion(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 8) {
      return;
    }
    this.mercBuffer ||= this.module._malloc(8 * Float32Array.BYTES_PER_ELEMENT);
    if (!this.mercBuffer) throw new Error("Could not allocate three-stage settings.");
    this.module.HEAPF32.set(values, this.mercBuffer >>> 2);
    this.module._tf_chain_set_mercator_dist(this.chain, this.mercBuffer);
  }

  configureManualThruZeroFlanger(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        (values.length !== 13 && values.length !== 15 &&
         values.length !== 16 && values.length !== 17 &&
         values.length !== 18 && values.length !== 19 &&
         values.length !== 20 && values.length !== 21 &&
         values.length !== 22 && values.length !== 23 &&
         values.length !== 24)) {
      return;
    }
    const legacy = values.length === 13 ? [...values, 0, 1, 50, 0, 0, 0, 0]
      : values.length === 15 ? [...values, 50, 0, 0, 0, 0]
        : values.length === 16 ? [...values, 0, 0, 0, 0]
          : values.length === 17 ? [...values, 0, 0, 0]
            : values.length === 18 ? [...values, 0, 0]
              : values.length === 19 ? [...values, 0] : values;
    const normalized = legacy.length === 20 ? [...legacy, 0, 120, 4]
      : legacy.length === 21 ? [...legacy, 120, 4]
        : legacy.length === 22 ? [...legacy, 4] : legacy;
    const withLfo1Sync = normalized.length === 23
      ? [...normalized, 0] : normalized;
    this.tzfBuffer ||= this.module._malloc(24 * Float32Array.BYTES_PER_ELEMENT);
    if (!this.tzfBuffer) throw new Error("Could not allocate flanger settings.");
    this.module.HEAPF32.set(withLfo1Sync, this.tzfBuffer >>> 2);
    this.module._tf_chain_set_manual_thru_zero_flanger(this.chain, this.tzfBuffer);
  }

  configureOctobot(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 3) {
      return;
    }
    this.octoBuffer ||= this.module._malloc(3 * Float32Array.BYTES_PER_ELEMENT);
    if (!this.octoBuffer) throw new Error("Could not allocate Octobot settings.");
    this.module.HEAPF32.set(values, this.octoBuffer >>> 2);
    this.module._tf_chain_set_octobot(this.chain, this.octoBuffer);
  }

  configureAmRingMod(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 4) {
      return;
    }
    this.module._tf_chain_set_am_ring_mod(this.chain, ...values);
  }

  configureOctaveFuzz(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 3) {
      return;
    }
    this.module._tf_chain_set_octave_fuzz(
      this.chain, Number(values[0]), Number(values[1]), Number(values[2]) ? 1 : 0,
    );
  }

  configureDoubleTake(values) {
    this.module._tf_chain_set_double_take(this.chain, ...values);
  }

  configureEQ5Graphic(values) {
    this.module._tf_chain_set_eq5_graphic(this.chain, ...values);
  }

  configureXR1GlobalEQ(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 31) {
      return;
    }
    const pointer = this.module._malloc(values.length * Float32Array.BYTES_PER_ELEMENT);
    if (!pointer) return;
    this.module.HEAPF32.set(values, pointer >>> 2);
    this.module._tf_chain_set_xr1_global_eq(this.chain, pointer, values.length);
    this.module._free(pointer);
  }

  configureXR1GlobalOutputEQ(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 31) {
      return;
    }
    const pointer = this.module._malloc(values.length * Float32Array.BYTES_PER_ELEMENT);
    if (!pointer) return;
    this.module.HEAPF32.set(values, pointer >>> 2);
    this.module._tf_chain_set_xr1_global_output_eq(this.chain, pointer, values.length);
    this.module._free(pointer);
  }

  configureStadiumSevenBandPeq(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 42) {
      return;
    }
    const pointer = this.module._malloc(values.length * Float32Array.BYTES_PER_ELEMENT);
    if (!pointer) return;
    this.module.HEAPF32.set(values, pointer >>> 2);
    this.module._tf_chain_set_stadium_seven_band_peq(this.chain, pointer, values.length);
    this.module._free(pointer);
  }

  configureOpticalTremolo(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 18) {
      return;
    }
    this.module._tf_chain_set_optical_tremolo(this.chain, ...values);
  }

  configureFractalBiasTrem(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 14) {
      return;
    }
    this.module._tf_chain_set_fractal_bias_trem(this.chain, ...values);
  }

  configureVibratone(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 9) {
      return;
    }
    this.module._tf_chain_set_vibratone(this.chain, ...values);
  }

  configureUniVerseVibe(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 8) {
      return;
    }
    this.module._tf_chain_set_uni_verse_vibe(this.chain, ...values);
  }

  configureRockBoxDist(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 4) {
      return;
    }
    this.module._tf_chain_set_rock_box_dist(
      this.chain, Number(values[0]), Number(values[1]),
      Number(values[2]), Number(values[3]),
    );
  }

  configureRockBoxBoost(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 3) {
      return;
    }
    this.module._tf_chain_set_rock_box_boost(
      this.chain, Number(values[0]), Number(values[1]), Number(values[2]),
    );
  }

  configureMiceDistortion(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 5) {
      return;
    }
    this.module._tf_chain_set_mice_distortion(
      this.chain, Number(values[0]), Number(values[1]), Number(values[2]),
      Number(values[3]), Number(values[4]),
    );
  }

  configureGreerLightspeed(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 4) {
      return;
    }
    this.module._tf_chain_set_greer_lightspeed(
      this.chain, Number(values[0]), Number(values[1]),
      Number(values[2]), Number(values[3]),
    );
  }

  configureGruntBoost(value) {
    if (!this.module || !this.chain || !Number.isFinite(Number(value))) {
      return;
    }
    this.module._tf_chain_set_grunt_boost(this.chain, Number(value));
  }

  configureTrebleBooster(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 5) {
      return;
    }
    this.module._tf_chain_set_treble_booster(
      this.chain, 161, Number(values[0]), Number(values[1]), Number(values[2]),
      Number(values[3]), Number(values[4]),
    );
  }

  configureReelDistorted(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        values.length !== 6) {
      return;
    }
    this.module._tf_chain_set_reel_distorted(
      this.chain, ...values.map(Number),
    );
  }

  configureBritViceroy(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        values.length !== 7) {
      return;
    }
    this.module._tf_chain_set_brit_viceroy(
      this.chain, Number(values[0]), Number(values[1]) === 1 ? 1 : 0,
      Number(values[2]), Number(values[3]), Number(values[4]),
      Number(values[5]), Number(values[6]),
    );
  }

  configureDattorroReverb(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        values.length !== 5) {
      return;
    }
    this.module._tf_chain_set_dattorro_reverb(
      this.chain, Math.max(0, Math.min(2, Math.trunc(Number(values[0])))),
      Number(values[1]), Number(values[2]), Number(values[3]),
      Number(values[4]),
    );
  }

  configureThreeBandDrive(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        values.length !== 23) {
      return;
    }
    this.module._tf_chain_set_three_band_drive(
      this.chain, ...values.map((value, index) =>
        index >= 7 && index <= 12 ? Number(Boolean(value))
          : index === 15 ? Number(Number(value) === 4) : Number(value)),
    );
  }

  configureTwelveStringDoubler(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 4) {
      return;
    }
    this.module._tf_chain_set_twelve_string_doubler(
      this.chain, Number(values[0]), Number(values[1]),
      Number(values[2]), Number(values[3]),
    );
  }

  configureAudioDrivenSynth(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 9) {
      return;
    }
    this.module._tf_chain_set_audio_driven_synth(
      this.chain, ...values.map(Number),
    );
  }

  configureToneMasterTubeBiasTremolo(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 6) {
      return;
    }
    this.module._tf_chain_set_tone_master_tube_bias_tremolo(
      this.chain, ...values.map(Number),
    );
  }

  configureTapeEcho(values) {
    if (!this.module || !this.chain || !Array.isArray(values)) {
      return;
    }
    const extendedValues = values.length === 11
      ? [...values, 0, values[1], values[1], values[3], values[3]]
      : values;
    if (extendedValues.length !== 16) return;
    this.module._tf_chain_set_tape_echo(this.chain, ...extendedValues);
  }

  configureStereoCrossover(parameters) {
    if (!this.module || !this.chain || !parameters || typeof parameters !== "object") {
      return;
    }
    const values = Array.isArray(parameters)
      ? parameters.map(Number)
      : [
          Number(parameters.frequencyHz),
          parameters.frequencyMultiplier === "x10" ? 1 : 0,
          Number(parameters.lowLevelLeftDb),
          Number(parameters.lowLevelRightDb),
          Number(parameters.highLevelLeftDb),
          Number(parameters.highLevelRightDb),
          Number(parameters.lowPanLeft),
          Number(parameters.highPanLeft),
          Number(parameters.lowPanRight),
          Number(parameters.highPanRight),
          Number(parameters.levelDb),
          Number(parameters.balance),
        ];
    if (values.length !== 12 || !values.every(Number.isFinite)) return;
    this.xvrBuffer ||= this.module._malloc(12 * Float32Array.BYTES_PER_ELEMENT);
    if (!this.xvrBuffer) throw new Error("Could not allocate crossover settings.");
    this.module.HEAPF32.set(values, this.xvrBuffer >>> 2);
    this.module._tf_chain_set_stereo_crossover(this.chain, this.xvrBuffer);
  }

  loadConvolutionIR(message) {
    const requestId = Number(message.requestId);
    let pointer = 0;
    try {
      const frames = Number(message.frames);
      const channels = Number(message.channels);
      const sampleRate = Number(message.sampleRate);
      if (!Number.isInteger(frames) || frames < 1 || frames > 480000 ||
          ![1, 2].includes(channels) || !Number.isInteger(sampleRate) ||
          sampleRate < 8000 || sampleRate > 192000 ||
          !(message.left instanceof ArrayBuffer) ||
          (channels === 2 && !(message.right instanceof ArrayBuffer))) {
        throw new Error("The convolution IR message has an unsupported WAV shape or sample rate.");
      }
      const left = new Float32Array(message.left);
      const right = channels === 2 ? new Float32Array(message.right) : null;
      if (left.length !== frames || (right && right.length !== frames)) {
        throw new Error("The convolution IR channel lengths do not match its frame count.");
      }
      const sampleCount = frames * channels;
      pointer = this.module._malloc(sampleCount * Float32Array.BYTES_PER_ELEMENT);
      if (!pointer) throw new Error("The fixed WASM heap has no room for the selected convolution IR.");
      const heap = this.module.HEAPF32;
      const offset = pointer >>> 2;
      for (let frame = 0; frame < frames; frame += 1) {
        heap[offset + frame * channels] = left[frame];
        if (right) heap[offset + frame * channels + 1] = right[frame];
      }
      const loaded = this.module._tf_chain_load_convolution_reverb_ir(
        this.chain, pointer, frames, channels, sampleRate,
      );
      if (loaded !== 1) {
        throw new Error("The selected IR is invalid or exceeds the 480,000-frame target-rate limit.");
      }
      this.port.postMessage({
        type: "convolution-ir-loaded",
        requestId,
        version: Number(message.version),
        frames,
        channels,
        sampleRate,
      });
    } catch (error) {
      this.port.postMessage({
        type: "convolution-ir-error",
        requestId,
        version: Number(message.version),
        message: error instanceof Error ? error.message : String(error),
      });
    } finally {
      if (pointer) this.module._free(pointer);
    }
  }

  loadCabinetIR(message) {
    const requestId = Number(message.requestId);
    let pointer = 0;
    try {
      if (this.active) {
        throw new Error("Stop playback before replacing the Cabinet IR.");
      }
      const frames = Number(message.frames);
      const channels = Number(message.channels);
      const sampleRate = Number(message.sampleRate);
      const bitsPerSample = Number(message.bitsPerSample);
      if (!Number.isInteger(frames) || frames < 1 || frames > sampleRate * 2 ||
          ![1, 2].includes(channels) || !Number.isInteger(sampleRate) ||
          sampleRate < 8000 || sampleRate > 192000 ||
          ![16, 24, 32].includes(bitsPerSample) ||
          !(message.samples instanceof ArrayBuffer)) {
        throw new Error("Cabinet IR requires mono or stereo WAV at 8–192 kHz, up to two seconds, PCM16/24/32 or Float32.");
      }
      const samples = new Float32Array(message.samples);
      if (samples.length !== frames * channels) {
        throw new Error("Cabinet IR sample count does not match the WAV frame and channel shape.");
      }
      pointer = this.module._malloc(samples.length * Float32Array.BYTES_PER_ELEMENT);
      if (!pointer) throw new Error("The fixed WASM heap has no room for the Cabinet IR.");
      this.module.HEAPF32.set(samples, pointer >>> 2);
      const loaded = this.module._tf_chain_load_cabinet_ir(
        this.chain, pointer, frames, channels, sampleRate, bitsPerSample,
      );
      if (loaded !== 1) {
        throw new Error("The WASM processor rejected this Cabinet IR format.");
      }
      this.port.postMessage({
        type: "cabinet-ir-loaded",
        requestId,
        version: Number(message.version),
        frames,
        channels,
        sampleRate,
        bitsPerSample,
        latencyFrames: this.module._tf_chain_cabinet_ir_latency_frames(),
        normalizationGain: this.module._tf_chain_cabinet_ir_normalization_gain(this.chain),
        memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
        effectMemoryBytes: this.module._tf_chain_effect_memory_bytes(this.chain, 100),
        wasmMemoryBytes: this.module.HEAPF32.buffer.byteLength,
      });
    } catch (error) {
      this.port.postMessage({
        type: "cabinet-ir-error",
        requestId,
        version: Number(message.version),
        message: error instanceof Error ? error.message : String(error),
      });
    } finally {
      if (pointer) this.module._free(pointer);
    }
  }

  getNamSlotState(slotIndex) {
    return Number.isInteger(slotIndex) && slotIndex >= 0 &&
      slotIndex < this.namSlots.length
      ? this.namSlots[slotIndex] : null;
  }

  loadNamModelDocument(message) {
    const slotIndex = message.slotIndex === undefined ? 0 : message.slotIndex;
    const slotState = this.getNamSlotState(slotIndex);
    const requestId = Number(message.requestId);
    const documentBuffer = message.buffer;
    const requestedInputCompensationDb =
      message.inputCompensationDb === undefined && slotState
        ? slotState.inputCompensationDb : message.inputCompensationDb;
    const requestedToneTiltGainDb =
      message.toneTiltGainDb === undefined && slotState
        ? slotState.toneTiltGainDb : message.toneTiltGainDb;
    const requestedModelQuality = message.modelQuality === undefined
      ? "full" : message.modelQuality;
    const requestedModelFileSha256 = message.modelFileSha256 === undefined
      ? "" : message.modelFileSha256;
    const requestedNamPostProcessing = message.namPostProcessing === undefined && slotState
      ? slotState.postProcessing : message.namPostProcessing;
    if (!slotState || !this.ready || !this.module || !this.chain ||
        !this.module.HEAPU8 ||
        typeof this.module._tf_chain_load_nam_slot_document_with_post_processing !== "function" ||
        typeof this.module._tf_chain_nam_slot_slimmable_quality_applied !== "function" ||
        typeof this.module._tf_chain_set_nam_slot_tone_tilt_gain_db !== "function") {
      this.port.postMessage({
        type: "nam-model-load-result", requestId, accepted: false,
        slotIndex,
        message: slotState ? "The shared NAM audio chain is not ready."
          : "NAM slot index is outside the supported range.",
      });
      return;
    }
    if (requestedModelQuality !== "full" && requestedModelQuality !== "lite") {
      this.port.postMessage({
        type: "nam-model-load-result", requestId, accepted: false,
        slotIndex,
        message: "NAM model quality must be Full or Lite.",
      });
      return;
    }
    if (requestedModelFileSha256 !== "" &&
        (typeof requestedModelFileSha256 !== "string" ||
         !/^[0-9a-f]{64}$/.test(requestedModelFileSha256))) {
      this.port.postMessage({
        type: "nam-model-load-result", requestId, accepted: false,
        slotIndex,
        message: "NAM model identity must be a lowercase SHA-256 digest.",
      });
      return;
    }
    if (requestedModelQuality === "lite" &&
        !/^[0-9a-f]{64}$/.test(requestedModelFileSha256)) {
      this.port.postMessage({
        type: "nam-model-load-result", requestId, accepted: false,
        slotIndex,
        message: "Lite quality requires the exact SHA-256 of the selected NAM file.",
      });
      return;
    }
    if (this.active) {
      this.port.postMessage({
        type: "nam-model-load-result", requestId, accepted: false,
        slotIndex,
        message: "Stop playback before loading or replacing a NAM model.",
      });
      return;
    }
    if (!(documentBuffer instanceof ArrayBuffer) ||
        documentBuffer.byteLength === 0 ||
        documentBuffer.byteLength > 16 * 1024 * 1024) {
      this.port.postMessage({
        type: "nam-model-load-result", requestId, accepted: false,
        slotIndex,
        message: "Choose a non-empty NAM document no larger than 16 MiB.",
      });
      return;
    }
    if (typeof requestedInputCompensationDb !== "number" ||
        !Number.isFinite(requestedInputCompensationDb) ||
        requestedInputCompensationDb < -24 || requestedInputCompensationDb > 24) {
      this.port.postMessage({
        type: "nam-model-load-result", requestId, accepted: false,
        slotIndex,
        message: "NAM input compensation must be finite and between -24 and +24 dB.",
      });
      return;
    }
    if (typeof requestedToneTiltGainDb !== "number" ||
        !Number.isFinite(requestedToneTiltGainDb) ||
        requestedToneTiltGainDb < -6 || requestedToneTiltGainDb > 6) {
      this.port.postMessage({
        type: "nam-model-load-result", requestId, accepted: false,
        slotIndex,
        message: "Per-NAM Tone Tilt must be finite and between -6 and +6 dB.",
      });
      return;
    }
    if (!validNamPostProcessingSettings(requestedNamPostProcessing)) {
      this.port.postMessage({
        type: "nam-model-load-result", requestId, accepted: false,
        slotIndex,
        message: "NAM normalization and Amp EQ settings are invalid.",
      });
      return;
    }

    let pointer = 0;
    let settingsPointer = 0;
    let modelIdentityPointer = 0;
    let accepted = false;
    let failureMessage = "The shared NAM chain rejected this model.";
    try {
      pointer = this.module._malloc(documentBuffer.byteLength);
      if (!pointer) throw new Error("The bounded WASM heap has no room for this NAM file.");
      const postProcessingValues = namPostProcessingValues(
        requestedNamPostProcessing, requestedToneTiltGainDb,
      );
      settingsPointer = this.module._malloc(
        postProcessingValues.length * Float32Array.BYTES_PER_ELEMENT,
      );
      if (!settingsPointer) {
        throw new Error("The bounded WASM heap has no room for NAM processing settings.");
      }
      this.module.HEAPU8.set(new Uint8Array(documentBuffer), pointer);
      this.module.HEAPF32.set(postProcessingValues, settingsPointer >>> 2);
      let modelIdentityLength = 0;
      if (requestedModelFileSha256) {
        // The SHA-256 has already been constrained to lowercase ASCII hex.
        // Copy it directly because AudioWorkletGlobalScope does not guarantee
        // TextEncoder and this fixed-size identifier needs no UTF-8 machinery.
        modelIdentityLength = requestedModelFileSha256.length;
        modelIdentityPointer = this.module._malloc(modelIdentityLength);
        if (!modelIdentityPointer) {
          throw new Error("The bounded WASM heap has no room for NAM model identity.");
        }
        for (let index = 0; index < modelIdentityLength; index += 1) {
          this.module.HEAPU8[modelIdentityPointer + index] =
            requestedModelFileSha256.charCodeAt(index);
        }
      }
      accepted = this.module._tf_chain_load_nam_slot_document_with_post_processing(
        this.chain, slotIndex, pointer, documentBuffer.byteLength,
        settingsPointer, postProcessingValues.length,
        requestedModelQuality === "lite" ? 1 : 0,
        modelIdentityPointer, modelIdentityLength,
      ) === 1;
      if (accepted && this.module._tf_chain_set_nam_slot_input_compensation_db(
        this.chain, slotIndex, requestedInputCompensationDb,
      ) !== 1) {
        accepted = false;
        failureMessage = "The loaded NAM model rejected input compensation.";
      }
      if (accepted && this.module._tf_chain_set_nam_slot_tone_tilt_gain_db(
        this.chain, slotIndex, requestedToneTiltGainDb,
      ) !== 1) {
        accepted = false;
        failureMessage = "The loaded NAM model rejected per-pedal Tone Tilt.";
      }
      if (!accepted) {
        const errorPointer = this.module._tf_chain_nam_last_error_message(this.chain);
        failureMessage = errorPointer
          ? this.module.UTF8ToString(errorPointer)
          : "The shared NAM chain rejected this model.";
      }
    } catch (error) {
      failureMessage = error instanceof Error ? error.message : String(error);
    } finally {
      if (modelIdentityPointer) this.module._free(modelIdentityPointer);
      if (settingsPointer) this.module._free(settingsPointer);
      if (pointer) this.module._free(pointer);
    }
    if (accepted) {
      slotState.loaded = true;
      slotState.enabled = false;
      slotState.modelQuality = requestedModelQuality;
      slotState.slimmableQualityApplied =
        this.module._tf_chain_nam_slot_slimmable_quality_applied(
          this.chain, slotIndex,
        ) === 1;
      slotState.inputCompensationDb = requestedInputCompensationDb;
      slotState.toneTiltGainDb = requestedToneTiltGainDb;
      slotState.postProcessing = { ...requestedNamPostProcessing };
    }
    this.port.postMessage({
      type: "nam-model-load-result", requestId, accepted,
      slotIndex,
      message: accepted ? "NAM model loaded and starts bypassed." : failureMessage,
      slotLoaded: slotState.loaded,
      slotEnabled: slotState.enabled,
      enabled: slotState.enabled,
      modelQuality: slotState.modelQuality,
      slimmableQualityApplied: slotState.slimmableQualityApplied,
      inputCompensationDb: slotState.inputCompensationDb,
      toneTiltGainDb: slotState.toneTiltGainDb,
      namPostProcessing: { ...slotState.postProcessing },
      slotMemoryBytes: accepted
        ? this.module._tf_chain_nam_slot_memory_lower_bound_bytes(
          this.chain, slotIndex,
        ) : 0,
      modelMemoryBytes: accepted
        ? this.module._tf_chain_nam_memory_lower_bound_bytes(this.chain) : 0,
      activeNamSlotCount: this.module._tf_chain_active_nam_slot_count(this.chain),
      chainMemoryBytes: this.module._tf_chain_memory_bytes(this.chain),
      wasmMemoryBytes: this.module.HEAPF32.buffer.byteLength,
    });
  }

  setNamModelEnabled(message) {
    const slotIndex = message.slotIndex === undefined ? 0 : message.slotIndex;
    const slotState = this.getNamSlotState(slotIndex);
    const requestId = Number(message.requestId);
    const enabled = message.enabled === true;
    const available = Boolean(slotState && this.ready && this.module && this.chain &&
      typeof this.module._tf_chain_set_nam_slot_enabled === "function");
    const accepted = Boolean(available &&
      this.module._tf_chain_set_nam_slot_enabled(
        this.chain, slotIndex, enabled ? 1 : 0,
      ) === 1);
    if (accepted) slotState.enabled = enabled;
    const errorPointer = !accepted && available
      ? this.module._tf_chain_nam_last_error_message(this.chain) : 0;
    this.port.postMessage({
      type: "nam-model-enable-result", requestId, accepted, slotIndex,
      enabled: slotState ? slotState.enabled : false,
      slotEnabled: slotState ? slotState.enabled : false,
      transitionFrames: accepted ? 256 : 0,
      activeNamSlotCount: available
        ? this.module._tf_chain_active_nam_slot_count(this.chain) : 0,
      captureSampleCount: this.captureOffset,
      statsSequence: this.stats ? Atomics.load(this.stats, 0) : 0,
      message: accepted ? "NAM enable state applied with the existing 256-frame transition."
        : errorPointer ? this.module.UTF8ToString(errorPointer)
          : "Load a NAM model into this slot before enabling it.",
      modelMemoryBytes: available
        ? this.module._tf_chain_nam_memory_lower_bound_bytes(this.chain) : 0,
      slotMemoryBytes: available
        ? this.module._tf_chain_nam_slot_memory_lower_bound_bytes(
          this.chain, slotIndex,
        ) : 0,
      chainMemoryBytes: available ? this.module._tf_chain_memory_bytes(this.chain) : 0,
      wasmMemoryBytes: available ? this.module.HEAPF32.buffer.byteLength : 0,
    });
  }

  setNamModelInputCompensation(message) {
    const slotIndex = message.slotIndex === undefined ? 0 : message.slotIndex;
    const slotState = this.getNamSlotState(slotIndex);
    const requestId = Number(message.requestId);
    const value = message.inputCompensationDb;
    const available = Boolean(slotState && this.ready && this.module && this.chain &&
      slotState.loaded &&
      typeof this.module._tf_chain_set_nam_slot_input_compensation_db === "function");
    const valid = typeof value === "number" && Number.isFinite(value) &&
      value >= -24 && value <= 24;
    const previousValue = slotState ? slotState.inputCompensationDb : 0;
    const accepted = Boolean(available && valid &&
      this.module._tf_chain_set_nam_slot_input_compensation_db(
        this.chain, slotIndex, value,
      ) === 1);
    if (accepted) slotState.inputCompensationDb = value;
    const errorPointer = !accepted && available && valid
      ? this.module._tf_chain_nam_last_error_message(this.chain) : 0;
    this.port.postMessage({
      type: "nam-model-input-compensation-result", requestId, accepted,
      slotIndex,
      inputCompensationDb: slotState ? slotState.inputCompensationDb : 0,
      transitionFrames: accepted && value !== previousValue ? 256 : 0,
      captureSampleCount: this.captureOffset,
      statsSequence: this.stats ? Atomics.load(this.stats, 0) : 0,
      modelMemoryBytes: available
        ? this.module._tf_chain_nam_memory_lower_bound_bytes(this.chain) : 0,
      slotMemoryBytes: available
        ? this.module._tf_chain_nam_slot_memory_lower_bound_bytes(
          this.chain, slotIndex,
        ) : 0,
      chainMemoryBytes: available ? this.module._tf_chain_memory_bytes(this.chain) : 0,
      wasmMemoryBytes: available ? this.module.HEAPF32.buffer.byteLength : 0,
      message: accepted ? "NAM compensation target accepted with a 256-frame input ramp."
        : errorPointer ? this.module.UTF8ToString(errorPointer)
          : "Load a NAM model into this slot and choose compensation from -24 to +24 dB.",
    });
  }

  setNamModelToneTilt(message) {
    const slotIndex = message.slotIndex === undefined ? 0 : message.slotIndex;
    const slotState = this.getNamSlotState(slotIndex);
    const requestId = Number(message.requestId);
    const value = message.toneTiltGainDb;
    const available = Boolean(slotState && this.ready && this.module && this.chain &&
      slotState.loaded &&
      typeof this.module._tf_chain_set_nam_slot_tone_tilt_gain_db === "function");
    const valid = typeof value === "number" && Number.isFinite(value) &&
      value >= -6 && value <= 6;
    const previousValue = slotState ? slotState.toneTiltGainDb : 0;
    const accepted = Boolean(available && valid &&
      this.module._tf_chain_set_nam_slot_tone_tilt_gain_db(
        this.chain, slotIndex, value,
      ) === 1);
    if (accepted) slotState.toneTiltGainDb = value;
    const errorPointer = !accepted && available && valid
      ? this.module._tf_chain_nam_last_error_message(this.chain) : 0;
    this.port.postMessage({
      type: "nam-model-tone-tilt-result", requestId, accepted,
      slotIndex,
      toneTiltGainDb: slotState ? slotState.toneTiltGainDb : 0,
      transitionFrames: accepted && value !== previousValue
        ? Math.round((globalThis.sampleRate || 48000) * 0.020) : 0,
      captureSampleCount: this.captureOffset,
      statsSequence: this.stats ? Atomics.load(this.stats, 0) : 0,
      modelMemoryBytes: available
        ? this.module._tf_chain_nam_memory_lower_bound_bytes(this.chain) : 0,
      slotMemoryBytes: available
        ? this.module._tf_chain_nam_slot_memory_lower_bound_bytes(
          this.chain, slotIndex,
        ) : 0,
      chainMemoryBytes: available ? this.module._tf_chain_memory_bytes(this.chain) : 0,
      wasmMemoryBytes: available ? this.module.HEAPF32.buffer.byteLength : 0,
      message: accepted ? "Per-NAM Tone Tilt target accepted with a 20 ms ramp."
        : errorPointer ? this.module.UTF8ToString(errorPointer)
          : "Load a NAM model into this slot and choose Tone Tilt from -6 to +6 dB.",
    });
  }

  setNamModelPostProcessing(message) {
    const slotIndex = message.slotIndex === undefined ? 0 : message.slotIndex;
    const slotState = this.getNamSlotState(slotIndex);
    const requestId = Number(message.requestId);
    const settings = message.namPostProcessing;
    const applied = slotState
      ? this.applyNamPostProcessingSettings(
        settings, slotState.toneTiltGainDb, slotIndex,
      )
      : { accepted: false, transitionFrames: 0,
        namPostProcessing: null,
        message: "NAM slot index is outside the supported range." };
    const accepted = applied.accepted === true;
    const available = Boolean(slotState && this.ready && this.module &&
      this.chain && slotState.loaded);
    this.port.postMessage({
      type: "nam-model-post-processing-result", requestId, accepted,
      slotIndex,
      namPostProcessing: applied.namPostProcessing
        ? { ...applied.namPostProcessing }
        : slotState ? { ...slotState.postProcessing } : null,
      transitionFrames: accepted ? applied.transitionFrames : 0,
      captureSampleCount: this.captureOffset,
      statsSequence: this.stats ? Atomics.load(this.stats, 0) : 0,
      modelMemoryBytes: available
        ? this.module._tf_chain_nam_memory_lower_bound_bytes(this.chain) : 0,
      slotMemoryBytes: available
        ? this.module._tf_chain_nam_slot_memory_lower_bound_bytes(
          this.chain, slotIndex,
        ) : 0,
      chainMemoryBytes: available
        ? this.module._tf_chain_memory_bytes(this.chain) : 0,
      wasmMemoryBytes: available ? this.module.HEAPF32.buffer.byteLength : 0,
      message: applied.message,
    });
  }

  applyNamPostProcessingSettings(value, toneTiltGainDb, slotIndex = 0) {
    const slotState = this.getNamSlotState(slotIndex);
    const available = Boolean(slotState && this.ready && this.module && this.chain &&
      slotState.loaded &&
      typeof this.module._tf_chain_set_nam_slot_post_processing === "function" &&
      typeof this.module._tf_chain_nam_slot_post_processing_transition_frames === "function");
    if (!available || !validNamPostProcessingSettings(value)) {
      return { accepted: false, transitionFrames: 0,
        message: "The NAM model or its normalization/Amp EQ controls are unavailable." };
    }
    const disabledNormalizationTrimOnly =
      !slotState.postProcessing.normalization_enabled &&
      !value.normalization_enabled &&
      slotState.postProcessing.normalization_trim_db !==
        value.normalization_trim_db &&
      toneTiltGainDb === slotState.toneTiltGainDb &&
      Object.keys(value).every((key) => key === "normalization_trim_db" ||
        value[key] === slotState.postProcessing[key]);
    if (disabledNormalizationTrimOnly) {
      slotState.postProcessing = { ...value };
      return {
        accepted: true,
        transitionFrames: 0,
        namPostProcessing: { ...slotState.postProcessing },
        message: "Disabled normalization trim stored; audio remains unchanged.",
      };
    }
    const changed = !equalNamPostProcessingSettings(
      slotState.postProcessing, value,
    ) || toneTiltGainDb !== slotState.toneTiltGainDb;
    if (!changed) {
      return { accepted: true, transitionFrames: 0,
        namPostProcessing: { ...slotState.postProcessing } };
    }
    if (this.module._tf_chain_nam_slot_post_processing_transition_frames(
      this.chain, slotIndex,
    ) > 0) {
      return { accepted: false, transitionFrames: 0,
        message: "Wait for the current NAM output processing fade to finish." };
    }

    const values = namPostProcessingValues(value, toneTiltGainDb);
    const pointer = this.module._malloc(
      values.length * Float32Array.BYTES_PER_ELEMENT,
    );
    if (!pointer) {
      return { accepted: false, transitionFrames: 0,
        message: "The bounded WASM heap has no room for NAM processing settings." };
    }
    let accepted = false;
    try {
      this.module.HEAPF32.set(values, pointer >>> 2);
      accepted = this.module._tf_chain_set_nam_slot_post_processing(
        this.chain, slotIndex, pointer, values.length,
      ) === 1;
    } finally {
      this.module._free(pointer);
    }
    if (accepted) slotState.postProcessing = { ...value };
    const errorPointer = !accepted
      ? this.module._tf_chain_nam_last_error_message(this.chain) : 0;
    return {
      accepted,
      transitionFrames: accepted
        ? Math.round((globalThis.sampleRate || 48000) * 0.025) : 0,
      namPostProcessing: { ...slotState.postProcessing },
      message: accepted
        ? "NAM normalization/Amp EQ applied with a 25 ms crossfade."
        : errorPointer
          ? this.module.UTF8ToString(errorPointer)
          : "NAM output processing settings were rejected.",
    };
  }

  configurePitchArpeggiator(values) {
    if (!this.module || !this.chain || !this.inputIndex || !Array.isArray(values) || values.length !== 31)
      return false;
    // Between callbacks the input buffer is idle until process() refills it.
    this.module.HEAPF32.set(values, this.inputIndex);
    this.module._tf_chain_set_pitch_arpeggiator(this.chain, this.inputIndex * 4, values.length);
    return true;
  }

  configurePitchSequence(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 44) return;
    // Allocate once during chain setup. Slider edits reuse the same 176 bytes.
    this.pitchSequenceBuffer ||= this.module._malloc(44 * Float32Array.BYTES_PER_ELEMENT);
    if (!this.pitchSequenceBuffer) throw new Error("Could not allocate Pitch Sequence settings.");
    this.module.HEAPF32.set(values, this.pitchSequenceBuffer >>> 2);
    this.module._tf_chain_set_pitch_sequence(this.chain, this.pitchSequenceBuffer, values.length);
  }

  configurePolySustain(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 6) {
      return;
    }
    this.module._tf_chain_set_poly_sustain(
      this.chain, Number(values[0]), Number(values[1]), Number(values[2]),
      Number(values[3]), Number(values[4]), Number(values[5]) | 0,
    );
  }

  configureStepFilterDelay(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 33) {
      return;
    }
    const pointer = this.module._malloc(values.length * Float32Array.BYTES_PER_ELEMENT);
    if (!pointer) return;
    this.module.HEAPF32.set(values, pointer >>> 2);
    this.module._tf_chain_set_step_filter_delay(this.chain, pointer, values.length);
    this.module._free(pointer);
  }

  configureVolumePan(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 11) {
      return;
    }
    const pointer = this.module._malloc(values.length * Float32Array.BYTES_PER_ELEMENT);
    if (!pointer) return;
    this.module.HEAPF32.set(values, pointer >>> 2);
    this.module._tf_chain_set_volume_pan(this.chain, pointer, values.length);
    this.module._free(pointer);
  }

  configureStereoFilter(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length < 35 || values.length > 39) {
      return;
    }
    const pointer = this.module._malloc(values.length * Float32Array.BYTES_PER_ELEMENT);
    if (!pointer) return;
    this.module.HEAPF32.set(values, pointer >>> 2);
    this.module._tf_chain_set_stereo_filter(this.chain, pointer, values.length);
    this.module._free(pointer);
  }

  configureStepTremolo(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 20) {
      return;
    }
    const pointer = this.module._malloc(values.length * Float32Array.BYTES_PER_ELEMENT);
    if (!pointer) return;
    this.module.HEAPF32.set(values, pointer >>> 2);
    this.module._tf_chain_set_step_tremolo(this.chain, pointer, values.length);
    this.module._free(pointer);
  }

  configureDeluxeLooper(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 6) {
      return;
    }
    this.module._tf_chain_set_deluxe_looper_options(
      this.chain, Number(values[0]), Number(values[1]), Number(values[2]),
      Number(values[3]), Number(values[4]), Number(values[5]),
    );
  }

  configureChromaticPitchDelay(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 9) {
      return;
    }
    this.module._tf_chain_set_chromatic_pitch_delay(this.chain, ...values);
  }

  configureRhythmTapDelay(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 38) {
      return;
    }
    this.rhythmBuffer ||= this.module._malloc(38 * Float32Array.BYTES_PER_ELEMENT);
    if (!this.rhythmBuffer) throw new Error("Could not allocate Rhythm Tap settings.");
    this.module.HEAPF32.set(values, this.rhythmBuffer >>> 2);
    this.module._tf_chain_set_rhythm_tap_delay(this.chain, this.rhythmBuffer, values.length);
  }

  configureMonoGuitarSynth(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        (values.length !== 30 && values.length !== 44)) {
      return false;
    }
    const normalized = values.length === 44 ? values : [
      ...values, 0, 1, 1, 2, 3, 4, 1, 0.75, 0.5, 0.25, 0, 0, 0, 0,
    ];
    const pointer = this.module._malloc(normalized.length * Float32Array.BYTES_PER_ELEMENT);
    if (!pointer) return false;
    this.module.HEAPF32.set(normalized, pointer >>> 2);
    this.module._tf_chain_set_mono_guitar_synth(
      this.chain, pointer, normalized.length,
    );
    this.module._free(pointer);
    return true;
  }

  configureNoteGenerator(values) {
    if (!this.module || !this.chain || !this.inputIndex || !Array.isArray(values) || values.length !== 14)
      return false;
    // The setter copies before the next render refills the input buffer.
    this.module.HEAPF32.set(values, this.inputIndex);
    this.module._tf_chain_set_note_generator(this.chain, this.inputIndex * 4, values.length);
    return true;
  }

  configureFourOscGenerator(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 17) {
      return;
    }
    const pointer = this.module._malloc(values.length * Float32Array.BYTES_PER_ELEMENT);
    if (!pointer) return;
    this.module.HEAPF32.set(values, pointer >>> 2);
    this.module._tf_chain_set_four_osc_generator(this.chain, pointer, values.length);
    this.module._free(pointer);
  }

  configurePolyDetune(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 6) {
      return;
    }
    this.module._tf_chain_set_poly_detune(this.chain, ...values);
  }

  configurePedalDetune(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 2) {
      return;
    }
    this.module._tf_chain_set_pedal_detune(this.chain, ...values);
  }

  configureMutantFilter(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 10) {
      return;
    }
    this.module._tf_chain_set_mutant_filter(this.chain, ...values);
  }

  configureFractalChromaticPitch(values) {
    if (!this.chromaticTransfer?.send(this.chain, values)) return false;
    const index = EFFECTS.indexOf("fractal-chromatic-pitch");
    const effectMemoryBytes = this.module._tf_chain_effect_memory_bytes(
      this.chain, index,
    );
    this.port.postMessage({
      type: "effect-memory",
      index,
      effectMemoryBytes,
      memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
    });
    return true;
  }

  configureFractalDiatonicHarmonizer(parameters) {
    if (!this.module || !this.chain || !parameters || !Array.isArray(parameters.voices) ||
        parameters.voices.length !== 4) {
      return;
    }
    const notes = Array.isArray(parameters.customScaleNotes)
      ? parameters.customScaleNotes.slice(0, 8) : [0, 2, 4, 5, 7, 9, 11, 0];
    while (notes.length < 8) notes.push(0);
    const boundedNotes = notes.map((note) => Number(note) | 0);
    this.module._tf_chain_set_fractal_diatonic(
      this.chain, Number(parameters.voiceCount ?? 2), Number(parameters.key ?? 0),
      Number(parameters.scale ?? 0), Number(parameters.mix ?? 0.5),
      Number(parameters.glideMs ?? 0), parameters.learn ? 1 : 0,
      parameters.pitchQuantize === "stepped" ? 1 : 0,
    );
    this.module._tf_chain_set_fractal_diatonic_external_guide(
      this.chain, parameters.externalGuide ? 1 : 0,
    );
    this.module._tf_chain_set_fractal_diatonic_custom_scale(
      this.chain, Number(parameters.customScaleCount ?? 7), ...boundedNotes,
    );
    parameters.voices.forEach((voice, index) => {
      const item = voice || {};
      this.module._tf_chain_set_fractal_diatonic_voice(
        this.chain, index, Number(item.harmonySteps ?? 0),
        Number(item.detuneCents ?? 0), Number(item.level ?? 0),
        Number(item.pan ?? 0), Number(item.delayMs ?? 0),
        Number(item.feedback ?? 0),
      );
    });
  }

  configureFractalThreeVoiceSynth(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        (values.length !== 34 && values.length < 35 || values.length > 37 &&
         values.length !== 38 && values.length !== 39 &&
         values.length !== 40)) {
      return;
    }
    this.triBuffer ||= this.module._malloc(40 * Float32Array.BYTES_PER_ELEMENT);
    if (!this.triBuffer) throw new Error("Could not allocate synth settings.");
    this.module.HEAPF32.set(values, this.triBuffer >>> 2);
    this.module._tf_chain_set_fractal_three_voice_synth(this.chain, this.triBuffer, values.length);
  }

  configureToneMasterSmallHall(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        values.length !== 9) {
      return;
    }
    const pointer = this.module._malloc(values.length * Float32Array.BYTES_PER_ELEMENT);
    if (!pointer) return;
    this.module.HEAPF32.set(values, pointer >>> 2);
    this.module._tf_chain_set_tone_master_small_hall(
      this.chain, pointer, values.length,
    );
    this.module._free(pointer);
    if (this.captureControl) {
      this.port.postMessage({ type: "toneMasterSmallHall-edit", value: values[0],
        settings: values, offset: this.captureOffset });
    }
  }

  configureToneMasterModulatedLargeHall(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        values.length !== 9) {
      return;
    }
    const pointer = this.module._malloc(values.length * Float32Array.BYTES_PER_ELEMENT);
    if (!pointer) return;
    this.module.HEAPF32.set(values, pointer >>> 2);
    this.module._tf_chain_set_tone_master_modulated_large_hall(
      this.chain, pointer, values.length,
    );
    this.module._free(pointer);
    if (this.captureControl) {
      this.port.postMessage({ type: "toneMasterModulatedLargeHall-edit", value: values[0],
        settings: values, offset: this.captureOffset });
    }
  }

  configurePitchRingMod(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        values.length !== 5) {
      return;
    }
    this.module._tf_chain_set_pitch_ring_mod(this.chain, ...values);
  }

  configureResonator(values) {
    // Keep this 39-float payload order synchronized with WasmChain's setter.
    if (!this.module || !this.chain || !Array.isArray(values) ||
        values.length !== 39) {
      return;
    }
    const pointer = this.module._malloc(values.length * Float32Array.BYTES_PER_ELEMENT);
    if (!pointer) return;
    try {
      this.module.HEAPF32.set(values, pointer >>> 2);
      this.module._tf_chain_set_resonator(this.chain, pointer, values.length);
    } finally {
      this.module._free(pointer);
    }
  }

  configureStudioPanDelay(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        (values.length !== 6 && values.length !== 8 &&
         values.length !== 11 && values.length !== 15)) {
      return;
    }
    this.module._tf_chain_set_studio_pan_delay(
      this.chain, ...values.slice(0, 6), Number(values[6] || 0),
      Number(values[7] || 0), Number(values[8] || 0),
      Number(values[9] ?? 120), Number(values[10] ?? 4),
      Number(values[11] ?? 0.8), Number(values[12] ?? 0),
      Number(values[13] ?? 0), Number(values[14] ?? 0),
    );
  }

  configureEssexVibe(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        values.length !== 9) {
      return;
    }
    this.module._tf_chain_set_essex_vibe(this.chain, ...values);
  }

  configureEuclideanDelay(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        values.length !== 10) {
      return;
    }
    this.module._tf_chain_set_euclidean_delay(this.chain, ...values);
  }

  configureSynthTextureReverb(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        values.length !== 15) {
      return;
    }
    this.module._tf_chain_set_synth_texture_reverb(this.chain, ...values);
  }

  configurePrimeDrumMachine(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        (values.length !== 19 && values.length !== 23 && values.length !== 26 &&
         values.length !== 27)) {
      return;
    }
    // Older saved messages contain the original 19 controls, the 23-control
    // accent extension, or the 26-control Fill Select extension. Supply
    // project-authored defaults for the newer Next Pattern mode.
    const extendedValues = values.length === 19
      ? [...values, 4, 1, 0, 1, 2, 15, 0, 0]
      : values.length === 23
        ? [...values, 2, 15, 0, 0]
        : values.length === 26
          ? [...values, 0]
          : values;
    this.module._tf_chain_set_prime_drum_machine(this.chain, ...extendedValues);
  }

  configureEnhancer(values) {
    if (!this.module || !this.chain || !Array.isArray(values) ||
        (values.length !== 11 && values.length !== 17)) {
      return;
    }
    const pointer = this.controlBuffer;
    if (!pointer) return;
    this.module.HEAPF32.set(values, pointer >>> 2);
    this.module._tf_chain_set_enhancer(this.chain, pointer, values.length);
    return true;
  }

  configureTenTapDelay(values) {
    this.module._tf_chain_set_ten_tap_delay_options(
      this.chain, ...values.slice(0, 15), Number(values[25] ?? 0), Number(values[26] ?? 0));
    for (let i = 0; i < 10; i++)
      this.module._tf_chain_set_ten_tap_delay_level(this.chain, i, values[15 + i]);
  }

  configureResonantDelay(values) {
    if (!this.module || !this.chain || !Array.isArray(values) || values.length !== 5) {
      return;
    }
    const pointer = this.controlBuffer;
    if (!pointer) return;
    this.module.HEAPF32.set(values, pointer >>> 2);
    this.module._tf_chain_set_resonant_delay(this.chain, pointer, values.length);
    return true;
  }

  copyPendingLooperLayerChunk(frames) {
    // This loop writes only into the prepared WASM vector. It deliberately
    // avoids subarray(), slice(), and temporary arrays on every audio callback.
    const pending = this.pendingLooperLayerImport;
    if (!pending) return;
    const sampleCount = Math.min(1024, pending.sampleCount - pending.offsetSamples);
    const targetStart = pending.pointer >>> 2;
    const heap = this.module.HEAPF32;
    const began = nowMs();
    if (pending.samples) {
      for (let index = 0; index < sampleCount; index += 1) {
        heap[targetStart + pending.offsetSamples + index] =
          pending.samples[pending.offsetSamples + index];
      }
    } else {
      const byteStart = pending.dataOffset + pending.offsetSamples * 4;
      for (let index = 0; index < sampleCount; index += 1) {
        heap[targetStart + pending.offsetSamples + index] =
          pending.view.getFloat32(byteStart + index * 4, true);
      }
    }
    const elapsedMs = nowMs() - began;
    const callbackBudgetMs = frames * 1000 /
      (globalThis.sampleRate || 48000);
    pending.totalCopyMs += elapsedMs;
    pending.maxChunkCopyMs = Math.max(pending.maxChunkCopyMs, elapsedMs);
    pending.maxChunkBudgetPercent = Math.max(
      pending.maxChunkBudgetPercent,
      callbackBudgetMs > 0 ? elapsedMs * 100 / callbackBudgetMs : 0,
    );
    pending.copyChunks += 1;
    if (this.module._tf_chain_looper_advance_saved_file_layer(
      this.chain, pending.slot, sampleCount,
    ) === 0) {
      this.failPendingLooperLayerImport("The bounded layer transfer could not advance.");
      return;
    }
    pending.offsetSamples += sampleCount;
    if (pending.offsetSamples !== pending.sampleCount) return;
    if (this.module._tf_chain_looper_finish_saved_file_layer(
      this.chain, pending.slot,
    ) === 0) {
      this.failPendingLooperLayerImport("The completed layer did not pass its final size check.");
      return;
    }
    pending.samples = null;
    pending.view = null;
    this.pendingLooperLayerImport = null;
    const completion = pending.completionMessage;
    completion.layerCount = this.module._tf_chain_looper_saved_file_layer_count(this.chain);
    completion.effectMemoryBytes =
      this.module._tf_chain_effect_memory_bytes(this.chain, 60);
    completion.addedMemoryBytes = completion.effectMemoryBytes -
      pending.memoryBeforeBytes;
    completion.copyChunks = pending.copyChunks;
    completion.totalCopyMs = pending.totalCopyMs;
    completion.maxChunkCopyMs = pending.maxChunkCopyMs;
    completion.maxChunkBudgetPercent = pending.maxChunkBudgetPercent;
    completion.allocationMs = pending.allocationMs;
    this.port.postMessage(completion);
  }

  copyPendingLooperSlotImportChunk(frames) {
    // Read the transferred WAV directly into a bounded WASM scratch buffer.
    // At most 1,024 samples (4 KiB) are copied in one audio callback.
    const pending = this.pendingLooperSlotImport;
    if (!pending) return;
    const sampleCount = Math.min(1024, pending.sampleCount - pending.offsetSamples);
    const targetStart = pending.pointer >>> 2;
    const heap = this.module.HEAPF32;
    const began = nowMs();
    if (pending.samples) {
      for (let index = 0; index < sampleCount; index += 1) {
        heap[targetStart + pending.offsetSamples + index] =
          pending.samples[pending.offsetSamples + index];
      }
    } else {
      const byteStart = pending.dataOffset + pending.offsetSamples * 4;
      for (let index = 0; index < sampleCount; index += 1) {
        heap[targetStart + pending.offsetSamples + index] =
          pending.view.getFloat32(byteStart + index * 4, true);
      }
    }
    const elapsedMs = nowMs() - began;
    const callbackBudgetMs = frames * 1000 /
      (globalThis.sampleRate || 48000);
    pending.totalCopyMs += elapsedMs;
    pending.maxChunkCopyMs = Math.max(pending.maxChunkCopyMs, elapsedMs);
    pending.maxChunkBudgetPercent = Math.max(
      pending.maxChunkBudgetPercent,
      callbackBudgetMs > 0 ? elapsedMs * 100 / callbackBudgetMs : 0,
    );
    pending.copyChunks += 1;
    pending.offsetSamples += sampleCount;
    if (pending.offsetSamples !== pending.sampleCount) return;

    const commitStartedAt = nowMs();
    const accepted = this.module._tf_chain_looper_load_samples(
      this.chain, pending.pointer, pending.sampleCount,
    ) !== 0;
    pending.commitMs = nowMs() - commitStartedAt;
    pending.totalCopyMs += pending.commitMs;
    pending.commitBudgetPercent = callbackBudgetMs > 0
      ? pending.commitMs * 100 / callbackBudgetMs
      : 0;
    if (!accepted) {
      this.failPendingLooperSlotImport(
        "Stop Phrase Looper and use a slot matching this audio channel layout.",
      );
      return;
    }

    this.module._free(pending.pointer);
    pending.pointer = 0;
    pending.samples = null;
    pending.view = null;
    pending.wav = null;
    this.pendingLooperSlotImport = null;
    const completion = pending.completionMessage;
    completion.frames = this.module._tf_chain_looper_frames(this.chain);
    completion.channels = this.module._tf_chain_looper_channels(this.chain);
    completion.sampleRate = globalThis.sampleRate || 48000;
    completion.copyMs = pending.totalCopyMs;
    completion.totalCopyMs = pending.totalCopyMs;
    completion.copyChunks = pending.copyChunks;
    completion.maxChunkCopyMs = pending.maxChunkCopyMs;
    completion.maxChunkBudgetPercent = pending.maxChunkBudgetPercent;
    completion.commitMs = pending.commitMs;
    completion.commitBudgetPercent = pending.commitBudgetPercent;
    completion.allocationMs = pending.allocationMs;
    completion.effectMemoryBytes =
      this.module._tf_chain_effect_memory_bytes(this.chain, 60);
    this.completedLooperSlotImport = pending;
  }

  failPendingLooperSlotImport(error) {
    const pending = this.pendingLooperSlotImport;
    if (!pending) return;
    if (pending.pointer && this.module) this.module._free(pending.pointer);
    pending.pointer = 0;
    pending.samples = null;
    pending.view = null;
    pending.wav = null;
    this.pendingLooperSlotImport = null;
    const failure = pending.failureMessage;
    failure.error = error;
    failure.copyMs = pending.totalCopyMs;
    failure.copyChunks = pending.copyChunks;
    failure.maxChunkCopyMs = pending.maxChunkCopyMs;
    failure.maxChunkBudgetPercent = pending.maxChunkBudgetPercent;
    failure.commitMs = pending.commitMs;
    failure.commitBudgetPercent = pending.commitBudgetPercent;
    failure.allocationMs = pending.allocationMs;
    failure.transferredBytes = pending.transferBytes;
    failure.transientBufferBytes = pending.transferBytes + pending.sampleCount * 4;
    this.port.postMessage(failure);
  }

  cancelPendingLooperSlotImport() {
    const pending = this.pendingLooperSlotImport;
    if (!pending) return;
    if (pending.pointer && this.module) this.module._free(pending.pointer);
    pending.pointer = 0;
    pending.samples = null;
    pending.view = null;
    pending.wav = null;
    this.pendingLooperSlotImport = null;
  }

  failPendingLooperLayerImport(error) {
    const pending = this.pendingLooperLayerImport;
    if (!pending) return;
    this.module._tf_chain_looper_remove_saved_file_layer(
      this.chain, pending.slot,
    );
    this.pendingLooperLayerImport = null;
    pending.failureMessage.error = error;
    this.port.postMessage(pending.failureMessage);
  }

  setEffectEnabledState(index, value) {
    if (!Number.isInteger(index) || index < 0 || index >= EFFECTS.length ||
        !this.module || !this.chain) return false;
    this.enabled[index] = Boolean(value);
    const accepted = this.module._tf_chain_set_enabled(
      this.chain, index, this.enabled[index] ? 1 : 0,
    );
    if (!accepted) {
      this.enabled[index] = false;
      return false;
    }
    if (index === 21) {
      this.port.postMessage({
        type: "delay-enabled-state", index, value: this.enabled[index],
      });
    } else if (index === 5 ||
               EFFECTS_REQUIRING_MEMORY_REPORT_ON_ENABLE.has(EFFECTS[index])) {
      const effectMemoryBytes = this.module._tf_chain_effect_memory_bytes(
        this.chain, index,
      );
      this.port.postMessage({
        type: "effect-memory",
        index,
        effectMemoryBytes,
        memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
      });
    }
    return true;
  }

  onMessage(message) {
    if (!message || typeof message.type !== "string") return;
    if (message.type === "nam-model-load") {
      this.loadNamModelDocument(message);
      return;
    }
    if (message.type === "nam-model-enable") {
      this.setNamModelEnabled(message);
      return;
    }
    if (message.type === "nam-model-input-compensation") {
      this.setNamModelInputCompensation(message);
      return;
    }
    if (message.type === "nam-model-tone-tilt") {
      this.setNamModelToneTilt(message);
      return;
    }
    if (message.type === "nam-model-post-processing") {
      this.setNamModelPostProcessing(message);
      return;
    }
    if (message.type === "bass-rack-snapshot-start") {
      const buffer = message.buffer;
      const channels = Number(message.channels);
      const requestedSampleRate = Number(message.sampleRateHz);
      if (!this.ready || this.bassRackProducer ||
          typeof SharedArrayBuffer === "undefined" ||
          !(buffer instanceof SharedArrayBuffer) || channels !== this.channels ||
          !Number.isFinite(requestedSampleRate) ||
          Math.abs(requestedSampleRate - globalThis.sampleRate) > 0.5 ||
          typeof this.module?._tf_chain_multiband_compressor_band_gain_reduction_buffer !== "function") {
        this.port.postMessage({
          type: "bass-rack-snapshot-error",
          message: "Bass Rack analysis requires a ready matching Float32 audio chain and cross-origin-isolated browser.",
        });
        return;
      }
      try {
        this.bassRackProducer = new BassRackSnapshotProducer(buffer, {
          maxBlockFrames: MAX_BLOCK_FRAMES,
          preScratch: message.preScratch,
        });
      } catch (error) {
        this.port.postMessage({
          type: "bass-rack-snapshot-error",
          message: `Bass Rack snapshot setup failed: ${String(error?.message || error)}`,
        });
        return;
      }
      this.port.postMessage({
        type: "bass-rack-snapshot-started",
        sampleRateHz: globalThis.sampleRate,
        channels: this.channels,
      });
      return;
    }
    if (message.type === "bass-rack-snapshot-stop") {
      if (this.bassRackProducer) {
        this.bassRackProducer.dispose();
        this.bassRackProducer = null;
      }
      this.port.postMessage({ type: "bass-rack-snapshot-stopped" });
      return;
    }
    if (message.type === "session-recorder-start") {
      const buffer = message.buffer;
      if (!this.ready || typeof SharedArrayBuffer === "undefined" ||
          !(buffer instanceof SharedArrayBuffer) ||
          buffer.byteLength < Int32Array.BYTES_PER_ELEMENT * SESSION_HEADER.WORDS ||
          this.sessionRecorderActive) {
        this.port.postMessage({
          type: "session-recorder-error",
          message: "The paired recorder is unavailable or already active.",
        });
        return;
      }
      const control = new Int32Array(buffer, 0, SESSION_HEADER.WORDS);
      const channels = Atomics.load(control, SESSION_HEADER.CHANNELS);
      const dryChannels = Atomics.load(control, SESSION_HEADER.DRY_CHANNELS);
      const maximumFrames = Atomics.load(control, SESSION_HEADER.MAX_FRAMES);
      const capacityFrames = Atomics.load(control, SESSION_HEADER.CAPACITY_FRAMES);
      const requestedSampleRate = Number(message.sampleRate);
      const totalChannels = channels + dryChannels;
      const expectedBytes = Int32Array.BYTES_PER_ELEMENT * SESSION_HEADER.WORDS +
        capacityFrames * totalChannels * Float32Array.BYTES_PER_ELEMENT;
      if (channels !== this.channels || channels < 1 || channels > 2 ||
          dryChannels !== this.channels || message.dryChannels !== dryChannels ||
          maximumFrames <= 0 || maximumFrames > 0x7fffffff ||
          maximumFrames * channels * 2 + 36 > 0xffffffff ||
          maximumFrames * dryChannels * 2 + 36 > 0xffffffff ||
          capacityFrames < 2 || capacityFrames > (1 << 20) ||
          (capacityFrames & (capacityFrames - 1)) !== 0 ||
          !Number.isFinite(requestedSampleRate) ||
          Math.abs(requestedSampleRate - globalThis.sampleRate) > 0.5 ||
          buffer.byteLength !== expectedBytes ||
          Atomics.load(control, SESSION_HEADER.STATE) !== SESSION_STATE.IDLE) {
        const details = {
          channels,
          dryChannels,
          processorChannels: this.channels,
          maximumFrames,
          capacityFrames,
          requestedSampleRate,
          workletSampleRate: globalThis.sampleRate,
          bufferBytes: buffer.byteLength,
          expectedBytes,
          state: Atomics.load(control, SESSION_HEADER.STATE),
        };
        this.port.postMessage({
          type: "session-recorder-error",
          message: `The paired recording ring has invalid channels, rate, capacity, or state: ${JSON.stringify(details)}`,
        });
        return;
      }
      this.sessionRecorderControl = control;
      this.sessionRecorderSamples = new Float32Array(
        buffer, Int32Array.BYTES_PER_ELEMENT * SESSION_HEADER.WORDS,
      );
      this.sessionRecorderActive = true;
      Atomics.store(control, SESSION_HEADER.STATE, SESSION_STATE.RECORDING);
      this.port.postMessage({
        type: "session-recorder-started",
        channels,
        dryChannels,
        sampleRate: globalThis.sampleRate,
        maximumFrames,
        captureSampleCount: this.captureOffset,
      });
      return;
    }
    if (message.type === "session-recorder-stop") {
      if (this.sessionRecorderControl && this.sessionRecorderActive) {
        Atomics.store(
          this.sessionRecorderControl, SESSION_HEADER.STATE,
          SESSION_STATE.SEALED,
        );
        this.sessionRecorderActive = false;
        this.port.postMessage({
          type: "session-recorder-sealed",
          frames: Atomics.load(
            this.sessionRecorderControl, SESSION_HEADER.CAPTURED_FRAMES,
          ),
          droppedFrames: Atomics.load(
            this.sessionRecorderControl, SESSION_HEADER.DROPPED_FRAMES,
          ),
        });
      }
      return;
    }
    if (message.type === "dispose") {
      this.active = false;
      this.disposed = true;
      this.chromaticTransfer?.dispose();
      if (this.xvrBuffer) {
        this.module._free(this.xvrBuffer);
        this.xvrBuffer = 0;
      }
      if (this.octoBuffer) {
        this.module._free(this.octoBuffer);
        this.octoBuffer = 0;
      }
      if (this.tzfBuffer) {
        this.module._free(this.tzfBuffer);
        this.tzfBuffer = 0;
      }
      if (this.mercBuffer) {
        this.module._free(this.mercBuffer);
        this.mercBuffer = 0;
      }
      if (this.cloudBuffer) {
        this.module._free(this.cloudBuffer);
        this.cloudBuffer = 0;
      }
      if (this.triBuffer) {
        this.module._free(this.triBuffer);
        this.triBuffer = 0;
      }
      if (this.celestialBuffer) {
        this.module._free(this.celestialBuffer);
        this.celestialBuffer = 0;
      }
      if (this.rhythmBuffer) {
        this.module._free(this.rhythmBuffer);
        this.rhythmBuffer = 0;
      }
      if (this.pitchSequenceBuffer) {
        this.module._free(this.pitchSequenceBuffer);
        this.pitchSequenceBuffer = 0;
      }
      if (this.bassRackProducer) {
        this.bassRackProducer.dispose();
        this.bassRackProducer = null;
      }
      if (this.sessionRecorderControl && this.sessionRecorderActive) {
        Atomics.store(
          this.sessionRecorderControl, SESSION_HEADER.STATE,
          SESSION_STATE.SEALED,
        );
        this.sessionRecorderActive = false;
      }
      this.pendingLooperLayerImport = null;
      this.cancelPendingLooperSlotImport();
      if (this.module && this.chain &&
          typeof this.module._tf_chain_destroy === "function") {
        this.module._tf_chain_destroy(this.chain);
        this.chain = 0;
      }
      this.ready = false;
      this.port.postMessage({ type: "disposed" });
      return;
    }
    if (message.type === "looper-layer-cancel" && this.ready) {
      const pending = this.pendingLooperLayerImport;
      if (pending && pending.requestId === message.requestId) {
        this.module._tf_chain_looper_remove_saved_file_layer(
          this.chain, pending.slot,
        );
        this.pendingLooperLayerImport = null;
      }
      return;
    }
    if (message.type === "looper-slot-import-cancel" && this.ready) {
      if (this.pendingLooperSlotImport?.requestId === message.requestId) {
        this.cancelPendingLooperSlotImport();
      }
      return;
    }
    if (message.type === "test-barrier") {
      const effectIndex = Number(message.effectIndex);
      const hasEffectIndex = Number.isInteger(effectIndex) &&
        effectIndex >= 0 && effectIndex < EFFECTS.length &&
        this.module && this.chain;
      this.port.postMessage({
        type: "test-barrier-ack",
        token: message.token,
        active: this.active,
        primeRigWidthPercent: this.primeRigWidthPercent,
        processorEffectEnabled: hasEffectIndex
          ? Boolean(this.enabled[effectIndex])
          : undefined,
        effectEnabled: hasEffectIndex
          ? this.module._tf_chain_effect_enabled(this.chain, effectIndex) !== 0
          : undefined,
        inputPeak: hasEffectIndex
          ? this.module._tf_chain_meter_peak(this.chain, 0)
          : undefined,
      });
      return;
    }
    if (message.type === "test-effect-memory") {
      const index = Number(message.index);
      const bytes = this.module && this.chain && Number.isInteger(index)
        ? this.module._tf_chain_effect_memory_bytes(this.chain, index)
        : 0;
      this.port.postMessage({
        type: "test-effect-memory-result",
        token: message.token,
        index,
        bytes,
        threeBandDriveLatencyFrames: index === 163 && this.module && this.chain
          ? this.module._tf_chain_three_band_drive_latency_frames(this.chain)
          : 0,
        threeBandDriveTargetLatencyFrames: index === 163 && this.module && this.chain
          ? this.module._tf_chain_three_band_drive_target_latency_frames(this.chain)
          : 0,
        chainMemoryBytes: this.module && this.chain
          ? this.module._tf_chain_memory_bytes(this.chain) : 0,
        wasmMemoryBytes: this.module && this.chain
          ? this.module.HEAPF32.buffer.byteLength : 0,
        captureSampleCount: this.captureOffset,
      });
      return;
    }
    if (message.type === "test-pre-pedal-pitch-memory") {
      this.port.postMessage({
        type: "test-pre-pedal-pitch-memory-result",
        token: message.token,
        bytes: this.module && this.chain
          ? this.module._tf_chain_pre_pedal_pitch_memory_bytes(this.chain) : 0,
        latencySamples: this.module && this.chain
          ? this.module._tf_chain_pre_pedal_pitch_latency_samples(this.chain) : 0,
        chainMemoryBytes: this.module && this.chain
          ? this.module._tf_chain_memory_bytes(this.chain) : 0,
        wasmMemoryBytes: this.module && this.chain
          ? this.module.HEAPF32.buffer.byteLength : 0,
        captureSampleCount: this.captureOffset,
      });
      return;
    }
    if (message.type === "test-delay-range-state") {
      const index = EFFECTS.indexOf("delay");
      const ready = this.module && this.chain && index >= 0;
      this.port.postMessage({
        type: "test-delay-range-state-result",
        token: message.token,
        delayTimeMs: ready ? this.module._tf_chain_delay_time_ms(this.chain) : 0,
        effectMemoryBytes: ready
          ? this.module._tf_chain_effect_memory_bytes(this.chain, index) : 0,
        memoryBytes: ready ? this.module._tf_chain_memory_bytes(this.chain) : 0,
        wasmMemoryBytes: ready ? this.module.HEAPF32.buffer.byteLength : 0,
      });
      return;
    }
    if (message.type === "test-delay-stereo-wet-width-state") {
      const ready = this.module && this.chain;
      this.port.postMessage({
        type: "test-delay-stereo-wet-width-state-result",
        token: message.token,
        stereoWetWidth: ready
          ? this.module._tf_chain_delay_stereo_wet_width(this.chain) : 1,
      });
      return;
    }
    if (message.type === "active") {
      this.active = Boolean(message.value);
      if (!this.active && this.rigMove) this.finishRigMove();
      if (Number.isSafeInteger(message.token)) {
        this.port.postMessage({
          type: "active-ack",
          token: message.token,
          active: this.active,
        });
      }
    } else if (message.type === "inspect-enabled" && this.ready) {
      this.port.postMessage({ type: "enabled-state", value: this.enabled.slice() });
    } else if (message.type === "capture-reset") {
      this.captureOffset = 0;
      this.captureInputOffset = 0;
      this.captureComplete = false;
      this.captureInputComplete = false;
      this.captureStartOnInput = Boolean(message.startOnInput);
      this.captureStarted = !this.captureStartOnInput;
      this.resetChainAtCaptureStart =
        this.captureStartOnInput && Boolean(message.resetChainAtInput);
      this.testScheduledEffectEnable = null;
      if (this.captureControl) {
        Atomics.store(this.captureControl, 0, 0);
        Atomics.store(this.captureControl, 1, 0);
      }
      if (this.captureInputControl) {
        Atomics.store(this.captureInputControl, 0, 0);
        Atomics.store(this.captureInputControl, 1, 0);
      }
      if (Number.isSafeInteger(message.token)) {
        this.port.postMessage({ type: "capture-reset-applied", token: message.token });
      }
    } else if (message.type === "test-enable-at-capture-sample" && this.ready) {
      const index = message.index | 0;
      const sampleCount = Math.max(0, message.sampleCount | 0);
      if (index >= 0 && index < EFFECTS.length && this.capture &&
          this.captureControl && sampleCount >= this.captureOffset) {
        this.testScheduledEffectEnable = {
          index,
          value: Boolean(message.value),
          sampleCount,
        };
        this.port.postMessage({
          type: "test-effect-enable-scheduled",
          index,
          value: Boolean(message.value),
          sampleCount,
          captureSampleCount: this.captureOffset,
        });
      } else {
        this.port.postMessage({
          type: "test-effect-enable-schedule-error",
          index,
          sampleCount,
          captureSampleCount: this.captureOffset,
        });
      }
    } else if (message.type === "move-block" && this.ready) {
      const { from, to, requestId } = message;
      const next = moveRigBlock(this.rigOrder, from, to, this.enabled);
      const response = { type: "move-block-result", requestId, accepted: false,
        captureSampleCount: this.captureOffset, transitionFrames: 0 };
      if (this.rigMove || !next || !next.every((id, i) => id === message.next?.[i]) ||
          !this.rigOrder.every((id, i) => id === message.previous?.[i])) {
        this.port.postMessage(response);
        return;
      }
      this.rigMove = { from, next, order: rigProcessOrder(next), response, frames: 0 };
      if (!this.active) this.finishRigMove();
    } else if (message.type === "apply-versioned-preset" && this.ready) {
      const requested = message.enabled;
      const stageParameters = message.stageParameters;
      let appliedDeluxeLooperValues = null;
      let appliedChromaticPitchDelayValues = null;
      const tremoloIndex = BROWSER_PRESET_EFFECT_INDEX.tremolo;
      const hasOutputDsp = Object.prototype.hasOwnProperty.call(
        message, "outputDsp",
      );
      const hasStageOrder = Object.prototype.hasOwnProperty.call(
        message, "stageOrder",
      );
      const requestedProcessOrder = hasStageOrder
        ? buildPresetProcessOrder(
          message.stageOrder, EFFECTS.length,
          EFFECT_PIPELINE_EFFECT_COUNT, FOUR_OSC_GENERATOR_INDEX,
        ) : null;
      const stageOrderChangeAllowed = !this.rigMove && hasStageOrder &&
        requestedProcessOrder !== null && canApplyPresetProcessOrder({
          pipelineOrder: this.pipelineProcessOrder,
          extraOrder: this.extraProcessOrder,
        }, requestedProcessOrder, this.active);
      const hasNamEnabled = Object.prototype.hasOwnProperty.call(
        message, "namEnabled",
      );
      const hasNamSlots = Object.prototype.hasOwnProperty.call(
        message, "namSlots",
      );
      const hasNamInputCompensation = Object.prototype.hasOwnProperty.call(
        message, "namInputCompensationDb",
      );
      const hasNamToneTilt = Object.prototype.hasOwnProperty.call(
        message, "namToneTiltGainDb",
      );
      const hasNamPostProcessing = Object.prototype.hasOwnProperty.call(
        message, "namPostProcessing",
      );
      const requestedNamEnabled = message.namEnabled;
      const requestedNamInputCompensationDb = message.namInputCompensationDb;
      const requestedNamToneTiltGainDb = message.namToneTiltGainDb;
      const requestedNamPostProcessing = message.namPostProcessing;
      const requestedNamSlots = message.namSlots;
      const requestedOutputDsp = message.outputDsp;
      const namSlot0 = this.namSlots[0];
      const namSlotRequestKeys = [
        "enabled", "inputCompensationDb", "toneTiltGainDb", "postProcessing",
      ];
      const namSlotsShapeValid = !hasNamSlots || (
        Array.isArray(requestedNamSlots) &&
        requestedNamSlots.length === this.namSlots.length &&
        requestedNamSlots.every((request, slotIndex) => {
          const slot = this.namSlots[slotIndex];
          const requestIsObject = request !== null &&
            typeof request === "object" && !Array.isArray(request);
          const hasExactSlotKeys = requestIsObject &&
            Object.keys(request).length === namSlotRequestKeys.length &&
            namSlotRequestKeys.every((key) =>
              Object.prototype.hasOwnProperty.call(request, key));
          if (!hasExactSlotKeys) return false;
          return typeof request.enabled === "boolean" &&
            (!request.enabled || slot.loaded) &&
            typeof request.inputCompensationDb === "number" &&
            Number.isFinite(request.inputCompensationDb) &&
            request.inputCompensationDb >= -24 &&
            request.inputCompensationDb <= 24 &&
            (slot.loaded || request.inputCompensationDb === 0) &&
            typeof request.toneTiltGainDb === "number" &&
            Number.isFinite(request.toneTiltGainDb) &&
            request.toneTiltGainDb >= -6 && request.toneTiltGainDb <= 6 &&
            (slot.loaded || request.toneTiltGainDb === 0) &&
            (request.postProcessing === null || (
              slot.loaded &&
              validNamPostProcessingSettings(request.postProcessing) &&
              typeof this.module._tf_chain_set_nam_slot_post_processing === "function" &&
              typeof this.module._tf_chain_nam_slot_post_processing_transition_frames === "function"
            ));
        }) &&
        (!hasNamEnabled || requestedNamEnabled === requestedNamSlots[0]?.enabled) &&
        (!hasNamInputCompensation ||
         requestedNamInputCompensationDb ===
           requestedNamSlots[0]?.inputCompensationDb) &&
        (!hasNamToneTilt ||
         requestedNamToneTiltGainDb === requestedNamSlots[0]?.toneTiltGainDb) &&
        (!hasNamPostProcessing ||
         (requestedNamSlots[0]?.postProcessing !== null &&
          equalNamPostProcessingSettings(
           requestedNamPostProcessing, requestedNamSlots[0]?.postProcessing,
          )))
      );
      const namSlotPostProcessingTransitionPending = hasNamSlots &&
        namSlotsShapeValid && requestedNamSlots.some((request, slotIndex) => {
          if (request.postProcessing === null ||
              !this.namSlots[slotIndex].loaded ||
              equalNamPostProcessingSettings(
                this.namSlots[slotIndex].postProcessing, request.postProcessing,
              )) return false;
          return this.module._tf_chain_nam_slot_post_processing_transition_frames(
            this.chain, slotIndex,
          ) > 0;
        });
      const namInputCompensationValid = !hasNamInputCompensation || (
        typeof requestedNamInputCompensationDb === "number" &&
        Number.isFinite(requestedNamInputCompensationDb) &&
        requestedNamInputCompensationDb >= -24 &&
        requestedNamInputCompensationDb <= 24 &&
        (namSlot0.loaded || requestedNamInputCompensationDb === 0)
      );
      const namToneTiltValid = !hasNamToneTilt || (
        typeof requestedNamToneTiltGainDb === "number" &&
        Number.isFinite(requestedNamToneTiltGainDb) &&
        requestedNamToneTiltGainDb >= -6 &&
        requestedNamToneTiltGainDb <= 6 &&
        (namSlot0.loaded || requestedNamToneTiltGainDb === 0)
      );
      const namPostProcessingValid = !hasNamPostProcessing || (
        namSlot0.loaded &&
        validNamPostProcessingSettings(requestedNamPostProcessing) &&
        typeof this.module._tf_chain_set_nam_slot_post_processing === "function" &&
        typeof this.module._tf_chain_nam_slot_post_processing_transition_frames === "function"
      );
      const namPostProcessingChanged = hasNamPostProcessing &&
        validNamPostProcessingSettings(requestedNamPostProcessing) &&
        !equalNamPostProcessingSettings(
          namSlot0.postProcessing, requestedNamPostProcessing,
        );
      const namPostProcessingTransitionPending =
        namPostProcessingChanged && namSlot0.loaded &&
        this.module && this.chain &&
        typeof this.module._tf_chain_nam_slot_post_processing_transition_frames === "function" &&
        this.module._tf_chain_nam_slot_post_processing_transition_frames(
          this.chain, 0,
        ) > 0;
      const outputDspValid = !hasOutputDsp ||
        validOutputDspSettings(requestedOutputDsp, this.channels);
      const hasObject = (value) => value !== null &&
        typeof value === "object" && !Array.isArray(value);
      const hasExactKeys = (value, keys) => hasObject(value) &&
        Object.keys(value).length === keys.length &&
        keys.every((key) => Object.prototype.hasOwnProperty.call(value, key));
      const cleanBoostKeys = ["gain_db"];
      const compressorKeys = [
        "threshold_db", "ratio", "knee_db", "attack_ms", "release_ms",
        "makeup_db", "mix",
      ];
      const compressor = stageParameters?.compressor;
      const compressorValues = hasObject(compressor)
        ? compressorKeys.map((key) => compressor[key]) : [];
      const compressorBounds = [
        [-60, 0], [1, 20], [0, 18], [0.1, 200], [5, 2000], [-12, 18], [0, 1],
      ];
      const compressorValid = hasExactKeys(compressor, compressorKeys) &&
        compressorValues.every((value, index) => {
          const [minimum, maximum] = compressorBounds[index];
          return typeof value === "number" && Number.isFinite(value) &&
            value >= minimum && value <= maximum;
        });
      const delayKeys = ["time_ms", "feedback", "mix"];
      const delayV2Keys = [...delayKeys, "stereo_wet_width"];
      const gruntBoostKeys = ["gain_db"];
      const dattorroValues = stageParameters?.["dattorro-reverb"];
      const envelopeWahParameters = stageParameters?.["envelope-wah"];
      const guitarGraphicEQParameters = stageParameters?.["guitar-graphic-eq"];
      const toneTiltParameters = stageParameters?.["tone-tilt"];
      const threeBandDriveParameters = stageParameters?.["three-band-drive"];
      const monoGuitarSynthParameters = stageParameters?.["mono-guitar-synth"];
      const bassAttackSoftenerParameters =
        stageParameters?.["bass-attack-softener"];
      const polyPitchParameters = stageParameters?.["poly-pitch"];
      const numericStagesValid = Object.keys(NUMERIC_KEYS).every(id => {
        const index = BROWSER_PRESET_EFFECT_INDEX[id];
        return stageParameters?.[id] === undefined
          ? !requested?.[index] && !requestedProcessOrder?.stageOrder.includes(index)
          : validNumericStage(id, stageParameters[id]) &&
            (!stageParameters[id].external_right || this.channels === 2);
      });
      const pickBurstParameters = stageParameters?.["pick-burst"];
      const toneTiltGainDb = hasObject(toneTiltParameters)
        ? toneTiltParameters.gain_db : Number.NaN;
      const multibandCompressorParameters =
        stageParameters?.["multiband-compressor"];
      const presetSchemaVersion = message.schemaVersion;
      const presetSchemaVersionValid = Number.isInteger(presetSchemaVersion) &&
        presetSchemaVersion >= 2 && presetSchemaVersion <= 13;
      const monoGuitarSynthValues = monoGuitarSynthParameters === undefined
        ? null : monoGuitarSynthValuesFromPresetParameters(
          monoGuitarSynthParameters,
        );
      const monoGuitarSynthValid = monoGuitarSynthParameters === undefined ||
        monoGuitarSynthValues !== null;
      const bassAttackSoftenerKeys = [
        "sensitivity", "softening", "tone_hz", "mix", "level_db",
        "smoothing_ms",
      ];
      const bassAttackSoftenerValues = hasObject(bassAttackSoftenerParameters)
        ? bassAttackSoftenerKeys.map((key) => bassAttackSoftenerParameters[key])
        : [];
      const bassAttackSoftenerBounds = [
        [0.25, 4], [0, 1], [800, 18000], [0, 1], [-24, 12], [0, 100],
      ];
      const bassAttackSoftenerValid =
        bassAttackSoftenerParameters === undefined || (
          presetSchemaVersion >= 11 &&
          hasExactKeys(bassAttackSoftenerParameters, bassAttackSoftenerKeys) &&
          bassAttackSoftenerValues.every((value, index) => {
            const [minimum, maximum] = bassAttackSoftenerBounds[index];
            return typeof value === "number" && Number.isFinite(value) &&
              value >= minimum && value <= maximum;
          })
        );
      const pickBurstKeys = [
        "threshold_db", "decay_ms", "power", "tone_hz", "mix", "level_db",
      ];
      const pickBurstValues = hasObject(pickBurstParameters)
        ? pickBurstKeys.map((key) => pickBurstParameters[key]) : [];
      const pickBurstBounds = [
        [-48, -6], [80, 1200], [0, 1], [300, 12000], [0, 1], [-24, 12],
      ];
      const pickBurstValid = pickBurstParameters === undefined || (
        presetSchemaVersion >= 12 &&
        hasExactKeys(pickBurstParameters, pickBurstKeys) &&
        pickBurstValues.every((value, index) => {
          const [minimum, maximum] = pickBurstBounds[index];
          return typeof value === "number" && Number.isFinite(value) &&
            value >= minimum && value <= maximum;
        })
      );
      const polyPitchValid = polyPitchParameters === undefined || (
        presetSchemaVersion >= 13 &&
        validNumericStage("poly-pitch", polyPitchParameters)
      );
      const multibandCompressorValues =
        multibandCompressorParameters === undefined
          ? null
          : this.mergeMultibandCompressorParameters(
            multibandCompressorParameters, presetSchemaVersion, "preset",
          );
      const cleanBoostDb = hasObject(stageParameters?.["clean-boost"])
        ? stageParameters["clean-boost"].gain_db : Number.NaN;
      const delay = stageParameters?.delay;
      const delayStereoWetWidth = hasObject(delay) &&
        Object.prototype.hasOwnProperty.call(delay, "stereo_wet_width")
        ? delay.stereo_wet_width : 1;
      const gruntBoost = stageParameters?.["grunt-boost-project-authored"];
      const gruntBoostDb = hasObject(gruntBoost)
        ? gruntBoost.gain_db : Number.NaN;
      const dattorroValid = Array.isArray(dattorroValues) &&
        dattorroValues.length === 5 &&
        dattorroValues.every((value) => typeof value === "number" &&
          Number.isFinite(value)) &&
        Number.isInteger(dattorroValues[0]) &&
        dattorroValues[0] >= 0 && dattorroValues[0] <= 2 &&
        dattorroValues[1] >= 0.2 && dattorroValues[1] <= 10 &&
        dattorroValues[2] >= 0 && dattorroValues[2] <= 100 &&
        dattorroValues[3] >= 0 && dattorroValues[3] <= 100 &&
        dattorroValues[4] >= 0 && dattorroValues[4] <= 100;
      const envelopeWahKeys = [
        "sensitivity", "minimum_hz", "maximum_hz", "resonance_q",
        "level_db", "attack_ms", "release_ms", "smoothing_ms",
        "direction", "filter_mode", "voicing",
      ];
      const envelopeWahValues = hasObject(envelopeWahParameters)
        ? [
          envelopeWahParameters.sensitivity,
          envelopeWahParameters.minimum_hz,
          envelopeWahParameters.maximum_hz,
          envelopeWahParameters.resonance_q,
          envelopeWahParameters.level_db,
          envelopeWahParameters.attack_ms,
          envelopeWahParameters.release_ms,
          envelopeWahParameters.smoothing_ms,
          ["up", "down"].indexOf(envelopeWahParameters.direction),
          ["lowpass", "bandpass", "highpass"].indexOf(envelopeWahParameters.filter_mode),
          ["custom", "classic-funk", "soft-soul", "fast-quack", "wide-sweep",
            "dark-vowel", "reverse-funk", "single-coils", "humbuckers"]
            .indexOf(envelopeWahParameters.voicing),
        ] : null;
      const envelopeWahBounds = [
        [0, 1], [20, 5000], [20, 30000], [0.7, 10], [-24, 12],
        [0, 2000], [0, 5000], [0, 1000], [0, 1], [0, 2], [0, 8],
      ];
      const envelopeWahValid = hasExactKeys(
        envelopeWahParameters, envelopeWahKeys,
      ) && envelopeWahValues.every((value, index) => {
        const [minimum, maximum] = envelopeWahBounds[index];
        const validType = index >= 8
          ? Number.isInteger(value)
          : typeof value === "number" && Number.isFinite(value);
        return validType && value >= minimum && value <= maximum;
      });
      const guitarGraphicEQKeys = [
        "layout", "bandwidth_mode", "outer_band_mode", "master_q", "gains_db",
      ];
      const guitarGraphicEQMasterQ = guitarGraphicEQParameters?.master_q;
      const guitarGraphicEQScaledMasterQ =
        typeof guitarGraphicEQMasterQ === "number"
          ? (guitarGraphicEQMasterQ - 0.25) * 20 : Number.NaN;
      const guitarGraphicEQGains = guitarGraphicEQParameters?.gains_db;
      const guitarGraphicEQValid = guitarGraphicEQParameters === undefined || (
        hasExactKeys(guitarGraphicEQParameters, guitarGraphicEQKeys) &&
        ["five", "seven", "ten"].includes(guitarGraphicEQParameters.layout) &&
        ["constant", "variable"].includes(guitarGraphicEQParameters.bandwidth_mode) &&
        ["peaking", "shelving"].includes(guitarGraphicEQParameters.outer_band_mode) &&
        typeof guitarGraphicEQMasterQ === "number" &&
        Number.isFinite(guitarGraphicEQMasterQ) &&
        guitarGraphicEQMasterQ >= 0.25 && guitarGraphicEQMasterQ <= 4 &&
        Math.abs(guitarGraphicEQScaledMasterQ -
          Math.round(guitarGraphicEQScaledMasterQ)) < 1e-6 &&
        Array.isArray(guitarGraphicEQGains) && guitarGraphicEQGains.length === 10 &&
        guitarGraphicEQGains.every((gain) => {
          const scaledGain = typeof gain === "number" ? gain * 2 : Number.NaN;
          return typeof gain === "number" && Number.isFinite(gain) &&
            gain >= -12 && gain <= 12 &&
            Math.abs(scaledGain - Math.round(scaledGain)) < 1e-6;
        })
      );
      const toneTiltValid = toneTiltParameters === undefined || (
        hasExactKeys(toneTiltParameters, ["gain_db"]) &&
        typeof toneTiltGainDb === "number" && Number.isFinite(toneTiltGainDb) &&
        toneTiltGainDb >= -6 && toneTiltGainDb <= 6
      );
      const legacyStageParameterKeys = [
        "compressor", "clean-boost", "delay", "grunt-boost-project-authored",
        "dattorro-reverb", "envelope-wah",
      ];
      const currentStageParameterKeys = [
        ...legacyStageParameterKeys, "guitar-graphic-eq",
      ];
      const toneTiltStageParameterKeys = [
        ...currentStageParameterKeys, "tone-tilt",
      ];
      const toneTiltAndMultibandStageParameterKeys = [
        ...toneTiltStageParameterKeys, "multiband-compressor",
      ];
      const toneTiltAndThreeBandStageParameterKeys = [
        ...toneTiltStageParameterKeys, "three-band-drive",
      ];
      const toneTiltAndMultibandAndThreeBandStageParameterKeys = [
        ...toneTiltAndMultibandStageParameterKeys, "three-band-drive",
      ];
      const stageParametersWithoutOptionalSynthEffects = hasObject(stageParameters)
        ? Object.fromEntries(Object.entries(stageParameters).filter(
          ([key]) => key !== "mono-guitar-synth" &&
            key !== "bass-attack-softener" && key !== "pick-burst" &&
            !Object.hasOwn(NUMERIC_KEYS, key),
        )) : stageParameters;
      const stageParameterShapeValid =
        hasExactKeys(stageParametersWithoutOptionalSynthEffects,
          legacyStageParameterKeys) ||
        hasExactKeys(stageParametersWithoutOptionalSynthEffects,
          currentStageParameterKeys) ||
        hasExactKeys(stageParametersWithoutOptionalSynthEffects,
          toneTiltStageParameterKeys) ||
        hasExactKeys(stageParametersWithoutOptionalSynthEffects,
          toneTiltAndMultibandStageParameterKeys) ||
        hasExactKeys(stageParametersWithoutOptionalSynthEffects,
          toneTiltAndThreeBandStageParameterKeys) ||
        hasExactKeys(stageParametersWithoutOptionalSynthEffects,
          toneTiltAndMultibandAndThreeBandStageParameterKeys);
      const multibandCompressorValid =
        multibandCompressorParameters === undefined
          ? !(presetSchemaVersion >= 11 && Array.isArray(requested) &&
              requested[MULTIBAND_COMPRESSOR_INDEX] === true)
          : multibandCompressorValues !== null;
      const threeBandDriveRanges = {
        low_mid_crossover_hz: [40, 1000],
        mid_high_crossover_hz: [140, 19000],
        mid_drive: [0, 4],
        high_drive: [0, 4],
        low_level_db: [-24, 12],
        mid_level_db: [-24, 12],
        high_level_db: [-24, 12],
        post_eq_80_hz_db: [-12, 12],
        post_eq_180_hz_db: [-12, 12],
        post_eq_400_hz_db: [-12, 12],
        post_eq_800_hz_db: [-12, 12],
        post_eq_1600_hz_db: [-12, 12],
        post_eq_3000_hz_db: [-12, 12],
        post_eq_5000_hz_db: [-12, 12],
      };
      const threeBandDriveBooleanKeys = [
        "low_mute", "mid_mute", "high_mute", "low_solo", "mid_solo",
        "high_solo", "oversampling_4x",
      ];
      const threeBandDriveKeys = [
        ...Object.keys(threeBandDriveRanges), ...threeBandDriveBooleanKeys,
        "mid_character", "high_character",
      ];
      const threeBandDriveValues = hasObject(threeBandDriveParameters)
        ? [
          threeBandDriveParameters.low_mid_crossover_hz,
          threeBandDriveParameters.mid_high_crossover_hz,
          threeBandDriveParameters.mid_drive,
          threeBandDriveParameters.high_drive,
          threeBandDriveParameters.low_level_db,
          threeBandDriveParameters.mid_level_db,
          threeBandDriveParameters.high_level_db,
          Number(threeBandDriveParameters.low_mute),
          Number(threeBandDriveParameters.mid_mute),
          Number(threeBandDriveParameters.high_mute),
          Number(threeBandDriveParameters.low_solo),
          Number(threeBandDriveParameters.mid_solo),
          Number(threeBandDriveParameters.high_solo),
          ["soft", "tube", "grind", "fuzz"].indexOf(
            threeBandDriveParameters.mid_character,
          ),
          threeBandDriveParameters.high_character === "fizz" ? 4
            : ["soft", "tube"].indexOf(threeBandDriveParameters.high_character),
          threeBandDriveParameters.oversampling_4x ? 4 : 1,
          ...[
            "post_eq_80_hz_db", "post_eq_180_hz_db", "post_eq_400_hz_db",
            "post_eq_800_hz_db", "post_eq_1600_hz_db", "post_eq_3000_hz_db",
            "post_eq_5000_hz_db",
          ].map((key) => threeBandDriveParameters[key]),
        ] : [];
      const threeBandDriveValid = threeBandDriveParameters === undefined || (
        hasExactKeys(threeBandDriveParameters, threeBandDriveKeys) &&
        Object.entries(threeBandDriveRanges).every(([key, [minimum, maximum]]) =>
          typeof threeBandDriveParameters[key] === "number" &&
          Number.isFinite(threeBandDriveParameters[key]) &&
          threeBandDriveParameters[key] >= minimum &&
          threeBandDriveParameters[key] <= maximum) &&
        threeBandDriveParameters.mid_high_crossover_hz >=
          threeBandDriveParameters.low_mid_crossover_hz + 100 &&
        threeBandDriveBooleanKeys.every((key) =>
          typeof threeBandDriveParameters[key] === "boolean") &&
        ["soft", "tube", "grind", "fuzz"].includes(
          threeBandDriveParameters.mid_character,
        ) && ["soft", "tube", "fizz"].includes(
          threeBandDriveParameters.high_character,
        )
      );
      let accepted = Array.isArray(requested) &&
        requested.length === EFFECTS.length &&
        this.enabled.length === EFFECTS.length && presetSchemaVersionValid;
      let failedIndex = -1;
      let failedField = !presetSchemaVersionValid ? "schemaVersion"
        : accepted ? "" : "enabled";
      let changedCount = 0;
      let rollbackSucceeded = true;
      let namChanged = false;
      if (accepted && (this.enabled[65] || stageParameters?.["shuffling-looper"]) &&
          this.module._tf_chain_shuffling_looper_state(this.chain) !== 0) {
        accepted = false;
        failedField = "shuffleTransport";
      }
      if (accepted && (this.enabled[60] || stageParameters?.["phrase-looper"]) &&
          (this.pendingLooperLayerImport || this.pendingLooperSlotImport ||
           this.module._tf_chain_looper_state(this.chain) !== 0 ||
           this.module._tf_chain_looper_double_pending(this.chain))) {
        accepted = false;
        failedField = "phraseTransport";
      }
      if (accepted && hasStageOrder && requestedProcessOrder === null) {
        accepted = false;
        failedField = "stageOrder";
      }
      if (accepted && hasStageOrder && !stageOrderChangeAllowed) {
        accepted = false;
        failedField = "stageOrder";
      }
      if (accepted && hasNamSlots && !namSlotsShapeValid) {
        accepted = false;
        failedField = "namSlots";
      }
      if (accepted && !hasNamSlots && hasNamEnabled &&
          typeof requestedNamEnabled !== "boolean") {
        accepted = false;
        failedField = "namEnabled";
      }
      if (accepted && !hasNamSlots &&
          requestedNamEnabled === true && !namSlot0.loaded) {
        accepted = false;
        failedField = "namEnabled";
      }
      if (accepted && !hasNamSlots && !namInputCompensationValid) {
        accepted = false;
        failedField = "namInputCompensationDb";
      }
      if (accepted && !hasNamSlots && !namToneTiltValid) {
        accepted = false;
        failedField = "namToneTiltGainDb";
      }
      if (accepted && !hasNamSlots && !namPostProcessingValid) {
        accepted = false;
        failedField = "namPostProcessing";
      }
      if (accepted && !hasNamSlots && namPostProcessingTransitionPending) {
        accepted = false;
        failedField = "namPostProcessingTransition";
      }
      if (accepted && namSlotsShapeValid &&
          namSlotPostProcessingTransitionPending) {
        accepted = false;
        failedField = "namPostProcessingTransition";
      }
      if (accepted && (!stageParameterShapeValid ||
          !compressorValid ||
          !hasExactKeys(stageParameters["clean-boost"], cleanBoostKeys) ||
          !(hasExactKeys(delay, delayKeys) ||
            hasExactKeys(delay, delayV2Keys)) ||
          !hasExactKeys(gruntBoost, gruntBoostKeys) ||
          typeof cleanBoostDb !== "number" || !Number.isFinite(cleanBoostDb) ||
          cleanBoostDb < 0 || cleanBoostDb > 24 ||
          typeof delay.time_ms !== "number" || !Number.isFinite(delay.time_ms) ||
          delay.time_ms < 1 || delay.time_ms > 2000 ||
          typeof delay.feedback !== "number" || !Number.isFinite(delay.feedback) ||
          delay.feedback < 0 || delay.feedback > 0.95 ||
          typeof delay.mix !== "number" || !Number.isFinite(delay.mix) ||
          delay.mix < 0 || delay.mix > 1 ||
          typeof delayStereoWetWidth !== "number" ||
          !Number.isFinite(delayStereoWetWidth) ||
          delayStereoWetWidth < 0 || delayStereoWetWidth > 2 ||
          typeof gruntBoostDb !== "number" || !Number.isFinite(gruntBoostDb) ||
          gruntBoostDb < 0 || gruntBoostDb > 20 || !dattorroValid ||
          !envelopeWahValid || !guitarGraphicEQValid || !toneTiltValid ||
          !multibandCompressorValid || !threeBandDriveValid ||
          !monoGuitarSynthValid || !bassAttackSoftenerValid ||
          !numericStagesValid || !pickBurstValid || !polyPitchValid)) {
        accepted = false;
        failedField = "stageParameters";
      }
      if (accepted && !outputDspValid) {
        accepted = false;
        failedField = "outputDsp";
      }
      if (accepted) {
        for (let index = 0; index < EFFECTS.length; index += 1) {
          if (typeof requested[index] !== "boolean") {
            accepted = false;
            failedField = "enabled";
            break;
          }
          this.sceneRollbackEnabled[index] = this.enabled[index] ? 1 : 0;
        }
      }
      if (accepted) {
        for (let index = 0; index < EFFECTS.length; index += 1) {
          if (this.enabled[index] === requested[index]) continue;
          // Defer the fixed, preallocated Tremolo stage until its new phase is loaded.
          if (index === tremoloIndex) continue;
          if (this.module._tf_chain_set_enabled(
            this.chain, index, requested[index] ? 1 : 0,
          ) !== 1) {
            accepted = false;
            failedIndex = index;
            failedField = "enabled";
            break;
          }
          this.enabled[index] = requested[index];
          changedCount += 1;
        }
      }
      if (!accepted && failedIndex >= 0) {
        for (let index = 0; index < EFFECTS.length; index += 1) {
          const previous = this.sceneRollbackEnabled[index] !== 0;
          if (this.enabled[index] === previous) continue;
          if (this.module._tf_chain_set_enabled(
            this.chain, index, previous ? 1 : 0,
          ) !== 1) {
            rollbackSucceeded = false;
          } else {
            this.enabled[index] = previous;
          }
        }
        changedCount = 0;
      }
      if (accepted) {
        this.module._tf_chain_set_compressor(
          this.chain, ...compressorValues,
        );
        this.module._tf_chain_set_clean_boost(this.chain, cleanBoostDb);
        this.module._tf_chain_set_delay(
          this.chain, delay.time_ms, delay.feedback, delay.mix,
        );
        this.module._tf_chain_set_delay_stereo_wet_width(
          this.chain, delayStereoWetWidth,
        );
        this.module._tf_chain_set_grunt_boost(this.chain, gruntBoostDb);
        this.module._tf_chain_set_dattorro_reverb(
          this.chain, ...dattorroValues,
        );
        this.module._tf_chain_set_envelope_wah(
          this.chain, ...envelopeWahValues,
        );
        if (guitarGraphicEQParameters !== undefined) {
          const layout = ["five", "seven", "ten"].indexOf(
            guitarGraphicEQParameters.layout,
          );
          this.module._tf_chain_set_guitar_graphic_eq(
            this.chain,
            layout,
            ...guitarGraphicEQGains,
            guitarGraphicEQParameters.bandwidth_mode === "variable" ? 1 : 0,
            guitarGraphicEQMasterQ,
            guitarGraphicEQParameters.outer_band_mode === "shelving" ? 1 : 0,
          );
        }
        if (toneTiltParameters !== undefined) {
          this.module._tf_chain_set_shelf_tilt_eq(
            this.chain, 3, 1000, toneTiltGainDb,
          );
        }
        if (threeBandDriveParameters !== undefined) {
          this.configureThreeBandDrive(threeBandDriveValues);
        }
        if (monoGuitarSynthParameters !== undefined) {
          this.configureMonoGuitarSynth(monoGuitarSynthValues);
        }
        if (bassAttackSoftenerParameters !== undefined) {
          this.module._tf_chain_set_bass_attack_softener(
            this.chain, ...bassAttackSoftenerValues,
          );
        }
        if (pickBurstParameters !== undefined) {
          this.module._tf_chain_set_pick_burst(this.chain, ...pickBurstValues);
        }
      }
      if (accepted && hasOutputDsp) {
        if (configureOutputDsp(
          this.module, this.chain, requestedOutputDsp,
        ) !== 1) {
          accepted = false;
          failedField = "outputDsp";
        } else {
          this.outputDspSettings = requestedOutputDsp;
        }
      }
      let namInputCompensationTransitionFrames = 0;
      let namToneTiltTransitionFrames = 0;
      let namPostProcessingTransitionFrames = 0;
      const namSlotTransitions = [];
      if (accepted && hasNamSlots) {
        for (let slotIndex = 0; slotIndex < this.namSlots.length; slotIndex += 1) {
          const slot = this.namSlots[slotIndex];
          const request = requestedNamSlots[slotIndex];
          const transition = {
            slotIndex,
            enabled: slot.enabled,
            enabledChanged: false,
            transitionFrames: 0,
            inputCompensationDb: slot.inputCompensationDb,
            inputCompensationTransitionFrames: 0,
            toneTiltGainDb: slot.toneTiltGainDb,
            toneTiltTransitionFrames: 0,
            postProcessing: { ...slot.postProcessing },
            postProcessingTransitionFrames: 0,
          };
          if (request.inputCompensationDb !== slot.inputCompensationDb) {
            if (this.module._tf_chain_set_nam_slot_input_compensation_db(
              this.chain, slotIndex, request.inputCompensationDb,
            ) !== 1) {
              accepted = false;
              failedField = `namSlots[${slotIndex}].inputCompensationDb`;
              rollbackSucceeded = false;
              break;
            }
            slot.inputCompensationDb = request.inputCompensationDb;
            transition.inputCompensationDb = slot.inputCompensationDb;
            transition.inputCompensationTransitionFrames = 256;
          }
          if (request.toneTiltGainDb !== slot.toneTiltGainDb) {
            if (this.module._tf_chain_set_nam_slot_tone_tilt_gain_db(
              this.chain, slotIndex, request.toneTiltGainDb,
            ) !== 1) {
              accepted = false;
              failedField = `namSlots[${slotIndex}].toneTiltGainDb`;
              rollbackSucceeded = false;
              break;
            }
            slot.toneTiltGainDb = request.toneTiltGainDb;
            transition.toneTiltGainDb = slot.toneTiltGainDb;
            transition.toneTiltTransitionFrames = Math.round(
              (globalThis.sampleRate || 48000) * 0.020,
            );
          }
          if (request.postProcessing !== null) {
            const postProcessingResult = this.applyNamPostProcessingSettings(
              request.postProcessing, request.toneTiltGainDb, slotIndex,
            );
            if (!postProcessingResult.accepted) {
              accepted = false;
              failedField = `namSlots[${slotIndex}].postProcessing`;
              rollbackSucceeded = false;
              break;
            }
            transition.postProcessing = { ...slot.postProcessing };
            transition.postProcessingTransitionFrames =
              postProcessingResult.transitionFrames;
          }
          if (request.enabled !== slot.enabled) {
            if (this.module._tf_chain_set_nam_slot_enabled(
              this.chain, slotIndex, request.enabled ? 1 : 0,
            ) !== 1) {
              accepted = false;
              failedField = `namSlots[${slotIndex}].enabled`;
              rollbackSucceeded = false;
              break;
            }
            slot.enabled = request.enabled;
            transition.enabled = slot.enabled;
            transition.enabledChanged = true;
            transition.transitionFrames = 256;
            namChanged = true;
          }
          namSlotTransitions.push(transition);
        }
        const slot0Transition = namSlotTransitions.find(
          (transition) => transition.slotIndex === 0,
        );
        namInputCompensationTransitionFrames =
          slot0Transition?.inputCompensationTransitionFrames ?? 0;
        namToneTiltTransitionFrames =
          slot0Transition?.toneTiltTransitionFrames ?? 0;
        namPostProcessingTransitionFrames =
          slot0Transition?.postProcessingTransitionFrames ?? 0;
      } else if (accepted) {
        if (hasNamEnabled && requestedNamEnabled !== namSlot0.enabled) {
          if (this.module._tf_chain_set_nam_slot_enabled(
            this.chain, 0, requestedNamEnabled ? 1 : 0,
          ) !== 1) {
            accepted = false;
            failedField = "namEnabled";
            rollbackSucceeded = false;
          } else {
            namSlot0.enabled = requestedNamEnabled;
            namChanged = true;
          }
        }
        if (accepted && hasNamInputCompensation &&
            requestedNamInputCompensationDb !== namSlot0.inputCompensationDb) {
          if (this.module._tf_chain_set_nam_slot_input_compensation_db(
            this.chain, 0, requestedNamInputCompensationDb,
          ) !== 1) {
            accepted = false;
            failedField = "namInputCompensationDb";
            rollbackSucceeded = false;
          } else {
            namSlot0.inputCompensationDb = requestedNamInputCompensationDb;
            namInputCompensationTransitionFrames = 256;
          }
        }
        if (accepted && hasNamToneTilt &&
            requestedNamToneTiltGainDb !== namSlot0.toneTiltGainDb) {
          if (this.module._tf_chain_set_nam_slot_tone_tilt_gain_db(
            this.chain, 0, requestedNamToneTiltGainDb,
          ) !== 1) {
            accepted = false;
            failedField = "namToneTiltGainDb";
            rollbackSucceeded = false;
          } else {
            namSlot0.toneTiltGainDb = requestedNamToneTiltGainDb;
            namToneTiltTransitionFrames = Math.round(
              (globalThis.sampleRate || 48000) * 0.020,
            );
          }
        }
        if (accepted && hasNamPostProcessing) {
          const postProcessingResult = this.applyNamPostProcessingSettings(
            requestedNamPostProcessing,
            hasNamToneTilt ? requestedNamToneTiltGainDb : namSlot0.toneTiltGainDb,
          );
          if (!postProcessingResult.accepted) {
            accepted = false;
            failedField = "namPostProcessing";
            rollbackSucceeded = false;
          } else {
            namPostProcessingTransitionFrames =
              postProcessingResult.transitionFrames;
          }
        }
      }
      if (accepted) {
        if (multibandCompressorValues !== null) {
          this.configureMultiband(multibandCompressorValues);
        }
      }
      if (accepted) {
        const numeric = numericStageControls(stageParameters);
        if (numeric.polyPitch) {
          const [mode, pitch, target, position, mix, level,
            globalMixEnabled, globalMixOffset] = numeric.polyPitch;
          if (mode === 1) {
            this.module._tf_chain_set_pitch_expression(
              this.chain, target, position / 100,
            );
          } else {
            this.module._tf_chain_set_pitch(this.chain, pitch);
          }
          this.module._tf_chain_set_pitch_mix(this.chain, mix);
          this.module._tf_chain_set_pitch_level(this.chain, level);
          this.module._tf_chain_set_pitch_global_mix(
            this.chain, Number(globalMixEnabled && mode !== 2), globalMixOffset,
          );
        }
        if (numeric.tremolo) this.module._tf_chain_set_tremolo(this.chain, ...numeric.tremolo);
        if (this.enabled[tremoloIndex] !== requested[tremoloIndex]) {
          this.module._tf_chain_set_enabled(this.chain, tremoloIndex, Number(requested[tremoloIndex]));
          this.enabled[tremoloIndex] = requested[tremoloIndex];
          changedCount++;
        }
        if (numeric.enhancer) this.configureEnhancer(numeric.enhancer);
        if (numeric.multiDelay)
          configureMultiDelay(this.module, this.chain, multiDelaySettings(stageParameters["multi-delay"]));
        if (numeric.pitchSequence) this.configurePitchSequence(numeric.pitchSequence);
        if (numeric.portaPreamp) this.module._tf_chain_set_porta_preamp(this.chain, ...numeric.portaPreamp);
        if (numeric.vibe) this.module._tf_chain_set_vibe(this.chain, ...numeric.vibe);
        if (numeric.dualEngineDistortion)
          this.module._tf_chain_set_dual_engine_distortion(this.chain, ...numeric.dualEngineDistortion);
        if (numeric.deEsser) this.module._tf_chain_set_de_esser(this.chain, ...numeric.deEsser);
        if (numeric.volumePan) this.configureVolumePan(numeric.volumePan);
        if (numeric.stepTremolo) {
          this.configureStepTremolo(numeric.stepTremolo);
          if (this.captureControl) {
            this.port.postMessage({
              type: "strem-edit", value: numeric.stepTremolo[1],
              settings: numeric.stepTremolo, offset: this.captureOffset,
            });
          }
        }
        if (numeric.deluxeLooper) {
          this.configureDeluxeLooper(numeric.deluxeLooper);
          appliedDeluxeLooperValues = numeric.deluxeLooper.slice();
        }
        if (numeric.chromaticPitchDelay) {
          this.configureChromaticPitchDelay(numeric.chromaticPitchDelay);
          appliedChromaticPitchDelayValues = numeric.chromaticPitchDelay.slice();
        }
        if (numeric.megatapDelay) this.module._tf_chain_set_megatap_delay(this.chain, ...numeric.megatapDelay);
        if (numeric.autoPan) this.module._tf_chain_set_auto_pan(this.chain, ...numeric.autoPan);
        this.configureRhythmTapDelay(numeric.rhythmTapDelay);
        if (numeric.plexDelay) configurePlexDelay(this.module, this.chain, numeric.plexDelay);
        if (numeric.tenTapDelay) this.configureTenTapDelay(numeric.tenTapDelay);
        if (numeric.shufflingLooper) this.module._tf_chain_set_shuffling_looper_options(this.chain, ...numeric.shufflingLooper);
        if (numeric.autoSwellDelay) this.module._tf_chain_set_auto_swell_delay(this.chain, ...numeric.autoSwellDelay);
        if (numeric.harmonicTremolo) this.module._tf_chain_set_harmonic_tremolo(this.chain, ...numeric.harmonicTremolo);
        if (numeric.resonantDelay) this.configureResonantDelay(numeric.resonantDelay);
        if (numeric.phraseLooper) {
          const p = numeric.phraseLooper;
          // Stopped can still have a quantized record start queued. Cancel
          // that command before changing the grid or enabling the stage.
          this.module._tf_chain_looper_command(this.chain, 3);
          this.module._tf_chain_set_looper_options(this.chain, p[0], Number(p[1] === 1),
            Number(p[1] === 2), p[2], 10 ** (p[3] / 20), p[4], p[5], p[6], 0,
            p[7], p[8], p[9], p[10], globalThis.sampleRate, p[11], p[12]);
        }
        if (numeric.convolutionReverb) this.module._tf_chain_set_convolution_reverb(this.chain, ...numeric.convolutionReverb);
        if (numeric.shimmerReverb) this.configureShimmerReverb(numeric.shimmerReverb);
        if (numeric.feedbackGenerator) this.configureFeedbackGenerator(numeric.feedbackGenerator);
        if (numeric.pitchFeedbackDelay) this.configurePitchFeedbackDelay(numeric.pitchFeedbackDelay);
        if (numeric.grainDelay) this.configureGrainDelay(numeric.grainDelay);
        if (numeric.noteGenerator) this.configureNoteGenerator(numeric.noteGenerator);
        if (numeric.pitchArpeggiator) this.configurePitchArpeggiator(numeric.pitchArpeggiator);
        if (numeric.diatonicHarmonizer) {
          this.configureDiatonicCustomScale(numeric.diatonicHarmonizerCustomScale);
          this.configureDiatonicHarmonizer(numeric.diatonicHarmonizer);
        }
        this.configureFourBandResonator(numeric.fourBandResonator);
        if (numeric.tripleDoubleChorus) this.module._tf_chain_set_triple_double_chorus(this.chain, ...numeric.tripleDoubleChorus);
        if (numeric.dimensionChorus) this.module._tf_chain_set_dimension_chorus(this.chain, ...numeric.dimensionChorus);
        if (numeric.formantFilter) this.module._tf_chain_set_formant_filter(this.chain, ...numeric.formantFilter);
        if (numeric.sweepDelay) this.module._tf_chain_set_sweep_delay(this.chain, ...numeric.sweepDelay);
        if (numeric.filteredDelay) this.module._tf_chain_set_filtered_delay(this.chain, ...numeric.filteredDelay);
        if (numeric.modulatedDelay) this.module._tf_chain_set_modulated_delay(this.chain, ...numeric.modulatedDelay);
        if (numeric.duckingDelay) this.module._tf_chain_set_ducking_delay(this.chain, ...numeric.duckingDelay);
        if (numeric.reverseDelay) {
          this.module._tf_chain_set_reverse_delay(this.chain, ...numeric.reverseDelay.slice(0, 11));
          this.module._tf_chain_set_reverse_delay_run(this.chain, numeric.reverseDelay[11]);
        }
        if (numeric.stepFilter) this.module._tf_chain_set_step_filter(this.chain, ...numeric.stepFilter);
        if (numeric.rhythmicSlicer) this.module._tf_chain_set_rhythmic_slicer(this.chain, ...numeric.rhythmicSlicer);
        if (numeric.ringModulator) this.module._tf_chain_set_ring_modulator(this.chain, ...numeric.ringModulator);
        if (numeric.rotarySpeaker) this.module._tf_chain_set_rotary_speaker(this.chain, ...numeric.rotarySpeaker);
        if (numeric.harmonicResonator) this.module._tf_chain_set_harmonic_resonator(this.chain, ...numeric.harmonicResonator);
        if (numeric.bitCrusher) this.module._tf_chain_set_bit_crusher(this.chain, ...numeric.bitCrusher);
        if (numeric.notchFilter) this.module._tf_chain_set_notch_filter(this.chain, ...numeric.notchFilter);
        if (numeric.fiveBandEq) {
          const values = numeric.fiveBandEq;
          // Configure preserves the current enable mask. Apply the saved
          // mask first so the new bank starts with the intended bands.
          for (let i = 0; i < 5; ++i)
            this.module._tf_chain_set_five_band_eq_band_enabled(this.chain, i, values[26 + i]);
          values.length = 26;
          this.module._tf_chain_set_five_band_eq(this.chain, ...values);
        }
        if (numeric.bassGraphicEQ)
          this.module._tf_chain_set_bass_graphic_eq(this.chain, ...numeric.bassGraphicEQ);
        if (numeric.wah) this.module._tf_chain_set_wah(this.chain, ...numeric.wah);
        if (numeric.highPass || numeric.lowPass) {
          if (numeric.highPass) this.cutoffs[0] = numeric.highPass[0];
          if (numeric.lowPass) this.cutoffs[1] = numeric.lowPass[0];
          this.module._tf_chain_set_filters(this.chain, ...this.cutoffs);
        }
        if (numeric.autoSwell) {
          const detector = numeric.autoSwell.pop();
          this.module._tf_chain_set_auto_swell(this.chain, ...numeric.autoSwell);
          this.module._tf_chain_set_auto_swell_sidechain_source(this.chain, detector);
        }
        if (numeric.noiseGate) {
          const detector = numeric.noiseGate.pop();
          this.module._tf_chain_set_noise_gate(this.chain, ...numeric.noiseGate);
          this.module._tf_chain_set_noise_gate_sidechain_source(this.chain, detector);
        }
        if (numeric.pedalCompressor) {
          const detector = numeric.pedalCompressor.pop();
          this.module._tf_chain_set_pedal_compressor(this.chain, ...numeric.pedalCompressor);
          this.module._tf_chain_set_pedal_compressor_sidechain_source(this.chain, detector);
        }
        if (numeric.opticalCompressor) {
          const detector = numeric.opticalCompressor.pop();
          this.module._tf_chain_set_optical_compressor(this.chain, ...numeric.opticalCompressor);
          this.module._tf_chain_set_optical_compressor_sidechain_source(this.chain, detector);
        }
        if (numeric.fetCompressor) {
          const detector = numeric.fetCompressor.pop();
          this.module._tf_chain_set_fet_compressor(this.chain, ...numeric.fetCompressor);
          this.module._tf_chain_set_fet_compressor_sidechain_source(this.chain, detector);
        }
        if (numeric.phaser) {
          const [rate, division, bpm, stereo, low, high, feedback, stages, mix, global, offset] = numeric.phaser;
          this.module._tf_chain_set_phaser(this.chain, rate, low, high, feedback, stages, mix,
            Number(division >= 0), bpm, division >= 0 ? division : 4, stereo, global, offset);
        }
        if (numeric.flanger) {
          const [mode, rate, delay, depth, feedback, polarity, phase, mix, division,
            bpm, color, global, offset, profile, wave, steps, high] = numeric.flanger;
          const sync = mode === 0 && division >= 0;
          this.module._tf_chain_set_flanger(this.chain, rate, delay, depth, feedback,
            polarity, mix, phase, Number(sync), bpm, sync ? division : 4, mode, color,
            global, offset, profile, wave === 1 || wave === 5 ? 0 : steps, high, wave);
        }
        if (numeric.chorus) {
          const [rate, minimum, range, mix, clock, bpm, voices, low, high, width,
            reverse, global, offset, phase, right, shared] = numeric.chorus;
          if (clock === 2) this.module._tf_chain_set_lfo1_rate_hz(this.chain, shared);
          this.module._tf_chain_set_chorus_min_range(this.chain, rate, minimum, range, mix,
            Number(clock === 1), bpm, voices, low, high, width, reverse, global, offset);
          this.module._tf_chain_set_chorus_lfo1_sync(this.chain, Number(clock === 2));
          this.module._tf_chain_set_chorus_lfo_phase(this.chain, phase);
          this.module._tf_chain_set_chorus_right_delay_width(this.chain, right);
        }
        if (numeric.vibrato) this.module._tf_chain_set_vibrato(this.chain, ...numeric.vibrato);
        if (numeric.eq) this.module._tf_chain_set_eq(this.chain, ...numeric.eq);
        if (numeric.amRingMod) this.configureAmRingMod(numeric.amRingMod);
        if (numeric.stereoCrossover) this.configureStereoCrossover(numeric.stereoCrossover);
        if (numeric.rockBoxDistortion) this.configureRockBoxDist(numeric.rockBoxDistortion);
        if (numeric.rockBoxBoost) this.configureRockBoxBoost(numeric.rockBoxBoost);
        if (numeric.stereoPanner) {
          this.module._tf_chain_set_stereo_panner(this.chain, ...numeric.stereoPanner);
        }
        if (numeric.miceDistortion) this.configureMiceDistortion(numeric.miceDistortion);
        if (numeric.trebleBooster) this.configureTrebleBooster(numeric.trebleBooster);
        if (numeric.overdrive) this.module._tf_chain_set_overdrive(this.chain, ...numeric.overdrive);
        if (numeric.midOverdrive) this.module._tf_chain_set_mid_overdrive(this.chain, ...numeric.midOverdrive);
        if (numeric.highGainDistortion) this.module._tf_chain_set_high_gain_distortion(this.chain, ...numeric.highGainDistortion);
        if (numeric.roundFuzz) this.module._tf_chain_set_round_fuzz(this.chain, ...numeric.roundFuzz);
        if (numeric.drive) this.module._tf_chain_edit_drive(this.chain, numeric.drive[0]);
      }
      if (accepted && hasStageOrder) {
        this.rigOrder = activeRigSignalOrder(message.stageOrder);
        this.presetStageOrder = requestedProcessOrder.stageOrder;
        this.pipelineProcessOrder = requestedProcessOrder.pipelineOrder;
        this.extraProcessOrder = requestedProcessOrder.extraOrder;
      }
      this.port.postMessage({
        type: "versioned-preset-applied",
        requestId: Number.isSafeInteger(message.requestId) ? message.requestId : -1,
        accepted,
        failedIndex,
        failedField,
        stageOrder: this.presetStageOrder.slice(),
        changedCount,
        namChanged,
        namEnabled: namSlot0.enabled,
        namTransitionFrames: namChanged ? 256 : 0,
        namInputCompensationDb: namSlot0.inputCompensationDb,
        namInputCompensationTransitionFrames,
        namToneTiltGainDb: namSlot0.toneTiltGainDb,
        namToneTiltTransitionFrames,
        namPostProcessing: { ...namSlot0.postProcessing },
        namPostProcessingTransitionFrames,
        namSlotTransitions: namSlotTransitions.map((transition) => ({
          ...transition,
          captureSampleCount: this.captureOffset,
        })),
        rollbackSucceeded,
        captureSampleCount: this.captureOffset,
        memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
        outputDspMemoryBytes:
          this.module._tf_chain_output_dsp_memory_bytes(this.chain),
        wasmMemoryBytes: this.module.HEAPF32.buffer.byteLength,
        deluxeLooperSettings: accepted ? appliedDeluxeLooperValues : undefined,
        chromaticPitchDelaySettings:
          accepted ? appliedChromaticPitchDelayValues : undefined,
        outputDsp: accepted && hasOutputDsp ? requestedOutputDsp : undefined,
        bassAttackSoftener: accepted && bassAttackSoftenerParameters !== undefined
          ? { ...bassAttackSoftenerParameters } : undefined,
      });
    } else if ((message.type === "enable-mask" ||
                message.type === "apply-effect-scene") && this.ready) {
      const requested = message.enabled;
      const hasCleanBoostDb = Object.prototype.hasOwnProperty.call(
        message, "cleanBoostDb",
      );
      const cleanBoostDb = message.cleanBoostDb;
      const cleanBoostScaled = typeof cleanBoostDb === "number"
        ? cleanBoostDb * 2 : Number.NaN;
      const cleanBoostValid = !hasCleanBoostDb ||
        (typeof cleanBoostDb === "number" && Number.isFinite(cleanBoostDb) &&
         cleanBoostDb >= 0 && cleanBoostDb <= 24 &&
         Math.abs(cleanBoostScaled - Math.round(cleanBoostScaled)) < 1e-6);
      const hasParameters = Object.prototype.hasOwnProperty.call(
        message, "parameters",
      );
      const hasOutputDsp = Object.prototype.hasOwnProperty.call(
        message, "outputDsp",
      );
      const requestedOutputDsp = message.outputDsp;
      const outputDspValid = !hasOutputDsp ||
        validOutputDspSettings(requestedOutputDsp, this.channels);
      const requestedParameters = message.parameters;
      let hasGruntBoostGainDb = false;
      let gruntBoostGainDb = 0;
      let hasDattorroParameters = false;
      let dattorroParameters = null;
      let hasEnvelopeWahParameters = false;
      let envelopeWahParameters = null;
      let hasStudioCompressorParameters = false;
      let studioCompressorParameters = null;
      let hasGuitarGraphicEQParameters = false;
      let guitarGraphicEQParameters = null;
      let hasStandardDelayParameters = false;
      let standardDelayParameters = null;
      let hasToneTiltParameters = false;
      let toneTiltParameters = null;
      let hasMultibandCompressorParameters = false;
      let multibandCompressorValues = null;
      let hasThreeBandDriveParameters = false;
      let threeBandDriveValues = null;
      let hasMonoGuitarSynthParameters = false;
      let monoGuitarSynthParameters = null;
      let monoGuitarSynthValues = null;
      let hasBassAttackSoftenerParameters = false;
      let bassAttackSoftenerParameters = null;
      let bassAttackSoftenerValues = null;
      let hasPickBurstParameters = false;
      let pickBurstParameters = null;
      let pickBurstValues = null;
      let hasAmRingModParameters = false;
      let amRingModParameters = null;
      let amRingModValues = null;
      let hasTapeEchoParameters = false;
      let tapeEchoParameters = null;
      let tapeEchoValues = null;
      let hasOctaveFuzzParameters = false;
      let octaveFuzzParameters = null;
      let octaveFuzzValues = null;
      let hasStereoCrossoverParameters = false;
      let stereoCrossoverParameters = null;
      let stereoCrossoverValues = null;
      let hasAshevillePattrnParameters = false;
      let ashevillePattrnParameters = null;
      let ashevillePattrnValues = null;
      let hasRockBoxDistParameters = false;
      let rockBoxDistParameters = null;
      let rockBoxDistValues = null;
      let hasRockBoxBoostParameters = false;
      let rockBoxBoostParameters = null;
      let rockBoxBoostValues = null;
      let hasStereoPannerParameters = false;
      let stereoPannerParameters = null;
      let stereoPannerValues = null;
      let hasPolySustainParameters = false;
      let polySustainParameters = null;
      let polySustainValues = null;
      let hasStepFilterDelayParameters = false;
      let stepFilterDelayParameters = null;
      let stepFilterDelayValues = null;
      let hasVolumePanParameters = false;
      let volumePanParameters = null;
      let volumePanValues = null;
      let hasStereoFilterParameters = false;
      let stereoFilterParameters = null;
      let stereoFilterValues = null;
      let hasStepTremoloParameters = false;
      let stepTremoloParameters = null;
      let stepTremoloValues = null;
      let hasDeluxeLooperParameters = false;
      let deluxeLooperParameters = null;
      let deluxeLooperValues = null;
      let hasChromaticPitchDelayParameters = false;
      let chromaticPitchDelayParameters = null;
      let chromaticPitchDelayValues = null;
      const sourceSchemaVersion = message.source_schema_version;
      const hasSourceSchemaVersion = Object.prototype.hasOwnProperty.call(
        message, "source_schema_version",
      );
      const sourceSchemaVersionValid = !hasSourceSchemaVersion ||
        (Number.isInteger(sourceSchemaVersion) &&
         sourceSchemaVersion >= 1 && sourceSchemaVersion <= 44);
      let parametersValid = sourceSchemaVersionValid && !hasParameters &&
        !(message.type === "apply-effect-scene" &&
          sourceSchemaVersion >= 30);
      if (sourceSchemaVersionValid && hasParameters &&
          message.type === "apply-effect-scene" &&
          requestedParameters !== null &&
          typeof requestedParameters === "object" &&
          !Array.isArray(requestedParameters)) {
        const effectIds = Object.keys(requestedParameters);
        parametersValid = effectIds.length <= 27 &&
          (sourceSchemaVersion === undefined || sourceSchemaVersion < 30 ||
            effectIds.includes("am-ring-mod")) &&
          (sourceSchemaVersion === undefined || sourceSchemaVersion < 31 ||
            effectIds.includes("tape-echo")) &&
          (sourceSchemaVersion === undefined || sourceSchemaVersion < 32 ||
            effectIds.includes("octave-fuzz")) &&
          (sourceSchemaVersion === undefined || sourceSchemaVersion < 33 ||
            effectIds.includes("stereo-crossover")) &&
          (sourceSchemaVersion === undefined || sourceSchemaVersion < 34 ||
            effectIds.includes("asheville-pattrn")) &&
          (sourceSchemaVersion === undefined || sourceSchemaVersion < 35 ||
            effectIds.includes("rock-box-distortion")) &&
          (sourceSchemaVersion === undefined || sourceSchemaVersion < 36 ||
            effectIds.includes("rock-box-boost")) &&
          (sourceSchemaVersion === undefined || sourceSchemaVersion < 37 ||
            effectIds.includes("stereo-panner")) &&
          (sourceSchemaVersion === undefined || sourceSchemaVersion < 38 ||
            effectIds.includes("poly-sustain")) &&
          (sourceSchemaVersion === undefined || sourceSchemaVersion < 39 ||
            effectIds.includes("step-filter-delay")) &&
          (sourceSchemaVersion === undefined || sourceSchemaVersion < 40 ||
            effectIds.includes("volume-pan")) &&
          (sourceSchemaVersion === undefined || sourceSchemaVersion < 41 ||
            effectIds.includes("stereo-filter")) &&
          (sourceSchemaVersion === undefined || sourceSchemaVersion < 42 ||
            effectIds.includes("step-tremolo")) &&
          (sourceSchemaVersion === undefined || sourceSchemaVersion < 43 ||
            effectIds.includes("deluxe-looper")) &&
          (sourceSchemaVersion === undefined || sourceSchemaVersion < 44 ||
            effectIds.includes("chromatic-pitch-delay")) &&
          effectIds.every((effectId) =>
            effectId === "grunt-boost-project-authored" ||
            effectId === "dattorro-reverb" || effectId === "envelope-wah" ||
            effectId === "compressor" || effectId === "guitar-graphic-eq" ||
            effectId === "delay" || effectId === "tone-tilt" ||
            effectId === "multiband-compressor" ||
            effectId === "three-band-drive" ||
            (effectId === "mono-guitar-synth" &&
             sourceSchemaVersion >= 20) ||
            (effectId === "bass-attack-softener" &&
             sourceSchemaVersion >= 22) ||
            (effectId === "pick-burst" && sourceSchemaVersion >= 23) ||
            (effectId === "am-ring-mod" && sourceSchemaVersion >= 30) ||
            (effectId === "tape-echo" && sourceSchemaVersion >= 31) ||
            (effectId === "octave-fuzz" && sourceSchemaVersion >= 32) ||
            (effectId === "stereo-crossover" && sourceSchemaVersion >= 33) ||
            (effectId === "asheville-pattrn" && sourceSchemaVersion >= 34) ||
            (effectId === "rock-box-distortion" && sourceSchemaVersion >= 35) ||
            (effectId === "rock-box-boost" && sourceSchemaVersion >= 36) ||
            (effectId === "stereo-panner" && sourceSchemaVersion >= 37) ||
            (effectId === "poly-sustain" && sourceSchemaVersion >= 38) ||
            (effectId === "step-filter-delay" && sourceSchemaVersion >= 39) ||
            (effectId === "volume-pan" && sourceSchemaVersion >= 40) ||
            (effectId === "stereo-filter" && sourceSchemaVersion >= 41) ||
            (effectId === "step-tremolo" && sourceSchemaVersion >= 42) ||
            (effectId === "deluxe-looper" && sourceSchemaVersion >= 43) ||
            (effectId === "chromatic-pitch-delay" && sourceSchemaVersion >= 44));
        if (parametersValid && effectIds.includes("grunt-boost-project-authored")) {
          const gruntBoostParameters = requestedParameters[
            "grunt-boost-project-authored"
          ];
          if (gruntBoostParameters === null ||
              typeof gruntBoostParameters !== "object" ||
              Array.isArray(gruntBoostParameters)) {
            parametersValid = false;
          } else {
            const parameterIds = Object.keys(gruntBoostParameters);
            hasGruntBoostGainDb = parameterIds.length === 1 &&
              parameterIds[0] === "gain_db";
            gruntBoostGainDb = gruntBoostParameters.gain_db;
            const scaledGainDb = typeof gruntBoostGainDb === "number"
              ? gruntBoostGainDb * 10 : Number.NaN;
            parametersValid = hasGruntBoostGainDb &&
              Number.isFinite(gruntBoostGainDb) &&
              gruntBoostGainDb >= 0 && gruntBoostGainDb <= 20 &&
              Math.abs(scaledGainDb - Math.round(scaledGainDb)) < 1e-6;
          }
        }
        if (parametersValid && effectIds.includes("dattorro-reverb")) {
          dattorroParameters = requestedParameters["dattorro-reverb"];
          const expectedKeys = [
            "mode", "time_seconds", "predelay_ms", "color_percent",
            "mix_percent",
          ];
          const hasExactDattorroKeys = dattorroParameters !== null &&
            typeof dattorroParameters === "object" &&
            !Array.isArray(dattorroParameters) &&
            Object.keys(dattorroParameters).length === expectedKeys.length &&
            expectedKeys.every((key) => Object.prototype.hasOwnProperty.call(
              dattorroParameters, key,
            ));
          hasDattorroParameters = hasExactDattorroKeys &&
            ["room", "plate", "large"].includes(dattorroParameters.mode) &&
            typeof dattorroParameters.time_seconds === "number" &&
            Number.isFinite(dattorroParameters.time_seconds) &&
            dattorroParameters.time_seconds >= 0.2 &&
            dattorroParameters.time_seconds <= 10 &&
            typeof dattorroParameters.predelay_ms === "number" &&
            Number.isFinite(dattorroParameters.predelay_ms) &&
            dattorroParameters.predelay_ms >= 0 &&
            dattorroParameters.predelay_ms <= 100 &&
            typeof dattorroParameters.color_percent === "number" &&
            Number.isFinite(dattorroParameters.color_percent) &&
            dattorroParameters.color_percent >= 0 &&
            dattorroParameters.color_percent <= 100 &&
            typeof dattorroParameters.mix_percent === "number" &&
            Number.isFinite(dattorroParameters.mix_percent) &&
            dattorroParameters.mix_percent >= 0 &&
            dattorroParameters.mix_percent <= 100;
          parametersValid = hasDattorroParameters;
        }
        if (parametersValid && effectIds.includes("envelope-wah")) {
          envelopeWahParameters = requestedParameters["envelope-wah"];
          const expectedKeys = [
            "sensitivity", "minimum_hz", "maximum_hz", "resonance_q",
            "level_db", "attack_ms", "release_ms", "smoothing_ms",
            "direction", "filter_mode", "voicing",
          ];
          const hasExactEnvelopeWahKeys = envelopeWahParameters !== null &&
            typeof envelopeWahParameters === "object" &&
            !Array.isArray(envelopeWahParameters) &&
            Object.keys(envelopeWahParameters).length === expectedKeys.length &&
            expectedKeys.every((key) => Object.prototype.hasOwnProperty.call(
              envelopeWahParameters, key,
            ));
          const wahNumbers = [
            ["sensitivity", 0, 1], ["minimum_hz", 20, 5000],
            ["maximum_hz", 20, 30000], ["resonance_q", 0.7, 10],
            ["level_db", -24, 12], ["attack_ms", 0, 2000],
            ["release_ms", 0, 5000], ["smoothing_ms", 0, 1000],
          ];
          hasEnvelopeWahParameters = hasExactEnvelopeWahKeys &&
            wahNumbers.every(([key, minimum, maximum]) =>
              typeof envelopeWahParameters[key] === "number" &&
              Number.isFinite(envelopeWahParameters[key]) &&
              envelopeWahParameters[key] >= minimum &&
              envelopeWahParameters[key] <= maximum) &&
            ["up", "down"].includes(envelopeWahParameters.direction) &&
            ["lowpass", "bandpass", "highpass"].includes(
              envelopeWahParameters.filter_mode,
            ) &&
            ["custom", "classic-funk", "soft-soul", "fast-quack",
              "wide-sweep", "dark-vowel", "reverse-funk", "single-coils",
              "humbuckers"].includes(envelopeWahParameters.voicing);
          parametersValid = hasEnvelopeWahParameters;
        }
        if (parametersValid && effectIds.includes("compressor")) {
          studioCompressorParameters = requestedParameters.compressor;
          const expectedKeys = [
            "threshold_db", "ratio", "knee_db", "attack_ms", "release_ms",
            "makeup_db", "mix",
          ];
          const ranges = [
            [-60, 0], [1, 20], [0, 18], [0.1, 200], [5, 2000], [-12, 18], [0, 1],
          ];
          hasStudioCompressorParameters =
            studioCompressorParameters !== null &&
            typeof studioCompressorParameters === "object" &&
            !Array.isArray(studioCompressorParameters) &&
            Object.keys(studioCompressorParameters).length === expectedKeys.length &&
            expectedKeys.every((key) => Object.prototype.hasOwnProperty.call(
              studioCompressorParameters, key,
            )) && expectedKeys.every((key, index) => {
              const value = studioCompressorParameters[key];
              const [minimum, maximum] = ranges[index];
              return typeof value === "number" && Number.isFinite(value) &&
                value >= minimum && value <= maximum;
            });
          parametersValid = hasStudioCompressorParameters;
        }
        if (parametersValid && effectIds.includes("guitar-graphic-eq")) {
          guitarGraphicEQParameters = requestedParameters["guitar-graphic-eq"];
          const expectedKeys = [
            "layout", "bandwidth_mode", "outer_band_mode", "master_q", "gains_db",
          ];
          const hasExactKeys = guitarGraphicEQParameters !== null &&
            typeof guitarGraphicEQParameters === "object" &&
            !Array.isArray(guitarGraphicEQParameters) &&
            Object.keys(guitarGraphicEQParameters).length === expectedKeys.length &&
            expectedKeys.every((key) => Object.prototype.hasOwnProperty.call(
              guitarGraphicEQParameters, key,
            ));
          const masterQ = guitarGraphicEQParameters?.master_q;
          const scaledMasterQ = typeof masterQ === "number"
            ? (masterQ - 0.25) * 20 : Number.NaN;
          const gains = guitarGraphicEQParameters?.gains_db;
          hasGuitarGraphicEQParameters = hasExactKeys &&
            ["five", "seven", "ten"].includes(guitarGraphicEQParameters.layout) &&
            ["constant", "variable"].includes(guitarGraphicEQParameters.bandwidth_mode) &&
            ["peaking", "shelving"].includes(guitarGraphicEQParameters.outer_band_mode) &&
            typeof masterQ === "number" && Number.isFinite(masterQ) &&
            masterQ >= 0.25 && masterQ <= 4 &&
            Math.abs(scaledMasterQ - Math.round(scaledMasterQ)) < 1e-6 &&
            Array.isArray(gains) && gains.length === 10 &&
            gains.every((gain) => {
              const scaledGain = typeof gain === "number" ? gain * 2 : Number.NaN;
              return typeof gain === "number" && Number.isFinite(gain) &&
                gain >= -12 && gain <= 12 &&
                Math.abs(scaledGain - Math.round(scaledGain)) < 1e-6;
            });
          parametersValid = hasGuitarGraphicEQParameters;
        }
        if (parametersValid && effectIds.includes("delay")) {
          standardDelayParameters = requestedParameters.delay;
          const legacyKeys = [
            "time_ms", "feedback", "mix", "tempo_sync", "bpm", "division",
          ];
          const expectedKeys = [...legacyKeys, "stereo_wet_width"];
          const hasObject = standardDelayParameters !== null &&
            typeof standardDelayParameters === "object" &&
            !Array.isArray(standardDelayParameters);
          const hasExactKeys = hasObject && (
            (Object.keys(standardDelayParameters).length === expectedKeys.length &&
             expectedKeys.every((key) => Object.prototype.hasOwnProperty.call(
               standardDelayParameters, key,
             ))) ||
            ((!hasSourceSchemaVersion || sourceSchemaVersion < 19) &&
             Object.keys(standardDelayParameters).length === legacyKeys.length &&
             legacyKeys.every((key) => Object.prototype.hasOwnProperty.call(
               standardDelayParameters, key,
             )))
          );
          const hasStereoWetWidth = standardDelayParameters !== null &&
            typeof standardDelayParameters === "object" &&
            !Array.isArray(standardDelayParameters) &&
            Object.prototype.hasOwnProperty.call(
              standardDelayParameters, "stereo_wet_width",
            );
          const stereoWetWidth = hasStereoWetWidth
            ? standardDelayParameters.stereo_wet_width : 1;
          const feedbackScaled = typeof standardDelayParameters?.feedback === "number"
            ? standardDelayParameters.feedback * 100 : Number.NaN;
          const mixScaled = typeof standardDelayParameters?.mix === "number"
            ? standardDelayParameters.mix * 100 : Number.NaN;
          hasStandardDelayParameters = hasExactKeys &&
            typeof standardDelayParameters.time_ms === "number" &&
            Number.isInteger(standardDelayParameters.time_ms) &&
            standardDelayParameters.time_ms >= 1 &&
            standardDelayParameters.time_ms <= 16000 &&
            typeof standardDelayParameters.feedback === "number" &&
            Number.isFinite(standardDelayParameters.feedback) &&
            standardDelayParameters.feedback >= 0 &&
            standardDelayParameters.feedback <= 0.95 &&
            Math.abs(feedbackScaled - Math.round(feedbackScaled)) < 1e-6 &&
            typeof standardDelayParameters.mix === "number" &&
            Number.isFinite(standardDelayParameters.mix) &&
            standardDelayParameters.mix >= 0 && standardDelayParameters.mix <= 1 &&
            Math.abs(mixScaled - Math.round(mixScaled)) < 1e-6 &&
            typeof standardDelayParameters.tempo_sync === "boolean" &&
            typeof standardDelayParameters.bpm === "number" &&
            Number.isInteger(standardDelayParameters.bpm) &&
            standardDelayParameters.bpm >= 20 &&
            standardDelayParameters.bpm <= 300 &&
            typeof standardDelayParameters.division === "number" &&
            Number.isInteger(standardDelayParameters.division) &&
            standardDelayParameters.division >= 0 &&
            standardDelayParameters.division <= 13 &&
            typeof stereoWetWidth === "number" &&
            Number.isFinite(stereoWetWidth) &&
            stereoWetWidth >= 0 && stereoWetWidth <= 2 &&
            (hasStereoWetWidth || !hasSourceSchemaVersion ||
             sourceSchemaVersion < 19);
          if (hasStandardDelayParameters && !hasStereoWetWidth) {
            standardDelayParameters = {
              ...standardDelayParameters,
              stereo_wet_width: 1,
            };
          }
          parametersValid = hasStandardDelayParameters;
        }
        if (parametersValid && effectIds.includes("tone-tilt")) {
          toneTiltParameters = requestedParameters["tone-tilt"];
          hasToneTiltParameters = toneTiltParameters !== null &&
            typeof toneTiltParameters === "object" &&
            !Array.isArray(toneTiltParameters) &&
            Object.keys(toneTiltParameters).length === 1 &&
            Object.prototype.hasOwnProperty.call(toneTiltParameters, "gain_db") &&
            typeof toneTiltParameters.gain_db === "number" &&
            Number.isFinite(toneTiltParameters.gain_db) &&
            toneTiltParameters.gain_db >= -6 &&
            toneTiltParameters.gain_db <= 6;
          parametersValid = hasToneTiltParameters;
        }
        if (parametersValid && effectIds.includes("multiband-compressor")) {
          const multibandParameters = requestedParameters[
            "multiband-compressor"
          ];
          multibandCompressorValues =
            this.mergeMultibandCompressorParameters(
              multibandParameters,
              hasSourceSchemaVersion ? sourceSchemaVersion : undefined,
              hasSourceSchemaVersion ? "scene" : "",
            );
          hasMultibandCompressorParameters =
            multibandCompressorValues !== null;
          parametersValid = hasMultibandCompressorParameters;
        }
        if (parametersValid && effectIds.includes("three-band-drive")) {
          const drive = requestedParameters["three-band-drive"];
          const numberRanges = {
            low_mid_crossover_hz: [40, 1000],
            mid_high_crossover_hz: [140, 19000],
            mid_drive: [0, 4],
            high_drive: [0, 4],
            low_level_db: [-24, 12],
            mid_level_db: [-24, 12],
            high_level_db: [-24, 12],
            post_eq_80_hz_db: [-12, 12],
            post_eq_180_hz_db: [-12, 12],
            post_eq_400_hz_db: [-12, 12],
            post_eq_800_hz_db: [-12, 12],
            post_eq_1600_hz_db: [-12, 12],
            post_eq_3000_hz_db: [-12, 12],
            post_eq_5000_hz_db: [-12, 12],
          };
          const booleanKeys = [
            "low_mute", "mid_mute", "high_mute", "low_solo", "mid_solo",
            "high_solo", "oversampling_4x",
          ];
          const keys = [
            ...Object.keys(numberRanges), ...booleanKeys,
            "mid_character", "high_character",
          ];
          hasThreeBandDriveParameters = drive !== null &&
            typeof drive === "object" && !Array.isArray(drive) &&
            Object.keys(drive).length === keys.length &&
            keys.every((key) => Object.prototype.hasOwnProperty.call(drive, key)) &&
            Object.entries(numberRanges).every(([key, [minimum, maximum]]) =>
              typeof drive[key] === "number" && Number.isFinite(drive[key]) &&
              drive[key] >= minimum && drive[key] <= maximum) &&
            drive.mid_high_crossover_hz >= drive.low_mid_crossover_hz + 100 &&
            booleanKeys.every((key) => typeof drive[key] === "boolean") &&
            ["soft", "tube", "grind", "fuzz"].includes(drive.mid_character) &&
            ["soft", "tube", "fizz"].includes(drive.high_character);
          if (hasThreeBandDriveParameters) {
            threeBandDriveValues = [
              drive.low_mid_crossover_hz,
              drive.mid_high_crossover_hz,
              drive.mid_drive,
              drive.high_drive,
              drive.low_level_db,
              drive.mid_level_db,
              drive.high_level_db,
              Number(drive.low_mute), Number(drive.mid_mute),
              Number(drive.high_mute), Number(drive.low_solo),
              Number(drive.mid_solo), Number(drive.high_solo),
              ["soft", "tube", "grind", "fuzz"].indexOf(drive.mid_character),
              drive.high_character === "fizz" ? 4
                : ["soft", "tube"].indexOf(drive.high_character),
              drive.oversampling_4x ? 4 : 1,
              drive.post_eq_80_hz_db, drive.post_eq_180_hz_db,
              drive.post_eq_400_hz_db, drive.post_eq_800_hz_db,
              drive.post_eq_1600_hz_db, drive.post_eq_3000_hz_db,
              drive.post_eq_5000_hz_db,
            ];
          }
          parametersValid = hasThreeBandDriveParameters;
        }
        if (parametersValid && effectIds.includes("mono-guitar-synth")) {
          monoGuitarSynthParameters = requestedParameters["mono-guitar-synth"];
          monoGuitarSynthValues =
            monoGuitarSynthValuesFromPresetParameters(monoGuitarSynthParameters);
          hasMonoGuitarSynthParameters = monoGuitarSynthValues !== null;
          parametersValid = hasMonoGuitarSynthParameters;
        }
        if (parametersValid && effectIds.includes("bass-attack-softener")) {
          bassAttackSoftenerParameters = requestedParameters[
            "bass-attack-softener"
          ];
          const keys = [
            "sensitivity", "softening", "tone_hz", "mix", "level_db",
            "smoothing_ms",
          ];
          const bounds = [
            [0.25, 4], [0, 1], [800, 18000], [0, 1], [-24, 12], [0, 100],
          ];
          const hasExactBassAttackSoftenerKeys =
            bassAttackSoftenerParameters !== null &&
            typeof bassAttackSoftenerParameters === "object" &&
            !Array.isArray(bassAttackSoftenerParameters) &&
            Object.keys(bassAttackSoftenerParameters).length === keys.length &&
            keys.every((key) => Object.prototype.hasOwnProperty.call(
              bassAttackSoftenerParameters, key,
            ));
          hasBassAttackSoftenerParameters = hasExactBassAttackSoftenerKeys &&
            keys.every((key, index) => {
            const value = bassAttackSoftenerParameters[key];
            const [minimum, maximum] = bounds[index];
            return typeof value === "number" && Number.isFinite(value) &&
              value >= minimum && value <= maximum;
          });
          if (hasBassAttackSoftenerParameters) {
            bassAttackSoftenerValues = keys.map((key) =>
              bassAttackSoftenerParameters[key]);
          }
          parametersValid = hasBassAttackSoftenerParameters;
        }
        if (parametersValid && effectIds.includes("pick-burst")) {
          pickBurstParameters = requestedParameters["pick-burst"];
          const keys = [
            "threshold_db", "decay_ms", "power", "tone_hz", "mix", "level_db",
          ];
          const bounds = [
            [-48, -6], [80, 1200], [0, 1], [300, 12000], [0, 1], [-24, 12],
          ];
          const hasExactKeys = pickBurstParameters !== null &&
            typeof pickBurstParameters === "object" &&
            !Array.isArray(pickBurstParameters) &&
            Object.keys(pickBurstParameters).length === keys.length &&
            keys.every((key) => Object.prototype.hasOwnProperty.call(
              pickBurstParameters, key,
            ));
          hasPickBurstParameters = hasExactKeys && keys.every((key, index) => {
            const value = pickBurstParameters[key];
            const [minimum, maximum] = bounds[index];
            return typeof value === "number" && Number.isFinite(value) &&
              value >= minimum && value <= maximum;
          });
          if (hasPickBurstParameters) {
            pickBurstValues = keys.map((key) => pickBurstParameters[key]);
          }
          parametersValid = hasPickBurstParameters;
        }
        if (parametersValid && effectIds.includes("am-ring-mod")) {
          amRingModParameters = requestedParameters["am-ring-mod"];
          const keys = ["rate_hz", "depth", "mix", "level_db"];
          const bounds = [[0.1, 2000, 0.1], [0, 1, 0.01],
            [0, 1, 0.01], [-24, 12, 0.1]];
          const hasExactKeys = amRingModParameters !== null &&
            typeof amRingModParameters === "object" &&
            !Array.isArray(amRingModParameters) &&
            Object.keys(amRingModParameters).length === keys.length &&
            keys.every((key) => Object.prototype.hasOwnProperty.call(
              amRingModParameters, key,
            ));
          hasAmRingModParameters = hasExactKeys && keys.every((key, index) => {
            const value = amRingModParameters[key];
            const [minimum, maximum, step] = bounds[index];
            const steps = (value - minimum) / step;
            return typeof value === "number" && Number.isFinite(value) &&
              value >= minimum && value <= maximum &&
              Math.abs(steps - Math.round(steps)) <= 1e-6;
          });
          if (hasAmRingModParameters) {
            amRingModValues = keys.map((key) => amRingModParameters[key]);
          }
          parametersValid = hasAmRingModParameters;
        }
        if (parametersValid && effectIds.includes("tape-echo")) {
          tapeEchoParameters = requestedParameters["tape-echo"];
          const keys = ["time_mode", "time_ms", "tempo_bpm", "tap_division",
            "feedback", "mix", "record_level", "tape_bias", "tape_noise",
            "wow_flutter", "spillover", "independent_stereo_times",
            "left_time_ms", "right_time_ms", "left_tap_division",
            "right_tap_division"];
          const bounds = [[0, 1, 1], [1, 2000, 1], [20, 300, 1], [0, 13, 1],
            [0, 0.95, 0.01], [0, 1, 0.01], [0, 1, 0.01], [0, 1, 0.01],
            [0, 1, 0.01], [0, 1, 0.01], [0, 1, 1], [0, 1, 1],
            [1, 2000, 1], [1, 2000, 1], [0, 13, 1], [0, 13, 1]];
          const hasExactKeys = tapeEchoParameters !== null &&
            typeof tapeEchoParameters === "object" &&
            !Array.isArray(tapeEchoParameters) &&
            Object.keys(tapeEchoParameters).length === keys.length &&
            keys.every((key) => Object.prototype.hasOwnProperty.call(
              tapeEchoParameters, key,
            ));
          hasTapeEchoParameters = hasExactKeys && keys.every((key, index) => {
            const value = tapeEchoParameters[key];
            const [minimum, maximum, step] = bounds[index];
            const steps = (value - minimum) / step;
            return typeof value === "number" && Number.isFinite(value) &&
              value >= minimum && value <= maximum &&
              Math.abs(steps - Math.round(steps)) <= 1e-6;
          });
          if (hasTapeEchoParameters) {
            tapeEchoValues = keys.map((key) => tapeEchoParameters[key]);
          }
          parametersValid = hasTapeEchoParameters;
        }
        if (parametersValid && effectIds.includes("octave-fuzz")) {
          octaveFuzzParameters = requestedParameters["octave-fuzz"];
          const keys = ["boost", "volume", "octave_switch"];
          const bounds = [[0, 1, 0.01], [0, 2, 0.01], [0, 1, 1]];
          const hasExactKeys = octaveFuzzParameters !== null &&
            typeof octaveFuzzParameters === "object" &&
            !Array.isArray(octaveFuzzParameters) &&
            Object.keys(octaveFuzzParameters).length === keys.length &&
            keys.every((key) => Object.prototype.hasOwnProperty.call(
              octaveFuzzParameters, key,
            ));
          hasOctaveFuzzParameters = hasExactKeys && keys.every((key, index) => {
            const value = octaveFuzzParameters[key];
            const [minimum, maximum, step] = bounds[index];
            const steps = (value - minimum) / step;
            return typeof value === "number" && Number.isFinite(value) &&
              value >= minimum && value <= maximum &&
              Math.abs(steps - Math.round(steps)) <= 1e-6;
          });
          if (hasOctaveFuzzParameters) {
            octaveFuzzValues = keys.map((key) => octaveFuzzParameters[key]);
          }
          parametersValid = hasOctaveFuzzParameters;
        }
        if (parametersValid && effectIds.includes("stereo-crossover")) {
          stereoCrossoverParameters = requestedParameters["stereo-crossover"];
          hasStereoCrossoverParameters = validNumericStage(
            "stereo-crossover", stereoCrossoverParameters,
          );
          if (hasStereoCrossoverParameters) {
            stereoCrossoverValues = numericStageControls({
              "stereo-crossover": stereoCrossoverParameters,
            }).stereoCrossover;
          }
          parametersValid = hasStereoCrossoverParameters;
        }
        if (parametersValid && effectIds.includes("asheville-pattrn")) {
          ashevillePattrnParameters = requestedParameters["asheville-pattrn"];
          hasAshevillePattrnParameters = validNumericStage(
            "asheville-pattrn", ashevillePattrnParameters,
          );
          if (hasAshevillePattrnParameters) {
            ashevillePattrnValues = numericStageControls({
              "asheville-pattrn": ashevillePattrnParameters,
            }).ashevillePattrn;
          }
          parametersValid = hasAshevillePattrnParameters;
        }
        if (parametersValid && effectIds.includes("rock-box-distortion")) {
          rockBoxDistParameters = requestedParameters["rock-box-distortion"];
          hasRockBoxDistParameters = validNumericStage(
            "rock-box-distortion", rockBoxDistParameters,
          );
          if (hasRockBoxDistParameters) {
            rockBoxDistValues = numericStageControls({
              "rock-box-distortion": rockBoxDistParameters,
            }).rockBoxDistortion;
          }
          parametersValid = hasRockBoxDistParameters;
        }
        if (parametersValid && effectIds.includes("rock-box-boost")) {
          rockBoxBoostParameters = requestedParameters["rock-box-boost"];
          hasRockBoxBoostParameters = validNumericStage(
            "rock-box-boost", rockBoxBoostParameters,
          );
          if (hasRockBoxBoostParameters) {
            rockBoxBoostValues = numericStageControls({
              "rock-box-boost": rockBoxBoostParameters,
            }).rockBoxBoost;
          }
          parametersValid = hasRockBoxBoostParameters;
        }
        if (parametersValid && effectIds.includes("stereo-panner")) {
          stereoPannerParameters = requestedParameters["stereo-panner"];
          hasStereoPannerParameters = validNumericStage(
            "stereo-panner", stereoPannerParameters,
          );
          if (hasStereoPannerParameters) {
            stereoPannerValues = numericStageControls({
              "stereo-panner": stereoPannerParameters,
            }).stereoPanner;
          }
          parametersValid = hasStereoPannerParameters;
        }
        if (parametersValid && effectIds.includes("poly-sustain")) {
          polySustainParameters = requestedParameters["poly-sustain"];
          hasPolySustainParameters = validNumericStage(
            "poly-sustain", polySustainParameters,
          );
          if (hasPolySustainParameters) {
            polySustainValues = numericStageControls({
              "poly-sustain": polySustainParameters,
            }).polySustain;
          }
          parametersValid = hasPolySustainParameters;
        }
        if (parametersValid && effectIds.includes("step-filter-delay")) {
          stepFilterDelayParameters = requestedParameters["step-filter-delay"];
          hasStepFilterDelayParameters = validNumericStage(
            "step-filter-delay", stepFilterDelayParameters,
          );
          if (hasStepFilterDelayParameters) {
            stepFilterDelayValues = numericStageControls({
              "step-filter-delay": stepFilterDelayParameters,
            }).stepFilterDelay;
          }
          parametersValid = hasStepFilterDelayParameters;
        }
        if (parametersValid && effectIds.includes("volume-pan")) {
          volumePanParameters = requestedParameters["volume-pan"];
          hasVolumePanParameters = validNumericStage(
            "volume-pan", volumePanParameters,
          );
          if (hasVolumePanParameters) {
            volumePanValues = numericStageControls({
              "volume-pan": volumePanParameters,
            }).volumePan;
          }
          parametersValid = hasVolumePanParameters;
        }
        if (parametersValid && effectIds.includes("stereo-filter")) {
          stereoFilterParameters = requestedParameters["stereo-filter"];
          hasStereoFilterParameters = validNumericStage(
            "stereo-filter", stereoFilterParameters,
          );
          if (hasStereoFilterParameters) {
            stereoFilterValues = numericStageControls({
              "stereo-filter": stereoFilterParameters,
            }).stereoFilter;
          }
          parametersValid = hasStereoFilterParameters;
        }
        if (parametersValid && effectIds.includes("step-tremolo")) {
          stepTremoloParameters = requestedParameters["step-tremolo"];
          hasStepTremoloParameters = validNumericStage(
            "step-tremolo", stepTremoloParameters,
          );
          if (hasStepTremoloParameters) {
            stepTremoloValues = numericStageControls({
              "step-tremolo": stepTremoloParameters,
            }).stepTremolo;
          }
          parametersValid = hasStepTremoloParameters;
        }
        if (parametersValid && effectIds.includes("deluxe-looper")) {
          deluxeLooperParameters = requestedParameters["deluxe-looper"];
          hasDeluxeLooperParameters = validNumericStage(
            "deluxe-looper", deluxeLooperParameters,
          );
          if (hasDeluxeLooperParameters) {
            deluxeLooperValues = numericStageControls({
              "deluxe-looper": deluxeLooperParameters,
            }).deluxeLooper;
          }
          parametersValid = hasDeluxeLooperParameters;
        }
        if (parametersValid && effectIds.includes("chromatic-pitch-delay")) {
          chromaticPitchDelayParameters =
            requestedParameters["chromatic-pitch-delay"];
          hasChromaticPitchDelayParameters = validNumericStage(
            "chromatic-pitch-delay", chromaticPitchDelayParameters,
          );
          if (hasChromaticPitchDelayParameters) {
            chromaticPitchDelayValues = numericStageControls({
              "chromatic-pitch-delay": chromaticPitchDelayParameters,
            }).chromaticPitchDelay;
          }
          parametersValid = hasChromaticPitchDelayParameters;
        }
      }
      if (parametersValid && message.type === "apply-effect-scene" &&
          Number.isInteger(sourceSchemaVersion) && sourceSchemaVersion < 30 &&
          !hasAmRingModParameters) {
        amRingModParameters = {
          rate_hz: 440, depth: 0.5, mix: 1, level_db: 0,
        };
        amRingModValues = [440, 0.5, 1, 0];
        hasAmRingModParameters = true;
      }
      if (parametersValid && message.type === "apply-effect-scene" &&
          Number.isInteger(sourceSchemaVersion) && sourceSchemaVersion < 31 &&
          !hasTapeEchoParameters) {
        tapeEchoParameters = {
          time_mode: 0, time_ms: 350, tempo_bpm: 120, tap_division: 4,
          feedback: 0.35, mix: 0.25, record_level: 0.25, tape_bias: 0.35,
          tape_noise: 0, wow_flutter: 0.15, spillover: 0,
          independent_stereo_times: 0, left_time_ms: 350, right_time_ms: 350,
          left_tap_division: 4, right_tap_division: 4,
        };
        tapeEchoValues = [0, 350, 120, 4, 0.35, 0.25, 0.25, 0.35, 0,
          0.15, 0, 0, 350, 350, 4, 4];
        hasTapeEchoParameters = true;
      }
      if (parametersValid && message.type === "apply-effect-scene" &&
          Number.isInteger(sourceSchemaVersion) && sourceSchemaVersion < 32 &&
          !hasOctaveFuzzParameters) {
        octaveFuzzParameters = {
          boost: 0.55, volume: 0.75, octave_switch: 1,
        };
        octaveFuzzValues = [0.55, 0.75, 1];
        hasOctaveFuzzParameters = true;
      }
      if (parametersValid && message.type === "apply-effect-scene" &&
          Number.isInteger(sourceSchemaVersion) && sourceSchemaVersion < 33 &&
          !hasStereoCrossoverParameters) {
        stereoCrossoverParameters = {
          frequency_hz: 500, frequency_multiplier: 0,
          low_level_left_db: 0, low_level_right_db: 0,
          high_level_left_db: 0, high_level_right_db: 0,
          low_pan_left: -1, high_pan_left: -1,
          low_pan_right: 1, high_pan_right: 1,
          level_db: 0, balance: 0,
        };
        stereoCrossoverValues = [500, 0, 0, 0, 0, 0, -1, -1, 1, 1, 0, 0];
        hasStereoCrossoverParameters = true;
      }
      if (parametersValid && message.type === "apply-effect-scene" &&
          Number.isInteger(sourceSchemaVersion) && sourceSchemaVersion < 34 &&
          !hasAshevillePattrnParameters) {
        ashevillePattrnParameters = {
          bank: 0, pattern: 0,
          band_1_level: 1, band_2_level: 1, band_3_level: 1,
          band_4_level: 1, band_5_level: 1, band_6_level: 1,
          band_7_level: 1, band_8_level: 1,
          drive_db: 0, output_db: 0, mix: 0.5, rate_hz: 0.75,
          resonance_q: 3, envelope_shape: 0.5, smoothing_ms: 10,
        };
        ashevillePattrnValues = [
          0, 0, 1, 1, 1, 1, 1, 1, 1, 1,
          0, 0, 0.5, 0.75, 3, 0.5, 10,
        ];
        hasAshevillePattrnParameters = true;
      }
      if (parametersValid && message.type === "apply-effect-scene" &&
          Number.isInteger(sourceSchemaVersion) && sourceSchemaVersion < 35 &&
          !hasRockBoxDistParameters) {
        rockBoxDistParameters = {
          drive: 0.5, tone: 0.5, level_db: 0, smoothing_ms: 10,
        };
        rockBoxDistValues = [0.5, 0.5, 0, 10];
        hasRockBoxDistParameters = true;
      }
      if (parametersValid && message.type === "apply-effect-scene" &&
          Number.isInteger(sourceSchemaVersion) && sourceSchemaVersion < 36 &&
          !hasRockBoxBoostParameters) {
        rockBoxBoostParameters = {
          boost_db: 0, level_db: 0, smoothing_ms: 10,
        };
        rockBoxBoostValues = [0, 0, 10];
        hasRockBoxBoostParameters = true;
      }
      if (parametersValid && message.type === "apply-effect-scene" &&
          Number.isInteger(sourceSchemaVersion) && sourceSchemaVersion < 37 &&
          !hasStereoPannerParameters) {
        stereoPannerParameters = {
          rate_hz: 0.5, width_percent: 100, waveform: 0, tempo_sync: 0,
          tempo_bpm: 120, division: 5, duty_cycle_percent: 50,
          shape_percent: 50, phase_degrees: 180, pan_center_percent: 0,
          ducking_percent: 0, level_db: 0, balance_percent: 0, smoothing_ms: 10,
        };
        stereoPannerValues = [0.5, 100, 0, 0, 120, 5, 50, 50, 180, 0, 0, 0, 0, 10];
        hasStereoPannerParameters = true;
      }
      if (parametersValid && message.type === "apply-effect-scene" &&
          Number.isInteger(sourceSchemaVersion) && sourceSchemaVersion < 38 &&
          !hasPolySustainParameters) {
        polySustainParameters = {
          interval_semitones: 0, attack_ms: 222, decay_ms: 2000,
          fx_level: 1, level_db: 0, operation: 0,
        };
        polySustainValues = [0, 222, 2000, 1, 0, 0];
        hasPolySustainParameters = true;
      }
      if (parametersValid && message.type === "apply-effect-scene" &&
          Number.isInteger(sourceSchemaVersion) && sourceSchemaVersion < 39 &&
          !hasStepFilterDelayParameters) {
        stepFilterDelayParameters = {
          delay_time_ms: 350, delay_tempo_sync: 0, delay_division: 4,
          step_tempo_sync: 1, tempo_bpm: 120, step_division: 10,
          step_rate_hz: 8, feedback: 0.35, mix: 0.25, filter_mode: 0,
          minimum_cutoff_hz: 120, maximum_cutoff_hz: 6000,
          resonance_q: 0.707, depth: 1, shape: 0.15, smoothing_ms: 4,
          step_phase: 0, step_1: 0, step_2: 0.72, step_3: 0.18,
          step_4: 0.88, step_5: 0.32, step_6: 0.62, step_7: 0.08,
          step_8: 0.96, step_9: 0.24, step_10: 0.78, step_11: 0.12,
          step_12: 0.90, step_13: 0.38, step_14: 0.68, step_15: 0.04,
          step_16: 0.84,
        };
        stepFilterDelayValues = [350, 0, 4, 1, 120, 10, 8, 0.35, 0.25, 0,
          120, 6000, 0.707, 1, 0.15, 4, 0, 0, 0.72, 0.18, 0.88, 0.32,
          0.62, 0.08, 0.96, 0.24, 0.78, 0.12, 0.90, 0.38, 0.68, 0.04, 0.84];
        hasStepFilterDelayParameters = true;
      }
      if (parametersValid && message.type === "apply-effect-scene" &&
          Number.isInteger(sourceSchemaVersion) && sourceSchemaVersion < 40 &&
          !hasVolumePanParameters) {
        volumePanParameters = {
          position: 1, minimum_db: -96, maximum_db: 0, taper: 0,
          balance: 0, input_select: 0, left_pan: -100, right_pan: 100,
          output_level_db: 0, bypassed: 0, bypass_mode: 0,
        };
        volumePanValues = [1, -96, 0, 0, 0, 0, -100, 100, 0, 0, 0];
        hasVolumePanParameters = true;
      }
      if (parametersValid && message.type === "apply-effect-scene" &&
          Number.isInteger(sourceSchemaVersion) && sourceSchemaVersion < 41 &&
          !hasStereoFilterParameters) {
        stereoFilterParameters = {
          type: 1, frequency_hz: 1000, order: 2, q: 0.707, gain_db: 0,
          low_cut_hz: 0, high_cut_hz: 0, pan_left: -100, pan_right: 100,
          phase: 0, delay_time_ms: 5, depth: 0.5, feedback: 0.5, level_db: 0,
          balance: 0, lfo_enabled: 0, lfo_shape: 0, lfo_rate_hz: 0.5,
          lfo_duty_percent: 50, mod_frequency_hz: 4000, lfo_quantize_steps: 0,
          mode: 0, sweep_shape: 1, tempo_sync: 0, tempo_bpm: 120,
          tempo_division: 1, sensitivity_db: -36, attack_ms: 5, release_ms: 80,
          emphasis: 0, ladder_resonance: 0.25, ladder_drive: 0,
          ladder_bass_comp: 0, ladder_order: 4, mix_percent: 50,
          detector_source: 0, allpass_stages: 1, allpass_feedback: 0,
          lfo_astable_beta: 0,
        };
        stereoFilterValues = numericStageControls({
          "stereo-filter": stereoFilterParameters,
        }).stereoFilter;
        hasStereoFilterParameters = true;
      }
      if (parametersValid && message.type === "apply-effect-scene" &&
          Number.isInteger(sourceSchemaVersion) && sourceSchemaVersion < 42 &&
          !hasStepTremoloParameters) {
        stepTremoloParameters = {
          rate_hz: 4, depth: 0.75, step_count: 8,
          step_1: 1, step_2: 0.75, step_3: 0.5, step_4: 0.75,
          step_5: 1, step_6: 0.75, step_7: 0.5, step_8: 0.75,
          step_9: 1, step_10: 0.75, step_11: 0.5, step_12: 0.75,
          step_13: 1, step_14: 0.75, step_15: 0.5, step_16: 0.75,
          transition_ms: 4,
        };
        stepTremoloValues = numericStageControls({
          "step-tremolo": stepTremoloParameters,
        }).stepTremolo;
        hasStepTremoloParameters = true;
      }
      if (parametersValid && message.type === "apply-effect-scene" &&
          Number.isInteger(sourceSchemaVersion) && sourceSchemaVersion < 43 &&
          !hasDeluxeLooperParameters) {
        deluxeLooperParameters = Object.fromEntries(
          Object.entries(NUMERIC_SCHEMAS["deluxe-looper"])
            .map(([key, spec]) => [key, spec.defaultValue]),
        );
        deluxeLooperValues = numericStageControls({
          "deluxe-looper": deluxeLooperParameters,
        }).deluxeLooper;
        hasDeluxeLooperParameters = true;
      }
      if (parametersValid && message.type === "apply-effect-scene" &&
          Number.isInteger(sourceSchemaVersion) && sourceSchemaVersion < 44 &&
          !hasChromaticPitchDelayParameters) {
        chromaticPitchDelayParameters = Object.fromEntries(
          Object.entries(NUMERIC_SCHEMAS["chromatic-pitch-delay"])
            .map(([key, spec]) => [key, spec.defaultValue]),
        );
        chromaticPitchDelayValues = numericStageControls({
          "chromatic-pitch-delay": chromaticPitchDelayParameters,
        }).chromaticPitchDelay;
        hasChromaticPitchDelayParameters = true;
      }
      let accepted = Array.isArray(requested) &&
        requested.length === EFFECTS.length &&
        this.enabled.length === EFFECTS.length;
      let failedIndex = -1;
      let failedField = accepted ? "" : "enabled";
      let changedCount = 0;
      let rollbackSucceeded = true;
      const sceneOrder = message.rigOrder === undefined ? null : rigProcessOrder(message.rigOrder);
      if (accepted && message.drives !== undefined &&
          (message.type !== "apply-effect-scene" || ![25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44].includes(sourceSchemaVersion) ||
           !validDriveScene(message.drives, sourceSchemaVersion))) {
        accepted = false;
        failedField = "parameters";
      }
      if (accepted && message.rigOrder !== undefined &&
          (message.type !== "apply-effect-scene" || ![24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44].includes(sourceSchemaVersion) ||
           this.rigMove || !canApplyPresetProcessOrder({
             pipelineOrder: this.pipelineProcessOrder, extraOrder: this.extraProcessOrder,
           }, sceneOrder, this.active))) {
        accepted = false;
        failedField = "rigOrder";
      }
      if (accepted && !cleanBoostValid) {
        accepted = false;
        failedField = "cleanBoostDb";
      }
      if (accepted && !parametersValid) {
        accepted = false;
        failedField = "parameters";
      }
      if (accepted && !outputDspValid) {
        accepted = false;
        failedField = "outputDsp";
      }
      if (accepted) {
        for (let index = 0; index < EFFECTS.length; index += 1) {
          if (typeof requested[index] !== "boolean") {
            accepted = false;
            failedField = "enabled";
            break;
          }
          this.sceneRollbackEnabled[index] = this.enabled[index] ? 1 : 0;
        }
      }
      if (accepted) {
        for (let index = 0; index < EFFECTS.length; index += 1) {
          if (this.enabled[index] === requested[index]) continue;
          if (this.module._tf_chain_set_enabled(
            this.chain, index, requested[index] ? 1 : 0,
          ) !== 1) {
            accepted = false;
            failedIndex = index;
            failedField = "enabled";
            break;
          }
          this.enabled[index] = requested[index];
          changedCount += 1;
        }
      }
      if (!accepted && failedIndex >= 0) {
        for (let index = 0; index < EFFECTS.length; index += 1) {
          const previous = this.sceneRollbackEnabled[index] !== 0;
          if (this.enabled[index] === previous) continue;
          if (this.module._tf_chain_set_enabled(
            this.chain, index, previous ? 1 : 0,
          ) !== 1) {
            rollbackSucceeded = false;
          } else {
            this.enabled[index] = previous;
          }
        }
        changedCount = 0;
      }
      if (accepted && hasCleanBoostDb) {
        this.module._tf_chain_set_clean_boost(this.chain, cleanBoostDb);
      }
      if (accepted && hasGruntBoostGainDb) {
        this.module._tf_chain_set_grunt_boost(this.chain, gruntBoostGainDb);
      }
      if (accepted && hasDattorroParameters) {
        this.module._tf_chain_set_dattorro_reverb(
          this.chain,
          ["room", "plate", "large"].indexOf(dattorroParameters.mode),
          dattorroParameters.time_seconds,
          dattorroParameters.predelay_ms,
          dattorroParameters.color_percent,
          dattorroParameters.mix_percent,
        );
      }
      if (accepted && hasEnvelopeWahParameters) {
        this.module._tf_chain_set_envelope_wah(
          this.chain,
          envelopeWahParameters.sensitivity,
          envelopeWahParameters.minimum_hz,
          envelopeWahParameters.maximum_hz,
          envelopeWahParameters.resonance_q,
          envelopeWahParameters.level_db,
          envelopeWahParameters.attack_ms,
          envelopeWahParameters.release_ms,
          envelopeWahParameters.smoothing_ms,
          envelopeWahParameters.direction === "down" ? 1 : 0,
          ["lowpass", "bandpass", "highpass"].indexOf(
            envelopeWahParameters.filter_mode,
          ),
          ["custom", "classic-funk", "soft-soul", "fast-quack",
            "wide-sweep", "dark-vowel", "reverse-funk", "single-coils",
            "humbuckers"].indexOf(envelopeWahParameters.voicing),
        );
      }
      if (accepted && hasStudioCompressorParameters) {
        this.module._tf_chain_set_compressor(
          this.chain,
          studioCompressorParameters.threshold_db,
          studioCompressorParameters.ratio,
          studioCompressorParameters.knee_db,
          studioCompressorParameters.attack_ms,
          studioCompressorParameters.release_ms,
          studioCompressorParameters.makeup_db,
          studioCompressorParameters.mix,
        );
      }
      if (accepted && hasGuitarGraphicEQParameters) {
        const layout = ["five", "seven", "ten"].indexOf(
          guitarGraphicEQParameters.layout,
        );
        this.module._tf_chain_set_guitar_graphic_eq(
          this.chain,
          layout,
          ...guitarGraphicEQParameters.gains_db,
          guitarGraphicEQParameters.bandwidth_mode === "variable" ? 1 : 0,
          guitarGraphicEQParameters.master_q,
          guitarGraphicEQParameters.outer_band_mode === "shelving" ? 1 : 0,
        );
      }
      if (accepted && hasStandardDelayParameters) {
        if (standardDelayParameters.tempo_sync) {
          this.module._tf_chain_set_delay_tempo(
            this.chain,
            standardDelayParameters.bpm,
            standardDelayParameters.division,
            standardDelayParameters.feedback,
            standardDelayParameters.mix,
          );
        } else {
          this.module._tf_chain_set_delay(
            this.chain,
            standardDelayParameters.time_ms,
            standardDelayParameters.feedback,
            standardDelayParameters.mix,
          );
        }
        this.module._tf_chain_set_delay_stereo_wet_width(
          this.chain, standardDelayParameters.stereo_wet_width,
        );
      }
      if (accepted && hasToneTiltParameters) {
        this.module._tf_chain_set_shelf_tilt_eq(
          this.chain, 3, 1000, toneTiltParameters.gain_db,
        );
      }
      if (accepted && hasOutputDsp) {
        if (configureOutputDsp(
          this.module, this.chain, requestedOutputDsp,
        ) !== 1) {
          accepted = false;
          failedField = "outputDsp";
        } else {
          this.outputDspSettings = requestedOutputDsp;
        }
      }
      if (accepted && hasMultibandCompressorParameters) {
        this.configureMultiband(multibandCompressorValues);
      }
      if (accepted && hasThreeBandDriveParameters) {
        this.configureThreeBandDrive(threeBandDriveValues);
      }
      if (accepted && hasMonoGuitarSynthParameters) {
        this.configureMonoGuitarSynth(monoGuitarSynthValues);
      }
      if (accepted && hasBassAttackSoftenerParameters) {
        this.module._tf_chain_set_bass_attack_softener(
          this.chain, ...bassAttackSoftenerValues,
        );
      }
      if (accepted && hasPickBurstParameters) {
        this.module._tf_chain_set_pick_burst(this.chain, ...pickBurstValues);
      }
      if (accepted && hasAmRingModParameters) {
        this.configureAmRingMod(amRingModValues);
      }
      if (accepted && hasTapeEchoParameters) {
        this.configureTapeEcho(tapeEchoValues);
      }
      if (accepted && hasOctaveFuzzParameters) {
        this.configureOctaveFuzz(octaveFuzzValues);
      }
      if (accepted && hasStereoCrossoverParameters) {
        this.configureStereoCrossover(stereoCrossoverValues);
      }
      if (accepted && hasAshevillePattrnParameters) {
        this.module._tf_chain_set_asheville_pattrn(
          this.chain, ...ashevillePattrnValues,
        );
      }
      if (accepted && hasRockBoxDistParameters) {
        this.configureRockBoxDist(rockBoxDistValues);
      }
      if (accepted && hasRockBoxBoostParameters) {
        this.configureRockBoxBoost(rockBoxBoostValues);
      }
      if (accepted && hasStereoPannerParameters) {
        this.module._tf_chain_set_stereo_panner(this.chain, ...stereoPannerValues);
      }
      if (accepted && hasPolySustainParameters) {
        this.configurePolySustain(polySustainValues);
      }
      if (accepted && hasStepFilterDelayParameters) {
        this.configureStepFilterDelay(stepFilterDelayValues);
      }
      if (accepted && hasVolumePanParameters) {
        this.configureVolumePan(volumePanValues);
      }
      if (accepted && hasStereoFilterParameters) {
        this.configureStereoFilter(stereoFilterValues);
      }
      if (accepted && hasStepTremoloParameters) {
        this.configureStepTremolo(stepTremoloValues);
      }
      if (accepted && hasDeluxeLooperParameters) {
        this.configureDeluxeLooper(deluxeLooperValues);
      }
      if (accepted && hasChromaticPitchDelayParameters) {
        this.configureChromaticPitchDelay(chromaticPitchDelayValues);
      }
      if (accepted && message.drives) {
        const drives = message.drives;
        this.module._tf_chain_set_overdrive(this.chain, ...drives.overdrive);
        this.module._tf_chain_set_mid_overdrive(this.chain, ...drives.midOverdrive);
        this.module._tf_chain_set_high_gain_distortion(this.chain, ...drives.highGainDistortion);
        this.module._tf_chain_set_round_fuzz(this.chain, ...drives.roundFuzz);
        this.module._tf_chain_edit_drive(this.chain, drives.drive[0]);
        if (drives.manualThruZeroFlanger) {
          this.configureManualThruZeroFlanger(drives.manualThruZeroFlanger);
        }
        if (drives.octobot) {
          this.configureOctobot(drives.octobot);
        }
      }
      if (accepted && sceneOrder) {
        this.rigOrder = message.rigOrder;
        this.pipelineProcessOrder = sceneOrder.pipelineOrder;
        this.extraProcessOrder = sceneOrder.extraOrder;
      }
      const response = {
        type: "effect-scene-applied",
        requestId: Number.isSafeInteger(message.requestId) ? message.requestId : -1,
        accepted,
        failedIndex,
        failedField,
        changedCount,
        rollbackSucceeded,
        captureSampleCount: this.captureOffset,
        memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
        outputDspMemoryBytes:
          this.module._tf_chain_output_dsp_memory_bytes(this.chain),
        wasmMemoryBytes: this.module.HEAPF32.buffer.byteLength,
      };
      if (accepted && hasCleanBoostDb) response.cleanBoostDb = cleanBoostDb;
      if (accepted && hasOutputDsp) response.outputDsp = requestedOutputDsp;
      if (accepted && hasGruntBoostGainDb) {
        response.parameters = {
          "grunt-boost-project-authored": { gain_db: gruntBoostGainDb },
        };
      }
      if (accepted && hasOctaveFuzzParameters) {
        response.parameters = {
          ...response.parameters,
          "octave-fuzz": { ...octaveFuzzParameters },
        };
      }
      if (accepted && hasStereoCrossoverParameters) {
        response.parameters = {
          ...response.parameters,
          "stereo-crossover": { ...stereoCrossoverParameters },
        };
      }
      if (accepted && hasAshevillePattrnParameters) {
        response.parameters = {
          ...response.parameters,
          "asheville-pattrn": { ...ashevillePattrnParameters },
        };
      }
      if (accepted && hasRockBoxDistParameters) {
        response.parameters = {
          ...response.parameters,
          "rock-box-distortion": { ...rockBoxDistParameters },
        };
      }
      if (accepted && hasRockBoxBoostParameters) {
        response.parameters = {
          ...response.parameters,
          "rock-box-boost": { ...rockBoxBoostParameters },
        };
      }
      if (accepted && hasStereoPannerParameters) {
        response.parameters = {
          ...response.parameters,
          "stereo-panner": { ...stereoPannerParameters },
        };
      }
      if (accepted && hasPolySustainParameters) {
        response.parameters = {
          ...response.parameters,
          "poly-sustain": { ...polySustainParameters },
        };
      }
      if (accepted && hasStepFilterDelayParameters) {
        response.parameters = {
          ...response.parameters,
          "step-filter-delay": { ...stepFilterDelayParameters },
        };
      }
      if (accepted && hasVolumePanParameters) {
        response.parameters = {
          ...response.parameters,
          "volume-pan": { ...volumePanParameters },
        };
      }
      if (accepted && hasStereoFilterParameters) {
        response.parameters = {
          ...response.parameters,
          "stereo-filter": { ...stereoFilterParameters },
        };
      }
      if (accepted && hasStepTremoloParameters) {
        response.parameters = {
          ...response.parameters,
          "step-tremolo": { ...stepTremoloParameters },
        };
      }
      if (accepted && hasDeluxeLooperParameters) {
        response.parameters = {
          ...response.parameters,
          "deluxe-looper": { ...deluxeLooperParameters },
        };
      }
      if (accepted && hasChromaticPitchDelayParameters) {
        response.parameters = {
          ...response.parameters,
          "chromatic-pitch-delay": { ...chromaticPitchDelayParameters },
        };
      }
      if (accepted && hasDattorroParameters) {
        response.parameters = {
          ...response.parameters,
          "dattorro-reverb": { ...dattorroParameters },
        };
      }
      if (accepted && hasEnvelopeWahParameters) {
        response.parameters = {
          ...response.parameters,
          "envelope-wah": { ...envelopeWahParameters },
        };
      }
      if (accepted && hasStudioCompressorParameters) {
        response.parameters = {
          ...response.parameters,
          compressor: { ...studioCompressorParameters },
        };
      }
      if (accepted && hasGuitarGraphicEQParameters) {
        response.parameters = {
          ...response.parameters,
          "guitar-graphic-eq": { ...guitarGraphicEQParameters },
        };
      }
      if (accepted && hasStandardDelayParameters) {
        response.parameters = {
          ...response.parameters,
          delay: { ...standardDelayParameters },
        };
      }
      if (accepted && hasToneTiltParameters) {
        response.parameters = {
          ...response.parameters,
          "tone-tilt": { gain_db: toneTiltParameters.gain_db },
        };
      }
      if (accepted && hasMonoGuitarSynthParameters) {
        response.parameters = {
          ...response.parameters,
          "mono-guitar-synth": { ...monoGuitarSynthParameters },
        };
      }
      if (accepted && hasBassAttackSoftenerParameters) {
        response.parameters = {
          ...response.parameters,
          "bass-attack-softener": { ...bassAttackSoftenerParameters },
        };
      }
      if (accepted && hasPickBurstParameters) {
        response.parameters = {
          ...response.parameters,
          "pick-burst": { ...pickBurstParameters },
        };
      }
      if (accepted && hasAmRingModParameters) {
        response.parameters = {
          ...response.parameters,
          "am-ring-mod": { ...amRingModParameters },
        };
      }
      if (accepted && hasTapeEchoParameters) {
        response.parameters = {
          ...response.parameters,
          "tape-echo": { ...tapeEchoParameters },
        };
      }
      if (accepted && hasMultibandCompressorParameters) {
        const fullParameters = this.multibandCompressorParametersFromValues(
          multibandCompressorValues,
        );
        const fullSnapshot = sourceSchemaVersion >= 18 ||
          Object.keys(requestedParameters["multiband-compressor"]).length ===
            MULTIBAND_COMPRESSOR_PARAMETER_IDS.length;
        const responseParameters = fullSnapshot
          ? fullParameters
          : {
            peak_maximize: fullParameters.peak_maximize,
            mix: fullParameters.mix,
            low_harmonic_mode: fullParameters.low_harmonic_mode,
            mid_harmonic_mode: fullParameters.mid_harmonic_mode,
            high_harmonic_mode: fullParameters.high_harmonic_mode,
          };
        response.parameters = {
          ...response.parameters,
          "multiband-compressor": responseParameters,
        };
      }
      this.port.postMessage(response);
    } else if (message.type === "enable-batch" && this.ready) {
      const changes = message.changes;
      const uniqueIndices = new Set();
      const valid = Array.isArray(changes) && changes.length > 0 &&
        changes.length <= 8 && changes.every((change) => {
          if (!change || !Number.isInteger(change.index) ||
              change.index < 0 || change.index >= EFFECTS.length ||
              typeof change.value !== "boolean" ||
              uniqueIndices.has(change.index)) return false;
          uniqueIndices.add(change.index);
          return true;
        });
      if (!valid) {
        this.port.postMessage({
          type: "enable-batch-result",
          requestId: message.requestId,
          accepted: false,
          changedCount: 0,
          transitionFrames: 0,
          captureSampleCount: this.captureOffset,
          message: "Invalid or duplicate effect switch in the requested change.",
        });
      } else {
        const previous = changes.map((change) => this.enabled[change.index]);
        let failedIndex = -1;
        let changedCount = 0;
        for (let changeIndex = 0; changeIndex < changes.length; changeIndex += 1) {
          const change = changes[changeIndex];
          if (previous[changeIndex] === change.value) continue;
          if (!this.setEffectEnabledState(change.index, change.value)) {
            failedIndex = change.index;
            break;
          }
          changedCount += 1;
        }
        const accepted = failedIndex < 0;
        if (!accepted) {
          for (let changeIndex = 0; changeIndex < changes.length; changeIndex += 1) {
            this.setEffectEnabledState(changes[changeIndex].index, previous[changeIndex]);
          }
        }
        this.port.postMessage({
          type: "enable-batch-result",
          requestId: message.requestId,
          accepted,
          changedCount: accepted ? changedCount : 0,
          transitionFrames: accepted && changedCount > 0 ? 256 : 0,
          captureSampleCount: this.captureOffset,
          ...(accepted ? {} : {
            failedIndex,
            message: "The audio engine rejected an effect switch; previous state restored.",
          }),
        });
      }
    } else if (message.type === "enable" && this.ready) {
      const index = message.index | 0;
      if (index >= 0 && index < EFFECTS.length) {
        this.enabled[index] = Boolean(message.value);
        const accepted = this.module._tf_chain_set_enabled(
          this.chain, index, this.enabled[index] ? 1 : 0,
        );
        if (!accepted) {
          this.enabled[index] = false;
          this.port.postMessage({ type: "enable-error", index });
        } else if (index === 21) {
          this.port.postMessage({
            type: "delay-enabled-state", index, value: this.enabled[index],
          });
        } else if (index === EFFECTS.indexOf("fractal-chromatic-harmonizer") ||
                   index === EFFECTS.indexOf("fractal-chromatic-pitch") ||
                   index === EFFECTS.indexOf("fractal-diatonic-harmonizer") ||
                   index === EFFECTS.indexOf("fractal-custom-shifter")) {
          const effectMemoryBytes = this.module._tf_chain_effect_memory_bytes(
            this.chain, index,
          );
          this.port.postMessage({
            type: "effect-memory",
            index,
            effectMemoryBytes,
            memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
          });
        } else if (index === EFFECTS.indexOf("studio-pan-delay")) {
          const effectMemoryBytes = this.module._tf_chain_effect_memory_bytes(
            this.chain, index,
          );
          this.port.postMessage({
            type: "effect-memory",
            index,
            effectMemoryBytes,
            memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
          });
        } else if (index === EFFECTS.indexOf("euclidean-delay")) {
          const effectMemoryBytes = this.module._tf_chain_effect_memory_bytes(
            this.chain, index,
          );
          this.port.postMessage({
            type: "effect-memory",
            index,
            effectMemoryBytes,
            memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
          });
        } else if (index === EFFECTS.indexOf("synth-texture-reverb")) {
          const effectMemoryBytes = this.module._tf_chain_effect_memory_bytes(
            this.chain, index,
          );
          this.port.postMessage({
            type: "effect-memory",
            index,
            effectMemoryBytes,
            memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
          });
        } else if (index === EFFECTS.indexOf("ladder-filter")) {
          const effectMemoryBytes = this.module._tf_chain_effect_memory_bytes(
            this.chain, index,
          );
          this.port.postMessage({
            type: "effect-memory",
            index,
            effectMemoryBytes,
            memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
          });
        } else if (index === EFFECTS.indexOf("stereo-harmonic-tremolo")) {
          const effectMemoryBytes = this.module._tf_chain_effect_memory_bytes(
            this.chain, index,
          );
          this.port.postMessage({
            type: "effect-memory",
            index,
            effectMemoryBytes,
            memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
          });
        } else if (index === EFFECTS.indexOf("ratchet")) {
          const effectMemoryBytes = this.module._tf_chain_effect_memory_bytes(
            this.chain, index,
          );
          this.port.postMessage({
            type: "effect-memory",
            index,
            effectMemoryBytes,
            memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
          });
        } else if (index === EFFECTS.indexOf("nonlinear-reverb")) {
          const effectMemoryBytes = this.module._tf_chain_effect_memory_bytes(
            this.chain, index,
          );
          this.port.postMessage({
            type: "effect-memory",
            index,
            effectMemoryBytes,
            memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
          });
        } else if (index === EFFECTS.indexOf("heliosphere-delay")) {
          const effectMemoryBytes = this.module._tf_chain_effect_memory_bytes(
            this.chain, index,
          );
          this.port.postMessage({
            type: "effect-memory",
            index,
            effectMemoryBytes,
            memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
          });
        } else if (index === 5 ||
                   index === EFFECTS.indexOf("dynamic-bloom") ||
                   index === EFFECTS.indexOf("crystal-echoes") ||
                   index === EFFECTS.indexOf("crisscross-delay") ||
                   index === EFFECTS.indexOf("tesselator-delay") ||
                   index === EFFECTS.indexOf("acoustic-simulator") ||
                    index === EFFECTS.indexOf("porta-box424") ||
                    index === EFFECTS.indexOf("prime-eleven-reverb") ||
                    index === EFFECTS.indexOf("reverse-reverb") ||
                    index === EFFECTS.indexOf("barber-pole-phaser") ||
                    index === EFFECTS.indexOf("plex-verb") ||
                    index === EFFECTS.indexOf("project-shimmer-verb") ||
                    index === EFFECTS.indexOf("gate-expander") ||
                    index === EFFECTS.indexOf("adaptive-noise-reducer") ||
                    EFFECTS_REQUIRING_MEMORY_REPORT_ON_ENABLE.has(EFFECTS[index])) {
          const effectMemoryBytes = this.module._tf_chain_effect_memory_bytes(
            this.chain, index,
          );
          this.port.postMessage({
            type: "effect-memory",
            index,
            effectMemoryBytes,
            memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
          });
        }
      }
    } else if (message.type === "phase-invert" && this.ready) {
      const index = message.index | 0;
      if (index >= 0 && index < EFFECTS.length) {
        const enabled = Boolean(message.value);
        const accepted = this.module._tf_chain_set_phase_invert(
          this.chain, index, enabled ? 1 : 0,
        );
        if (!accepted) {
          this.phaseInvert[index] = 0;
          this.port.postMessage({ type: "phase-invert-error", index });
        } else {
          this.phaseInvert[index] = enabled ? 1 : 0;
          this.port.postMessage({
            type: "phase-invert-state", index, value: this.phaseInvert[index] !== 0,
          });
        }
      }
    } else if (message.type === "block-mix" && this.ready) {
      const index = Number(message.index);
      const wetPercent = Number(message.value);
      if (Number.isInteger(index) && index >= 0 && index < EFFECTS.length &&
          Number.isInteger(wetPercent) && wetPercent >= 0 && wetPercent <= 100 &&
          this.module._tf_chain_set_block_mix_percent(
            this.chain, index, wetPercent,
          )) {
        this.blockMixPercentages[index] = wetPercent;
        this.port.postMessage({
          type: "block-mix-state", index, value: wetPercent,
        });
      } else {
        this.port.postMessage({ type: "block-mix-error", index });
      }
    } else if (message.type === "mix" && this.ready) {
      this.module._tf_chain_set_mix(this.chain, Number(message.value));
    } else if (message.type === "global-bypass" && this.ready) {
      this.module._tf_chain_set_global_bypass(this.chain, message.value ? 1 : 0);
    } else if (message.type === "input-mute" && this.ready) {
      this.module._tf_chain_set_input_mute(this.chain, message.value ? 1 : 0);
    } else if (message.type === "panic-mute" && this.ready) {
      this.module._tf_chain_set_panic_mute(this.chain, message.value ? 1 : 0);
    } else if (message.type === "clear-meter-clips" && this.ready) {
      this.module._tf_chain_clear_meter_clip(this.chain, 0);
      this.module._tf_chain_clear_meter_clip(this.chain, 1);
    } else if (message.type === "tuner-settings" && this.ready) {
      if (Number.isFinite(message.referenceHz)) {
        this.module._tf_chain_set_tuner_reference(this.chain, Number(message.referenceHz));
      }
      this.module._tf_chain_set_tuner_muted(this.chain, message.muted ? 1 : 0);
    } else if (message.type === "input-gain" && this.ready) {
      this.module._tf_chain_ramp_input_gain(this.chain, Number(message.value));
    } else if (message.type === "input-gate-settings" && this.ready) {
      const thresholdDb = Number(message.thresholdDb);
      const enabled = Boolean(message.enabled);
      const accepted = Number.isFinite(thresholdDb) &&
        this.module._tf_chain_set_input_gate_threshold_db(
          this.chain, thresholdDb,
        ) === 1 && this.module._tf_chain_set_input_gate_enabled(
          this.chain, enabled ? 1 : 0,
        ) === 1;
      this.port.postMessage({
        type: "input-gate-applied",
        requestId: Number.isSafeInteger(message.requestId) ? message.requestId : -1,
        accepted,
        enabled,
        thresholdDb: Math.max(-80, Math.min(-20, thresholdDb)),
        captureSampleCount: this.captureOffset,
      });
    } else if (message.type === "output-gain" && this.ready) {
      this.module._tf_chain_ramp_output_gain(this.chain, Number(message.value));
      if (this.captureControl) {
        this.port.postMessage({ type: "rig-output-edit", value: message.value, settings: [message.value], offset: this.captureOffset });
      }
    } else if (message.type === "output-dsp" && this.ready) {
      const accepted = configureOutputDsp(
        this.module, this.chain, message.value,
      ) === 1;
      if (accepted) this.outputDspSettings = message.value;
      this.port.postMessage({
        type: "output-dsp-applied",
        requestId: Number.isSafeInteger(message.requestId) ? message.requestId : -1,
        accepted,
        captureSampleCount: this.captureOffset,
        memoryBytes: this.module._tf_chain_output_dsp_memory_bytes(this.chain),
        chainMemoryBytes: this.module._tf_chain_memory_bytes(this.chain),
        wasmMemoryBytes: this.module.HEAPF32.buffer.byteLength,
      });
    } else if (message.type === "prime-global-eq" && this.ready) {
      configurePrimeGlobalEq(this.module, this.chain, message.value || {});
    } else if (message.type === "prime-rig-width") {
      const widthPercent = Number(message.value);
      if (!Number.isFinite(widthPercent) || widthPercent < 0 || widthPercent > 100) {
        this.port.postMessage({ type: "prime-rig-width-error" });
      } else {
        if (this.module && this.chain) {
          if (this.module._tf_chain_set_prime_rig_width(
            this.chain, widthPercent,
          ) !== 1) {
            this.port.postMessage({ type: "prime-rig-width-error" });
            return;
          }
        }
        this.primeRigWidthPercent = widthPercent;
      }
    } else if (message.type === "pitch-semitones" && this.ready) {
      this.module._tf_chain_set_pitch(this.chain, Number(message.value));
    } else if (message.type === "pitch-mix" && this.ready) {
      this.module._tf_chain_set_pitch_mix(this.chain, Number(message.value));
      if (this.captureControl) {
        this.port.postMessage({ type: "pitch-mix-edit", value: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "pitch-level-db" && this.ready) {
      this.module._tf_chain_set_pitch_level(this.chain, Number(message.value));
    } else if (message.type === "pitch-global-mix" && this.ready) {
      this.module._tf_chain_set_pitch_global_mix(
        this.chain,
        message.enabled ? 1 : 0,
        Number(message.offset),
      );
    } else if (message.type === "pitch-expression-position" && this.ready) {
      this.module._tf_chain_set_pitch_expression(
        this.chain, Number(message.targetSemitones), Number(message.position),
      );
      if (this.captureControl) {
        this.port.postMessage({ type: "pitch-pedal-edit", value: message.position,
          settings: [message.targetSemitones, message.position], offset: this.captureOffset });
      }
    } else if (message.type === "compressor" && this.ready) {
      const values = Array.isArray(message.value) && message.value.length === 6
        ? [...message.value, 1]
        : message.value;
      if (Array.isArray(values) && values.length === 7) {
        this.module._tf_chain_set_compressor(this.chain, ...values);
        if (this.captureControl) {
          this.port.postMessage({ type: "studio-edit", value: values[6],
            settings: values, offset: this.captureOffset });
        }
      }
    } else if (message.type === "pedal-compressor-sidechain-source" && this.ready) {
      const accepted = this.module._tf_chain_set_pedal_compressor_sidechain_source(
        this.chain, Number(message.value) | 0,
      ) !== 0;
      if (!accepted) {
        this.port.postMessage({
          type: "pedal-compressor-sidechain-error", value: message.value,
        });
      }
    } else if (message.type === "optical-compressor-sidechain-source" && this.ready) {
      const accepted = this.module._tf_chain_set_optical_compressor_sidechain_source(
        this.chain, Number(message.value) | 0,
      ) !== 0;
      if (!accepted) {
        this.port.postMessage({
          type: "optical-compressor-sidechain-error", value: message.value,
        });
      }
    } else if (message.type === "fet-compressor-sidechain-source" && this.ready) {
      const accepted = this.module._tf_chain_set_fet_compressor_sidechain_source(
        this.chain, Number(message.value) | 0,
      ) !== 0;
      if (!accepted) {
        this.port.postMessage({
          type: "fet-compressor-sidechain-error", value: message.value,
        });
      }
    } else if (message.type === "multiband-compressor-sidechain-source" && this.ready) {
      const accepted = this.module._tf_chain_set_multiband_compressor_sidechain_source(
        this.chain, Number(message.value) | 0,
      ) !== 0;
      if (!accepted) {
        this.port.postMessage({
          type: "multiband-compressor-sidechain-error", value: message.value,
        });
      }
    } else if (message.type === "compressor-sidechain-source" && this.ready) {
      const accepted = this.module._tf_chain_set_compressor_sidechain_source(
        this.chain, Number(message.value) | 0,
      ) !== 0;
      if (!accepted) {
        this.port.postMessage({ type: "compressor-sidechain-error", value: message.value });
      }
    } else if (message.type === "optical-compressor" && this.ready) {
      this.module._tf_chain_set_optical_compressor(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "optical-edit", value: message.value[5],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "fet-compressor" && this.ready) {
      this.module._tf_chain_set_fet_compressor(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "fet-edit", value: message.value[5],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "five-band-eq" && this.ready) {
      this.module._tf_chain_set_five_band_eq(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "five-eq-edit", value: message.value[21], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "five-band-eq-band-enabled" && this.ready) {
      const band = Number(message.band) | 0;
      if (band >= 0 && band < 5) {
        this.module._tf_chain_set_five_band_eq_band_enabled(
          this.chain, band, message.enabled ? 1 : 0,
        );
      }
    } else if (message.type === "looper-command" && this.ready) {
      const command = Number(message.command) | 0;
      const blockedWhileLayerLoads = Boolean(
        this.pendingLooperLayerImport && command !== 3,
      );
      const blockedWhileSlotLoads = Boolean(
        this.pendingLooperSlotImport && command !== 3,
      );
      const accepted = !blockedWhileLayerLoads && !blockedWhileSlotLoads &&
        this.module._tf_chain_looper_command(this.chain, command) !== 0;
      this.port.postMessage({
        type: "looper-status",
        requestId: message.requestId,
        accepted,
        state: this.module._tf_chain_looper_state(this.chain),
        frames: this.module._tf_chain_looper_frames(this.chain),
        channels: this.module._tf_chain_looper_channels(this.chain),
        halfSpeed: this.module._tf_chain_looper_half_speed(this.chain) !== 0,
        doubleSpeed: this.module._tf_chain_looper_double_speed(this.chain) !== 0,
        speedChangePending:
          this.module._tf_chain_looper_speed_change_pending(this.chain) !== 0,
        doublePending:
          this.module._tf_chain_looper_double_pending(this.chain) !== 0,
        effectMemoryBytes: this.module._tf_chain_effect_memory_bytes(this.chain, 60),
        sampleRate: globalThis.sampleRate || 48000,
      });
    } else if (message.type === "looper-status-request" && this.ready) {
      this.port.postMessage({
        type: "looper-status",
        requestId: message.requestId,
        accepted: true,
        state: this.module._tf_chain_looper_state(this.chain),
        frames: this.module._tf_chain_looper_frames(this.chain),
        channels: this.module._tf_chain_looper_channels(this.chain),
        halfSpeed: this.module._tf_chain_looper_half_speed(this.chain) !== 0,
        doubleSpeed: this.module._tf_chain_looper_double_speed(this.chain) !== 0,
        speedChangePending:
          this.module._tf_chain_looper_speed_change_pending(this.chain) !== 0,
        doublePending:
          this.module._tf_chain_looper_double_pending(this.chain) !== 0,
        effectMemoryBytes: this.module._tf_chain_effect_memory_bytes(this.chain, 60),
        sampleRate: globalThis.sampleRate || 48000,
      });
    } else if (message.type === "looper-slot-export" && this.ready) {
      const startedAt = nowMs();
      const frames = this.module._tf_chain_looper_frames(this.chain);
      const channels = this.module._tf_chain_looper_channels(this.chain);
      const sampleCount = frames * channels;
      let pointer = 0;
      try {
        if (frames === 0 || sampleCount <= 0 || sampleCount > 384000) {
          throw new Error("Phrase Looper has no stopped loop within the save limit.");
        }
        pointer = this.module._malloc(sampleCount * Float32Array.BYTES_PER_ELEMENT);
        if (!pointer) throw new Error("WASM could not reserve the bounded loop snapshot.");
        const copied = this.module._tf_chain_looper_copy_samples(
          this.chain, pointer, sampleCount,
        );
        if (copied !== sampleCount) {
          throw new Error("Stop Phrase Looper before saving a loop slot.");
        }
        const samples = this.module.HEAPF32.slice(
          pointer >>> 2, (pointer >>> 2) + sampleCount,
        );
        this.port.postMessage({
          type: "looper-slot-exported",
          requestId: message.requestId,
          accepted: true,
          frames,
          channels,
          sampleRate: globalThis.sampleRate || 48000,
          copyMs: nowMs() - startedAt,
          samples: samples.buffer,
        }, [samples.buffer]);
      } catch (error) {
        this.port.postMessage({
          type: "looper-slot-exported",
          requestId: message.requestId,
          accepted: false,
          error: error instanceof Error ? error.message : String(error),
          copyMs: nowMs() - startedAt,
        });
      } finally {
        if (pointer) this.module._free(pointer);
      }
    } else if (message.type === "looper-slot-import" && this.ready) {
      let pointer = 0;
      try {
        const wav = message.wav;
        const frames = Number(message.frames);
        const channels = Number(message.channels);
        const sampleRate = Number(message.sampleRate);
        const sampleCount = Number(message.sampleCount);
        const dataOffset = Number(message.dataOffset);
        const liveChannels = this.module._tf_chain_looper_channels(this.chain);
        if (!this.active) {
          throw new Error("Start processed playback before loading a Phrase Looper slot.");
        }
        if (this.pendingLooperLayerImport || this.pendingLooperSlotImport) {
          throw new Error("Wait for the current Phrase Looper file operation to finish.");
        }
        if (this.module._tf_chain_looper_state(this.chain) !== 0) {
          throw new Error("Stop Phrase Looper before loading a saved loop slot.");
        }
        if (!(wav instanceof ArrayBuffer) || !Number.isInteger(frames) ||
            frames < 1 || frames > 192000 ||
            !Number.isInteger(channels) || channels !== liveChannels ||
            !Number.isInteger(sampleRate) ||
            sampleRate !== (globalThis.sampleRate || 48000) ||
            !Number.isInteger(sampleCount) || sampleCount !== frames * channels ||
            !Number.isInteger(dataOffset) || dataOffset < 0 ||
            dataOffset + sampleCount * Float32Array.BYTES_PER_ELEMENT > wav.byteLength) {
          throw new Error("Loop slot exceeds the fixed four-second DSP capacity.");
        }
        const allocationStartedAt = nowMs();
        pointer = this.module._malloc(sampleCount * Float32Array.BYTES_PER_ELEMENT);
        const allocationMs = nowMs() - allocationStartedAt;
        if (!pointer) throw new Error("WASM could not reserve the bounded loop import.");
        const samples = dataOffset % Float32Array.BYTES_PER_ELEMENT === 0
          ? new Float32Array(wav, dataOffset, sampleCount)
          : null;
        this.pendingLooperSlotImport = {
          requestId: message.requestId,
          wav,
          dataOffset,
          sampleCount,
          frames,
          channels,
          sampleRate,
          transferBytes: wav.byteLength,
          samples,
          view: samples ? null : new DataView(wav),
          pointer,
          offsetSamples: 0,
          copyChunks: 0,
          totalCopyMs: 0,
          maxChunkCopyMs: 0,
          maxChunkBudgetPercent: 0,
          commitMs: 0,
          commitBudgetPercent: 0,
          maxCallbackBudgetPercent: 0,
          allocationMs,
          completionMessage: {
            type: "looper-slot-imported",
            requestId: message.requestId,
            accepted: true,
            copyTimerResolution: hasHighResolutionTimer
              ? "high-resolution"
              : "millisecond-fallback",
            maxChunkSamples: 1024,
            transferredBytes: wav.byteLength,
            transientBufferBytes: wav.byteLength + sampleCount * 4,
          },
          failureMessage: {
            type: "looper-slot-imported",
            requestId: message.requestId,
            accepted: false,
          },
        };
        pointer = 0;
      } catch (error) {
        this.port.postMessage({
          type: "looper-slot-imported",
          requestId: message.requestId,
          accepted: false,
          error: error instanceof Error ? error.message : String(error),
        });
      } finally {
        if (pointer) this.module._free(pointer);
      }
    } else if (message.type === "looper-layer-stage" && this.ready) {
      const reply = {
        type: "looper-layer-staged",
        requestId: message.requestId,
        accepted: false,
      };
      let allocatedSlot = 0;
      try {
        const frames = Number(message.frames);
        const channels = Number(message.channels);
        const sampleRate = Number(message.sampleRate);
        const slot = Number(message.slot);
        const sampleCount = Number(message.sampleCount);
        const dataOffset = Number(message.dataOffset);
        const wav = message.wav;
        const liveChannels = this.module._tf_chain_looper_channels(this.chain);
        if (!this.active) {
          throw new Error("Start processed playback before staging a Phrase Looper layer.");
        }
        if (this.pendingLooperLayerImport) {
          throw new Error("Wait for the current Phrase Looper layer to finish staging.");
        }
        if (this.pendingLooperSlotImport) {
          throw new Error("Wait for the current Phrase Looper slot to finish loading.");
        }
        if (!(wav instanceof ArrayBuffer) || !Number.isInteger(slot) ||
            slot < 1 || slot > 8 || !Number.isInteger(frames) ||
            frames < 1 || frames > 192000 ||
            !Number.isInteger(channels) || channels !== liveChannels ||
            !Number.isInteger(sampleRate) ||
            sampleRate !== (globalThis.sampleRate || 48000) ||
            !Number.isInteger(sampleCount) || sampleCount !== frames * channels ||
            !Number.isInteger(dataOffset) || dataOffset < 0 ||
            dataOffset + sampleCount * Float32Array.BYTES_PER_ELEMENT > wav.byteLength) {
          throw new Error("Selected WAV is outside the Phrase Looper layer limits.");
        }
        const memoryBeforeBytes = this.module._tf_chain_effect_memory_bytes(
          this.chain, 60,
        );
        const allocationStarted = nowMs();
        const pointer = this.module._tf_chain_looper_begin_saved_file_layer(
          this.chain, slot, frames, channels, sampleRate,
        );
        const allocationMs = nowMs() - allocationStarted;
        if (!pointer) {
          throw new Error("Stop Phrase Looper and free one of its four layer positions before staging another file.");
        }
        allocatedSlot = slot;
        const samples = dataOffset % Float32Array.BYTES_PER_ELEMENT === 0
          ? new Float32Array(wav, dataOffset, sampleCount)
          : null;
        this.pendingLooperLayerImport = {
          requestId: message.requestId,
          slot,
          frames,
          channels,
          sampleRate,
          sampleCount,
          dataOffset,
          transferBytes: wav.byteLength,
          memoryBeforeBytes,
          samples,
          view: samples ? null : new DataView(wav),
          pointer,
          offsetSamples: 0,
          copyChunks: 0,
          totalCopyMs: 0,
          maxChunkCopyMs: 0,
          maxChunkBudgetPercent: 0,
          allocationMs,
          completionMessage: {
            type: "looper-layer-staged",
            requestId: message.requestId,
            accepted: true,
            slot,
            frames,
            channels,
            sampleRate,
            layerCount: 0,
            effectMemoryBytes: 0,
            addedMemoryBytes: 0,
            transferredBytes: wav.byteLength,
            copyChunks: 0,
            maxChunkSamples: 1024,
            totalCopyMs: 0,
            maxChunkCopyMs: 0,
            maxChunkBudgetPercent: 0,
            copyTimerResolution: hasHighResolutionTimer
              ? "high-resolution"
              : "millisecond-fallback",
            allocationMs,
          },
          failureMessage: {
            type: "looper-layer-staged",
            requestId: message.requestId,
            accepted: false,
            error: "Phrase Looper layer staging failed.",
          },
        };
      } catch (error) {
        if (allocatedSlot) {
          this.module._tf_chain_looper_remove_saved_file_layer(
            this.chain, allocatedSlot,
          );
        }
        reply.error = error instanceof Error ? error.message : String(error);
        this.port.postMessage(reply);
      }
    } else if (message.type === "looper-layer-remove" && this.ready) {
      const slot = Number(message.slot) | 0;
      const accepted = !this.pendingLooperLayerImport &&
        !this.pendingLooperSlotImport &&
        this.module._tf_chain_looper_remove_saved_file_layer(
          this.chain, slot,
        ) !== 0;
      this.port.postMessage({
        type: "looper-layer-removed",
        requestId: message.requestId,
        accepted,
        slot,
        layerCount: this.module._tf_chain_looper_saved_file_layer_count(this.chain),
        effectMemoryBytes: this.module._tf_chain_effect_memory_bytes(this.chain, 60),
        error: accepted
          ? undefined
          : "Stop Phrase Looper and choose a slot that currently has a staged layer.",
      });
    } else if (message.type === "looper-cut" && this.ready) {
      const accepted = this.module._tf_chain_looper_cut(
        this.chain, Number(message.keepPercent) | 0,
      ) !== 0;
      this.port.postMessage({
        type: "looper-status",
        requestId: message.requestId,
        accepted,
        state: this.module._tf_chain_looper_state(this.chain),
        frames: this.module._tf_chain_looper_frames(this.chain),
        channels: this.module._tf_chain_looper_channels(this.chain),
        halfSpeed: this.module._tf_chain_looper_half_speed(this.chain) !== 0,
        doubleSpeed: this.module._tf_chain_looper_double_speed(this.chain) !== 0,
        speedChangePending:
          this.module._tf_chain_looper_speed_change_pending(this.chain) !== 0,
        doublePending:
          this.module._tf_chain_looper_double_pending(this.chain) !== 0,
        effectMemoryBytes: this.module._tf_chain_effect_memory_bytes(this.chain, 60),
        sampleRate: globalThis.sampleRate || 48000,
      });
    } else if (message.type === "looper-cut-at-playhead" && this.ready) {
      const accepted = this.module._tf_chain_looper_cut_at_playhead(this.chain) !== 0;
      this.port.postMessage({
        type: "looper-status",
        requestId: message.requestId,
        accepted,
        state: this.module._tf_chain_looper_state(this.chain),
        frames: this.module._tf_chain_looper_frames(this.chain),
        channels: this.module._tf_chain_looper_channels(this.chain),
        halfSpeed: this.module._tf_chain_looper_half_speed(this.chain) !== 0,
        doubleSpeed: this.module._tf_chain_looper_double_speed(this.chain) !== 0,
        speedChangePending:
          this.module._tf_chain_looper_speed_change_pending(this.chain) !== 0,
        doublePending:
          this.module._tf_chain_looper_double_pending(this.chain) !== 0,
        effectMemoryBytes: this.module._tf_chain_effect_memory_bytes(this.chain, 60),
        sampleRate: globalThis.sampleRate || 48000,
      });
    } else if (message.type === "looper-options" && this.ready) {
      this.module._tf_chain_set_looper_options(
        this.chain, message.reverse ? 1 : 0, message.halfSpeed ? 1 : 0,
        message.doubleSpeed ? 1 : 0,
        Number(message.overdubLevel), Number(message.doublerLevelGain ?? 1),
        Number(message.playbackLevelDb ?? 0),
        Number(message.lowCutHz ?? 0), Number(message.highCutHz ?? 0),
        message.autoRecord ? 1 : 0,
        Number(message.autoRecordThresholdDb),
        message.quantizationEnabled ? 1 : 0,
        Number(message.quantizationBpm ?? 120),
        Number(message.quantizationSubdivision ?? 0),
        Number(message.sampleRateHz ?? globalThis.sampleRate ?? 48000),
        message.speedChangeTempoSync ? 1 : 0,
        message.speedChangeQuantization ? 1 : 0,
      );
      this.port.postMessage({
        type: "looper-status",
        requestId: message.requestId,
        accepted: true,
        state: this.module._tf_chain_looper_state(this.chain),
        frames: this.module._tf_chain_looper_frames(this.chain),
        channels: this.module._tf_chain_looper_channels(this.chain),
        halfSpeed: this.module._tf_chain_looper_half_speed(this.chain) !== 0,
        doubleSpeed: this.module._tf_chain_looper_double_speed(this.chain) !== 0,
        speedChangePending:
          this.module._tf_chain_looper_speed_change_pending(this.chain) !== 0,
        doublePending:
          this.module._tf_chain_looper_double_pending(this.chain) !== 0,
        effectMemoryBytes: this.module._tf_chain_effect_memory_bytes(this.chain, 60),
        sampleRate: globalThis.sampleRate || 48000,
      });
    } else if (message.type === "deluxe-looper-command" && this.ready) {
      const accepted = this.module._tf_chain_deluxe_looper_command(
        this.chain, Number(message.command) | 0,
      ) !== 0;
      this.port.postMessage({
        type: "deluxe-looper-status",
        accepted,
        state: this.module._tf_chain_deluxe_looper_state(this.chain),
        frames: this.module._tf_chain_deluxe_looper_frames(this.chain),
        sampleRate: globalThis.sampleRate || 48000,
      });
    } else if (message.type === "deluxe-looper-status-request" && this.ready) {
      this.port.postMessage({
        type: "deluxe-looper-status",
        state: this.module._tf_chain_deluxe_looper_state(this.chain),
        frames: this.module._tf_chain_deluxe_looper_frames(this.chain),
        sampleRate: globalThis.sampleRate || 48000,
      });
    } else if (message.type === "deluxe-looper-options" && this.ready) {
      this.module._tf_chain_set_deluxe_looper_options(
        this.chain, message.reverse ? 1 : 0, message.halfSpeed ? 1 : 0,
        Number(message.playbackLevel), Number(message.overdubDecayDb),
        Number(message.lowCutHz), Number(message.highCutHz),
      );
    } else if (message.type === "shuffling-looper-command" && this.ready) {
      const accepted = this.module._tf_chain_shuffling_looper_command(
        this.chain, Number(message.command) | 0,
      ) !== 0;
      this.port.postMessage({
        type: "shuffling-looper-status",
        accepted,
        state: this.module._tf_chain_shuffling_looper_state(this.chain),
        frames: this.module._tf_chain_shuffling_looper_frames(this.chain),
        steps: this.module._tf_chain_shuffling_looper_steps(this.chain),
        capacityStatus: this.module._tf_chain_shuffling_looper_capacity_status(this.chain),
        capacitySeconds: this.module._tf_chain_shuffling_looper_capacity_seconds(this.chain),
        capacityBytes: this.module._tf_chain_shuffling_looper_capacity_bytes(this.chain),
        effectMemoryBytes: this.module._tf_chain_effect_memory_bytes(this.chain, 65),
        memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
        sampleRate: globalThis.sampleRate || 48000,
      });
    } else if (message.type === "shuffling-looper-status-request" && this.ready) {
      this.port.postMessage({
        type: "shuffling-looper-status",
        state: this.module._tf_chain_shuffling_looper_state(this.chain),
        frames: this.module._tf_chain_shuffling_looper_frames(this.chain),
        steps: this.module._tf_chain_shuffling_looper_steps(this.chain),
        capacityStatus: this.module._tf_chain_shuffling_looper_capacity_status(this.chain),
        capacitySeconds: this.module._tf_chain_shuffling_looper_capacity_seconds(this.chain),
        capacityBytes: this.module._tf_chain_shuffling_looper_capacity_bytes(this.chain),
        effectMemoryBytes: this.module._tf_chain_effect_memory_bytes(this.chain, 65),
        memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
        sampleRate: globalThis.sampleRate || 48000,
      });
    } else if (message.type === "shuffling-looper-capacity" && this.ready) {
      const capacityStatus = this.module._tf_chain_set_shuffling_looper_capacity(
        this.chain, Number(message.seconds),
      );
      this.port.postMessage({
        type: "shuffling-looper-status",
        capacityStatus,
        state: this.module._tf_chain_shuffling_looper_state(this.chain),
        frames: this.module._tf_chain_shuffling_looper_frames(this.chain),
        steps: this.module._tf_chain_shuffling_looper_steps(this.chain),
        capacitySeconds: this.module._tf_chain_shuffling_looper_capacity_seconds(this.chain),
        capacityBytes: this.module._tf_chain_shuffling_looper_capacity_bytes(this.chain),
        effectMemoryBytes: this.module._tf_chain_effect_memory_bytes(this.chain, 65),
        memoryBytes: this.module._tf_chain_memory_bytes(this.chain),
        sampleRate: globalThis.sampleRate || 48000,
      });
    } else if (message.type === "shuffling-looper-options" && this.ready) {
      this.module._tf_chain_set_shuffling_looper_options(this.chain, ...message.value);
    } else if (message.type === "ten-tap-delay-options" && this.ready) {
      this.configureTenTapDelay(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "tentap-edit", value: message.value[12], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "auto-pan" && this.ready) {
      this.module._tf_chain_set_auto_pan(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "autopan-edit", value: message.value[1], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "stereo-panner" && this.ready) {
      this.module._tf_chain_set_stereo_panner(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "pan-edit", value: message.value[12], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "megatap-delay" && this.ready) {
      this.module._tf_chain_set_megatap_delay(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "mega-edit", value: message.value[23], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "de-esser" && this.ready) {
      this.module._tf_chain_set_de_esser(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "deesser-edit", value: message.value[3], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "dual-engine-distortion" && this.ready) {
      this.module._tf_chain_set_dual_engine_distortion(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "dual-edit", value: message.value[5], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "vibe" && this.ready) {
      this.module._tf_chain_set_vibe(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "vibe-edit", value: message.value[6] + ":" + message.value[8],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "uni-verse-vibe" && this.ready) {
      this.configureUniVerseVibe(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "uvibe-edit", value: message.value[1], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "multi-delay" && this.ready) {
      configureMultiDelay(this.module, this.chain, message.value);
      if (this.captureControl) {
        const { topology, mix, lines } = message.value;
        this.port.postMessage({ type: "multi-edit", value: mix, offset: this.captureOffset,
          settings: [topology, mix, ...lines.map(line => line.timeMs)] });
      }
    } else if (message.type === "prime-bbd-delay" && this.ready) {
      configurePrimeBbdDelay(this.module, this.chain, message.value);
      if (this.captureControl) this.port.postMessage({
        type: message.value[0] ? "pbd-mod-edit" : "pbd-edit",
        value: message.value[3], settings: message.value, offset: this.captureOffset,
      });
      if (typeof message.captureToken === "string") {
        this.port.postMessage({
          type: "prime-bbd-delay-applied",
          captureToken: message.captureToken,
          captureSampleCount: this.captureOffset,
          captureStarted: this.captureStarted,
        });
      }
    } else if (message.type === "porta-preamp" && this.ready) {
      this.module._tf_chain_set_porta_preamp(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "porta-edit", value: message.value[4], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "pitch-sequence" && this.ready) {
      this.configurePitchSequence(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "pseq-edit", value: message.value[33] + ":" + message.value[42],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "poly-sustain" && this.ready) {
      this.configurePolySustain(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "hold-edit", value: message.value[3], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "step-filter-delay" && this.ready) {
      this.configureStepFilterDelay(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "sfd-edit", value: message.value[8], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "volume-pan" && this.ready) {
      this.configureVolumePan(message.value);
      if (this.captureControl) {
        const settings = message.value;
        const value = settings[9] ? "1:" + settings[10] : "0:" + settings[10] + ":" + settings[8];
        this.port.postMessage({ type: "vp-edit", value, settings, offset: this.captureOffset });
      }
    } else if (message.type === "stereo-filter" && this.ready) {
      this.configureStereoFilter(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "sf-edit", value: message.value[11], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "step-tremolo" && this.ready) {
      this.configureStepTremolo(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "strem-edit", value: message.value[1], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "rhythm-tap-delay" && this.ready) {
      this.configureRhythmTapDelay(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "rhythm-edit", value: message.value[10], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "plex-delay" && this.ready) {
      configurePlexDelay(this.module, this.chain, message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "plex-edit", value: message.value.mix,
          settings: [JSON.stringify(message.value)], offset: this.captureOffset });
      }
    } else if (message.type === "guitar-graphic-eq" && this.ready) {
      this.module._tf_chain_set_guitar_graphic_eq(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "guitar-eq-edit", value: message.value[4],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "bass-graphic-eq" && this.ready) {
      this.module._tf_chain_set_bass_graphic_eq(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "bass-eq-edit", value: message.value[5],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "shelf-tilt-eq" && this.ready) {
      this.module._tf_chain_set_shelf_tilt_eq(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "shelf-mode", value: message.value[0], offset: this.captureOffset });
        this.port.postMessage({ type: "shelf-edit", value: message.value[2],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "room-reverb" && this.ready) {
      this.module._tf_chain_set_room_reverb(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "room-edit", value: message.value[4],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "hall-reverb" && this.ready) {
      this.module._tf_chain_set_hall_reverb(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "hall-edit", value: message.value[4],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "plate-reverb" && this.ready) {
      this.module._tf_chain_set_plate_reverb(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({ type: "plate-edit", value: message.value[5], settings: message.value, offset: this.captureOffset });
    } else if (message.type === "spring-reverb" && this.ready) {
      this.module._tf_chain_set_spring_reverb(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({ type: "spring-edit", value: message.value[4], settings: message.value, offset: this.captureOffset });
    } else if (message.type === "auto-swell" && this.ready) {
      this.module._tf_chain_set_auto_swell(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "swell-edit", value: message.value[5],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "auto-swell-sidechain-source" && this.ready) {
      const accepted = this.module._tf_chain_set_auto_swell_sidechain_source(
        this.chain, Number(message.value) | 0,
      ) !== 0;
      if (!accepted) {
        this.port.postMessage({ type: "auto-swell-sidechain-error", value: message.value });
      }
    } else if (message.type === "rotary-speaker" && this.ready) {
      this.module._tf_chain_set_rotary_speaker(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "rotary-edit", value: message.value[18],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "ring-modulator" && this.ready) {
      const values = Array.from(message.value);
      const ringModValues = values.length === 4
        ? [0, ...values, 0, 0]
        : values.length === 5
          ? [...values, 0, 0]
          : values.length === 6
            ? [...values, 0]
            : values;
      const [type, frequencyHz, frequencyMultiplier, highCutHz, mix,
        pitchTracking, trackingMode] = ringModValues;
      this.module._tf_chain_set_ring_modulator(
        this.chain, Math.max(0, Math.min(2, Math.trunc(type))),
        frequencyHz, frequencyMultiplier, highCutHz, mix,
        Math.max(0, Math.min(1, Math.trunc(pitchTracking))),
        Math.max(0, Math.min(1, Math.trunc(trackingMode))),
      );
      if (this.captureControl) {
        this.port.postMessage({ type: "ring-edit", value: mix,
          settings: ringModValues, offset: this.captureOffset });
      }
      } else if (message.type === "rhythmic-slicer" && this.ready) {
        this.module._tf_chain_set_rhythmic_slicer(this.chain, ...message.value);
        if (this.captureControl) {
          this.port.postMessage({ type: "slicer-edit", value: message.value[24],
            settings: message.value, offset: this.captureOffset });
        }
      } else if (message.type === "step-filter" && this.ready) {
        this.module._tf_chain_set_step_filter(this.chain, ...message.value);
        if (this.captureControl) {
          this.port.postMessage({ type: "step-filter-edit", value: message.value[28],
            settings: message.value, offset: this.captureOffset });
        }
     } else if (message.type === "asheville-pattrn" && this.ready) {
       this.module._tf_chain_set_asheville_pattrn(this.chain, ...message.value);
       if (this.captureControl) {
         this.port.postMessage({ type: "ash-edit", value: message.value[9], settings: message.value, offset: this.captureOffset });
       }
    } else if (message.type === "notch-filter" && this.ready) {
      this.module._tf_chain_set_notch_filter(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "notch-edit", value: message.value[2],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "formant-filter" && this.ready) {
      this.module._tf_chain_set_formant_filter(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "formant-edit", value: message.value[9],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "harmonic-resonator" && this.ready) {
      this.module._tf_chain_set_harmonic_resonator(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "resonator-edit", value: message.value[3],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "multiband-compressor" && this.ready) {
      this.configureMultiband(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "mbc-edit", value: message.value[34],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "bit-crusher" && this.ready) {
      this.configureBitCrusher(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "crusher-edit", value: message.value[2],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "reverse-delay" && this.ready) {
      this.module._tf_chain_set_reverse_delay(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "reverse-edit", value: message.value[2],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "reverse-delay-run" && this.ready) {
      this.module._tf_chain_set_reverse_delay_run(this.chain, message.value ? 1 : 0);
    } else if (message.type === "reverse-delay-restart" && this.ready) {
      this.module._tf_chain_restart_reverse_delay(this.chain);
    } else if (message.type === "ducking-delay" && this.ready) {
      this.module._tf_chain_set_ducking_delay(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "ducking-edit", value: message.value[2],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "modulated-delay" && this.ready) {
      this.module._tf_chain_set_modulated_delay(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "modulated-edit", value: message.value[2],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "fender-memory-delay" && this.ready) {
      this.module._tf_chain_set_fender_memory_delay(
        this.chain, ...message.value,
      );
      if (this.captureControl) {
        this.port.postMessage({ type: "memory-edit", value: message.value[2],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "tone-master-small-hall" && this.ready) {
      this.configureToneMasterSmallHall(message.value);
    } else if (message.type === "tone-master-modulated-large-hall" && this.ready) {
      this.configureToneMasterModulatedLargeHall(message.value);
    } else if (message.type === "pitch-ring-mod" && this.ready) {
      this.configurePitchRingMod(message.value);
      if (this.captureControl) this.port.postMessage({ type: "prm-edit", value: message.value[3],
        settings: message.value, offset: this.captureOffset });
    } else if (message.type === "resonator" && this.ready) {
      this.configureResonator(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "frs-edit", value: message.value[33], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "studio-pan-delay" && this.ready) {
      this.configureStudioPanDelay(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "studio-delay-edit", value: message.value[2],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "essex-vibe" && this.ready) {
      this.configureEssexVibe(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "ess-edit", value: message.value[1], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "euclidean-delay" && this.ready) {
      this.configureEuclideanDelay(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "euc-edit", value: message.value[5], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "synth-texture-reverb" && this.ready) {
      this.configureSynthTextureReverb(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "texture-edit", value: message.value[0],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "prime-drum-machine" && this.ready) {
      this.configurePrimeDrumMachine(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "drm-edit", value: message.value[1], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "prime-drum-machine-control" && this.ready) {
      this.module._tf_chain_prime_drum_machine_control(
        this.chain, Number(message.control), Number(message.value),
      );
      if (this.captureControl) this.port.postMessage({
        type: "drm-command", value: message.control, offset: this.captureOffset,
      });
    } else if (message.type === "filtered-delay" && this.ready) {
      this.module._tf_chain_set_filtered_delay(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({ type: "filtered-edit", value: message.value[2], settings: message.value, offset: this.captureOffset });
    } else if (message.type === "sweep-delay" && this.ready) {
      this.module._tf_chain_set_sweep_delay(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({ type: "sweep-edit", value: message.value[2], settings: message.value, offset: this.captureOffset });
    } else if (message.type === "volume-pedal" && this.ready) {
      this.module._tf_chain_set_volume_pedal(this.chain, ...message.value);
    } else if (message.type === "pedal-compressor" && this.ready) {
      this.module._tf_chain_set_pedal_compressor(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "pedal-compressor-applied", value: message.value[3],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "noise-gate" && this.ready) {
      this.module._tf_chain_set_noise_gate(this.chain, ...message.value);
    } else if (message.type === "pre-pedal-pitch" && this.ready) {
      const accepted = this.module._tf_chain_set_pre_pedal_pitch(
        this.chain, ...message.value,
      ) !== 0;
      if (!accepted) {
        this.port.postMessage({ type: "pre-pedal-pitch-error", value: message.value });
      } else if (Number.isSafeInteger(message.requestId)) {
        this.port.postMessage({
          type: "pre-pedal-pitch-applied",
          requestId: message.requestId,
          captureSampleCount: this.captureOffset,
        });
      }
    } else if (message.type === "noise-gate-sidechain-source" && this.ready) {
      const accepted = this.module._tf_chain_set_noise_gate_sidechain_source(
        this.chain, Number(message.value) | 0,
      ) !== 0;
      if (!accepted) {
        this.port.postMessage({ type: "noise-gate-sidechain-error", value: message.value });
      }
    } else if (message.type === "fast-hard-gate" && this.ready) {
      this.module._tf_chain_set_fast_hard_gate(this.chain, ...message.value);
    } else if (message.type === "fast-hard-gate-sidechain-source" && this.ready) {
      const accepted = this.module._tf_chain_set_fast_hard_gate_sidechain_source(
        this.chain, Number(message.value) | 0,
      ) !== 0;
      if (!accepted) {
        this.port.postMessage({ type: "fast-hard-gate-sidechain-error", value: message.value });
      }
    } else if (message.type === "gate-expander" && this.ready) {
      this.module._tf_chain_set_gate_expander(this.chain, ...message.value);
    } else if (message.type === "gate-expander-sidechain-source" && this.ready) {
      const accepted = this.module._tf_chain_set_gate_expander_sidechain_source(
        this.chain, Number(message.value) | 0,
      ) !== 0;
      if (!accepted) {
        this.port.postMessage({ type: "gate-expander-sidechain-error", value: message.value });
      }
    } else if (message.type === "adaptive-noise-reducer" && this.ready) {
      this.module._tf_chain_set_adaptive_noise_reducer(this.chain, ...message.value);
    } else if (message.type === "plex-verb" && this.ready) {
      this.module._tf_chain_set_plex_verb(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "flr-edit", value: message.value[2], settings: message.value, offset: this.captureOffset,
      });
      } else if (message.type === "shimmer-verb" && this.ready) {
        this.module._tf_chain_set_shimmer_verb(this.chain, ...message.value);
        if (this.captureControl) this.port.postMessage({
          type: "shv-edit", value: message.value[2], settings: message.value, offset: this.captureOffset,
        });
      } else if (message.type === "xr1-wow-flutter" && this.ready) {
        this.module._tf_chain_set_xr1_wow_flutter(this.chain, ...message.value);
    } else if (message.type === "muff-fuzz" && this.ready) {
      this.module._tf_chain_set_muff_fuzz(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "tsf-edit", value: message.value[3], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "glooper-parameters" && this.ready) {
      const values = message.value;
      this.module._tf_chain_set_glooper(this.chain, ...values);
      if (this.captureControl) this.port.postMessage({
        type: "tlp-edit", value: values[12], settings: values, offset: this.captureOffset,
      });
      if (message.requestId !== undefined) {
        this.port.postMessage({
          type: "glooper-parameters-applied",
          requestId: message.requestId,
          values,
        });
      }
    } else if (message.type === "ladder-filter" && this.ready) {
      this.module._tf_chain_set_ladder_filter(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "ldr-edit", value: message.value[10], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "glooper-command" && this.ready) {
      const accepted = this.module._tf_chain_glooper_command(
        this.chain, Number(message.lane), Number(message.command),
      );
      this.port.postMessage({
        type: "glooper-command-result",
        lane: Number(message.lane),
        command: Number(message.command),
        accepted: Boolean(accepted),
      });
    } else if (message.type === "wah" && this.ready) {
      this.module._tf_chain_set_wah(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "wah-edit", value: message.value[0], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "envelope-wah" && this.ready) {
      this.module._tf_chain_set_envelope_wah(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "envelope-wah-edit", value: message.value[0], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "clean-boost" && this.ready) {
      this.module._tf_chain_set_clean_boost(this.chain, Number(message.value));
      if (this.captureControl) {
        this.port.postMessage({ type: "boost-edit", value: message.value,
          settings: [message.value], offset: this.captureOffset });
      }
    } else if (message.type === "overdrive" && this.ready) {
      this.module._tf_chain_set_overdrive(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "overdrive-edit", value: message.value[2],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "mid-overdrive" && this.ready) {
      this.module._tf_chain_set_mid_overdrive(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "mid-overdrive-edit", value: message.value[3],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "high-gain-distortion" && this.ready) {
      this.module._tf_chain_set_high_gain_distortion(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "high-gain-edit", value: message.value[5],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "soft-drive" && this.ready) {
      this.module._tf_chain_edit_drive(this.chain, message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "soft-drive-edit", value: message.value,
          settings: [message.value], offset: this.captureOffset });
      }
    } else if (message.type === "round-fuzz" && this.ready) {
      this.module._tf_chain_set_round_fuzz(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "round-fuzz-edit", value: message.value[2],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "tremolo" && this.ready) {
      this.module._tf_chain_set_tremolo(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "tremolo-edit", value: message.value[1],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "harmonic-tremolo" && this.ready) {
      this.module._tf_chain_set_harmonic_tremolo(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "harmonic-edit", value: message.value[1], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "stereo-harmonic-tremolo" && this.ready) {
      this.module._tf_chain_set_stereo_harmonic_tremolo(
        this.chain, ...message.value,
      );
    } else if (message.type === "ratchet" && this.ready) {
      this.module._tf_chain_set_ratchet(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "rat-edit", value: message.value[2], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "nonlinear-reverb" && this.ready) {
      this.module._tf_chain_set_nonlinear_reverb(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "nlr-edit", value: message.value[4], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "heliosphere-delay" && this.ready) {
      this.module._tf_chain_set_heliosphere_delay(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "hsp-edit", value: message.value[4], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "dynamic-bloom" && this.ready) {
      this.module._tf_chain_set_dynamic_bloom(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "dbl-edit", value: message.value[15], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "crystal-echoes" && this.ready) {
      this.module._tf_chain_set_crystal_echoes(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "cex-edit", value: message.value[26], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "crisscross-delay" && this.ready) {
      this.module._tf_chain_set_crisscross_delay(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "ccx-edit", value: message.value[17], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "tesselator-delay" && this.ready) {
      this.module._tf_chain_set_tesselator_delay(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "tes-edit", value: message.value[10], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "acoustic-simulator" && this.ready) {
      this.module._tf_chain_set_acoustic_simulator(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "acs-edit", value: message.value[4], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "porta-box424" && this.ready) {
      this.module._tf_chain_set_porta_box424(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "pbx-edit", value: message.value[4], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "prime-eleven-reverb" && this.ready) {
      this.module._tf_chain_set_prime_eleven_reverb(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "elv-edit", value: message.value[3], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "reverse-reverb" && this.ready) {
      this.module._tf_chain_set_reverse_reverb(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "rrv-edit", value: message.value[0], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "barber-pole-phaser" && this.ready) {
      // The browser stores Up as 1. The WASM parameter uses the native Down flag.
      const [rate, sync, bpm, depth, feedback, manual, q, up] = message.value;
      this.module._tf_chain_set_barber_pole_phaser(this.chain, rate, sync, bpm, depth,
        feedback, manual, q, up ? 0 : 1);
      if (this.captureControl) this.port.postMessage({
        type: "bpp-edit", value: depth, settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "auto-swell-delay" && this.ready) {
      this.module._tf_chain_set_auto_swell_delay(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "autoswell-edit", value: message.value[2], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "chorus" && this.ready) {
      const [rateHz, centerDelayMs, modulationDepthMs, mix,
        tempoSync, tempoBpm, numberOfVoices, lowCutHz = 0,
        highCutHz = 0, stereoWidth = 1, phaseReverse = 0,
        globalMixEnabled = 0,
        globalMixOffset = 0, lfo1Sync = 0,
        lfoPhaseDegrees = 180] = message.value;
      this.module._tf_chain_set_chorus_min_range(
        this.chain, rateHz, centerDelayMs - modulationDepthMs,
        modulationDepthMs * 2, mix, tempoSync, tempoBpm, numberOfVoices,
        lowCutHz, highCutHz, stereoWidth, phaseReverse, globalMixEnabled,
        globalMixOffset,
      );
      this.module._tf_chain_set_chorus_lfo1_sync(
        this.chain, Number(lfo1Sync) >= 0.5 ? 1 : 0,
      );
      this.module._tf_chain_set_chorus_lfo_phase(
        this.chain, Number(lfoPhaseDegrees),
      );
      if (this.captureControl) {
        this.port.postMessage({ type: "chorus-edit", value: [stereoWidth, globalMixOffset].join(),
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "chorus-right-delay-width" && this.ready) {
      this.module._tf_chain_set_chorus_right_delay_width(
        this.chain, Number(message.value),
      );
    } else if (message.type === "dimension-chorus" && this.ready) {
      this.module._tf_chain_set_dimension_chorus(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "dimension-edit", value: message.value[2], settings: message.value, offset: this.captureOffset });
        const mode = 10 * message.value[0] + message.value[1];
        this.port.postMessage({ type: "dimension-mode", value: mode, settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "tone-master-pro-3d-chorus" && this.ready) {
      this.module._tf_chain_set_tone_master_pro_3d_chorus(
        this.chain, message.value,
      );
      if (this.captureControl) this.port.postMessage({ type: "c3d-edit", value: message.value,
        settings: [message.value], offset: this.captureOffset });
    } else if (message.type === "fractal-surround-delay" && this.ready &&
        Array.isArray(message.value) && message.value.length === 12) {
      this.module._tf_chain_set_fractal_surround_delay(
        this.chain, ...message.value,
      );
      if (this.captureControl) this.port.postMessage({ type: "fsd-edit", value: message.value[8],
        settings: message.value, offset: this.captureOffset });
    } else if (message.type === "triple-double-chorus" && this.ready) {
      this.module._tf_chain_set_triple_double_chorus(this.chain, ...message.value);
      if (this.captureControl) {
        const profile = message.value[1] ? 2 : message.value[0];
        this.port.postMessage({ type: "triple-edit", value: profile, settings: message.value, offset: this.captureOffset });
        this.port.postMessage({ type: "triple-route", value: message.value[8], offset: this.captureOffset });
      }
    } else if (message.type === "four-band-resonator" && this.ready) {
      this.configureFourBandResonator(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "fourband-edit", value: message.value[33], settings: message.value, offset: this.captureOffset });
        this.port.postMessage({ type: "fourband-output", value: message.value[36], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "diatonic-harmonizer" && this.ready) {
      if (this.configureDiatonicHarmonizer(message.value) && this.captureControl) this.port.postMessage({ type: "diatonic-edit",
        value: message.value[0], settings: message.value, offset: this.captureOffset });
    } else if (message.type === "diatonic-custom-scale" && this.ready) {
      this.configureDiatonicCustomScale(message.value);
    } else if (message.type === "pitch-arpeggiator" && this.ready) {
      if (this.configurePitchArpeggiator(message.value) && this.captureControl) this.port.postMessage({
        type: "arp-edit", value: message.value[1], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "mono-guitar-synth" && this.ready) {
      if (this.configureMonoGuitarSynth(message.value) && this.captureControl) this.port.postMessage({
        type: "monosynth-edit", value: message.value[1], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "note-generator" && this.ready) {
      if (this.configureNoteGenerator(message.value) && this.captureControl) this.port.postMessage({
        type: "note-edit", value: message.value[13], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "four-osc-generator" && this.ready) {
      this.configureFourOscGenerator(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "osc4-edit", value: message.value[16], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "poly-detune" && this.ready) {
      this.configurePolyDetune(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "pdet-edit", value: message.value[4], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "pedal-detune" && this.ready) {
      this.configurePedalDetune(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "heel-edit", value: message.value[1], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "mutant-filter" && this.ready) {
      this.configureMutantFilter(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "mutant-edit", value: message.value[9], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "fractal-chromatic-pitch" && this.ready) {
      if (!this.configureFractalChromaticPitch(message.value)) return;
      if (this.captureControl) this.port.postMessage({ type: "fchr-edit", value: message.value[30],
        settings: message.value, offset: this.captureOffset });
    } else if (message.type === "fractal-diatonic-harmonizer" && this.ready) {
      this.configureFractalDiatonicHarmonizer(message.value);
      if (this.captureControl) this.port.postMessage({ type: "fdh-edit", value: message.value.mix,
        settings: [JSON.stringify(message.value)], offset: this.captureOffset });
    } else if (message.type === "fractal-custom-shifter" && this.ready) {
      const values = message.value;
      if (!Array.isArray(values) || values.length !== 38 ||
          values.some((value) => !Number.isFinite(value))) {
        throw new Error("Custom Shifter expects 38 finite control values.");
      }
      const pointer = this.module._malloc(values.length * Float32Array.BYTES_PER_ELEMENT);
      if (!pointer) throw new Error("Custom Shifter WASM parameter allocation failed.");
      try {
        this.module.HEAPF32.set(values, pointer >>> 2);
        this.module._tf_chain_set_fractal_custom_shifter(
          this.chain, pointer, values.length,
        );
      } finally {
        this.module._free(pointer);
      }
      if (this.captureControl) this.port.postMessage({
        type: "csh-edit", value: values[2], settings: values, offset: this.captureOffset,
      });
    } else if (message.type === "fractal-three-voice-synth" && this.ready) {
      this.configureFractalThreeVoiceSynth(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "tri-edit", value: message.value[35], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "enhancer" && this.ready) {
      if (this.configureEnhancer(message.value) && this.captureControl) {
        this.port.postMessage({ type: "enhancer-edit", value: message.value[10], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "resonant-delay" && this.ready) {
      if (this.configureResonantDelay(message.value) && this.captureControl) {
        this.port.postMessage({ type: "resonant-delay-edit", value: message.value[4], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "grain-delay" && this.ready) {
      if (this.configureGrainDelay(message.value) && this.captureControl) this.port.postMessage({
        type: "grain-edit", value: message.value[2], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "pitch-feedback-delay" && this.ready) {
      if (this.configurePitchFeedbackDelay(message.value) && this.captureControl) this.port.postMessage({
        type: "pitch-feedback-edit", value: message.value[2], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "chromatic-pitch-delay" && this.ready) {
      this.configureChromaticPitchDelay(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "cpd-edit", value: message.value[8], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "feedback-generator" && this.ready) {
      if (this.configureFeedbackGenerator(message.value) && this.captureControl) this.port.postMessage({
        type: "sustain-edit", value: message.value[1], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "feedbacker" && this.ready) {
      this.configureFeedbacker(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "fbk-edit", value: message.value[1], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "feedbacker-retrigger" && this.ready) {
      this.retriggerFeedbacker();
      if (this.captureControl) this.port.postMessage({ type: "fbk-trigger", offset: this.captureOffset });
    } else if (message.type === "shimmer-reverb" && this.ready) {
      if (this.configureShimmerReverb(message.value) && this.captureControl) {
        this.port.postMessage({ type: "shimmer-edit", value: message.value[7], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "celestial-reverb" && this.ready) {
      this.configureCelestialReverb(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "celestial-edit", value: message.value[0], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "cloud-reverb" && this.ready) {
      this.configureCloudReverb(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "cloud-edit", value: message.value[0], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "mercator-distortion" && this.ready) {
      this.configureMercatorDistortion(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "merc-edit", value: message.value[7], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "manual-thru-zero-flanger" && this.ready) {
      this.configureManualThruZeroFlanger(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "tzf-edit", value: message.value[2], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "lfo1-rate" && this.ready) {
      const rateHz = Number(message.value);
      if (this.module._tf_chain_set_lfo1_rate_hz(this.chain, rateHz) !== 1) {
        this.port.postMessage({ type: "parameter-error", parameter: "lfo1-rate" });
      }
    } else if (message.type === "octobot" && this.ready) {
      this.configureOctobot(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "octo-edit", value: message.value[0], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "am-ring-mod" && this.ready) {
      this.configureAmRingMod(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "am-edit", value: message.value[3], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "tape-echo" && this.ready) {
      this.configureTapeEcho(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "tape-edit", value: message.value[10], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "octave-fuzz" && this.ready) {
      this.configureOctaveFuzz(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "ofuzz-edit", value: message.value[2], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "rock-box-dist" && this.ready) {
      this.configureRockBoxDist(message.value);
      if (this.captureControl) {
        this.port.postMessage({
          type: "rock-box-dist-edit",
          value: message.value?.[0],
          settings: message.value,
          offset: this.captureOffset,
        });
      }
    } else if (message.type === "rock-box-boost" && this.ready) {
      this.configureRockBoxBoost(message.value);
      if (this.captureControl) {
        this.port.postMessage({
          type: "rock-box-boost-edit",
          value: message.value?.[0],
          settings: message.value,
          offset: this.captureOffset,
        });
      }
    } else if (message.type === "mice-distortion" && this.ready) {
      this.configureMiceDistortion(message.value);
    } else if (message.type === "twelve-string-doubler" && this.ready) {
      this.configureTwelveStringDoubler(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "tsd-edit", value: message.value[2], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "audio-driven-synth" && this.ready) {
      this.configureAudioDrivenSynth(message.value);
    } else if (message.type === "tone-master-tube-bias-tremolo" && this.ready) {
      this.configureToneMasterTubeBiasTremolo(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "tbt-edit", value: message.value[1], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "spectral-reverb" && this.ready) {
      this.module._tf_chain_set_spectral_reverb(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "spectral-edit", value: message.value[5],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "chamber-reverb" && this.ready) {
      this.module._tf_chain_set_chamber_reverb(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "chamber-edit", value: message.value[9],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "greer-lightspeed" && this.ready) {
      this.configureGreerLightspeed(message.value);
    } else if (message.type === "grunt-boost" && this.ready) {
      this.configureGruntBoost(message.value);
    } else if (message.type === "treble-booster" && this.ready) {
      this.configureTrebleBooster(message.value);
    } else if (message.type === "reel-distorted" && this.ready) {
      this.configureReelDistorted(message.value);
    } else if (message.type === "brit-viceroy" && this.ready) {
      this.configureBritViceroy(message.value);
    } else if (message.type === "cutoff-edit" && this.ready) {
      this.cutoffs = message.value.slice();
      this.module._tf_chain_set_filters(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "cutoff-edit", value: message.value[message.index], settings: message.value,
        offset: this.captureOffset,
      });
    } else if (message.type === "bass-attack-softener" && this.ready) {
      this.module._tf_chain_set_bass_attack_softener(
        this.chain, ...message.value,
      );
      if (this.captureControl) this.port.postMessage({
        type: "bas-edit", value: message.value[3], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "pick-burst" && this.ready) {
      this.module._tf_chain_set_pick_burst(
        this.chain, ...message.value,
      );
    } else if (message.type === "dattorro-reverb" && this.ready) {
      this.configureDattorroReverb(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "dattorro-edit", value: message.value[4],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "three-band-drive" && this.ready) {
      this.configureThreeBandDrive(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "mbd-edit", value: message.value[15], settings: message.value, offset: this.captureOffset,
      });
      this.port.postMessage({
        type: "three-band-drive-latency",
        tapCount: this.threeBandDriveCabinetIRTapCount,
        latencyFrames:
          this.module._tf_chain_three_band_drive_latency_frames(this.chain),
        targetLatencyFrames:
          this.module._tf_chain_three_band_drive_target_latency_frames(this.chain),
      });
    } else if (message.type === "stereo-crossover" && this.ready) {
      this.configureStereoCrossover(message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "xvr-edit", value: message.value.balance, settings: Object.values(message.value), offset: this.captureOffset });
      }
    } else if (message.type === "convolution-reverb" && this.ready) {
      this.module._tf_chain_set_convolution_reverb(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "convolution-edit", value: message.value[0], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "clear-convolution-ir" && this.ready) {
      this.module._tf_chain_clear_convolution_reverb_ir(this.chain);
    } else if (message.type === "convolution-ir" && this.ready) {
      this.loadConvolutionIR(message);
    } else if (message.type === "cabinet-ir" && this.ready) {
      this.loadCabinetIR(message);
    } else if (message.type === "cabinet-ir-filters" && this.ready) {
      this.module._tf_chain_set_cabinet_ir_filters(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "cir-edit", value: message.value[3], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "octave-divider" && this.ready) {
      this.module._tf_chain_set_octave_divider(this.chain, ...message.value);
      if (this.captureControl) this.port.postMessage({
        type: "odiv-edit", value: message.value[5], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "double-take" && this.ready) {
      this.configureDoubleTake(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "dtake-edit", value: message.value[5], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "eq5-graphic" && this.ready) {
      this.configureEQ5Graphic(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "eqfive-edit", value: message.value[4], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "xr1-global-eq" && this.ready) {
      this.configureXR1GlobalEQ(message.value);
      if (this.captureControl) this.port.postMessage({ type: "xeq-edit", value: message.value[14],
        settings: message.value, offset: this.captureOffset });
    } else if (message.type === "xr1-global-output-eq" && this.ready) {
      this.configureXR1GlobalOutputEQ(message.value);
    } else if (message.type === "stadium-seven-band-peq" && this.ready) {
      this.configureStadiumSevenBandPeq(message.value);
      if (this.captureControl) this.port.postMessage({ type: "speq-edit", value: message.value[21],
        settings: message.value, offset: this.captureOffset });
    } else if (message.type === "optical-tremolo" && this.ready) {
      this.configureOpticalTremolo(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "optrem-edit", value: message.value[2], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "fractal-bias-trem" && this.ready) {
      this.configureFractalBiasTrem(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "btrem-edit", value: message.value[1], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "vibratone" && this.ready) {
      this.configureVibratone(message.value);
      if (this.captureControl) this.port.postMessage({
        type: "vibra-edit", value: message.value[5], settings: message.value, offset: this.captureOffset,
      });
    } else if (message.type === "flanger" && this.ready) {
      this.module._tf_chain_set_flanger(this.chain, ...message.value);
      if (this.captureControl) {
        const settings = message.value;
        this.port.postMessage({ type: "flanger-edit", value: [settings[10], settings[13], settings[11]].join(),
          settings, offset: this.captureOffset });
      }
    } else if (message.type === "delay" && this.ready) {
      const delay = message.value;
      if (delay.tempoSync) {
        this.module._tf_chain_set_delay_tempo(this.chain, delay.bpm, delay.division,
          delay.feedback, delay.mix);
      } else {
        this.module._tf_chain_set_delay(this.chain, delay.delayMs,
          delay.feedback, delay.mix);
      }
      this.module._tf_chain_set_delay_stereo_wet_width(
        this.chain, Number(delay.stereoWetWidth ?? 1),
      );
      this.module._tf_chain_set_delay_global_mix(
        this.chain, delay.globalMixEnabled ? 1 : 0, delay.globalMixOffset,
      );
      this.module._tf_chain_set_delay_trails_on_bypass(
        this.chain, delay.trailsOnBypass ? 1 : 0,
      );
      this.port.postMessage({
        type: "delay-trails-state", value: Boolean(delay.trailsOnBypass),
      });
      if (this.captureControl) {
        this.port.postMessage({ type: "digital-delay-edit", value: delay.mix,
          settings: [delay.delayMs, delay.feedback, delay.mix], offset: this.captureOffset });
      }
    } else if (message.type === "delay-repeat-filters" && this.ready) {
      const filters = message.value;
      this.module._tf_chain_set_delay_repeat_filters(
        this.chain, filters.enabled ? 1 : 0, filters.lowCutHz,
        filters.highCutHz,
      );
    } else if (message.type === "delay-bbd" && this.ready) {
      this.module._tf_chain_set_delay_bbd_style(this.chain, message.value ? 1 : 0);
    } else if (message.type === "delay-character" && this.ready) {
      this.module._tf_chain_set_delay_bbd_style(this.chain, message.value.bbd ? 1 : 0);
      this.module._tf_chain_set_delay_bbd_mode(this.chain, message.value.bbdMode ? 1 : 0);
      this.module._tf_chain_set_delay_tape_echo(this.chain, ...message.value.tape);
    } else if (message.type === "delay-routing" && this.ready) {
      this.module._tf_chain_set_delay_ping_pong(this.chain, message.value ? 1 : 0);
    } else if (message.type === "delay-dual" && this.ready) {
      this.module._tf_chain_set_delay_dual(this.chain, ...message.value);
    } else if (message.type === "delay-multitap" && this.ready) {
      const { taps, feedback, mix } = message.value;
      for (let tap = 0; tap < 4; tap += 1) {
        const offset = tap * 3;
        this.module._tf_chain_set_delay_multitap_tap(
          this.chain, tap, taps[offset], taps[offset + 1], taps[offset + 2]);
      }
      this.module._tf_chain_set_delay_multitap(this.chain, 1, feedback, mix);
    } else if (message.type === "delay-tape-heads" && this.ready) {
      const { enabled, spacingMs, selectedHeads } = message.value;
      this.module._tf_chain_set_delay_tape_heads(
        this.chain, enabled ? 1 : 0, spacingMs, selectedHeads);
    } else if (message.type === "phaser" && this.ready) {
      this.module._tf_chain_set_phaser(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "phaser-edit", value: message.value[11],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "peq" && this.ready) {
      this.module._tf_chain_set_eq(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "peq-edit", value: message.value.join(),
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "vibrato" && this.ready) {
      this.module._tf_chain_set_vibrato(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "vibrato-edit", value: message.value[2],
          settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "limiter" && this.ready) {
      this.module._tf_chain_set_limiter(this.chain, ...message.value);
      if (this.captureControl) {
        this.port.postMessage({ type: "peak-edit", value: message.value[0], settings: message.value, offset: this.captureOffset });
      }
    } else if (message.type === "delay-trails-wasm-selftest" && this.ready) {
      try {
        this.port.postMessage({
          type: "delay-trails-wasm-selftest-result",
          result: this.runDelayTrailsWasmSelfTest(),
        });
      } catch (error) {
        this.port.postMessage({
          type: "delay-trails-wasm-selftest-result",
          error: String(error?.message || error),
        });
      }
    } else if (message.type === "reset" && this.ready) {
      this.module._tf_chain_reset(this.chain);
      this.tunerGeneration = 0;
      this.tunerReading = { valid: false, midiNote: -1, frequencyHz: 0, cents: 0, confidence: 0 };
    } else if (message.type === "tap" && this.ready) {
      this.module._tf_chain_reset_modulation_phase(this.chain);
      this.port.postMessage({ type: "modulation-tap-reset" });
    }
  }

  runDelayTrailsWasmSelfTest() {
    const module = this.module;
    const rate = Math.round(sampleRate);
    const channels = this.channels;
    const chainEffectCount = module._tf_chain_effect_count(this.chain);
    const previousEnabled = this.enabled.slice(0, chainEffectCount);
    let probeImpulseBufferPeek = null;
    const schedule = [31, 17, 43, 21, 64, 80];
    const preBypassCycles = 18;
    const postBypassCycles = 40;
    const delayMilliseconds = 40;
    const delayIndex = EFFECTS.indexOf("delay");
    if (delayIndex !== 21 || chainEffectCount !== EFFECTS.length) {
      throw new Error(`Delay slot mismatch: delay=${delayIndex}, chain=${chainEffectCount}, picker=${EFFECTS.length}`);
    }

    const setupProbe = (trailsOn, delayEnabled) => {
      const chain = this.chain;
      module._tf_chain_reset(chain);
      for (let index = 0; index < chainEffectCount; index += 1) {
        module._tf_chain_set_enabled(chain, index, 0);
      }
      module._tf_chain_set_mix(chain, 1);
      module._tf_chain_set_global_bypass(chain, 0);
      module._tf_chain_set_input_mute(chain, 0);
      module._tf_chain_set_panic_mute(chain, 0);
      module._tf_chain_set_input_gain(chain, 0);
      module._tf_chain_set_output_gain(chain, 0);
      module._tf_chain_set_delay_bbd_style(chain, 0);
      module._tf_chain_set_delay_bbd_mode(chain, 0);
      module._tf_chain_set_delay_tape_echo(chain, 0, 0, 0, 0, 0, 0);
      module._tf_chain_set_delay_tempo(chain, 120, 0, 0, 0);
      module._tf_chain_set_delay_ping_pong(chain, 0);
      module._tf_chain_set_delay_dual(chain, delayMilliseconds, 0, 0,
        delayMilliseconds, 0, 0);
      module._tf_chain_set_delay_multitap(chain, 0, 0, 0);
      module._tf_chain_set_delay_tape_heads(chain, 0, delayMilliseconds, 0);
      module._tf_chain_set_delay(chain, delayMilliseconds, 0.6, 1);
      const actualDelayMilliseconds = module._tf_chain_delay_time_ms(chain);
      if (Math.abs(actualDelayMilliseconds - delayMilliseconds) > 0.01) {
        throw new Error(`WASM Delay setter mismatch: requested ${delayMilliseconds} ms, state is ${actualDelayMilliseconds} ms.`);
      }
      module._tf_chain_set_delay_trails_on_bypass(chain, trailsOn ? 1 : 0);
      if (!module._tf_chain_set_enabled(chain, delayIndex, delayEnabled ? 1 : 0)) {
        throw new Error(`WASM could not set Delay enabled=${delayEnabled}.`);
      }
      return chain;
    };

    const processBlock = (chain, input) => {
      if (input.length % channels !== 0) {
        throw new Error(`WASM probe received ${input.length} interleaved samples for ${channels} channels.`);
      }
      const frames = input.length / channels;
      const inputIndex = module._tf_chain_input_buffer(chain) >>> 2;
      const workIndex = module._tf_chain_work_buffer(chain) >>> 2;
      const outputIndex = module._tf_chain_output_buffer(chain) >>> 2;
      module.HEAPF32.set(input, inputIndex);
      if (input[0] !== 0) {
        probeImpulseBufferPeek = {
          local: Array.from(input.subarray(0, Math.min(input.length, 4))),
          wasm: Array.from(module.HEAPF32.subarray(inputIndex, inputIndex + Math.min(input.length, 4))),
        };
      }
      if (module._tf_chain_begin(chain, frames) !== frames) {
        throw new Error(`WASM probe accepted the wrong frame count (${frames}).`);
      }
      module._tf_chain_process_tuner(chain);
      module._tf_chain_process_effect(chain, FOUR_OSC_GENERATOR_INDEX);
      let delaySlotOutput = null;
      let delaySlotInput = null;
      for (let slot = 0; slot < this.pipelineProcessOrder.length; slot += 1) {
        const effect = this.pipelineProcessOrder[slot];
        if (effect === delayIndex) {
          delaySlotInput = module.HEAPF32.slice(workIndex, workIndex + input.length);
        }
        module._tf_chain_process_effect(chain, effect);
        if (effect === delayIndex) {
          delaySlotOutput = module.HEAPF32.slice(workIndex, workIndex + input.length);
        }
      }
      module._tf_chain_finish(chain, frames);
      for (let slot = 0; slot < this.extraProcessOrder.length; slot += 1) {
        const effect = this.extraProcessOrder[slot];
        module._tf_chain_process_effect(chain, effect);
      }
      module._tf_chain_process_nam(chain);
      module._tf_chain_process_output_dsp(chain);
      module._tf_chain_process_output_gain(chain);
      module._tf_chain_process_prime_global_eq(chain);
      module._tf_chain_process_xr1_global_output_eq(chain);
      module._tf_chain_process_prime_rig_width(chain);
      module._tf_chain_process_output_limiter(chain);
      return {
        output: module.HEAPF32.slice(outputIndex, outputIndex + input.length),
        delaySlotInput,
        delaySlotOutput,
      };
    };

    try {
      const dryChain = setupProbe(false, false);
      const dryMaxError = (() => {
      let maximum = 0;
      let cursor = 0;
      for (let repeat = 0; repeat < 2; repeat += 1) {
        for (const frames of schedule) {
            const input = new Float32Array(frames * channels);
            for (let frame = 0; frame < frames; frame += 1) {
              const absolute = cursor + frame;
              for (let channel = 0; channel < channels; channel += 1) {
                const sample = absolute === 0 && channel === 0
                  ? 0.25
                  : ((((absolute * 37 + channel * 19) % 101) - 50) / 10000);
                input[frame * channels + channel] = sample;
              }
          }
          const { delaySlotInput, delaySlotOutput } = processBlock(dryChain, input);
          if (!delaySlotInput || !delaySlotOutput) {
            throw new Error("Delay bypass probe did not capture the selected slot.");
          }
          for (let sample = 0; sample < input.length; sample += 1) {
            maximum = Math.max(
              maximum,
              Math.abs(delaySlotOutput[sample] - delaySlotInput[sample]),
            );
          }
          cursor += frames;
        }
      }
      return maximum;
      })();

      const renderTailAfterBypass = (trailsOn) => {
      const chain = setupProbe(trailsOn, true);
      const preBypass = [];
      const preBypassBlocks = [];
      const echoFrame = Math.round(delayMilliseconds * rate / 1000);
      let cursor = 0;
      for (let repeat = 0; repeat < preBypassCycles; repeat += 1) {
        for (const frames of schedule) {
          const input = new Float32Array(frames * channels);
          if (cursor === 0) {
            input[0] = 0.25;
            if (channels > 1) input[1] = 0.125;
          }
          const { output: blockOutput, delaySlotInput, delaySlotOutput } = processBlock(chain, input);
          if (cursor === 0 || (cursor + frames >= echoFrame - Math.max(...schedule) &&
                               cursor <= echoFrame + Math.max(...schedule))) {
            const inputPeakByChannel = Array(channels).fill(0);
            const delaySlotInputPeakByChannel = Array(channels).fill(0);
            const outputPeakByChannel = Array(channels).fill(0);
            const delaySlotPeakByChannel = Array(channels).fill(0);
            const delayStoragePeak = module._tf_chain_delay_storage_peak(chain);
            const delayTapByChannel = Array.from({ length: channels }, (_, channel) =>
              module._tf_chain_delay_tap_sample(chain, channel));
            const delayWriteFrame = module._tf_chain_delay_write_frame(chain);
            const delayEnabled = module._tf_chain_effect_enabled(chain, delayIndex) === 1;
            for (let sample = 0; sample < input.length; sample += 1) {
              const channel = sample % channels;
              inputPeakByChannel[channel] = Math.max(inputPeakByChannel[channel], Math.abs(input[sample]));
              delaySlotInputPeakByChannel[channel] = Math.max(
                delaySlotInputPeakByChannel[channel], Math.abs(delaySlotInput[sample]),
              );
              outputPeakByChannel[channel] = Math.max(outputPeakByChannel[channel], Math.abs(blockOutput[sample]));
              delaySlotPeakByChannel[channel] = Math.max(
                delaySlotPeakByChannel[channel], Math.abs(delaySlotOutput[sample]),
              );
            }
            preBypassBlocks.push({ startFrame: cursor, frames, inputPeakByChannel, delaySlotInputPeakByChannel, delaySlotPeakByChannel, delayStoragePeak, delayTapByChannel, delayWriteFrame, delayEnabled, outputPeakByChannel });
          }
          preBypass.push(...blockOutput);
          cursor += frames;
        }
      }
      const preBypassPeakByChannel = Array(channels).fill(0);
      for (let sample = 0; sample < preBypass.length; sample += 1) {
        const channel = sample % channels;
        preBypassPeakByChannel[channel] = Math.max(
          preBypassPeakByChannel[channel], Math.abs(preBypass[sample]),
        );
      }
      if (preBypassPeakByChannel.every((peak) => peak < 1e-6)) {
        throw new Error(`Delay did not produce a pre-bypass impulse echo: dryMaxError=${dryMaxError}, configured=${module._tf_chain_delay_time_ms(chain)} ms, enabled=true, inputImpulse=[0.25,0.125], bufferPeek=${JSON.stringify(probeImpulseBufferPeek)}, per-channel peak=${JSON.stringify(preBypassPeakByChannel)}, early blocks=${JSON.stringify(preBypassBlocks)}.`);
      }
      if (!module._tf_chain_set_enabled(chain, delayIndex, 0)) {
        throw new Error("WASM could not disable Delay for the tail-drain probe.");
      }
      const tail = [];
      for (let repeat = 0; repeat < postBypassCycles; repeat += 1) {
        for (const frames of schedule) {
          tail.push(...processBlock(chain, new Float32Array(frames * channels)).output);
        }
      }
      const tailPeakByChannel = Array(channels).fill(0);
      const tailSquaresByChannel = Array(channels).fill(0);
      const tailSamplesByChannel = Array(channels).fill(0);
      for (let sample = 0; sample < tail.length; sample += 1) {
        const channel = sample % channels;
        const value = tail[sample];
        tailPeakByChannel[channel] = Math.max(tailPeakByChannel[channel], Math.abs(value));
        tailSquaresByChannel[channel] += value * value;
        tailSamplesByChannel[channel] += 1;
      }
      return {
        preBypassPeakByChannel,
        preBypassBlocks,
        tailPeakByChannel,
        tail,
        tailRmsByChannel: tailSquaresByChannel.map((squares, channel) =>
          Math.sqrt(squares / Math.max(1, tailSamplesByChannel[channel]))),
      };
      };

      const noTail = renderTailAfterBypass(false);
      const withTail = renderTailAfterBypass(true);
      const peak = (values) => values.reduce((maximum, value) => Math.max(maximum, value), 0);
      const offPeak = peak(noTail.tailPeakByChannel);
      const prePeak = peak(withTail.preBypassPeakByChannel);
      const tailPeaksByChannel = Array.from({ length: channels }, (_, channel) => {
        const windows = [];
        const framesPerWindow = Math.max(1, Math.round(delayMilliseconds * rate / 1000));
        const totalFrames = withTail.tail.length / channels;
        for (let window = 0; window < Math.min(4, Math.ceil(totalFrames / framesPerWindow)); window += 1) {
          let maximum = 0;
          const firstFrame = window * framesPerWindow;
          const lastFrame = Math.min(totalFrames, firstFrame + framesPerWindow);
          for (let frame = firstFrame; frame < lastFrame; frame += 1) {
            maximum = Math.max(maximum, Math.abs(withTail.tail[frame * channels + channel]));
          }
          windows.push(maximum);
        }
        return windows;
      });
      const tailRmsByChannel = withTail.tailRmsByChannel;
      const tailRms = Math.sqrt(tailRmsByChannel.reduce((sum, value) => sum + value * value, 0) / channels);
      const tailDeltaRms = Math.sqrt(withTail.tail.reduce((sum, value, index) => {
        const delta = value - noTail.tail[index];
        return sum + delta * delta;
      }, 0) / withTail.tail.length);
      if (dryMaxError > 1e-7) {
        throw new Error(`Disabled Delay slot changed its input by ${dryMaxError} (limit 1e-7).`);
      }
      if (offPeak > 1e-7) {
        throw new Error(`Trails Off emitted bypass audio (${offPeak}).`);
      }
      if (prePeak < 1e-4) {
        throw new Error(`Delay did not produce the pre-bypass impulse echo (peak ${prePeak}).`);
      }
      const decaysPerChannel = tailPeaksByChannel.every((peaks) =>
        peaks[0] > 1e-4 && peaks[1] > 1e-5 && peaks[2] > 1e-6 &&
        peaks[0] > peaks[1] && peaks[1] > peaks[2]);
      if (!decaysPerChannel || tailDeltaRms <= 1e-5) {
        throw new Error(`Trails On did not produce a decaying retained tail: per-channel peaks=${JSON.stringify(tailPeaksByChannel)}, RMS=${tailRms}, delta=${tailDeltaRms}.`);
      }
      return {
        channels, dryMaxError, delayMilliseconds,
        preBypassPeakByChannel: withTail.preBypassPeakByChannel, preBypassPeak: prePeak,
        preBypassBlocks: withTail.preBypassBlocks,
        offPeakByChannel: noTail.tailPeakByChannel, offPeak,
        tailPeaksByChannel, tailRmsByChannel, tailRms, tailDeltaRms,
      };
    } finally {
      previousEnabled.forEach((enabled, index) => {
        module._tf_chain_set_enabled(this.chain, index, enabled ? 1 : 0);
      });
    }
  }

  applyRigMoveOrder() {
    this.rigOrder = this.rigMove.next;
    this.pipelineProcessOrder = this.rigMove.order.pipelineOrder;
    this.extraProcessOrder = this.rigMove.order.extraOrder;
  }

  finishRigMove() {
    this.applyRigMoveOrder();
    const { response, frames } = this.rigMove;
    this.rigMove = null;
    response.accepted = true;
    response.transitionFrames = frames;
    this.port.postMessage(response);
  }

  // Run the moving block once per quantum, including during its dry midpoint.
  // Delay lines and detectors keep advancing. Only its local wet path fades.
  processMovingBlock(effect, start, frames) {
    const move = this.rigMove;
    const phase = move.frames;
    const count = Math.min(frames, 256 - phase % 256);
    const offset = phase < 256 ? frames - count : 0;
    const first = start + offset * this.channels;
    const samples = count * this.channels;
    const heap = this.module.HEAPF32;
    for (let i = 0; i < samples; i++) this.moveDry[i] = heap[first + i];
    this.module._tf_chain_process_effect(this.chain, effect);
    for (let i = 0; i < samples; i++) {
      const t = (phase % 256 + Math.floor(i / this.channels)) / 255;
      const dry = phase < 256 ? t : 1 - t;
      heap[first + i] += dry * (this.moveDry[i] - heap[first + i]);
    }
    move.frames += count;
  }

  clearOutputs(outputs) {
    const channels = outputs[0];
    if (!channels) return;
    for (let channel = 0; channel < channels.length; channel += 1) {
      channels[channel].fill(0);
    }
  }

  process(inputs, outputs) {
    const outputChannels = outputs[0];
    if (!outputChannels || outputChannels.length === 0) return true;
    if (!this.ready || !this.active || outputChannels[0].length > MAX_BLOCK_FRAMES) {
      if (this.sessionRecorderActive) {
        dropSessionRecorderBlock(
          this.sessionRecorderControl, outputChannels[0].length,
        );
        this.sessionRecorderActive = false;
      }
      this.clearOutputs(outputs);
      if (this.ready && outputChannels[0].length > MAX_BLOCK_FRAMES && this.stats) {
        Atomics.store(this.stats, 1, 1);
      }
      return true;
    }

    const frames = outputChannels[0].length;
    const inputChannels = inputs[0];
    const startBlockMs = nowMs();
    if (this.sessionRecorderActive && this.sessionRecorderControl &&
        this.sessionRecorderSamples) {
      reserveSessionRecorderBlock(
        this.sessionRecorderControl, this.sessionRecorderSamples,
        inputChannels, frames, this.sessionRecorderPendingBlock,
      );
      if (!this.sessionRecorderPendingBlock.active &&
          Atomics.load(this.sessionRecorderControl, SESSION_HEADER.STATE) !==
            SESSION_STATE.RECORDING) {
        this.sessionRecorderActive = false;
      }
    }
    const heap = this.module.HEAPF32;
    const samples = frames * this.channels;
    this.copyPendingLooperLayerChunk(frames);
    let captureStartFrame = 0;
    if (this.captureStartOnInput && !this.captureStarted && this.capture &&
        this.captureControl) {
      let inputStarted = false;
      for (let frame = 0; frame < frames && !inputStarted; frame += 1) {
        for (let channel = 0; channel < this.channels; channel += 1) {
          const source = inputChannels?.[channel] || inputChannels?.[0];
          if (source && Math.abs(source[frame]) > 1e-6) {
            captureStartFrame = frame;
            inputStarted = true;
            break;
          }
        }
      }
      if (inputStarted) {
        if (this.resetChainAtCaptureStart) {
          this.module._tf_chain_reset(this.chain);
          this.resetChainAtCaptureStart = false;
        }
        this.captureStarted = true;
      }
    }

    if (this.testScheduledEffectEnable &&
        this.captureOffset >= this.testScheduledEffectEnable.sampleCount) {
      const scheduled = this.testScheduledEffectEnable;
      this.enabled[scheduled.index] = scheduled.value;
      const accepted = this.module._tf_chain_set_enabled(
        this.chain, scheduled.index, this.enabled[scheduled.index] ? 1 : 0,
      );
      if (!accepted) this.enabled[scheduled.index] = false;
      this.testScheduledEffectEnable = null;
      this.port.postMessage({
        type: "test-effect-enable-applied",
        index: scheduled.index,
        enabled: this.enabled[scheduled.index],
        accepted: Boolean(accepted),
        captureSampleCount: this.captureOffset,
        scheduledSampleCount: scheduled.sampleCount,
      });
    }

    for (let frame = 0; frame < frames; frame += 1) {
      for (let channel = 0; channel < this.channels; channel += 1) {
        const source = inputChannels?.[channel] || inputChannels?.[0];
        heap[this.inputIndex + frame * this.channels + channel] = source ? source[frame] : 0;
      }
    }

    const began = this.module._tf_chain_begin(this.chain, frames);
    if (began !== frames) {
      if (this.sessionRecorderPendingBlock.active) {
        abortSessionRecorderBlock(
          this.sessionRecorderControl, this.sessionRecorderPendingBlock,
        );
        this.sessionRecorderActive = false;
      }
      this.clearOutputs(outputs);
      if (this.stats) Atomics.store(this.stats, 1, 1);
      return true;
    }
    this.copyPendingLooperSlotImportChunk(frames);

    const sequence = this.stats ? Atomics.load(this.stats, 0) : 0;
    const ringOffset = this.stats
      ? STATS_HEADER_WORDS + ((sequence % STATS_RING_BLOCKS) * STATS_EFFECT_SLOTS)
      : 0;
    const tunerStartMs = nowMs();
    this.module._tf_chain_process_tuner(this.chain);
    const tunerElapsedMs = nowMs() - tunerStartMs;
    if (this.stats) this.stats[ringOffset + TUNER_TIME] = Math.round(tunerElapsedMs * 1000000);
    const fourOscStartMs = nowMs();
    this.module._tf_chain_process_effect(this.chain, FOUR_OSC_GENERATOR_INDEX);
    const fourOscElapsedMs = nowMs() - fourOscStartMs;
    if (this.stats) {
      this.stats[ringOffset + FOUR_OSC_GENERATOR_INDEX] = Math.round(fourOscElapsedMs * 1000000);
    }
    for (let slot = 0; slot < this.pipelineProcessOrder.length; slot += 1) {
      const effect = this.pipelineProcessOrder[slot];
      const startMs = nowMs();
      if (effect === MULTIBAND_COMPRESSOR_INDEX && this.bassRackProducer) {
        const byteOffset = this.workIndex * Float32Array.BYTES_PER_ELEMENT;
        const before = this.module.HEAPF32;
        const captured = this.bassRackProducer.capturePreBlock(
          before, byteOffset, frames, this.channels,
        );
        if (effect === this.rigMove?.from) this.processMovingBlock(effect, this.workIndex, frames);
        else this.module._tf_chain_process_effect(this.chain, effect);
        if (captured) {
          const grIndex = this.module
            ._tf_chain_multiband_compressor_band_gain_reduction_buffer(this.chain) >>> 2;
          const after = this.module.HEAPF32;
          const grLow = after[grIndex] || 0;
          const grMid = after[grIndex + 1] || 0;
          const grHigh = after[grIndex + 2] || 0;
          this.bassRackProducer.commitPostBlock(
            after, byteOffset, frames, this.channels, grLow, grMid, grHigh,
          );
        }
      } else if (effect === this.rigMove?.from) {
        this.processMovingBlock(effect, this.workIndex, frames);
      } else {
        this.module._tf_chain_process_effect(this.chain, effect);
      }
      const elapsedMs = nowMs() - startMs;
      if (this.stats) this.stats[ringOffset + effect] = Math.round(elapsedMs * 1000000);
    }
    this.module._tf_chain_finish(this.chain, frames);
    for (let slot = 0; slot < this.extraProcessOrder.length; slot += 1) {
      const effect = this.extraProcessOrder[slot];
      const startMs = nowMs();
      if (effect === this.rigMove?.from) this.processMovingBlock(effect, this.outputIndex, frames);
      else this.module._tf_chain_process_effect(this.chain, effect);
      const elapsedMs = nowMs() - startMs;
      if (this.stats) this.stats[ringOffset + effect] = Math.round(elapsedMs * 1000000);
    }
    if (this.rigMove?.frames === 256) this.applyRigMoveOrder();
    else if (this.rigMove?.frames === 512) this.finishRigMove();
    const namStartMs = this.stats ? nowMs() : 0;
    this.module._tf_chain_process_nam(this.chain);
    if (this.stats) {
      this.stats[ringOffset + NAM_PROCESS_TIME] =
        Math.round((nowMs() - namStartMs) * 1000000);
    }
    const outputDspStartMs = nowMs();
    this.module._tf_chain_process_output_dsp(this.chain);
    const outputDspElapsedMs = nowMs() - outputDspStartMs;
    if (this.stats) {
      this.stats[ringOffset + OUTPUT_DSP_TIME] = Math.round(outputDspElapsedMs * 1000000);
    }
    const outputGainStartMs = nowMs();
    this.module._tf_chain_process_output_gain(this.chain);
    const outputGainElapsedMs = nowMs() - outputGainStartMs;
    if (this.stats) this.stats[ringOffset + OUTPUT_LEVEL_INDEX] = Math.round(outputGainElapsedMs * 1000000);
    this.module._tf_chain_process_prime_global_eq(this.chain);
    const xr1GlobalOutputEqStartMs = nowMs();
    this.module._tf_chain_process_xr1_global_output_eq(this.chain);
    const xr1GlobalOutputEqElapsedMs = nowMs() - xr1GlobalOutputEqStartMs;
    if (this.stats) {
      this.stats[ringOffset + XR1_GLOBAL_OUTPUT_EQ_TIME] =
        Math.round(xr1GlobalOutputEqElapsedMs * 1000000);
    }
    this.module._tf_chain_process_prime_rig_width(this.chain);
    const limiterStartMs = nowMs();
    this.module._tf_chain_process_output_limiter(this.chain);
    const limiterElapsedMs = nowMs() - limiterStartMs;
    if (this.stats) this.stats[ringOffset + PEAK_LIMITER_INDEX] = Math.round(limiterElapsedMs * 1000000);

    const tunerGeneration = this.module._tf_chain_tuner_generation(this.chain) >>> 0;
    if (tunerGeneration !== this.tunerGeneration) {
      this.tunerGeneration = tunerGeneration;
      this.tunerReading = {
        valid: this.module._tf_chain_tuner_valid(this.chain) !== 0,
        midiNote: this.module._tf_chain_tuner_note(this.chain),
        frequencyHz: this.module._tf_chain_tuner_frequency(this.chain),
        cents: this.module._tf_chain_tuner_cents(this.chain),
        confidence: this.module._tf_chain_tuner_confidence(this.chain),
      };
    }

    for (let frame = 0; frame < frames; frame += 1) {
      for (let channel = 0; channel < outputChannels.length; channel += 1) {
        const sampleIndex = frame * this.channels + Math.min(channel, this.channels - 1);
        outputChannels[channel][frame] = heap[this.outputIndex + sampleIndex];
      }
    }

    if (this.sessionRecorderPendingBlock.active) {
      completeSessionRecorderBlock(
        this.sessionRecorderControl, this.sessionRecorderSamples,
        outputChannels, this.sessionRecorderPendingBlock,
      );
      if (Atomics.load(this.sessionRecorderControl, SESSION_HEADER.STATE) ===
          SESSION_STATE.SEALED) {
        this.sessionRecorderActive = false;
      }
    }

    const callbackMs = nowMs() - startBlockMs;
    const slotImportMeasurement = this.pendingLooperSlotImport ||
      this.completedLooperSlotImport;
    if (slotImportMeasurement) {
      const callbackBudgetMs = frames * 1000 /
        (globalThis.sampleRate || 48000);
      slotImportMeasurement.maxCallbackBudgetPercent = Math.max(
        slotImportMeasurement.maxCallbackBudgetPercent,
        callbackBudgetMs > 0 ? callbackMs * 100 / callbackBudgetMs : 0,
      );
    }
    if (this.completedLooperSlotImport) {
      const completion = this.completedLooperSlotImport;
      completion.completionMessage.maxCallbackBudgetPercent =
        completion.maxCallbackBudgetPercent;
      this.completedLooperSlotImport = null;
      this.port.postMessage(completion.completionMessage);
    }
    if (this.stats) {
      this.stats[ringOffset + EFFECTS.length] = Math.round(callbackMs * 1000000);
      this.stats[ringOffset + EFFECTS.length + 1] = frames;
      this.statsFloats[ringOffset + METER_INPUT_PEAK] = this.module._tf_chain_meter_peak(this.chain, 0);
      this.statsFloats[ringOffset + METER_INPUT_RMS] = this.module._tf_chain_meter_rms(this.chain, 0);
      this.statsFloats[ringOffset + METER_OUTPUT_PEAK] = this.module._tf_chain_meter_peak(this.chain, 1);
      this.statsFloats[ringOffset + METER_OUTPUT_RMS] = this.module._tf_chain_meter_rms(this.chain, 1);
      this.statsFloats[ringOffset + METER_OUTPUT_CORRELATION] =
        this.module._tf_chain_meter_correlation(this.chain, 1);
      const inputFlags = this.module._tf_chain_meter_flags(this.chain, 0);
      const outputFlags = this.module._tf_chain_meter_flags(this.chain, 1);
      this.stats[ringOffset + METER_FLAGS] = (inputFlags & 0x3) | ((outputFlags & 0x3) << 2);
      this.stats[ringOffset + METER_INPUT_INVALID] = this.module._tf_chain_meter_invalid_samples(this.chain, 0);
      this.stats[ringOffset + METER_OUTPUT_INVALID] = this.module._tf_chain_meter_invalid_samples(this.chain, 1);
      this.stats[ringOffset + TUNER_GENERATION] = this.tunerGeneration;
      this.stats[ringOffset + TUNER_NOTE] = this.tunerReading.midiNote;
      this.stats[ringOffset + TUNER_VALID] = this.tunerReading.valid ? 1 : 0;
      this.statsFloats[ringOffset + TUNER_FREQUENCY] = this.tunerReading.frequencyHz;
      this.statsFloats[ringOffset + TUNER_CENTS] = this.tunerReading.cents;
      this.statsFloats[ringOffset + TUNER_CONFIDENCE] = this.tunerReading.confidence;
      const readCompressorMeters =
        sequence % COMPRESSOR_GAIN_REDUCTION_READ_INTERVAL_BLOCKS === 0;
      let compressorMetersElapsedMs = 0;
      if (readCompressorMeters) {
        const compressorMetersStartMs = nowMs();
        for (let meterIndex = 0;
          meterIndex < COMPRESSOR_GAIN_REDUCTION_EFFECT_IDS.length; meterIndex += 1) {
          this.statsFloats[ringOffset + COMPRESSOR_GAIN_REDUCTION_SLOT_BASE + meterIndex] =
            this.module._tf_chain_compressor_gain_reduction_db(
              this.chain, COMPRESSOR_GAIN_REDUCTION_EFFECT_IDS[meterIndex],
            );
        }
        compressorMetersElapsedMs = nowMs() - compressorMetersStartMs;
      } else if (sequence > 0) {
        const previousRingOffset = STATS_HEADER_WORDS +
          (((sequence - 1) % STATS_RING_BLOCKS) * STATS_EFFECT_SLOTS);
        for (let meterIndex = 0;
          meterIndex < COMPRESSOR_GAIN_REDUCTION_EFFECT_IDS.length; meterIndex += 1) {
          this.statsFloats[ringOffset + COMPRESSOR_GAIN_REDUCTION_SLOT_BASE + meterIndex] =
            this.statsFloats[previousRingOffset + COMPRESSOR_GAIN_REDUCTION_SLOT_BASE + meterIndex];
        }
      }
      this.stats[ringOffset + COMPRESSOR_GAIN_REDUCTION_TIME] =
        Math.round(compressorMetersElapsedMs * 1000000);
      Atomics.store(this.stats, 0, sequence + 1);
    }

    if (this.active && this.capture && this.captureControl &&
        this.captureStarted && !this.captureComplete) {
      for (let i = captureStartFrame * this.channels;
           i < samples && this.captureOffset < this.capture.length; i += 1) {
        this.capture[this.captureOffset] = heap[this.outputIndex + i];
        this.captureOffset += 1;
      }
      Atomics.store(this.captureControl, 0, this.captureOffset);
      if (this.captureOffset >= this.capture.length) {
        this.captureComplete = true;
        Atomics.store(this.captureControl, 1, 1);
      }
    }

    if (this.active && this.captureInput && this.captureInputControl &&
        this.captureStarted && !this.captureInputComplete) {
      for (let frame = captureStartFrame;
           frame < frames && this.captureInputOffset < this.captureInput.length;
           frame += 1) {
        for (let channel = 0;
             channel < this.channels && this.captureInputOffset < this.captureInput.length;
             channel += 1) {
          const source = inputChannels?.[channel] || inputChannels?.[0];
          this.captureInput[this.captureInputOffset] = source ? source[frame] : 0;
          this.captureInputOffset += 1;
        }
      }
      Atomics.store(this.captureInputControl, 0, this.captureInputOffset);
      if (this.captureInputOffset >= this.captureInput.length) {
        this.captureInputComplete = true;
        Atomics.store(this.captureInputControl, 1, 1);
      }
    }

    return true;
  }
}

registerProcessor("tabletfx-chain", TabletFxProcessor);
