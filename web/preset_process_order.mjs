export const BROWSER_PRESET_EFFECT_INDEX = Object.freeze({
  "high-pass": 2,
  "low-pass": 3,
  "noise-gate": 4,
  "auto-swell": 32,
  "mono-guitar-synth": 52,
  "am-ring-mod": 83,
  "tape-echo": 84,
  "octave-fuzz": 85,
  "stereo-crossover": 86,
  "asheville-pattrn": 87,
  "rock-box-distortion": 88,
  "rock-box-boost": 89,
  "stereo-panner": 90,
  "poly-sustain": 91,
  "step-filter-delay": 92,
  "volume-pan": 93,
  "pedal-compressor": 5,
  compressor: 6,
  wah: 7,
  "envelope-wah": 8,
  "clean-boost": 9,
  "transparent-overdrive": 10,
  "mid-focused-overdrive": 11,
  "high-gain-distortion": 12,
  "three-stage-distortion": 80,
  "manual-thru-zero-flanger": 81,
  octobot: 82,
  "round-fuzz": 13,
  "soft-drive": 14,
  tremolo: 15,
  chorus: 16,
  flanger: 17,
  phaser: 18,
  vibrato: 19,
  "three-band-parametric-eq": 20,
  delay: 21,
  "poly-pitch": 22,
  "optical-compressor": 23,
  "fet-compressor": 24,
  "guitar-graphic-eq": 25,
  "bass-graphic-eq": 26,
  "vibe": 71,
  "multi-delay": 72,
  "rhythm-tap-delay": 75,
  "plex-delay": 76,
  "celestial-reverb": 77,
  "pitch-sequence": 74,
  "porta-preamp": 73,
  "dual-engine-distortion": 70,
  "de-esser": 69,
  "megatap-delay": 68,
  "auto-pan": 67,
  "ten-tap-delay": 66,
  "shuffling-looper": 65,
  "auto-swell-delay": 64,
  "harmonic-tremolo": 63,
  "resonant-delay": 62,
  "enhancer": 61,
  "phrase-looper": 60,
  "convolution-reverb": 58,
  "shimmer-reverb": 57,
  "feedback-generator": 56,
  "pitch-feedback-delay": 55,
  "grain-delay": 54,
  "note-generator": 53,
  "pitch-arpeggiator": 51,
  "diatonic-harmonizer": 50,
  "four-band-resonator": 49,
  "triple-double-chorus": 48,
  "dimension-chorus": 47,
  "formant-filter": 43,
  "sweep-delay": 42,
  "filtered-delay": 41,
  "modulated-delay": 40,
  "ducking-delay": 39,
  "reverse-delay": 38,
  "step-filter": 36,
  "rhythmic-slicer": 35,
  "ring-mod": 34,
  "rotary-speaker": 33,
  "harmonic-resonator": 44,
  "bit-crusher": 46,
  "notch-filter": 37,
  "five-band-parametric-eq": 59,
  "tone-tilt": 27,
  "multiband-compressor": 45,
  "stereo-filter": 96,
  "step-tremolo": 97,
  "deluxe-looper": 98,
  "chromatic-pitch-delay": 99,
  "grunt-boost-project-authored": 160,
  "mice-distortion": 151,
  "treble-booster": 161,
  "dattorro-reverb": 162,
  "three-band-drive": 163,
  "bass-attack-softener": 166,
  "pick-burst": 167,
});

// Matches native RealtimeEffectChain capacity, independent of picker size.
export const PRESET_STAGE_LIMIT = 18;
const numeric = (minimum, maximum, defaultValue) =>
  ({ type: "number", minimum, maximum, defaultValue });
export const DRIVE_KEYS = Object.freeze({
  "transparent-overdrive": "overdrive",
  "mid-focused-overdrive": "midOverdrive",
  "high-gain-distortion": "highGainDistortion",
  "round-fuzz": "roundFuzz",
  "soft-drive": "drive",
});
export const NUMERIC_KEYS = Object.freeze({
  ...DRIVE_KEYS,
  "am-ring-mod": "amRingMod",
  "tape-echo": "tapeEcho",
  "octave-fuzz": "octaveFuzz",
  "stereo-crossover": "stereoCrossover",
  "asheville-pattrn": "ashevillePattrn",
  "rock-box-distortion": "rockBoxDistortion",
  "rock-box-boost": "rockBoxBoost",
  "stereo-panner": "stereoPanner",
  "poly-sustain": "polySustain",
  "step-filter-delay": "stepFilterDelay",
  "volume-pan": "volumePan",
  "stereo-filter": "stereoFilter",
  "step-tremolo": "stepTremolo",
  "deluxe-looper": "deluxeLooper",
  "chromatic-pitch-delay": "chromaticPitchDelay",
  "poly-pitch": "polyPitch",
  "mice-distortion": "miceDistortion",
  "three-stage-distortion": "mercatorDistortion",
  "manual-thru-zero-flanger": "manualThruZeroFlanger",
  octobot: "octobot",
  "treble-booster": "trebleBooster",
  wah: "wah",
  "bass-graphic-eq": "bassGraphicEQ",
  "vibe": "vibe",
  "multi-delay": "multiDelay",
  "rhythm-tap-delay": "rhythmTapDelay",
  "plex-delay": "plexDelay",
  "celestial-reverb": "celestialReverb",
  "pitch-sequence": "pitchSequence",
  "porta-preamp": "portaPreamp",
  "dual-engine-distortion": "dualEngineDistortion",
  "de-esser": "deEsser",
  "megatap-delay": "megatapDelay",
  "auto-pan": "autoPan",
  "ten-tap-delay": "tenTapDelay",
  "shuffling-looper": "shufflingLooper",
  "auto-swell-delay": "autoSwellDelay",
  "harmonic-tremolo": "harmonicTremolo",
  "resonant-delay": "resonantDelay",
  "enhancer": "enhancer",
  "phrase-looper": "phraseLooper",
  "convolution-reverb": "convolutionReverb",
  "shimmer-reverb": "shimmerReverb",
  "feedback-generator": "feedbackGenerator",
  "pitch-feedback-delay": "pitchFeedbackDelay",
  "grain-delay": "grainDelay",
  "note-generator": "noteGenerator",
  "pitch-arpeggiator": "pitchArpeggiator",
  "diatonic-harmonizer": "diatonicHarmonizer",
  "four-band-resonator": "fourBandResonator",
  "triple-double-chorus": "tripleDoubleChorus",
  "dimension-chorus": "dimensionChorus",
  "formant-filter": "formantFilter",
  "sweep-delay": "sweepDelay",
  "filtered-delay": "filteredDelay",
  "modulated-delay": "modulatedDelay",
  "ducking-delay": "duckingDelay",
  "reverse-delay": "reverseDelay",
  "step-filter": "stepFilter",
  "rhythmic-slicer": "rhythmicSlicer",
  "ring-mod": "ringModulator",
  "rotary-speaker": "rotarySpeaker",
  "harmonic-resonator": "harmonicResonator",
  "bit-crusher": "bitCrusher",
  "notch-filter": "notchFilter",
  "five-band-parametric-eq": "fiveBandEq",
  "high-pass": "highPass",
  "low-pass": "lowPass",
  "auto-swell": "autoSwell",
  "noise-gate": "noiseGate",
  "pedal-compressor": "pedalCompressor",
  "optical-compressor": "opticalCompressor",
  "fet-compressor": "fetCompressor",
  tremolo: "tremolo",
  chorus: "chorus",
  flanger: "flanger",
  phaser: "phaser",
  vibrato: "vibrato",
  "three-band-parametric-eq": "eq",
});

// Insertion order is the control and WASM setter order.
const fiveBandShapes = [[0, 1, 3, 5, 6], [0, 1, 5, 6], [0, 5], [0, 2, 5, 7], [0, 2, 4, 5, 7]];
// Store the editor units so hidden topology pages also survive recall.
function multiDelaySchema() {
  const controls = {
    topology: { ...numeric(0, 5, 0), step: 1 },
    tempo: { ...numeric(20, 300, 120), step: 1 },
    series_feedback: { ...numeric(-90, 90, 0), step: 1 },
    series_send: { ...numeric(0, 3, 3), step: 1 },
    series_return: { ...numeric(0, 3, 0), step: 1 },
    diffusor_master_time: { ...numeric(10, 200, 100), step: 1 },
    diffusor_master_feedback: { ...numeric(0, 200, 50), step: 1 },
    diffusor_frequency_left: { ...numeric(100, 10000, 1000), step: 10 },
    diffusor_frequency_right: { ...numeric(100, 10000, 1000), step: 10 },
    diffusor_q_left: { ...numeric(0, 8, 0), step: 0.1 },
    diffusor_q_right: { ...numeric(0, 8, 0), step: 0.1 },
    diffusor_master_frequency: { ...numeric(0.25, 4, 1), step: 0.01 },
    diffusor_master_q: { ...numeric(0, 2, 1), step: 0.01 },
    diffusor_stereo_spread: { ...numeric(-100, 100, 0), step: 1 },
    diff_lfo_waveform: { ...numeric(0, 9, 0), step: 1 },
    diff_lfo_phase_degrees: { ...numeric(0, 180, 90), step: 1 },
    diff_lfo_rate_mode: { ...numeric(0, 1, 0), step: 1 },
    diff_lfo_rate_hz: { ...numeric(0.05, 10, 0.5), step: 0.01 },
    diff_lfo_division: { ...numeric(0, 13, 4), step: 1 },
    diff_lfo_depth_octaves: { ...numeric(0, 1, 0), step: 0.01 },
    diffusor_swell_enabled: { ...numeric(0, 1, 0), step: 1 },
    diffusor_swell_threshold: { ...numeric(-100, 0, -70), step: 1 },
    diffusor_swell_attack: { ...numeric(1, 5000, 400), step: 1 },
    diffusor_swell_release: { ...numeric(1, 5000, 15), step: 1 },
    motor_speed: { ...numeric(0.8, 1.2, 1), step: 0.001 },
    mix: { ...numeric(0, 100, 25), step: 1 },
    level: { ...numeric(-24, 12, 0), step: 0.5 },
    kill_dry_enabled: { ...numeric(0, 1, 0), step: 1 },
    global_mix_enabled: { ...numeric(0, 1, 0), step: 1 },
    global_mix_offset: { ...numeric(-50, 50, 0), step: 1 },
    input_select: { ...numeric(0, 2, 2), step: 1 },
    input_gain: { ...numeric(-24, 24, 0), step: 0.5 },
    echo_drive_enabled: { ...numeric(0, 1, 0), step: 1 },
    echo_drive_db: { ...numeric(0, 24, 6), step: 0.5 },
    ducker_threshold: { ...numeric(-90, 0, -30), step: 1 },
    ducker_attenuation: { ...numeric(0, 36, 0), step: 1 },
    ducker_release: { ...numeric(1, 5000, 250), step: 1 },
    low_cut: { ...numeric(0, 20000, 20), step: 10 },
    low_cut_slope: { ...numeric(6, 36, 6), step: 6 },
    high_cut: { ...numeric(20, 20000, 20000), step: 10 },
    high_cut_slope: { ...numeric(6, 36, 6), step: 6 },
    bandpass_master_frequency: { ...numeric(0.25, 4, 1), step: 0.01 },
    bandpass_master_q: { ...numeric(0, 2, 0), step: 0.01 },
    band_lfo_waveform: { ...numeric(0, 9, 0), step: 1 },
    band_lfo_phase_degrees: { ...numeric(0, 180, 90), step: 1 },
    band_lfo_rate_mode: { ...numeric(0, 1, 0), step: 1 },
    band_lfo_rate_hz: { ...numeric(0.05, 10, 0.5), step: 0.01 },
    band_lfo_division: { ...numeric(0, 13, 4), step: 1 },
    band_lfo_depth_octaves: { ...numeric(0, 1, 0), step: 0.01 },
    chorus_master_rate: { ...numeric(0.25, 4, 1), step: 0.01 },
    chorus_master_depth: { ...numeric(0, 2, 1), step: 0.01 },
    ring_mod_master_frequency: { ...numeric(0.25, 4, 1), step: 0.01 },
    ring_mod_master_mix: { ...numeric(0, 100, 0), step: 1 },
    comb_type: { ...numeric(0, 1, 0), step: 1 },
    comb_master_time: { ...numeric(0.25, 4, 1), step: 0.01 },
    comb_master_depth: { ...numeric(0, 100, 0), step: 1 },
  };
  const append = (prefix, group) => {
    for (const [key, spec] of Object.entries(group)) controls[prefix + key] = spec;
  };
  for (let i = 1; i <= 2; i++) append(`lfo${i}_`, {
    waveform: { ...numeric(0, 9, 0), step: 1 },
    phase_degrees: { ...numeric(0, 180, 90), step: 1 },
    rate_mode: { ...numeric(0, 1, 0), step: 1 },
    rate_hz: { ...numeric(0.05, 20, 0.5), step: 0.01 },
    division: { ...numeric(0, 13, 4), step: 1 },
    depth_ms: { ...numeric(0, 20, 0), step: 0.1 },
  });
  for (let i = 1; i <= 4; i++) append(`line${i}_`, {
    time_mode: { ...numeric(0, 1, 0), step: 1 },
    time_ms: { ...numeric(1, 2000, [250, 375, 500, 750][i - 1]), step: 1 },
    division: { ...numeric(0, 11, [4, 3, 2, 0][i - 1]), step: 1 },
    feedback: { ...numeric(-45, 45, 0), step: 1 },
    cross_feedback: { ...numeric(-45, 45, 0), step: 1 },
    level: { ...numeric(-200, 200, 100), step: 1 },
    pan: { ...numeric(0, 100, [10, 35, 65, 90][i - 1]), step: 1 },
    ring_mod_frequency_hz: { ...numeric(20, 20000, 440), step: 1 },
    ring_mod_mix: { ...numeric(0, 100, 0), step: 1 },
    bandpass_frequency_hz: { ...numeric(100, 10000, 1000), step: 10 },
    bandpass_q: { ...numeric(0.5, 8, 1), step: 0.1 },
    chorus_rate_hz: { ...numeric(0.05, 10, 0.5), step: 0.05 },
    chorus_depth_ms: { ...numeric(0, 5, 0), step: 0.1 },
    comb_time_ms: { ...numeric(0.25, 5, 2), step: 0.05 },
    comb_feedback: { ...numeric(-100, 100, 50), step: 1 },
  });
  return controls;
}

export const NUMERIC_SCHEMAS = Object.freeze({
  "poly-sustain": {
    interval_semitones: { ...numeric(-12, 12, 0), step: 1 },
    attack_ms: { ...numeric(0, 2000, 222), step: 1 },
    decay_ms: { ...numeric(0, 10000, 2000), step: 10 },
    fx_level: { ...numeric(0, 1, 1), step: 0.01 },
    level_db: { ...numeric(-24, 12, 0), step: 0.5 },
    operation: { ...numeric(0, 2, 0), step: 1 },
  },
  "step-filter-delay": {
    delay_time_ms: { ...numeric(1, 2000, 350), step: 1 },
    delay_tempo_sync: { ...numeric(0, 1, 0), step: 1 },
    delay_division: { ...numeric(0, 13, 4), step: 1 },
    step_tempo_sync: { ...numeric(0, 1, 1), step: 1 },
    tempo_bpm: { ...numeric(30, 300, 120), step: 1 },
    step_division: { ...numeric(0, 13, 10), step: 1 },
    step_rate_hz: { ...numeric(0.05, 60, 8), step: 0.05 },
    feedback: { ...numeric(0, 0.95, 0.35), step: 0.01 },
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    filter_mode: { ...numeric(0, 3, 0), step: 1 },
    minimum_cutoff_hz: { ...numeric(20, 18000, 120), step: 1 },
    maximum_cutoff_hz: { ...numeric(20, 18000, 6000), step: 1 },
    resonance_q: { ...numeric(0.5, 12, 0.707), step: 0.001 },
    depth: { ...numeric(0, 1, 1), step: 0.01 },
    shape: { ...numeric(0, 1, 0.15), step: 0.01 },
    smoothing_ms: { ...numeric(0, 100, 4), step: 1 },
    step_phase: { ...numeric(0, 1, 0), step: 0.01 },
    ...Object.fromEntries(Array.from({ length: 16 }, (_, i) =>
      [`step_${i + 1}`, { ...numeric(0, 1, [0, 0.72, 0.18, 0.88, 0.32, 0.62, 0.08, 0.96,
        0.24, 0.78, 0.12, 0.90, 0.38, 0.68, 0.04, 0.84][i]), step: 0.01 }])),
  },
  "volume-pan": {
    position: { ...numeric(0, 1, 1), step: 0.01 },
    minimum_db: { ...numeric(-96, 12, -96), step: 0.5 },
    maximum_db: { ...numeric(-96, 12, 0), step: 0.5 },
    taper: { ...numeric(0, 6, 0), step: 1 },
    balance: { ...numeric(-100, 100, 0), step: 1 },
    input_select: { ...numeric(0, 2, 0), step: 1 },
    left_pan: { ...numeric(-100, 100, -100), step: 1 },
    right_pan: { ...numeric(-100, 100, 100), step: 1 },
    output_level_db: { ...numeric(-24, 12, 0), step: 0.5 },
    bypassed: { ...numeric(0, 1, 0), step: 1 },
    bypass_mode: { ...numeric(0, 1, 0), step: 1 },
  },
  "stereo-filter": {
    type: { ...numeric(0, 20, 1), step: 1 },
    frequency_hz: { ...numeric(20, 20000, 1000), step: 1 },
    order: { ...numeric(2, 4, 2), step: 2 },
    q: { ...numeric(0.1, 12, 0.707), step: 0.001 },
    gain_db: { ...numeric(-24, 24, 0), step: 0.1 },
    low_cut_hz: { ...numeric(0, 20000, 0), step: 1 },
    high_cut_hz: { ...numeric(0, 20000, 0), step: 1 },
    pan_left: { ...numeric(-100, 100, -100), step: 1 },
    pan_right: { ...numeric(-100, 100, 100), step: 1 },
    phase: { ...numeric(0, 3, 0), step: 1 },
    delay_time_ms: { ...numeric(0, 50, 5), step: 0.1 },
    depth: { ...numeric(0, 1, 0.5), step: 0.01 },
    feedback: { ...numeric(-0.95, 0.95, 0.5), step: 0.01 },
    level_db: { ...numeric(-24, 12, 0), step: 0.1 },
    balance: { ...numeric(-100, 100, 0), step: 1 },
    lfo_enabled: { ...numeric(0, 1, 0), step: 1 },
    lfo_shape: { ...numeric(0, 9, 0), step: 1 },
    lfo_rate_hz: { ...numeric(0.05, 20, 0.5), step: 0.05 },
    lfo_duty_percent: { ...numeric(1, 99, 50), step: 1 },
    mod_frequency_hz: { ...numeric(20, 20000, 4000), step: 1 },
    lfo_quantize_steps: { ...numeric(0, 32, 0), step: 1 },
    mode: { ...numeric(0, 3, 0), step: 1 },
    sweep_shape: { ...numeric(0.25, 4, 1), step: 0.01 },
    tempo_sync: { ...numeric(0, 1, 0), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    tempo_division: { ...numeric(0.0625, 4, 1), step: 0.0625 },
    sensitivity_db: { ...numeric(-60, 0, -36), step: 0.1 },
    attack_ms: { ...numeric(1, 1000, 5), step: 1 },
    release_ms: { ...numeric(1, 2000, 80), step: 1 },
    emphasis: { ...numeric(0, 1, 0), step: 0.01 },
    ladder_resonance: { ...numeric(0, 1, 0.25), step: 0.01 },
    ladder_drive: { ...numeric(0, 1, 0), step: 0.01 },
    ladder_bass_comp: { ...numeric(0, 1, 0), step: 0.01 },
    ladder_order: { ...numeric(2, 4, 4), step: 2 },
    mix_percent: { ...numeric(0, 100, 50), step: 1 },
    detector_source: { ...numeric(0, 1, 0), step: 1 },
    allpass_stages: { ...numeric(1, 12, 1), step: 1 },
    allpass_feedback: { ...numeric(-0.95, 0.95, 0), step: 0.01 },
    lfo_astable_beta: { ...numeric(0, 1, 0), step: 0.01 },
  },
  "step-tremolo": {
    rate_hz: { ...numeric(0.05, 20, 4), step: 0.05 },
    depth: { ...numeric(0, 1, 0.75), step: 0.01 },
    step_count: { ...numeric(1, 16, 8), step: 1 },
    ...Object.fromEntries(Array.from({ length: 16 }, (_, index) => [
      `step_${index + 1}`,
      { ...numeric(0, 1, [1, 0.75, 0.5, 0.75][index % 4]), step: 0.01 },
    ])),
    transition_ms: { ...numeric(0, 100, 4), step: 1 },
  },
  "deluxe-looper": {
    reverse: { ...numeric(0, 1, 0), step: 1 },
    half_speed: { ...numeric(0, 1, 0), step: 1 },
    playback_level: { ...numeric(0, 1, 1), step: 0.01 },
    overdub_decay_db: { ...numeric(-50, 0, 0), step: 1 },
    low_cut_hz: { ...numeric(0, 20000, 0), step: 1 },
    high_cut_hz: { ...numeric(0, 20000, 0), step: 1 },
  },
  "chromatic-pitch-delay": {
    pitch_semitones: { ...numeric(-24, 24, 0), step: 1 },
    time_ms: { ...numeric(10, 2000, 350), step: 1 },
    feedback: { ...numeric(0, 0.95, 0.25), step: 0.01 },
    tone: { ...numeric(0, 1, 0.65), step: 0.01 },
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    time_mode: { ...numeric(0, 1, 0), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    tap_division: { ...numeric(0, 13, 4), step: 1 },
    spillover: { ...numeric(0, 1, 0), step: 1 },
  },
  "poly-pitch": {
    mode: { ...numeric(0, 2, 0), step: 1 },
    pitch_semitones: { ...numeric(-24, 24, 0), step: 0.5 },
    expression_target_semitones: { ...numeric(-24, 24, 12), step: 0.5 },
    expression_position_percent: { ...numeric(0, 100, 0), step: 1 },
    mix: { ...numeric(0, 1, 1), step: 0.01 },
    level_db: { ...numeric(-24, 12, 0), step: 0.1 },
    global_mix_enabled: { ...numeric(0, 1, 0), step: 1 },
    global_mix_offset_pp: { ...numeric(-50, 50, 0), step: 1 },
    pre_drop_pitch_semitones: { ...numeric(-24, 24, 0), step: 0.5 },
    pre_drop_mix: { ...numeric(0, 1, 1), step: 0.01 },
  },
  "multi-delay": multiDelaySchema(),
  "rhythm-tap-delay": {
    tap_count: { ...numeric(1, 10, 4), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    quantize: { ...numeric(0, 15, 0), step: 1 },
    feedback_percent: { ...numeric(0, 95, 25), step: 1 },
    decay_percent: { ...numeric(0, 100, 0), step: 1 },
    spread_percent: { ...numeric(0, 100, 50), step: 1 },
    pan_shape: { ...numeric(0, 3, 1), step: 1 },
    pan_alpha_percent: { ...numeric(0, 100, 100), step: 1 },
    low_cut_hz: { ...numeric(0, 5000, 0), step: 10 },
    high_cut_hz: { ...numeric(1000, 20000, 20000), step: 10 },
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    level_db: { ...numeric(-24, 12, 0), step: 0.5 },
    mono: { ...numeric(0, 1, 0), step: 1 },
    ...Object.fromEntries(Array.from({ length: 10 }, (_, i) =>
      ["interval_" + (i + 1), { ...numeric(1, 2000, 220), step: 1 }])),
    ...Object.fromEntries(Array.from({ length: 10 }, (_, i) =>
      ["tap_" + (i + 1) + "_db", { ...numeric(-80, 20, 0), step: 1 }])),
    input_gain_db: { ...numeric(-24, 12, 0), step: 0.5 },
    global_mix_enabled: { ...numeric(0, 1, 0), step: 1 },
    global_mix_offset: { ...numeric(-50, 50, 0), step: 1 },
    balance_percent: { ...numeric(-100, 100, 0), step: 1 },
    bypass_mode: { ...numeric(0, 1, 0), step: 1 },
  },
  "plex-delay": {
    pitch_mode: { ...numeric(0, 2, 0), step: 1 },
    bypass_mode: { ...numeric(0, 1, 1), step: 1 },
    pitch_granule_length_ms: { ...numeric(1, 20, 5.333), step: 0.001 },
    active_lines: { ...numeric(1, 8, 8), step: 1 },
    input_select: { ...numeric(0, 2, 0), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    master_time: { ...numeric(0.25, 4, 1), step: 0.01 },
    master_level_percent: { ...numeric(0, 200, 100), step: 1 },
    master_pan_percent: { ...numeric(0, 200, 100), step: 1 },
    decay_seconds: { ...numeric(0.1, 30, 3), step: 0.1 },
    diffusion_percent: { ...numeric(0, 100, 50), step: 1 },
    input_diffusion_mix_percent: { ...numeric(0, 100, 0), step: 1 },
    input_diffusion_time_ms: { ...numeric(0.1, 50, 10), step: 0.1 },
    low_cut_hz: { ...numeric(0, 5000, 20), step: 10 },
    high_cut_hz: { ...numeric(1000, 20000, 20000), step: 100 },
    pre_delay_ms: { ...numeric(0, 600, 0), step: 1 },
    stack_mode: { ...numeric(0, 2, 0), step: 1 },
    master_pitch_percent: { ...numeric(0, 200, 100), step: 1 },
    master_detune_percent: { ...numeric(0, 200, 100), step: 1 },
    pitch_direction: { ...numeric(0, 1, 0), step: 1 },
    input_gain_db: { ...numeric(-24, 24, 0), step: 0.5 },
    mix_percent: { ...numeric(0, 100, 25), step: 1 },
    global_mix_enabled: { ...numeric(0, 1, 0), step: 1 },
    global_mix_offset_pp: { ...numeric(-50, 50, 0), step: 1 },
    kill_dry: { ...numeric(0, 1, 0), step: 1 },
    level_db: { ...numeric(-24, 12, 0), step: 0.5 },
    balance_percent: { ...numeric(-100, 100, 0), step: 1 },
    wet_filter_type: { ...numeric(0, 8, 0), step: 1 },
    wet_filter_frequency_hz: { ...numeric(20, 20000, 2000), step: 10 },
    wet_filter_q: { ...numeric(0.25, 12, 0.707), step: 0.001 },
    wet_filter_gain_db: { ...numeric(-18, 18, 0), step: 0.1 },
    filter_lfo_enabled: { ...numeric(0, 1, 0), step: 1 },
    filter_lfo_type: { ...numeric(0, 3, 0), step: 1 },
    filter_lfo_rate_hz: { ...numeric(0.01, 10, 0.5), step: 0.01 },
    filter_mod_frequency_hz: { ...numeric(20, 20000, 2000), step: 10 },
    delay_lfo_enabled: { ...numeric(0, 1, 0), step: 1 },
    delay_lfo_rate_hz: { ...numeric(0.05, 10, 0.5), step: 0.01 },
    delay_lfo_depth_ms: { ...numeric(0, 8, 0), step: 0.05 },
    delay_lfo_tempo_sync: { ...numeric(0, 1, 0), step: 1 },
    delay_lfo_division: { ...numeric(0, 13, 4), step: 1 },
    envelope_enabled: { ...numeric(0, 1, 0), step: 1 },
    envelope_threshold_db: { ...numeric(-90, 0, -70), step: 1 },
    envelope_attack_ms: { ...numeric(1, 5000, 400), step: 1 },
    envelope_release_ms: { ...numeric(1, 5000, 15), step: 1 },
    ducker_attenuation_db: { ...numeric(0, 36, 0), step: 0.5 },
    ducker_threshold_db: { ...numeric(-90, 0, -30), step: 1 },
    ducker_release_ms: { ...numeric(1, 5000, 200), step: 1 },
    stereo_spread_percent: { ...numeric(-200, 200, 100), step: 1 },
    ...Object.fromEntries(Array.from({ length: 8 }, (_, i) => [
      "line_" + (i + 1) + "_time_ms",
      { ...numeric(1, 2000, [45, 70, 110, 150, 220, 300, 450, 600][i]), step: 1 },
    ])),
    ...Object.fromEntries(Array.from({ length: 8 }, (_, i) => [
      "line_" + (i + 1) + "_time_mode", { ...numeric(0, 1, 0), step: 1 },
    ])),
    ...Object.fromEntries(Array.from({ length: 8 }, (_, i) => [
      "line_" + (i + 1) + "_division",
      { ...numeric(0, 11, [9, 8, 7, 6, 4, 3, 2, 0][i]), step: 1 },
    ])),
    ...Object.fromEntries(Array.from({ length: 8 }, (_, i) => [
      "line_" + (i + 1) + "_level_percent", { ...numeric(0, 200, 100), step: 1 },
    ])),
    ...Object.fromEntries(Array.from({ length: 8 }, (_, i) => [
      "line_" + (i + 1) + "_pan_percent",
      { ...numeric(-100, 100, [-85, -60, -35, -10, 10, 35, 60, 85][i]), step: 1 },
    ])),
    ...Object.fromEntries(Array.from({ length: 8 }, (_, i) => [
      "line_" + (i + 1) + "_pitch_shift_semitones", { ...numeric(-24, 24, 0), step: 1 },
    ])),
    ...Object.fromEntries(Array.from({ length: 8 }, (_, i) => [
      "line_" + (i + 1) + "_pitch_detune_cents",
      { ...numeric(-50, 50, [-2, 2, -4, 4, -6, 6, -8, 8][i]), step: 1 },
    ])),
  },
  "pitch-sequence": {
    ...Object.fromEntries(Array.from({ length: 16 }, (_, i) =>
      ["shift_" + (i + 1), { ...numeric(-12, 12, [0, 7, 12, 7][i] ?? 0), step: 1 }])),
    ...Object.fromEntries(Array.from({ length: 16 }, (_, i) =>
      ["mode_" + (i + 1), { ...numeric(0, 2, 0), step: 1 }])),
    steps: { ...numeric(1, 16, 4), step: 1 },
    run: { ...numeric(0, 1, 0), step: 1 },
    time_mode: { ...numeric(0, 1, 0), step: 1 },
    division: { ...numeric(0, 11, 4), step: 1 },
    free_step_ms: { ...numeric(20, 2000, 250), step: 1 },
    tempo_bpm: { ...numeric(30, 300, 120), step: 1 },
    glide_ms: { ...numeric(0, 250, 15), step: 1 },
    glitch_depth_semitones: { ...numeric(0, 12, 7), step: 1 },
    glitch_interval_ms: { ...numeric(10, 250, 40), step: 1 },
    freeze_window_ms: { ...numeric(10, 120, 80), step: 1 },
    mix: { ...numeric(0, 1, 1), step: 0.01 },
    level: { ...numeric(0, 2, 1), step: 0.01 },
  },
  "porta-preamp": {
    gain_1_db: { ...numeric(-12, 24, 6), step: 0.5 },
    gain_2_db: { ...numeric(-12, 24, 3), step: 0.5 },
    bass_db: { ...numeric(-12, 12, 0), step: 0.5 },
    treble_db: { ...numeric(-12, 12, 0), step: 0.5 },
    level_db: { ...numeric(-24, 12, 0), step: 0.5 },
  },
  "vibe": {
    rate_hz: { ...numeric(0.1, 10, 1.5), step: 0.1 },
    depth: { ...numeric(0, 1, 0.7), step: 0.01 },
    trem: { ...numeric(0, 1, 0.2), step: 0.01 },
    stages: { ...numeric(1, 2, 2), step: 1 },
    spread: { ...numeric(0, 1, 0.5), step: 0.01 },
    level: { ...numeric(0, 2, 1), step: 0.01 },
    rate_mode: { ...numeric(0, 1, 0), step: 1 },
    note_division: { ...numeric(0, 11, 4), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
  },
  "dual-engine-distortion": {
    gain_a: { ...numeric(0, 1, 0.25), step: 0.01 },
    tone_a: { ...numeric(0, 1, 0.7), step: 0.01 },
    gain_b: { ...numeric(0, 1, 0.6), step: 0.01 },
    tone_b: { ...numeric(0, 1, 0.5), step: 0.01 },
    blend: { ...numeric(0, 1, 0.5), step: 0.01 },
    mode: { ...numeric(0, 1, 0), step: 1 },
    bass_boost: { ...numeric(0, 1, 0), step: 1 },
    level_db: { ...numeric(-24, 12, 0), step: 0.5 },
  },
  "de-esser": {
    detector_frequency_hz: { ...numeric(1500, 12000, 6500), step: 100 },
    detector_q: { ...numeric(0.5, 8, 1.5), step: 0.1 },
    threshold_dbfs: { ...numeric(-72, -6, -30), step: 1 },
    max_reduction_db: { ...numeric(0, 18, 12), step: 0.5 },
    attack_ms: { ...numeric(0, 50, 2), step: 1 },
    release_ms: { ...numeric(5, 500, 80), step: 5 },
  },
  "megatap-delay": {
    delay_time_ms: { ...numeric(1, 4000, 1000), step: 1 },
    tap_count: { ...numeric(1, 64, 16), step: 1 },
    time_alpha: { ...numeric(0.25, 4, 1), step: 0.01 },
    time_randomize_percent: { ...numeric(0, 100, 0), step: 1 },
    amplitude_shape: { ...numeric(0, 4, 2), step: 1 },
    amplitude_alpha: { ...numeric(0.25, 4, 1), step: 0.01 },
    amplitude_randomize_percent: { ...numeric(0, 100, 0), step: 1 },
    pan_shape: { ...numeric(0, 3, 1), step: 1 },
    pan_alpha_percent: { ...numeric(0, 100, 100), step: 1 },
    stereo_spread_percent: { ...numeric(-100, 100, 0), step: 1 },
    predelay_ms: { ...numeric(0, 1000, 0), step: 1 },
    feedback: { ...numeric(0, 0.95, 0), step: 0.01 },
    feedback_tap: { ...numeric(1, 64, 16), step: 1 },
    low_cut_hz: { ...numeric(0, 12000, 20), step: 10 },
    high_cut_hz: { ...numeric(20, 20000, 20000), step: 10 },
    diffusion_mix: { ...numeric(0, 1, 0), step: 0.01 },
    diffusion_time_ms: { ...numeric(0.1, 10, 10), step: 0.1 },
    diffusion_lfo_rate_hz: { ...numeric(0.05, 5, 0.5), step: 0.05 },
    diffusion_lfo_depth_ms: { ...numeric(0, 2, 0), step: 0.01 },
    envelope_threshold_db: { ...numeric(-90, 0, -70), step: 1 },
    envelope_attack_ms: { ...numeric(1, 5000, 400), step: 1 },
    envelope_release_ms: { ...numeric(1, 5000, 15), step: 1 },
    input_gain_db: { ...numeric(-24, 24, 0), step: 0.5 },
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    level_db: { ...numeric(-24, 12, 0), step: 0.5 },
    input_select: { ...numeric(0, 2, 0), step: 1 },
    envelope_enabled: { ...numeric(0, 1, 0), step: 1 },
    global_mix_enabled: { ...numeric(0, 1, 0), step: 1 },
    global_mix_offset: { ...numeric(-0.5, 0.5, 0), step: 0.01 },
  },
  "auto-pan": {
    rate_hz: { ...numeric(0.05, 20, 0.5), step: 0.05 },
    depth: { ...numeric(0, 1, 0.75), step: 0.01 },
    waveform: { ...numeric(0, 2, 1), step: 1 },
    tempo_sync: { ...numeric(0, 1, 0), step: 1 },
    tempo_bpm: { ...numeric(30, 300, 120), step: 1 },
    division: { ...numeric(1, 15, 5), step: 1 },
  },
  "ten-tap-delay": {
    tap_count: { ...numeric(1, 10, 4), step: 1 },
    delay_time_ms: { ...numeric(1, 2000, 220), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    division: { ...numeric(0, 15, 0), step: 1 },
    decay_percent: { ...numeric(0, 100, 30), step: 1 },
    shuffle_percent: { ...numeric(0, 100, 0), step: 1 },
    spread_percent: { ...numeric(0, 100, 50), step: 1 },
    ratio_percent: { ...numeric(50, 200, 100), step: 1 },
    pan_shape: { ...numeric(0, 3, 1), step: 1 },
    pan_alpha_percent: { ...numeric(0, 100, 100), step: 1 },
    low_cut_hz: { ...numeric(0, 5000, 0), step: 10 },
    high_cut_hz: { ...numeric(1000, 20000, 20000), step: 10 },
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    level_db: { ...numeric(-24, 12, 0), step: 0.5 },
    mono: { ...numeric(0, 1, 0), step: 1 },
    ...Object.fromEntries(Array.from({ length: 10 }, (_, i) =>
      ["tap_" + (i + 1) + "_db", { ...numeric(-80, 20, 0), step: 1 }])),
    global_mix_enabled: { ...numeric(0, 1, 0), step: 1 },
    global_mix_offset: { ...numeric(-50, 50, 0), step: 1 },
  },
  "shuffling-looper": {
    slices: { ...numeric(2, 16, 8), step: 1 },
    sequence_length: { ...numeric(1, 32, 8), step: 1 },
    shuffle: { ...numeric(0, 1, 0.5), step: 0.01 },
    pitch_probability: { ...numeric(0, 1, 0), step: 0.01 },
    reverse_probability: { ...numeric(0, 1, 0), step: 0.01 },
    repeat_probability: { ...numeric(0, 1, 0), step: 0.01 },
    smoothing: { ...numeric(0, 1, 0), step: 0.01 },
    sequence_drift: { ...numeric(0, 1, 0), step: 0.01 },
    playback: { ...numeric(0, 1, 0.7), step: 0.01 },
    low_cut_hz: { ...numeric(0, 20000, 0), step: 1 },
    high_cut_hz: { ...numeric(0, 20000, 0), step: 1 },
    interval1_semitones: { ...numeric(-12, 12, -12), step: 1 },
    interval2_semitones: { ...numeric(-12, 12, 12), step: 1 },
    quantize_recording: { ...numeric(0, 1, 0), step: 1 },
    tempo_bpm: { ...numeric(40, 300, 120), step: 1 },
  },
  "auto-swell-delay": {
    time_ms: { ...numeric(1, 2000, 350), step: 1 },
    feedback: { ...numeric(0, 0.95, 0.25), step: 0.01 },
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    time_mode: { ...numeric(0, 1, 0), step: 1 },
    tap_division: { ...numeric(0, 11, 4), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    swell_ms: { ...numeric(1, 5000, 300), step: 1 },
    mod: { ...numeric(0, 1, 0.15), step: 0.01 },
    tone: { ...numeric(0, 1, 0.7), step: 0.01 },
    sense_db: { ...numeric(-72, 0, -36), step: 1 },
    taper: { ...numeric(0, 2, 1), step: 1 },
    dry: { ...numeric(0, 1, 0), step: 1 },
    spillover: { ...numeric(0, 1, 0), step: 1 },
  },
  "harmonic-tremolo": {
    rate_hz: { ...numeric(0.05, 20, 3), step: 0.01 },
    depth: { ...numeric(0, 1, 0.65), step: 0.01 },
    crossover_hz: { ...numeric(80, 8000, 700), step: 1 },
    waveform: { ...numeric(0, 2, 0), step: 1 },
    tempo_sync: { ...numeric(0, 1, 0), step: 1 },
    tempo_bpm: { ...numeric(30, 300, 120), step: 1 },
    division_index: { ...numeric(0, 8, 4), step: 1 },
    stereo_alternation: { ...numeric(0, 1, 1), step: 1 },
    smoothing_ms: { ...numeric(0, 1000, 10), step: 1 },
    mode: { ...numeric(0, 1, 0), step: 1 },
  },
  "resonant-delay": {
    time_ms: { ...numeric(1, 2000, 350), step: 1 },
    feedback: { ...numeric(0, 0.95, 0.35), step: 0.01 },
    center_hz: { ...numeric(50, 8000, 800), step: 1 },
    resonance_q: { ...numeric(0.5, 12, 2), step: 0.1 },
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
  },
  "enhancer": {
    mode: { ...numeric(0, 3, 0), step: 1 },
    width: { ...numeric(0, 2, 1), step: 0.01 },
    depth: { ...numeric(0, 1, 0.25), step: 0.01 },
    low_cut_hz: { ...numeric(20, 2000, 120), step: 1 },
    high_cut_hz: { ...numeric(200, 20000, 12000), step: 1 },
    classic_delay_ms: { ...numeric(0, 20, 7), step: 0.1 },
    phase_invert: { ...numeric(0, 3, 0), step: 1 },
    pan_left: { ...numeric(0, 1, 0), step: 0.01 },
    pan_right: { ...numeric(0, 1, 1), step: 0.01 },
    balance: { ...numeric(-1, 1, 0), step: 0.01 },
    mix: { ...numeric(0, 1, 1), step: 0.01 },
    adt_spread_offset_ms: { ...numeric(-24, 24, 15), step: 0.1 },
    adt_spread_wobble_percent: { ...numeric(0, 100, 25), step: 1 },
    adt_spread_crossover_hz: { ...numeric(32.5, 520, 130), step: 0.5 },
    adt_spread_wobble_enabled: { ...numeric(0, 1, 1), step: 1 },
    adt_spread_crossover_enabled: { ...numeric(0, 1, 1), step: 1 },
    adt_spread_diffuse_enabled: { ...numeric(0, 1, 1), step: 1 },
  },
  "phrase-looper": {
    reverse: { ...numeric(0, 1, 0), step: 1 },
    speed: { ...numeric(0, 2, 0), step: 1 },
    overdub: { ...numeric(0, 1, 1), step: 0.01 },
    doubler_db: { ...numeric(-50, 0, 0), step: 1 },
    playback_db: { ...numeric(-50, 0, 0), step: 0.1 },
    high_pass_hz: { ...numeric(0, 20000, 0), step: 100 },
    low_pass_hz: { ...numeric(0, 20000, 0), step: 100 },
    threshold_db: { ...numeric(-90, 0, -36), step: 1 },
    quantize: { ...numeric(0, 1, 0), step: 1 },
    tempo_bpm: { ...numeric(40, 300, 120), step: 1 },
    subdivision: { ...numeric(0, 4, 0), step: 1 },
    speed_sync: { ...numeric(0, 1, 0), step: 1 },
    quantize_speed: { ...numeric(0, 1, 0), step: 1 },
  },
  "convolution-reverb": {
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    level_db: { ...numeric(-24, 12, 0), step: 0.5 },
    high_pass_hz: { ...numeric(0, 10000, 0), step: 1 },
    low_pass_hz: { ...numeric(0, 20000, 0), step: 10 },
    tails: { ...numeric(0, 1, 0), step: 1 },
  },
  "shimmer-reverb": {
    decay_seconds: { ...numeric(0.2, 12, 3), step: 0.05 },
    damping_hz: { ...numeric(200, 18000, 6500), step: 100 },
    diffusion: { ...numeric(0, 1, 0.85), step: 0.01 },
    feedback: { ...numeric(0, 0.65, 0.25), step: 0.01 },
    high_pass_hz: { ...numeric(20, 1500, 80), step: 5 },
    pitch_semitones: { ...numeric(1, 12, 12), step: 0.5 },
    shimmer_intensity: { ...numeric(0, 1, 1), step: 0.01 },
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    level_db: { ...numeric(-24, 12, 0), step: 0.5 },
    spillover: { ...numeric(0, 1, 0), step: 1 },
  },
  "celestial-reverb": {
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    decay_seconds: { ...numeric(0.2, 12, 3), step: 0.05 },
    pitch_1_semitones: { ...numeric(-12, 12, 12), step: 0.5 },
    pitch_2_semitones: { ...numeric(-12, 12, 7), step: 0.5 },
    pitch_decay_seconds: { ...numeric(0.2, 12, 2), step: 0.05 },
    high_cut_hz: { ...numeric(200, 20000, 9000), step: 100 },
    blend: { ...numeric(0, 1, 0.5), step: 0.01 },
    spillover: { ...numeric(0, 1, 0), step: 1 },
  },
  "feedback-generator": {
    interval_type: { ...numeric(0, 7, 1), step: 1 },
    feedback_gain: { ...numeric(0, 1, 0.35), step: 0.01 },
    attack_ms: { ...numeric(0, 2000, 15), step: 1 },
    release_ms: { ...numeric(0, 5000, 600), step: 1 },
    dry_kill: { ...numeric(0, 1, 0), step: 1 },
    dry_level: { ...numeric(0, 1, 1), step: 0.01 },
    silence_threshold_db: { ...numeric(-90, 0, -48), step: 1 },
  },
  "pitch-feedback-delay": {
    time_ms: { ...numeric(40, 6000, 350), step: 1 },
    feedback: { ...numeric(0, 0.95, 0.35), step: 0.01 },
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    pitch_semitones: { ...numeric(-12, 12, 7), step: 0.5 },
  },
  "grain-delay": {
    time_ms: { ...numeric(20, 2000, 350), step: 1 },
    feedback: { ...numeric(0, 0.9, 0.25), step: 0.01 },
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    grain_size_ms: { ...numeric(10, 250, 80), step: 1 },
    overlap: { ...numeric(1, 4, 2), step: 1 },
    pitch_semitones: { ...numeric(-24, 24, 0), step: 0.5 },
    spray_ms: { ...numeric(0, 100, 0), step: 1 },
  },
  "note-generator": {
    voice_count: { ...numeric(1, 3, 3), step: 1 },
    voice_1_waveform: { ...numeric(0, 3, 0), step: 1 },
    voice_1_note_number: { ...numeric(0, 127, 40), step: 1 },
    voice_1_octave: { ...numeric(-2, 2, 0), step: 1 },
    voice_1_level: { ...numeric(0, 1, 0.45), step: 0.01 },
    voice_2_waveform: { ...numeric(0, 3, 1), step: 1 },
    voice_2_note_number: { ...numeric(0, 127, 47), step: 1 },
    voice_2_octave: { ...numeric(-2, 2, 1), step: 1 },
    voice_2_level: { ...numeric(0, 1, 0.3), step: 0.01 },
    voice_3_waveform: { ...numeric(0, 3, 2), step: 1 },
    voice_3_note_number: { ...numeric(0, 127, 52), step: 1 },
    voice_3_octave: { ...numeric(-2, 2, 0), step: 1 },
    voice_3_level: { ...numeric(0, 1, 0.25), step: 0.01 },
    output_level: { ...numeric(0, 1, 0.6), step: 0.01 },
  },
  "pitch-arpeggiator": {
    run: { ...numeric(0, 1, 1), step: 1 },
    mix: { ...numeric(0, 1, 1), step: 0.01 },
    output_level: { ...numeric(0, 2, 1), step: 0.01 },
    key: { ...numeric(0, 11, 0), step: 1 },
    scale: { ...numeric(0, 12, 0), step: 1 },
    steps: { ...numeric(1, 16, 4), step: 1 },
    repeats: { ...numeric(0, 64, 0), step: 1 },
    step_division: { ...numeric(0, 13, 7), step: 1 },
    tempo_bpm: { ...numeric(30, 300, 120), step: 1 },
    free_step_ms: { ...numeric(10, 2000, 250), step: 1 },
    amplitude_shape: { ...numeric(0, 3, 0), step: 1 },
    amplitude_alpha: { ...numeric(0, 1, 0), step: 0.01 },
    pan_shape: { ...numeric(0, 3, 0), step: 1 },
    pan_alpha: { ...numeric(0, 1, 0), step: 0.01 },
    step_1: { ...numeric(-24, 24, 0), step: 1 },
    step_2: { ...numeric(-24, 24, 2), step: 1 },
    step_3: { ...numeric(-24, 24, 4), step: 1 },
    step_4: { ...numeric(-24, 24, 7), step: 1 },
    step_5: { ...numeric(-24, 24, 0), step: 1 },
    step_6: { ...numeric(-24, 24, 0), step: 1 },
    step_7: { ...numeric(-24, 24, 0), step: 1 },
    step_8: { ...numeric(-24, 24, 0), step: 1 },
    step_9: { ...numeric(-24, 24, 0), step: 1 },
    step_10: { ...numeric(-24, 24, 0), step: 1 },
    step_11: { ...numeric(-24, 24, 0), step: 1 },
    step_12: { ...numeric(-24, 24, 0), step: 1 },
    step_13: { ...numeric(-24, 24, 0), step: 1 },
    step_14: { ...numeric(-24, 24, 0), step: 1 },
    step_15: { ...numeric(-24, 24, 0), step: 1 },
    step_16: { ...numeric(-24, 24, 0), step: 1 },
    trigger_threshold_dbfs: { ...numeric(-90, 0, -90), step: 1 },
  },
  "diatonic-harmonizer": {
    mix: { ...numeric(0, 1, 0.35), step: 0.01 },
    pitch_interval: { ...numeric(-7, 14, 2), step: 1 },
    key: { ...numeric(0, 11, 0), step: 1 },
    scale: { ...numeric(0, 13, 0), step: 1 },
    tone_hz: { ...numeric(500, 12000, 8000), step: 10 },
    delay_ms: { ...numeric(0, 600, 0), step: 1 },
    feedback: { ...numeric(0, 0.85, 0.2), step: 0.01 },
    tap_division: { ...numeric(0, 8, 0), step: 1 },
    tempo_bpm: { ...numeric(30, 300, 120), step: 1 },
    note_count: { ...numeric(4, 8, 7), step: 1 },
    note_1: { ...numeric(0, 11, 0), step: 1 },
    note_2: { ...numeric(0, 11, 2), step: 1 },
    note_3: { ...numeric(0, 11, 4), step: 1 },
    note_4: { ...numeric(0, 11, 5), step: 1 },
    note_5: { ...numeric(0, 11, 7), step: 1 },
    note_6: { ...numeric(0, 11, 9), step: 1 },
    note_7: { ...numeric(0, 11, 11), step: 1 },
    note_8: { ...numeric(0, 11, 0), step: 1 },
  },
  "four-band-resonator": {
    mode: { ...numeric(0, 1, 0), step: 1 },
    chord: { ...numeric(0, 8, 0), step: 1 },
    master_frequency: { ...numeric(0.1, 10, 1), step: 0.01 },
    band_1_frequency_hz: { ...numeric(100, 10000, 110), step: 0.01 },
    band_2_frequency_hz: { ...numeric(100, 10000, 164.81), step: 0.01 },
    band_3_frequency_hz: { ...numeric(100, 10000, 220), step: 0.01 },
    band_4_frequency_hz: { ...numeric(100, 10000, 329.63), step: 0.01 },
    chord_root_frequency_hz: { ...numeric(50, 5000, 110), step: 0.1 },
    band_1_feedback: { ...numeric(0, 0.98, 0.75), step: 0.01 },
    band_2_feedback: { ...numeric(0, 0.98, 0.75), step: 0.01 },
    band_3_feedback: { ...numeric(0, 0.98, 0.75), step: 0.01 },
    band_4_feedback: { ...numeric(0, 0.98, 0.75), step: 0.01 },
    band_1_q: { ...numeric(0.5, 12, 2), step: 0.01 },
    band_2_q: { ...numeric(0.5, 12, 2), step: 0.01 },
    band_3_q: { ...numeric(0.5, 12, 2), step: 0.01 },
    band_4_q: { ...numeric(0.5, 12, 2), step: 0.01 },
    band_1_level: { ...numeric(0, 2, 0.5), step: 0.01 },
    band_2_level: { ...numeric(0, 2, 0.5), step: 0.01 },
    band_3_level: { ...numeric(0, 2, 0.5), step: 0.01 },
    band_4_level: { ...numeric(0, 2, 0.5), step: 0.01 },
    band_1_pan: { ...numeric(-1, 1, -0.75), step: 0.01 },
    band_2_pan: { ...numeric(-1, 1, -0.25), step: 0.01 },
    band_3_pan: { ...numeric(-1, 1, 0.25), step: 0.01 },
    band_4_pan: { ...numeric(-1, 1, 0.75), step: 0.01 },
    band_1_filter_location: { ...numeric(0, 1, 1), step: 1 },
    band_2_filter_location: { ...numeric(0, 1, 1), step: 1 },
    band_3_filter_location: { ...numeric(0, 1, 1), step: 1 },
    band_4_filter_location: { ...numeric(0, 1, 1), step: 1 },
    input_mode: { ...numeric(0, 1, 0), step: 1 },
    master_level: { ...numeric(0, 2, 1), step: 0.01 },
    master_pan: { ...numeric(-1, 1, 1), step: 0.01 },
    master_feedback: { ...numeric(0, 1, 1), step: 0.01 },
    master_q: { ...numeric(0.1, 4, 1), step: 0.01 },
    mix: { ...numeric(0, 1, 0.5), step: 0.01 },
    input_gain_db: { ...numeric(-24, 12, 0), step: 0.1 },
    bypass_mode: { ...numeric(0, 1, 0), step: 1 },
    output_level_db: { ...numeric(-24, 12, 0), step: 0.1 },
    balance_percent: { ...numeric(-100, 100, 0), step: 1 },
    global_mix_enabled: { ...numeric(0, 1, 0), step: 1 },
    global_mix_offset_pp: { ...numeric(-50, 50, 0), step: 1 },
  },
  "triple-double-chorus": {
    preset_switch: { ...numeric(0, 1, 0), step: 1 },
    manual_switch: { ...numeric(0, 1, 0), step: 1 },
    rate_hz: { ...numeric(0.05, 8, 0.8), step: 0.01 },
    left_depth_ms: { ...numeric(0, 20, 7), step: 0.1 },
    center_depth_ms: { ...numeric(0, 20, 5), step: 0.1 },
    right_depth_ms: { ...numeric(0, 20, 8), step: 0.1 },
    feedback: { ...numeric(-0.8, 0.8, 0.1), step: 0.01 },
    sparkle: { ...numeric(0, 1, 0.2), step: 0.01 },
    stereo_switch: { ...numeric(0, 1, 1), step: 1 },
  },
  "dimension-chorus": {
    version: { ...numeric(0, 1, 0), step: 1 },
    mode: { ...numeric(0, 9, 0), step: 1 },
    mix: { ...numeric(0, 1, 0.5), step: 0.01 },
    level_db: { ...numeric(-24, 12, 0), step: 0.5 },
  },
  "formant-filter": {
    vowel_position: { ...numeric(0, 4, 0), step: 0.01 },
    resonance_q: { ...numeric(0.5, 12, 4), step: 0.01 },
    mix: { ...numeric(0, 1, 1), step: 0.01 },
    level_db: { ...numeric(-24, 12, 0), step: 0.1 },
    three_vowel_morph: { ...numeric(0, 1, 0), step: 1 },
    start_vowel: { ...numeric(0, 9, 0), step: 1 },
    middle_vowel: { ...numeric(0, 9, 1), step: 1 },
    end_vowel: { ...numeric(0, 9, 4), step: 1 },
    control_percent: { ...numeric(0, 100, 0), step: 1 },
    balance_percent: { ...numeric(-100, 100, 0), step: 1 },
    control_source: { ...numeric(0, 2, 0), step: 1 },
    control_lfo_waveform: { ...numeric(0, 2, 0), step: 1 },
    control_lfo_rate_hz: { ...numeric(0.05, 8, 0.5), step: 0.05 },
    control_lfo_min_percent: { ...numeric(0, 100, 0), step: 1 },
    control_lfo_max_percent: { ...numeric(0, 100, 100), step: 1 },
    bypass_mode: { ...numeric(0, 1, 0), step: 1 },
    control_expression_position: { ...numeric(0, 1, 0), step: 0.01 },
  },
  "sweep-delay": {
    time_ms: { ...numeric(1, 2000, 350), step: 1 },
    feedback: { ...numeric(0, 0.95, 0.25), step: 0.01 },
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    start_hz: { ...numeric(20, 18000, 250), step: 10 },
    stop_hz: { ...numeric(20, 18000, 6000), step: 10 },
    resonance_q: { ...numeric(0.5, 12, 1.2), step: 0.1 },
    rate_hz: { ...numeric(0.05, 10, 0.5), step: 0.01 },
    waveform: { ...numeric(0, 2, 0), step: 1 },
    phase_degrees: { ...numeric(0, 360, 90), step: 1 },
    filter_type: { ...numeric(0, 2, 1), step: 1 },
    sweep_rate_mode: { ...numeric(0, 1, 0), step: 1 },
    sweep_tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    sweep_tempo_division: { ...numeric(0, 13, 4), step: 1 },
  },
  "filtered-delay": {
    time_ms: { ...numeric(1, 2000, 350), step: 1 },
    feedback: { ...numeric(0, 0.95, 0.25), step: 0.01 },
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    low_cut_hz: { ...numeric(20, 1000, 120), step: 1 },
    high_cut_hz: { ...numeric(2000, 20000, 6000), step: 10 },
    time_mode: { ...numeric(0, 1, 0), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    division: { ...numeric(0, 13, 4), step: 1 },
  },
  "modulated-delay": {
    time_ms: { ...numeric(1, 2000, 350), step: 1 },
    feedback: { ...numeric(0, 0.95, 0.25), step: 0.01 },
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    rate_hz: { ...numeric(0.05, 10, 0.8), step: 0.05 },
    depth_ms: { ...numeric(0, 50, 2), step: 0.1 },
    waveform: { ...numeric(0, 3, 0), step: 1 },
    stereo_spread_degrees: { ...numeric(0, 180, 180), step: 1 },
    trigger_threshold_db: { ...numeric(-72, 0, -24), step: 1 },
  },
  "ducking-delay": {
    time_ms: { ...numeric(1, 2000, 350), step: 1 },
    feedback: { ...numeric(0, 0.95, 0.25), step: 0.01 },
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    threshold_db: { ...numeric(-72, 0, -30), step: 1 },
    attenuation_db: { ...numeric(0, 60, 12), step: 1 },
    release_ms: { ...numeric(1, 2000, 250), step: 1 },
    spillover: { ...numeric(0, 1, 0), step: 1 },
    time_mode: { ...numeric(0, 1, 0), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    tap_division: { ...numeric(0, 13, 4), step: 1 },
    low_cut_hz: { ...numeric(0, 1000, 0), step: 10 },
    high_cut_hz: { ...numeric(0, 20000, 0), step: 100 },
    mod_rate_hz: { ...numeric(0.05, 10, 0.8), step: 0.05 },
    mod_depth_ms: { ...numeric(0, 50, 0), step: 0.1 },
    modulation_mode: { ...numeric(0, 3, 0), step: 1 },
  },
  "reverse-delay": {
    time_ms: { ...numeric(1, 2000, 350), step: 1 },
    feedback: { ...numeric(0, 0.95, 0.25), step: 0.01 },
    mix: { ...numeric(0, 1, 0.35), step: 0.01 },
    crossfade_ms: { ...numeric(0, 50, 10), step: 0.1 },
    time_mode: { ...numeric(0, 1, 0), step: 1 },
    division: { ...numeric(0, 11, 4), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    low_cut_hz: { ...numeric(0, 1000, 0), step: 1 },
    high_cut_hz: { ...numeric(0, 20000, 0), step: 10 },
    forward_level: { ...numeric(0, 1, 0), step: 0.01 },
    spillover: { ...numeric(0, 1, 0), step: 1 },
    run: { ...numeric(0, 1, 1), step: 1 },
  },
  "step-filter": {
    tempo_sync: { ...numeric(0, 1, 1), step: 1 },
    tempo_bpm: { ...numeric(30, 300, 120), step: 1 },
    division: { ...numeric(0, 12, 8), step: 1 },
    rate_hz: { ...numeric(0.05, 60, 8), step: 0.05 },
    mode: { ...numeric(0, 3, 0), step: 1 },
    minimum_cutoff_hz: { ...numeric(20, 18000, 120), step: 1 },
    maximum_cutoff_hz: { ...numeric(20, 18000, 6000), step: 10 },
    resonance_q: { ...numeric(0.5, 12, 0.707), step: 0.001 },
    depth: { ...numeric(0, 1, 1), step: 0.01 },
    shape: { ...numeric(0, 1, 0.15), step: 0.01 },
    smoothing_ms: { ...numeric(0, 100, 4), step: 0.1 },
    mix: { ...numeric(0, 1, 1), step: 0.01 },
    phase: { ...numeric(0, 1, 0), step: 0.01 },
    ...Object.fromEntries([0, 0.72, 0.18, 0.88, 0.32, 0.62, 0.08, 0.96,
      0.24, 0.78, 0.12, 0.9, 0.38, 0.68, 0.04, 0.84].map((value, i) =>
      ["step_" + (i + 1), { ...numeric(0, 1, value), step: 0.01 }])),
  },
  "rhythmic-slicer": {
    tempo_sync: { ...numeric(0, 1, 1), step: 1 },
    tempo_bpm: { ...numeric(30, 300, 120), step: 1 },
    division: { ...numeric(0, 12, 8), step: 1 },
    rate_hz: { ...numeric(0.05, 60, 8), step: 0.05 },
    depth: { ...numeric(0, 1, 1), step: 0.01 },
    shape: { ...numeric(0, 1, 0.15), step: 0.01 },
    attack_ms: { ...numeric(0, 100, 1), step: 0.1 },
    release_ms: { ...numeric(0, 100, 1), step: 0.1 },
    phase: { ...numeric(0, 1, 0), step: 0.01 },
    ...Object.fromEntries(Array.from({ length: 16 }, (_, i) =>
      ["step_" + (i + 1), { ...numeric(0, 1, i % 2 ? 0 : 1), step: 0.01 }])),
  },
  "ring-mod": {
    type: { ...numeric(0, 2, 0), step: 1 },
    frequency_hz: { ...numeric(2, 2000, 440), step: 1 },
    frequency_multiplier: { ...numeric(0.25, 4, 1), step: 0.01 },
    high_cut_hz: { ...numeric(20, 20000, 20000), step: 10 },
    mix: { ...numeric(0, 1, 1), step: 0.01 },
    pitch_tracking: { ...numeric(0, 1, 0), step: 1 },
    tracking_mode: { ...numeric(0, 1, 0), step: 1 },
  },
  "rotary-speaker": {
    rate_hz: { ...numeric(0.1, 10, 6), step: 0.01 },
    tempo_sync: { ...numeric(0, 1, 0), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    beats_per_rotation: { ...numeric(0.125, 8, 1), step: 0.125 },
    speed: { ...numeric(0, 1, 0), step: 1 },
    slow_speed_multiplier: { ...numeric(0.02, 0.5, 0.12), step: 0.005 },
    drive: { ...numeric(0, 1, 0), step: 0.01 },
    hi_depth: { ...numeric(0, 1, 0.75), step: 0.01 },
    high_level: { ...numeric(0, 2, 1), step: 0.01 },
    low_depth: { ...numeric(0, 1, 0.55), step: 0.01 },
    rotor_length: { ...numeric(0, 1, 0.5), step: 0.01 },
    low_rate_multi: { ...numeric(0, 1, 0.72), step: 0.01 },
    low_time_constant_ms: { ...numeric(10, 5000, 800), step: 10 },
    hi_time_constant_ms: { ...numeric(10, 5000, 450), step: 10 },
    low_mic_spacing: { ...numeric(0, 1, 0), step: 0.01 },
    high_mic_spacing: { ...numeric(0, 1, 0), step: 0.01 },
    mic_distance: { ...numeric(0, 1, 0.25), step: 0.01 },
    stereo_spread: { ...numeric(-2, 2, 1), step: 0.01 },
    mix: { ...numeric(0, 1, 1), step: 0.01 },
    level: { ...numeric(0, 2, 1), step: 0.01 },
    balance: { ...numeric(-1, 1, 0), step: 0.01 },
    input_select: { ...numeric(0, 3, 0), step: 1 },
    tone_db: { ...numeric(-12, 12, 0), step: 0.1 },
  },
  "harmonic-resonator": {
    root_frequency_hz: { ...numeric(20, 1000, 110), step: 1 },
    decay_seconds: { ...numeric(0.05, 8, 1.2), step: 0.01 },
    brightness: { ...numeric(0, 1, 0.55), step: 0.01 },
    mix: { ...numeric(0, 1, 0.5), step: 0.01 },
  },
  "bit-crusher": {
    bit_depth: { ...numeric(2, 24, 16), step: 1 },
    sample_rate_divisor: { ...numeric(1, 128, 1), step: 1 },
    mix: { ...numeric(0, 1, 1), step: 0.01 },
  },
  "notch-filter": {
    frequency_hz: { ...numeric(20, 18000, 1000), step: 1 },
    q: { ...numeric(0.5, 12, 4), step: 0.01 },
    mix: { ...numeric(0, 1, 1), step: 0.01 },
  },
  "five-band-parametric-eq": {
    ...Object.fromEntries([100, 350, 1000, 3500, 8000].flatMap((hz, i) => {
      const band = "band_" + (i + 1);
      const outer = i === 0 || i === 4;
      return [
        [band + "_hz", { ...numeric([20, 100, 100, 100, 200][i], [2000, 10000, 10000, 10000, 20000][i], hz), step: 1 }],
        [band + "_db", { ...numeric(-18, 18, 0), step: 0.1 }],
        [band + "_q", { ...numeric(0.25, 10, 0.707), step: 0.001 }],
        [band + "_shape", { ...numeric(0, 7, 0), step: 1 }],
        [band + "_slope", { ...numeric(outer ? 6 : 12, outer ? 36 : 12, 12), step: 6 }],
      ];
    })),
    solo_band: { ...numeric(0, 5, 0), step: 1 },
    ...Object.fromEntries(fiveBandShapes.map((_, i) =>
      [`band_${i + 1}_enabled`, { ...numeric(0, 1, 1), step: 1 }])),
  },
  "bass-graphic-eq": {
    layout: { ...numeric(0, 1, 1), step: 1 },
    ...Object.fromEntries(Array.from({ length: 7 }, (_, i) =>
      [`band_${i + 1}_db`, { ...numeric(-12, 12, 0), step: 0.5 }])),
  },
  wah: {
    position: { ...numeric(0, 1, 0.5), step: 0.01 },
    minimum_hz: { ...numeric(200, 800, 350), step: 10 },
    maximum_hz: { ...numeric(1000, 4000, 2200), step: 25 },
    resonance_q: { ...numeric(0.7, 10, 4), step: 0.1 },
    level_db: { ...numeric(-24, 12, 0), step: 0.5 },
  },
  "high-pass": { cutoff_hz: { ...numeric(20, 21600, 80), step: 1 } },
  "low-pass": { cutoff_hz: { ...numeric(20, 21600, 12000), step: 1 } },
  "auto-swell": {
    threshold_db: { ...numeric(-90, 0, -36), step: 1 },
    attack_ms: { ...numeric(1, 5000, 250), step: 1 },
    release_ms: { ...numeric(1, 5000, 250), step: 1 },
    hysteresis_db: { ...numeric(0, 36, 6), step: 0.5 },
    taper: { ...numeric(0, 6, 6), step: 1 },
    volume: { ...numeric(0, 2, 1), step: 0.01 },
    external_right: { ...numeric(0, 1, 0), step: 1 },
  },
  "noise-gate": {
    threshold_db: { ...numeric(-100, 0, -60), step: 1 },
    attenuation_db: { ...numeric(-96, 0, -72), step: 1 },
    hysteresis_db: { ...numeric(0, 24, 3), step: 0.5 },
    attack_ms: { ...numeric(0, 200, 2), step: 1 },
    hold_ms: { ...numeric(0, 1000, 20), step: 5 },
    release_ms: { ...numeric(0, 1000, 80), step: 5 },
    external_right: { ...numeric(0, 1, 0), step: 1 },
  },
  "pedal-compressor": {
    sensitivity: { ...numeric(0, 1, 0.45), step: 0.01 },
    sustain: { ...numeric(0, 1, 0.45), step: 0.01 },
    attack: { ...numeric(0, 1, 0.25), step: 0.01 },
    level_db: { ...numeric(-12, 12, 0), step: 0.5 },
    external_right: { ...numeric(0, 1, 0), step: 1 },
  },
  "optical-compressor": {
    threshold_db: { ...numeric(-60, 0, -24), step: 0.5 },
    ratio: { ...numeric(1, 20, 3), step: 0.1 },
    knee_db: { ...numeric(0, 18, 6), step: 0.5 },
    attack_ms: { ...numeric(0.1, 200, 10), step: 0.1 },
    release_ms: { ...numeric(5, 2000, 80), step: 1 },
    program_release_ms: { ...numeric(5, 5000, 600), step: 5 },
    rms_window_ms: { ...numeric(1, 100, 10), step: 1 },
    makeup_db: { ...numeric(-12, 18, 0), step: 0.5 },
    external_right: { ...numeric(0, 1, 0), step: 1 },
  },
  "fet-compressor": {
    threshold_db: { ...numeric(-60, 0, -24), step: 0.5 },
    ratio: { ...numeric(1, 20, 8), step: 0.1 },
    knee_db: { ...numeric(0, 18, 2), step: 0.5 },
    attack_ms: { ...numeric(0.1, 200, 0.1), step: 0.1 },
    release_ms: { ...numeric(5, 2000, 50), step: 1 },
    makeup_db: { ...numeric(-12, 18, 0), step: 0.5 },
    external_right: { ...numeric(0, 1, 0), step: 1 },
  },
  tremolo: {
    rate_hz: { ...numeric(0.05, 20, 5), step: 0.05 },
    depth: { ...numeric(0, 1, 0.5), step: 0.01 },
    waveform: { ...numeric(0, 2, 0), step: 1 },
    tempo_sync: { ...numeric(0, 1, 0), step: 1 },
    tempo_bpm: { ...numeric(30, 300, 120), step: 1 },
    division_index: { ...numeric(0, 10, 7), step: 1 },
    lfo_clip_percent: { ...numeric(0, 100, 0), step: 1 },
    duty_cycle_percent: { ...numeric(5, 95, 50), step: 1 },
    ducking_amount: { ...numeric(0, 1, 0), step: 0.01 },
    start_phase_degrees: { ...numeric(0, 360, 0), step: 1 },
    start_phase_on_engage: { ...numeric(0, 1, 0), step: 1 },
    shape_percent: { ...numeric(0, 100, 50), step: 1 },
  },
  phaser: {
    rate_hz: { ...numeric(0.05, 8, 0.5), step: 0.05 },
    tap_division: { ...numeric(-1, 13, -1), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    stereo: { ...numeric(0, 1, 1), step: 1 },
    minimum_hz: { ...numeric(40, 6000, 250), step: 10 },
    maximum_hz: { ...numeric(40, 6000, 1600), step: 10 },
    feedback: { ...numeric(-0.7, 0.7, 0.2), step: 0.01 },
    stages: { ...numeric(4, 12, 4), step: 2 },
    mix: { ...numeric(0, 1, 0.5), step: 0.01 },
    global_mix_enabled: { ...numeric(0, 1, 0), step: 1 },
    global_mix_offset_pp: { ...numeric(-50, 50, 0), step: 1 },
  },
  flanger: {
    mode: { ...numeric(0, 1, 0), step: 1 },
    rate_hz: { ...numeric(0.05, 8, 0.25), step: 0.05 },
    base_delay_ms: { ...numeric(0.5, 10, 2), step: 0.05 },
    depth_ms: { ...numeric(0, 4.5, 1), step: 0.05 },
    feedback: { ...numeric(0, 0.9, 0.35), step: 0.01 },
    feedback_polarity: { ...numeric(0, 1, 0), step: 1 },
    right_channel_phase_degrees: { ...numeric(0, 360, 180), step: 1 },
    mix: { ...numeric(0, 1, 0.35), step: 0.01 },
    tap_division: { ...numeric(-1, 13, -1), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    color: { ...numeric(0, 0.9, 0.35), step: 0.01 },
    global_mix_enabled: { ...numeric(0, 1, 0), step: 1 },
    global_mix_offset: { ...numeric(-0.5, 0.5, 0), step: 0.01 },
    auto_depth: { ...numeric(0, 3, 0), step: 1 },
    lfo_waveform: { ...numeric(0, 5, 0), step: 1 },
    lfo_quantize_steps: { ...numeric(0, 16, 0), step: 1 },
    lfo_high_cut_hz: { ...numeric(1, 50, 50), step: 0.1 },
  },
  chorus: {
    rate_hz: { ...numeric(0.05, 8, 0.8), step: 0.05 },
    minimum_delay_ms: { ...numeric(0.1, 50, 8), step: 0.1 },
    delay_range_ms: { ...numeric(1, 40, 14), step: 0.1 },
    mix: { ...numeric(0, 1, 0.3), step: 0.01 },
    rate_mode: { ...numeric(0, 2, 0), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    voices: { ...numeric(1, 8, 1), step: 1 },
    low_cut_hz: { ...numeric(0, 1200, 0), step: 10 },
    high_cut_hz: { ...numeric(0, 20000, 0), step: 100 },
    stereo_width: { ...numeric(0, 2, 1), step: 0.01 },
    phase_reverse: { ...numeric(0, 3, 0), step: 1 },
    global_mix_enabled: { ...numeric(0, 1, 0), step: 1 },
    global_mix_offset: { ...numeric(-0.5, 0.5, 0), step: 0.01 },
    lfo_phase_degrees: { ...numeric(0, 180, 180), step: 1 },
    right_delay_width_percent: { ...numeric(0, 100, 0), step: 1 },
    lfo1_rate_hz: { ...numeric(0.05, 8, 0.8), step: 0.01 },
  },
  vibrato: {
    rate_hz: { ...numeric(0.1, 10, 5), step: 0.1 },
    depth_ms: { ...numeric(0, 1.5, 0.35), step: 0.01 },
    mix: { ...numeric(0, 1, 1), step: 0.01 },
  },
  "mice-distortion": {
    distortion: { ...numeric(0, 1, 0.35), step: 0.01 },
    filter: { ...numeric(0, 1, 0.25), step: 0.01 },
    volume_db: { ...numeric(-24, 12, 0), step: 0.1 },
    mix: { ...numeric(0, 1, 1), step: 0.01 },
    smoothing_ms: { ...numeric(0, 100, 10), step: 1 },
  },
  "three-stage-distortion": {
    drive: { ...numeric(0, 1, 0.45), step: 0.01 },
    drive_2: { ...numeric(0, 1, 0.45), step: 0.01 },
    bass_db: { ...numeric(-12, 12, 0), step: 0.1 },
    mid_db: { ...numeric(-12, 12, 0), step: 0.1 },
    treble_db: { ...numeric(-12, 12, 0), step: 0.1 },
    bright_1: { ...numeric(0, 1, 0), step: 1 },
    bright_2: { ...numeric(0, 1, 0), step: 1 },
    level_db: { ...numeric(-24, 12, 0), step: 0.1 },
  },
  "manual-thru-zero-flanger": {
    minimum_time_ms: { ...numeric(0.34, 19.99, 0.34), step: 0.01 },
    maximum_time_ms: { ...numeric(0.35, 20, 8), step: 0.01 },
    manual: { ...numeric(0, 10, 6.25), step: 0.01 },
    dry_delay_position: { ...numeric(0, 1, 0.5), step: 0.01 },
    feedback_percent: { ...numeric(-100, 100, 0), step: 1 },
    phase_reverse: { ...numeric(0, 3, 3), step: 1 },
    mix: { ...numeric(0, 1, 0.5), step: 0.01 },
    smoothing_ms: { ...numeric(0, 1000, 10), step: 1 },
    mode: { ...numeric(0, 2, 2), step: 1 },
    lfo_rate_hz: { ...numeric(0.05, 8, 0.25), step: 0.01 },
    lfo_depth: { ...numeric(0, 10, 5), step: 0.1 },
    lfo_waveform: { ...numeric(0, 2, 0), step: 1 },
    lfo_phase_degrees: { ...numeric(0, 360, 180), step: 1 },
    vco_response: { ...numeric(0, 2, 0), step: 1 },
    vco_exponent: { ...numeric(0.25, 4, 1), step: 0.01 },
    lfo_high_cut_hz: { ...numeric(1, 50, 50), step: 0.1 },
    lfo_bypass_reset: { ...numeric(0, 1, 0), step: 1 },
    auto_depth: { ...numeric(0, 3, 0), step: 1 },
    bass_focus_amount: { ...numeric(0, 1, 0), step: 0.01 },
    lfo_quantize_steps: { ...numeric(0, 16, 0), step: 1 },
    tempo_sync: { ...numeric(0, 1, 0), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    tap_division: { ...numeric(0, 13, 4), step: 1 },
    lfo1_sync: { ...numeric(0, 1, 0), step: 1 },
  },
  octobot: {
    direct: { ...numeric(0, 1, 0.65), step: 0.01 },
    down: { ...numeric(0, 1, 0.2), step: 0.01 },
    sizzle: { ...numeric(0, 1, 0.25), step: 0.01 },
  },
  "treble-booster": {
    cutoff_hz: { ...numeric(200, 1800, 500), step: 10 },
    boost_db: { ...numeric(0, 18, 6), step: 0.1 },
    level_db: { ...numeric(-24, 12, 0), step: 0.1 },
    mix: { ...numeric(0, 1, 1), step: 0.01 },
    smoothing_ms: { ...numeric(0, 100, 10), step: 1 },
  },
  "am-ring-mod": {
    rate_hz: { ...numeric(0.1, 2000, 440), step: 0.1 },
    depth: { ...numeric(0, 1, 0.5), step: 0.01 },
    mix: { ...numeric(0, 1, 1), step: 0.01 },
    level_db: { ...numeric(-24, 12, 0), step: 0.1 },
  },
  "tape-echo": {
    time_mode: { ...numeric(0, 1, 0), step: 1 },
    time_ms: { ...numeric(1, 2000, 350), step: 1 },
    tempo_bpm: { ...numeric(20, 300, 120), step: 1 },
    tap_division: { ...numeric(0, 13, 4), step: 1 },
    feedback: { ...numeric(0, 0.95, 0.35), step: 0.01 },
    mix: { ...numeric(0, 1, 0.25), step: 0.01 },
    record_level: { ...numeric(0, 1, 0.25), step: 0.01 },
    tape_bias: { ...numeric(0, 1, 0.35), step: 0.01 },
    tape_noise: { ...numeric(0, 1, 0), step: 0.01 },
    wow_flutter: { ...numeric(0, 1, 0.15), step: 0.01 },
    spillover: { ...numeric(0, 1, 0), step: 1 },
    independent_stereo_times: { ...numeric(0, 1, 0), step: 1 },
    left_time_ms: { ...numeric(1, 2000, 350), step: 1 },
    right_time_ms: { ...numeric(1, 2000, 350), step: 1 },
    left_tap_division: { ...numeric(0, 13, 4), step: 1 },
    right_tap_division: { ...numeric(0, 13, 4), step: 1 },
  },
  "octave-fuzz": {
    boost: { ...numeric(0, 1, 0.55), step: 0.01 },
    volume: { ...numeric(0, 2, 0.75), step: 0.01 },
    octave_switch: { ...numeric(0, 1, 1), step: 1 },
  },
  "stereo-crossover": {
    frequency_hz: { ...numeric(20, 2000, 500), step: 1 },
    frequency_multiplier: { ...numeric(0, 1, 0), step: 1 },
    low_level_left_db: { ...numeric(-60, 12, 0), step: 0.1 },
    low_level_right_db: { ...numeric(-60, 12, 0), step: 0.1 },
    high_level_left_db: { ...numeric(-60, 12, 0), step: 0.1 },
    high_level_right_db: { ...numeric(-60, 12, 0), step: 0.1 },
    low_pan_left: { ...numeric(-1, 1, -1), step: 0.01 },
    high_pan_left: { ...numeric(-1, 1, -1), step: 0.01 },
    low_pan_right: { ...numeric(-1, 1, 1), step: 0.01 },
    high_pan_right: { ...numeric(-1, 1, 1), step: 0.01 },
    level_db: { ...numeric(-60, 12, 0), step: 0.1 },
    balance: { ...numeric(-1, 1, 0), step: 0.01 },
  },
  "asheville-pattrn": {
    bank: { ...numeric(0, 1, 0), step: 1 },
    pattern: { ...numeric(0, 7, 0), step: 1 },
    ...Object.fromEntries(Array.from({ length: 8 }, (_, index) => [
      `band_${index + 1}_level`, { ...numeric(0, 1, 1), step: 0.01 },
    ])),
    drive_db: { ...numeric(0, 18, 0), step: 0.1 },
    output_db: { ...numeric(-24, 12, 0), step: 0.1 },
    mix: { ...numeric(0, 1, 0.5), step: 0.01 },
    rate_hz: { ...numeric(0.05, 10, 0.75), step: 0.05 },
    resonance_q: { ...numeric(0.5, 12, 3), step: 0.01 },
    envelope_shape: { ...numeric(0, 1, 0.5), step: 0.01 },
    smoothing_ms: { ...numeric(0, 1000, 10), step: 1 },
  },
  "rock-box-distortion": {
    drive: { ...numeric(0, 1, 0.5), step: 0.01 },
    tone: { ...numeric(0, 1, 0.5), step: 0.01 },
    level_db: { ...numeric(-24, 12, 0), step: 0.1 },
    smoothing_ms: { ...numeric(0, 1000, 10), step: 1 },
  },
  "rock-box-boost": {
    boost_db: { ...numeric(0, 24, 0), step: 0.1 },
    level_db: { ...numeric(-24, 12, 0), step: 0.1 },
    smoothing_ms: { ...numeric(0, 1000, 10), step: 1 },
  },
  "stereo-panner": {
    rate_hz: { ...numeric(0.05, 20, 0.5), step: 0.05 },
    width_percent: { ...numeric(0, 200, 100), step: 1 },
    waveform: { ...numeric(0, 10, 0), step: 1 },
    tempo_sync: { ...numeric(0, 1, 0), step: 1 },
    tempo_bpm: { ...numeric(30, 300, 120), step: 1 },
    division: { ...numeric(1, 15, 5), step: 1 },
    duty_cycle_percent: { ...numeric(0, 100, 50), step: 1 },
    shape_percent: { ...numeric(0, 100, 50), step: 1 },
    phase_degrees: { ...numeric(0, 360, 180), step: 1 },
    pan_center_percent: { ...numeric(-100, 100, 0), step: 1 },
    ducking_percent: { ...numeric(0, 100, 0), step: 1 },
    level_db: { ...numeric(-24, 12, 0), step: 0.1 },
    balance_percent: { ...numeric(-100, 100, 0), step: 1 },
    smoothing_ms: { ...numeric(0, 1000, 10), step: 1 },
  },
  "transparent-overdrive": {
    drive: numeric(0, 0.5, 0.15), level_db: numeric(-24, 12, -3), mix: numeric(0, 1, 0.35),
  },
  "mid-focused-overdrive": {
    drive: numeric(0, 0.5, 0.18), mid_boost_db: numeric(0, 12, 6),
    level_db: numeric(-24, 12, -4), mix: numeric(0, 1, 0.4),
  },
  "high-gain-distortion": {
    drive: numeric(0, 1, 0.75), pre_low_cut_hz: numeric(20, 1000, 100),
    pre_high_cut_hz: numeric(1000, 18000, 9000), post_tone_hz: numeric(500, 18000, 5200),
    level_db: numeric(-24, 12, -9), mix: numeric(0, 1, 1),
  },
  "round-fuzz": {
    fuzz: numeric(0, 1, 0.55), level_db: numeric(-24, 12, -6), mix: numeric(0, 1, 0.85),
  },
  "soft-drive": { drive: numeric(1, 20, 3) },
  "three-band-parametric-eq": Object.fromEntries([120, 800, 5000].flatMap((hz, i) => [
    [`band_${i + 1}_hz`, { ...numeric(20, 20000, hz), step: 1 }],
    [`band_${i + 1}_db`, { ...numeric(-18, 18, 0), step: 0.1 }],
    [`band_${i + 1}_q`, { ...numeric(0.25, 10, 0.707), step: 0.001 }],
  ])),
});

export function validNumericStage(id, values) {
  if (!Object.hasOwn(NUMERIC_SCHEMAS, id) || !values ||
      typeof values !== "object" || Array.isArray(values)) return false;
  const schema = NUMERIC_SCHEMAS[id];
  if (id === "rhythm-tap-delay" && values.quantize) {
    for (let i = 1; i <= 10; i++) if (values["interval_" + i] > 16) return false;
  }
  if (id === "stereo-panner") {
    for (const [key, spec] of Object.entries(schema)) {
      const ticks = (values[key] - spec.minimum) / spec.step;
      if (!Number.isFinite(values[key]) ||
          Math.abs(ticks - Math.round(ticks)) >= 1e-6) return false;
    }
  }
  if (["poly-pitch", "poly-sustain", "step-filter-delay", "volume-pan", "stereo-filter", "step-tremolo", "deluxe-looper", "chromatic-pitch-delay", "phaser", "tremolo", "wah", "vibe", "multi-delay", "porta-preamp", "pitch-sequence", "rhythm-tap-delay", "plex-delay", "celestial-reverb", "dual-engine-distortion", "de-esser", "megatap-delay", "auto-pan", "ten-tap-delay", "shuffling-looper", "auto-swell-delay", "harmonic-tremolo", "resonant-delay", "enhancer", "phrase-looper", "convolution-reverb", "shimmer-reverb", "feedback-generator", "pitch-feedback-delay", "grain-delay", "note-generator", "pitch-arpeggiator", "diatonic-harmonizer", "four-band-resonator", "triple-double-chorus", "dimension-chorus", "formant-filter", "sweep-delay", "filtered-delay", "modulated-delay", "ducking-delay", "reverse-delay", "step-filter", "rhythmic-slicer", "ring-mod", "rotary-speaker", "harmonic-resonator", "bit-crusher", "notch-filter", "five-band-parametric-eq", "bass-graphic-eq", "high-pass", "low-pass", "auto-swell", "noise-gate", "pedal-compressor", "optical-compressor", "fet-compressor", "three-stage-distortion", "manual-thru-zero-flanger", "octobot", "tape-echo", "octave-fuzz", "stereo-crossover", "asheville-pattrn", "rock-box-distortion", "rock-box-boost"].includes(id)) {
    for (const [key, spec] of Object.entries(schema)) {
      if (!Number.isFinite(values[key])) return false;
      const ticks = (values[key] - spec.minimum) / spec.step;
      if (Math.abs(ticks - Math.round(ticks)) >= 1e-6) return false;
    }
    if (id === "multi-delay" && values.topology < 3 &&
        values.diffusor_master_feedback > 90) return false;
    if (id === "diatonic-harmonizer") {
      let previous = -1;
      for (let i = 1; i <= 8; i++) {
        const note = values["note_" + i];
        if (i <= values.note_count ? note <= previous : note !== 0) return false;
        previous = note;
      }
    }
    if (id === "shuffling-looper" &&
        [values.low_cut_hz, values.high_cut_hz].some(hz => hz > 0 && hz < 20)) return false;
    if (id === "deluxe-looper" &&
        [values.low_cut_hz, values.high_cut_hz].some(hz => hz > 0 && hz < 20)) return false;
    if (id === "megatap-delay" && values.feedback_tap > values.tap_count) return false;
    if (id === "ducking-delay" && values.low_cut_hz === 10) return false;
    if (id === "reverse-delay") {
      const beats = [4, 3, 2, 1.5, 1, 2 / 3, 0.75, 0.5, 1 / 3, 0.375, 0.25, 1 / 6];
      const ms = values.time_mode ? 60000 * beats[values.division] / values.tempo_bpm : values.time_ms;
      if (values.crossfade_ms * 2 > ms) return false;
    }
    if (id === "step-filter" && values.minimum_cutoff_hz > values.maximum_cutoff_hz) return false;
    if (id === "step-filter-delay" && values.minimum_cutoff_hz > values.maximum_cutoff_hz) return false;
    if (id === "stereo-filter") {
      const envelopeSweep = [15, 16, 18, 19].includes(values.type);
      const comb = values.type === 9 || values.type === 10;
      const ladder = values.type === 17 || values.type === 18;
      const divisions = [4, 2, 1, 0.5, 0.25, 0.125, 0.0625];
      if ((envelopeSweep &&
          (values.frequency_hz < 100 || values.frequency_hz > 10000 ||
           values.mod_frequency_hz < 100 || values.mod_frequency_hz > 10000)) ||
          (comb && (values.delay_time_ms < 0 || values.delay_time_ms > 40)) ||
          (!comb && values.delay_time_ms < 0.1) ||
          (values.lfo_quantize_steps !== 0 && values.lfo_quantize_steps < 2) ||
          !divisions.includes(values.tempo_division) ||
          (values.mode === 3 && values.type !== 19) ||
          (ladder && values.mode === 2)) return false;
    }
    if (id === "phaser" && values.minimum_hz > values.maximum_hz) return false;
    if (id === "five-band-parametric-eq" && !fiveBandShapes.every((choices, i) =>
        choices.includes(values[`band_${i + 1}_shape`]))) return false;
    if (id === "poly-pitch" && values.mode === 2 &&
        (values.pitch_semitones < -12 || values.pitch_semitones > 0 ||
         !Number.isInteger(values.pitch_semitones) || values.mix !== 1)) return false;
    if (id === "manual-thru-zero-flanger" &&
        (values.maximum_time_ms < values.minimum_time_ms + 0.01 - 1e-9 ||
         values.lfo_quantize_steps === 1 ||
         (values.tempo_sync === 1 && values.lfo1_sync === 1))) return false;
  }
  if (id === "flanger" && (![values.mode, values.feedback_polarity, values.tap_division,
      values.global_mix_enabled, values.auto_depth, values.lfo_waveform,
      values.lfo_quantize_steps].every(Number.isInteger) || values.lfo_quantize_steps === 1 ||
      values.depth_ms > values.base_delay_ms - 0.25 + 1e-9 ||
      values.depth_ms + values.base_delay_ms > 12 + 1e-9)) return false;
  if (id === "chorus" && ![values.rate_mode, values.voices, values.phase_reverse,
      values.global_mix_enabled].every(Number.isInteger)) return false;
  return Object.keys(values).length === Object.keys(schema).length &&
    Object.entries(values).every(([key, value]) => Object.hasOwn(schema, key) &&
      Number.isFinite(value) && value >= schema[key].minimum && value <= schema[key].maximum) &&
    (id !== "high-gain-distortion" || values.pre_high_cut_hz >= 1.5 * values.pre_low_cut_hz);
}

export function checkNumericStage(stage, overrides = []) {
  if (!Object.hasOwn(NUMERIC_SCHEMAS, stage.effect_id)) return;
  const values = Object.fromEntries([...stage.parameters, ...overrides].map(p => [p.id, p.value]));
  if (stage.effect_version !== 1 || !validNumericStage(stage.effect_id, values))
    throw new Error("Invalid numeric preset settings for " + stage.effect_id);
}

export function plexDelaySettings(v) {
  const pitchMode = ["delay", "detune", "shift"][v.pitch_mode];
  return {
    pitchMode,
    pitchShiftEnabled: v.pitch_mode !== 0,
    pitchGranuleLengthMs: v.pitch_granule_length_ms,
    bypassMode: v.bypass_mode,
    activeLines: v.active_lines,
    inputSelect: v.input_select,
    tempoBpm: v.tempo_bpm,
    masterTime: v.master_time,
    masterLevel: v.master_level_percent / 100,
    masterPan: v.master_pan_percent / 100,
    decaySeconds: v.decay_seconds,
    diffusion: v.diffusion_percent / 100,
    inputDiffusionMix: v.input_diffusion_mix_percent / 100,
    inputDiffusionTimeMs: v.input_diffusion_time_ms,
    lowCutHz: v.low_cut_hz,
    highCutHz: v.high_cut_hz,
    preDelayMs: v.pre_delay_ms,
    stackMode: v.stack_mode,
    masterPitch: v.master_pitch_percent / 100,
    masterDetune: v.master_detune_percent / 100,
    pitchDirection: v.pitch_direction,
    inputGainDb: v.input_gain_db,
    mix: v.mix_percent / 100,
    globalMixEnabled: Boolean(v.global_mix_enabled),
    globalMixOffsetPercentagePoints: v.global_mix_offset_pp,
    killDry: Boolean(v.kill_dry),
    levelDb: v.level_db,
    balance: v.balance_percent / 100,
    wetFilterType: v.wet_filter_type,
    wetFilterFrequencyHz: v.wet_filter_frequency_hz,
    wetFilterQ: v.wet_filter_q,
    wetFilterGainDb: v.wet_filter_gain_db,
    filterLfoEnabled: Boolean(v.filter_lfo_enabled),
    filterLfoType: v.filter_lfo_type,
    filterLfoRateHz: v.filter_lfo_rate_hz,
    filterModFrequencyHz: v.filter_mod_frequency_hz,
    delayLfoEnabled: Boolean(v.delay_lfo_enabled),
    delayLfoRateHz: v.delay_lfo_rate_hz,
    delayLfoDepthMs: v.delay_lfo_depth_ms,
    delayLfoTempoSync: Boolean(v.delay_lfo_tempo_sync),
    delayLfoDivision: v.delay_lfo_division,
    envelopeEnabled: Boolean(v.envelope_enabled),
    envelopeThresholdDb: v.envelope_threshold_db,
    envelopeAttackMs: v.envelope_attack_ms,
    envelopeReleaseMs: v.envelope_release_ms,
    duckerAttenuationDb: v.ducker_attenuation_db,
    duckerThresholdDb: v.ducker_threshold_db,
    duckerReleaseMs: v.ducker_release_ms,
    stereoSpread: v.stereo_spread_percent / 100,
    lines: Array.from({ length: 8 }, (_, i) => {
      const n = i + 1;
      return {
        timeMs: v[`line_${n}_time_ms`],
        timeMode: v[`line_${n}_time_mode`],
        division: v[`line_${n}_division`],
        level: v[`line_${n}_level_percent`] / 100,
        pan: v[`line_${n}_pan_percent`] / 100,
        pitchShiftSemitones: pitchMode === "detune" ? 0 : v[`line_${n}_pitch_shift_semitones`],
        pitchDetuneCents: v[`line_${n}_pitch_detune_cents`],
      };
    }),
  };
}

export function plexDelayPresetParameters(p) {
  const values = {
    pitch_mode: ["delay", "detune", "shift"].indexOf(p.pitchMode),
    bypass_mode: p.bypassMode,
    pitch_granule_length_ms: p.pitchGranuleLengthMs,
    active_lines: p.activeLines,
    input_select: p.inputSelect,
    tempo_bpm: p.tempoBpm,
    master_time: p.masterTime,
    master_level_percent: Math.round(p.masterLevel * 100),
    master_pan_percent: Math.round(p.masterPan * 100),
    decay_seconds: p.decaySeconds,
    diffusion_percent: Math.round(p.diffusion * 100),
    input_diffusion_mix_percent: Math.round(p.inputDiffusionMix * 100),
    input_diffusion_time_ms: p.inputDiffusionTimeMs,
    low_cut_hz: p.lowCutHz,
    high_cut_hz: p.highCutHz,
    pre_delay_ms: p.preDelayMs,
    stack_mode: p.stackMode,
    master_pitch_percent: Math.round(p.masterPitch * 100),
    master_detune_percent: Math.round(p.masterDetune * 100),
    pitch_direction: p.pitchDirection,
    input_gain_db: p.inputGainDb,
    mix_percent: Math.round(p.mix * 100),
    global_mix_enabled: Number(p.globalMixEnabled),
    global_mix_offset_pp: p.globalMixOffsetPercentagePoints,
    kill_dry: Number(p.killDry),
    level_db: p.levelDb,
    balance_percent: Math.round(p.balance * 100),
    wet_filter_type: p.wetFilterType,
    wet_filter_frequency_hz: p.wetFilterFrequencyHz,
    wet_filter_q: p.wetFilterQ,
    wet_filter_gain_db: p.wetFilterGainDb,
    filter_lfo_enabled: Number(p.filterLfoEnabled),
    filter_lfo_type: p.filterLfoType,
    filter_lfo_rate_hz: p.filterLfoRateHz,
    filter_mod_frequency_hz: p.filterModFrequencyHz,
    delay_lfo_enabled: Number(p.delayLfoEnabled),
    delay_lfo_rate_hz: p.delayLfoRateHz,
    delay_lfo_depth_ms: p.delayLfoDepthMs,
    delay_lfo_tempo_sync: Number(p.delayLfoTempoSync),
    delay_lfo_division: p.delayLfoDivision,
    envelope_enabled: Number(p.envelopeEnabled),
    envelope_threshold_db: p.envelopeThresholdDb,
    envelope_attack_ms: p.envelopeAttackMs,
    envelope_release_ms: p.envelopeReleaseMs,
    ducker_attenuation_db: p.duckerAttenuationDb,
    ducker_threshold_db: p.duckerThresholdDb,
    ducker_release_ms: p.duckerReleaseMs,
    stereo_spread_percent: Math.round(p.stereoSpread * 100),
  };
  for (let i = 0; i < 8; i++) {
    const n = i + 1;
    const line = p.lines[i];
    Object.assign(values, {
      [`line_${n}_time_ms`]: line.timeMs,
      [`line_${n}_time_mode`]: line.timeMode,
      [`line_${n}_division`]: line.division,
      [`line_${n}_level_percent`]: Math.round(line.level * 100),
      [`line_${n}_pan_percent`]: Math.round(line.pan * 100),
      [`line_${n}_pitch_shift_semitones`]: line.pitchShiftSemitones,
      [`line_${n}_pitch_detune_cents`]: line.pitchDetuneCents,
    });
  }
  return values;
}

// Stable preset order, from sixteenth triplet to whole note.
export const TREMOLO_BEATS = Object.freeze([
  0.166667, 0.25, 0.333333, 0.375, 0.5, 0.666667, 0.75, 1, 1.5, 2, 4,
]);

// A bypassed Formant Filter still processes Mute. A rig without this stage
// must restore Thru in both the editor and the worklet.
// Resonator also processes Mute while bypassed.
const rhythmDefaults = Object.freeze(Object.values(NUMERIC_SCHEMAS["rhythm-tap-delay"]).map(p => p.defaultValue));
const fourBandDefaults = Object.freeze(Object.values(NUMERIC_SCHEMAS["four-band-resonator"]).map(p => p.defaultValue));
const formantDefaults = Object.freeze(Object.values(NUMERIC_SCHEMAS["formant-filter"]).map(p => p.defaultValue));

// Both live editing and preset recall use this conversion to the WASM setter units.
export function multiDelaySettings(v) {
  const lines = [1, 2, 3, 4].map(i => ({
    timeMs: v[`line${i}_time_ms`],
    timeMode: v[`line${i}_time_mode`],
    division: v[`line${i}_division`],
    feedback: v[`line${i}_feedback`] / 100,
    crossFeedback: v[`line${i}_cross_feedback`] / 100,
    level: v[`line${i}_level`] / 100,
    pan: v[`line${i}_pan`] / 100,
    chorusRateHz: v[`line${i}_chorus_rate_hz`],
    chorusDepthMs: v[`line${i}_chorus_depth_ms`],
    bandpassFrequencyHz: v[`line${i}_bandpass_frequency_hz`],
    bandpassQ: v[`line${i}_bandpass_q`],
    combTimeMs: v[`line${i}_comb_time_ms`],
    combFeedback: v[`line${i}_comb_feedback`] / 100,
  }));
  const timeLfo = [1, 2].map(i => ({
    waveform: v[`lfo${i}_waveform`],
    phaseDegrees: v[`lfo${i}_phase_degrees`],
    rateHz: v[`lfo${i}_rate_hz`],
    tempoSync: v[`lfo${i}_rate_mode`],
    division: v[`lfo${i}_division`],
    depthMs: v[`lfo${i}_depth_ms`],
  }));
  const ringMod = {
    frequenciesHz: [1, 2, 3, 4].map(i =>
      v[`line${i}_ring_mod_frequency_hz`]),
    mixes: [1, 2, 3, 4].map(i =>
      v[`line${i}_ring_mod_mix`] / 100),
    masterFrequencyScale: v.ring_mod_master_frequency,
    masterMix: v.ring_mod_master_mix / 100,
  };
  const chorus = {
    masterRateScale: v.chorus_master_rate,
    masterDepthScale: v.chorus_master_depth,
  };
  const filterLfo = {
    waveform: v.band_lfo_waveform,
    phaseDegrees: v.band_lfo_phase_degrees,
    rateHz: v.band_lfo_rate_hz,
    tempoSync: v.band_lfo_rate_mode,
    division: v.band_lfo_division,
    depthOctaves: v.band_lfo_depth_octaves,
  };
  const bandpass = {
    frequenciesHz: [1, 2, 3, 4].map(i =>
      v[`line${i}_bandpass_frequency_hz`]),
    q: [1, 2, 3, 4].map(i => v[`line${i}_bandpass_q`]),
    masterFrequencyScale: v.bandpass_master_frequency,
    masterQScale: v.bandpass_master_q,
    lfo: filterLfo,
  };
  const comb = {
    type: v.comb_type,
    timesMs: [1, 2, 3, 4].map(i =>
      v[`line${i}_comb_time_ms`]),
    feedbacks: [1, 2, 3, 4].map(i =>
      v[`line${i}_comb_feedback`] / 100),
    masterTimeScale: v.comb_master_time,
    masterDepth: v.comb_master_depth / 100,
  };
  const ducker = {
    thresholdDb: v.ducker_threshold,
    attenuationDb: v.ducker_attenuation,
    releaseMs: v.ducker_release,
  };
  const diffusorOutput = {
    frequenciesHz: [
      v.diffusor_frequency_left,
      v.diffusor_frequency_right,
    ],
    q: [
      v.diffusor_q_left,
      v.diffusor_q_right,
    ],
    masterFrequencyScale: v.diffusor_master_frequency,
    masterQScale: v.diffusor_master_q,
    stereoSpread: v.diffusor_stereo_spread / 100,
    lfo: {
      waveform: v.diff_lfo_waveform,
      phaseDegrees: v.diff_lfo_phase_degrees,
      rateHz: v.diff_lfo_rate_hz,
      tempoSync: v.diff_lfo_rate_mode,
      division: v.diff_lfo_division,
      depthOctaves: v.diff_lfo_depth_octaves,
    },
    envelope: {
      enabled: Boolean(v.diffusor_swell_enabled),
      thresholdDb: v.diffusor_swell_threshold,
      attackMs: v.diffusor_swell_attack,
      releaseMs: v.diffusor_swell_release,
    },
  };
  return {
    lines,
    timeLfo,
    ringMod,
    chorus,
    bandpass,
    comb,
    ducker,
    diffusorOutput,
    topology: v.topology,
    inputSelect: v.input_select,
    tempoBpm: v.tempo,
    lowCutHz: v.low_cut,
    highCutHz: v.high_cut,
    lowCutSlopeDbPerOctave: v.low_cut_slope,
    highCutSlopeDbPerOctave: v.high_cut_slope,
    inputGainDb: v.input_gain,
    mix: v.mix / 100,
    killDry: Boolean(v.kill_dry_enabled),
    globalMixEnabled: Boolean(v.global_mix_enabled),
    globalMixOffset: v.global_mix_offset / 100,
    levelDb: v.level,
    echoDrive: {
      enabled: Boolean(v.echo_drive_enabled),
      driveDb: v.echo_drive_db,
    },
    seriesFeedback: v.series_feedback / 100,
    seriesFeedbackSend: v.series_send,
    seriesFeedbackReturn: v.series_return,
    masterTime: v.diffusor_master_time / 100,
    masterFeedback: v.diffusor_master_feedback / 100,
    motorSpeed: v.motor_speed,
  };
}

export function numericStageControls(parameters) {
  const controls = { formantFilter: formantDefaults, fourBandResonator: fourBandDefaults, rhythmTapDelay: rhythmDefaults };
  for (const [id, key] of Object.entries(NUMERIC_KEYS)) {
    if (parameters[id]) controls[key] = id === "plex-delay"
      ? plexDelaySettings(parameters[id])
      : Object.keys(NUMERIC_SCHEMAS[id]).map(k => parameters[id][k]);
    if (id === "diatonic-harmonizer" && parameters[id])
      controls.diatonicHarmonizerCustomScale = controls[key].splice(9);
    if (id === "harmonic-tremolo" && parameters[id])
      controls[key][6] = 2 ** (parameters[id].division_index - 4);
    if (id === "tremolo" && parameters[id]) controls[key][5] = TREMOLO_BEATS[parameters[id].division_index];
  }
  return controls;
}

const PRESET_STAGE_INDEX_SET = new Set(
  Object.values(BROWSER_PRESET_EFFECT_INDEX),
);

// The pitch tracker reads the signal after the gate. Moving a stage
// across that tap changes tracking even when its own settings are unchanged.
export function presetPass(index) {
  if (index < 4) return 0;
  if (index === 4) return 1;
  return index < 96 ? 2 : 3;
}

export function buildPresetProcessOrder(
  stageOrder,
  effectCount = 168,
  pipelineCount = 96,
  generatorIndex = 108,
) {
  if (!Array.isArray(stageOrder) || stageOrder.length > PRESET_STAGE_LIMIT ||
      !Number.isSafeInteger(effectCount) || effectCount < pipelineCount ||
      !Number.isSafeInteger(pipelineCount) || pipelineCount < 1 ||
      !Number.isSafeInteger(generatorIndex) || generatorIndex < 0) {
    return null;
  }

  const seen = new Set();
  const pipelineStages = [];
  const extraStages = [];
  let extraStageSeen = false;
  for (const index of stageOrder) {
    if (!Number.isSafeInteger(index) || index < 0 || index >= effectCount ||
        index === generatorIndex || !PRESET_STAGE_INDEX_SET.has(index) ||
        seen.has(index)) {
      return null;
    }
    seen.add(index);
    if (index < pipelineCount) {
      if (extraStageSeen || (pipelineStages.length &&
          presetPass(index) < presetPass(pipelineStages.at(-1)))) return null;
      pipelineStages.push(index);
    } else {
      extraStageSeen = true;
      extraStages.push(index);
    }
  }

  const pipelineOrder = new Uint16Array(pipelineCount);
  for (let index = 0; index < pipelineCount; index += 1) {
    pipelineOrder[index] = index;
  }
  const extraCount = effectCount - pipelineCount -
    (generatorIndex >= pipelineCount && generatorIndex < effectCount ? 1 : 0);
  const extraOrder = new Uint16Array(extraCount);
  let extraPosition = 0;
  for (let index = pipelineCount; index < effectCount; index += 1) {
    if (index !== generatorIndex) extraOrder[extraPosition++] = index;
  }
  const reorderSlots = (baseOrder, requestedOrder) => {
    const requestedSet = new Set(requestedOrder);
    const slots = [];
    for (let index = 0; index < baseOrder.length; index += 1) {
      if (requestedSet.has(baseOrder[index])) slots.push(index);
    }
    if (slots.length !== requestedOrder.length) return null;
    const result = baseOrder.slice();
    for (let index = 0; index < slots.length; index += 1) {
      result[slots[index]] = requestedOrder[index];
    }
    return result;
  };
  const orderedPipeline = reorderSlots(pipelineOrder, pipelineStages);
  const orderedExtras = reorderSlots(extraOrder, extraStages);
  if (orderedPipeline === null || orderedExtras === null) return null;
  return {
    pipelineOrder: orderedPipeline,
    extraOrder: orderedExtras,
    stageOrder: Uint16Array.from(stageOrder),
  };
}

// Match the Worklet's generator pre-pass and dedicated output calls.
// 94 and 95 are placeholders during the regular pipeline pass.
export function activeRigSignalOrder(stageOrder) {
  const { pipelineOrder, extraOrder } = buildPresetProcessOrder(stageOrder);
  return [108, ...pipelineOrder.filter(index => index !== 94 && index !== 95),
    ...extraOrder, 94, 95];
}

// Input trim feeds the dry path. The gate at 4 feeds the pre-pedal pitch
// engine. Never cross these anchors or the Worklet's two processing passes.
function moveGroup(id) {
  if (id >= 1 && id <= 3) return 1;
  if (id >= 5 && id < 94) return 2;
  if (id >= 96 && id < 168 && id !== 108) return 3;
  return 0;
}

export function canMoveRigBlock(from, to) {
  return from !== to && moveGroup(from) !== 0 && moveGroup(from) === moveGroup(to);
}

export function moveRigBlock(order, from, to, enabled) {
  if (!canMoveRigBlock(from, to) || !enabled[from] || !enabled[to]) return null;
  const a = order.indexOf(from);
  const b = order.indexOf(to);
  if (a < 0 || b < 0) return null;
  // Rotate only active slots. Bypassed blocks keep their original positions.
  const next = order.slice();
  const step = Math.sign(b - a);
  let slot = a;
  for (let i = a + step; i !== b + step; i += step) {
    if (!enabled[order[i]]) continue;
    next[slot] = order[i];
    slot = i;
  }
  next[b] = from;
  return next;
}

export function rigProcessOrder(order) {
  const base = activeRigSignalOrder([]);
  if (!Array.isArray(order) || order.length !== base.length ||
      new Set(order).size !== base.length ||
      !base.every((id, i) => id === order[i] || (Number.isInteger(order[i]) &&
        moveGroup(id) && moveGroup(id) === moveGroup(order[i])))) return null;
  return {
    pipelineOrder: Uint16Array.from([...order.slice(1, 95), 94, 95]),
    extraOrder: Uint16Array.from(order.slice(95, -2)),
  };
}

export function canApplyPresetProcessOrder(current, requested, active) {
  if (!current || !requested ||
      !ArrayBuffer.isView(current.pipelineOrder) ||
      !ArrayBuffer.isView(current.extraOrder) ||
      !ArrayBuffer.isView(requested.pipelineOrder) ||
      !ArrayBuffer.isView(requested.extraOrder)) {
    return false;
  }
  if (!active) return true;
  return current.pipelineOrder.length === requested.pipelineOrder.length &&
    current.extraOrder.length === requested.extraOrder.length &&
    current.pipelineOrder.every((index, position) =>
      index === requested.pipelineOrder[position]) &&
    current.extraOrder.every((index, position) =>
      index === requested.extraOrder[position]);
}
