#!/usr/bin/env python3
"""Safely publish the reviewed DSP checkpoint to upstream main."""

from __future__ import annotations

import argparse
import difflib
from difflib import unified_diff
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CHECKPOINT = "all"
MUFF_FUZZ_BASE_COMMIT = "c3583c0076b75b7227c546b04f1508729f7edc8e"
MUFF_FUZZ_NAME = "Fender Tone Master Pro Big Green / Big Horn Fuzz control roles"
MUFF_FUZZ_PREDECESSOR = "Fractal FM9-family Plex Verb role coverage"
GLOOPER_BASE_COMMIT = "09157f8db4ef13865ef23dc09c9dce383a9494d1"
GLOOPER_NAME = "Fender Tone Master Pro Glooper qualitative behavior and project coverage"
GLOOPER_PREDECESSOR = MUFF_FUZZ_NAME
MUFF_FUZZ_BAD_BRACE_MARKER = (
    '"name": "Fractal FM9-family Tremolo Start Phase project-authored engage reset"'
)
MUFF_FUZZ_MISSING_OBJECT_MARKER = (
    '"name": "Fender Tone Master Pro Vibratone project-authored Modulation implementation",'
)
MUFF_FUZZ_OPEN_PLEX_REMAINING_MARKER = (
    '"Android/Linux/Windows target-device timing"'
)
CHECKPOINT_PATHS = (
    ".gitignore",
    "ARCHITECTURE.md",
    "AUDIO_COMPATIBILITY.md",
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "GOAL.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "Makefile",
    "PRESET_FORMAT.md",
    "README.md",
    "RESEARCH.md",
    "THIRD_PARTY_NOTICES.md",
    "apps/offline_render.cpp",
    "cmake/toolchains/mingw-w64.cmake",
    "include/tabletfx/effect.hpp",
    "include/tabletfx/channel_conversion.hpp",
    "include/tabletfx/parallel_mixer.hpp",
    "include/tabletfx/level_meter.hpp",
    "include/tabletfx/signal_controls.hpp",
    "include/tabletfx/tuner.hpp",
    "tests/test_gain.cpp",
    "tests/test_channel_conversion.cpp",
    "tests/test_parallel_mixer.cpp",
    "tests/test_peak_limiter.cpp",
    "tests/test_tremolo.cpp",
    "tests/test_volume_pedal.cpp",
    "tests/test_wah.cpp",
    "tests/test_noise_gate.cpp",
    "tests/test_clean_boost.cpp",
    "tests/test_mid_overdrive.cpp",
    "tests/test_high_gain_distortion.cpp",
    "tests/test_round_fuzz.cpp",
    "tests/test_delay.cpp",
    "tests/test_chorus.cpp",
    "tests/test_envelope_wah.cpp",
    "include/tabletfx/effects/filters.hpp",
    "include/tabletfx/effects/hall_reverb.hpp",
    "include/tabletfx/effects/plate_reverb.hpp",
    "include/tabletfx/effects/spring_reverb.hpp",
    "include/tabletfx/effects/mid_overdrive.hpp",
    "include/tabletfx/effects/high_gain_distortion.hpp",
    "include/tabletfx/effects/round_fuzz.hpp",
    "include/tabletfx/effects/clean_boost.hpp",
    "include/tabletfx/effects/chorus.hpp",
    "include/tabletfx/effects/envelope_wah.hpp",
    "include/tabletfx/effects/pedal_compressor.hpp",
    "include/tabletfx/audio/wasapi_backend.hpp",
    "include/tabletfx/effects/compressor.hpp",
    "include/tabletfx/effects/three_band_eq.hpp",
    "include/tabletfx/effects/peak_limiter.hpp",
    "include/tabletfx/effects/tremolo.hpp",
    "include/tabletfx/effects/volume_pedal.hpp",
    "include/tabletfx/effects/wah.hpp",
    "include/tabletfx/effects/poly_pitch_shifter.hpp",
    "include/tabletfx/wav.hpp",
    "scripts/audio_fixtures.py",
    "scripts/audio_regression.py",
    "scripts/bootstrap_docs.py",
    "scripts/check_repo_diff.py",
    "scripts/doctor.py",
    "scripts/publish_checkpoint.py",
    "scripts/repo_status.py",
    "scripts/web.py",
    "scripts/test_audio_fixtures.py",
    "scripts/test_offline_cli.py",
    "scripts/audio_regression.py",
    "scripts/validate_docs.py",
    "src/effects/poly_pitch_shifter.cpp",
    "src/effects/mid_overdrive.cpp",
    "src/effects/high_gain_distortion.cpp",
    "src/effects/round_fuzz.cpp",
    "src/channel_conversion.cpp",
    "src/parallel_mixer.cpp",
    "src/effects/filters.cpp",
    "src/effects/clean_boost.cpp",
    "src/effects/chorus.cpp",
    "src/effects/envelope_wah.cpp",
    "src/effects/pedal_compressor.cpp",
    "src/effects/peak_limiter.cpp",
    "src/effects/tremolo.cpp",
    "src/effects/volume_pedal.cpp",
    "src/effects/wah.cpp",
    "src/level_meter.cpp",
    "src/signal_controls.cpp",
    "src/tuner.cpp",
    "src/audio/wasapi_backend.cpp",
    "src/web/wasm_chain.cpp",
    "src/wav.cpp",
    "tests/test_dsp.cpp",
    "tests/test_compressor.cpp",
    "tests/test_three_band_eq.cpp",
    "tests/test_filters.cpp",
    "tests/test_pedal_compressor.cpp",
    "tests/test_level_meter.cpp",
    "tests/test_signal_controls.cpp",
    "tests/test_tuner.cpp",
    "tests/test_poly_pitch_shifter.cpp",
    "tests/wasapi_compile.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "web/style.css",
    "web/wav_decoder.js",
    "web/worklet-smoke.js",
    "third_party/stft-pitch-shift/Arctangent.h",
    "third_party/stft-pitch-shift/Cepster.h",
    "third_party/stft-pitch-shift/FFT.h",
    "third_party/stft-pitch-shift/LICENSE.txt",
    "third_party/stft-pitch-shift/Normalizer.h",
    "third_party/stft-pitch-shift/Pitcher.h",
    "third_party/stft-pitch-shift/RFFT.h",
    "third_party/stft-pitch-shift/Resampler.h",
    "third_party/stft-pitch-shift/STFT.h",
    "third_party/stft-pitch-shift/StftPitchShiftCore.h",
    "third_party/stft-pitch-shift/Timer.h",
    "third_party/stft-pitch-shift/Vocoder.h",
    "third_party/stft-pitch-shift/StftPitchShift/Arctangent.h",
    "third_party/stft-pitch-shift/StftPitchShift/Cepster.h",
    "third_party/stft-pitch-shift/StftPitchShift/FFT.h",
    "third_party/stft-pitch-shift/StftPitchShift/Normalizer.h",
    "third_party/stft-pitch-shift/StftPitchShift/Pitcher.h",
    "third_party/stft-pitch-shift/StftPitchShift/RFFT.h",
    "third_party/stft-pitch-shift/StftPitchShift/Resampler.h",
    "third_party/stft-pitch-shift/StftPitchShift/STFT.h",
    "third_party/stft-pitch-shift/StftPitchShift/StftPitchShiftCore.h",
    "third_party/stft-pitch-shift/StftPitchShift/Timer.h",
    "third_party/stft-pitch-shift/StftPitchShift/Vocoder.h",
    "include/tabletfx/effects/flanger.hpp",
    "include/tabletfx/effects/phaser.hpp",
    "include/tabletfx/effects/vibrato.hpp",
    "include/tabletfx/effects/overdrive.hpp",
    "src/effects/phaser.cpp",
    "src/effects/vibrato.cpp",
    "src/effects/overdrive.cpp",
    "tests/test_phaser.cpp",
    "tests/test_vibrato.cpp",
    "tests/test_overdrive.cpp",
    "src/effects/flanger.cpp",
    "src/effects/hall_reverb.cpp",
    "src/effects/room_reverb.cpp",
    "src/effects/plate_reverb.cpp",
    "src/effects/spring_reverb.cpp",
    "tests/test_flanger.cpp",
    "tests/test_hall_reverb.cpp",
    "tests/test_room_reverb.cpp",
    "tests/test_plate_reverb.cpp",
    "tests/test_spring_reverb.cpp",
)

FEATURE_MODULE_PATHS = (
    "include/tabletfx/effects/optical_compressor.hpp",
    "src/effects/optical_compressor.cpp",
    "tests/test_optical_compressor.cpp",
    "include/tabletfx/effects/fet_compressor.hpp",
    "src/effects/fet_compressor.cpp",
    "tests/test_fet_compressor.cpp",
    "include/tabletfx/effects/guitar_graphic_eq.hpp",
    "src/effects/guitar_graphic_eq.cpp",
    "tests/test_guitar_graphic_eq.cpp",
    "include/tabletfx/effects/bass_graphic_eq.hpp",
    "src/effects/bass_graphic_eq.cpp",
    "tests/test_bass_graphic_eq.cpp",
    "include/tabletfx/effects/shelf_tilt_eq.hpp",
    "src/effects/shelf_tilt_eq.cpp",
    "tests/test_shelf_tilt_eq.cpp",
    "include/tabletfx/effects/auto_swell.hpp",
    "src/effects/auto_swell.cpp",
    "tests/test_auto_swell.cpp",
    "include/tabletfx/effects/ring_modulator.hpp",
    "src/effects/ring_modulator.cpp",
    "tests/test_ring_modulator.cpp",
    "include/tabletfx/effects/rotary_speaker.hpp",
    "src/effects/rotary_speaker.cpp",
    "tests/test_rotary_speaker.cpp",
    "include/tabletfx/effects/rhythmic_slicer.hpp",
    "src/effects/rhythmic_slicer.cpp",
    "tests/test_rhythmic_slicer.cpp",
    "include/tabletfx/effects/step_filter.hpp",
    "src/effects/step_filter.cpp",
    "tests/test_step_filter.cpp",
    "include/tabletfx/effects/dimension_chorus.hpp",
    "src/effects/dimension_chorus.cpp",
    "tests/test_dimension_chorus.cpp",
    "include/tabletfx/effects/four_band_resonator.hpp",
    "src/effects/four_band_resonator.cpp",
    "tests/test_four_band_resonator.cpp",
    "include/tabletfx/effects/diatonic_harmonizer.hpp",
    "src/effects/diatonic_harmonizer.cpp",
    "tests/test_diatonic_harmonizer.cpp",
    "include/tabletfx/effects/grain_delay.hpp",
    "src/effects/grain_delay.cpp",
    "tests/test_grain_delay.cpp",
)

CHECKPOINT_PATHS = CHECKPOINT_PATHS + FEATURE_MODULE_PATHS
CHECKPOINT_PATHS = tuple(dict.fromkeys((*CHECKPOINT_PATHS, *(
    "apps/fender_virtual_capo_mix_bench.cpp",
    "apps/feedback_matrix_delay_bench.cpp",
    "apps/fractal_global_mix_additional_bench.cpp",
    "apps/fractal_reverse_delay_bench.cpp",
    "apps/fractal_three_voice_synth_mix_bench.cpp",
    "apps/headrush_bbd_mode_bench.cpp",
    "apps/headrush_phaser_stereo_bench.cpp",
    "apps/mercator_distortion_bench.cpp",
    "apps/plex_verb_bench.cpp",
    "include/tabletfx/effects/compressor.hpp",
    "include/tabletfx/effects/feedback_matrix_delay.hpp",
    "include/tabletfx/effects/flanger.hpp",
    "include/tabletfx/effects/fractal_reverse_delay.hpp",
    "include/tabletfx/effects/fractal_three_voice_synth.hpp",
    "include/tabletfx/effects/hall_reverb.hpp",
    "include/tabletfx/effects/loop_quantizer.hpp",
    "include/tabletfx/effects/looper.hpp",
    "include/tabletfx/effects/megatap_delay.hpp",
    "include/tabletfx/effects/modulated_delay.hpp",
    "include/tabletfx/effects/multi_delay.hpp",
    "include/tabletfx/effects/plex_delay.hpp",
    "include/tabletfx/effects/plex_verb.hpp",
    "include/tabletfx/effects/poly_pitch_shifter.hpp",
    "include/tabletfx/effects/studio_pan_delay.hpp",
    "include/tabletfx/effects/ten_tap_delay.hpp",
    "make/research.mk",
    "research-state.json",
    "scripts/record_euclidean_checkpoint.py",
    "src/effects/feedback_matrix_delay.cpp",
    "src/effects/flanger.cpp",
    "src/effects/fractal_reverse_delay.cpp",
    "src/effects/fractal_three_voice_synth.cpp",
    "src/effects/hall_reverb.cpp",
    "src/effects/loop_quantizer.cpp",
    "src/effects/manual_thru_zero_flanger.cpp",
    "src/effects/megatap_delay.cpp",
    "src/effects/modulated_delay.cpp",
    "src/effects/multi_delay.cpp",
    "src/effects/plex_delay.cpp",
    "src/effects/plex_verb.cpp",
    "src/effects/phaser.cpp",
    "src/effects/poly_pitch_shifter.cpp",
    "src/effects/studio_pan_delay.cpp",
    "src/effects/ten_tap_delay.cpp",
    "tests/test_compressor.cpp",
    "tests/test_delay.cpp",
    "tests/test_feedback_matrix_delay.cpp",
    "tests/test_fractal_reverse_delay.cpp",
    "tests/test_fractal_three_voice_synth.cpp",
    "tests/test_hall_reverb.cpp",
    "tests/test_looper.cpp",
    "tests/test_loop_quantizer.cpp",
    "tests/test_modulated_delay.cpp",
    "tests/test_multi_delay.cpp",
    "tests/test_plex_delay.cpp",
    "tests/test_plex_verb.cpp",
    "tests/test_phaser.cpp",
    "tests/test_poly_pitch_shifter.cpp",
    "tests/test_studio_pan_delay.cpp",
    "tests/test_ten_tap_delay.cpp",
    "web/fractal_global_mix_additional_test.js",
    "web/fractal_pitch_global_mix_test.js",
))))
DLY08_CHECKPOINT_PATHS = (
    "Makefile",
    "scripts/publish_checkpoint.py",
    "apps/offline_render.cpp",
    "scripts/audio_regression.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "include/tabletfx/effects.hpp",
    "src/effects.cpp",
    "tests/test_delay.cpp",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "web/style.css",
    "RESEARCH.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "EFFECTS_MATRIX.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
)
PICKER_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "scripts/publish_checkpoint.py",
    "web/app.js",
    "web/index.html",
    "web/style.css",
)
ROOM_REVERB_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "src/effects.cpp",
    "src/effects/room_reverb.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_room_reverb.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "EFFECTS_MATRIX.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "scripts/publish_checkpoint.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "web/style.css",
)
HALL_REVERB_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/hall_reverb.hpp",
    "src/effects/hall_reverb.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_hall_reverb.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "scripts/publish_checkpoint.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "research-state.json",
)
PLATE_REVERB_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/plate_reverb.hpp",
    "src/effects/plate_reverb.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_plate_reverb.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
SPRING_REVERB_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/spring_reverb.hpp",
    "src/effects/spring_reverb.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_spring_reverb.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
AUTO_SWELL_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/auto_swell.hpp",
    "src/effects/auto_swell.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_auto_swell.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
ROTARY_SPEAKER_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/rotary_speaker.hpp",
    "src/effects/rotary_speaker.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_rotary_speaker.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
FRACTAL_ROTARY_DEPTH_CHECKPOINT_PATHS = (
    "include/tabletfx/effects/rotary_speaker.hpp",
    "src/effects/rotary_speaker.cpp",
    "tests/test_rotary_speaker.cpp",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/test_checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
)
RING_MOD_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/ring_modulator.hpp",
    "src/effects/ring_modulator.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_ring_modulator.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
RHYTHMIC_SLICER_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/rhythmic_slicer.hpp",
    "src/effects/rhythmic_slicer.cpp",
    "tests/test_rhythmic_slicer.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "web/style.css",
)
STEP_FILTER_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/step_filter.hpp",
    "src/effects/step_filter.cpp",
    "tests/test_step_filter.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
NOTCH_FILTER_CHECKPOINT_PATHS = (
    "Makefile",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/notch_filter.hpp",
    "src/effects/notch_filter.cpp",
    "tests/test_notch_filter.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
REVERSE_DELAY_CHECKPOINT_PATHS = (
    "Makefile",
    "CMakeLists.txt",
    "README.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/delay_timing.hpp",
    "include/tabletfx/effects/reverse_delay.hpp",
    "src/effects/reverse_delay.cpp",
    "tests/test_reverse_delay.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "web/style.css",
)
DUCKING_DELAY_CHECKPOINT_PATHS = (
    "apps/offline_render.cpp",
    "include/tabletfx/effects/ducking_delay.hpp",
    "src/effects/ducking_delay.cpp",
    "tests/test_ducking_delay.cpp",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "GOAL.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "scripts/publish_checkpoint.py",
)
MODULATED_DELAY_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/modulated_delay.hpp",
    "src/effects/modulated_delay.cpp",
    "tests/test_modulated_delay.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
FILTERED_DELAY_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/delay_timing.hpp",
    "src/effects.cpp",
    "src/effects/auto_swell_delay.cpp",
    "src/effects/filtered_delay.cpp",
    "src/effects/multi_delay.cpp",
    "src/effects/pitch_sequence.cpp",
    "src/effects/plex_delay.cpp",
    "src/effects/reverse_delay.cpp",
    "tests/test_filtered_delay.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
)
SWEEP_DELAY_CHECKPOINT_PATHS = (
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "src/effects/sweep_delay.cpp",
    "tests/test_sweep_delay.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

EFFECT_MODULE_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/formant_filter.hpp",
    "include/tabletfx/effects/harmonic_resonator.hpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/formant_filter.cpp",
    "src/effects/harmonic_resonator.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_formant_filter.cpp",
    "tests/test_harmonic_resonator.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "web/style.css",
    "EFFECTS_MATRIX.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
) + FEATURE_MODULE_PATHS
FORMANT_FILTER_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/formant_filter.hpp",
    "src/effects/formant_filter.cpp",
    "tests/test_formant_filter.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
)
FM9_FORMANT_MORPH_CHECKPOINT_PATHS = tuple(
    path for path in FORMANT_FILTER_CHECKPOINT_PATHS if path != "Makefile"
) + ("make/publish.mk", "research-state.json")
FORMANT_CONTROL_LFO_CHECKPOINT_PATHS = (
    "apps/offline_render.cpp",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "include/tabletfx/effects/formant_filter.hpp",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "make/publish.mk",
    "RESEARCH.md",
    "research-state.json",
    "scripts/audio_regression.py",
    "scripts/publish_checkpoint.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/formant_filter.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_formant_filter.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
HEADRUSH_PRIME_DROP_TUNE_CHECKPOINT_PATHS = (
    "apps/offline_render.cpp",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "web/app.js",
    "web/index.html",
)
FENDER_STEREO_FLANGER_PHASE_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/flanger.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/flanger.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_flanger.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
FENDER_FLANGER_TAP_DIVISION_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/flanger.hpp",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/flanger.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_flanger.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
FENDER_PHASER_90_TAP_DIVISION_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/phaser.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/phaser.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_phaser.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
PHASER_STAGE_COUNTS_STEREO_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/headrush_phaser_stereo_bench.cpp",
    "include/tabletfx/effects/phaser.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "src/effects/phaser.cpp",
    "tests/test_phaser.cpp",
    "web/app.js",
    "web/index.html",
)
FENDER_TREMOLO_LFO_CLIP_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/tremolo.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/tremolo.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_tremolo.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
FENDER_TREMOLO_DUTY_CYCLE_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/fender_tremolo_duty_cycle_bench.cpp",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/tremolo.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/checkpoint_line_selectors.py",
    "scripts/run_cmake.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/tremolo.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_tremolo.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
FENDER_MEMORY_DELAY_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/fender_memory_delay_bench.cpp",
    "include/tabletfx/effects/modulated_delay.hpp",
    "make/publish.mk",
    "RESEARCH.md",
    "research-state.json",
    "scripts/run_cmake.py",
    "src/effects/modulated_delay.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_modulated_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
TONE_MASTER_SMALL_HALL_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/tone_master_small_hall_bench.cpp",
    "include/tabletfx/effects/tone_master_small_hall.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/test_checkpoint_line_selectors.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/tone_master_small_hall.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_tone_master_small_hall.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
TONE_MASTER_MODULATED_LARGE_HALL_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/tone_master_modulated_large_hall_bench.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/tone_master_modulated_large_hall.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/tone_master_modulated_large_hall.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_tone_master_modulated_large_hall.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
FRACTAL_SOURCE_CORRECTION_CHECKPOINT_PATHS = (
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
)
FRACTAL_SYNTH_OUTPUT_LEVEL_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/fractal_three_voice_synth.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "src/effects/fractal_three_voice_synth.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_fractal_three_voice_synth.cpp",
    "web/app.js",
    "web/audio-worklet.js",
)
HARMONIC_RESONATOR_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/harmonic_resonator.hpp",
    "src/effects/harmonic_resonator.cpp",
    "tests/test_harmonic_resonator.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
MULTIBAND_COMPRESSOR_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "research-state.json",
    "include/tabletfx/effects/multiband_compressor.hpp",
    "src/effects/multiband_compressor.cpp",
    "tests/test_multiband_compressor.cpp",
    "src/web/wasm_chain.cpp",
    "web/audio-worklet.js",
    "web/app.js",
    "web/index.html",
)
BIT_CRUSHER_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/bit_crusher.hpp",
    "src/effects/bit_crusher.cpp",
    "tests/test_bit_crusher.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "web/style.css",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
)
DIMENSION_CHORUS_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/dimension_chorus.hpp",
    "src/effects/dimension_chorus.cpp",
    "tests/test_dimension_chorus.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
)
TRIPLE_DOUBLE_CHORUS_CHECKPOINT_PATHS = (
    "Makefile",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/triple_double_chorus.hpp",
    "src/effects/triple_double_chorus.cpp",
    "tests/test_triple_double_chorus.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "EFFECTS_MATRIX.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
)
FOUR_BAND_RESONATOR_CHECKPOINT_PATHS = (
    "Makefile",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/four_band_resonator.hpp",
    "src/effects/four_band_resonator.cpp",
    "tests/test_four_band_resonator.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "scripts/publish_checkpoint.py",
)
FRACTAL_RESONATOR_EFFECT_CHECKPOINT_PATHS = (
    "apps/resonator_bench.cpp",
    "CMakeLists.txt",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/resonator.hpp",
    "src/effects/resonator.cpp",
    "tests/test_resonator.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/checkpoint_line_selectors.py",
    "scripts/test_checkpoint_line_selectors.py",
    "scripts/test_checkpoint_line_replacements.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "research-state.json",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

FRACTAL_RESONATOR_INPUT_GAIN_CHECKPOINT_PATHS = (
    "apps/offline_render.cpp",
    "include/tabletfx/effects/four_band_resonator.hpp",
    "src/effects/four_band_resonator.cpp",
    "tests/test_four_band_resonator.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
DIATONIC_HARMONIZER_CHECKPOINT_PATHS = (
    "Makefile",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/diatonic_harmonizer.hpp",
    "src/effects/diatonic_harmonizer.cpp",
    "tests/test_diatonic_harmonizer.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
)
GRAIN_DELAY_CHECKPOINT_PATHS = (
    "Makefile",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/grain_delay.hpp",
    "src/effects/grain_delay.cpp",
    "tests/test_grain_delay.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
)
PITCH_ARPEGGIATOR_CHECKPOINT_PATHS = (
    "Makefile",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/diatonic_harmonizer.hpp",
    "include/tabletfx/effects/pitch_arpeggiator.hpp",
    "src/effects.cpp",
    "src/effects/diatonic_harmonizer.cpp",
    "src/effects/pitch_arpeggiator.cpp",
    "tests/test_diatonic_harmonizer.cpp",
    "tests/test_pitch_arpeggiator.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
)
PITCH_FEEDBACK_DELAY_CHECKPOINT_PATHS = (
    "Makefile",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/pitch_feedback_delay.hpp",
    "src/effects.cpp",
    "src/effects/pitch_feedback_delay.cpp",
    "tests/test_pitch_feedback_delay.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
)
FEEDBACK_GENERATOR_CHECKPOINT_PATHS = (
    "Makefile",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/feedback_generator.hpp",
    "src/effects/feedback_generator.cpp",
    "tests/test_feedback_generator.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
)
FEEDBACK_GENERATOR_MODES_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/feedback_generator_bench.cpp",
    "include/tabletfx/effects/feedback_generator.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "src/effects/feedback_generator.cpp",
    "tests/test_feedback_generator.cpp",
    "web/app.js",
    "web/index.html",
)
SHIMMER_REVERB_CHECKPOINT_PATHS = (
    "Makefile",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/shimmer_reverb.hpp",
    "src/effects/shimmer_reverb.cpp",
    "tests/test_shimmer_reverb.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "README.md",
    "scripts/publish_checkpoint.py",
)
CONVOLUTION_REVERB_CHECKPOINT_PATHS = (
    "Makefile",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effect.hpp",
    "include/tabletfx/effects/convolution_reverb.hpp",
    "src/effects/convolution_reverb.cpp",
    "tests/test_convolution_reverb.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/audio_regression.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "README.md",
    "scripts/publish_checkpoint.py",
)
HEADRUSH_CVERB_TEN_SECOND_IR_CHECKPOINT_PATHS = tuple(
    path for path in CONVOLUTION_REVERB_CHECKPOINT_PATHS if path != "Makefile"
) + (
    "make/publish.mk",
    "research-state.json",
    "scripts/run_cmake.py",
)
MONO_GUITAR_SYNTH_CHECKPOINT_PATHS = (
    "Makefile",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/mono_guitar_synth.hpp",
    "src/effects.cpp",
    "src/effects/mono_guitar_synth.cpp",
    "tests/test_mono_guitar_synth.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
)
FLAGSHIP_CATALOG_CHECKPOINT_PATHS = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "RESEARCH.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "research-state.json",
    "README.md",
    "scripts/publish_checkpoint.py",
)
FIVE_BAND_EQ_CHECKPOINT_PATHS = (
    "Makefile",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/five_band_eq.hpp",
    "tests/test_five_band_eq.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/audio_regression.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
)
PHRASE_LOOPER_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/looper.hpp",
    "tests/test_looper.cpp",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "RESEARCH.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "scripts/publish_checkpoint.py",
)
NOTE_GENERATOR_CHECKPOINT_PATHS = (
    "Makefile",
    "make/publish.mk",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/note_generator.hpp",
    "tests/test_note_generator.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
)
ENHANCER_CHECKPOINT_PATHS = (
    "make/publish.mk",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/enhancer.hpp",
    "tests/test_enhancer.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "research-state.json",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "scripts/publish_checkpoint.py",
)
POLY_SUSTAIN_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "RESEARCH.md",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/poly_sustain.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/effects/poly_sustain.cpp",
    "src/effects/pitch_sequence.cpp",
    "include/tabletfx/effects/pitch_sequence.hpp",
    "src/web/wasm_chain.cpp",
    "tests/test_pitch_sequence.cpp",
    "tests/test_poly_sustain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
STEP_FILTER_DELAY_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "RESEARCH.md",
    "research-state.json",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/step_filter_delay.hpp",
    "src/effects/step_filter_delay.cpp",
    "tests/test_step_filter_delay.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "make/publish.mk",
    "scripts/inspect_volume_pan_path.py",
    "scripts/publish_checkpoint.py",
)
FRACTAL_CHORUS_TEMPO_CHECKPOINT_PATHS = (
    "apps/fractal_chorus_tempo_bench.cpp",
    "apps/offline_render.cpp",
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "include/tabletfx/effects/chorus.hpp",
    "src/effects/chorus.cpp",
    "tests/test_chorus.cpp",
    "scripts/inspect_fractal_chorus_tempo.py",
    "scripts/run_cmake.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "scripts/publish_checkpoint.py",
)
FRACTAL_CHORUS_VOICE_COUNT_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "research-state.json",
    "apps/fractal_chorus_tempo_bench.cpp",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/chorus.hpp",
    "scripts/test_offline_cli.py",
    "src/effects/chorus.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_chorus.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
FRACTAL_CHORUS_DELAY_RANGE_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "research-state.json",
    "apps/fractal_chorus_tempo_bench.cpp",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/chorus.hpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/chorus.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_chorus.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
SYNTH_TEXTURE_REVERB_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/synth_texture_reverb_bench.cpp",
    "include/tabletfx/effects/synth_texture_reverb.hpp",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/test_checkpoint_line_selectors.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/synth_texture_reverb.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_synth_texture_reverb.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)


VOLUME_PAN_CHECKPOINT_PATHS = (
    "apps/offline_render.cpp",
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/volume_pan.hpp",
    "scripts/inspect_volume_pan_path.py",
    "src/effects/volume_pan.cpp",
    "tests/test_volume_pan.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
STEP_TREMOLO_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/step_tremolo.hpp",
    "src/effects/step_tremolo.cpp",
    "tests/test_step_tremolo.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/inspect_effect_api.py",
    "scripts/inspect_web_effect_path.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

STEREO_FILTER_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/stereo_filter.hpp",
    "src/effects/stereo_filter.cpp",
    "tests/test_stereo_filter.cpp",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "scripts/web.py",
    "scripts/inspect_effect_api.py",
    "scripts/inspect_effects_doc_status.py",
    "scripts/inspect_web_effect_path.py",
    "scripts/inspect_publish_checkpoint.py",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
DEFERRED_AGENT_DRAFT_PATHS = (
    "include/tabletfx/effects/octave_fuzz.hpp",
    "src/effects/octave_fuzz.cpp",
    "tests/test_octave_fuzz.cpp",
    "include/tabletfx/effects/manual_thru_zero_flanger.hpp",
    "src/effects/manual_thru_zero_flanger.cpp",
    "tests/test_manual_thru_zero_flanger.cpp",
    "include/tabletfx/effects/enhancer.hpp",
    "tests/test_enhancer.cpp",
    "include/tabletfx/effects/de_esser.hpp",
    "src/effects/de_esser.cpp",
    "tests/test_de_esser.cpp",
    "include/tabletfx/effects/megatap_delay.hpp",
    "src/effects/megatap_delay.cpp",
    "tests/test_megatap_delay.cpp",
    "include/tabletfx/effects/pugilist.hpp",
    "src/effects/pugilist.cpp",
    "tests/test_pugilist.cpp",
    "include/tabletfx/effects/celestial_reverb.hpp",
    "src/effects/celestial_reverb.cpp",
    "tests/test_celestial_reverb.cpp",
    "include/tabletfx/effects/pitch_ring_mod.hpp",
    "src/effects/pitch_ring_mod.cpp",
    "tests/test_pitch_ring_mod.cpp",
    "include/tabletfx/effects/stereo_crossover.hpp",
    "src/effects/stereo_crossover.cpp",
    "tests/test_stereo_crossover.cpp",
    "include/tabletfx/effects/tape_echo.hpp",
    "src/effects/tape_echo.cpp",
    "tests/test_tape_echo.cpp",
    "scripts/inspect_effect_draft.py",
)
RESONANT_DELAY_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "GOAL.md",
    "README.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/resonant_delay.hpp",
    "src/effects/resonant_delay.cpp",
    "tests/test_resonant_delay.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/audio_regression.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
HARMONIC_TREMOLO_CHECKPOINT_PATHS = (
    "Makefile",
    "README.md",
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/harmonic_tremolo.hpp",
    "src/effects/harmonic_tremolo.cpp",
    "tests/test_harmonic_tremolo.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/audio_regression.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
AUTO_SWELL_DELAY_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "README.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/auto_swell_delay.hpp",
    "src/effects/auto_swell_delay.cpp",
    "tests/test_auto_swell_delay.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/audio_regression.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
SHUFFLING_LOOPER_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "apps/shuffling_looper_bench.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/shuffling_looper.hpp",
    "make/publish.mk",
    "research-state.json",
    "src/effects/shuffling_looper.cpp",
    "tests/test_shuffling_looper.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "web/style.css",
    "README.md",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
TEN_TAP_DELAY_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/ten_tap_delay.hpp",
    "src/effects/ten_tap_delay.cpp",
    "tests/test_ten_tap_delay.cpp",
    "include/tabletfx/effects/pitch_arpeggiator.hpp",
    "include/tabletfx/effects/reverse_delay.hpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "README.md",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
AUTO_PAN_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/auto_pan.hpp",
    "src/effects/auto_pan.cpp",
    "tests/test_auto_pan.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "README.md",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "Makefile",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
MEGATAP_DELAY_CHECKPOINT_PATHS = (
    "GOAL.md",
    "CMakeLists.txt",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/megatap_delay.hpp",
    "src/effects/megatap_delay.cpp",
    "tests/test_megatap_delay.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "README.md",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
DE_ESSER_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/de_esser.hpp",
    "src/effects/de_esser.cpp",
    "tests/test_de_esser.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "README.md",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
PUGILIST_CHECKPOINT_PATHS = (
    "GOAL.md",
    "CMakeLists.txt",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/pugilist.hpp",
    "src/effects/pugilist.cpp",
    "tests/test_pugilist.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "README.md",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
VIBE_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/vibe.hpp",
    "src/effects/vibe.cpp",
    "tests/test_vibe.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "README.md",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
MULTI_DELAY_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "GOAL.md",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/multi_delay.hpp",
    "src/effects/multi_delay.cpp",
    "tests/test_multi_delay.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "web/style.css",
    "README.md",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

PORTA_PREAMP_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "GOAL.md",
    "README.md",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/porta_preamp.hpp",
    "src/effects/porta_preamp.cpp",
    "tests/test_porta_preamp.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

PITCH_SEQUENCE_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "README.md",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/pitch_sequence.hpp",
    "src/effects/pitch_sequence.cpp",
    "tests/test_pitch_sequence.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

FENDER_PITCH_SEQUENCE_AUDIT_CHECKPOINT_PATHS = (
    "apps/offline_render.cpp",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

FENDER_VIRTUAL_CAPO_MIX_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "apps/fender_virtual_capo_mix_bench.cpp",
    "include/tabletfx/effects/poly_pitch_shifter.hpp",
    "src/effects/poly_pitch_shifter.cpp",
    "tests/test_poly_pitch_shifter.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

RHYTHM_TAP_DELAY_CHECKPOINT_PATHS = (
    "include/tabletfx/effects/ten_tap_delay.hpp",
    "src/effects/ten_tap_delay.cpp",
    "tests/test_ten_tap_delay.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "README.md",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

PLEX_DELAY_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "GOAL.md",
    "README.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/plex_delay.hpp",
    "src/effects/plex_delay.cpp",
    "tests/test_plex_delay.cpp",
    "scripts/audio_regression.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/plex_delay.cpp",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

FLAGSHIP_DELAYS_CHECKPOINT_PATHS = (
    "apps/offline_render.cpp",
    "include/tabletfx/effects/ducking_delay.hpp",
    "include/tabletfx/effects/plex_delay.hpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/ducking_delay.cpp",
    "src/effects/plex_delay.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_ducking_delay.cpp",
    "tests/test_plex_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

CELESTIAL_REVERB_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "README.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/celestial_reverb.hpp",
    "src/effects/celestial_reverb.cpp",
    "tests/test_celestial_reverb.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "scripts/test_offline_cli.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
CLOUD_REVERB_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "README.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/cloud_reverb.hpp",
    "src/effects/cloud_reverb.cpp",
    "tests/test_cloud_reverb.cpp",
    "scripts/test_offline_cli.py",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
FRACTAL_TZF_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/manual_thru_zero_flanger.hpp",
    "src/effects/manual_thru_zero_flanger.cpp",
    "tests/test_manual_thru_zero_flanger.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "README.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
FRACTAL_TZF_AUTO_CHECKPOINT_PATHS = (
    "apps/offline_render.cpp",
    "include/tabletfx/effects/manual_thru_zero_flanger.hpp",
    "src/effects/manual_thru_zero_flanger.cpp",
    "tests/test_manual_thru_zero_flanger.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "make/publish.mk",
    "research-state.json",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
MERCATOR_DIST_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/mercator_distortion.hpp",
    "src/effects/mercator_distortion.cpp",
    "tests/test_mercator_distortion.cpp",
    "scripts/audio_regression.py",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "README.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
FRACTAL_THREE_VOICE_SYNTH_CHECKPOINT_PATHS = (
    "make/publish.mk",
    "apps/fractal_three_voice_synth_mix_bench.cpp",
    "LATENCY_AND_QUALITY.md",
    "research-state.json",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/fractal_three_voice_synth.hpp",
    "src/effects/fractal_three_voice_synth.cpp",
    "tests/test_fractal_three_voice_synth.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "README.md",
    "scripts/publish_checkpoint.py",
)
FRACTAL_SURROUND_DELAY_CHECKPOINT_PATHS = (
    "make/publish.mk",
    "apps/fractal_surround_delay_bench.cpp",
    "include/tabletfx/effects/fractal_surround_delay.hpp",
    "src/effects/fractal_surround_delay.cpp",
    "tests/test_fractal_surround_delay.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "scripts/publish_checkpoint.py",
)
FRACTAL_PLEX_SHIFT_CHECKPOINT_PATHS = (
    "make/publish.mk",
    "CMakeLists.txt",
    "apps/fractal_plex_shift_bench.cpp",
    "include/tabletfx/effects/plex_delay.hpp",
    "src/effects/plex_delay.cpp",
    "tests/test_plex_delay.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "scripts/publish_checkpoint.py",
)
OCTOBOT_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/octobot.hpp",
    "src/effects/octobot.cpp",
    "tests/test_octobot.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
AM_RING_MOD_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/am_ring_mod.hpp",
    "src/effects/am_ring_mod.cpp",
    "tests/test_am_ring_mod.cpp",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
TAPE_ECHO_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/tape_echo.hpp",
    "src/effects/tape_echo.cpp",
    "tests/test_tape_echo.cpp",
    "scripts/test_offline_cli.py",
    "scripts/audio_regression.py",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "scripts/inspect_effect_picker.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "RESEARCH.md",
    "AUDIO_COMPATIBILITY.md",
    "LATENCY_AND_QUALITY.md",
    "GOAL.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

OCTAVE_FUZZ_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/octave_fuzz.hpp",
    "src/effects/octave_fuzz.cpp",
    "tests/test_octave_fuzz.cpp",
    "scripts/test_offline_cli.py",
    "scripts/audio_regression.py",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

FRACTAL_XVR_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/stereo_crossover.hpp",
    "src/effects/stereo_crossover.cpp",
    "tests/test_stereo_crossover.cpp",
    "scripts/test_offline_cli.py",
    "src/web/wasm_chain.cpp",
    "scripts/web.py",
    "scripts/audio_regression.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

ASHEVILLE_PATTRN_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/asheville_pattrn.hpp",
    "src/effects/asheville_pattrn.cpp",
    "tests/test_asheville_pattrn.cpp",
    "scripts/audio_regression.py",
    "scripts/web.py",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

ROCK_BOX_DIST_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "RESEARCH.md",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/rock_box_dist.hpp",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/effects/rock_box_dist.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_rock_box_dist.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "make/publish.mk",
)

ROCK_BOX_BOOST_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "RESEARCH.md",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/rock_box_boost.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/effects/rock_box_boost.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_rock_box_boost.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

STEREO_PANNER_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "RESEARCH.md",
    "research-state.json",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/stereo_panner.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/effects/stereo_panner.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_stereo_panner.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FRACTAL_FLANGER_LFO_HIGH_CUT_CHECKPOINT_PATHS = (
    "brand/FRACTAL.md",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "research-state.json",
    "apps/fractal_flanger_vco_bench.cpp",
    "apps/fractal_global_mix_flanger_bench.cpp",
    "include/tabletfx/effects/flanger.hpp",
    "include/tabletfx/effects/manual_thru_zero_flanger.hpp",
    "scripts/publish_checkpoint.py",
    "scripts/record_fractal_flanger_lfo_high_cut_state.py",
    "src/audio/wasapi_live_host_options.cpp",
    "src/effects/flanger.cpp",
    "src/effects/manual_thru_zero_flanger.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_flanger.cpp",
    "tests/test_manual_thru_zero_flanger.cpp",
    "tests/test_wasapi_live_effect_processor.cpp",
    "web/audio-worklet.js",
    "web/app.js",
    "web/index.html",
    "make/publish.mk",
)

FENDER_STUDIO_DELAY_REPEAT_EQ_CHECKPOINT_PATHS = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "research-state.json",
    "apps/studio_pan_delay_bench.cpp",
    "include/tabletfx/effects/studio_pan_delay.hpp",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/effects/studio_pan_delay.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_studio_pan_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "make/publish.mk",
)

FENDER_STUDIO_DELAY_PAN_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "research-state.json",
    "apps/studio_pan_delay_bench.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/studio_pan_delay.hpp",
    "scripts/publish_checkpoint.py",
    "scripts/checkpoint_line_selectors.py",
    "scripts/test_checkpoint_line_selectors.py",
    "scripts/web.py",
    "src/effects/studio_pan_delay.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_studio_pan_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FENDER_VOLUME_PEDAL_MUTE_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "include/tabletfx/effects/volume_pedal.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/effects/volume_pedal.cpp",
    "tests/test_volume_pedal.cpp",
    "web/app.js",
)

HEADRUSH_BBD_MODE_CHECKPOINT_PATHS = (
    "LATENCY_AND_QUALITY.md",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "RESEARCH.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "scripts/publish_checkpoint.py",
    "research-state.json",
    "src/effects.cpp",
    "tests/test_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

DELUXE_LOOPER_CHECKPOINT_PATHS = (
    "make/publish.mk",
    "AUDIO_COMPATIBILITY.md",
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/deluxe_looper.hpp",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/web/wasm_chain.cpp",
    "tests/test_deluxe_looper.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

XR1_CABINET_IR_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/cabinet_ir_filter_bench.cpp",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/cabinet_ir.hpp",
    "make/effects.mk",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/cabinet_ir.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_cabinet_ir.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "web/wav_decoder.js",
)

XR1_GLOBAL_EQ_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/xr1_global_eq_bench.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/five_band_eq.hpp",
    "include/tabletfx/effects/xr1_global_eq.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/xr1_global_eq.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_xr1_global_eq.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FRACTAL_OCTAVE_DIVIDER_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/octave_divider.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/octave_divider.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_octave_divider.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

LINE6_DOUBLE_TAKE_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/double_take.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/double_take.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_double_take.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FENDER_EQ5_GRAPHIC_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/eq5_graphic.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/eq5_graphic.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_eq5_graphic.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FRACTAL_OPTICAL_TREMOLO_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/optical_tremolo.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/optical_tremolo.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_optical_tremolo.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FRACTAL_BIAS_TREM_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/fractal_bias_trem.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/fractal_bias_trem.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_fractal_bias_trem.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FENDER_VIBRATONE_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/vibratone.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/vibratone.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_vibratone.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FENDER_UNIVERSE_VIBE_CHECKPOINT_PATHS = (
    "apps/offline_render.cpp",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "include/tabletfx/effects/vibe.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/effects/vibe.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_vibe.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

LINE6_FOUR_OSC_GENERATOR_CHECKPOINT_PATHS = (
    "apps/offline_render.cpp",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "include/tabletfx/effects/note_generator.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/web/wasm_chain.cpp",
    "tests/test_note_generator.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

LINE6_POLY_DETUNE_CHECKPOINT_PATHS = (
    "apps/offline_render.cpp",
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/poly_detune.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/effects/poly_detune.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_poly_detune.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FRACTAL_POLY_PITCH_RANGE_CHECKPOINT_PATHS = (
    "apps/offline_render.cpp",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/web/wasm_chain.cpp",
    "tests/test_poly_pitch_shifter.cpp",
    "web/app.js",
    "web/index.html",
)

FRACTAL_DIATONIC_CUSTOM_SCALE_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/diatonic_harmonizer.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/diatonic_harmonizer.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_diatonic_harmonizer.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FENDER_PEDAL_SHIFTER_CHECKPOINT_PATHS = (
    "apps/offline_render.cpp",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "include/tabletfx/effects/poly_pitch_shifter.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/effects/poly_pitch_shifter.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_poly_pitch_shifter.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FENDER_PEDAL_DETUNE_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/pedal_detune.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/effects/pedal_detune.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_pedal_detune.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FRACTAL_TOUCH_WAH_MIX_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects/stereo_filter.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "src/effects/stereo_filter.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_stereo_filter.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FLAGSHIP_CONTROL_ROUTING_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/stereo_filter.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "src/effects/stereo_filter.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_delay.cpp",
    "tests/test_stereo_filter.cpp",
    "web/app.js",
    "web/index.html",
)

FRACTAL_RING_MOD_TRACKING_CHECKPOINT_PATHS = (
    "AUDIO_COMPATIBILITY.md",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "include/tabletfx/effects/ring_modulator.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "src/effects/ring_modulator.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_ring_modulator.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FRACTAL_PEQ_TYPES_SOLO_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "include/tabletfx/effects/five_band_eq.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "src/web/wasm_chain.cpp",
    "tests/test_five_band_eq.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FRACTAL_FILTER_AUTO_WAH_CHECKPOINT_PATHS = (
    "include/tabletfx/effects/stereo_filter.hpp",
    "src/effects/stereo_filter.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_stereo_filter.cpp",
    "web/audio-worklet.js",
    "web/app.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

FRACTAL_FILTER_ENVELOPE_CHECKPOINT_PATHS = (
    "include/tabletfx/effects/stereo_filter.hpp",
    "src/effects/stereo_filter.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_stereo_filter.cpp",
    "web/audio-worklet.js",
    "web/app.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

FRACTAL_FILTER_LADDER_CHECKPOINT_PATHS = (
    "include/tabletfx/effects/stereo_filter.hpp",
    "src/effects/stereo_filter.cpp",
    "tests/test_stereo_filter.cpp",
    "src/web/wasm_chain.cpp",
    "web/audio-worklet.js",
    "web/app.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "research-state.json",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

CHROMATIC_PITCH_DELAY_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/chromatic_pitch_delay.hpp",
    "include/tabletfx/effects/diatonic_harmonizer.hpp",
    "include/tabletfx/effects/pitch_arpeggiator.hpp",
    "include/tabletfx/effects/poly_pitch_shifter.hpp",
    "src/effects/chromatic_pitch_delay.cpp",
    "src/effects/diatonic_harmonizer.cpp",
    "src/effects/pitch_arpeggiator.cpp",
    "src/effects/poly_pitch_shifter.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_chromatic_pitch_delay.cpp",
    "tests/test_diatonic_harmonizer.cpp",
    "tests/test_pitch_arpeggiator.cpp",
    "tests/test_poly_pitch_shifter.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

STADIUM_MUTANT_FILTER_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "research-state.json",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/envelope_wah.hpp",
    "include/tabletfx/effects/mutant_filter.hpp",
    "src/effects/envelope_wah.cpp",
    "src/effects/mutant_filter.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_mutant_filter.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

STADIUM_SEVEN_BAND_PEQ_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/stadium_seven_band_peq.hpp",
    "src/web/wasm_chain.cpp",
    "tests/test_stadium_seven_band_peq.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

FRACTAL_CHROMATIC_HARMONIZER_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/fractal_chromatic_harmonizer.hpp",
    "src/effects/fractal_chromatic_harmonizer.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_fractal_chromatic_harmonizer.cpp",
    "scripts/web.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

FRACTAL_DIATONIC_HARMONIZER_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "GOAL.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/offline_render.cpp",
    "apps/fractal_diatonic_harmonizer_bench.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/fractal_diatonic_harmonizer.hpp",
    "src/effects/fractal_diatonic_harmonizer.cpp",
    "src/effects/fractal_chromatic_harmonizer.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_fractal_chromatic_harmonizer.cpp",
    "tests/test_fractal_diatonic_harmonizer.cpp",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "scripts/test_offline_cli.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "web/style.css",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

LINE6_STADIUM_3OSC_RESEARCH_CHECKPOINT_PATHS = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "research-state.json",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

AXOM_SOURCE_AUDIT_CHECKPOINT_PATHS = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "RESEARCH.md",
    "make/publish.mk",
    "research-state.json",
)

STADIUM_DELAY_TRAILS_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "make/publish.mk",
    "research-state.json",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "src/effects.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_delay.cpp",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "scripts/inspect_delay_trails.py",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "scripts/publish_checkpoint.py",
)

PRIME_REVERB_TAILS_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "make/publish.mk",
    "research-state.json",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/hall_reverb.hpp",
    "include/tabletfx/effects/plate_reverb.hpp",
    "include/tabletfx/effects/spring_reverb.hpp",
    "src/effects/room_reverb.cpp",
    "src/effects/hall_reverb.cpp",
    "src/effects/plate_reverb.cpp",
    "src/effects/spring_reverb.cpp",
    "src/web/wasm_chain.cpp",
    "tests/reverb_bypass_test_helpers.hpp",
    "tests/test_room_reverb.cpp",
    "tests/test_hall_reverb.cpp",
    "tests/test_plate_reverb.cpp",
    "tests/test_spring_reverb.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "scripts/publish_checkpoint.py",
)

PITCH_RING_MOD_CHECKPOINT_PATHS = (
    "Makefile",
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/pitch_ring_mod_bench.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/pitch_ring_mod.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/pitch_ring_mod.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_pitch_ring_mod.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

HEADRUSH_PHASER_STEREO_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/headrush_phaser_stereo_bench.cpp",
    "include/tabletfx/effects/phaser.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "src/effects/phaser.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_phaser.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
STADIUM_DYNAMICS_SIDECHAIN_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "research-state.json",
    "web/app.js",
)
HEADRUSH_PHASE_INVERT_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/headrush_phase_invert_bench.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/phase_invert.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/phase_invert.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_phase_invert.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
FRACTAL_VCO_RESPONSE_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/fractal_flanger_vco_bench.cpp",
    "include/tabletfx/effects/manual_thru_zero_flanger.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "src/effects/manual_thru_zero_flanger.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_manual_thru_zero_flanger.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
FRACTAL_FLANGER_LFO_BYPASS_RESET_CHECKPOINT_PATHS = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "include/tabletfx/effects/manual_thru_zero_flanger.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "src/effects/manual_thru_zero_flanger.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_manual_thru_zero_flanger.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
FENDER_HARMONIC_TREMOLO_MODE_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/fender_harmonic_tremolo_mode_bench.cpp",
    "include/tabletfx/effects/harmonic_tremolo.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/harmonic_tremolo.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_harmonic_tremolo.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

MAKE_OPTIONAL_INSPECT_CHECKPOINT_PATHS = (
    "Makefile",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)

EFFECT_RUNTIME_142_145_CHECKPOINT_PATHS = (
    "make/publish.mk",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "src/web/wasm_chain.cpp",
    "web/app.js",
)

FRACTAL_CUSTOM_SHIFTER_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "Makefile",
    "RESEARCH.md",
    "brand/FRACTAL.md",
    "include/tabletfx/effects/fractal_custom_shifter.hpp",
    "make/effects.mk",
    "make/publish.mk",
    "research-state.json",
    "scripts/benchmark_fractal_custom_shifter.py",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/test_fractal_custom_shifter_publish_selector.py",
    "scripts/web.py",
    "src/effects.cpp",
    "src/effects/fractal_custom_shifter.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_fractal_custom_shifter.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FRACTAL_PLEX_DETUNE_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "Makefile",
    "RESEARCH.md",
    "apps/fractal_plex_shift_bench.cpp",
    "src/effects/plex_delay.cpp",
    "include/tabletfx/effects/plex_delay.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/web/wasm_chain.cpp",
    "tests/test_plex_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

FRACTAL_PLEX_BYPASS_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "include/tabletfx/effects/plex_delay.hpp",
    "make/effects.mk",
    "make/publish.mk",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/test_checkpoint_line_selectors.py",
    "tests/test_plex_delay.cpp",
    "web/app.js",
)

CHECKPOINTS = {
    "xr1-phrase-looper-double-cut": (
        (
            "FLAGSHIP_EFFECT_COMPARISON.md",
            "IMPLEMENTATION_CHECKLIST.md",
            "research-state.json",
        ),
        "docs: record XR1 looper Double and project-authored Short Cut",
    ),
    "effect-runtime-142-145": (
        EFFECT_RUNTIME_142_145_CHECKPOINT_PATHS,
        "fix(web): wire effects 142–145 into Wasm",
    ),
    "fractal-custom-shifter": (
        FRACTAL_CUSTOM_SHIFTER_CHECKPOINT_PATHS,
        "feat: add project-authored Fractal Custom Shifter",
    ),
    "fractal-plex-detune": (
        FRACTAL_PLEX_DETUNE_CHECKPOINT_PATHS,
        "feat: add project-authored Fractal Plex Detune mode",
    ),
    "fractal-plex-bypass": (
        FRACTAL_PLEX_BYPASS_CHECKPOINT_PATHS,
        "feat: add project-authored Plex series bypass tails",
    ),
    "headrush-phase-invert": (
        HEADRUSH_PHASE_INVERT_CHECKPOINT_PATHS,
        "feat: add HeadRush Prime per-block Phase Invert control",
    ),
    "headrush-phaser-stereo": (
        HEADRUSH_PHASER_STEREO_CHECKPOINT_PATHS,
        "feat: add project-authored Phaser stereo spread control",
    ),
    "stadium-dynamics-sidechain": (
        STADIUM_DYNAMICS_SIDECHAIN_CHECKPOINT_PATHS,
        "feat: add project-limited compressor sidechain source",
    ),
    "fractal-vco-response": (
        FRACTAL_VCO_RESPONSE_CHECKPOINT_PATHS,
        "feat: add project-authored flanger VCO response controls",
    ),
    "fractal-flanger-lfo-bypass-reset": (
        FRACTAL_FLANGER_LFO_BYPASS_RESET_CHECKPOINT_PATHS,
        "feat: add Fractal flanger LFO bypass reset control",
    ),
    "fender-harmonic-tremolo-mode": (
        FENDER_HARMONIC_TREMOLO_MODE_CHECKPOINT_PATHS,
        "feat: add Harmonic Tremolo mode selector",
    ),
    "pitch-ring-mod": (
        PITCH_RING_MOD_CHECKPOINT_PATHS,
        "feat: add project-authored Pitch Ring Mod effect",
    ),
    "tone-master-small-hall": (
        TONE_MASTER_SMALL_HALL_CHECKPOINT_PATHS,
        "feat: add project-authored Modulated Small Hall",
    ),
    "tone-master-modulated-large-hall": (
        TONE_MASTER_MODULATED_LARGE_HALL_CHECKPOINT_PATHS,
        "feat: add project-authored Modulated Large Hall",
    ),
    "fender-3d-chorus": (
        (
            "CMakeLists.txt",
            "EFFECTS_MATRIX.md",
            "FLAGSHIP_EFFECT_COMPARISON.md",
            "IMPLEMENTATION_CHECKLIST.md",
            "LATENCY_AND_QUALITY.md",
            "apps/tone_master_pro_3d_chorus_bench.cpp",
            "include/tabletfx/effects.hpp",
            "include/tabletfx/effects/tone_master_pro_3d_chorus.hpp",
            "make/publish.mk",
            "RESEARCH.md",
            "research-state.json",
            "scripts/publish_checkpoint.py",
            "scripts/run_cmake.py",
            "scripts/web.py",
            "src/effects/tone_master_pro_3d_chorus.cpp",
            "src/web/wasm_chain.cpp",
            "tests/test_tone_master_pro_3d_chorus.cpp",
            "web/app.js",
            "web/audio-worklet.js",
            "web/index.html",
        ),
        "feat: add project-authored 3D Chorus modes",
    ),
    "axom-source-audit": (
        AXOM_SOURCE_AUDIT_CHECKPOINT_PATHS,
        "docs: audit Melofty Axom Max effect sources",
    ),
    "prime-reverb-tails": (
        PRIME_REVERB_TAILS_CHECKPOINT_PATHS,
        "feat: add optional reverb tails on bypass",
    ),
    "all": (CHECKPOINT_PATHS, "feat: add researched flagship effect updates"),
    "make-optional-inspect": (
        MAKE_OPTIONAL_INSPECT_CHECKPOINT_PATHS,
        "fix: keep local inspection helpers optional",
    ),
    "dly08": (DLY08_CHECKPOINT_PATHS, "feat: add multi-head tape echo"),
    "effect-modules": (EFFECT_MODULE_CHECKPOINT_PATHS,
                       "feat: add optical, FET and graphic EQ processors"),
    "picker": (PICKER_CHECKPOINT_PATHS,
               "feat: add flagship comparison and categorized picker"),
    "room-reverb": (ROOM_REVERB_CHECKPOINT_PATHS,
                    "feat: add project-authored room reverb"),
    "hall-reverb": (HALL_REVERB_CHECKPOINT_PATHS,
                    "feat: add project-authored hall reverb"),
    "plate-reverb": (PLATE_REVERB_CHECKPOINT_PATHS,
                     "feat: add project-authored plate reverb"),
    "spring-reverb": (SPRING_REVERB_CHECKPOINT_PATHS,
                      "feat: add project-authored spring reverb"),
    "auto-swell": (AUTO_SWELL_CHECKPOINT_PATHS,
                   "feat: add project-authored auto swell"),
    "rotary-speaker": (ROTARY_SPEAKER_CHECKPOINT_PATHS,
                       "feat: add project-authored rotary speaker"),
    "fractal-rotary-depth": (FRACTAL_ROTARY_DEPTH_CHECKPOINT_PATHS,
                             "fix: respect rotary Hi Depth at zero"),
    "ring-mod": (RING_MOD_CHECKPOINT_PATHS,
                 "feat: add project-authored ring modulation"),
    "rhythmic-slicer": (RHYTHMIC_SLICER_CHECKPOINT_PATHS,
                        "feat: add project-authored rhythmic slicer"),
    "step-filter": (STEP_FILTER_CHECKPOINT_PATHS,
                    "feat: add project-authored step filter"),
    "notch-filter": (NOTCH_FILTER_CHECKPOINT_PATHS,
                     "feat: add project-authored notch filter"),
    "reverse-delay": (REVERSE_DELAY_CHECKPOINT_PATHS,
                      "feat: add project-authored reverse delay"),
    "ducking-delay": (DUCKING_DELAY_CHECKPOINT_PATHS,
                      "feat: add project-authored ducking delay"),
    "modulated-delay": (MODULATED_DELAY_CHECKPOINT_PATHS,
                        "feat: add project-authored modulated delay"),
    "filtered-delay": (FILTERED_DELAY_CHECKPOINT_PATHS,
                       "feat: add project-authored filtered delay"),
    "sweep-delay": (SWEEP_DELAY_CHECKPOINT_PATHS,
                    "feat: add project-authored swept delay"),
    "formant-filter": (FORMANT_FILTER_CHECKPOINT_PATHS,
                       "feat: add project-authored formant filter"),
    "fm9-formant-morph": (
        FM9_FORMANT_MORPH_CHECKPOINT_PATHS,
        "feat: add project-authored three-vowel formant mode",
    ),
    "fm9-formant-control-lfo": (
        FORMANT_CONTROL_LFO_CHECKPOINT_PATHS,
        "feat: add project-authored Formant Control LFO",
    ),
    "headrush-prime-drop-tune": (
        HEADRUSH_PRIME_DROP_TUNE_CHECKPOINT_PATHS,
        "feat: add project-authored Drop Tune workflow",
    ),
    "fender-stereo-flanger-phase": (
        FENDER_STEREO_FLANGER_PHASE_CHECKPOINT_PATHS,
        "feat: add project-authored stereo Flanger phase control",
    ),
    "fender-flanger-tap-division": (
        FENDER_FLANGER_TAP_DIVISION_CHECKPOINT_PATHS,
        "feat: add Flanger tempo sync and Filter mode",
    ),
    "fender-phaser-90-tap-division": (
        FENDER_PHASER_90_TAP_DIVISION_CHECKPOINT_PATHS,
        "feat: add Phaser 90 Tap Division tempo sync",
    ),
    "phaser-stage-controls": (
        PHASER_STAGE_COUNTS_STEREO_CHECKPOINT_PATHS,
        "feat: extend Phaser stages and stereo control",
    ),
    "fender-tremolo-lfo-clip": (
        FENDER_TREMOLO_LFO_CLIP_CHECKPOINT_PATHS,
        "feat: add project-authored Tremolo LFO Clip",
    ),
    "fender-tremolo-duty-cycle": (
        FENDER_TREMOLO_DUTY_CYCLE_CHECKPOINT_PATHS,
        "feat: add project-authored Tremolo Duty Cycle",
    ),
    "fender-memory-delay": (
        FENDER_MEMORY_DELAY_CHECKPOINT_PATHS,
        "feat: add independent Fender Memory Delay stereo timing",
    ),
    "fractal-source-correction": (
        FRACTAL_SOURCE_CORRECTION_CHECKPOINT_PATHS,
        "docs: correct Fractal Chorus source notes",
    ),
    "fractal-synth-output-level": (
        FRACTAL_SYNTH_OUTPUT_LEVEL_CHECKPOINT_PATHS,
        "feat: add Fractal Synth block output Level",
    ),
    "harmonic-resonator": (HARMONIC_RESONATOR_CHECKPOINT_PATHS,
                           "feat: add project-authored harmonic resonator"),
    "multiband-compressor": (MULTIBAND_COMPRESSOR_CHECKPOINT_PATHS,
                              "feat: add project-authored multiband compressor"),
    "bit-crusher": (BIT_CRUSHER_CHECKPOINT_PATHS,
                    "feat: add project-authored bit crusher"),
    "dimension-chorus": (DIMENSION_CHORUS_CHECKPOINT_PATHS,
                          "feat: add project-authored dimension chorus"),
    "triple-double-chorus": (TRIPLE_DOUBLE_CHORUS_CHECKPOINT_PATHS,
                              "feat: add categorized triple-double chorus"),
    "four-band-resonator": (FOUR_BAND_RESONATOR_CHECKPOINT_PATHS,
                            "feat: add categorized four-band resonator"),
    "fractal-resonator-input-gain": (
        FRACTAL_RESONATOR_INPUT_GAIN_CHECKPOINT_PATHS,
        "feat: add Fractal-inspired resonator input gain",
    ),
    "diatonic-harmonizer": (DIATONIC_HARMONIZER_CHECKPOINT_PATHS,
                            "feat: add categorized diatonic harmonizer"),
    "grain-delay": (GRAIN_DELAY_CHECKPOINT_PATHS,
                    "feat: add project-authored grain delay"),
    "pitch-arpeggiator": (PITCH_ARPEGGIATOR_CHECKPOINT_PATHS,
                           "feat: add project-authored pitch arpeggiator"),
    "pitch-feedback-delay": (PITCH_FEEDBACK_DELAY_CHECKPOINT_PATHS,
                             "feat: add project-authored pitch feedback delay"),
    "feedback-generator": (FEEDBACK_GENERATOR_CHECKPOINT_PATHS,
                           "feat: add project-authored feedback generator"),
    "feedback-generator-modes": (
        FEEDBACK_GENERATOR_MODES_CHECKPOINT_PATHS,
        "feat: extend project feedback generator intervals",
    ),
    "shimmer-reverb": (SHIMMER_REVERB_CHECKPOINT_PATHS,
                       "feat: add project-authored shimmer reverb"),
    "convolution-reverb": (CONVOLUTION_REVERB_CHECKPOINT_PATHS,
                           "feat: extend convolution reverb controls and tails"),
    "headrush-cverb-ten-second-ir": (
        HEADRUSH_CVERB_TEN_SECOND_IR_CHECKPOINT_PATHS,
        "feat: support ten-second stereo C-Verb IRs in browser",
    ),
    "mono-guitar-synth": (MONO_GUITAR_SYNTH_CHECKPOINT_PATHS,
                          "feat: add project-authored mono guitar synth"),
    "flagship-catalog": (FLAGSHIP_CATALOG_CHECKPOINT_PATHS,
                         "docs: verify flagship effect inventory sources"),
    "five-band-eq": (FIVE_BAND_EQ_CHECKPOINT_PATHS,
                     "feat: add project-authored five-band EQ"),
    "phrase-looper": (PHRASE_LOOPER_CHECKPOINT_PATHS,
                      "feat: add threshold-triggered looper recording"),
    "note-generator": (NOTE_GENERATOR_CHECKPOINT_PATHS,
                       "feat: add categorized note generator"),
    "resonant-delay": (RESONANT_DELAY_CHECKPOINT_PATHS,
                       "feat: add project-authored resonant delay"),
    "harmonic-tremolo": (HARMONIC_TREMOLO_CHECKPOINT_PATHS,
                         "feat: add project-authored harmonic tremolo"),
    "auto-swell-delay": (AUTO_SWELL_DELAY_CHECKPOINT_PATHS,
                          "feat: add project-authored auto-swell delay"),
    "shuffling-looper": (SHUFFLING_LOOPER_CHECKPOINT_PATHS,
                          "feat: add looper capacity and beat quantization"),
    "ten-tap-delay": (TEN_TAP_DELAY_CHECKPOINT_PATHS,
                      "feat: add project-authored Ten-Tap Delay"),
    "auto-pan": (AUTO_PAN_CHECKPOINT_PATHS,
                 "feat: add project-authored auto-pan"),
    "megatap-delay": (MEGATAP_DELAY_CHECKPOINT_PATHS,
                      "feat: add project-authored Megatap delay"),
    "de-esser": (DE_ESSER_CHECKPOINT_PATHS,
                 "feat: add project-authored De-Esser"),
    "dual-engine-distortion": (
        PUGILIST_CHECKPOINT_PATHS,
        "feat: add project-authored dual-engine distortion",
    ),
    "vibe": (
        VIBE_CHECKPOINT_PATHS,
        "feat: add project-authored Vibe modulation",
    ),
    "multi-delay": (MULTI_DELAY_CHECKPOINT_PATHS,
                    "feat: add Multi-Delay time LFOs"),
    "porta-preamp": (PORTA_PREAMP_CHECKPOINT_PATHS,
                     "feat: add categorized project-authored Porta Preamp"),
    "pitch-sequence": (PITCH_SEQUENCE_CHECKPOINT_PATHS,
                       "feat: add categorized project-authored Pitch Sequence"),
    "rhythm-tap-delay": (RHYTHM_TAP_DELAY_CHECKPOINT_PATHS,
                         "feat: add project-authored Rhythm Tap delay"),
    "plex-delay": (PLEX_DELAY_CHECKPOINT_PATHS,
                   "feat: add Plex Delay kill dry control"),
    "flagship-delays": (
        FLAGSHIP_DELAYS_CHECKPOINT_PATHS,
        "feat: add flagship delay controls",
    ),
    "enhancer": (ENHANCER_CHECKPOINT_PATHS,
                 "feat: add categorized stereo enhancer"),
    "poly-sustain": (POLY_SUSTAIN_CHECKPOINT_PATHS,
                     "feat: add categorized Poly Sustain-inspired hold"),
    "step-filter-delay": (
        STEP_FILTER_DELAY_CHECKPOINT_PATHS,
        "feat: add categorized Step Filter Delay",
    ),
    "volume-pan": (
        VOLUME_PAN_CHECKPOINT_PATHS,
        "feat: add categorized Volume/Pan utility",
    ),
    "stereo-filter": (
        STEREO_FILTER_CHECKPOINT_PATHS,
        "feat: add categorized Stereo Filter",
    ),
    "synth-texture-reverb": (
        SYNTH_TEXTURE_REVERB_CHECKPOINT_PATHS,
        "feat: add Synth Texture Reverb",
    ),
    "step-tremolo": (
        STEP_TREMOLO_CHECKPOINT_PATHS,
        "feat: add categorized Step Tremolo",
    ),
    "stadium-tap-reset": (
        (
            "FLAGSHIP_EFFECT_COMPARISON.md",
            "IMPLEMENTATION_CHECKLIST.md",
            "LATENCY_AND_QUALITY.md",
            "RESEARCH.md",
            "include/tabletfx/effect.hpp",
            "include/tabletfx/effects/rotary_speaker.hpp",
            "include/tabletfx/effects/tremolo.hpp",
            "research-state.json",
            "scripts/publish_checkpoint.py",
            "scripts/web.py",
            "src/effects/rotary_speaker.cpp",
            "src/effects/tremolo.cpp",
            "src/web/wasm_chain.cpp",
            "tests/test_rotary_speaker.cpp",
            "tests/test_tremolo.cpp",
            "web/app.js",
            "web/audio-worklet.js",
            "web/index.html",
        ),
        "feat: add Stadium TAP modulation reset",
    ),
    "fractal-chorus-tempo": (
        FRACTAL_CHORUS_TEMPO_CHECKPOINT_PATHS,
        "feat: add project-authored Chorus tone controls",
    ),
    "fractal-chorus-voice-count": (
        FRACTAL_CHORUS_VOICE_COUNT_CHECKPOINT_PATHS,
        "feat: add project-authored Chorus voice count",
    ),
    "fractal-chorus-delay-range": (
        FRACTAL_CHORUS_DELAY_RANGE_CHECKPOINT_PATHS,
        "feat: add Chorus minimum delay and range controls",
    ),
    "celestial-reverb": (CELESTIAL_REVERB_CHECKPOINT_PATHS,
                         "feat: add project-authored Celestial Reverb"),
    "cloud-reverb": (CLOUD_REVERB_CHECKPOINT_PATHS,
                     "feat: add project-authored Cloud Reverb"),
    "fractal-tzf": (FRACTAL_TZF_CHECKPOINT_PATHS,
                    "feat: add project-authored manual through-zero flanger"),
    "fractal-tzf-auto": (
        FRACTAL_TZF_AUTO_CHECKPOINT_PATHS,
        "feat: add project-authored through-zero flanger modes",
    ),
    "mercator-dist": (MERCATOR_DIST_CHECKPOINT_PATHS,
                      "feat: add project-authored three-stage distortion"),
    "fractal-three-voice-synth": (
        FRACTAL_THREE_VOICE_SYNTH_CHECKPOINT_PATHS,
        "feat: add Fractal Synth Balance control",
    ),
    "fractal-surround-delay": (
        FRACTAL_SURROUND_DELAY_CHECKPOINT_PATHS,
        "feat: add project-authored Fractal Surround Delay",
    ),
    "fractal-plex-shift": (
        FRACTAL_PLEX_SHIFT_CHECKPOINT_PATHS,
        "feat: add project-authored Plex Shift subset",
    ),
    "fractal-ring-mod-tracking": (
        FRACTAL_RING_MOD_TRACKING_CHECKPOINT_PATHS,
        "feat: add project-authored ring mod pitch tracking",
    ),
    "fractal-peq-types-solo": (
        FRACTAL_PEQ_TYPES_SOLO_CHECKPOINT_PATHS,
        "feat: add project-authored PEQ variants and solo",
    ),
    "fractal-filter-auto-wah": (
        FRACTAL_FILTER_AUTO_WAH_CHECKPOINT_PATHS,
        "feat: add categorized Fractal Auto-Wah",
    ),
    "fractal-filter-envelope": (
        FRACTAL_FILTER_ENVELOPE_CHECKPOINT_PATHS,
        "feat: add project-authored Envelope Filter",
    ),
    "fractal-filter-ladder": (
        FRACTAL_FILTER_LADDER_CHECKPOINT_PATHS,
        "feat: add project-authored Touch-Wah filter mode",
    ),
    "chromatic-pitch-delay": (
        CHROMATIC_PITCH_DELAY_CHECKPOINT_PATHS,
        "feat: add chromatic pitch delay and wide arpeggiator range",
    ),
    "octobot": (
        OCTOBOT_CHECKPOINT_PATHS,
        "feat: add project-authored Octobot effect",
    ),
    "am-ring-mod": (
        AM_RING_MOD_CHECKPOINT_PATHS,
        "feat: add project-authored AM ring modulation",
    ),
    "tape-echo": (
        TAPE_ECHO_CHECKPOINT_PATHS,
        "feat: add independent stereo Tape Echo timing",
    ),
    "octave-fuzz": (
        OCTAVE_FUZZ_CHECKPOINT_PATHS,
        "feat: add project-authored Octave Fuzz",
    ),
    "fractal-xvr": (
        FRACTAL_XVR_CHECKPOINT_PATHS,
        "feat: add project-authored stereo crossover",
    ),
    "asheville-pattrn": (
        ASHEVILLE_PATTRN_CHECKPOINT_PATHS,
        "feat: add project-authored Asheville Pattrn",
    ),
    "rock-box-dist": (
        ROCK_BOX_DIST_CHECKPOINT_PATHS,
        "feat: add categorized Rock Box Dist processor",
    ),
    "rock-box-boost": (
        ROCK_BOX_BOOST_CHECKPOINT_PATHS,
        "feat: add categorized Rock Box Boost processor",
    ),
    "stereo-panner": (
        STEREO_PANNER_CHECKPOINT_PATHS,
        "feat: add categorized Fractal-style stereo panner",
    ),
    "fender-studio-delay-pan": (
        FENDER_STUDIO_DELAY_PAN_CHECKPOINT_PATHS,
        "feat: add project-authored Studio Pan Delay",
    ),
    "fender-studio-delay-repeat-eq": (
        FENDER_STUDIO_DELAY_REPEAT_EQ_CHECKPOINT_PATHS,
        "feat: add Studio Delay repeat cut controls",
    ),
    "fractal-flanger-lfo-high-cut": (
        FRACTAL_FLANGER_LFO_HIGH_CUT_CHECKPOINT_PATHS,
        "feat: add Fractal flanger LFO high cut",
    ),
    "fender-volume-pedal-mute": (
        FENDER_VOLUME_PEDAL_MUTE_CHECKPOINT_PATHS,
        "fix: fully mute volume pedal at heel",
    ),
    "headrush-bbd-mode": (
        HEADRUSH_BBD_MODE_CHECKPOINT_PATHS,
        "feat: add project-authored BBD delay modes",
    ),
    "deluxe-looper": (
        DELUXE_LOOPER_CHECKPOINT_PATHS,
        "feat: add project-authored Deluxe Looper",
    ),
    "xr1-cabinet-ir": (
        XR1_CABINET_IR_CHECKPOINT_PATHS,
        "feat: add categorized Cabinet IR loader",
    ),
    "xr1-global-eq": (
        XR1_GLOBAL_EQ_CHECKPOINT_PATHS,
        "feat: add categorized XR1-inspired Global EQ",
    ),
    "fractal-octave-divider": (
        FRACTAL_OCTAVE_DIVIDER_CHECKPOINT_PATHS,
        "feat: add categorized Fractal-inspired Octave Divider",
    ),
    "line6-double-take": (
        LINE6_DOUBLE_TAKE_CHECKPOINT_PATHS,
        "feat: add categorized Double Take modulation",
    ),
    "fender-eq5-graphic": (
        FENDER_EQ5_GRAPHIC_CHECKPOINT_PATHS,
        "feat: add categorized Fender EQ5 Graphic",
    ),
    "fractal-optical-tremolo": (
        FRACTAL_OPTICAL_TREMOLO_CHECKPOINT_PATHS,
        "feat: add categorized Optical Tremolo variants",
    ),
    "fractal-bias-trem": (
        FRACTAL_BIAS_TREM_CHECKPOINT_PATHS,
        "feat: add categorized Bias Trem processor",
    ),
    "fender-vibratone": (
        FENDER_VIBRATONE_CHECKPOINT_PATHS,
        "feat: add categorized Fender Vibratone-inspired effect",
    ),
    "fender-universe-vibe": (
        FENDER_UNIVERSE_VIBE_CHECKPOINT_PATHS,
        "feat: add categorized Uni-Verse Vibe controls",
    ),
    "line6-four-osc-generator": (
        LINE6_FOUR_OSC_GENERATOR_CHECKPOINT_PATHS,
        "feat: add categorized 4 OSC Generator source",
    ),
    "line6-poly-detune": (
        LINE6_POLY_DETUNE_CHECKPOINT_PATHS,
        "feat: add categorized Poly Detune-inspired modulation",
    ),
    "fractal-poly-pitch-range": (
        FRACTAL_POLY_PITCH_RANGE_CHECKPOINT_PATHS,
        "feat: expose Fractal-range poly pitch transpose",
    ),
    "fractal-diatonic-custom-scale": (
        FRACTAL_DIATONIC_CUSTOM_SCALE_CHECKPOINT_PATHS,
        "feat: add categorized custom-scale harmonizer mode",
    ),
    "fender-pedal-shifter": (
        FENDER_PEDAL_SHIFTER_CHECKPOINT_PATHS,
        "feat: add categorized expression-controlled pitch sweep",
    ),
    "fender-pedal-detune": (
        FENDER_PEDAL_DETUNE_CHECKPOINT_PATHS,
        "feat: add categorized Fender-style pedal detune",
    ),
    "fractal-touch-wah-mix": (
        FRACTAL_TOUCH_WAH_MIX_CHECKPOINT_PATHS,
        "feat: add project-authored Touch-Wah Mix mode",
    ),
    "flagship-control-routing": (
        FLAGSHIP_CONTROL_ROUTING_CHECKPOINT_PATHS,
        "feat: add flagship filter and looper controls",
    ),
    "stadium-mutant-filter": (
        STADIUM_MUTANT_FILTER_CHECKPOINT_PATHS,
        "feat: add project-authored Mutant Filter effect",
    ),
    "stadium-seven-band-peq": (
        STADIUM_SEVEN_BAND_PEQ_CHECKPOINT_PATHS,
        "feat: add categorized seven-band parametric EQ",
    ),
    "fractal-chromatic-harmonizer": (
        FRACTAL_CHROMATIC_HARMONIZER_CHECKPOINT_PATHS,
        "feat: add project-authored four-voice chromatic harmonizer",
    ),
    "fractal-diatonic-harmonizer": (
        FRACTAL_DIATONIC_HARMONIZER_CHECKPOINT_PATHS,
        "feat: add project-authored diatonic harmonizer",
    ),
    "stadium-delay-trails": (
        STADIUM_DELAY_TRAILS_CHECKPOINT_PATHS,
        "feat: add optional delay tails on bypass",
    ),
    "line6-stadium-3osc-research": (
        LINE6_STADIUM_3OSC_RESEARCH_CHECKPOINT_PATHS,
        "docs: audit Stadium 3 OSC Synth model controls",
    ),
    "fender-pitch-sequence-audit": (
        FENDER_PITCH_SEQUENCE_AUDIT_CHECKPOINT_PATHS,
        "perf: benchmark project-authored pitch sequence",
    ),
    "fender-virtual-capo-mix": (
        FENDER_VIRTUAL_CAPO_MIX_CHECKPOINT_PATHS,
        "feat: add project-authored Virtual Capo Mix",
    ),
}

PARTIAL_CHECKPOINT_HUNKS = {
    "fender-harmonic-tremolo-mode": {
        "CMakeLists.txt": ("fender_harmonic_tremolo_mode_bench",),
        "EFFECTS_MATRIX.md": (
            "Current Fender Tone Master Pro Harmonic Tremolo Mode Switch checkpoint",
            "The existing Modulation picker ID 63 adds a 6G4/6G4A selector",
        ),
        "FLAGSHIP_EFFECT_COMPARISON.md": (
            "Modulation / harmonic tremolo",
            "current firmware page lists **v1.8.87 (2026-11-23)**",
            "current firmware page lists v1.8.87 (2026-11-23)",
        ),
        "IMPLEMENTATION_CHECKLIST.md": (
            "Fender Tone Master Pro Harmonic Tremolo Mode Switch",
            "6G4/6G4A selector",
        ),
        "LATENCY_AND_QUALITY.md": ("Fender Tone Master Pro Harmonic Tremolo mode switch",),
        "RESEARCH.md": (
            "Mode Switch integration (2026-11-27)",
            "At the original 2026-11-22 check, the current page entry was v1.8.85",
        ),
        "make/publish.mk": ("test-fender-harmonic-tremolo-mode", "fender-harmonic-tremolo-mode"),
        "research-state.json": (
            "Fender Tone Master Pro Harmonic Tremolo Mode Switch",
            '"next_device": "XRecer XR1"',
            '"previous_checkpoint_commit": "a38ed39233d7aa27b45174110b1de8fe7bfe9944"',
            "make test and make diff-check pass; no GitHub workflow files changed.",
        ),
        "scripts/publish_checkpoint.py": (
            "FENDER_HARMONIC_TREMOLO_MODE_CHECKPOINT_PATHS",
            '"fender-harmonic-tremolo-mode": (',
            '"fender-harmonic-tremolo-mode": {',
        ),
        "scripts/run_cmake.py": ("bench_fender_harmonic_tremolo_mode", "bench-fender-harmonic-tremolo-mode"),
        "scripts/web.py": ("test_fender_harmonic_tremolo_mode", "test-fender-harmonic-tremolo-mode"),
        "src/web/wasm_chain.cpp": (
            "set_mode(mode == 1U",
        ),
        "web/app.js": ("runFenderHarmonicTremoloModeBrowserSmokeTest", "harmonicTremoloMode"),
        "web/audio-worklet.js": ("[3, 0.65, 700, 0, 0, 120, 1, 1, 10, 0]",),
        "web/index.html": ("harmonic-tremolo-mode", "1963 6G4A"),
    },
    "fractal-vco-response": {
        "CMakeLists.txt": ("fractal_flanger_vco_bench",),
        "EFFECTS_MATRIX.md": ("Fractal FM9-family Flanger VCO Response checkpoint",),
        "FLAGSHIP_EFFECT_COMPARISON.md": ("## Fractal FM9-family Through-Zero Flanger VCO Response comparison",),
        "IMPLEMENTATION_CHECKLIST.md": ("## Fractal FM9-family Flanger VCO Response",),
        "LATENCY_AND_QUALITY.md": ("## Fractal FM9-family Flanger VCO Response",),
        "RESEARCH.md": ("## Fractal FM9-family Through-Zero Flanger VCO Response",),
        "include/tabletfx/effects/manual_thru_zero_flanger.hpp": ("FlangerVcoResponse", "vco_exponent"),
        "make/publish.mk": ("fractal-vco-response", "bench-fractal-flanger-vco"),
        "research-state.json": (
            "Fractal FM9-family Through-Zero Flanger VCO Response",
            '"next_device": "Fender Tone Master Pro"',
            '"previous_checkpoint_commit": "0356aa96e83c691bf24925905d65590254cf05b1"',
        ),
        "scripts/publish_checkpoint.py": (
            "FRACTAL_VCO_RESPONSE_CHECKPOINT_PATHS",
            '"fractal-vco-response": (',
            '"fractal-vco-response": {',
            "Checkpoint-untracked-recovery",
        ),
        "scripts/run_cmake.py": ("bench_fractal_flanger_vco", "bench-fractal-flanger-vco"),
        "src/effects/manual_thru_zero_flanger.cpp": ("apply_vco_response", "vco_response"),
        "src/web/wasm_chain.cpp": ("configure_manual_thru_zero_flanger", "parameters.vco_exponent"),
        "tests/test_manual_thru_zero_flanger.cpp": ("test_vco_response_curves_and_neutral_exponent", "vco_exponent"),
        "web/app.js": ("manualThruZeroFlangerControls", "vcoResponseRms"),
        "web/audio-worklet.js": (
            "0.34, 8, 5, 0.5, 0, 3, 0.5, 10, 2, 0.25, 5, 0, 180, 0, 1",
        ),
        "web/index.html": ("manual-tzf-vco-response", "VCO Response · project curve mapping"),
    },
    "fractal-flanger-lfo-bypass-reset": {
        "FLAGSHIP_EFFECT_COMPARISON.md": ("### LFO Bypass Reset (2026-11-29)",),
        "IMPLEMENTATION_CHECKLIST.md": ("Through-Zero Flanger LFO Bypass Reset",),
        "LATENCY_AND_QUALITY.md": ("### LFO Bypass Reset — 2026-11-29",),
        "include/tabletfx/effects/manual_thru_zero_flanger.hpp": (
            "bool lfo_bypass_reset = false;",
            "kLfoBypassResetPhaseDegrees = 0.0F",
        ),
        "make/publish.mk": ("PUBLISH_CHECKPOINTS += fractal-flanger-lfo-bypass-reset",),
        "research-state.json": (
            "Fractal FM9-family Through-Zero Flanger LFO Bypass Reset",
            "LFO Quantize/Auto Depth",
        ),
        "scripts/publish_checkpoint.py": (
            "FRACTAL_FLANGER_LFO_BYPASS_RESET_CHECKPOINT_PATHS",
            '"fractal-flanger-lfo-bypass-reset": (',
            '"fractal-flanger-lfo-bypass-reset": {',
        ),
        "src/effects/manual_thru_zero_flanger.cpp": (
            "parameters_.lfo_bypass_reset",
            "kLfoBypassResetPhaseDegrees / 360.0F",
        ),
        "src/web/wasm_chain.cpp": ("parameters.lfo_bypass_reset = values[16] >= 0.5F;",),
        "tests/test_manual_thru_zero_flanger.cpp": (
            "LFO Bypass Reset should restart at the project-selected 0-degree phase on enable",
        ),
        "web/app.js": ("captureBypassReenable", "bypassResetRms"),
        "web/audio-worklet.js": ("values.length !== 17",),
        "web/index.html": ("manual-tzf-lfo-bypass-reset",),
    },
    "headrush-phaser-stereo": {
        "CMakeLists.txt": ("headrush_phaser_stereo_bench",),
        "EFFECTS_MATRIX.md": (
            "Current HeadRush Prime Orange Phaser Stereo checkpoint",
        ),
        "FLAGSHIP_EFFECT_COMPARISON.md": (
            "## HeadRush Prime Orange Phaser Stereo control",
        ),
        "IMPLEMENTATION_CHECKLIST.md": (
            "## HeadRush Prime Orange Phaser Stereo control",
        ),
        "LATENCY_AND_QUALITY.md": (
            "## HeadRush Prime Orange Phaser Stereo project control",
        ),
        "RESEARCH.md": (
            "## HeadRush Prime Orange Phaser Stereo control",
        ),
        "include/tabletfx/effects/phaser.hpp": ("bool stereo = true;",),
        "make/publish.mk": ("headrush-phaser-stereo",),
        "research-state.json": (
            "HeadRush Prime Orange Phaser Stereo control",
        ),
        "scripts/publish_checkpoint.py": (
            "HEADRUSH_PHASER_STEREO_CHECKPOINT_PATHS",
            '"headrush-phaser-stereo": (',
            '"headrush-phaser-stereo": {',
        ),
        "scripts/run_cmake.py": ("bench_headrush_phaser_stereo",),
        "src/effects/phaser.cpp": ("!parameters_.stereo",),
        "src/web/wasm_chain.cpp": (
            "std::uint32_t tap_division, std::uint32_t stereo",
            "parameters.stereo = stereo != 0U;",
        ),
        "tests/test_phaser.cpp": ("test_stereo_toggle_and_default_compatibility",),
        "web/app.js": (
            "phaserStereo",
            "projectStereoControl",
        ),
        "web/audio-worklet.js": ("phaserWithStereo",),
        "web/index.html": (
            "phaser-stereo",
            "HeadRush Prime · project-authored control roles",
        ),
    },
    "pitch-ring-mod": {
        "CMakeLists.txt": ("pitch_ring_mod",),
        "EFFECTS_MATRIX.md": (
            "Current Line 6 Helix Stadium Pitch Ring Mod checkpoint",
        ),
        "FLAGSHIP_EFFECT_COMPARISON.md": (
            "## Line 6 Helix Stadium Pitch Ring Mod",
        ),
        "IMPLEMENTATION_CHECKLIST.md": (
            "## Line 6 Helix Stadium Pitch Ring Mod",
        ),
        "LATENCY_AND_QUALITY.md": (
            "## Line 6 Helix Stadium Pitch Ring Mod project effect",
        ),
        "Makefile": ("bench-pitch-ring-mod", "test-pitch-ring-mod"),
        "RESEARCH.md": (
            "## Line 6 Helix Stadium Pitch Ring Mod source",
        ),
        "include/tabletfx/effects.hpp": ("pitch_ring_mod.hpp",),
        "make/publish.mk": ("pitch-ring-mod",),
        "research-state.json": (
            "Line 6 Helix Stadium Pitch Ring Mod",
            "Fender Tone Master Pro Modulated Large Hall",
            "Drum Machine controls and project-authored categorized generator",
        ),
        "scripts/publish_checkpoint.py": (
            "PITCH_RING_MOD_CHECKPOINT_PATHS",
            '"pitch-ring-mod": (',
            '"pitch-ring-mod": {',
        ),
        "scripts/run_cmake.py": ("pitch-ring-mod",),
        "scripts/web.py": ("pitch_ring_mod", "pitch-ring-mod"),
        "src/web/wasm_chain.cpp": (
            "pitch_ring_mod",
            "pitch-ring-mod",
        ),
        "web/app.js": ("pitchRingMod", "Pitch Ring Mod"),
        "web/audio-worklet.js": (
            "pitch-ring-mod",
            "pitchRingMod",
        ),
        "web/index.html": ("pitch-ring-mod", "Pitch Ring Mod"),
    },
    "tone-master-modulated-large-hall": {
        "CMakeLists.txt": ("tone_master_modulated_large_hall",),
        "EFFECTS_MATRIX.md": (
            "Current Fender Tone Master Pro Modulated Large Hall checkpoint",
        ),
        "FLAGSHIP_EFFECT_COMPARISON.md": (
            "Research snapshot: **2026-11-27**",
            "## Fender Tone Master Pro Modulated Large Hall",
        ),
        "IMPLEMENTATION_CHECKLIST.md": (
            "## Fender Tone Master Pro Modulated Large Hall",
        ),
        "LATENCY_AND_QUALITY.md": (
            "## Fender Tone Master Pro Modulated Large Hall project effect",
        ),
        "RESEARCH.md": (
            "## Fender Tone Master Pro Modulated Large Hall source",
        ),
        "include/tabletfx/effects.hpp": (
            "tone_master_modulated_large_hall.hpp",
        ),
        "make/publish.mk": (
            ".PHONY: publish-tone-master-modulated-large-hall-plan stage-tone-master-modulated-large-hall",
            "publish-tone-master-modulated-large-hall-plan:",
            "stage-tone-master-modulated-large-hall:",
        ),
        "research-state.json": (
            "Fender Tone Master Pro Modulated Large Hall",
        ),
        "scripts/publish_checkpoint.py": (
            "TONE_MASTER_MODULATED_LARGE_HALL_CHECKPOINT_PATHS",
            '"tone-master-modulated-large-hall": (',
            "Minimal-context checkpoint patches",
            "Keep context lines so Git anchors each selected edit",
            "Show the exact checkpoint patch before publication",
            "Validate staged minimal-context hunks",
        ),
        "scripts/run_cmake.py": ("tone_master_modulated_large_hall",),
        "scripts/web.py": ("tone_master_modulated_large_hall",),
        "src/web/wasm_chain.cpp": (
            "tone_master_modulated_large_hall",
            "effects_.size() + 27",
        ),
        "web/app.js": (
            "toneMasterModulatedLargeHall",
            "Modulated Large Hall",
        ),
        "web/audio-worklet.js": (
            "tone-master-modulated-large-hall",
            "configureToneMasterModulatedLargeHall",
        ),
        "web/index.html": (
            "tone-master-modulated-large-hall",
            "Modulated Large Hall",
        ),
    },
    "fender-3d-chorus": {
        "make/publish.mk": ("PUBLISH_CHECKPOINTS += fender-3d-chorus",),
    },
    "stadium-delay-trails": {
        "make/publish.mk": ("PUBLISH_CHECKPOINTS += stadium-delay-trails",),
    },
    "fractal-synth-output-level": {
        "make/publish.mk": ("PUBLISH_CHECKPOINTS += fractal-synth-output-level",),
    },
    "fractal-surround-delay": {
        "make/publish.mk": (
            "PUBLISH_CHECKPOINTS += fractal-surround-delay",
            "bench-fractal-surround-delay",
            "test-fractal-surround-delay",
        ),
        "scripts/publish_checkpoint.py": (
            "FRACTAL_SURROUND_DELAY_CHECKPOINT_PATHS",
            '"fractal-surround-delay": (',
            "Fractal Surround Delay wires",
            "Fractal Surround Delay checkpoint recovery",
            "bench-fractal-surround-delay",
            '"CMakeLists.txt"',
            '"include/tabletfx/effects.hpp"',
        ),
        "src/web/wasm_chain.cpp": (
            "FractalSurroundDelay",
            "effects_.size() + 24",
            "global_mix_enabled",
        ),
        "scripts/run_cmake.py": ("fractal_surround_delay",),
        "scripts/web.py": ("fractal_surround_delay",),
        "web/app.js": (
            "fractalSurroundDelay: [375, 100, 100, 35, 35, 100, 50, 100, 25, 0, 0, 0]",
            "fractalSurroundDelayGlobalMixEnabled",
            "const completeValues = [...values, globalMixEnabled, globalMixOffset];",
            "async function runFractalSurroundDelayBrowserSmokeTest",
            'selftest") === "fractal-surround-delay"',
        ),
        "web/audio-worklet.js": (
            "fractal-surround-delay",
            "message.value.length === 12",
        ),
        "web/index.html": (
            "fractal-surround-time-ms",
            "Fractal FM9-family Surround Delay controls",
            "fractal-surround-global-mix-enabled",
            "fractal-surround-global-mix-offset",
        ),
        "EFFECTS_MATRIX.md": ("## Fractal FM9-family Surround Delay",),
        "FLAGSHIP_EFFECT_COMPARISON.md": (
            "now supports an optional, default-off Global Mix offset",
            "- [x] Fractal FM9-family Surround Delay Global Mix follow-up",
            "## Fractal FM9-family Global Mix — Surround Delay subset",
        ),
        "IMPLEMENTATION_CHECKLIST.md": (
            "## Fractal FM9-family Surround Delay",
        ),
        "LATENCY_AND_QUALITY.md": (
            "## Fractal FM9-family Surround Delay",
        ),
        "RESEARCH.md": ("## Fractal FM9-family Surround Delay",),
        "research-state.json": (
            "Fractal FM9-family Global Mix — Surround Delay subset",
            "Audit the existing Megatap Delay",
        ),
    },
    "fractal-plex-shift": {
        "make/publish.mk": ("PUBLISH_CHECKPOINTS += fractal-plex-shift",),
        "scripts/publish_checkpoint.py": (
            "FRACTAL_PLEX_SHIFT_CHECKPOINT_PATHS",
            '"fractal-plex-shift": (',
            '"fractal-plex-shift": {',
        ),
        "CMakeLists.txt": ("fractal_plex_shift",),
        "src/web/wasm_chain.cpp": (
            "configure_plex_shift",
            "configure_plex_shift_line",
            "tf_chain_set_plex_shift",
            "tf_chain_set_plex_shift_line",
        ),
        "scripts/run_cmake.py": ("fractal_plex_shift",),
        "scripts/web.py": ("_tf_chain_set_plex_shift",),
        "web/app.js": (
            "runPlexDelayBrowserSmokeTest",
            "pitchShiftEnabled",
            "shiftDifferenceRms",
            "pitchShiftSemitones",
        ),
        "web/audio-worklet.js": (
            "_tf_chain_set_plex_shift",
            "_tf_chain_set_plex_shift_line",
            "pitchShiftSemitones",
        ),
        "web/index.html": (
            "plex-delay-type",
            "pitchShiftSemitones",
            "Master Pitch · scales shifts",
        ),
        "EFFECTS_MATRIX.md": ("Current Fractal FM9-family Plex Shift checkpoint",),
        "FLAGSHIP_EFFECT_COMPARISON.md": (
            "Current Fractal FM9-family Plex Shift checkpoint",
            "Fractal FM9-family Plex Shift: rechecked",
            "existing Plex Matrix Delay row at ID 76 now has",
        ),
        "IMPLEMENTATION_CHECKLIST.md": (
            "## Fractal FM9-family Plex Shift",
        ),
        "LATENCY_AND_QUALITY.md": (
            "## Fractal FM9-family Plex Shift project subset",
        ),
        "RESEARCH.md": ("## Fractal FM9-family Plex Shift",),
        "research-state.json": ("Fractal FM9-family Plex Shift",),
    },
    "fender-memory-delay": {
        "EFFECTS_MATRIX.md": (
            "## Fender Tone Master Pro Memory Delay",
            "linked stereo timing by default",
        ),
        "FLAGSHIP_EFFECT_COMPARISON.md": (
            "Memory Delay control roles are represented at Delay picker ID 118",
            "Fender Tone Master Pro Memory Delay: categorized Delay picker ID 118",
        ),
        "IMPLEMENTATION_CHECKLIST.md": (
            "## Fender Tone Master Pro — Memory Delay",
            "Add a project-authored Memory Delay in Delay at picker ID 118",
        ),
        "LATENCY_AND_QUALITY.md": (
            "## Fender Tone Master Pro Memory Delay",
            "Independent stereo timing",
        ),
        "RESEARCH.md": (
            "Stereo Memory Delay has separate left/right times and tap divisions.",
        ),
        "include/tabletfx/effects/modulated_delay.hpp": (
            "input_gain_db",
            "grit_percent",
            "ModulatedDelayMode::vibrato",
            "spillover",
            "right_time_ms",
            "independent_stereo_times",
        ),
        "make/publish.mk": (
            "publish-fender-memory-delay-plan:",
            "stage-fender-memory-delay:",
            "publish-fender-memory-delay:",
            "test-fender-memory-delay:",
            "bench-fender-memory-delay:",
        ),
        "scripts/run_cmake.py": ("fender_memory_delay", "bench-fender-memory-delay"),
        "src/effects/modulated_delay.cpp": (
            "current_input_gain_",
            "current_grit_amplitude_",
            "process_bypassed",
            "current_right_time_samples_",
            "right_time_ms",
        ),
        "src/web/wasm_chain.cpp": (
            "fender_memory_delay_",
            "_tf_chain_set_fender_memory_delay",
            "effect_id == 118",
        ),
        "tests/test_modulated_delay.cpp": (
            "test_memory_delay_gain_only_changes_the_recorded_wet_input",
            "test_memory_delay_spillover_keeps_the_dry_path_and_stops_recording",
            "test_stereo_memory_delay_times_are_independent_only_when_enabled",
        ),
        "web/app.js": (
            "fenderMemoryDelay",
            "fender-memory-delay",
            "memoryDelay",
            "Memory Delay",
        ),
        "web/audio-worklet.js": ("fender-memory-delay",),
        "web/index.html": (
            "fender-memory-delay",
            "Memory Delay controls",
            "Memory Delay · project-authored Fender control roles",
            "fender-memory-delay-independent-stereo",
            "fender-memory-delay-right-time-ms",
        ),
    },
    "tone-master-small-hall": {
        "make/publish.mk": (
            "PUBLISH_CHECKPOINTS += tone-master-small-hall",
            "unstage-%:",
        ),
        "scripts/publish_checkpoint.py": (
            "TONE_MASTER_SMALL_HALL_CHECKPOINT_PATHS",
            '"tone-master-small-hall": (',
            '"tone-master-small-hall": {',
            "def unstage(",
        ),
        "src/web/wasm_chain.cpp": (
            "ToneMasterSmallHall",
            "tone_master_small_hall",
            "effects_.size() + 26",
            "effect_id == 119",
        ),
        "scripts/run_cmake.py": ("tone_master_small_hall",),
        "scripts/web.py": ("tone_master_small_hall",),
        "web/app.js": (
            "toneMasterSmallHall",
            "Modulated Small Hall",
            "119 ordered",
        ),
        "web/audio-worklet.js": (
            "tone-master-small-hall",
            "configureToneMasterSmallHall",
        ),
        "web/index.html": (
            "tone-master-small-hall",
            "Modulated Small Hall",
        ),
        "EFFECTS_MATRIX.md": ("## Fender Tone Master Pro Modulated Small Hall",),
        "FLAGSHIP_EFFECT_COMPARISON.md": (
            "Modulated Small Hall",
            "Fractal FM9-family Plex Shift",
        ),
        "IMPLEMENTATION_CHECKLIST.md": (
            "## Fender Tone Master Pro — Modulated Small Hall",
        ),
        "LATENCY_AND_QUALITY.md": ("## Fender Tone Master Pro Modulated Small Hall",),
        "RESEARCH.md": ("Tone Master Pro Model Guide", "Modulated Small Hall"),
        "research-state.json": ("Fender Tone Master Pro Modulated Small Hall",),
    },
}

PARTIAL_CHECKPOINT_HUNKS["headrush-phase-invert"] = {
    "CMakeLists.txt": ("tabletfx_phase_invert_tests", "headrush_phase_invert_bench"),
    "EFFECTS_MATRIX.md": ("## HeadRush Prime per-block Phase Invert",),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("HeadRush Prime per-block Phase Invert control",),
    "IMPLEMENTATION_CHECKLIST.md": ("HeadRush Prime — per-block Phase Invert",),
    "LATENCY_AND_QUALITY.md": ("HeadRush Prime Phase Invert project control",),
    "RESEARCH.md": ("HeadRush Prime per-block Phase Invert (2026-11-27)",),
    "make/publish.mk": ("test-headrush-phase-invert", "headrush-phase-invert"),
    "research-state.json": (
        "HeadRush Prime per-block Phase Invert",
        "Audit the current exact-model documentation and firmware source",
    ),
    "scripts/publish_checkpoint.py": (
        "HEADRUSH_PHASE_INVERT_CHECKPOINT_PATHS",
        '"headrush-phase-invert": (',
        'PARTIAL_CHECKPOINT_HUNKS[\"headrush-phase-invert\"]',
    ),
    "scripts/run_cmake.py": ("bench_headrush_phase_invert", "bench-headrush-phase-invert"),
    "scripts/web.py": (
        "headrush_phase_invert_only",
        "test_headrush_phase_invert",
        "test-headrush-phase-invert",
    ),
    "src/web/wasm_chain.cpp": (
        "#include \"tabletfx/effects/phase_invert.hpp\"",
        "set_phase_invert",
        "phase_inverted(index)",
        "phase_invert_.process",
        "phase_invert_flags_",
    ),
    "web/app.js": (
        "const phaseInvertByEffect",
        "function populatePhaseInvertTargets()",
        "phaseInvert: testOptions?.phaseInvert",
        "phaseInvertEnabled.addEventListener",
        "runHeadRushPhaseInvertBrowserSmokeTest",
        "phase-invert-target",
    ),
    "web/audio-worklet.js": (
        "this.phaseInvert = config.phaseInvert",
        "phase-invert-error",
    ),
    "web/index.html": ("HeadRush Prime Advanced Block Edit", "phase-invert-target"),
}

def git(*args: str, capture: bool = True) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=capture, text=True, check=False
    )
    if result.returncode != 0:
        detail = "\n".join(
            part.strip() for part in (result.stdout, result.stderr)
            if part and part.strip()
        )
        raise SystemExit(detail or f"git {' '.join(args)} failed with status {result.returncode}")
    return result.stdout if capture else ""


def _muff_fuzz_repair_remote_state(text: str) -> str:
    """Repair only the two exact malformed history boundaries in the base."""
    try:
        json.loads(text)
        return text
    except json.JSONDecodeError as original_error:
        pattern = re.compile(
            r"(?m)^(?P<indent>[ \t]*)\{(?P<nl>\r?\n)"
            r"(?P=indent)\{(?P=nl)(?P<field_indent>[ \t]*)"
            + re.escape(MUFF_FUZZ_BAD_BRACE_MARKER)
        )
        matches = list(pattern.finditer(text))
        if len(matches) != 1:
            raise ValueError(
                "Remote research-state is invalid JSON and does not contain "
                "exactly one known duplicate Tremolo record opener"
            ) from original_error

        match = matches[0]
        repaired = (
            text[:match.start()]
            + match.group("indent") + "{" + match.group("nl")
            + match.group("field_indent") + MUFF_FUZZ_BAD_BRACE_MARKER
            + text[match.end():]
        )
        try:
            json.loads(repaired)
            return repaired
        except json.JSONDecodeError as second_error:
            missing_object = re.compile(
                r"(?m)^(?P<indent> {4})},(?P<nl>\r?\n)"
                r"(?P<field_indent> {6})"
                + re.escape(MUFF_FUZZ_MISSING_OBJECT_MARKER)
            )
            missing_matches = list(missing_object.finditer(repaired))
            if (
                second_error.msg != "Expecting ',' delimiter"
                or len(missing_matches) != 1
                or second_error.lineno != repaired[:missing_matches[0].start()].count("\n") + 2
            ):
                lines = repaired.splitlines()
                first_line = max(1, second_error.lineno - 8)
                last_line = min(len(lines), second_error.lineno + 8)
                context = " | ".join(
                    f"{line_number}: {lines[line_number - 1]}"
                    for line_number in range(first_line, last_line + 1)
                )
                raise ValueError(
                    "Removing the known duplicated Tremolo opener did not make "
                    "remote research-state valid JSON: "
                    f"{second_error.msg} at line {second_error.lineno}, "
                    f"column {second_error.colno}; context: {context}"
                ) from second_error

            missing = missing_matches[0]
            repaired = (
                repaired[:missing.start()]
                + missing.group("indent") + "}," + missing.group("nl")
                + missing.group("indent") + "{" + missing.group("nl")
                + missing.group("field_indent") + MUFF_FUZZ_MISSING_OBJECT_MARKER
                + repaired[missing.end():]
            )
            try:
                json.loads(repaired)
            except json.JSONDecodeError as error:
                incomplete_plex = re.compile(
                    r"(?m)^(?P<item_indent> {8})"
                    + re.escape(MUFF_FUZZ_OPEN_PLEX_REMAINING_MARKER)
                    + r"(?P<nl>\r?\n)(?P<next_indent> {4})\{"
                )
                incomplete_matches = list(incomplete_plex.finditer(repaired))
                if (
                    error.msg != "Expecting ',' delimiter"
                    or len(incomplete_matches) != 1
                    or error.lineno != repaired[:incomplete_matches[0].start()].count("\n") + 2
                ):
                    lines = repaired.splitlines()
                    first_line = max(1, error.lineno - 8)
                    last_line = min(len(lines), error.lineno + 8)
                    context = " | ".join(
                        f"{line_number}: {lines[line_number - 1]}"
                        for line_number in range(first_line, last_line + 1)
                    )
                    raise ValueError(
                        "Known research-state repairs left invalid JSON: "
                        f"{error.msg} at line {error.lineno}, column {error.colno}; "
                        f"context: {context}"
                    ) from error

                incomplete = incomplete_matches[0]
                repaired = (
                    repaired[:incomplete.start()]
                    + incomplete.group("item_indent")
                    + MUFF_FUZZ_OPEN_PLEX_REMAINING_MARKER
                    + incomplete.group("nl")
                    + "      ]" + incomplete.group("nl")
                    + "    }," + incomplete.group("nl")
                    + incomplete.group("next_indent") + "{"
                    + repaired[incomplete.end():]
                )
                try:
                    json.loads(repaired)
                except json.JSONDecodeError as final_error:
                    lines = repaired.splitlines()
                    first_line = max(1, final_error.lineno - 8)
                    last_line = min(len(lines), final_error.lineno + 8)
                    context = " | ".join(
                        f"{line_number}: {lines[line_number - 1]}"
                        for line_number in range(first_line, last_line + 1)
                    )
                    raise ValueError(
                        "Known research-state repairs left invalid JSON: "
                        f"{final_error.msg} at line {final_error.lineno}, "
                        f"column {final_error.colno}; context: {context}"
                    ) from final_error
        return repaired


def _root_json_members(text: str) -> list[dict[str, object]]:
    """Read ordered root members without collapsing duplicate JSON keys."""
    decoder = json.JSONDecoder()
    position = 0

    def skip_space(index: int) -> int:
        while index < len(text) and text[index].isspace():
            index += 1
        return index

    position = skip_space(position)
    if position >= len(text) or text[position] != "{":
        raise ValueError("research-state root must be a JSON object")
    position += 1
    members: list[dict[str, object]] = []
    while True:
        position = skip_space(position)
        if position >= len(text):
            raise ValueError("research-state root object is unterminated")
        if text[position] == "}":
            position = skip_space(position + 1)
            if position != len(text):
                raise ValueError("research-state has trailing non-JSON content")
            return members

        key_start = position
        key, key_end = decoder.raw_decode(text, position)
        if not isinstance(key, str):
            raise ValueError("research-state root contains a non-string key")
        position = skip_space(key_end)
        if position >= len(text) or text[position] != ":":
            raise ValueError(f"research-state root key {key!r} has no colon")
        value_start = skip_space(position + 1)
        value, value_end = decoder.raw_decode(text, value_start)
        members.append({
            "key": key,
            "key_start": key_start,
            "start": value_start,
            "end": value_end,
            "value": value,
        })
        position = skip_space(value_end)
        if position >= len(text):
            raise ValueError("research-state root object is unterminated")
        if text[position] == ",":
            position += 1
            continue
        if text[position] == "}":
            position = skip_space(position + 1)
            if position != len(text):
                raise ValueError("research-state has trailing non-JSON content")
            return members
        raise ValueError("research-state root member separator is invalid")


def _one_root_member(
    members: list[dict[str, object]], key: str,
) -> dict[str, object]:
    matches = [member for member in members if member["key"] == key]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one root {key!r} member")
    return matches[0]


def _muff_fuzz_record_is_model(value: object) -> bool:
    if not isinstance(value, dict):
        return False
    source = value.get("official_source")
    revision = source.get("revision", "") if isinstance(source, dict) else ""
    qualification = source.get("qualification", "") if isinstance(source, dict) else ""
    return (
        value.get("name") == MUFF_FUZZ_NAME
        and value.get("date") == "2026-11-30"
        and value.get("picker_index") == 130
        and value.get("display_number") == 131
        and "v1.8.87" in revision
        and "2026-11-23" in revision
        and "Virtual Capo" in qualification
    )


def _muff_fuzz_json_fragment(value: object, root_indent: int) -> str:
    encoded = json.dumps(value, ensure_ascii=False, indent=2)
    lines = encoded.splitlines()
    if len(lines) == 1:
        return encoded
    return lines[0] + "\n" + "\n".join(
        " " * root_indent + line for line in lines[1:]
    )


def merge_muff_fuzz_research_state(
    remote_base_text: str, local_text: str, base_commit: str,
) -> str:
    """Merge Fuzz onto its predecessor or refresh its already published record."""
    base_text = _muff_fuzz_repair_remote_state(remote_base_text)
    base = json.loads(base_text)
    local = json.loads(local_text)
    if not isinstance(base, dict) or not isinstance(local, dict):
        raise ValueError("research-state documents must be JSON objects")

    base_members = _root_json_members(base_text)
    source_latest = local.get("latest_audit")
    source_current = local.get("current_checkpoint")
    local_records = local.get("completed_checkpoints")
    if not isinstance(local_records, list):
        raise ValueError("local completed_checkpoints must be an array")
    fuzz_records = [
        record for record in local_records
        if isinstance(record, dict) and record.get("name") == MUFF_FUZZ_NAME
    ]
    if len(fuzz_records) != 1 or not _muff_fuzz_record_is_model(fuzz_records[0]):
        raise ValueError("local state must contain exactly one full v1.8.87 Fuzz history record")
    if (
        not isinstance(source_latest, dict)
        or source_latest.get("name") != MUFF_FUZZ_NAME
        or source_latest.get("picker_index") != 130
    ):
        raise ValueError("local latest_audit is not the expected Fuzz record")
    if (
        not isinstance(source_current, dict)
        or source_current.get("name") != MUFF_FUZZ_NAME
        or source_current.get("picker_index") != 130
    ):
        raise ValueError("local current_checkpoint is not the expected Fuzz record")
    # The checkpoint's source refresh was recorded in completed_checkpoints;
    # carry that exact current source evidence into the full root records while
    # retaining their distinct status, verification, and remaining fields.
    local_latest = dict(source_latest)
    local_current = dict(source_current)
    for record in (local_latest, local_current):
        record["official_source"] = fuzz_records[0]["official_source"]
        record["documented_controls"] = fuzz_records[0]["documented_controls"]
    if not _muff_fuzz_record_is_model(local_latest):
        raise ValueError("local latest_audit is not the refreshed v1.8.87 Fuzz record")
    if not _muff_fuzz_record_is_model(local_current):
        raise ValueError("local current_checkpoint is not the refreshed v1.8.87 Fuzz record")

    latest = base.get("latest_audit")
    cursor = base.get("continuation_cursor")
    base_current = base.get("current_checkpoint")
    base_records = base.get("completed_checkpoints")
    if not isinstance(base_records, list) or not base_records:
        raise ValueError("remote completed_checkpoints is missing checkpoint history")
    if not isinstance(latest, dict) or not isinstance(base_current, dict):
        raise ValueError("remote latest/current checkpoint records are malformed")
    fuzz_indices = [
        index for index, record in enumerate(base_records)
        if isinstance(record, dict) and record.get("name") == MUFF_FUZZ_NAME
    ]
    refresh_existing = latest.get("name") == MUFF_FUZZ_NAME
    if refresh_existing:
        previous = base.get("previous_checkpoint")
        if (
            base_current.get("name") != MUFF_FUZZ_NAME
            or base_current.get("picker_index") != 130
            or not _muff_fuzz_record_is_model(latest)
            or not _muff_fuzz_record_is_model(base_current)
        ):
            raise ValueError("remote Fuzz current/latest records are not the expected model")
        if (
            not isinstance(previous, dict)
            or previous.get("name") != MUFF_FUZZ_PREDECESSOR
            or previous.get("picker_index") != 129
            or base.get("previous_checkpoint_commit") != MUFF_FUZZ_BASE_COMMIT
        ):
            raise ValueError("remote Fuzz record does not retain the verified Plex Verb predecessor")
        if (
            len(fuzz_indices) != 1
            or fuzz_indices[0] != len(base_records) - 1
            or not _muff_fuzz_record_is_model(base_records[fuzz_indices[0]])
        ):
            raise ValueError("remote completed history must end with one full Fuzz record")
    elif latest.get("name") == MUFF_FUZZ_PREDECESSOR:
        if base_commit != MUFF_FUZZ_BASE_COMMIT:
            raise ValueError(
                f"unexpected Fuzz predecessor commit {base_commit!r}; "
                f"expected {MUFF_FUZZ_BASE_COMMIT}"
            )
        if (
            base_current.get("name") != MUFF_FUZZ_PREDECESSOR
            or base_current.get("picker_index") != 129
            or not isinstance(base_records[-1], dict)
            or base_records[-1].get("name") != MUFF_FUZZ_PREDECESSOR
            or base_records[-1].get("picker_index") != 129
        ):
            raise ValueError("remote current/history do not end at Plex Verb ID129")
        if fuzz_indices:
            raise ValueError("remote completed history already contains the Fuzz record")
        previous = None
    else:
        raise ValueError("remote latest_audit is neither Plex Verb nor the existing Fuzz record")
    if not isinstance(cursor, dict):
        raise ValueError("remote continuation_cursor is missing")
    if (
        cursor.get("next_device") != "Fractal FM9 Mark II Turbo"
        or "Tremolo Trigger Threshold" not in str(cursor.get("next_feature", ""))
    ):
        raise ValueError("remote Fractal Tremolo Trigger Threshold cursor changed")

    current_members = [
        member for member in base_members if member["key"] == "current_checkpoint"
    ]
    if len(current_members) != 2:
        raise ValueError("remote base must retain its two reviewed current_checkpoint keys")
    if current_members[-1]["value"] != base_current:
        raise ValueError("effective remote current_checkpoint does not match its audit record")

    required_keys = (
        "updated", "previous_checkpoint_commit", "latest_audit",
        "previous_checkpoint", "continuation_cursor", "completed_checkpoints",
    )
    root_values = {member["key"] for member in base_members}
    if any(key not in root_values for key in required_keys):
        raise ValueError("remote research-state is missing a required merge member")
    if any(
        sum(member["key"] == key for member in base_members) != 1
        for key in required_keys
    ):
        raise ValueError("remote research-state has ambiguous merge members")

    if not refresh_existing:
        previous = {
            key: base_current[key]
            for key in ("name", "date", "category", "picker_index", "display_number")
            if key in base_current
        }
        previous["status"] = (
            "Previous completed checkpoint; full source qualifications and verification "
            "remain in completed_checkpoints."
        )

    edits: list[tuple[int, int, str]] = []
    replacements = {
        "updated": local.get("updated"),
        "latest_audit": local_latest,
    }
    if not refresh_existing:
        replacements["previous_checkpoint_commit"] = base_commit
        replacements["previous_checkpoint"] = previous
    for key, value in replacements.items():
        member = _one_root_member(base_members, key)
        edits.append((
            int(member["start"]), int(member["end"]),
            _muff_fuzz_json_fragment(value, root_indent=2),
        ))
    edits.append((
        int(current_members[-1]["start"]), int(current_members[-1]["end"]),
        _muff_fuzz_json_fragment(local_current, root_indent=2),
    ))

    history_member = _one_root_member(base_members, "completed_checkpoints")
    array_start = int(history_member["start"])
    array_end = int(history_member["end"])
    if base_text[array_start] != "[" or base_text[array_end - 1] != "]":
        raise ValueError("remote completed_checkpoints span is not an array")
    if refresh_existing:
        cursor_at = array_start + 1
        item_spans: list[tuple[object, int, int]] = []
        decoder = json.JSONDecoder()
        while cursor_at < array_end - 1:
            while cursor_at < array_end - 1 and (
                base_text[cursor_at].isspace() or base_text[cursor_at] == ","
            ):
                cursor_at += 1
            if cursor_at >= array_end - 1 or base_text[cursor_at] == "]":
                break
            item_start = cursor_at
            item, cursor_at = decoder.raw_decode(base_text, cursor_at)
            item_spans.append((item, item_start, cursor_at))
        if len(item_spans) != len(base_records):
            raise ValueError("could not locate every completed checkpoint record safely")
        existing_fuzz = [
            item for item in item_spans
            if isinstance(item[0], dict) and item[0].get("name") == MUFF_FUZZ_NAME
        ]
        if len(existing_fuzz) != 1 or existing_fuzz[0][0] != base_records[fuzz_indices[0]]:
            raise ValueError("could not locate the unique completed Fuzz record safely")
        edits.append((
            existing_fuzz[0][1], existing_fuzz[0][2],
            _muff_fuzz_json_fragment(fuzz_records[0], root_indent=4),
        ))
    else:
        last_content = array_end - 2
        while last_content > array_start and base_text[last_content].isspace():
            last_content -= 1
        if last_content <= array_start:
            insertion = "\n    " + _muff_fuzz_json_fragment(fuzz_records[0], root_indent=4)
            insertion_at = array_start + 1
        else:
            insertion = ",\n    " + _muff_fuzz_json_fragment(fuzz_records[0], root_indent=4)
            insertion_at = last_content + 1
        edits.append((insertion_at, insertion_at, insertion))

    result = base_text
    for start, end, replacement in sorted(edits, key=lambda edit: edit[0], reverse=True):
        result = result[:start] + replacement + result[end:]

    merged = json.loads(result)
    if merged.get("latest_audit") != local_latest or merged.get("current_checkpoint") != local_current:
        raise ValueError("merged Fuzz latest/current records failed round-trip verification")
    if merged.get("continuation_cursor") != cursor:
        raise ValueError("merged state did not preserve the remote Fractal cursor")
    if merged.get("previous_checkpoint", {}).get("name") != MUFF_FUZZ_PREDECESSOR:
        raise ValueError("merged state did not retain Plex Verb as the predecessor")
    expected_previous_commit = (
        base.get("previous_checkpoint_commit") if refresh_existing else base_commit
    )
    if merged.get("previous_checkpoint_commit") != expected_previous_commit:
        raise ValueError("merged state did not preserve the verified previous checkpoint commit")
    expected_records = list(base_records)
    if refresh_existing:
        expected_records[fuzz_indices[0]] = fuzz_records[0]
    else:
        expected_records.append(fuzz_records[0])
    if merged.get("completed_checkpoints") != expected_records:
        raise ValueError("merged state changed history outside the Fuzz checkpoint")
    return result


def muff_fuzz_research_state_patch(
    remote_base_text: str, local_text: str, base_commit: str,
) -> str:
    merged = merge_muff_fuzz_research_state(remote_base_text, local_text, base_commit)
    diff = unified_diff(
        remote_base_text.splitlines(keepends=True),
        merged.splitlines(keepends=True),
        fromfile="a/research-state.json",
        tofile="b/research-state.json",
        n=3,
    )
    return "diff --git a/research-state.json b/research-state.json\n" + "".join(diff)


def verify_muff_fuzz_staged_research_state(
    staged_state: str, remote_state: str, local_state: str, base_commit: str,
) -> None:
    expected = merge_muff_fuzz_research_state(
        remote_state, local_state, base_commit,
    )
    if staged_state != expected:
        raise SystemExit(
            "Staged research-state.json differs from the deterministic Fuzz merge"
        )


def stage_muff_fuzz_research_state() -> None:
    base_commit = git("rev-parse", "HEAD").strip()
    remote_state = git("show", "HEAD:research-state.json")
    local_state = (ROOT / "research-state.json").read_text(encoding="utf-8")
    try:
        patch = muff_fuzz_research_state_patch(
            remote_state, local_state, base_commit,
        )
    except ValueError as error:
        raise SystemExit(f"Cannot merge Fuzz research-state safely: {error}") from error
    subprocess.run(
        ["git", "apply", "--cached", "--check"],
        input=patch,
        text=True,
        check=True,
    )
    subprocess.run(
        ["git", "apply", "--cached"],
        input=patch,
        text=True,
        check=True,
    )
    verify_muff_fuzz_staged_research_state(
        git("show", ":research-state.json"),
        remote_state,
        local_state,
        base_commit,
    )
    print("Staged exact deterministic Fuzz research-state merge.")


def _glooper_record_is_model(record: object) -> bool:
    if not isinstance(record, dict):
        return False
    if (
        record.get("name") != GLOOPER_NAME
        or record.get("date") != "2026-11-30"
        or record.get("category") != "Loop & performance"
        or record.get("picker_index") != 131
        or record.get("display_number") != 132
    ):
        return False
    source = record.get("official_source")
    if (
        not isinstance(source, dict)
        or not isinstance(source.get("revision"), str)
        or "v1.4.71" not in source["revision"]
        or not isinstance(source.get("urls"), list)
        or len(source["urls"]) < 2
        or not isinstance(source.get("qualification"), str)
    ):
        return False
    if (
        not isinstance(record.get("documented_controls"), str)
        or "Glooper" not in record["documented_controls"]
        or not isinstance(record.get("project_controls"), str)
        or "Two-Lane Glooper-Inspired Looper" not in record["project_controls"]
        or "0.25–4×" not in record["project_controls"]
    ):
        return False
    verification = record.get("verification")
    if not isinstance(verification, dict):
        return False
    for key, target in (
        ("native", "make test-glooper"),
        ("browser", "make web-test-glooper"),
        ("benchmark", "make bench-glooper"),
        ("windows", "make windows-cross-build"),
    ):
        value = verification.get(key)
        if not isinstance(value, str) or target not in value:
            return False
    return (
        isinstance(record.get("status"), str)
        and bool(record["status"])
        and isinstance(record.get("remaining"), list)
        and bool(record["remaining"])
    )


def _glooper_json_fragment(value: object, root_indent: int) -> str:
    encoded = json.dumps(value, ensure_ascii=False, indent=2)
    lines = encoded.splitlines()
    if len(lines) == 1:
        return encoded
    return lines[0] + "\n" + "\n".join(
        " " * root_indent + line for line in lines[1:]
    )


def merge_glooper_research_state(
    remote_base_text: str, local_text: str, base_commit: str,
) -> str:
    """Add only the validated Glooper checkpoint to the reviewed base state."""
    if base_commit != GLOOPER_BASE_COMMIT:
        raise ValueError(
            f"unexpected Glooper base commit {base_commit!r}; "
            f"expected {GLOOPER_BASE_COMMIT}"
        )
    try:
        base = json.loads(remote_base_text)
        local = json.loads(local_text)
    except json.JSONDecodeError as error:
        raise ValueError("base and local research-state must be valid JSON") from error
    if not isinstance(base, dict) or not isinstance(local, dict):
        raise ValueError("research-state documents must be JSON objects")

    source_latest = local.get("latest_audit")
    source_current = local.get("current_checkpoint")
    local_records = local.get("completed_checkpoints")
    if not isinstance(local_records, list):
        raise ValueError("local completed_checkpoints must be an array")
    glooper_records = [
        record for record in local_records
        if isinstance(record, dict) and record.get("name") == GLOOPER_NAME
    ]
    if len(glooper_records) != 1 or not _glooper_record_is_model(glooper_records[0]):
        raise ValueError("local state must contain exactly one fully verified Glooper record")
    if not _glooper_record_is_model(source_latest):
        raise ValueError("local latest_audit is not the validated Glooper record")
    if not _glooper_record_is_model(source_current):
        raise ValueError("local current_checkpoint is not the validated Glooper record")
    if source_latest != glooper_records[0] or source_current != glooper_records[0]:
        raise ValueError("local Glooper latest/current records do not match checkpoint history")

    cursor = local.get("continuation_cursor")
    if (
        not isinstance(cursor, dict)
        or cursor.get("task") != "categorized flagship effects"
        or cursor.get("next_device") != "HeadRush Prime"
        or "Acoustic Sim" not in str(cursor.get("next_feature", ""))
    ):
        raise ValueError("local continuation cursor is not the HeadRush Prime Acoustic Sim task")

    base_latest = base.get("latest_audit")
    base_current = base.get("current_checkpoint")
    base_previous = base.get("previous_checkpoint")
    base_cursor = base.get("continuation_cursor")
    base_records = base.get("completed_checkpoints")
    if not isinstance(base_records, list) or not base_records:
        raise ValueError("remote completed_checkpoints is missing checkpoint history")
    if (
        not isinstance(base_latest, dict)
        or base_latest.get("name") != GLOOPER_PREDECESSOR
        or base_latest.get("picker_index") != 130
        or not isinstance(base_current, dict)
        or base_current.get("name") != GLOOPER_PREDECESSOR
        or base_current.get("picker_index") != 130
    ):
        raise ValueError("remote latest/current checkpoint is not the verified Fuzz predecessor")
    if (
        not isinstance(base_previous, dict)
        or base_previous.get("name") != MUFF_FUZZ_PREDECESSOR
        or base_previous.get("picker_index") != 129
        or base.get("previous_checkpoint_commit") != MUFF_FUZZ_BASE_COMMIT
    ):
        raise ValueError("remote Fuzz predecessor record does not retain the Plex Verb history")
    if (
        not isinstance(base_cursor, dict)
        or base_cursor.get("next_device") != "Fractal FM9 Mark II Turbo"
        or "Tremolo Trigger Threshold" not in str(base_cursor.get("next_feature", ""))
    ):
        raise ValueError("remote Fractal Tremolo Trigger Threshold cursor changed")
    fuzz_records = [
        record for record in base_records
        if isinstance(record, dict) and record.get("name") == GLOOPER_PREDECESSOR
    ]
    if len(fuzz_records) != 1 or base_records[-1] != fuzz_records[0]:
        raise ValueError("remote completed history must end with exactly one Fuzz predecessor")
    if any(
        isinstance(record, dict) and record.get("name") == GLOOPER_NAME
        for record in base_records
    ):
        raise ValueError("remote completed history already contains the Glooper record")

    base_members = _root_json_members(remote_base_text)
    required_keys = (
        "updated", "previous_checkpoint_commit", "latest_audit",
        "previous_checkpoint", "continuation_cursor", "completed_checkpoints",
    )
    if any(
        sum(member["key"] == key for member in base_members) != 1
        for key in required_keys
    ):
        raise ValueError("remote research-state has missing or ambiguous merge members")
    current_members = [
        member for member in base_members if member["key"] == "current_checkpoint"
    ]
    if len(current_members) != 2 or current_members[-1]["value"] != base_current:
        raise ValueError("remote base must retain its two reviewed current_checkpoint keys")

    previous = {
        key: base_current[key]
        for key in ("name", "date", "category", "picker_index", "display_number")
        if key in base_current
    }
    previous["status"] = (
        "Previous completed checkpoint; full source qualifications and verification "
        "remain in completed_checkpoints."
    )

    edits: list[tuple[int, int, str]] = []
    replacements = {
        "updated": local.get("updated"),
        "previous_checkpoint_commit": base_commit,
        "latest_audit": source_latest,
        "previous_checkpoint": previous,
        "continuation_cursor": cursor,
    }
    for key, value in replacements.items():
        member = _one_root_member(base_members, key)
        edits.append((
            int(member["start"]), int(member["end"]),
            _glooper_json_fragment(value, root_indent=2),
        ))
    edits.append((
        int(current_members[-1]["start"]), int(current_members[-1]["end"]),
        _glooper_json_fragment(source_current, root_indent=2),
    ))

    history_member = _one_root_member(base_members, "completed_checkpoints")
    array_start = int(history_member["start"])
    array_end = int(history_member["end"])
    if remote_base_text[array_start] != "[" or remote_base_text[array_end - 1] != "]":
        raise ValueError("remote completed_checkpoints span is not an array")
    last_content = array_end - 2
    while last_content > array_start and remote_base_text[last_content].isspace():
        last_content -= 1
    if last_content <= array_start:
        insertion = "\n    " + _glooper_json_fragment(glooper_records[0], root_indent=4)
        insertion_at = array_start + 1
    else:
        insertion = ",\n    " + _glooper_json_fragment(glooper_records[0], root_indent=4)
        insertion_at = last_content + 1
    edits.append((insertion_at, insertion_at, insertion))

    merged_text = remote_base_text
    for start, end, replacement in sorted(edits, key=lambda edit: edit[0], reverse=True):
        merged_text = merged_text[:start] + replacement + merged_text[end:]
    merged = json.loads(merged_text)
    if (
        merged.get("latest_audit") != source_latest
        or merged.get("current_checkpoint") != source_current
        or merged.get("previous_checkpoint") != previous
        or merged.get("previous_checkpoint_commit") != base_commit
        or merged.get("continuation_cursor") != cursor
    ):
        raise ValueError("merged Glooper top-level records failed round-trip verification")
    expected_records = list(base_records) + [glooper_records[0]]
    if merged.get("completed_checkpoints") != expected_records:
        raise ValueError("merged state changed history outside the Glooper checkpoint")
    allowed_changes = {
        "updated", "previous_checkpoint_commit", "latest_audit", "previous_checkpoint",
        "continuation_cursor", "completed_checkpoints", "current_checkpoint",
    }
    for key, value in base.items():
        if key not in allowed_changes and merged.get(key) != value:
            raise ValueError(f"merged state changed unrelated root member {key!r}")
    merged_members = _root_json_members(merged_text)
    merged_current_members = [
        member for member in merged_members if member["key"] == "current_checkpoint"
    ]
    if (
        len(merged_current_members) != 2
        or merged_current_members[0]["value"] != current_members[0]["value"]
        or merged_current_members[-1]["value"] != source_current
    ):
        raise ValueError("merged state changed a legacy current_checkpoint member")
    return merged_text


def glooper_research_state_patch(
    remote_base_text: str, local_text: str, base_commit: str,
) -> str:
    merged = merge_glooper_research_state(remote_base_text, local_text, base_commit)
    diff = unified_diff(
        remote_base_text.splitlines(keepends=True),
        merged.splitlines(keepends=True),
        fromfile="a/research-state.json",
        tofile="b/research-state.json",
        n=3,
    )
    return "diff --git a/research-state.json b/research-state.json\n" + "".join(diff)


def verify_glooper_staged_research_state(
    staged_state: str, remote_state: str, local_state: str, base_commit: str,
) -> None:
    expected = merge_glooper_research_state(remote_state, local_state, base_commit)
    if staged_state != expected:
        raise SystemExit(
            "Staged research-state.json differs from the deterministic Glooper merge"
        )


def stage_glooper_research_state() -> None:
    base_commit = git("rev-parse", "HEAD").strip()
    remote_state = git("show", "HEAD:research-state.json")
    local_state = (ROOT / "research-state.json").read_text(encoding="utf-8")
    try:
        patch = glooper_research_state_patch(
            remote_state, local_state, base_commit,
        )
    except ValueError as error:
        raise SystemExit(f"Cannot merge Glooper research-state safely: {error}") from error
    subprocess.run(
        ["git", "apply", "--cached", "--check"],
        input=patch,
        text=True,
        check=True,
    )
    subprocess.run(
        ["git", "apply", "--cached"],
        input=patch,
        text=True,
        check=True,
    )
    verify_glooper_staged_research_state(
        git("show", ":research-state.json"),
        remote_state,
        local_state,
        base_commit,
    )
    print("Staged exact deterministic Glooper research-state merge.")


def select_patch_hunks(
    diff: str, markers: tuple[str, ...], *,
    insertion_only_markers: tuple[str, ...] = (),
) -> tuple[str, int, int]:
    lines = diff.splitlines(keepends=True)
    header: list[str] = []
    hunks: list[list[str]] = []
    current: list[str] | None = None
    for line in lines:
        if line.startswith("@@"):
            if current is not None:
                hunks.append(current)
            current = [line]
        elif current is None:
            header.append(line)
        else:
            current.append(line)
    if current is not None:
        hunks.append(current)

    # Fractal Surround Delay wires the picker across several separate file regions.
    selected = []
    for hunk in hunks:
        matches_checkpoint = any(
            line.startswith("+") and not line.startswith("+++") and marker in line
            for line in hunk for marker in markers
        )
        if not matches_checkpoint:
            continue
        if any(
            line.startswith("+") and not line.startswith("+++") and marker in line
            for line in hunk for marker in insertion_only_markers
        ):
            hunk_header = hunk[0].rstrip("\n")
            try:
                ranges, suffix = hunk_header[3:].split("@@", 1)
                old_range, new_range = ranges.split()
                old_start, old_count = (int(value) for value in old_range[1:].split(","))
                new_start, new_count = (int(value) for value in new_range[1:].split(","))
            except (ValueError, IndexError) as error:
                raise SystemExit("Cannot isolate insertion-only checkpoint hunk header") from error
            deleted = [line for line in hunk[1:] if line.startswith("-") and not line.startswith("---")]
            added = [line for line in hunk[1:] if line.startswith("+") and not line.startswith("+++")]
            context = [line for line in hunk[1:] if not line.startswith(("+", "-", "\\"))]
            if old_count != len(deleted) + len(context) or new_count != len(added) + len(context):
                raise SystemExit(
                    "Insertion-only checkpoint hunk has unexpected line counts"
                )
            hunk = [
                f"@@ -{old_start},{len(context)} +{new_start},{len(added) + len(context)} @@{suffix}\n",
                *(line for line in hunk[1:] if not line.startswith("-")),
            ]
        selected.append(hunk)
    if not selected:
        raise SystemExit(
            "Expected at least one checkpoint-specific patch hunk, found none"
        )
    return "".join(header + [line for hunk in selected for line in hunk]), len(hunks), len(selected)


def validate_muff_fuzz_browser_smoke_patch(patch: str, base_app_js: str) -> None:
    """Require the Fuzz smoke wrapper to be a clean insertion at its stable app anchor."""
    if not patch.startswith(
        "diff --git a/web/app.js b/web/app.js\n"
    ) or "+++ b/web/app.js\n" not in patch.splitlines(keepends=True)[:4]:
        raise SystemExit("Selected Two-Stage Fuzz patch must be scoped to web/app.js")
    lines = patch.splitlines()
    anchor = "async function runFastHardGateBrowserSmokeTest("
    base_lines = base_app_js.splitlines()
    anchor_indexes = [index for index, line in enumerate(base_lines) if anchor in line]
    if len(anchor_indexes) != 1:
        raise SystemExit("Cannot validate the Two-Stage Fuzz smoke insertion anchor")
    expected_old_start = anchor_indexes[0]

    matching_hunks: list[list[str]] = []
    current_header: str | None = None
    current_body: list[str] = []
    for line in lines:
        if line.startswith("@@"):
            if current_header is not None and any(
                item.startswith("+") and not item.startswith("+++")
                and "async function runMuffFuzzBrowserSmokeTest(" in item
                for item in current_body
            ):
                matching_hunks.append([current_header, *current_body])
            current_header = line
            current_body = []
        elif current_header is not None:
            current_body.append(line)
    if current_header is not None and any(
        item.startswith("+") and not item.startswith("+++")
        and "async function runMuffFuzzBrowserSmokeTest(" in item
        for item in current_body
    ):
        matching_hunks.append([current_header, *current_body])

    if len(matching_hunks) != 1:
        raise SystemExit("Expected exactly one Two-Stage Fuzz browser smoke wrapper hunk")
    hunk = matching_hunks[0]
    match = re.match(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", hunk[0])
    if match is None:
        raise SystemExit("Cannot parse the Two-Stage Fuzz smoke insertion hunk")
    old_start = int(match.group(1))
    old_count = int(match.group(2) or 1)
    deletions = [line for line in hunk[1:] if line.startswith("-") and not line.startswith("---")]
    if old_start != expected_old_start or old_count != 0 or deletions:
        raise SystemExit(
            "Two-Stage Fuzz browser smoke must be an insertion immediately before "
            "the existing Fast Hard Gate smoke; refusing an ambiguous replacement hunk"
        )


def validate_selected_checkpoint_patch(checkpoint: str, path: str, patch: str) -> None:
    if checkpoint == "muff-fuzz" and path == "web/app.js":
        base_app_js = git("show", "HEAD:web/app.js")
        validate_muff_fuzz_browser_smoke_patch(patch, base_app_js)


CHECKPOINTS["fractal-resonator-effect"] = (
    FRACTAL_RESONATOR_EFFECT_CHECKPOINT_PATHS,
    "feat: add project-authored Fractal Resonator",
)  # publish this feature as one bounded primary-branch checkpoint

PARTIAL_CHECKPOINT_HUNKS["phaser-stage-controls"] = {
    "EFFECTS_MATRIX.md": ("4/6/8/10/12 stages",),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "Phaser stage choices and HeadRush Prime Stereo toggle (2026-11-27)",
        "4/8/10/12 are available at existing Modulation ID 18",
        "project-authored Stereo toggle is now in the existing Modulation Phaser",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "six Play captures include Stereo On/Off",
        "## Fender Tone Master Pro Phaser stage choices (2026-11-27)",
    ),
    "LATENCY_AND_QUALITY.md": (
        "## Phaser stage-count and stereo control measurements (2026-11-27)",
    ),
    "RESEARCH.md": (
        "## HeadRush Prime Orange Phaser Stereo control (2026-11-27)",
        "## Fender Tone Master Pro Phaser stages (2026-11-27)",
    ),
    "apps/headrush_phaser_stereo_bench.cpp": ("profile=phaser_stage_count_",),
    "include/tabletfx/effects/phaser.hpp": (
        "bool stereo = true;",
        "kMaximumStages = 12",
    ),
    "make/publish.mk": (
        "phaser-stage-controls",
        "bench-headrush-phaser-stereo",
    ),
    "research-state.json": (
        '"previous_checkpoint_commit": "c6463464671a0a5084fcafdcb766716df7fc76dd"',
        '"name": "Fender Phaser stage choices and HeadRush Prime Orange Phaser Stereo control"',
        '"next_feature": "Implement the project-scoped Dynamics Sidechain detector',
    ),
    "scripts/publish_checkpoint.py": (
        "PHASER_STAGE_COUNTS_STEREO_CHECKPOINT_PATHS",
        '"phaser-stage-controls": (',
        'PARTIAL_CHECKPOINT_HUNKS["phaser-stage-controls"]',
    ),
    "src/effects/phaser.cpp": (
        "parameters.stages != 10",
        "!parameters_.stereo",
    ),
    "tests/test_phaser.cpp": (
        "phaser rejected ten stages",
        "test_stereo_toggle_and_default_compatibility",
        "selectable 4/6/8/10/12-stage phasers",
    ),
    "web/app.js": (
        "phaserStages.options.length !== 5",
        "stageComparison",
    ),
    "web/index.html": (
        "graphic showing 4/8/10/12",
        'option value="10">10 stages',
        "phaser-stereo",
    ),
}


PARTIAL_CHECKPOINT_HUNKS["synth-texture-reverb"] = {
    "CMakeLists.txt": (
        "tabletfx_synth_texture_reverb_bench",
        "tabletfx_synth_texture_reverb_tests",
        "src/effects/synth_texture_reverb.cpp",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "**Current project-authored Fender Cirrostratus Synthverb concept (2026-11-27):**",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "The project-authored Cirrostratus Synthverb concept is implemented and automated-tested at Reverb picker ID 126",
    ),
    "LATENCY_AND_QUALITY.md": (
        "## Fender Tone Master Pro Cirrostratus Synthverb concept (2026-11-27)",
    ),
    "make/effects.mk": (
        "test-synth-texture-reverb:",
        "web-test-synth-texture-reverb:",
        "bench-synth-texture-reverb:",
    ),
    "research-state.json": (
        "Fender Tone Master Pro Cirrostratus Synthverb concept — project-authored Synth Texture Reverb",
    ),
    "scripts/checkpoint_line_selectors.py": (
        'PARTIAL_CHECKPOINT_LINE_SELECTORS["synth-texture-reverb"]',
    ),
    "scripts/publish_checkpoint.py": (
        "SYNTH_TEXTURE_REVERB_CHECKPOINT_PATHS",
        'CHECKPOINTS["synth-texture-reverb"]',
        'PARTIAL_CHECKPOINT_HUNKS["synth-texture-reverb"]',
    ),
    "scripts/run_cmake.py": (
        "bench_synth_texture_reverb",
        "bench-synth-texture-reverb",
    ),
    "scripts/test_checkpoint_line_selectors.py": (
        "class SynthTextureReverbSelectorTests",
    ),
    "web/audio-worklet.js": (
        'EFFECTS.push("synth-texture-reverb");',
        "configureSynthTextureReverb",
        'message.type === "synth-texture-reverb"',
    ),
    "web/index.html": (
        "Synth Texture Reverb · project-authored",
        "Synth Texture Reverb controls",
    ),
}

from checkpoint_line_selectors import (
    PARTIAL_CHECKPOINT_LINE_SELECTORS,
    STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS,
    select_checkpoint_line_patch,
    select_staged_checkpoint_line_patch,
)


def stage_partial_path(
    path: str, markers: tuple[str, ...], *, context: int = 1,
    insertion_only_markers: tuple[str, ...] = (), allow_no_match: bool = False,
    checkpoint: str | None = None,
) -> None:
    # Fractal Surround Delay checkpoint recovery reuses the exact marker selection.
    # Minimal-context checkpoint patches keep adjacent, unrelated edits out of the index.
    diff_args = ["diff", "--no-ext-diff", f"--unified={context}"]
    if checkpoint in ("fast-hard-gate", "muff-fuzz"):
        # Browser smoke functions can resemble adjacent tests; patience keeps
        # each independent new function as an insertion for exact staging.
        diff_args.append("--patience")
    diff = git(*diff_args, "--", path)
    try:
        line_patch = (
            select_checkpoint_line_patch(checkpoint, path, diff)
            if checkpoint is not None else None
        )
        if line_patch is not None:
            patch = line_patch
        else:
            patch, _, _ = select_patch_hunks(
                diff, markers, insertion_only_markers=insertion_only_markers,
            )
            if checkpoint == "prime-reverse-barber" and path == "web/app.js":
                for _hunk in re.split(r"(?=^@@ )", diff, flags=re.MULTILINE):
                    _matches = [marker for marker in markers if marker in _hunk]
                    if _matches:
                        print("DEBUG app hunk marker matches:", _hunk.splitlines()[0], _matches)
        if context == 0:
            patch = rebase_zero_context_patch(patch)
        validate_selected_checkpoint_patch(checkpoint or "", path, patch)
    except ValueError as error:
        raise SystemExit(f"Cannot stage {path}: {error}") from error
    except SystemExit as error:
        if allow_no_match and "Expected at least one checkpoint-specific patch hunk" in str(error):
            return
        raise SystemExit(f"Cannot stage {path}: {error}") from error
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", prefix="multifx-checkpoint-", suffix=".patch",
            delete=False,
        ) as temporary:
            temporary.write(patch)
            temporary_path = Path(temporary.name)
        # Minimal-context hunks are used to isolate adjacent user work. Git
        # requires --unidiff-zero to apply a patch with no context lines.
        apply_args = ["apply", "--cached"]
        if context == 0 or line_patch is not None:
            apply_args.append("--unidiff-zero")
        git(*apply_args, str(temporary_path), capture=False)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def rebase_zero_context_patch(patch: str) -> str:
    """Rebase selected zero-context hunks onto their original file positions.

    A filtered worktree diff can carry new-side line numbers that include
    unselected edits. Recompute those positions using only the selected hunks,
    so ``git apply --cached --unidiff-zero`` places each hunk in the index at
    the matching old-side location.
    """
    lines = patch.splitlines(keepends=True)
    output: list[str] = []
    cumulative_delta = 0
    index = 0
    pattern = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)$")
    while index < len(lines):
        line = lines[index]
        match = pattern.match(line.rstrip("\n")) if line.startswith("@@") else None
        if match is None:
            output.append(line)
            index += 1
            continue

        old_start = int(match.group(1))
        old_count = int(match.group(2) or 1)
        new_count = int(match.group(4) or 1)
        body: list[str] = []
        index += 1
        while index < len(lines) and not lines[index].startswith("@@"):
            body.append(lines[index])
            index += 1

        additions = sum(1 for item in body if item.startswith("+") and not item.startswith("+++"))
        deletions = sum(1 for item in body if item.startswith("-") and not item.startswith("---"))
        operations = [
            item for item in body
            if (item.startswith("+") and not item.startswith("+++"))
            or (item.startswith("-") and not item.startswith("---"))
        ]
        if any(item.startswith(" ") for item in body):
            raise ValueError("cannot rebase a zero-context patch containing context lines")
        if additions != new_count or deletions != old_count or not operations:
            raise ValueError(
                "zero-context hunk counts do not match selected operations: "
                f"header=({old_count},{new_count}), body=({deletions},{additions})"
            )

        if operations[0].startswith("+"):
            new_start = old_start + cumulative_delta + 1
        else:
            new_start = old_start + cumulative_delta - (0 if additions else 1)
        old_range = str(old_start) if old_count == 1 else f"{old_start},{old_count}"
        new_range = str(new_start) if new_count == 1 else f"{new_start},{new_count}"
        suffix = match.group(5)
        output.append(f"@@ -{old_range} +{new_range} @@{suffix}\n")
        output.extend(body)
        cumulative_delta += additions - deletions
    return "".join(output)


def stage_phaser_global_mix_web_app() -> None:
    """Stage only Phaser UI edits from the heavily shared browser entry point."""
    path = "web/app.js"
    base = git("show", f"HEAD:{path}").splitlines(keepends=True)
    current = Path(path).read_text(encoding="utf-8").splitlines(keepends=True)
    markers = (
        "const phaserGlobalMixEnabled =",
        "phaserGlobalMixEnabled.checked ? 1 : 0",
        "Number(phaserGlobalMixOffset.value)",
        "phaserGlobalMixOffsetValue.value =",
        "DEFAULT_PARAMETERS.phaser.length !== 12",
        "phaserStereo, phaserGlobalMixEnabled, phaserGlobalMixOffset]",
        "phaserGlobalMixEnabled.checked || phaserGlobalMixOffset.value",
    )
    selected: list[tuple[int, int, int, int]] = []
    for tag, old_start, old_end, new_start, new_end in difflib.SequenceMatcher(
        a=base, b=current, autojunk=False,
    ).get_opcodes():
        if tag == "equal":
            continue
        changed = "".join(current[new_start:new_end])
        if "fractal-multitap-global-mix" in changed:
            continue
        if any(marker in changed for marker in markers):
            selected.append((old_start, old_end, new_start, new_end))

    desired = base.copy()
    for old_start, old_end, new_start, new_end in reversed(selected):
        desired[old_start:old_end] = current[new_start:new_end]
    phaser_start = next((
        index for index, line in enumerate(current)
        if 'get("selftest") === "fractal-phaser-global-mix"' in line
    ), None)
    if phaser_start is None:
        raise SystemExit("Cannot find the Phaser browser self-test block in web/app.js")
    phaser_end = next((
        index for index in range(phaser_start, len(current))
        if 'document.title = "PASS · TabletFX Phaser Global Mix browser test";' in current[index]
    ), None)
    if phaser_end is None:
        raise SystemExit("Cannot find the end of the Phaser browser self-test block")
    while phaser_end + 1 < len(current) and current[phaser_end + 1].strip() in ("return;", "}"):
        phaser_end += 1
    phaser_block = current[phaser_start:phaser_end + 1]
    anchor = next((
        index for index, line in enumerate(desired)
        if 'testResult.textContent = "Checking Ducking Delay tempo sync, repeat cuts, and modulation on local guitar audio…";' in line
    ), None)
    if anchor is None:
        raise SystemExit("Cannot find the stable browser test insertion anchor")
    desired[anchor + 1:anchor + 1] = phaser_block
    patch = "".join(difflib.unified_diff(
        base,
        desired,
        fromfile=f"a/{path}",
        tofile=f"b/{path}",
        n=3,
    ))
    if not patch:
        raise SystemExit("Phaser UI staging patch is empty")
    subprocess.run(
        ["git", "apply", "--cached", "--check"],
        input=patch,
        text=True,
        check=True,
    )
    subprocess.run(
        ["git", "apply", "--cached"],
        input=patch,
        text=True,
        check=True,
    )
    print(f"Staged {len(selected)} isolated Phaser UI edit(s) from {path}.")


def already_verified_line_selected_path(
    path: str, staged_paths: set[str], line_selected_paths: dict[str, object]
) -> bool:
    """Identify paths whose staged exact-line patch was verified before resuming."""
    return path in staged_paths and path in line_selected_paths


FRACTAL_CUSTOM_SHIFTER_NAME = "Fractal FM9 Mark II Turbo — Custom Shifter"


def merge_fractal_custom_shifter_research_state(
    base_text: str, local_text: str, base_commit: str,
) -> str:
    """Merge only Custom Shifter state while preserving all unrelated cursors."""
    base = json.loads(base_text)
    local = json.loads(local_text)
    if not isinstance(base, dict) or not isinstance(local, dict):
        raise SystemExit("research-state root must be a JSON object")

    latest = local.get("latest_audit")
    current = local.get("current_checkpoint")
    if not isinstance(latest, dict) or latest.get("name") != FRACTAL_CUSTOM_SHIFTER_NAME:
        raise SystemExit("local latest_audit is not the Fractal Custom Shifter checkpoint")
    if not isinstance(current, dict) or current.get("name") != FRACTAL_CUSTOM_SHIFTER_NAME:
        raise SystemExit("local current_checkpoint is not the Fractal Custom Shifter checkpoint")

    def exactly_one(rows, name: str, source: str) -> dict:
        if not isinstance(rows, list):
            raise SystemExit(f"{source} must be an array")
        matches = [row for row in rows if isinstance(row, dict) and row.get("name") == name]
        if len(matches) != 1:
            raise SystemExit(f"expected one {source} record named {name!r}; found {len(matches)}")
        return matches[0]

    completed_entry = exactly_one(
        local.get("completed_checkpoints"), FRACTAL_CUSTOM_SHIFTER_NAME,
        "local completed_checkpoints",
    )
    active_entry = exactly_one(
        local.get("active_goal_checkpoints"), FRACTAL_CUSTOM_SHIFTER_NAME,
        "local active_goal_checkpoints",
    )
    previous = local.get("previous_checkpoint")
    if not isinstance(previous, dict) or previous.get("name") != (
        "Line 6 Helix Stadium Tesselator — project-authored captured-sequence delay"
    ):
        raise SystemExit("local previous_checkpoint is not the Tesselator checkpoint")

    completed = base.get("completed_checkpoints")
    active = base.get("active_goal_checkpoints")
    if not isinstance(completed, list) or not isinstance(active, list):
        raise SystemExit("base checkpoint arrays are missing or invalid")
    for rows, source in ((completed, "completed_checkpoints"), (active, "active_goal_checkpoints")):
        if any(isinstance(row, dict) and row.get("name") == FRACTAL_CUSTOM_SHIFTER_NAME for row in rows):
            raise SystemExit(f"Fractal Custom Shifter already exists in base {source}")

    expected = dict(base)
    for key in (
        "updated", "latest_audit", "current_checkpoint", "previous_checkpoint",
        "continuation_cursor", "capability_audit_cursor",
    ):
        if key not in local:
            raise SystemExit(f"local research state is missing required field {key!r}")
        expected[key] = local[key]
    expected["previous_checkpoint_commit"] = base_commit
    expected["completed_checkpoints"] = completed + [completed_entry]
    expected["active_goal_checkpoints"] = active + [active_entry]

    def replace_root_value(text: str, key: str, value: object) -> str:
        while True:
            matches = list(re.finditer(rf'(?m)^  "{re.escape(key)}":\s*', text))
            if len(matches) <= 1:
                break
            duplicate = matches[0]
            _, duplicate_end = json.JSONDecoder().raw_decode(text, duplicate.end())
            if duplicate_end >= len(text) or text[duplicate_end] != ",":
                raise SystemExit(f"duplicate root field {key!r} has no removable comma")
            remove_end = duplicate_end + 1
            if remove_end < len(text) and text[remove_end] == "\r":
                remove_end += 1
            if remove_end < len(text) and text[remove_end] == "\n":
                remove_end += 1
            text = text[:duplicate.start()] + text[remove_end:]

        match = re.search(rf'(?m)^  "{re.escape(key)}":\s*', text)
        if match is None:
            rendered = json.dumps(value, ensure_ascii=False, indent=2).splitlines()
            value_text = rendered[0] + "".join("\n  " + line for line in rendered[1:])
            root_end = text.rfind("}")
            if root_end < 0:
                raise SystemExit("base research state has no root object terminator")
            prefix = text[:root_end].rstrip()
            separator = "" if prefix.strip() == "{" else ","
            return prefix + separator + f'\n  "{key}": ' + value_text + "\n" + text[root_end:]

        value_start = match.end()
        _, value_end = json.JSONDecoder().raw_decode(text, value_start)
        rendered = json.dumps(value, ensure_ascii=False, indent=2).splitlines()
        value_text = rendered[0] + "".join("\n  " + line for line in rendered[1:])
        return text[:value_start] + value_text + text[value_end:]

    def append_array_entry(text: str, key: str, entry: dict) -> str:
        match = re.search(rf'(?m)^  "{re.escape(key)}":\s*', text)
        if match is None:
            raise SystemExit(f"base research state has no array {key!r}")
        array_start = match.end()
        rows, array_end = json.JSONDecoder().raw_decode(text, array_start)
        if not isinstance(rows, list):
            raise SystemExit(f"base research state field {key!r} is not an array")
        entry_lines = json.dumps(entry, ensure_ascii=False, indent=2).splitlines()
        entry_text = "\n    ".join(entry_lines)
        array_content = text[array_start + 1:array_end - 1].rstrip()
        insertion = ("," if rows else "") + "\n    " + entry_text + "\n  "
        return (
            text[:array_start + 1]
            + array_content
            + insertion
            + text[array_end - 1:]
        )

    def root_value_text(text: str, key: str) -> str:
        match = re.search(rf'(?m)^  "{re.escape(key)}":\s*', text)
        if match is None:
            raise SystemExit(f"research state lost root field {key!r}")
        _, end = json.JSONDecoder().raw_decode(text, match.end())
        return text[match.start():end]

    base_next_research = root_value_text(base_text, "next_research")
    merged_text = base_text
    for key in (
        "updated", "previous_checkpoint_commit", "latest_audit", "current_checkpoint",
        "previous_checkpoint", "continuation_cursor", "capability_audit_cursor",
    ):
        value = base_commit if key == "previous_checkpoint_commit" else expected[key]
        merged_text = replace_root_value(merged_text, key, value)
    merged_text = append_array_entry(merged_text, "completed_checkpoints", completed_entry)
    merged_text = append_array_entry(merged_text, "active_goal_checkpoints", active_entry)

    merged = json.loads(merged_text)
    if merged != expected:
        raise SystemExit("Fractal Custom Shifter research-state merge changed unrelated data")
    if root_value_text(merged_text, "next_research") != base_next_research:
        raise SystemExit("independent next_research queue bytes changed during checkpoint merge")
    return merged_text


def _expected_fractal_custom_shifter_research_state(base_commit: str) -> str:
    base_text = git("show", f"{base_commit}:research-state.json")
    local_text = (ROOT / "research-state.json").read_text(encoding="utf-8")
    return merge_fractal_custom_shifter_research_state(base_text, local_text, base_commit)


def verify_staged_fractal_custom_shifter_research_state(base_commit: str | None = None) -> None:
    base_commit = base_commit or git("rev-parse", "HEAD").strip()
    expected = _expected_fractal_custom_shifter_research_state(base_commit)
    staged = git("show", ":research-state.json")
    if staged != expected:
        raise SystemExit("staged research-state.json is not the isolated Custom Shifter merge")


def stage_fractal_custom_shifter_research_state(base_commit: str | None = None) -> None:
    base_commit = base_commit or git("rev-parse", "HEAD").strip()
    merged_text = _expected_fractal_custom_shifter_research_state(base_commit)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", prefix="multifx-fractal-custom-shifter-state-",
        suffix=".json", delete=False,
    ) as staged_file:
        staged_file.write(merged_text)
        staged_path = Path(staged_file.name)
    try:
        blob = git("hash-object", "-w", str(staged_path)).strip()
        git("update-index", "--add", "--cacheinfo", f"100644,{blob},research-state.json")
    finally:
        staged_path.unlink(missing_ok=True)
    verify_staged_fractal_custom_shifter_research_state(base_commit)
    print("Merged only the Custom Shifter checkpoint; independent queues and base records preserved.")


def stage_checkpoint_paths(checkpoint: str, paths: list[str]) -> None:
    pre_staged = set(git("diff", "--cached", "--name-only").splitlines())
    if pre_staged:
        if not pre_staged.issubset(set(paths)):
            raise SystemExit(
                "Refusing to stage over unrelated index changes: " + ", ".join(sorted(pre_staged))
            )
        # Fractal Surround Delay checkpoint recovery may resume after a partial
        # attempt, but only when each staged partial file still matches markers.
        verify_partial_staging(checkpoint, pre_staged)
        partial = PARTIAL_CHECKPOINT_HUNKS.get(checkpoint, {})
        line_partial = PARTIAL_CHECKPOINT_LINE_SELECTORS.get(checkpoint, {})
        # Checkpoint-untracked-recovery: git diff omits untracked files, so stage
        # an explicitly listed new checkpoint file before inspecting its diff.
        status = git("status", "--porcelain=v1", "--untracked-files=all")
        untracked = {
            line[3:] for line in status.splitlines() if line.startswith("?? ")
        }
        for path in paths:
            if checkpoint == "fractal-custom-shifter" and path == "research-state.json":
                if path in pre_staged:
                    verify_staged_fractal_custom_shifter_research_state()
                else:
                    stage_fractal_custom_shifter_research_state()
                continue
            if checkpoint == "muff-fuzz" and path == "research-state.json":
                if path not in pre_staged:
                    stage_muff_fuzz_research_state()
                continue
            if checkpoint == "glooper" and path == "research-state.json":
                if path not in pre_staged:
                    stage_glooper_research_state()
                continue
            # The exact staged selector was verified above; do not try to
            # select its already-staged lines from the residual worktree diff.
            if already_verified_line_selected_path(path, pre_staged, line_partial):
                continue
            if path in untracked:
                if path in line_partial:
                    raise SystemExit(f"Line-selected checkpoint path is untracked and cannot be scoped safely: {path}")
                git("add", "--", path, capture=False)
                continue
            remaining_context = 0 if path in line_partial else 3
            remaining_diff = git(
                "diff", "--no-ext-diff", f"--unified={remaining_context}", "--", path
            )
            if not remaining_diff:
                continue
            markers = partial.get(path)
            if markers is None and path not in line_partial:
                git("add", "--", path, capture=False)
            else:
                # Resume a partially staged path by selecting only remaining
                # checkpoint-marked hunks rather than broad-staging its edits.
                stage_partial_path(
                    path, markers or (),
                    context=(0 if path in line_partial else partial_checkpoint_context(checkpoint, path)),
                    insertion_only_markers=partial_checkpoint_insertion_only_markers(checkpoint, path),
                    allow_no_match=True,
                    checkpoint=checkpoint,
                )
        return

    partial = PARTIAL_CHECKPOINT_HUNKS.get(checkpoint, {})
    line_partial = PARTIAL_CHECKPOINT_LINE_SELECTORS.get(checkpoint, {})
    status = git("status", "--porcelain=v1", "--untracked-files=all")
    untracked = {
        line[3:] for line in status.splitlines() if line.startswith("?? ")
    }
    for path in paths:
        if checkpoint == "fractal-custom-shifter" and path == "research-state.json":
            stage_fractal_custom_shifter_research_state()
            continue
        if checkpoint == "muff-fuzz" and path == "research-state.json":
            stage_muff_fuzz_research_state()
            continue
        if checkpoint == "glooper" and path == "research-state.json":
            stage_glooper_research_state()
            continue
        if path in untracked:
            if path in line_partial:
                raise SystemExit(f"Line-selected checkpoint path is untracked and cannot be scoped safely: {path}")
            # A new file has no diff hunks until Git knows about it. The
            # checkpoint path allowlist is the explicit scope for staging it.
            git("add", "--", path, capture=False)
            continue
        if checkpoint == "fractal-phaser-global-mix" and path == "web/app.js":
            stage_phaser_global_mix_web_app()
            continue
        markers = partial.get(path)
        if markers is None and path not in line_partial:
            git("add", "--", path, capture=False)
            continue

        stage_partial_path(
            path, markers or (),
            context=(0 if path in line_partial else partial_checkpoint_context(checkpoint, path)),
            insertion_only_markers=partial_checkpoint_insertion_only_markers(checkpoint, path),
            checkpoint=checkpoint,
        )


def verify_partial_staging(
    checkpoint: str, staged_paths: set[str] | None = None
) -> None:
    partial = PARTIAL_CHECKPOINT_HUNKS.get(checkpoint, {})
    line_partial = PARTIAL_CHECKPOINT_LINE_SELECTORS.get(checkpoint, {})
    for path in sorted(set(partial) | set(line_partial)):
        if staged_paths is not None and path not in staged_paths:
            # Fractal Surround Delay checkpoint recovery validates staged files only.
            continue
        if checkpoint == "muff-fuzz" and path == "research-state.json":
            base_commit = git("rev-parse", "HEAD").strip()
            remote_state = git("show", "HEAD:research-state.json")
            local_state = (ROOT / path).read_text(encoding="utf-8")
            verify_muff_fuzz_staged_research_state(
                git("show", ":research-state.json"),
                remote_state,
                local_state,
                base_commit,
            )
            continue
        if checkpoint == "glooper" and path == "research-state.json":
            base_commit = git("rev-parse", "HEAD").strip()
            remote_state = git("show", "HEAD:research-state.json")
            local_state = (ROOT / path).read_text(encoding="utf-8")
            verify_glooper_staged_research_state(
                git("show", ":research-state.json"),
                remote_state,
                local_state,
                base_commit,
            )
            continue
        if path in line_partial:
            diff_options = ["--no-ext-diff", "--unified=0"]
            if checkpoint == "fast-hard-gate":
                diff_options.append("--patience")
            diff = git("diff", "--cached", *diff_options, "--", path)
            try:
                selected = select_staged_checkpoint_line_patch(
                    checkpoint, path, diff,
                )
            except ValueError as error:
                raise SystemExit(f"Invalid staged lines in {path}: {error}") from error
            selected_lines = [
                line for line in selected.splitlines()
                if (line.startswith("+") and not line.startswith("+++"))
                or (line.startswith("-") and not line.startswith("---"))
            ]
            staged_lines = [
                line for line in diff.splitlines()
                if (line.startswith("+") and not line.startswith("+++"))
                or (line.startswith("-") and not line.startswith("---"))
            ]
            if selected_lines != staged_lines:
                mismatch = next(
                    (
                        index
                        for index, pair in enumerate(zip(selected_lines, staged_lines))
                        if pair[0] != pair[1]
                    ),
                    min(len(selected_lines), len(staged_lines)),
                )
                raise SystemExit(
                    f"Refusing to publish staged operations that differ from exact line selector in {path}; "
                    f"selected_operations={len(selected_lines)}, staged_operations={len(staged_lines)}, "
                    f"first_difference={mismatch + 1}, "
                    f"selected={selected_lines[mismatch] if mismatch < len(selected_lines) else '<end>'!r}, "
                    f"staged={staged_lines[mismatch] if mismatch < len(staged_lines) else '<end>'!r}, "
                    f"selected_window={selected_lines[max(0, mismatch - 2):mismatch + 4]!r}, "
                    f"staged_window={staged_lines[max(0, mismatch - 2):mismatch + 4]!r}"
                )
            continue
        markers = partial[path]
        # Validate staged minimal-context hunks with the same selector used during staging.
        context = partial_checkpoint_context(checkpoint, path)
        diff = git("diff", "--cached", "--no-ext-diff", f"--unified={context}", "--", path)
        try:
            _, hunk_count, selected_hunk_count = select_patch_hunks(
                diff, markers,
                insertion_only_markers=partial_checkpoint_insertion_only_markers(checkpoint, path),
            )
        except SystemExit as error:
            # Fractal Surround Delay checkpoint recovery identifies a bad staged file.
            raise SystemExit(f"Invalid staged hunks in {path}: {error}") from error
        if selected_hunk_count != hunk_count:
            raise SystemExit(
                f"Refusing to publish unmarked staged hunks in {path}: "
                f"selected {selected_hunk_count} of {hunk_count}"
            )


def inspect(checkpoint: str) -> tuple[list[str], list[str], str, str]:
    if checkpoint not in CHECKPOINTS:
        raise SystemExit("Unknown checkpoint: " + checkpoint)
    checkpoint_paths, _ = CHECKPOINTS[checkpoint]
    checkpoint_paths = set(checkpoint_paths)
    branch = git("branch", "--show-current").strip()
    remote_url = git("remote", "get-url", "origin").strip()
    normalized = remote_url.lower().removesuffix(".git")
    if "github.com/kokizzu/multifx" not in normalized:
        raise SystemExit(f"origin does not identify kokizzu/multifx: {remote_url}")
    default_info = git("ls-remote", "--symref", "origin", "HEAD")
    default_ref = next((line.split()[1] for line in default_info.splitlines() if line.startswith("ref:")), "")
    if default_ref != "refs/heads/main":
        raise SystemExit(f"Upstream default branch is {default_ref or 'unknown'}, expected refs/heads/main")
    if branch != "main":
        raise SystemExit(f"Current branch is {branch or 'detached HEAD'}, expected main")
    upstream = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}").strip()
    if upstream != "origin/main":
        raise SystemExit(f"Tracked upstream is {upstream or 'none'}, expected origin/main")

    remote_main = next(
        (line.split()[0] for line in git("ls-remote", "origin", "refs/heads/main").splitlines() if line.strip()),
        "",
    )
    head = git("rev-parse", "HEAD").strip()
    if not remote_main or head != remote_main:
        raise SystemExit("Local main is not exactly at the current upstream main; synchronize safely before publishing")

    status = git("status", "--porcelain=v1", "--untracked-files=all")
    paths: list[str] = []
    staged: list[str] = []
    for line in status.splitlines():
        code = line[:2]
        path = line[3:]
        if path.startswith('"'):
            raise SystemExit(f"Unusual quoted path needs manual review: {line}")
        paths.append(path)
        if code[0] not in (" ", "?"):
            staged.append(path)
    unexpected_staged = sorted(set(staged) - checkpoint_paths)
    if unexpected_staged:
        raise SystemExit(
            "Refusing to publish with staged changes outside the selected checkpoint: "
            + ", ".join(unexpected_staged)
        )
    workflows = [path for path in checkpoint_paths if path.startswith(".github/workflows/")]
    if workflows:
        raise SystemExit("Refusing to include workflow paths in a checkpoint: " + ", ".join(workflows))
    selected = sorted(set(paths) & checkpoint_paths)
    deferred = sorted(set(paths) - checkpoint_paths)
    if not selected:
        raise SystemExit("No changed files for checkpoint " + checkpoint)
    return selected, deferred, branch, remote_url


def check_selected_patch_whitespace(
    patch: str,
    *,
    repo_root: Path,
    staged: bool,
    checkpoint: str,
    path: str,
) -> None:
    """Check whitespace only in the already selected checkpoint patch text."""
    if not patch.strip():
        return

    import re

    selected_file = repo_root / path
    current_lines = selected_file.read_text(encoding="utf-8").splitlines()
    hunk_start: int | None = None
    new_line_number = 0
    errors: list[str] = []
    for patch_line in patch.splitlines():
        hunk = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", patch_line)
        if hunk:
            hunk_start = int(hunk.group(1))
            new_line_number = hunk_start - 1
            continue
        if hunk_start is None or patch_line.startswith(("diff ", "index ", "--- ", "+++ ", "\\")):
            continue
        if patch_line.startswith("+"):
            added_line = patch_line[1:]
            new_line_number += 1
            if added_line.endswith((" ", "\t")):
                errors.append(f"line {new_line_number}: trailing whitespace")
            elif re.search(r" +\t", added_line):
                errors.append(f"line {new_line_number}: space before tab")
            elif not added_line and new_line_number == len(current_lines):
                errors.append(f"line {new_line_number}: new blank line at EOF")
        elif patch_line.startswith(" "):
            new_line_number += 1
        elif patch_line.startswith("-"):
            continue

    if errors:
        source = "staged" if staged else "unstaged"
        raise ValueError(
            f"Selected {source} {checkpoint} patch has whitespace errors in "
            f"{path}: " + "; ".join(errors)
        )


def plan(checkpoint: str) -> list[str]:
    paths, deferred, branch, remote_url = inspect(checkpoint)
    if checkpoint not in {"multiband-compressor", "acoustic-simulator"}:
        git("diff", "--check", "--", *paths)
    git("diff", "--cached", "--check", "--", *paths)
    print(f"Repository: {remote_url}")
    print(f"Branch: {branch} (verified upstream default; local HEAD matches origin/main)")
    base_commit = git("rev-parse", "HEAD").strip()
    base_tree = git("rev-parse", "HEAD^{tree}").strip()
    print(f"Base commit: {base_commit}")
    print(f"Base tree: {base_tree}")
    print("Base file modes:")
    for entry in git("ls-tree", "-r", "HEAD", "--", *paths).splitlines():
        print("  " + entry)
    print("Checkpoint: " + checkpoint)
    print("Commit message: " + CHECKPOINTS[checkpoint][1])
    print("Exact changed paths:")
    for path in paths:
        print("  " + path)
    stat = git("diff", "--stat", "--", *paths)
    print(stat.rstrip() or "Untracked files are listed above; no tracked diff stat yet.")
    status = git("status", "--porcelain=v1", "--untracked-files=all")
    untracked = {line[3:] for line in status.splitlines() if line.startswith("?? ")}
    staged_paths = set(git("diff", "--cached", "--name-only").splitlines())
    partial = PARTIAL_CHECKPOINT_HUNKS.get(checkpoint, {})
    line_partial = PARTIAL_CHECKPOINT_LINE_SELECTORS.get(checkpoint, {})
    # Show the exact checkpoint patch before publication, including partial-file selections.
    print("Exact patch selected for this checkpoint:")
    for path in paths:
        context = (
            0 if path in line_partial else
            partial_checkpoint_context(checkpoint, path) if path in partial else 1
        )
        diff_options = ["--no-ext-diff", f"--unified={context}"]
        if checkpoint == "fast-hard-gate":
            # Keep review/staging selectors aligned with the patience diff used
            # to isolate the browser smoke from its adjacent Tremolo test.
            diff_options.append("--patience")
        staged_diff = git("diff", *diff_options, "--cached", "--", path)
        unstaged_diff = git("diff", *diff_options, "--", path)
        diff = staged_diff if path in staged_paths else unstaged_diff
        if checkpoint == "muff-fuzz" and path == "research-state.json":
            remote_state = git("show", "HEAD:research-state.json")
            local_state = (ROOT / path).read_text(encoding="utf-8")
            try:
                merged_state = merge_muff_fuzz_research_state(
                    remote_state, local_state, base_commit,
                )
                selected_state_patch = muff_fuzz_research_state_patch(
                    remote_state, local_state, base_commit,
                )
            except ValueError as error:
                raise SystemExit(f"Cannot merge Fuzz research-state safely: {error}") from error
            if path in staged_paths:
                verify_muff_fuzz_staged_research_state(
                    git("show", ":research-state.json"),
                    remote_state,
                    local_state,
                    base_commit,
                )
            print(selected_state_patch, end="")
            continue
        if checkpoint == "glooper" and path == "research-state.json":
            remote_state = git("show", "HEAD:research-state.json")
            local_state = (ROOT / path).read_text(encoding="utf-8")
            try:
                merged_state = merge_glooper_research_state(
                    remote_state, local_state, base_commit,
                )
                selected_state_patch = glooper_research_state_patch(
                    remote_state, local_state, base_commit,
                )
            except ValueError as error:
                raise SystemExit(f"Cannot merge Glooper research-state safely: {error}") from error
            if path in staged_paths:
                verify_glooper_staged_research_state(
                    git("show", ":research-state.json"),
                    remote_state,
                    local_state,
                    base_commit,
                )
            print(selected_state_patch, end="")
            continue
        if path in line_partial and diff:
            try:
                selected = select_checkpoint_line_patch(checkpoint, path, diff)
            except ValueError as error:
                headers = ", ".join(
                    line for line in diff.splitlines() if line.startswith("@@ ")
                )
                raise SystemExit(
                    f"Cannot select exact checkpoint lines in {path}: {error}; "
                    f"available hunks: {headers}"
                ) from error
            if path in staged_paths and selected != diff:
                raise SystemExit(
                    f"Staged diff in {path} is not exactly the checkpoint line selection"
                )
            diff = selected
            if checkpoint == "multiband-compressor":
                try:
                    check_selected_patch_whitespace(
                        diff,
                        repo_root=ROOT,
                        staged=path in staged_paths,
                        checkpoint=checkpoint,
                        path=path,
                    )
                except ValueError as error:
                    raise SystemExit(str(error)) from error
        elif path in partial and diff:
            try:
                diff, _, _ = select_patch_hunks(
                    diff, partial[path],
                    insertion_only_markers=partial_checkpoint_insertion_only_markers(checkpoint, path),
                )
            except SystemExit as error:
                print(f"Unselected candidate diff for {path}: {error}")
        validate_selected_checkpoint_patch(checkpoint, path, diff)
        if diff:
            print(diff, end="" if diff.endswith("\n") else "\n")
        elif path in untracked:
            contents = (ROOT / path).read_text(encoding="utf-8").splitlines(keepends=True)
            print("".join(unified_diff([], contents, fromfile="/dev/null", tofile="b/" + path)), end="")
    print("No workflow files are included. Only the paths above will be staged.")
    if deferred:
        print("Preserved outside-checkpoint paths (not staged):")
        for path in deferred:
            print("  " + path)
    return paths


def publish(checkpoint: str) -> None:
    paths, _, _, _ = inspect(checkpoint)
    staged_paths = set(git("diff", "--cached", "--name-only").splitlines())
    if not staged_paths:
        stage_checkpoint_paths(checkpoint, paths)
        staged_paths = set(git("diff", "--cached", "--name-only").splitlines())
    if staged_paths != set(paths):
        raise SystemExit("Staged paths differ from the reviewed checkpoint; refusing to publish")
    verify_partial_staging(checkpoint, staged_paths)
    # Publication consumes the already-staged checkpoint. Re-running the raw
    # worktree plan here can compare normalized cached hunk headers against the
    # worktree-only selector map. Validate the index directly instead: its
    # exact path allowlist is checked above and line-selected files use the
    # staged selector map in verify_partial_staging().
    verify_partial_staging(checkpoint, staged_paths)
    print("Verified staged checkpoint path allowlist and cached line selectors.")
    git("diff", "--cached", "--check")
    print("Staged diff:")
    print(git("diff", "--cached", "--stat").rstrip())
    staged = set(git("diff", "--cached", "--name-only").splitlines())
    if staged != set(paths):
        raise SystemExit("Staged paths differ from reviewed checkpoint; stopping before commit")
    git("commit", "-m", CHECKPOINTS[checkpoint][1], capture=False)
    commit = git("rev-parse", "HEAD").strip()
    git("push", "origin", "main", capture=False)
    remote_main = next(
        (line.split()[0] for line in git("ls-remote", "origin", "refs/heads/main").splitlines() if line.strip()),
        "",
    )
    if remote_main != commit:
        raise SystemExit(f"Push verification failed: local {commit}, remote {remote_main or 'missing'}")
    print(f"Published and verified commit {commit} on origin/main")


def stage(checkpoint: str) -> None:
    paths, deferred, branch, remote_url = inspect(checkpoint)
    stage_checkpoint_paths(checkpoint, paths)
    staged_paths = set(git("diff", "--cached", "--name-only").splitlines())
    if staged_paths != set(paths):
        raise SystemExit(
            "Staged paths differ from the selected checkpoint; "
            "review the index and stop before commit"
        )
    verify_partial_staging(checkpoint, staged_paths)
    git("diff", "--cached", "--check")
    print(f"Repository: {remote_url}")
    print(f"Branch: {branch} (verified upstream default; local HEAD matches origin/main)")
    print(f"Base commit: {git('rev-parse', 'HEAD').strip()}")
    print("Checkpoint: " + checkpoint)
    print("Commit message: " + CHECKPOINTS[checkpoint][1])
    print("Exact staged paths:")
    for path in paths:
        print("  " + path)
    stat = git("diff", "--cached", "--stat", "--", *paths)
    print(stat.rstrip() or "No staged diff stat.")
    print("Full staged patch:")
    patch = git("diff", "--cached", "--", *paths)
    print(patch, end="" if patch.endswith("\n") else "\n")
    if deferred:
        print("Preserved outside-checkpoint paths (not staged):")
        for path in deferred:
            print("  " + path)
    print("Staged only; no commit or push was performed.")


def unstage(checkpoint: str) -> None:
    paths, _, branch, remote_url = inspect(checkpoint)
    staged_paths = set(git("diff", "--cached", "--name-only").splitlines())
    if not staged_paths:
        print("No staged paths to unstage.")
        return
    if not staged_paths.issubset(set(paths)):
        raise SystemExit(
            "Refusing to unstage paths outside the selected checkpoint: "
            + ", ".join(sorted(staged_paths - set(paths)))
        )
    git("restore", "--staged", "--", *sorted(staged_paths), capture=False)
    print(f"Repository: {remote_url}")
    print(f"Branch: {branch} (verified upstream default)")
    print("Removed only staged state for these checkpoint paths; worktree contents were preserved:")
    for path in sorted(staged_paths):
        print("  " + path)


def filter_diff_hunks(diff: str, markers: tuple[str, ...]) -> str:
    """Show only zero-context diff hunks containing a requested marker."""
    if not markers:
        return diff
    folded_markers = tuple(marker.casefold() for marker in markers)
    output: list[str] = []
    file_header: list[str] = []
    hunk: list[str] = []
    file_header_emitted = False

    def flush_hunk() -> None:
        nonlocal file_header_emitted
        if not hunk:
            return
        haystack = "".join((*file_header, *hunk)).casefold()
        if any(marker in haystack for marker in folded_markers):
            if not file_header_emitted:
                output.extend(file_header)
                file_header_emitted = True
            output.extend(hunk)

    for line in diff.splitlines(keepends=True):
        if line.startswith("diff --git "):
            flush_hunk()
            file_header = [line]
            hunk = []
            file_header_emitted = False
        elif line.startswith("@@ "):
            flush_hunk()
            hunk = [line]
        elif hunk:
            hunk.append(line)
        else:
            file_header.append(line)
    flush_hunk()
    return "".join(output)


FAST_HARD_GATE_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/fast_hard_gate_bench.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/fast_hard_gate.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/checkpoint_line_selectors.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/fast_hard_gate.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_fast_hard_gate.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fast-hard-gate"] = (
    FAST_HARD_GATE_CHECKPOINT_PATHS,
    "feat: add project-authored Fast Hard Gate",
)
PARTIAL_CHECKPOINT_HUNKS["fast-hard-gate"] = {
    "CMakeLists.txt": ("fast_hard_gate",),
    "EFFECTS_MATRIX.md": ("Current picker addition (2026-11-29)", "`fast-hard-gate`"),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("## Line 6 Helix Stadium XL Hard Gate",),
    "IMPLEMENTATION_CHECKLIST.md": ("`DYN-02`",),
    "LATENCY_AND_QUALITY.md": ("## Line 6 Helix Stadium Hard Gate",),
    "RESEARCH.md": ("## Line 6 Helix Stadium XL Hard Gate source boundary",),
    "include/tabletfx/effects.hpp": ("fast_hard_gate.hpp",),
    "make/effects.mk": ("test-fast-hard-gate",),
    "make/publish.mk": ("PUBLISH_CHECKPOINTS += fast-hard-gate", "publish-fast-hard-gate"),
    "research-state.json": (
        "Line 6 Helix Stadium XL Hard Gate audit and project-authored Fast Hard Gate",
        "Fractal Audio FM9 Mark II Turbo",
    ),
    "scripts/publish_checkpoint.py": (
        "FAST_HARD_GATE_CHECKPOINT_PATHS",
        'CHECKPOINTS["fast-hard-gate"]',
        'PARTIAL_CHECKPOINT_HUNKS["fast-hard-gate"]',
    ),
    "scripts/run_cmake.py": ("bench_fast_hard_gate", "bench-fast-hard-gate"),
    "scripts/web.py": (
        "fast_hard_gate_only",
        "test-fast-hard-gate",
        "fast_hard_gate.cpp",
    ),
    "src/web/wasm_chain.cpp": (
        "fast_hard_gate_",
        "configure_fast_hard_gate",
        "tf_chain_set_fast_hard_gate",
    ),
    "web/app.js": (
        "fastHardGate",
        "Fast Hard Gate · project-authored",
        "EFFECT_NAMES.length !== 129",
        "parityEnabled[128] = false",
    ),
    "web/audio-worklet.js": ("fast-hard-gate", "fastHardGate"),
    "web/index.html": ("data-effect=\"128\"", "fast-hard-gate-threshold-db"),
}
def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "stage", "unstage", "publish", "diff"))
    parser.add_argument("--checkpoint", choices=tuple(CHECKPOINTS),
                        default=DEFAULT_CHECKPOINT)
    parser.add_argument("--path", action="append", default=[],
                        help="Limit diff inspection to an allowed checkpoint path; repeat as needed")
    parser.add_argument("--match", action="append", default=[],
                        help="Show only diff hunks containing a marker; repeat as needed")
    args = parser.parse_args()
    if args.mode == "plan":
        plan(args.checkpoint)
    elif args.mode == "stage":
        stage(args.checkpoint)
    elif args.mode == "unstage":
        unstage(args.checkpoint)
    elif args.mode == "diff":
        paths, _ = CHECKPOINTS[args.checkpoint]
        if args.path:
            unknown = sorted(set(args.path).difference(paths))
            if unknown:
                parser.error("diff path is outside the checkpoint allowlist: " + ", ".join(unknown))
            paths = tuple(dict.fromkeys(args.path))
        diff_command = ["git", "diff", "--no-ext-diff", "--unified=0"]
        if args.checkpoint == "fast-hard-gate":
            diff_command.append("--patience")
        result = subprocess.run(
            [*diff_command, "HEAD", "--", *paths],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        if args.match:
            print("Diff marker filter:", ", ".join(args.match))
        print(filter_diff_hunks(result.stdout, tuple(args.match)), end="")
    else:
        publish(args.checkpoint)


PARTIAL_CHECKPOINT_HUNKS["axom-source-audit"] = {
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "Flagship effect implementation checklist (source status 2026-11-27)",
        "V1.9.2 dated 2026-10-26",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "Melofty AXOM MAX — current effect-source audit (2026-11-27)",
    ),
    "RESEARCH.md": (
        "MELOFTY downloads page](https://www.meloftyaudio.com/support/downloads), rechecked 2026-11-27",
    ),
    "research-state.json": (
        '"previous_checkpoint_commit": "c10e62fd87908f584112cf52c35df9e7c164a396"',
        '"next_device": "Fender Tone Master Pro"',
        '"next_feature": "Extend the existing categorized Phaser',
    ),
    "scripts/publish_checkpoint.py": (
        '"make/publish.mk"',
        'PARTIAL_CHECKPOINT_HUNKS["axom-source-audit"]',
    ),
}

PARTIAL_CHECKPOINT_HUNKS["stadium-dynamics-sidechain"] = {
    "EFFECTS_MATRIX.md": ("pre-effect dry chain for threshold detection",),
    "IMPLEMENTATION_CHECKLIST.md": (
        "Status marks in the first column",
        "DYN-15",
        "Project-authored Studio Compressor controls:",
    ),
    "LATENCY_AND_QUALITY.md": ("0.0930% | 0.0934% | 0.1226% | 0.3034% | 1.3388%",),
    "research-state.json": (
        "81,727,276 B",
        "14.5808% for Pre-effect Dry Chain",
    ),
    "web/app.js": (
        "compressorSidechainSource",
        "updateCompressorSidechainSource",
        "focusedEffectOnly",
    ),
}

# Some adjacent independent edits share a normal-context diff hunk. Keep the
# Sidechain browser parameter isolated from the pending Phaser stereo defaults.
PARTIAL_CHECKPOINT_CONTEXT = {
    "stadium-dynamics-sidechain": {"web/app.js": 0},
    "fractal-multitap-global-mix": {"web/app.js": 1, "scripts/web.py": 0},
    "synth-texture-reverb": {
        "CMakeLists.txt": 0,
        "FLAGSHIP_EFFECT_COMPARISON.md": 0,
        "IMPLEMENTATION_CHECKLIST.md": 0,
        "LATENCY_AND_QUALITY.md": 0,
        "make/effects.mk": 0,
        "research-state.json": 0,
        "scripts/checkpoint_line_selectors.py": 0,
        "scripts/publish_checkpoint.py": 0,
        "scripts/run_cmake.py": 0,
        "scripts/test_checkpoint_line_selectors.py": 0,
        "web/audio-worklet.js": 0,
        "web/index.html": 0,
    },
}
PARTIAL_CHECKPOINT_CONTEXT["fast-hard-gate"] = {
    path: 0 for path in FAST_HARD_GATE_CHECKPOINT_PATHS
    if path not in {
        "apps/fast_hard_gate_bench.cpp",
        "include/tabletfx/effects/fast_hard_gate.hpp",
        "src/effects/fast_hard_gate.cpp",
        "tests/test_fast_hard_gate.cpp",
    }
}
PARTIAL_CHECKPOINT_INSERTION_ONLY_HUNKS = {
    "muff-fuzz": {
        "web/app.js": (
            "runMuffFuzzBrowserSmokeTestModule",
            "async function runMuffFuzzBrowserSmokeTest",
        ),
        "scripts/test_checkpoint_line_selectors.py": (
            "class MuffFuzzBrowserInsertionGuardTests",
        ),
    },
    "fractal-multitap-global-mix": {
        "web/app.js": ("runFractalMultitapGlobalMixBrowserSmokeTest",),
    },
    "euclidean-delay": {
        "web/app.js": ("runEuclideanDelayBrowserSmokeTest",),
        "scripts/web.py": ("euclidean_delay_only", "test-euclidean-delay"),
        "scripts/publish_checkpoint.py": ("EUCLIDEAN_DELAY_CHECKPOINT_PATHS",),
    },
}


def partial_checkpoint_context(checkpoint: str, path: str) -> int:
    return PARTIAL_CHECKPOINT_CONTEXT.get(checkpoint, {}).get(path, 1)


def partial_checkpoint_insertion_only_markers(checkpoint: str, path: str) -> tuple[str, ...]:
    return PARTIAL_CHECKPOINT_INSERTION_ONLY_HUNKS.get(checkpoint, {}).get(path, ())


ESSEX_VIBE_CHECKPOINT_PATHS = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/essex_vibe_bench.cpp",
    "include/tabletfx/effects/essex_vibe.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/checkpoint_line_selectors.py",
    "scripts/test_checkpoint_line_selectors.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/essex_vibe.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_essex_vibe.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["essex-vibe"] = (
    ESSEX_VIBE_CHECKPOINT_PATHS,
    "feat: add categorized Essex Vibe",
)
PARTIAL_CHECKPOINT_HUNKS["essex-vibe"] = {
    "FLAGSHIP_EFFECT_COMPARISON.md": ("## Line 6 Helix Stadium XL — Essex Vibe",),
    "IMPLEMENTATION_CHECKLIST.md": ("## Line 6 Helix Stadium XL — Essex Vibe",),
    "LATENCY_AND_QUALITY.md": ("Essex Vibe",),
    "make/publish.mk": ("PUBLISH_CHECKPOINTS += essex-vibe",),
    "research-state.json": ("Line 6 Helix Stadium XL — Essex Vibe",),
    "scripts/publish_checkpoint.py": (
        "ESSEX_VIBE_CHECKPOINT_PATHS",
        'CHECKPOINTS["essex-vibe"]',
        'PARTIAL_CHECKPOINT_HUNKS["essex-vibe"]',
    ),
    "scripts/test_checkpoint_line_selectors.py": (
        "class EssexVibeSelectorTests",
        "test_scoped_replacement_excludes_repeated_lines_and_is_idempotent",
    ),
    "scripts/run_cmake.py": ("bench-essex-vibe",),
    "scripts/web.py": ("test-essex-vibe",),
    "src/web/wasm_chain.cpp": ("essex_vibe",),
    "web/audio-worklet.js": ("essex-vibe",),
    "web/app.js": ("runEssexVibeBrowserSmokeTest", "essex-vibe"),
    "web/index.html": ("essex-vibe-rate", "Essex Vibe"),
}

EUCLIDEAN_DELAY_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "Makefile",
    "RESEARCH.md",
    "apps/euclidean_delay_bench.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/euclidean_delay.hpp",
    "make/effects.mk",
    "make/publish.mk",
    "make/research.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/checkpoint_line_selectors.py",
    "scripts/test_checkpoint_line_selectors.py",
    "scripts/record_euclidean_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/validate_research_state.py",
    "scripts/web.py",
    "src/effects/euclidean_delay.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_euclidean_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)

CHECKPOINTS["euclidean-delay"] = (
    EUCLIDEAN_DELAY_CHECKPOINT_PATHS,
    "feat: add categorized Euclidean Delay",
)
PARTIAL_CHECKPOINT_HUNKS["euclidean-delay"] = {
    "CMakeLists.txt": ("tabletfx_euclidean_delay", "src/effects/euclidean_delay.cpp"),
    "EFFECTS_MATRIX.md": ("Euclidean Delay",),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("## Line 6 Helix Stadium XL — Euclidean Delay",),
    "IMPLEMENTATION_CHECKLIST.md": ("## Line 6 Helix Stadium XL — Euclidean Delay",),
    "LATENCY_AND_QUALITY.md": ("Euclidean Delay",),
    "Makefile": ("include make/effects.mk", "include make/research.mk"),
    "RESEARCH.md": ("## Line 6 Helix Stadium Euclidean Delay",),
    "make/publish.mk": ("PUBLISH_CHECKPOINTS += euclidean-delay",),
    "research-state.json": ("Line 6 Helix Stadium XL — Euclidean Delay",),
    "scripts/publish_checkpoint.py": (
        "EUCLIDEAN_DELAY_CHECKPOINT_PATHS",
        'CHECKPOINTS["euclidean-delay"]',
        'PARTIAL_CHECKPOINT_HUNKS["euclidean-delay"]',
    ),
    "scripts/run_cmake.py": ("bench-euclidean-delay",),
    "scripts/web.py": ("test-euclidean-delay",),
    "include/tabletfx/effects.hpp": ("euclidean_delay.hpp",),
    "src/web/wasm_chain.cpp": ("euclidean_delay",),
    "web/audio-worklet.js": ("euclidean-delay",),
    "web/app.js": ("runEuclideanDelayBrowserSmokeTest", "euclidean-delay"),
    "web/index.html": ("euclidean-delay-step-time", "Euclidean Delay"),
}


FRACTAL_GLOBAL_MIX_CHORUS_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/fractal_chorus_tempo_bench.cpp",
    "include/tabletfx/effects/chorus.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/effects/chorus.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_chorus.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fractal-global-mix-chorus"] = (
    FRACTAL_GLOBAL_MIX_CHORUS_CHECKPOINT_PATHS,
    "feat: add project Global Mix offset to Chorus",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-global-mix-chorus"] = {
    "EFFECTS_MATRIX.md": ("## Fractal FM9-family Global Mix — Chorus subset",),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "## Fractal FM9-family Global Mix — initial Chorus coverage",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "## Fractal FM9-family Global Mix — Chorus subset",
    ),
    "LATENCY_AND_QUALITY.md": (
        "## Fractal FM9-family Global Mix — Chorus subset",
    ),
    "RESEARCH.md": ("## Fractal FM9-family Global Mix source comparison",),
    "research-state.json": (
        "Fractal FM9-family Global Mix — Chorus subset",
        "Complete and publish the Chorus Global Mix subset",
    ),
    "make/publish.mk": (
        "PUBLISH_CHECKPOINTS += fractal-global-mix-chorus",
        "test-fractal-global-mix-chorus",
        "publish-plan-fractal-global-mix-chorus",
    ),
    "scripts/publish_checkpoint.py": (
        "FRACTAL_GLOBAL_MIX_CHORUS_CHECKPOINT_PATHS",
        'CHECKPOINTS["fractal-global-mix-chorus"]',
        'PARTIAL_CHECKPOINT_HUNKS["fractal-global-mix-chorus"]',
        "Minimal-context hunks are used to isolate adjacent user work",
        "part and part.strip()",
    ),
    "scripts/web.py": (
        "fractal_global_mix_chorus_only",
        "test-fractal-global-mix-chorus",
    ),
    "src/web/wasm_chain.cpp": (
        "global_mix_enabled",
        "global_mix_offset = global_mix_offset",
    ),
    "web/app.js": ("chorusGlobalMix", "runFractalGlobalMixChorusBrowserSmokeTest"),
    "web/audio-worklet.js": ("chorusGlobalMix", "globalMixEnabled"),
    "web/index.html": ("chorus-global-mix-enabled", "project Global Effects Mix offset"),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-global-mix-chorus"] = {
    "make/publish.mk": 12,
    "scripts/publish_checkpoint.py": 0,
    "scripts/web.py": 0,
    "src/web/wasm_chain.cpp": 0,
    "web/app.js": 0,
    "web/audio-worklet.js": 0,
    "web/index.html": 0,
    "scripts/publish_checkpoint.py": 1,
}

FRACTAL_GLOBAL_MIX_FLANGER_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "include/tabletfx/effects/flanger.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/flanger.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_flanger.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fractal-global-mix-flanger"] = (
    FRACTAL_GLOBAL_MIX_FLANGER_CHECKPOINT_PATHS,
    "feat: add project Global Mix offset to Flanger",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-global-mix-flanger"] = {
    "CMakeLists.txt": ("tabletfx_fractal_global_mix_flanger_bench",),
    "EFFECTS_MATRIX.md": ("## Fractal FM9-family Global Mix — Flanger subset",),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "## Fractal FM9-family Global Mix — Flanger subset",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "## Fractal FM9-family Global Mix — Flanger subset",
    ),
    "LATENCY_AND_QUALITY.md": (
        "## Fractal FM9-family Global Mix — Flanger subset",
    ),
    "RESEARCH.md": (
        "TabletFX implements project-authored subsets on existing Chorus",
    ),
    "research-state.json": ("Fractal FM9-family Global Mix — Flanger subset",),
    "make/publish.mk": (
        "PUBLISH_CHECKPOINTS += fractal-global-mix-flanger",
        "test-fractal-global-mix-flanger",
        "publish-plan-fractal-global-mix-flanger",
    ),
    "scripts/publish_checkpoint.py": (
        "FRACTAL_GLOBAL_MIX_FLANGER_CHECKPOINT_PATHS",
        'CHECKPOINTS["fractal-global-mix-flanger"]',
        'PARTIAL_CHECKPOINT_HUNKS["fractal-global-mix-flanger"]',
    ),
    "scripts/run_cmake.py": ("bench-fractal-global-mix-flanger",),
    "scripts/web.py": (
        "fractal_global_mix_flanger_only",
        "test-fractal-global-mix-flanger",
    ),
    "include/tabletfx/effects/flanger.hpp": (
        "Project interpretation of Fractal's Global Mix feature",
    ),
    "src/effects/flanger.cpp": (
        "Fractal documents a global ±50% offset but not its equation.",
    ),
    "src/web/wasm_chain.cpp": (
        "parameters.global_mix_enabled = global_mix_enabled != 0U;",
    ),
    "tests/test_flanger.cpp": (
        "test_global_mix_offset_is_opt_in_clamped_and_mode_scoped",
    ),
    "web/app.js": (
        "flangerGlobalMixEnabled",
        "runFractalGlobalMixFlangerBrowserSmokeTest",
    ),
    "web/audio-worklet.js": ("flangerGlobalMix",),
    "web/index.html": (
        "flanger-global-mix-enabled",
        "The Global Mix control applies only in Flanger mode.",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-global-mix-flanger"] = {
    "CMakeLists.txt": 0,
    "EFFECTS_MATRIX.md": 0,
    "FLAGSHIP_EFFECT_COMPARISON.md": 0,
    "IMPLEMENTATION_CHECKLIST.md": 0,
    "LATENCY_AND_QUALITY.md": 0,
    "RESEARCH.md": 0,
    "research-state.json": 0,
    "make/publish.mk": 0,
    "scripts/publish_checkpoint.py": 1,
    "scripts/run_cmake.py": 0,
    "scripts/web.py": 0,
    "src/web/wasm_chain.cpp": 0,
    "web/app.js": 0,
    "web/audio-worklet.js": 0,
    "web/index.html": 0,
}

FRACTAL_GLOBAL_MIX_DELAY_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/fractal_global_mix_delay_bench.cpp",
    "include/tabletfx/effects.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fractal-global-mix-delay"] = (
    FRACTAL_GLOBAL_MIX_DELAY_CHECKPOINT_PATHS,
    "feat: add project Global Mix offset to Delay",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-global-mix-delay"] = {
    "CMakeLists.txt": ("tabletfx_fractal_global_mix_delay_bench",),
    "EFFECTS_MATRIX.md": ("## Fractal FM9-family Global Mix — Delay subset",),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "## Fractal FM9-family Global Mix — Delay subset",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "## Fractal FM9-family Global Mix — Delay subset",
    ),
    "LATENCY_AND_QUALITY.md": (
        "## Fractal FM9-family Global Mix — Delay subset",
    ),
    "RESEARCH.md": (
        "TabletFX implements project-authored subsets on existing Chorus",
    ),
    "research-state.json": ("Fractal FM9-family Global Mix — Delay subset",),
    "apps/fractal_global_mix_delay_bench.cpp": ("delay_global_mix_enabled_plus_20pp",),
    "include/tabletfx/effects.hpp": (
        "configure_global_mix_offset(bool enabled, float offset)",
    ),
    "make/publish.mk": (
        "fractal-global-mix-delay",
        "test-fractal-global-mix-delay",
        "publish-plan-fractal-global-mix-delay",
    ),
    "scripts/publish_checkpoint.py": (
        "FRACTAL_GLOBAL_MIX_DELAY_CHECKPOINT_PATHS",
        'CHECKPOINTS["fractal-global-mix-delay"]',
        'PARTIAL_CHECKPOINT_HUNKS["fractal-global-mix-delay"]',
        "A new file has no diff hunks until Git knows about it.",
    ),
    "scripts/run_cmake.py": (
        "bench-fractal-global-mix-delay",
        "def bench_fractal_global_mix_delay(cmake: str)",
    ),
    "scripts/web.py": (
        "fractal_global_mix_delay_only",
        "test-fractal-global-mix-delay",
    ),
    "src/effects.cpp": ("void Delay::configure_global_mix_offset",),
    "src/web/wasm_chain.cpp": (
        "configure_delay_global_mix",
        "tf_chain_set_delay_global_mix",
    ),
    "tests/test_delay.cpp": (
        "test_global_mix_offset_is_opt_in_and_keeps_base_mix",
        "test_global_mix_offset_is_additive_clamped_and_smoothed",
    ),
    "web/app.js": (
        'const delayGlobalMixEnabled = document.querySelector',
        'DEFAULT_PARAMETERS.delayGlobalMix = [globalMixEnabled ? 1 : 0, globalMixOffset]',
        'const globalMixEnabled = delayGlobalMixEnabled.checked;',
        'const globalMixOffset = Number(delayGlobalMixOffset.value) / 100;',
        'delayGlobalMixEnabled, delayGlobalMixOffset]',
        "async function runFractalGlobalMixDelayBrowserSmokeTestIsolated",
        "runFractalGlobalMixDelayBrowserSmokeTestIsolated(",
    ),
    "web/audio-worklet.js": ("delayGlobalMix",),
    "web/index.html": ("delay-global-mix-enabled",),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-global-mix-delay"] = {
    "CMakeLists.txt": 0,
    "EFFECTS_MATRIX.md": 0,
    "FLAGSHIP_EFFECT_COMPARISON.md": 0,
    "IMPLEMENTATION_CHECKLIST.md": 0,
    "LATENCY_AND_QUALITY.md": 0,
    "RESEARCH.md": 0,
    "research-state.json": 0,
    "include/tabletfx/effects.hpp": 0,
    "make/publish.mk": 0,
    "scripts/publish_checkpoint.py": 1,
    "scripts/run_cmake.py": 0,
    "scripts/web.py": 0,
    "src/effects.cpp": 0,
    "src/web/wasm_chain.cpp": 0,
    "tests/test_delay.cpp": 0,
    "web/app.js": 0,
    "web/audio-worklet.js": 0,
    "web/index.html": 0,
}

FRACTAL_MEGATAP_GLOBAL_MIX_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/fractal_megatap_global_mix_bench.cpp",
    "include/tabletfx/effects/megatap_delay.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/megatap_delay.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_megatap_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fractal-megatap-global-mix"] = (
    FRACTAL_MEGATAP_GLOBAL_MIX_CHECKPOINT_PATHS,
    "feat: add project Global Mix option to Megatap Delay",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-megatap-global-mix"] = {
    "CMakeLists.txt": ("tabletfx_fractal_megatap_global_mix_bench",),
    "EFFECTS_MATRIX.md": ("| `megatap-delay` |",),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "| **Fractal FM9 Mark II Turbo** |",
        "Fractal FM9-family Megatap Delay Global Mix",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "## Fractal FM9-family Megatap Delay Global Mix subset",
    ),
    "LATENCY_AND_QUALITY.md": (
        "## Fractal FM9-family Megatap Delay Global Mix subset",
    ),
    "RESEARCH.md": (
        "## Fractal FM9-family Megatap Delay Global Mix subset",
    ),
    "apps/fractal_megatap_global_mix_bench.cpp": (
        "global-mix-enabled-plus-20pp",
    ),
    "include/tabletfx/effects/megatap_delay.hpp": ("global_mix_enabled",),
    "make/publish.mk": (
        "PUBLISH_CHECKPOINTS += fractal-megatap-global-mix",
        "test-fractal-megatap-global-mix:",
    ),
    "scripts/publish_checkpoint.py": (
        "FRACTAL_MEGATAP_GLOBAL_MIX_CHECKPOINT_PATHS",
        'CHECKPOINTS["fractal-megatap-global-mix"]',
        'PARTIAL_CHECKPOINT_HUNKS["fractal-megatap-global-mix"]',
    ),
    "scripts/run_cmake.py": (
        "bench-fractal-megatap-global-mix",
        "def bench_fractal_megatap_global_mix(cmake: str)",
    ),
    "scripts/web.py": (
        "fractal_megatap_global_mix_only",
        '"test-fractal-megatap-global-mix"',
    ),
    "src/effects/megatap_delay.cpp": ("parameters_.global_mix_enabled",),
    "src/web/wasm_chain.cpp": ("megatap_global_mix_enabled",),
    "tests/test_megatap_delay.cpp": (
        "test_project_global_mix_offset_is_opt_in_bounded_and_allocation_free",
    ),
    "web/app.js": (
        "megatapDelayGlobalMixEnabled",
        "runFractalMegatapGlobalMixBrowserSmokeTest",
        'selftest=fractal-megatap-global-mix',
    ),
    "web/audio-worklet.js": (
        "0, 10, 0.5, 0, -70, 400, 15, 0, 0.25, 0, 0, 0, 0, 0",
    ),
    "web/index.html": (
        "megatap-delay-global-mix-enabled",
        "megatap-delay-global-mix-offset",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-megatap-global-mix"] = {
    "CMakeLists.txt": 0,
    "EFFECTS_MATRIX.md": 0,
    "FLAGSHIP_EFFECT_COMPARISON.md": 0,
    "IMPLEMENTATION_CHECKLIST.md": 0,
    "LATENCY_AND_QUALITY.md": 0,
    "RESEARCH.md": 0,
    "make/publish.mk": 0,
    "scripts/publish_checkpoint.py": 1,
    "scripts/run_cmake.py": 4,
    "scripts/web.py": 0,
    "src/effects/megatap_delay.cpp": 0,
    "src/web/wasm_chain.cpp": 0,
    "tests/test_megatap_delay.cpp": 0,
    "web/app.js": 0,
    "web/audio-worklet.js": 0,
    "web/index.html": 0,
}

FRACTAL_MULTITAP_GLOBAL_MIX_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/fractal_multitap_global_mix_bench.cpp",
    "include/tabletfx/effects/multi_delay.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/multi_delay.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_multi_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fractal-multitap-global-mix"] = (
    FRACTAL_MULTITAP_GLOBAL_MIX_CHECKPOINT_PATHS,
    "feat: add project Global Mix option to Multitap Delay",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-multitap-global-mix"] = {
    "CMakeLists.txt": ("tabletfx_fractal_multitap_global_mix_bench",),
    "EFFECTS_MATRIX.md": (
        "## Fractal FM9-family Global Mix — Multitap Delay subset",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "Fractal FM9-family Multitap Delay Global Mix",
        "## Fractal FM9-family Multitap Delay Global Mix subset",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "## Fractal FM9-family Multitap Delay Global Mix subset",
    ),
    "LATENCY_AND_QUALITY.md": (
        "## Fractal FM9-family Multitap Delay Global Mix subset",
    ),
    "RESEARCH.md": (
        "## Fractal FM9-family Multitap Delay Global Mix subset",
    ),
    "research-state.json": (
        "Fractal FM9-family Global Mix — Multitap Delay subset",
        "ebae974bb4952ae27e5a89ab9fbd380564f4e089",
        "Fractal FM9-family Global Mix — Megatap Delay subset",
    ),
    "apps/fractal_multitap_global_mix_bench.cpp": (
        "global-mix-enabled-plus-20pp",
    ),
    "include/tabletfx/effects/multi_delay.hpp": ("bool global_mix_enabled",),
    "make/publish.mk": (
        "PUBLISH_CHECKPOINTS += fractal-multitap-global-mix",
        "test-fractal-multitap-global-mix:",
    ),
    "scripts/publish_checkpoint.py": (
        "FRACTAL_MULTITAP_GLOBAL_MIX_CHECKPOINT_PATHS",
        'CHECKPOINTS["fractal-multitap-global-mix"]',
        'PARTIAL_CHECKPOINT_HUNKS["fractal-multitap-global-mix"]',
    ),
    "scripts/run_cmake.py": (
        "bench-fractal-multitap-global-mix",
        "def bench_fractal_multitap_global_mix(cmake: str)",
    ),
    "scripts/web.py": (
        "fractal_multitap_global_mix_only",
        '"test-fractal-multitap-global-mix"',
    ),
    "src/effects/multi_delay.cpp": ("effective_mix_ = parameters_.global_mix_enabled",),
    "src/web/wasm_chain.cpp": (
        "configure_multi_delay_global",
        "global_mix_offset = global_mix_offset",
    ),
    "tests/test_multi_delay.cpp": (
        "test_global_mix_defaults_disabled_identity_and_base_mix_storage",
        "test_global_mix_offsets_adjust_final_wet_dry_mix",
    ),
    "web/app.js": (
        "const multiDelayGlobalMixOffsetValue =",
        'selftest") === "fractal-multitap-global-mix"',
    ),
    "web/audio-worklet.js": (
        "parameters.phaser || [0.5, 250, 1600, 0.2, 4, 0.5, 0, 120, 4, 1, 0, 0]",
    ),
    "web/fractal_multitap_global_mix_test.js": (
        "export async function runFractalMultitapGlobalMixBrowserSmokeTest",
    ),
    "web/index.html": (
        "multi-delay-global-mix-enabled",
        "multi-delay-global-mix-offset",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-multitap-global-mix"] = {
    "CMakeLists.txt": 0,
    "EFFECTS_MATRIX.md": 0,
    "FLAGSHIP_EFFECT_COMPARISON.md": 0,
    "IMPLEMENTATION_CHECKLIST.md": 0,
    "LATENCY_AND_QUALITY.md": 0,
    "RESEARCH.md": 0,
    "research-state.json": 0,
    "make/publish.mk": 0,
    "scripts/publish_checkpoint.py": 1,
    "scripts/run_cmake.py": 1,
    "scripts/web.py": 0,
    "src/effects/multi_delay.cpp": 0,
    "src/web/wasm_chain.cpp": 1,
    "tests/test_multi_delay.cpp": 0,
    "web/app.js": 0,
    "web/audio-worklet.js": 1,
    "web/index.html": 1,
}

FRACTAL_PHASER_GLOBAL_MIX_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/fractal_phaser_global_mix_bench.cpp",
    "include/tabletfx/effects/phaser.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/phaser.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_phaser.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/fractal_phaser_global_mix_test.js",
    "web/index.html",
)
CHECKPOINTS["fractal-phaser-global-mix"] = (
    FRACTAL_PHASER_GLOBAL_MIX_CHECKPOINT_PATHS,
    "feat: add project Global Mix offset to Phaser",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-phaser-global-mix"] = {
    "CMakeLists.txt": ("tabletfx_fractal_phaser_global_mix_bench",),
    "EFFECTS_MATRIX.md": (
        "## Fractal FM9-family Global Mix — Phaser subset",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "Fractal FM9-family Phaser Global Mix subset",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "## Fractal FM9-family Phaser Global Mix subset",
    ),
    "LATENCY_AND_QUALITY.md": (
        "## Fractal FM9-family Phaser Global Mix subset",
    ),
    "RESEARCH.md": (
        "## Fractal FM9-family Phaser Global Mix subset",
    ),
    "research-state.json": (
        "Fractal FM9-family Global Mix — Phaser subset",
        "3214f3da1c0ac85b498be7ba6175397c9eba5bf8",
    ),
    "apps/fractal_phaser_global_mix_bench.cpp": (
        "Project Phaser Global Mix benchmark",
    ),
    "include/tabletfx/effects/phaser.hpp": ("bool global_mix_enabled = false",),
    "make/publish.mk": (
        "PUBLISH_CHECKPOINTS += fractal-phaser-global-mix",
        "test-fractal-phaser-global-mix:",
        "bench-fractal-phaser-global-mix:",
    ),
    "scripts/publish_checkpoint.py": (
        "FRACTAL_PHASER_GLOBAL_MIX_CHECKPOINT_PATHS",
        'CHECKPOINTS["fractal-phaser-global-mix"]',
        'PARTIAL_CHECKPOINT_HUNKS["fractal-phaser-global-mix"]',
    ),
    "scripts/run_cmake.py": (
        "bench-fractal-phaser-global-mix",
        "def bench_fractal_phaser_global_mix(cmake: str)",
    ),
    "scripts/web.py": ("browser_test(fractal_phaser_global_mix_only=True)",),
    "src/effects/phaser.cpp": ("parameters_.global_mix_enabled",),
    "src/web/wasm_chain.cpp": (
        "configure_phaser",
        "global_mix_offset = global_mix_offset",
    ),
    "tests/test_phaser.cpp": (
        "test_project_global_mix_is_opt_in_and_preserves_base_mix",
        "test_project_global_mix_is_opt_in_and_preserves_base_mix();",
    ),
    "web/app.js": (
        "const phaserGlobalMixEnabled =",
        "Number(phaserGlobalMixOffset.value),",
        "phaserGlobalMixOffsetValue.value =",
        "phaserStereo, phaserGlobalMixEnabled, phaserGlobalMixOffset]",
        "DEFAULT_PARAMETERS.phaser.length !== 12",
        "phaserGlobalMixEnabled.checked || phaserGlobalMixOffset.value",
        'get("selftest") === "fractal-phaser-global-mix"',
        "runFractalPhaserGlobalMixBrowserSmokeTest",
    ),
    "web/audio-worklet.js": (
        "parameters.phaser || [0.5, 250, 1600, 0.2, 4, 0.5, 0, 120, 4, 1, 0, 0]",
    ),
    "web/fractal_phaser_global_mix_test.js": (
        "export async function runFractalPhaserGlobalMixBrowserSmokeTest",
    ),
    "web/index.html": (
        "phaser-global-mix-enabled",
        "phaser-global-mix-offset",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-phaser-global-mix"] = {
    "CMakeLists.txt": 0,
    "EFFECTS_MATRIX.md": 0,
    "FLAGSHIP_EFFECT_COMPARISON.md": 0,
    "IMPLEMENTATION_CHECKLIST.md": 0,
    "LATENCY_AND_QUALITY.md": 0,
    "RESEARCH.md": 0,
    "research-state.json": 0,
    "make/publish.mk": 1,
    "scripts/publish_checkpoint.py": 1,
    "scripts/run_cmake.py": 1,
    "scripts/web.py": 1,
    "src/effects/phaser.cpp": 0,
    "src/web/wasm_chain.cpp": 1,
    "tests/test_phaser.cpp": 1,
    "web/app.js": 1,
    "web/audio-worklet.js": 1,
    "web/index.html": 1,
}

FRACTAL_GLOBAL_MIX_ADDITIONAL_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "apps/fractal_global_mix_additional_bench.cpp",
    "apps/fender_virtual_capo_mix_bench.cpp",
    "include/tabletfx/effects/hall_reverb.hpp",
    "include/tabletfx/effects/plex_delay.hpp",
    "include/tabletfx/effects/poly_pitch_shifter.hpp",
    "include/tabletfx/effects/ten_tap_delay.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/hall_reverb.cpp",
    "src/effects/plex_delay.cpp",
    "src/effects/poly_pitch_shifter.cpp",
    "src/effects/ten_tap_delay.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_hall_reverb.cpp",
    "tests/test_plex_delay.cpp",
    "tests/test_poly_pitch_shifter.cpp",
    "tests/test_ten_tap_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/fractal_global_mix_additional_test.js",
    "web/fractal_pitch_global_mix_test.js",
    "web/index.html",
)
CHECKPOINTS["fractal-global-mix-additional"] = (
    FRACTAL_GLOBAL_MIX_ADDITIONAL_CHECKPOINT_PATHS,
    "feat: add project Global Mix offsets to Pitch, Plex, Reverb, and Ten-Tap",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-global-mix-additional"] = {
    "CMakeLists.txt": ("tabletfx_fractal_global_mix_additional_bench",),
    "EFFECTS_MATRIX.md": (
        "## Fractal FM9-family Global Mix — Pitch, Plex Delay, Reverb, and Ten-Tap",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "## Fractal FM9-family Global Mix — Pitch, Plex Delay, Reverb, and Ten-Tap",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "Fractal FM9-family Global Mix — Pitch, Plex Delay, Reverb, and Ten-Tap",
    ),
    "LATENCY_AND_QUALITY.md": (
        "Fractal FM9-family Global Mix — Pitch, Plex Delay, Reverb, and Ten-Tap",
    ),
    "RESEARCH.md": (
        "## Fractal FM9-family Global Mix — Pitch, Plex Delay, Reverb, and Ten-Tap",
    ),
    "research-state.json": (
        "Fractal FM9-family Global Mix — Pitch, Plex Delay, Reverb, and Ten-Tap subset",
    ),
    "apps/fractal_global_mix_additional_bench.cpp": (
        "Project-authored Fractal-family Global Mix configuration benchmark",
    ),
    "apps/fender_virtual_capo_mix_bench.cpp": ("global_mix_offset_pp=",),
    "include/tabletfx/effects/hall_reverb.hpp": ("bool global_mix_enabled = false",),
    "include/tabletfx/effects/plex_delay.hpp": ("global_mix_offset_percentage_points",),
    "include/tabletfx/effects/poly_pitch_shifter.hpp": ("global_mix_enabled_ = false",),
    "include/tabletfx/effects/ten_tap_delay.hpp": ("bool global_mix_enabled = false",),
    "make/publish.mk": (
        "web-test-fractal-global-mix-additional",
        "bench-fractal-global-mix-additional",
        "PUBLISH_CHECKPOINTS += fractal-global-mix-additional",
    ),
    "scripts/publish_checkpoint.py": (
        "FRACTAL_GLOBAL_MIX_ADDITIONAL_CHECKPOINT_PATHS",
        'CHECKPOINTS["fractal-global-mix-additional"]',
        'PARTIAL_CHECKPOINT_HUNKS["fractal-global-mix-additional"]',
    ),
    "scripts/run_cmake.py": (
        "bench-fractal-global-mix-additional",
        "def bench_fractal_global_mix_additional",
    ),
    "scripts/web.py": (
        "test-fractal-global-mix-additional",
        "test-fractal-pitch-global-mix",
    ),
    "src/effects/hall_reverb.cpp": ("parameters_.global_mix_enabled",),
    "src/effects/plex_delay.cpp": ("effective_mix_ = parameters_.global_mix_enabled",),
    "src/effects/poly_pitch_shifter.cpp": ("global_mix_enabled_ = enabled",),
    "src/effects/ten_tap_delay.cpp": ("parameters_.global_mix_enabled",),
    "src/web/wasm_chain.cpp": (
        "configure_resonator",
        "configure_fractal_global_mix_additional",
    ),
    "tests/test_hall_reverb.cpp": ("test_project_global_mix_offset();",),
    "tests/test_plex_delay.cpp": (
        "test_project_global_mix_offset_defaults_clamps_and_preserves_base_mix",
    ),
    "tests/test_poly_pitch_shifter.cpp": (
        "test_global_mix_offset_preserves_base_and_defaults_off",
    ),
    "tests/test_ten_tap_delay.cpp": ("test_project_global_mix_is_opt_in_and_preserves_base_mix",),
    "web/app.js": (
        "runFractalGlobalMixAdditionalBrowserSmokeTest",
        "runFractalPitchGlobalMixBrowserSmokeTest",
    ),
    "web/audio-worklet.js": ("fractal-global-mix-additional", "pitch-global-mix"),
    "web/fractal_global_mix_additional_test.js": (
        "export async function runFractalGlobalMixAdditionalBrowserSmokeTest",
    ),
    "web/fractal_pitch_global_mix_test.js": (
        "export async function runFractalPitchGlobalMixBrowserSmokeTest",
    ),
    "web/index.html": (
        "hall-reverb-global-mix-enabled",
        "ten-tap-delay-global-mix-enabled",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-global-mix-additional"] = {
    "CMakeLists.txt": 0,
    "EFFECTS_MATRIX.md": 0,
    "FLAGSHIP_EFFECT_COMPARISON.md": 0,
    "IMPLEMENTATION_CHECKLIST.md": 0,
    "LATENCY_AND_QUALITY.md": 0,
    "RESEARCH.md": 0,
    "research-state.json": 0,
    "apps/fractal_global_mix_additional_bench.cpp": 0,
    "apps/fender_virtual_capo_mix_bench.cpp": 0,
    "include/tabletfx/effects/hall_reverb.hpp": 0,
    "include/tabletfx/effects/plex_delay.hpp": 0,
    "include/tabletfx/effects/poly_pitch_shifter.hpp": 0,
    "include/tabletfx/effects/ten_tap_delay.hpp": 0,
    "make/publish.mk": 0,
    "scripts/publish_checkpoint.py": 0,
    "scripts/run_cmake.py": 0,
    "scripts/web.py": 0,
    "src/effects/hall_reverb.cpp": 0,
    "src/effects/plex_delay.cpp": 0,
    "src/effects/poly_pitch_shifter.cpp": 0,
    "src/effects/ten_tap_delay.cpp": 0,
    "src/web/wasm_chain.cpp": 0,
    "tests/test_hall_reverb.cpp": 0,
    "tests/test_plex_delay.cpp": 0,
    "tests/test_poly_pitch_shifter.cpp": 0,
    "tests/test_ten_tap_delay.cpp": 0,
    "web/app.js": 0,
    "web/audio-worklet.js": 0,
    "web/index.html": 0,
}

PRIME_DRUM_MACHINE_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/prime_drum_machine_bench.cpp",
    "include/tabletfx/effects/prime_drum_machine.hpp",
    "make/effects.mk",
    "research-state.json",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/prime_drum_machine.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_prime_drum_machine.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["prime-drum-machine"] = (
    PRIME_DRUM_MACHINE_CHECKPOINT_PATHS,
    "feat: add categorized project drum machine",
)
PARTIAL_CHECKPOINT_HUNKS["prime-drum-machine"] = {
    "CMakeLists.txt": (
        "src/effects/prime_drum_machine.cpp",
        "tabletfx_prime_drum_machine_bench",
        "tabletfx_prime_drum_machine_tests",
    ),
    "EFFECTS_MATRIX.md": ("Current picker addition (2026-11-28)", "prime-drum-machine"),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "2026-11-28**. This compares manufacturer-documented",
        "## HeadRush Prime Drum Machine — project-authored generator",
    ),
    "IMPLEMENTATION_CHECKLIST.md": ("## HeadRush Prime Drum Machine — categorized project-authored generator",),
    "LATENCY_AND_QUALITY.md": ("## HeadRush Prime Drum Machine project-authored generator",),
    "make/effects.mk": ("test-prime-drum-machine:", "web-test-prime-drum-machine:", "bench-prime-drum-machine:"),
    "research-state.json": (
        "HeadRush Prime — Drum Machine project-authored generator",
        '"previous_checkpoint_commit": "7daffa073cc2ef31db113eb4b3231be9ecb2b847"',
        '"next_device": "Fender Tone Master Pro"',
        "Implemented and verified a project-authored, default-disabled drum generator",
    ),
    "scripts/run_cmake.py": ("bench_prime_drum_machine", "bench-prime-drum-machine"),
    "scripts/web.py": (
        "prime_drum_machine_only",
        "test-prime-drum-machine",
        "src/effects/prime_drum_machine.cpp",
    ),
    "src/web/wasm_chain.cpp": ("prime_drum_machine_", "prime_drum_machine_only"),
    "web/app.js": (
        "primeDrumMachine",
        "prime-drum-machine",
        'loopIds.join(",") !== "60,65,98,127"',
        "parityEnabled[127] = false",
    ),
    "web/audio-worklet.js": ("prime-drum-machine", "primeDrumMachine"),
    "web/index.html": ("prime-drum-machine", "HeadRush Prime · project-authored generator"),
}
PARTIAL_CHECKPOINT_CONTEXT["prime-drum-machine"] = {
    path: 0 for path in PRIME_DRUM_MACHINE_CHECKPOINT_PATHS
    if path not in {
        "apps/prime_drum_machine_bench.cpp",
        "include/tabletfx/effects/prime_drum_machine.hpp",
        "src/effects/prime_drum_machine.cpp",
        "tests/test_prime_drum_machine.cpp",
    }
}

PARTIAL_CHECKPOINT_CONTEXT["fender-memory-delay"] = {
    path: 1 if path == "scripts/publish_checkpoint.py" else 0
    for path in FENDER_MEMORY_DELAY_CHECKPOINT_PATHS
}

FRACTAL_FLANGER_AUTO_DEPTH_CHECKPOINT_PATHS = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "apps/fractal_global_mix_flanger_bench.cpp",
    "include/tabletfx/effects/flanger.hpp",
    "make/publish.mk",
    "research-state.json",
    "src/effects/flanger.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_flanger.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fractal-flanger-auto-depth"] = (
    FRACTAL_FLANGER_AUTO_DEPTH_CHECKPOINT_PATHS,
    "feat: add project Flanger Auto Depth profiles",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-flanger-auto-depth"] = {
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "Auto Depth on the existing Flanger rows (2026-11-29)",
        "same Off/Low/Medium/High Auto Depth profile map as generic Flanger ID 17",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "2026-11-29 extended that same profile map to existing Through-Zero Flanger picker ID 81",
        "0.005416/0.009541/0.012871",
        "0.059/0.090/0.093/0.307/0.780%",
    ),
    "include/tabletfx/effects/flanger.hpp": (
        "The November 2026 Fractal Blocks Guide (Flanger p. 50) lists OFF/LOW/",
    ),
    "make/publish.mk": (
        "PUBLISH_CHECKPOINTS += fractal-flanger-auto-depth",
        "fractal-flanger-auto-depth-plan:",
        "fractal-flanger-auto-depth-stage:",
        "fractal-flanger-auto-depth-publish:",
    ),
    "research-state.json": (
        "The Blocks Guide lists Auto Depth Off/Low/Med/High",
        "ID 81 enables the selector only in Auto mode",
        "Blocks Guide checked 2026-11-29, printed Flanger p. 50",
        "ID 17 RMS differences from Off: Low 0.005416",
        "0.059/0.090/0.093/0.307/0.780%",
    ),
    "src/effects/flanger.cpp": (
        "sanitize_auto_depth",
        "auto_depth_scale",
    ),
    "src/web/wasm_chain.cpp": ("auto_depth",),
    "web/app.js": ("flangerAutoDepth", "Auto Depth project profiles"),
    "web/index.html": (
        "flanger-auto-depth",
        "Auto Depth · project profiles",
        "Fractal Audio Blocks Guide</a> describes Flanger Auto Depth",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-flanger-auto-depth"] = {
    path: 0 for path in FRACTAL_FLANGER_AUTO_DEPTH_CHECKPOINT_PATHS
}

FRACTAL_SYNTH_BASS_LATENCY_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "apps/fractal_three_voice_synth_bass_latency_bench.cpp",
    "include/tabletfx/effects/fractal_three_voice_synth.hpp",
    "make/effects.mk",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/inspect_fractal_synth_bass_benchmark.py",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "src/effects/fractal_three_voice_synth.cpp",
    "tests/test_fractal_three_voice_synth.cpp",
)

PARTIAL_CHECKPOINT_HUNKS["fractal-synth-bass-latency"] = {
    "CMakeLists.txt": (
        "tabletfx_fractal_three_voice_synth_bass_latency_bench",
    ),
    "EFFECTS_MATRIX.md": (
        "Fractal FM9-family Synth Bass detector and callback checkpoint",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "Fractal FM9-family Synth Bass tracking response and benchmark",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "Fractal FM9-family Synth Bass tracking response and benchmark",
    ),
    "include/tabletfx/effects/fractal_three_voice_synth.hpp": (
        "768-sample window plus a 256-sample hop",
        "kBassDetectorFrame = 768U",
    ),
    "research-state.json": (
        "bass_tracking_benchmark",
    ),
    "scripts/run_cmake.py": (
        "bench-fractal-three-voice-synth-bass",
        "def bench_fractal_three_voice_synth_bass",
    ),
    "src/effects/fractal_three_voice_synth.cpp": (
        "bass_detector_count_ = std::min(",
        "Use the first complete window immediately",
    ),
    "tests/test_fractal_three_voice_synth.cpp": (
        "test_bass_detector_initial_onset_latency",
        "test_bass_short_frame_low_notes_attack_and_chord_behavior",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-synth-bass-latency"] = {
    path: 0 for path in FRACTAL_SYNTH_BASS_LATENCY_CHECKPOINT_PATHS
}

FRACTAL_SOURCE_AUDIT_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/inspect_fractal_source_audit_diff.py",
    "scripts/publish_checkpoint.py",
    "scripts/test_checkpoint_line_selectors.py",
    "tests/test_optical_tremolo.cpp",
)
CHECKPOINTS["fractal-source-audit"] = (
    FRACTAL_SOURCE_AUDIT_CHECKPOINT_PATHS,
    "docs: record Fractal source audit findings",
)
CHECKPOINTS["fractal-synth-bass-latency"] = (
    FRACTAL_SYNTH_BASS_LATENCY_CHECKPOINT_PATHS,
    "perf: reduce Fractal synth bass onset latency",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-source-audit"] = {
    "EFFECTS_MATRIX.md": (
        "Fractal FM9-family Synth Bass detector and callback checkpoint",
        "Fractal Tremolo Trigger Threshold audit",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "Fractal FM9-family Synth Bass tracking response and benchmark",
        "Current Fractal source audit — Tremolo Trigger Threshold and Synth Bass tracking",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "Fractal FM9-family Synth Bass tracking response and benchmark",
    ),
    "make/publish.mk": (
        "PUBLISH_CHECKPOINTS += fractal-source-audit",
        "fractal-source-audit-plan:",
        "fractal-source-audit-stage:",
        "fractal-source-audit-publish:",
        "inspect-fractal-source-audit-diff:",
    ),
    "research-state.json": (
        "Line 6 Helix Stadium XL",
        "bass_tracking_benchmark",
        "Completed 2026-11-29: verified the existing project FractalThreeVoiceSynth",
    ),
    "scripts/checkpoint_line_selectors.py": (
        'PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-source-audit"]',
        'STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-source-audit"]',
    ),
    "scripts/inspect_fractal_source_audit_diff.py": (
        "Print exact worktree hunks for the Fractal Tremolo/Synth source audit.",
    ),
    "scripts/publish_checkpoint.py": (
        "FRACTAL_SOURCE_AUDIT_CHECKPOINT_PATHS = (",
        'CHECKPOINTS["fractal-source-audit"] = (',
        'PARTIAL_CHECKPOINT_HUNKS["fractal-source-audit"] = {',
    ),
    "scripts/test_checkpoint_line_selectors.py": (
        "class FractalSourceAuditSelectorTests(unittest.TestCase):",
    ),
    "tests/test_optical_tremolo.cpp": (
        "void test_trigger_crossing_restarts_at_start_phase() {",
        "test_trigger_crossing_restarts_at_start_phase();",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-source-audit"] = {
    path: 0 for path in FRACTAL_SOURCE_AUDIT_CHECKPOINT_PATHS
}

STUDIO_DELAY_TEMPO_SYNC_CHECKPOINT_PATHS = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/studio_pan_delay_bench.cpp",
    "research-state.json",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
CHECKPOINTS["studio-delay-tempo-sync"] = (
    STUDIO_DELAY_TEMPO_SYNC_CHECKPOINT_PATHS,
    "feat: expose Studio Delay tempo sync in web UI",
)
PARTIAL_CHECKPOINT_HUNKS["studio-delay-tempo-sync"] = {
    "make/publish.mk": (
        "PUBLISH_CHECKPOINTS += studio-delay-tempo-sync",
    ),
    "scripts/publish_checkpoint.py": (
        "STUDIO_DELAY_TEMPO_SYNC_CHECKPOINT_PATHS",
        'CHECKPOINTS["studio-delay-tempo-sync"]',
        'PARTIAL_CHECKPOINT_HUNKS["studio-delay-tempo-sync"]',
        'PARTIAL_CHECKPOINT_CONTEXT["studio-delay-tempo-sync"]',
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["studio-delay-tempo-sync"] = {
    "make/publish.mk": 0,
    "scripts/publish_checkpoint.py": 0,
}

PRIME_GLOBAL_EQ_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "apps/prime_global_eq_bench.cpp",
    "include/tabletfx/effects/prime_global_eq.hpp",
    "make/publish.mk",
    "make/effects.mk",
    "scripts/checkpoint_line_selectors.py",
    "scripts/run_cmake.py",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "src/effects/prime_global_eq.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_prime_global_eq.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "research-state.json",
)
CHECKPOINTS["prime-global-eq"] = (
    PRIME_GLOBAL_EQ_CHECKPOINT_PATHS,
    "feat: add Prime Global EQ browser output profile",
)

FRACTAL_TREMOLO_DUCKING_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "apps/fractal_tremolo_ducking_bench.cpp",
    "include/tabletfx/effects/tremolo.hpp",
    "make/effects.mk",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/tremolo.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_tremolo.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fractal-tremolo-ducking"] = (
    FRACTAL_TREMOLO_DUCKING_CHECKPOINT_PATHS,
    "feat: add project Tremolo Ducking control",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-tremolo-ducking"] = {
    "CMakeLists.txt": ("tabletfx_fractal_tremolo_ducking_bench",),
    "EFFECTS_MATRIX.md": ("Optional project-authored input ducking defaults to zero",),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("## Fractal FM9-family Tremolo Ducking",),
    "IMPLEMENTATION_CHECKLIST.md": ("## Fractal FM9-family Tremolo Ducking",),
    "include/tabletfx/effects/tremolo.hpp": ("set_ducking_amount", "ducking_envelope_"),
    "make/effects.mk": ("bench-fractal-tremolo-ducking",),
    "make/publish.mk": ("fractal-tremolo-ducking",),
    "research-state.json": ("Fractal FM9-family Tremolo Ducking project-authored control",),
    "scripts/publish_checkpoint.py": (
        "FRACTAL_TREMOLO_DUCKING_CHECKPOINT_PATHS",
        'CHECKPOINTS["fractal-tremolo-ducking"]',
        'PARTIAL_CHECKPOINT_HUNKS["fractal-tremolo-ducking"]',
    ),
    "scripts/run_cmake.py": ("bench_fractal_tremolo_ducking", "bench-fractal-tremolo-ducking"),
    "scripts/web.py": ("fractal_tremolo_ducking_only", "test-fractal-tremolo-ducking"),
    "src/effects/tremolo.cpp": ("set_ducking_amount", "ducking_envelope_"),
    "src/web/wasm_chain.cpp": ("ducking_amount", "set_ducking_amount"),
    "tests/test_tremolo.cpp": ("ducking_amount", "ducking_does_not_allocate"),
    "web/app.js": (
        "tremoloDucking",
        "runFractalTremoloDuckingBrowserSmokeTest",
        "fractal-tremolo-ducking",
    ),
    "web/audio-worklet.js": ("Number(tremolo[8] ?? 0)", "0, 0, 120, 1, 0, 50, 0"),
    "web/index.html": ("tremolo-ducking-percent", "Fractal Audio Blocks Guide, November 2026, p. 107"),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-tremolo-ducking"] = {
    path: 0 for path in FRACTAL_TREMOLO_DUCKING_CHECKPOINT_PATHS
    if path not in {"apps/fractal_tremolo_ducking_bench.cpp"}
}
PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tremolo-ducking"] = {
    "CMakeLists.txt": (
        "+add_executable(tabletfx_fractal_tremolo_ducking_bench",
        "+    apps/fractal_tremolo_ducking_bench.cpp)",
        "+target_link_libraries(tabletfx_fractal_tremolo_ducking_bench PRIVATE tabletfx_core)",
    ),
    "make/effects.mk": (
        "+.PHONY: bench-fractal-tremolo-ducking",
        "+bench-fractal-tremolo-ducking:",
        "+\t$(PYTHON) scripts/run_cmake.py bench-fractal-tremolo-ducking",
    ),
    "scripts/run_cmake.py": (
        '+                  "bench-fractal-tremolo-ducking",',
        '+    elif action == "bench-fractal-tremolo-ducking":',
        "+        bench_fractal_tremolo_ducking(cmake)",
        {"span": {"start": "+def bench_fractal_tremolo_ducking(cmake: str) -> None:", "line_count": 11}},
    ),
    "research-state.json": (
        {
            "span": {
                "hunk_context": "@@ -637,",
                "start": "+    {",
                "line_count": 22,
            }
        },
        '-    "next_feature": "Finish the documented Tremolo Ducking control at the existing Modulation ID 15 by wiring its tested native implementation to the categorized browser/WASM control and validating Windows; then continue the exact-source gap audit. Do not duplicate the already-covered four-voice chromatic pitch function.",',
        '+    "next_feature": "Continue the exact-source Fractal FM9-family audit with the documented Tremolo Start Phase control, implementing it only if its source applicability and project behavior can be clearly distinguished. Keep the current generic picker membership and do not duplicate the already-covered four-voice chromatic pitch function.",',
    ),
}

FRACTAL_TREMOLO_START_PHASE_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "apps/fractal_tremolo_ducking_bench.cpp",
    "include/tabletfx/effects/tremolo.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/checkpoint_line_selectors.py",
    "scripts/web.py",
    "scripts/unstage_checkpoint_index.py",
    "src/effects/tremolo.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_tremolo.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fractal-tremolo-start-phase"] = (
    FRACTAL_TREMOLO_START_PHASE_CHECKPOINT_PATHS,
    "feat: add project Tremolo Start Phase control",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-tremolo-start-phase"] = {
    "EFFECTS_MATRIX.md": ("Project-authored Start Phase adds a 0–360°",),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("## Fractal FM9-family Tremolo Start Phase",),
    "IMPLEMENTATION_CHECKLIST.md": ("## Fractal FM9-family Tremolo Start Phase",),
    "apps/fractal_tremolo_ducking_bench.cpp": ("reset_on_engage=",),
    "include/tabletfx/effects/tremolo.hpp": (
        "start_phase_degrees", "set_start_phase_degrees", "void engage() noexcept",
    ),
    "make/publish.mk": ("fractal-tremolo-start-phase",),
    "research-state.json": (
        "separate Tremolo Trigger Threshold restart behavior",
        "Fractal FM9-family Tremolo Start Phase project-authored engage reset",
    ),
    "scripts/publish_checkpoint.py": (
        "FRACTAL_TREMOLO_START_PHASE_CHECKPOINT_PATHS",
        'CHECKPOINTS["fractal-tremolo-start-phase"]',
        'PARTIAL_CHECKPOINT_HUNKS["fractal-tremolo-start-phase"]',
    ),
    "scripts/checkpoint_line_selectors.py": (
        'STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tremolo-start-phase"] = {',
    ),
    "scripts/web.py": ("fractal_tremolo_start_phase_only", "test-fractal-tremolo-start-phase"),
    "scripts/unstage_checkpoint_index.py": (
        "fractal-tremolo-start-phase",
        "git apply",
        "--unidiff-zero",
    ),
    "src/effects/tremolo.cpp": (
        "parameters.start_phase_degrees = bounded", "void Tremolo::engage() noexcept",
    ),
    "src/web/wasm_chain.cpp": (
        "if (index == 15U && enabled", "start_phase_on_engage",
    ),
    "tests/test_tremolo.cpp": (
        "test_start_phase_defaults_bounds_and_engagement",
        "test_start_phase_partition_reset_and_allocation",
    ),
    "web/app.js": (
        "tremoloStartPhase", "runFractalTremoloStartPhaseBrowserSmokeTest",
        "fractal-tremolo-start-phase",
    ),
    "web/audio-worklet.js": (
        "Number(tremolo[9] ?? 0)", "0, 0, 120, 1, 0, 50, 0, 0, 0",
    ),
    "web/index.html": ("tremolo-start-phase-degrees", "printed p. 106"),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-tremolo-start-phase"] = {
    path: 0 for path in FRACTAL_TREMOLO_START_PHASE_CHECKPOINT_PATHS
}

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tremolo-start-phase"] = {
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {"start": "+## Fractal FM9-family Tremolo Start Phase — project-authored engage reset (2026-11-29)", "line_count": 8}},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {"start": "+## Fractal FM9-family Tremolo Start Phase (2026-11-29)", "line_count": 8}},
    ),
    "make/publish.mk": (
        {"span": {"start": "+.PHONY: test-fractal-tremolo-start-phase web-test-fractal-tremolo-start-phase", "line_count": 7}},
        {"span": {"start": "+.PHONY: fractal-tremolo-start-phase-plan fractal-tremolo-start-phase-stage fractal-tremolo-start-phase-publish", "line_count": 10}},
        {"span": {"start": "+PUBLISH_CHECKPOINTS += fractal-tremolo-start-phase", "line_count": 1}},
    ),
    "web/app.js": (
        {"span": {"start": "+const tremoloStartPhase = document.querySelector(\"#tremolo-start-phase-degrees\");", "line_count": 3}},
        {"span": {"start": "+    Number(tremoloStartPhase.value),", "line_count": 2}},
        {"span": {"start": "+  tremoloStartPhaseValue.value = `${Number(tremoloStartPhase.value).toFixed(0)}°`;", "line_count": 1}},
        {"span": {"start": "+for (const control of [tremoloStartPhase, tremoloStartPhaseOnEngage]) {", "line_count": 5}},
        {"span": {"hunk_context": "@@ -16757", "start": "+      await waitForWorkletBarrier(workletNode.port, \"fractal-tremolo-ducking-reset\");", "line_count": 1}},
        {"span": {"start": "+async function runFractalTremoloStartPhaseBrowserSmokeTest(reference, captureView, captureBuffer) {", "line_count": 138}},
        {"span": {"start": "+        if (new URLSearchParams(location.search).get(\"selftest\") === \"fractal-tremolo-start-phase\") {", "line_count": 18}},
        {"span": {"hunk_context": "@@ -25819", "start": "+function waitForWorkletBarrier(port, token) {", "line_count": 16}},
    ),
    "web/index.html": (
        {"span": {"hunk_header": "@@ -1689,0 +1695,12 @@", "start": "+        <label class=\"mix-control\" for=\"tremolo-start-phase-degrees\">", "line_count": 8}},
        {"span": {"hunk_header": "@@ -1690,0 +1708,2 @@", "start": "+      <p class=\"hint\">Fractal Audio’s November 2026 Blocks Guide, printed p. 106, says Start Phase fixes the LFO cycle point when the effect is engaged; it publishes no numeric range, default, or implementation details. The 0–360° control is project-authored, and its engage reset defaults off to preserve free-running behavior. Trigger Threshold is a separate feature and is not implemented here.</p>", "line_count": 1}},
    ),
    "scripts/checkpoint_line_selectors.py": (
        {"span": {"start": "+STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS[\"fractal-tremolo-start-phase\"] = {", "line_count": 7}},
    ),
}

TREMOLO_DUCKING_HEADER_FIX_CHECKPOINT_PATHS = (
    "include/tabletfx/effects/tremolo.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
CHECKPOINTS["tremolo-ducking-header-fix"] = (
    TREMOLO_DUCKING_HEADER_FIX_CHECKPOINT_PATHS,
    "fix: restore Tremolo Ducking parameter field",
)
PARTIAL_CHECKPOINT_HUNKS["tremolo-ducking-header-fix"] = {
    "include/tabletfx/effects/tremolo.hpp": ("ducking_amount = 0.0F",),
    "make/publish.mk": ("tremolo-ducking-header-fix",),
    "scripts/publish_checkpoint.py": (
        "TREMOLO_DUCKING_HEADER_FIX_CHECKPOINT_PATHS",
        'CHECKPOINTS["tremolo-ducking-header-fix"]',
        'PARTIAL_CHECKPOINT_LINE_SELECTORS["tremolo-ducking-header-fix"]',
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["tremolo-ducking-header-fix"] = {
    path: 0 for path in TREMOLO_DUCKING_HEADER_FIX_CHECKPOINT_PATHS
}
PARTIAL_CHECKPOINT_LINE_SELECTORS["tremolo-ducking-header-fix"] = {
    "include/tabletfx/effects/tremolo.hpp": (
        "+    float ducking_amount = 0.0F;",
    ),
    "make/publish.mk": (
        {"span": {"start": "+.PHONY: tremolo-ducking-header-fix-plan tremolo-ducking-header-fix-stage tremolo-ducking-header-fix-publish", "line_count": 10}},
        {"span": {"start": "+PUBLISH_CHECKPOINTS += tremolo-ducking-header-fix", "line_count": 1}},
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": "+TREMOLO_DUCKING_HEADER_FIX_CHECKPOINT_PATHS = (", "line_count": 34}},
    ),
}

FRACTAL_TREMOLO_DUCKING_CORE_FIX_CHECKPOINT_PATHS = (
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "src/effects/tremolo.cpp",
)
CHECKPOINTS["fractal-tremolo-ducking-core-fix"] = (
    FRACTAL_TREMOLO_DUCKING_CORE_FIX_CHECKPOINT_PATHS,
    "fix: repair Tremolo Ducking core processing",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-tremolo-ducking-core-fix"] = {
    "make/publish.mk": ("PUBLISH_CHECKPOINTS += fractal-tremolo-ducking-core-fix",),
    "scripts/publish_checkpoint.py": (
        "FRACTAL_TREMOLO_DUCKING_CORE_FIX_CHECKPOINT_PATHS",
        'CHECKPOINTS["fractal-tremolo-ducking-core-fix"]',
        'PARTIAL_CHECKPOINT_HUNKS["fractal-tremolo-ducking-core-fix"]',
    ),
    "src/effects/tremolo.cpp": (
        "parameters.ducking_amount = bounded",
        "kDuckingAttackSeconds",
        "ducking_release_coefficient_",
        "void Tremolo::set_ducking_amount",
        "const bool ducking_enabled",
        "ducking_envelope_ = 0.0F",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-tremolo-ducking-core-fix"] = {
    "make/publish.mk": 0,
    "scripts/publish_checkpoint.py": 1,
    "src/effects/tremolo.cpp": 1,
}
CACHED_INDEX_VERIFY_CHECKPOINT_PATHS = (
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
)
CHECKPOINTS["cached-index-verify"] = (
    CACHED_INDEX_VERIFY_CHECKPOINT_PATHS,
    "fix: validate staged checkpoint before publishing",
)
PARTIAL_CHECKPOINT_LINE_SELECTORS["cached-index-verify"] = {
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += cached-index-verify",
    ),
    "scripts/publish_checkpoint.py": (
        "-    planned_paths = plan(checkpoint)",
        "-    if planned_paths != paths:",
        '-        raise SystemExit("Checkpoint paths changed while preparing publication; stopping before commit")',
        "+    # Publication consumes the already-staged checkpoint. Re-running the raw",
        "+    # worktree plan here can compare normalized cached hunk headers against the",
        "+    # worktree-only selector map. Validate the index directly instead: its",
        "+    # exact path allowlist is checked above and line-selected files use the",
        "+    # staged selector map in verify_partial_staging().",
        "+    verify_partial_staging(checkpoint, staged_paths)",
        '+    print("Verified staged checkpoint path allowlist and cached line selectors.")',
        {"span": {"start": "+CACHED_INDEX_VERIFY_CHECKPOINT_PATHS = (", "line_count": 30}},
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["cached-index-verify"] = {
    "make/publish.mk": 0,
    "scripts/publish_checkpoint.py": 0,
}
FRACTAL_TREMOLO_START_PHASE_CORE_FIX_CHECKPOINT_PATHS = (
    "include/tabletfx/effects/tremolo.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "src/effects/tremolo.cpp",
    "tests/test_tremolo.cpp",
)

CHECKPOINTS["fractal-tremolo-start-phase-core-fix"] = (
    FRACTAL_TREMOLO_START_PHASE_CORE_FIX_CHECKPOINT_PATHS,
    "fix: restore Tremolo Start Phase and Ducking core",
)

PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tremolo-start-phase-core-fix"] = {
    "include/tabletfx/effects/tremolo.hpp": (
        "-    void set_ducking_amount(float amount) noexcept;",
        "+    void set_ducking_amount(float amount) noexcept;",
        "+    void set_phase_position(float phase) noexcept;",
    ),
    "make/publish.mk": (
        "+PUBLISH_CHECKPOINTS += fractal-tremolo-start-phase-core-fix",
    ),
    "scripts/publish_checkpoint.py": (
        {"span": {"start": "+FRACTAL_TREMOLO_START_PHASE_CORE_FIX_CHECKPOINT_PATHS = (", "line_count": 45}},
    ),
    "src/effects/tremolo.cpp": (
        {"span": {"hunk_context": "@@ -55,0 +56,2", "start": "+    parameters_.start_phase_degrees = bounded(", "line_count": 2}},
        {"span": {"start": "+void Tremolo::set_start_phase_degrees(float degrees) noexcept {", "line_count": 9}},
        {"span": {"start": "-void Tremolo::set_ducking_amount(float amount) noexcept {", "line_count": 8}},
        {"span": {"hunk_context": "@@ -196,0 +200,3", "start": "+                duty_cycle_ramp_step_ = 0.0F;", "line_count": 3}},
        {"span": {"hunk_context": "@@ -213,3 +218,0", "start": "-        }", "line_count": 3}},
        "-    ducking_envelope_ = 0.0F;",
    ),
    "tests/test_tremolo.cpp": (
        {"span": {"start": "-int main() {", "line_count": 19}},
        "+        // Run the new Ducking and Start Phase coverage before the base suite.",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-tremolo-start-phase-core-fix"] = {
    "include/tabletfx/effects/tremolo.hpp": 0,
    "make/publish.mk": 0,
    "scripts/publish_checkpoint.py": 0,
    "src/effects/tremolo.cpp": 0,
    "tests/test_tremolo.cpp": 0,
}
FENDER_STUDIO_DELAY_MODULATION_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "include/tabletfx/effects/studio_pan_delay.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "scripts/test_checkpoint_line_selectors.py",
    "src/effects/studio_pan_delay.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_studio_pan_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fender-studio-delay-modulation"] = (
    FENDER_STUDIO_DELAY_MODULATION_CHECKPOINT_PATHS,
    "feat: add Studio Pan Delay modulation and spillover",
)
PARTIAL_CHECKPOINT_CONTEXT["fender-studio-delay-modulation"] = {
    path: 0 for path in FENDER_STUDIO_DELAY_MODULATION_CHECKPOINT_PATHS
}

FENDER_PRISMATIC_EVIDENCE_CHECKPOINT_PATHS = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "research-state.json",
)
CHECKPOINTS["fender-prismatic-evidence"] = (
    FENDER_PRISMATIC_EVIDENCE_CHECKPOINT_PATHS,
    "docs: refresh Fender firmware and Plex checkpoint state",
)
PARTIAL_CHECKPOINT_CONTEXT["fender-prismatic-evidence"] = {
    path: 0 for path in FENDER_PRISMATIC_EVIDENCE_CHECKPOINT_PATHS
}

FRACTAL_PLEX_VERB_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/plex_verb_bench.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/plex_verb.hpp",
    "make/effects.mk",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/test_checkpoint_patch_rebase.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/plex_verb.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_plex_verb.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fractal-plex-verb"] = (
    FRACTAL_PLEX_VERB_CHECKPOINT_PATHS,
    "feat: add categorized project-authored Plex Verb coverage",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-plex-verb"] = {
    "CMakeLists.txt": ("plex_verb",),
    "EFFECTS_MATRIX.md": ("Current picker addition (2026-11-30)", "`plex-verb`"),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("## Fractal FM9-family Plex Verb role coverage",),
    "IMPLEMENTATION_CHECKLIST.md": ("## Fractal FM9-family Plex Verb role coverage",),
    "LATENCY_AND_QUALITY.md": ("## Fractal Plex Verb processor-call benchmark",),
    "RESEARCH.md": ("## Fractal FM9-family Plex Verb source boundary",),
    "include/tabletfx/effects.hpp": ("plex_verb.hpp",),
    "make/effects.mk": ("test-fractal-plex-verb", "bench-plex-verb"),
    "make/publish.mk": ("fractal-plex-verb",),
    "research-state.json": ("Fractal FM9-family Plex Verb role coverage",),
    "scripts/checkpoint_line_selectors.py": (
        'PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-plex-verb"]',
        'STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-plex-verb"]',
    ),
    "scripts/publish_checkpoint.py": (
        "FRACTAL_PLEX_VERB_CHECKPOINT_PATHS",
        'CHECKPOINTS["fractal-plex-verb"]',
        'PARTIAL_CHECKPOINT_HUNKS["fractal-plex-verb"]',
    ),
    "scripts/run_cmake.py": ("plex-verb",),
    "scripts/web.py": ("plex-verb", "plex_verb.cpp", "fractal_plex_verb_only"),
    "src/web/wasm_chain.cpp": ("plex_verb",),
    "web/app.js": ("plexVerb", "plex-verb", "Plex Verb"),
    "web/audio-worklet.js": ("plex-verb", "plexVerb"),
    "web/index.html": ("data-effect=\"129\"", "plex-verb"),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-plex-verb"] = {
    path: 0 for path in FRACTAL_PLEX_VERB_CHECKPOINT_PATHS
}

GLOOPER_CHECKPOINT_PATHS = (
    "brand/FENDER.md",
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/glooper_bench.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/glooper.hpp",
    "make/effects.mk",
    "research-state.json",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/glooper.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_glooper.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["glooper"] = (
    GLOOPER_CHECKPOINT_PATHS,
    "feat: add project-authored Glooper-inspired two-lane looper",
)


MUFF_FUZZ_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "LATENCY_AND_QUALITY.md",
    "scripts/web.py",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["muff-fuzz"] = (
    MUFF_FUZZ_CHECKPOINT_PATHS,
    "feat: add categorized project-authored Two-Stage Fuzz",
)
PARTIAL_CHECKPOINT_HUNKS["muff-fuzz"] = {
    "EFFECTS_MATRIX.md": ("Current picker additions (2026-11-30)", "`muff-fuzz`"),
    "LATENCY_AND_QUALITY.md": ("Fender Big Green / Big Horn Fuzz control-role coverage",),
    "scripts/web.py": ("muff_fuzz",),
    "web/audio-worklet.js": ("muff-fuzz", "muffFuzz"),
    "web/index.html": ("muff-fuzz", "Two-Stage Fuzz"),
    "src/web/wasm_chain.cpp": ("muff_fuzz", "muffFuzz", "muff-fuzz"),
    "web/app.js": (
        "runMuffFuzzBrowserSmokeTestModule",
        "muffFuzz",
        "muff-fuzz",
        "Two-Stage Fuzz",
        "EFFECT_NAMES[130]",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["muff-fuzz"] = {
    path: 0 for path in MUFF_FUZZ_CHECKPOINT_PATHS
}

FRACTAL_LADDER_FILTER_EFFECT_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "make/publish.mk",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_isolated_checkpoint.py",
    "scripts/publish_checkpoint.py",
    "scripts/web.py",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/ladder_filter.hpp",
    "src/effects/ladder_filter.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_ladder_filter.cpp",
    "apps/ladder_filter_bench.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fractal-ladder-filter-effect"] = (
    FRACTAL_LADDER_FILTER_EFFECT_CHECKPOINT_PATHS,
    "feat: add categorized Ladder Filter effect",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-ladder-filter-effect"] = {
    "CMakeLists.txt": ("ladder_filter",),
    "EFFECTS_MATRIX.md": ("Current picker additions and classifications (2026-11-30)", "`ladder-filter`"),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("Fractal FM9-family Ladder Filter / Touch-Ladder",),
    "IMPLEMENTATION_CHECKLIST.md": ("Fractal FM9-family Ladder Filter / Touch-Ladder",),
    "LATENCY_AND_QUALITY.md": ("Fractal FM9-family Ladder Filter / Touch-Ladder",),
    "RESEARCH.md": ("Fractal FM9-family Ladder Filter / Touch-Ladder",),
    "research-state.json": ("Ladder Filter / Touch-Ladder — categorized project-authored filter",),
    "make/effects.mk": ("fractal-ladder-filter",),
    "make/publish.mk": ("fractal-ladder-filter-effect",),
    "scripts/checkpoint_line_selectors.py": ("fractal-ladder-filter-effect",),
    "scripts/publish_checkpoint.py": ("FRACTAL_LADDER_FILTER_EFFECT_CHECKPOINT_PATHS", "fractal-ladder-filter-effect"),
    "scripts/web.py": ("ladder_filter", "test-fractal-ladder-filter"),
    "include/tabletfx/effects.hpp": ("ladder_filter.hpp",),
    "src/web/wasm_chain.cpp": ("ladder_filter", "LadderFilter"),
    "web/app.js": ("ladderFilter", "ladder-filter", "Touch-Ladder"),
    "web/audio-worklet.js": ("ladder-filter", "ladderFilter"),
    "web/index.html": ("ladder-filter", "Ladder Filter / Touch-Ladder"),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-ladder-filter-effect"] = {
    path: 0 for path in FRACTAL_LADDER_FILTER_EFFECT_CHECKPOINT_PATHS
}

FRACTAL_TREMOLO_TRIGGER_THRESHOLD_BROWSER_CHECKPOINT_PATHS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "make/publish.mk",
    "research-state.json",
    "scripts/publish_checkpoint.py",
    "scripts/checkpoint_line_selectors.py",
    "tests/test_optical_tremolo.cpp",
    "web/app.js",
)
CHECKPOINTS["fractal-tremolo-trigger-threshold-browser"] = (
    FRACTAL_TREMOLO_TRIGGER_THRESHOLD_BROWSER_CHECKPOINT_PATHS,
    "test: verify Optical Tremolo trigger behavior in browser",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-tremolo-trigger-threshold-browser"] = {
    "EFFECTS_MATRIX.md": ("Fractal Tremolo Trigger Threshold audit (updated 2026-11-30)",),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "existing Optical/Neon Tremolo at Modulation ID 104 implements that behavior",
        "separate Trigger Threshold browser regression uses the same local Guitar-TECHS",
    ),
    "IMPLEMENTATION_CHECKLIST.md": ("Focused native and browser regressions verify restart after the LFO free-runs",),
    "make/publish.mk": (
        "web-test-fractal-tremolo-start-phase: test-fractal-tremolo-start-phase test-optical-tremolo web-build",
        "fractal-tremolo-trigger-threshold-browser-plan:",
    ),
    "research-state.json": ("Focused HeadlessChrome 151 browser/WASM regression uses the existing local Guitar-TECHS stereo DI",),
    "scripts/publish_checkpoint.py": (
        "FRACTAL_TREMOLO_TRIGGER_THRESHOLD_BROWSER_CHECKPOINT_PATHS",
        'CHECKPOINTS["fractal-tremolo-trigger-threshold-browser"]',
        'PARTIAL_CHECKPOINT_HUNKS["fractal-tremolo-trigger-threshold-browser"]',
    ),
    "scripts/checkpoint_line_selectors.py": (
        'PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-tremolo-trigger-threshold-browser"] = {',
    ),
    "tests/test_optical_tremolo.cpp": ("test_trigger_crossing_restarts_at_start_phase",),
    "web/app.js": (
        "runFractalOpticalTremoloTriggerBrowserSmokeTest",
        "focusedEffectOnly",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-tremolo-trigger-threshold-browser"] = {
    path: 0 for path in FRACTAL_TREMOLO_TRIGGER_THRESHOLD_BROWSER_CHECKPOINT_PATHS
}

PORTA_BOX424_CLASSIFICATION_CHECKPOINT_PATHS = (
    "apps/porta_preamp_bench.cpp",
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "make/effects.mk",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "web/app.js",
    "web/index.html",
)
CHECKPOINTS["porta-box424-classification"] = (
    PORTA_BOX424_CLASSIFICATION_CHECKPOINT_PATHS,
    "docs: classify Porta Preamp by PortaBox 424 control roles",
)
PARTIAL_CHECKPOINT_HUNKS["porta-box424-classification"] = {
    "CMakeLists.txt": ("tabletfx_porta_preamp_bench",),
    "EFFECTS_MATRIX.md": ("PortaBox 424 correction",),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("PortaBox 424",),
    "IMPLEMENTATION_CHECKLIST.md": ("PortaBox 424", "Porta Preamp"),
    "LATENCY_AND_QUALITY.md": ("Porta Preamp", "porta_preamp"),
    "make/effects.mk": ("bench-porta-preamp",),
    "make/publish.mk": (
        "PUBLISH_CHECKPOINTS += porta-box424-classification",
        ".PHONY: publish-porta-box424-classification-plan stage-porta-box424-classification publish-porta-box424-classification",
        "publish-porta-box424-classification-plan:",
        "stage-porta-box424-classification:",
        "publish-porta-box424-classification:",
    ),
    "research-state.json": ("PortaBox 424",),
    "scripts/checkpoint_line_selectors.py": (
        'PARTIAL_CHECKPOINT_LINE_SELECTORS["porta-box424-classification"] = {',
    ),
    "scripts/publish_checkpoint.py": (
        "PORTA_BOX424_CLASSIFICATION_CHECKPOINT_PATHS",
        'CHECKPOINTS["porta-box424-classification"]',
        'PARTIAL_CHECKPOINT_HUNKS["porta-box424-classification"]',
    ),
    "scripts/run_cmake.py": ("bench_porta_preamp", "bench-porta-preamp"),
    "scripts/web.py": (
        "portaPreampWasmBytes",
        "portaPreamp:{category:'Drive & fuzz',effectIndex:73,memoryBytes:portaPreampWasmBytes}",
    ),
    "web/app.js": ("PortaBox 424-inspired drive", "portaPreamp"),
    "web/index.html": ("PortaBox 424-inspired drive", 'data-effect="72"'),
}
PARTIAL_CHECKPOINT_CONTEXT["porta-box424-classification"] = {
    path: 0 for path in PORTA_BOX424_CLASSIFICATION_CHECKPOINT_PATHS
}

FENDER_STEREO_HARMONIC_TREMOLO_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "make/effects.mk",
    "make/publish.mk",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/stereo_harmonic_tremolo.hpp",
    "src/effects/stereo_harmonic_tremolo.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_stereo_harmonic_tremolo.cpp",
    "apps/stereo_harmonic_tremolo_bench.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fender-stereo-harmonic-tremolo"] = (
    FENDER_STEREO_HARMONIC_TREMOLO_CHECKPOINT_PATHS,
    "feat: add project-authored Stereo Harmonic Tremolo",
)
PARTIAL_CHECKPOINT_HUNKS["fender-stereo-harmonic-tremolo"] = {
    "CMakeLists.txt": ("stereo_harmonic_tremolo",),
    "EFFECTS_MATRIX.md": ("Stereo Harmonic Tremolo",),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("Stereo Harmonic Tremolo",),
    "IMPLEMENTATION_CHECKLIST.md": ("Stereo Harmonic Tremolo",),
    "LATENCY_AND_QUALITY.md": ("Stereo Harmonic Tremolo",),
    "RESEARCH.md": ("Stereo Harmonic Tremolo",),
    "research-state.json": ("Stereo Harmonic Tremolo",),
    "make/effects.mk": ("stereo-harmonic-tremolo",),
    "make/publish.mk": ("fender-stereo-harmonic-tremolo",),
    "scripts/checkpoint_line_selectors.py": ("fender-stereo-harmonic-tremolo",),
    "scripts/publish_checkpoint.py": ("FENDER_STEREO_HARMONIC_TREMOLO_CHECKPOINT_PATHS", "fender-stereo-harmonic-tremolo"),
    "scripts/run_cmake.py": ("stereo_harmonic_tremolo", "stereo-harmonic-tremolo"),
    "scripts/web.py": ("stereo_harmonic_tremolo", "stereo-harmonic-tremolo"),
    "include/tabletfx/effects.hpp": ("stereo_harmonic_tremolo.hpp",),
    "src/web/wasm_chain.cpp": ("stereo_harmonic_tremolo", "StereoHarmonicTremolo"),
    "web/app.js": ("stereoHarmonicTremolo", "stereo-harmonic-tremolo", "Stereo Harmonic Tremolo"),
    "web/audio-worklet.js": ("stereo-harmonic-tremolo", "stereoHarmonicTremolo"),
    "web/index.html": ("stereo-harmonic-tremolo", "Stereo Harmonic Tremolo"),
}
PARTIAL_CHECKPOINT_CONTEXT["fender-stereo-harmonic-tremolo"] = {
    path: 0 for path in FENDER_STEREO_HARMONIC_TREMOLO_CHECKPOINT_PATHS
}

STADIUM_RATCHET_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "make/effects.mk",
    "make/publish.mk",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/ratchet.hpp",
    "src/effects/ratchet.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_ratchet.cpp",
    "apps/ratchet_bench.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["stadium-ratchet"] = (
    STADIUM_RATCHET_CHECKPOINT_PATHS,
    "feat: add project-authored Helix Stadium Ratchet",
)
PARTIAL_CHECKPOINT_HUNKS["stadium-ratchet"] = {
    "CMakeLists.txt": ("ratchet",),
    "EFFECTS_MATRIX.md": ("Ratchet Buffer Sampler",),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("Helix Stadium Ratchet",),
    "IMPLEMENTATION_CHECKLIST.md": ("Helix Stadium Ratchet",),
    "LATENCY_AND_QUALITY.md": ("Helix Stadium Ratchet",),
    "RESEARCH.md": ("Helix Stadium Ratchet",),
    "research-state.json": ("Helix Stadium XL — Ratchet",),
    "make/effects.mk": ("ratchet",),
    "make/publish.mk": ("stadium-ratchet",),
    "scripts/checkpoint_line_selectors.py": ("stadium-ratchet",),
    "scripts/publish_checkpoint.py": ("STADIUM_RATCHET_CHECKPOINT_PATHS", "stadium-ratchet"),
    "scripts/run_cmake.py": ("ratchet",),
    "scripts/web.py": ("ratchet",),
    "include/tabletfx/effects.hpp": ("ratchet.hpp",),
    "src/web/wasm_chain.cpp": ("ratchet",),
    "web/app.js": ("Ratchet", "ratchet"),
    "web/audio-worklet.js": ("ratchet",),
    "web/index.html": ("Ratchet", "ratchet"),
}
PARTIAL_CHECKPOINT_CONTEXT["stadium-ratchet"] = {
    path: 0 for path in STADIUM_RATCHET_CHECKPOINT_PATHS
}

STADIUM_NONLINEAR_REVERB_CHECKPOINT_PATHS = (
    "apps/nonlinear_reverb_bench.cpp",
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/nonlinear_reverb.hpp",
    "make/effects.mk",
    "make/publish.mk",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/nonlinear_reverb.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_nonlinear_reverb.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["stadium-nonlinear-reverb"] = (
    STADIUM_NONLINEAR_REVERB_CHECKPOINT_PATHS,
    "feat: add project-authored Helix Stadium Nonlinear Reverb",
)
PARTIAL_CHECKPOINT_HUNKS["stadium-nonlinear-reverb"] = {
    "CMakeLists.txt": ("nonlinear_reverb",),
    "EFFECTS_MATRIX.md": ("Nonlinear Reverb", "Current picker additions and classifications"),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("Helix Stadium XL — Nonlinear Reverb",),
    "IMPLEMENTATION_CHECKLIST.md": ("Helix Stadium XL Nonlinear Reverb",),
    "LATENCY_AND_QUALITY.md": ("Helix Stadium XL Nonlinear Reverb",),
    "RESEARCH.md": ("Helix Stadium XL Nonlinear Reverb",),
    "research-state.json": ("Helix Stadium Nonlinear Reverb — project-authored shaped-tail reverb",),
    "make/effects.mk": ("nonlinear-reverb",),
    "make/publish.mk": ("stadium-nonlinear-reverb",),
    "scripts/checkpoint_line_selectors.py": ("stadium-nonlinear-reverb",),
    "scripts/publish_checkpoint.py": ("STADIUM_NONLINEAR_REVERB_CHECKPOINT_PATHS", "stadium-nonlinear-reverb"),
    "scripts/run_cmake.py": ("nonlinear-reverb",),
    "scripts/web.py": ("nonlinear_reverb", "nonlinear-reverb"),
    "include/tabletfx/effects.hpp": ("nonlinear_reverb.hpp",),
    "src/web/wasm_chain.cpp": ("nonlinear_reverb",),
    "web/app.js": ("Nonlinear Reverb", "nonlinearReverb"),
    "web/audio-worklet.js": ("nonlinear-reverb", "nonlinearReverb"),
    "web/index.html": ("Nonlinear Reverb", "nonlinear-reverb"),
}
PARTIAL_CHECKPOINT_CONTEXT["stadium-nonlinear-reverb"] = {
    path: 0 for path in STADIUM_NONLINEAR_REVERB_CHECKPOINT_PATHS
}

STADIUM_HELIOSPHERE_DELAY_CHECKPOINT_PATHS = (
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "research-state.json",
)
CHECKPOINTS["stadium-heliosphere-delay"] = (
    STADIUM_HELIOSPHERE_DELAY_CHECKPOINT_PATHS,
    "docs: record Heliosphere delay benchmark rerun",
)
PARTIAL_CHECKPOINT_HUNKS["stadium-heliosphere-delay"] = {
    "IMPLEMENTATION_CHECKLIST.md": ("Heliosphere-Inspired Delay",),
    "LATENCY_AND_QUALITY.md": ("Heliosphere-Inspired Delay",),
    "research-state.json": ("Helix Stadium Heliosphere-Inspired Delay — project-authored feedback delay",),
}
PARTIAL_CHECKPOINT_CONTEXT["stadium-heliosphere-delay"] = {
    path: 0 for path in STADIUM_HELIOSPHERE_DELAY_CHECKPOINT_PATHS
}

STADIUM_DYNAMIC_BLOOM_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "make/effects.mk",
    "make/publish.mk",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/dynamic_bloom.hpp",
    "src/effects/dynamic_bloom.cpp",
    "tests/test_dynamic_bloom.cpp",
    "apps/dynamic_bloom_bench.cpp",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["stadium-dynamic-bloom"] = (
    STADIUM_DYNAMIC_BLOOM_CHECKPOINT_PATHS,
    "feat: add project-authored Dynamic Bloom reverb",
)
PARTIAL_CHECKPOINT_HUNKS["stadium-dynamic-bloom"] = {
    "CMakeLists.txt": ("dynamic_bloom",),
    "EFFECTS_MATRIX.md": ("Dynamic Bloom Reverb", "Current picker additions and classifications"),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("Dynamic Bloom Reverb",),
    "IMPLEMENTATION_CHECKLIST.md": ("Dynamic Bloom Reverb",),
    "LATENCY_AND_QUALITY.md": ("Dynamic Bloom Reverb",),
    "RESEARCH.md": ("Dynamic Bloom Reverb",),
    "research-state.json": ("Helix Stadium Dynamic Bloom — project-authored feedback bloom reverb",),
    "make/effects.mk": ("dynamic-bloom",),
    "make/publish.mk": ("stadium-dynamic-bloom",),
    "scripts/checkpoint_line_selectors.py": ("stadium-dynamic-bloom",),
    "scripts/publish_checkpoint.py": ("STADIUM_DYNAMIC_BLOOM_CHECKPOINT_PATHS", "stadium-dynamic-bloom"),
    "scripts/run_cmake.py": ("dynamic_bloom", "dynamic-bloom"),
    "scripts/web.py": ("dynamic_bloom", "dynamic-bloom"),
    "include/tabletfx/effects.hpp": ("dynamic_bloom.hpp",),
    "src/web/wasm_chain.cpp": ("dynamic_bloom", "tf_chain_set_dynamic_bloom"),
    "web/app.js": ("Dynamic Bloom Reverb", "dynamicBloom"),
    "web/audio-worklet.js": ("dynamic-bloom", "dynamicBloom"),
    "web/index.html": ("Dynamic Bloom", "dynamic-bloom"),
}
PARTIAL_CHECKPOINT_CONTEXT["stadium-dynamic-bloom"] = {
    path: 0 for path in STADIUM_DYNAMIC_BLOOM_CHECKPOINT_PATHS
}

FRACTAL_CRYSTAL_ECHOES_CHECKPOINT_PATHS = (
    "brand/FRACTAL.md",
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "make/effects.mk",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/crystal_echoes.hpp",
    "src/effects/crystal_echoes.cpp",
    "tests/test_crystal_echoes.cpp",
    "apps/crystal_echoes_bench.cpp",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "scripts/inspect_checkpoint_line_operations.py",
)
CHECKPOINTS["fractal-crystal-echoes"] = (
    FRACTAL_CRYSTAL_ECHOES_CHECKPOINT_PATHS,
    "feat: add project-authored Crystal Echoes pitch delay",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-crystal-echoes"] = {
    "CMakeLists.txt": ("crystal_echoes",),
    "EFFECTS_MATRIX.md": ("Crystal Echoes", "139 effects"),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("Crystal Echoes"),
    "IMPLEMENTATION_CHECKLIST.md": ("PIT-19", "Crystal Echoes"),
    "LATENCY_AND_QUALITY.md": ("Crystal Echoes", "1,142,296 B"),
    "RESEARCH.md": ("Crystal Echoes — project-authored granular pitch delay",),
    "research-state.json": ("Fractal Crystal Echoes — project-authored granular pitch delay",),
    "make/effects.mk": ("crystal-echoes",),
    "make/publish.mk": ("fractal-crystal-echoes",),
    "scripts/publish_checkpoint.py": ("FRACTAL_CRYSTAL_ECHOES_CHECKPOINT_PATHS", "fractal-crystal-echoes"),
    "scripts/run_cmake.py": ("crystal_echoes", "test-target", "bench-crystal-echoes"),
    "scripts/web.py": ("crystal_echoes", "crystal-echoes"),
    "include/tabletfx/effects.hpp": ("crystal_echoes.hpp",),
    "src/web/wasm_chain.cpp": (
        "crystal_echoes",
        "Crystal Echoes at optional ID 138",
        "tf_chain_set_crystal_echoes",
    ),
    "web/app.js": ("Crystal Echoes", "crystalEchoes", "parityEnabled[138]"),
    "web/audio-worklet.js": ("crystal-echoes", "crystalEchoes"),
    "web/index.html": ('data-effect="138"', "Crystal Echoes"),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-crystal-echoes"] = {
    path: 0 for path in FRACTAL_CRYSTAL_ECHOES_CHECKPOINT_PATHS
}

CRISSCROSS_DELAY_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "make/effects.mk",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "scripts/inspect_checkpoint_line_operations.py",
    "include/tabletfx/effects/crisscross_delay.hpp",
    "src/effects/crisscross_delay.cpp",
    "tests/test_crisscross_delay.cpp",
    "apps/crisscross_delay_bench.cpp",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["crisscross-delay"] = (
    CRISSCROSS_DELAY_CHECKPOINT_PATHS,
    "feat: add project-authored Crisscross-inspired delay",
)
PARTIAL_CHECKPOINT_HUNKS["crisscross-delay"] = {
    "CMakeLists.txt": ("crisscross_delay",),
    "EFFECTS_MATRIX.md": ("Crisscross Delay", "140 effects"),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("Crisscross Delay",),
    "IMPLEMENTATION_CHECKLIST.md": ("Crisscross Delay",),
    "LATENCY_AND_QUALITY.md": ("Crisscross Delay",),
    "RESEARCH.md": ("Crisscross Delay",),
    "research-state.json": ("Line 6 Crisscross Delay — project-authored stereo delay",),
    "make/effects.mk": ("crisscross-delay",),
    "make/publish.mk": ("publish-crisscross-delay",),
    "scripts/publish_checkpoint.py": ("CRISSCROSS_DELAY_CHECKPOINT_PATHS", "crisscross-delay"),
    "scripts/run_cmake.py": ("crisscross-delay",),
    "scripts/web.py": ("crisscross_delay", "crisscross-delay"),
    "scripts/inspect_checkpoint_line_operations.py": ("crisscross-delay",),
    "src/web/wasm_chain.cpp": ("crisscross_delay", "effects_.size() + 46"),
    "web/app.js": ("Crisscross Delay", "140 ordered", "crisscrossDelay"),
    "web/audio-worklet.js": ("crisscross-delay", "crisscrossDelay"),
    "web/index.html": ('data-effect="139"', "Crisscross Delay"),
}
PARTIAL_CHECKPOINT_CONTEXT["crisscross-delay"] = {
    path: 0 for path in CRISSCROSS_DELAY_CHECKPOINT_PATHS
}

TESSELATOR_DELAY_CHECKPOINT_PATHS = (
    "brand/LINE6.md",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
    "web/audio-worklet.js",
)
CHECKPOINTS["tesselator-delay"] = (
    TESSELATOR_DELAY_CHECKPOINT_PATHS,
    "feat: add project-authored Tesselator-inspired delay",
)
PARTIAL_CHECKPOINT_HUNKS["tesselator-delay"] = {
    "EFFECTS_MATRIX.md": ("Tesselator Delay",),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "Line 6 Helix Stadium Tesselator — project-authored captured-sequence delay (2026-12-02)",
    ),
    "IMPLEMENTATION_CHECKLIST.md": ("Tesselator Delay",),
    "LATENCY_AND_QUALITY.md": ("Tesselator Delay",),
    "RESEARCH.md": ("Tesselator",),
    "web/audio-worklet.js": ("tesselator-delay", "tesselatorDelay"),
}
PARTIAL_CHECKPOINT_CONTEXT["tesselator-delay"] = {
    path: 0 for path in TESSELATOR_DELAY_CHECKPOINT_PATHS
}

PRIME_BBD_DELAY_CHECKPOINT_PATHS = (
    "include/tabletfx/effects/prime_bbd_delay.hpp",
    "src/effects/prime_bbd_delay.cpp",
    "tests/test_prime_bbd_delay.cpp",
    "apps/prime_bbd_delay_bench.cpp",
    "CMakeLists.txt",
    "src/web/wasm_chain.cpp",
    "scripts/run_cmake.py",
    "make/effects.mk",
    "web/index.html",
    "web/app.js",
    "web/audio-worklet.js",
    "scripts/web.py",
    "IMPLEMENTATION_CHECKLIST.md",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "research-state.json",
)
CHECKPOINTS["prime-bbd-delay"] = (
    PRIME_BBD_DELAY_CHECKPOINT_PATHS,
    "feat: add project-authored Prime BBD Delay",
)
PARTIAL_CHECKPOINT_HUNKS["prime-bbd-delay"] = {
    "include/tabletfx/effects/prime_bbd_delay.hpp": ("PrimeBbdDelay",),
    "src/effects/prime_bbd_delay.cpp": ("PrimeBbdDelay",),
    "tests/test_prime_bbd_delay.cpp": ("Prime BBD Delay",),
    "apps/prime_bbd_delay_bench.cpp": ("Prime BBD Delay",),
    "CMakeLists.txt": ("prime_bbd_delay",),
    "src/web/wasm_chain.cpp": ("prime_bbd_delay",),
    "scripts/run_cmake.py": ("prime-bbd-delay",),
    "make/effects.mk": ("prime-bbd-delay",),
    "web/index.html": ("Prime BBD Delay",),
    "web/app.js": ("primeBbdDelay", "prime-bbd-delay"),
    "web/audio-worklet.js": ("prime-bbd-delay",),
    "scripts/web.py": ("prime_bbd_delay", "prime-bbd-delay"),
    "IMPLEMENTATION_CHECKLIST.md": ("Prime BBD Delay",),
    "EFFECTS_MATRIX.md": ("prime-bbd-delay",),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("Prime BBD Delay",),
    "LATENCY_AND_QUALITY.md": ("Prime BBD Delay",),
    "RESEARCH.md": ("Prime BBD Delay",),
    "research-state.json": ("HeadRush Prime BBD Delay",),
}
PARTIAL_CHECKPOINT_CONTEXT["prime-bbd-delay"] = {
    path: 0 for path in PRIME_BBD_DELAY_CHECKPOINT_PATHS
}

FEEDBACK_GENERATOR_DOCS_CHECKPOINT_PATHS = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "RESEARCH.md",
    "LATENCY_AND_QUALITY.md",
    "IMPLEMENTATION_CHECKLIST.md",
)
CHECKPOINTS["feedback-generator-docs"] = (
    FEEDBACK_GENERATOR_DOCS_CHECKPOINT_PATHS,
    "docs: update Feedback Generator benchmark evidence",
)
CHECKPOINTS["feedback-generator-benchmark-20261203"] = (
    FEEDBACK_GENERATOR_DOCS_CHECKPOINT_PATHS,
    "docs: update Feedback Generator benchmark evidence",
)
PARTIAL_CHECKPOINT_HUNKS["feedback-generator-docs"] = {
    "FLAGSHIP_EFFECT_COMPARISON.md": ("Feedback generation",),
    "RESEARCH.md": ("feedback-generator",),
    "LATENCY_AND_QUALITY.md": ("Feedback Generator isolated callback benchmark (2026-12-03)",),
    "IMPLEMENTATION_CHECKLIST.md": ("2026-12-03 benchmark rerun",),
}
PARTIAL_CHECKPOINT_CONTEXT["feedback-generator-docs"] = {
    path: 0 for path in FEEDBACK_GENERATOR_DOCS_CHECKPOINT_PATHS
}
PARTIAL_CHECKPOINT_HUNKS["feedback-generator-benchmark-20261203"] = PARTIAL_CHECKPOINT_HUNKS[
    "feedback-generator-docs"
]
PARTIAL_CHECKPOINT_CONTEXT["feedback-generator-benchmark-20261203"] = PARTIAL_CHECKPOINT_CONTEXT[
    "feedback-generator-docs"
]

FRACTAL_TZF_AUTO_DEPTH_RESET_CHECKPOINT_PATHS = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/fractal_flanger_vco_bench.cpp",
    "include/tabletfx/effects/flanger.hpp",
    "include/tabletfx/effects/manual_thru_zero_flanger.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "src/effects/flanger.cpp",
    "src/effects/manual_thru_zero_flanger.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_manual_thru_zero_flanger.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fractal-tzf-auto-depth-reset"] = (
    FRACTAL_TZF_AUTO_DEPTH_RESET_CHECKPOINT_PATHS,
    "feat: complete Manual TZF Auto Depth and LFO bypass reset",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-tzf-auto-depth-reset"] = {
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "Quantize, Tempo sync, low/high cut, Bass Focus, Drive, and other Fractal Flanger types remain gaps",
        "LFO High Cut and Bypass Reset are implemented project-side; Quantize, Tempo, tone controls, and remaining Fractal Flanger types stay open",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "ID 81 Auto Depth Off/High p50/p95/p99/p99.9/max of 0.182/0.188/0.284/0.415/0.734%",
    ),
    "LATENCY_AND_QUALITY.md": (
        "### Auto Depth — project-authored profiles (2026-11-29)",
        "0.182% | 0.188% | 0.284% | 0.415% | 0.734%",
    ),
    "research-state.json": (
        '"id81_benchmark":',
        "ID 81 Auto Depth Off p50/p95/p99/p99.9/max: 0.182/0.188/0.284/0.415/0.734%",
    ),
    "apps/fractal_flanger_vco_bench.cpp": ("auto_depth",),
    "include/tabletfx/effects/flanger.hpp": ("flanger_auto_depth_scale",),
    "include/tabletfx/effects/manual_thru_zero_flanger.hpp": (
        "FlangerAutoDepth auto_depth",
        "process_bypassed",
        "reset_modulation_phase",
        "was_bypassed_",
    ),
    "src/effects/manual_thru_zero_flanger.cpp": (
        "parameters_.auto_depth",
        "advance_lfo_phase",
        "process_bypassed",
        "reset_modulation_phase",
        "was_bypassed_",
    ),
    "src/web/wasm_chain.cpp": ("auto_depth", "lfo_bypass_reset"),
    "tests/test_manual_thru_zero_flanger.cpp": (
        "test_auto_depth_profiles",
        "lfo_bypass_free_run_and_reset_on_enable",
        "before_bypass_allocations",
    ),
    "web/app.js": (
        "autoDepth",
        "bypassResetControl",
        "bypassResetRms",
        "captureBypassReenable",
    ),
    "web/index.html": (
        "manual-tzf-auto-depth",
        "manual-tzf-lfo-bypass-reset",
        "Auto Depth",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-tzf-auto-depth-reset"] = {
    path: 0 for path in FRACTAL_TZF_AUTO_DEPTH_RESET_CHECKPOINT_PATHS
}


ACOUSTIC_SIMULATOR_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/acoustic_simulator_bench.cpp",
    "include/tabletfx/effects/acoustic_simulator.hpp",
    "make/effects.mk",
    "research-state.json",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/acoustic_simulator.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_acoustic_simulator.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["acoustic-simulator"] = (
    ACOUSTIC_SIMULATOR_CHECKPOINT_PATHS,
    "feat: add project-authored Acoustic Simulator",
)
PARTIAL_CHECKPOINT_LINE_SELECTORS["acoustic-simulator"] = {
    "CMakeLists.txt": (
        "+    src/effects/acoustic_simulator.cpp",
        "+add_executable(tabletfx_acoustic_simulator_bench apps/acoustic_simulator_bench.cpp)",
        "+target_link_libraries(tabletfx_acoustic_simulator_bench PRIVATE tabletfx_core)",
        "+    add_executable(tabletfx_acoustic_simulator_tests tests/test_acoustic_simulator.cpp)",
        "+    target_link_libraries(tabletfx_acoustic_simulator_tests PRIVATE tabletfx_core)",
        "+    add_test(NAME tabletfx_acoustic_simulator_tests COMMAND tabletfx_acoustic_simulator_tests)",
    ),
    "EFFECTS_MATRIX.md": (
        {"replace": {
            "before": "-**Current picker additions and classifications (2026-12-01):** the categorized browser picker contains 141 effects. Tesselator Delay is project-authored at ID 140 / display number 141 in **Delay**, disabled by default. Crisscross Delay is project-authored at ID 139 / display number 140 in **Delay**, disabled by default and web-only. Crystal Echoes is project-authored at ID 138 / display number 139 in **Pitch**, disabled by default. Dynamic Bloom Reverb is project-authored at ID 137 / display number 138 in **Reverb**, disabled by default. Heliosphere-Inspired Delay is project-authored at ID 136 / display number 137 in **Delay**, disabled by default. Nonlinear Reverb is project-authored at ID 135 / display number 136 in **Reverb**, disabled by default. Ratchet is project-authored at ID 134 / display number 135 in **Delay**, disabled by default. Stereo Harmonic Tremolo is project-authored at ID 133 / display number 134 in **Modulation**, disabled by default. The Fractal-family Ladder Filter / Touch-Ladder is project-authored at ID 132 / display number 133 in **Filters & wah**, disabled by default. The project-authored Two-Lane Glooper-Inspired Looper is ID 131 / display number 132 in **Loop & performance**, disabled by default; Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**. The existing Porta Preamp at picker ID 73 / display 74 is correctly listed under **Drive & fuzz** as PortaBox 424-inspired role coverage; it was not duplicated.",
            "current": "+**Current picker additions and classifications (2026-12-01):** the categorized browser picker contains 143 effects (stable IDs 0–142). PortaBox 424 Inspired is project-authored at ID 142 / display number 143 in **Drive & fuzz**, disabled by default; it adds a distinct two-stage distortion implementation without claiming Line 6/JHS DSP, circuit, or sound parity. The earlier Porta Preamp remains at ID 73 / display 74 as separate control-role coverage and is not replaced. Acoustic Simulator is project-authored at ID 141 / display number 142 in **Instrument simulation**, disabled by default; its project-authored controls provide functional electric-to-acoustic-style coverage without HeadRush Prime/BOSS settings, DSP, or sound parity. Tesselator Delay is project-authored at ID 140 / display number 141 in **Delay**, disabled by default. Crisscross Delay is project-authored at ID 139 / display number 140 in **Delay**, disabled by default and web-only. Crystal Echoes is project-authored at ID 138 / display number 139 in **Pitch**, disabled by default. Dynamic Bloom Reverb is project-authored at ID 137 / display number 138 in **Reverb**, disabled by default. Heliosphere-Inspired Delay is project-authored at ID 136 / display number 137 in **Delay**, disabled by default. Nonlinear Reverb is project-authored at ID 135 / display number 136 in **Reverb**, disabled by default. Ratchet is project-authored at ID 134 / display number 135 in **Delay**, disabled by default. Stereo Harmonic Tremolo is project-authored at ID 133 / display number 134 in **Modulation**, disabled by default. The Fractal-family Ladder Filter / Touch-Ladder is project-authored at ID 132 / display number 133 in **Filters & wah**, disabled by default. The project-authored Two-Lane Glooper-Inspired Looper is ID 131 / display number 132 in **Loop & performance**, disabled by default; Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**.",
            "selected": "+**Current picker additions and classifications (2026-12-01):** the categorized browser picker contains 142 effects (stable IDs 0–141). Acoustic Simulator is project-authored at ID 141 / display number 142 in **Instrument simulation**, disabled by default; its project-authored controls provide functional electric-to-acoustic-style coverage without HeadRush Prime/BOSS settings, DSP, or sound parity. Tesselator Delay is project-authored at ID 140 / display number 141 in **Delay**, disabled by default. Crisscross Delay is project-authored at ID 139 / display number 140 in **Delay**, disabled by default and web-only. Crystal Echoes is project-authored at ID 138 / display number 139 in **Pitch**, disabled by default. Dynamic Bloom Reverb is project-authored at ID 137 / display number 138 in **Reverb**, disabled by default. Heliosphere-Inspired Delay is project-authored at ID 136 / display number 137 in **Delay**, disabled by default. Nonlinear Reverb is project-authored at ID 135 / display number 136 in **Reverb**, disabled by default. Ratchet is project-authored at ID 134 / display number 135 in **Delay**, disabled by default. Stereo Harmonic Tremolo is project-authored at ID 133 / display number 134 in **Modulation**, disabled by default. The Fractal-family Ladder Filter / Touch-Ladder is project-authored at ID 132 / display number 133 in **Filters & wah**, disabled by default. The project-authored Two-Lane Glooper-Inspired Looper is ID 131 / display number 132 in **Loop & performance**, disabled by default; Two-Stage Fuzz is ID 130 / display number 131 in **Drive & fuzz**; Fractal-inspired Plex Verb is ID 129 / display number 130 in **Reverb**. The existing Porta Preamp at picker ID 73 / display 74 is correctly listed under **Drive & fuzz** as PortaBox 424-inspired role coverage; it was not duplicated.",
            "hunk_header": "@@ -3 +3 @@",
        }},
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {"start": "+- [x] Keep the project picker grouped by functional type, with a visible category tag on every row; preserve stable IDs and default-off behavior for optional stages. Pedal Detune is Pitch index 110; Mutant Filter is Filters & wah ID 111; Fractal Chromatic is Pitch ID 112; XR1-inspired in-chain Global EQ is Equalizer ID 113; Stadium-inspired seven-band PEQ is Equalizer ID 114; Fractal Diatonic Harmony is Pitch ID 115. The current picker has 142 entries; the latest is Acoustic Simulator at ID 141 / display 142 under Instrument simulation, disabled by default. These examples do not establish complete manufacturer coverage. New controls and signal paths are project-authored.", "line_count": 1}},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {"start": "+| [x] | `INS-01` | P1 | Electric-to-acoustic-style filtering/resonance simulation. | [x] | [x] | [ ] | Functional project-authored coverage: Acoustic Simulator is picker ID 141 / display 142 under Instrument simulation and disabled by default. The HeadRush Prime product page lists Acoustic Sim and says it is inspired by BOSS Acoustic Simulator; the exact Prime controls/ranges/defaults are unverified, and the linked v5.2 guide could not be inspected. Project body/character, attack/upper-harmonic, resonance/body, Mix, Level, and smoothing behavior and values are project-authored; no Prime/BOSS settings, DSP, or sound parity is claimed. `make test-acoustic-simulator`, the actual local-stereo-guitar-DI Play browser smoke, Windows MinGW cross-build, and callback/memory checks pass. Native state is 360 B and active WASM state is 344 B, with zero added latency and callback allocations. Human listening and hardware comparison remain open. INS-02 acoustic-body IR loading and INS-03 acoustic preamp/EQ/feedback-notch remain separate and open. |", "line_count": 1}},
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {
            "hunk_header": "@@ -10,0 +11,21 @@ The project effect uses a preallocated stereo history capped at 1 MiB. At 48 kHz",
            "start": "+## HeadRush Prime Acoustic Sim role — project-authored Acoustic Simulator (2026-12-01)",
            "line_count": 21,
        }},
    ),
    "research-state.json": (
        {"span": {
            "start": "+      \"name\": \"HeadRush Prime Acoustic Sim — project-authored Acoustic Simulator\",",
            "start_offset": -2,
            "line_count": 35,
        }},
    ),
    "scripts/run_cmake.py": (
        {"span": {"start": "+def bench_acoustic_simulator(cmake: str) -> None:", "line_count": 10}},
        "+             \"bench-acoustic-simulator\",",
        "+    elif action == \"bench-acoustic-simulator\":",
        "+        bench_acoustic_simulator(cmake)",
    ),
    "scripts/web.py": (
        "+        \"_tf_chain_set_acoustic_simulator\",",
        "+        str(ROOT / \"src\" / \"effects\" / \"acoustic_simulator.cpp\"),",
        "+                      acoustic_simulator_only: bool = False,",
        "+                            or acoustic_simulator_only",
        "+        elif acoustic_simulator_only:",
        "+            url = base_url + \"/web/index.html?selftest=acoustic-simulator\"",
        "+        \"test-acoustic-simulator\",",
        "+    elif action == \"test-acoustic-simulator\":",
        "+        browser_test(acoustic_simulator_only=True)",
    ),
    "src/web/wasm_chain.cpp": (
        "+#include \"tabletfx/effects/acoustic_simulator.hpp\"",
        {"span": {"start": "+        acoustic_simulator_ = std::make_unique<tabletfx::AcousticSimulator>(", "line_count": 2}},
        "+    bool acoustic_simulator_enabled_ = false;",
        {"span": {"start": "+            if (!acoustic_simulator_) return false;", "start_offset": -1, "line_count": 5}},
        {"span": {"start": "+            if (acoustic_simulator_ && acoustic_simulator_enabled_) {", "start_offset": -1, "line_count": 7}},
        "+        if (acoustic_simulator_) acoustic_simulator_->reset();",
        "+        if (acoustic_simulator_) bytes += acoustic_simulator_->memory_bytes();",
        {"span": {"start": "+        if (index == 141U && acoustic_simulator_) {", "line_count": 6}},
        "+        case 141U: return acoustic_simulator_ != nullptr && acoustic_simulator_enabled_;",
        {"span": {"start": "+    void configure_acoustic_simulator(const float* values) noexcept {", "line_count": 21}},
        {"span": {"start": "+    std::unique_ptr<tabletfx::AcousticSimulator> acoustic_simulator_;", "line_count": 3}},
        {"span": {"start": "+TABLETFX_WASM_EXPORT void tf_chain_set_acoustic_simulator(", "line_count": 10}},
        {"replace": {
            "before": "-        return effects_.size() + 46; // Includes Crisscross Delay at optional ID 139.",
            "current": "+        return effects_.size() + 50; // Optional IDs 140–143 include Prime Eleven Reverb.",
            "selected": "+        return effects_.size() + 48; // Optional IDs 140–141 include Acoustic Simulator.",
            "hunk_header": "@@ -491 +501 @@ public:",
        }},
    ),
    "web/app.js": (
        "+  \"Acoustic Simulator · project-authored HeadRush Prime-inspired role\",",
        "+  acousticSimulator: [0, 2, -3, 2, 0.75, 0, 10],",
        {"span": {"start": "+const acousticSimulatorControls = {", "line_count": 38}},
        {"span": {"start": "+async function runAcousticSimulatorBrowserSmokeTest(reference, captureView, captureBuffer) {", "line_count": 197}},
        {"span": {"start": "+    effectCategoryFilter.value = \"instrument-simulation\";", "line_count": 13}},
        {"span": {"start": "+      parityEnabled[141] = false;", "start_offset": -1, "line_count": 3}},
        {"span": {"start": "+        const acousticSimulatorSmoke = await runAcousticSimulatorBrowserSmokeTest(", "start_offset": -2, "line_count": 10}},
    ),
    "web/audio-worklet.js": (
        '+EFFECTS.push("acoustic-simulator");',
        '+                   index === EFFECTS.indexOf("acoustic-simulator") ||',
        '+    } else if (message.type === "acoustic-simulator" && this.ready) {',
        '+      this.module._tf_chain_set_acoustic_simulator(this.chain, ...message.value);',
    ),
    "web/index.html": (
        '+        <label class="effect-row" data-category="instrument-simulation"><input type="checkbox" data-effect="141"><span class="effect-number">142</span><span class="effect-name">Acoustic Simulator · project-authored HeadRush Prime-inspired role</span><span class="effect-default">Natural · body +2 dB · hollow −3 dB · attack +2 dB · 75% mix · disabled by default</span><span class="effect-category-tag">Instrument simulation</span></label>',
        {"span": {"start": "+      <div class=\"effect-parameter-group\" aria-label=\"Acoustic Simulator controls\">", "line_count": 13}},
    ),
    "make/effects.mk": (
        "+.PHONY: test-acoustic-simulator bench-acoustic-simulator",
        "+test-acoustic-simulator:",
        "+\t$(PYTHON) scripts/run_cmake.py test-target --build-target tabletfx_acoustic_simulator_tests --test-filter tabletfx_acoustic_simulator_tests --verbose",
        "+bench-acoustic-simulator:",
        "+\t$(PYTHON) scripts/run_cmake.py bench-acoustic-simulator",
        "+.PHONY: web-test-acoustic-simulator web-smoke-acoustic-simulator",
        "+web-test-acoustic-simulator: test-acoustic-simulator web-build",
        "+\t$(PYTHON) scripts/web.py test-acoustic-simulator",
        "+web-smoke-acoustic-simulator:",
        "+\t$(PYTHON) scripts/web.py test-acoustic-simulator",
    ),
}


PORTA_BOX424_EFFECT_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/porta_box424_bench.cpp",
    "include/tabletfx/effects/porta_box424.hpp",
    "make/effects.mk",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/porta_box424.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_porta_box424.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["porta-box424-effect"] = (
    PORTA_BOX424_EFFECT_CHECKPOINT_PATHS,
    "feat: add categorized PortaBox 424-inspired effect",
)
PARTIAL_CHECKPOINT_CONTEXT["porta-box424-effect"] = {
    path: 0 for path in PORTA_BOX424_EFFECT_CHECKPOINT_PATHS
}


FRACTAL_CHROMATIC_PITCH_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/offline_render.cpp",
    "brand/FRACTAL.md",
    "include/tabletfx/effects.hpp",
    "make/effects.mk",
    "research-state.json",
    "scripts/test_offline_cli.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fractal-chromatic-pitch"] = (
    FRACTAL_CHROMATIC_PITCH_CHECKPOINT_PATHS,
    "feat: add project-authored Fractal Chromatic Pitch",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-chromatic-pitch"] = {
    "FLAGSHIP_EFFECT_COMPARISON.md": ("Fractal FM9-family Chromatic Pitch", "p50/p95/p99/p99.9/max callback use"),
    "IMPLEMENTATION_CHECKLIST.md": ("Fractal FM9-family Dual/Quad/Quad Chromatic Delay pitch",),
    "LATENCY_AND_QUALITY.md": ("Fractal FM9-family Chromatic Pitch (2026-12-03)",),
    "RESEARCH.md": ("The project-authored Fractal Chromatic Pitch processor now implements",),
    "scripts/web.py": ("fractal_chromatic_pitch", "fractal-chromatic-pitch"),
    "src/web/wasm_chain.cpp": (
        "fractal_chromatic_pitch",
        "fractal-chromatic-pitch",
    ),
    "web/app.js": ("fractalChromaticPitch", "fractal-chromatic-pitch"),
    "web/index.html": (
        "Fractal Chromatic Pitch controls",
        "fractal-chromatic-pitch-controls",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-chromatic-pitch"] = {
    path: 0 for path in FRACTAL_CHROMATIC_PITCH_CHECKPOINT_PATHS
}


POLY_SUSTAIN_RESEARCH_STATE_NAME = (
    "Line 6 Helix Stadium XL — Poly Sustain-inspired hold validation"
)


def merge_poly_sustain_research_state(base_text: str, local_text: str) -> str:
    """Merge only the Poly Sustain checkpoint and updated date into base state."""
    try:
        base = json.loads(base_text)
        local = json.loads(local_text)
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid research-state JSON: {error}") from error

    local_rows = local.get("active_goal_checkpoints")
    base_rows = base.get("active_goal_checkpoints")
    if not isinstance(local_rows, list) or not isinstance(base_rows, list):
        raise ValueError("research state lacks active_goal_checkpoints arrays")
    matches = [row for row in local_rows if row.get("name") == POLY_SUSTAIN_RESEARCH_STATE_NAME]
    if len(matches) != 1:
        raise ValueError(
            "expected one local Poly Sustain active-goal record, "
            f"found {len(matches)}"
        )
    if not isinstance(local.get("updated"), str):
        raise ValueError("local research state has no updated date")

    merged = dict(base)
    merged["updated"] = local["updated"]
    rows = list(base_rows)
    existing = [
        index for index, row in enumerate(rows)
        if row.get("name") == POLY_SUSTAIN_RESEARCH_STATE_NAME
    ]
    if len(existing) > 1:
        raise ValueError("base research state already has duplicate Poly Sustain records")
    if existing:
        rows[existing[0]] = matches[0]
    else:
        rows.append(matches[0])
    merged["active_goal_checkpoints"] = rows

    serialized = json.dumps(merged, ensure_ascii=False, indent=2) + "\n"
    if json.loads(serialized) != merged:
        raise ValueError("Poly Sustain research-state merge did not round-trip")
    return serialized


POLY_SUSTAIN_ISOLATED_CHECKPOINT_PATHS = (
    "apps/poly_sustain_bench.cpp",
    "CMakeLists.txt",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "include/tabletfx/effects/poly_sustain.hpp",
    "make/effects.mk",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/test_checkpoint_line_selectors.py",
    "tests/test_poly_sustain.cpp",
)
CHECKPOINTS["poly-sustain"] = (
    POLY_SUSTAIN_ISOLATED_CHECKPOINT_PATHS,
    "feat: verify project-authored Poly Sustain hold",
)
PARTIAL_CHECKPOINT_CONTEXT["poly-sustain"] = {
    path: 0 for path in POLY_SUSTAIN_ISOLATED_CHECKPOINT_PATHS
}
PARTIAL_CHECKPOINT_LINE_SELECTORS["poly-sustain"] = {
    "CMakeLists.txt": (
        "+add_executable(tabletfx_poly_sustain_bench apps/poly_sustain_bench.cpp)",
        "+target_link_libraries(tabletfx_poly_sustain_bench PRIVATE tabletfx_core)",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {
            "span": {
                "start": "+## Line 6 Helix Stadium Poly Sustain — project-authored chord hold (2026-12-02)",
                "end": "+Sources establish the effect family and control roles, not the current Stadium implementation details or the project's sound quality. Human listening, physical-device behavior, installed firmware, latency/tracking quality and target-device performance remain open.",
                "end_after_start": True,
            }
        },
        "+| Sustain / freeze | [x] The existing project Poly Sustain uses a bounded loop at Delay ID 91. Focused native lifecycle/allocation/partition tests, local guitar-DI browser Play, Windows MinGW cross-build, and phase benchmarks pass. State is 552,816 B native / 548,132 B WASM after a 57,344 B scratch-buffer reduction; dry-path added latency is zero. Wet shifter latency and callback percentiles are recorded in `LATENCY_AND_QUALITY.md`. No Line 6 DSP or sound parity is claimed. | [?] The selected post-guide model records do not establish sustained-chord behavior or controls. | — No sustain/freeze entry in this selected audit. | — No sustain/freeze entry in this selected audit. | [?] The selected AXOM sources do not establish a named sustain/freeze model. | [?] The selected XR1 sources do not establish a named sustain/freeze model. |",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {
            "replace": {
                "before": "- [~] **Line 6 Helix Stadium XL — Delay / Poly Sustain.** A project-authored hold now occupies Delay picker index 91 and passes native and prerecorded-browser playback checks. It reuses an 80 ms time-domain loop and the project pitch shifter; project interval, attack, decay, level, and operation controls are not Line 6 values or DSP parity. Stadium-specific numeric ranges/defaults, Mod Freq/Depth, RandDpth/RandSpeed, Auto EQ, and spectral processing remain open. Poly Detune has a separate project-authored Modulation row at index 109; exact Line 6 controls and behavior remain undocumented.",
                "current": "+- [~] **Line 6 Helix Stadium XL — Delay / Poly Sustain.** The default-disabled project-authored hold at Delay picker ID 91 passes native and local-DI browser/WASM lifecycle checks for capture, silent-input hold, bypass decay, reset, bounded output, zero callback allocations, and bit-exact large-buffer partitioning. A scratch-chunk cap change reduced native/WASM effect memory from 610,160 / 605,476 B to 552,816 / 548,132 B. The dry branch adds 0 fixed frames; the wet shifter reports 256 frames / 5.333 ms, while an impulse probe's first nonzero and peak occur at 196 and 512 frames, respectively, so whole-effect wet onset is not a single fixed number. Desktop callback percentiles for capture, hold, and release at default and maximum project bounds are recorded in `LATENCY_AND_QUALITY.md`; all profiles completed without deadline misses. Project controls and the 80 ms time-domain loop are not Stadium settings or spectral DSP parity. Stadium-specific ranges/defaults, Mod Freq/Depth, RandDpth/RandSpeed, Auto EQ, human listening and target-device behavior remain open. Poly Detune remains a separate project-authored Modulation row at ID 109; exact Line 6 controls remain undocumented.",
                "selected": "+- [~] **Line 6 Helix Stadium XL — Delay / Poly Sustain.** The default-disabled project-authored hold at Delay picker ID 91 passes native and local-DI browser/WASM lifecycle checks for capture, silent-input hold, bypass decay, reset, bounded output, zero callback allocations, and bit-exact large-buffer partitioning. A scratch-chunk cap change reduced native/WASM effect memory from 610,160 / 605,476 B to 552,816 / 548,132 B. The dry branch adds 0 fixed frames; the wet shifter reports 256 frames / 5.333 ms, while an impulse probe's first nonzero and peak occur at 196 and 512 frames, respectively, so whole-effect wet onset is not a single fixed number. Desktop callback percentiles for capture, hold, and release at default and maximum project bounds are recorded in `LATENCY_AND_QUALITY.md`; all profiles completed without deadline misses. Project controls and the 80 ms time-domain loop are not Stadium settings or spectral DSP parity. Stadium-specific ranges/defaults, Mod Freq/Depth, RandDpth/RandSpeed, Auto EQ, human listening and target-device behavior remain open. Poly Detune remains a separate project-authored Modulation row at ID 109; exact Line 6 controls remain undocumented."
            }
        },
    ),
    "LATENCY_AND_QUALITY.md": (
        {
            "span": {
                "start": "+## Line 6 Helix Stadium Poly Sustain-inspired hold — project-authored (2026-12-02)",
                "end": "+Each event/profile reports 552,816 B native state. An earlier run recorded a 62.56% maximum-bound silent-hold callback while p99.9 was 19.73%; this run's maximum was 22.73%. Host timing maxima vary and the cause is unverified; neither run missed a deadline. The previously reported 18.03% maximum came from steady active-hold timing, not capture. These desktop timings do not predict Android, Linux, or Windows target-device behavior. Windows MinGW shared-core/offline-renderer/benchmark cross-build passed; native Windows UI/audio-device runtime and physical Stadium listening remain untested.",
                "end_after_start": True,
            }
        },
    ),
    "include/tabletfx/effects/poly_sustain.hpp": (
        "+    // Small fixed scratch chunk; larger host buffers are processed in pieces.",
        "-    static constexpr std::size_t kMaximumFrames = 8192U;",
        "+    static constexpr std::size_t kMaximumFrames = 1024U;",
    ),
    "make/effects.mk": (
        {
            "span": {
                "start": "+.PHONY: web-test-poly-sustain web-smoke-poly-sustain bench-poly-sustain",
                "line_count": 10,
            }
        },
    ),
    "make/publish.mk": (
        {
            "span": {
                "start": "+.PHONY: inspect-poly-sustain-publish-selection",
                "end": "+\t$(PYTHON) scripts/publish_checkpoint.py diff --checkpoint poly-sustain --path research-state.json --match \"Poly Sustain\"",
                "end_after_start": True,
            }
        },
        {
            "span": {
                "start": "+.PHONY: isolated-poly-sustain-plan isolated-poly-sustain-publish test-poly-sustain-publish-selectors",
                "end": "+\t$(PYTHON) scripts/test_checkpoint_line_selectors.py PolySustainIsolatedCheckpointTests",
                "end_after_start": True,
            }
        },
    ),
    "scripts/checkpoint_line_selectors.py": (
        {
            "span": {
                "start": '+PARTIAL_CHECKPOINT_LINE_SELECTORS["poly-sustain"] = {',
                "end": "+}",
                "end_after_start": True,
            }
        },
    ),
    "scripts/publish_checkpoint.py": (
        {
            "span": {
                "start": "+def merge_poly_sustain_research_state(base_text: str, local_text: str) -> str:",
                "end": "+    return serialized",
                "end_after_start": True,
            }
        },
        {
            "span": {
                "start": "+POLY_SUSTAIN_ISOLATED_CHECKPOINT_PATHS = (",
                "end": '+    path: 0 for path in POLY_SUSTAIN_ISOLATED_CHECKPOINT_PATHS',
                "end_after_start": True,
            }
        },
    ),
    "scripts/run_cmake.py": (
        "+    elif action == \"bench-poly-sustain\":",
        "+        bench_poly_sustain(cmake)",
        {
            "span": {
                "start": "+def bench_poly_sustain(cmake: str) -> None:",
                "end": "+    run([str(executable)])",
                "end_after_start": True,
            }
        },
    ),
    "scripts/test_checkpoint_line_selectors.py": (
        {
            "span": {
                "start": "+class PolySustainIsolatedCheckpointTests(unittest.TestCase):",
                "end": "+        self.assertEqual(merged, expected)",
                "end_after_start": True,
            }
        },
    ),
}


# Local-only isolated checkpoint for the consecutively numbered effects 143–145.
# The temporary-index publisher imports this module, so these selectors never
# stage or modify the user's real index.
PRIME_REVERSE_BARBER_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "apps/barber_pole_phaser_bench.cpp",
    "apps/prime_eleven_reverb_bench.cpp",
    "apps/reverse_reverb_bench.cpp",
    "brand/FENDER.md",
    "brand/FRACTAL.md",
    "brand/HEADRUSH.md",
    "include/tabletfx/effects/barber_pole_phaser.hpp",
    "include/tabletfx/effects/prime_eleven_reverb.hpp",
    "include/tabletfx/effects/reverse_reverb.hpp",
    "make/effects.mk",
    "research-state.json",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/effects/barber_pole_phaser.cpp",
    "src/effects/prime_eleven_reverb.cpp",
    "src/effects/reverse_reverb.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_barber_pole_phaser.cpp",
    "tests/test_prime_eleven_reverb.cpp",
    "tests/test_reverse_reverb.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["prime-reverse-barber"] = (
    PRIME_REVERSE_BARBER_CHECKPOINT_PATHS,
    "feat: add Prime, Reverse Reverb, and Barber Pole effects",
)
PARTIAL_CHECKPOINT_CONTEXT["prime-reverse-barber"] = {
    path: 0 for path in PRIME_REVERSE_BARBER_CHECKPOINT_PATHS
}
PARTIAL_CHECKPOINT_LINE_SELECTORS["prime-reverse-barber"] = {
    "CMakeLists.txt": (
        "+    src/effects/prime_eleven_reverb.cpp",
        "+    src/effects/reverse_reverb.cpp",
        "+    src/effects/barber_pole_phaser.cpp",
        "+add_executable(tabletfx_prime_eleven_reverb_bench apps/prime_eleven_reverb_bench.cpp)",
        "+target_link_libraries(tabletfx_prime_eleven_reverb_bench PRIVATE tabletfx_core)",
        "+add_executable(tabletfx_reverse_reverb_bench apps/reverse_reverb_bench.cpp)",
        "+target_link_libraries(tabletfx_reverse_reverb_bench PRIVATE tabletfx_core)",
        "+add_executable(tabletfx_barber_pole_phaser_bench apps/barber_pole_phaser_bench.cpp)",
        "+target_link_libraries(tabletfx_barber_pole_phaser_bench PRIVATE tabletfx_core)",
        "+    add_executable(tabletfx_prime_eleven_reverb_tests",
        "+        tests/test_prime_eleven_reverb.cpp)",
        "+    target_link_libraries(tabletfx_prime_eleven_reverb_tests PRIVATE tabletfx_core)",
        "+    add_test(NAME tabletfx_prime_eleven_reverb_tests",
        "+        COMMAND tabletfx_prime_eleven_reverb_tests)",
    ),
    "EFFECTS_MATRIX.md": (
        {"span": {"start": "+**Current picker additions and classifications (2026-12-02):**", "line_count": 1}},
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        {"span": {"start": "+## HeadRush Prime Eleven Reverb — project-authored wrapper (2026-12-02)",
                   "end": "+## Previous verified checkpoint — HeadRush Prime Reverb Tails", "end_after_start": False}},
        {"span": {"start": "+## Fender Tone Master Pro Reverse Nebula — project-authored Reverse Reverb (2026-12-02)",
                   "end": "+## Line 6 Helix Stadium Tesselator", "end_after_start": False}},
        {"span": {"start": "+## Fractal FM9-family Barber Pole Phaser — project-authored (2026-12-02)",
                   "end": "+## Fender Tone Master Pro Reverse Nebula", "end_after_start": False}},
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {"start": "+## Fractal FM9-family Barber Pole Phaser (2026-12-02)",
                   "end": "+## Fender Tone Master Pro Reverse Nebula", "end_after_start": False}},
        {"span": {"start": "+## Fender Tone Master Pro Reverse Nebula — project-authored Reverse Reverb (2026-12-02)",
                   "end": "+## Line 6 Helix Stadium XL", "end_after_start": False}},
        "+- [x] **HeadRush Prime Eleven Reverb:**",
    ),
    "LATENCY_AND_QUALITY.md": (
        {"span": {"start": "+## Fractal FM9-family Barber Pole Phaser — project-authored (2026-12-02)",
                   "end": "+## Fender Tone Master Pro Reverse Nebula", "end_after_start": False}},
        {"span": {"start": "+## Fender Tone Master Pro Reverse Nebula — project-authored Reverse Reverb (2026-12-02)",
                   "end": "+## HeadRush Prime Eleven Reverb", "end_after_start": False}},
        {"span": {"start": "+## HeadRush Prime Eleven Reverb — project-authored wrapper (2026-12-02)",
                   "end": "+## HeadRush Prime Reverb Tails on bypass", "end_after_start": False}},
    ),
    "make/effects.mk": (
        {"span": {"start": "+.PHONY: test-prime-eleven-reverb", "end": "+	$(PYTHON) scripts/run_cmake.py bench-prime-eleven-reverb", "end_after_start": True}},
        {"span": {"start": "+.PHONY: test-reverse-reverb", "end": "+	$(PYTHON) scripts/run_cmake.py bench-reverse-reverb", "end_after_start": True}},
        {"span": {"start": "+.PHONY: test-barber-pole-phaser", "end": "+	$(PYTHON) scripts/run_cmake.py bench-barber-pole-phaser", "end_after_start": True}},
    ),
    "scripts/run_cmake.py": (
        {"span": {"start": "+def bench_prime_eleven_reverb(cmake: str) -> None:", "end": "+    run([str(executable)])", "end_after_start": True}},
        {"span": {"start": "+def bench_reverse_reverb(cmake: str) -> None:", "end": "+    run([str(executable)])", "end_after_start": True}},
        {"span": {"start": "+def bench_barber_pole_phaser(cmake: str) -> None:", "end": "+    run([str(executable)])", "end_after_start": True}},
        {"span": {"start": "+              \"bench-prime-eleven-reverb\",", "end": "+              \"bench-barber-pole-phaser\",", "end_after_start": True}},
        {"span": {"start": "+    elif action == \"bench-prime-eleven-reverb\":", "end": "+        bench_barber_pole_phaser(cmake)", "end_after_start": True}},
    ),
    "scripts/web.py": (
        "+                       prime_eleven_reverb_only: bool = False,",
        "+                        reverse_reverb_only: bool = False,",
        "+                        barber_pole_phaser_only: bool = False,",
        "+                                or prime_eleven_reverb_only",
        "+                                or reverse_reverb_only",
        "+                                or barber_pole_phaser_only",
        "+        if reverse_reverb_only:",
        "+            append_pcm_silence(input_path, 96000)",
        "+            print(\"Reverse Reverb capture check: appended 96,000 zero PCM frames (2 s) after the 48,000-frame prerecorded DI.\")",
        "+        elif prime_eleven_reverb_only:",
        "+        elif reverse_reverb_only:",
        "+        elif barber_pole_phaser_only:",
        "+        \"test-prime-eleven-reverb\",",
        "+        \"test-reverse-reverb\",",
        "+        \"test-barber-pole-phaser\",",
        "+    elif action == \"test-prime-eleven-reverb\":",
        "+    elif action == \"test-reverse-reverb\":",
        "+    elif action == \"test-barber-pole-phaser\":",
    ),
    "src/web/wasm_chain.cpp": (
        "+#include \"tabletfx/effects/prime_eleven_reverb.hpp\"",
        "+#include \"tabletfx/effects/reverse_reverb.hpp\"",
        "+#include \"tabletfx/effects/barber_pole_phaser.hpp\"",
        "+    void configure_prime_eleven_reverb(const float* values) noexcept {",
        "+    void configure_reverse_reverb(const float* values) noexcept {",
        "+    void configure_barber_pole_phaser(const float* values) noexcept {",
        "+TABLETFX_WASM_EXPORT void tf_chain_set_prime_eleven_reverb(",
        "+TABLETFX_WASM_EXPORT void tf_chain_set_reverse_reverb(",
        "+TABLETFX_WASM_EXPORT void tf_chain_set_barber_pole_phaser(",
    ),
    "web/audio-worklet.js": (
        "+  EFFECTS.push(\"prime-eleven-reverb\");",
        "+  EFFECTS.push(\"reverse-reverb\");",
        "+  EFFECTS.push(\"barber-pole-phaser\");",
        "+                     index === EFFECTS.indexOf(\"prime-eleven-reverb\") ||",
        "+                     index === EFFECTS.indexOf(\"reverse-reverb\") ||",
        "+                     index === EFFECTS.indexOf(\"barber-pole-phaser\")) {",
        "+    } else if (message.type === \"prime-eleven-reverb\" && this.ready) {",
        "+    } else if (message.type === \"reverse-reverb\" && this.ready) {",
        "+    } else if (message.type === \"barber-pole-phaser\" && this.ready) {",
    ),
}

# The checkpoint's matrix diff replaces one long summary row and appends three
# model rows; substring fragments are hunk markers here, not exact line ops.
PARTIAL_CHECKPOINT_LINE_SELECTORS["prime-reverse-barber"].pop(
    "EFFECTS_MATRIX.md", None,
)
for _path in (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "make/effects.mk",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/web/wasm_chain.cpp",
    "web/audio-worklet.js",
):
    PARTIAL_CHECKPOINT_LINE_SELECTORS["prime-reverse-barber"].pop(_path, None)
PARTIAL_CHECKPOINT_HUNKS.setdefault("prime-reverse-barber", {})[
    "EFFECTS_MATRIX.md"
] = (
    "Current picker additions and classifications (2026-12-02)",
    "prime-eleven-reverb",
    "reverse-reverb",
    "barber-pole-phaser",
)
PARTIAL_CHECKPOINT_HUNKS["prime-reverse-barber"].update({
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "HeadRush Prime Eleven Reverb — project-authored wrapper",
        "Fender Tone Master Pro Reverse Nebula — project-authored Reverse Reverb",
        "Fractal FM9-family Barber Pole Phaser — project-authored",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "HeadRush Prime — Reverb / Eleven Reverb",
        "Tone Master Pro Reverse Nebula",
        "Fractal FM9-family Barber Pole Phaser",
    ),
    "LATENCY_AND_QUALITY.md": (
        "HeadRush Prime Eleven Reverb",
        "Fender Tone Master Pro Reverse Nebula",
        "Fractal FM9-family Barber Pole Phaser",
    ),
    "make/effects.mk": (
        "prime-eleven-reverb",
        "reverse-reverb",
        "barber-pole-phaser",
    ),
    "scripts/run_cmake.py": (
        "prime-eleven-reverb",
        "reverse-reverb",
        "barber-pole-phaser",
    ),
    "scripts/web.py": (
        "prime_eleven_reverb_only",
        "reverse_reverb_only",
        "barber_pole_phaser_only",
        "test-prime-eleven-reverb",
        "test-reverse-reverb",
        "test-barber-pole-phaser",
    ),
    "src/web/wasm_chain.cpp": (
        "prime_eleven_reverb_",
        "reverse_reverb_",
        "barber_pole_phaser_",
    ),
    "web/audio-worklet.js": (
        "prime-eleven-reverb",
        "reverse-reverb",
        "barber-pole-phaser",
    ),
    "web/app.js": (
        "runPrimeElevenReverbBrowserSmokeTest",
        "runReverseReverbBrowserSmokeTest",
        "runBarberPolePhaserBrowserSmokeTest",
        'selftest") === "prime-eleven-reverb"',
        'selftest") === "reverse-reverb"',
        'selftest") === "barber-pole-phaser"',
    ),
    "web/index.html": (
        "data-effect=\"143\"",
        "Prime Eleven Reverb controls",
        "Reverse Reverb controls",
        "Barber Pole Phaser controls",
    ),
})

FRACTAL_TZF_BASS_FOCUS_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/fractal_tzf_bass_focus_bench.cpp",
    "include/tabletfx/effects/manual_thru_zero_flanger.hpp",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "scripts/test_fractal_tzf_bass_focus_selector.py",
    "scripts/validate_research_state.py",
    "src/effects/manual_thru_zero_flanger.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_manual_thru_zero_flanger.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["fractal-tzf-bass-focus"] = (
    FRACTAL_TZF_BASS_FOCUS_CHECKPOINT_PATHS,
    "feat: add project-authored Fractal Bass Focus",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-tzf-bass-focus"] = {
    "apps/fractal_tzf_bass_focus_bench.cpp": ("bass_focus_100_mix_50",),
    "scripts/test_fractal_tzf_bass_focus_selector.py": (
        "test_registered_selector_is_limited_to_bass_focus_paths",
        "test_research_merge_repairs_only_the_known_base_boundary",
    ),
    "tests/test_manual_thru_zero_flanger.cpp": (
        "test_bass_focus_path_mix_boundaries_stereo_and_reset",
    ),
    "EFFECTS_MATRIX.md": ("Bass Focus is now represented at existing Modulation ID 81",),
    "FLAGSHIP_EFFECT_COMPARISON.md": ("Bass Focus is a project-authored 0–100% amount",),
    "IMPLEMENTATION_CHECKLIST.md": ("Fractal FM9-family — Through-Zero Flanger Bass Focus",),
    "LATENCY_AND_QUALITY.md": ("Fractal FM9-family Through-Zero Flanger Bass Focus (2026-12-03)",),
    "RESEARCH.md": ("Fractal FM9-family Through-Zero Flanger Bass Focus (2026-12-03)",),
    "research-state.json": ("Fractal FM9-family Through-Zero Flanger Bass Focus",),
}

FEEDBACKER_EFFECT_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "RESEARCH.md",
    "apps/feedbacker_bench.cpp",
    "apps/offline_render.cpp",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/feedbacker.hpp",
    "make/effects.mk",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/test_offline_cli.py",
    "scripts/web.py",
    "src/effects/feedbacker.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_feedbacker.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
CHECKPOINTS["feedbacker-effect"] = (
    FEEDBACKER_EFFECT_CHECKPOINT_PATHS,
    "feat: add project-authored Feedbacker",
)
PARTIAL_CHECKPOINT_HUNKS["feedbacker-effect"] = {
    "apps/feedbacker_bench.cpp": ('#include "tabletfx/effects/feedbacker.hpp"',),
    "EFFECTS_MATRIX.md": (
        "Current picker total (2026-12-04)",
        "| `feedbacker` | Separate project-authored",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "Separate Line 6 Helix Stadium Feedbacker stage",
        "| Feedback generation | Helix Stadium lists a mono Feedbacker;",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "Line 6 Helix Stadium Feedbacker-inspired standalone stage (2026-12-04)",
    ),
    "include/tabletfx/effects/feedbacker.hpp": ('#include "tabletfx/effect.hpp"',),
    "LATENCY_AND_QUALITY.md": (
        "Line 6 Helix Stadium Feedbacker-inspired project stage (2026-12-04)",
    ),
    "RESEARCH.md": (
        "Line 6 Stadium Feedbacker source update and separate project stage (2026-12-03)",
    ),
    "apps/offline_render.cpp": ("feedbacker_enabled", "Feedbacker type must be one of the twelve documented mode names"),
    "make/publish.mk": ("isolated-feedbacker-effect-plan",),
    "scripts/checkpoint_line_selectors.py": ("PARTIAL_CHECKPOINT_LINE_SELECTORS[\"feedbacker-effect\"]",),
    "scripts/publish_checkpoint.py": ("FEEDBACKER_EFFECT_CHECKPOINT_PATHS",),
    "scripts/run_cmake.py": ("def bench_feedbacker(cmake: str)", "bench-feedbacker"),
    "scripts/test_offline_cli.py": ("def check_feedbacker(executable: Path)",),
    "scripts/web.py": ("feedbacker_only: bool = False", "test-feedbacker"),
    "src/effects/feedbacker.cpp": ('#include "tabletfx/effects/feedbacker.hpp"',),
    "src/web/wasm_chain.cpp": ("feedbacker_", "tf_chain_set_feedbacker"),
    "tests/test_feedbacker.cpp": ('#include "tabletfx/effects/feedbacker.hpp"',),
    "web/app.js": (
        "runFeedbackerBrowserSmokeTest",
        "feedbackerControls",
        'selftest") === "feedbacker"',
    ),
    "web/audio-worklet.js": ("configureFeedbacker", "tf_chain_set_feedbacker"),
    "web/index.html": ("data-effect=\"148\"", "Feedbacker controls"),
}

FRACTAL_MULTITAP_RING_MOD_CHECKPOINT_PATHS = (
    "apps/fractal_multitap_global_mix_bench.cpp",
    "include/tabletfx/effects/multi_delay.hpp",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "src/effects/multi_delay.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_multi_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/fractal_multitap_global_mix_test.js",
    "web/index.html",
)
CHECKPOINTS["fractal-multitap-ring-mod"] = (
    FRACTAL_MULTITAP_RING_MOD_CHECKPOINT_PATHS,
    "feat: add project-authored Multi-Delay ring modulation",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-multitap-ring-mod"] = {
    "apps/fractal_multitap_global_mix_bench.cpp": ("quad-series-ring-mod-all-lines",),
    "include/tabletfx/effects/multi_delay.hpp": (
        "Project-authored ring modulation on Quad Parallel/Quad Series taps only.",
        "advance_ring_modulators()",
    ),
    "src/effects/multi_delay.cpp": (
        "MultiDelay::apply_ring_modulation",
        "MultiDelay::advance_ring_modulators",
        "ring_mod_active_ = ring_mod_active_ && has_ring_mod_mix",
    ),
    "src/web/wasm_chain.cpp": (
        "configure_multi_delay_ring_mod",
        "tf_chain_set_multi_delay_ring_mod",
    ),
    "tests/test_multi_delay.cpp": (
        "test_ring_mod_defaults_and_disabled_path_preserve_legacy_output",
        "test_ring_mod_project_bounds_and_reset_continuity",
    ),
    "web/app.js": (
        "multiDelayRingModPanel",
        "multiDelayRingModMasterFrequency",
        "ringModMasterFrequency",
    ),
    "web/audio-worklet.js": (
        "const ringMod = parameters.ringMod || {};",
        "_tf_chain_set_multi_delay_ring_mod",
    ),
    "research-state.json": ("Fractal FM9-family Multi-Delay per-tap Ring Mod",),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-multitap-ring-mod"] = {
    path: 0 for path in PARTIAL_CHECKPOINT_HUNKS["fractal-multitap-ring-mod"]
}

FRACTAL_MULTITAP_CHORUS_CHECKPOINT_PATHS = (
    "apps/fractal_multitap_global_mix_bench.cpp",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "include/tabletfx/effects/multi_delay.hpp",
    "research-state.json",
    "scripts/web.py",
    "src/effects/multi_delay.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_multi_delay.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/fractal_multitap_global_mix_test.js",
    "web/index.html",
)
CHECKPOINTS["fractal-multitap-chorus"] = (
    FRACTAL_MULTITAP_CHORUS_CHECKPOINT_PATHS,
    "feat: add project-authored Multi-Delay chorus",
)
PARTIAL_CHECKPOINT_HUNKS["fractal-multitap-chorus"] = {
    "apps/fractal_multitap_global_mix_bench.cpp": (
        "quad-parallel-chorus-all-four-voices",
    ),
    "FLAGSHIP_EFFECT_COMPARISON.md": (
        "per-line filter/comb/chorus processing",
    ),
    "IMPLEMENTATION_CHECKLIST.md": (
        "DLY-24",
    ),
    "LATENCY_AND_QUALITY.md": (
        "525,192 B",
    ),
    "include/tabletfx/effects/multi_delay.hpp": (
        "MultiDelayChorusLfoParameters",
        "Project-authored per-voice Chorus LFO state.",
    ),
    "src/effects/multi_delay.cpp": (
        "MultiDelay::prepare_chorus_lfos",
        "MultiDelay::advance_chorus_lfos",
    ),
    "src/web/wasm_chain.cpp": (
        "configure_multi_delay_chorus_lfo",
        "tf_chain_set_multi_delay_chorus_lfo",
    ),
    "scripts/web.py": (
        "_tf_chain_set_multi_delay_chorus_lfo",
        "_tf_chain_set_multi_delay_chorus_master",
    ),
    "tests/test_multi_delay.cpp": (
        "test_per_voice_chorus_lfos_are_independent_and_bounded",
        "ordinary parameter reconfiguration must preserve chorus LFO phase",
    ),
    "web/app.js": (
        "multiDelayChorusMasterRate",
        "chorusRateHz",
    ),
    "web/audio-worklet.js": (
        "const chorus = parameters.chorus || {};",
        "_tf_chain_set_multi_delay_chorus_lfo",
    ),
    "web/fractal_multitap_global_mix_test.js": (
        "multi-delay-chorus-controls",
        "chorusMasterDepth",
    ),
    "web/index.html": (
        "multi-delay-chorus-controls",
        'data-control="chorusRateHz"',
    ),
    "research-state.json": (
        "Fractal FM9-family Multi-Delay per-voice Chorus",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["fractal-multitap-chorus"] = {
    path: 0 for path in PARTIAL_CHECKPOINT_HUNKS["fractal-multitap-chorus"]
}
WASAPI_PERIOD_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "IMPLEMENTATION_CHECKLIST.md",
    "include/tabletfx/audio/wasapi_backend.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "src/audio/wasapi_backend.cpp",
    "tests/test_wasapi_period_selection.cpp",
)
CHECKPOINTS["wasapi-period"] = (
    WASAPI_PERIOD_CHECKPOINT_PATHS,
    "feat: request low-latency WASAPI shared periods",
)
PARTIAL_CHECKPOINT_HUNKS["wasapi-period"] = {
    "CMakeLists.txt": ("tabletfx_wasapi_period_selection_tests",),
    "include/tabletfx/audio/wasapi_backend.hpp": (
        "choose_shared_mode_period_frames",
    ),
    "scripts/publish_checkpoint.py": (
        "WASAPI_PERIOD_CHECKPOINT_PATHS",
        'if __name__ == "__main__":',
    ),
    "scripts/publish_isolated_checkpoint.py": (
        "# Keep the Windows audio checkpoint isolated from unrelated staged work.",
    ),
    "src/audio/wasapi_backend.cpp": ("initialize_shared_event_stream",),
    "tests/test_wasapi_period_selection.cpp": (
        "WASAPI period selection and fallback tests passed",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["wasapi-period"] = {
    path: 0 for path in PARTIAL_CHECKPOINT_HUNKS["wasapi-period"]
}
select_checkpoint_line_patch.__globals__["PARTIAL_CHECKPOINT_LINE_SELECTORS"][
    "wasapi-period"
] = {
    "IMPLEMENTATION_CHECKLIST.md": (
        {"span": {
            "start": "+## Windows shared-mode period selection (2026-12-04)",
            "line_count": 5,
        }},
    ),
    "make/publish.mk": (
        "+.PHONY: isolated-wasapi-period-plan isolated-wasapi-period-publish",
        "+isolated-wasapi-period-plan:",
        "+\t$(PYTHON) scripts/publish_isolated_checkpoint.py plan wasapi-period",
        "+isolated-wasapi-period-publish:",
        "+\t$(PYTHON) scripts/publish_isolated_checkpoint.py publish wasapi-period",
    ),
}

SWEEP_DELAY_GOOSE_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "DSP_PERFORMANCE_REQUIREMENTS.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "Makefile",
    "cmake/toolchains/mingw-w64.cmake",
    "make/performance.mk",
    "benchmarks/fractal_sweep_delay_goose_host.cpp",
    "dsp/fractal_sweep_delay.goose",
    "include/tabletfx/effects.hpp",
    "make/publish.mk",
    "scripts/benchmark_fractal_sweep_delay_goose.py",
    "scripts/checkpoint_line_selectors.py",
    "scripts/generate_sweep_delay_goose.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "scripts/test_checkpoint_line_selectors.py",
    "scripts/web.py",
    "src/effects/generated/fractal_sweep_delay_goose.c",
    "src/effects/generated/fractal_sweep_delay_goose.h",
    "src/effects/sweep_delay.cpp",
    "tests/support/sweep_delay_cpp_reference.cpp",
    "tests/support/sweep_delay_cpp_reference.hpp",
    "tests/test_sweep_delay_goose_parity.cpp",
    "web/app.js",
)
CHECKPOINTS["sweep-delay-goose"] = (
    SWEEP_DELAY_GOOSE_CHECKPOINT_PATHS,
    "feat: route Sweep Delay through the generated Goose kernel",
)
PARTIAL_CHECKPOINT_HUNKS["sweep-delay-goose"] = {
    "benchmarks/fractal_sweep_delay_goose_host.cpp": ('#include "fractal_sweep_delay_goose.h"',),
    "dsp/fractal_sweep_delay.goose": ('export "tfx_sweep_delay_init"',),
    "scripts/benchmark_fractal_sweep_delay_goose.py": ("def main()",),
    "scripts/generate_sweep_delay_goose.py": ("fractal_sweep_delay.goose",),
    "src/effects/generated/fractal_sweep_delay_goose.c": ("tfx_sweep_delay_init",),
    "src/effects/generated/fractal_sweep_delay_goose.h": ("tfx_sweep_delay_init",),
    "src/effects/sweep_delay.cpp": (
        "SweepDelay::SweepDelay", "SweepDelay::configure", "SweepDelay::process", "SweepDelay::reset",
    ),
    "tests/support/sweep_delay_cpp_reference.cpp": ("SweepDelayCppReference::process",),
    "tests/support/sweep_delay_cpp_reference.hpp": ("class SweepDelayCppReference",),
    "tests/test_sweep_delay_goose_parity.cpp": ("int main()",),
}
PARTIAL_CHECKPOINT_CONTEXT["sweep-delay-goose"] = {
    path: 0 for path in PARTIAL_CHECKPOINT_HUNKS["sweep-delay-goose"]
}

SHT_EFFECT_DESCRIPTOR_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "IMPLEMENTATION_CHECKLIST.md",
    "include/tabletfx/effect_descriptor.hpp",
    "web/app.js",
)
CHECKPOINTS["cathode-effect-descriptor"] = (
    SHT_EFFECT_DESCRIPTOR_CHECKPOINT_PATHS,
    "feat: add static descriptor for Stereo Harmonic Tremolo",
)
PARTIAL_CHECKPOINT_HUNKS["cathode-effect-descriptor"] = {
    "CMakeLists.txt": ("tabletfx_effect_descriptor_manifest",),
    "IMPLEMENTATION_CHECKLIST.md": ("Cathode-inspired effect descriptor UI (2026-12-05)",),
    "include/tabletfx/effect_descriptor.hpp": (
        "minimum_of_fixed_and_parameter",
        "maximum_parameter_key",
        "editor_visible",
    ),
}
PARTIAL_CHECKPOINT_CONTEXT["cathode-effect-descriptor"] = {
    path: 0 for path in PARTIAL_CHECKPOINT_HUNKS["cathode-effect-descriptor"]
}
_CATHODE_DESCRIPTOR_APP_SELECTORS = (
    {
        "span": {
            "start_prefix": "+const effectDescriptorManifestPromise = fetch(",
            "line_count": 8,
        }
    },
    {
        "span": {
            "start_prefix": "+const effectDescriptorManifest = await effectDescriptorManifestPromise;",
            "line_count": 184,
        }
    },
    "+  refreshEffectDescriptorParameterBounds(audioContext.sampleRate);",
    "+  updateFastHardGate();",
    "+  updateStereoHarmonicTremolo();",
    {
        "span": {
            "start_prefix": "-  if (Number(fastHardGateFloor.value) > Number(fastHardGateThreshold.value)) {",
            "line_count": 4,
        }
    },
)
PARTIAL_CHECKPOINT_LINE_SELECTORS["cathode-effect-descriptor"] = {
    "web/app.js": _CATHODE_DESCRIPTOR_APP_SELECTORS,
}
STAGED_PARTIAL_CHECKPOINT_LINE_SELECTORS["cathode-effect-descriptor"] = {
    "web/app.js": _CATHODE_DESCRIPTOR_APP_SELECTORS,
}

WINDOWS_LIVE_HOST_CHECKPOINT_PATHS = (
    "CMakeLists.txt",
    "DSP_PERFORMANCE_REQUIREMENTS.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "Makefile",
    "apps/windows_live_host.cpp",
    "include/tabletfx/audio/wasapi_live_effect_processor.hpp",
    "make/publish.mk",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "src/audio/wasapi_live_effect_processor.cpp",
    "tests/test_wasapi_live_effect_processor.cpp",
)
CHECKPOINTS["windows-wasapi-live-host"] = (
    WINDOWS_LIVE_HOST_CHECKPOINT_PATHS,
    "feat(windows): add bounded live WASAPI effects host",
)
PARTIAL_CHECKPOINT_HUNKS["windows-wasapi-live-host"] = {
    "CMakeLists.txt": ("wasapi_live_effect_processor",),
    "DSP_PERFORMANCE_REQUIREMENTS.md": (
        "Add and cross-build a bounded Windows WASAPI live host",
    ),
    "IMPLEMENTATION_CHECKLIST.md": ("## Windows live WASAPI host (2026-12-04)",),
    "Makefile": ("test-windows-host",),
    "apps/windows_live_host.cpp": ("int main(int argc, char** argv)",),
    "include/tabletfx/audio/wasapi_live_effect_processor.hpp": (
        "class WasapiLiveEffectProcessor",
    ),
    "make/publish.mk": ("windows-wasapi-live-host-plan",),
    "scripts/publish_checkpoint.py": (
        "WINDOWS_LIVE_HOST_CHECKPOINT_PATHS",
        'CHECKPOINTS["windows-wasapi-live-host"]',
    ),
    "scripts/publish_isolated_checkpoint.py": (
        'ISOLATED_CHECKPOINT_PATHS["windows-wasapi-live-host"]',
    ),
    "src/audio/wasapi_live_effect_processor.cpp": (
        "WasapiLiveEffectProcessor::process_callback",
    ),
    "tests/test_wasapi_live_effect_processor.cpp": ("int main()",),
}
PARTIAL_CHECKPOINT_CONTEXT["windows-wasapi-live-host"] = {
    path: 0 for path in PARTIAL_CHECKPOINT_HUNKS["windows-wasapi-live-host"]
}

STANDARD_DELAY_TEMPO_DIVISIONS_CHECKPOINT_PATHS = (
    "IMPLEMENTATION_CHECKLIST.md",
    "make/publish.mk",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/index.html",
)
CHECKPOINTS["standard-delay-tempo-divisions"] = (
    STANDARD_DELAY_TEMPO_DIVISIONS_CHECKPOINT_PATHS,
    "fix(web): expose 1/32 and 1/64 standard Delay divisions",
)

FRACTAL_NOTES_CHORDS_TRACKING_AUDIT_PATHS = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "brand/FRACTAL.md",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
)
CHECKPOINTS["fractal-notes-chords-tracking-audit"] = (
    FRACTAL_NOTES_CHORDS_TRACKING_AUDIT_PATHS,
    "docs: clarify Fractal Notes/Chords tracking mapping",
)

if __name__ == "__main__":
    main()
