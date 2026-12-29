import { presetPass, PRESET_STAGE_LIMIT, NUMERIC_SCHEMAS, checkNumericStage, BROWSER_PRESET_EFFECT_INDEX as BROWSER_EFFECT_ORDER } from "./preset_process_order.mjs";
import { createLocaleCatalog } from "./localization.mjs";
import { validateBrowserPresetControllerAssignments } from "./preset_edit_snapshot.mjs";
import {
  LIVE_LOCALE_CHANGE_EVENT,
  refreshLocalizedStatuses,
  setLocalizedStatus,
} from "./live_localization.mjs";

const SHARE_FORMAT = "multifx.preset-share";
const SHARE_SCHEMA_VERSION = 1;
const MAX_SHARE_BYTES = 1024 * 1024;
const PRESET_LOADED_EVENT = "multifx-browser-preset-loaded";

const MONO_GUITAR_SYNTH_PARAMETER_SCHEMA = Object.freeze({
  waveform: { type: "choice", choices: [
    "sine", "triangle", "sawtooth", "square", "pwm",
  ] },
  mix: { type: "number", minimum: 0, maximum: 1 },
  level: { type: "number", minimum: 0, maximum: 2 },
  gate_threshold_db: { type: "number", minimum: -90, maximum: 0 },
  attack_ms: { type: "number", minimum: 0, maximum: 2000 },
  release_ms: { type: "number", minimum: 0, maximum: 5000 },
  portamento_ms: { type: "number", minimum: 0, maximum: 250 },
  arpeggiator_enabled: { type: "boolean" },
  arpeggiator_steps: { type: "number", minimum: 1, maximum: 16, integer: true },
  arpeggiator_division: { type: "choice", choices: [
    "free", "whole", "half", "dotted-half", "quarter", "dotted-quarter",
    "quarter-triplet", "eighth", "dotted-eighth", "eighth-triplet",
    "sixteenth", "dotted-sixteenth", "sixteenth-triplet", "thirty-second",
  ] },
  arpeggiator_tempo_bpm: { type: "number", minimum: 30, maximum: 300 },
  arpeggiator_gate_percent: { type: "number", minimum: 5, maximum: 100 },
  arpeggiator_release_ms: { type: "number", minimum: 1, maximum: 100 },
  arpeggiator_free_step_ms: { type: "number", minimum: 10, maximum: 2000 },
  ...Object.fromEntries(Array.from({ length: 16 }, (_, index) => [
    `arp_step_${index + 1}_semitones`, {
      type: "number", minimum: -24, maximum: 24, integer: true,
    },
  ])),
});
const MONO_GUITAR_SYNTH_V2_PARAMETER_SCHEMA = Object.freeze({
  ...MONO_GUITAR_SYNTH_PARAMETER_SCHEMA,
  waveform: { type: "choice", choices: [
    ...MONO_GUITAR_SYNTH_PARAMETER_SCHEMA.waveform.choices, "organ", "fm-keys", "fm-bass", "fm-bell",
  ] },
});
const MONO_GUITAR_SYNTH_V3_PARAMETER_SCHEMA = Object.freeze({
  ...MONO_GUITAR_SYNTH_V2_PARAMETER_SCHEMA,
  waveform: { type: "choice", choices: [
    ...MONO_GUITAR_SYNTH_V2_PARAMETER_SCHEMA.waveform.choices,
    "fm-four-operator",
  ] },
  fm_algorithm: { type: "choice", choices: Array.from(
    { length: 12 }, (_, index) => `routing-${index + 1}`,
  ) },
  fm_index: { type: "number", minimum: 0, maximum: 4 },
  ...Object.fromEntries(Array.from({ length: 4 }, (_, index) => {
    const operator = index + 1;
    return [
      [`fm_op${operator}_ratio`, { type: "number", minimum: 0.25, maximum: 8 }],
      [`fm_op${operator}_level`, { type: "number", minimum: 0, maximum: 1 }],
      [`fm_op${operator}_feedback`, { type: "number", minimum: 0, maximum: 0.75 }],
    ];
  }).flat()),
});
const BASS_ATTACK_SOFTENER_PARAMETER_SCHEMA = Object.freeze({
  sensitivity: { type: "number", minimum: 0.25, maximum: 4 },
  softening: { type: "number", minimum: 0, maximum: 1 },
  tone_hz: { type: "number", minimum: 800, maximum: 18000 },
  mix: { type: "number", minimum: 0, maximum: 1 },
  level_db: { type: "number", minimum: -24, maximum: 12 },
  smoothing_ms: { type: "number", minimum: 0, maximum: 100 },
});
const PICK_BURST_PARAMETER_SCHEMA = Object.freeze({
  threshold_db: { type: "number", minimum: -48, maximum: -6 },
  decay_ms: { type: "number", minimum: 80, maximum: 1200 },
  power: { type: "number", minimum: 0, maximum: 1 },
  tone_hz: { type: "number", minimum: 300, maximum: 12000 },
  mix: { type: "number", minimum: 0, maximum: 1 },
  level_db: { type: "number", minimum: -24, maximum: 12 },
});

function validateMonoGuitarSynthParameters(
  parameters, label, partial = false, stageVersion = 1,
) {
  if (stageVersion !== 1 && stageVersion !== 2 && stageVersion !== 3) {
    throw new Error(`${label} has an unsupported Mono Guitar Synth version.`);
  }
  const schemas = stageVersion === 3
    ? MONO_GUITAR_SYNTH_V3_PARAMETER_SCHEMA
    : stageVersion === 2
      ? MONO_GUITAR_SYNTH_V2_PARAMETER_SCHEMA
      : MONO_GUITAR_SYNTH_PARAMETER_SCHEMA;
  if (!Array.isArray(parameters) ||
      (!partial && parameters.length !== Object.keys(schemas).length)) {
    throw new Error(`${label} Mono Guitar Synth v${stageVersion} requires all ${Object.keys(schemas).length} controls.`);
  }
  requireParameterList(parameters, label, true);
  for (const parameter of parameters) {
    const schema = schemas[parameter.id];
    if (!schema || parameter.type !== schema.type) {
      throw new Error(`${label} contains an unsupported Mono Guitar Synth control.`);
    }
    if (schema.type === "choice") {
      if (!schema.choices.includes(parameter.value)) {
        throw new Error(`${label} contains an unsupported Mono Guitar Synth choice.`);
      }
    } else if (schema.type === "number" &&
        (parameter.value < schema.minimum || parameter.value > schema.maximum ||
         (schema.integer && !Number.isInteger(parameter.value)))) {
      throw new Error(`${label} contains an out-of-range Mono Guitar Synth control.`);
    }
  }
  if (!partial && Object.keys(schemas).some((id) =>
    !parameters.some((parameter) => parameter.id === id))) {
    throw new Error(`${label} Mono Guitar Synth v${stageVersion} is missing a control.`);
  }
}

function validateBassAttackSoftenerParameters(parameters, label, partial = false) {
  if (!Array.isArray(parameters) ||
      (!partial && parameters.length !== 6)) {
    throw new Error(`${label} Bass Attack Softener v1 requires all six controls.`);
  }
  requireParameterList(parameters, label, true);
  for (const parameter of parameters) {
    const schema = BASS_ATTACK_SOFTENER_PARAMETER_SCHEMA[parameter.id];
    if (!schema || parameter.type !== schema.type ||
        typeof parameter.value !== "number" || !Number.isFinite(parameter.value) ||
        parameter.value < schema.minimum || parameter.value > schema.maximum) {
      throw new Error(`${label} contains an invalid Bass Attack Softener control.`);
    }
  }
  if (!partial && Object.keys(BASS_ATTACK_SOFTENER_PARAMETER_SCHEMA).some((id) =>
    !parameters.some((parameter) => parameter.id === id))) {
    throw new Error(`${label} Bass Attack Softener v1 is missing a control.`);
  }
}

function validatePickBurstParameters(parameters, label, partial = false) {
  if (!Array.isArray(parameters) || (!partial && parameters.length !== 6)) {
    throw new Error(`${label} Pick Burst v1 requires all six controls.`);
  }
  requireParameterList(parameters, label, true);
  for (const parameter of parameters) {
    const schema = PICK_BURST_PARAMETER_SCHEMA[parameter.id];
    if (!schema || parameter.type !== schema.type ||
        typeof parameter.value !== "number" || !Number.isFinite(parameter.value) ||
        parameter.value < schema.minimum || parameter.value > schema.maximum) {
      throw new Error(`${label} contains an invalid Pick Burst control.`);
    }
  }
  if (!partial && Object.keys(PICK_BURST_PARAMETER_SCHEMA).some((id) =>
    !parameters.some((parameter) => parameter.id === id))) {
    throw new Error(`${label} Pick Burst v1 is missing a control.`);
  }
}

function isRecord(value) {
  if (value === null || typeof value !== "object" || Array.isArray(value)) {
    return false;
  }
  const prototype = Object.getPrototypeOf(value);
  return prototype === Object.prototype || prototype === null;
}

function requireRecord(value, label) {
  if (!isRecord(value)) throw new Error(`${label} must be an object.`);
}

function requireExactKeys(value, keys, label) {
  requireRecord(value, label);
  const actual = Object.keys(value).sort();
  const expected = [...keys].sort();
  if (JSON.stringify(actual) !== JSON.stringify(expected)) {
    throw new Error(`${label} has missing or unsupported fields.`);
  }
}

function requireKeys(value, required, optional, label) {
  requireRecord(value, label);
  const allowed = new Set([...required, ...optional]);
  if (Object.keys(value).some((key) => !allowed.has(key)) ||
      required.some((key) => !Object.hasOwn(value, key))) {
    throw new Error(`${label} has missing or unsupported fields.`);
  }
}

function stableJson(value) {
  if (Array.isArray(value)) return `[${value.map(stableJson).join(",")}]`;
  if (!isRecord(value)) return JSON.stringify(value);
  return `{${Object.keys(value).sort().map((key) =>
    `${JSON.stringify(key)}:${stableJson(value[key])}`).join(",")}}`;
}

function requireId(value, label) {
  if (typeof value !== "string" || value.length < 1 || value.length > 64 ||
      !/^[A-Za-z0-9][A-Za-z0-9._:-]*$/.test(value)) {
    throw new Error(`${label} is invalid.`);
  }
}

function requireName(value, label) {
  if (typeof value !== "string" || value.trim().length === 0 ||
      value.length > 128) {
    throw new Error(`${label} is invalid.`);
  }
}

function requireParameterList(parameters, label, allowBoolean = false, effectId = "") {
  const limit = effectId === "multi-delay" ? 128
    : effectId === "plex-delay" ? Object.keys(NUMERIC_SCHEMAS["plex-delay"]).length : 64;
  if (!Array.isArray(parameters) || parameters.length > limit) {
    throw new Error(`${label} must contain at most ${limit} parameters.`);
  }
  const ids = new Set();
  for (const parameter of parameters) {
    requireExactKeys(parameter, ["id", "type", "value"], `${label} parameter`);
    requireId(parameter.id, `${label} parameter ID`);
    if (ids.has(parameter.id) ||
        !["number", "choice", ...(allowBoolean ? ["boolean"] : [])]
          .includes(parameter.type)) {
      throw new Error(`${label} contains an unsupported parameter.`);
    }
    if (parameter.type === "number" &&
        (typeof parameter.value !== "number" || !Number.isFinite(parameter.value))) {
      throw new Error(`${label} contains a non-finite numeric value.`);
    }
    if (parameter.type === "choice" &&
        (typeof parameter.value !== "string" || parameter.value.length > 128)) {
      throw new Error(`${label} contains an invalid choice value.`);
    }
    if (parameter.type === "boolean" && typeof parameter.value !== "boolean") {
      throw new Error(`${label} contains an invalid boolean value.`);
    }
    ids.add(parameter.id);
  }
}

const MBC_V2_PARAMETER_SCHEMA = Object.freeze({
  low_mid_crossover_hz: { type: "number", minimum: 50, maximum: 5000 },
  mid_high_crossover_hz: { type: "number", minimum: 100, maximum: 10000 },
  crossover_slope: { type: "choice", choices: ["12db-per-octave", "24db-per-octave"] },
  auto_attack_release: { type: "boolean" },
  low_threshold_db: { type: "number", minimum: -60, maximum: 0 },
  low_ratio: { type: "number", minimum: 1, maximum: 20 },
  low_knee_db: { type: "number", minimum: 0, maximum: 18 },
  low_attack_ms: { type: "number", minimum: 0.1, maximum: 200 },
  low_release_ms: { type: "number", minimum: 5, maximum: 2000 },
  low_level_db: { type: "number", minimum: -24, maximum: 24 },
  low_detector: { type: "choice", choices: ["rms", "peak"] },
  low_muted: { type: "boolean" },
  mid_threshold_db: { type: "number", minimum: -60, maximum: 0 },
  mid_ratio: { type: "number", minimum: 1, maximum: 20 },
  mid_knee_db: { type: "number", minimum: 0, maximum: 18 },
  mid_attack_ms: { type: "number", minimum: 0.1, maximum: 200 },
  mid_release_ms: { type: "number", minimum: 5, maximum: 2000 },
  mid_level_db: { type: "number", minimum: -24, maximum: 24 },
  mid_detector: { type: "choice", choices: ["rms", "peak"] },
  mid_muted: { type: "boolean" },
  high_threshold_db: { type: "number", minimum: -60, maximum: 0 },
  high_ratio: { type: "number", minimum: 1, maximum: 20 },
  high_knee_db: { type: "number", minimum: 0, maximum: 18 },
  high_attack_ms: { type: "number", minimum: 0.1, maximum: 200 },
  high_release_ms: { type: "number", minimum: 5, maximum: 2000 },
  high_level_db: { type: "number", minimum: -24, maximum: 24 },
  high_detector: { type: "choice", choices: ["rms", "peak"] },
  high_muted: { type: "boolean" },
  output_level_db: { type: "number", minimum: -24, maximum: 12 },
  balance_percent: { type: "number", minimum: -100, maximum: 100 },
  bypass_mode: { type: "choice", choices: ["thru", "mute"] },
  cross_band_link: { type: "number", minimum: 0, maximum: 1 },
  low_band_audio_high_pass: { type: "boolean" },
  peak_maximize: { type: "boolean" },
  mix: { type: "number", minimum: 0, maximum: 1 },
  low_harmonic_mode: { type: "choice", choices: ["clean", "dist2", "dist3"] },
  mid_harmonic_mode: { type: "choice", choices: ["clean", "dist2", "dist3"] },
  high_harmonic_mode: { type: "choice", choices: ["clean", "dist2", "dist3"] },
});

function validateMultibandParameters(
  parameters, schemaVersion, label, scene = false, baseParameters = null,
) {
  const modeIds = [
    "low_harmonic_mode", "mid_harmonic_mode", "high_harmonic_mode",
  ];
  const available = schemaVersion >= 11
    ? new Set(Object.keys(MBC_V2_PARAMETER_SCHEMA))
    : new Set([
      ...(schemaVersion >= 8 ? ["peak_maximize"] : []),
      ...(schemaVersion >= 9 ? ["mix"] : []),
      ...(schemaVersion >= 10 ? modeIds : []),
    ]);
  const ids = new Set(parameters.map(({ id }) => id));
  if (ids.size !== parameters.length || [...ids].some((id) => !available.has(id)) ||
      (!scene && ids.size !== available.size) ||
      (scene && schemaVersion < 10 && parameters.length > 0 &&
       ids.size !== available.size)) {
    throw new Error(`${label} Multiband Compressor parameters do not match the preset schema.`);
  }
  if (schemaVersion >= 11) {
    for (const parameter of parameters) {
      const field = MBC_V2_PARAMETER_SCHEMA[parameter.id];
      if (parameter.type !== field.type ||
          (field.type === "boolean" && typeof parameter.value !== "boolean") ||
          (field.type === "choice" &&
            (typeof parameter.value !== "string" ||
             !field.choices.includes(parameter.value))) ||
          (field.type === "number" &&
            (typeof parameter.value !== "number" ||
             !Number.isFinite(parameter.value) ||
             parameter.value < field.minimum || parameter.value > field.maximum))) {
        throw new Error(`${label} Multiband Compressor parameter '${parameter.id}' is invalid.`);
      }
    }
    const merged = new Map((baseParameters || parameters).map((parameter) =>
      [parameter.id, parameter.value]));
    if (baseParameters) {
      for (const parameter of parameters) merged.set(parameter.id, parameter.value);
    }
    const low = merged.get("low_mid_crossover_hz");
    const high = merged.get("mid_high_crossover_hz");
    if (low !== undefined && high !== undefined &&
        high < low + 10) {
      throw new Error(`${label} Multiband Compressor crossovers must stay at least 10 Hz apart.`);
    }
    return;
  }
  const peak = parameters.find(({ id }) => id === "peak_maximize");
  const mix = parameters.find(({ id }) => id === "mix");
  if ((peak && (peak.type !== "boolean" || typeof peak.value !== "boolean")) ||
      (mix && (mix.type !== "number" || typeof mix.value !== "number" ||
       !Number.isFinite(mix.value) || mix.value < 0 || mix.value > 1)) ||
      parameters.some((parameter) => modeIds.includes(parameter.id) &&
        (parameter.type !== "choice" ||
         !["clean", "dist2", "dist3"].includes(parameter.value)))) {
    throw new Error(`${label} Multiband Compressor parameters are invalid.`);
  }
}

const THREE_BAND_DRIVE_PARAMETER_SCHEMA = Object.freeze({
  low_mid_crossover_hz: { type: "number", minimum: 40, maximum: 1000 },
  mid_high_crossover_hz: { type: "number", minimum: 140, maximum: 19000 },
  mid_drive: { type: "number", minimum: 0, maximum: 4 },
  high_drive: { type: "number", minimum: 0, maximum: 4 },
  low_level_db: { type: "number", minimum: -24, maximum: 12 },
  mid_level_db: { type: "number", minimum: -24, maximum: 12 },
  high_level_db: { type: "number", minimum: -24, maximum: 12 },
  low_mute: { type: "boolean" },
  mid_mute: { type: "boolean" },
  high_mute: { type: "boolean" },
  low_solo: { type: "boolean" },
  mid_solo: { type: "boolean" },
  high_solo: { type: "boolean" },
  mid_character: { type: "choice", choices: ["soft", "tube", "grind", "fuzz"] },
  high_character: { type: "choice", choices: ["soft", "tube", "fizz"] },
  oversampling_4x: { type: "boolean" },
  post_eq_80_hz_db: { type: "number", minimum: -12, maximum: 12 },
  post_eq_180_hz_db: { type: "number", minimum: -12, maximum: 12 },
  post_eq_400_hz_db: { type: "number", minimum: -12, maximum: 12 },
  post_eq_800_hz_db: { type: "number", minimum: -12, maximum: 12 },
  post_eq_1600_hz_db: { type: "number", minimum: -12, maximum: 12 },
  post_eq_3000_hz_db: { type: "number", minimum: -12, maximum: 12 },
  post_eq_5000_hz_db: { type: "number", minimum: -12, maximum: 12 },
});

function validateThreeBandDriveParameters(
  parameters, label, partial = false, stageVersion = 1,
) {
  const schema = stageVersion === 2
    ? {
      ...THREE_BAND_DRIVE_PARAMETER_SCHEMA,
      custom_cabinet_ir_enabled: { type: "boolean" },
    }
    : THREE_BAND_DRIVE_PARAMETER_SCHEMA;
  const values = new Map(parameters.map(({ id, type, value }) => [
    id, { type, value },
  ]));
  if (values.size !== parameters.length ||
      [...values.keys()].some((id) => !Object.hasOwn(
        schema, id,
      )) || (!partial && values.size !== Object.keys(schema).length)) {
    throw new Error(`${label} Three-Band Drive parameters are incomplete or unsupported.`);
  }
  for (const [id, parameter] of values) {
    const field = schema[id];
    if (parameter.type !== field.type ||
        (field.type === "number" &&
          (typeof parameter.value !== "number" || !Number.isFinite(parameter.value) ||
           parameter.value < field.minimum || parameter.value > field.maximum)) ||
        (field.type === "boolean" && typeof parameter.value !== "boolean") ||
        (field.type === "choice" &&
          (typeof parameter.value !== "string" ||
           !field.choices.includes(parameter.value)))) {
      throw new Error(`${label} Three-Band Drive parameter '${id}' is invalid.`);
    }
  }
  if (!partial && values.get("mid_high_crossover_hz").value <
      values.get("low_mid_crossover_hz").value + 100) {
    throw new Error(`${label} Three-Band Drive crossovers must stay at least 100 Hz apart.`);
  }
}

function validateThreeBandDriveCabinetFir(stage, label) {
  if (stage.effect_version === 1) {
    validateThreeBandDriveParameters(stage.parameters, label);
    return;
  }
  if (stage.effect_version !== 2 ||
      !Array.isArray(stage.cabinet_fir_coefficients) ||
      stage.cabinet_fir_coefficients.length > 512 ||
      !Number.isSafeInteger(stage.cabinet_fir_sample_rate_hz)) {
    throw new Error(`${label} Three-Band Drive FIR v2 payload is invalid.`);
  }
  if (stage.cabinet_fir_coefficients.some((coefficient) =>
    typeof coefficient !== "number" || !Number.isFinite(coefficient) ||
    coefficient < -16 || coefficient > 16)) {
    throw new Error(`${label} Three-Band Drive FIR coefficients must be finite and within ±16.`);
  }
  const sampleRate = stage.cabinet_fir_sample_rate_hz;
  if ((stage.cabinet_fir_coefficients.length === 0 && sampleRate !== 0) ||
      (stage.cabinet_fir_coefficients.length > 0 &&
       (sampleRate < 8000 || sampleRate > 192000))) {
    throw new Error(`${label} Three-Band Drive FIR sample rate does not match its coefficients.`);
  }
  validateThreeBandDriveParameters(stage.parameters, label, false, 2);
  if (stage.cabinet_fir_coefficients.length === 0 &&
      stage.parameters.find((parameter) =>
        parameter.id === "custom_cabinet_ir_enabled")?.value === true) {
    throw new Error(`${label} cannot enable an empty Three-Band Drive FIR.`);
  }
}

function validateOutputDsp(value, hasReverb, label, allowSpring, hasSpread = false) {
  requireExactKeys(value, hasSpread
    ? ["modulation", "delay", "reverb", "spread"]
    : hasReverb ? ["modulation", "delay", "reverb"]
      : ["modulation", "delay"], `${label} output DSP`);
  requireExactKeys(value.modulation, ["enabled", "type", "voices"], `${label} modulation`);
  requireExactKeys(value.modulation.voices,
    ["chorus", "tremolo", "phaser", "flanger"], `${label} modulation voices`);
  if (typeof value.modulation.enabled !== "boolean" ||
      !["chorus", "tremolo", "phaser", "flanger"].includes(value.modulation.type)) {
    throw new Error(`${label} modulation settings are invalid.`);
  }
  for (const kind of ["chorus", "tremolo", "phaser", "flanger"]) {
    const voice = value.modulation.voices[kind];
    requireExactKeys(voice, ["rate_hz", "depth_percent", "level_percent"], `${label} ${kind}`);
    if (typeof voice.rate_hz !== "number" || !Number.isFinite(voice.rate_hz) ||
        voice.rate_hz < 0.05 || voice.rate_hz > 10 ||
        typeof voice.depth_percent !== "number" || !Number.isFinite(voice.depth_percent) ||
        voice.depth_percent < 0 || voice.depth_percent > 100 ||
        typeof voice.level_percent !== "number" || !Number.isFinite(voice.level_percent) ||
        voice.level_percent < 0 || voice.level_percent > 100) {
      throw new Error(`${label} ${kind} settings are invalid.`);
    }
  }
  requireExactKeys(value.delay,
    ["enabled", "time_ms", "feedback_percent", "mix_percent"], `${label} delay`);
  const delay = value.delay;
  if (typeof delay.enabled !== "boolean" ||
      typeof delay.time_ms !== "number" || !Number.isFinite(delay.time_ms) ||
      delay.time_ms < 1 || delay.time_ms > 2000 ||
      typeof delay.feedback_percent !== "number" || !Number.isFinite(delay.feedback_percent) ||
      delay.feedback_percent < 0 || delay.feedback_percent > 95 ||
      typeof delay.mix_percent !== "number" || !Number.isFinite(delay.mix_percent) ||
      delay.mix_percent < 0 || delay.mix_percent > 100) {
    throw new Error(`${label} delay settings are invalid.`);
  }
  if (hasReverb) {
    requireExactKeys(value.reverb,
      ["enabled", "mode", "time_seconds", "predelay_ms", "color_percent", "mix_percent"],
      `${label} reverb`);
    const reverb = value.reverb;
    if (typeof reverb.enabled !== "boolean" ||
        !["room", "plate", "large", "spring"].includes(reverb.mode) ||
        (!allowSpring && reverb.mode === "spring") ||
        typeof reverb.time_seconds !== "number" || !Number.isFinite(reverb.time_seconds) ||
        reverb.time_seconds < 0.2 || reverb.time_seconds > 10 ||
        typeof reverb.predelay_ms !== "number" || !Number.isFinite(reverb.predelay_ms) ||
        reverb.predelay_ms < 0 || reverb.predelay_ms > 100 ||
        typeof reverb.color_percent !== "number" || !Number.isFinite(reverb.color_percent) ||
        reverb.color_percent < 0 || reverb.color_percent > 100 ||
        typeof reverb.mix_percent !== "number" || !Number.isFinite(reverb.mix_percent) ||
        reverb.mix_percent < 0 || reverb.mix_percent > 100) {
      throw new Error(`${label} reverb settings are invalid.`);
    }
  }
  if (hasSpread) {
    requireExactKeys(value.spread,
      ["enabled", "offset_ms", "wobble_percent", "crossover_hz",
        "mix_percent", "wobble_enabled", "crossover_enabled",
        "diffuse_enabled"], `${label} Stereo Spread`);
    const spread = value.spread;
    if (typeof spread.enabled !== "boolean" ||
        typeof spread.wobble_enabled !== "boolean" ||
        typeof spread.crossover_enabled !== "boolean" ||
        typeof spread.diffuse_enabled !== "boolean" ||
        typeof spread.offset_ms !== "number" || !Number.isFinite(spread.offset_ms) ||
        spread.offset_ms < -24 || spread.offset_ms > 24 ||
        typeof spread.wobble_percent !== "number" ||
        !Number.isFinite(spread.wobble_percent) ||
        spread.wobble_percent < 0 || spread.wobble_percent > 100 ||
        typeof spread.crossover_hz !== "number" ||
        !Number.isFinite(spread.crossover_hz) ||
        spread.crossover_hz < 32.5 || spread.crossover_hz > 520 ||
        typeof spread.mix_percent !== "number" ||
        !Number.isFinite(spread.mix_percent) ||
        spread.mix_percent < 0 || spread.mix_percent > 100) {
      throw new Error(`${label} Stereo Spread settings are invalid.`);
    }
  }
}

function validateDelay(stage, parameters, partial = false) {
  const limits = { time_ms: [1, 2000], feedback: [0, 0.95], mix: [0, 1] };
  if (stage.effect_version === 2) limits.stereo_wet_width = [0, 2];
  if ((!partial && parameters.length !== Object.keys(limits).length) ||
      parameters.some(({ id, type, value }) => type !== "number" ||
        !Object.hasOwn(limits, id) || value < limits[id][0] || value > limits[id][1]))
    throw new Error("Invalid Delay parameters for stage version " + stage.effect_version);
}

function validatePresetShape(preset) {
  requireKeys(preset, [
    "format", "schema_version", "id", "name", "revision", "routing",
    "tempo", "quality", "stages", "assets", "controllers", "scenes",
  ], ["output_dsp"], "Preset document");
  if (preset.format !== "multifx.preset" ||
      ![2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13].includes(preset.schema_version)) {
    throw new Error("Preset sharing supports native schema versions 2 through 13.");
  }
  if ((preset.schema_version >= 3) !== Object.hasOwn(preset, "output_dsp")) {
    throw new Error("Preset output DSP fields do not match its schema version.");
  }
  if (Object.hasOwn(preset, "output_dsp")) {
    validateOutputDsp(preset.output_dsp, preset.schema_version >= 4, "Preset",
      preset.schema_version >= 5, preset.schema_version >= 6);
  }
  requireId(preset.id, "Preset ID");
  requireName(preset.name, "Preset name");
  if (!Number.isSafeInteger(preset.revision) || preset.revision < 1) {
    throw new Error("Preset revision is invalid.");
  }
  requireExactKeys(preset.routing,
    ["mode", "input_layout", "output_layout"], "Preset routing");
  requireExactKeys(preset.tempo, ["bpm", "sync"], "Preset tempo");
  requireExactKeys(preset.quality, ["profile", "oversampling"], "Preset quality");
  if (!Array.isArray(preset.stages) || preset.stages.length > PRESET_STAGE_LIMIT ||
      !Array.isArray(preset.assets) || preset.assets.length > 32 ||
      !Array.isArray(preset.controllers) || preset.controllers.length > 64 ||
      !Array.isArray(preset.scenes) || preset.scenes.length > 16) {
    throw new Error("Preset stage, asset, controller, or scene counts exceed the limits.");
  }
  if (preset.assets.length !== 0) {
    throw new Error("Browser preset sharing cannot include external assets.");
  }
  validateBrowserPresetControllerAssignments(preset);

  const stageIds = new Set();
  const stagesById = new Map();
  const effectIds = new Set();
  let previousPass = 0;
  for (const [index, stage] of preset.stages.entries()) {
    const hasThreeBandDriveFirV2 = stage?.effect_id === "three-band-drive" &&
      stage.effect_version === 2;
    requireExactKeys(stage, hasThreeBandDriveFirV2
      ? ["id", "effect_id", "effect_version", "enabled", "parameters",
        "cabinet_fir_coefficients", "cabinet_fir_sample_rate_hz"]
      : ["id", "effect_id", "effect_version", "enabled", "parameters"],
    `Preset stage ${index + 1}`);
    requireId(stage.id, `Preset stage ${index + 1} ID`);
    requireId(stage.effect_id, `Preset stage ${index + 1} effect ID`);
    const effectIndex = BROWSER_EFFECT_ORDER[stage.effect_id];
    const expectedEffectVersion = stage.effect_id === "multiband-compressor" &&
      preset.schema_version >= 11 ? 2 : 1;
    const validThreeBandDriveVersion = stage.effect_id === "three-band-drive" &&
      (stage.effect_version === 1 ||
       (stage.effect_version === 2 && preset.schema_version >= 11));
    const validMonoGuitarSynthVersion =
      stage.effect_id === "mono-guitar-synth" &&
      (((stage.effect_version === 1 || stage.effect_version === 2) &&
        preset.schema_version >= 11) ||
       (stage.effect_version === 3 && preset.schema_version >= 13));
    const validBassAttackSoftenerVersion =
      stage.effect_id === "bass-attack-softener" &&
      stage.effect_version === 1 && preset.schema_version >= 11;
    const validPickBurstVersion = stage.effect_id === "pick-burst" &&
      stage.effect_version === 1 && preset.schema_version >= 12;
    const validPolyPitchVersion = stage.effect_id === "poly-pitch" &&
      stage.effect_version === 1 && preset.schema_version >= 13;
    if (!Number.isSafeInteger(stage.effect_version) || stage.effect_version < 1 ||
        typeof stage.enabled !== "boolean" || stageIds.has(stage.id) ||
        effectIds.has(stage.effect_id) || !Number.isSafeInteger(effectIndex) ||
        (stage.effect_id === "mono-guitar-synth" &&
         !validMonoGuitarSynthVersion) ||
        (stage.effect_id === "bass-attack-softener" &&
         !validBassAttackSoftenerVersion) ||
        (stage.effect_id === "pick-burst" && !validPickBurstVersion) ||
        (stage.effect_id === "poly-pitch" && !validPolyPitchVersion) ||
        (!validThreeBandDriveVersion &&
         !validMonoGuitarSynthVersion &&
         !validBassAttackSoftenerVersion &&
         !validPickBurstVersion &&
         !validPolyPitchVersion &&
         !(stage.effect_id === "delay" && stage.effect_version === 2) &&
         stage.effect_version !== expectedEffectVersion) ||
        // Keep the pitch tap and the two processing passes in signal order.
        presetPass(effectIndex) < previousPass) {
      throw new Error("Preset stages contain an unsupported, invalid, duplicate, or out-of-order effect.");
    }
    requireParameterList(stage.parameters, `Preset stage ${index + 1}`,
      (stage.effect_id === "multiband-compressor" && preset.schema_version >= 8) ||
        stage.effect_id === "three-band-drive" ||
        stage.effect_id === "mono-guitar-synth" ||
        stage.effect_id === "bass-attack-softener" ||
        stage.effect_id === "pick-burst", stage.effect_id);
    if (stage.effect_id === "multiband-compressor") {
      validateMultibandParameters(stage.parameters, preset.schema_version,
        `Preset stage ${index + 1}`);
    } else if (stage.effect_id === "three-band-drive") {
      validateThreeBandDriveCabinetFir(stage,
        `Preset stage ${index + 1}`);
    } else if (stage.effect_id === "mono-guitar-synth") {
      validateMonoGuitarSynthParameters(stage.parameters,
        `Preset stage ${index + 1}`, false, stage.effect_version);
    } else if (stage.effect_id === "bass-attack-softener") {
      validateBassAttackSoftenerParameters(stage.parameters,
        `Preset stage ${index + 1}`);
    } else if (stage.effect_id === "pick-burst") {
      validatePickBurstParameters(stage.parameters,
        `Preset stage ${index + 1}`);
    }
    if (stage.effect_id === "delay") validateDelay(stage, stage.parameters);
    checkNumericStage(stage);
    stageIds.add(stage.id);
    stagesById.set(stage.id, stage);
    effectIds.add(stage.effect_id);
    previousPass = presetPass(effectIndex);
  }

  const sceneIds = new Set();
  for (const [index, scene] of preset.scenes.entries()) {
    requireKeys(scene, ["id", "name", "overrides"], ["output_dsp"],
      `Preset scene ${index + 1}`);
    requireId(scene.id, `Preset scene ${index + 1} ID`);
    requireName(scene.name, `Preset scene ${index + 1} name`);
    if (Object.hasOwn(scene, "output_dsp")) {
      if (preset.schema_version === 2) {
        throw new Error("Preset scene output DSP requires native schema v3 or later.");
      }
      validateOutputDsp(scene.output_dsp, preset.schema_version >= 4,
        `Preset scene ${index + 1}`, preset.schema_version >= 5,
        preset.schema_version >= 6);
    }
    if (sceneIds.has(scene.id) || !Array.isArray(scene.overrides) ||
        scene.overrides.length > PRESET_STAGE_LIMIT) {
      throw new Error("Preset scene IDs or override counts are invalid.");
    }
    sceneIds.add(scene.id);
    const overriddenStages = new Set();
    for (const [overrideIndex, override] of scene.overrides.entries()) {
      requireKeys(override, ["stage_id", "parameters"], ["enabled"],
        `Preset scene ${index + 1} override ${overrideIndex + 1}`);
      requireId(override.stage_id, "Preset scene stage ID");
      const hasUnknownStage = !stageIds.has(override.stage_id);
      const hasDuplicateStage = overriddenStages.has(override.stage_id);
      if (hasUnknownStage || hasDuplicateStage ||
          (override.enabled !== undefined && typeof override.enabled !== "boolean")) {
        throw new Error(`Preset scene '${scene.id}' override references ${hasUnknownStage ? "an unknown" : "a duplicate"} stage '${override.stage_id}'.`);
      }
      const baseStage = stagesById.get(override.stage_id);
      requireParameterList(override.parameters, "Preset scene override",
        (baseStage.effect_id === "multiband-compressor" &&
          preset.schema_version >= 8) || baseStage.effect_id === "three-band-drive" ||
          baseStage.effect_id === "mono-guitar-synth" ||
          baseStage.effect_id === "bass-attack-softener" ||
          baseStage.effect_id === "pick-burst", baseStage.effect_id);
      if (baseStage.effect_id === "mono-guitar-synth") {
        validateMonoGuitarSynthParameters(override.parameters,
          `Preset scene ${index + 1} override`, true,
          baseStage.effect_version);
      }
      if (baseStage.effect_id === "bass-attack-softener") {
        validateBassAttackSoftenerParameters(override.parameters,
          `Preset scene ${index + 1} override`, true);
      }
      if (baseStage.effect_id === "delay") validateDelay(baseStage, override.parameters, true);
      checkNumericStage(baseStage, override.parameters);
      if (baseStage.effect_id === "pick-burst") {
        validatePickBurstParameters(override.parameters,
          `Preset scene ${index + 1} override`, true);
      }
      if (baseStage.effect_id === "multiband-compressor" &&
          override.parameters.length > 0) {
        validateMultibandParameters(override.parameters, preset.schema_version,
          `Preset scene ${index + 1} override`, true,
          baseStage.parameters);
      } else if (baseStage.effect_id === "three-band-drive") {
        validateThreeBandDriveParameters(override.parameters,
          `Preset scene ${index + 1} override`, true,
          baseStage.effect_version);
        const mergedParameters = new Map(baseStage.parameters.map((parameter) =>
          [parameter.id, parameter]));
        for (const parameter of override.parameters) {
          mergedParameters.set(parameter.id, parameter);
        }
        validateThreeBandDriveCabinetFir({
          ...baseStage,
          parameters: [...mergedParameters.values()],
        }, `Preset scene ${index + 1} merged stage`);
      }
      overriddenStages.add(override.stage_id);
    }
  }
}

function cloneJson(value) {
  return JSON.parse(JSON.stringify(value));
}

function sanitizedPreset(source) {
  validatePresetShape(source);
  const preset = cloneJson(source);
  preset.controllers = [];
  preset.id = "shared-preset";
  preset.name = "Shared preset";
  const stageIds = new Map();
  preset.stages.forEach((stage, index) => {
    stageIds.set(stage.id, `stage-${index + 1}`);
    stage.id = `stage-${index + 1}`;
  });
  preset.scenes.forEach((scene, index) => {
    scene.id = `scene-${index + 1}`;
    scene.name = `Scene ${index + 1}`;
    scene.overrides.forEach((override) => {
      override.stage_id = stageIds.get(override.stage_id);
    });
  });
  return preset;
}

function dependenciesFor(preset) {
  return {
    preset_schema_version: preset.schema_version,
    effects: preset.stages.map((stage) => ({
      id: stage.effect_id,
      version: stage.effect_version,
    })),
    external_assets: [],
    controllers: [],
  };
}

function requireUniqueJsonKeys(text) {
  const stack = [];
  let index = 0;
  while (index < text.length) {
    const character = text[index];
    if (character === " " || character === "\t" ||
        character === "\r" || character === "\n") {
      index += 1;
      continue;
    }
    if (character === '"') {
      const start = index++;
      let escaped = false;
      let closed = false;
      while (index < text.length) {
        const current = text[index++];
        if (escaped) escaped = false;
        else if (current === "\\") escaped = true;
        else if (current === '"') {
          closed = true;
          break;
        }
      }
      if (!closed) throw new Error("Preset share JSON has an unterminated string.");
      const object = stack.at(-1);
      if (object?.kind === "object" && object.expectingKey) {
        const key = JSON.parse(text.slice(start, index));
        if (object.keys.has(key)) {
          throw new Error("Preset share JSON contains a duplicate object key.");
        }
        object.keys.add(key);
        object.expectingKey = false;
      }
      continue;
    }
    if (character === "{" || character === "[") {
      if (stack.length >= 32) {
        throw new Error("Preset share JSON exceeds the 32-level nesting limit.");
      }
      stack.push(character === "{"
        ? { kind: "object", keys: new Set(), expectingKey: true }
        : { kind: "array" });
      index += 1;
      continue;
    }
    if (character === "}" || character === "]") {
      stack.pop();
    } else if (character === "," && stack.at(-1)?.kind === "object") {
      stack.at(-1).expectingKey = true;
    }
    index += 1;
  }
}

export function buildPortablePresetShare(source) {
  const preset = sanitizedPreset(source);
  const share = {
    format: SHARE_FORMAT,
    share_schema_version: SHARE_SCHEMA_VERSION,
    dependencies: dependenciesFor(preset),
    preset,
  };
  const text = JSON.stringify(share, null, 2);
  if (new TextEncoder().encode(text).byteLength > MAX_SHARE_BYTES) {
    throw new Error("Preset share file exceeds the 1 MiB limit.");
  }
  return { document: share, text };
}

export function validatePortablePresetShare(documentValue) {
  requireExactKeys(documentValue,
    ["format", "share_schema_version", "dependencies", "preset"],
    "Preset share file");
  if (documentValue.format !== SHARE_FORMAT ||
      documentValue.share_schema_version !== SHARE_SCHEMA_VERSION) {
    throw new Error("This preset share version is not supported.");
  }
  const preset = sanitizedPreset(documentValue.preset);
  requireExactKeys(documentValue.dependencies, [
    "preset_schema_version", "effects", "external_assets", "controllers",
  ], "Preset dependencies");
  if (!Array.isArray(documentValue.dependencies.external_assets) ||
      documentValue.dependencies.external_assets.length !== 0 ||
      !Array.isArray(documentValue.dependencies.controllers) ||
      documentValue.dependencies.controllers.length !== 0) {
    throw new Error("Preset share files cannot carry external assets or controller assignments.");
  }
  const expectedDependencies = dependenciesFor(preset);
  if (stableJson(documentValue.dependencies) !== stableJson(expectedDependencies)) {
    throw new Error("Preset dependency versions do not match the included graph.");
  }
  return preset;
}

export function parsePortablePresetShare(text) {
  if (typeof text !== "string" ||
      new TextEncoder().encode(text).byteLength > MAX_SHARE_BYTES) {
    throw new Error("Preset share file exceeds the 1 MiB limit.");
  }
  requireUniqueJsonKeys(text);
  return validatePortablePresetShare(JSON.parse(text));
}

function initializePresetShare() {
  const previewButton = document.querySelector("#preset-share-preview-button");
  if (!previewButton) return;
  const review = document.querySelector("#preset-share-review");
  const download = document.querySelector("#preset-share-download");
  const preview = document.querySelector("#preset-share-preview");
  const status = document.querySelector("#preset-share-status");
  const importButton = document.querySelector("#preset-share-import-button");
  const importFile = document.querySelector("#preset-share-import-file");
  const presetFile = document.querySelector("#browser-preset-file");
  const applyLoadedPreset = document.querySelector("#preset-share-apply-loaded");
  const presetStatus = document.querySelector("#browser-preset-status");
  let localeStorage = null;
  try {
    localeStorage = window.localStorage;
  } catch {
    // The share flow remains available with the English fallback.
  }
  const localeCatalog = createLocaleCatalog({
    storage: localeStorage,
    systemLanguages: navigator.languages ?? [navigator.language],
  });
  let loadedPreset = null;
  let reviewedText = null;

  const setStatus = (key, values = {}) => {
    setLocalizedStatus(status, localeCatalog, key, values);
  };
  const setPreviewMessage = (key) => {
    setLocalizedStatus(preview, localeCatalog, key);
  };
  const invalidate = (key = null, values = {}) => {
    reviewedText = null;
    review.checked = false;
    review.disabled = true;
    download.disabled = true;
    if (applyLoadedPreset) {
      applyLoadedPreset.hidden = true;
      applyLoadedPreset.disabled = true;
    }
    setPreviewMessage("preset.share.preview.notReady");
    if (key) setStatus(key, values);
  };

  window.addEventListener(LIVE_LOCALE_CHANGE_EVENT, (event) => {
    const locale = event.detail?.locale;
    if (typeof locale !== "string") return;
    if (!localeCatalog.select(locale)) {
      const sourcePack = event.detail?.catalog?.current;
      if (sourcePack?.locale !== locale || !sourcePack?.messages) return;
      try {
        localeCatalog.import(JSON.stringify({
          version: 1,
          locale: sourcePack.locale,
          name: sourcePack.name,
          messages: sourcePack.messages,
        }));
      } catch {
        return;
      }
    }
    refreshLocalizedStatuses(
      document.querySelector("#browser-preset-share") ?? status.parentElement,
      localeCatalog,
    );
  });

  window.addEventListener(PRESET_LOADED_EVENT, (event) => {
    try {
      validatePresetShape(event.detail?.preset);
      loadedPreset = event.detail.preset;
      invalidate("preset.share.status.loaded");
    } catch {
      loadedPreset = null;
      invalidate("preset.share.status.invalidPreset");
    }
  });

  presetFile?.addEventListener("change", () => {
    invalidate("preset.share.status.selectionChanged");
  }, { capture: true });

  applyLoadedPreset?.addEventListener("click", () => {
    const applyButton = document.querySelector("#browser-preset-apply");
    const presetStatus = document.querySelector("#browser-preset-status");
    if (!applyButton || applyButton.disabled) {
      setStatus("preset.share.status.importRejectedGeneric");
      return;
    }
    if (presetStatus) {
      const previous = presetStatus.value;
      const observer = new MutationObserver(() => {
        const current = presetStatus.value;
        if (current === previous ||
            (!current.startsWith("Loaded ") && !current.startsWith("Preset not applied"))) return;
        observer.disconnect();
        status.removeAttribute("data-locale-key");
        delete status.dataset.localeMessageKey;
        delete status.dataset.localeMessageValues;
        status.textContent = current;
      });
      observer.observe(presetStatus, {
        attributes: true, childList: true, characterData: true, subtree: true,
      });
      setTimeout(() => observer.disconnect(), 5000);
    }
    applyButton.click();
  });

  const currentShare = () => {
    if (!loadedPreset) throw new Error("Load a supported preset before preparing a share file.");
    const detail = { presetId: loadedPreset.id, captured: false, error: "" };
    window.dispatchEvent(new CustomEvent("multifx-browser-preset-capture-request", { detail }));
    if (detail.error) throw new Error(detail.error);
    if (!detail.captured && document.getElementById("browser-preset-edit-state"))
      throw new Error("The current preset copy is unavailable.");
    return buildPortablePresetShare(detail.captured ? detail.preset : loadedPreset);
  };

  previewButton.addEventListener("click", () => {
    try {
      const { text, document: share } = currentShare();
      preview.removeAttribute("data-locale-key");
      delete preview.dataset.localeMessageKey;
      delete preview.dataset.localeMessageValues;
      preview.textContent = text;
      preview.scrollTop = 0;
      reviewedText = text;
      review.checked = false;
      review.disabled = false;
      download.disabled = true;
      const cabinet = share.preset.stages.find(stage => stage.cabinet_fir_coefficients?.length);
      if (cabinet) {
        setStatus("preset.share.status.previewFir", {
          taps: cabinet.cabinet_fir_coefficients.length,
          rate: cabinet.cabinet_fir_sample_rate_hz,
        });
      } else {
        setStatus("preset.share.status.previewReady");
      }
    } catch (error) {
      if (!loadedPreset) invalidate("preset.share.status.noPreset");
      else if (error instanceof Error) {
        invalidate("preset.share.status.prepareFailed", { error: error.message });
      } else {
        invalidate("preset.share.status.invalidPreset");
      }
    }
  });

  review.addEventListener("change", () => {
    download.disabled = !reviewedText || !review.checked;
  });

  download.addEventListener("click", () => {
    if (!reviewedText || !review.checked || preview.textContent !== reviewedText) {
      invalidate("preset.share.status.reviewCurrent");
      return;
    }
    // Recheck the sanitized bytes even for edits made outside this panel.
    try {
      if (currentShare().text !== reviewedText) {
        invalidate("preset.share.status.edited");
        return;
      }
    } catch (error) {
      invalidate("preset.share.status.prepareFailed", { error: error.message });
      return;
    }
    const blob = new Blob([reviewedText], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "multifx-preset-share-v1.json";
    anchor.hidden = true;
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 0);
    setStatus("preset.share.status.downloaded");
  });

  importButton.addEventListener("click", () => importFile.click());
  importFile.addEventListener("change", async () => {
    const file = importFile.files?.[0];
    importFile.value = "";
    if (!file) return;
    invalidate("preset.share.status.validating");
    if (file.size > MAX_SHARE_BYTES) {
      setStatus("preset.share.status.tooLarge");
      return;
    }
    try {
      const preset = parsePortablePresetShare(await file.text());
      if (!presetFile || typeof DataTransfer !== "function") {
        throw new Error("This browser cannot pass the validated preset to the app importer.");
      }
      const previousPresetStatus = presetStatus?.value ?? "";
      const transfer = new DataTransfer();
      transfer.items.add(new File([
        JSON.stringify(preset),
      ], "multifx-shared-preset-v1.json", { type: "application/json" }));
      presetFile.files = transfer.files;
      if (presetStatus) presetStatus.value = "Validating normalized preset in the browser app.";
      const applied = await new Promise((resolve, reject) => {
        const timer = setTimeout(() => finish(new Error(
          "The browser preset importer did not confirm this share file.")), 5000);
        const poll = setInterval(() => {
          const current = presetStatus?.value ?? "";
          if (current !== previousPresetStatus && current.startsWith("Preset rejected;")) {
            finish(new Error(current));
          }
        }, 50);
        const cleanup = () => {
          clearTimeout(timer);
          clearInterval(poll);
          window.removeEventListener(PRESET_LOADED_EVENT, onLoaded);
        };
        const finish = (error, value) => {
          cleanup();
          if (error) reject(error);
          else resolve(value);
        };
        const onLoaded = (event) => {
          try {
            const loaded = sanitizedPreset(event.detail?.preset);
            if (stableJson(loaded) !== stableJson(preset)) {
              throw new Error("The app loaded a different preset than the reviewed share file.");
            }
            finish(null, loaded);
          } catch (error) {
            finish(error);
          }
        };
        window.addEventListener(PRESET_LOADED_EVENT, onLoaded);
        presetFile.dispatchEvent(new CustomEvent("change", {
          bubbles: true,
          detail: {
            source: "share",
            cancel: message => finish(new DOMException(message, "AbortError")),
          },
        }));
      });
      loadedPreset = applied;
      invalidate("preset.share.status.importLoaded");
      if (applyLoadedPreset) {
        applyLoadedPreset.hidden = false;
        applyLoadedPreset.disabled = false;
      }
    } catch (error) {
      if (error?.name === "AbortError") {
        setStatus("preset.replace.cancelled");
      } else if (error instanceof Error && error.message.includes(
        "This browser cannot pass the validated preset")) {
        setStatus("preset.share.status.browserCannotImport");
      } else if (error instanceof Error) {
        setStatus("preset.share.status.importRejected", { error: error.message });
      } else {
        setStatus("preset.share.status.importRejectedGeneric");
      }
    }
  });
}

initializePresetShare();
