import { redactDiagnosticText } from "./diagnostics.js";

const STORAGE_KEY = "tabletfx.effect-scenes.v19";
const LEGACY_STORAGE_KEYS = [
  "tabletfx.effect-scenes.v18",
  "tabletfx.effect-scenes.v17",
  "tabletfx.effect-scenes.v16",
  "tabletfx.effect-scenes.v15",
  "tabletfx.effect-scenes.v14",
  "tabletfx.effect-scenes.v13",
  "tabletfx.effect-scenes.v12",
  "tabletfx.effect-scenes.v11",
  "tabletfx.effect-scenes.v10",
];
// Standalone legacy clients still project v10–19 through the original validator.
const SCENE_SCHEMA_VERSION = 19;
let editor;
export function connectSceneShare(adapter) {
  editor = adapter;
}

function storageKeys() {
  return editor?.keys ?? [STORAGE_KEY, ...LEGACY_STORAGE_KEYS];
}

function savedLibrary() {
  for (const key of storageKeys()) {
    const text = localStorage.getItem(key);
    if (text !== null) return text;
  }
  return null;
}

function supportedVersion(version) {
  return Number.isInteger(version) && version >= 10 &&
    version <= (editor?.version ?? SCENE_SCHEMA_VERSION);
}
const SHARE_SCHEMA_VERSION = 1;
const MAX_SHARE_BYTES = 128 * 1024;
const FORMAT = "multifx.scene-share";
const EFFECT_CATALOG_ID = "multifx.browser-effect-slots";
const EFFECT_CATALOG_VERSION = 1;
const PARAMETER_EFFECT_VERSIONS = Object.freeze({
  "clean-boost": 1,
  "grunt-boost-project-authored": 1,
  "dattorro-reverb": 1,
  "envelope-wah": 1,
  compressor: 1,
  "guitar-graphic-eq": 1,
  delay: 1,
  "tone-tilt": 1,
  "multiband-compressor": 1,
  "three-band-drive": 1,
  "mono-guitar-synth": 1,
  "bass-attack-softener": 1,
  "pick-burst": 1,
  "am-ring-mod": 1,
  "tape-echo": 1,
  "octave-fuzz": 1,
  "stereo-crossover": 1,
  "asheville-pattrn": 1,
  "rock-box-distortion": 1,
  "rock-box-boost": 1,
  "stereo-panner": 1,
  "poly-sustain": 1,
  "step-filter-delay": 1,
  "volume-pan": 1,
  "stereo-filter": 1,
  "step-tremolo": 1,
  "deluxe-looper": 1,
  "chromatic-pitch-delay": 1,
  "drive-blocks": 1,
  "post-chain-output-dsp": 1,
});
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
const SENSITIVE_TITLE = /(?:path|file|token|secret|password|credential|calibration|recording|model|api[-_ ]?key|authorization|email|https?:\/\/)/i;

function parameterEffectVersion(effectId, sceneSchemaVersion) {
  if (effectId === "delay" && sceneSchemaVersion >= 19) return 2;
  if (effectId === "multiband-compressor" && sceneSchemaVersion >= 18) return 2;
  return PARAMETER_EFFECT_VERSIONS[effectId];
}

function isRecord(value) {
  if (value === null || typeof value !== "object" || Array.isArray(value)) return false;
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

function stableJson(value) {
  if (Array.isArray(value)) return `[${value.map(stableJson).join(",")}]`;
  if (!isRecord(value)) return JSON.stringify(value);
  return `{${Object.keys(value).sort().map((key) =>
    `${JSON.stringify(key)}:${stableJson(value[key])}`).join(",")}}`;
}

function requireNumber(value, minimum, maximum, label, step = null) {
  if (typeof value !== "number" || !Number.isFinite(value) ||
      value < minimum || value > maximum ||
      (step !== null && Math.abs(value / step - Math.round(value / step)) > 1e-6)) {
    throw new Error(`${label} is outside its supported range.`);
  }
  return value;
}

function effectSlotReferences() {
  const controls = [...document.querySelectorAll(
    ".chain-panel input[type=checkbox][data-effect]",
  )];
  if (!controls.length || controls.length > 256) {
    throw new Error("The current effect-slot catalog is unavailable or too large.");
  }
  const names = controls.map((control, slot) => {
    const name = control.closest(".effect-row")?.querySelector(".effect-name")?.textContent?.trim();
    if (!name || name.length > 128) {
      throw new Error(`Effect slot ${slot + 1} has no safe display name.`);
    }
    return { slot, name };
  });
  if (new Set(names.map(({ name }) => name)).size !== names.length) {
    throw new Error("The current effect-slot labels are ambiguous; sharing is disabled.");
  }
  return names;
}

function copyOutputDsp(
  value, allowLegacy = false, allowSpring = true, allowSpread = true,
) {
  const hasCurrentShape = !allowLegacy && isRecord(value) &&
    Object.keys(value).length === 3 &&
    ["modulation", "delay", "reverb"].every((key) => Object.hasOwn(value, key));
  const hasSpreadShape = allowSpread && isRecord(value) &&
    Object.keys(value).length === 4 &&
    ["modulation", "delay", "reverb", "spread"].every((key) => Object.hasOwn(value, key));
  const hasLegacyShape = allowLegacy && isRecord(value) &&
    Object.keys(value).length === 2 &&
    ["modulation", "delay"].every((key) => Object.hasOwn(value, key));
  if (!hasCurrentShape && !hasSpreadShape && !hasLegacyShape) {
    throw new Error("Scene output DSP has missing or unsupported fields.");
  }
  const modulation = value.modulation;
  const delay = value.delay;
  const reverb = hasCurrentShape || hasSpreadShape ? value.reverb : {
    enabled: false, mode: "room", time_seconds: 1.5,
    predelay_ms: 12, color_percent: 40, mix_percent: 15,
  };
  const spread = hasSpreadShape ? value.spread : {
    enabled: false, offset_ms: 15, wobble_percent: 25,
    crossover_hz: 130, mix_percent: 100, wobble_enabled: true,
    crossover_enabled: true, diffuse_enabled: true,
  };
  requireExactKeys(modulation, ["enabled", "type", "voices"], "Scene modulation");
  requireExactKeys(delay, ["enabled", "time_ms", "feedback_percent", "mix_percent"], "Scene delay");
  requireExactKeys(reverb, ["enabled", "mode", "time_seconds", "predelay_ms", "color_percent", "mix_percent"], "Scene reverb");
  requireExactKeys(spread, ["enabled", "offset_ms", "wobble_percent", "crossover_hz", "mix_percent", "wobble_enabled", "crossover_enabled", "diffuse_enabled"], "Scene Stereo Spread");
  requireExactKeys(modulation.voices, ["chorus", "tremolo", "phaser", "flanger"], "Modulation voices");
  if (typeof modulation.enabled !== "boolean" ||
      !["chorus", "tremolo", "phaser", "flanger"].includes(modulation.type) ||
      typeof delay.enabled !== "boolean" || typeof reverb.enabled !== "boolean" ||
      !["room", "plate", "large", "spring"].includes(reverb.mode) ||
      (!allowSpring && reverb.mode === "spring") ||
      typeof spread.enabled !== "boolean" ||
      typeof spread.wobble_enabled !== "boolean" ||
      typeof spread.crossover_enabled !== "boolean" ||
      typeof spread.diffuse_enabled !== "boolean") {
    throw new Error("Scene output DSP contains an unsupported option.");
  }
  const voices = {};
  for (const kind of ["chorus", "tremolo", "phaser", "flanger"]) {
    const voice = modulation.voices[kind];
    requireExactKeys(voice, ["rate_hz", "depth_percent", "level_percent"], `${kind} voice`);
    voices[kind] = {
      rate_hz: requireNumber(voice.rate_hz, 0.05, 10, `${kind} rate`),
      depth_percent: requireNumber(voice.depth_percent, 0, 100, `${kind} depth`),
      level_percent: requireNumber(voice.level_percent, 0, 100, `${kind} level`),
    };
  }
  return {
    modulation: { enabled: modulation.enabled, type: modulation.type, voices },
    delay: {
      enabled: delay.enabled,
      time_ms: requireNumber(delay.time_ms, 1, 2000, "Delay time"),
      feedback_percent: requireNumber(delay.feedback_percent, 0, 95, "Delay feedback"),
      mix_percent: requireNumber(delay.mix_percent, 0, 100, "Delay mix"),
    },
    reverb: {
      enabled: reverb.enabled,
      mode: reverb.mode,
      time_seconds: requireNumber(reverb.time_seconds, 0.2, 10, "Reverb time"),
      predelay_ms: requireNumber(reverb.predelay_ms, 0, 100, "Reverb pre-delay"),
      color_percent: requireNumber(reverb.color_percent, 0, 100, "Reverb color"),
      mix_percent: requireNumber(reverb.mix_percent, 0, 100, "Reverb mix"),
    },
    spread: {
      enabled: spread.enabled,
      offset_ms: requireNumber(spread.offset_ms, -24, 24, "Stereo Spread offset"),
      wobble_percent: requireNumber(spread.wobble_percent, 0, 100, "Stereo Spread wobble"),
      crossover_hz: requireNumber(spread.crossover_hz, 32.5, 520, "Stereo Spread crossover"),
      mix_percent: requireNumber(spread.mix_percent, 0, 100, "Stereo Spread mix"),
      wobble_enabled: spread.wobble_enabled,
      crossover_enabled: spread.crossover_enabled,
      diffuse_enabled: spread.diffuse_enabled,
    },
  };
}

function copyMultibandCompressorParameters(values, sceneSchemaVersion) {
  if (sceneSchemaVersion >= 18) {
    requireExactKeys(values, Object.keys(MBC_V2_PARAMETER_SCHEMA),
      "Multiband Compressor parameters");
    const copied = {};
    for (const key of Object.keys(MBC_V2_PARAMETER_SCHEMA)) {
      const field = MBC_V2_PARAMETER_SCHEMA[key];
      const value = values[key];
      if (field.type === "boolean") {
        if (typeof value !== "boolean") {
          throw new Error(`Multiband Compressor ${key} is invalid.`);
        }
      } else if (field.type === "choice") {
        if (typeof value !== "string" || !field.choices.includes(value)) {
          throw new Error(`Multiband Compressor ${key} is invalid.`);
        }
      } else {
        requireNumber(value, field.minimum, field.maximum,
          `Multiband Compressor ${key}`);
      }
      copied[key] = value;
    }
    if (copied.mid_high_crossover_hz < copied.low_mid_crossover_hz + 10) {
      throw new Error("Multiband Compressor crossovers must stay at least 10 Hz apart.");
    }
    return copied;
  }

  if (sceneSchemaVersion < 14) {
    throw new Error("Multiband Compressor scene parameters require schema v14.");
  }
  const mixSupported = sceneSchemaVersion >= 15;
  const harmonicsSupported = sceneSchemaVersion >= 16;
  requireExactKeys(values,
    harmonicsSupported
      ? ["peak_maximize", "mix", "low_harmonic_mode",
        "mid_harmonic_mode", "high_harmonic_mode"]
      : mixSupported ? ["peak_maximize", "mix"] : ["peak_maximize"],
    "Multiband Compressor parameters");
  if (typeof values.peak_maximize !== "boolean") {
    throw new Error("Multiband Compressor peak maximizer setting is unsupported.");
  }
  const mix = mixSupported
    ? requireNumber(values.mix, 0, 1, "Multiband Compressor Mix")
    : 1;
  const modes = harmonicsSupported
    ? [values.low_harmonic_mode, values.mid_harmonic_mode,
      values.high_harmonic_mode]
    : ["clean", "clean", "clean"];
  if (modes.some((mode) => !["clean", "dist2", "dist3"].includes(mode))) {
    throw new Error("Multiband Compressor harmonic mode is unsupported.");
  }
  const legacy = { peak_maximize: values.peak_maximize };
  if (mixSupported) legacy.mix = mix;
  if (harmonicsSupported) {
    legacy.low_harmonic_mode = modes[0];
    legacy.mid_harmonic_mode = modes[1];
    legacy.high_harmonic_mode = modes[2];
  }
  return legacy;
}

function copyParameters(
  parameters, sceneSchemaVersion, storageSchemaVersion = sceneSchemaVersion,
) {
  requireRecord(parameters, "Scene parameters");
  if ((sceneSchemaVersion >= 30) !== Object.hasOwn(parameters, "am-ring-mod")) {
    throw new Error("AM Ring Mod scene parameters require schema v30.");
  }
  const result = {};
  for (const [effectId, values] of Object.entries(parameters)) {
    if (!Object.hasOwn(PARAMETER_EFFECT_VERSIONS, effectId) ||
        effectId === "clean-boost" || effectId === "post-chain-output-dsp") {
      throw new Error(`Scene parameter dependency '${effectId}' is unsupported.`);
    }
    requireRecord(values, `${effectId} parameters`);
    if (effectId === "grunt-boost-project-authored") {
      requireExactKeys(values, ["gain_db"], "Grunt Boost parameters");
      result[effectId] = { gain_db: requireNumber(values.gain_db, 0, 20, "Grunt Boost", 0.1) };
    } else if (effectId === "dattorro-reverb") {
      requireExactKeys(values, ["mode", "time_seconds", "predelay_ms", "color_percent", "mix_percent"], "Dattorro parameters");
      if (!["room", "plate", "large"].includes(values.mode)) throw new Error("Dattorro mode is unsupported.");
      result[effectId] = {
        mode: values.mode,
        time_seconds: requireNumber(values.time_seconds, 0.2, 10, "Dattorro time"),
        predelay_ms: requireNumber(values.predelay_ms, 0, 100, "Dattorro predelay"),
        color_percent: requireNumber(values.color_percent, 0, 100, "Dattorro color"),
        mix_percent: requireNumber(values.mix_percent, 0, 100, "Dattorro mix"),
      };
    } else if (effectId === "envelope-wah") {
      const ranges = {
        sensitivity: [0, 1], minimum_hz: [20, 5000], maximum_hz: [20, 30000],
        resonance_q: [0.7, 10], level_db: [-24, 12], attack_ms: [0, 2000],
        release_ms: [0, 5000], smoothing_ms: [0, 1000],
      };
      const choices = ["direction", "filter_mode", "voicing"];
      requireExactKeys(values, [...Object.keys(ranges), ...choices], "Envelope Wah parameters");
      if (!["up", "down"].includes(values.direction) ||
          !["lowpass", "bandpass", "highpass"].includes(values.filter_mode) ||
          typeof values.voicing !== "string" || !/^[a-z0-9-]{1,64}$/.test(values.voicing)) {
        throw new Error("Envelope Wah choices are unsupported.");
      }
      result[effectId] = {
        direction: values.direction,
        filter_mode: values.filter_mode,
        voicing: values.voicing,
      };
      for (const [key, [minimum, maximum]] of Object.entries(ranges)) {
        result[effectId][key] = requireNumber(values[key], minimum, maximum, `Envelope Wah ${key}`);
      }
    } else if (effectId === "compressor") {
      const ranges = {
        threshold_db: [-60, 0], ratio: [1, 20], knee_db: [0, 18],
        attack_ms: [0.1, 200], release_ms: [5, 2000], makeup_db: [-12, 18], mix: [0, 1],
      };
      requireExactKeys(values, Object.keys(ranges), "Compressor parameters");
      result[effectId] = {};
      for (const [key, [minimum, maximum]] of Object.entries(ranges)) {
        result[effectId][key] = requireNumber(values[key], minimum, maximum, `Compressor ${key}`);
      }
    } else if (effectId === "guitar-graphic-eq") {
      requireExactKeys(values, ["layout", "bandwidth_mode", "outer_band_mode", "master_q", "gains_db"], "Graphic EQ parameters");
      if (!["five", "seven", "ten"].includes(values.layout) ||
          !["constant", "variable"].includes(values.bandwidth_mode) ||
          !["peaking", "shelving"].includes(values.outer_band_mode) ||
          !Array.isArray(values.gains_db) || values.gains_db.length !== 10) {
        throw new Error("Graphic EQ choices or bands are unsupported.");
      }
      result[effectId] = {
        layout: values.layout,
        bandwidth_mode: values.bandwidth_mode,
        outer_band_mode: values.outer_band_mode,
        master_q: requireNumber(values.master_q, 0.25, 4, "Graphic EQ Q", 0.05),
        gains_db: values.gains_db.map((gain, index) =>
          requireNumber(gain, -12, 12, `Graphic EQ band ${index + 1}`, 0.5)),
      };
    } else if (effectId === "delay") {
      const legacyKeys = [
        "time_ms", "feedback", "mix", "tempo_sync", "bpm", "division",
      ];
      const hasStereoWetWidth = Object.hasOwn(values, "stereo_wet_width");
      const stereoWetWidthAllowed = storageSchemaVersion >= 19;
      const stereoWetWidthRequired = sceneSchemaVersion >= 19;
      const expectedKeys = stereoWetWidthRequired ||
        (hasStereoWetWidth && stereoWetWidthAllowed)
        ? [...legacyKeys, "stereo_wet_width"] : legacyKeys;
      requireExactKeys(values, expectedKeys, "Standard Delay parameters");
      if (typeof values.tempo_sync !== "boolean") {
        throw new Error("Standard Delay tempo sync is unsupported.");
      }
      result[effectId] = {
        time_ms: requireNumber(values.time_ms, 1, 16000, "Standard Delay time", 1),
        feedback: requireNumber(values.feedback, 0, 0.95, "Standard Delay feedback", 0.01),
        mix: requireNumber(values.mix, 0, 1, "Standard Delay mix", 0.01),
        tempo_sync: values.tempo_sync,
        bpm: requireNumber(values.bpm, 20, 300, "Standard Delay BPM", 1),
        division: requireNumber(values.division, 0, 13, "Standard Delay division", 1),
        stereo_wet_width: requireNumber(
          hasStereoWetWidth ? values.stereo_wet_width : 1,
          0, 2, "Standard Delay stereo wet width",
        ),
      };
    } else if (effectId === "tone-tilt") {
      requireExactKeys(values, ["gain_db"], "Tone Tilt parameters");
      result[effectId] = {
        gain_db: requireNumber(values.gain_db, -6, 6, "Tone Tilt gain"),
      };
    } else if (effectId === "am-ring-mod") {
      if (sceneSchemaVersion < 30) {
        throw new Error("AM Ring Mod scene parameters require schema v30.");
      }
      const ranges = {
        rate_hz: [0.1, 2000, 0.1],
        depth: [0, 1, 0.01],
        mix: [0, 1, 0.01],
        level_db: [-24, 12, 0.1],
      };
      requireExactKeys(values, Object.keys(ranges), "AM Ring Mod parameters");
      result[effectId] = {};
      for (const [key, [minimum, maximum, step]] of Object.entries(ranges)) {
        result[effectId][key] = requireNumber(
          values[key], minimum, maximum, `AM Ring Mod ${key}`, step,
        );
      }
    } else if (effectId === "multiband-compressor") {
      result[effectId] = copyMultibandCompressorParameters(
        values, sceneSchemaVersion,
      );
    } else if (effectId === "three-band-drive") {
      if (sceneSchemaVersion < 17) {
        throw new Error("Three-Band Drive scene parameters require schema v17.");
      }
      const ranges = {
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
      const booleans = [
        "low_mute", "mid_mute", "high_mute", "low_solo", "mid_solo",
        "high_solo", "oversampling_4x",
      ];
      const choices = ["mid_character", "high_character"];
      requireExactKeys(values, [...Object.keys(ranges), ...booleans, ...choices],
        "Three-Band Drive parameters");
      if (booleans.some((key) => typeof values[key] !== "boolean") ||
          !["soft", "tube", "grind", "fuzz"].includes(values.mid_character) ||
          !["soft", "tube", "fizz"].includes(values.high_character) ||
          values.mid_high_crossover_hz < values.low_mid_crossover_hz + 100) {
        throw new Error("Three-Band Drive choices or switches are unsupported.");
      }
      result[effectId] = {
        mid_character: values.mid_character,
        high_character: values.high_character,
      };
      for (const [key, [minimum, maximum]] of Object.entries(ranges)) {
        result[effectId][key] = requireNumber(
          values[key], minimum, maximum, `Three-Band Drive ${key}`,
        );
      }
      for (const key of booleans) result[effectId][key] = values[key];
    } else if (effectId === "step-tremolo") {
      if (sceneSchemaVersion < 42) {
        throw new Error("Step Tremolo scene parameters require schema v42.");
      }
      const ranges = {
        rate_hz: [0.05, 20, 0.05],
        depth: [0, 1, 0.01],
        step_count: [1, 16, 1],
        ...Object.fromEntries(Array.from({ length: 16 }, (_, index) => [
          `step_${index + 1}`, [0, 1, 0.01],
        ])),
        transition_ms: [0, 100, 1],
      };
      requireExactKeys(values, Object.keys(ranges), "Step Tremolo parameters");
      result[effectId] = {};
      for (const [key, [minimum, maximum, step]] of Object.entries(ranges)) {
        result[effectId][key] = requireNumber(
          values[key], minimum, maximum, `Step Tremolo ${key}`, step,
        );
      }
    } else if (effectId === "deluxe-looper") {
      if (sceneSchemaVersion < 43) {
        throw new Error("Deluxe Looper scene parameters require schema v43.");
      }
      const ranges = {
        reverse: [0, 1, 1],
        half_speed: [0, 1, 1],
        playback_level: [0, 1, 0.01],
        overdub_decay_db: [-50, 0, 1],
        low_cut_hz: [0, 20000, 1],
        high_cut_hz: [0, 20000, 1],
      };
      requireExactKeys(values, Object.keys(ranges), "Deluxe Looper parameters");
      result[effectId] = {};
      for (const [key, [minimum, maximum, step]] of Object.entries(ranges)) {
        result[effectId][key] = requireNumber(
          values[key], minimum, maximum, `Deluxe Looper ${key}`, step,
        );
      }
      if ([values.low_cut_hz, values.high_cut_hz]
        .some((hz) => hz > 0 && hz < 20)) {
        throw new Error("Deluxe Looper cutoffs must be off or at least 20 Hz.");
      }
    } else if (effectId === "chromatic-pitch-delay") {
      if (sceneSchemaVersion < 44) {
        throw new Error("Chromatic Pitch Delay scene parameters require schema v44.");
      }
      const ranges = {
        pitch_semitones: [-24, 24, 1],
        time_ms: [10, 2000, 1],
        feedback: [0, 0.95, 0.01],
        tone: [0, 1, 0.01],
        mix: [0, 1, 0.01],
        time_mode: [0, 1, 1],
        tempo_bpm: [20, 300, 1],
        tap_division: [0, 13, 1],
        spillover: [0, 1, 1],
      };
      requireExactKeys(values, Object.keys(ranges), "Chromatic Pitch Delay parameters");
      result[effectId] = {};
      for (const [key, [minimum, maximum, step]] of Object.entries(ranges)) {
        result[effectId][key] = requireNumber(
          values[key], minimum, maximum, `Chromatic Pitch Delay ${key}`, step,
        );
      }
    }
  }
  return result;
}

function projectScene(
  scene, index, sceneSchemaVersion, effectSlotCount, allowLegacyOutputDsp,
  allowSpring, allowSpread,
) {
  if (scene === null) return null;
  requireRecord(scene, `Scene ${index + 1}`);
  const sourceSchemaVersion = Object.hasOwn(scene, "source_schema_version")
    ? scene.source_schema_version : sceneSchemaVersion;
  if (!Number.isInteger(sourceSchemaVersion) || sourceSchemaVersion < 10 ||
      sourceSchemaVersion > sceneSchemaVersion) {
    throw new Error(`Scene ${index + 1} has an unsupported source schema version.`);
  }
  if (typeof scene.name !== "string" || !scene.name.trim() || scene.name.length > 32 ||
      !Array.isArray(scene.enabled) || scene.enabled.length !== effectSlotCount ||
      scene.enabled.some((enabled) => typeof enabled !== "boolean")) {
    throw new Error(`Scene ${index + 1} is incomplete or uses a different effect-slot count.`);
  }
  const name = safeSceneName(scene.name.trim(), index);
  const result = {
    name,
    enabled: scene.enabled.slice(),
    source_schema_version: sourceSchemaVersion,
    outputDsp: copyOutputDsp(
      scene.outputDsp, allowLegacyOutputDsp, allowSpring, allowSpread,
    ),
  };
  if (Object.hasOwn(scene, "cleanBoostDb")) {
    result.cleanBoostDb = requireNumber(scene.cleanBoostDb, 0, 24, "Clean Boost", 0.5);
  }
  if (Object.hasOwn(scene, "parameters")) {
    result.parameters = copyParameters(
      scene.parameters, sourceSchemaVersion, sceneSchemaVersion,
    );
  }
  if (sourceSchemaVersion >= 30 &&
      !Object.hasOwn(result.parameters || {}, "am-ring-mod")) {
    throw new Error("Schema v30 scenes require AM Ring Mod settings.");
  }
  return result;
}

function safeSceneName(name, index) {
  return SENSITIVE_TITLE.test(name) || redactDiagnosticText(name) !== name
    ? `Scene ${index + 1}` : name;
}

function projectSceneLibrary(parsed, effectSlotCount) {
  requireRecord(parsed, "Saved scene library");
  if (editor && supportedVersion(parsed.schemaVersion) && parsed.schemaVersion > SCENE_SCHEMA_VERSION) {
    // Only the editor's validated projection may enter a package.
    const slots = editor.parse(parsed);
    slots.forEach((scene, index) => {
      if (!scene) return;
      if (scene.enabled.length !== effectSlotCount) throw new Error("Effect catalog mismatch.");
      scene.name = safeSceneName(scene.name, index);
    });
    if (!slots.some(Boolean)) throw new Error("Save at least one scene first.");
    return { schemaVersion: editor.version, slots };
  }
  if (!supportedVersion(parsed.schemaVersion) || !Array.isArray(parsed.slots) ||
      parsed.slots.length !== 8) {
    throw new Error("Share packs currently require saved browser scene schema v10 through v19. Save or import scenes once to migrate older data.");
  }
  const slots = parsed.slots.map((scene, index) =>
    projectScene(scene, index, parsed.schemaVersion, effectSlotCount,
      parsed.schemaVersion < 11, parsed.schemaVersion >= 12,
      parsed.schemaVersion >= 13));
  if (!slots.some(Boolean)) throw new Error("Save at least one scene before preparing a share file.");
  return { schemaVersion: SCENE_SCHEMA_VERSION, slots };
}

function dependencyReferences(
  sceneLibrary, effectSlots, sourceSchemaVersion = SCENE_SCHEMA_VERSION,
) {
  const parameterEffects = new Set();
  for (const scene of sceneLibrary.slots) {
    if (!scene) continue;
    if (Object.hasOwn(scene, "cleanBoostDb")) parameterEffects.add("clean-boost");
    for (const effectId of Object.keys(scene.parameters || {})) parameterEffects.add(effectId);
    if (scene.drives) parameterEffects.add("drive-blocks");
    if (scene.outputDsp) parameterEffects.add("post-chain-output-dsp");
  }
  return {
    effect_catalog: {
      id: EFFECT_CATALOG_ID,
      version: EFFECT_CATALOG_VERSION,
      slots: effectSlots,
    },
    parameter_effects: [...parameterEffects].sort().map((id) => ({
      id,
      version: parameterEffectVersion(id, sourceSchemaVersion),
    })),
    external_assets: [],
  };
}

export function buildPortableSceneShare(savedText, effectSlots = effectSlotReferences()) {
  if (typeof savedText !== "string" || new TextEncoder().encode(savedText).byteLength > MAX_SHARE_BYTES) {
    throw new Error("Saved scene data exceeds the 128 KiB share limit.");
  }
  const parsed = JSON.parse(savedText);
  const sceneLibrary = projectSceneLibrary(parsed, effectSlots.length);
  const share = {
    format: FORMAT,
    share_schema_version: SHARE_SCHEMA_VERSION,
    schemaVersion: sceneLibrary.schemaVersion,
    dependencies: dependencyReferences(sceneLibrary, effectSlots),
    slots: sceneLibrary.slots,
  };
  let text = JSON.stringify(share, null, 2);
  if (new TextEncoder().encode(text).byteLength > MAX_SHARE_BYTES) text = JSON.stringify(share);
  if (new TextEncoder().encode(text).byteLength > MAX_SHARE_BYTES) {
    throw new Error("The reviewed scene share file would exceed the 128 KiB limit.");
  }
  return { document: share, text };
}

function validateShareDocument(documentValue, currentEffectSlots) {
  requireExactKeys(documentValue, ["format", "share_schema_version", "schemaVersion", "dependencies", "slots"], "Scene share file");
  if (documentValue.format !== FORMAT || documentValue.share_schema_version !== SHARE_SCHEMA_VERSION ||
      !supportedVersion(documentValue.schemaVersion)) {
    throw new Error("This scene share file version is not supported.");
  }
  requireExactKeys(documentValue.dependencies, ["effect_catalog", "parameter_effects", "external_assets"], "Dependencies");
  const dependencies = documentValue.dependencies;
  requireExactKeys(dependencies.effect_catalog, ["id", "version", "slots"], "Effect catalog dependency");
  if (dependencies.effect_catalog.id !== EFFECT_CATALOG_ID ||
      dependencies.effect_catalog.version !== EFFECT_CATALOG_VERSION ||
      stableJson(dependencies.effect_catalog.slots) !== stableJson(currentEffectSlots)) {
    throw new Error("This scene file uses a different effect order; it was not imported.");
  }
  if (!Array.isArray(dependencies.external_assets) || dependencies.external_assets.length !== 0) {
    throw new Error("Scene share files cannot contain external assets or model binaries.");
  }
  if (!Array.isArray(dependencies.parameter_effects) ||
      dependencies.parameter_effects.some((item) => {
        return !isRecord(item) || Object.keys(item).sort().join(",") !== "id,version" ||
          !Object.hasOwn(PARAMETER_EFFECT_VERSIONS, item.id) ||
          parameterEffectVersion(item.id, documentValue.schemaVersion) !== item.version;
      })) {
    throw new Error("Scene share file has an unsupported parameter dependency.");
  }
  const sceneLibrary = projectSceneLibrary({
    schemaVersion: documentValue.schemaVersion,
    slots: documentValue.slots,
  }, currentEffectSlots.length);
  const expected = dependencyReferences(
    sceneLibrary, currentEffectSlots, documentValue.schemaVersion,
  );
  if (stableJson(dependencies) !== stableJson(expected)) {
    throw new Error("Scene dependency references do not match the saved settings.");
  }
  return sceneLibrary;
}

export async function importPortableSceneShare(documentValue, currentEffectSlots = effectSlotReferences()) {
  const sceneLibrary = validateShareDocument(documentValue, currentEffectSlots);
  if (editor) return editor.save(JSON.stringify(sceneLibrary));
  const input = document.querySelector("#effect-scene-import-file");
  if (!input || typeof DataTransfer !== "function") {
    throw new Error("This browser cannot hand the validated scenes to the app importer.");
  }
  const transfer = new DataTransfer();
  transfer.items.add(new File([
    JSON.stringify(sceneLibrary),
  ], "multifx-shared-scenes-v19.json", { type: "application/json" }));
  input.files = transfer.files;
  input.dispatchEvent(new Event("change", { bubbles: true }));
  return { populatedSlots: sceneLibrary.slots.filter(Boolean).length };
}

function initializeSceneShare() {
  const previewButton = document.querySelector("#scene-share-preview");
  if (!previewButton) return;
  const review = document.querySelector("#scene-share-reviewed");
  const download = document.querySelector("#scene-share-download");
  const preview = document.querySelector("#scene-share-preview-content");
  const status = document.querySelector("#scene-share-status");
  const importButton = document.querySelector("#scene-share-import-button");
  const importFile = document.querySelector("#scene-share-import-file");
  const sceneSaveButton = document.querySelector("#effect-scene-save");
  const sceneImportFile = document.querySelector("#effect-scene-import-file");
  const incoming = document.querySelector("#scene-incoming");
  const outgoing = document.querySelector("#scene-outgoing");
  const choices = document.querySelector("#scene-choices");
  const selectAll = document.querySelector("#scene-select-all");
  const apply = document.querySelector("#scene-apply");
  let pending = null;
  let generation = 0;
  let reviewedText = null;
  let reviewedSource = null;

  const invalidate = (message) => {
    generation++;
    pending = null;
    if (incoming) {
      incoming.hidden = true;
      outgoing.hidden = false;
      choices.replaceChildren();
      apply.disabled = true;
    }
    reviewedText = null;
    reviewedSource = null;
    preview.textContent = "No share file is ready.";
    review.checked = false;
    review.disabled = true;
    download.disabled = true;
    if (message) status.textContent = message;
  };

  function updateSelection() {
    const count = pending.rows.filter(row => row.checked).length;
    selectAll.textContent = count === pending.rows.length ? "Clear selection" : "Select all";
    apply.disabled = !count;
    apply.textContent = count ? `Import selected (${count})` : "Import selected";
  }

  function reviewImport(pack) {
    const library = validateShareDocument(pack, effectSlotReferences());
    const source = savedLibrary();
    const slots = source === null ? Array(8).fill(null) : editor.parse(JSON.parse(source));
    const rows = [];
    library.slots.forEach((scene, i) => {
      if (!scene) return;
      const label = document.createElement("label");
      const row = document.createElement("input");
      row.type = "checkbox";
      row.value = String(i);
      row.checked = !slots[i];
      const title = document.createElement("span");
      title.textContent = `${i + 1}. ${scene.name}`;
      const detail = document.createElement("small");
      detail.textContent = slots[i] ? `Replaces ${slots[i].name}` : "Empty slot";
      title.append(detail);
      label.append(row, title);
      choices.append(label);
      rows.push(row);
    });
    pending = { source, slots, library, rows };
    status.textContent = "Select scenes to import. Unchecked slots stay unchanged.";
    incoming.hidden = false;
    outgoing.hidden = true;
    updateSelection();
    selectAll.focus({ preventScroll: true });
    status.scrollIntoView({ block: "start" });
  }

  choices?.addEventListener("change", updateSelection);
  selectAll?.addEventListener("click", () => {
    const check = pending.rows.some(row => !row.checked);
    for (const row of pending.rows) row.checked = check;
    updateSelection();
  });
  document.querySelector("#scene-cancel")?.addEventListener("click", () => {
    invalidate("Import cancelled. Saved scenes are unchanged.");
    importButton.focus();
  });
  apply?.addEventListener("click", () => {
    if (!pending) return;
    try {
      if (savedLibrary() !== pending.source) {
        invalidate("Saved scenes changed. Reopen the file to review the new slots.");
        importButton.focus();
        return;
      }
      const slots = pending.slots.slice();
      const selected = pending.rows.filter(row => row.checked);
      if (!selected.length) return;
      for (const row of selected) slots[row.value] = pending.library.slots[row.value];
      editor.save(JSON.stringify({ schemaVersion: editor.version, slots }));
      invalidate(`Imported ${selected.length} scene${selected.length === 1 ? "" : "s"}. Choose a slot and press Load scene to hear it.`);
      importButton.focus();
    } catch (error) {
      status.textContent = `Could not import scenes. ${error.message}`;
    }
  });

  previewButton.addEventListener("click", () => {
    invalidate();
    try {
      const savedText = savedLibrary();
      if (savedText === null) throw new Error("Save at least one scene before preparing a share file.");
      const { text, document: pack } = buildPortableSceneShare(savedText);
      preview.textContent = text;
      reviewedText = text;
      reviewedSource = savedText;
      review.checked = false;
      review.disabled = false;
      download.disabled = true;
      const titles = pack.slots.flatMap((slot, i) => slot ? [`${i + 1}. ${slot.name}`] : []);
      status.textContent = `${Math.ceil(new TextEncoder().encode(text).byteLength / 1024)} KiB · ${titles.join(" · ")}`;
    } catch (error) {
      preview.textContent = "No share file is ready.";
      invalidate(error instanceof Error ? error.message : "Could not prepare scene share file.");
    }
  });

  review.addEventListener("change", () => {
    download.disabled = !reviewedText || !review.checked;
  });

  download.addEventListener("click", () => {
    if (!reviewedText || !review.checked || preview.textContent !== reviewedText) {
      invalidate("Review the current preview before downloading.");
      return;
    }
    try {
      if (savedLibrary() !== reviewedSource) {
        invalidate("Saved scenes changed. Prepare a fresh preview.");
        return;
      }
    } catch {
      invalidate("Storage unavailable. Prepare a fresh preview when storage returns.");
      return;
    }
    const blob = new Blob([reviewedText], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "multifx-scene-share-v1.json";
    anchor.hidden = true;
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 0);
    status.textContent = "Downloaded the reviewed scene file locally. It was not sent.";
  });

  importButton.addEventListener("click", () => importFile.click());
  importFile.addEventListener("change", async () => {
    const file = importFile.files?.[0];
    importFile.value = "";
    if (!file) return;
    invalidate();
    const request = generation;
    if (file.size > MAX_SHARE_BYTES) {
      status.textContent = "Scene share file exceeds the 128 KiB limit.";
      return;
    }
    try {
      const text = await file.text();
      if (generation !== request) return;
      const documentValue = JSON.parse(text);
      if (editor) return reviewImport(documentValue);
      const result = await importPortableSceneShare(documentValue, effectSlotReferences());
      status.textContent = `Validated ${result.populatedSlots} scene${result.populatedSlots === 1 ? "" : "s"}; the app importer is checking each setting.`;
    } catch (error) {
      if (generation !== request) return;
      status.textContent = error instanceof Error
        ? `Import rejected; saved scenes are unchanged: ${error.message}`
        : "Import rejected; saved scenes are unchanged.";
    }
  });

  sceneSaveButton?.addEventListener("click", () => invalidate("Saved scenes changed; prepare a fresh preview."));
  sceneImportFile?.addEventListener("change", () => invalidate("Prepare a fresh preview before downloading."));
  window.addEventListener("storage", (event) => {
    if (storageKeys().includes(event.key) || event.key === null) {
      invalidate("Saved scenes changed in another tab; prepare a fresh preview.");
    }
  });
}

initializeSceneShare();
