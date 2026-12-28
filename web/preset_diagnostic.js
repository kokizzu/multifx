import { PRESET_STAGE_LIMIT, NUMERIC_SCHEMAS, checkNumericStage } from "./preset_process_order.mjs";
import { validateBrowserPresetControllerAssignments } from "./preset_edit_snapshot.mjs";

export const PRESET_DIAGNOSTIC_EVENT = "multifx:preset-diagnostic-summary";

const MONO_GUITAR_SYNTH_PARAMETER_IDS = new Set([
  "waveform", "mix", "level", "gate_threshold_db", "attack_ms",
  "release_ms", "portamento_ms", "arpeggiator_enabled", "arpeggiator_steps",
  "arpeggiator_division", "arpeggiator_tempo_bpm",
  "arpeggiator_gate_percent", "arpeggiator_release_ms",
  "arpeggiator_free_step_ms",
  ...Array.from({ length: 16 }, (_, index) =>
    `arp_step_${index + 1}_semitones`),
]);
const MONO_GUITAR_SYNTH_V3_PARAMETER_IDS = new Set([
  ...MONO_GUITAR_SYNTH_PARAMETER_IDS,
  "fm_algorithm", "fm_index",
  ...Array.from({ length: 4 }, (_, index) => [
    `fm_op${index + 1}_ratio`, `fm_op${index + 1}_level`,
    `fm_op${index + 1}_feedback`,
  ]).flat(),
]);
const MONO_GUITAR_SYNTH_BOOLEAN_PARAMETERS = new Set([
  "arpeggiator_enabled",
]);
const MONO_GUITAR_SYNTH_INTEGER_PARAMETERS = new Set([
  "arpeggiator_steps",
  ...Array.from({ length: 16 }, (_, index) =>
    `arp_step_${index + 1}_semitones`),
]);
const BASS_ATTACK_SOFTENER_PARAMETER_IDS = new Set([
  "sensitivity", "softening", "tone_hz", "mix", "level_db", "smoothing_ms",
]);
const PICK_BURST_PARAMETER_IDS = new Set([
  "threshold_db", "decay_ms", "power", "tone_hz", "mix", "level_db",
]);
const POLY_PITCH_PARAMETER_IDS = new Set(Object.keys(NUMERIC_SCHEMAS["poly-pitch"]));
const EFFECT_PARAMETERS = Object.freeze({
  "nam-amp": new Set(),
  compressor: new Set([
    "threshold_db", "ratio", "knee_db", "attack_ms", "release_ms", "makeup_db", "mix",
  ]),
  "clean-boost": new Set(["gain_db"]),
  ...Object.fromEntries(Object.entries(NUMERIC_SCHEMAS).map(([id, schema]) =>
    [id, new Set(Object.keys(schema))])),
  delay: new Set(["time_ms", "feedback", "mix", "stereo_wet_width"]),
  "grunt-boost-project-authored": new Set(["gain_db"]),
  "dattorro-reverb": new Set([
    "mode", "time_seconds", "predelay_ms", "color_percent", "mix_percent",
  ]),
  "envelope-wah": new Set([
    "sensitivity", "minimum_hz", "maximum_hz", "resonance_q", "level_db",
    "attack_ms", "release_ms", "smoothing_ms", "direction", "filter_mode", "voicing",
  ]),
  "guitar-graphic-eq": new Set([
    "layout", "bandwidth_mode", "outer_band_mode", "master_q",
    ...Array.from({ length: 10 }, (_, index) => `band_${index + 1}_db`),
  ]),
  "tone-tilt": new Set(["gain_db"]),
  "multiband-compressor": new Set([
    "peak_maximize", "mix", "low_harmonic_mode", "mid_harmonic_mode",
    "high_harmonic_mode",
  ]),
  "three-band-drive": new Set([
    "low_mid_crossover_hz", "mid_high_crossover_hz", "mid_drive",
    "high_drive", "low_level_db", "mid_level_db", "high_level_db",
    "low_mute", "mid_mute", "high_mute", "low_solo", "mid_solo",
    "high_solo", "mid_character", "high_character", "oversampling_4x",
    "post_eq_80_hz_db", "post_eq_180_hz_db", "post_eq_400_hz_db",
    "post_eq_800_hz_db", "post_eq_1600_hz_db", "post_eq_3000_hz_db",
    "post_eq_5000_hz_db",
  ]),
  "mono-guitar-synth": MONO_GUITAR_SYNTH_PARAMETER_IDS,
  "bass-attack-softener": BASS_ATTACK_SOFTENER_PARAMETER_IDS,
  "pick-burst": PICK_BURST_PARAMETER_IDS,
});
const NAM_NEUTRAL_PARAMETERS = Object.freeze({
  input_compensation_db: ["number", 0],
  normalization_enabled: ["boolean", false],
  normalization_trim_db: ["number", 0],
  amp_eq_enabled: ["boolean", false],
  amp_eq_bass_db: ["number", 0],
  amp_eq_mid_db: ["number", 0],
  amp_eq_treble_db: ["number", 0],
  amp_eq_low_cut_enabled: ["boolean", false],
  amp_eq_low_cut_hz: ["number", 80],
  amp_eq_high_cut_enabled: ["boolean", false],
  amp_eq_high_cut_hz: ["number", 8000],
  amp_eq_low_mid_hz: ["number", 250],
  amp_eq_low_mid_db: ["number", 0],
  amp_eq_low_mid_q: ["number", 1],
  amp_eq_presence_hz: ["number", 3000],
  amp_eq_presence_db: ["number", 0],
  amp_eq_presence_q: ["number", 1],
  amp_eq_depth_db: ["number", 0],
  amp_eq_depth_hz: ["number", 100],
});
const NAM_POST_PROCESSING_RANGES = Object.freeze({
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
const NAM_SCENE_PARAMETER_IDS = new Set([
  "input_compensation_db", "tone_tilt_gain_db",
  ...Object.keys(NAM_NEUTRAL_PARAMETERS).filter((id) =>
    id !== "input_compensation_db"),
]);
function validateNamPostProcessingParameter(parameter, label, schemaVersion) {
  const neutral = NAM_NEUTRAL_PARAMETERS[parameter.id];
  if (!neutral || parameter.type !== neutral[0]) {
    throw new Error(`${label} NAM post-processing parameter is unsupported.`);
  }
  if (schemaVersion < 7) {
    if (parameter.value !== neutral[1]) {
      throw new Error(`${label} NAM post-processing settings require schema v7.`);
    }
    return;
  }
  if (parameter.type === "boolean") {
    if (typeof parameter.value !== "boolean") {
      throw new Error(`${label} NAM post-processing boolean is invalid.`);
    }
    return;
  }
  const range = NAM_POST_PROCESSING_RANGES[parameter.id];
  if (!range) {
    throw new Error(`${label} NAM post-processing range is unsupported.`);
  }
  requireFinite(parameter.value, range[0], range[1],
    `${label} NAM post-processing ${parameter.id}`);
}
const PARAMETER_RANGES = Object.freeze({
  compressor: {
    threshold_db: [-60, 0], ratio: [1, 20], knee_db: [0, 18],
    attack_ms: [0.1, 200], release_ms: [5, 2000], makeup_db: [-12, 18], mix: [0, 1],
  },
  "clean-boost": { gain_db: [0, 24] },
  ...Object.fromEntries(Object.entries(NUMERIC_SCHEMAS).map(([id, schema]) =>
    [id, Object.fromEntries(Object.entries(schema).map(([key, spec]) =>
      [key, [spec.minimum, spec.maximum]]))])),
  delay: { time_ms: [1, 2000], feedback: [0, 0.95], mix: [0, 1], stereo_wet_width: [0, 2] },
  "grunt-boost-project-authored": { gain_db: [0, 20] },
  "dattorro-reverb": {
    time_seconds: [0.2, 10], predelay_ms: [0, 100],
    color_percent: [0, 100], mix_percent: [0, 100],
  },
  "envelope-wah": {
    sensitivity: [0, 1], minimum_hz: [20, 5000], maximum_hz: [20, 30000],
    resonance_q: [0.7, 10], level_db: [-24, 12], attack_ms: [0, 2000],
    release_ms: [0, 5000], smoothing_ms: [0, 1000],
  },
  "guitar-graphic-eq": {
    master_q: [0.25, 4],
    ...Object.fromEntries(Array.from({ length: 10 }, (_, index) => [
      `band_${index + 1}_db`, [-12, 12],
    ])),
  },
  "tone-tilt": { gain_db: [-6, 6] },
  "multiband-compressor": { mix: [0, 1] },
  "three-band-drive": {
    low_mid_crossover_hz: [40, 1000],
    mid_high_crossover_hz: [140, 19000],
    mid_drive: [0, 4], high_drive: [0, 4],
    low_level_db: [-24, 12], mid_level_db: [-24, 12],
    high_level_db: [-24, 12],
    post_eq_80_hz_db: [-12, 12], post_eq_180_hz_db: [-12, 12],
    post_eq_400_hz_db: [-12, 12], post_eq_800_hz_db: [-12, 12],
    post_eq_1600_hz_db: [-12, 12], post_eq_3000_hz_db: [-12, 12],
    post_eq_5000_hz_db: [-12, 12],
  },
  "mono-guitar-synth": {
    mix: [0, 1], level: [0, 2], gate_threshold_db: [-90, 0],
    attack_ms: [0, 2000], release_ms: [0, 5000], portamento_ms: [0, 250],
    arpeggiator_steps: [1, 16], arpeggiator_tempo_bpm: [30, 300],
    arpeggiator_gate_percent: [5, 100], arpeggiator_release_ms: [1, 100],
    arpeggiator_free_step_ms: [10, 2000],
    ...Object.fromEntries(Array.from({ length: 16 }, (_, index) => [
      `arp_step_${index + 1}_semitones`, [-24, 24],
    ])),
    fm_index: [0, 4],
    ...Object.fromEntries(Array.from({ length: 4 }, (_, index) => [
      `fm_op${index + 1}_ratio`, [0.25, 8],
    ])),
    ...Object.fromEntries(Array.from({ length: 4 }, (_, index) => [
      `fm_op${index + 1}_level`, [0, 1],
    ])),
    ...Object.fromEntries(Array.from({ length: 4 }, (_, index) => [
      `fm_op${index + 1}_feedback`, [0, 0.75],
    ])),
  },
  "bass-attack-softener": {
    sensitivity: [0.25, 4], softening: [0, 1], tone_hz: [800, 18000],
    mix: [0, 1], level_db: [-24, 12], smoothing_ms: [0, 100],
  },
  "pick-burst": {
    threshold_db: [-48, -6], decay_ms: [80, 1200], power: [0, 1],
    tone_hz: [300, 12000], mix: [0, 1], level_db: [-24, 12],
  },
});
const MBC_V2_PARAMETER_RANGES = Object.freeze({
  low_mid_crossover_hz: [50, 5000],
  mid_high_crossover_hz: [100, 10000],
  low_threshold_db: [-60, 0], low_ratio: [1, 20], low_knee_db: [0, 18],
  low_attack_ms: [0.1, 200], low_release_ms: [5, 2000],
  low_level_db: [-24, 24],
  mid_threshold_db: [-60, 0], mid_ratio: [1, 20], mid_knee_db: [0, 18],
  mid_attack_ms: [0.1, 200], mid_release_ms: [5, 2000],
  mid_level_db: [-24, 24],
  high_threshold_db: [-60, 0], high_ratio: [1, 20], high_knee_db: [0, 18],
  high_attack_ms: [0.1, 200], high_release_ms: [5, 2000],
  high_level_db: [-24, 24], output_level_db: [-24, 12],
  balance_percent: [-100, 100], cross_band_link: [0, 1], mix: [0, 1],
});
const MBC_V2_BOOLEAN_PARAMETERS = new Set([
  "auto_attack_release", "low_muted", "mid_muted", "high_muted",
  "low_band_audio_high_pass", "peak_maximize",
]);
const MBC_V2_PARAMETER_IDS = new Set([
  ...Object.keys(MBC_V2_PARAMETER_RANGES), ...MBC_V2_BOOLEAN_PARAMETERS,
  "crossover_slope", "low_detector", "mid_detector", "high_detector",
  "bypass_mode", "low_harmonic_mode", "mid_harmonic_mode",
  "high_harmonic_mode",
]);
const MAX_SUMMARY_PARAMETERS = 256;
const MAX_SUMMARY_BYTES = 32 * 1024;
const MAX_NAM_STAGES = 2;
const MAX_NAM_ASSETS = 2;
const ID_PATTERN = /^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$/;
const CHOICE_VALUES = Object.freeze({
  crossover_slope: new Set(["12db-per-octave", "24db-per-octave"]),
  low_detector: new Set(["rms", "peak"]),
  mid_detector: new Set(["rms", "peak"]),
  high_detector: new Set(["rms", "peak"]),
  bypass_mode: new Set(["thru", "mute"]),
  mode: new Set(["room", "plate", "large"]),
  layout: new Set(["five", "seven", "ten"]),
  bandwidth_mode: new Set(["constant", "variable"]),
  outer_band_mode: new Set(["peaking", "shelving"]),
  direction: new Set(["up", "down"]),
  filter_mode: new Set(["lowpass", "bandpass", "highpass"]),
  voicing: new Set([
    "custom", "classic-funk", "soft-soul", "fast-quack", "wide-sweep",
    "dark-vowel", "reverse-funk", "single-coils", "humbuckers",
  ]),
  low_harmonic_mode: new Set(["clean", "dist2", "dist3"]),
  mid_harmonic_mode: new Set(["clean", "dist2", "dist3"]),
  high_harmonic_mode: new Set(["clean", "dist2", "dist3"]),
  mid_character: new Set(["soft", "tube", "grind", "fuzz"]),
  high_character: new Set(["soft", "tube", "fizz"]),
  waveform: new Set(["sine", "triangle", "sawtooth", "square", "pwm"]),
  arpeggiator_division: new Set([
    "free", "whole", "half", "dotted-half", "quarter", "dotted-quarter",
    "quarter-triplet", "eighth", "dotted-eighth", "eighth-triplet",
    "sixteenth", "dotted-sixteenth", "sixteenth-triplet", "thirty-second",
  ]),
  fm_algorithm: new Set(Array.from(
    { length: 12 }, (_, index) => `routing-${index + 1}`,
  )),
});
const THREE_BAND_DRIVE_BOOLEAN_PARAMETERS = new Set([
  "low_mute", "mid_mute", "high_mute", "low_solo", "mid_solo",
  "high_solo", "oversampling_4x", "custom_cabinet_ir_enabled",
]);

function isRecord(value) {
  if (value === null || typeof value !== "object" || Array.isArray(value)) return false;
  const prototype = Object.getPrototypeOf(value);
  return prototype === Object.prototype || prototype === null;
}

function requireRecord(value, label) {
  if (!isRecord(value)) throw new Error(`${label} is invalid.`);
}

function requireExactKeys(value, keys, label) {
  requireRecord(value, label);
  const actual = Object.keys(value).sort();
  const expected = [...keys].sort();
  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    throw new Error(`${label} is invalid.`);
  }
}

function requireFinite(value, minimum, maximum, label) {
  if (typeof value !== "number" || !Number.isFinite(value) ||
      value < minimum || value > maximum) {
    throw new Error(`${label} is invalid.`);
  }
  return value;
}

function copyOutputDsp(
  value, label, allowLegacy = false, allowSpring = true, allowSpread = false,
) {
  const hasSpread = allowSpread && isRecord(value) &&
    Object.keys(value).length === 4 &&
    ["modulation", "delay", "reverb", "spread"].every((key) => Object.hasOwn(value, key));
  const hasReverb = !allowLegacy && !allowSpread && isRecord(value) &&
    Object.keys(value).length === 3 &&
    ["modulation", "delay", "reverb"].every((key) => Object.hasOwn(value, key));
  const hasLegacyShape = allowLegacy && !allowSpread && isRecord(value) &&
    Object.keys(value).length === 2 &&
    ["modulation", "delay"].every((key) => Object.hasOwn(value, key));
  if (!hasSpread && !hasReverb && !hasLegacyShape) {
    throw new Error(`${label} output DSP is invalid.`);
  }
  requireExactKeys(value, hasSpread
    ? ["modulation", "delay", "reverb", "spread"]
    : hasReverb ? ["modulation", "delay", "reverb"] : ["modulation", "delay"],
  `${label} output DSP`);
  requireExactKeys(value.modulation, ["enabled", "type", "voices"], `${label} modulation`);
  requireExactKeys(value.delay, ["enabled", "time_ms", "feedback_percent", "mix_percent"], `${label} delay`);
  const modulation = value.modulation;
  const delay = value.delay;
  const reverb = hasReverb ? value.reverb : {
    enabled: false, mode: "room", time_seconds: 1.5,
    predelay_ms: 12, color_percent: 40, mix_percent: 15,
  };
  const kinds = ["chorus", "tremolo", "phaser", "flanger"];
  requireExactKeys(modulation.voices, kinds, `${label} modulation voices`);
  if (typeof modulation.enabled !== "boolean" ||
      !kinds.includes(modulation.type) || typeof delay.enabled !== "boolean") {
    throw new Error(`${label} output DSP is invalid.`);
  }
  const voices = {};
  for (const kind of kinds) {
    const voice = modulation.voices[kind];
    requireExactKeys(voice, ["rate_hz", "depth_percent", "level_percent"], `${label} ${kind}`);
    voices[kind] = {
      rate_hz: requireFinite(voice.rate_hz, 0.05, 10, `${label} ${kind} rate`),
      depth_percent: requireFinite(voice.depth_percent, 0, 100, `${label} ${kind} depth`),
      level_percent: requireFinite(voice.level_percent, 0, 100, `${label} ${kind} level`),
    };
  }
  const result = {
    modulation: { enabled: modulation.enabled, type: modulation.type, voices },
    delay: {
      enabled: delay.enabled,
      time_ms: requireFinite(delay.time_ms, 1, 2000, `${label} delay time`),
      feedback_percent: requireFinite(delay.feedback_percent, 0, 95, `${label} feedback`),
      mix_percent: requireFinite(delay.mix_percent, 0, 100, `${label} delay mix`),
    },
  };
  if (hasReverb || hasSpread) {
    requireExactKeys(reverb,
      ["enabled", "mode", "time_seconds", "predelay_ms", "color_percent", "mix_percent"],
      `${label} reverb`);
    if (typeof reverb.enabled !== "boolean" ||
        !["room", "plate", "large", "spring"].includes(reverb.mode) ||
        (!allowSpring && reverb.mode === "spring")) {
      throw new Error(`${label} reverb is invalid.`);
    }
    result.reverb = {
      enabled: reverb.enabled,
      mode: reverb.mode,
      time_seconds: requireFinite(reverb.time_seconds, 0.2, 10, `${label} reverb time`),
      predelay_ms: requireFinite(reverb.predelay_ms, 0, 100, `${label} reverb pre-delay`),
      color_percent: requireFinite(reverb.color_percent, 0, 100, `${label} reverb color`),
      mix_percent: requireFinite(reverb.mix_percent, 0, 100, `${label} reverb mix`),
    };
  }
  if (hasSpread) {
    const spread = value.spread;
    requireExactKeys(spread, [
      "enabled", "offset_ms", "wobble_percent", "crossover_hz",
      "mix_percent", "wobble_enabled", "crossover_enabled",
      "diffuse_enabled",
    ], `${label} Stereo Spread`);
    if (typeof spread.enabled !== "boolean" ||
        typeof spread.wobble_enabled !== "boolean" ||
        typeof spread.crossover_enabled !== "boolean" ||
        typeof spread.diffuse_enabled !== "boolean") {
      throw new Error(`${label} Stereo Spread is invalid.`);
    }
    result.spread = {
      enabled: spread.enabled,
      offset_ms: requireFinite(spread.offset_ms, -24, 24,
        `${label} Stereo Spread offset`),
      wobble_percent: requireFinite(spread.wobble_percent, 0, 100,
        `${label} Stereo Spread wobble`),
      crossover_hz: requireFinite(spread.crossover_hz, 32.5, 520,
        `${label} Stereo Spread crossover`),
      mix_percent: requireFinite(spread.mix_percent, 0, 100,
        `${label} Stereo Spread mix`),
      wobble_enabled: spread.wobble_enabled,
      crossover_enabled: spread.crossover_enabled,
      diffuse_enabled: spread.diffuse_enabled,
    };
  }
  return result;
}

function copyParameter(effectId, parameter, schemaVersion, stageVersion = 1) {
  requireExactKeys(parameter, ["id", "type", "value"], "Preset parameter");
  const multibandV2Parameter = effectId === "multiband-compressor" &&
    stageVersion === 2 && MBC_V2_PARAMETER_IDS.has(parameter.id);
  const threeBandDriveFirEnable = effectId === "three-band-drive" &&
    stageVersion === 2 && parameter.id === "custom_cabinet_ir_enabled";
  const monoGuitarSynth = effectId === "mono-guitar-synth";
  const monoGuitarSynthV3Parameter = monoGuitarSynth &&
    schemaVersion >= 13 && stageVersion === 3 &&
    MONO_GUITAR_SYNTH_V3_PARAMETER_IDS.has(parameter.id);
  const bassAttackSoftener = effectId === "bass-attack-softener";
  const pickBurst = effectId === "pick-burst";
  const polyPitch = effectId === "poly-pitch";
  if (monoGuitarSynth &&
      (schemaVersion < 11 ||
       (stageVersion !== 1 && stageVersion !== 2 &&
        !(schemaVersion >= 13 && stageVersion === 3)))) {
    throw new Error("Mono Guitar Synth parameters require native preset schema v11 and stage version 1 or 2, or schema v13 and stage version 3.");
  }
  if (bassAttackSoftener &&
      (schemaVersion < 11 || stageVersion !== 1)) {
    throw new Error("Bass Attack Softener parameters require native preset schema v11 and stage version 1.");
  }
  if (pickBurst && (schemaVersion < 12 || stageVersion !== 1)) {
    throw new Error("Pick Burst parameters require native preset schema v12 and stage version 1.");
  }
  if (polyPitch && (schemaVersion < 13 || stageVersion !== 1)) {
    throw new Error("Poly Pitch parameters require native preset schema v13 and stage version 1.");
  }
  if ((!EFFECT_PARAMETERS[effectId]?.has(parameter.id) &&
       !monoGuitarSynthV3Parameter &&
       !multibandV2Parameter && !threeBandDriveFirEnable) ||
      typeof parameter.id !== "string" || !ID_PATTERN.test(parameter.id)) {
    throw new Error("Preset contains an unsupported diagnostic parameter.");
  }
  if (effectId === "multiband-compressor" &&
      ((parameter.id === "peak_maximize" && schemaVersion < 8) ||
       (parameter.id === "mix" && schemaVersion < 9) ||
       (parameter.id.endsWith("_harmonic_mode") && schemaVersion < 10))) {
    throw new Error("MBC parameters are not available in this native preset schema.");
  }
  if (effectId === "three-band-drive" && schemaVersion < 10) {
    throw new Error("Three-Band Drive parameters require native preset schema v10.");
  }
  if (parameter.type === "number") {
    const range = multibandV2Parameter
      ? MBC_V2_PARAMETER_RANGES[parameter.id]
      : PARAMETER_RANGES[effectId]?.[parameter.id];
    if (!range) throw new Error("Preset contains an unsupported diagnostic parameter.");
    return {
      id: parameter.id,
      type: "number",
      value: requireFinite(parameter.value, range[0], range[1], "Preset parameter value"),
    };
  }
  if (parameter.type === "choice" && typeof parameter.value === "string" &&
      parameter.value.length <= 64 && ID_PATTERN.test(parameter.value)) {
    const allowed = CHOICE_VALUES[parameter.id];
    const v2Waveform = effectId === "mono-guitar-synth" &&
      parameter.id === "waveform" && stageVersion === 2 &&
      ["organ", "fm-keys", "fm-bass", "fm-bell"].includes(parameter.value);
    const v3Waveform = effectId === "mono-guitar-synth" &&
      parameter.id === "waveform" && stageVersion === 3 &&
      ["organ", "fm-keys", "fm-bass", "fm-bell", "fm-four-operator"]
        .includes(parameter.value);
    if (!allowed || (!allowed.has(parameter.value) &&
        !v2Waveform && !v3Waveform)) {
      throw new Error("Preset contains an unsupported diagnostic choice.");
    }
    return { id: parameter.id, type: "choice", value: parameter.value };
  }
  if (effectId === "multiband-compressor" &&
      parameter.id === "peak_maximize" && parameter.type === "boolean" &&
      typeof parameter.value === "boolean") {
    return { id: parameter.id, type: "boolean", value: parameter.value };
  }
  if (effectId === "multiband-compressor" && stageVersion === 2 &&
      MBC_V2_BOOLEAN_PARAMETERS.has(parameter.id) &&
      parameter.type === "boolean" && typeof parameter.value === "boolean") {
    return { id: parameter.id, type: "boolean", value: parameter.value };
  }
  if (effectId === "three-band-drive" &&
      THREE_BAND_DRIVE_BOOLEAN_PARAMETERS.has(parameter.id) &&
      parameter.type === "boolean" && typeof parameter.value === "boolean") {
    return { id: parameter.id, type: "boolean", value: parameter.value };
  }
  if (effectId === "mono-guitar-synth" &&
      MONO_GUITAR_SYNTH_BOOLEAN_PARAMETERS.has(parameter.id) &&
      parameter.type === "boolean" && typeof parameter.value === "boolean") {
    return { id: parameter.id, type: "boolean", value: parameter.value };
  }
  throw new Error("Preset contains an unsupported diagnostic parameter type.");
}

function validateThreeBandDriveParameters(
  effectId, parameters, schemaVersion, label, allowPartial = false,
  stageVersion = 1,
) {
  if (effectId !== "three-band-drive") return;
  if (!Array.isArray(parameters)) {
    throw new Error(`${label} Three-Band Drive parameters are invalid.`);
  }
  if (schemaVersion < 10) {
    throw new Error(`${label} Three-Band Drive parameters require native preset schema v10.`);
  }
  const expected = stageVersion === 2
    ? new Set([
      ...EFFECT_PARAMETERS["three-band-drive"],
      "custom_cabinet_ir_enabled",
    ])
    : EFFECT_PARAMETERS["three-band-drive"];
  const ids = parameters.map(({ id }) => id);
  const seen = new Set(ids);
  if (seen.size !== ids.length || ids.some((id) => !expected.has(id)) ||
      (!allowPartial && (seen.size !== expected.size ||
        [...expected].some((id) => !seen.has(id))))) {
    throw new Error(`${label} Three-Band Drive parameters do not match the supported schema.`);
  }
  const values = new Map(parameters.map(({ id, value }) => [id, value]));
  const lowMid = values.get("low_mid_crossover_hz");
  const midHigh = values.get("mid_high_crossover_hz");
  if (typeof lowMid === "number" && typeof midHigh === "number" &&
      midHigh < lowMid + 100) {
    throw new Error(`${label} Three-Band Drive crossovers must be at least 100 Hz apart.`);
  }
  if (!allowPartial && (typeof lowMid !== "number" || typeof midHigh !== "number")) {
    throw new Error(`${label} Three-Band Drive crossover parameters are required.`);
  }
  if (stageVersion === 2 && !allowPartial &&
      typeof values.get("custom_cabinet_ir_enabled") !== "boolean") {
    throw new Error(`${label} Three-Band Drive FIR enable state is invalid.`);
  }
}

function validateMonoGuitarSynthParameters(
  effectId, parameters, schemaVersion, label, allowPartial = false,
  stageVersion = 1,
) {
  if (effectId !== "mono-guitar-synth") return;
  if (schemaVersion < 11 ||
      (stageVersion !== 1 && stageVersion !== 2 &&
       !(schemaVersion >= 13 && stageVersion === 3)) ||
      !Array.isArray(parameters)) {
    throw new Error(`${label} Mono Guitar Synth requires native preset schema v11 and stage version 1 or 2, or schema v13 and stage version 3.`);
  }
  const expectedParameterIds = stageVersion === 3
    ? MONO_GUITAR_SYNTH_V3_PARAMETER_IDS : MONO_GUITAR_SYNTH_PARAMETER_IDS;
  const ids = parameters.map(({ id }) => id);
  const seen = new Set(ids);
  if (seen.size !== ids.length || ids.some((id) =>
    !expectedParameterIds.has(id)) ||
    (!allowPartial && (seen.size !== expectedParameterIds.size ||
      [...expectedParameterIds].some((id) => !seen.has(id))))) {
    throw new Error(`${label} Mono Guitar Synth parameters do not match the supported schema.`);
  }
  const waveform = parameters.find((parameter) => parameter.id === "waveform");
  if (waveform && stageVersion === 1 && waveform.value === "organ") {
    throw new Error(`${label} Mono Guitar Synth v1 does not support the organ waveform.`);
  }
  for (const parameter of parameters) {
    if (MONO_GUITAR_SYNTH_INTEGER_PARAMETERS.has(parameter.id) &&
        !Number.isInteger(parameter.value)) {
      throw new Error(`${label} Mono Guitar Synth ${parameter.id} must be an integer.`);
    }
  }
}

function validateBassAttackSoftenerParameters(
  effectId, parameters, schemaVersion, label, allowPartial = false,
  stageVersion = 1,
) {
  if (effectId !== "bass-attack-softener") return;
  if (schemaVersion < 11 || stageVersion !== 1 || !Array.isArray(parameters)) {
    throw new Error(`${label} Bass Attack Softener requires native preset schema v11 and stage version 1.`);
  }
  const ids = parameters.map(({ id }) => id);
  const seen = new Set(ids);
  if (seen.size !== ids.length || ids.some((id) =>
    !BASS_ATTACK_SOFTENER_PARAMETER_IDS.has(id)) ||
    (!allowPartial && (seen.size !== BASS_ATTACK_SOFTENER_PARAMETER_IDS.size ||
      [...BASS_ATTACK_SOFTENER_PARAMETER_IDS].some((id) => !seen.has(id))))) {
    throw new Error(`${label} Bass Attack Softener parameters do not match the supported schema.`);
  }
}

function validatePickBurstParameters(
  effectId, parameters, schemaVersion, label, allowPartial = false,
  stageVersion = 1,
) {
  if (effectId !== "pick-burst") return;
  if (schemaVersion < 12 || stageVersion !== 1 || !Array.isArray(parameters)) {
    throw new Error(`${label} Pick Burst requires native preset schema v12 and stage version 1.`);
  }
  const ids = parameters.map(({ id }) => id);
  const seen = new Set(ids);
  if (seen.size !== ids.length || ids.some((id) =>
    !PICK_BURST_PARAMETER_IDS.has(id)) ||
    (!allowPartial && (seen.size !== PICK_BURST_PARAMETER_IDS.size ||
      [...PICK_BURST_PARAMETER_IDS].some((id) => !seen.has(id))))) {
    throw new Error(`${label} Pick Burst parameters do not match the supported schema.`);
  }
}

function validatePolyPitchParameters(
  effectId, parameters, schemaVersion, label, allowPartial = false,
  stageVersion = 1,
) {
  if (effectId !== "poly-pitch") return;
  if (schemaVersion < 13 || stageVersion !== 1 || !Array.isArray(parameters)) {
    throw new Error(`${label} Poly Pitch requires native preset schema v13 and stage version 1.`);
  }
  const ids = parameters.map(({ id }) => id);
  const seen = new Set(ids);
  if (seen.size !== ids.length || ids.some((id) =>
    !POLY_PITCH_PARAMETER_IDS.has(id)) ||
    (!allowPartial && (seen.size !== POLY_PITCH_PARAMETER_IDS.size ||
      [...POLY_PITCH_PARAMETER_IDS].some((id) => !seen.has(id))))) {
    throw new Error(`${label} Poly Pitch parameters do not match the supported schema.`);
  }
  if (seen.size === POLY_PITCH_PARAMETER_IDS.size) {
    const values = Object.fromEntries(parameters.map(({ id, value }) => [id, value]));
    if (values.mode === 2 &&
        (values.pitch_semitones < -12 || values.pitch_semitones > 0 ||
         !Number.isInteger(values.pitch_semitones) || values.mix !== 1)) {
      throw new Error(`${label} Drop Tune values are invalid.`);
    }
  }
}

function copyParameters(
  effectId, parameters, budget, label, schemaVersion,
  allowPartialParameters = false, stageVersion = 1,
) {
  const parameterLimit = effectId === "multi-delay" ? 128
    : effectId === "plex-delay" ? Object.keys(NUMERIC_SCHEMAS["plex-delay"]).length : 64;
  if (!Array.isArray(parameters) || parameters.length > parameterLimit) {
    throw new Error(`${label} parameters are invalid.`);
  }
  if (effectId === "delay" && parameters.some(p => p?.id === "stereo_wet_width") &&
      stageVersion !== 2) throw new Error("Stereo wet width requires Delay v2.");
  const seen = new Set();
  const copied = [];
  for (const parameter of parameters) {
    const value = copyParameter(effectId, parameter, schemaVersion, stageVersion);
    if (seen.has(value.id)) throw new Error(`${label} has duplicate parameters.`);
    seen.add(value.id);
    if (budget.remaining > 0) {
      copied.push(value);
      budget.remaining -= 1;
    } else {
      budget.omitted += 1;
    }
  }
  validateThreeBandDriveParameters(
    effectId, copied, schemaVersion, label,
    allowPartialParameters && effectId === "three-band-drive",
    stageVersion,
  );
  validateMonoGuitarSynthParameters(
    effectId, copied, schemaVersion, label,
    allowPartialParameters && effectId === "mono-guitar-synth",
    stageVersion,
  );
  validateBassAttackSoftenerParameters(
    effectId, copied, schemaVersion, label,
    allowPartialParameters && effectId === "bass-attack-softener",
    stageVersion,
  );
  validatePickBurstParameters(
    effectId, copied, schemaVersion, label,
    allowPartialParameters && effectId === "pick-burst",
    stageVersion,
  );
  validatePolyPitchParameters(
    effectId, copied, schemaVersion, label,
    allowPartialParameters && effectId === "poly-pitch",
    stageVersion,
  );
  return copied;
}

function validateMbcParameterShape(
  effectId, parameters, schemaVersion, label, allowPartial = false,
  stageVersion = 1,
) {
  if (effectId !== "multiband-compressor") return;
  const expected = schemaVersion >= 11 && stageVersion === 2
    ? MBC_V2_PARAMETER_IDS
    : schemaVersion >= 10
    ? new Set([
      "peak_maximize", "mix", "low_harmonic_mode", "mid_harmonic_mode",
      "high_harmonic_mode",
    ])
    : schemaVersion >= 9
    ? new Set(["peak_maximize", "mix"])
    : schemaVersion >= 8
      ? new Set(["peak_maximize"])
      : new Set();
  const actual = new Set(parameters.map(({ id }) => id));
  if (actual.size !== parameters.length ||
      [...actual].some((id) => !expected.has(id)) ||
      (!allowPartial && actual.size !== expected.size) ||
      (!allowPartial && [...expected].some((id) => !actual.has(id)))) {
    throw new Error(`${label} MBC parameters do not match the native schema.`);
  }
  if (schemaVersion >= 11 && stageVersion !== 2) {
    throw new Error(`${label} native-v11 MBC stage requires effect version 2.`);
  }
  if (schemaVersion >= 11) {
    const values = new Map(parameters.map(({ id, value }) => [id, value]));
    const low = values.get("low_mid_crossover_hz");
    const high = values.get("mid_high_crossover_hz");
    if (typeof low === "number" && typeof high === "number" &&
        high < low + 10) {
      throw new Error(`${label} MBC crossovers must stay at least 10 Hz apart.`);
    }
  }
}

function validateNamAssetBinding(stage, assetsById, label, schemaVersion = 7) {
  if (!Array.isArray(stage.parameters) || stage.parameters.length < 1 ||
      stage.parameters.length > Object.keys(NAM_NEUTRAL_PARAMETERS).length + 5 ||
      (stage.effect_version !== 1 && stage.effect_version !== 2) ||
      (stage.effect_version === 2 && schemaVersion < 10)) {
    throw new Error(`${label} NAM settings are invalid.`);
  }
  const seen = new Set();
  let asset = null;
  let modelQuality = null;
  let modelQualitySha256 = null;
  for (const parameter of stage.parameters) {
    requireExactKeys(parameter, ["id", "type", "value"], `${label} NAM parameter`);
    if (typeof parameter.id !== "string" || !ID_PATTERN.test(parameter.id) ||
        seen.has(parameter.id)) {
      throw new Error(`${label} NAM settings are invalid.`);
    }
    seen.add(parameter.id);
    if (parameter.id === "model") {
      if (parameter.type !== "asset" || typeof parameter.value !== "string") {
        throw new Error(`${label} NAM model reference is invalid.`);
      }
      asset = assetsById.get(parameter.value) ?? null;
      if (!asset) throw new Error(`${label} NAM model reference is undeclared.`);
      continue;
    }
    if (parameter.id === "input_compensation_db") {
      if (parameter.type !== "number") {
        throw new Error(`${label} NAM input compensation is invalid.`);
      }
      requireFinite(parameter.value, -24, 24,
        `${label} NAM input compensation`);
      continue;
    }
    if (parameter.id === "tone_tilt_gain_db") {
      if (schemaVersion < 7 || parameter.type !== "number") {
        throw new Error(`${label} per-NAM Tone Tilt requires schema v7.`);
      }
      requireFinite(parameter.value, -6, 6,
        `${label} per-NAM Tone Tilt`);
      continue;
    }
    if (parameter.id === "model_quality") {
      if (stage.effect_version !== 2 || parameter.type !== "choice" ||
          !["full", "lite"].includes(parameter.value)) {
        throw new Error(`${label} NAM model quality requires stage version 2.`);
      }
      modelQuality = parameter.value;
      continue;
    }
    if (parameter.id === "model_quality_sha256") {
      if (stage.effect_version !== 2 || parameter.type !== "string" ||
          typeof parameter.value !== "string" ||
          !/^[0-9a-f]{64}$/.test(parameter.value)) {
        throw new Error(`${label} NAM quality identity requires stage version 2.`);
      }
      modelQualitySha256 = parameter.value;
      continue;
    }
    validateNamPostProcessingParameter(parameter, label, schemaVersion);
  }
  if (!asset) throw new Error(`${label} NAM stage has no declared model reference.`);
  if (stage.effect_version === 1 &&
      (modelQuality !== null || modelQualitySha256 !== null)) {
    throw new Error(`${label} NAM quality preferences require stage version 2.`);
  }
  if (stage.effect_version === 2 &&
      (modelQuality === null || modelQualitySha256 !== asset.sha256)) {
    throw new Error(`${label} NAM quality must bind to the exact model asset.`);
  }
  return asset;
}

function validateNamSceneParameters(parameters, label, schemaVersion = 7) {
  if (!Array.isArray(parameters) || parameters.length > 64) {
    throw new Error(`${label} NAM parameters are invalid.`);
  }
  const seen = new Set();
  for (const parameter of parameters) {
    requireExactKeys(parameter, ["id", "type", "value"], `${label} NAM parameter`);
    const isPostProcessing =
      Object.hasOwn(NAM_NEUTRAL_PARAMETERS, parameter.id) &&
      parameter.id !== "input_compensation_db";
    if (!NAM_SCENE_PARAMETER_IDS.has(parameter.id) || seen.has(parameter.id)) {
      throw new Error(`${label} has an unsupported NAM scene parameter.`);
    }
    seen.add(parameter.id);
    if (isPostProcessing) {
      validateNamPostProcessingParameter(parameter, label, schemaVersion);
    } else if (parameter.type !== "number") {
      throw new Error(`${label} has an unsupported NAM scene parameter.`);
    } else if (parameter.id === "input_compensation_db") {
      requireFinite(parameter.value, -24, 24,
        `${label} NAM input compensation`);
    } else {
      if (schemaVersion < 7) {
        throw new Error(`${label} per-NAM Tone Tilt requires schema v7.`);
      }
      requireFinite(parameter.value, -6, 6,
        `${label} per-NAM Tone Tilt`);
    }
  }
  return [];
}

function validatePresetAsset(asset, kind) {
  requireExactKeys(asset, ["id", "kind", "path", "sha256", "provenance"], "NAM asset");
  if (typeof asset.id !== "string" || !ID_PATTERN.test(asset.id) ||
      asset.kind !== kind || typeof asset.path !== "string" ||
      asset.path.length < 1 || asset.path.length > 240 ||
      !/^[A-Za-z0-9._/-]+$/.test(asset.path) || asset.path.startsWith("/") ||
      asset.path.includes("//") || asset.path.split("/").some((part) =>
        !part || part === "." || part === ".." ||
        /^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?$/i.test(part)) ||
      typeof asset.sha256 !== "string" || !/^[0-9a-f]{64}$/.test(asset.sha256)) {
    throw new Error("NAM asset metadata is invalid.");
  }
  requireExactKeys(asset.provenance, ["origin", "license", "attribution"], "NAM provenance");
  for (const value of Object.values(asset.provenance)) {
    if (typeof value !== "string" || value.trim().length === 0 || value.length > 512) {
      throw new Error("NAM provenance is invalid.");
    }
  }
  return asset;
}

function normalizeSummary(value) {
  requireRecord(value, "Preset summary");
  const required = ["source_schema_version", "routing", "tempo", "quality", "stages", "scenes", "omitted_parameter_count"];
  const optional = ["output_dsp"];
  const allowed = new Set([...required, ...optional]);
  if (Object.keys(value).some((key) => !allowed.has(key)) ||
      required.some((key) => !Object.hasOwn(value, key)) ||
      ![2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13].includes(value.source_schema_version)) {
    throw new Error("Preset summary version is unsupported.");
  }

  requireExactKeys(value.routing, ["mode", "input_layout", "output_layout"], "Preset routing");
  if (value.routing.mode !== "serial" || !["mono", "stereo"].includes(value.routing.input_layout) ||
      !["mono", "stereo"].includes(value.routing.output_layout)) {
    throw new Error("Preset routing is unsupported.");
  }
  requireExactKeys(value.tempo, ["bpm", "sync"], "Preset tempo");
  if (typeof value.tempo.sync !== "boolean") throw new Error("Preset tempo is invalid.");
  const tempo = { bpm: requireFinite(value.tempo.bpm, 20, 300, "Preset tempo"), sync: value.tempo.sync };
  requireExactKeys(value.quality, ["profile", "oversampling"], "Preset quality");
  if (!["low_latency", "balanced", "high_quality"].includes(value.quality.profile) ||
      ![1, 2, 4, 8].includes(value.quality.oversampling)) {
    throw new Error("Preset quality is unsupported.");
  }
  if (!Array.isArray(value.stages) || value.stages.length > PRESET_STAGE_LIMIT ||
      !Array.isArray(value.scenes) || value.scenes.length > 16 ||
      !Number.isInteger(value.omitted_parameter_count) ||
      value.omitted_parameter_count < 0 || value.omitted_parameter_count > 4096) {
    throw new Error("Preset summary exceeds its limits.");
  }
  if (value.source_schema_version >= 3 && !Object.hasOwn(value, "output_dsp")) {
    throw new Error("Preset summary is missing output DSP settings.");
  }
  if (value.source_schema_version === 2 && Object.hasOwn(value, "output_dsp")) {
    throw new Error("Preset summary has unsupported output DSP settings.");
  }

  const budget = { remaining: MAX_SUMMARY_PARAMETERS, omitted: 0 };
  const stageSlots = new Map();
  const stages = value.stages.map((stage, index) => {
    const hasModelAsset = Object.hasOwn(stage, "has_model_asset");
    const hasModelAssetSlot = Object.hasOwn(stage, "model_asset_slot");
    const hasModelQuality = Object.hasOwn(stage, "model_quality");
    requireExactKeys(stage, [
      "slot", "effect_id", "effect_version", "enabled", "parameters",
      ...(hasModelAsset ? ["has_model_asset"] : []),
      ...(hasModelAssetSlot ? ["model_asset_slot"] : []),
      ...(hasModelQuality ? ["model_quality"] : []),
    ], `Preset stage ${index + 1}`);
    if (stage.slot !== index || !Object.hasOwn(EFFECT_PARAMETERS, stage.effect_id) ||
        (stage.effect_id === "nam-amp"
          ? (stage.effect_version !== 1 && stage.effect_version !== 2) ||
            (stage.effect_version === 2 && value.source_schema_version < 10) ||
            (stage.effect_version === 2
              ? !hasModelQuality || !["full", "lite"].includes(stage.model_quality)
              : hasModelQuality)
          : stage.effect_id === "delay"
            ? ![1, 2].includes(stage.effect_version) || hasModelQuality
          : stage.effect_id === "multiband-compressor"
            ? stage.effect_version !==
              (value.source_schema_version >= 11 ? 2 : 1) || hasModelQuality
          : stage.effect_id === "three-band-drive"
            ? (stage.effect_version !== 1 &&
               !(stage.effect_version === 2 &&
                 value.source_schema_version >= 11)) || hasModelQuality
          : stage.effect_id === "mono-guitar-synth"
            ? (stage.effect_version !== 1 && stage.effect_version !== 2 &&
               !(stage.effect_version === 3 &&
                 value.source_schema_version >= 13)) ||
              value.source_schema_version < 11 ||
              hasModelQuality
          : stage.effect_id === "bass-attack-softener"
            ? stage.effect_version !== 1 || value.source_schema_version < 11 ||
              hasModelQuality
          : stage.effect_id === "pick-burst"
            ? stage.effect_version !== 1 || value.source_schema_version < 12 ||
              hasModelQuality
          : stage.effect_id === "poly-pitch"
            ? stage.effect_version !== 1 || value.source_schema_version < 13 ||
              hasModelQuality
          : stage.effect_version !== 1 || hasModelQuality) ||
        typeof stage.enabled !== "boolean" ||
        stageSlots.has(stage.slot) ||
        (stage.effect_id === "nam-amp"
          ? hasModelAssetSlot && (!Number.isInteger(stage.model_asset_slot) ||
            stage.model_asset_slot < 0 || stage.model_asset_slot >= MAX_NAM_ASSETS)
          : hasModelAssetSlot) ||
        (stage.effect_id === "nam-amp"
          ? stage.has_model_asset !== true
          : hasModelAsset)) {
      throw new Error("Preset stage summary is unsupported.");
    }
    stageSlots.set(stage.slot, stage.effect_id);
    validateMbcParameterShape(
      stage.effect_id, stage.parameters, value.source_schema_version,
      `Stage ${index + 1}`, value.omitted_parameter_count > 0,
      stage.effect_version,
    );
    validateMonoGuitarSynthParameters(
      stage.effect_id, stage.parameters, value.source_schema_version,
      `Stage ${index + 1}`, value.omitted_parameter_count > 0,
      stage.effect_version,
    );
    validateBassAttackSoftenerParameters(
      stage.effect_id, stage.parameters, value.source_schema_version,
      `Stage ${index + 1}`, value.omitted_parameter_count > 0,
      stage.effect_version,
    );
    validatePickBurstParameters(
      stage.effect_id, stage.parameters, value.source_schema_version,
      `Stage ${index + 1}`, value.omitted_parameter_count > 0,
      stage.effect_version,
    );
    validatePolyPitchParameters(
      stage.effect_id, stage.parameters, value.source_schema_version,
      `Stage ${index + 1}`, value.omitted_parameter_count > 0,
      stage.effect_version,
    );
    const normalized = {
      slot: index,
      effect_id: stage.effect_id,
      effect_version: stage.effect_version,
      enabled: stage.enabled,
      parameters: copyParameters(
        stage.effect_id, stage.parameters, budget, `Stage ${index + 1}`,
        value.source_schema_version, value.omitted_parameter_count > 0,
        stage.effect_version,
      ),
    };
    if (stage.effect_id === "nam-amp") normalized.has_model_asset = true;
    if (hasModelAssetSlot) normalized.model_asset_slot = stage.model_asset_slot;
    if (stage.effect_id === "nam-amp" && stage.effect_version === 2) {
      normalized.model_quality = stage.model_quality;
    }
    return normalized;
  });

  const namStages = stages.filter((stage) => stage.effect_id === "nam-amp");
  if (namStages.length > MAX_NAM_STAGES ||
      (namStages.length > 0 &&
        namStages[0].slot !== stages.length - namStages.length)) {
    throw new Error("Preset summary NAM stages must be limited to two trailing stages.");
  }
  if (namStages.length === 1 &&
      Object.hasOwn(namStages[0], "model_asset_slot") &&
      namStages[0].model_asset_slot !== 0) {
    throw new Error("Preset summary NAM asset slot is unsupported.");
  }
  if (namStages.length === 2) {
    const assetSlots = namStages.map((stage) => stage.model_asset_slot);
    const uniqueAssetSlots = [...new Set(assetSlots)].sort((left, right) => left - right);
    if (assetSlots[0] !== 0 ||
        (assetSlots[1] !== 0 && assetSlots[1] !== 1) ||
        assetSlots.some((slot) => !Number.isInteger(slot)) ||
        uniqueAssetSlots.length < 1 || uniqueAssetSlots.length > MAX_NAM_ASSETS ||
        uniqueAssetSlots.some((slot, index) => slot !== index)) {
      throw new Error("Preset summary NAM asset slots are unsupported.");
    }
  }

  const scenes = value.scenes.map((scene, index) => {
    const hasOutputDsp = Object.hasOwn(scene, "output_dsp");
    requireExactKeys(scene, hasOutputDsp ? ["slot", "overrides", "output_dsp"] : ["slot", "overrides"], `Preset scene ${index + 1}`);
    if (scene.slot !== index || !Array.isArray(scene.overrides) || scene.overrides.length > PRESET_STAGE_LIMIT ||
        (value.source_schema_version === 2 && hasOutputDsp)) {
      throw new Error("Preset scene summary is unsupported.");
    }
    const seenSlots = new Set();
    const overrides = scene.overrides.map((override) => {
      const hasEnabled = Object.hasOwn(override, "enabled");
      requireExactKeys(override, hasEnabled
        ? ["stage_slot", "enabled", "parameters"]
        : ["stage_slot", "parameters"], "Preset scene override");
      if (!Number.isInteger(override.stage_slot) || !stageSlots.has(override.stage_slot) ||
          seenSlots.has(override.stage_slot) ||
          (hasEnabled && typeof override.enabled !== "boolean")) {
        throw new Error("Preset scene override is unsupported.");
      }
      seenSlots.add(override.stage_slot);
      const effectId = stageSlots.get(override.stage_slot);
      const copied = {
        stage_slot: override.stage_slot,
        parameters: copyParameters(
          effectId, override.parameters, budget,
          "Scene override", value.source_schema_version,
          effectId === "three-band-drive" || effectId === "mono-guitar-synth" ||
            effectId === "bass-attack-softener" || effectId === "pick-burst" ||
            effectId === "poly-pitch",
          stages[override.stage_slot].effect_version,
        ),
      };
      if (effectId === "three-band-drive") {
        const mergedParameters = new Map(
          stages[override.stage_slot].parameters.map((parameter) =>
            [parameter.id, parameter]),
        );
        for (const parameter of copied.parameters) {
          mergedParameters.set(parameter.id, parameter);
        }
        validateThreeBandDriveParameters(
          effectId, [...mergedParameters.values()],
          value.source_schema_version, "Scene override merged stage",
          value.omitted_parameter_count > 0,
          stages[override.stage_slot].effect_version,
        );
      } else if (effectId === "mono-guitar-synth") {
        const mergedParameters = new Map(
          stages[override.stage_slot].parameters.map((parameter) =>
            [parameter.id, parameter]),
        );
        for (const parameter of copied.parameters) {
          mergedParameters.set(parameter.id, parameter);
        }
        validateMonoGuitarSynthParameters(
          effectId, [...mergedParameters.values()],
          value.source_schema_version, "Scene override merged stage",
          value.omitted_parameter_count > 0,
          stages[override.stage_slot].effect_version,
        );
      } else if (effectId === "bass-attack-softener") {
        const mergedParameters = new Map(
          stages[override.stage_slot].parameters.map((parameter) =>
            [parameter.id, parameter]),
        );
        for (const parameter of copied.parameters) {
          mergedParameters.set(parameter.id, parameter);
        }
        validateBassAttackSoftenerParameters(
          effectId, [...mergedParameters.values()], value.source_schema_version,
          "Scene override merged stage", value.omitted_parameter_count > 0,
          stages[override.stage_slot].effect_version,
        );
      } else if (effectId === "pick-burst") {
        const mergedParameters = new Map(
          stages[override.stage_slot].parameters.map((parameter) =>
            [parameter.id, parameter]),
        );
        for (const parameter of copied.parameters) {
          mergedParameters.set(parameter.id, parameter);
        }
        validatePickBurstParameters(
          effectId, [...mergedParameters.values()], value.source_schema_version,
          "Scene override merged stage", value.omitted_parameter_count > 0,
          stages[override.stage_slot].effect_version,
        );
      } else if (effectId === "poly-pitch") {
        const mergedParameters = new Map(
          stages[override.stage_slot].parameters.map((parameter) =>
            [parameter.id, parameter]),
        );
        for (const parameter of copied.parameters) {
          mergedParameters.set(parameter.id, parameter);
        }
        validatePolyPitchParameters(
          effectId, [...mergedParameters.values()], value.source_schema_version,
          "Scene override merged stage", value.omitted_parameter_count > 0,
          stages[override.stage_slot].effect_version,
        );
      }
      if (hasEnabled) copied.enabled = override.enabled;
      if (!hasEnabled && copied.parameters.length === 0) {
        throw new Error("Preset scene override is empty.");
      }
      return copied;
    });
    const result = { slot: index, overrides };
    if (hasOutputDsp) {
      if (value.source_schema_version === 2) {
        throw new Error("Preset scene summary has unsupported output DSP settings.");
      }
      result.output_dsp = copyOutputDsp(
        scene.output_dsp, `Scene ${index + 1}`,
        value.source_schema_version === 3,
        value.source_schema_version >= 5,
        value.source_schema_version >= 6,
      );
    }
    return result;
  });

  const summary = {
    source_schema_version: value.source_schema_version,
    routing: { ...value.routing },
    tempo,
    quality: { ...value.quality },
    stages,
    scenes,
    omitted_parameter_count: value.omitted_parameter_count + budget.omitted,
  };
  if (Object.hasOwn(value, "output_dsp")) {
    summary.output_dsp = copyOutputDsp(
      value.output_dsp, "Preset", value.source_schema_version === 3,
      value.source_schema_version >= 5,
      value.source_schema_version >= 6,
    );
  }
  if (new TextEncoder().encode(JSON.stringify(summary)).byteLength > MAX_SUMMARY_BYTES) {
    throw new Error("Preset summary exceeds its local size limit.");
  }
  return summary;
}

export function buildBrowserPresetDiagnosticSummary(documentValue) {
  requireRecord(documentValue, "Native preset");
  if (documentValue.format !== "multifx.preset" ||
      ![2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13].includes(documentValue.schema_version) ||
      !Array.isArray(documentValue.stages) || !Array.isArray(documentValue.scenes) ||
      !Array.isArray(documentValue.assets) || documentValue.assets.length > MAX_NAM_ASSETS + 1 ||
      !Array.isArray(documentValue.controllers)) {
    throw new Error("Only validated browser-supported native v2-v13 presets can be summarized.");
  }
  validateBrowserPresetControllerAssignments(documentValue);
  // Resolve stable source IDs for scene overrides, but only expose redacted
  // stage slots in the diagnostic summary.
  const stageIds = new Set();
  const namStages = [];
  const stageSlots = new Map();
  documentValue.stages.forEach((stage, index) => {
    if (!isRecord(stage) || typeof stage.id !== "string" ||
        !ID_PATTERN.test(stage.id) || stageIds.has(stage.id)) {
      throw new Error("Preset stage IDs must be valid and unique.");
    }
    stageIds.add(stage.id);
    stageSlots.set(stage.id, index);
    if (stage.effect_id === "nam-amp") namStages.push({ stage, index });
  });
  if (namStages.length > MAX_NAM_STAGES ||
      (namStages.length > 0 && namStages[0].index !==
        documentValue.stages.length - namStages.length)) {
    throw new Error("Only up to two trailing NAM stages can be summarized.");
  }
  const assetsById = new Map();
  for (const asset of documentValue.assets) {
    if (asset?.kind === "impulse_response") {
      validatePresetAsset(asset, "impulse_response");
      if (asset.id !== "asset.convolution" || !documentValue.stages.some(s => s.effect_id === "convolution-reverb") ||
          documentValue.assets.filter(a => a?.id === asset.id).length !== 1)
        throw new Error("Invalid convolution response binding.");
      continue;
    }
    const validated = validatePresetAsset(asset, "nam_model");
    if (assetsById.has(validated.id)) {
      throw new Error("NAM asset IDs must be unique.");
    }
    assetsById.set(validated.id, validated);
  }
  const usedNamAssets = new Set();
  const namAssetSlots = new Map();
  for (const { stage, index } of namStages) {
    const asset = validateNamAssetBinding(
      stage, assetsById, `NAM stage ${index + 1}`, documentValue.schema_version,
    );
    usedNamAssets.add(asset.id);
    if (!namAssetSlots.has(asset.id)) {
      namAssetSlots.set(asset.id, namAssetSlots.size);
    }
  }
  if (usedNamAssets.size !== assetsById.size ||
      (namStages.length === 0 && assetsById.size !== 0)) {
    throw new Error("Every declared NAM asset must be referenced by a trailing NAM stage.");
  }
  const budget = { remaining: MAX_SUMMARY_PARAMETERS, omitted: 0 };
  const summary = {
    source_schema_version: documentValue.schema_version,
    routing: documentValue.routing,
    tempo: documentValue.tempo,
    quality: documentValue.quality,
    stages: documentValue.stages.map((stage, index) => {
      checkNumericStage(stage);
      validateMbcParameterShape(
        stage.effect_id, stage.parameters, documentValue.schema_version,
        `Stage ${index + 1}`, false, stage.effect_version,
      );
      validateThreeBandDriveParameters(
        stage.effect_id, stage.parameters, documentValue.schema_version,
        `Stage ${index + 1}`, false, stage.effect_version,
      );
      validateMonoGuitarSynthParameters(
        stage.effect_id, stage.parameters, documentValue.schema_version,
        `Stage ${index + 1}`, false, stage.effect_version,
      );
      validateBassAttackSoftenerParameters(
        stage.effect_id, stage.parameters, documentValue.schema_version,
        `Stage ${index + 1}`, false, stage.effect_version,
      );
      validatePickBurstParameters(
        stage.effect_id, stage.parameters, documentValue.schema_version,
        `Stage ${index + 1}`, false, stage.effect_version,
      );
      validatePolyPitchParameters(
        stage.effect_id, stage.parameters, documentValue.schema_version,
        `Stage ${index + 1}`, false, stage.effect_version,
      );
      const summary = {
        slot: index,
        effect_id: stage.effect_id,
        effect_version: stage.effect_version,
        enabled: stage.enabled,
        parameters: stage.effect_id === "nam-amp"
          ? [] : copyParameters(
            stage.effect_id, stage.parameters, budget, `Stage ${index + 1}`,
            documentValue.schema_version,
            stage.effect_id === "three-band-drive" ||
              stage.effect_id === "mono-guitar-synth" ||
              stage.effect_id === "bass-attack-softener" ||
              stage.effect_id === "pick-burst",
            stage.effect_version,
          ),
      };
      if (stage.effect_id === "nam-amp") summary.has_model_asset = true;
      if (stage.effect_id === "nam-amp" && namStages.length === 2) {
        summary.model_asset_slot = namAssetSlots.get(
          stage.parameters.find((parameter) => parameter.id === "model").value,
        );
      }
      if (stage.effect_id === "nam-amp" && stage.effect_version === 2) {
        const quality = stage.parameters.find((parameter) =>
          parameter.id === "model_quality");
        summary.model_quality = quality?.value;
      }
      return summary;
    }),
    scenes: documentValue.scenes.map((scene, index) => {
      const result = {
        slot: index,
        overrides: scene.overrides.map((override) => {
          if (!stageSlots.has(override.stage_id)) throw new Error("Preset scene references an unsupported stage.");
          const effectId = documentValue.stages[
            stageSlots.get(override.stage_id)
          ].effect_id;
          const parameters = effectId === "nam-amp"
            ? validateNamSceneParameters(
              override.parameters, `Scene ${index + 1} NAM override`,
              documentValue.schema_version,
            )
            : copyParameters(
              effectId,
              override.parameters,
              budget,
              `Scene ${index + 1} override`,
              documentValue.schema_version,
              effectId === "three-band-drive" ||
                effectId === "mono-guitar-synth" ||
                effectId === "bass-attack-softener" ||
              effectId === "pick-burst" || effectId === "poly-pitch",
              documentValue.stages[
                stageSlots.get(override.stage_id)
              ].effect_version,
            );
          validateMbcParameterShape(
            effectId, override.parameters, documentValue.schema_version,
            `Scene ${index + 1} override`, documentValue.schema_version >= 10,
            documentValue.stages[
              stageSlots.get(override.stage_id)
            ].effect_version,
          );
          validatePickBurstParameters(
            effectId, override.parameters, documentValue.schema_version,
            `Scene ${index + 1} override`, true,
            documentValue.stages[stageSlots.get(override.stage_id)].effect_version,
          );
          validatePolyPitchParameters(
            effectId, override.parameters, documentValue.schema_version,
            `Scene ${index + 1} override`, true,
            documentValue.stages[stageSlots.get(override.stage_id)].effect_version,
          );
          checkNumericStage(documentValue.stages[stageSlots.get(override.stage_id)], override.parameters);
          const copied = {
            stage_slot: stageSlots.get(override.stage_id),
            parameters,
          };
      if (effectId === "three-band-drive") {
        const baseStage = documentValue.stages[copied.stage_slot];
        const mergedParameters = new Map(baseStage.parameters.map((parameter) =>
          [parameter.id, parameter]));
        for (const parameter of override.parameters) {
          mergedParameters.set(parameter.id, parameter);
        }
        validateThreeBandDriveParameters(
          effectId, [...mergedParameters.values()],
          documentValue.schema_version,
          `Scene ${index + 1} merged stage`,
          false, baseStage.effect_version,
        );
      } else if (effectId === "mono-guitar-synth") {
        const baseStage = documentValue.stages[copied.stage_slot];
        const mergedParameters = new Map(baseStage.parameters.map((parameter) =>
          [parameter.id, parameter]));
        for (const parameter of override.parameters) {
          mergedParameters.set(parameter.id, parameter);
        }
        validateMonoGuitarSynthParameters(
          effectId, [...mergedParameters.values()],
          documentValue.schema_version,
          `Scene ${index + 1} merged stage`, false, baseStage.effect_version,
        );
      } else if (effectId === "bass-attack-softener") {
        const baseStage = documentValue.stages[copied.stage_slot];
        const mergedParameters = new Map(baseStage.parameters.map((parameter) =>
          [parameter.id, parameter]));
        for (const parameter of override.parameters) {
          mergedParameters.set(parameter.id, parameter);
        }
        validateBassAttackSoftenerParameters(
          effectId, [...mergedParameters.values()], documentValue.schema_version,
          `Scene ${index + 1} merged stage`, false, baseStage.effect_version,
        );
      } else if (effectId === "pick-burst") {
        const baseStage = documentValue.stages[copied.stage_slot];
        const mergedParameters = new Map(baseStage.parameters.map((parameter) =>
          [parameter.id, parameter]));
        for (const parameter of override.parameters) {
          mergedParameters.set(parameter.id, parameter);
        }
        validatePickBurstParameters(
          effectId, [...mergedParameters.values()], documentValue.schema_version,
          `Scene ${index + 1} merged stage`, false, baseStage.effect_version,
        );
      } else if (effectId === "poly-pitch") {
        const baseStage = documentValue.stages[copied.stage_slot];
        const mergedParameters = new Map(baseStage.parameters.map((parameter) =>
          [parameter.id, parameter]));
        for (const parameter of override.parameters) {
          mergedParameters.set(parameter.id, parameter);
        }
        validatePolyPitchParameters(
          effectId, [...mergedParameters.values()], documentValue.schema_version,
          `Scene ${index + 1} merged stage`, false, baseStage.effect_version,
        );
      }
          if (Object.hasOwn(override, "enabled")) copied.enabled = override.enabled;
          return copied;
        }),
      };
      if (Object.hasOwn(scene, "output_dsp")) result.output_dsp = scene.output_dsp;
      return result;
    }),
    omitted_parameter_count: budget.omitted,
  };
  if (documentValue.schema_version >= 3) summary.output_dsp = documentValue.output_dsp;
  return normalizeSummary(summary);
}

export function publishBrowserPresetDiagnosticSummary(documentValue, target = window) {
  const summary = buildBrowserPresetDiagnosticSummary(documentValue);
  target.dispatchEvent(new CustomEvent(PRESET_DIAGNOSTIC_EVENT, { detail: { summary } }));
  return summary;
}

export function sanitizeBrowserPresetDiagnosticSummary(summary) {
  return normalizeSummary(summary);
}
