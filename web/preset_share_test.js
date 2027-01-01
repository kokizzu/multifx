import {
  buildPortablePresetShare,
  parsePortablePresetShare,
  validatePortablePresetShare,
} from "./preset_share.js";
import {
  buildBrowserPresetDiagnosticSummary,
  sanitizeBrowserPresetDiagnosticSummary,
} from "./preset_diagnostic.js";

import { NUMERIC_SCHEMAS } from "./preset_process_order.mjs";
const result = document.querySelector("#browser-test-result");

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function chooseFile(input, content, name) {
  const transfer = new DataTransfer();
  transfer.items.add(new File([content], name, { type: "application/json" }));
  input.files = transfer.files;
  input.dispatchEvent(new Event("change", { bubbles: true }));
}

const outputDsp = {
  modulation: {
    enabled: true,
    type: "phaser",
    voices: {
      chorus: { rate_hz: 1, depth_percent: 35, level_percent: 35 },
      tremolo: { rate_hz: 4, depth_percent: 55, level_percent: 100 },
      phaser: { rate_hz: 0.6, depth_percent: 55, level_percent: 65 },
      flanger: { rate_hz: 0.25, depth_percent: 35, level_percent: 35 },
    },
  },
  delay: { enabled: false, time_ms: 320, feedback_percent: 25, mix_percent: 18 },
};
const outputDspV4 = {
  ...clone(outputDsp),
  reverb: {
    enabled: true, mode: "plate", time_seconds: 2.4,
    predelay_ms: 18, color_percent: 52, mix_percent: 28,
  },
};
const outputDspV5 = {
  ...clone(outputDspV4),
  reverb: { ...clone(outputDspV4.reverb), mode: "spring" },
};
const outputDspV6 = {
  ...clone(outputDspV5),
  spread: {
    enabled: true, offset_ms: 12.5, wobble_percent: 37,
    crossover_hz: 165, mix_percent: 85, wobble_enabled: true,
    crossover_enabled: true, diffuse_enabled: false,
  },
};

const presetV3 = {
  format: "multifx.preset",
  schema_version: 3,
  id: "private-user-preset",
  name: "/home/private-user/private-rig.json",
  revision: 7,
  routing: { mode: "serial", input_layout: "stereo", output_layout: "stereo" },
  tempo: { bpm: 120, sync: false },
  quality: { profile: "balanced", oversampling: 1 },
  stages: [
    {
      id: "private-stage-boost",
      effect_id: "clean-boost",
      effect_version: 1,
      enabled: true,
      parameters: [{ id: "gain_db", type: "number", value: 6 }],
    },
    {
      id: "private-stage-delay",
      effect_id: "delay",
      effect_version: 1,
      enabled: true,
      parameters: [
        { id: "time_ms", type: "number", value: 350 },
        { id: "feedback", type: "number", value: 0.25 },
        { id: "mix", type: "number", value: 0.25 },
      ],
    },
    {
      id: "private-stage-dattorro",
      effect_id: "dattorro-reverb",
      effect_version: 1,
      enabled: false,
      parameters: [
        { id: "mode", type: "choice", value: "plate" },
        { id: "time_seconds", type: "number", value: 1.5 },
        { id: "predelay_ms", type: "number", value: 12 },
        { id: "color_percent", type: "number", value: 40 },
        { id: "mix_percent", type: "number", value: 15 },
      ],
    },
  ],
  assets: [],
  controllers: [],
  scenes: [{
    id: "private-scene-id",
    name: "person@example.test",
    overrides: [{
      stage_id: "private-stage-delay",
      enabled: false,
      parameters: [{ id: "feedback", type: "number", value: 0.5 }],
    }],
    output_dsp: clone(outputDsp),
  }],
  output_dsp: clone(outputDsp),
};

const presetV2 = {
  ...clone(presetV3),
  schema_version: 2,
  id: "private-v2-preset",
  name: "Private v2 rig",
  output_dsp: undefined,
};
delete presetV2.output_dsp;
delete presetV2.scenes[0].output_dsp;
const presetV4 = {
  ...clone(presetV3),
  schema_version: 4,
  id: "private-v4-preset",
  name: "Private v4 rig",
  output_dsp: clone(outputDspV4),
};
presetV4.scenes[0].output_dsp = clone(outputDspV4);
const presetV5 = {
  ...clone(presetV4),
  schema_version: 5,
  id: "private-v5-preset",
  name: "Private v5 rig",
  output_dsp: clone(outputDspV5),
};
presetV5.scenes[0].output_dsp = clone(outputDspV5);
const presetV6 = {
  ...clone(presetV5),
  schema_version: 6,
  id: "private-v6-preset",
  name: "Private v6 rig",
  output_dsp: clone(outputDspV6),
};
presetV6.scenes[0].output_dsp = clone(outputDspV6);
const presetV7 = {
  ...clone(presetV6),
  schema_version: 7,
  id: "private-v7-preset",
  name: "Private v7 rig",
};
const presetV8 = clone(presetV7);
presetV8.schema_version = 8;
presetV8.id = "private-v8-preset";
presetV8.name = "Private v8 rig";
presetV8.stages.splice(2, 0, {
  id: "private-mbc-stage",
  effect_id: "multiband-compressor",
  effect_version: 1,
  enabled: true,
  parameters: [{ id: "peak_maximize", type: "boolean", value: true }],
});
presetV8.scenes[0].overrides.push({
  stage_id: "private-mbc-stage",
  enabled: true,
  parameters: [{ id: "peak_maximize", type: "boolean", value: false }],
});
const presetV9 = clone(presetV8);
presetV9.schema_version = 9;
presetV9.id = "private-v9-preset";
presetV9.name = "Private v9 rig";
presetV9.stages[2].parameters.push({ id: "mix", type: "number", value: 0.4 });
presetV9.scenes[0].overrides.at(-1).parameters.push({
  id: "mix", type: "number", value: 0.25,
});
const presetV10 = clone(presetV9);
presetV10.schema_version = 10;
presetV10.id = "private-v10-preset";
presetV10.name = "Private v10 rig";
presetV10.stages[2].parameters.push(
  { id: "low_harmonic_mode", type: "choice", value: "clean" },
  { id: "mid_harmonic_mode", type: "choice", value: "dist2" },
  { id: "high_harmonic_mode", type: "choice", value: "dist3" },
);
presetV10.scenes[0].overrides.at(-1).parameters.push(
  { id: "mid_harmonic_mode", type: "choice", value: "dist3" },
);
presetV10.stages.push({
  id: "private-three-band-stage",
  effect_id: "three-band-drive",
  effect_version: 1,
  enabled: true,
  parameters: [
    { id: "low_mid_crossover_hz", type: "number", value: 220 },
    { id: "mid_high_crossover_hz", type: "number", value: 3100 },
    { id: "mid_drive", type: "number", value: 1.25 },
    { id: "high_drive", type: "number", value: 2.5 },
    { id: "low_level_db", type: "number", value: -1.5 },
    { id: "mid_level_db", type: "number", value: 0.5 },
    { id: "high_level_db", type: "number", value: 2 },
    { id: "low_mute", type: "boolean", value: false },
    { id: "mid_mute", type: "boolean", value: true },
    { id: "high_mute", type: "boolean", value: false },
    { id: "low_solo", type: "boolean", value: false },
    { id: "mid_solo", type: "boolean", value: true },
    { id: "high_solo", type: "boolean", value: false },
    { id: "mid_character", type: "choice", value: "tube" },
    { id: "high_character", type: "choice", value: "fizz" },
    { id: "oversampling_4x", type: "boolean", value: true },
    { id: "post_eq_80_hz_db", type: "number", value: 0.5 },
    { id: "post_eq_180_hz_db", type: "number", value: 1 },
    { id: "post_eq_400_hz_db", type: "number", value: -0.5 },
    { id: "post_eq_800_hz_db", type: "number", value: 2 },
    { id: "post_eq_1600_hz_db", type: "number", value: -1 },
    { id: "post_eq_3000_hz_db", type: "number", value: 1.5 },
    { id: "post_eq_5000_hz_db", type: "number", value: -2 },
  ],
});
presetV10.scenes[0].overrides.push({
  stage_id: "private-three-band-stage",
  enabled: false,
  parameters: [
    { id: "mid_character", type: "choice", value: "fuzz" },
    { id: "mid_mute", type: "boolean", value: false },
  ],
});

const MBC_V2_VALUES = {
  low_mid_crossover_hz: 350,
  mid_high_crossover_hz: 4200,
  crossover_slope: "12db-per-octave",
  auto_attack_release: true,
  low_threshold_db: -36,
  low_ratio: 4,
  low_knee_db: 3,
  low_attack_ms: 2,
  low_release_ms: 80,
  low_level_db: 1.5,
  low_detector: "peak",
  low_muted: false,
  mid_threshold_db: -25,
  mid_ratio: 3.5,
  mid_knee_db: 6,
  mid_attack_ms: 8,
  mid_release_ms: 120,
  mid_level_db: -1,
  mid_detector: "rms",
  mid_muted: true,
  high_threshold_db: -30,
  high_ratio: 5,
  high_knee_db: 1,
  high_attack_ms: 0.5,
  high_release_ms: 60,
  high_level_db: 2.5,
  high_detector: "peak",
  high_muted: false,
  output_level_db: 3,
  balance_percent: -25,
  bypass_mode: "mute",
  cross_band_link: 0.65,
  low_band_audio_high_pass: true,
  peak_maximize: true,
  mix: 0.4,
  low_harmonic_mode: "dist2",
  mid_harmonic_mode: "clean",
  high_harmonic_mode: "dist3",
};
const MBC_V2_BOOLEAN_IDS = new Set([
  "auto_attack_release", "low_muted", "mid_muted", "high_muted",
  "low_band_audio_high_pass", "peak_maximize",
]);
const MBC_V2_CHOICE_IDS = new Set([
  "crossover_slope", "low_detector", "mid_detector", "high_detector",
  "bypass_mode", "low_harmonic_mode", "mid_harmonic_mode",
  "high_harmonic_mode",
]);
const MBC_V2_PARAMETERS = Object.entries(MBC_V2_VALUES).map(([id, value]) => ({
  id,
  type: MBC_V2_BOOLEAN_IDS.has(id) ? "boolean"
    : MBC_V2_CHOICE_IDS.has(id) ? "choice" : "number",
  value,
}));
const presetV11 = clone(presetV10);
presetV11.schema_version = 11;
presetV11.id = "private-v11-preset";
presetV11.name = "Private v11 rig";
presetV11.stages[2].effect_version = 2;
presetV11.stages[2].parameters = clone(MBC_V2_PARAMETERS);
presetV11.scenes[0].overrides[1].parameters = [
  { id: "low_mid_crossover_hz", type: "number", value: 500 },
  { id: "peak_maximize", type: "boolean", value: false },
  { id: "mid_harmonic_mode", type: "choice", value: "dist3" },
];
const monoGuitarSynthValues = {
  waveform: "pwm",
  mix: 0.4,
  level: 0.85,
  gate_threshold_db: -36,
  attack_ms: 12,
  release_ms: 300,
  portamento_ms: 24,
  arpeggiator_enabled: true,
  arpeggiator_steps: 5,
  arpeggiator_division: "free",
  arpeggiator_tempo_bpm: 300,
  arpeggiator_gate_percent: 55,
  arpeggiator_release_ms: 12,
  arpeggiator_free_step_ms: 700,
  ...Object.fromEntries(Array.from({ length: 16 }, (_, index) => [
    "arp_step_" + (index + 1) + "_semitones", index === 15 ? 24 : index - 3,
  ])),
};
const monoGuitarSynthStage = {
  id: "private-mono-guitar-synth-stage",
  effect_id: "mono-guitar-synth",
  effect_version: 1,
  enabled: true,
  parameters: Object.entries(monoGuitarSynthValues).map(([id, value]) => ({
    id,
    type: typeof value === "boolean" ? "boolean"
      : typeof value === "number" ? "number" : "choice",
    value,
  })),
};
const monoSynthInsertIndex = presetV11.stages.findIndex((stage) =>
  ["grunt-boost-project-authored", "dattorro-reverb", "three-band-drive"]
    .includes(stage.effect_id));
assert(monoSynthInsertIndex >= 0,
  "Schema-v11 fixture must place Mono Guitar Synth before higher-index stages.");
presetV11.stages.splice(monoSynthInsertIndex, 0, monoGuitarSynthStage);
presetV11.scenes[0].overrides.push({
  stage_id: monoGuitarSynthStage.id,
  enabled: false,
  parameters: [
    { id: "waveform", type: "choice", value: "square" },
    { id: "arpeggiator_enabled", type: "boolean", value: false },
    { id: "arp_step_16_semitones", type: "number", value: -24 },
  ],
});
const bassAttackSoftenerValues = {
  sensitivity: 3.75,
  softening: 0.8,
  tone_hz: 3200,
  mix: 1,
  level_db: -1.5,
  smoothing_ms: 20,
};
const bassAttackSoftenerStage = {
  id: "private-bass-attack-softener-stage",
  effect_id: "bass-attack-softener",
  effect_version: 1,
  enabled: true,
  parameters: Object.entries(bassAttackSoftenerValues).map(([id, value]) => ({
    id, type: "number", value,
  })),
};
const bassAttackSoftenerInsertIndex = presetV11.stages.findIndex((stage) =>
  stage.effect_id === "nam-amp");
presetV11.stages.splice(bassAttackSoftenerInsertIndex < 0
  ? presetV11.stages.length : bassAttackSoftenerInsertIndex,
0, bassAttackSoftenerStage);
presetV11.scenes[0].overrides.push({
  stage_id: bassAttackSoftenerStage.id,
  enabled: false,
  parameters: [
    { id: "sensitivity", type: "number", value: 2.5 },
    { id: "softening", type: "number", value: 0.65 },
    { id: "tone_hz", type: "number", value: 2400 },
    { id: "mix", type: "number", value: 0.75 },
    { id: "level_db", type: "number", value: -3 },
    { id: "smoothing_ms", type: "number", value: 15 },
  ],
});
const pickBurstValues = {
  threshold_db: -31,
  decay_ms: 540,
  power: 0.62,
  tone_hz: 4600,
  mix: 0.8,
  level_db: -2,
};
const pickBurstStage = {
  id: "private-pick-burst-stage",
  effect_id: "pick-burst",
  effect_version: 1,
  enabled: false,
  parameters: Object.entries(pickBurstValues).map(([id, value]) => ({
    id, type: "number", value,
  })),
};
const presetV12 = clone(presetV11);
presetV12.schema_version = 12;
presetV12.id = "private-v12-preset";
presetV12.name = "Private v12 rig";
const pickBurstInsertIndex = presetV12.stages.findIndex((stage) =>
  stage.effect_id === "nam-amp");
presetV12.stages.splice(pickBurstInsertIndex < 0
  ? presetV12.stages.length : pickBurstInsertIndex, 0, pickBurstStage);
presetV12.scenes[0].overrides.push({
  stage_id: pickBurstStage.id,
  enabled: true,
  parameters: [
    { id: "threshold_db", type: "number", value: -28 },
    { id: "decay_ms", type: "number", value: 430 },
  ],
});
const presetThreeBandFirV2 = clone(presetV11);
presetThreeBandFirV2.id = "private-fir-v2-preset";
presetThreeBandFirV2.name = "Private FIR v2 rig";
const threeBandFirStage = presetThreeBandFirV2.stages.find((stage) =>
  stage.effect_id === "three-band-drive");
threeBandFirStage.effect_version = 2;
threeBandFirStage.parameters.push({
  id: "custom_cabinet_ir_enabled", type: "boolean", value: false,
});
threeBandFirStage.cabinet_fir_coefficients = [0.5, -0.125, 0.03125, 0];
threeBandFirStage.cabinet_fir_sample_rate_hz = 48000;
const threeBandFirScene = presetThreeBandFirV2.scenes[0].overrides.find(
  (override) => override.stage_id === threeBandFirStage.id,
);
threeBandFirScene.parameters.push({
  id: "custom_cabinet_ir_enabled", type: "boolean", value: true,
});

function extendedRig() {
  const rig = clone(presetV12);
  const swell = {
    id: "stage.swell", effect_id: "auto-swell-delay", effect_version: 1, enabled: true,
    parameters: Object.entries({
      time_ms: 280, feedback: 0.45, mix: 0.65, time_mode: 1, tap_division: 7, tempo_bpm: 150,
      swell_ms: 120, mod: 0.22, tone: 0.8, sense_db: -60, taper: 2, dry: 0, spillover: 1,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const shuffle = {
    id: "stage.shuffle", effect_id: "shuffling-looper", effect_version: 1, enabled: true,
    parameters: Object.entries({
      slices: 6, sequence_length: 12, shuffle: 0.65, pitch_probability: 0.35,
      reverse_probability: 0.2, repeat_probability: 0.3, smoothing: 0.15, sequence_drift: 0.1,
      playback: 0.75, low_cut_hz: 20, high_cut_hz: 8500, interval1_semitones: -7,
      interval2_semitones: 5, quantize_recording: 1, tempo_bpm: 108,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const tenTap = {
    id: "stage.ten", effect_id: "ten-tap-delay", effect_version: 1, enabled: true,
    parameters: Object.entries({
      tap_count: 2, delay_time_ms: 170, tempo_bpm: 120, division: 11, decay_percent: 50,
      shuffle_percent: 50, spread_percent: 50, ratio_percent: 80, pan_shape: 0,
      pan_alpha_percent: 100, low_cut_hz: 0, high_cut_hz: 20000, mix: 1, level_db: -0.5, mono: 0,
      tap_1_db: 0, tap_2_db: -6, tap_3_db: 0, tap_4_db: 0, tap_5_db: 0, tap_6_db: 0,
      tap_7_db: 0, tap_8_db: 0, tap_9_db: 0, tap_10_db: -12, global_mix_enabled: 0, global_mix_offset: 25,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const pan = {
    id: "stage.pan", effect_id: "auto-pan", effect_version: 1, enabled: true,
    parameters: Object.entries({
      rate_hz: 1.75, depth: 0.85, waveform: 2, tempo_sync: 1, tempo_bpm: 120, division: 8,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const mega = {
    id: "stage.mega", effect_id: "megatap-delay", effect_version: 1, enabled: true,
    parameters: Object.entries({
      delay_time_ms: 200, tap_count: 2, time_alpha: 1, time_randomize_percent: 0,
      amplitude_shape: 0, amplitude_alpha: 1, amplitude_randomize_percent: 0,
      pan_shape: 1, pan_alpha_percent: 100, stereo_spread_percent: -35, predelay_ms: 25,
      feedback: 0.35, feedback_tap: 1, low_cut_hz: 0, high_cut_hz: 20000, diffusion_mix: 0.4,
      diffusion_time_ms: 8, diffusion_lfo_rate_hz: 0.5, diffusion_lfo_depth_ms: 0.1,
      envelope_threshold_db: -70, envelope_attack_ms: 125, envelope_release_ms: 15,
      input_gain_db: 1.5, mix: 0.35, level_db: -0.5, input_select: 1, envelope_enabled: 1,
      global_mix_enabled: 1, global_mix_offset: 0.15,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const deEsser = {
    id: "stage.deesser", effect_id: "de-esser", effect_version: 1, enabled: true,
    parameters: Object.entries({
      detector_frequency_hz: 2400, detector_q: 0.8, threshold_dbfs: -68,
      max_reduction_db: 15.5, attack_ms: 0, release_ms: 50,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const dual = {
    id: "stage.dual", effect_id: "dual-engine-distortion", effect_version: 1, enabled: true,
    parameters: Object.entries({
      gain_a: 0.2, tone_a: 0.4, gain_b: 0.8, tone_b: 0.6,
      blend: 0.3, mode: 0, bass_boost: 1, level_db: -6.5,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const vibe = {
    id: "stage.vibe", effect_id: "vibe", effect_version: 1, enabled: true,
    parameters: Object.entries({
      rate_hz: 4, depth: 0.65, trem: 0.8, stages: 1, spread: 1, level: 0.9,
      rate_mode: 0, note_division: 7, tempo_bpm: 180,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const multi = {
    id: "stage.multi", effect_id: "multi-delay", effect_version: 1, enabled: true,
    parameters: Object.entries(NUMERIC_SCHEMAS["multi-delay"])
      .map(([id, spec]) => ({ id, type: "number", value: spec.defaultValue })),
  };
  const porta = {
    id: "stage.porta", effect_id: "porta-preamp", effect_version: 1, enabled: true,
    parameters: Object.entries({ gain_1_db: 21.5, gain_2_db: 9, bass_db: 3.5, treble_db: -2, level_db: -7.5 })
      .map(([id, value]) => ({ id, type: "number", value })),
  };
  const sequence = {
    id: "stage.sequence", effect_id: "pitch-sequence", effect_version: 1, enabled: true,
    parameters: Object.entries(NUMERIC_SCHEMAS["pitch-sequence"]).map(([id, spec]) => ({
      id, type: "number", value: id === "mode_16" ? 2 : id === "shift_16" ? -12 : spec.defaultValue,
    })),
  };
  const rhythm = {
    id: "stage.rhythm", effect_id: "rhythm-tap-delay", effect_version: 1, enabled: true,
    parameters: Object.entries(NUMERIC_SCHEMAS["rhythm-tap-delay"]).map(([id, spec]) => ({
      id, type: "number", value: id === "interval_10" ? 1900 : id === "tap_10_db" ? -12 : spec.defaultValue,
    })),
  };
  const plex = {
    id: "stage.plex", effect_id: "plex-delay", effect_version: 1, enabled: true,
    parameters: Object.entries(NUMERIC_SCHEMAS["plex-delay"]).map(([id, spec]) => ({
      id, type: "number",
      value: id === "line_8_time_ms" ? 1500 :
        id === "line_8_pitch_detune_cents" ? 23 : spec.defaultValue,
    })),
  };
  const polyPitch = {
    id: "stage.poly-pitch", effect_id: "poly-pitch", effect_version: 1, enabled: true,
    parameters: Object.entries({
      mode: 2, pitch_semitones: -12, expression_target_semitones: 12,
      expression_position_percent: 0, mix: 1, level_db: 0,
      global_mix_enabled: 1, global_mix_offset_pp: -20,
      pre_drop_pitch_semitones: 7.5, pre_drop_mix: 0.7,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const divisions = Array.from({ length: 10 }, (_, i) => ({ id: "interval_" + (i + 1), type: "number", value: i + 1 }));
  rig.schema_version = 13;
  rig.stages = [swell, shuffle, tenTap, pan, mega, deEsser, dual, vibe, multi, porta, sequence, rhythm, plex, polyPitch];
  rig.scenes[0].overrides = [
    { stage_id: swell.id, enabled: true, parameters: [{ id: "dry", type: "number", value: 1 }] },
    { stage_id: tenTap.id, enabled: true, parameters: [{ id: "tap_count", type: "number", value: 10 }] },
    { stage_id: shuffle.id, enabled: true, parameters: [{ id: "playback", type: "number", value: 0 }] },
    { stage_id: pan.id, enabled: true, parameters: [{ id: "tempo_sync", type: "number", value: 0 }] },
    { stage_id: mega.id, enabled: true, parameters: [
      { id: "tap_count", type: "number", value: 64 }, { id: "feedback_tap", type: "number", value: 64 },
    ] },
    { stage_id: deEsser.id, enabled: true, parameters: [{ id: "max_reduction_db", type: "number", value: 0 }] },
    { stage_id: dual.id, enabled: true, parameters: [{ id: "mode", type: "number", value: 1 }] },
    { stage_id: vibe.id, enabled: true, parameters: [{ id: "rate_mode", type: "number", value: 1 }] },
    { stage_id: multi.id, enabled: true, parameters: multi.parameters.map(p =>
      p.id === "topology" ? { ...p, value: 5 } :
      p.id === "diffusor_master_feedback" ? { ...p, value: 180 } : p) },
    { stage_id: porta.id, enabled: true, parameters: [{ id: "level_db", type: "number", value: -24 }] },
    { stage_id: sequence.id, enabled: true, parameters: [
      { id: "steps", type: "number", value: 16 }, { id: "run", type: "number", value: 1 },
    ] },
    { stage_id: rhythm.id, enabled: true, parameters: [
      { id: "quantize", type: "number", value: 11 }, ...divisions,
    ] },
    { stage_id: plex.id, enabled: true, parameters: [
      { id: "pitch_mode", type: "number", value: 2 },
      { id: "active_lines", type: "number", value: 8 },
      { id: "line_8_time_mode", type: "number", value: 1 },
      { id: "line_8_division", type: "number", value: 11 },
      { id: "line_8_pitch_shift_semitones", type: "number", value: -12 },
      { id: "line_8_pitch_detune_cents", type: "number", value: 23 },
      { id: "mix_percent", type: "number", value: 63 },
    ] },
    { stage_id: polyPitch.id, enabled: true, parameters: [
      { id: "pitch_semitones", type: "number", value: -7 },
    ] },
  ];
  return rig;
}

function delayRig() {
  const rig = clone(presetV12);
  const filtered = {
    id: "stage.filtered", effect_id: "filtered-delay", effect_version: 1, enabled: true,
    parameters: Object.entries({ time_ms: 417, feedback: 0.42, mix: 0.35, low_cut_hz: 240,
      high_cut_hz: 4500, time_mode: 1, tempo_bpm: 120, division: 13,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const sweep = {
    id: "stage.sweep", effect_id: "sweep-delay", effect_version: 1, enabled: true,
    parameters: Object.entries({ time_ms: 420, feedback: 0.25, mix: 0.35, start_hz: 4800, stop_hz: 300,
      resonance_q: 2.5, rate_hz: 1.25, waveform: 1, phase_degrees: 180, filter_type: 2,
      sweep_rate_mode: 1, sweep_tempo_bpm: 100, sweep_tempo_division: 2,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const formant = {
    id: "stage.formant", effect_id: "formant-filter", effect_version: 1, enabled: true,
    parameters: Object.entries({ vowel_position: 1.5, resonance_q: 5.5, mix: 0.78, level_db: -2,
      three_vowel_morph: 1, start_vowel: 0, middle_vowel: 2, end_vowel: 7, control_percent: 65,
      balance_percent: -25, control_source: 2, control_lfo_waveform: 1, control_lfo_rate_hz: 1.25,
      control_lfo_min_percent: 12, control_lfo_max_percent: 86, bypass_mode: 0, control_expression_position: 0.72,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const dimension = {
    id: "stage.dimension", effect_id: "dimension-chorus", effect_version: 1, enabled: true,
    parameters: Object.entries({ version: 1, mode: 9, mix: 0.65, level_db: -3.5 })
      .map(([id, value]) => ({ id, type: "number", value })),
  };
  const triple = {
    id: "stage.triple", effect_id: "triple-double-chorus", effect_version: 1, enabled: true,
    parameters: Object.entries({ preset_switch: 1, manual_switch: 0, rate_hz: 1.25, left_depth_ms: 10,
      center_depth_ms: 6, right_depth_ms: 14, feedback: -0.2, sparkle: 0.65, stereo_switch: 1 })
      .map(([id, value]) => ({ id, type: "number", value })),
  };
  const resonator = {
    id: "stage.four", effect_id: "four-band-resonator", effect_version: 1, enabled: true,
    parameters: Object.entries({
      mode: 0, chord: 6, master_frequency: 1.25,
      band_1_frequency_hz: 110, band_2_frequency_hz: 330, band_3_frequency_hz: 220,
      band_4_frequency_hz: 329.63, chord_root_frequency_hz: 196, band_1_feedback: 0.75,
      band_2_feedback: 0.75, band_3_feedback: 0.75, band_4_feedback: 0.75,
      band_1_q: 2, band_2_q: 2, band_3_q: 2,
      band_4_q: 2, band_1_level: 0.5, band_2_level: 0.5,
      band_3_level: 0.5, band_4_level: 0.5, band_1_pan: -0.75,
      band_2_pan: -0.25, band_3_pan: 0.25, band_4_pan: 0.75,
      band_1_filter_location: 0, band_2_filter_location: 1, band_3_filter_location: 1,
      band_4_filter_location: 1, input_mode: 0, master_level: 1,
      master_pan: -0.5, master_feedback: 1, master_q: 1,
      mix: 0.65, input_gain_db: 0, bypass_mode: 0,
      output_level_db: -3, balance_percent: 0, global_mix_enabled: 1,
      global_mix_offset_pp: -15
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const harmony = {
    id: "stage.harmony", effect_id: "diatonic-harmonizer", effect_version: 1, enabled: true,
    parameters: Object.entries({
      mix: 0.65, pitch_interval: 14, key: 7, scale: 13, tone_hz: 6500, delay_ms: 140,
      feedback: 0.3, tap_division: 1, tempo_bpm: 100, note_count: 6,
      note_1: 0, note_2: 2, note_3: 4, note_4: 5, note_5: 7, note_6: 10, note_7: 0, note_8: 0,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const arp = {
    id: "stage.arp", effect_id: "pitch-arpeggiator", effect_version: 1, enabled: true,
    parameters: Object.entries({
      run: 1, mix: 0.65, output_level: 0.9, key: 7, scale: 2, steps: 4, repeats: 0,
      step_division: 7, tempo_bpm: 100, free_step_ms: 175, amplitude_shape: 3,
      amplitude_alpha: 0.4, pan_shape: 3, pan_alpha: 0.7, trigger_threshold_dbfs: -90,
      step_1: 3, step_2: 2, step_3: 4, step_4: 7, step_5: 0, step_6: 0, step_7: 0, step_8: 0,
      step_9: 0, step_10: 0, step_11: 0, step_12: 0, step_13: 0, step_14: 0, step_15: 0, step_16: -24,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const tone = {
    id: "stage.tone", effect_id: "note-generator", effect_version: 1, enabled: false,
    parameters: Object.entries({
      voice_count: 1, output_level: 0.4,
      voice_1_waveform: 0, voice_1_note_number: 57, voice_1_octave: 1, voice_1_level: 0.5,
      voice_2_waveform: 1, voice_2_note_number: 47, voice_2_octave: 1, voice_2_level: 0.4,
      voice_3_waveform: 3, voice_3_note_number: 52, voice_3_octave: 0, voice_3_level: 0.25,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const grain = {
    id: "stage.grain", effect_id: "grain-delay", effect_version: 1, enabled: true,
    parameters: Object.entries({
      time_ms: 20, feedback: 0.35, mix: 0.65, grain_size_ms: 120, overlap: 4, pitch_semitones: -7.5, spray_ms: 30,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const pitchDelay = {
    id: "stage.pitchdelay", effect_id: "pitch-feedback-delay", effect_version: 1, enabled: true,
    parameters: Object.entries({
      time_ms: 6000, feedback: 0.95, mix: 0.65, pitch_semitones: -4.5,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const sustain = {
    id: "stage.sustain", effect_id: "feedback-generator", effect_version: 1, enabled: false,
    parameters: Object.entries({
      interval_type: 2, feedback_gain: 0.65, attack_ms: 25, release_ms: 750,
      dry_kill: 1, dry_level: 0.8, silence_threshold_db: -65,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const shimmer = {
    id: "stage.shimmer", effect_id: "shimmer-reverb", effect_version: 1, enabled: true,
    parameters: Object.entries({
      decay_seconds: 4.5, damping_hz: 7200, diffusion: 0.72, feedback: 0.4, high_pass_hz: 160,
      pitch_semitones: 7.5, shimmer_intensity: 0.6, mix: 0.65, level_db: -3, spillover: 1,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const convolution = {
    id: "stage.convolution", effect_id: "convolution-reverb", effect_version: 1, enabled: false,
    parameters: Object.entries({
      mix: 0.65, level_db: -3, high_pass_hz: 120, low_pass_hz: 8400, tails: 1,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const phrase = {
    id: "stage.phrase", effect_id: "phrase-looper", effect_version: 1, enabled: true,
    parameters: Object.entries({
      reverse: 1, speed: 1, overdub: 0.75, doubler_db: -5, playback_db: -3,
      high_pass_hz: 100, low_pass_hz: 8200, threshold_db: -38, quantize: 1,
      tempo_bpm: 108, subdivision: 2, speed_sync: 1, quantize_speed: 1,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const enhancer = {
    id: "stage.enhancer", effect_id: "enhancer", effect_version: 1, enabled: true,
    parameters: Object.entries({
      mode: 3, width: 1.25, depth: 0.4, low_cut_hz: 1500, high_cut_hz: 1000,
      classic_delay_ms: 9.5, phase_invert: 2, pan_left: 0.15, pan_right: 0.85,
      balance: -0.2, mix: 0.65, adt_spread_offset_ms: -12.5, adt_spread_wobble_percent: 35,
      adt_spread_crossover_hz: 180, adt_spread_wobble_enabled: 1,
      adt_spread_crossover_enabled: 1, adt_spread_diffuse_enabled: 0,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const resonant = {
    id: "stage.resonant", effect_id: "resonant-delay", effect_version: 1, enabled: true,
    parameters: Object.entries({
      time_ms: 125, feedback: 0.45, center_hz: 1200, resonance_q: 3.5, mix: 0.65,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const harmonic = {
    id: "stage.harmonic", effect_id: "harmonic-tremolo", effect_version: 1, enabled: true,
    parameters: Object.entries({
      rate_hz: 4.25, depth: 0.8, crossover_hz: 950, waveform: 1, tempo_sync: 1,
      tempo_bpm: 96, division_index: 3, stereo_alternation: 1, smoothing_ms: 15, mode: 1,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  rig.stages = [filtered, sweep, formant, dimension, triple, resonator, harmony, arp, tone, grain, pitchDelay, sustain, shimmer, convolution, phrase, enhancer, resonant, harmonic];
  rig.scenes[0].overrides = [
    { stage_id: filtered.id, enabled: true, parameters: [{ id: "high_cut_hz", type: "number", value: 3200 }] },
    { stage_id: sweep.id, enabled: true, parameters: [{ id: "sweep_rate_mode", type: "number", value: 0 }] },
    { stage_id: formant.id, enabled: true, parameters: [{ id: "control_source", type: "number", value: 1 }] },
    { stage_id: dimension.id, enabled: true, parameters: [{ id: "mode", type: "number", value: 2 }] },
    { stage_id: triple.id, enabled: true, parameters: [{ id: "manual_switch", type: "number", value: 1 }] },
    { stage_id: resonator.id, enabled: true, parameters: [{ id: "mode", type: "number", value: 1 }] },
    { stage_id: harmony.id, enabled: true, parameters: [{ id: "note_6", type: "number", value: 11 }] },
    { stage_id: arp.id, enabled: true, parameters: [{ id: "steps", type: "number", value: 16 }] },
    { stage_id: tone.id, enabled: true, parameters: [{ id: "voice_count", type: "number", value: 3 }] },
    { stage_id: grain.id, enabled: true, parameters: [{ id: "pitch_semitones", type: "number", value: 24 }] },
    { stage_id: pitchDelay.id, enabled: true, parameters: [{ id: "time_ms", type: "number", value: 40 }] },
    { stage_id: sustain.id, enabled: true, parameters: [{ id: "dry_kill", type: "number", value: 0 }] },
    { stage_id: shimmer.id, enabled: true, parameters: [{ id: "shimmer_intensity", type: "number", value: 0 }] },
    { stage_id: convolution.id, enabled: true, parameters: [{ id: "tails", type: "number", value: 0 }] },
    { stage_id: phrase.id, enabled: true, parameters: [{ id: "speed", type: "number", value: 2 }] },
    { stage_id: enhancer.id, enabled: true, parameters: [{ id: "mode", type: "number", value: 1 }] },
    { stage_id: resonant.id, enabled: true, parameters: [{ id: "feedback", type: "number", value: 0 }] },
    { stage_id: harmonic.id, enabled: true, parameters: [{ id: "tempo_sync", type: "number", value: 0 }] },
  ];
  return rig;
}

function dynamicsRig() {
  const rig = clone(presetV12);
  const gate = {
    id: "stage.gate", effect_id: "noise-gate", effect_version: 1, enabled: true,
    parameters: Object.entries({
      threshold_db: -68, attenuation_db: -96, hysteresis_db: 4.5, attack_ms: 5,
      hold_ms: 40, release_ms: 120, external_right: 0,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const cut = (id, value) => ({
    id: "stage." + id, effect_id: id, effect_version: 1, enabled: true,
    parameters: [{ id: "cutoff_hz", type: "number", value }],
  });
  const wah = {
    id: "stage.wah", effect_id: "wah", effect_version: 1, enabled: true,
    parameters: Object.entries({
      position: 0.73, minimum_hz: 280, maximum_hz: 3175, resonance_q: 5.2, level_db: -2.5,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const bass = {
    id: "stage.bass", effect_id: "bass-graphic-eq", effect_version: 1, enabled: true,
    parameters: [0, 0, 2.5, 0, 0, -6, 0, 0].map((value, i) => ({
      id: i ? `band_${i}_db` : "layout", type: "number", value,
    })),
  };
  const five = {
    id: "stage.five", effect_id: "five-band-parametric-eq", effect_version: 1, enabled: true,
    parameters: [100, 350, 850, 3500, 8000].flatMap((hz, i) => Object.entries({
      hz, db: i === 2 ? 6 : 0, q: i === 2 ? 1.25 : 0.707, shape: i === 0 ? 3 : 0,
      slope: i === 0 ? 24 : 12, enabled: i === 2 ? 0 : 1,
    }).map(([key, value]) => ({ id: `band_${i + 1}_${key}`, type: "number", value }))),
  };
  five.parameters.push({ id: "solo_band", type: "number", value: 0 });
  const modulated = {
    id: "stage.modulated", effect_id: "modulated-delay", effect_version: 1, enabled: true,
    parameters: Object.entries({ time_ms: 10, feedback: 0.38, mix: 0.54, rate_hz: 1.25, depth_ms: 14,
      waveform: 0, stereo_spread_degrees: 120, trigger_threshold_db: -32,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const duck = {
    id: "stage.duck", effect_id: "ducking-delay", effect_version: 1, enabled: true,
    parameters: Object.entries({ time_ms: 430, feedback: 0.25, mix: 0.57, threshold_db: -36,
      attenuation_db: 16, release_ms: 375, spillover: 1, time_mode: 1, tempo_bpm: 300, tap_division: 13,
      low_cut_hz: 150, high_cut_hz: 7000, mod_rate_hz: 1.25, mod_depth_ms: 18, modulation_mode: 2,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const reverse = {
    id: "stage.reverse", effect_id: "reverse-delay", effect_version: 1, enabled: true,
    parameters: Object.entries({ time_ms: 425, feedback: 0.42, mix: 0.61, crossfade_ms: 18,
      time_mode: 1, division: 6, tempo_bpm: 100, low_cut_hz: 180, high_cut_hz: 6200,
      forward_level: 0.22, spillover: 1, run: 0 }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const stepFilter = {
    id: "stage.filter", effect_id: "step-filter", effect_version: 1, enabled: true,
    parameters: Object.entries({ tempo_sync: 1, tempo_bpm: 126, division: 5, rate_hz: 7.25,
      mode: 1, minimum_cutoff_hz: 180, maximum_cutoff_hz: 4750, resonance_q: 0.707,
      depth: 0.8, shape: 0.24, smoothing_ms: 6, mix: 0.65, phase: 0.1,
      ...Object.fromEntries(Array.from({ length: 16 }, (_, i) => ["step_" + (i + 1), i % 2])),
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const slicer = {
    id: "stage.slicer", effect_id: "rhythmic-slicer", effect_version: 1, enabled: true,
    parameters: Object.entries({ tempo_sync: 1, tempo_bpm: 126, division: 5, rate_hz: 7.25,
      depth: 0.45, shape: 0.24, attack_ms: 3.2, release_ms: 5.4, phase: 0.1,
      ...Object.fromEntries(Array.from({ length: 16 }, (_, i) => ["step_" + (i + 1), i % 2 ? 0 : 1])),
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const ring = {
    id: "stage.ring", effect_id: "ring-mod", effect_version: 1, enabled: true,
    parameters: Object.entries({ type: 2, frequency_hz: 713, frequency_multiplier: 1.25,
      high_cut_hz: 8200, mix: 0.64, pitch_tracking: 0, tracking_mode: 1 })
      .map(([id, value]) => ({ id, type: "number", value })),
  };
  const rotary = {
    id: "stage.rotary", effect_id: "rotary-speaker", effect_version: 1, enabled: true,
    parameters: Object.entries({
      rate_hz: 6, tempo_sync: 1, tempo_bpm: 132,
      beats_per_rotation: 0.75, speed: 0, slow_speed_multiplier: 0.12,
      drive: 0.18, hi_depth: 0.61, high_level: 1,
      low_depth: 0.55, rotor_length: 0.5, low_rate_multi: 0.72,
      low_time_constant_ms: 800, hi_time_constant_ms: 450, low_mic_spacing: 0,
      high_mic_spacing: 0, mic_distance: 0.45, stereo_spread: -0.75,
      mix: 0.72, level: 1, balance: 0,
      input_select: 3, tone_db: -2.3
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const swell = {
    id: "stage.swell", effect_id: "auto-swell", effect_version: 1, enabled: true,
    parameters: Object.entries({ threshold_db: -48, attack_ms: 125, release_ms: 375,
      hysteresis_db: 4.5, taper: 2, volume: 0.82, external_right: 0 })
      .map(([id, value]) => ({ id, type: "number", value })),
  };
  const bank = {
    id: "stage.bank", effect_id: "harmonic-resonator", effect_version: 1, enabled: true,
    parameters: Object.entries({ root_frequency_hz: 713, decay_seconds: 6.25, brightness: 0.64, mix: 0.72 })
      .map(([id, value]) => ({ id, type: "number", value })),
  };
  const crusher = {
    id: "stage.crusher", effect_id: "bit-crusher", effect_version: 1, enabled: true,
    parameters: Object.entries({ bit_depth: 8, sample_rate_divisor: 4, mix: 0.65 })
      .map(([id, value]) => ({ id, type: "number", value })),
  };
  const notch = {
    id: "stage.notch", effect_id: "notch-filter", effect_version: 1, enabled: true,
    parameters: Object.entries({ frequency_hz: 713, q: 6.25, mix: 0.72 })
      .map(([id, value]) => ({ id, type: "number", value })),
  };
  rig.stages = [cut("low-pass", 1357), cut("high-pass", 317), gate, clone(presetV3.stages[0]), wah, bass, five, notch, crusher, bank, swell, rotary, ring, slicer, stepFilter, reverse, duck, modulated];
  rig.scenes[0].overrides = [{ stage_id: gate.id, enabled: true,
    parameters: [{ id: "external_right", type: "number", value: 1 }] },
    { stage_id: wah.id, enabled: true, parameters: [{ id: "position", type: "number", value: 0.21 }] },
    { stage_id: bass.id, enabled: true, parameters: [{ id: "layout", type: "number", value: 1 }] },
    { stage_id: five.id, enabled: true, parameters: [{ id: "solo_band", type: "number", value: 3 }] },
    { stage_id: notch.id, enabled: true, parameters: [{ id: "mix", type: "number", value: 0 }] },
    { stage_id: crusher.id, enabled: true, parameters: [{ id: "bit_depth", type: "number", value: 16 }] },
    { stage_id: bank.id, enabled: true, parameters: [{ id: "root_frequency_hz", type: "number", value: 110 }] },
    { stage_id: swell.id, enabled: true, parameters: [{ id: "external_right", type: "number", value: 1 }] },
    { stage_id: rotary.id, enabled: true, parameters: [{ id: "speed", type: "number", value: 1 }] },
    { stage_id: ring.id, enabled: true, parameters: [{ id: "pitch_tracking", type: "number", value: 1 }] },
    { stage_id: slicer.id, enabled: true, parameters: [{ id: "step_16", type: "number", value: 0.63 }] },
    { stage_id: stepFilter.id, enabled: true, parameters: [{ id: "step_16", type: "number", value: 0.72 }] },
    { stage_id: reverse.id, enabled: true, parameters: [{ id: "run", type: "number", value: 1 }] },
    { stage_id: duck.id, enabled: true, parameters: [{ id: "threshold_db", type: "number", value: -48 }] },
    { stage_id: modulated.id, enabled: true, parameters: [{ id: "waveform", type: "number", value: 3 }] }];
  return rig;
}

function instrumentShare() {
  const synth = clone(monoGuitarSynthStage);
  synth.effect_version = 2;
  synth.parameters.find(p => p.id === "waveform").value = "organ";
  const tilt = {
    id: "private-tilt", effect_id: "tone-tilt", effect_version: 1, enabled: true,
    parameters: [{ id: "gain_db", type: "number", value: -3 }],
  };
  const rig = clone(presetV12);
  const delay = clone(presetV3.stages[1]);
  delay.effect_version = 2;
  delay.parameters.push({ id: "stereo_wet_width", type: "number", value: 1.37 });
  const eq = {
    id: "stage.eq", effect_id: "three-band-parametric-eq", effect_version: 1, enabled: true,
    parameters: [120, 0, 0.707, 1200, -6, 1.5, 5000, 0, 0.707].map((value, i) => ({
      id: `band_${1 + Math.floor(i / 3)}_${["hz", "db", "q"][i % 3]}`, type: "number", value,
    })),
  };
  const am = {
    id: "stage.am", effect_id: "am-ring-mod", effect_version: 1, enabled: true,
    parameters: Object.entries({ rate_hz: 1000, depth: 0.8, mix: 0.75, level_db: -6 })
      .map(([id, value]) => ({ id, type: "number", value })),
  };
  const treble = {
    id: "stage.treble", effect_id: "treble-booster", effect_version: 1, enabled: true,
    parameters: Object.entries({ cutoff_hz: 850, boost_db: 9, level_db: -4, mix: 0.65, smoothing_ms: 15 })
      .map(([id, value]) => ({ id, type: "number", value })),
  };
  const mice = {
    id: "stage.mice", effect_id: "mice-distortion", effect_version: 1, enabled: true,
    parameters: Object.entries({ distortion: 0.6, filter: 0.4, volume_db: -6, mix: 0.65, smoothing_ms: 15 })
      .map(([id, value]) => ({ id, type: "number", value })),
  };
  const vibrato = {
    id: "stage.vibrato", effect_id: "vibrato", effect_version: 1, enabled: true,
    parameters: Object.entries({ rate_hz: 6.2, depth_ms: 0.42, mix: 0.65 })
      .map(([id, value]) => ({ id, type: "number", value })),
  };
  const chorus = {
    id: "stage.chorus", effect_id: "chorus", effect_version: 1, enabled: true,
    parameters: Object.entries({
      rate_hz: 1.25, minimum_delay_ms: 6, delay_range_ms: 16, mix: 0.35,
      rate_mode: 2, tempo_bpm: 150, voices: 3, low_cut_hz: 120, high_cut_hz: 8000,
      stereo_width: 1.25, phase_reverse: 2, global_mix_enabled: 1, global_mix_offset: 0.15,
      lfo_phase_degrees: 90, right_delay_width_percent: 25, lfo1_rate_hz: 1.37,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const flanger = {
    id: "stage.flanger", effect_id: "flanger", effect_version: 1, enabled: true,
    parameters: Object.entries({
      mode: 1, rate_hz: 0.05, base_delay_ms: 3, depth_ms: 2, feedback: 0.4,
      feedback_polarity: 1, right_channel_phase_degrees: 90, mix: 0.4, tap_division: 7,
      tempo_bpm: 135, color: 0, global_mix_enabled: 1, global_mix_offset: 0.15,
      auto_depth: 2, lfo_waveform: 2, lfo_quantize_steps: 6, lfo_high_cut_hz: 12,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const phaser = {
    id: "stage.phaser", effect_id: "phaser", effect_version: 1, enabled: true,
    parameters: Object.entries({
      rate_hz: 1.25, tap_division: -1, tempo_bpm: 135, stereo: 1, minimum_hz: 250,
      maximum_hz: 900, feedback: -0.25, stages: 6, mix: 0.4, global_mix_enabled: 1,
      global_mix_offset_pp: 15,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const tremolo = {
    id: "stage.tremolo", effect_id: "tremolo", effect_version: 1, enabled: true,
    parameters: Object.entries({
      rate_hz: 4.25, depth: 0.6, waveform: 2, tempo_sync: 1, tempo_bpm: 150, division_index: 1,
      lfo_clip_percent: 15, duty_cycle_percent: 40, ducking_amount: 0.3, start_phase_degrees: 90,
      start_phase_on_engage: 1, shape_percent: 65,
    }).map(([id, value]) => ({ id, type: "number", value })),
  };
  const compressorStage = (id, settings) => ({
    id: "stage." + id, effect_id: id, effect_version: 1, enabled: true,
    parameters: Object.entries(settings).map(([id, value]) => ({ id, type: "number", value })),
  });
  const optical = compressorStage("optical-compressor", {
    threshold_db: -29.5, ratio: 3, knee_db: 6, attack_ms: 12.3, release_ms: 95,
    program_release_ms: 735, rms_window_ms: 10, makeup_db: 0, external_right: 1,
  });
  const fet = compressorStage("fet-compressor", {
    threshold_db: -29.5, ratio: 8, knee_db: 2, attack_ms: 0.4, release_ms: 73,
    makeup_db: -2.5, external_right: 0,
  });
  const pedal = compressorStage("pedal-compressor", {
    sensitivity: 0.42, sustain: 0.6, attack: 0.35, level_db: -2.5, external_right: 0,
  });
  rig.stages = [synth, tilt, delay, eq, am, vibrato, chorus, flanger, phaser, tremolo, optical, fet, pedal, treble, mice, pickBurstStage, threeBandFirStage, bassAttackSoftenerStage];
  rig.scenes[0].overrides = [
    { stage_id: synth.id, enabled: true,
      parameters: [{ id: "arpeggiator_enabled", type: "boolean", value: false },
        { id: "waveform", type: "choice", value: "fm-bell" }] },
    { stage_id: chorus.id, enabled: true, parameters: [{ id: "rate_mode", type: "number", value: 1 }] },
    { stage_id: flanger.id, enabled: true, parameters: [{ id: "mode", type: "number", value: 0 }] },
    { stage_id: phaser.id, enabled: true, parameters: [{ id: "tap_division", type: "number", value: 3 }] },
    { stage_id: tremolo.id, enabled: true, parameters: [{ id: "division_index", type: "number", value: 0 }] },
    { stage_id: optical.id, enabled: true, parameters: [{ id: "external_right", type: "number", value: 0 }] },
    { stage_id: fet.id, enabled: true, parameters: [{ id: "external_right", type: "number", value: 1 }] },
    { stage_id: pedal.id, enabled: true, parameters: [{ id: "external_right", type: "number", value: 1 }] },
    { stage_id: pickBurstStage.id, enabled: true, parameters: [] },
    { ...threeBandFirScene, enabled: true },
    { stage_id: vibrato.id, enabled: true, parameters: [{ id: "depth_ms", type: "number", value: 0 }] },
    { stage_id: mice.id, enabled: true, parameters: [{ id: "filter", type: "number", value: 0.1 }] },
    { stage_id: treble.id, enabled: true, parameters: [{ id: "mix", type: "number", value: 0.5 }] },
    { stage_id: am.id, enabled: false, parameters: [{ id: "depth", type: "number", value: 0.25 }] },
    { stage_id: eq.id, enabled: false, parameters: [{ id: "band_2_q", type: "number", value: 2 }] },
    { stage_id: delay.id, enabled: true,
      parameters: [{ id: "stereo_wet_width", type: "number", value: 0 }] },
  ];
  return buildPortablePresetShare(rig).text;
}

async function run() {
  const mode = location.search;
  if (mode === "?export" || mode === "?export-dynamics" || mode === "?export-delays" || mode === "?export-extended" || mode === "?import") {
    try {
      const text = mode === "?export" ? instrumentShare()
        : mode === "?export-dynamics" ? buildPortablePresetShare(dynamicsRig()).text
        : mode === "?export-delays" ? buildPortablePresetShare(delayRig()).text
        : mode === "?export-extended" ? buildPortablePresetShare(extendedRig()).text
        : decodeURIComponent(location.hash.slice(1));
      result.textContent = mode === "?import" ? JSON.stringify(parsePortablePresetShare(text)) : text;
      result.dataset.status = "passed";
    } catch (error) {
      result.textContent = error.message;
      result.dataset.status = "failed";
    }
    return;
  }
  try {
    const extended = parsePortablePresetShare(buildPortablePresetShare(extendedRig()).text);
    assert(extended.stages[1].parameters.find(p => p.id === "interval1_semitones").value === -7 &&
      extended.scenes[0].overrides[2].parameters[0].value === 0, "Lost shuffle pitch or muted scene");
    assert(extended.stages[11].parameters.find(p => p.id === "interval_10").value === 1900 &&
      extended.stages[11].parameters.find(p => p.id === "tap_10_db").value === -12 &&
      extended.scenes[0].overrides[11].parameters.find(p => p.id === "interval_10").value === 10,
      "Lost hidden Rhythm Tap settings");
    assert(extended.stages[12].parameters.length === 104 &&
      extended.stages[12].parameters.find(p => p.id === "line_8_time_ms").value === 1500 &&
      extended.scenes[0].overrides[12].parameters.find(p => p.id === "line_8_pitch_shift_semitones").value === -12,
      "Lost the eight-line Plex preset or scene settings");
    assert(extended.schema_version === 13 && extended.stages[13].effect_id === "poly-pitch" &&
      extended.stages[13].parameters.find(p => p.id === "global_mix_enabled").value === 1 &&
      extended.scenes[0].overrides[13].parameters[0].value === -7,
      "Lost Poly Pitch Drop Tune toggle or scene interval");
    assert(extended.stages[10].parameters.find(p => p.id === "mode_16").value === 2 &&
      extended.scenes[0].overrides[10].parameters[0].value === 16, "Lost hidden Freeze or step count");
    assert(extended.stages[9].parameters.find(p => p.id === "gain_1_db").value === 21.5 &&
      extended.scenes[0].overrides[9].parameters[0].value === -24, "Lost Porta trim or level scene");
    const tzfValues = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS["manual-thru-zero-flanger"])
      .map(([id, spec]) => [id, spec.defaultValue]));
    Object.assign(tzfValues, {
      minimum_time_ms: 0.64, maximum_time_ms: 9.25, manual: 7.13,
      feedback_percent: -26, phase_reverse: 2, mix: 0.63, smoothing_ms: 44,
      mode: 1, lfo_rate_hz: 1.45, lfo_depth: 7.6, lfo_waveform: 2,
      lfo_phase_degrees: 211, vco_response: 1, vco_exponent: 2.35,
      lfo_high_cut_hz: 23.4, lfo_bypass_reset: 1, auto_depth: 2,
      bass_focus_amount: 0.35, lfo_quantize_steps: 7, tempo_sync: 1,
      tempo_bpm: 98, tap_division: 6,
    });
    const tzfStage = {
      id: "private-tzf-stage", effect_id: "manual-thru-zero-flanger",
      effect_version: 1, enabled: true,
      parameters: Object.entries(tzfValues).map(([id, value]) => ({
        id, type: "number", value,
      })),
    };
    const tzfRig = clone(presetV3);
    tzfRig.id = "private-tzf-preset";
    tzfRig.stages = [tzfStage];
    tzfRig.scenes = [{
      id: "private-tzf-scene", name: "TZF Scene",
      overrides: [{ stage_id: tzfStage.id, enabled: true,
        parameters: [{ id: "lfo_rate_hz", type: "number", value: 2.15 }] }],
      output_dsp: clone(outputDsp),
    }];
    const sharedTzf = parsePortablePresetShare(buildPortablePresetShare(tzfRig).text);
    assert(sharedTzf.stages.length === 1 &&
      sharedTzf.stages[0].effect_id === "manual-thru-zero-flanger" &&
      sharedTzf.stages[0].parameters.length === 24 &&
      Object.fromEntries(sharedTzf.stages[0].parameters.map(parameter =>
        [parameter.id, parameter.value])).lfo_rate_hz === 1.45 &&
      sharedTzf.scenes[0].overrides[0].parameters[0].value === 2.15,
      "Portable preset sharing must preserve all Through-Zero Flanger controls and scene overrides.");
    const multiOverride = extended.scenes[0].overrides[8].parameters;
    assert(extended.stages[8].parameters.length === 128 && multiOverride.length === 128 &&
      multiOverride.find(p => p.id === "diffusor_master_feedback").value === 180,
      "Lost Multi-Delay controls or Tape override");
    assert(extended.stages[7].parameters.find(p => p.id === "tempo_bpm").value === 180 &&
      extended.scenes[0].overrides[7].parameters[0].value === 1, "Lost Vibe tempo or sync scene");
    assert(extended.stages[6].parameters.find(p => p.id === "blend").value === 0.3 &&
      extended.scenes[0].overrides[6].parameters[0].value === 1, "Lost parallel blend or series scene");
    assert(extended.stages[5].parameters.find(p => p.id === "max_reduction_db").value === 15.5 &&
      extended.scenes[0].overrides[5].parameters[0].value === 0, "Lost De-Esser reduction or dry scene");
    assert(extended.stages[4].parameters.find(p => p.id === "global_mix_offset").value === 0.15 &&
      extended.scenes[0].overrides[4].parameters[1].value === 64, "Lost Megatap mix or feedback routing");
    assert(extended.stages[3].parameters.find(p => p.id === "rate_hz").value === 1.75 &&
      extended.scenes[0].overrides[3].parameters[0].value === 0, "Lost free pan rate or sync scene");
    assert(extended.stages[2].parameters.find(p => p.id === "tap_10_db").value === -12 &&
      extended.scenes[0].overrides[1].parameters[0].value === 10, "Lost tenth level or tap count");
    assert(extended.stages[0].parameters.find(p => p.id === "tap_division").value === 7 &&
      extended.scenes[0].overrides[0].parameters[0].value === 1, "Lost swell timing or dry scene");
    const delays = parsePortablePresetShare(buildPortablePresetShare(delayRig()).text);
    assert(delays.stages[0].parameters.find(p => p.id === "time_ms").value === 417 &&
      delays.stages[0].parameters.find(p => p.id === "division").value === 13 &&
      delays.scenes[0].overrides[0].parameters[0].value === 3200, "Lost filtered delay timing or scene");
    assert(delays.stages[1].parameters.find(p => p.id === "start_hz").value === 4800 &&
      delays.stages[1].parameters.find(p => p.id === "stop_hz").value === 300 &&
      delays.stages[1].parameters.find(p => p.id === "rate_hz").value === 1.25 &&
      delays.scenes[0].overrides[1].parameters[0].value === 0, "Lost descending sweep or free rate");
    assert(delays.stages[2].parameters.find(p => p.id === "control_expression_position").value === 0.72 &&
      delays.scenes[0].overrides[2].parameters[0].value === 1, "Lost expression or LFO scene");
    assert(delays.stages[3].parameters.find(p => p.id === "mode").value === 9 &&
      delays.scenes[0].overrides[3].parameters[0].value === 2, "Lost Dimension pair or single-mode scene");
    assert(delays.stages[4].parameters.find(p => p.id === "sparkle").value === 0.65 &&
      delays.scenes[0].overrides[4].parameters[0].value === 1, "Lost Triple-Double manual scene");
    assert(delays.stages[5].parameters.find(p => p.id === "band_2_frequency_hz").value === 330 &&
      delays.scenes[0].overrides[5].parameters[0].value === 1, "Lost Resonator tuning or scene");
    assert(delays.stages[6].parameters.find(p => p.id === "note_6").value === 10 &&
      delays.scenes[0].overrides[6].parameters[0].value === 11, "Lost harmony custom note or scene");
    assert(delays.stages[7].parameters.find(p => p.id === "step_16").value === -24 &&
      delays.scenes[0].overrides[7].parameters[0].value === 16, "Lost dormant arp bank or scene length");
    assert(!delays.stages[8].enabled && delays.stages[8].parameters.find(p => p.id === "voice_3_waveform").value === 3 &&
      delays.scenes[0].overrides[8].enabled && delays.scenes[0].overrides[8].parameters[0].value === 3,
      "Lost bypassed oscillator settings or three-voice scene");
    const dynamics = dynamicsRig();
    const gateShare = parsePortablePresetShare(buildPortablePresetShare(dynamics).text);
    assert(gateShare.stages[0].effect_id === "low-pass" &&
      gateShare.stages[1].effect_id === "high-pass" &&
      gateShare.stages[2].effect_id === "noise-gate" &&
      gateShare.scenes[0].overrides[0].parameters[0].value === 1, "Lost gate routing");
    assert(gateShare.stages[4].effect_id === "wah" &&
      gateShare.scenes[0].overrides[1].parameters[0].value === 0.21, "Lost pedal position");
    assert(gateShare.stages[5].parameters.find(p => p.id === "band_5_db").value === -6 &&
      gateShare.scenes[0].overrides[2].parameters[0].value === 1, "Lost inactive bass EQ gain or layout");
    assert(gateShare.stages[6].parameters.find(p => p.id === "band_3_enabled").value === 0 &&
      gateShare.scenes[0].overrides[3].parameters[0].value === 3, "Lost bypassed EQ audition");
    assert(gateShare.stages[7].parameters.find(p => p.id === "mix").value === 0.72 &&
      gateShare.scenes[0].overrides[4].parameters[0].value === 0, "Lost notch mix or dry scene");
    assert(gateShare.stages[8].parameters.find(p => p.id === "bit_depth").value === 8 &&
      gateShare.stages[8].parameters.find(p => p.id === "sample_rate_divisor").value === 4 &&
      gateShare.scenes[0].overrides[5].parameters[0].value === 16, "Lost crusher resolution or scene");
    assert(gateShare.stages[9].parameters.find(p => p.id === "root_frequency_hz").value === 713 &&
      gateShare.stages[9].parameters.find(p => p.id === "decay_seconds").value === 6.25 &&
      gateShare.scenes[0].overrides[6].parameters[0].value === 110, "Lost resonator settings or scene");
    assert(gateShare.stages[10].parameters.find(p => p.id === "taper").value === 2 &&
      gateShare.stages[10].parameters.find(p => p.id === "volume").value === 0.82 &&
      gateShare.scenes[0].overrides[7].parameters[0].value === 1, "Lost swell settings or detector scene");
    assert(gateShare.stages[11].parameters.find(p => p.id === "tempo_bpm").value === 132 &&
      gateShare.stages[11].parameters.find(p => p.id === "stereo_spread").value === -0.75 &&
      gateShare.scenes[0].overrides[8].parameters[0].value === 1, "Lost rotary tempo, spread or speed scene");
    assert(gateShare.stages[12].parameters.find(p => p.id === "frequency_hz").value === 713 &&
      gateShare.stages[12].parameters.find(p => p.id === "type").value === 2 &&
      gateShare.scenes[0].overrides[9].parameters[0].value === 1, "Lost ring fallback, mode or tracking scene");
    assert(gateShare.stages[13].parameters.find(p => p.id === "rate_hz").value === 7.25 &&
      gateShare.stages[13].parameters.find(p => p.id === "step_16").value === 0 &&
      gateShare.scenes[0].overrides[10].parameters[0].value === 0.63, "Lost slicer timing or final step");
    assert(gateShare.stages[14].parameters.find(p => p.id === "resonance_q").value === 0.707 &&
      gateShare.stages[14].parameters.find(p => p.id === "step_16").value === 1 &&
      gateShare.scenes[0].overrides[11].parameters[0].value === 0.72, "Lost filter Q or final step");
    assert(gateShare.stages[15].parameters.find(p => p.id === "run").value === 0 &&
      gateShare.scenes[0].overrides[12].parameters[0].value === 1, "Lost reverse playback state");
    assert(gateShare.stages[16].parameters.find(p => p.id === "mod_depth_ms").value === 18 &&
      gateShare.scenes[0].overrides[13].parameters[0].value === -48, "Lost ducking depth or threshold");
    assert(gateShare.stages.length === 18 &&
      gateShare.stages[17].parameters.find(p => p.id === "depth_ms").value === 14 &&
      gateShare.stages[17].parameters.find(p => p.id === "trigger_threshold_db").value === -32 &&
      gateShare.scenes[0].overrides[14].parameters[0].value === 3, "Lost modulation settings at slot 18");
    [dynamics.stages[2], dynamics.stages[3]] = [dynamics.stages[3], dynamics.stages[2]];
    let invalidOrder = false;
    try { buildPortablePresetShare(dynamics); } catch { invalidOrder = true; }
    assert(invalidOrder, "Allowed a gate downstream of boost");
    const widthRig = parsePortablePresetShare(instrumentShare());
    const report = sanitizeBrowserPresetDiagnosticSummary(buildBrowserPresetDiagnosticSummary(widthRig));
    assert(report.scenes[0].overrides[0].parameters.find(p => p.id === "waveform")?.value === "fm-bell",
      "FM waveform lost in diagnostics");
    assert(report.stages[2].parameters.at(-1).value === 1.37 &&
      report.scenes[0].overrides.at(-1).parameters[0].value === 0, "Delay width lost");
    assert(report.stages[3].parameters.length === 9 &&
      report.scenes[0].overrides.at(-2).parameters[0].value === 2, "EQ settings lost");
    for (const mutate of [
      rig => rig.stages[5].parameters[0].value = 10.1,
      rig => rig.scenes[0].overrides.at(-6).parameters[0].value = 1.51,
      rig => rig.stages[6].parameters[6].value = 1.5,
      rig => rig.scenes[0].overrides[1].parameters[0].value = 3,
      rig => rig.stages[7].parameters[2].value = 0.5,
      rig => rig.scenes[0].overrides[2].parameters[0].value = 0.5,
      rig => rig.stages.find(s => s.effect_id === "pedal-compressor").parameters[0].value = 42,
      rig => rig.scenes[0].overrides.find(o => o.stage_id === rig.stages.find(s => s.effect_id === "pedal-compressor").id).parameters[0].value = 2,
      rig => rig.stages[10].parameters[5].value = 736,
      rig => rig.scenes[0].overrides[6].parameters[0].value = 0.5,
      rig => rig.stages[9].parameters[2].value = 2.5,
      rig => rig.scenes[0].overrides[4].parameters[0].value = 11,
      rig => rig.stages[8].parameters[7].value = 7,
      rig => rig.scenes[0].overrides[3].parameters[0].value = 14,
      rig => rig.stages.find(s => s.effect_id === "mice-distortion").parameters[0].value = -0.01,
      rig => rig.scenes[0].overrides.at(-5).parameters[0].value = 2,
      rig => rig.stages.find(s => s.effect_id === "treble-booster").parameters.at(-1).value = 101,
      rig => rig.scenes[0].overrides.at(-4).parameters[0].value = 65,
      rig => rig.stages[4].parameters[0].value = 0,
      rig => rig.scenes[0].overrides.at(-3).parameters[0].value = 1.1,
      rig => rig.stages[3].parameters.pop(),
      rig => rig.stages[3].parameters[0].value = 99999,
      rig => rig.scenes[0].overrides.at(-2).parameters[0].value = 11,
      rig => rig.stages[2].parameters.pop(),
      rig => rig.stages[2].effect_version = 1,
      rig => rig.stages[2].parameters.at(-1).value = 2.01,
      rig => rig.scenes[0].overrides.at(-1).parameters[0].value = -1,
    ]) {
      const invalid = clone(widthRig);
      mutate(invalid);
      let rejected = false;
      try { buildPortablePresetShare(invalid); } catch { rejected = true; }
      assert(rejected, "Invalid effect parameters shared");
    }
    const generationStart = performance.now();
    const generatedV3 = buildPortablePresetShare(presetV3);
    const generationMs = performance.now() - generationStart;
    const packageValue = JSON.parse(generatedV3.text);
    assert(packageValue.format === "multifx.preset-share" &&
      packageValue.share_schema_version === 1,
    "Share output should use the supported envelope version.");
    assert(packageValue.dependencies.preset_schema_version === 3 &&
      JSON.stringify(packageValue.dependencies.effects) === JSON.stringify([
        { id: "clean-boost", version: 1 },
        { id: "delay", version: 1 },
        { id: "dattorro-reverb", version: 1 },
      ]), "The package should retain ordered, versioned effect dependencies.");
    assert(packageValue.dependencies.external_assets.length === 0 &&
      packageValue.dependencies.controllers.length === 0,
    "The package should declare empty unsupported external dependencies.");
    assert(packageValue.preset.id === "shared-preset" &&
      packageValue.preset.name === "Shared preset" &&
      packageValue.preset.stages.map((stage) => stage.id).join(",") ===
        "stage-1,stage-2,stage-3" &&
      packageValue.preset.scenes[0].id === "scene-1" &&
      packageValue.preset.scenes[0].name === "Scene 1" &&
      packageValue.preset.scenes[0].overrides[0].stage_id === "stage-2",
    "Private preset, stage, and scene names/IDs should be normalized.");
    assert(packageValue.preset.stages[1].parameters[1].value === 0.25 &&
      packageValue.preset.scenes[0].overrides[0].parameters[0].value === 0.5 &&
      JSON.stringify(packageValue.preset.output_dsp) === JSON.stringify(outputDsp) &&
      JSON.stringify(packageValue.preset.scenes[0].output_dsp) === JSON.stringify(outputDsp),
    "Base and scene parameters plus schema-v3 output DSP should be preserved.");
    const shareText = JSON.stringify(packageValue);
    for (const privateValue of [
      "private-user", "private-stage", "private-scene", "/home/", "example.test",
    ]) {
      assert(!shareText.includes(privateValue),
        `Private identifiers should be absent: ${privateValue}`);
    }
    const roundTrip = parsePortablePresetShare(generatedV3.text);
    assert(roundTrip.schema_version === 3 &&
      roundTrip.scenes[0].overrides[0].stage_id === "stage-2",
    "Schema-v3 shares should validate and retain remapped stage references.");
    const presetWithController = clone(presetV3);
    presetWithController.controllers = [{
      id: "private-controller-id",
      source_id: "expression.1",
      target_stage_id: "private-stage-boost",
      target_parameter_id: "gain_db",
      minimum: 0,
      maximum: 24,
      curve: "linear",
      inverted: false,
    }];
    const generatedWithoutController = buildPortablePresetShare(presetWithController);
    const controllerFreeShare = JSON.parse(generatedWithoutController.text);
    assert(presetWithController.controllers.length === 1 &&
      controllerFreeShare.preset.controllers.length === 0 &&
      !generatedWithoutController.text.includes("private-controller-id") &&
      !generatedWithoutController.text.includes("expression.1"),
    "Portable shares should omit valid local controller assignments without mutating the saved preset.");
    const generatedV2 = buildPortablePresetShare(presetV2);
    assert(parsePortablePresetShare(generatedV2.text).schema_version === 2,
      "Schema-v2 shares should remain supported without output DSP fields.");
    const generatedV4 = buildPortablePresetShare(presetV4);
    const packageV4 = JSON.parse(generatedV4.text);
    assert(packageV4.dependencies.preset_schema_version === 4 &&
      packageV4.preset.output_dsp.reverb.mode === "plate" &&
      packageV4.preset.scenes[0].output_dsp.reverb.mix_percent === 28 &&
      parsePortablePresetShare(generatedV4.text).schema_version === 4,
    "Schema-v4 shares should preserve the separate post-chain reverb settings.");
    const generatedV5 = buildPortablePresetShare(presetV5);
    const packageV5 = JSON.parse(generatedV5.text);
    assert(packageV5.dependencies.preset_schema_version === 5 &&
      packageV5.preset.output_dsp.reverb.mode === "spring" &&
      packageV5.preset.scenes[0].output_dsp.reverb.mode === "spring" &&
      parsePortablePresetShare(generatedV5.text).schema_version === 5,
    "Schema-v5 shares should preserve the Spring output reverb route.");
    const generatedV6 = buildPortablePresetShare(presetV6);
    const packageV6 = JSON.parse(generatedV6.text);
    assert(packageV6.dependencies.preset_schema_version === 6 &&
      packageV6.preset.output_dsp.spread.enabled &&
      packageV6.preset.output_dsp.spread.offset_ms === 12.5 &&
      packageV6.preset.scenes[0].output_dsp.spread.diffuse_enabled === false &&
      parsePortablePresetShare(generatedV6.text).schema_version === 6,
    "Schema-v6 shares should preserve the separate Stereo Spread output route.");
    const generatedV7 = buildPortablePresetShare(presetV7);
    const packageV7 = JSON.parse(generatedV7.text);
    assert(packageV7.dependencies.preset_schema_version === 7 &&
      packageV7.preset.output_dsp.spread.offset_ms === 12.5 &&
      packageV7.preset.scenes[0].output_dsp.spread.diffuse_enabled === false &&
      parsePortablePresetShare(generatedV7.text).schema_version === 7,
    "Schema-v7 shares should preserve supported non-asset preset settings.");
    const generatedV8 = buildPortablePresetShare(presetV8);
    const packageV8 = JSON.parse(generatedV8.text);
    assert(packageV8.dependencies.preset_schema_version === 8 &&
      packageV8.preset.stages[2].effect_id === "multiband-compressor" &&
      packageV8.preset.stages[2].parameters[0].value === true &&
      packageV8.preset.scenes[0].overrides[1].parameters[0].value === false &&
      parsePortablePresetShare(generatedV8.text).schema_version === 8,
    "Schema-v8 shares should preserve the strict MBC boolean base and scene state.");
    const generatedV9 = buildPortablePresetShare(presetV9);
    const packageV9 = JSON.parse(generatedV9.text);
    const parsedV9 = parsePortablePresetShare(generatedV9.text);
    assert(packageV9.dependencies.preset_schema_version === 9 &&
      packageV9.preset.stages[2].parameters[1].id === "mix" &&
      packageV9.preset.stages[2].parameters[1].value === 0.4 &&
      packageV9.preset.scenes[0].overrides[1].parameters[1].id === "mix" &&
      packageV9.preset.scenes[0].overrides[1].parameters[1].value === 0.25 &&
      parsedV9.schema_version === 9,
    "Schema-v9 shares should preserve strict MBC Mix and Peak Maximize base and scene state.");
    const generatedV10 = buildPortablePresetShare(presetV10);
    const packageV10 = JSON.parse(generatedV10.text);
    const parsedV10 = parsePortablePresetShare(generatedV10.text);
    assert(packageV10.dependencies.preset_schema_version === 10 &&
      packageV10.preset.stages[2].parameters.some((parameter) =>
        parameter.id === "mid_harmonic_mode" && parameter.value === "dist2") &&
      packageV10.preset.scenes[0].overrides[1].parameters.some((parameter) =>
        parameter.id === "mid_harmonic_mode" && parameter.value === "dist3") &&
      packageV10.preset.stages[4].effect_id === "three-band-drive" &&
      packageV10.preset.stages[4].parameters.some((parameter) =>
        parameter.id === "mid_mute" && parameter.type === "boolean" &&
        parameter.value === true) &&
      packageV10.preset.scenes[0].overrides[2].parameters.some((parameter) =>
        parameter.id === "mid_character" && parameter.value === "fuzz") &&
      parsedV10.schema_version === 10,
    "Schema-v10 shares should preserve MBC modes and all typed Three-Band Drive settings and overrides.");
    const generatedV11 = buildPortablePresetShare(presetV11);
    const packageV11 = JSON.parse(generatedV11.text);
    const parsedV11 = parsePortablePresetShare(generatedV11.text);
    const sharedMbcV11 = packageV11.preset.stages[2];
    const sharedMbcV11Values = new Map(sharedMbcV11.parameters.map((parameter) =>
      [parameter.id, parameter.value]));
    const sharedMbcV11Scene = packageV11.preset.scenes[0].overrides[1];
    const sharedMonoGuitarSynth = packageV11.preset.stages.find((stage) =>
      stage.effect_id === "mono-guitar-synth");
    const parsedMonoGuitarSynth = parsedV11.stages.find((stage) =>
      stage.effect_id === "mono-guitar-synth");
    const parsedMonoGuitarSynthValues = new Map(
      parsedMonoGuitarSynth.parameters.map((parameter) =>
        [parameter.id, parameter.value]),
    );
    const parsedMonoSynthOverride = parsedV11.scenes[0].overrides.find(
      (override) => override.stage_id === parsedMonoGuitarSynth.id,
    );
    const parsedBassAttackSoftener = parsedV11.stages.find((stage) =>
      stage.effect_id === "bass-attack-softener");
    const parsedBassAttackValues = new Map(
      parsedBassAttackSoftener.parameters.map((parameter) =>
        [parameter.id, parameter.value]),
    );
    const parsedBassAttackOverride = parsedV11.scenes[0].overrides.find(
      (override) => override.stage_id === parsedBassAttackSoftener.id,
    );
    assert(packageV11.dependencies.preset_schema_version === 11 &&
      packageV11.dependencies.effects.find(({ id }) =>
        id === "multiband-compressor").version === 2 &&
      sharedMbcV11.effect_version === 2 && sharedMbcV11.parameters.length === 38 &&
      MBC_V2_PARAMETERS.every((parameter) =>
        sharedMbcV11Values.get(parameter.id) === parameter.value) &&
      sharedMbcV11Scene.parameters.length === 3 &&
      sharedMbcV11Scene.parameters.some((parameter) =>
        parameter.id === "mid_harmonic_mode" && parameter.value === "dist3") &&
      sharedMonoGuitarSynth.effect_version === 1 &&
      sharedMonoGuitarSynth.parameters.length === 30 &&
      parsedMonoGuitarSynthValues.get("waveform") === "pwm" &&
      parsedMonoGuitarSynthValues.get("arpeggiator_enabled") === true &&
      parsedMonoGuitarSynthValues.get("arp_step_16_semitones") === 24 &&
      parsedMonoSynthOverride.enabled === false &&
      parsedMonoSynthOverride.parameters.find((parameter) =>
        parameter.id === "waveform")?.value === "square" &&
      parsedMonoSynthOverride.parameters.find((parameter) =>
        parameter.id === "arp_step_16_semitones")?.value === -24 &&
      packageV11.dependencies.effects.find(({ id }) =>
        id === "bass-attack-softener")?.version === 1 &&
      parsedBassAttackSoftener.effect_version === 1 &&
      parsedBassAttackSoftener.parameters.length === 6 &&
      parsedBassAttackValues.get("sensitivity") === 3.75 &&
      parsedBassAttackValues.get("softening") === 0.8 &&
      parsedBassAttackValues.get("tone_hz") === 3200 &&
      parsedBassAttackValues.get("mix") === 1 &&
      parsedBassAttackValues.get("level_db") === -1.5 &&
      parsedBassAttackValues.get("smoothing_ms") === 20 &&
      parsedBassAttackOverride.enabled === false &&
      parsedBassAttackOverride.parameters.length === 6 &&
      parsedBassAttackOverride.parameters.find((parameter) =>
        parameter.id === "tone_hz")?.value === 2400 &&
      parsedV11.schema_version === 11,
    "Schema-v11 shares should round-trip all 38 MBC v2 values, all 30 Mono Guitar Synth controls, Bass Attack Softener's six controls, and scene overrides.");
    assert(!parsedV11.stages.some((stage) => stage.effect_id === "pick-burst"),
      "Schema-v11 presets must retain Pick Burst's disabled defaults without importing v12-only controls.");
    const generatedV12 = buildPortablePresetShare(presetV12);
    const packageV12 = JSON.parse(generatedV12.text);
    const parsedV12 = parsePortablePresetShare(generatedV12.text);
    const sharedPickBurst = packageV12.preset.stages.find((stage) =>
      stage.effect_id === "pick-burst");
    const parsedPickBurst = parsedV12.stages.find((stage) =>
      stage.effect_id === "pick-burst");
    const parsedPickBurstValues = new Map(parsedPickBurst.parameters.map(
      (parameter) => [parameter.id, parameter.value],
    ));
    const parsedPickBurstOverride = parsedV12.scenes[0].overrides.find(
      (override) => override.stage_id === parsedPickBurst.id,
    );
    const diagnosticV12 = sanitizeBrowserPresetDiagnosticSummary(
      buildBrowserPresetDiagnosticSummary(presetV12),
    );
    const diagnosticPickBurst = diagnosticV12.stages.find((stage) =>
      stage.effect_id === "pick-burst");
    const diagnosticPickBurstOverride = diagnosticV12.scenes[0].overrides.find(
      (override) => override.stage_slot === diagnosticPickBurst.slot,
    );
    assert(packageV12.dependencies.preset_schema_version === 12 &&
      sharedPickBurst.effect_version === 1 && sharedPickBurst.enabled === false &&
      sharedPickBurst.parameters.length === 6 &&
      Object.entries(pickBurstValues).every(([id, value]) =>
        parsedPickBurstValues.get(id) === value) &&
      parsedPickBurstOverride.enabled === true &&
      parsedPickBurstOverride.parameters.length === 2 &&
      parsedPickBurstOverride.parameters.some((parameter) =>
        parameter.id === "threshold_db" && parameter.value === -28) &&
      diagnosticPickBurst.parameters.length === 6 &&
      diagnosticPickBurstOverride.parameters.length === 2 &&
      diagnosticPickBurstOverride.parameters.some((parameter) =>
        parameter.id === "decay_ms" && parameter.value === 430) &&
      parsedV12.schema_version === 12,
    "Schema-v12 portable sharing and sanitized diagnostics should round-trip Pick Burst base controls, disabled default state, and partial scene overrides.");
    const invalidPickBurstV11 = clone(presetV12);
    invalidPickBurstV11.schema_version = 11;
    const missingPickBurstControl = clone(presetV12);
    missingPickBurstControl.stages.find((stage) =>
      stage.effect_id === "pick-burst").parameters.pop();
    const outOfRangePickBurstControl = clone(presetV12);
    outOfRangePickBurstControl.stages.find((stage) =>
      stage.effect_id === "pick-burst").parameters.find((parameter) =>
      parameter.id === "decay_ms").value = 1201;
    const outOfRangePickBurstOverride = clone(presetV12);
    outOfRangePickBurstOverride.scenes[0].overrides.find((override) =>
      override.stage_id === pickBurstStage.id).parameters.find((parameter) =>
      parameter.id === "threshold_db").value = -48.1;
    assert([invalidPickBurstV11, missingPickBurstControl,
      outOfRangePickBurstControl, outOfRangePickBurstOverride].every((invalid) => {
      try {
        buildPortablePresetShare(invalid);
        return false;
      } catch {
        return true;
      }
    }),
    "Pick Burst sharing should reject schema-v11 payloads and incomplete or out-of-range base and scene controls.");
    const monoGuitarSynthV2Preset = clone(presetV11);
    const monoGuitarSynthV2Stage = monoGuitarSynthV2Preset.stages.find(
      (stage) => stage.effect_id === "mono-guitar-synth",
    );
    monoGuitarSynthV2Stage.effect_version = 2;
    monoGuitarSynthV2Stage.parameters.find(
      (parameter) => parameter.id === "waveform",
    ).value = "organ";
    monoGuitarSynthV2Preset.scenes[0].overrides.find(
      (override) => override.stage_id === monoGuitarSynthV2Stage.id,
    ).parameters[0].value = "organ";
    const monoGuitarSynthV2Share = buildPortablePresetShare(
      monoGuitarSynthV2Preset,
    );
    const monoGuitarSynthV2Parsed = parsePortablePresetShare(
      monoGuitarSynthV2Share.text,
    );
    const parsedMonoGuitarSynthV2 = monoGuitarSynthV2Parsed.stages.find(
      (stage) => stage.effect_id === "mono-guitar-synth",
    );
    assert(parsedMonoGuitarSynthV2.effect_version === 2 &&
      parsedMonoGuitarSynthV2.parameters.find(
        (parameter) => parameter.id === "waveform",
      )?.value === "organ" &&
      monoGuitarSynthV2Parsed.scenes[0].overrides.find(
        (override) => override.stage_id === parsedMonoGuitarSynthV2.id,
      )?.parameters.find((parameter) => parameter.id === "waveform")?.value === "organ",
    "Mono Guitar Synth v2 shares should preserve the project-authored additive-organ base and scene waveform.");
    const monoGuitarSynthV3Preset = clone(presetV12);
    monoGuitarSynthV3Preset.schema_version = 13;
    const monoGuitarSynthV3Stage = monoGuitarSynthV3Preset.stages.find(
      (stage) => stage.effect_id === "mono-guitar-synth",
    );
    monoGuitarSynthV3Stage.effect_version = 3;
    monoGuitarSynthV3Stage.parameters.find(
      (parameter) => parameter.id === "waveform",
    ).value = "fm-four-operator";
    monoGuitarSynthV3Stage.parameters.push(
      { id: "fm_algorithm", type: "choice", value: "routing-12" },
      { id: "fm_index", type: "number", value: 1.5 },
      ...[1, 2, 3, 4].map((value, index) => ({
        id: `fm_op${index + 1}_ratio`, type: "number", value,
      })),
      ...[1, 0.75, 0.5, 0.25].map((value, index) => ({
        id: `fm_op${index + 1}_level`, type: "number", value,
      })),
      ...[0, 0, 0, 0.4].map((value, index) => ({
        id: `fm_op${index + 1}_feedback`, type: "number", value,
      })),
    );
    monoGuitarSynthV3Preset.scenes[0].overrides.find(
      (override) => override.stage_id === monoGuitarSynthV3Stage.id,
    ).parameters.push(
      { id: "fm_algorithm", type: "choice", value: "routing-10" },
      { id: "fm_op4_feedback", type: "number", value: 0.3 },
    );
    const monoGuitarSynthV3Share = buildPortablePresetShare(
      monoGuitarSynthV3Preset,
    );
    const monoGuitarSynthV3Parsed = parsePortablePresetShare(
      monoGuitarSynthV3Share.text,
    );
    const parsedMonoGuitarSynthV3 = monoGuitarSynthV3Parsed.stages.find(
      (stage) => stage.effect_id === "mono-guitar-synth",
    );
    const parsedMonoGuitarSynthV3Values = new Map(
      parsedMonoGuitarSynthV3.parameters.map((parameter) =>
        [parameter.id, parameter.value]),
    );
    const parsedMonoGuitarSynthV3Scene =
      monoGuitarSynthV3Parsed.scenes[0].overrides.find(
        (override) => override.stage_id === parsedMonoGuitarSynthV3.id,
      );
    assert(parsedMonoGuitarSynthV3.effect_version === 3 &&
      parsedMonoGuitarSynthV3.parameters.length === 44 &&
      parsedMonoGuitarSynthV3Values.get("waveform") === "fm-four-operator" &&
      parsedMonoGuitarSynthV3Values.get("fm_algorithm") === "routing-12" &&
      parsedMonoGuitarSynthV3Values.get("fm_op4_feedback") === 0.4 &&
      parsedMonoGuitarSynthV3Scene.parameters.find((parameter) =>
        parameter.id === "fm_algorithm")?.value === "routing-10" &&
      parsedMonoGuitarSynthV3Scene.parameters.find((parameter) =>
        parameter.id === "fm_op4_feedback")?.value === 0.3,
    "Mono Guitar Synth v3 shares should preserve all 44 controls and scene overrides.");
    const monoGuitarSynthV3BeforeSchema13 = clone(monoGuitarSynthV3Preset);
    monoGuitarSynthV3BeforeSchema13.schema_version = 12;
    let v3BeforeSchema13Rejected = false;
    try {
      buildPortablePresetShare(monoGuitarSynthV3BeforeSchema13);
    } catch {
      v3BeforeSchema13Rejected = true;
    }
    assert(v3BeforeSchema13Rejected,
      "Mono Guitar Synth v3 shares must require preset schema v13.");
    const organInMonoGuitarSynthV1 = clone(presetV11);
    const legacyMonoGuitarSynth = organInMonoGuitarSynthV1.stages.find(
      (stage) => stage.effect_id === "mono-guitar-synth",
    );
    legacyMonoGuitarSynth.parameters.find(
      (parameter) => parameter.id === "waveform",
    ).value = "organ";
    let v1OrganRejected = false;
    try {
      buildPortablePresetShare(organInMonoGuitarSynthV1);
    } catch {
      v1OrganRejected = true;
    }
    assert(v1OrganRejected,
      "Mono Guitar Synth v1 shares must reject the v2-only additive-organ waveform.");
    const generatedThreeBandFirV2 = buildPortablePresetShare(
      presetThreeBandFirV2,
    );
    const sharedThreeBandFirV2 = JSON.parse(
      generatedThreeBandFirV2.text,
    ).preset.stages.find((stage) => stage.effect_id === "three-band-drive");
    const parsedThreeBandFirV2 = parsePortablePresetShare(
      generatedThreeBandFirV2.text,
    );
    const parsedThreeBandFirStage = parsedThreeBandFirV2.stages.find(
      (stage) => stage.effect_id === "three-band-drive",
    );
    const parsedThreeBandFirScene = parsedThreeBandFirV2.scenes[0].overrides
      .find((override) => override.stage_id === parsedThreeBandFirStage.id);
    assert(sharedThreeBandFirV2.effect_version === 2 &&
      sharedThreeBandFirV2.cabinet_fir_sample_rate_hz === 48000 &&
      JSON.stringify(sharedThreeBandFirV2.cabinet_fir_coefficients) ===
        JSON.stringify([0.5, -0.125, 0.03125, 0]) &&
      parsedThreeBandFirStage.parameters.find((parameter) =>
        parameter.id === "custom_cabinet_ir_enabled").value === false &&
      parsedThreeBandFirScene.parameters.some((parameter) =>
        parameter.id === "custom_cabinet_ir_enabled" &&
        parameter.value === true),
    "Native-v11 Three-Band Drive v2 shares should preserve exact FIR coefficients, source rate, default bypass, and scene enable override.");
    const firV2Diagnostic = buildBrowserPresetDiagnosticSummary(
      presetThreeBandFirV2,
    );
    const firV2DiagnosticStage = firV2Diagnostic.stages.find((stage) =>
      stage.effect_id === "three-band-drive");
    assert(firV2DiagnosticStage.effect_version === 2 &&
      firV2DiagnosticStage.parameters.length === 24 &&
      firV2DiagnosticStage.parameters.some((parameter) =>
        parameter.id === "custom_cabinet_ir_enabled" &&
        parameter.value === false) &&
      firV2Diagnostic.scenes[0].overrides.some((override) =>
        override.stage_slot === firV2DiagnosticStage.slot &&
        override.parameters.some((parameter) =>
          parameter.id === "custom_cabinet_ir_enabled" &&
          parameter.value === true)),
    "Preset diagnostics should retain Three-Band Drive v2 enable state and scene override.");
    const invalidThreeBandFirCases = [];
    const missingFirPayload = clone(presetThreeBandFirV2);
    delete missingFirPayload.stages.find((stage) =>
      stage.effect_id === "three-band-drive").cabinet_fir_coefficients;
    invalidThreeBandFirCases.push(missingFirPayload);
    const tooManyFirTaps = clone(presetThreeBandFirV2);
    tooManyFirTaps.stages.find((stage) =>
      stage.effect_id === "three-band-drive").cabinet_fir_coefficients =
        Array(513).fill(0);
    invalidThreeBandFirCases.push(tooManyFirTaps);
    const outOfRangeFirTap = clone(presetThreeBandFirV2);
    outOfRangeFirTap.stages.find((stage) =>
      stage.effect_id === "three-band-drive").cabinet_fir_coefficients[1] = 16.01;
    invalidThreeBandFirCases.push(outOfRangeFirTap);
    const nonIntegerFirRate = clone(presetThreeBandFirV2);
    nonIntegerFirRate.stages.find((stage) =>
      stage.effect_id === "three-band-drive").cabinet_fir_sample_rate_hz = 48000.5;
    invalidThreeBandFirCases.push(nonIntegerFirRate);
    const enabledEmptyFir = clone(presetThreeBandFirV2);
    const emptyFirStage = enabledEmptyFir.stages.find((stage) =>
      stage.effect_id === "three-band-drive");
    emptyFirStage.cabinet_fir_coefficients = [];
    emptyFirStage.cabinet_fir_sample_rate_hz = 0;
    emptyFirStage.parameters.find((parameter) =>
      parameter.id === "custom_cabinet_ir_enabled").value = true;
    invalidThreeBandFirCases.push(enabledEmptyFir);
    const legacyVersionWithFir = clone(presetV10);
    Object.assign(legacyVersionWithFir.stages.find((stage) =>
      stage.effect_id === "three-band-drive"), {
      cabinet_fir_coefficients: [1],
      cabinet_fir_sample_rate_hz: 48000,
    });
    invalidThreeBandFirCases.push(legacyVersionWithFir);
    const oldSchemaWithFirV2 = clone(presetThreeBandFirV2);
    oldSchemaWithFirV2.schema_version = 10;
    invalidThreeBandFirCases.push(oldSchemaWithFirV2);
    assert(invalidThreeBandFirCases.every((invalid) => {
      try {
        buildPortablePresetShare(invalid);
        return false;
      } catch {
        return true;
      }
    }),
    "FIR sharing must reject missing payload fields, invalid bounds/rates, enabled-empty FIRs, v1 payloads, and v2 under native schema v10.");
    const invalidMbcV11Cases = [];
    const missingMbcV11Value = clone(presetV11);
    missingMbcV11Value.stages[2].parameters.pop();
    invalidMbcV11Cases.push(missingMbcV11Value);
    const mistypedMbcV11Value = clone(presetV11);
    mistypedMbcV11Value.stages[2].parameters.find((parameter) =>
      parameter.id === "auto_attack_release").type = "number";
    invalidMbcV11Cases.push(mistypedMbcV11Value);
    const outOfRangeMbcV11Value = clone(presetV11);
    outOfRangeMbcV11Value.stages[2].parameters.find((parameter) =>
      parameter.id === "low_ratio").value = 20.01;
    invalidMbcV11Cases.push(outOfRangeMbcV11Value);
    const badChoiceMbcV11Value = clone(presetV11);
    badChoiceMbcV11Value.stages[2].parameters.find((parameter) =>
      parameter.id === "high_detector").value = "true-peak";
    invalidMbcV11Cases.push(badChoiceMbcV11Value);
    const closeMbcV11Crossovers = clone(presetV11);
    closeMbcV11Crossovers.stages[2].parameters.find((parameter) =>
      parameter.id === "mid_high_crossover_hz").value = 355;
    invalidMbcV11Cases.push(closeMbcV11Crossovers);
    const closeMbcV11SceneCrossovers = clone(presetV11);
    closeMbcV11SceneCrossovers.scenes[0].overrides[1].parameters.push({
      id: "mid_high_crossover_hz", type: "number", value: 505,
    });
    invalidMbcV11Cases.push(closeMbcV11SceneCrossovers);
    const missingMonoGuitarSynthParameter = clone(presetV11);
    missingMonoGuitarSynthParameter.stages.find((stage) =>
      stage.effect_id === "mono-guitar-synth").parameters.pop();
    invalidMbcV11Cases.push(missingMonoGuitarSynthParameter);
    const fractionalMonoGuitarSynthStep = clone(presetV11);
    fractionalMonoGuitarSynthStep.stages.find((stage) =>
      stage.effect_id === "mono-guitar-synth").parameters.find((parameter) =>
      parameter.id === "arp_step_1_semitones").value = 1.5;
    invalidMbcV11Cases.push(fractionalMonoGuitarSynthStep);
    const invalidMonoGuitarSynthOverride = clone(presetV11);
    invalidMonoGuitarSynthOverride.scenes[0].overrides.find((override) =>
      override.stage_id === monoGuitarSynthStage.id).parameters[1].type = "number";
    invalidMbcV11Cases.push(invalidMonoGuitarSynthOverride);
    const missingBassAttackSoftenerParameter = clone(presetV11);
    missingBassAttackSoftenerParameter.stages.find((stage) =>
      stage.effect_id === "bass-attack-softener").parameters.pop();
    invalidMbcV11Cases.push(missingBassAttackSoftenerParameter);
    const outOfRangeBassAttackSoftenerParameter = clone(presetV11);
    outOfRangeBassAttackSoftenerParameter.stages.find((stage) =>
      stage.effect_id === "bass-attack-softener").parameters.find((parameter) =>
      parameter.id === "tone_hz").value = 18001;
    invalidMbcV11Cases.push(outOfRangeBassAttackSoftenerParameter);
    const invalidBassAttackSoftenerOverride = clone(presetV11);
    invalidBassAttackSoftenerOverride.scenes[0].overrides.find((override) =>
      override.stage_id === bassAttackSoftenerStage.id).parameters.find((parameter) =>
      parameter.id === "smoothing_ms").value = 100.1;
    invalidMbcV11Cases.push(invalidBassAttackSoftenerOverride);
    const monoGuitarSynthInV10 = clone(presetV10);
    monoGuitarSynthInV10.stages.splice(
      monoGuitarSynthInV10.stages.findIndex((stage) =>
        stage.effect_id === "grunt-boost-project-authored"),
      0,
      clone(monoGuitarSynthStage),
    );
    invalidMbcV11Cases.push(monoGuitarSynthInV10);
    const presetV11BeforeValidation = JSON.stringify(presetV11);
    assert(invalidMbcV11Cases.every((invalid) => {
      try {
        buildPortablePresetShare(invalid);
        return false;
      } catch {
        return true;
      }
    }) && JSON.stringify(presetV11) === presetV11BeforeValidation,
    "Schema-v11 MBC sharing must reject incomplete, mistyped, out-of-range, unsupported-choice, and invalid merged-scene values without mutating the source.");
    const diagnosticV10 = buildBrowserPresetDiagnosticSummary(presetV10);
    const sanitizedDiagnosticV10 = sanitizeBrowserPresetDiagnosticSummary(
      diagnosticV10,
    );
    const expectedThreeBandDiagnostic = presetV10.stages.find((stage) =>
      stage.effect_id === "three-band-drive"
    ).parameters;
    const actualThreeBandDiagnostic = sanitizedDiagnosticV10.stages.find(
      (stage) => stage.effect_id === "three-band-drive",
    )?.parameters;
    let unknownDiagnosticThreeBandRejected = false;
    const unknownDiagnosticThreeBand = clone(presetV10);
    unknownDiagnosticThreeBand.stages.find((stage) =>
      stage.effect_id === "three-band-drive"
    ).parameters.push({ id: "unreviewed_parameter", type: "number", value: 0 });
    try {
      buildBrowserPresetDiagnosticSummary(unknownDiagnosticThreeBand);
    } catch {
      unknownDiagnosticThreeBandRejected = true;
    }
    let invalidDiagnosticThreeBandCrossoverRejected = false;
    const invalidDiagnosticThreeBandCrossover = clone(presetV10);
    invalidDiagnosticThreeBandCrossover.stages.find((stage) =>
      stage.effect_id === "three-band-drive"
    ).parameters.find((parameter) => parameter.id === "mid_high_crossover_hz")
      .value = 319;
    try {
      buildBrowserPresetDiagnosticSummary(invalidDiagnosticThreeBandCrossover);
    } catch {
      invalidDiagnosticThreeBandCrossoverRejected = true;
    }
    let invalidDiagnosticThreeBandOverrideRejected = false;
    const invalidDiagnosticThreeBandOverride = clone(presetV10);
    invalidDiagnosticThreeBandOverride.scenes[0].overrides.at(-1).parameters
      .push({ id: "mid_high_crossover_hz", type: "number", value: 319 });
    try {
      buildBrowserPresetDiagnosticSummary(invalidDiagnosticThreeBandOverride);
    } catch {
      invalidDiagnosticThreeBandOverrideRejected = true;
    }
    assert(actualThreeBandDiagnostic?.length === 23 &&
      JSON.stringify(actualThreeBandDiagnostic) ===
        JSON.stringify(expectedThreeBandDiagnostic) &&
      unknownDiagnosticThreeBandRejected &&
      invalidDiagnosticThreeBandCrossoverRejected &&
      invalidDiagnosticThreeBandOverrideRejected,
    "Native-v10 diagnostics should preserve all 23 Three-Band Drive parameters and reject unknown or invalid base/scene values.");

    const namAsset = (id, path, sha256) => ({
      id,
      kind: "nam_model",
      path,
      sha256,
      provenance: { origin: "user", license: "user", attribution: "user" },
    });
    const namStage = (id, assetId, sha256, quality = "full") => ({
      id,
      effect_id: "nam-amp",
      effect_version: 2,
      enabled: true,
      parameters: [
        { id: "model", type: "asset", value: assetId },
        { id: "input_compensation_db", type: "number", value: 1.5 },
        { id: "tone_tilt_gain_db", type: "number", value: -1 },
        { id: "model_quality", type: "choice", value: quality },
        { id: "model_quality_sha256", type: "string", value: sha256 },
      ],
    });
    const legacyNam = clone(presetV7);
    const legacyNamHash = "b".repeat(64);
    legacyNam.assets = [namAsset(
      "private-legacy-model", "models/legacy.nam", legacyNamHash,
    )];
    legacyNam.stages.push({
      id: "private-legacy-nam-stage",
      effect_id: "nam-amp",
      effect_version: 1,
      enabled: true,
      parameters: [
        { id: "model", type: "asset", value: "private-legacy-model" },
        { id: "tone_tilt_gain_db", type: "number", value: 2 },
      ],
    });
    legacyNam.scenes[0].overrides.push({
      stage_id: "private-legacy-nam-stage",
      enabled: false,
      parameters: [],
    });
    const legacyNamBefore = JSON.stringify(legacyNam);
    const legacyNamSummary = buildBrowserPresetDiagnosticSummary(legacyNam);
    assert(legacyNamSummary.stages.at(-1).effect_id === "nam-amp" &&
      !Object.hasOwn(legacyNamSummary.stages.at(-1), "model_asset_slot") &&
      legacyNamSummary.scenes[0].overrides.at(-1).stage_slot ===
        legacyNam.stages.length - 1 &&
      !Object.hasOwn(sanitizeBrowserPresetDiagnosticSummary(
        legacyNamSummary,
      ).stages.at(-1), "model_asset_slot") &&
      JSON.stringify(legacyNam) === legacyNamBefore,
    "Legacy one-stage NAM diagnostics should retain model binding and scene-to-stage identity without mutating stable input IDs.");

    const sharedNam = clone(presetV10);
    const sharedNamHash = "c".repeat(64);
    sharedNam.assets = [namAsset(
      "private-shared-model", "models/shared.nam", sharedNamHash,
    )];
    const firstNamId = "private-nam-stage-first";
    const secondNamId = "private-nam-stage-second";
    sharedNam.stages.push(
      namStage(firstNamId, "private-shared-model", sharedNamHash, "lite"),
      namStage(secondNamId, "private-shared-model", sharedNamHash, "full"),
    );
    sharedNam.scenes[0].overrides.push(
      {
        stage_id: firstNamId,
        enabled: false,
        parameters: [],
      },
      {
        stage_id: secondNamId,
        enabled: true,
        parameters: [],
      },
    );
    const sharedNamBefore = JSON.stringify(sharedNam);
    const sharedNamSummary = sanitizeBrowserPresetDiagnosticSummary(
      buildBrowserPresetDiagnosticSummary(sharedNam),
    );
    const sharedNamStages = sharedNamSummary.stages.filter((stage) =>
      stage.effect_id === "nam-amp",
    );
    const sharedNamOverrides = sharedNamSummary.scenes[0].overrides.slice(-2);
    const sharedNamSummaryText = JSON.stringify(sharedNamSummary);
    assert(sharedNamStages.length === 2 &&
      sharedNamStages[0].slot === sharedNam.stages.length - 2 &&
      sharedNamStages[1].slot === sharedNam.stages.length - 1 &&
      sharedNamStages.every((stage) => stage.model_asset_slot === 0) &&
      sharedNamStages[0].model_quality === "lite" &&
      sharedNamStages[1].model_quality === "full" &&
      sharedNamOverrides[0].stage_slot === sharedNam.stages.length - 2 &&
      sharedNamOverrides[1].stage_slot === sharedNam.stages.length - 1 &&
      sharedNamOverrides[0].enabled === false &&
      sharedNamOverrides[1].enabled === true &&
      !sharedNamSummaryText.includes(firstNamId) &&
      !sharedNamSummaryText.includes(secondNamId) &&
      !sharedNamSummaryText.includes(sharedNamHash) &&
      JSON.stringify(sharedNam) === sharedNamBefore,
    "Two trailing NAM diagnostics should preserve distinct stage and scene-slot associations, report the shared asset slot, redact raw IDs/hashes, and leave source IDs untouched.");

    const invalidSharedAssetSlot = clone(sharedNamSummary);
    invalidSharedAssetSlot.stages.at(-1).model_asset_slot = 2;
    const nonTrailingNamSummary = clone(sharedNamSummary);
    nonTrailingNamSummary.stages.push({
      slot: nonTrailingNamSummary.stages.length,
      effect_id: "clean-boost",
      effect_version: 1,
      enabled: true,
      parameters: [{ id: "gain_db", type: "number", value: 3 }],
    });
    let invalidSharedAssetSlotRejected = false;
    let nonTrailingNamSummaryRejected = false;
    try {
      sanitizeBrowserPresetDiagnosticSummary(invalidSharedAssetSlot);
    } catch {
      invalidSharedAssetSlotRejected = true;
    }
    try {
      sanitizeBrowserPresetDiagnosticSummary(nonTrailingNamSummary);
    } catch {
      nonTrailingNamSummaryRejected = true;
    }
    assert(invalidSharedAssetSlotRejected && nonTrailingNamSummaryRejected,
      "Sanitized diagnostics should reject out-of-range asset slots and NAM stages that are not trailing.");

    const distinctNam = clone(sharedNam);
    const secondNamHash = "d".repeat(64);
    distinctNam.assets.push(namAsset(
      "private-second-model", "models/second.nam", secondNamHash,
    ));
    distinctNam.stages.at(-1).parameters.find((parameter) =>
      parameter.id === "model").value = "private-second-model";
    distinctNam.stages.at(-1).parameters.find((parameter) =>
      parameter.id === "model_quality_sha256").value = secondNamHash;
    const distinctNamSummary = buildBrowserPresetDiagnosticSummary(distinctNam);
    assert(distinctNamSummary.stages.at(-2).model_asset_slot === 0 &&
      distinctNamSummary.stages.at(-1).model_asset_slot === 1,
    "Two trailing NAM stages with separate exact-hash assets should summarize distinct redacted asset slots.");

    const invalidMultiNamCases = [];
    const nonTrailingNam = clone(sharedNam);
    nonTrailingNam.stages.splice(nonTrailingNam.stages.length - 1, 0, {
      id: "private-middle-stage",
      effect_id: "clean-boost",
      effect_version: 1,
      enabled: true,
      parameters: [{ id: "gain_db", type: "number", value: 3 }],
    });
    invalidMultiNamCases.push(nonTrailingNam);
    const thirdNam = clone(sharedNam);
    thirdNam.stages.push(namStage(
      "private-third-nam-stage", "private-shared-model", sharedNamHash,
    ));
    invalidMultiNamCases.push(thirdNam);
    const orphanNamAsset = clone(legacyNam);
    orphanNamAsset.assets.push(namAsset(
      "private-orphan-model", "models/orphan.nam", "e".repeat(64),
    ));
    invalidMultiNamCases.push(orphanNamAsset);
    const mismatchedNamHash = clone(sharedNam);
    mismatchedNamHash.stages.at(-1).parameters.find((parameter) =>
      parameter.id === "model_quality_sha256").value = "f".repeat(64);
    invalidMultiNamCases.push(mismatchedNamHash);
    const duplicateNamStageId = clone(sharedNam);
    duplicateNamStageId.stages.at(-1).id = duplicateNamStageId.stages.at(-2).id;
    invalidMultiNamCases.push(duplicateNamStageId);
    const overLimitNamAssets = clone(sharedNam);
    overLimitNamAssets.assets.push(namAsset(
      "private-extra-model", "models/extra.nam", "1".repeat(64),
    ));
    invalidMultiNamCases.push(overLimitNamAssets);
    assert(invalidMultiNamCases.every((invalid) => {
      try {
        buildBrowserPresetDiagnosticSummary(invalid);
        return false;
      } catch {
        return true;
      }
    }), "NAM diagnostics should reject non-trailing or excess stages/assets, orphan assets, duplicate stable IDs, and mismatched exact hashes.");
    const invalidThreeBandBoolean = clone(presetV10);
    invalidThreeBandBoolean.stages[4].parameters.find((parameter) =>
      parameter.id === "mid_mute").value = "true";
    const invalidThreeBandRange = clone(presetV10);
    invalidThreeBandRange.stages[4].parameters.find((parameter) =>
      parameter.id === "high_drive").value = 4.01;
    const invalidThreeBandCrossover = clone(presetV10);
    invalidThreeBandCrossover.stages[4].parameters.find((parameter) =>
      parameter.id === "mid_high_crossover_hz").value = 319;
    const missingThreeBandParameter = clone(presetV10);
    missingThreeBandParameter.stages[4].parameters.pop();
    const invalidThreeBandOverride = clone(presetV10);
    invalidThreeBandOverride.scenes[0].overrides[2].parameters[0].value = "fizz";
    const invalidThreeBandOverrideCrossover = clone(presetV10);
    invalidThreeBandOverrideCrossover.scenes[0].overrides[2].parameters.push({
      id: "mid_high_crossover_hz", type: "number", value: 319,
    });
    assert([
      invalidThreeBandBoolean, invalidThreeBandRange, invalidThreeBandCrossover,
      missingThreeBandParameter, invalidThreeBandOverride,
      invalidThreeBandOverrideCrossover,
    ].every((invalid) => {
      try {
        buildPortablePresetShare(invalid);
        return false;
      } catch {
        return true;
      }
    }), "Preset sharing must reject mistyped, out-of-range, missing, and unsupported Three-Band Drive values.");
    const invalidV8MbcShare = clone(presetV8);
    invalidV8MbcShare.stages[2].parameters[0].value = "true";
    let invalidV8MbcShareRejected = false;
    try {
      buildPortablePresetShare(invalidV8MbcShare);
    } catch {
      invalidV8MbcShareRejected = true;
    }
    const v7MbcShare = clone(presetV8);
    v7MbcShare.schema_version = 7;
    let v7MbcShareRejected = false;
    try {
      buildPortablePresetShare(v7MbcShare);
    } catch {
      v7MbcShareRejected = true;
    }
    assert(invalidV8MbcShareRejected && v7MbcShareRejected,
      "Preset sharing must reject invalid MBC booleans and v8 fields in schema v7.");
    const invalidV9MbcMixShare = clone(presetV9);
    invalidV9MbcMixShare.stages[2].parameters[1].value = 1.01;
    let invalidV9MbcMixShareRejected = false;
    try {
      buildPortablePresetShare(invalidV9MbcMixShare);
    } catch {
      invalidV9MbcMixShareRejected = true;
    }
    const missingV9MbcMix = clone(presetV9);
    missingV9MbcMix.stages[2].parameters.pop();
    let missingV9MbcMixRejected = false;
    try {
      buildPortablePresetShare(missingV9MbcMix);
    } catch {
      missingV9MbcMixRejected = true;
    }
    const v8MbcMix = clone(presetV9);
    v8MbcMix.schema_version = 8;
    let v8MbcMixRejected = false;
    try {
      buildPortablePresetShare(v8MbcMix);
    } catch {
      v8MbcMixRejected = true;
    }
    assert(invalidV9MbcMixShareRejected && missingV9MbcMixRejected &&
      v8MbcMixRejected,
    "Preset sharing must validate v9 MBC Mix bounds and reject missing or future-schema Mix fields.");
    const invalidV10Mode = clone(presetV10);
    invalidV10Mode.stages[2].parameters.find((parameter) =>
      parameter.id === "mid_harmonic_mode").value = "tube";
    const missingV10Mode = clone(presetV10);
    missingV10Mode.stages[2].parameters.pop();
    const futureModeInV9 = clone(presetV10);
    futureModeInV9.schema_version = 9;
    assert([invalidV10Mode, missingV10Mode, futureModeInV9].every((invalid) => {
      try {
        buildPortablePresetShare(invalid);
        return false;
      } catch {
        return true;
      }
    }), "Preset sharing must reject unknown, missing, and future-schema MBC modes.");
    const namStageOnlyV7 = clone(presetV7);
    namStageOnlyV7.stages.push({
      id: "private-nam-stage",
      effect_id: "nam-amp",
      effect_version: 1,
      enabled: true,
      parameters: [
        { id: "tone_tilt_gain_db", type: "number", value: 2 },
      ],
    });
    let namStageOnlyV7Rejected = false;
    try {
      buildPortablePresetShare(namStageOnlyV7);
    } catch {
      namStageOnlyV7Rejected = true;
    }
    assert(namStageOnlyV7Rejected,
      "Schema-v7 shares must continue to exclude NAM stages and per-model values.");
    const namPresetV7 = clone(presetV7);
    namPresetV7.assets = [{
      id: "private-model",
      kind: "nam_model",
      path: "models/private.nam",
      sha256: "a".repeat(64),
      provenance: { origin: "user", license: "user", attribution: "user" },
    }];
    namPresetV7.stages.push({
      id: "private-nam-stage",
      effect_id: "nam-amp",
      effect_version: 1,
      enabled: true,
      parameters: [
        { id: "model", type: "asset", value: "private-model" },
        { id: "tone_tilt_gain_db", type: "number", value: 2 },
      ],
    });
    let namPresetV7Rejected = false;
    try {
      buildPortablePresetShare(namPresetV7);
    } catch {
      namPresetV7Rejected = true;
    }
    assert(namPresetV7Rejected,
      "Schema-v7 sharing must continue to reject external model assets.");
    const spreadInV5 = clone(presetV5);
    spreadInV5.output_dsp.spread = clone(outputDspV6.spread);
    spreadInV5.scenes[0].output_dsp.spread = clone(outputDspV6.spread);
    let spreadInV5Rejected = false;
    try {
      buildPortablePresetShare(spreadInV5);
    } catch {
      spreadInV5Rejected = true;
    }
    assert(spreadInV5Rejected,
      "Schema-v5 shares must reject Stereo Spread introduced in schema v6.");
    const springInV4 = clone(presetV4);
    springInV4.output_dsp.reverb.mode = "spring";
    springInV4.scenes[0].output_dsp.reverb.mode = "spring";
    let springInV4Rejected = false;
    try {
      buildPortablePresetShare(springInV4);
    } catch {
      springInV4Rejected = true;
    }
    assert(springInV4Rejected,
      "Schema-v4 shares must reject the Spring mode introduced in schema v5.");

    const invalidCases = [
      ["external assets", (value) => { value.preset.assets = [{ path: "model.nam" }]; }],
      ["controller assignments", (value) => { value.preset.controllers = [{ id: "midi" }]; }],
      ["effect version mismatch", (value) => { value.dependencies.effects[0].version = 9; }],
      ["unsupported wrapper field", (value) => { value.account = "user@example.test"; }],
      ["unsupported effect", (value) => { value.preset.stages[0].effect_id = "unknown-effect"; }],
    ];
    for (const [label, mutate] of invalidCases) {
      const invalid = clone(packageValue);
      mutate(invalid);
      let rejected = false;
      try {
        validatePortablePresetShare(invalid);
      } catch {
        rejected = true;
      }
      assert(rejected, `The share parser should reject ${label}.`);
    }
    const invalidOutputReverbV4 = clone(packageV4);
    invalidOutputReverbV4.preset.output_dsp.reverb.mix_percent = 100.1;
    let invalidOutputReverbV4Rejected = false;
    try {
      validatePortablePresetShare(invalidOutputReverbV4);
    } catch {
      invalidOutputReverbV4Rejected = true;
    }
    assert(invalidOutputReverbV4Rejected,
      "The schema-v4 share parser should reject out-of-range post-chain reverb settings.");
    const wrongOrder = clone(packageValue);
    [wrongOrder.preset.stages[0], wrongOrder.preset.stages[1]] =
      [wrongOrder.preset.stages[1], wrongOrder.preset.stages[0]];
    [wrongOrder.dependencies.effects[0], wrongOrder.dependencies.effects[1]] =
      [wrongOrder.dependencies.effects[1], wrongOrder.dependencies.effects[0]];
    assert(validatePortablePresetShare(wrongOrder).stages[0].effect_id === "delay",
      "A move within the pipeline should preserve the reviewed order.");
    wrongOrder.preset.stages.reverse();
    wrongOrder.dependencies.effects.reverse();
    let wrongOrderRejected = false;
    try {
      validatePortablePresetShare(wrongOrder);
    } catch {
      wrongOrderRejected = true;
    }
    assert(wrongOrderRejected, "The share parser should reject unsupported chain order.");
    let duplicateRejected = false;
    try {
      parsePortablePresetShare(generatedV3.text.replace(
        '"share_schema_version": 1,',
        '"share_schema_version": 1, "share_schema_version": 1,',
      ));
    } catch {
      duplicateRejected = true;
    }
    assert(duplicateRejected, "Duplicate JSON keys must be rejected before import.");
    let oversizedRejected = false;
    try {
      parsePortablePresetShare(`${generatedV3.text}${" ".repeat(1024 * 1024)}`);
    } catch {
      oversizedRejected = true;
    }
    assert(oversizedRejected, "Oversized share files must be rejected.");

    const previewButton = document.querySelector("#preset-share-preview-button");
    const review = document.querySelector("#preset-share-review");
    const download = document.querySelector("#preset-share-download");
    const preview = document.querySelector("#preset-share-preview");
    const status = document.querySelector("#preset-share-status");
    assert(previewButton && review && download && preview && status &&
      review.disabled && download.disabled,
    "Share controls should be mounted and unavailable before a validated preset.");

    window.dispatchEvent(new CustomEvent("multifx-browser-preset-loaded", {
      detail: { preset: presetThreeBandFirV2 },
    }));
    previewButton.click();
    const cabinetPreview = preview.textContent;
    assert(status.textContent.includes("4 taps at 48000 Hz") &&
      !review.checked && !review.disabled && download.disabled,
    "The preview must disclose a bypassed cabinet before review.");
    window.dispatchEvent(new CustomEvent("multifx-locale-change", { detail: { locale: "id" } }));
    assert(status.textContent.includes("4 tap pada 48000 Hz") &&
      preview.textContent === cabinetPreview && !review.checked && download.disabled,
    "Cabinet details must survive locale changes without accepting the preview.");
    window.dispatchEvent(new CustomEvent("multifx-locale-change", { detail: { locale: "en" } }));

    window.dispatchEvent(new CustomEvent("multifx-browser-preset-loaded", {
      detail: { preset: presetV3 },
    }));
    const previewStart = performance.now();
    previewButton.click();
    const uiPreviewMs = performance.now() - previewStart;
    const uiPackage = JSON.parse(preview.textContent);
    assert(uiPackage.preset.stages.length === 3 && download.disabled &&
      !review.disabled && !review.checked,
    "A loaded preset should create a review-gated complete supported graph preview.");
    const previewBeforeLocale = preview.textContent;
    const localeBeforeSwitch = document.documentElement.lang || "en";
    window.dispatchEvent(new CustomEvent("multifx-locale-change", {
      detail: { locale: "id" },
    }));
    assert(status.textContent ===
      "Pratinjau siap. Nama dan ID privat telah diganti; tinjau JSON sebelum mengunduh." &&
      preview.textContent === previewBeforeLocale && !review.disabled && !review.checked &&
      download.disabled,
    "Switching locale should translate share status without replacing reviewed JSON or controls.");
    window.dispatchEvent(new CustomEvent("multifx-locale-change", {
      detail: { locale: localeBeforeSwitch },
    }));
    assert(status.textContent ===
      "Preview ready. Private names and IDs were replaced; review the exact JSON before download." &&
      preview.textContent === previewBeforeLocale,
    "Restoring locale should retain the exact prepared share preview.");

    const originalCreateObjectUrl = Object.getOwnPropertyDescriptor(URL, "createObjectURL");
    const originalRevokeObjectUrl = Object.getOwnPropertyDescriptor(URL, "revokeObjectURL");
    const originalAnchorClick = Object.getOwnPropertyDescriptor(HTMLAnchorElement.prototype, "click");
    let downloadedBlob = null;
    let downloadedFilename = "";
    Object.defineProperty(URL, "createObjectURL", {
      configurable: true,
      value: (blob) => {
        downloadedBlob = blob;
        return "blob:preset-share-test";
      },
    });
    Object.defineProperty(URL, "revokeObjectURL", { configurable: true, value: () => {} });
    Object.defineProperty(HTMLAnchorElement.prototype, "click", {
      configurable: true,
      value() { downloadedFilename = this.download; },
    });
    try {
      review.checked = true;
      review.dispatchEvent(new Event("change", { bubbles: true }));
      assert(!download.disabled, "Review confirmation should enable the download.");
      download.click();
      assert(downloadedBlob && downloadedFilename === "multifx-preset-share-v1.json" &&
        await downloadedBlob.text() === preview.textContent,
      "The download should exactly match the reviewed preview.");
    } finally {
      if (originalCreateObjectUrl === undefined) delete URL.createObjectURL;
      else Object.defineProperty(URL, "createObjectURL", originalCreateObjectUrl);
      if (originalRevokeObjectUrl === undefined) delete URL.revokeObjectURL;
      else Object.defineProperty(URL, "revokeObjectURL", originalRevokeObjectUrl);
      if (originalAnchorClick === undefined) delete HTMLAnchorElement.prototype.click;
      else Object.defineProperty(HTMLAnchorElement.prototype, "click", originalAnchorClick);
    }

    window.dispatchEvent(new CustomEvent("multifx-browser-preset-loaded", {
      detail: { preset: presetV2 },
    }));
    assert(download.disabled && !review.checked,
      "Loading another preset should invalidate the previous reviewed bytes.");

    const importButton = document.querySelector("#preset-share-import-button");
    const importFile = document.querySelector("#preset-share-import-file");
    const importStart = performance.now();
    chooseFile(importFile, generatedV3.text, "portable-preset.json");
    const importDeadline = performance.now() + 1000;
    while ((window.__presetShareImports.length === 0 ||
            !status.textContent.includes("loaded for review")) &&
           performance.now() < importDeadline) {
      await new Promise((resolve) => setTimeout(resolve, 5));
    }
    const importMs = performance.now() - importStart;
    assert(importButton && window.__presetShareImports.length === 1 &&
      window.__presetShareImports[0].id === "shared-preset" &&
      window.__presetShareImports[0].scenes[0].name === "Scene 1" &&
      status.textContent.includes("loaded for review"),
    "A valid share should pass normalized JSON through the native preset-file route without applying it.");
    const importsBeforeRejectedFile = window.__presetShareImports.length;
    const unsafeShare = clone(packageValue);
    unsafeShare.preset.assets = [{ path: "private/model.nam" }];
    chooseFile(importFile, JSON.stringify(unsafeShare), "unsupported-preset.json");
    await new Promise((resolve) => setTimeout(resolve, 20));
    assert(window.__presetShareImports.length === importsBeforeRejectedFile &&
      status.textContent.startsWith("Import rejected;"),
    "A share with external assets should be rejected before app import.");

    assert(window.__presetShareNetworkCalls === 0 &&
      window.__presetShareDeviceRequests === 0 &&
      window.__presetShareAudioContexts === 0,
    "Preset sharing must not access network services, audio devices, or AudioContext.");
    result.dataset.status = "passed";
    const polyPitchPreset = clone(presetV3);
    polyPitchPreset.schema_version = 13;
    polyPitchPreset.output_dsp = clone(outputDspV6);
    polyPitchPreset.stages = [{
      id: "private-poly-pitch-stage",
      effect_id: "poly-pitch",
      effect_version: 1,
      enabled: true,
      parameters: [
        ["mode", 2], ["pitch_semitones", -7],
        ["expression_target_semitones", 12],
        ["expression_position_percent", 0], ["mix", 1],
        ["level_db", 0], ["global_mix_enabled", 1],
        ["global_mix_offset_pp", -20],
        ["pre_drop_pitch_semitones", -3.5], ["pre_drop_mix", 0.4],
      ].map(([id, value]) => ({ id, type: "number", value })),
    }];
    polyPitchPreset.scenes = [{
      id: "private-poly-pitch-scene",
      name: "Drop Practice",
      overrides: [{
        stage_id: "private-poly-pitch-stage",
        enabled: true,
        parameters: [{ id: "pitch_semitones", type: "number", value: -12 }],
      }],
    }];
    const polyPitchShare = buildPortablePresetShare(polyPitchPreset);
    const polyPitchImported = parsePortablePresetShare(polyPitchShare.text);
    assert(polyPitchImported.schema_version === 13 &&
      polyPitchImported.stages[0].effect_id === "poly-pitch" &&
      polyPitchImported.stages[0].parameters.find((parameter) =>
        parameter.id === "global_mix_enabled").value === 1 &&
      polyPitchImported.scenes[0].overrides[0].parameters[0].value === -12,
    "Schema-v13 portable share must retain Poly Pitch Drop Tune and scene settings.");

    const octobotPreset = clone(presetV3);
    octobotPreset.schema_version = 13;
    octobotPreset.output_dsp = clone(outputDspV6);
    octobotPreset.stages = [{
      id: "private-octobot-stage",
      effect_id: "octobot",
      effect_version: 1,
      enabled: true,
      parameters: [
        { id: "direct", type: "number", value: 0.65 },
        { id: "down", type: "number", value: 0.2 },
        { id: "sizzle", type: "number", value: 0.25 },
      ],
    }];
    octobotPreset.scenes = [{
      id: "private-octobot-scene",
      name: "Octave practice",
      overrides: [{
        stage_id: "private-octobot-stage",
        enabled: true,
        parameters: [{ id: "down", type: "number", value: 0.42 }],
      }],
    }];
    const octobotShare = buildPortablePresetShare(octobotPreset);
    const octobotImported = parsePortablePresetShare(octobotShare.text);
    assert(octobotImported.stages[0].effect_id === "octobot" &&
      octobotImported.stages[0].parameters.map((parameter) => parameter.id).join() ===
        "direct,down,sizzle" &&
      octobotImported.stages[0].parameters.map((parameter) => parameter.value).join() ===
        "0.65,0.2,0.25" &&
      octobotImported.scenes[0].overrides[0].parameters[0].value === 0.42,
    "Octobot portable share must retain all three branch levels and its scene override.");

    const celestialPreset = clone(presetV3);
    celestialPreset.schema_version = 13;
    celestialPreset.output_dsp = clone(outputDspV6);
    celestialPreset.stages = [{
      id: "private-celestial-stage",
      effect_id: "celestial-reverb",
      effect_version: 1,
      enabled: true,
      parameters: Object.entries({
        mix: 0.55, decay_seconds: 4.35, pitch_1_semitones: -11.5,
        pitch_2_semitones: 7.5, pitch_decay_seconds: 3.65,
        high_cut_hz: 7300, blend: 0.6, spillover: 1,
      }).map(([id, value]) => ({ id, type: "number", value })),
    }];
    celestialPreset.scenes = [{
      id: "private-celestial-scene",
      name: "Unison bypass",
      overrides: [{
        stage_id: "private-celestial-stage",
        enabled: false,
        parameters: [
          { id: "pitch_1_semitones", type: "number", value: 0 },
          { id: "pitch_2_semitones", type: "number", value: 0 },
          { id: "spillover", type: "number", value: 0 },
        ],
      }],
    }];
    const celestialShare = buildPortablePresetShare(celestialPreset);
    const celestialImported = parsePortablePresetShare(celestialShare.text);
    assert(celestialImported.stages[0].effect_id === "celestial-reverb" &&
      celestialImported.stages[0].parameters.length === 8 &&
      celestialImported.stages[0].parameters.find((parameter) =>
        parameter.id === "pitch_1_semitones").value === -11.5 &&
      celestialImported.scenes[0].overrides[0].parameters.length === 3,
    "Celestial preset share must retain all feedback controls and dormant scene values.");

    result.textContent = JSON.stringify({
      status: "passed",
      schema_versions: [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
      included_stage_count: packageValue.preset.stages.length,
      generated_bytes: new TextEncoder().encode(generatedV3.text).byteLength,
      generation_ms: Number(generationMs.toFixed(3)),
      browser_preview_ms: Number(uiPreviewMs.toFixed(3)),
      import_validation_ms: Number(importMs.toFixed(3)),
      maximum_share_bytes: 1024 * 1024,
      audio_buffer_memory_bytes: 0,
      dsp_callback_percent: 0,
      audio_contexts: window.__presetShareAudioContexts,
      network_calls: window.__presetShareNetworkCalls,
      device_requests: window.__presetShareDeviceRequests,
    });
  } catch (error) {
    result.dataset.status = "failed";
    result.textContent = error instanceof Error ? error.stack || error.message : String(error);
  }
}

await run();
