import assert from "node:assert/strict";
import test from "node:test";
import {
  activeRigSignalOrder, moveRigBlock, rigProcessOrder,
  buildPresetProcessOrder, BROWSER_PRESET_EFFECT_INDEX, PRESET_STAGE_LIMIT, validNumericStage, NUMERIC_SCHEMAS, checkNumericStage,
  canApplyPresetProcessOrder, numericStageControls, plexDelayPresetParameters, NUMERIC_KEYS,
} from "./preset_process_order.mjs";
import { validDriveScene } from "./scene_drives.mjs";

test("Poly Pitch preset keeps static, pedal, and Drop Tune controls typed", () => {
  const id = "poly-pitch";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 22);
  const schema = NUMERIC_SCHEMAS[id];
  const defaults = Object.fromEntries(
    Object.entries(schema).map(([key, spec]) => [key, spec.defaultValue]),
  );
  assert.deepEqual(numericStageControls({ [id]: defaults }).polyPitch,
    [0, 0, 12, 0, 1, 0, 0, 0, 0, 1]);
  assert.equal(validNumericStage(id, defaults), true);
  const pedal = {
    ...defaults,
    mode: 1,
    expression_target_semitones: -7.5,
    expression_position_percent: 62,
    mix: 0.35,
    level_db: -3.2,
    global_mix_enabled: 1,
    global_mix_offset_pp: 20,
  };
  assert.equal(validNumericStage(id, pedal), true);
  assert.deepEqual(numericStageControls({ [id]: pedal }).polyPitch,
    [1, 0, -7.5, 62, 0.35, -3.2, 1, 20, 0, 1]);
  const drop = {
    ...defaults,
    mode: 2,
    pitch_semitones: -7,
    mix: 1,
    global_mix_enabled: 1,
    global_mix_offset_pp: -20,
    pre_drop_pitch_semitones: -3.5,
    pre_drop_mix: 0.4,
  };
  assert.equal(validNumericStage(id, drop), true);
  assert.deepEqual(numericStageControls({ [id]: drop }).polyPitch,
    [2, -7, 12, 0, 1, 0, 1, -20, -3.5, 0.4]);
  for (const edit of [
    { mode: 3 }, { pitch_semitones: 24.5 },
    { expression_target_semitones: -24.5 },
    { expression_position_percent: 100.5 }, { mix: 1.01 },
    { level_db: 12.1 }, { global_mix_enabled: 0.5 },
    { global_mix_offset_pp: 50.5 },
  ]) {
    assert.equal(validNumericStage(id, { ...defaults, ...edit }), false);
  }
  for (const edit of [
    { pitch_semitones: -7.5 }, { pitch_semitones: -12.5 },
    { pitch_semitones: 0.5 }, { mix: 0.99 },
  ]) {
    assert.equal(validNumericStage(id, { ...drop, ...edit }), false);
  }
});

test("Plex Matrix Delay retains every line and advanced setting through preset scenes", () => {
  const id = "plex-delay";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 76);
  const schema = NUMERIC_SCHEMAS[id];
  assert.equal(Object.keys(schema).length, 104);
  const base = Object.fromEntries(Object.entries(schema).map(([key, spec]) => [key, spec.defaultValue]));
  assert.equal(validNumericStage(id, base), true);
  const saved = { ...base, pitch_mode: 2, active_lines: 8, input_select: 2,
    delay_lfo_enabled: 1, delay_lfo_tempo_sync: 1, delay_lfo_division: 7,
    line_8_time_mode: 1, line_8_division: 11, line_8_pitch_shift_semitones: -12,
    line_8_pitch_detune_cents: 23, line_8_pan_percent: 100 };
  assert.equal(validNumericStage(id, saved), true);
  const mapped = numericStageControls({ [id]: saved }).plexDelay;
  assert.equal(mapped.pitchMode, "shift");
  assert.equal(mapped.pitchShiftEnabled, true);
  assert.equal(mapped.inputSelect, 2);
  assert.equal(mapped.delayLfoTempoSync, true);
  assert.equal(mapped.lines[7].timeMode, 1);
  assert.equal(mapped.lines[7].division, 11);
  assert.equal(mapped.lines[7].pitchShiftSemitones, -12);
  assert.equal(mapped.lines[7].pitchDetuneCents, 23);
  assert.equal(mapped.lines[7].pan, 1);
  assert.deepEqual(plexDelayPresetParameters(mapped), saved);
  const stage = { effect_id: id, effect_version: 1,
    parameters: Object.entries(base).map(([key, value]) => ({ id: key, value })) };
  const edits = Object.entries(saved).filter(([key, value]) => base[key] !== value)
    .map(([key, value]) => ({ id: key, value }));
  checkNumericStage(stage, edits);
  for (const edit of [{ pitch_mode: 3 }, { active_lines: 9 }, { line_8_division: 12 },
    { wet_filter_type: 9 }, { delay_lfo_depth_ms: 8.01 }, { line_8_pan_percent: 101 },
    { line_8_pitch_shift_semitones: 24.5 }, { mix_percent: 25.5 }])
    assert.equal(validNumericStage(id, { ...base, ...edit }), false);
});

test("Rhythm Tap retains hidden intervals and validates units after merging scenes", () => {
  const id = "rhythm-tap-delay";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 75);
  const base = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({}).rhythmTapDelay,
    [4,120,0,25,0,50,1,100,0,20000,0.25,0,0,...Array(10).fill(220),...Array(15).fill(0)]);
  const saved = { ...base, interval_10: 1900, tap_10_db: -12, bypass_mode: 1 };
  assert.ok(validNumericStage(id, saved));
  const values = numericStageControls({ [id]: saved }).rhythmTapDelay;
  assert.deepEqual([values[22], values[32], values[37]], [1900, -12, 1]);
  const stage = { effect_id: id, effect_version: 1,
    parameters: Object.entries(saved).map(([id, value]) => ({ id, value })) };
  const edits = [{ id: "quantize", value: 11 }];
  assert.throws(() => checkNumericStage(stage, edits));
  for (let i = 1; i <= 10; i++) edits.push({ id: "interval_" + i, value: i });
  checkNumericStage(stage, edits);
  for (const edit of [{ interval_1: 0 }, { tap_10_db: -81 }, { feedback_percent: 96 },
    { bypass_mode: 2 }, { quantize: 16 }, { mix: 0.333 }, { level_db: 0.25 }])
    assert.equal(validNumericStage(id, { ...saved, ...edit }), false);
});

test("Pitch Sequence preserves dormant Freeze and Glitch edits in WASM order", () => {
  const id = "pitch-sequence";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 74);
  const base = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  const saved = { ...base, shift_16: -12, mode_16: 2, mode_2: 1, freeze_window_ms: 60 };
  assert.ok(validNumericStage(id, saved));
  const values = numericStageControls({ [id]: saved }).pitchSequence;
  assert.deepEqual(values.slice(32), [4, 0, 0, 4, 250, 120, 15, 7, 40, 60, 1, 1]);
  assert.deepEqual([values[15], values[17], values[31]], [-12, 1, 2]);
  for (const edit of [{ shift_16: -12.5 }, { mode_2: 3 }, { steps: 0 }, { run: 0.5 },
    { division: 12 }, { tempo_bpm: 29 }, { freeze_window_ms: 121 }, { mix: 0.333 }])
    assert.equal(validNumericStage(id, { ...base, ...edit }), false);
});

test("Porta Preamp recalls both gain stages and half-dB controls", () => {
  const id = "porta-preamp";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 73);
  const base = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: base }).portaPreamp, [6, 3, 0, 0, 0]);
  const settings = { gain_1_db: 21.5, gain_2_db: 9, bass_db: 3.5, treble_db: -2, level_db: -7.5 };
  assert.ok(validNumericStage(id, settings));
  assert.deepEqual(numericStageControls({ [id]: settings }).portaPreamp, [21.5, 9, 3.5, -2, -7.5]);
  for (const edit of [{ gain_1_db: 24.5 }, { gain_2_db: -12.5 }, { bass_db: 3.25 },
    { treble_db: 12.5 }, { level_db: -24.5 }])
    assert.equal(validNumericStage(id, { ...base, ...edit }), false);
});

test("Multi-Delay keeps four lines and checks master feedback after merging scenes", () => {
  const id = "multi-delay";
  const schema = NUMERIC_SCHEMAS[id];
  const base = Object.fromEntries(Object.entries(schema).map(([k, v]) => [k, v.defaultValue]));
  assert.equal(Object.keys(base).length, 128);
  assert.deepEqual([1, 2, 3, 4].map(i => base[`line${i}_time_ms`]), [250, 375, 500, 750]);
  const stage = { effect_id: id, effect_version: 1,
    parameters: Object.entries(base).map(([id, value]) => ({ id, value })) };
  for (let topology = 0; topology < 6; topology++) {
    const apply = () => checkNumericStage(stage, [{ id: "topology", value: topology },
      { id: "diffusor_master_feedback", value: 200 }]);
    if (topology < 3) assert.throws(apply);
    else apply();
  }
  for (const edit of [{ low_cut_slope: 7 }, { line4_time_ms: 1999.5 },
    { motor_speed: 1.0005 }, { band_lfo_division: 14 }, { diffusor_swell_enabled: 2 }])
    assert.equal(validNumericStage(id, { ...base, ...edit }), false);
});

test("Vibe retains the free rate, local clock and hidden stage and spread values", () => {
  const id = "vibe";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 71);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).vibe, [1.5, 0.7, 0.2, 2, 0.5, 1, 0, 4, 120]);
  const saved = { ...defaults, depth: 0, trem: 0, stages: 1, rate_mode: 1, note_division: 7, tempo_bpm: 180 };
  assert.ok(validNumericStage(id, saved));
  assert.deepEqual(numericStageControls({ [id]: saved }).vibe, [1.5, 0, 0, 1, 0.5, 1, 1, 7, 180]);
  for (const edit of [{ rate_hz: 1.55 }, { stages: 3 }, { rate_mode: 2 }, { note_division: 12 },
      { level: 2.01 }, { tempo_bpm: 19 }, { spread: 50 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Dual-Engine Distortion keeps the parallel blend in series mode", () => {
  const id = "dual-engine-distortion";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 70);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).dualEngineDistortion, [0.25, 0.7, 0.6, 0.5, 0.5, 0, 0, 0]);
  const series = { ...defaults, blend: 0.3, mode: 1, bass_boost: 1, level_db: -6.5 };
  assert.ok(validNumericStage(id, series));
  assert.deepEqual(numericStageControls({ [id]: series }).dualEngineDistortion.slice(4), [0.3, 1, 1, -6.5]);
  for (const edit of [{ gain_a: 1.01 }, { tone_b: 0.333 }, { blend: 30 }, { mode: 2 },
      { bass_boost: 0.5 }, { level_db: 0.25 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("De-Esser retains fractional Q and reduction and accepts a dry scene", () => {
  const id = "de-esser";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 69);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).deEsser, [6500, 1.5, -30, 12, 2, 80]);
  assert.ok(validNumericStage(id, { ...defaults, detector_q: 0.8, max_reduction_db: 15.5 }));
  assert.ok(validNumericStage(id, { ...defaults, attack_ms: 0, max_reduction_db: 0 }));
  for (const edit of [{ detector_frequency_hz: 2450 }, { detector_q: 1.55 }, { threshold_dbfs: -5 },
      { max_reduction_db: 15.25 }, { attack_ms: -1 }, { release_ms: 51 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Megatap Delay validates feedback routing and fractional Global Mix", () => {
  const id = "megatap-delay";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 68);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).megatapDelay,
    [1000, 16, 1, 0, 2, 1, 0, 1, 100, 0, 0, 0, 16, 20, 20000, 0, 10, 0.5, 0, -70, 400, 15, 0, 0.25, 0, 0, 0, 0, 0]);
  assert.ok(validNumericStage(id, { ...defaults, tap_count: 64, feedback_tap: 64, global_mix_offset: -0.15 }));
  for (const edit of [{ tap_count: 15 }, { feedback_tap: 17 }, { time_alpha: 0.24 }, { feedback: 0.96 },
      { global_mix_offset: 15 }, { input_select: 3 }, { envelope_enabled: 2 }, { level_db: 0.25 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Auto-Pan keeps the free rate and a valid sync division independently", () => {
  const id = "auto-pan";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 67);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).autoPan, [0.5, 0.75, 1, 0, 120, 5]);
  assert.ok(validNumericStage(id, { ...defaults, tempo_sync: 1, division: 15, rate_hz: 1.75 }));
  for (const edit of [{ rate_hz: 0.07 }, { depth: 0.755 }, { waveform: 3 }, { tempo_sync: 2 },
      { tempo_bpm: 29 }, { division: 0 }, { division: 16 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Ten-Tap Delay retains dormant levels and offset in WASM order", () => {
  const id = "ten-tap-delay";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 66);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).tenTapDelay,
    [4, 220, 120, 0, 30, 0, 50, 100, 1, 100, 0, 20000, 0.25, 0, 0, ...Array(12).fill(0)]);
  const saved = { ...defaults, tap_10_db: -12, level_db: -0.5, global_mix_offset: 25 };
  assert.ok(validNumericStage(id, saved));
  assert.deepEqual(numericStageControls({ [id]: saved }).tenTapDelay.slice(24), [-12, 0, 25]);
  for (const edit of [{ tap_count: 11 }, { tap_10_db: -81 }, { division: 16 }, { level_db: 0.25 },
      { low_cut_hz: 11 }, { pan_shape: 4 }, { ratio_percent: 49 }, { global_mix_offset: 51 }])
    assert.ok(!validNumericStage(id, { ...saved, ...edit }));
});

test("Shuffling Looper serializes controls only and rejects silently clamped cuts", () => {
  const id = "shuffling-looper";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 65);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).shufflingLooper,
    [8, 8, 0.5, 0, 0, 0, 0, 0, 0.7, 0, 0, -12, 12, 0, 120]);
  assert.ok(validNumericStage(id, { ...defaults, low_cut_hz: 20, high_cut_hz: 20000, quantize_recording: 1 }));
  for (const edit of [{ low_cut_hz: 19 }, { high_cut_hz: 1 }, { playback: 0.555 }, { slices: 1 },
      { sequence_length: 33 }, { interval1_semitones: -13 }, { quantize_recording: 2 }, { tempo_bpm: 39 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Auto-Swell Delay preserves manual time and dry routing in tempo sync", () => {
  const id = "auto-swell-delay";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 64);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).autoSwellDelay,
    [350, 0.25, 0.25, 0, 4, 120, 300, 0.15, 0.7, -36, 1, 0, 0]);
  assert.ok(validNumericStage(id, { ...defaults, time_mode: 1, tap_division: 11, dry: 1, mix: 0 }));
  for (const edit of [{ tap_division: 12 }, { time_mode: 2 }, { dry: 0.5 }, { feedback: 0.96 },
      { swell_ms: 5001 }, { sense_db: -72.5 }, { taper: 3 }, { spillover: 2 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Harmonic Tremolo keeps free rate and all nine synced divisions", () => {
  const id = "harmonic-tremolo";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 63);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).harmonicTremolo,
    [3, 0.65, 700, 0, 0, 120, 1, 1, 10, 0]);
  for (const [division_index, beats] of [0.0625, 0.125, 0.25, 0.5, 1, 2, 4, 8, 16].entries()) {
    const values = { ...defaults, division_index, tempo_sync: 1, rate_hz: 4.25 };
    assert.ok(validNumericStage(id, values));
    assert.deepEqual(numericStageControls({ [id]: values }).harmonicTremolo,
      [4.25, 0.65, 700, 0, 1, 120, beats, 1, 10, 0]);
  }
  for (const edit of [{ waveform: 3 }, { mode: 2 }, { stereo_alternation: 0.5 },
      { rate_hz: 4.255 }, { division_index: 9 }, { smoothing_ms: 1.5 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Resonant Delay stores filter settings even with feedback off", () => {
  const id = "resonant-delay";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 62);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).resonantDelay, [350, 0.35, 800, 2, 0.25]);
  assert.ok(validNumericStage(id, { ...defaults, feedback: 0, mix: 1, resonance_q: 3.5 }));
  for (const edit of [{ time_ms: 125.5 }, { feedback: 0.96 }, { center_hz: 49 },
      { resonance_q: 3.55 }, { mix: 0.555 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Stereo Enhancer keeps dormant ADT settings and independent requested cutoffs", () => {
  const id = "enhancer";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 61);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).enhancer,
    [0, 1, 0.25, 120, 12000, 7, 0, 0, 1, 0, 1, 15, 25, 130, 1, 1, 1]);
  assert.ok(validNumericStage(id, { ...defaults, low_cut_hz: 1500, high_cut_hz: 1000 }));
  for (const edit of [{ mode: 4 }, { phase_invert: 0.5 }, { classic_delay_ms: 7.05 },
      { adt_spread_crossover_hz: 130.25 }, { adt_spread_offset_ms: -25 }, { adt_spread_diffuse_enabled: 2 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Phrase Looper recalls settings without arming recording or storing transport", () => {
  const id = "phrase-looper";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 60);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).phraseLooper,
    [0, 0, 1, 0, 0, 0, 0, -36, 0, 120, 0, 0, 0]);
  for (const edit of [{ speed: 1.5 }, { auto_record: 1 }, { high_pass_hz: 99 },
      { tempo_bpm: 301 }, { subdivision: 5 }, { playback_db: -0.05 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Convolution Reverb retains both disabled filters, wet level and tails", () => {
  const id = "convolution-reverb";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 58);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).convolutionReverb, [0.25, 0, 0, 0, 0]);
  for (const edit of [{ mix: 0.125 }, { level_db: 0.25 }, { high_pass_hz: 10001 },
      { low_pass_hz: 8401 }, { tails: 0.5 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Shimmer Reverb retains inactive pitch, return filtering and bypass tails", () => {
  const id = "shimmer-reverb";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 57);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).shimmerReverb, [3, 6500, 0.85, 0.25, 80, 12, 1, 0.25, 0, 0]);
  const values = { ...defaults, feedback: 0, pitch_semitones: 7.5, shimmer_intensity: 0, spillover: 1 };
  assert.ok(validNumericStage(id, values));
  assert.deepEqual(numericStageControls({ [id]: values }).shimmerReverb, [3, 6500, 0.85, 0, 80, 7.5, 0, 0.25, 0, 1]);
  for (const edit of [{ decay_seconds: 0.21 }, { damping_hz: 6501 }, { diffusion: 1.01 }, { feedback: 0.66 },
      { high_pass_hz: 21 }, { pitch_semitones: 0.5 }, { shimmer_intensity: 0.105 }, { mix: -0.01 },
      { level_db: 0.1 }, { spillover: 0.5 }])
    assert.ok(!validNumericStage(id, { ...values, ...edit }));
});

test("Celestial Reverb keeps all pitch-return and spillover controls in rig order", () => {
  const id = "celestial-reverb";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 77);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id])
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).celestialReverb,
    [0.25, 3, 12, 7, 2, 9000, 0.5, 0]);
  assert.equal(validNumericStage(id, defaults), true);
  const saved = { ...defaults, mix: 0.55, decay_seconds: 4.35,
    pitch_1_semitones: -11.5, pitch_2_semitones: 7.5,
    pitch_decay_seconds: 3.65, high_cut_hz: 7300, blend: 0.6, spillover: 1 };
  assert.equal(validNumericStage(id, saved), true);
  assert.deepEqual(numericStageControls({ [id]: saved }).celestialReverb,
    [0.55, 4.35, -11.5, 7.5, 3.65, 7300, 0.6, 1]);
  const stage = { effect_id: id, effect_version: 1,
    parameters: Object.entries(defaults).map(([key, value]) => ({ id: key, value })) };
  checkNumericStage(stage, Object.entries(saved).map(([key, value]) => ({ id: key, value })));
  for (const edit of [{ mix: 1.01 }, { decay_seconds: 4.36 },
    { pitch_1_semitones: 12.5 }, { pitch_2_semitones: -12.5 },
    { pitch_decay_seconds: 12.05 }, { high_cut_hz: 7350 },
    { blend: -0.01 }, { spillover: 0.5 }]) {
    assert.equal(validNumericStage(id, { ...defaults, ...edit }), false);
  }
});

test("Feedback Generator keeps the hidden dry level and requires discrete interval and kill settings", () => {
  const id = "feedback-generator";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 56);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).feedbackGenerator, [1, 0.35, 15, 600, 0, 1, -48]);
  const values = { ...defaults, interval_type: 7, dry_kill: 1, dry_level: 0.8 };
  assert.ok(validNumericStage(id, values));
  assert.deepEqual(numericStageControls({ [id]: values }).feedbackGenerator, [7, 0.35, 15, 600, 1, 0.8, -48]);
  for (const edit of [{ interval_type: 1.5 }, { interval_type: 8 }, { dry_kill: 0.5 }, { dry_level: 1.01 },
      { attack_ms: 2001 }, { release_ms: 5001 }, { feedback_gain: 0.345 }, { silence_threshold_db: -91 }])
    assert.ok(!validNumericStage(id, { ...values, ...edit }));
});

test("Pitch Feedback Delay preserves half steps and six-second echoes", () => {
  const id = "pitch-feedback-delay";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 55);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).pitchFeedbackDelay, [350, 0.35, 0.25, 7]);
  const values = { time_ms: 6000, feedback: 0.95, mix: 1, pitch_semitones: -4.5 };
  assert.ok(validNumericStage(id, values));
  for (const edit of [{ time_ms: 39 }, { time_ms: 6001 }, { feedback: 0.96 }, { mix: 0.255 },
      { pitch_semitones: -12.5 }, { pitch_semitones: 0.25 }])
    assert.ok(!validNumericStage(id, { ...values, ...edit }));
});

test("Grain Delay stores half-semitones and discrete overlap in DSP order", () => {
  const id = "grain-delay";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 54);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).grainDelay, [350, 0.25, 0.25, 80, 2, 0, 0]);
  const values = { ...defaults, pitch_semitones: -7.5, spray_ms: 100, overlap: 4 };
  assert.ok(validNumericStage(id, values));
  for (const edit of [{ time_ms: 19 }, { feedback: 0.91 }, { mix: 0.255 }, { grain_size_ms: 251 },
      { overlap: 1.5 }, { pitch_semitones: 0.25 }, { spray_ms: 101 }])
    assert.ok(!validNumericStage(id, { ...values, ...edit }));
});

test("Note Generator keeps muted oscillators and limits shares to the three-voice editor", () => {
  const id = "note-generator";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 53);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  const values = { ...defaults, voice_count: 1, voice_3_waveform: 3, voice_3_note_number: 127, voice_3_octave: -2 };
  assert.ok(validNumericStage(id, values));
  assert.deepEqual(numericStageControls({ [id]: values }).noteGenerator,
    [1, 0, 40, 0, 0.45, 1, 47, 1, 0.3, 3, 127, -2, 0.25, 0.6]);
  for (const edit of [{ voice_count: 4 }, { voice_1_note_number: 40.5 }, { voice_2_waveform: 4 },
      { voice_3_octave: 3 }, { output_level: 1.01 }, { voice_2_level: 0.125 }])
    assert.ok(!validNumericStage(id, { ...values, ...edit }));
});

test("Pitch Arpeggiator preserves inactive banks and manual timing under sync", () => {
  const id = "pitch-arpeggiator";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 51);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  const values = { ...defaults, step_16: -24, free_step_ms: 175, trigger_threshold_dbfs: -36 };
  assert.ok(validNumericStage(id, values));
  assert.deepEqual(numericStageControls({ [id]: values }).pitchArpeggiator,
    [1, 1, 1, 0, 0, 4, 0, 7, 120, 175, 0, 0, 0, 0, 0, 2, 4, 7, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -24, -36]);
  for (const edit of [{ step_16: 25 }, { step_1: 0.5 }, { run: 0.5 }, { scale: 13 }, { repeats: 65 },
      { step_division: 14 }, { steps: 0 }, { trigger_threshold_dbfs: -91 }, { pan_alpha: 0.555 }])
    assert.ok(!validNumericStage(id, { ...values, ...edit }));
});

test("Diatonic recall rejects unordered, fractional and stale custom notes", () => {
  const id = "diatonic-harmonizer";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 50);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  const values = { ...defaults, scale: 13, note_count: 6, note_6: 10, note_7: 0, pitch_interval: 14 };
  assert.ok(validNumericStage(id, values));
  const controls = numericStageControls({ [id]: values });
  assert.deepEqual(controls.diatonicHarmonizer, [0.35, 14, 0, 13, 8000, 0, 0.2, 0, 120]);
  assert.deepEqual(controls.diatonicHarmonizerCustomScale, [6, 0, 2, 4, 5, 7, 10, 0, 0]);
  for (const edit of [{ note_2: 0 }, { note_6: 9.5 }, { note_7: 11 }, { pitch_interval: -8 }, { note_count: 9 }])
    assert.ok(!validNumericStage(id, { ...values, ...edit }));
});

test("Four-band Resonator preserves hidden tuning and clears Mute when absent", () => {
  const id = "four-band-resonator";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 49);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({}).fourBandResonator, [
    0, 0, 1, 110, 164.81, 220, 329.63, 110, 0.75, 0.75, 0.75, 0.75, 2, 2, 2, 2,
    0.5, 0.5, 0.5, 0.5, -0.75, -0.25, 0.25, 0.75, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0.5, 0, 0, 0, 0, 0, 0]);
  const values = { ...defaults, mode: 1, chord: 6, band_2_frequency_hz: 330, bypass_mode: 1 };
  assert.ok(validNumericStage(id, values));
  const vector = numericStageControls({ [id]: values }).fourBandResonator;
  assert.equal(vector[4], 330);
  assert.equal(vector[35], 1);
  for (const edit of [{ chord: 9 }, { band_4_feedback: 1 }, { band_1_filter_location: 0.5 }, { mix: 0.225 }])
    assert.ok(!validNumericStage(id, { ...values, ...edit }));
});

test("Triple-Double Chorus preserves hidden manual values and independent routing", () => {
  const id = "triple-double-chorus";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 48);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(numericStageControls({ [id]: defaults }).tripleDoubleChorus, [0, 0, 0.8, 7, 5, 8, 0.1, 0.2, 1]);
  const values = { ...defaults, preset_switch: 1, stereo_switch: 0, sparkle: 0.65, feedback: -0.2 };
  assert.ok(validNumericStage(id, values));
  assert.deepEqual(numericStageControls({ [id]: values }).tripleDoubleChorus, [1, 0, 0.8, 7, 5, 8, -0.2, 0.65, 0]);
  for (const edit of [{ manual_switch: 0.5 }, { rate_hz: 0 }, { sparkle: 65 }, { left_depth_ms: 2.25 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Dimension Chorus keeps C/D and ten distinct single or paired modes", () => {
  const id = "dimension-chorus";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 47);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(defaults, { version: 0, mode: 0, mix: 0.5, level_db: 0 });
  for (const version of [0, 1]) for (let mode = 0; mode < 10; mode++) {
    const values = { version, mode, mix: 0.65, level_db: -3.5 };
    assert.ok(validNumericStage(id, values));
    assert.deepEqual(numericStageControls({ [id]: values }).dimensionChorus, [version, mode, 0.65, -3.5]);
  }
  for (const edit of [{ version: 2 }, { mode: 10 }, { mode: 1.5 }, { mix: 0.655 }, { level_db: -3.2 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Formant Filter keeps independent morph sources, bypass and normalized expression", () => {
  const id = "formant-filter";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 43);
  assert.equal(numericStageControls({ [id]: { bypass_mode: 1 } }).formantFilter[15], 1);
  assert.equal(numericStageControls({}).formantFilter[15], 0);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(Object.values(defaults), [0, 4, 1, 0, 0, 0, 1, 4, 0, 0, 0, 0, 0.5, 0, 100, 0, 0]);
  for (const control_source of [0, 1, 2])
    assert.ok(validNumericStage(id, { ...defaults, control_source, three_vowel_morph: 1, bypass_mode: 1,
      control_lfo_min_percent: 86, control_lfo_max_percent: 12, control_expression_position: 0.72 }));
  for (const edit of [{ vowel_position: 4.01 }, { end_vowel: 10 }, { middle_vowel: 1.2 }, { control_source: 3 },
      { bypass_mode: 2 }, { control_expression_position: 72 }, { control_lfo_rate_hz: 8.05 }, { balance_percent: -101 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Sweep Delay allows descending motion and retains free rate during sync", () => {
  const id = "sweep-delay";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 42);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(Object.values(defaults), [350, 0.25, 0.25, 250, 6000, 1.2, 0.5, 0, 90, 1, 0, 120, 4]);
  assert.ok(validNumericStage(id, { ...defaults, time_ms: 420, start_hz: 4800, stop_hz: 300, rate_hz: 1.25,
    sweep_rate_mode: 1, sweep_tempo_bpm: 300, sweep_tempo_division: 13 }));
  for (const edit of [{ time_ms: 0 }, { waveform: 3 }, { start_hz: 4811 }, { stop_hz: 18010 }, { phase_degrees: 361 },
      { filter_type: 1.5 }, { resonance_q: 2.51 }, { rate_hz: 10.01 }, { sweep_tempo_division: 14 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Filtered Delay retains free time alongside sync and validates repeat filters", () => {
  const id = "filtered-delay";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 41);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(Object.values(defaults), [350, 0.25, 0.25, 120, 6000, 0, 120, 4]);
  for (let division = 0; division <= 13; division++)
    assert.ok(validNumericStage(id, { ...defaults, time_ms: 417, time_mode: 1, division }));
  for (const edit of [{ time_ms: 0 }, { feedback: 0.96 }, { low_cut_hz: 19 }, { high_cut_hz: 1990 },
      { high_cut_hz: 4501 }, { time_mode: 0.5 }, { tempo_bpm: 301 }, { division: 14 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Modulated Delay preserves requested depth and inactive trigger settings", () => {
  const id = "modulated-delay";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 40);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(Object.values(defaults), [350, 0.25, 0.25, 0.8, 2, 0, 180, -24]);
  for (const waveform of [0, 1, 2, 3])
    assert.ok(validNumericStage(id, { ...defaults, time_ms: 10, depth_ms: 14, waveform, trigger_threshold_db: -32 }));
  for (const edit of [{ time_ms: 0 }, { feedback: 0.96 }, { rate_hz: 1.24 }, { depth_ms: 50.1 },
      { waveform: 1.5 }, { waveform: 4 }, { stereo_spread_degrees: 181 }, { trigger_threshold_db: -73 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Ducking Delay retains requested modulation depth and validates detector and filter limits", () => {
  const id = "ducking-delay";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 39);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(Object.values(defaults), [350, 0.25, 0.25, -30, 12, 250, 0, 0, 120, 4, 0, 0, 0.8, 0, 0]);
  assert.ok(validNumericStage(id, { ...defaults, time_mode: 1, tempo_bpm: 300, tap_division: 13,
    mod_depth_ms: 18, modulation_mode: 3, threshold_db: -72, release_ms: 1 }));
  for (const edit of [{ threshold_db: -73 }, { attenuation_db: 61 }, { release_ms: 0 }, { low_cut_hz: 10 },
      { high_cut_hz: 501 }, { modulation_mode: 4 }, { mod_rate_hz: 1.24 }, { tap_division: 14 }, { spillover: 0.5 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Reverse Delay validates sync and manual crossfades, run and spillover", () => {
  const id = "reverse-delay";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 38);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(Object.values(defaults), [350, 0.25, 0.35, 10, 0, 4, 120, 0, 0, 0, 0, 1]);
  assert.ok(validNumericStage(id, { ...defaults, time_ms: 1, time_mode: 1, run: 0, spillover: 1 }));
  for (const edit of [{ time_ms: 19 }, { time_mode: 1, tempo_bpm: 300, division: 11, crossfade_ms: 16.7 },
      { feedback: 0.96 }, { division: 12 }, { high_cut_hz: 501 }, { run: 0.5 }, { spillover: undefined }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Step Filter preserves exact Q, cutoff order and sixteen independent steps", () => {
  const id = "step-filter";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 36);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(Object.values(defaults), [1, 120, 8, 8, 0, 120, 6000, 0.707, 1, 0.15, 4, 1, 0,
    0, 0.72, 0.18, 0.88, 0.32, 0.62, 0.08, 0.96, 0.24, 0.78, 0.12, 0.9, 0.38, 0.68, 0.04, 0.84]);
  assert.ok(validNumericStage(id, { ...defaults, mode: 3, rate_hz: 7.25, step_16: 0.63 }));
  for (const edit of [{ tempo_sync: 0.5 }, { mode: 4 }, { division: 13 }, { rate_hz: 7.26 },
      { minimum_cutoff_hz: 6001 }, { maximum_cutoff_hz: 119 }, { maximum_cutoff_hz: 4761 },
      { resonance_q: 0.7071 }, { smoothing_ms: 1.23 }, { step_1: -1 }, { step_16: undefined }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Rhythmic Slicer keeps all sixteen steps including zero levels and inactive timing", () => {
  const id = "rhythmic-slicer";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 35);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(Object.values(defaults), [1, 120, 8, 8, 1, 0.15, 1, 1, 0,
    1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0]);
  assert.ok(validNumericStage(id, { ...defaults, tempo_sync: 0, rate_hz: 7.25,
    division: 12, attack_ms: 3.2, release_ms: 5.4, step_1: 0, step_16: 0.63 }));
  for (const edit of [{ tempo_sync: 0.5 }, { tempo_bpm: 29 }, { division: 13 }, { rate_hz: 7.26 },
      { attack_ms: 3.21 }, { phase: 1.01 }, { step_1: -1 }, { step_8: 0.123 }, { step_16: undefined }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Ring Modulator preserves a static fallback and discrete tracking settings", () => {
  const id = "ring-mod";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 34);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(Object.values(defaults), [0, 440, 1, 20000, 1, 0, 0]);
  assert.ok(validNumericStage(id, { ...defaults, type: 2, frequency_hz: 713, frequency_multiplier: 1.25,
    high_cut_hz: 8200, mix: 0.64, pitch_tracking: 1, tracking_mode: 1 }));
  for (const edit of [{ type: 3 }, { type: 0.5 }, { frequency_hz: 1 }, { frequency_multiplier: 0.249 },
      { high_cut_hz: 8205 }, { mix: 1.01 }, { pitch_tracking: 0.5 }, { tracking_mode: 2 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Rotary Speaker keeps free rate, tempo sync and signed width across all four pages", () => {
  const id = "rotary-speaker";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 33);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(Object.values(defaults), [6, 0, 120, 1, 0, 0.12, 0, 0.75, 1, 0.55, 0.5, 0.72,
    800, 450, 0, 0, 0.25, 1, 1, 1, 0, 0, 0]);
  assert.ok(validNumericStage(id, { ...defaults, tempo_sync: 1, beats_per_rotation: 0.75,
    speed: 1, stereo_spread: -0.75, input_select: 3, tone_db: -2.3 }));
  for (const edit of [{ rate_hz: 0 }, { tempo_sync: 0.5 }, { beats_per_rotation: 0.74 },
      { slow_speed_multiplier: 0.123 }, { hi_time_constant_ms: 455 }, { speed: 2 },
      { input_select: 4 }, { tone_db: 12.1 }, { stereo_spread: -2.01 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("Auto Swell preserves taper, detector and half-dB hysteresis", () => {
  const id = "auto-swell";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 32);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(Object.values(defaults), [-36, 250, 250, 6, 6, 1, 0]);
  assert.ok(validNumericStage(id, { ...defaults, hysteresis_db: 4.5, taper: 2, volume: 0.82, external_right: 1 }));
  for (const edit of [{ threshold_db: -91 }, { attack_ms: 0 }, { release_ms: 5001 },
      { hysteresis_db: 4.4 }, { taper: 7 }, { taper: 2.5 }, { volume: 2.01 }, { external_right: 0.5 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("harmonic resonator saves root, ring time, brightness and wet mix", () => {
  const id = "harmonic-resonator";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 44);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(Object.values(defaults), [110, 1.2, 0.55, 0.5]);
  assert.ok(validNumericStage(id, { root_frequency_hz: 713, decay_seconds: 6.25, brightness: 0.64, mix: 0.72 }));
  for (const edit of [{ root_frequency_hz: 19 }, { root_frequency_hz: 713.5 }, { root_frequency_hz: 1001 },
      { decay_seconds: 0.04 }, { decay_seconds: 8.01 }, { decay_seconds: 1.251 },
      { brightness: 64 }, { brightness: 0.641 }, { mix: 1.01 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("crusher saves integer resolution, rate division and normalized wet mix", () => {
  const id = "bit-crusher";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 46);
  const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(Object.values(defaults), [16, 1, 1]);
  assert.ok(validNumericStage(id, { bit_depth: 8, sample_rate_divisor: 4, mix: 0.65 }));
  for (const edit of [{ bit_depth: 1 }, { bit_depth: 24.1 }, { bit_depth: 8.5 },
      { sample_rate_divisor: 0 }, { sample_rate_divisor: 129 }, { sample_rate_divisor: 4.5 }, { mix: 0.651 }])
    assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
});

test("static notch saves whole Hz, hundredth Q and normalized wet mix", () => {
  const id = "notch-filter";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 37);
  const notch = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(Object.values(notch), [1000, 4, 1]);
  assert.ok(validNumericStage(id, { frequency_hz: 713, q: 6.25, mix: 0.72 }));
  for (const edit of [{ frequency_hz: 20.5 }, { frequency_hz: 18001 }, { q: 0.49 },
      { q: 6.251 }, { mix: 72 }, { mix: 0.721 }])
    assert.ok(!validNumericStage(id, { ...notch, ...edit }));
});

test("five-band EQ preserves audition, disabled bands and shape restrictions", () => {
  const id = "five-band-parametric-eq";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 59);
  const eq = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, v]) => [k, v.defaultValue]));
  assert.deepEqual(Object.values(eq), [
    ...[100, 350, 1000, 3500, 8000].flatMap(hz => [hz, 0, 0.707, 0, 12]), 0, 1, 1, 1, 1, 1,
  ]);
  assert.ok(validNumericStage(id, { ...eq, band_1_shape: 3, band_1_slope: 24,
    band_3_enabled: 0, band_3_q: 1.25, solo_band: 3, band_5_shape: 7 }));
  for (const edit of [{ band_2_shape: 3 }, { band_3_shape: 1 }, { band_4_shape: 6 },
      { band_5_shape: 3 }, { band_1_shape: 4 }, { band_2_slope: 6 }, { band_5_slope: 13 },
      { band_1_hz: 2001 }, { band_5_hz: 199 }, { band_3_enabled: 0.5 }, { solo_band: 6 }])
    assert.ok(!validNumericStage(id, { ...eq, ...edit }));
});

test("bass EQ retains inactive gains and rejects fractional layout and off-step gain", () => {
  assert.equal(BROWSER_PRESET_EFFECT_INDEX["bass-graphic-eq"], 26);
  const eq = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS["bass-graphic-eq"])
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(eq), [1, 0, 0, 0, 0, 0, 0, 0]);
  assert.ok(validNumericStage("bass-graphic-eq", { ...eq, layout: 0, band_2_db: 2.5, band_5_db: -6 }));
  for (const edit of [{ layout: 0.5 }, { band_1_db: 12.5 }, { band_7_db: 0.1 }])
    assert.ok(!validNumericStage("bass-graphic-eq", { ...eq, ...edit }));
});

test("pedal wah stores normalized position and the five editor steps", () => {
  assert.equal(BROWSER_PRESET_EFFECT_INDEX.wah, 7);
  const wah = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS.wah)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(wah), [0.5, 350, 2200, 4, 0]);
  assert.ok(validNumericStage("wah", { ...wah, position: 0.73, resonance_q: 5.2, level_db: -2.5 }));
  for (const edit of [{ position: 73 }, { position: 0.731 }, { minimum_hz: 351 },
      { maximum_hz: 2201 }, { resonance_q: 4.01 }, { level_db: -2.4 }])
    assert.ok(!validNumericStage("wah", { ...wah, ...edit }));
});

test("independent cuts can swap before the gate but never cross the pitch tap", () => {
  for (const [id, index, hz] of [["high-pass", 2, 80], ["low-pass", 3, 12000]]) {
    assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], index);
    assert.equal(NUMERIC_SCHEMAS[id].cutoff_hz.defaultValue, hz);
    for (const cutoff_hz of [20, 317, 1357, 21600]) assert.ok(validNumericStage(id, { cutoff_hz }));
    for (const cutoff_hz of [19, 80.5, 21601]) assert.ok(!validNumericStage(id, { cutoff_hz }));
  }
  assert.deepEqual([...buildPresetProcessOrder([3, 2, 4, 6]).pipelineOrder.slice(2, 5)], [3, 2, 4]);
  for (const order of [[4, 2], [5, 3], [3, 6, 2]]) assert.equal(buildPresetProcessOrder(order), null);
});

test("noise gate preserves its pitch tap and exact detector settings", () => {
  assert.equal(BROWSER_PRESET_EFFECT_INDEX["noise-gate"], 4);
  const gate = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS["noise-gate"])
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(gate), [-60, -72, 3, 2, 20, 80, 0]);
  assert.ok(validNumericStage("noise-gate", { ...gate, hysteresis_db: 4.5, external_right: 1 }));
  for (const edit of [{ external_right: 0.5 }, { hold_ms: 38 }, { release_ms: 121 }, { threshold_db: -101 }])
    assert.ok(!validNumericStage("noise-gate", { ...gate, ...edit }));
  assert.equal(buildPresetProcessOrder([5, 4]), null);
  assert.equal(buildPresetProcessOrder([4, 5]).pipelineOrder[4], 4);
});

test("presets fit eighteen stages and reject out-of-range numeric controls", () => {
  const effects = Object.values(BROWSER_PRESET_EFFECT_INDEX);
  assert.equal(BROWSER_PRESET_EFFECT_INDEX["three-band-parametric-eq"], 20);
  assert.equal(BROWSER_PRESET_EFFECT_INDEX["pedal-compressor"], 5);
  const pedal = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS["pedal-compressor"])
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(pedal), [0.45, 0.45, 0.25, 0, 0]);
  assert.ok(validNumericStage("pedal-compressor", { ...pedal, level_db: -2.5, external_right: 1 }));
  for (const edit of [{ external_right: 0.5 }, { attack: 35 }, { sustain: 0.555 }, { level_db: -2.4 }])
    assert.ok(!validNumericStage("pedal-compressor", { ...pedal, ...edit }));
  for (const [id, index, expected] of [
    ["optical-compressor", 23, [-24, 3, 6, 10, 80, 600, 10, 0, 0]],
    ["fet-compressor", 24, [-24, 8, 2, 0.1, 50, 0, 0]],
  ]) {
    assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], index);
    const defaults = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS[id]).map(([k, s]) => [k, s.defaultValue]));
    assert.deepEqual(Object.values(defaults), expected);
    assert.ok(validNumericStage(id, { ...defaults, external_right: 1 }));
    for (const edit of [{ external_right: 0.5 }, { attack_ms: 0.21 }, { makeup_db: 19 }])
      assert.ok(!validNumericStage(id, { ...defaults, ...edit }));
  }
  assert.equal(BROWSER_PRESET_EFFECT_INDEX.tremolo, 15);
  const tremolo = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS.tremolo).map(([k, s]) => [k, s.defaultValue]));
  assert.deepEqual(Object.values(tremolo), [5, 0.5, 0, 0, 120, 7, 0, 50, 0, 0, 0, 50]);
  for (const edit of [{ waveform: 0.5 }, { tempo_sync: 0.5 }, { division_index: 0.4 },
    { start_phase_on_engage: 0.01 }, { depth: 0.123 }, { duty_cycle_percent: 4 }])
    assert.ok(!validNumericStage("tremolo", { ...tremolo, ...edit }));
  for (let division_index = 0; division_index <= 10; division_index++)
    assert.ok(validNumericStage("tremolo", { ...tremolo, division_index }));
  assert.equal(BROWSER_PRESET_EFFECT_INDEX.phaser, 18);
  const phaser = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS.phaser).map(([k, s]) => [k, s.defaultValue]));
  assert.deepEqual(Object.values(phaser), [0.5, -1, 120, 1, 250, 1600, 0.2, 4, 0.5, 0, 0]);
  for (const edit of [{ stereo: 0.5 }, { stages: 5 }, { tap_division: 2.5 }, { minimum_hz: 1610 },
    { rate_hz: 0.51 }, { global_mix_offset_pp: 0.5 }, { maximum_hz: 255 }])
    assert.ok(!validNumericStage("phaser", { ...phaser, ...edit }));
  assert.ok(validNumericStage("phaser", { ...phaser, maximum_hz: 250, feedback: -0.25 }));
  assert.equal(BROWSER_PRESET_EFFECT_INDEX.flanger, 17);
  const flanger = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS.flanger).map(([k, s]) => [k, s.defaultValue]));
  assert.deepEqual(Object.values(flanger), [0, 0.25, 2, 1, 0.35, 0, 180, 0.35, -1, 120, 0.35, 0, 0, 0, 0, 0, 50]);
  for (const edit of [{ mode: 0.5 }, { tap_division: 3.5 }, { lfo_quantize_steps: 1 },
    { base_delay_ms: 0.5 }, { base_delay_ms: 10, depth_ms: 2.05 }])
    assert.ok(!validNumericStage("flanger", { ...flanger, ...edit }));
  assert.ok(validNumericStage("flanger", { ...flanger, base_delay_ms: 0.5, depth_ms: 0.25 }));
  assert.equal(BROWSER_PRESET_EFFECT_INDEX.chorus, 16);
  const chorus = Object.fromEntries(Object.entries(NUMERIC_SCHEMAS.chorus).map(([k, s]) => [k, s.defaultValue]));
  assert.deepEqual(Object.values(chorus), [0.8, 8, 14, 0.3, 0, 120, 1, 0, 0, 1, 0, 0, 0, 180, 0, 0.8]);
  for (const rate_mode of [0, 1, 2]) assert.ok(validNumericStage("chorus", { ...chorus, rate_mode }));
  for (const key of ["voices", "phase_reverse", "global_mix_enabled", "rate_mode"])
    assert.ok(!validNumericStage("chorus", { ...chorus, [key]: chorus[key] + 0.5 }));
  assert.equal(BROWSER_PRESET_EFFECT_INDEX.vibrato, 19);
  assert.deepEqual(Object.values(NUMERIC_SCHEMAS.vibrato).map(s => s.defaultValue), [5, 0.35, 1]);
  assert.equal(BROWSER_PRESET_EFFECT_INDEX["mice-distortion"], 151);
  assert.deepEqual(Object.values(NUMERIC_SCHEMAS["mice-distortion"]).map(s => s.defaultValue), [0.35, 0.25, 0, 1, 10]);
  assert.deepEqual(Array.from(buildPresetProcessOrder([6, 161, 151]).stageOrder), [6, 161, 151]);
  assert.equal(buildPresetProcessOrder([151, 6]), null);
  assert.equal(BROWSER_PRESET_EFFECT_INDEX["treble-booster"], 161);
  assert.deepEqual(Object.values(NUMERIC_SCHEMAS["treble-booster"]).map(s => s.defaultValue), [500, 6, 0, 1, 10]);
  assert.equal(BROWSER_PRESET_EFFECT_INDEX["am-ring-mod"], 83);
  assert.deepEqual(Object.values(NUMERIC_SCHEMAS["am-ring-mod"]).map(s => s.defaultValue), [440, 0.5, 1, 0]);
  assert.equal(buildPresetProcessOrder(effects), null);
  const indices = effects.slice(0, PRESET_STAGE_LIMIT);
  assert.equal(PRESET_STAGE_LIMIT, 18);
  assert.equal(BROWSER_PRESET_EFFECT_INDEX["transparent-overdrive"], 10);
  assert.deepEqual(Array.from(buildPresetProcessOrder(indices).stageOrder), indices);
  for (const [id, schema] of Object.entries(NUMERIC_SCHEMAS)) {
    const values = Object.fromEntries(Object.entries(schema).map(([key, spec]) => [key, spec.defaultValue]));
    assert.ok(validNumericStage(id, values));
    for (const [key, spec] of Object.entries(schema))
      assert.equal(validNumericStage(id, { ...values, [key]: spec.maximum + 1 }), false);
  }
  const stage = { effect_id: "high-gain-distortion", effect_version: 1,
    parameters: Object.entries(NUMERIC_SCHEMAS["high-gain-distortion"])
      .map(([id, spec]) => ({ id, value: id === "pre_high_cut_hz" ? 1200 : spec.defaultValue })) };
  checkNumericStage(stage, [{ id: "pre_low_cut_hz", value: 800 }]);
  assert.throws(() => checkNumericStage(stage, [{ id: "pre_low_cut_hz", value: 801 }]));
  for (const invalid of [{ mix: 0 }, { drive: 0, level_db: 13, mix: 1 },
    { drive: 0, level_db: -24, mix: NaN }, { drive: "0", level_db: 12, mix: 1 }])
    assert.equal(validNumericStage("transparent-overdrive", invalid), false);
});

test("preserves Three-Stage Distortion settings in saved presets", () => {
  const id = "three-stage-distortion";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 80);
  assert.equal(NUMERIC_KEYS[id], "mercatorDistortion");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), [
    "drive", "drive_2", "bass_db", "mid_db", "treble_db",
    "bright_1", "bright_2", "level_db",
  ]);
  const values = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(values), [0.45, 0.45, 0, 0, 0, 0, 0, 0]);
  assert.equal(validNumericStage(id, values), true);
  assert.deepEqual(numericStageControls({ [id]: values }).mercatorDistortion,
    [0.45, 0.45, 0, 0, 0, 0, 0, 0]);
  assert.equal(validNumericStage(id, { ...values, drive: 0.505 }), false);
  assert.equal(validNumericStage(id, { ...values, bright_1: 0.5 }), false);
});

test("preserves all Through-Zero Flanger settings in saved presets", () => {
  const id = "manual-thru-zero-flanger";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 81);
  assert.equal(NUMERIC_KEYS[id], "manualThruZeroFlanger");
  const schema = NUMERIC_SCHEMAS[id];
  assert.equal(Object.keys(schema).length, 24);
  const values = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(values), [
    0.34, 8, 6.25, 0.5, 0, 3, 0.5, 10, 2, 0.25, 5, 0,
    180, 0, 1, 50, 0, 0, 0, 0, 0, 120, 4, 0,
  ]);
  assert.equal(validNumericStage(id, values), true);
  assert.deepEqual(numericStageControls({ [id]: values }).manualThruZeroFlanger,
    Object.values(values));
  assert.equal(validNumericStage(id, { ...values, minimum_time_ms: 8 }), false);
  assert.equal(validNumericStage(id, { ...values, lfo_quantize_steps: 1 }), false);
  assert.equal(validNumericStage(id, {
    ...values, tempo_sync: 1, lfo1_sync: 1,
  }), false);
});

test("preserves Octobot branch levels in saved presets", () => {
  const id = "octobot";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 82);
  assert.equal(NUMERIC_KEYS[id], "octobot");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), ["direct", "down", "sizzle"]);
  const values = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(values), [0.65, 0.2, 0.25]);
  assert.equal(validNumericStage(id, values), true);
  assert.deepEqual(numericStageControls({ [id]: values }).octobot,
    [0.65, 0.2, 0.25]);
  assert.equal(validNumericStage(id, { ...values, direct: 1.01 }), false);
  assert.equal(validNumericStage(id, { ...values, down: 0.205 }), false);
});

test("preserves every Tape Echo control in saved presets", () => {
  const id = "tape-echo";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 84);
  assert.equal(NUMERIC_KEYS[id], "tapeEcho");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), [
    "time_mode", "time_ms", "tempo_bpm", "tap_division", "feedback", "mix",
    "record_level", "tape_bias", "tape_noise", "wow_flutter", "spillover",
    "independent_stereo_times", "left_time_ms", "right_time_ms",
    "left_tap_division", "right_tap_division",
  ]);
  const defaults = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(defaults), [
    0, 350, 120, 4, 0.35, 0.25, 0.25, 0.35, 0, 0.15, 0, 0, 350, 350, 4, 4,
  ]);
  assert.equal(validNumericStage(id, defaults), true);
  assert.deepEqual(numericStageControls({ [id]: defaults }).tapeEcho,
    Object.values(defaults));
  assert.equal(validNumericStage(id, { ...defaults, time_mode: 1.5 }), false);
  assert.equal(validNumericStage(id, { ...defaults, feedback: 0.355 }), false);
  assert.equal(validNumericStage(id, { ...defaults, right_tap_division: 14 }), false);
  const independent = {
    ...defaults,
    time_mode: 1,
    independent_stereo_times: 1,
    left_tap_division: 7,
    right_tap_division: 9,
    spillover: 1,
  };
  assert.equal(validNumericStage(id, independent), true);
  assert.deepEqual(numericStageControls({ [id]: independent }).tapeEcho,
    Object.values(independent));
});

test("preserves Octave Fuzz controls in saved presets", () => {
  const id = "octave-fuzz";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 85);
  assert.equal(NUMERIC_KEYS[id], "octaveFuzz");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), ["boost", "volume", "octave_switch"]);
  const defaults = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(defaults), [0.55, 0.75, 1]);
  assert.equal(validNumericStage(id, defaults), true);
  assert.deepEqual(numericStageControls({ [id]: defaults }).octaveFuzz,
    Object.values(defaults));
  assert.equal(validNumericStage(id, { ...defaults, boost: 0.555 }), false);
  assert.equal(validNumericStage(id, { ...defaults, volume: 2.01 }), false);
  assert.equal(validNumericStage(id, { ...defaults, octave_switch: 0.5 }), false);
});

test("preserves Stereo Crossover controls in saved presets", () => {
  const id = "stereo-crossover";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 86);
  assert.equal(NUMERIC_KEYS[id], "stereoCrossover");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), [
    "frequency_hz", "frequency_multiplier",
    "low_level_left_db", "low_level_right_db",
    "high_level_left_db", "high_level_right_db",
    "low_pan_left", "high_pan_left", "low_pan_right", "high_pan_right",
    "level_db", "balance",
  ]);
  const defaults = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(defaults), [
    500, 0, 0, 0, 0, 0, -1, -1, 1, 1, 0, 0,
  ]);
  assert.equal(validNumericStage(id, defaults), true);
  assert.deepEqual(numericStageControls({ [id]: defaults }).stereoCrossover,
    Object.values(defaults));
  assert.equal(validNumericStage(id, { ...defaults, frequency_hz: 20.5 }), false);
  assert.equal(validNumericStage(id, { ...defaults, frequency_multiplier: 2 }), false);
  assert.equal(validNumericStage(id, { ...defaults, low_level_left_db: 12.1 }), false);
  assert.equal(validNumericStage(id, { ...defaults, high_pan_right: 1.01 }), false);
});

test("preserves Asheville Pattrn controls in saved presets", () => {
  const id = "asheville-pattrn";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 87);
  assert.equal(NUMERIC_KEYS[id], "ashevillePattrn");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), [
    "bank", "pattern",
    ...Array.from({ length: 8 }, (_, index) => `band_${index + 1}_level`),
    "drive_db", "output_db", "mix", "rate_hz", "resonance_q",
    "envelope_shape", "smoothing_ms",
  ]);
  const defaults = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(defaults), [
    0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0.5, 0.75, 3, 0.5, 10,
  ]);
  assert.equal(validNumericStage(id, defaults), true);
  assert.deepEqual(numericStageControls({ [id]: defaults }).ashevillePattrn,
    Object.values(defaults));
  assert.equal(validNumericStage(id, { ...defaults, pattern: 8 }), false);
  assert.equal(validNumericStage(id, { ...defaults, band_4_level: 0.555 }), false);
  assert.equal(validNumericStage(id, { ...defaults, rate_hz: 10.05 }), false);
  assert.equal(validNumericStage(id, { ...defaults, resonance_q: 12.01 }), false);
});

test("preserves Rock Box Dist controls in saved presets", () => {
  const id = "rock-box-distortion";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 88);
  assert.equal(NUMERIC_KEYS[id], "rockBoxDistortion");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), ["drive", "tone", "level_db", "smoothing_ms"]);
  const defaults = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(defaults), [0.5, 0.5, 0, 10]);
  assert.equal(validNumericStage(id, defaults), true);
  assert.deepEqual(numericStageControls({ [id]: defaults }).rockBoxDistortion,
    Object.values(defaults));
  assert.equal(validNumericStage(id, { ...defaults, drive: 1.01 }), false);
  assert.equal(validNumericStage(id, { ...defaults, tone: 0.555 }), false);
  assert.equal(validNumericStage(id, { ...defaults, level_db: 12.1 }), false);
  assert.equal(validNumericStage(id, { ...defaults, smoothing_ms: 10.5 }), false);
});

test("preserves Rock Box Boost controls in saved presets", () => {
  const id = "rock-box-boost";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 89);
  assert.equal(NUMERIC_KEYS[id], "rockBoxBoost");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), ["boost_db", "level_db", "smoothing_ms"]);
  const defaults = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(defaults), [0, 0, 10]);
  assert.equal(validNumericStage(id, defaults), true);
  assert.deepEqual(numericStageControls({ [id]: defaults }).rockBoxBoost,
    Object.values(defaults));
  assert.equal(validNumericStage(id, { ...defaults, boost_db: 24.1 }), false);
  assert.equal(validNumericStage(id, { ...defaults, level_db: -24.1 }), false);
  assert.equal(validNumericStage(id, { ...defaults, level_db: 12.1 }), false);
  assert.equal(validNumericStage(id, { ...defaults, smoothing_ms: 10.5 }), false);
});

test("preserves all Stereo Panner controls in saved presets", () => {
  const id = "stereo-panner";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 90);
  assert.equal(NUMERIC_KEYS[id], "stereoPanner");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), [
    "rate_hz", "width_percent", "waveform", "tempo_sync", "tempo_bpm",
    "division", "duty_cycle_percent", "shape_percent", "phase_degrees",
    "pan_center_percent", "ducking_percent", "level_db", "balance_percent",
    "smoothing_ms",
  ]);
  const defaults = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(defaults), [
    0.5, 100, 0, 0, 120, 5, 50, 50, 180, 0, 0, 0, 0, 10,
  ]);
  assert.equal(validNumericStage(id, defaults), true);
  assert.deepEqual(numericStageControls({ [id]: defaults }).stereoPanner,
    Object.values(defaults));
  for (const edit of [
    { rate_hz: 0.06 }, { width_percent: 201 }, { waveform: 11 },
    { tempo_sync: 0.5 }, { tempo_bpm: 29 }, { division: 16 },
    { duty_cycle_percent: 50.5 }, { shape_percent: -1 },
    { phase_degrees: 360.5 }, { pan_center_percent: 101 },
    { ducking_percent: 101 }, { level_db: 12.1 },
    { balance_percent: -101 }, { smoothing_ms: 10.5 },
  ]) {
    assert.equal(validNumericStage(id, { ...defaults, ...edit }), false,
      JSON.stringify(edit));
  }
});

test("preserves all Poly Sustain controls in saved presets", () => {
  const id = "poly-sustain";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 91);
  assert.equal(NUMERIC_KEYS[id], "polySustain");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), [
    "interval_semitones", "attack_ms", "decay_ms", "fx_level", "level_db", "operation",
  ]);
  const defaults = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(defaults), [0, 222, 2000, 1, 0, 0]);
  assert.equal(validNumericStage(id, defaults), true);
  assert.deepEqual(numericStageControls({ [id]: defaults }).polySustain,
    Object.values(defaults));
  for (const edit of [
    { interval_semitones: 12.5 }, { attack_ms: 2001 }, { decay_ms: 2001 },
    { fx_level: 1.01 }, { level_db: 0.2 }, { operation: 3 },
  ]) {
    assert.equal(validNumericStage(id, { ...defaults, ...edit }), false,
      JSON.stringify(edit));
  }
});

test("preserves all Step Filter Delay controls in saved presets", () => {
  const id = "step-filter-delay";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 92);
  assert.equal(NUMERIC_KEYS[id], "stepFilterDelay");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), [
    "delay_time_ms", "delay_tempo_sync", "delay_division", "step_tempo_sync",
    "tempo_bpm", "step_division", "step_rate_hz", "feedback", "mix",
    "filter_mode", "minimum_cutoff_hz", "maximum_cutoff_hz", "resonance_q",
    "depth", "shape", "smoothing_ms", "step_phase",
    ...Array.from({ length: 16 }, (_, i) => `step_${i + 1}`),
  ]);
  const defaults = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(defaults), [
    350, 0, 4, 1, 120, 10, 8, 0.35, 0.25, 0, 120, 6000, 0.707, 1, 0.15, 4, 0,
    0, 0.72, 0.18, 0.88, 0.32, 0.62, 0.08, 0.96, 0.24, 0.78, 0.12, 0.90,
    0.38, 0.68, 0.04, 0.84,
  ]);
  assert.equal(validNumericStage(id, defaults), true);
  assert.deepEqual(numericStageControls({ [id]: defaults }).stepFilterDelay,
    Object.values(defaults));
  for (const edit of [
    { delay_time_ms: 0 }, { delay_tempo_sync: 0.5 }, { delay_division: 13.5 },
    { step_tempo_sync: 2 }, { tempo_bpm: 301 }, { step_division: -1 },
    { step_rate_hz: 0.06 }, { feedback: 0.355 }, { mix: 1.01 },
    { filter_mode: 4 }, { minimum_cutoff_hz: 19 }, { maximum_cutoff_hz: 18001 },
    { resonance_q: 0.499 }, { depth: -0.01 }, { shape: 0.555 },
    { smoothing_ms: 10.5 }, { step_phase: 1.01 }, { step_1: 0.555 },
    { minimum_cutoff_hz: 7000 },
  ]) {
    assert.equal(validNumericStage(id, { ...defaults, ...edit }), false,
      JSON.stringify(edit));
  }
});

test("preserves all Volume/Pan controls in saved presets", () => {
  const id = "volume-pan";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 93);
  assert.equal(NUMERIC_KEYS[id], "volumePan");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), [
    "position", "minimum_db", "maximum_db", "taper", "balance",
    "input_select", "left_pan", "right_pan", "output_level_db", "bypassed",
    "bypass_mode",
  ]);
  const defaults = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(defaults), [
    1, -96, 0, 0, 0, 0, -100, 100, 0, 0, 0,
  ]);
  assert.equal(validNumericStage(id, defaults), true);
  assert.deepEqual(numericStageControls({ [id]: defaults }).volumePan,
    Object.values(defaults));
  for (const edit of [
    { position: -0.01 }, { position: 0.555 }, { minimum_db: -96.25 },
    { maximum_db: 12.5 }, { taper: 7 }, { balance: 100.5 },
    { input_select: 3 }, { left_pan: -100.5 }, { right_pan: 101 },
    { output_level_db: 12.25 }, { bypassed: 0.5 }, { bypass_mode: 2 },
  ]) {
    assert.equal(validNumericStage(id, { ...defaults, ...edit }), false,
      JSON.stringify(edit));
  }
  assert.equal(validNumericStage(id, { ...defaults, minimum_db: 3 }), true,
    "the existing Volume/Pan block allows reversed limits and reports them in its UI");
});

test("preserves all Stereo Filter controls in saved presets", () => {
  const id = "stereo-filter";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 96);
  assert.equal(NUMERIC_KEYS[id], "stereoFilter");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), [
    "type", "frequency_hz", "order", "q", "gain_db", "low_cut_hz",
    "high_cut_hz", "pan_left", "pan_right", "phase", "delay_time_ms",
    "depth", "feedback", "level_db", "balance", "lfo_enabled", "lfo_shape",
    "lfo_rate_hz", "lfo_duty_percent", "mod_frequency_hz",
    "lfo_quantize_steps", "mode", "sweep_shape", "tempo_sync", "tempo_bpm",
    "tempo_division", "sensitivity_db", "attack_ms", "release_ms", "emphasis",
    "ladder_resonance", "ladder_drive", "ladder_bass_comp", "ladder_order",
    "mix_percent", "detector_source", "allpass_stages", "allpass_feedback",
    "lfo_astable_beta",
  ]);
  const defaults = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(defaults), [
    1, 1000, 2, 0.707, 0, 0, 0, -100, 100, 0, 5, 0.5, 0.5, 0, 0,
    0, 0, 0.5, 50, 4000, 0, 0, 1, 0, 120, 1, -36, 5, 80, 0,
    0.25, 0, 0, 4, 50, 0, 1, 0, 0,
  ]);
  assert.equal(validNumericStage(id, defaults), true);
  assert.deepEqual(numericStageControls({ [id]: defaults }).stereoFilter,
    Object.values(defaults));
  for (const edit of [
    { type: 21 }, { frequency_hz: 1000.5 }, { order: 3 }, { q: 0.7005 },
    { delay_time_ms: 5.05 }, { depth: 0.555 }, { feedback: 0.555 },
    { lfo_quantize_steps: 1 }, { mode: 3 }, { tempo_division: 0.75 },
    { emphasis: 0.555 }, { ladder_order: 3 }, { allpass_stages: 0 },
    { lfo_astable_beta: 0.555 },
  ]) {
    assert.equal(validNumericStage(id, { ...defaults, ...edit }), false,
      JSON.stringify(edit));
  }
  assert.equal(validNumericStage(id, {
    ...defaults, type: 16, frequency_hz: 100, mod_frequency_hz: 10000,
  }), true);
  for (const edit of [
    { type: 16, frequency_hz: 99 }, { type: 19, mod_frequency_hz: 10001 },
    { type: 9, delay_time_ms: 40.1 }, { type: 17, mode: 2 },
    { type: 1, mode: 3 }, { type: 18, lfo_quantize_steps: 1 },
  ]) {
    assert.equal(validNumericStage(id, { ...defaults, ...edit }), false,
      JSON.stringify(edit));
  }
});

test("preserves all Step Tremolo controls in saved presets", () => {
  const id = "step-tremolo";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 97);
  assert.equal(NUMERIC_KEYS[id], "stepTremolo");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), [
    "rate_hz", "depth", "step_count",
    ...Array.from({ length: 16 }, (_, index) => `step_${index + 1}`),
    "transition_ms",
  ]);
  const defaults = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(defaults), [
    4, 0.75, 8, 1, 0.75, 0.5, 0.75, 1, 0.75, 0.5, 0.75, 1,
    0.75, 0.5, 0.75, 1, 0.75, 0.5, 0.75, 4,
  ]);
  assert.equal(validNumericStage(id, defaults), true);
  assert.deepEqual(numericStageControls({ [id]: defaults }).stepTremolo,
    Object.values(defaults));
  for (const edit of [
    { rate_hz: 0 }, { rate_hz: 4.025 }, { depth: 1.01 },
    { step_count: 0 }, { step_count: 2.5 }, { step_1: -0.01 },
    { step_16: 1.005 }, { transition_ms: 100.5 },
  ]) {
    assert.equal(validNumericStage(id, { ...defaults, ...edit }), false,
      JSON.stringify(edit));
  }
});

test("preserves Deluxe Looper settings without serializing its volatile take or transport", () => {
  const id = "deluxe-looper";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 98);
  assert.equal(NUMERIC_KEYS[id], "deluxeLooper");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), [
    "reverse", "half_speed", "playback_level", "overdub_decay_db",
    "low_cut_hz", "high_cut_hz",
  ]);
  const defaults = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(defaults), [0, 0, 1, 0, 0, 0]);
  assert.equal(validNumericStage(id, defaults), true);
  const values = { ...defaults, reverse: 1, half_speed: 1,
    playback_level: 0.73, overdub_decay_db: -12, low_cut_hz: 80, high_cut_hz: 12000 };
  assert.equal(validNumericStage(id, values), true);
  assert.deepEqual(numericStageControls({ [id]: values }).deluxeLooper,
    [1, 1, 0.73, -12, 80, 12000]);
  for (const edit of [
    { reverse: 0.5 }, { half_speed: 2 }, { playback_level: 0.735 },
    { overdub_decay_db: -50.5 }, { low_cut_hz: 19 }, { high_cut_hz: 20001 },
  ]) {
    assert.equal(validNumericStage(id, { ...defaults, ...edit }), false,
      JSON.stringify(edit));
  }
});

test("preserves Chromatic Pitch Delay controls as durable preset settings", () => {
  const id = "chromatic-pitch-delay";
  assert.equal(BROWSER_PRESET_EFFECT_INDEX[id], 99);
  assert.equal(NUMERIC_KEYS[id], "chromaticPitchDelay");
  const schema = NUMERIC_SCHEMAS[id];
  assert.deepEqual(Object.keys(schema), [
    "pitch_semitones", "time_ms", "feedback", "tone", "mix", "time_mode",
    "tempo_bpm", "tap_division", "spillover",
  ]);
  const defaults = Object.fromEntries(Object.entries(schema)
    .map(([key, spec]) => [key, spec.defaultValue]));
  assert.deepEqual(Object.values(defaults), [0, 350, 0.25, 0.65, 0.25, 0, 120, 4, 0]);
  assert.equal(validNumericStage(id, defaults), true);
  const values = {
    ...defaults, pitch_semitones: 12, time_ms: 185, feedback: 0.35,
    tone: 0.75, mix: 0.4, time_mode: 1, tempo_bpm: 137,
    tap_division: 7, spillover: 1,
  };
  assert.equal(validNumericStage(id, values), true);
  assert.deepEqual(numericStageControls({ [id]: values }).chromaticPitchDelay,
    [12, 185, 0.35, 0.75, 0.4, 1, 137, 7, 1]);
  for (const edit of [
    { pitch_semitones: 24.5 }, { time_ms: 9 }, { feedback: 0.955 },
    { tone: -0.01 }, { mix: 1.005 }, { time_mode: 0.5 },
    { tempo_bpm: 301 }, { tap_division: 14 }, { spillover: 2 },
  ]) {
    assert.equal(validNumericStage(id, { ...defaults, ...edit }), false,
      JSON.stringify(edit));
  }
});

test("preserves versioned drive scenes including Through-Zero Flanger", () => {
  const version26 = {
    overdrive: [0.15, -3, 0.35],
    midOverdrive: [0.18, 6, -4, 0.4],
    highGainDistortion: [0.75, 100, 9000, 5200, -9, 1],
    roundFuzz: [0.55, -6, 0.85],
    drive: [3],
  };
  const version27 = {
    ...version26,
    mercatorDistortion: [0.62, 0.71, -2, 4.5, 1.2, 1, 0, -3.5],
  };
  const version28 = {
    ...version27,
    manualThruZeroFlanger: [
      0.34, 8, 6.25, 0.5, 0, 3, 0.5, 10, 2, 0.25, 5, 0,
      180, 0, 1, 50, 0, 0, 0, 0, 0, 120, 4, 0,
    ],
  };
  const version29 = {
    ...version28,
    octobot: [0.65, 0.2, 0.25],
  };
  assert.equal(validDriveScene(version26, 26), true);
  assert.equal(validDriveScene(version26, 27), false);
  assert.equal(validDriveScene(version27, 27), true);
  assert.equal(validDriveScene(version27, 26), false);
  assert.equal(validDriveScene(version28, 28), true);
  assert.equal(validDriveScene(version28, 27), false);
  assert.equal(validDriveScene(version29, 29), true);
  assert.equal(validDriveScene(version29, 32), true);
  assert.equal(validDriveScene(version29, 33), true);
  assert.equal(validDriveScene(version29, 34), true);
  assert.equal(validDriveScene(version29, 35), true);
  assert.equal(validDriveScene(version29, 36), true);
  assert.equal(validDriveScene(version29, 37), true);
  assert.equal(validDriveScene(version29, 38), true);
  assert.equal(validDriveScene(version29, 41), true);
  assert.equal(validDriveScene(version29, 42), true);
  assert.equal(validDriveScene(version29, 43), true);
  assert.equal(validDriveScene(version29, 44), true);
  assert.equal(validDriveScene(version29, 45), false);
  assert.equal(validDriveScene(version29, 28), false);
  assert.equal(validDriveScene({ ...version29, octobot: [0.65, 0.2] }, 29), false);
  assert.equal(validDriveScene({ ...version29, octobot: [0.65, 0.205, 0.25] }, 29), false);
  assert.equal(validDriveScene(version27, 28), false);
  const editedVersion28 = {
    ...version28,
    manualThruZeroFlanger: [
      0.64, 9.25, 7.13, 0.37, -26, 2, 0.63, 44, 1, 1.45, 7.6, 2,
      211, 1, 2.35, 23.4, 1, 2, 0.35, 7, 1, 98, 6, 0,
    ],
  };
  assert.equal(validDriveScene(editedVersion28, 28), true);
  for (const invalid of [
    { ...version27, mercatorDistortion: [0.625, ...version27.mercatorDistortion.slice(1)] },
    { ...version27, mercatorDistortion: [0.62, 0.71, -2, 4.5, 1.2, 0.5, 0, -3.5] },
    { ...version27, mercatorDistortion: [0.62, 0.71, -2, 4.5, 1.2, 1, 0, -24.1] },
  ]) assert.equal(validDriveScene(invalid, 27), false);
  for (const [index, invalid] of [
    { ...version28, manualThruZeroFlanger: [0.34] },
    { ...version28, manualThruZeroFlanger: [0.34, 0.34, ...version28.manualThruZeroFlanger.slice(2)] },
    { ...version28, manualThruZeroFlanger: [0.34, 8, 6.25, 0.5, 0, 3, 0.5, 10, 2, 0.25, 5, 0, 180, 0, 1, 50, 0, 0, 0, 1, 0, 120, 4, 0] },
  ].entries()) assert.equal(validDriveScene(invalid, 28), false, `invalid TZF scene ${index}`);
});

test("keeps the default browser process order and skips the preprocessed generator", () => {
  const result = buildPresetProcessOrder([]);
  assert.deepEqual(Array.from(result.pipelineOrder), Array.from({ length: 96 }, (_, index) => index));
  assert.equal(result.extraOrder.length, 168 - 96 - 1);
  assert.equal(result.extraOrder.includes(108), false);
  assert.deepEqual(Array.from(result.stageOrder), []);
});

test("active rig shows every catalog block once in applied signal order", () => {
  const order = activeRigSignalOrder([9, 6, 166, 160]);
  assert.deepEqual(order.slice().sort((a, b) => a - b), Array.from({ length: 168 }, (_, i) => i));
  assert.deepEqual(order.filter(index => [6, 9, 94, 95, 96, 108, 160, 166].includes(index)),
    [108, 9, 6, 96, 166, 160, 94, 95]);
});

test("session moves preserve both passes, fixed routing, and bypassed slots", () => {
  const base = activeRigSignalOrder([9, 6]);
  const enabled = base.map((_, i) => [6, 9, 96, 167].includes(i));
  const moved = moveRigBlock(moveRigBlock(base, 9, 6, enabled), 96, 167, enabled);
  const result = rigProcessOrder(moved);
  assert.deepEqual([...result.pipelineOrder], [...buildPresetProcessOrder([]).pipelineOrder]);
  assert.equal(result.extraOrder[0], 167);
  assert.equal(result.extraOrder.at(-1), 96);
  assert.equal(base[7], 9);
  for (const [a, b] of [[0, 1], [3, 4], [3, 5], [6, 96], [93, 94], [95, 96], [108, 167]]) {
    assert.equal(moveRigBlock(base, a, b, base.map(() => true)), null);
    assert.equal(rigProcessOrder(base.map(x => x === a ? b : x === b ? a : x)), null);
  }
  assert.equal(rigProcessOrder(base.map(x => x === 9 ? 6 : x)), null);
});

test("drag inserts across active neighbors without displacing bypassed slots", () => {
  const base = activeRigSignalOrder([]);
  const enabled = base.map((_, i) => [6, 9, 10, 12].includes(i));
  const earlier = moveRigBlock(base, 12, 6, enabled);
  assert.deepEqual(earlier.slice(7, 14), [12, 7, 8, 6, 9, 11, 10]);
  assert.deepEqual(moveRigBlock(earlier, 12, 10, enabled), base);
  assert.equal(moveRigBlock(base, 6, 7, enabled), null);
});

test("moves only supported stage slots within their processing pass", () => {
  const result = buildPresetProcessOrder([45, 21, 6, 162, 160]);
  assert.equal(result.pipelineOrder[6], 45);
  assert.equal(result.pipelineOrder[21], 21);
  assert.equal(result.pipelineOrder[45], 6);
  assert.equal(result.extraOrder[63], 162);
  assert.equal(result.extraOrder[65], 160);
  for (const index of [0, 1, 94, 95]) {
    assert.equal(result.pipelineOrder[index], index);
  }
  assert.deepEqual(Array.from(result.stageOrder), [45, 21, 6, 162, 160]);
});

test("rejects duplicates, unsupported indices, host controls, and cross-pass order", () => {
  for (const stageOrder of [
    [6, 6], [159], [0], [94], [160, 6], [168], Array(18).fill(6),
  ]) {
    assert.equal(buildPresetProcessOrder(stageOrder), null, JSON.stringify(stageOrder));
  }
});

test("accepts order changes only while stopped and keeps active audio order stable", () => {
  const initial = buildPresetProcessOrder([6, 9, 160]);
  const changed = buildPresetProcessOrder([9, 6, 160]);
  assert.equal(canApplyPresetProcessOrder(initial, changed, false), true);
  assert.equal(canApplyPresetProcessOrder(initial, changed, true), false);
  assert.equal(canApplyPresetProcessOrder(initial, buildPresetProcessOrder([6, 9, 160]), true), true);
  assert.equal(canApplyPresetProcessOrder(initial, null, false), false);
});
