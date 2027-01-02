#!/usr/bin/env python3
"""Bootstrap and verify the isolated Emscripten SDK used by the browser build."""

from __future__ import annotations

import argparse
import base64
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from urllib.parse import quote, urlsplit
import zipfile
import wave

from nam_web_sources import nam_include_arguments, nam_source_paths


SDK_VERSION = "7.0.0"
SDK_ROOT = Path(os.environ.get("TABLETFX_EMSDK_ROOT", "/tmp/multifx-emsdk"))
ROOT = Path(__file__).resolve().parents[1]
WEB_BUILD_DIR = ROOT / "build" / "web"
SDK_ARCHIVE_URL = "https://github.com/emscripten-core/emsdk/archive/refs/heads/main.zip"


def emscripten_cpp() -> Path | None:
    path = shutil.which("em++")
    if path:
        return Path(path)
    candidate = SDK_ROOT / "upstream" / "emscripten" / "em++"
    return candidate if candidate.is_file() else None


def emscripten_c(cpp_compiler: Path) -> Path | None:
    path = shutil.which("emcc")
    if path:
        return Path(path)
    candidate = cpp_compiler.with_name("emcc")
    return candidate if candidate.is_file() else None


def run(command: list[str], *, cwd: Path | None = None) -> None:
    print("+ " + " ".join(command), flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def verify_toolchain() -> None:
    compiler = emscripten_cpp()
    if compiler is None:
        raise SystemExit("Emscripten was not found; run `make web-toolchain-bootstrap` first")
    result = subprocess.run([str(compiler), "--version"], capture_output=True,
                            text=True, check=True)
    version = (result.stdout + result.stderr).strip().splitlines()[0]
    print(f"Emscripten C++: {compiler} ({version})")
    if SDK_VERSION not in version:
        raise SystemExit(f"Expected Emscripten {SDK_VERSION}, found: {version}")


def download_sdk_bootstrap(destination: Path) -> Path:
    if destination.exists():
        candidate = destination / "emsdk.py"
        if candidate.is_file():
            return candidate
        raise SystemExit(f"Refusing to replace existing incomplete SDK path: {destination}")

    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix="multifx-emsdk-bootstrap-", dir=destination.parent))
    archive_path = staging / "emsdk.zip"
    unpack_path = staging / "unpacked"
    unpack_path.mkdir()
    request = urllib.request.Request(
        SDK_ARCHIVE_URL,
        headers={"User-Agent": "multifx-web-toolchain-bootstrap/1.0"},
    )
    print(f"Downloading official Emscripten SDK bootstrap: {SDK_ARCHIVE_URL}", flush=True)
    with urllib.request.urlopen(request, timeout=60) as response, archive_path.open("wb") as output:
        shutil.copyfileobj(response, output, length=1024 * 1024)

    with zipfile.ZipFile(archive_path) as archive:
        unpack_root = unpack_path.resolve()
        for member in archive.infolist():
            target = (unpack_path / member.filename).resolve()
            if not target.is_relative_to(unpack_root):
                raise SystemExit(f"Unsafe archive member: {member.filename}")
        archive.extractall(unpack_path)

    entries = list(unpack_path.iterdir())
    if len(entries) != 1 or not entries[0].is_dir() or not (entries[0] / "emsdk.py").is_file():
        raise SystemExit("Unexpected layout in the official Emscripten SDK bootstrap archive")
    entries[0].rename(destination)
    shutil.rmtree(staging)
    return destination / "emsdk.py"


def bootstrap_toolchain() -> None:
    installed = emscripten_cpp()
    if installed:
        verify_toolchain()
        return
    sdk_script = download_sdk_bootstrap(SDK_ROOT)
    run([sys.executable, str(sdk_script), "install", SDK_VERSION], cwd=SDK_ROOT)
    run([sys.executable, str(sdk_script), "activate", SDK_VERSION], cwd=SDK_ROOT)
    verify_toolchain()


def build_web() -> None:
    compiler = emscripten_cpp()
    if compiler is None:
        raise SystemExit("Emscripten was not found; run `make web-toolchain-bootstrap` first")
    WEB_BUILD_DIR.mkdir(parents=True, exist_ok=True)
    exports = [
        "_malloc", "_free",
        "_tf_convert_channels", "_tf_channel_conversion_self_test",
        "_tf_parallel_mixer_self_test",
        "_tf_chain_create", "_tf_chain_destroy", "_tf_chain_effect_count",
        "_tf_chain_input_buffer", "_tf_chain_work_buffer",
        "_tf_chain_output_buffer", "_tf_chain_memory_bytes",
        "_tf_chain_load_nam_document", "_tf_chain_set_nam_enabled",
        "_tf_chain_load_nam_document_with_post_processing",
        "_tf_chain_load_nam_slot_document_with_post_processing",
        "_tf_chain_set_nam_input_compensation_db",
        "_tf_chain_set_nam_slot_input_compensation_db",
        "_tf_chain_set_nam_tone_tilt_gain_db",
        "_tf_chain_set_nam_slot_tone_tilt_gain_db",
        "_tf_chain_set_nam_post_processing",
        "_tf_chain_set_nam_slot_post_processing",
        "_tf_chain_nam_post_processing_transition_frames",
        "_tf_chain_nam_slot_post_processing_transition_frames",
        "_tf_chain_process_nam", "_tf_chain_nam_memory_lower_bound_bytes",
        "_tf_chain_nam_slot_memory_lower_bound_bytes",
        "_tf_chain_nam_slimmable_quality_applied",
        "_tf_chain_nam_slot_slimmable_quality_applied",
        "_tf_chain_nam_last_error_message",
        "_tf_chain_nam_slot_is_loaded", "_tf_chain_nam_slot_is_enabled",
        "_tf_chain_set_nam_slot_enabled", "_tf_chain_active_nam_slot_count",
        "_tf_chain_effect_memory_bytes", "_tf_chain_set_enabled",
        "_tf_chain_index_capacity_self_test",
        "_tf_chain_set_treble_booster",
        "_tf_chain_set_reel_distorted",
        "_tf_chain_set_brit_viceroy",
        "_tf_chain_set_phase_invert", "_tf_chain_set_block_mix_percent",
        "_tf_chain_set_mix",
        "_tf_chain_begin", "_tf_chain_process_effect", "_tf_chain_finish",
        "_tf_chain_reset", "_tf_chain_reset_modulation_phase",
        "_tf_chain_set_compressor", "_tf_chain_set_compressor_sidechain_source",
        "_tf_chain_set_pedal_compressor_sidechain_source",
        "_tf_chain_set_optical_compressor_sidechain_source",
        "_tf_chain_set_fet_compressor_sidechain_source",
        "_tf_chain_set_multiband_compressor_sidechain_source",
        "_tf_chain_set_fast_hard_gate_sidechain_source",
        "_tf_chain_set_noise_gate_sidechain_source",
        "_tf_chain_set_auto_swell_sidechain_source",
        "_tf_chain_set_gate_expander_sidechain_source",
        "_tf_chain_set_optical_compressor", "_tf_chain_set_fet_compressor",
        "_tf_chain_set_guitar_graphic_eq", "_tf_chain_set_bass_graphic_eq",
        "_tf_chain_set_shelf_tilt_eq", "_tf_chain_set_room_reverb",
        "_tf_chain_set_hall_reverb",
        "_tf_chain_set_plate_reverb",
        "_tf_chain_set_spring_reverb",
         "_tf_chain_set_auto_swell",
        "_tf_chain_set_rotary_speaker",
         "_tf_chain_set_ring_modulator",
        "_tf_chain_set_rhythmic_slicer",
        "_tf_chain_set_step_filter",
         "_tf_chain_set_asheville_pattrn",
        "_tf_chain_set_drive", "_tf_chain_edit_drive",
        "_tf_chain_set_clean_boost",
        "_tf_chain_set_overdrive",
        "_tf_chain_set_mid_overdrive",
        "_tf_chain_set_high_gain_distortion",
        "_tf_chain_set_round_fuzz",
        "_tf_chain_set_eq", "_tf_chain_set_five_band_eq",
        "_tf_chain_set_delay", "_tf_chain_delay_time_ms",
        "_tf_chain_set_delay_stereo_wet_width",
        "_tf_chain_delay_stereo_wet_width",
        "_tf_chain_delay_storage_peak",
        "_tf_chain_delay_tap_sample",
        "_tf_chain_delay_write_frame", "_tf_chain_effect_enabled",
        "_tf_chain_set_delay_repeat_filters",
        "_tf_chain_set_delay_trails_on_bypass",
        "_tf_chain_set_delay_tempo",
        "_tf_chain_set_delay_bbd_style", "_tf_chain_set_delay_bbd_mode",
        "_tf_chain_set_delay_tape_echo",
        "_tf_chain_set_delay_ping_pong",
        "_tf_chain_set_delay_dual",
        "_tf_chain_set_delay_multitap", "_tf_chain_set_delay_multitap_tap",
        "_tf_chain_set_delay_tape_heads",
        "_tf_chain_set_pitch", "_tf_chain_set_pitch_mix", "_tf_chain_set_pitch_global_mix",
        "_tf_chain_set_pitch_expression",
        "_tf_chain_set_filters",
        "_tf_chain_set_pedal_compressor", "_tf_chain_set_input_gain",
        "_tf_chain_set_input_gate_enabled",
        "_tf_chain_set_input_gate_threshold_db",
        "_tf_chain_set_output_gain", "_tf_chain_ramp_input_gain",
        "_tf_chain_ramp_output_gain", "_tf_chain_process_output_gain",
        "_tf_chain_process_output_limiter", "_tf_chain_set_volume_pedal",
        "_tf_chain_set_noise_gate",
        "_tf_chain_set_pre_pedal_pitch",
        "_tf_chain_pre_pedal_pitch_memory_bytes",
        "_tf_chain_pre_pedal_pitch_latency_samples",
        "_tf_chain_set_fast_hard_gate",
        "_tf_chain_set_gate_expander",
        "_tf_chain_set_adaptive_noise_reducer",
        "_tf_chain_set_plex_verb",
        "_tf_chain_set_shimmer_verb",
        "_tf_chain_set_xr1_wow_flutter",
        "_tf_chain_set_twelve_string_doubler",
        "_tf_chain_set_muff_fuzz",
        "_tf_chain_set_glooper", "_tf_chain_glooper_command",
        "_tf_chain_set_ladder_filter",
        "_tf_chain_set_limiter", "_tf_chain_set_notch_filter",
        "_tf_chain_set_formant_filter",
        "_tf_chain_set_harmonic_resonator",
        "_tf_chain_set_multiband_crossover",
        "_tf_chain_set_multiband_peak_maximize",
        "_tf_chain_set_multiband_mix",
        "_tf_chain_set_multiband_harmonic_mode",
        "_tf_chain_set_multiband_band",
        "_tf_chain_set_bit_crusher",
        "_tf_chain_set_dimension_chorus",
        "_tf_chain_set_tone_master_pro_3d_chorus",
        "_tf_chain_set_fractal_surround_delay",
        "_tf_chain_set_triple_double_chorus",
        "_tf_chain_set_four_band_resonator",
        "_tf_chain_set_diatonic_harmonizer",
        "_tf_chain_set_diatonic_custom_scale",
        "_tf_chain_set_pitch_arpeggiator",
        "_tf_chain_set_mono_guitar_synth",
        "_tf_chain_set_note_generator",
        "_tf_chain_set_four_osc_generator",
        "_tf_chain_set_poly_detune",
        "_tf_chain_set_pedal_detune",
        "_tf_chain_set_mutant_filter",
        "_tf_chain_set_fractal_chromatic_pitch",
        "_tf_chain_set_fractal_diatonic",
        "_tf_chain_set_fractal_diatonic_external_guide",
        "_tf_chain_set_fractal_custom_shifter",
        "_tf_chain_set_fractal_diatonic_custom_scale",
        "_tf_chain_set_fractal_diatonic_voice",
        "_tf_chain_set_fractal_three_voice_synth",
        "_tf_chain_set_enhancer",
        "_tf_chain_looper_command",
        "_tf_chain_looper_cut",
        "_tf_chain_set_looper_options",
        "_tf_chain_looper_state",
        "_tf_chain_looper_frames",
        "_tf_chain_looper_channels",
        "_tf_chain_looper_copy_samples",
        "_tf_chain_looper_load_samples",
        "_tf_chain_looper_begin_saved_file_layer",
        "_tf_chain_looper_advance_saved_file_layer",
        "_tf_chain_looper_finish_saved_file_layer",
        "_tf_chain_looper_remove_saved_file_layer",
        "_tf_chain_looper_saved_file_layer_count",
        "_tf_chain_looper_half_speed",
        "_tf_chain_looper_double_speed",
        "_tf_chain_looper_speed_change_pending",
        "_tf_chain_deluxe_looper_command",
        "_tf_chain_set_deluxe_looper_options",
        "_tf_chain_deluxe_looper_state",
        "_tf_chain_deluxe_looper_frames",
        "_tf_chain_shuffling_looper_command",
        "_tf_chain_set_shuffling_looper_options",
        "_tf_chain_shuffling_looper_state",
        "_tf_chain_shuffling_looper_frames",
        "_tf_chain_shuffling_looper_steps",
        "_tf_chain_set_ten_tap_delay_options",
        "_tf_chain_set_ten_tap_delay_level",
        "_tf_chain_set_rhythm_tap_delay",
        "_tf_chain_set_plex_delay_global",
        "_tf_chain_set_plex_delay_advanced",
        "_tf_chain_set_plex_delay_line",
        "_tf_chain_set_plex_shift",
        "_tf_chain_set_plex_shift_line",
        "_tf_chain_set_auto_pan",
        "_tf_chain_set_megatap_delay",
        "_tf_chain_set_de_esser",
        "_tf_chain_set_dual_engine_distortion",
        "_tf_chain_set_vibe",
        "_tf_chain_set_uni_verse_vibe",
        "_tf_chain_set_multi_delay_line",
        "_tf_chain_set_multi_delay_global",
        "_tf_chain_set_multi_delay_input_select",
        "_tf_chain_set_multi_delay_topology",
        "_tf_chain_set_multi_delay_time_lfo",
        "_tf_chain_set_multi_delay_chorus_lfo",
        "_tf_chain_set_multi_delay_chorus_master",
        "_tf_chain_set_multi_delay_bandpass",
        "_tf_chain_set_multi_delay_filter_lfo",
        "_tf_chain_set_multi_delay_comb",
        "_tf_chain_set_multi_delay_ducker",
        "_tf_chain_set_multi_delay_diffusor_filters",
        "_tf_chain_set_multi_delay_diffusor_filter_lfo",
        "_tf_chain_set_multi_delay_diffusor_envelope",
        "_tf_chain_set_multi_delay_echo_drive",
        "_tf_chain_set_porta_preamp",
        "_tf_chain_set_pitch_sequence",
        "_tf_chain_set_poly_sustain",
        "_tf_chain_set_step_filter_delay",
        "_tf_chain_set_volume_pan",
        "_tf_chain_set_stereo_filter",
        "_tf_chain_set_step_tremolo",
        "_tf_chain_set_resonant_delay",
        "_tf_chain_set_grain_delay",
        "_tf_chain_set_pitch_feedback_delay",
        "_tf_chain_set_chromatic_pitch_delay",
        "_tf_chain_set_feedback_generator",
        "_tf_chain_set_feedbacker",
        "_tf_chain_retrigger_feedbacker",
        "_tf_chain_set_shimmer_reverb",
        "_tf_chain_set_celestial_reverb",
        "_tf_chain_set_cloud_reverb",
        "_tf_chain_set_mercator_dist",
        "_tf_chain_set_manual_thru_zero_flanger",
    "_tf_chain_set_octobot",
    "_tf_chain_set_am_ring_mod",
    "_tf_chain_set_tape_echo",
    "_tf_chain_set_octave_fuzz",
        "_tf_chain_set_rock_box_dist",
        "_tf_chain_set_rock_box_boost",
        "_tf_chain_set_mice_distortion",
        "_tf_chain_set_greer_lightspeed",
        "_tf_chain_set_grunt_boost",
        "_tf_chain_set_stereo_crossover",
        "_tf_chain_set_convolution_reverb",
        "_tf_chain_clear_convolution_reverb_ir",
        "_tf_chain_load_convolution_reverb_ir",
        "_tf_chain_load_cabinet_ir",
        "_tf_chain_cabinet_ir_latency_frames",
        "_tf_chain_set_cabinet_ir_filters",
        "_tf_chain_set_octave_divider",
        "_tf_chain_set_double_take",
        "_tf_chain_set_eq5_graphic",
        "_tf_chain_set_xr1_global_eq",
        "_tf_chain_set_xr1_global_output_eq",
        "_tf_chain_xr1_global_output_eq_memory_bytes",
        "_tf_chain_set_prime_rig_width",
        "_tf_chain_process_prime_rig_width",
        "_tf_chain_prime_rig_width_memory_bytes",
        "_tf_chain_prime_rig_width_self_test",
        "_tf_chain_set_stadium_seven_band_peq",
        "_tf_chain_set_optical_tremolo",
        "_tf_chain_set_fractal_bias_trem",
        "_tf_chain_set_vibratone",
        "_tf_chain_set_reverse_delay", "_tf_chain_set_reverse_delay_run",
        "_tf_chain_restart_reverse_delay", "_tf_chain_set_ducking_delay",
        "_tf_chain_set_modulated_delay", "_tf_chain_set_fender_memory_delay",
        "_tf_chain_set_tone_master_small_hall",
        "_tf_chain_set_tone_master_modulated_large_hall",
        "_tf_chain_set_tone_master_tube_bias_tremolo",
        "_tf_chain_set_spectral_reverb",
        "_tf_chain_set_chamber_reverb",
        "_tf_chain_set_dattorro_reverb",
        "_tf_chain_set_three_band_drive",
        "_tf_chain_set_three_band_drive_custom_cabinet_ir",
        "_tf_chain_set_three_band_drive_custom_cabinet_ir_enabled",
        "_tf_chain_three_band_drive_latency_frames",
        "_tf_chain_three_band_drive_target_latency_frames",
        "_tf_chain_set_essex_vibe", "_tf_chain_set_studio_pan_delay",
        "_tf_chain_set_euclidean_delay",
        "_tf_chain_set_synth_texture_reverb",
        "_tf_chain_set_prime_drum_machine",
        "_tf_chain_prime_drum_machine_control",
        "_tf_chain_set_prime_global_eq_bus",
        "_tf_chain_set_prime_global_eq_output_bus",
        "_tf_chain_process_prime_global_eq",
        "_tf_chain_process_xr1_global_output_eq",
        "_tf_chain_set_filtered_delay",
        "_tf_chain_set_sweep_delay",
        "_tf_chain_set_wah", "_tf_chain_set_tremolo",
        "_tf_chain_set_harmonic_tremolo",
        "_tf_chain_set_stereo_harmonic_tremolo",
        "_tf_chain_set_ratchet",
        "_tf_chain_set_nonlinear_reverb",
        "_tf_chain_set_heliosphere_delay",
        "_tf_chain_set_dynamic_bloom",
        "_tf_chain_set_crystal_echoes",
        "_tf_chain_set_crisscross_delay",
        "_tf_chain_set_tesselator_delay",
        "_tf_chain_set_acoustic_simulator",
        "_tf_chain_set_pick_burst",
        "_tf_chain_set_porta_box424",
        "_tf_chain_set_prime_eleven_reverb",
        "_tf_chain_set_reverse_reverb",
        "_tf_chain_set_prime_bbd_delay",
        "_tf_chain_set_barber_pole_phaser",
        "_tf_chain_set_auto_swell_delay",
        "_tf_chain_set_chorus",
        "_tf_chain_set_lfo1_rate_hz",
        "_tf_chain_set_chorus_lfo1_sync",
        "_tf_chain_set_chorus_lfo_phase",
        "_tf_chain_set_chorus_right_delay_width",
        "_tf_chain_set_chorus_min_range",
        "_tf_chain_set_flanger",
        "_tf_chain_set_phaser",
        "_tf_chain_set_vibrato",
        "_tf_chain_set_envelope_wah",
        "_tf_chain_set_global_bypass", "_tf_chain_set_input_mute",
        "_tf_chain_set_panic_mute",
        "_tf_chain_meter_peak", "_tf_chain_meter_rms",
        "_tf_chain_meter_correlation", "_tf_chain_meter_flags",
        "_tf_chain_compressor_gain_reduction_db",
        "_tf_chain_multiband_compressor_band_gain_reduction_buffer",
        "_tf_chain_meter_invalid_samples", "_tf_chain_clear_meter_clip",
        "_tf_chain_set_tuner_reference", "_tf_chain_set_tuner_muted",
        "_tf_chain_tuner_generation", "_tf_chain_tuner_valid",
        "_tf_chain_tuner_note", "_tf_chain_tuner_frequency",
        "_tf_chain_tuner_cents", "_tf_chain_tuner_confidence",
        "_tf_chain_process_tuner", "_tf_chain_tuner_memory_bytes",
    ]
    nam_sources = nam_source_paths(ROOT)
    command = [
        str(compiler), "-std=c++20", "-O3", "-flto", "-fno-rtti", "-fexceptions",
        "-Wall", "-Wextra", "-Wpedantic", "-Wconversion", "-Wshadow",
        "-I", str(ROOT / "include"),
        "-isystem", str(ROOT / "third_party" / "stft-pitch-shift"),
        *nam_include_arguments(ROOT),
        str(ROOT / "src" / "effects.cpp"),
        str(ROOT / "src" / "effects" / "loop_quantizer.cpp"),
        str(ROOT / "src" / "channel_conversion.cpp"),
        str(ROOT / "src" / "parallel_mixer.cpp"),
        str(ROOT / "src" / "tuner.cpp"),
        str(ROOT / "src" / "effects" / "clean_boost.cpp"),
        str(ROOT / "src" / "effects" / "three_band_drive.cpp"),
        str(ROOT / "src" / "effects" / "mid_overdrive.cpp"),
        str(ROOT / "src" / "effects" / "high_gain_distortion.cpp"),
        str(ROOT / "src" / "effects" / "round_fuzz.cpp"),
        str(ROOT / "src" / "effects" / "overdrive.cpp"),
        str(ROOT / "src" / "effects" / "chorus.cpp"),
        str(ROOT / "src" / "effects" / "tone_master_pro_3d_chorus.cpp"),
        str(ROOT / "src" / "effects" / "fractal_surround_delay.cpp"),
        str(ROOT / "src" / "effects" / "flanger.cpp"),
        str(ROOT / "src" / "effects" / "phaser.cpp"),
        str(ROOT / "src" / "effects" / "vibrato.cpp"),
        str(ROOT / "src" / "effects" / "envelope_wah.cpp"),
        str(ROOT / "src" / "signal_controls.cpp"),
        str(ROOT / "src" / "effects" / "filters.cpp"),
        str(ROOT / "src" / "effects" / "peak_limiter.cpp"),
        str(ROOT / "src" / "effects" / "phase_invert.cpp"),
        str(ROOT / "src" / "effects" / "poly_pitch_shifter.cpp"),
        str(ROOT / "src" / "effects" / "pre_pedal_pitch_engine.cpp"),
        str(ROOT / "src" / "effects" / "chromatic_pitch_delay.cpp"),
        str(ROOT / "src" / "effects" / "pedal_compressor.cpp"),
        str(ROOT / "src" / "effects" / "optical_compressor.cpp"),
        str(ROOT / "src" / "effects" / "fet_compressor.cpp"),
        str(ROOT / "src" / "effects" / "guitar_graphic_eq.cpp"),
        str(ROOT / "src" / "effects" / "bass_graphic_eq.cpp"),
        str(ROOT / "src" / "effects" / "shelf_tilt_eq.cpp"),
        str(ROOT / "src" / "effects" / "room_reverb.cpp"),
        str(ROOT / "src" / "effects" / "hall_reverb.cpp"),
        str(ROOT / "src" / "effects" / "prime_eleven_reverb.cpp"),
        str(ROOT / "src" / "effects" / "plate_reverb.cpp"),
        str(ROOT / "src" / "effects" / "spring_reverb.cpp"),
         str(ROOT / "src" / "effects" / "auto_swell.cpp"),
         str(ROOT / "src" / "effects" / "rotary_speaker.cpp"),
         str(ROOT / "src" / "effects" / "ring_modulator.cpp"),
        str(ROOT / "src" / "effects" / "rhythmic_slicer.cpp"),
        str(ROOT / "src" / "effects" / "step_filter.cpp"),
         str(ROOT / "src" / "effects" / "asheville_pattrn.cpp"),
        str(ROOT / "src" / "effects" / "notch_filter.cpp"),
        str(ROOT / "src" / "effects" / "formant_filter.cpp"),
        str(ROOT / "src" / "effects" / "harmonic_resonator.cpp"),
        str(ROOT / "src" / "effects" / "multiband_compressor.cpp"),
        str(ROOT / "src" / "effects" / "bit_crusher.cpp"),
        str(ROOT / "src" / "effects" / "dimension_chorus.cpp"),
        str(ROOT / "src" / "effects" / "triple_double_chorus.cpp"),
        str(ROOT / "src" / "effects" / "four_band_resonator.cpp"),
        str(ROOT / "src" / "effects" / "diatonic_harmonizer.cpp"),
        str(ROOT / "src" / "effects" / "pitch_arpeggiator.cpp"),
        str(ROOT / "src" / "effects" / "mono_guitar_synth.cpp"),
        str(ROOT / "src" / "effects" / "fractal_three_voice_synth.cpp"),
        str(ROOT / "src" / "effects" / "poly_detune.cpp"),
        str(ROOT / "src" / "effects" / "pedal_detune.cpp"),
        str(ROOT / "src" / "effects" / "mutant_filter.cpp"),
        str(ROOT / "src" / "effects" / "fractal_chromatic_harmonizer.cpp"),
        str(ROOT / "src" / "effects" / "fractal_chromatic_pitch.cpp"),
        str(ROOT / "src" / "effects" / "fractal_diatonic_harmonizer.cpp"),
        str(ROOT / "src" / "effects" / "fractal_custom_shifter.cpp"),
        str(ROOT / "src" / "effects" / "grain_delay.cpp"),
        str(ROOT / "src" / "effects" / "pitch_feedback_delay.cpp"),
        str(ROOT / "src" / "effects" / "feedback_generator.cpp"),
        str(ROOT / "src" / "effects" / "feedbacker.cpp"),
        str(ROOT / "src" / "effects" / "shimmer_reverb.cpp"),
        str(ROOT / "src" / "effects" / "convolution_reverb.cpp"),
        str(ROOT / "src" / "effects" / "cabinet_ir.cpp"),
        str(ROOT / "src" / "effects" / "octave_divider.cpp"),
        str(ROOT / "src" / "effects" / "double_take.cpp"),
        str(ROOT / "src" / "effects" / "eq5_graphic.cpp"),
        str(ROOT / "src" / "effects" / "xr1_global_eq.cpp"),
        str(ROOT / "src" / "effects" / "optical_tremolo.cpp"),
        str(ROOT / "src" / "effects" / "fractal_bias_trem.cpp"),
        str(ROOT / "src" / "effects" / "vibratone.cpp"),
        str(ROOT / "src" / "effects" / "reverse_delay.cpp"),
        str(ROOT / "src" / "effects" / "ducking_delay.cpp"),
        str(ROOT / "src" / "effects" / "modulated_delay.cpp"),
        str(ROOT / "src" / "effects" / "tone_master_small_hall.cpp"),
        str(ROOT / "src" / "effects" / "tone_master_modulated_large_hall.cpp"),
        str(ROOT / "src" / "effects" / "filtered_delay.cpp"),
        str(ROOT / "src" / "effects" / "resonant_delay.cpp"),
        str(ROOT / "src" / "effects" / "sweep_delay.cpp"),
    str(ROOT / "src" / "effects" / "generated" / "fractal_sweep_delay_goose.c"),
        str(ROOT / "src" / "effects" / "tremolo.cpp"),
        str(ROOT / "src" / "effects" / "harmonic_tremolo.cpp"),
        str(ROOT / "src" / "effects" / "stereo_harmonic_tremolo.cpp"),
        str(ROOT / "src" / "effects" / "ratchet.cpp"),
        str(ROOT / "src" / "effects" / "nonlinear_reverb.cpp"),
        str(ROOT / "src" / "effects" / "heliosphere_delay.cpp"),
        str(ROOT / "src" / "effects" / "dynamic_bloom.cpp"),
        str(ROOT / "src" / "effects" / "crystal_echoes.cpp"),
        str(ROOT / "src" / "effects" / "crisscross_delay.cpp"),
        str(ROOT / "src" / "effects" / "tesselator_delay.cpp"),
        str(ROOT / "src" / "effects" / "acoustic_simulator.cpp"),
        str(ROOT / "src" / "effects" / "bass_attack_softener.cpp"),
        str(ROOT / "src" / "effects" / "pick_burst.cpp"),
        str(ROOT / "src" / "effects" / "porta_box424.cpp"),
        str(ROOT / "src" / "effects" / "reverse_reverb.cpp"),
        str(ROOT / "src" / "effects" / "barber_pole_phaser.cpp"),
        str(ROOT / "src" / "effects" / "auto_swell_delay.cpp"),
        str(ROOT / "src" / "effects" / "shuffling_looper.cpp"),
        str(ROOT / "src" / "effects" / "ten_tap_delay.cpp"),
        str(ROOT / "src" / "effects" / "auto_pan.cpp"),
        str(ROOT / "src" / "effects" / "megatap_delay.cpp"),
        str(ROOT / "src" / "effects" / "de_esser.cpp"),
        str(ROOT / "src" / "effects" / "pugilist.cpp"),
        str(ROOT / "src" / "effects" / "vibe.cpp"),
        str(ROOT / "src" / "effects" / "multi_delay.cpp"),
        str(ROOT / "src" / "effects" / "plex_delay.cpp"),
        str(ROOT / "src" / "effects" / "celestial_reverb.cpp"),
        str(ROOT / "src" / "effects" / "cloud_reverb.cpp"),
        str(ROOT / "src" / "effects" / "mercator_distortion.cpp"),
        str(ROOT / "src" / "effects" / "manual_thru_zero_flanger.cpp"),
        str(ROOT / "src" / "effects" / "octobot.cpp"),
        str(ROOT / "src" / "effects" / "am_ring_mod.cpp"),
        str(ROOT / "src" / "effects" / "pitch_ring_mod.cpp"),
        str(ROOT / "src" / "effects" / "resonator.cpp"),
        str(ROOT / "src" / "effects" / "tape_echo.cpp"),
        str(ROOT / "src" / "effects" / "octave_fuzz.cpp"),
        str(ROOT / "src" / "effects" / "rock_box_dist.cpp"),
        str(ROOT / "src" / "effects" / "rock_box_boost.cpp"),
        str(ROOT / "src" / "effects" / "mice_distortion.cpp"),
        str(ROOT / "src" / "effects" / "treble_booster.cpp"),
        str(ROOT / "src" / "effects" / "reel_distorted.cpp"),
        str(ROOT / "src" / "effects" / "brit_viceroy.cpp"),
        str(ROOT / "src" / "effects" / "greer_lightspeed.cpp"),
        str(ROOT / "src" / "effects" / "grunt_boost.cpp"),
        str(ROOT / "src" / "effects" / "twelve_string_doubler.cpp"),
        str(ROOT / "src" / "effects" / "audio_driven_synth.cpp"),
        str(ROOT / "src" / "effects" / "tone_master_tube_bias_tremolo.cpp"),
        str(ROOT / "src" / "effects" / "stereo_panner.cpp"),
        str(ROOT / "src" / "effects" / "stereo_crossover.cpp"),
        str(ROOT / "src" / "effects" / "stereo_filter.cpp"),
        str(ROOT / "src" / "effects" / "step_tremolo.cpp"),
        str(ROOT / "src" / "effects" / "porta_preamp.cpp"),
        str(ROOT / "src" / "effects" / "pitch_sequence.cpp"),
        str(ROOT / "src" / "effects" / "poly_sustain.cpp"),
        str(ROOT / "src" / "effects" / "step_filter_delay.cpp"),
        str(ROOT / "src" / "effects" / "volume_pan.cpp"),
        str(ROOT / "src" / "effects" / "studio_pan_delay.cpp"),
        str(ROOT / "src" / "effects" / "essex_vibe.cpp"),
        str(ROOT / "src" / "effects" / "euclidean_delay.cpp"),
        str(ROOT / "src" / "effects" / "synth_texture_reverb.cpp"),
        str(ROOT / "src" / "effects" / "spectral_reverb.cpp"),
        str(ROOT / "src" / "effects" / "chamber_reverb.cpp"),
        str(ROOT / "src" / "effects" / "dattorro_reverb.cpp"),
        str(ROOT / "src" / "effects" / "prime_drum_machine.cpp"),
        str(ROOT / "src" / "effects" / "fast_hard_gate.cpp"),
        str(ROOT / "src" / "effects" / "gate_expander.cpp"),
        str(ROOT / "src" / "effects" / "adaptive_noise_reducer.cpp"),
        str(ROOT / "src" / "effects" / "plex_verb.cpp"),
        str(ROOT / "src" / "effects" / "shimmer_verb.cpp"),
        str(ROOT / "src" / "effects" / "xr1_wow_flutter.cpp"),
        str(ROOT / "src" / "effects" / "muff_fuzz.cpp"),
        str(ROOT / "src" / "effects" / "glooper.cpp"),
        str(ROOT / "src" / "effects" / "ladder_filter.cpp"),
        str(ROOT / "src" / "effects" / "prime_global_eq.cpp"),
        str(ROOT / "src" / "effects" / "prime_bbd_delay.cpp"),
        str(ROOT / "src" / "effects" / "volume_pedal.cpp"),
        str(ROOT / "src" / "effects" / "wah.cpp"),
        *nam_sources,
        str(ROOT / "src" / "level_meter.cpp"),
        str(ROOT / "src" / "web" / "wasm_chain.cpp"),
        "-o", str(WEB_BUILD_DIR / "tabletfx_wasm.js"),
        "-sMODULARIZE=1", "-sEXPORT_ES6=1", "-sSINGLE_FILE=1",
        "-sENVIRONMENT=web,worker,worklet", "-sALLOW_MEMORY_GROWTH=1",
        "-sINITIAL_MEMORY=100663296", "-sMAXIMUM_MEMORY=268435456",
        "-sSTACK_SIZE=262144",
        "-sNO_EXIT_RUNTIME=1", "-sFILESYSTEM=0",
        "-sEXPORTED_FUNCTIONS=" + json.dumps(exports),
        "-sEXPORTED_RUNTIME_METHODS=HEAPF32,HEAPU8,UTF8ToString",
    ]
    c_sources = [argument for argument in command if argument.endswith(".c")]
    if c_sources:
        c_compiler = emscripten_c(compiler)
        if c_compiler is None:
            raise SystemExit("Emscripten C compiler emcc was not found next to em++")
        c_objects: list[str] = []
        for source in c_sources:
            object_path = WEB_BUILD_DIR / f"{Path(source).stem}.o"
            run([
                str(c_compiler), "-std=c11", "-O3", "-flto",
                "-Wall", "-Wextra", "-Wpedantic", "-Wconversion", "-Wshadow",
                "-I", str(ROOT / "include"), "-c", source, "-o", str(object_path),
            ], cwd=ROOT)
            c_objects.append(str(object_path))
        c_source_set = set(c_sources)
        command = [argument for argument in command if argument not in c_source_set]
        command.extend(c_objects)
    run(command, cwd=ROOT)
    size = (WEB_BUILD_DIR / "tabletfx_wasm.js").stat().st_size
    print(f"Built shared C++ DSP module: {WEB_BUILD_DIR / 'tabletfx_wasm.js'} ({size} bytes)")


class LocalWebHandler(SimpleHTTPRequestHandler):
    test_files: dict[str, Path] = {}
    request_paths: list[str] = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def translate_path(self, path: str) -> str:
        request_path = urlsplit(path).path
        if request_path in self.test_files:
            return str(self.test_files[request_path])
        return super().translate_path(path)

    def end_headers(self) -> None:
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def copyfile(self, source, outputfile) -> None:
        try:
            super().copyfile(source, outputfile)
        except (BrokenPipeError, ConnectionResetError):
            # Headless Chrome may close a completed test response while the
            # threaded static server is still flushing the last buffered bytes.
            pass

    def do_GET(self) -> None:
        self.request_paths.append(urlsplit(self.path).path)
        super().do_GET()

    def log_message(self, _format: str, *_args) -> None:
        return


def serve_web() -> None:
    port_text = os.environ.get("MULTIFX_WEB_PORT", "8000").strip()
    try:
        port = int(port_text)
    except ValueError as exc:
        raise SystemExit("MULTIFX_WEB_PORT must be an integer from 1 to 65535") from exc
    if not 1 <= port <= 65535:
        raise SystemExit("MULTIFX_WEB_PORT must be an integer from 1 to 65535")
    server = ThreadingHTTPServer(("127.0.0.1", port), LocalWebHandler)
    server.daemon_threads = True
    print(f"TabletFX browser tester: http://127.0.0.1:{port}/web/", flush=True)
    print("Cross-origin isolation is enabled for WebAssembly audio metrics.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopping local browser tester.")
    finally:
        server.server_close()


def make_test_audio(destination: Path, sample_rate: int = 48000,
                    duration_seconds: float = 1.0) -> int:
    frames = int(sample_rate * duration_seconds)
    samples = bytearray()
    for frame in range(frames):
        time_seconds = frame / sample_rate
        envelope = 0.58 + 0.32 * math.sin(2.0 * math.pi * 2.1 * time_seconds)
        signal = envelope * (
            0.32 * math.sin(2.0 * math.pi * 110.0 * time_seconds)
            + 0.22 * math.sin(2.0 * math.pi * 164.8138 * time_seconds)
            + 0.12 * math.sin(2.0 * math.pi * 220.0 * time_seconds)
        )
        value = max(-32768, min(32767, round(signal * 32767.0)))
        samples.extend(struct.pack("<hh", value, value))
    with wave.open(str(destination), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(samples)
    return frames


def make_prerecorded_guitar_test_audio(
    destination: Path, duration_seconds: float = 1.0,
) -> str | None:
    """Prefer the locally linked stereo guitar DI fixture; keep CI fallback portable."""
    source_path = (
        ROOT / "testdata" / "reference_audio" / "guitar-techs-p3-music"
        / "P3_music" / "audio" / "directinput" / "directinput_01.wav"
    )
    if not source_path.is_file():
        return None

    sample_rate = 48000
    frame_count = max(1, round(sample_rate * duration_seconds))
    with wave.open(str(source_path), "rb") as source:
        if (source.getnchannels() != 2 or source.getsampwidth() != 3 or
                source.getframerate() != sample_rate):
            return None
        frames = source.readframes(frame_count)
    if len(frames) != frame_count * 6:
        return None

    stereo_16_bit = bytearray(frame_count * 4)
    for frame in range(frame_count):
        offset = frame * 6
        left = int.from_bytes(frames[offset:offset + 3], "little", signed=True)
        right = int.from_bytes(frames[offset + 3:offset + 6], "little", signed=True)
        left_16 = max(-32768, min(32767, round(left / 256.0)))
        right_16 = max(-32768, min(32767, round(right / 256.0)))
        struct.pack_into("<hh", stereo_16_bit, frame * 4, left_16, right_16)

    with wave.open(str(destination), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(stereo_16_bit)
    return str(source_path)


def inspect_prerecorded_voice_fixture(source_path: Path) -> dict:
    """Validate a local MIR-1K clean-vocal excerpt without copying it."""
    if not source_path.is_file():
        raise SystemExit("The configured local vocal fixture does not exist or is not a file.")
    try:
        with wave.open(str(source_path), "rb") as source:
            channels = source.getnchannels()
            sample_width = source.getsampwidth()
            sample_rate = source.getframerate()
            frame_count = source.getnframes()
            if (source.getcomptype() != "NONE" or channels != 1 or
                    sample_width != 2 or sample_rate != 16000 or
                    not 4000 <= frame_count <= 160000):
                raise SystemExit(
                    "The MIR-1K voice fixture must be mono PCM16 WAV at 16 kHz "
                    "and contain 0.25–10 seconds of audio."
                )
            payload = source.readframes(frame_count)
    except (wave.Error, OSError) as error:
        raise SystemExit(f"The local vocal fixture is not a readable WAV: {error}") from error
    samples = struct.unpack("<" + "h" * (len(payload) // 2), payload)
    if len(samples) != frame_count or not samples:
        raise SystemExit("The local vocal fixture has an incomplete PCM payload.")
    rms = math.sqrt(math.fsum(sample * sample for sample in samples) / len(samples)) / 32768
    if not math.isfinite(rms) or rms <= 1e-4:
        raise SystemExit("The local vocal fixture is silent or malformed.")
    return {
        "fixture": "MIR-1K clean vocal excerpt",
        "channels": channels,
        "sampleWidthBits": sample_width * 8,
        "sampleRateHz": sample_rate,
        "frames": frame_count,
        "durationSeconds": round(frame_count / sample_rate, 3),
        "rms": round(rms, 6),
    }


def verify_fake_audio_capture_wav(path: Path) -> dict:
    """Require non-silent PCM16 guitar samples for Chrome's fake microphone."""
    with wave.open(str(path), "rb") as source:
        channels = source.getnchannels()
        sample_width = source.getsampwidth()
        sample_rate = source.getframerate()
        frame_count = source.getnframes()
        if (channels not in (1, 2) or sample_width != 2 or
                sample_rate != 48000 or frame_count < 4800):
            raise ValueError(
                "The fake microphone fixture must be mono/stereo PCM16 at 48 kHz "
                "with at least 100 ms of audio."
            )
        payload = source.readframes(frame_count)
    samples = struct.unpack("<" + "h" * (len(payload) // 2), payload)
    rms = math.sqrt(math.fsum(sample * sample for sample in samples) / len(samples)) / 32768
    if not math.isfinite(rms) or rms <= 1e-4:
        raise ValueError("The fake microphone guitar fixture is silent or malformed.")
    return {
        "channels": channels,
        "sampleWidthBits": sample_width * 8,
        "sampleRateHz": sample_rate,
        "frames": frame_count,
        "rms": round(rms, 6),
    }


def make_prerecorded_mono_guitar_note_test_audio(
    destination: Path, duration_seconds: float = 1.0,
) -> str | None:
    """Use a clean local E2 guitar note, duplicated to stereo for pitch tests."""
    source_path = (
        ROOT / "testdata" / "reference_audio" / "egfxset-clean"
        / "Clean" / "Bridge" / "6-0.wav"
    )
    if not source_path.is_file():
        return None

    with wave.open(str(source_path), "rb") as source:
        if (source.getcomptype() != "NONE" or source.getnchannels() != 1 or
                source.getframerate() != 48000):
            return None
        sample_width = source.getsampwidth()
        frame_count = min(
            source.getnframes(), max(1, round(48000 * duration_seconds)),
        )
        mono_frames = source.readframes(frame_count)
    if (sample_width not in (2, 3, 4) or
            len(mono_frames) != frame_count * sample_width):
        return None

    stereo_frames = bytearray(frame_count * sample_width * 2)
    for frame in range(frame_count):
        sample = mono_frames[frame * sample_width:(frame + 1) * sample_width]
        left = frame * sample_width * 2
        stereo_frames[left:left + sample_width] = sample
        stereo_frames[left + sample_width:left + sample_width * 2] = sample

    with wave.open(str(destination), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(sample_width)
        output.setframerate(48000)
        output.writeframes(stereo_frames)
    return str(source_path)


def append_pcm_silence(path: Path, extra_frames: int) -> None:
    """Append real zero-valued PCM frames for post-input effect-tail checks."""
    with wave.open(str(path), "rb") as source:
        channels = source.getnchannels()
        sample_width = source.getsampwidth()
        sample_rate = source.getframerate()
        source_frames = source.readframes(source.getnframes())
    silence = bytes(extra_frames * channels * sample_width)
    with wave.open(str(path), "wb") as output:
        output.setnchannels(channels)
        output.setsampwidth(sample_width)
        output.setframerate(sample_rate)
        output.writeframes(source_frames + silence)


def make_stereo_tape_echo_impulse(destination: Path, sample_rate: int = 8000,
                                 frames: int = 1024) -> None:
    samples = bytearray(frames * 4)
    struct.pack_into("<hh", samples, 0, 16384, 8192)
    with wave.open(str(destination), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(samples)


def make_stereo_plex_delay_impulse(destination: Path, sample_rate: int = 8000,
                                  frames: int = 1024) -> None:
    samples = bytearray(frames * 4)
    struct.pack_into("<hh", samples, 0, 24576, 8192)
    with wave.open(str(destination), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(samples)


def make_tuner_test_audio(destination: Path, sample_rate: int = 48000,
                          duration_seconds: float = 0.5) -> int:
    frames = int(sample_rate * duration_seconds)
    samples = bytearray()
    for frame in range(frames):
        value = max(-32768, min(32767, round(
            0.35 * math.sin(2.0 * math.pi * 440.0 * frame / sample_rate) * 32767.0
        )))
        samples.extend(struct.pack("<hh", value, value))
    with wave.open(str(destination), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(samples)
    return frames


def make_convolution_test_ir(destination: Path, sample_rate: int = 48000) -> None:
    samples = (16384, 8192, 4096, 2048)
    with wave.open(str(destination), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(struct.pack("<4h", *samples))


def make_three_channel_convolution_test_ir(destination: Path,
                                           sample_rate: int = 48000) -> None:
    samples = (24576, 8192, 32767, 0, 0, -32768)
    with wave.open(str(destination), "wb") as output:
        output.setnchannels(3)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(struct.pack("<6h", *samples))


def make_convolution_test_aiff(destination: Path, *, form_type: bytes = b"AIFF",
                               channels: int = 8, frame_count: int = 2,
                               samples: tuple[int, ...] =
                               (24576, 8192, 32767, -32768, 12000, -12000, 8000, -8000,
                                0, 0, -32768, 32767, -10000, 10000, -6000, 6000)) -> None:
    if len(form_type) != 4:
        raise ValueError("AIFF form type must be four bytes")
    common = struct.pack(">HIH", channels, frame_count, 16) + bytes.fromhex(
        "400ebb80000000000000",
    )
    sound = struct.pack(">II", 0, 0) + struct.pack(">" + "h" * len(samples), *samples)
    chunks = b"COMM" + struct.pack(">I", len(common)) + common
    chunks += b"SSND" + struct.pack(">I", len(sound)) + sound
    body = form_type + chunks
    destination.write_bytes(b"FORM" + struct.pack(">I", len(body)) + body)


def make_cabinet_ir_test_wav(destination: Path) -> None:
    """Write the exact mono PCM24/48 kHz/2,048-frame Cabinet IR test shape."""
    frames = 2048
    samples = [0] * frames
    samples[0] = 4_194_304
    samples[1] = -1_048_576
    samples[3] = 524_288
    pcm = b"".join(value.to_bytes(3, "little", signed=True) for value in samples)
    fmt = struct.pack("<HHIIHH", 1, 1, 48_000, 144_000, 3, 24)
    chunks = (
        b"fmt " + struct.pack("<I", len(fmt)) + fmt
        + b"data" + struct.pack("<I", len(pcm)) + pcm
    )
    body = b"WAVE" + chunks
    destination.write_bytes(b"RIFF" + struct.pack("<I", len(body)) + body)


def make_long_convolution_test_ir(destination: Path, sample_rate: int = 48000) -> int:
    frames = 10 * sample_rate
    samples = bytearray(frames * 4)
    struct.pack_into("<hh", samples, 0, 16384, 16384)
    struct.pack_into("<hh", samples, len(samples) - 4, 8192, -4096)
    with wave.open(str(destination), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(samples)
    return frames


def websocket_send(sock: socket.socket, opcode: int, payload: bytes) -> None:
    mask = os.urandom(4)
    size = len(payload)
    if size < 126:
        header = bytes((0x80 | opcode, 0x80 | size))
    elif size < 65536:
        header = bytes((0x80 | opcode, 0x80 | 126)) + struct.pack("!H", size)
    else:
        header = bytes((0x80 | opcode, 0x80 | 127)) + struct.pack("!Q", size)
    masked = bytes(value ^ mask[index & 3] for index, value in enumerate(payload))
    sock.sendall(header + mask + masked)


def websocket_receive(sock: socket.socket, stream) -> dict | None:
    first = stream.read(2)
    if len(first) != 2:
        raise RuntimeError("Chrome DevTools WebSocket closed unexpectedly")
    opcode = first[0] & 0x0F
    size = first[1] & 0x7F
    masked = bool(first[1] & 0x80)
    if size == 126:
        size = struct.unpack("!H", stream.read(2))[0]
    elif size == 127:
        size = struct.unpack("!Q", stream.read(8))[0]
    mask = stream.read(4) if masked else b""
    payload = stream.read(size)
    if len(payload) != size:
        raise RuntimeError("Incomplete Chrome DevTools WebSocket frame")
    if masked:
        payload = bytes(value ^ mask[index & 3] for index, value in enumerate(payload))
    if opcode == 8:
        return None
    if opcode == 9:
        websocket_send(sock, 10, payload)
        return None
    if opcode != 1:
        return None
    return json.loads(payload)


def cdp_call(sock: socket.socket, stream, command_id: int,
             method: str, params: dict | None = None, *, on_event=None) -> dict:
    message = {"id": command_id, "method": method}
    if params is not None:
        message["params"] = params
    websocket_send(sock, 1, json.dumps(message).encode("utf-8"))
    while True:
        response = websocket_receive(sock, stream)
        if response is None or response.get("id") != command_id:
            if on_event and response and "method" in response:
                on_event(response)
            continue
        if "error" in response:
            raise RuntimeError(f"Chrome DevTools {method}: {response['error']}")
        return response


def wait_for_devtools_port(active_port: Path, process: subprocess.Popen,
                          timeout_seconds: float = 15) -> int:
    """Wait for Chrome's port file to contain a complete, valid port number."""
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        if active_port.is_file():
            try:
                lines = active_port.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError):
                lines = []
            if lines:
                try:
                    port = int(lines[0])
                except ValueError:
                    port = 0
                if 0 < port < 65536:
                    return port
        if process.poll() is not None:
            break
        time.sleep(0.05)
    raise RuntimeError("Chrome did not publish a valid DevTools port")


def close_review_browser(sock: socket.socket, process: subprocess.Popen, command_id: int) -> None:
    """Let Chrome flush its profile before TemporaryDirectory removes it."""
    try:
        websocket_send(sock, 1, json.dumps({
            "id": command_id, "method": "Browser.close",
        }).encode("utf-8"))
        process.wait(timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        # The caller's finally block still terminates an unresponsive child.
        pass


def write_review_screenshot(output: Path, encoded: str, width: int, height: int) -> int:
    """Validate a browser screenshot in a sibling temp file, then publish it atomically."""
    data = base64.b64decode(encoded, validate=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=output.parent, prefix=f".{output.name}.",
            suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(data)
            temporary_path = Path(temporary.name)
        header = temporary_path.read_bytes()[:24]
        if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
            raise RuntimeError(f"Chrome output is not a valid PNG screenshot: {output}")
        image_width, image_height = struct.unpack(">II", header[16:24])
        if (image_width, image_height) != (width, height):
            raise RuntimeError(
                f"Screenshot is {image_width}x{image_height}, expected {width}x{height}: {output}"
            )
        os.replace(temporary_path, output)
        temporary_path = None
        return len(data)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def run_chrome_page(chrome: str, profile: Path, url: str,
                    stderr_path: Path,
                    post_test_expression: str | None = None,
                    timeout_seconds: float = 360,
                    post_test_report_key: str = "stereoTapeEcho",
                    drive_keyboard_waits: bool = False,
                    drive_touch_waits: bool = False,
                    file_input_steps: list[tuple[str, Path]] | None = None,
                    fake_media_devices: bool = True,
                    fake_audio_capture_path: Path | None = None,
                    audio_file_path: Path | None = None,
                    audio_file_selector: str = "#audio-file",
                    review_output: Path | None = None,
                    review_width: int = 1365,
                    review_height: int = 900,
                    review_mobile: bool = False,
                    review_selector: str = "",
                    review_prepare_expression: str = "",
                    review_before_capture_expression: str = "",
                    review_before_capture_text: str = "",
                    review_after_capture_text: str = "",
                    review_after_capture_expression: str = "",
                    review_tab_start_selector: str = "",
                    review_tab_count: int = 0,
                    review_focus_selector: str = "",
                    review_disclosure_selector: str = "",
                    review_key: str = "",
                    review_key_count: int = 0,
                    review_before_capture_keys: list[tuple[str, bool]] | None = None,
                    review_after_capture_keys: list[tuple[str, bool]] | None = None,
                    review_accessibility_selectors: list[str] | None = None,
                    review_accessibility_expectations: dict[str, dict[str, object]] | None = None) -> tuple[dict, str]:
    command = [
        chrome, "--headless=new", "--no-first-run", "--no-default-browser-check",
        "--no-sandbox", "--disable-dev-shm-usage", "--autoplay-policy=no-user-gesture-required",
        "--mute-audio",
        "--disable-features=AudioServiceOutOfProcess", "--remote-debugging-port=0",
        "--user-data-dir=" + str(profile),
        *([f"--window-size={review_width},{review_height}"] if review_output else []),
        "about:blank",
    ]
    if fake_media_devices:
        command.insert(-2, "--use-fake-device-for-media-stream")
        command.insert(-2, "--use-fake-ui-for-media-stream")
        if fake_audio_capture_path is not None:
            command.insert(
                -2,
                "--use-file-for-fake-audio-capture=" + str(fake_audio_capture_path),
            )
    print("+ " + " ".join(command), flush=True)
    with stderr_path.open("w", encoding="utf-8") as stderr_file:
        process = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.DEVNULL,
                                   stderr=stderr_file, text=True)
        try:
            active_port = profile / "DevToolsActivePort"
            port = wait_for_devtools_port(active_port, process)
            targets_url = f"http://127.0.0.1:{port}/json/list"
            with urllib.request.urlopen(targets_url, timeout=5) as response:
                targets = json.load(response)
            target = next((item for item in targets if item.get("type") == "page"), None)
            if target is None:
                raise RuntimeError("Chrome DevTools did not expose a page target")
            endpoint = urlsplit(target["webSocketDebuggerUrl"])
            sock = socket.create_connection((endpoint.hostname, endpoint.port), timeout=5)
            key = base64.b64encode(os.urandom(16)).decode("ascii")
            handshake = (
                f"GET {endpoint.path} HTTP/1.1\r\n"
                f"Host: {endpoint.hostname}:{endpoint.port}\r\n"
                "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
            )
            sock.sendall(handshake.encode("ascii"))
            stream = sock.makefile("rb")
            response_head = b""
            while not response_head.endswith(b"\r\n\r\n"):
                chunk = stream.read(1)
                if not chunk:
                    raise RuntimeError("Chrome DevTools WebSocket handshake failed")
                response_head += chunk
                if len(response_head) > 8192:
                    raise RuntimeError("Chrome DevTools WebSocket handshake was oversized")
            if b" 101 " not in response_head:
                raise RuntimeError(f"Chrome DevTools WebSocket rejected handshake: {response_head!r}")

            command_id = 1
            cdp_call(sock, stream, command_id, "Runtime.enable")
            command_id += 1
            cdp_call(sock, stream, command_id, "Page.enable")
            command_id += 1
            if review_output is not None:
                cdp_call(sock, stream, command_id,
                         "Emulation.setDeviceMetricsOverride", {
                             "width": review_width,
                             "height": review_height,
                             "deviceScaleFactor": 1,
                             "mobile": review_mobile,
                         })
                command_id += 1
            # A busy local renderer can take longer to navigate than to connect.
            previous_timeout = sock.gettimeout()
            sock.settimeout(min(15, timeout_seconds))
            try:
                cdp_call(sock, stream, command_id, "Page.navigate", {"url": url})
            finally:
                sock.settimeout(previous_timeout)
            command_id += 1
            file_input_steps = file_input_steps or []
            file_input_index = 0

            def select_file(path: Path, selector: str = "#nam-file") -> None:
                nonlocal command_id
                document = cdp_call(sock, stream, command_id, "DOM.getDocument")
                command_id += 1
                root_node_id = document.get("result", {}).get("root", {}).get("nodeId")
                if not root_node_id:
                    raise RuntimeError("Chrome DevTools did not expose the local file-input document.")
                query = cdp_call(sock, stream, command_id, "DOM.querySelector", {
                    "nodeId": root_node_id,
                    "selector": selector,
                })
                command_id += 1
                node_id = query.get("result", {}).get("nodeId")
                if not node_id:
                    raise RuntimeError(f"Chrome DevTools could not find file input {selector!r}.")
                cdp_call(sock, stream, command_id, "DOM.setFileInputFiles", {
                    "files": [str(path)],
                    "nodeId": node_id,
                })
                command_id += 1
                if selector != "#nam-file":
                    return
                state = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                    "expression": (
                        "(()=>{const input=document.querySelector('#nam-file');"
                        "const status=document.querySelector('#nam-status');"
                        "if(input?.files?.length && status?.textContent.startsWith('Waiting for the ')){"
                        "input.dispatchEvent(new Event('change',{bubbles:true}))}"
                        "const button=document.querySelector('#nam-inspect-button');"
                        "return JSON.stringify({files:input?.files?.length||0,value:input?.value||'',"
                        "buttonDisabled:button?.disabled??true,status:status?.textContent||''})})()"
                    ),
                    "returnByValue": True,
                })
                command_id += 1
                state_value = state.get("result", {}).get("result", {}).get("value", "")
                state_fields = json.loads(state_value) if state_value else {}
                if not state_fields.get("files"):
                    raise RuntimeError("Chrome DevTools did not select the local NAM test file.")
                if state_fields.get("buttonDisabled"):
                    raise RuntimeError("The NAM inspector did not enable its explicit inspect button.")
                click_state = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                    "expression": (
                        "(()=>{document.querySelector('#nam-inspect-button')?.click();"
                        "return document.querySelector('#nam-status')?.textContent||''})()"
                    ),
                    "returnByValue": True,
                })
                command_id += 1
                print("NAM test file selection: "
                      + str(click_state.get("result", {}).get("result", {}).get("value", "unavailable")),
                      flush=True)

            if file_input_steps:
                ready_deadline = time.monotonic() + 10
                while time.monotonic() < ready_deadline:
                    ready = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                        "expression": (
                            "Boolean(window.namInspectorTestHooks && "
                            "document.querySelector('#browser-test-result')?.dataset.status === "
                            + json.dumps(file_input_steps[0][0]) + ")"
                        ),
                        "returnByValue": True,
                    })
                    command_id += 1
                    if ready.get("result", {}).get("result", {}).get("value"):
                        break
                    time.sleep(0.05)
                else:
                    raise RuntimeError("The NAM browser test did not become ready for local file selection.")
                select_file(file_input_steps[0][1])
                file_input_index = 1
            expression = (
                "(()=>{const n=document.querySelector('#browser-test-result');"
                "const l=document.querySelector('#shuffling-looper-status');"
                "const s=document.querySelector('#shuffling-looper-one-switch-status');"
                "const b=document.querySelector('#shuffling-looper-one-switch');"
                "return JSON.stringify({status:n?.dataset.status,text:n?.textContent,title:document.title,"
                "shufflingLooper:l?.value||l?.textContent||'',oneSwitch:s?.value||s?.textContent||'',"
                "oneSwitchButton:b?.textContent||''})})()"
            )
            # The full suite performs many sequential, real-time Web Audio
            # captures. Focused effects can use a shorter deadline so a stalled
            # self-test reports its last visible step promptly.
            deadline = time.monotonic() + timeout_seconds
            result: dict = {}
            sent_keyboard_statuses: set[str] = set()
            sent_touch_statuses: set[str] = set()
            pending_preset_dialog_status: str | None = None

            def respond_to_pending_preset_confirm(event):
                nonlocal command_id, pending_preset_dialog_status
                if event.get("method") != "Page.javascriptDialogOpening":
                    return
                status = pending_preset_dialog_status
                event_parameters = event.get("params", {})
                expected_message = (
                    "Discard edits to this preset copy and open the incoming preset for review? "
                    "Audio stays unchanged until you choose Apply."
                )
                if (status not in {
                        "preset-open-cancel-enter", "preset-open-accept-enter",
                    } or event_parameters.get("type") != "confirm" or
                        event_parameters.get("message") != expected_message):
                    raise RuntimeError(
                        "Unexpected native JavaScript dialog opened during the preset test."
                    )
                reply_id = command_id + 1
                websocket_send(sock, 1, json.dumps({
                    "id": reply_id,
                    "method": "Page.handleJavaScriptDialog",
                    "params": {"accept": status == "preset-open-accept-enter"},
                }).encode("utf-8"))
                command_id = reply_id
                pending_preset_dialog_status = None

            while time.monotonic() < deadline:
                response = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                    "expression": expression,
                    "returnByValue": True,
                    "awaitPromise": True,
                }, on_event=(
                    respond_to_pending_preset_confirm
                    if pending_preset_dialog_status else None
                ))
                command_id += 1
                remote = response.get("result", {}).get("result", {})
                value = remote.get("value")
                if value:
                    result = json.loads(value)
                    keyboard = {
                        "waiting-export-summary-enter": ("Enter", "Enter", 13),
                        "waiting-export-format-tab": ("Tab", "Tab", 9),
                        "waiting-export-prepare-tab": ("Tab", "Tab", 9),
                        "waiting-export-prepare-enter": ("Enter", "Enter", 13),
                        "waiting-export-import-tab": ("Tab", "Tab", 9),
                        "waiting-export-preview-tab": ("Tab", "Tab", 9),
                        "waiting-export-review-tab": ("Tab", "Tab", 9),
                        "waiting-export-review-space": (" ", "Space", 32),
                        "waiting-export-stale-download-tab": ("Tab", "Tab", 9),
                        "waiting-export-stale-download-enter": ("Enter", "Enter", 13),
                        "waiting-export-recovery-format-tab": ("Tab", "Tab", 9),
                        "waiting-export-recovery-prepare-tab": ("Tab", "Tab", 9),
                        "waiting-export-recovery-prepare-enter": ("Enter", "Enter", 13),
                        "waiting-export-recovery-import-tab": ("Tab", "Tab", 9),
                        "waiting-export-recovery-preview-tab": ("Tab", "Tab", 9),
                        "waiting-export-recovery-review-tab": ("Tab", "Tab", 9),
                        "waiting-export-recovery-review-space": (" ", "Space", 32),
                        "waiting-export-download-tab": ("Tab", "Tab", 9),
                        "waiting-export-download-enter": ("Enter", "Enter", 13),
                        "waiting-share-summary-enter": ("Enter", "Enter", 13),
                        "waiting-share-format-tab": ("Tab", "Tab", 9),
                        "waiting-share-format-enter": ("Enter", "Enter", 13),
                        "waiting-share-preview-tab": ("Tab", "Tab", 9),
                        "waiting-share-import-tab": ("Tab", "Tab", 9),
                        "waiting-share-import-enter": ("Enter", "Enter", 13),
                        "waiting-share-apply-tab": ("Tab", "Tab", 9),
                        "waiting-share-apply-enter": ("Enter", "Enter", 13),
                        "preset-nav-enter": ("Enter", "Enter", 13),
                        "preset-save-name-select-all": ("a", "KeyA", 65),
                        "preset-save-button-tab": ("Tab", "Tab", 9),
                        "preset-save-enter": ("Enter", "Enter", 13),
                        "preset-open-button-tab": ("Tab", "Tab", 9),
                        "preset-open-cancel-enter": ("Enter", "Enter", 13),
                        "preset-open-accept-enter": ("Enter", "Enter", 13),
                        "preset-apply-enter": ("Enter", "Enter", 13),
                        "preset-delete-open-enter": ("Enter", "Enter", 13),
                        "preset-delete-cancel-escape": ("Escape", "Escape", 27),
                        "preset-delete-reopen-enter": ("Enter", "Enter", 13),
                        "preset-delete-confirm-tab": ("Tab", "Tab", 9),
                        "preset-delete-confirm-enter": ("Enter", "Enter", 13),
                        "preset-empty-save-button-tab": ("Tab", "Tab", 9),
                        "preset-empty-save-enter": ("Enter", "Enter", 13),
                        "rig-keyboard-browse-enter": ("Enter", "Enter", 13),
                        "rig-keyboard-back-tab": ("Tab", "Tab", 9),
                        "rig-keyboard-category-tab": ("Tab", "Tab", 9),
                        "rig-keyboard-drive-enter": ("Enter", "Enter", 13),
                        "rig-keyboard-search-tab": ("Tab", "Tab", 9),
                        "rig-keyboard-search-enter": ("Enter", "Enter", 13),
                        "rig-keyboard-enable-space": (" ", "Space", 32),
                        "rig-keyboard-back-shift-1": ("Tab", "Tab", 9),
                        "rig-keyboard-back-shift-2": ("Tab", "Tab", 9),
                        "rig-keyboard-back-shift-3": ("Tab", "Tab", 9),
                        "rig-keyboard-back-shift-4": ("Tab", "Tab", 9),
                        "rig-keyboard-back-shift-5": ("Tab", "Tab", 9),
                        "rig-keyboard-back-enter": ("Enter", "Enter", 13),
                        "rig-keyboard-active-nav-tab": ("Tab", "Tab", 9),
                        "rig-keyboard-scenes-tab": ("Tab", "Tab", 9),
                        "rig-keyboard-first-active-effect-tab": ("Tab", "Tab", 9),
                        "rig-keyboard-open-enter": ("Enter", "Enter", 13),
                        "rig-move-earlier-enter": ("Enter", "Enter", 13),
                        "rig-move-later-enter": ("Enter", "Enter", 13),
                        "rig-keyboard-summary-tab-away": ("Tab", "Tab", 9),
                        "rig-keyboard-summary-tab-back": ("Tab", "Tab", 9),
                        "rig-keyboard-summary-enter": ("Enter", "Enter", 13),
                        "rig-keyboard-summary-space": (" ", "Space", 32),
                        "rig-chain-first-tab-away": ("Tab", "Tab", 9),
                        "rig-chain-first-tab-back": ("Tab", "Tab", 9),
                        "rig-chain-first-enter": ("Enter", "Enter", 13),
                        "rig-chain-first-back-enter": ("Enter", "Enter", 13),
                        "rig-legacy-editor-tab-away": ("Tab", "Tab", 9),
                        "rig-legacy-editor-tab-back": ("Tab", "Tab", 9),
                        "rig-legacy-editor-open-enter": ("Enter", "Enter", 13),
                        "rig-legacy-bpm-tab": ("Tab", "Tab", 9),
                        "rig-legacy-bpm-tab-next": ("Tab", "Tab", 9),
                        "rig-legacy-bpm-shift-tab": ("Tab", "Tab", 9),
                        "rig-legacy-gate-tab": ("Tab", "Tab", 9),
                        "rig-legacy-gate-tab-next": ("Tab", "Tab", 9),
                        "rig-legacy-gate-shift-tab": ("Tab", "Tab", 9),
                        "rig-legacy-pedal-tab": ("Tab", "Tab", 9),
                        "rig-legacy-pedal-tab-next": ("Tab", "Tab", 9),
                        "rig-legacy-pedal-shift-tab": ("Tab", "Tab", 9),
                        "rig-legacy-optical-tab": ("Tab", "Tab", 9),
                        "rig-legacy-optical-tab-next": ("Tab", "Tab", 9),
                        "rig-legacy-optical-shift-tab": ("Tab", "Tab", 9),
                        "rig-legacy-swell-tab": ("Tab", "Tab", 9),
                        "rig-legacy-swell-tab-next": ("Tab", "Tab", 9),
                        "rig-legacy-swell-shift-tab": ("Tab", "Tab", 9),
                        "rig-legacy-boost-tab": ("Tab", "Tab", 9),
                        "rig-legacy-boost-tab-next": ("Tab", "Tab", 9),
                        "rig-legacy-boost-shift-tab": ("Tab", "Tab", 9),
                        "rig-legacy-note-tab-next": ("Tab", "Tab", 9),
                        "rig-legacy-note-shift-tab": ("Tab", "Tab", 9),
                        **{
                            f"rig-legacy-treble-{name}-{suffix}": ("Tab", "Tab", 9)
                            for name in ("cutoff", "boost", "level", "mix", "smoothing")
                            for suffix in ("field-tab", "commit-tab", "shift-tab")
                        },
                        **{
                            f"rig-legacy-vibrato-{name}-{suffix}": ("Tab", "Tab", 9)
                            for name in ("rate", "depth", "mix")
                            for suffix in ("field-tab", "commit-tab", "shift-tab")
                        },
                        **{
                            f"rig-legacy-notch-{name}-{suffix}": ("Tab", "Tab", 9)
                            for name in ("frequency", "q", "mix")
                            for suffix in ("field-tab", "commit-tab", "shift-tab")
                        },
                        **{
                            f"rig-legacy-formant-{name}-{suffix}": ("Tab", "Tab", 9)
                            for name in ("q", "mix", "level", "balance")
                            for suffix in ("field-tab", "commit-tab", "shift-tab")
                        },
                        "rig-legacy-formant-output-enter": ("Enter", "Enter", 13),
                        **{
                            f"rig-legacy-harmonic-{name}-{suffix}": ("Tab", "Tab", 9)
                            for name in ("root", "decay", "brightness", "mix")
                            for suffix in ("field-tab", "commit-tab", "shift-tab")
                        },
                        **{
                            f"rig-legacy-crusher-{name}-{suffix}": ("Tab", "Tab", 9)
                            for name in ("bit-depth", "sample-rate-divisor", "mix")
                            for suffix in ("field-tab", "commit-tab", "shift-tab")
                        },
                        **{
                            f"rig-legacy-mbc-{name}-{suffix}": ("Tab", "Tab", 9)
                            for name in ("crossover", "low-threshold", "mid-ratio", "high-attack", "output-mix")
                            for suffix in ("field-tab", "commit-tab", "shift-tab")
                        },
                        **{
                            f"rig-legacy-mbc-{page}-page-enter": ("Enter", "Enter", 13)
                            for page in ("low", "mid", "high", "output")
                        },
                        "practice-loop-play-enter": ("Enter", "Enter", 13),
                        "practice-loop-mark-a-enter": ("Enter", "Enter", 13),
                        "practice-loop-mark-b-tab": ("Tab", "Tab", 9),
                        "practice-loop-mark-b-enter": ("Enter", "Enter", 13),
                        "practice-loop-stop-enter": ("Enter", "Enter", 13),
                        "practice-loop-toggle-enter": ("Enter", "Enter", 13),
                        "practice-loop-loop-play-enter": ("Enter", "Enter", 13),
                        "practice-loop-stop-resumed-enter": ("Enter", "Enter", 13),
                        "practice-loop-resume-enter": ("Enter", "Enter", 13),
                        "practice-loop-stop-final-enter": ("Enter", "Enter", 13),
                        "rig-change-open-enter": ("Enter", "Enter", 13),
                        "rig-change-search-tab": ("Tab", "Tab", 9),
                        "rig-change-target-down": ("ArrowDown", "ArrowDown", 40),
                        "rig-change-preview-tab": ("Tab", "Tab", 9),
                        "rig-change-preview-enter": ("Enter", "Enter", 13),
                        "rig-change-cancel-tab": ("Tab", "Tab", 9),
                        "rig-change-cancel-enter": ("Enter", "Enter", 13),
                        "rig-change-final-tab": ("Tab", "Tab", 9),
                        "rig-add-search-tab": ("Tab", "Tab", 9),
                        "rig-add-target-down": ("ArrowDown", "ArrowDown", 40),
                        "rig-add-preview-tab": ("Tab", "Tab", 9),
                        "rig-add-preview-enter": ("Enter", "Enter", 13),
                        "rig-add-keep-enter": ("Enter", "Enter", 13),
                        "rig-add-edit-next-enter": ("Enter", "Enter", 13),
                        "rig-add-open-enter": ("Enter", "Enter", 13),
                        "rig-add-source-shift-tab": ("Tab", "Tab", 9),
                        "rig-add-source-home": ("Home", "Home", 36),
                        "rig-add-source-tab": ("Tab", "Tab", 9),
                        "rig-legacy-editor-back-enter": ("Enter", "Enter", 13),
                        "rig-keyboard-cutoff-right": ("ArrowRight", "ArrowRight", 39),
                        "rig-keyboard-bypass-tab": ("Tab", "Tab", 9),
                        "rig-keyboard-bypass-enter": ("Enter", "Enter", 13),
                        "rig-keyboard-resume-tab-1": ("Tab", "Tab", 9),
                        "rig-keyboard-resume-tab-2": ("Tab", "Tab", 9),
                        "rig-keyboard-resume-enter": ("Enter", "Enter", 13),
                        "scene-keyboard-open-enter": ("Enter", "Enter", 13),
                        "scene-keyboard-clean-tab": ("Tab", "Tab", 9),
                        "scene-keyboard-clean-enter": ("Enter", "Enter", 13),
                        "scene-keyboard-lead-tab": ("Tab", "Tab", 9),
                        "scene-keyboard-lead-enter": ("Enter", "Enter", 13),
                        "scene-keyboard-stop-tab": ("Tab", "Tab", 9),
                        "scene-keyboard-panic-tab": ("Tab", "Tab", 9),
                        "scene-keyboard-panic-enter": ("Enter", "Enter", 13),
                        "scene-keyboard-release-enter": ("Enter", "Enter", 13),
                        "scene-keyboard-stop-shift-tab": ("Tab", "Tab", 9),
                        "scene-keyboard-stop-enter": ("Enter", "Enter", 13),
                        "scene-keyboard-escape": ("Escape", "Escape", 27),
                        "scene-keyboard-reopen-enter": ("Enter", "Enter", 13),
                        "scene-assignment-open-enter": ("Enter", "Enter", 13),
                        "scene-assignment-first-tab": ("Tab", "Tab", 9),
                        "scene-assignment-save-down": ("ArrowDown", "ArrowDown", 40),
                        "scene-assignment-failed-down": ("ArrowDown", "ArrowDown", 40),
                        "scene-assignment-reset-enter": ("Enter", "Enter", 13),
                        "scene-library-open-enter": ("Enter", "Enter", 13),
                        "scene-library-slot-tab": ("Tab", "Tab", 9),
                        "scene-library-name-tab": ("Tab", "Tab", 9),
                        "scene-library-save-tab": ("Tab", "Tab", 9),
                        "scene-library-load-tab": ("Tab", "Tab", 9),
                        "scene-library-export-tab": ("Tab", "Tab", 9),
                        "scene-library-export-enter": ("Enter", "Enter", 13),
                        "scene-library-import-tab": ("Tab", "Tab", 9),
                        "scene-library-import-enter": ("Enter", "Enter", 13),
                        "scene-library-cancel-enter": ("Enter", "Enter", 13),
                        "scene-library-restore-reopen-enter": ("Enter", "Enter", 13),
                        "scene-library-restore-tab": ("Tab", "Tab", 9),
                        "scene-library-restore-enter": ("Enter", "Enter", 13),
                        "scene-save-open-enter": ("Enter", "Enter", 13),
                        "scene-save-slot-tab": ("Tab", "Tab", 9),
                        "scene-save-name-tab": ("Tab", "Tab", 9),
                        "scene-save-name-select-all": ("a", "KeyA", 65),
                        "scene-save-button-tab": ("Tab", "Tab", 9),
                        "scene-save-enter": ("Enter", "Enter", 13),
                        "scene-load-tab": ("Tab", "Tab", 9),
                        "scene-load-enter": ("Enter", "Enter", 13),
                        "scene-save-source-switch-enter": ("Enter", "Enter", 13),
                        "scene-overwrite-open-enter": ("Enter", "Enter", 13),
                        "scene-overwrite-slot-tab": ("Tab", "Tab", 9),
                        "scene-overwrite-slot-up": ("ArrowUp", "ArrowUp", 38),
                        "scene-overwrite-name-tab": ("Tab", "Tab", 9),
                        "scene-overwrite-name-select-all": ("a", "KeyA", 65),
                        "scene-overwrite-save-tab": ("Tab", "Tab", 9),
                        "scene-overwrite-confirm-cancel-enter": ("Enter", "Enter", 13),
                        "scene-overwrite-confirm-accept-enter": ("Enter", "Enter", 13),
                        "ui14f41-play-enter": ("Enter", "Enter", 13),
                        "ui14f41-rig-enter": ("Enter", "Enter", 13),
                        "ui14f41-presets-enter": ("Enter", "Enter", 13),
                        "ui14f41-scenes-enter": ("Enter", "Enter", 13),
                        "ui14f41-perform-open-enter": ("Enter", "Enter", 13),
                        "ui14f41-perform-close-enter": ("Enter", "Enter", 13),
                        "ui14f41-source-return-enter": ("Enter", "Enter", 13),
                        "ui14f42-play-enter": ("Enter", "Enter", 13),
                        "ui14f42-loop-nav-enter": ("Enter", "Enter", 13),
                        "ui14f43-play-enter": ("Enter", "Enter", 13),
                        "ui14f43-nav-tab-1": ("Tab", "Tab", 9),
                        "ui14f43-nav-tab-2": ("Tab", "Tab", 9),
                        "ui14f43-nav-tab-3": ("Tab", "Tab", 9),
                        "ui14f43-nav-tab-4": ("Tab", "Tab", 9),
                        "ui14f43-loop-nav-enter": ("Enter", "Enter", 13),
                        "ui14f58-nav-tab-1": ("Tab", "Tab", 9),
                        "ui14f58-nav-tab-2": ("Tab", "Tab", 9),
                        "ui14f58-nav-tab-3": ("Tab", "Tab", 9),
                        "ui14f58-nav-tab-4": ("Tab", "Tab", 9),
                        "ui14f58-play-enter": ("Enter", "Enter", 13),
                        "ui14f58-rig-enter": ("Enter", "Enter", 13),
                        "ui14f58-presets-enter": ("Enter", "Enter", 13),
                        "ui14f58-scenes-enter": ("Enter", "Enter", 13),
                        "ui14f58-perform-open-enter": ("Enter", "Enter", 13),
                        "ui14f58-perform-close-enter": ("Enter", "Enter", 13),
                        "ui14f58-source-return-enter": ("Enter", "Enter", 13),
                        "waiting-for-tab": ("Tab", "Tab", 9),
                        "waiting-for-escape": ("Escape", "Escape", 27),
                        "rig-home": ("Home", "Home", 36),
                        "rig-end": ("End", "End", 35),
                        "rig-up": ("ArrowUp", "ArrowUp", 38),
                        "rig-down": ("ArrowDown", "ArrowDown", 40),
                        "rig-left": ("ArrowLeft", "ArrowLeft", 37),
                        "rig-right": ("ArrowRight", "ArrowRight", 39),
                        "rig-open": ("Enter", "Enter", 13),
                        "rig-save-blocked": ("Enter", "Enter", 13),
                        "rig-save-empty": ("Enter", "Enter", 13),
                        "rig-save-valid": ("Enter", "Enter", 13),
                        **{
                            f"rig-move-earlier-tab-{step}": ("Tab", "Tab", 9)
                            for step in range(1, 13)
                        },
                        **{
                            f"rig-move-later-tab-{step}": ("Tab", "Tab", 9)
                            for step in range(1, 13)
                        },
                    }
                    status = result.get("status")
                    if (drive_touch_waits and status in {
                            "ui14f53-touch-block", "ui14f53-touch-open-add",
                            "ui14f53-touch-source", "ui14f53-touch-search",
                            "ui14f53-search-text", "ui14f53-touch-target",
                            "ui14f53-touch-preview", "ui14f53-touch-keep",
                            "ui14f53-touch-edit-next", "ui14f54-rate-drag",
                            "ui14f55-touch-bypass", "ui14f55-touch-enable",
                    } and status not in sent_touch_statuses):
                        command_id = drive_ui14f53_touch(sock, stream, command_id, status)
                        sent_touch_statuses.add(status)
                    if (("selftest=rig-scene-order&" in url and status == "reload-scene") or
                            ("selftest=rig-recovery&" in url and status in {"reload-draft", "reload-discard"})):
                        suffix = "&reload=discard" if status == "reload-discard" else "&reload=1"
                        cdp_call(sock, stream, command_id, "Page.navigate", {"url": url + suffix})
                        command_id += 1
                        continue
                    if "selftest=rig-drag&" in url and status in {
                        "drag-blocked", "drag-cancel", "drag-mouse", "drag-touch", "drag-edge",
                    }:
                        command_id = drive_rig_drag(sock, stream, command_id, status)
                    if (file_input_index < len(file_input_steps) and
                            status == file_input_steps[file_input_index][0]):
                        select_file(file_input_steps[file_input_index][1])
                        file_input_index += 1
                    if (drive_keyboard_waits and status == "rig-keyboard-search-text" and
                            status not in sent_keyboard_statuses):
                        cdp_call(sock, stream, command_id, "Input.insertText", {
                            "text": "treble booster",
                        })
                        command_id += 1
                        sent_keyboard_statuses.add(status)
                    if (drive_keyboard_waits and status in {
                            "rig-change-search-type", "rig-add-search-type",
                    } and status not in sent_keyboard_statuses):
                        cdp_call(sock, stream, command_id, "Input.insertText", {
                            "text": "vibrato" if status == "rig-add-search-type" else "transparent overdrive",
                        })
                        command_id += 1
                        sent_keyboard_statuses.add(status)
                    if (drive_keyboard_waits and status in {
                            "scene-save-name-type", "scene-overwrite-name-type",
                            "preset-save-name-type", "preset-empty-save-name-type",
                    } and status not in sent_keyboard_statuses):
                        cdp_call(sock, stream, command_id, "Input.insertText", {
                            "text": (
                                "Practice" if status == "scene-save-name-type" else
                                "Replacement" if status == "scene-overwrite-name-type" else
                                "After Delete" if status == "preset-empty-save-name-type" else
                                "Practice Lead"
                            ),
                        })
                        command_id += 1
                        sent_keyboard_statuses.add(status)
                    treble_numeric_values = {
                        "rig-legacy-treble-cutoff-type": "550",
                        "rig-legacy-treble-boost-type": "6.5",
                        "rig-legacy-treble-level-type": "-3.5",
                        "rig-legacy-treble-mix-type": "75",
                        "rig-legacy-treble-smoothing-type": "12",
                    }
                    vibrato_numeric_values = {
                        "rig-legacy-vibrato-rate-type": "6.2",
                        "rig-legacy-vibrato-depth-type": "0.42",
                        "rig-legacy-vibrato-mix-type": "65",
                    }
                    notch_numeric_values = {
                        "rig-legacy-notch-frequency-type": "713",
                        "rig-legacy-notch-q-type": "6.25",
                        "rig-legacy-notch-mix-type": "72",
                    }
                    formant_numeric_values = {
                        "rig-legacy-formant-q-type": "5.5",
                        "rig-legacy-formant-mix-type": "78",
                        "rig-legacy-formant-level-type": "-2",
                        "rig-legacy-formant-balance-type": "-25",
                    }
                    harmonic_numeric_values = {
                        "rig-legacy-harmonic-root-type": "392",
                        "rig-legacy-harmonic-decay-type": "2.75",
                        "rig-legacy-harmonic-brightness-type": "42",
                        "rig-legacy-harmonic-mix-type": "68",
                    }
                    crusher_numeric_values = {
                        "rig-legacy-crusher-bit-depth-type": "11",
                        "rig-legacy-crusher-sample-rate-divisor-type": "7",
                        "rig-legacy-crusher-mix-type": "63",
                    }
                    mbc_numeric_values = {
                        "rig-legacy-mbc-crossover-type": "315",
                        "rig-legacy-mbc-low-threshold-type": "-27.5",
                        "rig-legacy-mbc-mid-ratio-type": "3.5",
                        "rig-legacy-mbc-high-attack-type": "15.5",
                        "rig-legacy-mbc-output-mix-type": "63",
                    }
                    numeric_keyboard_values = (
                        treble_numeric_values | vibrato_numeric_values | notch_numeric_values |
                        formant_numeric_values | harmonic_numeric_values | crusher_numeric_values |
                        mbc_numeric_values
                    )
                    if (drive_keyboard_waits and status in numeric_keyboard_values and
                            status not in sent_keyboard_statuses):
                        for event_type in ("keyDown", "keyUp"):
                            cdp_call(sock, stream, command_id, "Input.dispatchKeyEvent", {
                                "type": event_type,
                                "key": "a",
                                "code": "KeyA",
                                "windowsVirtualKeyCode": 65,
                                "nativeVirtualKeyCode": 65,
                                "modifiers": 2,
                            })
                            command_id += 1
                        cdp_call(sock, stream, command_id, "Input.insertText", {
                            "text": numeric_keyboard_values[status],
                        })
                        command_id += 1
                        sent_keyboard_statuses.add(status)
                    if (drive_keyboard_waits and status in {
                            "rig-legacy-bpm-type", "rig-legacy-gate-type", "rig-legacy-pedal-type",
                            "rig-legacy-optical-type", "rig-legacy-swell-type", "rig-legacy-boost-type",
                            "rig-legacy-note-type",
                    } and status not in sent_keyboard_statuses):
                        for event_type in ("keyDown", "keyUp"):
                            cdp_call(sock, stream, command_id, "Input.dispatchKeyEvent", {
                                "type": event_type,
                                "key": "a",
                                "code": "KeyA",
                                "windowsVirtualKeyCode": 65,
                                "nativeVirtualKeyCode": 65,
                                "modifiers": 2,
                            })
                            command_id += 1
                        cdp_call(sock, stream, command_id, "Input.insertText", {
                            "text": ("135" if status == "rig-legacy-bpm-type" else
                                     "-74" if status == "rig-legacy-gate-type" else
                                     "37" if status == "rig-legacy-pedal-type" else
                                     "-21.5" if status == "rig-legacy-optical-type" else
                                     "325" if status == "rig-legacy-swell-type" else
                                     "5.5" if status == "rig-legacy-boost-type" else "10"),
                        })
                        command_id += 1
                        sent_keyboard_statuses.add(status)
                    keyboard_steps = 0
                    if status == "rig-keyboard-drive-down":
                        keyboard_steps = 6
                        key, code, virtual_key = "ArrowDown", "ArrowDown", 40
                    elif status == "scene-assignment-reset-tab":
                        keyboard_steps = 8
                        key, code, virtual_key = "Tab", "Tab", 9
                    elif status == "scene-save-empty-slot-down":
                        keyboard_steps = 2
                        key, code, virtual_key = "ArrowDown", "ArrowDown", 40
                    elif status == "scene-save-editor-summary-tab":
                        keyboard_steps = 4
                        key, code, virtual_key = "Tab", "Tab", 9
                    elif status == "rig-legacy-note-tab-six":
                        keyboard_steps = 6
                        key, code, virtual_key = "Tab", "Tab", 9
                    elif (isinstance(status, str) and
                          status.startswith("rig-keyboard-target-") and
                          status.removeprefix("rig-keyboard-target-").isdecimal()):
                        keyboard_steps = int(status.removeprefix("rig-keyboard-target-"))
                        key, code, virtual_key = "ArrowRight", "ArrowRight", 39
                    if (drive_keyboard_waits and status in keyboard and
                            status not in sent_keyboard_statuses):
                        key, code, virtual_key = keyboard[status]
                        keyboard_steps = 1
                    if (drive_keyboard_waits and keyboard_steps and
                            status not in sent_keyboard_statuses):
                        shifted = status in {
                            "rig-keyboard-back-shift-1",
                            "rig-keyboard-back-shift-2",
                            "rig-keyboard-back-shift-3",
                            "rig-keyboard-back-shift-4",
                            "rig-keyboard-back-shift-5",
                            "rig-keyboard-summary-tab-back",
                            "rig-chain-first-tab-back",
                            "rig-legacy-editor-tab-back",
                            "rig-legacy-bpm-shift-tab",
                            "rig-legacy-gate-shift-tab",
                            "rig-legacy-pedal-shift-tab",
                            "rig-legacy-optical-shift-tab",
                            "rig-legacy-swell-shift-tab",
                            "rig-legacy-boost-shift-tab",
                            "rig-legacy-note-shift-tab",
                            "scene-keyboard-stop-shift-tab",
                            "rig-add-source-shift-tab",
                        } or (isinstance(status, str) and status.startswith("rig-legacy-treble-") and
                              status.endswith("-shift-tab")) or (isinstance(status, str) and
                              status.startswith("rig-legacy-vibrato-") and status.endswith("-shift-tab")) or (
                                  isinstance(status, str) and status.startswith("rig-legacy-notch-") and
                                  status.endswith("-shift-tab")) or (
                                  isinstance(status, str) and status.startswith("rig-legacy-formant-") and
                                  status.endswith("-shift-tab")) or (
                                  isinstance(status, str) and status.startswith("rig-legacy-harmonic-") and
                                  status.endswith("-shift-tab")) or (
                                  isinstance(status, str) and status.startswith("rig-legacy-crusher-") and
                                  status.endswith("-shift-tab")) or (
                                  isinstance(status, str) and status.startswith("rig-legacy-mbc-") and
                                  status.endswith("-shift-tab"))
                        control = status in {
                            "scene-save-name-select-all",
                            "scene-overwrite-name-select-all",
                            "preset-save-name-select-all",
                        }
                        for _ in range(keyboard_steps):
                            for event_type in ("keyDown", "keyUp"):
                                parameters = {
                                    "type": event_type,
                                    "key": key,
                                    "code": code,
                                    "text": "\r" if key == "Enter" and event_type == "keyDown" else "",
                                    "windowsVirtualKeyCode": virtual_key,
                                    "nativeVirtualKeyCode": virtual_key,
                                }
                                if shifted:
                                    parameters["modifiers"] = 8
                                elif control:
                                    parameters["modifiers"] = 2
                                scene_dialog_status = status in {
                                    "scene-overwrite-confirm-cancel-enter",
                                    "scene-overwrite-confirm-accept-enter",
                                }
                                preset_dialog_status = status in {
                                    "preset-open-cancel-enter",
                                    "preset-open-accept-enter",
                                }
                                if preset_dialog_status and event_type == "keyDown":
                                    pending_preset_dialog_status = status
                                dialog_opened = {"value": False}

                                def respond_to_scene_confirm(event):
                                    nonlocal command_id
                                    if event.get("method") != "Page.javascriptDialogOpening":
                                        return
                                    event_parameters = event.get("params", {})
                                    expected_message = (
                                        "Replace the saved scene in this slot with the current rig?\n2 · Lead"
                                    )
                                    if (not scene_dialog_status or
                                            event_parameters.get("type") != "confirm" or
                                            event_parameters.get("message") != expected_message):
                                        raise RuntimeError(
                                            "Unexpected native JavaScript dialog opened during the scene test."
                                        )
                                    dialog_opened["value"] = True
                                    reply_id = command_id + 1
                                    websocket_send(sock, 1, json.dumps({
                                        "id": reply_id,
                                        "method": "Page.handleJavaScriptDialog",
                                        "params": {
                                            "accept": status == "scene-overwrite-confirm-accept-enter",
                                        },
                                    }).encode("utf-8"))
                                    command_id = reply_id

                                if preset_dialog_status:
                                    event_handler = respond_to_pending_preset_confirm
                                elif scene_dialog_status:
                                    event_handler = respond_to_scene_confirm
                                else:
                                    event_handler = None
                                cdp_call(
                                    sock, stream, command_id, "Input.dispatchKeyEvent", parameters,
                                    on_event=event_handler,
                                )
                                command_id += 1
                                if (scene_dialog_status and
                                        event_type == "keyDown" and not dialog_opened["value"]):
                                    raise RuntimeError(
                                        "The browser did not open its native scene overwrite confirmation dialog."
                                    )
                        sent_keyboard_statuses.add(status)
                    if result.get("status") in ("passed", "failed"):
                        break
                time.sleep(0.15)
            if result.get("status") not in ("passed", "failed"):
                response = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                    "expression": (
                        "(()=>Promise.race([import('/web/app.js').then(()=>\"app module resolved\")"
                        ".catch(error=>error?.stack||String(error)),"
                        "new Promise(resolve=>setTimeout(()=>resolve('app module diagnostic timed out'),3000))]))()"
                    ),
                    "returnByValue": True,
                    "awaitPromise": True,
                })
                remote = response.get("result", {}).get("result", {})
                diagnostic = remote.get("value")
                if diagnostic:
                    result = {
                        **result,
                        "text": f"{result.get('text') or 'Browser test did not start'}; "
                        f"app module diagnostic: {diagnostic}; "
                        f"live controls: {json.dumps({key: result.get(key) for key in ('shufflingLooper', 'oneSwitch', 'oneSwitchButton')})}",
                    }
            if audio_file_path is not None:
                select_file(audio_file_path, audio_file_selector)
                cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                    "expression": (
                        "document.querySelector(" + json.dumps(audio_file_selector) +
                        ")?.dispatchEvent(new Event('change',{bubbles:true}))"
                    ),
                    "returnByValue": True,
                })
                command_id += 1
                ready_deadline = time.monotonic() + 15
                audio_ready_state = {}
                while time.monotonic() < ready_deadline:
                    ready = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                        "expression": (
                            "(()=>{const input=document.querySelector(" + json.dumps(audio_file_selector) +
                            ");const play=document.querySelector('#play-button');"
                            "const status=document.querySelector('#audio-status');"
                            "return {files:input?.files?.length||0,name:input?.files?.[0]?.name||'',"
                            "playDisabled:play?.disabled,status:status?.textContent||'',state:status?.dataset.state||''}})()"
                        ),
                        "returnByValue": True,
                    })
                    command_id += 1
                    audio_ready_state = ready.get("result", {}).get("result", {}).get("value", {})
                    if (audio_ready_state.get("files", 0) and
                            not audio_ready_state.get("playDisabled", True) and
                            audio_ready_state.get("state") == "ready"):
                        break
                    time.sleep(0.05)
                else:
                    raise RuntimeError(
                        "Chrome did not decode and enable the selected local audio file: "
                        + json.dumps(audio_ready_state)
                    )
            if result.get("status") in ("passed", "failed") and post_test_expression:
                response = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                    "expression": post_test_expression,
                    "returnByValue": True,
                    "awaitPromise": True,
                    "userGesture": True,
                })
                remote = response.get("result", {}).get("result", {})
                value = remote.get("value")
                if response.get("result", {}).get("exceptionDetails"):
                    raise RuntimeError(
                        "Stereo Tape Echo browser verification failed: "
                        + json.dumps(response["result"]["exceptionDetails"])
                    )
                if not value:
                    raise RuntimeError("Stereo Tape Echo browser verification returned no result")
                post_test_report = json.loads(value)
                result[post_test_report_key] = post_test_report
                if (result.get("status") == "passed" and
                        not post_test_report.get("passed")):
                    raise RuntimeError(
                        "Post-test browser verification failed: "
                        + json.dumps(post_test_report)
                    )
            if review_output is not None and result.get("status") == "passed":
                review_screenshot = None
                if review_prepare_expression:
                    prepared = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                        "expression": review_prepare_expression,
                        "returnByValue": True,
                        "awaitPromise": True,
                        "userGesture": True,
                    })
                    command_id += 1
                    remote = prepared.get("result", {}).get("result", {})
                    prepared_value = remote.get("value")
                    prepared_ok = bool(prepared_value)
                    if (isinstance(prepared_value, dict) and
                            prepared_value.get("review_assertion") is True):
                        prepared_ok = (
                            prepared_value.get("passed") is True
                        )
                    if (prepared.get("result", {}).get("exceptionDetails") or
                            not prepared_ok):
                        raise RuntimeError(
                            "UI review preparation did not reach its expected state: " +
                            json.dumps({
                                "value": prepared_value,
                                "exception": prepared.get("result", {}).get("exceptionDetails"),
                            })
                        )
                if review_selector:
                    scrolled = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                        "expression": (
                            "(()=>{const target=document.querySelector(" +
                            json.dumps(review_selector) +
                            ");if(!target)return false;"
                            "if(target.matches('input[type=\"number\"]')){"
                            "target.scrollIntoView({block:'center'});return true;}"
                            "const root=document.documentElement;"
                            "const previousScrollBehavior=root.style.scrollBehavior;"
                            "root.style.scrollBehavior='auto';"
                            "target.scrollIntoView({block:'start'});"
                            "const nav=document.querySelector('.workspace-nav');"
                            "window.scrollBy(0,-Math.ceil((nav?.getBoundingClientRect().height||0)+64));"
                            "root.style.scrollBehavior=previousScrollBehavior;"
                            "return true})()"
                        ),
                        "returnByValue": True,
                    })
                    command_id += 1
                    if not scrolled.get("result", {}).get("result", {}).get("value"):
                        raise RuntimeError(
                            f"UI review selector did not match the tested page: {review_selector}"
                        )
                    cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                        "expression": "new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))",
                        "returnByValue": True,
                        "awaitPromise": True,
                    })
                    command_id += 1
                if review_tab_count:
                    if (review_tab_count < 0 or not review_tab_start_selector or
                            not review_focus_selector):
                        raise RuntimeError("Keyboard review requires a start, positive Tab count, and expected focus target.")
                    focused = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                        "expression": (
                            "(()=>{const target=document.querySelector(" +
                            json.dumps(review_tab_start_selector) +
                            ");if(!target||target.disabled||target.tabIndex<0)return false;"
                            "target.focus();return document.activeElement===target})()"
                        ),
                        "returnByValue": True,
                    })
                    command_id += 1
                    if not focused.get("result", {}).get("result", {}).get("value"):
                        raise RuntimeError(
                            "UI review keyboard start control is missing, disabled, or not focusable: " +
                            review_tab_start_selector
                        )
                    for _ in range(review_tab_count):
                        for event_type in ("keyDown", "keyUp"):
                            cdp_call(sock, stream, command_id, "Input.dispatchKeyEvent", {
                                "type": event_type,
                                "key": "Tab",
                                "code": "Tab",
                                "windowsVirtualKeyCode": 9,
                                "nativeVirtualKeyCode": 9,
                            })
                            command_id += 1
                    focused = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                        "expression": (
                            "(()=>{const target=document.querySelector(" +
                            json.dumps(review_focus_selector) +
                            ");const active=document.activeElement;return {passed:Boolean(target&&active===target&&"
                            "target.matches(':focus-visible')),activeTag:active?.tagName,activeId:active?.id||'',"
                            "activeAria:active?.getAttribute('aria-controls')||'',activeText:active?.textContent?.trim()||'',"
                            "focusVisible:Boolean(active?.matches(':focus-visible'))}})()"
                        ),
                        "returnByValue": True,
                    })
                    command_id += 1
                    focus_state = focused.get("result", {}).get("result", {}).get("value")
                    if (not focus_state or isinstance(focus_state, dict) and
                            not focus_state.get("passed")):
                        raise RuntimeError(
                            "UI review Tab sequence did not leave visible keyboard focus on: " +
                            review_focus_selector + "; observed " + json.dumps(focus_state)
                        )
                if review_key_count:
                    key_codes = {"ArrowLeft": 37, "ArrowUp": 38, "ArrowRight": 39, "ArrowDown": 40, "Enter": 13}
                    if review_key not in key_codes or review_key_count < 0:
                        raise RuntimeError("UI review keyboard action requires a supported key and non-negative count.")
                    for _ in range(review_key_count):
                        event_types = ("keyDown", "char", "keyUp") if review_key == "Enter" else ("keyDown", "keyUp")
                        for event_type in event_types:
                            cdp_call(sock, stream, command_id, "Input.dispatchKeyEvent", {
                                "type": event_type,
                                "key": review_key,
                                "code": review_key,
                                "windowsVirtualKeyCode": key_codes[review_key],
                                "nativeVirtualKeyCode": key_codes[review_key],
                                **({"text": "\r", "unmodifiedText": "\r"}
                                   if event_type == "char" else {}),
                            })
                            command_id += 1
                if review_before_capture_text:
                    for event_type in ("keyDown", "keyUp"):
                        cdp_call(sock, stream, command_id, "Input.dispatchKeyEvent", {
                            "type": event_type,
                            "key": "a",
                            "code": "KeyA",
                            "windowsVirtualKeyCode": 65,
                            "nativeVirtualKeyCode": 65,
                            "modifiers": 2,
                        })
                        command_id += 1
                    cdp_call(sock, stream, command_id, "Input.insertText", {
                        "text": review_before_capture_text,
                    })
                    command_id += 1
                if review_before_capture_keys:
                    key_codes = {
                        "Tab": 9, "Enter": 13, "ArrowLeft": 37, "ArrowRight": 39,
                        "ArrowUp": 38, "ArrowDown": 40, "Space": 32,
                    }
                    for key, shift in review_before_capture_keys:
                        if key not in key_codes:
                            raise RuntimeError("UI review pre-capture uses an unsupported browser key: " + key)
                        event_types = ("keyDown", "char", "keyUp") if key == "Enter" else ("keyDown", "keyUp")
                        event_key = " " if key == "Space" else key
                        for event_type in event_types:
                            cdp_call(sock, stream, command_id, "Input.dispatchKeyEvent", {
                                "type": event_type,
                                "key": event_key,
                                "code": key,
                                "modifiers": 8 if shift else 0,
                                "windowsVirtualKeyCode": key_codes[key],
                                "nativeVirtualKeyCode": key_codes[key],
                                **({"text": "\r", "unmodifiedText": "\r"}
                                   if event_type == "char" else {}),
                            })
                            command_id += 1
                        if os.environ.get("UI14F115_ENVELOPE_WAH_PAGES_REVIEW") == "1":
                            cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                                "expression": (
                                    "new Promise(resolve => requestAnimationFrame(resolve))"
                                ),
                                "returnByValue": True,
                                "awaitPromise": True,
                            })
                            command_id += 1
                if review_before_capture_expression:
                    prepared = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                        "expression": review_before_capture_expression,
                        "returnByValue": True,
                        "awaitPromise": True,
                        "userGesture": True,
                    })
                    command_id += 1
                    remote = prepared.get("result", {}).get("result", {})
                    prepared_value = remote.get("value")
                    if (prepared.get("result", {}).get("exceptionDetails") or
                            not prepared_value or
                            (isinstance(prepared_value, dict) and
                             prepared_value.get("passed") is False)):
                        raise RuntimeError(
                            "UI review pre-capture interaction did not reach its expected state: " +
                            json.dumps({
                                "value": prepared_value,
                                "exception": prepared.get("result", {}).get("exceptionDetails"),
                            })
                        )
                    print("UI review pre-capture interaction passed: " +
                          json.dumps(prepared_value, sort_keys=True), flush=True)
                if review_disclosure_selector:
                    focused = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                        "expression": (
                            "(()=>{const summary=document.querySelector(" +
                            json.dumps(review_disclosure_selector) +
                            ");const details=summary?.closest('details');"
                            "const metrics=document.querySelector('#deformer-practice-run-metrics');"
                            "const stems=[...document.querySelectorAll("
                            "'#deformer-practice-stems button[data-stem-id]')];"
                            "const selected=stems.filter(button=>button.getAttribute('aria-pressed')==='true');"
                            "const audio=document.querySelector('#audio-status');"
                            "const loop=document.querySelector('#practice-loop-toggle');"
                            "if(!summary||!details||details.hidden||details.open||!metrics?.textContent.trim()||"
                            "stems.length!==12||selected.length!==1||!audio||"
                            "audio.textContent.trim()!=='Playing processed chain'||"
                            "loop?.getAttribute('aria-pressed')!=='true')return false;"
                            "window.__multifxRunDetailsReview=JSON.stringify({audio:audio.textContent,"
                            "summary:document.querySelector('#deformer-practice-status')?.textContent||'',"
                            "metrics:metrics.textContent,stemIds:stems.map(button=>button.dataset.stemId),"
                            "selected:selected.map(button=>button.dataset.stemId),"
                            "loopStatus:document.querySelector('#practice-loop-status')?.textContent||''});"
                            "summary.focus();return document.activeElement===summary})()"
                        ),
                        "returnByValue": True,
                    })
                    command_id += 1
                    if not focused.get("result", {}).get("result", {}).get("value"):
                        raise RuntimeError(
                            "DeFormer run-details review did not start collapsed with active local playback."
                        )
                    for event_type in ("keyDown", "char", "keyUp"):
                        cdp_call(sock, stream, command_id, "Input.dispatchKeyEvent", {
                            "type": event_type,
                            "key": "Enter",
                            "code": "Enter",
                            "windowsVirtualKeyCode": 13,
                            "nativeVirtualKeyCode": 13,
                            **({"text": "\r", "unmodifiedText": "\r"}
                               if event_type == "char" else {}),
                        })
                        command_id += 1
                    cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                        "expression": "new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))",
                        "returnByValue": True,
                        "awaitPromise": True,
                    })
                    command_id += 1
                    opened = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                        "expression": (
                            "(()=>{const details=document.querySelector('#deformer-practice-run-details');"
                            "const summary=details?.querySelector('summary');"
                            "const metrics=document.querySelector('#deformer-practice-run-metrics');"
                            "const audio=document.querySelector('#audio-status');"
                            "const loop=document.querySelector('#practice-loop-toggle');"
                            "const box=metrics?.getBoundingClientRect();return {"
                            "passed:Boolean(details?.open&&!details.hidden&&metrics?.textContent.trim()&&"
                            "box&&box.width>0&&box.left>=0&&box.right<=innerWidth+1&&"
                            "document.documentElement.scrollWidth<=innerWidth+1&&"
                            "audio?.textContent.trim()==='Playing processed chain'&&"
                            "loop?.getAttribute('aria-pressed')==='true'&&"
                            "document.activeElement===summary&&summary.matches(':focus-visible')),"
                            "open:details?.open,hidden:details?.hidden,focus:document.activeElement?.tagName,"
                            "focusVisible:Boolean(summary?.matches(':focus-visible')),"
                            "metricText:metrics?.textContent.trim(),metricBox:box&&{left:box.left,right:box.right,width:box.width},"
                            "pageWidth:document.documentElement.scrollWidth,viewportWidth:innerWidth,"
                            "audio:audio?.textContent,loop:loop?.getAttribute('aria-pressed')}})()"
                        ),
                        "returnByValue": True,
                    })
                    command_id += 1
                    opened_state = opened.get("result", {}).get("result", {}).get("value")
                    if not isinstance(opened_state, dict) or not opened_state.get("passed"):
                        raise RuntimeError(
                            "Enter did not expose visible, in-bounds DeFormer run details without horizontal overflow: "
                            + json.dumps(opened_state)
                        )
                    review_screenshot = cdp_call(sock, stream, command_id,
                                                 "Page.captureScreenshot", {
                                                     "format": "png",
                                                     "fromSurface": True,
                                                     "captureBeyondViewport": False,
                                                 })
                    command_id += 1
                    for event_type in ("keyDown", "keyUp"):
                        cdp_call(sock, stream, command_id, "Input.dispatchKeyEvent", {
                            "type": event_type,
                            "key": " ",
                            "code": "Space",
                            "windowsVirtualKeyCode": 32,
                            "nativeVirtualKeyCode": 32,
                            **({"text": " "} if event_type == "keyDown" else {}),
                        })
                        command_id += 1
                    closed = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                        "expression": (
                            "(()=>{const details=document.querySelector('#deformer-practice-run-details');"
                            "const state=window.__multifxRunDetailsReview;"
                            "const stems=document.querySelectorAll("
                            "'#deformer-practice-stems button[data-stem-id]');"
                            "const selected=[...stems].filter(button=>button.getAttribute('aria-pressed')==='true');"
                            "const metrics=document.querySelector('#deformer-practice-run-metrics');"
                            "const audio=document.querySelector('#audio-status');"
                            "const loop=document.querySelector('#practice-loop-toggle');"
                            "const summary=details?.querySelector('summary');"
                            "const current=JSON.stringify({audio:audio?.textContent||'',"
                            "summary:document.querySelector('#deformer-practice-status')?.textContent||'',"
                            "metrics:metrics?.textContent||'',stemIds:[...stems].map(button=>button.dataset.stemId),"
                            "selected:selected.map(button=>button.dataset.stemId),"
                            "loopStatus:document.querySelector('#practice-loop-status')?.textContent||''});"
                            "return Boolean(details&&!details.open&&!details.hidden&&state&&"
                            "stems.length===12&&selected.length===1&&audio?.textContent.trim()==="
                            "'Playing processed chain'&&loop?.getAttribute('aria-pressed')==='true'&&"
                            "current===state&&document.activeElement===summary&&summary.matches(':focus-visible'))})()"
                        ),
                        "returnByValue": True,
                    })
                    command_id += 1
                    if not closed.get("result", {}).get("result", {}).get("value"):
                        raise RuntimeError(
                            "Space did not close run details while preserving the 12-stem session and active audio chain."
                        )
                    print(
                        "DeFormer run-details review passed: Chromium Enter expanded the timing/RSS details; "
                        "Space collapsed them with all 12 stems and A–B playback intact.",
                        flush=True,
                    )
                if review_accessibility_selectors:
                    document = cdp_call(sock, stream, command_id, "DOM.getDocument")
                    command_id += 1
                    root_node_id = document.get("result", {}).get("root", {}).get("nodeId")
                    if not root_node_id:
                        raise RuntimeError("Chrome DevTools did not expose a document for the accessibility review.")
                    accessibility_summary: dict[str, dict[str, object]] = {}
                    for selector in review_accessibility_selectors:
                        queried = cdp_call(sock, stream, command_id, "DOM.querySelector", {
                            "nodeId": root_node_id,
                            "selector": selector,
                        })
                        command_id += 1
                        node_id = queried.get("result", {}).get("nodeId")
                        if not node_id:
                            raise RuntimeError(f"Chrome DevTools could not find accessibility review control {selector!r}.")
                        partial = cdp_call(sock, stream, command_id, "Accessibility.getPartialAXTree", {
                            "nodeId": node_id,
                            "fetchRelatives": False,
                        })
                        command_id += 1
                        nodes = partial.get("result", {}).get("nodes", [])
                        if not nodes:
                            raise RuntimeError(f"Chrome DevTools returned no accessibility node for {selector!r}.")
                        node = nodes[0]
                        properties = {
                            item.get("name"): item.get("value", {}).get("value")
                            for item in node.get("properties", [])
                        }
                        accessibility_summary[selector] = {
                            "ignored": node.get("ignored"),
                            "role": node.get("role", {}).get("value"),
                            "name": node.get("name", {}).get("value"),
                            "description": node.get("description", {}).get("value"),
                            "value": node.get("value", {}).get("value"),
                            "disabled": properties.get("disabled"),
                            "checked": properties.get("checked"),
                            "pressed": properties.get("pressed"),
                            "live": properties.get("live"),
                            "focused": properties.get("focused"),
                            "focusable": properties.get("focusable"),
                            "valuemin": properties.get("valuemin"),
                            "valuemax": properties.get("valuemax"),
                            "valuenow": properties.get("valuenow"),
                            "valuetext": properties.get("valuetext"),
                        }
                    result["review_accessibility"] = accessibility_summary
                    for selector, expected in (review_accessibility_expectations or {}).items():
                        actual = accessibility_summary.get(selector)
                        if actual is None:
                            raise RuntimeError(f"No accessibility summary was collected for {selector!r}.")
                        differences = {
                            key: {"expected": value, "actual": actual.get(key)}
                            for key, value in expected.items()
                            if actual.get(key) != value
                        }
                        if differences:
                            raise RuntimeError(
                                f"Browser accessibility semantics differ for {selector!r}: " +
                                json.dumps({"differences": differences, "actual": actual}, sort_keys=True)
                            )
                    print("Browser accessibility tree controls: " +
                          json.dumps(accessibility_summary, sort_keys=True), flush=True)
                if review_screenshot is None:
                    review_screenshot = cdp_call(sock, stream, command_id,
                                                 "Page.captureScreenshot", {
                                                     "format": "png",
                                                     "fromSurface": True,
                                                     "captureBeyondViewport": False,
                                                 })
                encoded = review_screenshot.get("result", {}).get("data")
                if not isinstance(encoded, str):
                    raise RuntimeError("Chrome did not return browser review screenshot data.")
                screenshot_bytes = write_review_screenshot(
                    review_output, encoded, review_width, review_height,
                )
                print(f"UI review screenshot captured: {review_output} "
                      f"({review_width}x{review_height}, {screenshot_bytes} bytes)",
                      flush=True)
                if review_after_capture_text:
                    for event_type in ("keyDown", "keyUp"):
                        cdp_call(sock, stream, command_id, "Input.dispatchKeyEvent", {
                            "type": event_type,
                            "key": "a",
                            "code": "KeyA",
                            "windowsVirtualKeyCode": 65,
                            "nativeVirtualKeyCode": 65,
                            "modifiers": 2,
                        })
                        command_id += 1
                    cdp_call(sock, stream, command_id, "Input.insertText", {
                        "text": review_after_capture_text,
                    })
                    command_id += 1
                    print("UI review trusted text entry passed to the focused control.", flush=True)
                if review_after_capture_keys:
                    key_codes = {"Tab": 9, "Enter": 13, "ArrowLeft": 37, "ArrowRight": 39}
                    for key, shift in review_after_capture_keys:
                        if key not in key_codes:
                            raise RuntimeError("UI review follow-up uses an unsupported browser key: " + key)
                        event_types = ("keyDown", "char", "keyUp") if key == "Enter" else ("keyDown", "keyUp")
                        for event_type in event_types:
                            cdp_call(sock, stream, command_id, "Input.dispatchKeyEvent", {
                                "type": event_type,
                                "key": key,
                                "code": key,
                                "modifiers": 8 if shift else 0,
                                "windowsVirtualKeyCode": key_codes[key],
                                "nativeVirtualKeyCode": key_codes[key],
                                **({"text": "\r", "unmodifiedText": "\r"}
                                   if event_type == "char" else {}),
                            })
                            command_id += 1
                if review_after_capture_expression:
                    completed = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                        "expression": review_after_capture_expression,
                        "returnByValue": True,
                        "awaitPromise": True,
                        "userGesture": True,
                    })
                    command_id += 1
                    remote = completed.get("result", {}).get("result", {})
                    completed_value = remote.get("value")
                    if (completed.get("result", {}).get("exceptionDetails") or
                            not completed_value or
                            (isinstance(completed_value, dict) and
                             completed_value.get("passed") is False)):
                        raise RuntimeError(
                            "UI review follow-up did not reach its expected state: " +
                            json.dumps({
                                "value": remote.get("value"),
                                "exception": completed.get("result", {}).get("exceptionDetails"),
                            })
                        )
                    print("UI review post-capture interaction passed: " +
                          json.dumps(remote.get("value"), sort_keys=True), flush=True)
            close_review_browser(sock, process, command_id + 1)
            sock.close()
            if not result:
                raise RuntimeError("Chrome page did not expose its browser-test status")
            return result, "\n".join(stderr_path.read_text(encoding="utf-8").splitlines()[-20:])
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)


class SourceReviewHandler(LocalWebHandler):
    traffic: list[tuple[str, str, bool]] = []

    def parse_request(self):
        if not super().parse_request():
            return False
        body = self.headers.get("Content-Length", "0") != "0" or "Transfer-Encoding" in self.headers
        self.traffic.append((self.command, self.path, body))
        return True


def source_keyboard_review(sock, stream, command_id: int) -> int:
    """Drive Chrome's real tab order and file input on the isolated project server."""
    requests = []
    origin = None
    assets = {
        "/web/audio-worklet.js", "/build/web/tabletfx_wasm.js",
        "/web/chromatic_transfer.mjs",
        "/web/session_recorder_ring.mjs", "/web/bass_rack_snapshot_ring.mjs",
        "/web/preset_process_order.mjs", "/web/scene_drives.mjs", "/favicon.ico", "/web/style.css",
    }

    def check_request(event):
        # Keep only known asset paths. Never log unexpected URLs or request data.
        if event["method"] in {"Network.webSocketCreated", "Network.webTransportCreated"}:
            raise RuntimeError("Unexpected network connection during local playback")
        if event["method"] != "Network.requestWillBeSent":
            return
        request = event["params"]["request"]
        url = urlsplit(request["url"])
        if (request["method"] != "GET" or request.get("hasPostData") or
                request.get("postData") or url.query or url.fragment or
                url.path not in assets or request["url"] != origin + url.path):
            raise RuntimeError("Unexpected network request during local playback")
        requests.append(url.path)

    def call(method, params=None):
        nonlocal command_id
        response = cdp_call(sock, stream, command_id, method, params, on_event=check_request)
        command_id += 1
        return response["result"]

    def evaluate(expression):
        return call("Runtime.evaluate", {"expression": expression, "returnByValue": True})["result"].get("value")

    def wait_for(expression):
        deadline = time.monotonic() + 6
        while time.monotonic() < deadline:
            if evaluate(expression):
                return
            time.sleep(0.05)
        status = evaluate("document.querySelector('#audio-status').textContent")
        raise RuntimeError(f"Source keyboard check failed: {expression} ({status})")

    def press(key, number):
        for kind in ("keyDown", "keyUp"):
            call("Input.dispatchKeyEvent", {"type": kind, "key": key, "code": key,
                                           "text": "\r" if key == "Enter" and kind == "keyDown" else "",
                                           "windowsVirtualKeyCode": number})

    def focus(expected):
        actual = evaluate("document.activeElement.id || document.activeElement.tagName")
        if actual != expected:
            raise RuntimeError(f"Expected focus on {expected}, got {actual}")

    def accessibility_summary(selector):
        node_id = call("DOM.querySelector", {"nodeId": root, "selector": selector}).get("nodeId")
        if not node_id:
            return {"selector": selector, "missing": True}
        nodes = call("Accessibility.getPartialAXTree", {
            "nodeId": node_id, "fetchRelatives": False,
        }).get("nodes", [])
        if not nodes:
            return {"selector": selector, "missingAXNode": True}
        node = nodes[0]
        properties = {
            item.get("name"): item.get("value", {}).get("value")
            for item in node.get("properties", [])
        }
        return {
            "selector": selector,
            "role": node.get("role", {}).get("value"),
            "name": node.get("name", {}).get("value"),
            "description": node.get("description", {}).get("value"),
            "value": node.get("value", {}).get("value"),
            "disabled": properties.get("disabled"),
            "pressed": properties.get("pressed"),
            "valuemin": properties.get("valuemin"),
            "valuemax": properties.get("valuemax"),
            "valuenow": properties.get("valuenow"),
        }

    def check_transport(stage):
        clipped = evaluate("""(() => {
          const nav = document.querySelector('.workspace-nav').getBoundingClientRect();
          const ids = ['output-gain-db', 'output-gain-value', 'play-button', 'stop-button',
                       'rewind-button', 'panic-mute', 'playback-clock'];
          const view = window.visualViewport;
          return ids.filter(id => {
            const rect = document.getElementById(id).getBoundingClientRect();
            return !rect.height || rect.top < Math.max(nav.bottom, view.offsetTop) ||
                   rect.bottom > view.offsetTop + view.height || rect.left < view.offsetLeft ||
                   rect.right > view.offsetLeft + view.width;
          });
        })()""")
        if not isinstance(clipped, list) or clipped:
            raise RuntimeError(f"{stage} transport clipped: {clipped}")

    fixture = ROOT / "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav"
    if not fixture.is_file():
        raise RuntimeError("Source keyboard review needs the local stereo Guitar-TECHS DI.")
    for _ in range(8):
        press("Tab", 9)
        if evaluate("document.activeElement.id === 'audio-file'"):
            break
    focus("audio-file")
    root = call("DOM.getDocument")["root"]["nodeId"]
    node = call("DOM.querySelector", {"nodeId": root, "selector": "#audio-file"})["nodeId"]
    playback_controls = call("DOM.querySelector", {
        "nodeId": root, "selector": ".source-panel .transport",
    })["nodeId"]
    if not playback_controls:
        raise RuntimeError("The local audio playback controls group is missing.")
    accessibility_nodes = call("Accessibility.getPartialAXTree", {
        "nodeId": playback_controls, "fetchRelatives": False,
    }).get("nodes", [])
    playback_group = next((
        item for item in accessibility_nodes
        if item.get("role", {}).get("value") == "group"
    ), None)
    playback_group_name = playback_group.get("name", {}).get("value") if playback_group else None
    if playback_group_name != "Playback controls":
        raise RuntimeError(
            "The source transport does not expose a named Playback controls group to browser accessibility: "
            + json.dumps({"role": playback_group.get("role") if playback_group else None,
                          "name": playback_group_name})
        )
    print("Browser accessibility tree: source transport role=group name=Playback controls.")
    origin = evaluate("location.origin")
    call("Network.enable", {"maxPostDataSize": 0})
    # Worklet imports can be absent from page CDP events. Verify the listener
    # with a bodyless same-origin probe, then independently check server traffic.
    call("Runtime.evaluate", {"expression": "fetch('/web/style.css', {cache:'no-store'}).then(r=>r.ok)",
                              "awaitPromise": True})
    if "/web/style.css" not in requests:
        raise RuntimeError("Missing playback network probe")
    requests.clear()
    assets.remove("/web/style.css")
    first_request = len(SourceReviewHandler.traffic)
    call("DOM.setFileInputFiles", {"nodeId": node, "files": [str(fixture)]})
    wait_for("!document.querySelector('#play-button').disabled")
    control_accessibility_review = os.environ.get("UI14F61_SOURCE_CONTROL_ACCESSIBILITY_REVIEW") == "1"
    if control_accessibility_review:
        source_accessibility = {
            selector: accessibility_summary(selector) for selector in (
                "#audio-file", "#output-gain-db", "#play-button", "#stop-button",
                "#rewind-button", "#panic-mute", ".progress-track", "#audio-status",
            )
        }
        print("Source accessibility controls:", json.dumps(list(source_accessibility.values()), sort_keys=True))
        picker_accessibility = source_accessibility["#audio-file"]
        if (picker_accessibility.get("role") != "button" or
                picker_accessibility.get("name") != "Open an audio file" or
                picker_accessibility.get("description") != "Decoded in this browser; nothing is uploaded."):
            raise RuntimeError(
                "The local audio picker needs a concise accessible name and a separate privacy/help description: "
                + json.dumps(picker_accessibility)
            )
        output_accessibility = source_accessibility["#output-gain-db"]
        if (output_accessibility.get("role") != "slider" or
                output_accessibility.get("name") != "Output level" or
                not output_accessibility.get("description", "").startswith("Choose speakers or headphones") or
                output_accessibility.get("valuemin") != -24 or
                output_accessibility.get("valuemax") != 12 or
                output_accessibility.get("value") != 0):
            raise RuntimeError("The source output slider accessibility name/help/range/default is incorrect.")
        if (source_accessibility["#play-button"].get("name") != "Play processed chain" or
                source_accessibility["#stop-button"].get("disabled") is not True or
                source_accessibility["#rewind-button"].get("name") != "Rewind" or
                source_accessibility["#panic-mute"].get("name") != "Panic mute" or
                source_accessibility["#panic-mute"].get("pressed") != "false"):
            raise RuntimeError("The source transport button names or idle states are incorrect.")
        progress_accessibility = source_accessibility[".progress-track"]
        if (progress_accessibility.get("role") != "progressbar" or
                progress_accessibility.get("name") != "Playback progress" or
                progress_accessibility.get("valuemin") != 0 or
                progress_accessibility.get("valuemax") != 72.5 or
                progress_accessibility.get("value") != 0):
            raise RuntimeError("The idle source playback progress accessibility range/name/value is incorrect.")
    press("Tab", 9)
    focus("output-gain-db")
    press("ArrowLeft", 37)
    wait_for("document.querySelector('#output-gain-value').value === '-0.5 dB'")
    if (control_accessibility_review and
            accessibility_summary("#output-gain-db").get("value") != -0.5):
        raise RuntimeError("The browser accessibility slider value did not follow the -0.5 dB output change.")
    press("Tab", 9)
    focus("play-button")
    position = "Number(document.querySelector('.progress-track').getAttribute('aria-valuenow'))"
    press("Enter", 13)
    wait_for(f"{position} > 0.5")
    if control_accessibility_review:
        playing_accessibility = {
            selector: accessibility_summary(selector)
            for selector in ("#play-button", "#stop-button", ".progress-track", "#audio-status")
        }
        print("Playing accessibility state:", json.dumps(list(playing_accessibility.values()), sort_keys=True))
        progress_accessibility = playing_accessibility[".progress-track"]
        if (playing_accessibility["#stop-button"].get("disabled") is not None or
                progress_accessibility.get("name") != "Playback progress" or
                not isinstance(progress_accessibility.get("value"), (int, float)) or
                progress_accessibility.get("value", 0) <= 0.5 or
                playing_accessibility["#audio-status"].get("role") != "status" or
                evaluate("document.querySelector('#audio-status').textContent.trim() === 'Playing processed chain'") is not True):
            raise RuntimeError("Playing accessibility state did not expose the active Stop/progress/status values.")
    check_transport("Playing")
    press("Tab", 9)
    focus("stop-button")
    check_transport("Stop focused")
    press("Enter", 13)
    wait_for("document.querySelector('#stop-button').disabled")
    focus("play-button")
    check_transport("Stopped")
    stopped = evaluate(position)
    press("Enter", 13)
    wait_for("!document.querySelector('#stop-button').disabled")
    wait_for(f"{position} !== {stopped}")
    resumed = evaluate(position)
    if resumed < stopped:
        raise RuntimeError("Play lost the stopped position")
    wait_for(f"{position} > {stopped} + 0.25")
    press("Tab", 9)
    focus("stop-button")
    press("Enter", 13)
    wait_for("document.querySelector('#stop-button').disabled")
    focus("play-button")
    wait_for("document.activeElement.matches(':focus-visible')")
    check_transport("After resume")
    source_tab = evaluate("""(() => {
      const nav = document.querySelector('.workspace-nav').getBoundingClientRect();
      const link = document.querySelector('.workspace-nav a[href="#source-panel"]').getBoundingClientRect();
      return {navLeft: nav.left, navRight: nav.right, linkLeft: link.left, linkRight: link.right,
              scrollLeft: document.querySelector('.workspace-nav').scrollLeft};
    })()""")
    if (source_tab["linkLeft"] < source_tab["navLeft"] + 3 or
            source_tab["linkRight"] > source_tab["navRight"] - 3):
        raise RuntimeError(f"Source workspace tab is clipped after keyboard playback: {source_tab}")
    call("Network.disable")
    served = SourceReviewHandler.traffic[first_request:]
    if any(method != "GET" or path not in assets or body for method, path, body in served):
        raise RuntimeError("Unexpected local playback server traffic")
    paths = [path for _, path, _ in served]
    if "/web/audio-worklet.js" not in paths:
        raise RuntimeError("Missing worklet request at the playback server")
    print("Local playback GETs: page", sorted(requests), "server", sorted(paths))
    print(f"Keyboard output -0.5 dB, stopped {stopped:.3f}s, resumed {resumed:.3f}s, stopped {evaluate(position):.3f}s")
    return command_id


def capture_ui_review(url: str, output: Path, width: int, height: int,
                      selector: str = "", dismiss_selector: str = "",
                      wait_selector: str = "", mobile: bool = False, source_keys: bool = False) -> None:
    """Capture one rendered local browser UI viewport outside the repository."""
    parsed = urlsplit(url)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise SystemExit("UI review screenshots are limited to the local HTTP app.")
    valid_width = 320 <= width < 800 if mobile else 800 <= width <= 2560
    if not (valid_width and 600 <= height <= 1800):
        viewport = "320–799" if mobile else "800–2560"
        raise SystemExit(
            f"UI review viewport width must be {viewport}px and height 600–1800px."
        )
    if any(len(value) > 512 or any(character in value for character in "\r\n")
           for value in (selector, dismiss_selector, wait_selector)):
        raise SystemExit("UI review selectors must be at most 512 characters on one line.")
    output = output.expanduser().resolve()
    if output.is_relative_to(ROOT):
        raise SystemExit("UI review screenshots must stay outside the repository.")
    if output.exists():
        raise SystemExit(f"Refusing to overwrite existing review artifact: {output}")
    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("google-chrome was not found.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="multifx-ui-review-") as profile:
        command = [
            chrome, "--headless=new", "--no-first-run", "--no-default-browser-check",
            "--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars",
            *(["--mute-audio"] if source_keys else []),
            *(["--mute-audio", "--autoplay-policy=no-user-gesture-required"]
              if parsed.query in {"selftest=practice-position", "selftest=rig-plex&review=1",
                                  "selftest=rig-peak&review=1&meter=1",
                                  "selftest=rig-load&review=1&meter=1",
                                  "selftest=rig-replace&review=1&preview=1"} else []),
            "--remote-debugging-port=0",
            f"--user-data-dir={profile}", f"--window-size={width},{height}",
            "about:blank",
        ]
        print("+ " + " ".join(command), flush=True)
        stderr_path = Path(profile) / "chrome-stderr.log"
        process = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.DEVNULL,
                                   stderr=stderr_path.open("w", encoding="utf-8"), text=True)
        sock: socket.socket | None = None
        try:
            port = wait_for_devtools_port(Path(profile) / "DevToolsActivePort", process)
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=5) as response:
                targets = json.load(response)
            target = next((item for item in targets if item.get("type") == "page"), None)
            if target is None:
                raise RuntimeError("Chrome DevTools did not expose a page target for the screenshot.")
            endpoint = urlsplit(target["webSocketDebuggerUrl"])
            sock = socket.create_connection((endpoint.hostname, endpoint.port), timeout=10)
            key = base64.b64encode(os.urandom(16)).decode("ascii")
            handshake = (
                f"GET {endpoint.path} HTTP/1.1\r\n"
                f"Host: {endpoint.hostname}:{endpoint.port}\r\n"
                "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
            )
            sock.sendall(handshake.encode("ascii"))
            stream = sock.makefile("rb")
            response_head = b""
            while not response_head.endswith(b"\r\n\r\n"):
                chunk = stream.read(1)
                if not chunk:
                    raise RuntimeError("Chrome DevTools screenshot handshake failed.")
                response_head += chunk
                if len(response_head) > 8192:
                    raise RuntimeError("Chrome DevTools screenshot handshake was oversized.")
            if b" 101 " not in response_head:
                raise RuntimeError("Chrome DevTools rejected the screenshot connection.")

            command_id = 1
            cdp_call(sock, stream, command_id, "Runtime.enable")
            command_id += 1
            cdp_call(sock, stream, command_id, "Page.enable")
            command_id += 1
            cdp_call(sock, stream, command_id, "Emulation.setDeviceMetricsOverride", {
                "width": width,
                "height": height,
                "deviceScaleFactor": 1,
                "mobile": mobile,
            })
            command_id += 1
            # The capture tab can be in the background, suppressing CSS focus rings.
            cdp_call(sock, stream, command_id, "Page.bringToFront")
            command_id += 1
            cdp_call(sock, stream, command_id, "Page.navigate", {"url": url})
            command_id += 1
            ready_expression = "document.readyState === 'complete' && Boolean(document.body)"
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                ready = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                    "expression": ready_expression,
                    "returnByValue": True,
                })
                command_id += 1
                if ready.get("result", {}).get("result", {}).get("value"):
                    break
                time.sleep(0.05)
            else:
                raise RuntimeError("The local UI page did not finish loading before capture.")

            if dismiss_selector:
                dismissed = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                    "expression": (
                        "(()=>{const button=document.querySelector(" +
                        json.dumps(dismiss_selector) +
                        ");if(!button)return false;button.click();"
                        "const dialog=button.closest('dialog');return Boolean(dialog&&!dialog.open)})()"
                    ),
                    "returnByValue": True,
                })
                command_id += 1
                if not dismissed.get("result", {}).get("result", {}).get("value"):
                    raise RuntimeError(
                        f"UI review dismiss selector did not close its dialog: {dismiss_selector}"
                    )

            if source_keys:
                command_id = source_keyboard_review(sock, stream, command_id)

            if wait_selector:
                visible_expression = (
                    "(()=>{const target=document.querySelector(" + json.dumps(wait_selector) + ");"
                    "if(!target||target.hidden)return false;const style=getComputedStyle(target);"
                    "return style.display!=='none'&&style.visibility!=='hidden'&&"
                    "target.getClientRects().length>0})()"
                )
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline:
                    visible = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                        "expression": visible_expression,
                        "returnByValue": True,
                    })
                    command_id += 1
                    if visible.get("result", {}).get("result", {}).get("value"):
                        break
                    time.sleep(0.05)
                else:
                    raise RuntimeError(
                        f"UI review wait selector did not become visible: {wait_selector}"
                    )

            if selector:
                scroll = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                    "expression": (
                        "(()=>{const target=document.querySelector(" + json.dumps(selector) + ");"
                        "if(!target)return false;target.scrollIntoView({block:'start'});return true})()"
                    ),
                    "returnByValue": True,
                })
                command_id += 1
                if not scroll.get("result", {}).get("result", {}).get("value"):
                    raise RuntimeError(f"UI review selector did not match the loaded page: {selector}")
                cdp_call(sock, stream, command_id, "Runtime.evaluate", {
                    "expression": "new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))",
                    "returnByValue": True,
                    "awaitPromise": True,
                })
                command_id += 1
            screenshot = cdp_call(sock, stream, command_id, "Page.captureScreenshot", {
                "format": "png",
                "fromSurface": True,
                "captureBeyondViewport": False,
            })
            encoded = screenshot.get("result", {}).get("data")
            if not isinstance(encoded, str):
                raise RuntimeError("Chrome DevTools did not return PNG screenshot data.")
            output.write_bytes(base64.b64decode(encoded, validate=True))
            close_review_browser(sock, process, command_id + 1)
        finally:
            if sock is not None:
                sock.close()
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
    try:
        header = output.read_bytes()[:24]
    except OSError as error:
        raise SystemExit(f"Chrome did not create the requested screenshot: {error}") from error
    if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise SystemExit(f"Chrome output is not a valid PNG screenshot: {output}")
    image_width, image_height = struct.unpack(">II", header[16:24])
    if (image_width, image_height) != (width, height):
        raise SystemExit(
            f"Screenshot is {image_width}x{image_height}, expected {width}x{height}: {output}"
        )
    mode = " mobile" if mobile else " desktop/tablet"
    print(
        f"UI review screenshot captured: {output} ({width}x{height}{mode}, "
        f"{output.stat().st_size} bytes)"
    )


def jam_fretboard_browser_test() -> None:
    """Test the local JAM selector and fretboard UI without initializing audio."""
    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-jam-fretboard`")

    LocalWebHandler.test_files = {}
    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-jam-fretboard-test-") as temp_name:
            temp_dir = Path(temp_name)
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                f"http://127.0.0.1:{server.server_port}/web/jam_fretboard_test.html",
                temp_dir / "chrome-stderr.log",
                timeout_seconds=20,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("JAM fretboard browser UI test failed.")
            print("JAM fretboard browser UI test passed without creating an audio context.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def nam_inspector_browser_test() -> None:
    """Exercise local NAM metadata inspection in an audio-isolated page."""
    production_page = (ROOT / "web" / "nam_inspector.html").read_text(encoding="utf-8")
    index_page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    worker_source = (ROOT / "web" / "nam_inspector_worker.mjs").read_text(encoding="utf-8")
    required_page_markers = (
        "Content-Security-Policy", "nam_inspector.mjs", "16 MiB", "32 MiB",
        "does not load, run, prewarm",
    )
    missing = [marker for marker in required_page_markers if marker not in production_page]
    if missing:
        raise SystemExit("Production NAM inspector page is missing: " + ", ".join(missing))
    if 'href="/web/nam_inspector.html"' not in index_page:
        raise SystemExit("The main browser app does not link to the local NAM inspector.")
    if "/web/app.js" in production_page:
        raise SystemExit("The NAM inspector page must not load the guitar audio app.")
    if "AudioWorklet" in worker_source or "audio-worklet" in worker_source:
        raise SystemExit("The NAM inspector worker must remain separate from AudioWorklet.")

    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-nam-inspector`")

    LocalWebHandler.test_files = {}
    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-nam-inspector-test-") as temp_name:
            temp_dir = Path(temp_name)
            malicious_text = '<img src=x onerror="window.__namXss=true">'
            valid_document = json.dumps({
                "version": "0.7.0",
                "architecture": "WaveNet",
                "config": {"layers": 2},
                "weights": [0.25, -0.5],
                "sample_rate": 44100,
                "weights_hash": "nam-content-v1:" + "0" * 64,
                "metadata": {
                    "name": malicious_text,
                    "modeled_by": "browser test",
                    "gear_make": "Example",
                    "input_level_dbu": 14.76,
                    "output_level_dbu": -12,
                    "Tonegrid_Normalization": {"version": 1, "trim_db": 6.25},
                },
            }, ensure_ascii=False, separators=(",", ":"))
            valid_path = temp_dir / "valid.nam"
            duplicate_path = temp_dir / "duplicate.nam"
            malformed_path = temp_dir / "malformed.nam"
            inferred_rate_path = temp_dir / "inferred-rate.nam"
            partial_calibration_path = temp_dir / "partial-calibration.nam"
            invalid_calibration_path = temp_dir / "invalid-calibration.nam"
            valid_path.write_text(valid_document, encoding="utf-8")
            duplicate_path.write_text(
                '{"version":"0.7.0","architecture":"Linear","config":{},"weights":[],"version":"0.7.0"}',
                encoding="utf-8",
            )
            malformed_path.write_text('{"version":', encoding="utf-8")
            inferred_rate_path.write_text(
                '{"version":"0.7.0","architecture":"FutureNet",'
                '"config":{},"weights":[]}',
                encoding="utf-8",
            )
            partial_calibration_path.write_text(
                '{"version":"0.7.0","architecture":"Linear",'
                '"config":{},"weights":[],"sample_rate":48000,'
                '"metadata":{"input_level_dbu":14.76}}',
                encoding="utf-8",
            )
            invalid_calibration_path.write_text(
                '{"version":"0.7.0","architecture":"Linear",'
                '"config":{},"weights":[],"sample_rate":48000,'
                '"metadata":{"input_level_dbu":14.76,'
                '"output_level_dbu":60.01,'
                '"Tonegrid_Normalization":{"version":1,"trim_db":24.01}}}',
                encoding="utf-8",
            )
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                f"http://127.0.0.1:{server.server_port}/web/nam_inspector_test.html?selftest=1",
                temp_dir / "chrome-stderr.log",
                timeout_seconds=30,
                file_input_steps=[
                    ("waiting-valid", valid_path),
                    ("waiting-duplicate", duplicate_path),
                    ("waiting-malformed", malformed_path),
                    ("waiting-inferred-rate", inferred_rate_path),
                    ("waiting-partial", partial_calibration_path),
                    ("waiting-invalid-calibration", invalid_calibration_path),
                ],
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            print("Local browser requests: " + json.dumps(LocalWebHandler.request_paths))
            if result.get("status") != "passed":
                raise SystemExit("Local NAM inspector browser regression failed.")
            print("NAM file-input parsing, bounds, metadata escaping, worker isolation, and privacy checks passed.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def nam_runtime_browser_probe() -> None:
    """Probe an isolated NAM A2 runtime in a Dedicated Worker using local fixtures only."""
    module_js = ROOT / "build" / "web-nam-runtime" / "nam_runtime.mjs"
    module_wasm = ROOT / "build" / "web-nam-runtime" / "nam_runtime.wasm"
    model = ROOT / "third_party" / "NeuralAmpModelerCore" / "example_models" / "A2.nam"
    audio = (
        ROOT / "testdata" / "reference_audio" / "guitar-techs-p3-music"
        / "P3_music" / "audio" / "directinput" / "directinput_01.wav"
    )
    for path in (module_js, module_wasm, model, audio):
        if not path.is_file():
            raise SystemExit(f"NAM runtime browser probe input is missing: {path}")
    worker_source = (ROOT / "web" / "nam_runtime_worker_probe_worker.mjs").read_text(encoding="utf-8")
    forbidden_worker_patterns = (
        "new AudioContext(", "new webkitAudioContext(", "new AudioWorkletNode(",
        "audioWorklet.addModule(", ".getUserMedia(", "new WebSocket(",
    )
    used_forbidden_apis = [pattern for pattern in forbidden_worker_patterns if pattern in worker_source]
    if used_forbidden_apis:
        raise SystemExit("NAM runtime Worker probe must not use device/worklet/network APIs: "
                         + ", ".join(used_forbidden_apis))

    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-nam-runtime-probe`")

    class ProbeWebHandler(LocalWebHandler):
        request_paths: list[str] = []

    server = ThreadingHTTPServer(("127.0.0.1", 0), ProbeWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-nam-runtime-probe-") as temp_name:
            temp_dir = Path(temp_name)
            ProbeWebHandler.request_paths = []
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                f"http://127.0.0.1:{server.server_port}/web/nam_runtime_worker_probe.html",
                temp_dir / "chrome-stderr.log",
                post_test_expression="(()=>document.querySelector('#browser-test-report')?.textContent||'')()",
                post_test_report_key="namRuntimeProbe",
                timeout_seconds=150,
                fake_media_devices=False,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            allowed_paths = {
                "/web/nam_runtime_worker_probe.html",
                "/web/nam_runtime_worker_probe.mjs",
                "/web/nam_runtime_worker_probe_worker.mjs",
                "/build/web-nam-runtime/nam_runtime.mjs",
                "/build/web-nam-runtime/nam_runtime.wasm",
                "/third_party/NeuralAmpModelerCore/example_models/A2.nam",
                "/testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav",
                "/favicon.ico",
            }
            unexpected_paths = sorted(set(ProbeWebHandler.request_paths) - allowed_paths)
            print("Same-origin browser requests: " + json.dumps(ProbeWebHandler.request_paths))
            print("Web runtime artifacts: " + json.dumps({
                "moduleJsBytes": module_js.stat().st_size,
                "moduleWasmBytes": module_wasm.stat().st_size,
                "wholeWorkerProcessMemory": "unavailable in the browser sandbox",
            }, indent=2))
            if unexpected_paths:
                raise SystemExit("NAM runtime probe made unexpected local requests: "
                                 + ", ".join(unexpected_paths))
            if result.get("status") != "passed":
                raise SystemExit("NAM A2 Dedicated Worker feasibility probe failed.")
            probe = result.get("namRuntimeProbe")
            if not isinstance(probe, dict) or probe.get("status") != "passed":
                raise SystemExit("HeadlessChrome did not return a passed NAM Worker probe report.")
            single = probe.get("singleModelBaseline")
            pair = probe.get("twoModelSerial")
            memory = probe.get("memory")
            if not isinstance(single, dict) or not isinstance(pair, dict) or not isinstance(memory, dict):
                raise SystemExit("NAM Worker probe omitted single-model, paired-model, or memory measurements.")
            for label, stage in (("single-model baseline", single), ("two-model serial run", pair)):
                timings = stage.get("timings")
                if not isinstance(timings, dict) or timings.get("measuredBlocks") != 5000:
                    raise SystemExit(f"NAM Worker probe did not measure 5,000 blocks for the {label}.")
                durations = [timings.get(name) for name in ("p50Ms", "p95Ms", "p99Ms", "maxMs")]
                percentages = [timings.get(name) for name in (
                    "p50BudgetPercent", "p95BudgetPercent", "p99BudgetPercent", "maxBudgetPercent",
                )]
                if any(not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0
                       for value in durations + percentages):
                    raise SystemExit(f"NAM Worker probe reported invalid timing values for the {label}.")
                if durations != sorted(durations) or percentages != sorted(percentages):
                    raise SystemExit(f"NAM Worker probe percentile ordering is invalid for the {label}.")
                exceedances = timings.get("processingBudgetExceedances")
                if not isinstance(exceedances, int) or not 0 <= exceedances <= 5000:
                    raise SystemExit(f"NAM Worker probe reported an invalid budget-exceedance count for the {label}.")
                if "not measured" not in str(timings.get("actualAudioDeadlineMisses", "")):
                    raise SystemExit("NAM Worker probe must not present Worker intervals as actual audio deadline misses.")
                output = stage.get("output")
                if not isinstance(output, dict) or output.get("finiteSamples") != 256 or output.get("nonFiniteSamples") != 0:
                    raise SystemExit(f"NAM Worker probe output validation failed for the {label}.")
                if not math.isfinite(float(output.get("rms", float("nan")))) or output.get("peak", 0) < 1e-5:
                    raise SystemExit(f"NAM Worker probe output was silent or non-finite for the {label}.")
            if pair.get("modelHandleCount") != 2 or pair.get("handlesAreDistinct") is not True or \
                    pair.get("bothHandlesUseSameLocalModel") is not True:
                raise SystemExit("NAM Worker probe did not verify two distinct handles for the same local model.")
            for key in (
                "wasmLinearBytesAtModuleInit", "wasmLinearBytesAfterSingleModelLoad",
                "wasmLinearBytesAfterSingleModelDestroy", "wasmLinearBytesAfterFirstPairedModelLoad",
                "wasmLinearBytesAfterBothPairedModelLoads", "wasmLinearBytesAfterMeasurementAndBoundsTests",
                "singleModelLowerBoundBytes", "firstPairedModelLowerBoundBytes", "secondPairedModelLowerBoundBytes",
            ):
                value = memory.get(key)
                if not isinstance(value, int) or value <= 0:
                    raise SystemExit(f"NAM Worker probe reported a missing or invalid memory measurement: {key}.")
            if memory["wasmLinearBytesAfterBothPairedModelLoads"] < memory["wasmLinearBytesAfterFirstPairedModelLoad"]:
                raise SystemExit("NAM Worker probe WASM linear memory shrank while loading the second pair handle.")
            cleanup_report = probe.get("workerCleanup")
            cleanup = cleanup_report.get("workerMessageCleanup") if isinstance(cleanup_report, dict) else None
            if not isinstance(cleanup, dict) or cleanup.get("singleModelDestroyed") is not True or \
                    cleanup.get("pairedModelsDestroyed") != 2 or cleanup.get("scratchFreed") is not True or \
                    cleanup_report.get("pageTerminatedWorker") is not True:
                raise SystemExit("NAM Worker probe did not destroy all three handles and free its scratch buffer.")
            print("NAM A2 local-fixture single/two-handle Worker probe passed; no live audio, actual deadline, no-gap, or target-device claim is made.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def nam_runtime_audio_worklet_browser_probe() -> None:
    """Measure one and two standalone NAM handles inside a test-only AudioWorklet."""
    module_js = ROOT / "build" / "web-nam-runtime" / "nam_runtime.mjs"
    module_wasm = ROOT / "build" / "web-nam-runtime" / "nam_runtime.wasm"
    model = ROOT / "third_party" / "NeuralAmpModelerCore" / "example_models" / "A2.nam"
    audio = (
        ROOT / "testdata" / "reference_audio" / "guitar-techs-p3-music"
        / "P3_music" / "audio" / "directinput" / "directinput_01.wav"
    )
    fixture_files = (
        ROOT / "web" / "nam_runtime_audio_worklet_probe.html",
        ROOT / "web" / "nam_runtime_audio_worklet_probe.mjs",
        ROOT / "web" / "nam_runtime_audio_worklet_probe_processor.mjs",
        module_js, module_wasm, model, audio,
    )
    missing = [path for path in fixture_files if not path.is_file()]
    if missing:
        raise SystemExit("NAM AudioWorklet probe input is missing: " + ", ".join(map(str, missing)))
    page_source = (ROOT / "web" / "nam_runtime_audio_worklet_probe.mjs").read_text(encoding="utf-8")
    processor_source = (ROOT / "web" / "nam_runtime_audio_worklet_probe_processor.mjs").read_text(encoding="utf-8")
    forbidden_patterns = ("getUserMedia(", "new WebSocket(", "new Worker(")
    used_forbidden = [pattern for pattern in forbidden_patterns
                      if pattern in page_source or pattern in processor_source]
    if used_forbidden:
        raise SystemExit("NAM AudioWorklet probe must not use live-input or worker APIs: "
                         + ", ".join(used_forbidden))

    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-nam-runtime-audio-worklet-probe`")

    class ProbeWebHandler(LocalWebHandler):
        request_paths: list[str] = []

    server = ThreadingHTTPServer(("127.0.0.1", 0), ProbeWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-nam-runtime-worklet-probe-") as temp_name:
            temp_dir = Path(temp_name)
            ProbeWebHandler.request_paths = []
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                f"http://127.0.0.1:{server.server_port}/web/nam_runtime_audio_worklet_probe.html",
                temp_dir / "chrome-stderr.log",
                post_test_expression="(()=>document.querySelector('#browser-test-report')?.textContent||'')()",
                post_test_report_key="namRuntimeAudioWorkletProbe",
                timeout_seconds=100,
                fake_media_devices=False,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            allowed_paths = {
                "/web/nam_runtime_audio_worklet_probe.html",
                "/web/nam_runtime_audio_worklet_probe.mjs",
                "/web/nam_runtime_audio_worklet_probe_processor.mjs",
                "/build/web-nam-runtime/nam_runtime.mjs",
                "/build/web-nam-runtime/nam_runtime.wasm",
                "/third_party/NeuralAmpModelerCore/example_models/A2.nam",
                "/testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav",
                "/favicon.ico",
            }
            unexpected_paths = sorted(set(ProbeWebHandler.request_paths) - allowed_paths)
            print("Same-origin browser requests: " + json.dumps(ProbeWebHandler.request_paths))
            print("NAM runtime artifacts: " + json.dumps({
                "moduleJsBytes": module_js.stat().st_size,
                "moduleWasmBytes": module_wasm.stat().st_size,
            }, indent=2))
            if unexpected_paths:
                raise SystemExit("NAM AudioWorklet probe made unexpected requests: "
                                 + ", ".join(unexpected_paths))
            if result.get("status") != "passed":
                raise SystemExit("NAM AudioWorklet browser probe failed.")
            report = result.get("namRuntimeAudioWorkletProbe")
            if not isinstance(report, dict) or report.get("status") != "passed":
                raise SystemExit("HeadlessChrome did not return a passed NAM AudioWorklet report.")
            if report.get("sameLocalModelTwice") is not True:
                raise SystemExit("NAM AudioWorklet pair was not explicitly identified as the same local model.")
            runtime_ready = report.get("runtimeReady")
            if not isinstance(runtime_ready, dict) or \
                    runtime_ready.get("timingClock") != "Date.now in AudioWorkletGlobalScope" or \
                    not isinstance(runtime_ready.get("timingClockMinimumObservedStepMs"), (int, float)) or \
                    runtime_ready["timingClockMinimumObservedStepMs"] <= 0:
                raise SystemExit("NAM AudioWorklet probe omitted its coarse timer-source/resolution qualification.")
            if report.get("audioContext", {}).get("physicalDeviceTested") is not False or \
                    report.get("audioContext", {}).get("inputDeviceUsed") is not False:
                raise SystemExit("NAM AudioWorklet probe must not claim physical or microphone testing.")
            if report.get("browserNetwork", {}).get("crossOriginFetches"):
                raise SystemExit("NAM AudioWorklet probe attempted a cross-origin fetch.")
            if report.get("cleanup") != {"audioWorkletHandlesDestroyed": True, "scratchFreed": True}:
                raise SystemExit("NAM AudioWorklet probe did not confirm handle and scratch cleanup.")
            if report.get("pairInputPolicy") != \
                    "Each independent handle received a fresh copy of the same original Float32 block.":
                raise SystemExit("NAM AudioWorklet probe did not confirm identical per-handle input blocks.")

            def validate_run(label: str, run: object, expected_handles: int) -> None:
                if not isinstance(run, dict) or run.get("modelHandleCount") != expected_handles:
                    raise SystemExit(f"NAM AudioWorklet probe omitted the {label} run.")
                if run.get("totalCalls") != 5032 or run.get("measuredCalls") != 5000:
                    raise SystemExit(f"NAM AudioWorklet {label} run has invalid callback counts.")
                clock = run.get("audioClock")
                clock_fields = ("callbacksObserved", "missedQuanta", "currentFrameGaps", "nonMonotonicFrameCount")
                if not isinstance(clock, dict) or clock.get("callbacksObserved") != 5032 or any(
                    not isinstance(clock.get(field), int) or clock[field] < 0 for field in clock_fields
                ):
                    raise SystemExit(f"NAM AudioWorklet {label} omitted valid audio-clock measurements.")
                clock_continuous = clock["missedQuanta"] == 0 and clock["currentFrameGaps"] == 0 and \
                    clock["nonMonotonicFrameCount"] == 0
                if clock.get("continuous") is not clock_continuous:
                    raise SystemExit(f"NAM AudioWorklet {label} audio-clock continuity summary is inconsistent.")
                output = run.get("output")
                if not isinstance(output, dict) or output.get("finiteSamples") != 1_280_000 or \
                        output.get("nonFiniteSamples") != 0 or output.get("peak", 0) < 1e-5 or \
                        not math.isfinite(float(output.get("rms", float("nan")))):
                    raise SystemExit(f"NAM AudioWorklet {label} output failed finite/audible checks.")
                budget = run.get("callbackBudgetMs")
                if not isinstance(budget, (int, float)) or not math.isfinite(budget) or budget <= 0:
                    raise SystemExit(f"NAM AudioWorklet {label} run omitted its callback budget.")
                for count_field in ("callbackBudgetExceedances", "namBudgetExceedances"):
                    count = run.get(count_field)
                    if not isinstance(count, int) or not 0 <= count <= 5000:
                        raise SystemExit(f"NAM AudioWorklet {label} reported an invalid {count_field} count.")
                for field in ("namProcess", "firstHandleCall", "fullAudioWorkletCallback"):
                    timing = run.get(field)
                    if not isinstance(timing, dict) or timing.get("measuredCalls") != 5000:
                        raise SystemExit(f"NAM AudioWorklet {label} run omitted {field} timings.")
                    values = [timing.get(name) for name in ("p50Ms", "p95Ms", "p99Ms", "maxMs")]
                    percentages = [timing.get(name) for name in (
                        "p50BudgetPercent", "p95BudgetPercent", "p99BudgetPercent", "maxBudgetPercent",
                    )]
                    if any(not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0
                           for value in values + percentages):
                        raise SystemExit(f"NAM AudioWorklet {label} run has invalid {field} timings.")
                    if values != sorted(values) or percentages != sorted(percentages):
                        raise SystemExit(f"NAM AudioWorklet {label} {field} percentiles are unordered.")
                    exceedances = timing.get("budgetExceedances")
                    if not isinstance(exceedances, int) or not 0 <= exceedances <= 5000:
                        raise SystemExit(f"NAM AudioWorklet {label} {field} omitted budget exceedance counts.")
                if expected_handles == 2:
                    second = run.get("secondHandleCall")
                    if not isinstance(second, dict) or second.get("measuredCalls") != 5000:
                        raise SystemExit("NAM AudioWorklet two-handle run omitted second-handle timings.")
                memory = run.get("memory")
                if not isinstance(memory, dict):
                    raise SystemExit(f"NAM AudioWorklet {label} run omitted memory measurements.")
                pair_only_memory = {
                    "firstPairModelLowerBoundBytes",
                    "secondPairModelLowerBoundBytes",
                    "pairedModelLowerBoundSumBytes",
                }
                for key, value in memory.items():
                    if not key.endswith("Bytes"):
                        continue
                    if not isinstance(value, int) or value < 0:
                        raise SystemExit(f"NAM AudioWorklet {label} run has invalid memory measurement {key}.")
                    if expected_handles == 1 and key in pair_only_memory:
                        if value != 0:
                            raise SystemExit(f"NAM AudioWorklet {label} unexpectedly reported paired-handle memory in {key}.")
                    elif value == 0:
                        raise SystemExit(f"NAM AudioWorklet {label} run has invalid memory measurement {key}.")

            validate_run("single-model baseline", report.get("singleModelBaseline"), 1)
            validate_run("two-model serial", report.get("twoModelSerial"), 2)
            if report["twoModelSerial"].get("sameLocalModelInBothHandles") is not True:
                raise SystemExit("NAM AudioWorklet two-model run did not identify its same-model fixture.")
            if not ProbeWebHandler.request_paths or "/web/nam_runtime_audio_worklet_probe_processor.mjs" not in ProbeWebHandler.request_paths:
                raise SystemExit("HeadlessChrome did not load the test-only AudioWorklet processor module.")
            for label, run in (("single", report["singleModelBaseline"]), ("pair", report["twoModelSerial"])):
                clock = run["audioClock"]
                print(f"{label}: 2.667 ms block budget; process p50/p95/p99/max="
                      f"{run['namProcess']['p50Ms']:.4f}/{run['namProcess']['p95Ms']:.4f}/"
                      f"{run['namProcess']['p99Ms']:.4f}/{run['namProcess']['maxMs']:.4f} ms; "
                      f"callback p50/p95/p99/max="
                      f"{run['fullAudioWorkletCallback']['p50Ms']:.4f}/"
                      f"{run['fullAudioWorkletCallback']['p95Ms']:.4f}/"
                      f"{run['fullAudioWorkletCallback']['p99Ms']:.4f}/"
                      f"{run['fullAudioWorkletCallback']['maxMs']:.4f} ms; "
                      f"callback budget exceedances={run['callbackBudgetExceedances']}/5000; "
                      f"missed quanta={clock['missedQuanta']}; frame gaps={clock['currentFrameGaps']}; "
                      f"WASM heap after models={run['memory'].get('wasmLinearBytesAfterBothPairModelsLoad', run['memory'].get('wasmLinearBytesAfterSingleModelLoad'))} bytes")
            print(f"Per-call timer: {runtime_ready['timingClock']}; minimum observed step="
                  f"{runtime_ready['timingClockMinimumObservedStepMs']} ms (sub-millisecond percentiles are unreliable).")
            print("NAM AudioWorklet one/two-handle measurement completed. This test does not establish production multi-NAM graph support or physical-device gapless safety.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def nam_chain_browser_test() -> None:
    """Exercise transactional NAM loading and Float32 chain processing in production Wasm."""
    module_js = ROOT / "build" / "web" / "tabletfx_wasm.js"
    harness_html = ROOT / "web" / "nam_chain_runtime_test.html"
    harness_module = ROOT / "web" / "nam_chain_runtime_test.mjs"
    model = ROOT / "third_party" / "NeuralAmpModelerCore" / "example_models" / "A2.nam"
    audio = (
        ROOT / "testdata" / "reference_audio" / "guitar-techs-p3-music"
        / "P3_music" / "audio" / "directinput" / "directinput_01.wav"
    )
    for path in (module_js, harness_html, harness_module, model, audio):
        if not path.is_file():
            raise SystemExit(f"Production NAM chain browser-test input is missing: {path}")
    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-nam-chain`")

    class NamChainWebHandler(LocalWebHandler):
        request_paths: list[str] = []

    server = ThreadingHTTPServer(("127.0.0.1", 0), NamChainWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-nam-chain-") as temp_name:
            temp_dir = Path(temp_name)
            NamChainWebHandler.request_paths = []
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                f"http://127.0.0.1:{server.server_port}/web/nam_chain_runtime_test.html",
                temp_dir / "chrome-stderr.log",
                post_test_expression="(()=>document.querySelector('#browser-test-report')?.textContent||'')()",
                post_test_report_key="namChain",
                timeout_seconds=150,
                fake_media_devices=False,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            allowed_paths = {
                "/web/nam_chain_runtime_test.html",
                "/web/nam_chain_runtime_test.mjs",
                "/build/web/tabletfx_wasm.js",
                "/build/web/tabletfx_wasm.wasm",
                "/third_party/NeuralAmpModelerCore/example_models/A2.nam",
                "/testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav",
                "/favicon.ico",
            }
            unexpected_paths = sorted(set(NamChainWebHandler.request_paths) - allowed_paths)
            print("Same-origin browser requests: " + json.dumps(NamChainWebHandler.request_paths))
            if unexpected_paths:
                raise SystemExit("Production NAM chain test made unexpected local requests: "
                                 + ", ".join(unexpected_paths))
            if result.get("status") != "passed":
                raise SystemExit("Production WASM NAM chain regression failed.")
            print("Production WASM NAM C API, transactional rejection, state, Float32 output, and stage timing passed.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def jam_tracks_browser_test() -> None:
    """Test the local-only JAM backing-track library in isolated Chrome."""
    production_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    if 'id="jam-tracks"' not in production_html or 'src="/web/jam_tracks.mjs"' not in production_html:
        raise SystemExit("Production web/index.html is missing the JAM player mount point or module.")

    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-jam-tracks`")

    LocalWebHandler.test_files = {}
    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-jam-tracks-test-") as temp_name:
            temp_dir = Path(temp_name)
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                f"http://127.0.0.1:{server.server_port}/web/jam_tracks_test.html",
                temp_dir / "chrome-stderr.log",
                timeout_seconds=30,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("JAM backing-track browser test failed.")
            print("JAM backing-track browser test passed with local-only audio and no guitar DSP changes.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def pedal_skins_browser_test() -> None:
    """Exercise bounded local user skins on the production effect-row UI."""
    production_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    required_mounts = (
        'data-pedal-skin-ui',
        'id="pedal-skin-effect"',
        'id="pedal-skin-file"',
        'id="pedal-skin-apply"',
        'id="pedal-skin-clear"',
        'id="pedal-skin-geometry"',
        'id="pedal-skin-geometry-reset"',
        'id="pedal-skin-preview"',
        'id="pedal-skin-preview-stage"',
        'id="pedal-skin-preview-overlays"',
        'src="/web/pedal_skins_ui.mjs"',
    )
    missing_mounts = [marker for marker in required_mounts if marker not in production_html]
    if missing_mounts:
        raise SystemExit("The production pedal-skin UI is missing: " + ", ".join(missing_mounts))

    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-pedal-skins`")

    LocalWebHandler.test_files = {}
    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-pedal-skins-test-") as temp_name:
            temp_dir = Path(temp_name)
            url = f"http://127.0.0.1:{server.server_port}/web/pedal_skins_test.html"
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                url,
                temp_dir / "chrome-stderr.log",
                timeout_seconds=25,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            allowed_paths = {
                "/web/pedal_skins_test.html",
                "/web/style.css",
                "/web/pedal_skins_ui.mjs",
                "/web/pedal_skins.mjs",
                "/web/pedal_skins_browser_test.mjs",
                "/favicon.ico",
            }
            unexpected_paths = sorted(set(LocalWebHandler.request_paths) - allowed_paths)
            print("Local pedal-skin browser requests: " + json.dumps(LocalWebHandler.request_paths))
            if unexpected_paths:
                raise SystemExit("The local pedal-skin test made unexpected requests: "
                                 + ", ".join(unexpected_paths))
            if result.get("status") != "passed":
                raise SystemExit("Pedal-skin browser test failed.")
            print("Pedal skins passed local import, normalized geometry, reload, bounds, fallback, removal, and audio-isolation checks.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def onboarding_browser_test() -> None:
    """Test the local first-run setup dialog in an isolated Chrome profile."""
    production_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    for required in (
        'id="audio-setup-open"',
        'data-locale-key="audio.openFile"',
        'data-locale-key="audio.playProcessed"',
        'data-locale-key="processor.category"',
        'data-locale-key="processor.category.all"',
        'data-locale-placeholder="processor.searchPlaceholder"',
        'data-locale-key="preset.libraryTitle"',
        'data-locale-key="preset.save"',
        'src="/web/onboarding.js"',
    ):
        if required not in production_html:
            raise SystemExit(f"Production web/index.html is missing localization binding {required}.")

    locale_keys = set(re.findall(
        r'data-locale-(?:key|aria-label|title|placeholder)="([^"]+)"',
        production_html,
    ))
    for locale in ("en", "id"):
        pack_path = ROOT / "web" / "locales" / f"{locale}.json"
        pack = json.loads(pack_path.read_text(encoding="utf-8"))
        missing = sorted(key for key in locale_keys if key not in pack.get("messages", {}))
        if missing:
            raise SystemExit(f"Built-in {locale} locale pack is missing production keys: {missing}.")

    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-onboarding`")

    LocalWebHandler.test_files = {}
    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-onboarding-test-") as temp_name:
            temp_dir = Path(temp_name)
            url = f"http://127.0.0.1:{server.server_port}/web/onboarding_test.html"
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                url,
                temp_dir / "chrome-stderr.log",
                timeout_seconds=20,
                drive_keyboard_waits=True,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("First-run onboarding browser test failed.")
            print("First-run onboarding passed keyboard, persistence, and audio-isolation checks.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def diagnostics_browser_test() -> None:
    """Test explicit, local-only diagnostic preview and export in Chrome."""
    production_page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    required_mounts = (
        'id="local-diagnostics"',
        'id="diagnostics-include-device"',
        'id="diagnostics-include-controls"',
        'id="diagnostics-include-preset"',
        'id="diagnostics-preview"',
        'id="diagnostics-download"',
        'id="diagnostics-preview-content"',
        'src="/web/diagnostics.js"',
    )
    missing_mounts = [marker for marker in required_mounts if marker not in production_page]
    app_source = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    if "publishBrowserPresetDiagnosticSummary(documentValue)" not in app_source:
        missing_mounts.append("validated browser preset summary event")
    if missing_mounts:
        raise SystemExit("The production diagnostics panel is missing required markup: "
                         + ", ".join(missing_mounts))

    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-diagnostics`")

    LocalWebHandler.test_files = {}
    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    temp_dir = Path(tempfile.mkdtemp(prefix="multifx-diagnostics-test-"))
    try:
        url = f"http://127.0.0.1:{server.server_port}/web/diagnostics_test.html"
        result, chrome_log = run_chrome_page(
            chrome,
            temp_dir / "chrome-profile",
            url,
            temp_dir / "chrome-stderr.log",
            timeout_seconds=20,
        )
        print(json.dumps(result, indent=2))
        if chrome_log:
            print("Chrome stderr tail:")
            print(chrome_log)
        if result.get("status") != "passed":
            raise SystemExit("Local diagnostic export browser test failed.")
        print("Local diagnostic preview and export passed privacy, consent, and audio-isolation checks.")
        integration_url = f"http://127.0.0.1:{server.server_port}/web/index.html?selftest=diagnostics-preset"
        integration_result, integration_log = run_chrome_page(
            chrome,
            temp_dir / "production-profile",
            integration_url,
            temp_dir / "production-chrome-stderr.log",
            timeout_seconds=20,
        )
        print(json.dumps(integration_result, indent=2))
        if integration_log:
            print("Production Chrome stderr tail:")
            print(integration_log)
        if integration_result.get("status") != "passed":
            raise SystemExit("Validated preset diagnostic integration test failed.")
        print("Production preset validation, privacy projection, and reviewed report integration passed.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)
        shutil.rmtree(temp_dir, ignore_errors=True)


def scene_share_browser_test() -> None:
    """Test local-only reviewed scene sharing and dependency checks in Chrome."""
    production_page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    required_mounts = (
        'id="scene-share-preview"',
        'id="scene-share-reviewed"',
        'id="scene-share-download"',
        'id="scene-share-import-file"',
        'src="/web/scene_share.js"',
    )
    missing_mounts = [marker for marker in required_mounts if marker not in production_page]
    if missing_mounts:
        raise SystemExit("The production scene-sharing controls are missing: "
                         + ", ".join(missing_mounts))

    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-scene-share`")

    LocalWebHandler.test_files = {}
    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-scene-share-test-") as temp_name:
            temp_dir = Path(temp_name)
            url = f"http://127.0.0.1:{server.server_port}/web/scene_share_test.html"
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                url,
                temp_dir / "chrome-stderr.log",
                timeout_seconds=20,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("Local scene-sharing browser test failed.")
            print("Local scene-sharing passed privacy, review, dependency, import, and audio-isolation checks.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def check_linux_share(chrome: str, directory: Path, url: str) -> None:
    # Each import needs a fresh Chrome profile and DevToolsActivePort.
    for mode in ("export", "export-dynamics", "export-delays", "export-extended"):
        check_share_fixture(chrome, directory / mode, url, mode)


def check_share_fixture(chrome: str, directory: Path, url: str, mode: str) -> None:
    directory.mkdir()
    def browser(mode: str, fragment: str = "") -> dict:
        result, _ = run_chrome_page(chrome, directory / mode, url + "?" + mode + fragment,
                                    directory / (mode + ".log"), timeout_seconds=20)
        if result.get("status") != "passed":
            raise RuntimeError(result.get("text"))
        return json.loads(result["text"])


    host = ROOT / "build/linux-jack-host/tabletfx_linux_jack_host"
    source = directory / "browser.json"
    preset = directory / "native.preset.json"
    returned = directory / "returned.json"
    original = browser(mode)
    source.write_text(json.dumps(original), encoding="utf-8")
    subprocess.run([host, "--preset-share-import", source, preset], check=True)
    subprocess.run([host, "--preset-share-export", preset, returned], check=True)
    restored = browser("import", "#" + quote(returned.read_text(encoding="utf-8")))
    # These two non-binary decimals in the fixture use native float32 output controls.
    expected = original["preset"]
    # The native host writes the currently supported schema on import. Earlier
    # fixtures remain readable, but their returned documents use schema v13.
    expected["schema_version"] = 13
    for entry in (expected, expected["scenes"][0]):
        output = entry["output_dsp"]
        for controls, key in ((output["modulation"]["voices"]["phaser"], "rate_hz"),
                              (output["reverb"], "time_seconds")):
            controls[key] = struct.unpack("f", struct.pack("f", controls[key]))[0]
    if restored != expected:
        raise AssertionError("Browser/native round trip changed the instrument rig")
    if mode == "export-extended":
        print("Browser → Linux → browser passed: Auto-Swell Delay, Shuffling Looper, Ten-Tap Delay, Auto-Pan, Megatap Delay, De-Esser, Dual-Engine Distortion, Vibe, Multi-Delay, Porta Preamp, Pitch Sequence, Rhythm Tap Delay, Plex Matrix Delay, Poly Pitch Drop Tune and scene")
        return
    if mode == "export-delays":
        print("Browser → Linux → browser passed: Filtered Delay, Sweep Delay, Formant Filter, Dimension Chorus, Triple-Double Chorus, Four-band Resonator, Diatonic Harmonizer, Pitch Arpeggiator, Note Generator, Grain Delay, Pitch Feedback Delay, Feedback Generator, Shimmer Reverb, IR-free Convolution Reverb, Phrase Looper, Stereo Enhancer, Resonant Delay, Harmonic Tremolo and scene")
        return
    if mode == "export-dynamics":
        print("Browser → Linux → browser passed: Low-pass, High-pass, Noise Gate, boost, pedal wah, bass EQ, five-band EQ, notch, Bit Crusher, Harmonic Resonator, Auto Swell, Rotary Speaker, Ring Modulator, Rhythmic Slicer, Step Filter, Reverse Delay, Ducking Delay, Modulated Delay and scene")
        return
    print("Browser → Linux → browser passed: organ, tilt, delay, parametric EQ, AM Ring Mod, Vibrato, Chorus, Flanger, Phaser, Tremolo, Pedal, Optical and FET compressors, Treble Booster, Mice Distortion, pick burst, cabinet FIR, bass softener and scene")


def preset_share_browser_test(*, linux: bool = False) -> None:
    """Test reviewed, local-only sharing for the supported native preset subset."""
    production_page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    app_source = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    required_mounts = (
        'id="preset-share-preview-button"',
        'id="preset-share-review"',
        'id="preset-share-download"',
        'id="preset-share-import-file"',
        'src="/web/preset_share.js"',
    )
    missing_mounts = [marker for marker in required_mounts if marker not in production_page]
    if missing_mounts:
        raise SystemExit("The production preset-sharing controls are missing: "
                         + ", ".join(missing_mounts))
    if 'multifx-browser-preset-loaded' not in app_source:
        raise SystemExit("The native browser preset validation event is not wired.")

    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-preset-share`")

    LocalWebHandler.test_files = {}
    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-preset-share-test-") as temp_name:
            temp_dir = Path(temp_name)
            url = f"http://127.0.0.1:{server.server_port}/web/preset_share_test.html"
            if linux:
                check_linux_share(chrome, temp_dir, url)
                return
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                url,
                temp_dir / "chrome-stderr.log",
                timeout_seconds=20,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("Local preset-sharing browser test failed.")
            print("Local preset sharing passed privacy, review, dependency, import, and audio-isolation checks.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def preset_library_browser_test() -> None:
    """Test bounded, persistent browser-local preset storage and explicit apply."""
    production_page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    app_source = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    required_mounts = (
        'id="preset-library-name"',
        'id="preset-library-save"',
        'id="preset-library-include-nam"',
        'id="preset-library-select"',
        'id="preset-library-open"',
        'id="preset-library-restore-nam"',
        'id="preset-library-delete"',
        'id="preset-library-nam-pack-files"',
        'id="preset-library-import-nam-pack"',
        'id="preset-library-nam-pack-select"',
        'id="preset-library-delete-nam-pack"',
        'id="preset-library-nam-model-select"',
        'id="preset-library-load-nam-model"',
        'id="preset-library-assign-nam-name"',
        'id="preset-library-assign-nam-origin"',
        'id="preset-library-assign-nam-license"',
        'id="preset-library-assign-nam-attribution"',
        'id="preset-library-assign-nam"',
        'src="/web/preset_library.js"',
    )
    missing_mounts = [marker for marker in required_mounts if marker not in production_page]
    if missing_mounts:
        raise SystemExit("The production local preset library is missing: "
                         + ", ".join(missing_mounts))
    if 'multifx-browser-preset-loaded' not in app_source:
        raise SystemExit("The native browser preset validation event is not wired.")
    if 'multifx-browser-nam-model-loaded' not in app_source or \
            'multifx-browser-nam-model-load-failed' not in app_source:
        raise SystemExit("The production NAM model library events are not wired.")
    if 'multifx-browser-midi-preset-recall-ready' not in app_source or \
            'multifx-midi-preset-recall' not in (ROOT / "web" / "preset_library.js").read_text(encoding="utf-8"):
        raise SystemExit("The production MIDI Program Change preset-recall route is not wired.")

    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-preset-library`")

    LocalWebHandler.test_files = {}
    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-preset-library-test-") as temp_name:
            temp_dir = Path(temp_name)
            url = f"http://127.0.0.1:{server.server_port}/web/preset_library_test.html"
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                url,
                temp_dir / "chrome-stderr.log",
                timeout_seconds=30,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("Local preset-library browser test failed.")
            print("Local preset library passed reload persistence, bounds, review, and audio-isolation checks.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def preset_stage_editor_browser_test() -> None:
    """Exercise loaded-copy stage removal and local preset persistence."""
    production_page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    app_source = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    required_mounts = (
        'id="browser-preset-stage"',
        'id="browser-preset-add-effect"',
        'id="browser-preset-add-stage"',
        'id="browser-preset-remove-stage"',
        'id="browser-preset-undo"',
        'id="browser-preset-redo"',
        'id="browser-preset-reset"',
        'id="browser-preset-edit-state"',
        'id="browser-preset-apply"',
        'id="preset-library-save"',
        'id="preset-library-open"',
    )
    missing_mounts = [marker for marker in required_mounts if marker not in production_page]
    if 'selftestMode === "preset-stage-editor"' not in app_source:
        missing_mounts.append("production preset stage editor browser self-test")
    if missing_mounts:
        raise SystemExit("The production preset stage editor is missing: "
                         + ", ".join(missing_mounts))

    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-preset-stage-editor`")

    LocalWebHandler.test_files = {}
    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-preset-stage-editor-test-") as temp_name:
            temp_dir = Path(temp_name)
            url = f"http://127.0.0.1:{server.server_port}/web/index.html?selftest=preset-stage-editor"
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                url,
                temp_dir / "chrome-stderr.log",
                timeout_seconds=30,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("Local preset stage editor browser test failed.")
            print("Preset stage editing passed canonical insertion, copy-only NAM-slot swap, per-stage NAM base/scene edit save/reopen, exact-hash rejection, stable scene bindings, removal/reference cleanup, local-library persistence, and copy-only reset with dirty feedback.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def session_project_store_browser_test() -> None:
    """Exercise session-project IndexedDB persistence in a real browser."""
    required_files = (
        ROOT / "web" / "session_project_store_test.html",
        ROOT / "web" / "session_project_store_browser_test.mjs",
        ROOT / "web" / "session_project_store.mjs",
    )
    missing = [str(path.relative_to(ROOT)) for path in required_files if not path.is_file()]
    if missing:
        raise SystemExit("Session-project browser test files are missing: " + ", ".join(missing))
    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-session-project-store`")

    LocalWebHandler.test_files = {}
    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-session-project-store-test-") as temp_name:
            temp_dir = Path(temp_name)
            url = f"http://127.0.0.1:{server.server_port}/web/session_project_store_test.html"
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                url,
                temp_dir / "chrome-stderr.log",
                timeout_seconds=20,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("Local session-project store browser test failed.")
            print("Session-project IndexedDB save/reopen, validation, atomic rejection, and cleanup passed.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def session_project_editor_browser_test() -> None:
    """Exercise the local session-editor flow against real browser IndexedDB."""
    required_files = (
        ROOT / "web" / "session_project_editor.html",
        ROOT / "web" / "session_project_editor_test.html",
        ROOT / "web" / "session_project_editor_browser_test.mjs",
        ROOT / "web" / "session_project_editor.mjs",
        ROOT / "web" / "session_project_mix.mjs",
        ROOT / "web" / "session_project_store.mjs",
    )
    missing = [str(path.relative_to(ROOT)) for path in required_files if not path.is_file()]
    if missing:
        raise SystemExit("Session-editor browser test files are missing: " + ", ".join(missing))
    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-session-project-editor`")

    LocalWebHandler.test_files = {}
    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-session-project-editor-test-") as temp_name:
            temp_dir = Path(temp_name)
            url = f"http://127.0.0.1:{server.server_port}/web/session_project_editor_test.html"
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                url,
                temp_dir / "chrome-stderr.log",
                timeout_seconds=20,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("Local session-editor browser test failed.")
            print("Session editor import, autosave, conflict rejection, and reload passed.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def midi_controller_browser_test() -> None:
    """Exercise the production Web MIDI controls against a synthetic input."""
    production_page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    controller_source = (ROOT / "web" / "midi_controller.mjs").read_text(encoding="utf-8")
    required_markers = (
        'data-multifx-midi-controller',
        'id="midi-controller-connect"',
        'id="midi-controller-input"',
        'id="midi-controller-effect"',
        'id="midi-controller-learn"',
        'id="midi-controller-bindings"',
        'id="midi-controller-preset"',
        'id="midi-controller-learn-program"',
        'id="midi-controller-program-bindings"',
        'src="/web/midi_controller_ui.mjs"',
    )
    missing = [marker for marker in required_markers if marker not in production_page]
    if missing:
        raise SystemExit("The production Web MIDI controller is missing: " + ", ".join(missing))
    if 'requestMIDIAccess({ sysex: false })' not in controller_source:
        raise SystemExit("The Web MIDI controller must request access without SysEx.")

    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-midi-controller`")

    LocalWebHandler.test_files = {}
    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-midi-controller-test-") as temp_name:
            temp_dir = Path(temp_name)
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                f"http://127.0.0.1:{server.server_port}/web/midi_controller_test.html",
                temp_dir / "chrome-stderr.log",
                timeout_seconds=15,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("Local Web MIDI controller test failed.")
            print("Web MIDI UI passed device selection, CC toggle and Program Change Learn/recall checks.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def cabinet_ir_library_browser_test() -> None:
    """Test local Cabinet IR indexing, integrity, and reload restoration."""
    production_page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    app_source = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    library_source = (ROOT / "web" / "cabinet_ir_library.js").read_text(encoding="utf-8")
    required_mounts = (
        'id="cabinet-ir-library-file"',
        'id="cabinet-ir-library-import"',
        'id="cabinet-ir-library-refresh"',
        'id="cabinet-ir-library-select"',
        'id="cabinet-ir-library-load"',
        'id="cabinet-ir-library-forget"',
        'src="/web/cabinet_ir_library.js"',
    )
    missing_mounts = [marker for marker in required_mounts if marker not in production_page]
    if missing_mounts:
        raise SystemExit("The production Cabinet IR library is missing: "
                         + ", ".join(missing_mounts))
    for marker in (
        'multifx-cabinet-ir-library-load',
        'Stop playback before loading a Cabinet IR from the library.',
    ):
        if marker not in app_source:
            raise SystemExit("The production Cabinet IR library app bridge is missing: " + marker)
    for marker in (
        'asset_index',
        'SHA-256',
        'MAX_TOTAL_BYTES',
        'multifx-cabinet-ir-library-load-result',
    ):
        if marker not in library_source:
            raise SystemExit("The Cabinet IR library integrity contract is missing: " + marker)

    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-cabinet-ir-library`")

    LocalWebHandler.test_files = {}
    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-cabinet-ir-library-test-") as temp_name:
            temp_dir = Path(temp_name)
            url = f"http://127.0.0.1:{server.server_port}/web/cabinet_ir_library_test.html"
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                url,
                temp_dir / "chrome-stderr.log",
                timeout_seconds=30,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("Local Cabinet IR library browser test failed.")
            print("Cabinet IR library passed local import, integrity, reload, and deletion checks.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def learn_notebook_browser_test() -> None:
    """Test the local LEARN notebook without audio, catalog, or network access."""
    production_page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    required_mounts = (
        'id="learn-notebook"',
        'src="/web/learn_notebook.js"',
    )
    missing_mounts = [marker for marker in required_mounts if marker not in production_page]
    if missing_mounts:
        raise SystemExit("The production LEARN panel is missing: "
                         + ", ".join(missing_mounts))

    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-learn-notebook`")

    LocalWebHandler.test_files = {}
    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-learn-notebook-test-") as temp_name:
            temp_dir = Path(temp_name)
            url = f"http://127.0.0.1:{server.server_port}/web/learn_notebook_test.html"
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                url,
                temp_dir / "chrome-stderr.log",
                timeout_seconds=20,
                drive_keyboard_waits=True,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("Local LEARN notebook browser test failed.")
            print("LEARN notebook browser test passed with local storage and no DSP/network work.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def practice_loop_browser_test() -> None:
    """Verify local-file A–B looping through the production browser player."""
    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-practice-loop`")

    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-practice-loop-test-") as temp_name:
            temp_dir = Path(temp_name)
            url = (
                f"http://127.0.0.1:{server.server_port}/web/index.html"
                "?selftest=practice-loop"
            )
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                url,
                temp_dir / "chrome-stderr.log",
                timeout_seconds=45,
                fake_media_devices=False,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("Local-file A–B practice-loop browser test failed.")
            print("A–B loop reused one source and Worklet across native loop boundaries.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def ui_workspace_browser_test() -> None:
    """Check the production entry flow, workspace jumps, and optional disclosures."""
    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-ui-workspace`")

    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-ui-workspace-test-") as temp_name:
            temp_dir = Path(temp_name)
            url = f"http://127.0.0.1:{server.server_port}/web/index.html?selftest=ui-workspace"
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                url,
                temp_dir / "chrome-stderr.log",
                timeout_seconds=20,
                fake_media_devices=False,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("Browser workspace entry-flow test failed.")
            print("Local audio, practice placement, collapsed optional tools, and rig navigation passed.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def drive_ui14f53_touch(sock, stream, command_id: int, status: str) -> int:
    """Send a trusted mobile touch to the compact Add/Keep review control."""
    if status == "ui14f53-search-text":
        cdp_call(sock, stream, command_id, "Input.insertText", {"text": "vibrato"})
        return command_id + 1

    selectors = {
        "ui14f53-touch-block": '#active-rig-effects [data-focus-effect="6"]',
        "ui14f53-touch-open-add": "#rig-editor-replace",
        "ui14f53-touch-source": "#rig-change-source",
        "ui14f53-touch-search": "#rig-change-search",
        "ui14f53-touch-target": "#rig-change-target",
        "ui14f53-touch-preview": "#rig-change-preview",
        "ui14f53-touch-keep": "#rig-change-keep",
        "ui14f53-touch-edit-next": "#rig-next-editor",
        "ui14f54-rate-drag": "#vibrato-rate-hz",
        "ui14f55-touch-bypass": '[data-bypass-effect="9"]',
        "ui14f55-touch-enable": '[data-resume-block="9"]',
    }
    selector = selectors.get(status)
    if selector is None:
        raise ValueError(f"unexpected UI-14f53 touch status: {status}")
    point_response = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
        "expression": (
            "(()=>{const element=document.querySelector(" + json.dumps(selector) + ");"
            "if(!element||!element.checkVisibility())return null;"
            "const rect=element.getBoundingClientRect();"
            "return {x:rect.left+rect.width/2,y:rect.top+rect.height/2,left:rect.left,"
            "width:rect.width,height:rect.height,min:Number(element.min),max:Number(element.max),"
            "value:Number(element.value)}})()"
        ),
        "returnByValue": True,
    })
    command_id += 1
    point = point_response.get("result", {}).get("result", {}).get("value")
    if not isinstance(point, dict) or point.get("width", 0) < 1 or point.get("height", 0) < 1:
        raise RuntimeError(f"UI-14f53 touch target is missing or not visible: {selector}")

    cdp_call(sock, stream, command_id, "Emulation.setTouchEmulationEnabled", {
        "enabled": True, "maxTouchPoints": 1,
    })
    command_id += 1
    if status == "ui14f54-rate-drag":
        minimum = float(point.get("min", 0.1))
        maximum = float(point.get("max", 10))
        current = float(point.get("value", 5))
        start_fraction = (current - minimum) / (maximum - minimum)
        start_x = point["left"] + point["width"] * start_fraction
        end_x = point["left"] + point["width"] * 0.78
        def finger(x):
            return {"id": 0, "x": x, "y": point["y"], "radiusX": 5, "radiusY": 5, "force": 1}
        cdp_call(sock, stream, command_id, "Input.dispatchTouchEvent", {
            "type": "touchStart", "touchPoints": [finger(start_x)],
        })
        command_id += 1
        cdp_call(sock, stream, command_id, "Input.dispatchTouchEvent", {
            "type": "touchMove", "touchPoints": [finger(start_x + (end_x - start_x) * 0.5)],
        })
        command_id += 1
        cdp_call(sock, stream, command_id, "Input.dispatchTouchEvent", {
            "type": "touchMove", "touchPoints": [finger(end_x)],
        })
        command_id += 1
        cdp_call(sock, stream, command_id, "Input.dispatchTouchEvent", {
            "type": "touchEnd", "touchPoints": [],
        })
        command_id += 1
    else:
        cdp_call(sock, stream, command_id, "Input.dispatchTouchEvent", {
            "type": "touchStart",
            "touchPoints": [{"id": 0, "x": point["x"], "y": point["y"], "radiusX": 4, "radiusY": 4, "force": 1}],
        })
        command_id += 1
        cdp_call(sock, stream, command_id, "Input.dispatchTouchEvent", {
            "type": "touchEnd", "touchPoints": [],
        })
        command_id += 1
    cdp_call(sock, stream, command_id, "Emulation.setTouchEmulationEnabled", {"enabled": False})
    command_id += 1

    if status in {"ui14f53-touch-source", "ui14f53-touch-target"}:
        select_value = "" if status == "ui14f53-touch-source" else "19"
        response = cdp_call(sock, stream, command_id, "Runtime.evaluate", {
            "expression": (
                "(()=>{const select=document.querySelector(" + json.dumps(selector) + ");"
                "return select?[...select.options].findIndex(option=>option.value===" +
                json.dumps(select_value) + "):null})()"
            ),
            "returnByValue": True,
        })
        command_id += 1
        option_index = response.get("result", {}).get("result", {}).get("value")
        if not isinstance(option_index, int) or option_index < 0:
            raise RuntimeError(f"UI-14f53 native selection lacks option {select_value!r} in {selector}")
        keys = [("Home", "Home", 36), *([("ArrowDown", "ArrowDown", 40)] * option_index),
                ("Enter", "Enter", 13)]
        for key, code, virtual_key in keys:
            for event_type in ("keyDown", "keyUp"):
                cdp_call(sock, stream, command_id, "Input.dispatchKeyEvent", {
                    "type": event_type,
                    "key": key,
                    "code": code,
                    "text": "\r" if key == "Enter" and event_type == "keyDown" else "",
                    "windowsVirtualKeyCode": virtual_key,
                    "nativeVirtualKeyCode": virtual_key,
                })
                command_id += 1

    cdp_call(sock, stream, command_id, "Runtime.evaluate", {
        "expression": "document.querySelector('#browser-test-result').dataset.status='released'",
    })
    return command_id + 1


def drive_rig_drag(sock, stream, command_id: int, status: str) -> int:
    """Use browser hit testing and real pointer capture, including touch cancellation."""
    def call(method, params):
        nonlocal command_id
        result = cdp_call(sock, stream, command_id, method, params)
        command_id += 1
        return result

    if status == "drag-edge":
        compact_touch_review = os.environ.get("UI14F56_COMPACT_TOUCH_RIG_REORDER_REVIEW") == "1"
        call("Emulation.setDeviceMetricsOverride", {
            "width": 320 if compact_touch_review else 390,
            "height": 700 if compact_touch_review else 690,
            "mobile": True, "deviceScaleFactor": 1,
        })
        call("Runtime.evaluate", {
            "expression": "document.getElementById('active-rig-title').scrollIntoView({block:'start'})",
        })
    target = {"drag-blocked": 94, "drag-touch": 9}.get(status, 6)
    points = call("Runtime.evaluate", {
        "expression": f"""['[data-focus-effect="10"] .rig-grip', '[data-focus-effect="{target}"]']
            .map(selector => {{
              const rect = document.querySelector(selector).getBoundingClientRect();
              return {{ x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 }};
            }})""",
        "returnByValue": True,
    })["result"]["result"]["value"]
    start, end = points
    if status == "drag-edge":
        edge_start = call("Runtime.evaluate", {"expression": "scrollY"})["result"]["result"]["value"]
        end = {"x": start["x"], "y": 684}
    if status in {"drag-touch", "drag-cancel", "drag-edge"}:
        call("Emulation.setTouchEmulationEnabled", {"enabled": True})
        call("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [start]})
        call("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [end]})
        if status == "drag-touch" and os.environ.get("UI14F56_COMPACT_TOUCH_RIG_REORDER_REVIEW") == "1":
            feedback = call("Runtime.evaluate", {
                "expression": """(()=>{const drop=document.querySelector('[data-focus-effect="9"]');
                  const grip=document.querySelector('[data-focus-effect="10"] .rig-grip');
                  const rect=drop?.getBoundingClientRect();
                  const nav=document.querySelector('.workspace-nav')?.getBoundingClientRect();
                  const value={dropAfter:drop?.classList.contains('drop-after')||false,
                    dragTarget:drop?.classList.contains('drag-target')||false,
                    shadow:drop?getComputedStyle(drop).boxShadow:'none',
                    background:drop?getComputedStyle(drop).backgroundColor:'',
                    viewportWidth:innerWidth,viewportHeight:innerHeight,
                    pageWidth:document.documentElement.scrollWidth,
                    targetLeft:rect?.left??-1,targetRight:rect?.right??-1,
                    targetTop:rect?.top??-1,targetBottom:rect?.bottom??-1,
                    navigationBottom:nav?.bottom??-1,
                    gripWidth:grip?.getBoundingClientRect().width??0,
                    gripHeight:grip?.getBoundingClientRect().height??0};
                  window.__ui14f56TouchFeedback=value;return value})()""",
                "returnByValue": True,
            }).get("result", {}).get("result", {}).get("value", {})
            if (feedback.get("viewportWidth") != 320 or feedback.get("viewportHeight") != 700 or
                    feedback.get("pageWidth", 0) > 321 or not feedback.get("dragTarget") or
                    not feedback.get("dropAfter") or feedback.get("shadow") == "none" or
                    "inset" not in feedback.get("shadow", "") or
                    feedback.get("background") != "rgb(36, 88, 73)" or
                    feedback.get("targetLeft", -1) < 0 or feedback.get("targetRight", 321) > 320 or
                    feedback.get("targetTop", -1) < feedback.get("navigationBottom", 701) or
                    feedback.get("targetBottom", 701) > 700 or
                    feedback.get("gripWidth", 0) < 44 or feedback.get("gripHeight", 0) < 44):
                raise RuntimeError("Compact touch drag did not show a visible, in-viewport signal-order insertion marker: "
                                   + json.dumps(feedback))
            screenshot_path_text = os.environ.get("UI14F56_TOUCH_INSERTION_SCREENSHOT", "")
            if screenshot_path_text:
                screenshot_path = Path(screenshot_path_text).expanduser().resolve()
                if (screenshot_path.is_relative_to(ROOT) or screenshot_path.exists() or
                        not screenshot_path.parent.is_dir()):
                    raise RuntimeError("Compact touch insertion screenshot path is not a new external file: "
                                       + str(screenshot_path))
                screenshot = call("Page.captureScreenshot", {
                    "format": "png", "fromSurface": True, "captureBeyondViewport": False,
                }).get("result", {}).get("data")
                if not isinstance(screenshot, str):
                    raise RuntimeError("Chrome did not return the compact touch insertion screenshot.")
                screenshot_bytes = write_review_screenshot(screenshot_path, screenshot, 320, 700)
                print(f"UI review screenshot captured during touch reorder: {screenshot_path} "
                      f"(320x700, {screenshot_bytes} bytes)", flush=True)
        if status == "drag-edge":
            time.sleep(0.25)
            edge_end = call("Runtime.evaluate", {"expression": "scrollY"})["result"]["result"]["value"]
            if edge_end <= edge_start:
                raise RuntimeError("Holding the touch near the bottom did not scroll the rig.")
        call("Input.dispatchTouchEvent", {
            "type": "touchEnd" if status == "drag-touch" else "touchCancel", "touchPoints": [],
        })
        call("Emulation.setTouchEmulationEnabled", {"enabled": False})
    else:
        for kind, point in [("mousePressed", start), ("mouseMoved", end), ("mouseReleased", end)]:
            call("Input.dispatchMouseEvent", {
                **point, "type": kind, "button": "left", "clickCount": 1,
                "buttons": 0 if kind == "mouseReleased" else 1,
            })
    call("Runtime.evaluate", {
        "expression": "document.querySelector('#browser-test-result').dataset.status='released'",
    })
    return command_id


def switch_browser_test(mode: str, review_output: Path | None = None,
                        review_width: int = 1365, review_height: int = 900,
                        review_mobile: bool = False, review_selector: str = "") -> None:
    """Run one isolated switch fixture against the production UI."""
    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit(f"Google Chrome is required for web-test-{mode}")

    if review_output is not None:
        valid_width = 320 <= review_width < 800 if review_mobile else 800 <= review_width <= 2560
        if not (valid_width and 600 <= review_height <= 1800):
            viewport = "320–799" if review_mobile else "800–2560"
            raise SystemExit(
                f"UI review viewport width must be {viewport}px and height 600–1800px."
            )
        review_output = review_output.expanduser().resolve()
        if review_output.is_relative_to(ROOT):
            raise SystemExit("UI review screenshots must stay outside the repository.")
        if review_output.exists():
            raise SystemExit(f"Refusing to overwrite existing review artifact: {review_output}")
        if not review_output.parent.is_dir():
            raise SystemExit(f"UI review output directory is missing: {review_output.parent}")

    review_prepare_expression = ""
    review_before_capture_expression = ""
    review_before_capture_text = ""
    review_after_capture_text = ""
    review_expected_value = 0
    review_after_capture_expression = ""
    review_tab_start_selector = ""
    review_tab_count = 0
    review_focus_selector = ""
    review_key = ""
    review_key_count = 0
    review_before_capture_keys: list[tuple[str, bool]] = []
    review_after_capture_keys: list[tuple[str, bool]] = []
    review_accessibility_selectors: list[str] = []
    review_accessibility_expectations: dict[str, dict[str, object]] = {}
    if review_output is not None and mode == "rig-merc":
        workspace_target = (
            "chain-title" if review_selector in ("#rig-save", "#rig-save-name")
            else "effect-scene-title"
        )
        review_prepare_expression = (
            "(()=>{const result=document.querySelector('#browser-test-result');"
            "const save=document.querySelector('#rig-save');"
            "const scenes=document.querySelector('#scene-editor');"
            "const sceneLoad=document.querySelector('#effect-scene-load');"
            "if(result?.dataset.status!=='passed'||!save||!scenes||!sceneLoad||"
            "sceneLoad.disabled)return false;"
            "document.querySelector('.workspace-nav a[href=\"#" + workspace_target + "\"]')?.click();"
            "save.open=true;scenes.open=true;"
            "return save.open&&scenes.open})()"
        )
    elif review_output is not None and mode in (
            "rig-octo", "rig-am", "rig-rbd", "rig-rbd-save", "rig-rbb", "rig-rbb-save",
            "rig-sfilter", "rig-sfilter-save", "rig-strem-persist",
            "rig-strem-persist-save", "rig-cpd-persist", "rig-cpd-persist-save"):
        is_scene_review = review_selector == "#effect-scene-name"
        field_selector = "#effect-scene-name" if is_scene_review else "#rig-save-name"
        disclosure_selector = "#scene-editor" if is_scene_review else "#rig-save"
        workspace_target = "effect-scene-title" if is_scene_review else "chain-title"
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const field=document.querySelector(" + json.dumps(field_selector) + ");"
            "const disclosure=document.querySelector(" + json.dumps(disclosure_selector) + ");"
            "if(result?.dataset.status!=='passed'||!field||!disclosure)"
            "return {passed:false,reason:'missing test result, field, or disclosure'};"
            "document.querySelector('.workspace-nav a[href=\"#" + workspace_target + "\"]')?.click();"
            "disclosure.open=true;"
            "await new Promise(resolve=>setTimeout(resolve,150));"
            "field.scrollIntoView({block:'center',behavior:'instant'});"
            "await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));"
            "const rect=field.getBoundingClientRect();"
            "const navBottom=document.querySelector('.workspace-nav')?.getBoundingClientRect().bottom||0;"
            "return {review_assertion:true,passed:disclosure.open&&field.getClientRects().length>0&&"
            "rect.top>=navBottom+2&&rect.bottom<=innerHeight-2,"
            "rect:{top:rect.top,bottom:rect.bottom},navBottom,innerHeight,scrollY,"
            "scrollHeight:document.documentElement.scrollHeight,"
            "parent:field.parentElement?.tagName,fieldType:field.type}})()"
        )
        review_selector = ""
    if (review_output is not None and mode == "rig-move" and
            os.environ.get("RIG_REORDER_COMPACT_KEYBOARD_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const chain=document.querySelector('#active-rig-effects');"
            "const result=document.querySelector('#browser-test-result');"
            "if(!chain||!result||result.dataset.status!=='passed'||"
            "innerWidth!==320||innerHeight!==700)return false;"
            "for(const id of [45,160,166]){const extra=document.querySelector('.effect-row input[data-effect=\"'+id+'\"]');"
            "if(extra?.checked)extra.click()}const deadline=performance.now()+1000;"
            "while(chain.querySelectorAll('[data-focus-effect]').length!==6&&performance.now()<deadline)"
            "await new Promise(resolve=>setTimeout(resolve,10));"
            "const order=[...chain.querySelectorAll('[data-focus-effect]')].map(item=>item.dataset.focusEffect).join();"
            "const block=chain.querySelector('[data-focus-effect=\"9\"]');"
            "if(!block||order!=='0,1,9,6,94,95')throw new Error(JSON.stringify({order,"
            "blocks:chain.querySelectorAll('[data-focus-effect]').length}));block.click();"
            "const button=document.querySelector('#rig-later');"
            "const nav=document.querySelector('.workspace-nav');"
            "const position=document.querySelector('#rig-position');"
            "if(!button||!nav||!position)return false;button.focus();"
            "button.scrollIntoView({block:'center'});const box=button.getBoundingClientRect();"
            "const outline=getComputedStyle(button);"
            "const state={active:document.activeElement?.id,focusVisible:button.matches(':focus-visible'),"
            "outline:outline.outline,box:{left:box.left,right:box.right,top:box.top,bottom:box.bottom,"
            "width:box.width,height:box.height},navBottom:nav.getBoundingClientRect().bottom,"
            "position:position.textContent,blocks:chain.querySelectorAll('[data-focus-effect]').length,"
            "pageWidth:document.documentElement.scrollWidth};"
            "const passed=document.activeElement===button&&button.matches(':focus-visible')&&"
            "outline.outlineStyle!=='none'&&parseFloat(outline.outlineWidth)>=2&&"
            "box.width>=44&&box.height>=44&&box.left>=2&&box.right<=318&&"
            "box.top>=nav.getBoundingClientRect().bottom+2&&box.bottom<=698&&"
            "position.textContent.includes('Block 3 of 6')&&"
            "chain.querySelectorAll('[data-focus-effect]').length===6&&"
            "document.documentElement.scrollWidth<=321;"
            "if(!passed)throw new Error(JSON.stringify(state));return true})()"
        )
    elif review_output is not None and mode == "rig-monosynth":
        review_prepare_expression = (
            "(()=>{const box=document.querySelector('.effect-row input[data-effect=\\\"52\\\"]');"
            "if(!box)return false;if(!box.checked)box.click();"
            "const block=document.querySelector('[data-focus-effect=\\\"52\\\"]');"
            "if(!block)return false;block.click();"
            "const waveform=document.querySelector('#mono-guitar-synth-waveform');"
            "if(!waveform)return false;waveform.value='9';"
            "waveform.dispatchEvent(new Event('change',{bubbles:true}));"
            "const panel=document.querySelector('#mono-guitar-synth-fm-controls');"
            "if(!panel||panel.hidden)return false;panel.open=true;return true})()"
        )
    elif review_output is not None and mode == "rig-note":
        review_prepare_expression = (
            "(()=>{const box=[...document.querySelectorAll('.effect-row input[data-effect]')]"
            ".find(input=>input.dataset.effect==='53');if(!box)return false;"
            "if(!box.checked)box.click();"
            "const block=[...document.querySelectorAll('[data-focus-effect]')]"
            ".find(button=>button.dataset.focusEffect==='53');if(!block)return false;block.click();"
            "const mix=[...document.querySelectorAll('#rig-editor [aria-controls]')]"
            ".find(button=>button.getAttribute('aria-controls')==='note-mix');"
            "if(!mix)return false;mix.click();"
            "return !document.querySelector('#rig-editor').hidden&&"
            "Boolean(document.querySelector('#note-generator-voice-count'))})()"
        )
    elif review_output is not None and mode == "rig-catalog":
        review_prepare_expression = (
            "(()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');"
            "if(!category||!search)return false;category.value='drive';"
            "category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='treble booster';"
            "search.dispatchEvent(new Event('input',{bubbles:true}));"
            "const matches=[...document.querySelectorAll('#effect-catalog .effect-row')]"
            ".filter(row=>!row.hidden);"
            "return matches.length===1&&"
            "matches[0].querySelector('input[data-effect]')?.dataset.effect==='161'&&"
            "category.value==='drive'&&search.value==='treble booster'})()"
        )
    elif review_output is not None and mode == "scene-library-keyboard":
        review_prepare_expression = (
            "(async()=>{const keys=Object.keys(localStorage).filter(key=>"
            "key.startsWith('tabletfx.effect-scenes.v'));if(!keys.length)return false;"
            "const key=keys.sort().at(-1);const current=JSON.parse(localStorage.getItem(key));"
            "if(!Array.isArray(current.slots)||current.slots.length!==8)return false;"
            "if(current.slots[0]){const lead=structuredClone(current.slots[0]);lead.name='Lead';"
            "current.slots[1]=lead;localStorage.setItem(key,JSON.stringify(current))}"
            "const backup=structuredClone(current);"
            "if(backup.slots[0])backup.slots[0].name='Backup review';"
            "backup.slots[1]=null;const transfer=new DataTransfer();"
            "transfer.items.add(new File([JSON.stringify(backup)],'scene-review.json',"
            "{type:'application/json'}));const input=document.querySelector('#effect-scene-import-file');"
            "input.files=transfer.files;input.dispatchEvent(new Event('change',{bubbles:true}));"
            "const dialog=document.querySelector('#scene-restore');const deadline=performance.now()+2000;"
            "while(performance.now()<deadline&&!dialog.open)await new Promise(resolve=>setTimeout(resolve,10));"
            "return dialog.open&&dialog.querySelectorAll('tbody tr').length===8})()"
        )
    elif review_output is not None and mode == "scene-performance":
        review_prepare_expression = (
            "(()=>{const open=document.querySelector('#perform-open');"
            "const dialog=document.querySelector('#perform-dialog');"
            "if(!open||!dialog||dialog.open)return false;open.click();"
            "return dialog.matches(':modal')&&"
            "dialog.contains(document.querySelector('#scene-switches'))})()"
        )
    elif (review_output is not None and mode == "scene-assignment-keyboard" and
          os.environ.get("UI14F45_COMPACT_REVIEW") == "1"):
        review_prepare_expression = (
            "(()=>{const editor=document.querySelector('#switch-editor');"
            "const reset=editor?.querySelector('button');"
            "const status=editor?.querySelector('output');"
            "const nav=document.querySelector('.workspace-nav');"
            "if(!editor?.open||!reset||!status||!nav||"
            "!status.textContent.trim())return false;"
            "const root=document.documentElement;const previous=root.style.scrollBehavior;"
            "root.style.scrollBehavior='auto';reset.scrollIntoView({block:'center'});"
            "window.scrollBy(0,-Math.ceil(nav.getBoundingClientRect().height+16));"
            "root.style.scrollBehavior=previous;"
            "const bounds=status.getBoundingClientRect();"
            "return bounds.top>=nav.getBoundingClientRect().bottom+2&&"
            "bounds.bottom<=window.innerHeight-3})()"
        )
    elif (review_output is not None and mode == "rig-saved" and
          os.environ.get("UI14F99_PRESET_DELETE_COMPACT_REVIEW") != "1" and
          os.environ.get("UI14F100_EMPTY_LIBRARY_SAVE_REVIEW") != "1"):
        review_prepare_expression = (
            "(()=>{const select=document.querySelector('#preset-library-select');"
            "const open=document.querySelector('#preset-library-open');"
            "if(!select||!open)return false;"
            "const option=[...select.options].find(item=>item.value);"
            "if(!option)return false;select.value=option.value;"
            "select.dispatchEvent(new Event('change',{bubbles:true}));open.focus();"
            "return !open.disabled&&select.value===option.value})()"
        )
    elif (review_output is not None and mode == "rig-handoff" and
          os.environ.get("RIG_CHAIN_FIRST_REVIEW") == "1"):
        review_prepare_expression = (
            "(()=>{const button=document.querySelector("
            "'#catalog-rig-chain [data-catalog-rig-edit=\"161\"]');"
            "if(!button)return false;button.click();"
            "const editor=document.querySelector('#rig-editor');"
            "return !editor.hidden&&editor.closest('.effect-catalog-panel')==="
            "document.querySelector('.effect-catalog-panel')})()"
        )
    elif (review_output is not None and mode == "rig-vibrato" and
          os.environ.get("RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW") == "1" and
          os.environ.get("RIG_LEGACY_NUMERIC_EFFECT") == "vibrato"):
        review_prepare_expression = (
            "(()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');"
            "const box=document.querySelector('.effect-row input[data-effect=\"19\"]');"
            "const result=document.querySelector('#browser-test-result');"
            "if(!category||!search||!box||result?.dataset.status!=='passed')return false;"
            "category.value='modulation';category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='vibrato';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "const edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"19\"]');"
            "const editor=document.querySelector('#rig-editor');if(!edit||!editor)return false;"
            "if(editor.hidden)edit.click();"
            "const ids=['vibrato-rate-hz','vibrato-depth-ms','vibrato-mix'];"
            "const values=['6.2','0.42','65'];"
            "const fields=ids.map(id=>document.querySelector('#'+id+'-exact-value'));"
            "if(fields.some((field,index)=>!field||field.value!==values[index]||field.hidden))return false;"
            "const field=fields.at(-1);field.focus();field.scrollIntoView({block:'center'});"
            "result.hidden=true;return field.matches(':focus-visible')&&"
            "category.value==='modulation'&&search.value==='vibrato'&&"
            "document.documentElement.scrollWidth<=innerWidth+1})()"
        )
    elif (review_output is not None and mode == "rig-tbt" and
          os.environ.get("UI14F114_TBT_DISCRETE_CONTROL_REVIEW") == "1"):
        review_prepare_expression = (
            "(()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');"
            "const result=document.querySelector('#browser-test-result');"
            "const box=document.querySelector('.effect-row input[data-effect=\"154\"]');"
            "const editor=document.querySelector('#rig-editor');"
            "if(!category||!search||!result||!box||!editor||result.dataset.status!=='passed')"
            "throw new Error(JSON.stringify({category:Boolean(category),search:Boolean(search),result:result?.dataset.status,"
            "box:Boolean(box),editor:Boolean(editor)}));"
            "category.value='modulation';category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='tube bias';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "const edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"154\"]');"
            "if(!edit)throw new Error('Tube Bias Tremolo is absent from the selected current rig');"
            "if(editor.hidden)edit.click();"
            "const controls=document.querySelector('#tbt-editor');"
            "const sync=document.querySelector('#tone-master-tube-bias-tremolo-tempo-sync');"
            "const division=document.querySelector('#tone-master-tube-bias-tremolo-tap-division');"
            "if(!controls||!sync||!division||controls.hidden)"
            "throw new Error(JSON.stringify({controls:Boolean(controls),controlsHidden:controls?.hidden,"
            "sync:Boolean(sync),syncChecked:sync?.checked,division:Boolean(division),"
            "editorHidden:editor.hidden}));"
            "if(sync.checked)sync.click();"
            "if(sync.checked)throw new Error('Could not reset Tempo Sync before the keyboard review');"
            "if(division.value!=='4'){division.value='4';division.dispatchEvent(new Event('change',{bubbles:true}))}"
            "sync.focus({preventScroll:true});"
            "if(document.activeElement!==sync)throw new Error('Could not focus Tempo Sync before the keyboard review');"
            "result.hidden=true;return category.value==='modulation'&&search.value==='tube bias'&&box.checked&&"
            "controls.contains(sync)&&controls.contains(division)&&!editor.hidden})()"
        )
        review_before_capture_keys = [
            ("Space", False), ("Tab", False), ("ArrowDown", False),
        ]
        review_before_capture_expression = (
            "(()=>{const sync=document.querySelector('#tone-master-tube-bias-tremolo-tempo-sync');"
            "const division=document.querySelector('#tone-master-tube-bias-tremolo-tap-division');"
            "const syncOutput=sync?.closest('label')?.querySelector('output');"
            "const divisionOutput=division?.closest('label')?.querySelector('output');"
            "const result=document.querySelector('#browser-test-result');"
            "const actions=document.querySelector('#rig-editor .rig-editor-actions');"
            "const nav=document.querySelector('.workspace-nav');"
            "if(!sync||!division||!syncOutput||!divisionOutput||!actions||!nav||!result)return false;"
            "const rect=division.getBoundingClientRect();const actionRect=actions.getBoundingClientRect();"
            "const navBottom=nav.getBoundingClientRect().bottom;"
            "return {passed:result.dataset.status==='passed'&&sync.checked&&syncOutput.textContent.trim()==='On'&&"
            "division.value==='5'&&divisionOutput.textContent.trim()==='Quarter triplet'&&"
            "document.activeElement===division&&division.matches(':focus-visible')&&"
            "sync.closest('label').getBoundingClientRect().height>=44&&division.closest('label').getBoundingClientRect().height>=44&&"
            "rect.top>=navBottom&&rect.bottom<=innerHeight&&actionRect.top>=navBottom&&actionRect.bottom<=innerHeight&&"
            "document.documentElement.scrollWidth<=innerWidth+1,"
            "tempoSync:syncOutput.textContent.trim(),tapDivision:divisionOutput.textContent.trim(),"
            "focusedId:document.activeElement.id,focusVisible:division.matches(':focus-visible'),"
            "controlHeight:division.closest('label').getBoundingClientRect().height,viewportWidth:innerWidth,"
            "actionTop:actionRect.top,actionBottom:actionRect.bottom,navBottom,"
            "documentWidth:document.documentElement.scrollWidth}})()"
        )
    elif (review_output is not None and mode == "rig-wah" and
          os.environ.get("UI14F115_ENVELOPE_WAH_PAGES_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');"
            "const result=document.querySelector('#browser-test-result');"
            "const box=document.querySelector('.effect-row input[data-effect=\"8\"]');"
            "const file=document.querySelector('#file-name');"
            "const audio=document.querySelector('#audio-status');const play=document.querySelector('#play-button');"
            "const stop=document.querySelector('#stop-button');const meter=document.querySelector('#rig-load');"
            "const editor=document.querySelector('#rig-editor');const controls=document.querySelector('#touch-wah-editor');"
            "if(!category||!search||!result||!box||!file||!audio||!play||!stop||!meter||!editor||!controls||"
            "result.dataset.status!=='passed')"
            "throw new Error(JSON.stringify({category:Boolean(category),search:Boolean(search),"
            "result:result?.dataset.status,box:Boolean(box),file:file?.textContent.trim(),editor:Boolean(editor)}));"
            "category.value='filter';category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='envelope wah';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "if(file.textContent.trim()!=='rig.wav')throw new Error('The local Guitar-TECHS source was not retained');"
            "await new Promise(resolve=>setTimeout(resolve,80));"
            "if(meter.textContent.trim()==='Waiting for audio measurements'&&!stop.disabled)stop.click();"
            "if(audio.textContent.trim()!=='Playing processed chain'||stop.disabled){"
            "play.click();const playDeadline=performance.now()+3000;while(performance.now()<playDeadline&&"
            "(audio.textContent.trim()!=='Playing processed chain'||stop.disabled))"
            "await new Promise(resolve=>setTimeout(resolve,20))}"
            "const meterDeadline=performance.now()+3000;while(performance.now()<meterDeadline&&"
            "meter.textContent.trim()==='Waiting for audio measurements')"
            "await new Promise(resolve=>setTimeout(resolve,50));"
            "if(!box.checked||audio.textContent.trim()!=='Playing processed chain'||stop.disabled||"
            "meter.textContent.trim()==='Waiting for audio measurements')"
            "throw new Error(JSON.stringify({audio:audio.textContent.trim(),meter:meter.textContent.trim(),"
            "file:file.textContent.trim(),effectEnabled:box.checked,stopDisabled:stop.disabled}));"
            "const block=document.querySelector('[data-focus-effect=\"8\"]');"
            "if(!block)throw new Error('Envelope Wah is absent from the enabled current rig');"
            "if(editor.hidden)block.click();"
            "if(editor.hidden||!editor.contains(controls)||controls.hidden)"
            "throw new Error(JSON.stringify({editorHidden:editor.hidden,controlsHidden:controls.hidden}));"
            "const pages=[...controls.querySelectorAll('.editor-pages button')];"
            "if(pages.length!==3)throw new Error('Envelope Wah did not expose all three editor pages');"
            "if(pages[0].getAttribute('aria-pressed')!=='true')pages[0].click();"
            "category.value='filter';category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='envelope wah';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "pages[0].focus({preventScroll:true});"
            "await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));"
            "if(document.activeElement!==pages[0])"
            "throw new Error('Could not focus Sweep after filter setup');"
            "result.hidden=true;return category.value==='filter'&&search.value==='envelope wah'&&box.checked})()"
        )
        review_before_capture_keys = [
            ("Tab", False), ("Enter", False), ("Tab", False), ("Enter", False),
        ]
        review_before_capture_expression = (
            "(async()=>{const editor=document.querySelector('#touch-wah-editor');"
            "const audio=document.querySelector('#audio-status');"
            "const meter=document.querySelector('#rig-load');"
            "const rigEditor=document.querySelector('#rig-editor');"
            "const stop=document.querySelector('#stop-button');"
            "if(!editor||!rigEditor||!audio||!meter||!stop)return false;"
            "const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');"
            "const pages=[...editor.querySelectorAll('.editor-pages button')];"
            "const panels=['touch-wah-Sweep','touch-wah-Range','touch-wah-Feel'].map(id=>document.getElementById(id));"
            "const feel=pages[2];"
            "const actions=document.querySelector('#rig-editor .rig-editor-actions');"
            "if(pages.length!==3||panels.some(panel=>!panel)||!actions)return false;"
            "if(audio.textContent.trim()!=='Playing processed chain'||stop.disabled||"
            "meter.textContent.trim()==='Waiting for audio measurements')"
            "throw new Error(JSON.stringify({audio:audio.textContent.trim(),meter:meter.textContent.trim(),"
            "stopDisabled:stop.disabled}));"
            "const block=document.querySelector('[data-focus-effect=\"8\"]');"
            "if(!block)throw new Error('Envelope Wah is not available in the active rig');"
            "if(rigEditor.hidden||!rigEditor.contains(editor))"
            "throw new Error('Envelope Wah editor did not remain open after Play');"
            "if(feel.getAttribute('aria-pressed')!=='true'||document.activeElement!==feel||"
            "!feel.matches(':focus-visible'))throw new Error('Trusted keyboard input did not leave visible focus on Feel');"
            "const nav=document.querySelector('.workspace-nav');"
            "const root=document.documentElement;const oldBehavior=root.style.scrollBehavior;"
            "const navHeight=nav?.getBoundingClientRect().height||0;"
            "root.style.scrollBehavior='auto';"
            "window.scrollTo(0,Math.max(0,rigEditor.getBoundingClientRect().top+scrollY-navHeight-16));"
            "root.style.scrollBehavior=oldBehavior;"
            "await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));"
            "const selected=pages.filter(page=>page.getAttribute('aria-pressed')==='true');"
            "const navBottom=nav.getBoundingClientRect().bottom;const pageRect=feel.getBoundingClientRect();"
            "const editorRect=editor.getBoundingClientRect();const actionRect=actions.getBoundingClientRect();"
            "const feelRows=[...panels[2].querySelectorAll('input,select')].map(control=>"
            "control.closest('label')?.getBoundingClientRect());"
            "const checks={editorVisible:!rigEditor.hidden&&rigEditor.contains(editor)&&editor.checkVisibility(),"
            "editorGeometry:editorRect.width>0&&editorRect.top>=navBottom,pageInBounds:pageRect.bottom<=innerHeight,"
            "filterRetained:category.value==='filter'&&search.value==='envelope wah',"
            "audioPlaying:audio?.textContent.trim()==='Playing processed chain'&&!stop.disabled,"
            "feelSelected:selected.length===1&&selected[0]===feel&&panels[0].hidden&&panels[1].hidden&&!panels[2].hidden,"
            "feelFocused:document.activeElement===feel&&feel.matches(':focus-visible'),"
            "meterFresh:meter?.checkVisibility()&&!meter.textContent.includes('Waiting for audio measurements'),"
            "pageGeometry:pageRect.height>=44&&pageRect.top>=navBottom,"
            "controlsInBounds:feelRows.length===6&&feelRows.every(rect=>rect&&rect.height>=44&&rect.bottom<=innerHeight),"
            "actionsInBounds:actionRect.top>=navBottom&&actionRect.bottom<=innerHeight,"
            "noHorizontalOverflow:document.documentElement.scrollWidth<=innerWidth+1};"
            "return {passed:Object.values(checks).every(Boolean),checks,"+
            "selectedPage:feel.textContent.trim(),"
            "audioStatus:audio?.textContent.trim(),"
            "blockDspStatus:meter?.textContent.trim(),"
            "stopDisabled:document.querySelector('#stop-button')?.disabled,"
            "rigEditorHidden:rigEditor?.hidden,controlsVisible:editor.checkVisibility(),"
            "controlsParent:editor.parentElement?.id,activeId:document.activeElement?.id||'',"
            "editorTop:editorRect.top,editorBottom:editorRect.bottom,scrollY,"
            "pageHeight:pageRect.height,feelControlHeights:feelRows.map(rect=>rect?.height),"
            "actionsTop:actionRect.top,actionsBottom:actionRect.bottom,navBottom,"
            "viewportWidth:innerWidth,documentWidth:document.documentElement.scrollWidth}})()"
        )
    elif (review_output is not None and mode == "rig-notch" and
          os.environ.get("RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW") == "1" and
          os.environ.get("RIG_LEGACY_NUMERIC_EFFECT") == "notch"):
        capture_actions = os.environ.get("UI14F116_NOTCH_CAPTURE_ACTIONS") == "1"
        review_prepare_expression = (
            "(async()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');const result=document.querySelector('#browser-test-result');"
            "const box=document.querySelector('.effect-row input[data-effect=\"37\"]');"
            "const editor=document.querySelector('#rig-editor');"
            "if(!category||!search||!result||!box||!editor||result.dataset.status!=='passed')"
            "throw new Error(JSON.stringify({category:Boolean(category),search:Boolean(search),"
            "result:result?.dataset.status,box:Boolean(box),editor:Boolean(editor)}));"
            "category.value='filter';category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='notch filter';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "const edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"37\"]');"
            "if(!edit)throw new Error('Notch Filter is absent from the active chain');"
            "if(editor.hidden)edit.click();"
            "const ids=['notch-filter-frequency-hz','notch-filter-q','notch-filter-mix'];"
            "const values=['713','6.25','72'];"
            "const controls=ids.map(id=>document.getElementById(id));"
            "const fields=ids.map(id=>document.getElementById(id+'-exact-value'));"
            "if(controls.some(control=>!control)||fields.some((field,index)=>!field||field.value!==values[index]||field.hidden))"
            "throw new Error(JSON.stringify({values:fields.map(field=>field?.value),expected:values}));"
            "const field=fields.at(-1);const actions=document.querySelector('#rig-editor .rig-editor-actions');"
            "const captureActions=" + ("true" if capture_actions else "false") + ";"
            "const target=captureActions?document.querySelector('#rig-editor-close'):field;"
            "if(!actions||!target)throw new Error('Notch editor is missing its action row or focus target');"
            "target.focus({preventScroll:true});target.scrollIntoView({block:'center'});"
            "await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));"
            "const nav=document.querySelector('.workspace-nav');"
            "const rect=target.getBoundingClientRect();const navBottom=nav?.getBoundingClientRect().bottom||0;"
            "const actionRect=actions?.getBoundingClientRect();"
            "const checks={editorVisible:!editor.hidden&&editor.contains(controls[0])&&controls.every(control=>editor.contains(control)),"
            "filtersRetained:category.value==='filter'&&search.value==='notch filter',"
            "focusVisible:document.activeElement===target&&target.matches(':focus-visible'),"
            "fieldsLabeled:fields.every((input,index)=>input.getAttribute('aria-label')?.includes(['Center frequency','Q','Wet mix'][index])),"
            "targetsAtLeast44px:fields.every(input=>input.getBoundingClientRect().height>=44),"
            "focusedFieldInBounds:rect.top>=navBottom&&rect.bottom<=innerHeight&&rect.left>=0&&rect.right<=innerWidth,"
            "actionsInBounds:!captureActions||Boolean(actionRect&&actionRect.top>=navBottom&&actionRect.bottom<=innerHeight),"
            "noHorizontalOverflow:document.documentElement.scrollWidth<=innerWidth+1};"
            "if(Object.values(checks).some(value=>!value))throw new Error(JSON.stringify(checks));"
            "return {passed:true,checks,values:fields.map(input=>input.value),viewport:`${innerWidth}x${innerHeight}`}})()"
        )
    elif (review_output is not None and mode == "rig-formant" and
          os.environ.get("RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW") == "1" and
          os.environ.get("RIG_LEGACY_NUMERIC_EFFECT") == "formant"):
        capture_actions = os.environ.get("UI14F117_FORMANT_CAPTURE_ACTIONS") == "1"
        review_prepare_expression = (
            "(async()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');const result=document.querySelector('#browser-test-result');"
            "const box=document.querySelector('.effect-row input[data-effect=\"43\"]');"
            "const editor=document.querySelector('#rig-editor');"
            "if(!category||!search||!result||!box||!editor||result.dataset.status!=='passed')"
            "throw new Error(JSON.stringify({category:Boolean(category),search:Boolean(search),"
            "result:result?.dataset.status,box:Boolean(box),editor:Boolean(editor)}));"
            "category.value='filter';category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='formant filter';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "const edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"43\"]');"
            "if(!edit)throw new Error('Formant Filter is absent from the active chain');"
            "if(editor.hidden)edit.click();"
            "const outputTab=editor.querySelector('.formant-pages button[aria-controls=\"formant-output\"]');"
            "const output=document.querySelector('#formant-output');"
            "if(!outputTab||!output)throw new Error('Formant Output page is missing');"
            "if(output.hidden)outputTab.click();"
            "const ids=['formant-filter-q','formant-filter-mix','formant-filter-level-db','formant-filter-balance-percent'];"
            "const values=['5.5','78','-2','-25'];"
            "const labels=['Resonance Q','Wet mix','Output level','Balance'];"
            "const controls=ids.map(id=>document.getElementById(id));"
            "const fields=ids.map(id=>document.getElementById(id+'-exact-value'));"
            "if(controls.some(control=>!control)||fields.some((field,index)=>!field||field.value!==values[index]||field.hidden||"
            "!field.getAttribute('aria-label')?.includes(labels[index])))"
            "throw new Error(JSON.stringify({values:fields.map(field=>field?.value),expected:values}));"
            "const actions=document.querySelector('#rig-editor .rig-editor-actions');"
            "const captureActions=" + ("true" if capture_actions else "false") + ";"
            "const target=captureActions?document.querySelector('#rig-editor-close'):fields.at(-1);"
            "if(!actions||!target)throw new Error('Formant editor is missing its action row or focus target');"
            "target.focus({preventScroll:true});target.scrollIntoView({block:'center'});"
            "await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));"
            "const nav=document.querySelector('.workspace-nav');"
            "const rect=target.getBoundingClientRect();const navBottom=nav?.getBoundingClientRect().bottom||0;"
            "const actionRect=actions.getBoundingClientRect();"
            "const checks={editorVisible:!editor.hidden&&!output.hidden&&controls.every(control=>output.contains(control)),"
            "outputSelected:outputTab.getAttribute('aria-pressed')==='true',"
            "filtersRetained:category.value==='filter'&&search.value==='formant filter',"
            "focusVisible:document.activeElement===target&&target.matches(':focus-visible'),"
            "targetsAtLeast44px:fields.every(input=>input.getBoundingClientRect().height>=44),"
            "focusedTargetInBounds:rect.top>=navBottom&&rect.bottom<=innerHeight&&rect.left>=0&&rect.right<=innerWidth,"
            "actionsInBounds:!captureActions||Boolean(actionRect&&actionRect.top>=navBottom&&actionRect.bottom<=innerHeight),"
            "noHorizontalOverflow:document.documentElement.scrollWidth<=innerWidth+1};"
            "if(Object.values(checks).some(value=>!value))throw new Error(JSON.stringify(checks));"
            "return {passed:true,checks,values:fields.map(input=>input.value),viewport:`${innerWidth}x${innerHeight}`}})()"
        )
    elif (review_output is not None and mode == "rig-resonator" and
          os.environ.get("RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW") == "1" and
          os.environ.get("RIG_LEGACY_NUMERIC_EFFECT") == "harmonic"):
        capture_actions = os.environ.get("UI14F118_HARMONIC_CAPTURE_ACTIONS") == "1"
        review_prepare_expression = (
            "(async()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');const result=document.querySelector('#browser-test-result');"
            "const box=document.querySelector('.effect-row input[data-effect=\"44\"]');"
            "const editor=document.querySelector('#rig-editor');"
            "if(!category||!search||!result||!box||!editor||result.dataset.status!=='passed')"
            "throw new Error(JSON.stringify({category:Boolean(category),search:Boolean(search),"
            "result:result?.dataset.status,box:Boolean(box),editor:Boolean(editor)}));"
            "category.value='resonator';category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='harmonic resonator';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "const edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"44\"]');"
            "if(!edit)throw new Error('Harmonic Resonator is absent from the active chain');"
            "if(editor.hidden)edit.click();"
            "const ids=['harmonic-resonator-root-frequency-hz','harmonic-resonator-decay-seconds',"
            "'harmonic-resonator-brightness','harmonic-resonator-mix'];"
            "const values=['392','2.75','42','68'];"
            "const labels=['Root frequency','Decay','Brightness','Wet mix'];"
            "const controls=ids.map(id=>document.getElementById(id));"
            "const fields=ids.map(id=>document.getElementById(id+'-exact-value'));"
            "if(controls.some(control=>!control)||fields.some((field,index)=>!field||field.value!==values[index]||field.hidden||"
            "!field.getAttribute('aria-label')?.includes(labels[index])))"
            "throw new Error(JSON.stringify({values:fields.map(field=>field?.value),expected:values}));"
            "const actions=document.querySelector('#rig-editor .rig-editor-actions');"
            "const captureActions=" + ("true" if capture_actions else "false") + ";"
            "const target=captureActions?document.querySelector('#rig-editor-close'):fields.at(-1);"
            "if(!actions||!target)throw new Error('Harmonic Resonator editor is missing its action row or focus target');"
            "target.focus({preventScroll:true});target.scrollIntoView({block:'center'});"
            "await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));"
            "const nav=document.querySelector('.workspace-nav');"
            "const rect=target.getBoundingClientRect();const navBottom=nav?.getBoundingClientRect().bottom||0;"
            "const actionRect=actions.getBoundingClientRect();"
            "const checks={editorVisible:!editor.hidden&&controls.every(control=>editor.contains(control)),"
            "filtersRetained:category.value==='resonator'&&search.value==='harmonic resonator',"
            "focusVisible:document.activeElement===target&&target.matches(':focus-visible'),"
            "targetsAtLeast44px:fields.every(input=>input.getBoundingClientRect().height>=44),"
            "focusedTargetInBounds:rect.top>=navBottom&&rect.bottom<=innerHeight&&rect.left>=0&&rect.right<=innerWidth,"
            "actionsInBounds:!captureActions||Boolean(actionRect&&actionRect.top>=navBottom&&actionRect.bottom<=innerHeight),"
            "noHorizontalOverflow:document.documentElement.scrollWidth<=innerWidth+1};"
            "if(Object.values(checks).some(value=>!value))throw new Error(JSON.stringify(checks));"
            "return {passed:true,checks,values:fields.map(input=>input.value),viewport:`${innerWidth}x${innerHeight}`}})()"
        )
    elif (review_output is not None and mode == "rig-crusher" and
          os.environ.get("RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW") == "1" and
          os.environ.get("RIG_LEGACY_NUMERIC_EFFECT") == "crusher"):
        capture_actions = os.environ.get("UI14F119_CRUSHER_CAPTURE_ACTIONS") == "1"
        review_prepare_expression = (
            "(async()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');const result=document.querySelector('#browser-test-result');"
            "const chain=document.querySelector('#catalog-rig-chain');const editor=document.querySelector('#rig-editor');"
            "const box=[...document.querySelectorAll('.effect-row input')].find(input=>input.dataset.effect==='46');"
            "if(!category||!search||!result||!chain||!editor||!box||result.dataset.status!=='passed')"
            "throw new Error(JSON.stringify({category:Boolean(category),search:Boolean(search),"
            "result:result?.dataset.status,chain:Boolean(chain),editor:Boolean(editor),box:Boolean(box)}));"
            "category.value='drive';category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='bit crusher';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "const edit=[...chain.querySelectorAll('[data-catalog-rig-edit]')].find(button=>button.dataset.catalogRigEdit==='46');"
            "if(!edit)throw new Error('Bit Crusher is absent from the active chain');"
            "if(editor.hidden)edit.click();"
            "const ids=['bit-crusher-bit-depth','bit-crusher-rate-divisor','bit-crusher-mix'];"
            "const values=['11','7','63'];const outputs=['11 bits','÷7','63%'];"
            "const labels=['Bit depth','Sample-rate divisor','Wet mix'];"
            "const controls=ids.map(id=>document.getElementById(id));"
            "const fields=ids.map(id=>document.getElementById(id+'-exact-value'));"
            "const displays=controls.map(control=>control?.closest('label')?.querySelector('output'));"
            "if(controls.some(control=>!control)||fields.some((field,index)=>!field||field.value!==values[index]||field.hidden||"
            "!field.getAttribute('aria-label')?.includes(labels[index]))||"
            "displays.some((display,index)=>!display||display.value!==outputs[index]))"
            "throw new Error(JSON.stringify({values:fields.map(field=>field?.value),outputs:displays.map(display=>display?.value)}));"
            "const actions=document.querySelector('#rig-editor .rig-editor-actions');"
            "const target=" + ("document.querySelector('#rig-editor-close')" if capture_actions else "fields.at(-1)") + ";"
            "if(!actions||!target)throw new Error('Bit Crusher editor is missing its action row or focus target');"
            "target.focus({preventScroll:true});target.scrollIntoView({block:'center'});"
            "await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));"
            "const nav=document.querySelector('.workspace-nav');const rect=target.getBoundingClientRect();"
            "const navBottom=nav?.getBoundingClientRect().bottom||0;const actionRect=actions.getBoundingClientRect();"
            "const checks={editorVisible:!editor.hidden&&controls.every(control=>editor.contains(control)),"
            "filtersRetained:category.value==='drive'&&search.value==='bit crusher',"
            "focusVisible:document.activeElement===target&&target.matches(':focus-visible'),"
            "targetsAtLeast44px:fields.every(input=>input.getBoundingClientRect().height>=44),"
            "focusedTargetInBounds:rect.top>=navBottom&&rect.bottom<=innerHeight&&rect.left>=0&&rect.right<=innerWidth,"
            "actionsInBounds:" + ("Boolean(actionRect&&actionRect.top>=navBottom&&actionRect.bottom<=innerHeight)" if capture_actions else "true") + ","
            "noHorizontalOverflow:document.documentElement.scrollWidth<=innerWidth+1};"
            "if(Object.values(checks).some(value=>!value))throw new Error(JSON.stringify(checks));"
            "return {passed:true,checks,values:fields.map(input=>input.value),outputs:displays.map(output=>output.value),"
            "viewport:String(innerWidth)+'x'+String(innerHeight)}})()"
        )
    elif (review_output is not None and mode == "rig-mbc" and
          os.environ.get("RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW") == "1" and
          os.environ.get("RIG_LEGACY_NUMERIC_EFFECT") == "mbc"):
        capture_actions = os.environ.get("UI14F120_MBC_CAPTURE_ACTIONS") == "1"
        review_prepare_expression = (
            "(()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');const result=document.querySelector('#browser-test-result');"
            "const captureActions=" + ("true" if capture_actions else "false") + ";"
            "const editor=document.querySelector('#rig-editor');const box=document.querySelector('.effect-row input[data-effect=\"45\"]');"
            "if(!category||!search||!result||!editor||!box||result.dataset.status!=='passed')"
            "throw new Error(JSON.stringify({category:Boolean(category),search:Boolean(search),"
            "result:result?.dataset.status,editor:Boolean(editor),box:Boolean(box)}));"
            "category.value='dynamics';category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='three-band compressor';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();let edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"45\"]');"
            "if(!edit)throw new Error('Three-band Compressor is absent from the active chain');"
            "if(captureActions&&!editor.hidden){const close=document.querySelector('#rig-editor-close');"
            "if(!close)throw new Error('Three-band Compressor Back to rig action is missing');close.click();}"
            "edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"45\"]');"
            "if(!edit)throw new Error('Three-band Compressor chain action disappeared after returning to the rig');"
            "if(editor.hidden)edit.click();if(editor.hidden)throw new Error('Three-band Compressor did not reopen from its rig chain action');"
            "const page=document.querySelector('.mbc-pages button[aria-controls=\"mbc-output\"]');"
            "if(!page)throw new Error('Three-band Compressor Output page is missing');page.click();"
            "const ids=['multiband-low-mid-hz','multiband-low-threshold','multiband-mid-ratio',"
            "'multiband-high-attack','multiband-mix'];const values=['315','-27.5','3.5','15.5','63'];"
            "const outputs=['315 Hz','-27.5 dB','3.5:1','15.5 ms','63%'];"
            "const labels=['Low / mid crossover','Threshold','Ratio','Attack','Wet mix'];"
            "const controls=ids.map(id=>document.getElementById(id));"
            "const fields=ids.map(id=>document.getElementById(id+'-exact-value'));"
            "const displays=controls.map(control=>control?.closest('label')?.querySelector('output'));"
            "const fieldChecks=fields.map((field,index)=>({present:Boolean(field),valueMatches:field?.value===values[index],"
            "hidden:field?.hidden,labelMatches:field?.getAttribute('aria-label')?.includes(labels[index])}));"
            "const outputChecks=displays.map((display,index)=>({present:Boolean(display),valueMatches:display?.value===outputs[index]}));"
            "if(controls.some(control=>!control)||fieldChecks.some(check=>!check.present||!check.valueMatches||check.hidden||!check.labelMatches)||"
            "outputChecks.some(check=>!check.present||!check.valueMatches))"
            "throw new Error(JSON.stringify({values:fields.map(field=>field?.value),outputs:displays.map(display=>display?.value),"
            "fieldChecks,outputChecks,missingControls:controls.map(control=>!control)}));"
            "const actions=document.querySelector('#rig-editor .rig-editor-actions');"
            "const target=" + ("document.querySelector('#rig-editor-close')" if capture_actions else "fields.at(-1)") + ";"
            "if(!actions||!target)throw new Error('Three-band Compressor editor action row or focus target is missing');"
            "target.focus({preventScroll:true});"
            "if(!captureActions)target.scrollIntoView({block:'center'});"
            "return new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>{"
            "const nav=document.querySelector('.workspace-nav');const rect=target.getBoundingClientRect();"
            "const navBottom=nav?.getBoundingClientRect().bottom||0;const actionRect=actions.getBoundingClientRect();"
            "const contextRect=document.querySelector('.catalog-rig-context')?.getBoundingClientRect();"
            "const checks={editorVisible:!editor.hidden&&document.querySelector('#mbc-output')?.hidden===false,"
            "filtersRetained:category.value==='dynamics'&&search.value==='three-band compressor',"
            "focusVisible:document.activeElement===target&&target.matches(':focus-visible'),"
            "visibleTargetAtLeast44px:target.getBoundingClientRect().height>=44,"
            "focusedTargetInBounds:rect.top>=navBottom&&rect.bottom<=innerHeight&&rect.left>=0&&rect.right<=innerWidth,"
            "actionsInBounds:" + ("Boolean(actionRect&&actionRect.top>=navBottom&&actionRect.bottom<=innerHeight)" if capture_actions else "true") + ","
            "actionsClearOfRigContext:" + ("(!contextRect||contextRect.bottom+6<=actionRect.top)" if capture_actions else "true") + ","
            "noHorizontalOverflow:document.documentElement.scrollWidth<=innerWidth+1};"
            "if(Object.values(checks).some(value=>!value))throw new Error(JSON.stringify(checks));"
            "resolve({passed:true,checks,values:fields.map(field=>field.value),outputs:displays.map(output=>output.value),"
            "viewport:String(innerWidth)+'x'+String(innerHeight)})})))})()"
        )
    elif (review_output is not None and mode == "rig-treble" and
          os.environ.get("RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW") == "1" and
          os.environ.get("RIG_LEGACY_NUMERIC_EFFECT") == "treble"):
        review_prepare_expression = (
            "(()=>{const box=document.querySelector('.effect-row input[data-effect=\"161\"]');"
            "const edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"161\"]');"
            "const editor=document.querySelector('#rig-editor');if(!box||!edit||!editor)return false;"
            "if(!box.checked)box.click();if(editor.hidden)edit.click();"
            "const values=['550','6.5','-3.5','75','12'];"
            "const ids=['treble-booster-cutoff-hz','treble-booster-boost-db','treble-booster-level-db',"
            "'treble-booster-mix-percent','treble-booster-smoothing-ms'];"
            "const fields=ids.map(id=>document.querySelector('#'+id+'-exact-value'));"
            "if(fields.some((field,index)=>!field||field.value!==values[index]||field.hidden))return false;"
            "const field=fields.at(-1);field.focus();field.scrollIntoView({block:'center'});"
            "return field.matches(':focus-visible')&&document.querySelector('#effect-category-filter').value==='drive'&&"
            "document.querySelector('#effect-search').value==='treble booster'})()"
        )
    elif review_output is not None and mode == "rig-studio-delay":
        review_prepare_expression = (
            "(()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');"
            "const box=document.querySelector('.effect-row input[data-effect=\"123\"]');"
            "if(!category||!search||!box)return false;category.value='delay';"
            "category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='studio pan delay';"
            "search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "const edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"123\"]');"
            "if(!edit)return false;edit.click();"
            "const sync=document.querySelector('#studio-pan-delay-tempo-sync');"
            "if(sync&&!sync.checked)sync.click();"
            "const editor=document.querySelector('#rig-editor');"
            "const bpm=document.querySelector('#studio-pan-delay-tempo-bpm');"
            "return Boolean(editor&&!editor.hidden&&"
            "editor.closest('.effect-catalog-panel')&&"
            "editor.closest('.effect-catalog-panel').contains(editor)&&"
            "bpm&&!bpm.disabled&&bpm.offsetHeight>=44&&"
            "category.value==='delay'&&search.value==='studio pan delay')})()"
        )
    elif review_output is not None and mode == "rig-diatonic":
        review_prepare_expression = (
            "(()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');"
            "const box=document.querySelector('.effect-row input[data-effect=\"50\"]');"
            "if(!category||!search||!box)return false;category.value='pitch';"
            "category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='diatonic harmonizer';"
            "search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "const edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"50\"]');"
            "if(!edit)return false;edit.click();"
            "const scale=document.querySelector('#diatonic-harmonizer-scale');"
            "if(!scale)return false;scale.value='13';"
            "scale.dispatchEvent(new Event('change',{bubbles:true}));"
            "const notes=document.querySelector('#rig-editor [aria-controls=\"diatonic-notes\"]');"
            "if(!notes)return false;notes.click();"
            "const fields=[...document.querySelectorAll('#diatonic-harmonizer-custom-scale-controls input[type=\"number\"]')];"
            "const editor=document.querySelector('#rig-editor');"
            "return Boolean(editor&&!editor.hidden&&"
            "editor.closest('.effect-catalog-panel')&&"
            "editor.closest('.effect-catalog-panel').contains(editor)&&"
            "fields.length===8&&fields.slice(0,6).every(field=>field.offsetHeight>=44)&&"
            "category.value==='pitch'&&search.value==='diatonic harmonizer')})()"
        )
    elif (review_output is not None and mode == "rig-export" and
          os.environ.get("PRESET_SHARE_REVIEW_STATE") == "invalid-import"):
        review_prepare_expression = (
            "(async()=>{const status=document.querySelector('#preset-share-status');"
            "const input=document.querySelector('#preset-share-import-file');"
            "const apply=document.querySelector('#browser-preset-apply');"
            "const presetStatus=document.querySelector('#browser-preset-status');"
            "const beforeApply=apply?.disabled;const beforePreset=presetStatus?.value;"
            "const shared=JSON.parse(document.querySelector('#preset-share-preview').textContent);"
            "shared.preset.assets=[{id:'private-model',kind:'nam',path:'local/model.nam'}];"
            "const transfer=new DataTransfer();transfer.items.add(new File([JSON.stringify(shared)],"
            "'unsupported-asset.json',{type:'application/json'}));input.files=transfer.files;"
            "input.dispatchEvent(new Event('change',{bubbles:true}));"
            "const deadline=performance.now()+1500;while(performance.now()<deadline){"
            "if(status.textContent.startsWith('Import rejected;'))break;"
            "await new Promise(resolve=>setTimeout(resolve,10));}"
            "return status.textContent.startsWith('Import rejected;')&&"
            "apply.disabled===beforeApply&&presetStatus.value===beforePreset})()"
        )
    elif review_output is not None and mode in ("rig-recovery", "rig-ofuzz-recovery"):
        recovery_name = "Octave Fuzz recovery" if mode == "rig-ofuzz-recovery" else "Rig order"
        review_prepare_expression = (
            "(()=>{const panel=document.querySelector('#preset-recovery');"
            "const name=document.querySelector('#preset-draft-name');"
            "if(!panel||!name)return false;name.textContent=" +
            json.dumps(recovery_name) + ";panel.hidden=false;"
            "document.querySelector('#preset-recover')?.focus();"
            "return !panel.hidden&&name.textContent===" + json.dumps(recovery_name) + "})()"
        )

    keyboard_review = os.environ.get("RIG_LEGACY_NUMERIC_KEYBOARD_REVIEW") == "1"
    if keyboard_review and review_output is not None and mode == "rig-studio-delay":
        review_prepare_expression = (
            "(()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');"
            "const box=document.querySelector('.effect-row input[data-effect=\"123\"]');"
            "if(!category||!search||!box)return false;category.value='delay';"
            "category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='studio pan delay';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "const edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"123\"]');"
            "if(!edit)return false;edit.click();"
            "const sync=document.querySelector('#studio-pan-delay-tempo-sync');"
            "if(sync&&!sync.checked)sync.click();"
            "const field=document.querySelector('#studio-pan-delay-tempo-bpm');"
            "if(!field)return false;field.value='135';"
            "field.dispatchEvent(new Event('input',{bubbles:true}));"
            "field.dispatchEvent(new Event('change',{bubbles:true}));field.focus();"
            "field.scrollIntoView({block:'center'});"
            "return field.value==='135'&&document.activeElement===field&&"
            "category.value==='delay'&&search.value==='studio pan delay'})()"
        )
    elif keyboard_review and review_output is not None and mode == "rig-diatonic":
        review_prepare_expression = (
            "(()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');"
            "const box=document.querySelector('.effect-row input[data-effect=\"50\"]');"
            "if(!category||!search||!box)return false;category.value='pitch';"
            "category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='diatonic harmonizer';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "const edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"50\"]');"
            "if(!edit)return false;edit.click();"
            "const scale=document.querySelector('#diatonic-harmonizer-scale');"
            "if(!scale)return false;scale.value='13';"
            "scale.dispatchEvent(new Event('change',{bubbles:true}));"
            "const page=document.querySelector('#rig-editor [aria-controls=\"diatonic-notes\"]');"
            "if(!page)return false;page.click();"
            "const field=document.querySelector('#diatonic-harmonizer-custom-note-6');"
            "if(!field)return false;field.value='10';"
            "field.dispatchEvent(new Event('change',{bubbles:true}));field.focus();"
            "field.scrollIntoView({block:'center'});"
            "return field.value==='10'&&document.activeElement===field&&"
            "category.value==='pitch'&&search.value==='diatonic harmonizer'})()"
        )
    elif keyboard_review and review_output is not None and mode == "rig-gate":
        review_prepare_expression = (
            "(()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');"
            "const box=document.querySelector('.effect-row input[data-effect=\"4\"]');"
            "if(!category||!search||!box)return false;category.value='dynamics';"
            "category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='noise gate';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "const edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"4\"]');"
            "if(!edit)return false;edit.click();"
            "const field=document.querySelector('#noise-gate-threshold-db-exact-value');"
            "if(!field)return false;field.value='-74';"
            "field.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));field.focus();"
            "field.scrollIntoView({block:'center'});"
            "return field.value==='-74'&&document.activeElement===field&&"
            "category.value==='dynamics'&&search.value==='noise gate'})()"
        )
    elif keyboard_review and review_output is not None and mode == "rig-pedal-comp":
        review_prepare_expression = (
            "(()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');"
            "const box=document.querySelector('.effect-row input[data-effect=\"5\"]');"
            "if(!category||!search||!box)return false;category.value='dynamics';"
            "category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='pedal compressor';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "const edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"5\"]');"
            "if(!edit)return false;edit.click();"
            "const field=document.querySelector('#pedal-comp-attack-exact-value');"
            "const slider=document.querySelector('#pedal-comp-attack');"
            "if(!field||!slider)return false;field.value='37';"
            "field.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));"
            "field.focus();field.scrollIntoView({block:'center'});"
            "return field.value==='37'&&slider.value==='37'&&document.activeElement===field&&"
            "category.value==='dynamics'&&search.value==='pedal compressor'})()"
        )
    elif keyboard_review and review_output is not None and mode == "rig-optical":
        review_prepare_expression = (
            "(()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');"
            "const box=document.querySelector('.effect-row input[data-effect=\"23\"]');"
            "if(!category||!search||!box)return false;category.value='dynamics';"
            "category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='optical compressor';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "const edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"23\"]');"
            "if(!edit)return false;edit.click();"
            "const field=document.querySelector('#optical-threshold-db-exact-value');"
            "const slider=document.querySelector('#optical-threshold-db');"
            "if(!field||!slider)return false;field.value='-21.5';"
            "field.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));"
            "field.focus();field.scrollIntoView({block:'center'});"
            "return field.value==='-21.5'&&slider.value==='-21.5'&&document.activeElement===field&&"
            "category.value==='dynamics'&&search.value==='optical compressor'})()"
        )
    elif keyboard_review and review_output is not None and mode == "rig-swell":
        review_prepare_expression = (
            "(()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');"
            "const box=document.querySelector('.effect-row input[data-effect=\"32\"]');"
            "if(!category||!search||!box)return false;category.value='dynamics';"
            "category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='auto swell';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "const edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"32\"]');"
            "if(!edit)return false;edit.click();"
            "const field=document.querySelector('#auto-swell-attack-ms-exact-value');"
            "const slider=document.querySelector('#auto-swell-attack-ms');"
            "if(!field||!slider)return false;field.value='325';"
            "field.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));"
            "field.focus();field.scrollIntoView({block:'center'});"
            "return field.value==='325'&&slider.value==='325'&&document.activeElement===field&&"
            "category.value==='dynamics'&&search.value==='auto swell'})()"
        )
    elif keyboard_review and review_output is not None and mode == "rig-boost":
        review_prepare_expression = (
            "(()=>{const category=document.querySelector('#effect-category-filter');"
            "const search=document.querySelector('#effect-search');"
            "const box=document.querySelector('.effect-row input[data-effect=\"9\"]');"
            "if(!category||!search||!box)return false;category.value='drive';"
            "category.dispatchEvent(new Event('change',{bubbles:true}));"
            "search.value='clean boost';search.dispatchEvent(new Event('input',{bubbles:true}));"
            "if(!box.checked)box.click();"
            "const edit=document.querySelector('#catalog-rig-chain [data-catalog-rig-edit=\"9\"]');"
            "if(!edit)return false;edit.click();"
            "const field=document.querySelector('#clean-boost-db-exact-value');"
            "const slider=document.querySelector('#clean-boost-db');"
            "if(!field||!slider)return false;field.value='5.5';"
            "field.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));"
            "field.focus();field.scrollIntoView({block:'center'});"
            "return field.value==='5.5'&&slider.value==='5.5'&&document.activeElement===field&&"
            "category.value==='drive'&&search.value==='clean boost'})()"
        )
    elif mode == "practice-loop-keyboard" and review_output is not None:
        review_prepare_expression = (
            "(()=>{const panel=document.querySelector('.practice-loop-panel');"
            "const toggle=document.querySelector('#practice-loop-toggle');"
            "const result=document.querySelector('#browser-test-result');"
            "if(!panel||!toggle||!result||!panel.isConnected)return false;"
            "result.hidden=true;toggle.focus();panel.scrollIntoView({block:'start'});"
            "window.scrollBy(0,-Math.ceil((document.querySelector('.workspace-nav')?.getBoundingClientRect().height||0)+64));"
            "return result.dataset.status==='passed'&&result.hidden&&"
            "toggle.getAttribute('aria-pressed')==='true'&&"
            "document.activeElement===toggle})()"
        )
        if os.environ.get("UI14F102_COMPACT_PRACTICE_LOOP_REVIEW") == "1":
            review_before_capture_expression = (
                "(()=>{const panel=document.querySelector('.practice-loop-panel');"
                "const title=document.querySelector('#practice-loop-title');"
                "const status=document.querySelector('#practice-loop-status');"
                "const markA=document.querySelector('#practice-loop-mark-a');"
                "const markB=document.querySelector('#practice-loop-mark-b');"
                "const toggle=document.querySelector('#practice-loop-toggle');"
                "const nav=document.querySelector('.workspace-nav');"
                "const result=document.querySelector('#browser-test-result');"
                "if(!panel||!title||!status||!markA||!markB||!toggle||!nav||!result)return false;"
                "const controls=[markA,markB,toggle];const boxes=controls.map(control=>control.getBoundingClientRect());"
                "const navBottom=nav.getBoundingClientRect().bottom;const panelBox=panel.getBoundingClientRect();"
                "const titleBox=title.getBoundingClientRect();const statusBox=status.getBoundingClientRect();"
                "const state={testStatus:result.dataset.status||'',loopStatus:status.textContent.trim(),"
                "loopLive:status.getAttribute('aria-live'),loopPressed:toggle.getAttribute('aria-pressed'),"
                "markADisabled:markA.disabled,markBDisabled:markB.disabled,toggleDisabled:toggle.disabled,"
                "focusOnLoop:document.activeElement===toggle,focusVisible:toggle.matches(':focus-visible'),"
                "controlHeights:boxes.map(box=>box.height),controlRects:boxes.map(box=>({left:box.left,top:box.top,right:box.right,bottom:box.bottom})),"
                "titleTop:titleBox.top,panelTop:panelBox.top,panelBottom:panelBox.bottom,statusTop:statusBox.top,statusBottom:statusBox.bottom,"
                "navBottom,viewportWidth:innerWidth,viewportHeight:innerHeight,documentWidth:document.documentElement.scrollWidth};"
                "state.noOverlap=boxes.slice(1).every((box,index)=>boxes[index].bottom<=box.top);"
                "state.passed=state.testStatus==='passed'&&state.loopStatus.includes('A')&&state.loopStatus.includes('B')&&"
                "state.loopStatus.toLowerCase().includes('loop')&&state.loopLive==='polite'&&state.loopPressed==='true'&&"
                "state.markADisabled&&state.markBDisabled&&!state.toggleDisabled&&state.focusOnLoop&&state.focusVisible&&"
                "state.controlHeights.every(height=>height>=44)&&state.controlRects.every(box=>box.left>=0&&box.right<=innerWidth+1&&"
                "box.top>=state.navBottom+2&&box.bottom<=innerHeight)&&state.noOverlap&&state.titleTop>=state.navBottom+2&&"
                "state.statusTop>=state.navBottom+2&&state.statusBottom<=innerHeight&&state.panelBottom<=innerHeight&&"
                "state.documentWidth<=state.viewportWidth+1;return state})()"
            )
    elif (review_output is not None and mode == "rig-replace" and
          os.environ.get("RIG_CHANGE_TOUCH_PARAMETER_REVIEW") == "1"):
        review_prepare_expression = (
            "(()=>{const editor=document.querySelector('#vibrato-editor');"
            "const control=document.querySelector('#vibrato-rate-hz');"
            "const output=document.querySelector('#vibrato-rate-value');"
            "const result=document.querySelector('#browser-test-result');"
            "if(!editor||!control||!output||!result||!editor.isConnected)return false;"
            "editor.scrollIntoView({block:'center'});result.hidden=true;"
            "const rect=control.getBoundingClientRect();"
            "return result.dataset.status==='passed'&&Number(control.value)>6&&"
            "output.value===Number(control.value).toFixed(1)+' Hz'&&"
            "rect.top>=0&&rect.bottom<=window.innerHeight&&"
            "document.documentElement.scrollWidth<=window.innerWidth+1})()"
        )
    elif (review_output is not None and mode == "rig-handoff" and
          os.environ.get("RIG_TOUCH_BYPASS_REVIEW") == "1"):
        review_prepare_expression = (
            "(()=>{const panel=document.querySelector('.active-rig-overview');"
            "const result=document.querySelector('#browser-test-result');"
            "if(!panel||!result||result.dataset.status!=='passed')return false;"
            "panel.scrollIntoView({block:'start'});"
            "window.scrollBy(0,-Math.ceil((document.querySelector('.workspace-nav')?.getBoundingClientRect().height||0)+8));"
            "result.hidden=true;"
            "const blocks=[...panel.querySelectorAll('[data-focus-effect]')];"
            "const bypasses=[...panel.querySelectorAll('[data-bypass-effect]')];"
            "return blocks.length===2&&blocks[0].dataset.focusEffect==='9'&&"
            "blocks[1].dataset.focusEffect==='10'&&bypasses.length===2&&"
            "bypasses.every(button=>button.checkVisibility()&&button.getBoundingClientRect().height>=44)&&"
            "panel.scrollWidth<=panel.clientWidth+1&&"
            "document.documentElement.scrollWidth<=window.innerWidth+1})()"
        )
    elif (review_output is not None and mode == "rig-replace" and
          os.environ.get("RIG_CHANGE_ADD_KEEP_TOUCH_REVIEW") == "1"):
        review_prepare_expression = (
            "(()=>{const editor=document.querySelector('#vibrato-editor');"
            "const control=document.querySelector('#vibrato-rate-hz');"
            "const result=document.querySelector('#browser-test-result');"
            "if(!editor||!control||!result||!editor.isConnected)return false;"
            "editor.scrollIntoView({block:'center'});result.hidden=true;"
            "const rect=control.getBoundingClientRect();"
            "return result.dataset.status==='passed'&&rect.top>=0&&rect.bottom<=window.innerHeight&&"
            "document.documentElement.scrollWidth<=window.innerWidth+1})()"
        )
    elif (review_output is not None and mode == "rig-replace" and
          os.environ.get("RIG_CHANGE_ADD_KEEP_REVIEW") == "1"):
        review_prepare_expression = (
            "(()=>{const chain=document.querySelector('#active-rig-effects');"
            "const block=chain?.querySelector('[data-focus-effect=\"19\"]');"
            "const result=document.querySelector('#browser-test-result');"
            "if(!chain||!block||!result||!block.isConnected)return false;"
            "result.hidden=true;block.focus({preventScroll:true});block.scrollIntoView({block:'center'});"
            "return result.dataset.status==='passed'&&document.activeElement===block&&"
            "block.matches(':focus-visible')&&block.offsetHeight>=44&&"
            "document.documentElement.scrollWidth<=window.innerWidth+1})()"
        )
    elif (review_output is not None and mode == "rig-replace" and
          os.environ.get("RIG_CHANGE_TABLET_ADD_KEEP_REVIEW") == "1"):
        review_prepare_expression = (
            "(()=>{const editor=document.querySelector('#vibrato-editor');"
            "const rate=document.querySelector('#vibrato-rate-hz');"
            "const output=document.querySelector('#vibrato-rate-value');"
            "const block=document.querySelector('#active-rig-effects [data-focus-effect=\"19\"]');"
            "const panel=document.querySelector('#rig-editor');"
            "const neighbors=document.querySelector('#rig-neighbors');"
            "const nav=document.querySelector('.workspace-nav');"
            "const result=document.querySelector('#browser-test-result');"
            "if(!editor||!rate||!output||!block||!panel||!neighbors||!nav||!result||!editor.isConnected)return false;"
            "neighbors.scrollIntoView({block:'center'});result.hidden=true;"
            "const rect=rate.getBoundingClientRect();"
            "const navBottom=nav.getBoundingClientRect().bottom;"
            "const neighborRect=neighbors.getBoundingClientRect();"
            "return result.dataset.status==='passed'&&block.getAttribute('aria-pressed')==='true'&&"
            "editor.checkVisibility()&&rate.value==='5'&&output.value==='5.0 Hz'&&"
            "neighborRect.top>=navBottom+4&&neighborRect.bottom<=innerHeight&&"
            "rect.top>=0&&rect.bottom<=innerHeight&&"
            "document.documentElement.scrollWidth<=innerWidth+1})()"
        )
    elif (review_output is not None and mode == "rig-replace" and
          os.environ.get("RIG_CHANGE_KEYBOARD_REVIEW") == "1"):
        review_prepare_expression = (
            "(()=>{const panel=document.querySelector('.rig-change-tool');"
            "const target=document.querySelector('#rig-change-target');"
            "const search=document.querySelector('#rig-change-search');"
            "const result=document.querySelector('#browser-test-result');"
            "if(!panel||!target||!search||!result||!panel.isConnected)return false;"
            "result.hidden=true;panel.scrollIntoView({block:'center'});"
            "return target.matches(':focus-visible')&&target.value==='10'&&"
            "search.value==='transparent overdrive'&&"
            "document.documentElement.scrollWidth<=window.innerWidth+1})()"
        )

    if (review_output is not None and mode == "workspace-route" and
            os.environ.get("UI14F59_EFFECT_NUMBER_CONTRAST_REVIEW") == "1"):
        review_prepare_expression = (
            "(()=>{const enabled=document.querySelector('#effects-list .effect-row.is-enabled .effect-number');"
            "const bypassed=document.querySelector('#effects-list .effect-row:not(.is-enabled) .effect-number');"
            "const result=document.querySelector('#browser-test-result');"
            "const nav=document.querySelector('.workspace-nav');"
            "if(!enabled||!bypassed||!result||!nav||result.dataset.status!=='passed')return false;"
            "result.hidden=true;enabled.scrollIntoView({block:'center'});"
            "const first=enabled.getBoundingClientRect();const second=bypassed.getBoundingClientRect();"
            "const navBottom=nav.getBoundingClientRect().bottom;"
            "return first.top>=navBottom&&first.bottom<=innerHeight&&"
            "second.top>=navBottom&&second.bottom<=innerHeight&&"
            "document.documentElement.scrollWidth<=innerWidth+1})()"
        )

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("RIG_MONOSYNTH_KEYBOARD_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const panel=document.querySelector('#mono-guitar-synth-fm-controls');"
            "const play=document.querySelector('#play-button');const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!panel||panel.hidden||!play||play.disabled||!status)return false;"
            "result.hidden=true;panel.open=true;play.click();const deadline=performance.now()+2000;"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_after_capture_expression = (
            "(async()=>{const panel=document.querySelector('#mono-guitar-synth-fm-controls');"
            "const control=document.querySelector('#mono-guitar-synth-fm-index');"
            "const output=document.querySelector('#mono-guitar-synth-fm-index-value');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!panel||!control||!output||!status||!nav)return false;"
            "await new Promise(resolve=>setTimeout(resolve,75));const box=control.parentElement.getBoundingClientRect();"
            "const state={status:status.textContent.trim(),waveform:document.querySelector('#mono-guitar-synth-waveform')?.value,"
            "active:document.activeElement?.id,focusVisible:control.matches(':focus-visible'),value:control.value,"
            "label:output.value,controlHeight:box.height,top:box.top,bottom:box.bottom,"
            "navigationBottom:nav.getBoundingClientRect().bottom,viewportWidth:innerWidth,"
            "documentWidth:document.documentElement.scrollWidth};"
            "if(state.status!=='Playing processed chain'||state.waveform!=='9'||state.active!==control.id||"
            "!state.focusVisible||state.value!=='1.55'||state.label!=='1.55×'||state.controlHeight<44||"
            "state.top<state.navigationBottom+2||state.bottom>innerHeight||"
            "state.documentWidth>state.viewportWidth+1)return false;return {passed:true,...state}})()"
        )
        review_tab_start_selector = "#mono-guitar-synth-fm-controls > summary"
        review_tab_count = 2
        review_focus_selector = "#mono-guitar-synth-fm-index"
        review_key = "ArrowRight"
        review_key_count = 1

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("RIG_MONOSYNTH_PAGE_KEYBOARD_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const voice=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-voice\"]');"
            "const track=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-track\"]');"
            "const play=document.querySelector('#play-button');const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!voice||!track||!play||play.disabled||!status)return false;"
            "result.hidden=true;if(voice.getAttribute('aria-pressed')!=='true')voice.click();"
            "const deadline=performance.now()+2000;play.click();"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_after_capture_expression = (
            "(async()=>{const voice=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-voice\"]');"
            "const track=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-track\"]');"
            "const voicePage=document.querySelector('#mono-voice');const trackPage=document.querySelector('#mono-track');"
            "const gate=document.querySelector('#mono-guitar-synth-gate-threshold-db');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!voice||!track||!voicePage||!trackPage||!gate||!status||!nav)return false;"
            "await new Promise(resolve=>setTimeout(resolve,75));const tabBox=track.getBoundingClientRect();"
            "const controlBox=gate.parentElement.getBoundingClientRect();const navigationBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),selected:track.getAttribute('aria-pressed'),"
            "voiceSelected:voice.getAttribute('aria-pressed'),voiceHidden:voicePage.hidden,trackHidden:trackPage.hidden,"
            "active:document.activeElement?.id,focusVisible:track.matches(':focus-visible'),tabHeight:tabBox.height,"
            "tabTop:tabBox.top,controlTop:controlBox.top,controlBottom:controlBox.bottom,controlHeight:controlBox.height,"
            "navigationBottom,viewportWidth:innerWidth,documentWidth:document.documentElement.scrollWidth};"
            "const passed=state.status==='Playing processed chain'&&state.selected==='true'&&"
            "state.voiceSelected==='false'&&state.voiceHidden&&!state.trackHidden&&state.active===track.id&&"
            "state.focusVisible&&state.tabHeight>=44&&state.controlHeight>=44&&"
            "state.tabTop>=navigationBottom+2&&state.controlTop>=navigationBottom+2&&"
            "state.controlBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1;"
            "return {passed,...state}})()"
        )
        review_tab_start_selector = '#mono-editor .editor-pages button[aria-controls="mono-voice"]'
        review_tab_count = 1
        review_focus_selector = '#mono-editor .editor-pages button[aria-controls="mono-track"]'
        review_key = "Enter"
        review_key_count = 1

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("RIG_MONOSYNTH_ARP_PAGE_KEYBOARD_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const track=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-track\"]');"
            "const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const play=document.querySelector('#play-button');const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!track||!arp||!enabled||!play||play.disabled||!status)return false;"
            "if(enabled.checked)enabled.click();if(enabled.checked)return false;"
            "result.hidden=true;track.click();if(track.getAttribute('aria-pressed')!=='true')return false;"
            "const deadline=performance.now()+2000;play.click();"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_after_capture_expression = (
            "(async()=>{const track=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-track\"]');"
            "const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const trackPage=document.querySelector('#mono-track');const arpPage=document.querySelector('#mono-arp');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!track||!arp||!trackPage||!arpPage||!enabled||!status||!nav)return false;"
            "await new Promise(resolve=>setTimeout(resolve,75));const tabBox=arp.getBoundingClientRect();"
            "const controlBox=enabled.parentElement.getBoundingClientRect();const navigationBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),selected:arp.getAttribute('aria-pressed'),"
            "trackSelected:track.getAttribute('aria-pressed'),trackHidden:trackPage.hidden,arpHidden:arpPage.hidden,"
            "arpEnabled:enabled.checked,active:document.activeElement?.id,focusVisible:arp.matches(':focus-visible'),"
            "tabHeight:tabBox.height,tabTop:tabBox.top,controlTop:controlBox.top,controlBottom:controlBox.bottom,"
            "controlHeight:controlBox.height,navigationBottom,viewportWidth:innerWidth,"
            "documentWidth:document.documentElement.scrollWidth};"
            "const passed=state.status==='Playing processed chain'&&state.selected==='true'&&"
            "state.trackSelected==='false'&&state.trackHidden&&!state.arpHidden&&!state.arpEnabled&&"
            "state.active===arp.id&&state.focusVisible&&state.tabHeight>=44&&state.controlHeight>=44&&"
            "state.tabTop>=navigationBottom+2&&state.controlTop>=navigationBottom+2&&"
            "state.controlBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1;"
            "return {passed,...state}})()"
        )
        review_tab_start_selector = '#mono-editor .editor-pages button[aria-controls="mono-track"]'
        review_tab_count = 1
        review_focus_selector = '#mono-editor .editor-pages button[aria-controls="mono-arp"]'
        review_key = "Enter"
        review_key_count = 1

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("RIG_MONOSYNTH_STEPS_PAGE_KEYBOARD_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const steps=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const play=document.querySelector('#play-button');const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!arp||!steps||!enabled||!play||play.disabled||!status)return false;"
            "if(!enabled.checked)enabled.click();if(!enabled.checked)return false;"
            "if(arp.getAttribute('aria-pressed')!=='true')arp.click();"
            "if(arp.getAttribute('aria-pressed')!=='true'||steps.disabled)return false;"
            "result.hidden=true;const deadline=performance.now()+2000;play.click();"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_after_capture_expression = (
            "(async()=>{const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const steps=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const arpPage=document.querySelector('#mono-arp');const stepsPage=document.querySelector('#mono-steps');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const firstStep=document.querySelector('#mono-guitar-synth-arp-step-1');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!arp||!steps||!arpPage||!stepsPage||!enabled||!activeSteps||!firstStep||!status||!nav)return false;"
            "await new Promise(resolve=>setTimeout(resolve,75));const tabBox=steps.getBoundingClientRect();"
            "const controlBox=activeSteps.parentElement.getBoundingClientRect();"
            "const bankBox=firstStep.parentElement.getBoundingClientRect();"
            "const navigationBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),selected:steps.getAttribute('aria-pressed'),"
            "arpSelected:arp.getAttribute('aria-pressed'),arpHidden:arpPage.hidden,stepsHidden:stepsPage.hidden,"
            "arpEnabled:enabled.checked,active:document.activeElement?.id,focusVisible:steps.matches(':focus-visible'),"
            "tabHeight:tabBox.height,tabTop:tabBox.top,controlTop:controlBox.top,controlBottom:controlBox.bottom,"
            "controlHeight:controlBox.height,bankTop:bankBox.top,bankBottom:bankBox.bottom,bankHeight:bankBox.height,"
            "navigationBottom,viewportWidth:innerWidth,documentWidth:document.documentElement.scrollWidth};"
            "const passed=state.status==='Playing processed chain'&&state.selected==='true'&&"
            "state.arpSelected==='false'&&state.arpHidden&&!state.stepsHidden&&state.arpEnabled&&"
            "state.active===steps.id&&state.focusVisible&&state.tabHeight>=44&&state.controlHeight>=44&&"
            "state.bankHeight>=44&&state.tabTop>=navigationBottom+2&&state.controlTop>=navigationBottom+2&&"
            "state.controlBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1;"
            "return {passed,...state}})()"
        )
        review_tab_start_selector = '#mono-editor .editor-pages button[aria-controls="mono-arp"]'
        review_tab_count = 1
        review_focus_selector = '#mono-editor .editor-pages button[aria-controls="mono-steps"]'
        review_key = "Enter"
        review_key_count = 1

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("RIG_MONOSYNTH_STEPS_BANK_KEYBOARD_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const bankOne=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-0\"]');"
            "const bankTwo=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-1\"]');"
            "const play=document.querySelector('#play-button');const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!stepsTab||!enabled||!activeSteps||!bankOne||!bankTwo||!play||play.disabled||!status)return false;"
            "if(!enabled.checked)enabled.click();if(!enabled.checked||stepsTab.disabled)return false;"
            "stepsTab.click();if(stepsTab.getAttribute('aria-pressed')!=='true')return false;"
            "activeSteps.value='8';activeSteps.dispatchEvent(new Event('input',{bubbles:true}));"
            "activeSteps.dispatchEvent(new Event('change',{bubbles:true}));"
            "if(activeSteps.value!=='8'||bankTwo.disabled||bankOne.getAttribute('aria-pressed')!=='true')return false;"
            "result.hidden=true;const deadline=performance.now()+2000;play.click();"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_after_capture_expression = (
            "(async()=>{const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const bankOne=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-0\"]');"
            "const bankTwo=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-1\"]');"
            "const page=document.querySelector('#mono-steps');const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const stepFive=document.querySelector('#mono-guitar-synth-arp-step-5');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!stepsTab||!bankOne||!bankTwo||!page||!activeSteps||!stepFive||!status||!nav)return false;"
            "await new Promise(resolve=>setTimeout(resolve,75));const box=stepFive.parentElement.getBoundingClientRect();"
            "const tabBox=stepsTab.getBoundingClientRect();"
            "const navigationBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),stepsSelected:stepsTab.getAttribute('aria-pressed'),"
            "pageHidden:page.hidden,activeSteps:Number(activeSteps.value),bankOne:bankOne.getAttribute('aria-pressed'),"
            "bankTwo:bankTwo.getAttribute('aria-pressed'),bankTwoDisabled:bankTwo.disabled,stepFiveHidden:stepFive.parentElement.hidden,"
            "active:document.activeElement?.id,focusVisible:bankTwo.matches(':focus-visible'),value:Number(stepFive.value),"
            "tabTop:tabBox.top,tabBottom:tabBox.bottom,tabHeight:tabBox.height,"
            "boxTop:box.top,boxBottom:box.bottom,boxHeight:box.height,navigationBottom,viewportWidth:innerWidth,"
            "documentWidth:document.documentElement.scrollWidth};"
            "const passed=state.status==='Playing processed chain'&&state.stepsSelected==='true'&&!state.pageHidden&&"
            "state.activeSteps===8&&state.bankOne==='false'&&state.bankTwo==='true'&&!state.bankTwoDisabled&&"
            "!state.stepFiveHidden&&document.activeElement===bankTwo&&state.focusVisible&&"
            "state.boxHeight>=44&&state.boxTop>=navigationBottom+2&&state.boxBottom<=innerHeight&&"
            "state.tabHeight>=44&&state.tabTop>=navigationBottom+2&&state.tabBottom<=innerHeight&&"
            "state.documentWidth<=state.viewportWidth+1;return {passed,...state}})()"
        )
        review_selector = "#mono-steps"
        review_tab_start_selector = '#mono-editor .editor-pages button[aria-controls="mono-bank-0"]'
        review_tab_count = 1
        review_focus_selector = '#mono-editor .editor-pages button[aria-controls="mono-bank-1"]'
        review_key = "Enter"
        review_key_count = 1

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("RIG_MONOSYNTH_STEPS_VALUE_KEYBOARD_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const bankTwo=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-1\"]');"
            "const stepFive=document.querySelector('#mono-guitar-synth-arp-step-5');"
            "const play=document.querySelector('#play-button');const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!stepsTab||!enabled||!activeSteps||!bankTwo||!stepFive||!play||play.disabled||!status)return false;"
            "if(!enabled.checked)enabled.click();if(!enabled.checked||stepsTab.disabled)return false;"
            "stepsTab.click();if(stepsTab.getAttribute('aria-pressed')!=='true')return false;"
            "activeSteps.value='8';activeSteps.dispatchEvent(new Event('input',{bubbles:true}));"
            "activeSteps.dispatchEvent(new Event('change',{bubbles:true}));"
            "if(activeSteps.value!=='8'||bankTwo.disabled||stepFive.value!=='0')return false;"
            "bankTwo.click();if(bankTwo.getAttribute('aria-pressed')!=='true')return false;"
            "result.hidden=true;const deadline=performance.now()+2000;play.click();"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_after_capture_expression = (
            "(async()=>{const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const bankTwo=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-1\"]');"
            "const page=document.querySelector('#mono-steps');const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const stepFive=document.querySelector('#mono-guitar-synth-arp-step-5');"
            "const output=document.querySelector('#mono-guitar-synth-arp-step-5-value');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!stepsTab||!bankTwo||!page||!activeSteps||!stepFive||!output||!status||!nav)return false;"
            "await new Promise(resolve=>setTimeout(resolve,75));const box=stepFive.parentElement.getBoundingClientRect();"
            "const tabBox=stepsTab.getBoundingClientRect();"
            "const navigationBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),stepsSelected:stepsTab.getAttribute('aria-pressed'),"
            "pageHidden:page.hidden,activeSteps:Number(activeSteps.value),bankTwo:bankTwo.getAttribute('aria-pressed'),"
            "stepFiveHidden:stepFive.parentElement.hidden,active:document.activeElement?.id,"
            "focusVisible:stepFive.matches(':focus-visible'),value:Number(stepFive.value),output:output.value,"
            "tabTop:tabBox.top,tabBottom:tabBox.bottom,tabHeight:tabBox.height,"
            "boxTop:box.top,boxBottom:box.bottom,boxHeight:box.height,navigationBottom,viewportWidth:innerWidth,"
            "documentWidth:document.documentElement.scrollWidth};"
            "const passed=state.status==='Playing processed chain'&&state.stepsSelected==='true'&&!state.pageHidden&&"
            "state.activeSteps===8&&state.bankTwo==='true'&&!state.stepFiveHidden&&state.active===stepFive.id&&"
            "state.focusVisible&&state.value===1&&state.output==='+1 semitones'&&state.boxHeight>=44&&"
            "state.boxTop>=navigationBottom+2&&state.boxBottom<=innerHeight&&state.tabHeight>=44&&"
            "state.tabTop>=navigationBottom+2&&state.tabBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1;"
            "return {passed,...state}})()"
        )
        review_selector = "#mono-steps"
        review_tab_start_selector = '#mono-editor .editor-pages button[aria-controls="mono-bank-1"]'
        review_tab_count = 1
        review_focus_selector = "#mono-guitar-synth-arp-step-5"
        review_key = "ArrowRight"
        review_key_count = 1

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("RIG_MONOSYNTH_STEPS_UPPER_BANK_KEYBOARD_REVIEW")):
        review_case = os.environ["RIG_MONOSYNTH_STEPS_UPPER_BANK_KEYBOARD_REVIEW"]
        review_cases = {
            "bank-9-12": {"bank": 2, "step": 9, "start_bank": 0, "tabs": 2, "key": "Enter", "key_count": 1},
            "bank-13-16": {"bank": 3, "step": 13, "start_bank": 0, "tabs": 3, "key": "Enter", "key_count": 1},
            "step-16-high": {"bank": 3, "step": 16, "start_bank": 3, "tabs": 7, "key": "ArrowRight", "key_count": 12},
        }
        if review_case not in review_cases:
            raise RuntimeError("Unknown Mono Guitar Synth upper step-bank review case: " + review_case)
        review_spec = review_cases[review_case]
        bank_index = int(review_spec["bank"])
        start_bank_index = int(review_spec["start_bank"])
        step_index = int(review_spec["step"])
        active_bank_selector = f'#mono-editor .editor-pages button[aria-controls="mono-bank-{bank_index}"]'
        start_bank_selector = f'#mono-editor .editor-pages button[aria-controls="mono-bank-{start_bank_index}"]'
        step_selector = f"#mono-guitar-synth-arp-step-{step_index}"
        focus_selector = active_bank_selector if review_case != "step-16-high" else step_selector
        bank_queries = ",".join(
            "document.querySelector(" + json.dumps(
                f'#mono-editor .editor-pages button[aria-controls="mono-bank-{index}"]'
            ) + ")"
            for index in range(4)
        )
        focus_expression = "document.activeElement===bank" if review_case != "step-16-high" else "document.activeElement===step"
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const stepControls=Array.from({length:16},(_,index)=>document.querySelector('#mono-guitar-synth-arp-step-'+(index+1)));"
            "const banks=[" + bank_queries + "];"
            "const startBank=banks[" + str(start_bank_index) + "];"
            "const selectedBank=banks[" + str(bank_index) + "];"
            "const play=document.querySelector('#play-button');const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!stepsTab||!enabled||!activeSteps||banks.some(bank=>!bank)||"
            "!startBank||!selectedBank||!play||play.disabled||!status)return false;"
            "if(!enabled.checked)enabled.click();if(!enabled.checked||stepsTab.disabled)return false;"
            "stepsTab.click();if(stepsTab.getAttribute('aria-pressed')!=='true')return false;"
            "activeSteps.value='16';activeSteps.dispatchEvent(new Event('input',{bubbles:true}));"
            "activeSteps.dispatchEvent(new Event('change',{bubbles:true}));"
            "if(activeSteps.value!=='16'||selectedBank.disabled)return false;"
            "if(stepControls.some(step=>!step))return false;"
            "for(const step of stepControls){step.value='0';step.dispatchEvent(new Event('input',{bubbles:true}));"
            "step.dispatchEvent(new Event('change',{bubbles:true}))}"
            "if(stepControls.some(step=>step.value!=='0'))return false;"
            "startBank.click();if(startBank.getAttribute('aria-pressed')!=='true')return false;"
            "result.hidden=true;const deadline=performance.now()+2000;play.click();"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        expected_value = 12 if review_case == "step-16-high" else 0
        expected_text = f"+{expected_value} semitones" if expected_value > 0 else "0 semitones"
        review_after_capture_expression = (
            "(async()=>{const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const page=document.querySelector('#mono-steps');const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const bank=document.querySelector(" + json.dumps(active_bank_selector) + ");"
            "const bankPage=document.querySelector(" + json.dumps(f"#mono-bank-{bank_index}") + ");"
            "const step=document.querySelector(" + json.dumps(step_selector) + ");"
            "const output=document.querySelector(" + json.dumps(f"#mono-guitar-synth-arp-step-{step_index}-value") + ");"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!stepsTab||!page||!activeSteps||!bank||!bankPage||!step||!output||!status||!nav)return false;"
            "await new Promise(resolve=>setTimeout(resolve,75));const box=step.parentElement.getBoundingClientRect();"
            "const tabBox=stepsTab.getBoundingClientRect();const navigationBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),stepsSelected:stepsTab.getAttribute('aria-pressed'),"
            "pageHidden:page.hidden,activeSteps:Number(activeSteps.value),bankSelected:bank.getAttribute('aria-pressed'),"
            "bankHidden:bankPage.hidden,stepHidden:step.parentElement.hidden,active:document.activeElement?.id,"
            "focusVisible:document.activeElement?.matches(':focus-visible'),value:Number(step.value),output:output.value,"
            "tabTop:tabBox.top,tabBottom:tabBox.bottom,tabHeight:tabBox.height,boxTop:box.top,boxBottom:box.bottom,"
            "boxHeight:box.height,navigationBottom,viewportWidth:innerWidth,documentWidth:document.documentElement.scrollWidth};"
            "const passed=state.status==='Playing processed chain'&&state.stepsSelected==='true'&&!state.pageHidden&&"
            "state.activeSteps===16&&state.bankSelected==='true'&&!state.bankHidden&&!state.stepHidden&&"
            + focus_expression + "&&state.focusVisible&&state.value===" +
            str(expected_value) + "&&state.output===" + json.dumps(expected_text) + "&&state.boxHeight>=44&&"
            "state.boxTop>=navigationBottom+2&&state.boxBottom<=innerHeight&&state.tabHeight>=44&&"
            "state.tabTop>=navigationBottom+2&&state.tabBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1;"
            "return {passed,...state}})()"
        )
        review_selector = "#mono-steps"
        review_tab_start_selector = start_bank_selector
        review_tab_count = int(review_spec["tabs"])
        review_focus_selector = focus_selector
        review_key = str(review_spec["key"])
        review_key_count = int(review_spec["key_count"])

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("RIG_MONOSYNTH_STEPS_BANK_PERSISTENCE_KEYBOARD_REVIEW")):
        review_case = os.environ["RIG_MONOSYNTH_STEPS_BANK_PERSISTENCE_KEYBOARD_REVIEW"]
        review_cases = {
            "bank-9-12": {"bank": 2, "step": 9, "other_bank": 3, "tabs": 2, "value": 7},
            "bank-13-16": {"bank": 3, "step": 13, "other_bank": 2, "tabs": 3, "value": -5},
        }
        if review_case not in review_cases:
            raise RuntimeError("Unknown Mono Guitar Synth bank-persistence review case: " + review_case)
        review_spec = review_cases[review_case]
        bank_index = int(review_spec["bank"])
        other_bank_index = int(review_spec["other_bank"])
        step_index = int(review_spec["step"])
        value = int(review_spec["value"])
        bank_selector = f'#mono-editor .editor-pages button[aria-controls="mono-bank-{bank_index}"]'
        other_bank_selector = f'#mono-editor .editor-pages button[aria-controls="mono-bank-{other_bank_index}"]'
        step_selector = f"#mono-guitar-synth-arp-step-{step_index}"
        output_selector = f"#mono-guitar-synth-arp-step-{step_index}-value"
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const steps=Array.from({length:16},(_,index)=>document.querySelector('#mono-guitar-synth-arp-step-'+(index+1)));"
            "const banks=Array.from({length:4},(_,index)=>document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-'+index+'\"]'));"
            "const play=document.querySelector('#play-button');const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!stepsTab||!enabled||!activeSteps||steps.some(step=>!step)||"
            "banks.some(bank=>!bank)||!play||play.disabled||!status)return false;"
            "if(!enabled.checked)enabled.click();if(!enabled.checked||stepsTab.disabled)return false;"
            "stepsTab.click();if(stepsTab.getAttribute('aria-pressed')!=='true')return false;"
            "activeSteps.value='16';activeSteps.dispatchEvent(new Event('input',{bubbles:true}));"
            "activeSteps.dispatchEvent(new Event('change',{bubbles:true}));if(activeSteps.value!=='16')return false;"
            "for(const step of steps){step.value='0';step.dispatchEvent(new Event('input',{bubbles:true}));"
            "step.dispatchEvent(new Event('change',{bubbles:true}))}"
            "const first=steps[8];const last=steps[12];first.value='7';last.value='-5';"
            "for(const step of [first,last]){step.dispatchEvent(new Event('input',{bubbles:true}));"
            "step.dispatchEvent(new Event('change',{bubbles:true}))}"
            "const firstOutput=document.querySelector('#mono-guitar-synth-arp-step-9-value');"
            "const lastOutput=document.querySelector('#mono-guitar-synth-arp-step-13-value');"
            "if(first.value!=='7'||last.value!=='-5'||firstOutput?.value!=='+7 semitones'||"
            "lastOutput?.value!=='-5 semitones'||banks[0].getAttribute('aria-pressed')!=='true')return false;"
            "window.__ui14f82BankHistory=[];for(const bank of banks)bank.addEventListener('click',()=>"
            "window.__ui14f82BankHistory.push(bank.getAttribute('aria-controls')));"
            "result.hidden=true;const deadline=performance.now()+2000;play.click();"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        selected_text = f"+{value} semitones" if value > 0 else f"{value} semitones"
        review_after_capture_expression = (
            "(async()=>{const page=document.querySelector('#mono-steps');"
            "const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const target=document.querySelector(" + json.dumps(bank_selector) + ");"
            "const other=document.querySelector(" + json.dumps(other_bank_selector) + ");"
            "const targetPage=document.querySelector(" + json.dumps(f"#mono-bank-{bank_index}") + ");"
            "const otherPage=document.querySelector(" + json.dumps(f"#mono-bank-{other_bank_index}") + ");"
            "const step=document.querySelector(" + json.dumps(step_selector) + ");"
            "const output=document.querySelector(" + json.dumps(output_selector) + ");"
            "const stepNine=document.querySelector('#mono-guitar-synth-arp-step-9');"
            "const stepThirteen=document.querySelector('#mono-guitar-synth-arp-step-13');"
            "const outputNine=document.querySelector('#mono-guitar-synth-arp-step-9-value');"
            "const outputThirteen=document.querySelector('#mono-guitar-synth-arp-step-13-value');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!page||!stepsTab||!target||!other||!targetPage||!otherPage||!step||!output||"
            "!stepNine||!stepThirteen||!outputNine||!outputThirteen||!status||!nav)return false;"
            "const expectedTargetValue=" + str(value) + ";const expectedTargetText=" + json.dumps(selected_text) + ";"
            "if(Number(stepNine.value)!==7||Number(stepThirteen.value)!==-5||step.value!==String(expectedTargetValue)||output.value!==expectedTargetText)return false;"
            "await new Promise(resolve=>requestAnimationFrame(resolve));"
            "const tabBox=stepsTab.getBoundingClientRect();const box=step.parentElement.getBoundingClientRect();"
            "const navigationBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),stepsSelected:stepsTab.getAttribute('aria-pressed'),"
            "targetSelected:target.getAttribute('aria-pressed'),otherSelected:other.getAttribute('aria-pressed'),"
            "targetHidden:targetPage.hidden,otherHidden:otherPage.hidden,active:document.activeElement?.getAttribute('aria-controls')||'',"
            "bankHistory:window.__ui14f82BankHistory||[],"
            "focusVisible:target.matches(':focus-visible'),stepValue:Number(step.value),stepOutput:output.value,"
            "stepNine:Number(stepNine.value),stepNineOutput:outputNine.value,stepThirteen:Number(stepThirteen.value),"
            "stepThirteenOutput:outputThirteen.value,tabTop:tabBox.top,tabBottom:tabBox.bottom,tabHeight:tabBox.height,"
            "boxTop:box.top,boxBottom:box.bottom,boxHeight:box.height,navigationBottom,viewportWidth:innerWidth,"
            "documentWidth:document.documentElement.scrollWidth};"
            "const passed=state.status==='Playing processed chain'&&state.stepsSelected==='true'&&"
            "state.targetSelected==='true'&&state.otherSelected==='false'&&!state.targetHidden&&state.otherHidden&&"
            "state.active===target.getAttribute('aria-controls')&&state.focusVisible&&state.stepValue===expectedTargetValue&&"
            "state.stepOutput===expectedTargetText&&state.stepNine===7&&state.stepNineOutput==='+7 semitones'&&"
            "state.stepThirteen===-5&&state.stepThirteenOutput==='-5 semitones'&&"
            "state.bankHistory.join(',')===" + json.dumps(
                ",".join([f"mono-bank-{bank_index}", f"mono-bank-{other_bank_index}", f"mono-bank-{bank_index}"])
            ) + "&&state.tabHeight>=44&&"
            "state.tabTop>=navigationBottom+2&&state.tabBottom<=innerHeight&&state.boxHeight>=44&&"
            "state.boxTop>=navigationBottom+2&&state.boxBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1;"
            "return {passed,...state}})()"
        )
        review_selector = "#mono-steps"
        review_tab_start_selector = '#mono-editor .editor-pages button[aria-controls="mono-bank-0"]'
        review_tab_count = int(review_spec["tabs"])
        review_focus_selector = bank_selector
        review_key = "Enter"
        review_key_count = 1
        review_after_capture_keys = (
            [("Tab", False), ("Enter", False), ("Tab", True), ("Enter", False)]
            if bank_index == 2 else
            [("Tab", True), ("Enter", False), ("Tab", False), ("Enter", False)]
        )

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("RIG_MONOSYNTH_STEPS_COUNT_BANKS_KEYBOARD_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const steps=Array.from({length:16},(_,index)=>document.querySelector('#mono-guitar-synth-arp-step-'+(index+1)));"
            "const banks=Array.from({length:4},(_,index)=>document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-'+index+'\"]'));"
            "const play=document.querySelector('#play-button');const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!stepsTab||!enabled||!activeSteps||steps.some(step=>!step)||"
            "banks.some(bank=>!bank)||!play||play.disabled||!status)return false;"
            "if(!enabled.checked)enabled.click();if(!enabled.checked||stepsTab.disabled)return false;"
            "stepsTab.click();if(stepsTab.getAttribute('aria-pressed')!=='true')return false;"
            "activeSteps.value='16';activeSteps.dispatchEvent(new Event('input',{bubbles:true}));"
            "activeSteps.dispatchEvent(new Event('change',{bubbles:true}));if(activeSteps.value!=='16')return false;"
            "for(const step of steps){step.value='0';step.dispatchEvent(new Event('input',{bubbles:true}));"
            "step.dispatchEvent(new Event('change',{bubbles:true}))}"
            "steps[8].value='7';steps[12].value='-5';for(const step of [steps[8],steps[12]]){"
            "step.dispatchEvent(new Event('input',{bubbles:true}));step.dispatchEvent(new Event('change',{bubbles:true}))}"
            "banks[3].click();if(banks[3].getAttribute('aria-pressed')!=='true')return false;"
            "if(steps[8].value!=='7'||steps[12].value!=='-5')return false;"
            "result.hidden=true;const deadline=performance.now()+2000;play.click();"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_before_capture_expression = (
            "(()=>{const page=document.querySelector('#mono-steps');"
            "const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const banks=Array.from({length:4},(_,index)=>document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-'+index+'\"]'));"
            "const bankPages=Array.from({length:4},(_,index)=>document.querySelector('#mono-bank-'+index));"
            "const stepNine=document.querySelector('#mono-guitar-synth-arp-step-9');"
            "const stepThirteen=document.querySelector('#mono-guitar-synth-arp-step-13');"
            "const outputNine=document.querySelector('#mono-guitar-synth-arp-step-9-value');"
            "const outputThirteen=document.querySelector('#mono-guitar-synth-arp-step-13-value');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!page||!stepsTab||!activeSteps||banks.some(bank=>!bank)||bankPages.some(bank=>!bank)||"
            "!stepNine||!stepThirteen||!outputNine||!outputThirteen||!status||!nav)return false;"
            "const countBox=activeSteps.parentElement.getBoundingClientRect();"
            "const bankBox=banks[1].getBoundingClientRect();const navigationBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),stepsSelected:stepsTab.getAttribute('aria-pressed'),"
            "count:Number(activeSteps.value),selected: banks.map(bank=>bank.getAttribute('aria-pressed')),disabled:banks.map(bank=>bank.disabled),hidden:bankPages.map(bank=>bank.hidden),active:document.activeElement?.id||'',focusVisible:activeSteps.matches(':focus-visible'),stepNine:Number(stepNine.value),outputNine:outputNine.value,stepThirteen:Number(stepThirteen.value),outputThirteen:outputThirteen.value,countTop:countBox.top,countBottom:countBox.bottom,countHeight:countBox.height,bankTop:bankBox.top,bankBottom:bankBox.bottom,bankHeight:bankBox.height,navigationBottom,viewportWidth:innerWidth,documentWidth:document.documentElement.scrollWidth};const passed=state.status==='Playing processed chain'&&state.stepsSelected==='true'&&state.count===8&&state.selected.join(',')==='false,true,false,false'&&state.disabled.join(',')==='false,false,true,true'&&state.hidden.join(',')==='true,false,true,true'&&state.active===activeSteps.id&&state.focusVisible&&state.stepNine===7&&state.outputNine==='+7 semitones'&&state.stepThirteen===-5&&state.outputThirteen==='-5 semitones'&&state.countHeight>=44&&state.countTop>=navigationBottom+2&&state.countBottom<=innerHeight&&state.bankHeight>=44&&state.bankTop>=navigationBottom+2&&state.bankBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1;return {passed,...state}})()"
        )
        review_after_capture_expression = (
            "(async()=>{const page=document.querySelector('#mono-steps');"
            "const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const bankTwo=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-2\"]');"
            "const bankThree=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-3\"]');"
            "const bankPage=document.querySelector('#mono-bank-3');"
            "const stepNine=document.querySelector('#mono-guitar-synth-arp-step-9');"
            "const stepThirteen=document.querySelector('#mono-guitar-synth-arp-step-13');"
            "const outputNine=document.querySelector('#mono-guitar-synth-arp-step-9-value');"
            "const outputThirteen=document.querySelector('#mono-guitar-synth-arp-step-13-value');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!page||!stepsTab||!activeSteps||!bankTwo||!bankThree||!bankPage||!stepNine||!stepThirteen||"
            "!outputNine||!outputThirteen||!status||!nav)return false;"
            "const row=stepThirteen.parentElement.getBoundingClientRect();const navigationBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),stepsSelected:stepsTab.getAttribute('aria-pressed'),count:Number(activeSteps.value),bankTwoDisabled:bankTwo.disabled,bankThreeDisabled:bankThree.disabled,bankTwoSelected:bankTwo.getAttribute('aria-pressed'),bankThreeSelected:bankThree.getAttribute('aria-pressed'),bankHidden:bankPage.hidden,active:document.activeElement?.getAttribute('aria-controls')||'',focusVisible:bankThree.matches(':focus-visible'),stepNine:Number(stepNine.value),outputNine:outputNine.value,stepThirteen:Number(stepThirteen.value),outputThirteen:outputThirteen.value,rowTop:row.top,rowBottom:row.bottom,rowHeight:row.height,navigationBottom,viewportWidth:innerWidth,documentWidth:document.documentElement.scrollWidth};const passed=state.status==='Playing processed chain'&&state.stepsSelected==='true'&&state.count===16&&!state.bankTwoDisabled&&!state.bankThreeDisabled&&state.bankTwoSelected==='false'&&state.bankThreeSelected==='true'&&!state.bankHidden&&state.active==='mono-bank-3'&&state.focusVisible&&state.stepNine===7&&state.outputNine==='+7 semitones'&&state.stepThirteen===-5&&state.outputThirteen==='-5 semitones'&&state.rowHeight>=44&&state.rowTop>=navigationBottom+2&&state.rowBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1;return {passed,...state}})()"
        )
        review_selector = "#mono-steps"
        review_tab_start_selector = '#mono-editor .editor-pages button[aria-controls="mono-steps"]'
        review_tab_count = 1
        review_focus_selector = "#mono-guitar-synth-arp-steps"
        review_key = "ArrowLeft"
        review_key_count = 8
        review_after_capture_keys = [("ArrowRight", False)] * 8 + [("Tab", False)] * 5 + [("Enter", False)]

    exact_value_review = os.environ.get("RIG_MONOSYNTH_EXACT_VALUE_KEYBOARD_REVIEW") == "1"
    boundary_value_review = os.environ.get("RIG_MONOSYNTH_BOUNDARY_KEYBOARD_REVIEW") == "1"
    if review_output is not None and mode == "rig-monosynth" and (
            exact_value_review or boundary_value_review):
        review_after_capture_text = (
            os.environ.get("RIG_MONOSYNTH_BOUNDARY_REVIEW_TEXT", "")
            if boundary_value_review else "11"
        )
        try:
            requested_value = float(review_after_capture_text)
            if requested_value <= -24:
                review_expected_value = -24
            elif requested_value >= 24:
                review_expected_value = 24
            else:
                review_expected_value = round(requested_value)
        except (ValueError, OverflowError):
            review_expected_value = 0
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const steps=Array.from({length:16},(_,index)=>document.querySelector('#mono-guitar-synth-arp-step-'+(index+1)));"
            "const banks=Array.from({length:4},(_,index)=>document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-'+index+'\"]'));"
            "const play=document.querySelector('#play-button');const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!stepsTab||!enabled||!activeSteps||steps.some(step=>!step)||"
            "banks.some(bank=>!bank)||!play||play.disabled||!status)return false;"
            "if(!enabled.checked)enabled.click();if(!enabled.checked||stepsTab.disabled)return false;"
            "stepsTab.click();if(stepsTab.getAttribute('aria-pressed')!=='true')return false;"
            "activeSteps.value='16';activeSteps.dispatchEvent(new Event('input',{bubbles:true}));"
            "activeSteps.dispatchEvent(new Event('change',{bubbles:true}));if(activeSteps.value!=='16')return false;"
            "for(const step of steps){step.value='0';step.dispatchEvent(new Event('input',{bubbles:true}));"
            "step.dispatchEvent(new Event('change',{bubbles:true}))}"
            "steps[8].value='7';for(const step of [steps[8],steps[12]]){"
            "step.dispatchEvent(new Event('input',{bubbles:true}));step.dispatchEvent(new Event('change',{bubbles:true}))}"
            "banks[3].click();if(banks[3].getAttribute('aria-pressed')!=='true')return false;"
            "const field=document.querySelector('#mono-guitar-synth-arp-step-13-exact-value');"
            "if(!field||field.value!=='0'||steps[8].value!=='7')return false;"
            "result.hidden=true;const deadline=performance.now()+2000;play.click();"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_before_capture_expression = (
            "(()=>{const page=document.querySelector('#mono-steps');"
            "const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const bank=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-3\"]');"
            "const bankPage=document.querySelector('#mono-bank-3');"
            "const step=document.querySelector('#mono-guitar-synth-arp-step-13');"
            "const field=document.querySelector('#mono-guitar-synth-arp-step-13-exact-value');"
            "const output=document.querySelector('#mono-guitar-synth-arp-step-13-value');"
            "const stepNine=document.querySelector('#mono-guitar-synth-arp-step-9');"
            "const outputNine=document.querySelector('#mono-guitar-synth-arp-step-9-value');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!page||!stepsTab||!activeSteps||!bank||!bankPage||!step||!field||!output||!stepNine||!outputNine||!status||!nav)return false;"
            "const row=step.parentElement.getBoundingClientRect();const box=field.getBoundingClientRect();"
            "const navigationBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),stepsSelected:stepsTab.getAttribute('aria-pressed'),"
            "count:Number(activeSteps.value),bankSelected:bank.getAttribute('aria-pressed'),bankDisabled:bank.disabled,"
            "bankHidden:bankPage.hidden,rangeValue:Number(step.value),fieldValue:field.value,fieldType:field.type,"
            "fieldLabel:field.getAttribute('aria-label')||'',output:output.value,stepNine:Number(stepNine.value),"
            "outputNine:outputNine.value,active:document.activeElement?.id||'',focusVisible:field.matches(':focus-visible'),"
            "fieldLeft:box.left,fieldRight:box.right,fieldHeight:box.height,rowTop:row.top,rowBottom:row.bottom,"
            "rowHeight:row.height,navigationBottom,viewportWidth:innerWidth,documentWidth:document.documentElement.scrollWidth};"
            "const passed=state.status==='Playing processed chain'&&state.stepsSelected==='true'&&state.count===16&&"
            "state.bankSelected==='true'&&!state.bankDisabled&&!state.bankHidden&&state.rangeValue===0&&"
            "state.fieldValue==='0'&&state.fieldType==='number'&&state.fieldLabel.toLowerCase().includes('step 13')&&"
            "state.output==='0 semitones'&&state.stepNine===7&&state.outputNine==='+7 semitones'&&"
            "state.active===field.id&&state.focusVisible&&state.fieldHeight>=44&&state.fieldLeft>=0&&"
            "state.fieldRight<=innerWidth+1&&state.rowHeight>=44&&state.rowTop>=navigationBottom+2&&"
            "state.rowBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1;return {passed,...state}})()"
        )
        review_after_capture_keys = [("Tab", False)]
        review_after_capture_expression = (
            "(()=>{const page=document.querySelector('#mono-steps');"
            "const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const bank=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-3\"]');"
            "const bankPage=document.querySelector('#mono-bank-3');"
            "const step=document.querySelector('#mono-guitar-synth-arp-step-13');"
            "const field=document.querySelector('#mono-guitar-synth-arp-step-13-exact-value');"
            "const output=document.querySelector('#mono-guitar-synth-arp-step-13-value');"
            "const stepNine=document.querySelector('#mono-guitar-synth-arp-step-9');"
            "const outputNine=document.querySelector('#mono-guitar-synth-arp-step-9-value');"
            "const nextStep=document.querySelector('#mono-guitar-synth-arp-step-14');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            f"const expectedValue={review_expected_value};"
            "const expectedOutput=(expectedValue>0?'+':'')+expectedValue+' semitones';"
            "if(!page||!stepsTab||!activeSteps||!bank||!bankPage||!step||!field||!output||!stepNine||!outputNine||!nextStep||!status||!nav)return false;"
            "const row=step.parentElement.getBoundingClientRect();const navigationBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),stepsSelected:stepsTab.getAttribute('aria-pressed'),"
            "count:Number(activeSteps.value),bankSelected:bank.getAttribute('aria-pressed'),bankDisabled:bank.disabled,"
            "bankHidden:bankPage.hidden,rangeValue:Number(step.value),fieldValue:field.value,output:output.value,"
            "stepNine:Number(stepNine.value),outputNine:outputNine.value,active:document.activeElement?.id||'',"
            "focusVisible:nextStep.matches(':focus-visible'),rowTop:row.top,rowBottom:row.bottom,rowHeight:row.height,"
            "navigationBottom,viewportWidth:innerWidth,documentWidth:document.documentElement.scrollWidth};"
            "const passed=state.status==='Playing processed chain'&&state.stepsSelected==='true'&&state.count===16&&"
            "state.bankSelected==='true'&&!state.bankDisabled&&!state.bankHidden&&state.rangeValue===expectedValue&&"
            "state.fieldValue===String(expectedValue)&&state.output===expectedOutput&&state.stepNine===7&&"
            "state.outputNine==='+7 semitones'&&state.active===nextStep.id&&state.focusVisible&&state.rowHeight>=44&&"
            "state.rowTop>=navigationBottom+2&&state.rowBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1;"
            "return {passed,...state}})()"
        )
        review_selector = "#mono-steps"
        review_tab_start_selector = '#mono-editor .editor-pages button[aria-controls="mono-bank-3"]'
        review_tab_count = 2
        review_focus_selector = "#mono-guitar-synth-arp-step-13-exact-value"

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("RIG_MONOSYNTH_ARP_TIMING_KEYBOARD_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const clock=document.querySelector('#mono-clock');"
            "const play=document.querySelector('#play-button');const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!arp||!enabled||!division||!gate||!tempo||!clock||!play||play.disabled||!status)return false;"
            "const port=MessagePort.prototype,originalPost=port.postMessage;"
            "window.__ui14f86Worklet={originalPost,last:null,count:0};"
            "port.postMessage=function(message,...transfer){if(message?.type==='mono-guitar-synth'){"
            "window.__ui14f86Worklet.last=Array.from(message.value||[]);window.__ui14f86Worklet.count++}"
            "return originalPost.call(this,message,...transfer)};"
            "if(!enabled.checked)enabled.click();if(!enabled.checked)return false;"
            "division.value='7';division.dispatchEvent(new Event('input',{bubbles:true}));"
            "division.dispatchEvent(new Event('change',{bubbles:true}));"
            "gate.value='80';gate.dispatchEvent(new Event('input',{bubbles:true}));"
            "gate.dispatchEvent(new Event('change',{bubbles:true}));"
            "if(division.value!=='7'||gate.value!=='80'||clock.hidden||tempo.disabled||tempo.parentElement.hidden){"
            "throw new Error('Mono Arp timing setup mismatch: '+JSON.stringify({division:division.value,"
            "gate:gate.value,clockHidden:clock.hidden,tempoDisabled:tempo.disabled,tempoHidden:tempo.parentElement.hidden}));}"
            "result.hidden=true;arp.click();if(arp.getAttribute('aria-pressed')!=='true')return false;"
            "play.click();const deadline=performance.now()+2000;"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_before_capture_expression = (
            "(()=>{const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const page=document.querySelector('#mono-arp');const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const tempoOutput=document.querySelector('#mono-guitar-synth-arp-tempo-value');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const gateOutput=document.querySelector('#mono-guitar-synth-arp-gate-value');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!arp||!page||!enabled||!division||!tempo||!tempoOutput||!gate||!gateOutput||!status||!nav)return false;"
            "const worklet=window.__ui14f86Worklet;const config=worklet?.last;"
            "const tempoBox=tempo.parentElement.getBoundingClientRect();const gateBox=gate.parentElement.getBoundingClientRect();"
            "const navigationBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),arpSelected:arp.getAttribute('aria-pressed'),arpHidden:page.hidden,"
            "arpEnabled:enabled.checked,division:Number(division.value),tempo:Number(tempo.value),"
            "tempoOutput:tempoOutput.value,gate:Number(gate.value),"
            "gateOutput:gateOutput.value,active:document.activeElement?.id||'',"
            "focusVisible:[gate,document.querySelector('#mono-guitar-synth-arp-gate-percent-exact-value')]"
            ".some(control=>control?.matches(':focus-visible')),"
            "tempoHeight:tempoBox.height,tempoTop:tempoBox.top,tempoBottom:tempoBox.bottom,gateHeight:gateBox.height,"
            "gateTop:gateBox.top,gateBottom:gateBox.bottom,navigationBottom,viewportWidth:innerWidth,"
            "documentWidth:document.documentElement.scrollWidth};"
            "state.workletMessageCount=worklet?.count||0;state.workletDivision=Number(config?.[9]);"
            "state.workletTempo=Number(config?.[10]);state.workletGate=Number(config?.[11]);"
            "const passed=state.status==='Playing processed chain'&&state.arpSelected==='true'&&!state.arpHidden&&"
            "state.arpEnabled&&state.division===7&&state.tempo===140&&state.tempoOutput==='140 BPM'&&state.gate===65&&"
            "state.workletMessageCount>=2&&state.workletDivision===7&&state.workletTempo===140&&state.workletGate===65&&"
            "state.gateOutput==='65%'&&state.active===gate.id&&state.focusVisible&&state.tempoHeight>=44&&"
            "state.gateHeight>=44&&state.tempoTop>=state.navigationBottom+2&&state.tempoBottom<=innerHeight&&"
            "state.gateTop>=state.navigationBottom+2&&state.gateBottom<=innerHeight&&"
            "state.documentWidth<=state.viewportWidth+1;"
            "if(worklet?.originalPost)MessagePort.prototype.postMessage=worklet.originalPost;"
            "return {passed,...state}})()"
        )
        review_selector = "#mono-arp"
        review_tab_start_selector = "#mono-guitar-synth-arp-division"
        review_tab_count = 2
        review_focus_selector = "#mono-guitar-synth-arp-tempo-bpm-exact-value"
        review_before_capture_text = "140"
        review_before_capture_keys = [("Tab", False)] + [("ArrowLeft", False)] * 15

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("RIG_MONOSYNTH_ARP_DIVISION_KEYBOARD_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const clock=document.querySelector('#mono-clock');const play=document.querySelector('#play-button');"
            "const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!arp||!enabled||!division||!gate||!tempo||!clock||!play||play.disabled||!status)return false;"
            "const originalPost=MessagePort.prototype.postMessage;"
            "window.__ui14f87Worklet={originalPost,last:null,count:0,divisionHistory:[7]};"
            "MessagePort.prototype.postMessage=function(message,...transfer){if(message?.type==='mono-guitar-synth'){"
            "const values=Array.from(message.value||[]);window.__ui14f87Worklet.last=values;"
            "window.__ui14f87Worklet.count++;const selected=Number(values[9]);"
            "const history=window.__ui14f87Worklet.divisionHistory;"
            "if(history.at(-1)!==selected)history.push(selected)}"
            "return originalPost.call(this,message,...transfer)};"
            "if(!enabled.checked)enabled.click();if(!enabled.checked)return false;"
            "division.value='7';division.dispatchEvent(new Event('input',{bubbles:true}));"
            "division.dispatchEvent(new Event('change',{bubbles:true}));"
            "tempo.value='120';tempo.dispatchEvent(new Event('input',{bubbles:true}));"
            "tempo.dispatchEvent(new Event('change',{bubbles:true}));"
            "gate.value='80';gate.dispatchEvent(new Event('input',{bubbles:true}));"
            "gate.dispatchEvent(new Event('change',{bubbles:true}));"
            "if(division.value!=='7'||gate.value!=='80'||tempo.value!=='120'||clock.hidden){"
            "throw new Error('Mono Arp division setup mismatch: '+JSON.stringify({division:division.value,"
            "gate:gate.value,tempo:tempo.value,clockHidden:clock.hidden}));}"
            "result.hidden=true;arp.click();if(arp.getAttribute('aria-pressed')!=='true')return false;"
            "play.click();const deadline=performance.now()+2000;"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_before_capture_expression = (
            "(()=>{const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const page=document.querySelector('#mono-arp');const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const divisionOutput=document.querySelector('#mono-guitar-synth-arp-division-value');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const tempoOutput=document.querySelector('#mono-guitar-synth-arp-tempo-value');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const gateOutput=document.querySelector('#mono-guitar-synth-arp-gate-value');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!arp||!page||!enabled||!division||!divisionOutput||!tempo||!tempoOutput||!gate||!gateOutput||!status||!nav)return false;"
            "const worklet=window.__ui14f87Worklet;const config=worklet?.last;"
            "const row=division.parentElement.getBoundingClientRect();const navBottom=nav.getBoundingClientRect().bottom;"
            "const history=worklet?.divisionHistory||[];"
            "const state={status:status.textContent.trim(),arpSelected:arp.getAttribute('aria-pressed'),arpHidden:page.hidden,"
            "arpEnabled:enabled.checked,division:Number(division.value),divisionLabel:divisionOutput.value,"
            "selectedText:division.options[division.selectedIndex]?.text||'',tempo:Number(tempo.value),tempoOutput:tempoOutput.value,"
            "gate:Number(gate.value),gateOutput:gateOutput.value,active:document.activeElement?.id||'',"
            "focusVisible:division.matches(':focus-visible'),divisionHeight:division.getBoundingClientRect().height,"
            "rowHeight:row.height,rowTop:row.top,rowBottom:row.bottom,navBottom,viewportWidth:innerWidth,"
            "documentWidth:document.documentElement.scrollWidth,divisionHistory:history};"
            "state.workletMessageCount=worklet?.count||0;state.workletDivision=Number(config?.[9]);"
            "state.workletTempo=Number(config?.[10]);state.workletGate=Number(config?.[11]);"
            "const passed=state.status==='Playing processed chain'&&state.arpSelected==='true'&&!state.arpHidden&&"
            "state.arpEnabled&&state.division===8&&state.divisionLabel==='Dotted eighth'&&state.selectedText==='Dotted eighth'&&"
            "history.slice(-3).join(',')==='8,9,8'&&state.workletMessageCount>=2&&state.workletDivision===8&&"
            "state.workletTempo===120&&state.workletGate===80&&state.tempo===120&&state.tempoOutput==='120 BPM'&&"
            "state.gate===80&&state.gateOutput==='80%'&&state.active===division.id&&state.focusVisible&&"
            "state.divisionHeight>=44&&state.rowHeight>=44&&state.rowTop>=state.navBottom+2&&"
            "state.rowBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1;"
            "if(worklet?.originalPost)MessagePort.prototype.postMessage=worklet.originalPost;"
            "return {passed,...state}})()"
        )
        review_selector = "#mono-arp"
        review_tab_start_selector = "#mono-guitar-synth-arp-enabled"
        review_tab_count = 1
        review_focus_selector = "#mono-guitar-synth-arp-division"
        review_before_capture_keys = [("ArrowDown", False), ("ArrowDown", False), ("ArrowUp", False)]

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("RIG_MONOSYNTH_ARP_FREE_DIVISION_KEYBOARD_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const freeStep=document.querySelector('#mono-guitar-synth-arp-free-step-ms');"
            "const clock=document.querySelector('#mono-clock');const play=document.querySelector('#play-button');"
            "const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!arp||!enabled||!division||!gate||!tempo||!freeStep||!clock||!play||play.disabled||!status)return false;"
            "const originalPost=MessagePort.prototype.postMessage;"
            "window.__ui14f88Worklet={originalPost,last:null,count:0,divisionHistory:[7]};"
            "MessagePort.prototype.postMessage=function(message,...transfer){if(message?.type==='mono-guitar-synth'){"
            "const values=Array.from(message.value||[]);window.__ui14f88Worklet.last=values;"
            "window.__ui14f88Worklet.count++;const selected=Number(values[9]);"
            "const history=window.__ui14f88Worklet.divisionHistory;"
            "if(history.at(-1)!==selected)history.push(selected)}"
            "return originalPost.call(this,message,...transfer)};"
            "if(!enabled.checked)enabled.click();if(!enabled.checked)return false;"
            "division.value='7';division.dispatchEvent(new Event('input',{bubbles:true}));"
            "division.dispatchEvent(new Event('change',{bubbles:true}));"
            "tempo.value='120';tempo.dispatchEvent(new Event('input',{bubbles:true}));"
            "tempo.dispatchEvent(new Event('change',{bubbles:true}));"
            "freeStep.value='250';freeStep.dispatchEvent(new Event('input',{bubbles:true}));"
            "freeStep.dispatchEvent(new Event('change',{bubbles:true}));"
            "gate.value='80';gate.dispatchEvent(new Event('input',{bubbles:true}));"
            "gate.dispatchEvent(new Event('change',{bubbles:true}));"
            "if(division.value!=='7'||gate.value!=='80'||tempo.value!=='120'||freeStep.value!=='250'||clock.hidden){"
            "throw new Error('Mono Arp Free division setup mismatch: '+JSON.stringify({division:division.value,"
            "gate:gate.value,tempo:tempo.value,freeStep:freeStep.value,clockHidden:clock.hidden}));}"
            "result.hidden=true;arp.click();if(arp.getAttribute('aria-pressed')!=='true')return false;"
            "play.click();const deadline=performance.now()+2000;"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_before_capture_expression = (
            "(()=>{const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const page=document.querySelector('#mono-arp');const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const divisionOutput=document.querySelector('#mono-guitar-synth-arp-division-value');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const tempoOutput=document.querySelector('#mono-guitar-synth-arp-tempo-value');"
            "const freeStep=document.querySelector('#mono-guitar-synth-arp-free-step-ms');"
            "const freeStepOutput=document.querySelector('#mono-guitar-synth-arp-free-step-value');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const gateOutput=document.querySelector('#mono-guitar-synth-arp-gate-value');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!arp||!page||!enabled||!division||!divisionOutput||!tempo||!tempoOutput||!freeStep||!freeStepOutput||!gate||!gateOutput||!status||!nav)return false;"
            "const worklet=window.__ui14f88Worklet;const config=worklet?.last;"
            "const row=freeStep.parentElement.getBoundingClientRect();const navBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),arpSelected:arp.getAttribute('aria-pressed'),arpHidden:page.hidden,"
            "arpEnabled:enabled.checked,division:Number(division.value),divisionLabel:divisionOutput.value,"
            "tempo:Number(tempo.value),tempoOutput:tempoOutput.value,tempoHidden:tempo.parentElement.hidden,tempoDisabled:tempo.disabled,"
            "freeStep:Number(freeStep.value),freeStepOutput:freeStepOutput.value,freeStepHidden:freeStep.parentElement.hidden,"
            "freeStepDisabled:freeStep.disabled,gate:Number(gate.value),gateOutput:gateOutput.value,"
            "active:document.activeElement?.id||'',focusVisible:freeStep.matches(':focus-visible'),"
            "freeStepHeight:freeStep.getBoundingClientRect().height,rowHeight:row.height,rowTop:row.top,rowBottom:row.bottom,"
            "navBottom,viewportWidth:innerWidth,documentWidth:document.documentElement.scrollWidth,"
            "divisionHistory:worklet?.divisionHistory||[]};"
            "state.workletMessageCount=worklet?.count||0;state.workletDivision=Number(config?.[9]);"
            "state.workletTempo=Number(config?.[10]);state.workletFreeStep=Number(config?.[13]);"
            "state.workletGate=Number(config?.[11]);"
            "const passed=state.status==='Playing processed chain'&&state.arpSelected==='true'&&!state.arpHidden&&"
            "state.arpEnabled&&state.division===0&&state.divisionLabel==='Free'&&state.tempo===120&&"
            "state.tempoOutput==='120 BPM'&&state.tempoHidden&&state.tempoDisabled&&state.freeStep===251&&"
            "state.freeStepOutput==='251 ms'&&!state.freeStepHidden&&!state.freeStepDisabled&&state.gate===80&&"
            "state.gateOutput==='80%'&&state.active===freeStep.id&&state.focusVisible&&"
            "state.divisionHistory.slice(-8).join(',')==='7,6,5,4,3,2,1,0'&&state.workletMessageCount>=2&&"
            "state.workletDivision===0&&state.workletTempo===120&&state.workletFreeStep===251&&state.workletGate===80&&"
            "state.freeStepHeight>=44&&state.rowHeight>=44&&state.rowTop>=state.navBottom+2&&"
            "state.rowBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1;"
            "if(worklet?.originalPost)MessagePort.prototype.postMessage=worklet.originalPost;"
            "return {passed,...state}})()"
        )
        review_selector = "#mono-arp"
        review_tab_start_selector = "#mono-guitar-synth-arp-enabled"
        review_tab_count = 1
        review_focus_selector = "#mono-guitar-synth-arp-division"
        review_before_capture_keys = [("ArrowUp", False)] * 7 + [("Tab", False), ("ArrowRight", False)]

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("RIG_MONOSYNTH_ARP_SYNCED_RETURN_KEYBOARD_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const freeStep=document.querySelector('#mono-guitar-synth-arp-free-step-ms');"
            "const clock=document.querySelector('#mono-clock');const play=document.querySelector('#play-button');"
            "const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!arp||!enabled||!division||!gate||!tempo||!freeStep||!clock||!play||play.disabled||!status)return false;"
            "if(!enabled.checked)enabled.click();if(!enabled.checked)return false;"
            "const set=(control,value)=>{control.value=String(value);control.dispatchEvent(new Event('input',{bubbles:true}));control.dispatchEvent(new Event('change',{bubbles:true}))};"
            "set(division,7);set(tempo,140);set(freeStep,250);set(gate,80);set(division,0);set(freeStep,251);"
            "if(division.value!=='0'||tempo.value!=='140'||freeStep.value!=='251'||gate.value!=='80'||"
            "!tempo.parentElement.hidden||!tempo.disabled||freeStep.parentElement.hidden||freeStep.disabled||clock.hidden){"
            "throw new Error('Mono Arp synced-return setup mismatch: '+JSON.stringify({division:division.value,"
            "gate:gate.value,tempo:tempo.value,tempoHidden:tempo.parentElement.hidden,tempoDisabled:tempo.disabled,"
            "freeStep:freeStep.value,freeStepHidden:freeStep.parentElement.hidden,freeStepDisabled:freeStep.disabled,clockHidden:clock.hidden}));}"
            "const originalPost=MessagePort.prototype.postMessage;"
            "window.__ui14f89Worklet={originalPost,last:null,count:0,divisionHistory:[0]};"
            "MessagePort.prototype.postMessage=function(message,...transfer){if(message?.type==='mono-guitar-synth'){"
            "const values=Array.from(message.value||[]);window.__ui14f89Worklet.last=values;"
            "window.__ui14f89Worklet.count++;const selected=Number(values[9]);"
            "const history=window.__ui14f89Worklet.divisionHistory;"
            "if(history.at(-1)!==selected)history.push(selected)}"
            "return originalPost.call(this,message,...transfer)};"
            "result.hidden=true;arp.click();if(arp.getAttribute('aria-pressed')!=='true')return false;"
            "play.click();const deadline=performance.now()+2000;"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_before_capture_expression = (
            "(()=>{const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const page=document.querySelector('#mono-arp');const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const divisionOutput=document.querySelector('#mono-guitar-synth-arp-division-value');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const tempoExact=document.querySelector('#mono-guitar-synth-arp-tempo-bpm-exact-value');"
            "const tempoOutput=document.querySelector('#mono-guitar-synth-arp-tempo-value');"
            "const freeStep=document.querySelector('#mono-guitar-synth-arp-free-step-ms');"
            "const freeStepOutput=document.querySelector('#mono-guitar-synth-arp-free-step-value');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const gateOutput=document.querySelector('#mono-guitar-synth-arp-gate-value');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!arp||!page||!enabled||!division||!divisionOutput||!tempo||!tempoExact||!tempoOutput||!freeStep||!freeStepOutput||!gate||!gateOutput||!status||!nav)return false;"
            "const worklet=window.__ui14f89Worklet;const config=worklet?.last;"
            "const row=tempo.parentElement.getBoundingClientRect();const navBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),arpSelected:arp.getAttribute('aria-pressed'),arpHidden:page.hidden,"
            "arpEnabled:enabled.checked,division:Number(division.value),divisionLabel:divisionOutput.value,"
            "selectedText:division.options[division.selectedIndex]?.text||'',tempo:Number(tempo.value),tempoOutput:tempoOutput.value,"
            "tempoHidden:tempo.parentElement.hidden,tempoDisabled:tempo.disabled,freeStep:Number(freeStep.value),"
            "freeStepOutput:freeStepOutput.value,freeStepHidden:freeStep.parentElement.hidden,freeStepDisabled:freeStep.disabled,"
            "gate:Number(gate.value),gateOutput:gateOutput.value,active:document.activeElement?.id||'',"
            "focusVisible:tempoExact.matches(':focus-visible'),tempoExactHeight:tempoExact.getBoundingClientRect().height,"
            "rowHeight:row.height,rowTop:row.top,rowBottom:row.bottom,navBottom,viewportWidth:innerWidth,"
            "documentWidth:document.documentElement.scrollWidth,divisionHistory:worklet?.divisionHistory||[]};"
            "state.workletMessageCount=worklet?.count||0;state.workletDivision=Number(config?.[9]);"
            "state.workletTempo=Number(config?.[10]);state.workletFreeStep=Number(config?.[13]);"
            "state.workletGate=Number(config?.[11]);"
            "const passed=state.status==='Playing processed chain'&&state.arpSelected==='true'&&!state.arpHidden&&"
            "state.arpEnabled&&state.division===7&&state.divisionLabel==='Eighth'&&state.selectedText==='Eighth'&&"
            "state.tempo===140&&state.tempoOutput==='140 BPM'&&!state.tempoHidden&&!state.tempoDisabled&&"
            "state.freeStep===251&&state.freeStepOutput==='251 ms'&&state.freeStepHidden&&state.freeStepDisabled&&"
            "state.gate===80&&state.gateOutput==='80%'&&state.active===tempoExact.id&&state.focusVisible&&"
            "state.divisionHistory.slice(-8).join(',')==='0,1,2,3,4,5,6,7'&&state.workletMessageCount>=2&&"
            "state.workletDivision===7&&state.workletTempo===140&&state.workletFreeStep===251&&state.workletGate===80&&"
            "state.tempoExactHeight>=44&&state.rowHeight>=44&&state.rowTop>=state.navBottom+2&&"
            "state.rowBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1;"
            "if(worklet?.originalPost)MessagePort.prototype.postMessage=worklet.originalPost;"
            "return {passed,...state}})()"
        )
        review_selector = "#mono-arp"
        review_tab_start_selector = "#mono-guitar-synth-arp-enabled"
        review_tab_count = 1
        review_focus_selector = "#mono-guitar-synth-arp-division"
        review_before_capture_keys = [("ArrowDown", False)] * 7 + [("Tab", False), ("Tab", False)]

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("RIG_MONOSYNTH_ARP_KEYBOARD_ENABLE_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const enabledOutput=document.querySelector('#mono-guitar-synth-arp-enabled-value');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const freeStep=document.querySelector('#mono-guitar-synth-arp-free-step-ms');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const clock=document.querySelector('#mono-clock');const play=document.querySelector('#play-button');"
            "const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!arp||!enabled||!enabledOutput||!division||!tempo||!freeStep||!gate||!clock||!play||play.disabled||!status)return false;"
            "if(!enabled.checked)enabled.click();if(!enabled.checked)return false;"
            "const set=(control,value)=>{control.value=String(value);control.dispatchEvent(new Event('input',{bubbles:true}));control.dispatchEvent(new Event('change',{bubbles:true}))};"
            "set(division,7);set(tempo,140);set(freeStep,251);set(gate,80);"
            "if(division.value!=='7'||tempo.value!=='140'||freeStep.value!=='251'||gate.value!=='80'||"
            "clock.hidden||tempo.parentElement.hidden||tempo.disabled||!freeStep.parentElement.hidden||!freeStep.disabled){"
            "throw new Error('Mono Arp enable review setup mismatch: '+JSON.stringify({division:division.value,"
            "tempo:tempo.value,freeStep:freeStep.value,gate:gate.value,clockHidden:clock.hidden,"
            "tempoHidden:tempo.parentElement.hidden,tempoDisabled:tempo.disabled,"
            "freeStepHidden:freeStep.parentElement.hidden,freeStepDisabled:freeStep.disabled}));}"
            "const originalPost=MessagePort.prototype.postMessage;"
            "window.__ui14f90Worklet={originalPost,last:null,count:0,enabledHistory:[1],configurationHistory:[]};"
            "MessagePort.prototype.postMessage=function(message,...transfer){if(message?.type==='mono-guitar-synth'){"
            "const values=Array.from(message.value||[]);window.__ui14f90Worklet.last=values;window.__ui14f90Worklet.count++;"
            "const history=window.__ui14f90Worklet.enabledHistory;const selected=Number(values[7]);"
            "if(history.at(-1)!==selected)history.push(selected);"
            "window.__ui14f90Worklet.configurationHistory.push({enabled:selected,division:Number(values[9]),"
            "tempo:Number(values[10]),gate:Number(values[11]),freeStep:Number(values[13])})}"
            "return originalPost.call(this,message,...transfer)};"
            "result.hidden=true;arp.click();if(arp.getAttribute('aria-pressed')!=='true')return false;"
            "play.click();const deadline=performance.now()+2000;"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_before_capture_expression = (
            "(()=>{const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const page=document.querySelector('#mono-arp');const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const enabledOutput=document.querySelector('#mono-guitar-synth-arp-enabled-value');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const divisionOutput=document.querySelector('#mono-guitar-synth-arp-division-value');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const tempoOutput=document.querySelector('#mono-guitar-synth-arp-tempo-value');"
            "const freeStep=document.querySelector('#mono-guitar-synth-arp-free-step-ms');"
            "const freeStepOutput=document.querySelector('#mono-guitar-synth-arp-free-step-value');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const gateOutput=document.querySelector('#mono-guitar-synth-arp-gate-value');"
            "const clock=document.querySelector('#mono-clock');const status=document.querySelector('#audio-status');"
            "const nav=document.querySelector('.workspace-nav');"
            "if(!arp||!page||!enabled||!enabledOutput||!division||!divisionOutput||!tempo||!tempoOutput||!freeStep||!freeStepOutput||!gate||!gateOutput||!clock||!status||!nav)return false;"
            "const worklet=window.__ui14f90Worklet;const config=worklet?.last;"
            "const row=enabled.parentElement.getBoundingClientRect();const navBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),arpSelected:arp.getAttribute('aria-pressed'),arpHidden:page.hidden,"
            "enabled:enabled.checked,enabledOutput:enabledOutput.value,clockHidden:clock.hidden,"
            "division:Number(division.value),divisionLabel:divisionOutput.value,tempo:Number(tempo.value),tempoOutput:tempoOutput.value,"
            "tempoHidden:tempo.parentElement.hidden,tempoDisabled:tempo.disabled,freeStep:Number(freeStep.value),"
            "freeStepOutput:freeStepOutput.value,freeStepHidden:freeStep.parentElement.hidden,freeStepDisabled:freeStep.disabled,"
            "gate:Number(gate.value),gateOutput:gateOutput.value,active:document.activeElement?.id||'',"
            "focusVisible:enabled.matches(':focus-visible'),enabledHeight:enabled.getBoundingClientRect().height,"
            "rowHeight:row.height,rowTop:row.top,rowBottom:row.bottom,navBottom,viewportWidth:innerWidth,"
            "documentWidth:document.documentElement.scrollWidth,enabledHistory:worklet?.enabledHistory||[]};"
            "state.workletMessageCount=worklet?.count||0;state.workletEnabled=Number(config?.[7]);"
            "state.workletDivision=Number(config?.[9]);state.workletTempo=Number(config?.[10]);"
            "state.workletGate=Number(config?.[11]);state.workletFreeStep=Number(config?.[13]);"
            "state.configurationHistory=worklet?.configurationHistory||[];"
            "const passed=state.status==='Playing processed chain'&&state.arpSelected==='true'&&!state.arpHidden&&"
            "state.enabled&&state.enabledOutput==='On'&&!state.clockHidden&&state.division===7&&"
            "state.divisionLabel==='Eighth'&&state.tempo===140&&state.tempoOutput==='140 BPM'&&"
            "!state.tempoHidden&&!state.tempoDisabled&&state.freeStep===251&&state.freeStepOutput==='251 ms'&&"
            "state.freeStepHidden&&state.freeStepDisabled&&state.gate===80&&state.gateOutput==='80%'&&"
            "state.active===enabled.id&&state.focusVisible&&state.enabledHistory.slice(-3).join(',')==='1,0,1'&&"
            "state.workletMessageCount>=2&&state.workletEnabled===1&&state.workletDivision===7&&"
            "state.workletTempo===140&&state.workletFreeStep===251&&state.workletGate===80&&"
            "state.configurationHistory.length>=2&&state.configurationHistory.at(-2).enabled===0&&"
            "state.configurationHistory.at(-1).enabled===1&&state.configurationHistory.slice(-2).every(item=>"
            "item.division===7&&item.tempo===140&&item.freeStep===251&&item.gate===80)&&"
            "state.enabledHeight>=44&&state.rowHeight>=44&&state.rowTop>=state.navBottom+2&&"
            "state.rowBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1;"
            "if(worklet?.originalPost)MessagePort.prototype.postMessage=worklet.originalPost;"
            "return {passed,...state}})()"
        )
        review_selector = "#mono-arp"
        review_tab_start_selector = "#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]"
        review_tab_count = 1
        review_focus_selector = "#mono-guitar-synth-arp-enabled"
        review_before_capture_keys = [("Space", False), ("Space", False)]

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("RIG_MONOSYNTH_ARP_RELEASE_KEYBOARD_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const gateExact=document.querySelector('#mono-guitar-synth-arp-gate-percent-exact-value');"
            "const release=document.querySelector('#mono-guitar-synth-arp-release-ms');"
            "const releaseOutput=document.querySelector('#mono-guitar-synth-arp-release-value');"
            "const clock=document.querySelector('#mono-clock');const play=document.querySelector('#play-button');"
            "const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!arp||!enabled||!division||!tempo||!gate||!gateExact||!release||!releaseOutput||!clock||!play||play.disabled||!status)return false;"
            "if(!enabled.checked)enabled.click();if(!enabled.checked)return false;"
            "const set=(control,value)=>{control.value=String(value);control.dispatchEvent(new Event('input',{bubbles:true}));control.dispatchEvent(new Event('change',{bubbles:true}))};"
            "set(division,7);set(tempo,140);set(gate,80);set(release,5);"
            "if(division.value!=='7'||tempo.value!=='140'||gate.value!=='80'||release.value!=='5'||"
            "clock.hidden||tempo.disabled||tempo.parentElement.hidden||release.min!=='1'||release.max!=='100'||release.step!=='1'){"
            "throw new Error('Mono Arp step-release setup mismatch: '+JSON.stringify({division:division.value,"
            "tempo:tempo.value,gate:gate.value,release:release.value,clockHidden:clock.hidden,"
            "tempoDisabled:tempo.disabled,tempoHidden:tempo.parentElement.hidden,min:release.min,max:release.max,step:release.step}));}"
            "const originalPost=MessagePort.prototype.postMessage;"
            "window.__ui14f91Worklet={originalPost,last:null,count:0,releaseHistory:[]};"
            "MessagePort.prototype.postMessage=function(message,...transfer){if(message?.type==='mono-guitar-synth'){"
            "const values=Array.from(message.value||[]);window.__ui14f91Worklet.last=values;"
            "window.__ui14f91Worklet.count++;window.__ui14f91Worklet.releaseHistory.push(Number(values[12]))}"
            "return originalPost.call(this,message,...transfer)};"
            "result.hidden=true;arp.click();if(arp.getAttribute('aria-pressed')!=='true')return false;"
            "play.click();const deadline=performance.now()+2000;"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_before_capture_expression = (
            "(()=>{const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const page=document.querySelector('#mono-arp');const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const tempoOutput=document.querySelector('#mono-guitar-synth-arp-tempo-value');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const gateOutput=document.querySelector('#mono-guitar-synth-arp-gate-value');"
            "const release=document.querySelector('#mono-guitar-synth-arp-release-ms');"
            "const releaseOutput=document.querySelector('#mono-guitar-synth-arp-release-value');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "if(!arp||!page||!enabled||!division||!tempo||!tempoOutput||!gate||!gateOutput||!release||!releaseOutput||!status||!nav)return false;"
            "const worklet=window.__ui14f91Worklet;const config=worklet?.last;"
            "const row=release.parentElement.getBoundingClientRect();const navBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),arpSelected:arp.getAttribute('aria-pressed'),arpHidden:page.hidden,"
            "enabled:enabled.checked,division:Number(division.value),tempo:Number(tempo.value),tempoOutput:tempoOutput.value,"
            "gate:Number(gate.value),gateOutput:gateOutput.value,release:Number(release.value),releaseOutput:releaseOutput.value,"
            "minimum:Number(release.min),maximum:Number(release.max),step:Number(release.step),active:document.activeElement?.id||'',"
            "focusVisible:release.matches(':focus-visible'),releaseHeight:release.getBoundingClientRect().height,"
            "rowHeight:row.height,rowTop:row.top,rowBottom:row.bottom,navBottom,viewportWidth:innerWidth,"
            "documentWidth:document.documentElement.scrollWidth,releaseHistory:worklet?.releaseHistory||[]};"
            "state.workletMessageCount=worklet?.count||0;state.workletDivision=Number(config?.[9]);"
            "state.workletTempo=Number(config?.[10]);state.workletGate=Number(config?.[11]);"
            "state.workletRelease=Number(config?.[12]);"
            "const passed=state.status==='Playing processed chain'&&state.arpSelected==='true'&&!state.arpHidden&&"
            "state.enabled&&state.division===7&&state.tempo===140&&state.tempoOutput==='140 BPM'&&"
            "state.gate===80&&state.gateOutput==='80%'&&state.release===20&&state.releaseOutput==='20 ms'&&"
            "state.minimum===1&&state.maximum===100&&state.step===1&&state.active===release.id&&state.focusVisible&&"
            "state.workletMessageCount>=2&&state.workletDivision===7&&state.workletTempo===140&&"
            "state.workletGate===80&&state.workletRelease===20&&state.releaseHistory.at(-1)===20&&"
            "state.releaseHeight>=44&&state.rowHeight>=44&&state.rowTop>=state.navBottom+2&&"
            "state.rowBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1;"
            "if(worklet?.originalPost)MessagePort.prototype.postMessage=worklet.originalPost;"
            "return {passed,...state}})()"
        )
        review_selector = "#mono-arp"
        review_tab_start_selector = "#mono-guitar-synth-arp-gate-percent-exact-value"
        review_tab_count = 1
        review_focus_selector = "#mono-guitar-synth-arp-release-ms"
        review_before_capture_keys = [("ArrowRight", False)] * 15

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("UI14F92_MONOSYNTH_ARP_ACCESSIBILITY_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const release=document.querySelector('#mono-guitar-synth-arp-release-ms');"
            "const play=document.querySelector('#play-button');const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!arp||!enabled||!division||!tempo||!gate||!release||!play||play.disabled||!status)return false;"
            "if(!enabled.checked)enabled.click();if(!enabled.checked)return false;"
            "const set=(control,value)=>{control.value=String(value);control.dispatchEvent(new Event('input',{bubbles:true}));control.dispatchEvent(new Event('change',{bubbles:true}))};"
            "set(division,7);set(tempo,140);set(gate,80);set(release,20);"
            "if(division.value!=='7'||tempo.value!=='140'||gate.value!=='80'||release.value!=='20'||"
            "release.min!=='1'||release.max!=='100'||release.step!=='1')return false;"
            "const originalPost=MessagePort.prototype.postMessage;"
            "window.__ui14f92Worklet={originalPost,port:null,last:null,count:0,identityChanges:0};"
            "MessagePort.prototype.postMessage=function(message,...transfer){if(message?.type==='mono-guitar-synth'){"
            "const state=window.__ui14f92Worklet;const values=Array.from(message.value||[]);"
            "if(!state.port)state.port=this;else if(state.port!==this)state.identityChanges++;"
            "state.last=values;state.count++}return originalPost.call(this,message,...transfer)};"
            "result.hidden=true;arp.click();if(arp.getAttribute('aria-pressed')!=='true')return false;"
            "play.click();const deadline=performance.now()+2000;"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_before_capture_expression = (
            "(()=>{const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const page=document.querySelector('#mono-arp');const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const release=document.querySelector('#mono-guitar-synth-arp-release-ms');"
            "const output=document.querySelector('#mono-guitar-synth-arp-release-value');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "const worklet=window.__ui14f92Worklet;const config=worklet?.last;"
            "if(!arp||!page||!enabled||!division||!tempo||!gate||!release||!output||!status||!nav)return false;"
            "const row=release.parentElement.getBoundingClientRect();const navBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),arpSelected:arp.getAttribute('aria-pressed'),arpHidden:page.hidden,"
            "enabled:enabled.checked,division:Number(division.value),tempo:Number(tempo.value),gate:Number(gate.value),"
            "release:Number(release.value),releaseOutput:output.value,min:Number(release.min),max:Number(release.max),step:Number(release.step),"
            "active:document.activeElement?.id||'',focusVisible:release.matches(':focus-visible'),"
            "releaseHeight:release.getBoundingClientRect().height,rowHeight:row.height,rowTop:row.top,rowBottom:row.bottom,"
            "navBottom,viewportWidth:innerWidth,documentWidth:document.documentElement.scrollWidth,"
            "workletMessageCount:worklet?.count||0,workletIdentityChanges:worklet?.identityChanges||0,"
            "workletDivision:Number(config?.[9]),workletTempo:Number(config?.[10]),workletGate:Number(config?.[11]),workletRelease:Number(config?.[12])};"
            "state.passed=state.status==='Playing processed chain'&&state.arpSelected==='true'&&!state.arpHidden&&"
            "state.enabled&&state.division===7&&state.tempo===140&&state.gate===80&&state.release===21&&"
            "state.releaseOutput==='21 ms'&&state.min===1&&state.max===100&&state.step===1&&"
            "state.active===release.id&&state.focusVisible&&state.workletMessageCount>=1&&"
            "state.workletIdentityChanges===0&&state.workletDivision===7&&state.workletTempo===140&&"
            "state.workletGate===80&&state.workletRelease===21&&state.releaseHeight>=44&&"
            "state.rowHeight>=44&&state.rowTop>=state.navBottom+2&&state.rowBottom<=innerHeight&&"
            "state.documentWidth<=state.viewportWidth+1;"
            "if(worklet?.originalPost)MessagePort.prototype.postMessage=worklet.originalPost;"
            "return state})()"
        )
        review_selector = "#mono-arp"
        review_tab_start_selector = "#mono-guitar-synth-arp-gate-percent-exact-value"
        review_tab_count = 1
        review_focus_selector = "#mono-guitar-synth-arp-release-ms"
        review_before_capture_keys = [("ArrowRight", False)]
        review_accessibility_selectors = [
            "#mono-guitar-synth-arp-enabled",
            "#mono-guitar-synth-arp-division",
            "#mono-guitar-synth-arp-tempo-bpm",
            "#mono-guitar-synth-arp-gate-percent",
            "#mono-guitar-synth-arp-release-ms",
        ]
        review_accessibility_expectations = {
            "#mono-guitar-synth-arp-enabled": {
                "ignored": False, "role": "checkbox", "name": "Enable arpeggiator",
                "checked": "true", "focusable": True,
            },
            "#mono-guitar-synth-arp-division": {
                "ignored": False, "role": "combobox", "name": "Step division",
                "value": "Eighth", "focusable": True,
            },
            "#mono-guitar-synth-arp-tempo-bpm": {
                "ignored": False, "role": "slider", "name": "Tempo, beats per minute", "value": 140,
                "valuemin": 30, "valuemax": 300, "focusable": True,
            },
            "#mono-guitar-synth-arp-gate-percent": {
                "ignored": False, "role": "slider", "name": "Step gate, percent", "value": 80,
                "valuemin": 5, "valuemax": 100, "focusable": True,
            },
            "#mono-guitar-synth-arp-release-ms": {
                "ignored": False, "role": "slider", "name": "Step release, milliseconds", "value": 21,
                "valuemin": 1, "valuemax": 100, "focused": True, "focusable": True,
            },
        }

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("UI14F93_MONOSYNTH_ARP_FREE_ACCESSIBILITY_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const freeStep=document.querySelector('#mono-guitar-synth-arp-free-step-ms');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const play=document.querySelector('#play-button');const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!arp||!enabled||!division||!tempo||!freeStep||!gate||!play||play.disabled||!status)return false;"
            "if(!enabled.checked)enabled.click();if(!enabled.checked)return false;"
            "const set=(control,value)=>{control.value=String(value);control.dispatchEvent(new Event('input',{bubbles:true}));control.dispatchEvent(new Event('change',{bubbles:true}))};"
            "set(division,0);set(tempo,140);set(freeStep,250);set(gate,80);"
            "if(division.value!=='0'||tempo.value!=='140'||freeStep.value!=='250'||gate.value!=='80'||"
            "!tempo.disabled||!tempo.parentElement.hidden||freeStep.disabled||freeStep.parentElement.hidden)return false;"
            "const originalPost=MessagePort.prototype.postMessage;"
            "window.__ui14f93Worklet={originalPost,port:null,last:null,count:0,identityChanges:0};"
            "MessagePort.prototype.postMessage=function(message,...transfer){if(message?.type==='mono-guitar-synth'){"
            "const state=window.__ui14f93Worklet;const values=Array.from(message.value||[]);"
            "if(!state.port)state.port=this;else if(state.port!==this)state.identityChanges++;"
            "state.last=values;state.count++}return originalPost.call(this,message,...transfer)};"
            "result.hidden=true;arp.click();if(arp.getAttribute('aria-pressed')!=='true')return false;"
            "play.click();const deadline=performance.now()+2000;"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_before_capture_expression = (
            "(()=>{const arp=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-arp\"]');"
            "const page=document.querySelector('#mono-arp');const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const division=document.querySelector('#mono-guitar-synth-arp-division');"
            "const divisionOutput=document.querySelector('#mono-guitar-synth-arp-division-value');"
            "const tempo=document.querySelector('#mono-guitar-synth-arp-tempo-bpm');"
            "const freeStep=document.querySelector('#mono-guitar-synth-arp-free-step-ms');"
            "const freeStepOutput=document.querySelector('#mono-guitar-synth-arp-free-step-value');"
            "const gate=document.querySelector('#mono-guitar-synth-arp-gate-percent');"
            "const gateOutput=document.querySelector('#mono-guitar-synth-arp-gate-value');"
            "const release=document.querySelector('#mono-guitar-synth-arp-release-ms');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "const worklet=window.__ui14f93Worklet;const config=worklet?.last;"
            "if(!arp||!page||!enabled||!division||!divisionOutput||!tempo||!freeStep||!freeStepOutput||!gate||!gateOutput||!release||!status||!nav)return false;"
            "const row=freeStep.parentElement.getBoundingClientRect();const navBottom=nav.getBoundingClientRect().bottom;"
            "const state={status:status.textContent.trim(),arpSelected:arp.getAttribute('aria-pressed'),arpHidden:page.hidden,"
            "enabled:enabled.checked,division:Number(division.value),divisionLabel:divisionOutput.value,"
            "tempo:Number(tempo.value),tempoHidden:tempo.parentElement.hidden,tempoDisabled:tempo.disabled,"
            "freeStep:Number(freeStep.value),freeStepOutput:freeStepOutput.value,freeStepHidden:freeStep.parentElement.hidden,"
            "freeStepDisabled:freeStep.disabled,gate:Number(gate.value),gateOutput:gateOutput.value,"
            "active:document.activeElement?.id||'',focusVisible:freeStep.matches(':focus-visible'),"
            "release:Number(release.value),"
            "freeStepHeight:freeStep.getBoundingClientRect().height,rowHeight:row.height,rowTop:row.top,rowBottom:row.bottom,"
            "navBottom,viewportWidth:innerWidth,documentWidth:document.documentElement.scrollWidth,"
            "workletMessageCount:worklet?.count||0,workletIdentityChanges:worklet?.identityChanges||0,"
            "workletDivision:Number(config?.[9]),workletTempo:Number(config?.[10]),workletGate:Number(config?.[11]),"
            "workletRelease:Number(config?.[12]),workletFreeStep:Number(config?.[13])};"
            "state.passed=state.status==='Playing processed chain'&&state.arpSelected==='true'&&!state.arpHidden&&"
            "state.enabled&&state.division===0&&state.divisionLabel==='Free'&&state.tempo===140&&state.tempoHidden&&"
            "state.tempoDisabled&&state.freeStep===251&&state.freeStepOutput==='251 ms'&&!state.freeStepHidden&&"
            "!state.freeStepDisabled&&state.gate===80&&state.gateOutput==='80%'&&state.active===freeStep.id&&"
            "state.focusVisible&&state.workletMessageCount>=1&&state.workletIdentityChanges===0&&"
            "state.workletDivision===0&&state.workletTempo===140&&state.workletGate===80&&"
            "state.workletRelease===state.release&&state.workletFreeStep===251&&state.freeStepHeight>=44&&"
            "state.rowHeight>=44&&state.rowTop>=state.navBottom+2&&state.rowBottom<=innerHeight&&"
            "state.documentWidth<=state.viewportWidth+1;"
            "if(worklet?.originalPost)MessagePort.prototype.postMessage=worklet.originalPost;"
            "return state})()"
        )
        review_selector = "#mono-arp"
        review_tab_start_selector = "#mono-guitar-synth-arp-division"
        review_tab_count = 1
        review_focus_selector = "#mono-guitar-synth-arp-free-step-ms"
        review_before_capture_keys = [("ArrowRight", False)]
        review_accessibility_selectors = [
            "#mono-guitar-synth-arp-free-step-ms",
            "#mono-guitar-synth-arp-tempo-bpm",
        ]
        review_accessibility_expectations = {
            "#mono-guitar-synth-arp-free-step-ms": {
                "ignored": False, "role": "slider", "name": "Free step time, milliseconds", "value": 251,
                "valuemin": 10, "valuemax": 2000, "focused": True, "focusable": True,
            },
            "#mono-guitar-synth-arp-tempo-bpm": {
                "ignored": True, "role": "none",
            },
        }

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("UI14F94_MONOSYNTH_BANK_ACCESSIBILITY_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');"
            "const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const banks=Array.from({length:4},(_,index)=>document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-'+index+'\"]'));"
            "const stepControls=Array.from({length:16},(_,index)=>document.querySelector('#mono-guitar-synth-arp-step-'+(index+1)));"
            "const play=document.querySelector('#play-button');const status=document.querySelector('#audio-status');"
            "if(result?.dataset.status!=='passed'||!stepsTab||!enabled||!activeSteps||banks.some(bank=>!bank)||"
            "stepControls.some(step=>!step)||!play||play.disabled||!status)return false;"
            "if(!enabled.checked)enabled.click();if(!enabled.checked||stepsTab.disabled)return false;"
            "stepsTab.click();if(stepsTab.getAttribute('aria-pressed')!=='true')return false;"
            "activeSteps.value='16';activeSteps.dispatchEvent(new Event('input',{bubbles:true}));"
            "activeSteps.dispatchEvent(new Event('change',{bubbles:true}));"
            "for(const step of stepControls){step.value='0';step.dispatchEvent(new Event('input',{bubbles:true}));"
            "step.dispatchEvent(new Event('change',{bubbles:true}))}"
            "if(activeSteps.value!=='16'||banks[0].disabled||banks[0].getAttribute('aria-pressed')!=='true'||"
            "banks.slice(1).some(bank=>bank.getAttribute('aria-pressed')==='true'))return false;"
            "const originalPost=MessagePort.prototype.postMessage;window.__ui14f94Worklet={originalPost,port:null,last:null,count:0,identityChanges:0};"
            "MessagePort.prototype.postMessage=function(message,...transfer){if(message?.type==='mono-guitar-synth'){"
            "const state=window.__ui14f94Worklet;const values=Array.from(message.value||[]);"
            "if(!state.port)state.port=this;else if(state.port!==this)state.identityChanges++;"
            "state.last=values;state.count++}return originalPost.call(this,message,...transfer)};"
            "result.hidden=true;const deadline=performance.now()+2000;play.click();"
            "while(performance.now()<deadline){if(status.textContent.trim()==='Playing processed chain')return true;"
            "await new Promise(resolve=>setTimeout(resolve,10))}return false})()"
        )
        review_before_capture_expression = (
            "(()=>{const stepsTab=document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-steps\"]');"
            "const page=document.querySelector('#mono-steps');const activeSteps=document.querySelector('#mono-guitar-synth-arp-steps');"
            "const banks=Array.from({length:4},(_,index)=>document.querySelector('#mono-editor .editor-pages button[aria-controls=\"mono-bank-'+index+'\"]'));"
            "const bankPages=Array.from({length:4},(_,index)=>document.querySelector('#mono-bank-'+index));"
            "const step=document.querySelector('#mono-guitar-synth-arp-step-5');"
            "const output=document.querySelector('#mono-guitar-synth-arp-step-5-value');"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "const worklet=window.__ui14f94Worklet;const config=worklet?.last;"
            "if(!stepsTab||!page||!activeSteps||banks.some(bank=>!bank)||bankPages.some(bank=>!bank)||!step||!output||!status||!nav)return false;"
            "const row=step.parentElement.getBoundingClientRect();const bankBox=banks[1].getBoundingClientRect();"
            "const tabBox=stepsTab.getBoundingClientRect();const navBottom=nav.getBoundingClientRect().bottom;"
            "const selected=banks.map(bank=>bank.getAttribute('aria-pressed'));"
            "const state={status:status.textContent.trim(),stepsSelected:stepsTab.getAttribute('aria-pressed'),pageHidden:page.hidden,"
            "activeSteps:Number(activeSteps.value),selected,hidden:bankPages.map(bank=>bank.hidden),disabled:banks.map(bank=>bank.disabled),"
            "active:document.activeElement?.id||'',focusVisible:step.matches(':focus-visible'),value:Number(step.value),output:output.value,"
            "tabHeight:tabBox.height,tabTop:tabBox.top,tabBottom:tabBox.bottom,bankHeight:bankBox.height,bankTop:bankBox.top,bankBottom:bankBox.bottom,"
            "rowHeight:row.height,rowTop:row.top,rowBottom:row.bottom,navBottom,viewportWidth:innerWidth,documentWidth:document.documentElement.scrollWidth,"
            "workletCount:worklet?.count||0,workletIdentityChanges:worklet?.identityChanges||0,workletSteps:Number(config?.[8]),workletStep5:Number(config?.[18])};"
            "state.passed=state.status==='Playing processed chain'&&state.stepsSelected==='true'&&!state.pageHidden&&state.activeSteps===16&&"
            "state.selected.join(',')==='false,true,false,false'&&state.hidden.join(',')==='true,false,true,true'&&"
            "state.disabled.join(',')==='false,false,false,false'&&state.active==='mono-guitar-synth-arp-step-5'&&state.focusVisible&&"
            "state.value===1&&state.output==='+1 semitones'&&state.tabHeight>=44&&state.tabTop>=state.navBottom+2&&state.tabBottom<=innerHeight&&"
            "state.bankHeight>=44&&state.bankTop>=state.navBottom+2&&state.bankBottom<=innerHeight&&state.rowHeight>=44&&"
            "state.rowTop>=state.navBottom+2&&state.rowBottom<=innerHeight&&state.documentWidth<=state.viewportWidth+1&&"
            "state.workletCount>=1&&state.workletIdentityChanges===0&&state.workletSteps===16&&state.workletStep5===1;"
            "if(worklet?.originalPost)MessagePort.prototype.postMessage=worklet.originalPost;return state})()"
        )
        review_selector = "#mono-steps"
        review_tab_start_selector = '#mono-editor .editor-pages button[aria-controls="mono-bank-0"]'
        review_tab_count = 1
        review_focus_selector = '#mono-editor .editor-pages button[aria-controls="mono-bank-1"]'
        review_key = "Enter"
        review_key_count = 1
        review_before_capture_keys = [("Tab", False)] * 3 + [("ArrowRight", False)]
        review_accessibility_selectors = [
            '#mono-steps .editor-pages[aria-label="Synth step bank"]',
            *[
                f'#mono-steps .editor-pages button[aria-controls="mono-bank-{index}"]'
                for index in range(4)
            ],
            "#mono-guitar-synth-arp-step-5",
        ]
        review_accessibility_expectations = {
            '#mono-steps .editor-pages[aria-label="Synth step bank"]': {
                "ignored": False, "role": "group", "name": "Synth step bank",
            },
            '#mono-steps .editor-pages button[aria-controls="mono-bank-0"]': {
                "ignored": False, "role": "button", "name": "1–4", "pressed": "false", "focusable": True,
            },
            '#mono-steps .editor-pages button[aria-controls="mono-bank-1"]': {
                "ignored": False, "role": "button", "name": "5–8", "pressed": "true", "focusable": True,
            },
            '#mono-steps .editor-pages button[aria-controls="mono-bank-2"]': {
                "ignored": False, "role": "button", "name": "9–12", "pressed": "false", "focusable": True,
            },
            '#mono-steps .editor-pages button[aria-controls="mono-bank-3"]': {
                "ignored": False, "role": "button", "name": "13–16", "pressed": "false", "focusable": True,
            },
            "#mono-guitar-synth-arp-step-5": {
                "ignored": False, "role": "slider", "name": "Step 5 semitone shift", "value": 1,
                "valuemin": -24, "valuemax": 24, "focused": True, "focusable": True,
            },
        }

    if (review_output is not None and mode == "scene-keyboard" and
            os.environ.get("UI14F95_PERFORM_SWITCH_ACCESSIBILITY_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const dialog=document.querySelector('#perform-dialog');const close=document.querySelector('#perform-close');"
            "const group=document.querySelector('#scene-switches');const buttons=[...group?.querySelectorAll('button')||[]];"
            "if(result?.dataset.status!=='passed'||!dialog?.matches(':modal')||!close||buttons.length!==8||"
            "buttons[0].disabled||buttons[1].disabled||buttons.slice(2).some(button=>!button.disabled))return false;"
            "let evidence;try{evidence=JSON.parse(result.textContent)}catch{return false}"
            "if(!evidence.localAudio?.includes('Guitar-TECHS source and Worklet')||"
            "!evidence.localAudio.includes('non-silent 128-frame blocks')||!evidence.stopped)return false;"
            "window.__ui14f95={evidence};"
            "result.hidden=true;return true})()"
        )
        review_before_capture_expression = (
            "(async()=>{const dialog=document.querySelector('#perform-dialog');"
            "const group=document.querySelector('#scene-switches');const buttons=[...group?.querySelectorAll('button')||[]];"
            "const status=document.querySelector('#effect-scene-status');const audio=document.querySelector('#audio-status');"
            "const nav=document.querySelector('.workspace-nav');const review=window.__ui14f95;"
            "if(!dialog||!group||buttons.length!==8||!status||!audio||!nav||!review)return false;"
            "const deadline=performance.now()+3000;while((buttons[0].getAttribute('aria-current')!=='true'||!status.value.includes('Clean'))&&"
            "performance.now()<deadline)await new Promise(resolve=>setTimeout(resolve,10));"
            "const first=buttons[0].getBoundingClientRect();const second=buttons[1].getBoundingClientRect();"
            "const box=dialog.getBoundingClientRect();const state={status:audio.textContent.trim(),dialogOpen:dialog.open,"
            "dialogModal:dialog.matches(':modal'),focusFirst:document.activeElement===buttons[0],"
            "focusVisible:buttons[0].matches(':focus-visible'),names:buttons.map(button=>button.textContent.trim()),"
            "current:buttons.map(button=>button.getAttribute('aria-current')),disabled:buttons.map(button=>button.disabled),"
            "sceneStatus:status.value,sceneStatusLive:status.getAttribute('aria-live'),"
            "livePlaybackVerified:review.evidence.localAudio,stopped:review.evidence.stopped,"
            "buttonHeight:first.height,firstBox:{left:first.left,top:first.top,right:first.right,bottom:first.bottom},"
            "secondBox:{left:second.left,top:second.top,right:second.right,bottom:second.bottom},"
            "dialogBox:{left:box.left,top:box.top,right:box.right,bottom:box.bottom},"
            "bankWidth:group.clientWidth,bankScrollWidth:group.scrollWidth,"
            "viewportWidth:innerWidth,viewportHeight:innerHeight,documentWidth:document.documentElement.scrollWidth,"
            "stickyBottom:nav.getBoundingClientRect().bottom};"
            "state.passed=state.status==='Stopped'&&state.dialogOpen&&state.dialogModal&&"
            "state.focusFirst&&state.focusVisible&&state.current.join(',')==='true,false,false,false,false,false,false,false'&&"
            "state.disabled.join(',')==='false,false,true,true,true,true,true,true'&&"
            "state.names[0].includes('Clean')&&state.names[0].includes('Last recalled')&&state.names[1].includes('Lead')&&"
            "state.sceneStatusLive==='polite'&&state.sceneStatus.includes('Clean')&&state.livePlaybackVerified&&state.stopped&&"
            "state.buttonHeight>=72&&state.firstBox.left>=box.left&&state.secondBox.right<=box.right&&"
            "state.firstBox.top>=box.top&&state.secondBox.bottom<=box.bottom&&group.scrollWidth<=group.clientWidth+1&&"
            "state.dialogBox.left>=0&&state.dialogBox.top>=0&&state.dialogBox.right<=innerWidth+1&&"
            "state.dialogBox.bottom<=innerHeight+1&&state.documentWidth<=state.viewportWidth+1;return state})()"
        )
        review_after_capture_expression = (
            "(()=>{const review=window.__ui14f95;const stop=document.querySelector('#stop-button');"
            "return Boolean(review?.evidence?.stopped&&stop?.disabled)})()"
        )
        review_selector = "#perform-dialog"
        review_tab_start_selector = "#perform-close"
        review_tab_count = 1
        review_focus_selector = "#scene-switches button:first-child"
        review_key = "Enter"
        review_key_count = 1
        review_accessibility_selectors = [
            "#perform-dialog",
            "#scene-switches",
            "#scene-switches button:nth-child(1)",
            "#scene-switches button:nth-child(2)",
            "#scene-switches button:nth-child(8)",
            "#effect-scene-status",
        ]
        review_accessibility_expectations = {
            "#perform-dialog": {
                "ignored": False, "role": "dialog", "name": "Performance · edits locked",
            },
            "#scene-switches": {
                "ignored": False, "role": "group", "name": "Effect scenes · eight local slots",
            },
            "#scene-switches button:nth-child(1)": {
                "ignored": False, "role": "button", "name": "01 · Last recalled Clean",
                "focused": True, "focusable": True,
            },
            "#scene-switches button:nth-child(2)": {
                "ignored": False, "role": "button", "name": "02 Lead",
                "focusable": True,
            },
            "#scene-switches button:nth-child(8)": {
                "ignored": False, "role": "button", "name": "08 Empty",
                "disabled": True,
            },
            "#effect-scene-status": {
                "ignored": False, "role": "status",
            },
        }

    if (review_output is not None and mode == "rig-monosynth" and
            os.environ.get("UI14F96_MONOSYNTH_PAGE_ACCESSIBILITY_REVIEW") == "1"):
        review_prepare_expression = (
            "(async()=>{const result=document.querySelector('#browser-test-result');"
            "const editor=document.querySelector('#mono-editor');const group=editor?.querySelector('.editor-pages');"
            "const buttons=[...group?.querySelectorAll('button')||[]];"
            "const expected=['Voice','Track','Arp','Steps'];const panels=buttons.map(button=>document.getElementById(button.getAttribute('aria-controls')));"
            "const enabled=document.querySelector('#mono-guitar-synth-arp-enabled');const status=document.querySelector('#audio-status');"
            "const play=document.querySelector('#play-button');"
            "if(result?.dataset.status!=='passed'||!group||buttons.length!==4||!enabled||!status||!play||play.disabled||"
            "buttons.some((button,index)=>button.textContent.trim()!==expected[index]||!panels[index]))return false;"
            "if(!enabled.checked)enabled.click();if(!enabled.checked||buttons[3].disabled)return false;"
            "buttons[0].click();if(buttons.map(button=>button.getAttribute('aria-pressed')).join(',')!=='true,false,false,false'||"
            "panels.map(panel=>String(panel.hidden)).join(',')!=='false,true,true,true')return false;"
            "window.__ui14f96={history:[]};group.addEventListener('click',event=>{const button=event.target.closest('button');"
            "if(!button)return;window.__ui14f96.history.push({trusted:event.isTrusted,page:button.textContent.trim(),"
            "pressed:buttons.map(item=>item.getAttribute('aria-pressed')),hidden:panels.map(panel=>panel.hidden),"
            "focused:document.activeElement===button})});"
            "if(status.textContent.trim()!=='Playing processed chain'){play.click();const deadline=performance.now()+2000;"
            "while(performance.now()<deadline&&status.textContent.trim()!=='Playing processed chain')"
            "await new Promise(resolve=>setTimeout(resolve,10))}"
            "result.hidden=true;return status.textContent.trim()==='Playing processed chain'})()"
        )
        review_before_capture_expression = (
            "(async()=>{const editor=document.querySelector('#mono-editor');const group=editor?.querySelector('.editor-pages');"
            "const buttons=[...group?.querySelectorAll('button')||[]];const names=['Voice','Track','Arp','Steps'];"
            "const panels=buttons.map(button=>document.getElementById(button.getAttribute('aria-controls')));"
            "const status=document.querySelector('#audio-status');const nav=document.querySelector('.workspace-nav');"
            "const rigLoad=document.querySelector('#rig-load');"
            "const review=window.__ui14f96;"
            "if(!editor||!group||buttons.length!==4||panels.some(panel=>!panel)||!status||!nav||!rigLoad||!review)return false;"
            "const deadline=performance.now()+3000;while(rigLoad.textContent.includes('Waiting for audio measurements')&&"
            "performance.now()<deadline)await new Promise(resolve=>setTimeout(resolve,25));"
            "const history=review.history;const selected=buttons.map(button=>button.getAttribute('aria-pressed'));"
            "const hidden=panels.map(panel=>panel.hidden);const boxes=buttons.map(button=>{const box=button.getBoundingClientRect();"
            "return {left:box.left,top:box.top,right:box.right,bottom:box.bottom,width:box.width,height:box.height}});"
            "const groupBox=group.getBoundingClientRect();const expected=['Track','Arp','Steps','Arp','Track','Voice'];"
            "const state={status:status.textContent.trim(),rigLoad:rigLoad.textContent.trim(),names:buttons.map(button=>button.textContent.trim()),selected,hidden,"
            "disabled:buttons.map(button=>button.disabled),history:history.map(item=>item.page),historyTrusted:history.map(item=>item.trusted),"
            "historyStates:history.map(item=>item.pressed.join(',')+'|'+item.hidden.join(',')),"
            "active:document.activeElement?.textContent?.trim()||'',focusVisible:buttons[0].matches(':focus-visible'),"
            "buttonHeights:boxes.map(box=>box.height),boxes,groupBox:{left:groupBox.left,top:groupBox.top,right:groupBox.right,bottom:groupBox.bottom,"
            "width:groupBox.width,clientWidth:group.clientWidth,scrollWidth:group.scrollWidth},navBottom:nav.getBoundingClientRect().bottom,"
            "viewportWidth:innerWidth,viewportHeight:innerHeight,documentWidth:document.documentElement.scrollWidth};"
            "const expectedStates=['false,true,false,false|true,false,true,true','false,false,true,false|true,true,false,true',"
            "'false,false,false,true|true,true,true,false','false,false,true,false|true,true,false,true',"
            "'false,true,false,false|true,false,true,true','true,false,false,false|false,true,true,true'];"
            "state.passed=state.status==='Playing processed chain'&&!state.rigLoad.includes('Waiting for audio measurements')&&"
            "state.names.join(',')===names.join(',')&&"
            "state.selected.join(',')==='true,false,false,false'&&state.hidden.join(',')==='false,true,true,true'&&"
            "state.disabled.join(',')==='false,false,false,false'&&state.history.join(',')===expected.join(',')&&"
            "state.historyTrusted.every(Boolean)&&state.historyStates.join(';')===expectedStates.join(';')&&"
            "state.active==='Voice'&&state.focusVisible&&state.buttonHeights.every(height=>height>=44)&&"
            "state.groupBox.scrollWidth<=state.groupBox.clientWidth+1&&state.groupBox.left>=0&&"
            "state.groupBox.right<=innerWidth+1&&state.groupBox.top>=state.navBottom+2&&state.groupBox.bottom<=innerHeight&&"
            "state.documentWidth<=state.viewportWidth+1;return state})()"
        )
        review_selector = "#mono-editor"
        review_tab_start_selector = '#mono-editor .editor-pages button[aria-controls="mono-voice"]'
        review_tab_count = 1
        review_focus_selector = '#mono-editor .editor-pages button[aria-controls="mono-track"]'
        review_key = "Enter"
        review_key_count = 1
        review_before_capture_keys = [
            ("Tab", False), ("Enter", False), ("Tab", False), ("Enter", False),
            ("Tab", True), ("Enter", False), ("Tab", True), ("Enter", False),
            ("Tab", True), ("Enter", False),
        ]
        review_accessibility_selectors = [
            '#mono-editor .editor-pages[aria-label="Synth settings"]',
            '#mono-editor .editor-pages button[aria-controls="mono-voice"]',
            '#mono-editor .editor-pages button[aria-controls="mono-track"]',
            '#mono-editor .editor-pages button[aria-controls="mono-arp"]',
            '#mono-editor .editor-pages button[aria-controls="mono-steps"]',
        ]
        review_accessibility_expectations = {
            '#mono-editor .editor-pages[aria-label="Synth settings"]': {
                "ignored": False, "role": "group", "name": "Synth settings",
            },
            '#mono-editor .editor-pages button[aria-controls="mono-voice"]': {
                "ignored": False, "role": "button", "name": "Voice", "pressed": "true",
                "focused": True, "focusable": True,
            },
            '#mono-editor .editor-pages button[aria-controls="mono-track"]': {
                "ignored": False, "role": "button", "name": "Track", "pressed": "false", "focusable": True,
            },
            '#mono-editor .editor-pages button[aria-controls="mono-arp"]': {
                "ignored": False, "role": "button", "name": "Arp", "pressed": "false", "focusable": True,
            },
            '#mono-editor .editor-pages button[aria-controls="mono-steps"]': {
                "ignored": False, "role": "button", "name": "Steps", "pressed": "false", "focusable": True,
            },
        }

    if (review_output is not None and mode == "rig-saved" and
            os.environ.get("UI14F101_PRESET_LIBRARY_ACCESSIBILITY_REVIEW") == "1"):
        review_tab_start_selector = "#preset-library-save"
        review_tab_count = 1
        review_focus_selector = "#preset-library-select"
        review_before_capture_expression = (
            "(()=>{const result=document.querySelector('#browser-test-result');"
            "const name=document.querySelector('#preset-library-name');"
            "const save=document.querySelector('#preset-library-save');"
            "const select=document.querySelector('#preset-library-select');"
            "const open=document.querySelector('#preset-library-open');"
            "const remove=document.querySelector('#preset-library-delete');"
            "const status=document.querySelector('#preset-library-status');"
            "const nav=document.querySelector('.workspace-nav');"
            "if(!result||!name||!save||!select||!open||!remove||!status||!nav)return false;"
            "const box=select.getBoundingClientRect();const option=[...select.options].find(item=>item.value);"
            "const state={testStatus:result.dataset.status||'',name:name.value,selectedName:option?.textContent||'',"
            "selectedValue:select.value,saveDisabled:save.disabled,selectDisabled:select.disabled,"
            "openDisabled:open.disabled,deleteDisabled:remove.disabled,"
            "savedStatus:status.textContent.trim(),live:status.getAttribute('aria-live'),"
            "focused:document.activeElement===select,focusVisible:select.matches(':focus-visible'),"
            "selectHeight:box.height,selectTop:box.top,selectBottom:box.bottom,navBottom:nav.getBoundingClientRect().bottom,"
            "pageWidth:document.documentElement.scrollWidth,viewportWidth:innerWidth};"
            "state.passed=state.testStatus==='passed'&&state.name==='After Delete'&&"
            "state.selectedName==='After Delete'&&state.selectedValue===option?.value&&"
            "!state.saveDisabled&&!state.selectDisabled&&!state.openDisabled&&!state.deleteDisabled&&"
            "state.savedStatus==='Preset saved in this browser only.'&&"
            "state.live==='polite'&&state.focused&&state.focusVisible&&state.selectHeight>=44&&"
            "state.selectTop>=state.navBottom+2&&state.selectBottom<=innerHeight&&"
            "state.pageWidth<=state.viewportWidth+1;return state})()"
        )
        review_accessibility_selectors = [
            "#preset-library-name",
            "#preset-library-save",
            "#preset-library-select",
            "#preset-library-open",
            "#preset-library-delete",
            "#preset-library-status",
        ]
        review_accessibility_expectations = {
            "#preset-library-name": {
                "ignored": False, "role": "textbox", "name": "New local preset name",
                "value": "After Delete", "focusable": True,
            },
            "#preset-library-save": {
                "ignored": False, "role": "button", "name": "Save as new local copy",
                "disabled": None, "focusable": True,
            },
            "#preset-library-select": {
                "ignored": False, "role": "combobox", "name": "Saved presets",
                "value": "After Delete", "disabled": None, "focused": True, "focusable": True,
            },
            "#preset-library-open": {
                "ignored": False, "role": "button", "name": "Open for review",
                "disabled": None, "focusable": True,
            },
            "#preset-library-delete": {
                "ignored": False, "role": "button", "name": "Delete saved preset",
                "disabled": None, "focusable": True,
            },
            "#preset-library-status": {
                "ignored": False, "role": "status", "live": "polite",
            },
        }

    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix=f"multifx-{mode}-test-") as temp_name:
            temp_dir = Path(temp_name)
            url = f"http://127.0.0.1:{server.server_port}/web/index.html?selftest={mode}&review=1"
            if mode == "rig-drag" and os.environ.get("UI14F56_COMPACT_TOUCH_RIG_REORDER_REVIEW") == "1":
                url += "&compactTouchReview=1"
            if mode == "practice-loop-route" and os.environ.get("UI14F43_COMPACT_REVIEW") == "1":
                url += "&compactRouteReview=1"
            if mode == "rig-phrase":
                url += "&slotReview=1"
            if mode == "rig-replace" and os.environ.get("RIG_CHANGE_KEYBOARD_REVIEW") == "1":
                url += "&keyboard=1"
            if mode == "rig-replace" and os.environ.get("RIG_CHANGE_TABLET_ADD_KEEP_REVIEW") == "1":
                url += "&addKeepKeyboard=1&tabletAddKeepReview=1"
            elif mode == "rig-replace" and os.environ.get("RIG_CHANGE_ADD_KEEP_REVIEW") == "1":
                url += "&addKeepKeyboard=1"
            if mode == "rig-replace" and os.environ.get("RIG_CHANGE_ADD_KEEP_TOUCH_REVIEW") == "1":
                url += "&addKeepTouch=1"
            if mode == "rig-replace" and os.environ.get("RIG_CHANGE_TOUCH_PARAMETER_REVIEW") == "1":
                url += "&addKeepTouchParameter=1"
            if mode == "rig-move" and os.environ.get("RIG_REORDER_KEYBOARD_REVIEW") == "1":
                url += "&keyboardMove=1"
                if os.environ.get("RIG_REORDER_COMPACT_KEYBOARD_REVIEW") == "1":
                    url += "&compactKeyboardMove=1"
            if mode == "rig-saved" and os.environ.get("PRESET_LIBRARY_KEYBOARD_REVIEW") == "1":
                url += "&keyboard=1"
            if mode == "rig-saved" and os.environ.get("PRESET_LIBRARY_COMPACT_REVIEW") == "1":
                url += "&compactReview=1"
            if mode == "rig-saved" and os.environ.get("UI14F99_PRESET_DELETE_COMPACT_REVIEW") == "1":
                url += "&compactDeleteReview=1"
                if os.environ.get("UI14F99_PRESET_DELETE_COMPACT_PREVIEW") == "1":
                    url += "&deletePreview=1"
            if mode == "rig-saved" and os.environ.get("UI14F100_EMPTY_LIBRARY_SAVE_REVIEW") == "1":
                url += "&compactDeleteReview=1&compactEmptySaveReview=1"
            if mode == "rig-saved" and os.environ.get("PRESET_UNSUPPORTED_ORDER_REVIEW") == "1":
                url += "&unsupportedOrderReview=1"
            if keyboard_review and mode in {"rig-studio-delay", "rig-diatonic", "rig-gate", "rig-pedal-comp", "rig-optical", "rig-swell", "rig-boost", "rig-treble", "rig-vibrato", "rig-notch", "rig-formant", "rig-resonator", "rig-crusher", "rig-mbc"}:
                url += "&legacyNumericKeyboard=" + (
                    "studio" if mode == "rig-studio-delay" else
                    "gate" if mode == "rig-gate" else
                    "pedal" if mode == "rig-pedal-comp" else
                    "optical" if mode == "rig-optical" else
                    "swell" if mode == "rig-swell" else
                    "boost" if mode == "rig-boost" else
                    "treble" if mode == "rig-treble" else
                    "vibrato" if mode == "rig-vibrato" else
                    "notch" if mode == "rig-notch" else
                    "formant" if mode == "rig-formant" else
                    "harmonic" if mode == "rig-resonator" else
                    "crusher" if mode == "rig-crusher" else
                    "mbc" if mode == "rig-mbc" else "diatonic"
                )
            if mode == "rig-export" and os.environ.get("PRESET_SHARE_IMPORT_REVIEW") == "1":
                phase = os.environ.get("PRESET_SHARE_IMPORT_PHASE", "applied")
                if phase not in {"loaded", "applied", "keyboard"}:
                    raise SystemExit("Preset-share import review phase must be loaded, applied, or keyboard.")
                url += f"&importReview=1&phase={phase}"
                if os.environ.get("UI14F98_COMPACT_IMPORT_REVIEW") == "1":
                    url += "&compactImportReview=1"
            if mode == "rig-export" and os.environ.get("PRESET_SHARE_KEYBOARD_EXPORT_REVIEW") == "1":
                url += "&keyboardExport=1"
                if os.environ.get("UI14F97_PORTABLE_SHARE_COMPACT_REVIEW") == "1":
                    url += "&compactExportReview=1"
            if mode == "rig-handoff" and os.environ.get("RIG_KEYBOARD_EDIT_REVIEW") == "1":
                url += "&keyboardEdit=1"
            if mode == "rig-handoff" and os.environ.get("RIG_KEYBOARD_BYPASS_REVIEW") == "1":
                url += "&keyboardBypass=1"
            if mode == "rig-handoff" and os.environ.get("RIG_TOUCH_BYPASS_REVIEW") == "1":
                url += "&touchBypass=1"
            if mode == "rig-handoff" and os.environ.get("RIG_KEYBOARD_SUMMARY_REVIEW") == "1":
                url += "&keyboardSummary=1"
            if mode == "rig-handoff" and os.environ.get("RIG_CHAIN_FIRST_REVIEW") == "1":
                url += "&chainFirst=1"
            if mode == "rig-monosynth":
                voice = os.environ.get("SYNTH_VOICE", "fm-keys")
                choices = {
                    "pwm": 4,
                    "organ": 5,
                    "fm-keys": 6,
                    "fm-bass": 7,
                    "fm-bell": 8,
                    "fm-four-operator": 9,
                }
                url += f"&fm={choices[voice]}"
            if mode == "workspace-route":
                capture_stage = os.environ.get("UI14F41_CAPTURE_STAGE", "source")
                if capture_stage not in {"source", "rig", "presets", "scenes", "perform"}:
                    raise SystemExit("Workspace route capture stage must be source, rig, presets, scenes, or perform.")
                url += f"&captureStage={capture_stage}"
                if os.environ.get("UI14F58_COMPACT_REVIEW") == "1":
                    url += "&compactRouteReview=1"
            if mode in {"scene-keyboard", "scene-assignment-keyboard"} and \
                    os.environ.get("UI14F45_COMPACT_REVIEW") == "1":
                url += "&compactSceneReview=1"
            if mode == "scene-library-keyboard" and \
                    os.environ.get("UI14F46_COMPACT_REVIEW") == "1":
                url += "&compactSceneLibraryReview=1"
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                url,
                temp_dir / "chrome-stderr.log",
                timeout_seconds=20,
                drive_keyboard_waits=(
                    mode == "practice-loop-keyboard" or
                    (mode == "rig-replace" and
                     os.environ.get("RIG_CHANGE_KEYBOARD_REVIEW") == "1") or
                    (mode == "rig-replace" and
                     (os.environ.get("RIG_CHANGE_ADD_KEEP_REVIEW") == "1" or
                      os.environ.get("RIG_CHANGE_TABLET_ADD_KEEP_REVIEW") == "1")) or
                    (mode == "rig-move" and
                     os.environ.get("RIG_REORDER_KEYBOARD_REVIEW") == "1") or
                    mode == "scene-keyboard" or
                    mode == "scene-assignment-keyboard" or
                    mode == "scene-library-keyboard" or
                    mode == "scene-save-load-keyboard" or
                    mode in {"rig-order", "rig-capture", "rig-saved"} or
                    (mode == "rig-export" and
                     os.environ.get("PRESET_SHARE_KEYBOARD_REVIEW") == "1") or
                    (mode == "rig-export" and
                     os.environ.get("PRESET_SHARE_KEYBOARD_EXPORT_REVIEW") == "1") or
                    (mode == "rig-handoff" and
                        os.environ.get("RIG_KEYBOARD_EDIT_REVIEW") == "1") or
                    (mode == "rig-handoff" and
                        os.environ.get("RIG_KEYBOARD_BYPASS_REVIEW") == "1") or
                    (mode == "rig-handoff" and
                        os.environ.get("RIG_KEYBOARD_SUMMARY_REVIEW") == "1") or
                    (mode == "rig-handoff" and
                        os.environ.get("RIG_CHAIN_FIRST_REVIEW") == "1") or
                    (mode == "rig-wah" and
                     os.environ.get("UI14F115_ENVELOPE_WAH_PAGES_REVIEW") == "1") or
                    (mode == "rig-treble" and keyboard_review) or
                    mode == "workspace-route" or
                    mode == "practice-loop-route" or
                    (keyboard_review and mode in {"rig-studio-delay", "rig-diatonic", "rig-gate", "rig-pedal-comp", "rig-optical", "rig-swell", "rig-boost", "rig-treble", "rig-vibrato", "rig-notch", "rig-formant", "rig-resonator", "rig-crusher", "rig-mbc"})
                ),
                drive_touch_waits=(
                    (mode == "rig-replace" and
                     (os.environ.get("RIG_CHANGE_ADD_KEEP_TOUCH_REVIEW") == "1" or
                      os.environ.get("RIG_CHANGE_TOUCH_PARAMETER_REVIEW") == "1")) or
                    (mode == "rig-handoff" and
                     os.environ.get("RIG_TOUCH_BYPASS_REVIEW") == "1")
                ),
                review_output=review_output,
                review_width=review_width,
                review_height=review_height,
                review_mobile=review_mobile,
                review_selector=review_selector,
                review_prepare_expression=review_prepare_expression,
                review_before_capture_expression=review_before_capture_expression,
                review_before_capture_text=review_before_capture_text,
                review_after_capture_text=review_after_capture_text,
                review_after_capture_expression=review_after_capture_expression,
                review_tab_start_selector=review_tab_start_selector,
                review_tab_count=review_tab_count,
                review_focus_selector=review_focus_selector,
                review_key=review_key,
                review_key_count=review_key_count,
                review_before_capture_keys=review_before_capture_keys,
                review_after_capture_keys=review_after_capture_keys,
                review_accessibility_selectors=review_accessibility_selectors,
                review_accessibility_expectations=review_accessibility_expectations,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit(f"{mode} test failed.")
            print(f"{mode} browser checks passed.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def preset_navigation_browser_test() -> None:
    """Verify the Presets workspace jump opens the first preset workflow panel."""
    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-preset-navigation`")

    LocalWebHandler.request_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
    server.daemon_threads = True
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix="multifx-preset-navigation-test-") as temp_name:
            temp_dir = Path(temp_name)
            url = f"http://127.0.0.1:{server.server_port}/web/index.html?selftest=preset-navigation"
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                url,
                temp_dir / "chrome-stderr.log",
                timeout_seconds=15,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("Preset navigation browser test failed.")
            print("Preset navigation opens the import/edit workflow below sticky navigation.")
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)


def deformer_practice_browser_test(
    *, review_output: Path | None = None,
    review_width: int = 1365,
    review_height: int = 900,
    review_mobile: bool = False,
    review_selector: str = "#deformer-practice-title",
    review_tab_start_selector: str = "",
    review_tab_count: int = 0,
    review_focus_selector: str = "",
    review_disclosure_selector: str = "",
    selftest_mode: str = "deformer-practice",
) -> None:
    """Exercise local DeFormer upload, stem isolation, and playback with a stub."""
    from deformer_practice import STEM_IDS
    from deformer_web_server import make_handler

    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test-deformer-practice`")

    class BrowserFakeRunner:
        max_input_bytes = 128 * 1024 * 1024
        max_duration_seconds = 60.0
        device = "cpu"
        checkpoint_sha256 = "b" * 64
        model_load_seconds = 0.01

        def separate_file(self, input_path: Path, output_root: Path) -> dict[str, object]:
            with wave.open(str(input_path), "rb") as source:
                channels = source.getnchannels()
                sample_rate = source.getframerate()
                frames = source.getnframes()
            session_dir = output_root / ("deformer-" + "1".zfill(32))
            session_dir.mkdir(mode=0o700)
            stems: list[dict[str, object]] = []
            samples = bytearray()
            for frame in range(frames):
                value = int(math.sin(2 * math.pi * 440 * frame / sample_rate) * 3000)
                samples.extend(struct.pack("<h", value))
                if channels == 2:
                    samples.extend(struct.pack("<h", value))
            for stem_id in STEM_IDS:
                filename = f"{stem_id}.wav"
                path = session_dir / filename
                with wave.open(str(path), "wb") as output:
                    output.setnchannels(channels)
                    output.setsampwidth(2)
                    output.setframerate(sample_rate)
                    output.writeframes(samples)
                stems.append({"id": stem_id, "filename": filename, "path": str(path), "frames": frames})
            return {
                "session_directory": str(session_dir),
                "sample_rate": sample_rate,
                "channels": channels,
                "source_channels": channels,
                "frames": frames,
                "duration_seconds": frames / sample_rate,
                "model_load_seconds": self.model_load_seconds,
                "separation_seconds": 0.05,
                "processing_seconds": 0.08,
                "cpu_seconds": 0.03,
                "checkpoint_sha256": self.checkpoint_sha256,
                "device": self.device,
                "peak_host_rss_bytes": 100_000,
                "host_rss_growth_bytes_since_model_load": 0,
                "model_accelerator_memory_bytes": None,
                "peak_accelerator_memory_bytes": None,
                "output_bytes": sum(path.stat().st_size for path in session_dir.glob("*.wav")),
                "stems": stems,
            }

    class BrowserFailOnceRunner(BrowserFakeRunner):
        def __init__(self) -> None:
            self.separation_attempts = 0

        def separate_file(self, input_path: Path, output_root: Path) -> dict[str, object]:
            self.separation_attempts += 1
            if self.separation_attempts == 1:
                raise RuntimeError("Controlled temporary separation failure. Retry is available.")
            return super().separate_file(input_path, output_root)

    LocalWebHandler.request_paths = []
    with tempfile.TemporaryDirectory(prefix="multifx-deformer-browser-test-") as temp_name:
        sessions_root = Path(temp_name) / "sessions"
        sessions_root.mkdir(mode=0o700)
        runner = BrowserFailOnceRunner() if selftest_mode == "deformer-practice-retry" else BrowserFakeRunner()
        if selftest_mode == "deformer-practice-unavailable":
            handler = LocalWebHandler
        elif selftest_mode == "deformer-practice-startup-recovery":
            base_handler = make_handler(LocalWebHandler, runner, sessions_root)

            class BrowserStartupRecoveryHandler(base_handler):
                request_paths: list[str] = []
                status_checks = 0

                def do_GET(self) -> None:
                    path = urlsplit(self.path).path
                    if path.startswith("/api/deformer/"):
                        self.request_paths.append(path)
                    if path == "/api/deformer/status":
                        type(self).status_checks += 1
                        if type(self).status_checks == 1:
                            body = json.dumps({
                                "available": False,
                                "error": "Controlled startup state: local service not started yet.",
                            }).encode("utf-8")
                            self.send_response(503)
                            self.send_header("Content-Type", "application/json")
                            self.send_header("Cache-Control", "no-store")
                            self.send_header("Content-Length", str(len(body)))
                            self.end_headers()
                            self.wfile.write(body)
                            return
                    super().do_GET()

            handler = BrowserStartupRecoveryHandler
        else:
            handler = make_handler(LocalWebHandler, runner, sessions_root)
        if selftest_mode == "deformer-practice-retry":
            base_handler = handler

            class BrowserRequestRecordingHandler(base_handler):
                request_paths: list[str] = []

                def do_GET(self) -> None:
                    path = urlsplit(self.path).path
                    if path.startswith("/api/deformer/"):
                        self.request_paths.append(path)
                    super().do_GET()

                def do_POST(self) -> None:
                    self.request_paths.append(urlsplit(self.path).path)
                    super().do_POST()

            handler = BrowserRequestRecordingHandler
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        server.daemon_threads = True
        server_thread = threading.Thread(target=server.serve_forever, daemon=True)
        server_thread.start()
        try:
            temp_dir = Path(temp_name) / "browser"
            temp_dir.mkdir()
            url = (
                f"http://127.0.0.1:{server.server_port}/web/index.html"
                f"?selftest={selftest_mode}"
            )
            review_prepare_expression = ""
            review_after_capture_expression = ""
            if review_output is not None:
                review_prepare_expression = (
                    "(()=>{const details=document.querySelector('.deformer-details');"
                    "const panel=document.querySelector('.deformer-practice-panel');"
                    "const result=document.querySelector('#browser-test-result');"
                    "if(!details||!panel||!result||result.dataset.status!=='passed')"
                    "throw new Error('DeFormer review did not reach a completed isolated-stem result');"
                    "details.open=true;panel.scrollIntoView({block:'start'});"
                    "const nav=document.querySelector('.workspace-nav');"
                    "window.scrollBy(0,-Math.ceil((nav?.getBoundingClientRect().height||0)+8));"
                    "result.hidden=true;"
                )
                if selftest_mode == "deformer-practice-unavailable":
                    review_prepare_expression += (
                        "const summary=details.querySelector('summary');"
                        "const status=document.querySelector('#deformer-practice-status');"
                        "const separate=document.querySelector('#deformer-practice-separate');"
                        "const clear=document.querySelector('#deformer-practice-clear');"
                        "const help=document.querySelector('[data-locale-key=\"deformer.practice.help\"]');"
                        "const license=document.querySelector('[data-locale-key=\"deformer.practice.license\"]');"
                        "if(!summary||!status||!separate||!clear||!help||!license||"
                        "status.dataset.localeMessageKey!=='deformer.practice.unavailable'||"
                        "!separate.disabled||!clear.disabled||"
                        "!status.textContent.toLowerCase().includes('installed checkout and checkpoint')||"
                        "!help.textContent.toLowerCase().includes('loopback service')||"
                        "!license.textContent.includes('CC-BY-NC 4.0'))return false;"
                        "details.open=true;panel.scrollIntoView({block:'start'});"
                        "window.scrollBy(0,-Math.ceil((nav?.getBoundingClientRect().height||0)+8));"
                        "result.hidden=true;summary.focus();"
                        "const statusBox=status.getBoundingClientRect();"
                        "return document.activeElement===summary&&statusBox.top>=0&&"
                        "statusBox.bottom<=innerHeight&&document.documentElement.scrollWidth<=innerWidth+1})()"
                    )
                elif selftest_mode == "deformer-practice-startup-recovery":
                    review_prepare_expression += (
                        "const summary=details.querySelector('summary');"
                        "const status=document.querySelector('#deformer-practice-status');"
                        "const check=document.querySelector('#deformer-practice-check');"
                        "const separate=document.querySelector('#deformer-practice-separate');"
                        "const clear=document.querySelector('#deformer-practice-clear');"
                        "const input=document.querySelector('#audio-file');"
                        "const loop=document.querySelector('#practice-loop-toggle');"
                        "const audio=document.querySelector('#audio-status');"
                        "if(!summary||!status||!check||!separate||!clear||!input||!loop||!audio||"
                        "status.dataset.localeMessageKey!=='deformer.practice.ready'||"
                        "status.getAttribute('role')!=='status'||status.getAttribute('aria-live')!=='polite'||"
                        "!check.isConnected||check.disabled||separate.disabled||!clear.disabled||"
                        "input.files?.[0]?.name!=='local-practice-song.wav'||"
                        "loop.getAttribute('aria-pressed')!=='true'||"
                        "audio.textContent.trim()!=='Playing processed chain'||"
                        "document.querySelector('#deformer-practice-stems')?.childElementCount!==0)return false;"
                        "details.open=true;panel.scrollIntoView({block:'start'});"
                        "window.scrollBy(0,-Math.ceil((nav?.getBoundingClientRect().height||0)+8));"
                        "result.hidden=true;check.focus();"
                        "const statusBox=status.getBoundingClientRect();"
                        "const checkBox=check.getBoundingClientRect();"
                        "const separateBox=separate.getBoundingClientRect();"
                        "const clearBox=clear.getBoundingClientRect();"
                        "return document.activeElement===check&&statusBox.top>=0&&"
                        "statusBox.bottom<=innerHeight&&checkBox.height>=44&&separateBox.height>=44&&"
                        "clearBox.height>=44&&checkBox.top>=((nav?.getBoundingClientRect().bottom||0)+2)&&"
                        "checkBox.bottom<=innerHeight&&document.documentElement.scrollWidth<=innerWidth+1})()"
                    )
                elif selftest_mode == "deformer-practice-retry":
                    review_prepare_expression += (
                        "const summary=details.querySelector('summary');"
                        "const status=document.querySelector('#deformer-practice-status');"
                        "const separate=document.querySelector('#deformer-practice-separate');"
                        "const clear=document.querySelector('#deformer-practice-clear');"
                        "const input=document.querySelector('#audio-file');"
                        "const grid=document.querySelector('#deformer-practice-stems');"
                        "if(!summary||!status||!separate||!clear||!input||!grid||"
                        "status.dataset.localeMessageKey!=='deformer.practice.failed'||"
                        "status.getAttribute('role')!=='status'||status.getAttribute('aria-live')!=='polite'||"
                        "!status.textContent.includes('Separation failed; see the local server terminal for details.')||"
                        "separate.disabled||!clear.disabled||grid.childElementCount!==0||"
                        "input.files?.[0]?.name!=='local-practice-song.wav')return false;"
                        "details.open=true;panel.scrollIntoView({block:'start'});"
                        "window.scrollBy(0,-Math.ceil((nav?.getBoundingClientRect().height||0)+8));"
                        "result.hidden=true;separate.focus();"
                        "const statusBox=status.getBoundingClientRect();"
                        "const separateBox=separate.getBoundingClientRect();"
                        "return document.activeElement===separate&&statusBox.top>=0&&"
                        "statusBox.bottom<=innerHeight&&separateBox.height>=44&&"
                        "separateBox.top>=((nav?.getBoundingClientRect().bottom||0)+2)&&"
                        "separateBox.bottom<=innerHeight&&document.documentElement.scrollWidth<=innerWidth+1})()"
                    )
                    review_after_capture_expression = (
                        "(async()=>{const status=document.querySelector('#deformer-practice-status');"
                        "const separate=document.querySelector('#deformer-practice-separate');"
                        "const clear=document.querySelector('#deformer-practice-clear');"
                        "const grid=document.querySelector('#deformer-practice-stems');"
                        "const waitFor=async predicate=>{const deadline=performance.now()+5000;"
                        "while(performance.now()<deadline){if(predicate())return true;"
                        "await new Promise(resolve=>setTimeout(resolve,10))}return false};"
                        "if(!status||!separate||!clear||!grid||separate.disabled||"
                        "status.dataset.localeMessageKey!=='deformer.practice.failed')return false;"
                        "separate.click();"
                        "const completed=await waitFor(()=>status.dataset.localeMessageKey==="
                        "'deformer.practice.doneSummary'&&grid.querySelectorAll('button[data-stem-id]').length===12&&"
                        "!clear.disabled&&!separate.disabled);"
                        "return completed?{passed:true,retryStatus:status.dataset.localeMessageKey,"
                        "stemCount:grid.querySelectorAll('button[data-stem-id]').length,"
                        "clearEnabled:!clear.disabled}:false})()"
                    )
                elif selftest_mode == "deformer-practice-clear":
                    review_prepare_expression += (
                        "const grid=document.querySelector('#deformer-practice-stems');"
                        "const clear=document.querySelector('#deformer-practice-clear');"
                        "const separate=document.querySelector('#deformer-practice-separate');"
                        "const summary=details.querySelector('summary');"
                        "const status=document.querySelector('#deformer-practice-status');"
                        "const runDetails=document.querySelector('#deformer-practice-run-details');"
                        "const metrics=document.querySelector('#deformer-practice-run-metrics');"
                        "const runSummary=runDetails?.querySelector('summary');"
                        "const privacy=document.querySelector('[data-locale-key=\"deformer.practice.help\"]');"
                        "const license=document.querySelector('[data-locale-key=\"deformer.practice.license\"]');"
                        "const buttons=[...grid.querySelectorAll('button[data-stem-id]')];"
                        "if(!clear||!separate||!summary||!status||!runDetails||!runSummary||!metrics||!privacy||!license||"
                        "runDetails.hidden||status.dataset.localeMessageKey!=='deformer.practice.doneSummary'||"
                        "runSummary.dataset.localeKey!=='deformer.practice.runDetails'||"
                        "runDetails.open!==(innerWidth>620)||!metrics.textContent.trim()||"
                        "!privacy.textContent.toLowerCase().includes('loopback')||"
                        "!license.textContent.includes('CC-BY-NC 4.0')||"
                        "!license.textContent.toLowerCase().includes('does not include or download'))"
                        "throw new Error('DeFormer run status must be concise and keep detailed measurements in the expected disclosure state');"
                        "if(clear.disabled||buttons.length!==12||"
                        "buttons.some(button=>button.getAttribute('aria-pressed')!=='false'))return false;"
                        "details.scrollIntoView({block:'start'});"
                        "window.scrollBy(0,-Math.ceil((nav?.getBoundingClientRect().height||0)+64));"
                        "const navBottom=nav?.getBoundingClientRect().bottom||0;"
                        "const summaryBox=summary.getBoundingClientRect();"
                        "const targets=[separate,clear,...buttons];"
                        "const controls=targets.map(button=>button.getBoundingClientRect());"
                        "const controlsSized=targets.every(target=>target.tabIndex===0)&&"
                        "controls.every(box=>box.width>=44&&box.height>=44&&"
                        "box.left>=2&&box.right<=innerWidth-2);"
                        "let controlsReachable=controls.every(box=>box.top>=navBottom+2&&"
                        "box.bottom<=innerHeight-2);"
                        "if(innerWidth<=400){const startY=window.scrollY;controlsReachable=true;"
                        "for(const target of targets){target.scrollIntoView({block:'center'});"
                        "const box=target.getBoundingClientRect();"
                        "const stickyBottom=nav?.getBoundingClientRect().bottom||0;"
                        "if(box.top<stickyBottom+2||box.bottom>innerHeight-2)controlsReachable=false;"
                        "}window.scrollTo(0,startY)}"
                        "if(summaryBox.top<navBottom+2||!controlsSized||!controlsReachable||"
                        "document.documentElement.scrollWidth>innerWidth+1)"
                        "throw new Error(JSON.stringify({summaryTop:summaryBox.top,navBottom,"
                        "controls:controls.map(box=>({left:box.left,right:box.right,top:box.top,"
                        "bottom:box.bottom,width:box.width,height:box.height})),"
                        "controlsSized,controlsReachable,"
                        "pageWidth:document.documentElement.scrollWidth,viewportWidth:innerWidth}));"
                        "clear.focus();return document.activeElement===clear})()"
                    )
                else:
                    review_prepare_expression += (
                        "const active=document.querySelector("
                        "'#deformer-practice-stems button[data-stem-id=\"e_guitar\"]');"
                        "if(!active)return false;active.focus();return document.activeElement===active})()"
                    )
                if review_disclosure_selector:
                    review_prepare_expression = (
                        "Promise.resolve(" + review_prepare_expression + ").then(async ready=>{"
                        "if(!ready)return false;const stem=document.querySelector("
                        "'#deformer-practice-stems button[data-stem-id=\"e_guitar\"]');"
                        "if(!stem)return false;stem.click();"
                        "const waitFor=async predicate=>{const deadline=performance.now()+4000;"
                        "while(performance.now()<deadline){if(predicate())return true;"
                        "await new Promise(resolve=>setTimeout(resolve,10))}return false};"
                        "const audio=document.querySelector('#audio-status');"
                        "if(!await waitFor(()=>audio?.textContent.trim()==='Playing processed chain'))return false;"
                        "const markA=document.querySelector('#practice-loop-mark-a');"
                        "const markB=document.querySelector('#practice-loop-mark-b');"
                        "const stop=document.querySelector('#stop-button');"
                        "const toggle=document.querySelector('#practice-loop-toggle');"
                        "const play=document.querySelector('#play-button');"
                        "if(!markA||!markB||!stop||!toggle||!play||markA.disabled)return false;"
                        "markA.click();await new Promise(resolve=>setTimeout(resolve,100));"
                        "if(markB.disabled)return false;markB.click();stop.click();"
                        "if(toggle.disabled)return false;toggle.click();play.click();"
                        "return await waitFor(()=>audio?.textContent.trim()==='Playing processed chain'&&"
                        "toggle.getAttribute('aria-pressed')==='true'&&"
                        "document.querySelector('#deformer-practice-stems button[aria-pressed=\"true\"]')===stem)})"
                    )
            result, chrome_log = run_chrome_page(
                chrome,
                temp_dir / "chrome-profile",
                url,
                temp_dir / "chrome-stderr.log",
                timeout_seconds=45,
                fake_media_devices=False,
                review_output=review_output,
                review_width=review_width,
                review_height=review_height,
                review_mobile=review_mobile,
                review_selector=review_selector,
                review_prepare_expression=review_prepare_expression,
                review_after_capture_expression=review_after_capture_expression,
                review_tab_start_selector=review_tab_start_selector,
                review_tab_count=review_tab_count,
                review_focus_selector=review_focus_selector,
                review_disclosure_selector=review_disclosure_selector,
            )
            print(json.dumps(result, indent=2))
            if chrome_log:
                print("Chrome stderr tail:")
                print(chrome_log)
            if result.get("status") != "passed":
                raise SystemExit("Local DeFormer practice browser test failed.")
            if selftest_mode == "deformer-practice-unavailable":
                api_paths = [path for path in LocalWebHandler.request_paths if path.startswith("/api/deformer/")]
                if api_paths != ["/api/deformer/status"]:
                    raise SystemExit(
                        "Unavailable-runtime flow made unexpected DeFormer requests: " +
                        json.dumps(api_paths)
                    )
                print(
                    "Unavailable DeFormer flow passed: selected audio stayed local, separation remained disabled, "
                    "and ordinary Play/A–B playback continued without an upload."
                )
            elif selftest_mode == "deformer-practice-startup-recovery":
                api_paths = [path for path in handler.request_paths if path.startswith("/api/deformer/")]
                if api_paths != ["/api/deformer/status", "/api/deformer/status"] or handler.status_checks != 2:
                    raise SystemExit(
                        "DeFormer startup recovery made unexpected local-service requests: " +
                        json.dumps({"api_paths": api_paths, "status_checks": handler.status_checks})
                    )
                print(
                    "DeFormer startup recovery passed: the first local status check was unavailable; a user-triggered "
                    "second status check became ready while selected local audio and A–B playback stayed active."
                )
            elif selftest_mode == "deformer-practice-retry":
                api_paths = [path for path in handler.request_paths if path.startswith("/api/deformer/")]
                if api_paths != [
                    "/api/deformer/status",
                    "/api/deformer/separate",
                    "/api/deformer/separate",
                ] or runner.separation_attempts != 2:
                    raise SystemExit(
                        "DeFormer retry flow made unexpected requests or attempts: " +
                        json.dumps({"api_paths": api_paths, "attempts": runner.separation_attempts})
                    )
                print(
                    "DeFormer retry flow passed: the first local separation failed with accessible retry feedback; "
                    "the second request succeeded with 12 stems. No model or dependency was downloaded."
                )
            else:
                print("The stub-backed local upload isolated and played an aligned stem through the existing chain.")
        finally:
            server.shutdown()
            server.server_close()
            server_thread.join(timeout=5)
            if selftest_mode != "deformer-practice-unavailable":
                with handler._state_lock:
                    active = handler._active_session
                    handler._active_session = None
                if active is not None:
                    handler._remove_session_path(active["path"])


def browser_test(*, volume_pan_only: bool = False, stereo_filter_only: bool = False,
                 volume_pedal_only: bool = False,
                 guitar_graphic_eq_only: bool = False,
                 tone_tilt_only: bool = False, tone_tilt_switch: bool = False,
                 enhancer_adt_only: bool = False, enhancer_adt_switch: bool = False,
                 five_band_eq_only: bool = False,
                 mercator_distortion_only: bool = False,
                 formant_control_lfo_only: bool = False,
                 headrush_drop_tune_only: bool = False,
                 headrush_phase_invert_only: bool = False,
                 prime_block_mix_only: bool = False,
                 prime_global_eq_only: bool = False,
                 prime_rig_width_only: bool = False,
                 xr1_global_output_eq_only: bool = False,
                  prime_bbd_delay_only: bool = False,
                 stadium_delay_trails_only: bool = False,
                 stadium_dynamics_sidechain_only: bool = False,
                 stadium_tap_phaser_only: bool = False,
                 stadium_tap_chorus_only: bool = False,
                 fender_stereo_flanger_phase_only: bool = False,
                 fender_flanger_tap_division_only: bool = False,
                 fender_phaser_90_tap_division_only: bool = False,
                  fractal_chorus_tempo_only: bool = False,
                 fractal_global_mix_chorus_only: bool = False,
                 fractal_global_mix_flanger_only: bool = False,
                 fractal_flanger_lfo_saw_only: bool = False,
                 fractal_flanger_lfo_random_only: bool = False,
                  pitch_sequence_glide_only: bool = False,
                  fender_tremolo_controls_only: bool = False,
                  fender_tremolo_lfo_clip_only: bool = False,
                  fractal_tremolo_ducking_only: bool = False,
                  fractal_tremolo_start_phase_only: bool = False,
                 fender_tremolo_duty_cycle_only: bool = False,
                  fender_harmonic_tremolo_mode_only: bool = False,
                 fractal_tzf_auto_only: bool = False,
                 stereo_panner_only: bool = False,
                 mutant_filter_only: bool = False,
                 step_tremolo_only: bool = False,
                 fractal_bias_trem_only: bool = False,
                 vibratone_only: bool = False,
                 rotary_tone_only: bool = False,
                 uni_verse_vibe_only: bool = False,
                  four_osc_only: bool = False,
                  poly_detune_only: bool = False,
                  fractal_poly_pitch_only: bool = False,
                  fractal_pitch_global_mix_only: bool = False,
                  fender_pedal_shifter_only: bool = False,
                  fender_pedal_detune_only: bool = False,
                  fractal_diatonic_custom_scale_only: bool = False,
                   fractal_chromatic_pitch_only: bool = False,
                  fractal_chromatic_pitch_bypass_only: bool = False,
                  fractal_diatonic_harmonizer_only: bool = False,
                  fractal_custom_shifter_only: bool = False,
                  fractal_plex_detune_only: bool = False,
                  fractal_plex_time_lfo_only: bool = False,
                  fractal_resonator_input_gain_only: bool = False,
                 fractal_resonator_effect_only: bool = False,
                 fractal_three_voice_synth_mix_only: bool = False,
                 fractal_global_mix_delay_only: bool = False,
                 standard_delay_range_only: bool = False,
                 standard_delay_stereo_wet_width_only: bool = False,
                 delay_tap_tempo_only: bool = False,
                 project_tap_tempo_only: bool = False,
                 rhythm_tap_delay_only: bool = False,
                  sweep_delay_only: bool = False,
                 fractal_surround_delay_only: bool = False,
                 fractal_megatap_global_mix_only: bool = False,
                 fractal_multitap_global_mix_only: bool = False,
                 fractal_multitap_capacity_only: bool = False,
                 fractal_phaser_global_mix_only: bool = False,
                 fractal_global_mix_additional_only: bool = False,
                 euclidean_delay_only: bool = False,
                 synth_texture_reverb_only: bool = False,
                  prime_drum_machine_only: bool = False,
                 studio_pan_delay_only: bool = False,
                  essex_vibe_only: bool = False,
                  fast_hard_gate_only: bool = False,
                  noise_gate_sidechain_only: bool = False,
                  gate_expander_only: bool = False,
                  adaptive_noise_reducer_only: bool = False,
                  fractal_plex_verb_only: bool = False,
                  project_shimmer_verb_only: bool = False,
                  celestial_reverb_only: bool = False,
                  xr1_wow_flutter_only: bool = False,
                  mice_distortion_only: bool = False,
                  treble_booster_only: bool = False,
                  reel_distorted_only: bool = False,
                  brit_viceroy_only: bool = False,
                  three_band_drive_only: bool = False,
                  greer_lightspeed_only: bool = False,
                  grunt_boost_only: bool = False,
                  twelve_string_doubler_only: bool = False,
                  cabinet_ir_filters_only: bool = False,
                  muff_fuzz_only: bool = False,
                  glooper_only: bool = False,
                   deluxe_looper_only: bool = False,
                  shuffling_looper_only: bool = False,
                  ladder_filter_only: bool = False,
                  stereo_harmonic_tremolo_only: bool = False,
                  ratchet_only: bool = False,
                  effect_switch_continuity_only: bool = False,
                  mbc_peak_maximize_scene_only: bool = False,
                  nam_model_worklet_only: bool = False,
                  session_recorder_only: bool = False,
                  multi_delay_echo_drive_only: bool = False,
                  nonlinear_reverb_only: bool = False,
                  heliosphere_delay_only: bool = False,
                   dynamic_bloom_only: bool = False,
                    crystal_echoes_only: bool = False,
                    crisscross_delay_only: bool = False,
                     tesselator_delay_only: bool = False,
                      acoustic_simulator_only: bool = False,
                      bass_attack_softener_only: bool = False,
                      pick_burst_only: bool = False,
                      porta_box424_only: bool = False,
                      prime_eleven_reverb_only: bool = False,
                      spring_reverb_only: bool = False,
                      hall_reverb_ducking_only: bool = False,
                      hall_reverb_mod_depth_only: bool = False,
                      room_reverb_tail_modes_only: bool = False,
                       reverse_reverb_only: bool = False,
                       barber_pole_phaser_only: bool = False,
                       poly_sustain_only: bool = False,
                     multiband_compressor_only: bool = False,
                     bass_rack_only: bool = False,
                 compressor_gain_reduction_only: bool = False,
                 pedal_compressor_sidechain_only: bool = False,
                 optical_compressor_sidechain_only: bool = False,
                 fet_compressor_sidechain_only: bool = False,
                  phrase_looper_only: bool = False,
                  feedbacker_only: bool = False,
                  stereo_crossover_only: bool = False,
                  convolution_ir_multichannel_only: bool = False,
                  convolution_ir_aiff_only: bool = False,
                  convolution_ir_opus_only: bool = False,
                  audio_driven_synth_only: bool = False,
                  mono_guitar_synth_arpeggiator_only: bool = False,
                  tone_master_tube_bias_tremolo_only: bool = False,
                  spectral_reverb_only: bool = False,
                  chamber_reverb_only: bool = False,
                  dattorro_reverb_only: bool = False,
                  plate_reverb_tone_only: bool = False,
                  global_input_stage_only: bool = False,
                  de_esser_voice_only: bool = False,
                  prime_vocal_guide_voice_only: bool = False) -> None:
    effect_switch_continuity_only = (
        effect_switch_continuity_only or mbc_peak_maximize_scene_only
    )
    compiler = emscripten_cpp()
    if compiler is None or not (WEB_BUILD_DIR / "tabletfx_wasm.js").is_file():
        raise SystemExit("Build the browser module first with `make web-build`")
    chrome = shutil.which("google-chrome")
    if chrome is None:
        raise SystemExit("Google Chrome is required for `make web-test`")
    native_renderer = ROOT / "build" / "native" / "tabletfx_offline"
    if not native_renderer.is_file():
        raise SystemExit("Build the native renderer first with `make test`")

    with tempfile.TemporaryDirectory(prefix="multifx-web-test-") as temp_name:
        temp_dir = Path(temp_name)
        input_path = temp_dir / "guitar-fixture.wav"
        reference_path = temp_dir / "native-reference.wav"
        delay_trails_dry_reference_path = temp_dir / "delay-trails-dry-reference.wav"
        stereo_crossover_reference_path = temp_dir / "stereo-crossover-reference.wav"
        stereo_tape_echo_input_path = temp_dir / "stereo-tape-echo-input.wav"
        stereo_tape_echo_reference_path = temp_dir / "stereo-tape-echo-reference.wav"
        plex_delay_input_select_input_path = temp_dir / "plex-delay-input-select-input.wav"
        plex_delay_input_select_reference_path = temp_dir / "plex-delay-input-select-reference.wav"
        tuner_path = temp_dir / "tuner-a4.wav"
        convolution_ir_path = temp_dir / "convolution-ir.wav"
        multichannel_convolution_ir_path = temp_dir / "convolution-ir-3ch.wav"
        aiff_convolution_ir_path = temp_dir / "convolution-ir-3ch.aif"
        aifc_convolution_ir_path = temp_dir / "convolution-ir-compressed.aifc"
        oversized_aiff_convolution_ir_path = temp_dir / "convolution-ir-oversized.aif"
        cabinet_ir_path = temp_dir / "cabinet-ir-pcm24.wav"
        long_convolution_ir_path = temp_dir / "convolution-ir-10s.wav"
        voice_fixture_info = None
        if de_esser_voice_only or prime_vocal_guide_voice_only:
            voice_fixture_setting = os.environ.get("MULTIFX_VOICE_FIXTURE", "").strip()
            if not voice_fixture_setting:
                raise SystemExit(
                    "Set VOICE_FIXTURE to a local mono PCM16 16 kHz MIR-1K clean-vocal WAV."
                )
            input_path = Path(voice_fixture_setting).expanduser().resolve()
            voice_fixture_info = inspect_prerecorded_voice_fixture(input_path)
            prerecorded_guitar_source = str(input_path)
            print("Verified local voice fixture: " + json.dumps(voice_fixture_info, sort_keys=True),
                  flush=True)
        else:
            prerecorded_guitar_source = (
                make_prerecorded_mono_guitar_note_test_audio(input_path)
                if fractal_diatonic_harmonizer_only else
                make_prerecorded_guitar_test_audio(
                    input_path, duration_seconds=(
                        4.2 if prime_drum_machine_only else
                        4.0 if dattorro_reverb_only else
                        3.0 if mono_guitar_synth_arpeggiator_only else 1.0
                    ),
                )
            )
        if (fractal_poly_pitch_only or fractal_global_mix_delay_only or
                standard_delay_range_only or delay_tap_tempo_only or
                project_tap_tempo_only or sweep_delay_only or
                fractal_custom_shifter_only or
                fractal_plex_detune_only or fractal_plex_time_lfo_only or
                fractal_chromatic_pitch_only or
                fractal_multitap_global_mix_only or fractal_multitap_capacity_only or
                fractal_phaser_global_mix_only or
                fractal_global_mix_additional_only) and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused pitch/Global Mix browser test requires the local prerecorded guitar DI fixture."
            )
        if standard_delay_stereo_wet_width_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Standard Delay wet width browser test requires the local prerecorded stereo Guitar-TECHS DI fixture."
            )
        if (prime_global_eq_only or prime_block_mix_only or
                prime_rig_width_only) and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Prime Global EQ / Block Mix / Rig Width browser test requires the local prerecorded guitar DI fixture."
            )
        if xr1_global_output_eq_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused XR1 Global Output EQ browser test requires the local prerecorded guitar DI fixture."
            )
        if (effect_switch_continuity_only or global_input_stage_only) and \
                prerecorded_guitar_source is None:
            raise SystemExit(
                "Effect-switch continuity and global input-stage browser tests require the local prerecorded stereo Guitar-TECHS DI fixture."
            )
        if nam_model_worklet_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Browser NAM Worklet test requires the local prerecorded stereo Guitar-TECHS DI fixture."
            )
        if session_recorder_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Session-recorder browser test requires the local prerecorded Guitar-TECHS DI fixture."
            )
        if session_recorder_only:
            fake_audio_info = verify_fake_audio_capture_wav(input_path)
            print(
                "Verified Chrome fake-microphone WAV: "
                + json.dumps(fake_audio_info, sort_keys=True),
                flush=True,
            )
        if multi_delay_echo_drive_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Multi-Delay Echo Drive browser test requires the local prerecorded Guitar-TECHS DI fixture."
            )
        if spring_reverb_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Spring Reverb browser test requires the local prerecorded guitar DI fixture."
            )
        if prime_drum_machine_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Drum Machine Count-In browser test requires at least 4.2 seconds of the local prerecorded guitar DI fixture."
            )
        if prime_bbd_delay_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Prime BBD Delay browser test requires the local prerecorded guitar DI fixture."
            )
        if feedbacker_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Feedbacker browser test requires the local prerecorded guitar DI fixture."
            )
        if stereo_crossover_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Stereo Crossover browser test requires the local prerecorded guitar DI fixture."
            )
        if twelve_string_doubler_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Twelve-String Doubler browser test requires the local prerecorded guitar DI fixture."
            )
        if grunt_boost_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Grunt Boost browser test requires the local prerecorded guitar DI fixture."
            )
        if three_band_drive_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Three-Band Drive browser test requires the local prerecorded stereo Guitar-TECHS DI fixture."
            )
        if brit_viceroy_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Brit Viceroy browser test requires the local prerecorded stereo Guitar-TECHS DI fixture."
            )
        if audio_driven_synth_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Audio-Driven Synth browser test requires the local prerecorded guitar DI fixture."
            )
        if mono_guitar_synth_arpeggiator_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Mono Guitar Synth arpeggiator Play test requires the local prerecorded guitar DI fixture."
            )
        if tone_master_tube_bias_tremolo_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Tone Bias Tremolo browser test requires the local prerecorded guitar DI fixture."
            )
        if spectral_reverb_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Spectral Reverb browser test requires the local prerecorded guitar DI fixture."
            )
        if chamber_reverb_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Chamber Reverb browser test requires the local prerecorded guitar DI fixture."
            )
        if dattorro_reverb_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Dattorro Reverb browser test requires the local prerecorded Guitar-TECHS DI fixture."
            )
        if phrase_looper_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Phrase Looper browser test requires the local prerecorded Guitar-TECHS DI fixture."
            )
        if shuffling_looper_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Shuffling Looper browser test requires the local prerecorded guitar DI fixture."
            )
        if poly_sustain_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Poly Sustain lifecycle test requires the local prerecorded guitar DI fixture."
            )
        if tone_tilt_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Tone Tilt browser test requires the local prerecorded guitar DI fixture."
            )
        if enhancer_adt_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused ADT Spread browser test requires the local prerecorded stereo Guitar-TECHS DI fixture."
            )
        if five_band_eq_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Five-band EQ bypass test requires the local prerecorded guitar DI fixture."
            )
        if rhythm_tap_delay_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Rhythm Tap Delay browser test requires the local prerecorded guitar DI fixture."
            )
        if pedal_compressor_sidechain_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Pedal Compressor sidechain browser test requires the local prerecorded stereo Guitar-TECHS DI fixture."
            )
        if optical_compressor_sidechain_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Optical Compressor sidechain browser test requires the local prerecorded stereo Guitar-TECHS DI fixture."
            )
        if fet_compressor_sidechain_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused FET Compressor sidechain browser test requires the local prerecorded stereo Guitar-TECHS DI fixture."
            )
        if stadium_tap_phaser_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Stadium TAP-to-Phaser browser test requires the local prerecorded stereo Guitar-TECHS DI fixture."
            )
        if stadium_tap_chorus_only and prerecorded_guitar_source is None:
            raise SystemExit(
                "Focused Stadium TAP-to-Chorus browser test requires the local prerecorded stereo Guitar-TECHS DI fixture."
            )
        if prerecorded_guitar_source is None:
            if (fractal_resonator_input_gain_only or fractal_resonator_effect_only
                    or fractal_three_voice_synth_mix_only
                    or fractal_diatonic_harmonizer_only
                    or fractal_custom_shifter_only
                    or rhythm_tap_delay_only
                     or fractal_plex_detune_only
                     or fractal_plex_time_lfo_only
                    or studio_pan_delay_only or essex_vibe_only
                    or fast_hard_gate_only
                    or noise_gate_sidechain_only
                    or pedal_compressor_sidechain_only
                    or optical_compressor_sidechain_only
                    or fet_compressor_sidechain_only
                    or gate_expander_only
                    or adaptive_noise_reducer_only
                     or fractal_plex_verb_only
                      or project_shimmer_verb_only
                      or celestial_reverb_only
                      or xr1_wow_flutter_only
                      or mice_distortion_only
                      or treble_booster_only
                      or reel_distorted_only
                      or brit_viceroy_only
                      or three_band_drive_only
                      or greer_lightspeed_only
                      or grunt_boost_only
                      or twelve_string_doubler_only
                      or audio_driven_synth_only
                      or tone_master_tube_bias_tremolo_only
                    or fractal_chromatic_pitch_only
                    or plate_reverb_tone_only
                      or spectral_reverb_only
                      or chamber_reverb_only
                      or dattorro_reverb_only
                     or cabinet_ir_filters_only
                     or muff_fuzz_only or glooper_only or ladder_filter_only
                            or stereo_harmonic_tremolo_only or ratchet_only
                            or effect_switch_continuity_only
                            or nam_model_worklet_only
                            or session_recorder_only
                        or nonlinear_reverb_only or heliosphere_delay_only
                          or dynamic_bloom_only or crystal_echoes_only
                           or crisscross_delay_only or tesselator_delay_only
                            or acoustic_simulator_only
                            or bass_attack_softener_only
                              or porta_box424_only
                               or prime_eleven_reverb_only
                               or hall_reverb_ducking_only
                               or hall_reverb_mod_depth_only
                               or room_reverb_tail_modes_only
                               or reverse_reverb_only
                               or barber_pole_phaser_only
                               or poly_sustain_only
                             or multiband_compressor_only or bass_rack_only or phrase_looper_only
                             or compressor_gain_reduction_only
                             or pedal_compressor_sidechain_only
                             or optical_compressor_sidechain_only
                             or fet_compressor_sidechain_only
                             or shuffling_looper_only
                             or feedbacker_only
                    or stereo_panner_only or formant_control_lfo_only
                    or headrush_drop_tune_only or headrush_phase_invert_only
                    or prime_block_mix_only
                    or stadium_dynamics_sidechain_only
                    or stadium_tap_phaser_only
                    or stadium_tap_chorus_only
                    or fender_stereo_flanger_phase_only
                    or fender_flanger_tap_division_only
                    or fender_phaser_90_tap_division_only
                    or fractal_chorus_tempo_only
                    or fractal_global_mix_flanger_only
                    or fractal_flanger_lfo_saw_only
                    or fractal_flanger_lfo_random_only
                    or fender_harmonic_tremolo_mode_only
                    or fractal_tzf_auto_only):
                raise SystemExit(
                    "Focused effect browser test requires the local prerecorded guitar DI fixture."
                )
            make_test_audio(input_path)
            print("Browser guitar input: generated deterministic fallback fixture")
        elif de_esser_voice_only:
            print("Browser voice input: existing local MIR-1K clean-vocal excerpt")
        elif prime_vocal_guide_voice_only:
            print("Prime Vocal Harmony voice input: existing local MIR-1K clean-vocal excerpt")
        else:
            print(f"Browser guitar input: local prerecorded DI {prerecorded_guitar_source}")
        if nonlinear_reverb_only:
            append_pcm_silence(input_path, 24000)
            print("Nonlinear Reverb tail check: appended 24,000 zero PCM frames (500 ms) after the 48,000-frame DI.")
        if heliosphere_delay_only:
            append_pcm_silence(input_path, 96000)
            print("Heliosphere Delay tail check: appended 96,000 zero PCM frames (2 s) after the 48,000-frame DI.")
        if dynamic_bloom_only:
            append_pcm_silence(input_path, 96000)
            print("Dynamic Bloom tail check: appended 96,000 zero PCM frames (2 s) after the 48,000-frame prerecorded DI.")
        if crystal_echoes_only:
            append_pcm_silence(input_path, 96000)
            print("Crystal Echoes tail check: appended 96,000 zero PCM frames (2 s) after the 48,000-frame prerecorded DI.")
        if crisscross_delay_only:
            append_pcm_silence(input_path, 96000)
            print("Crisscross Delay tail check: appended 96,000 zero PCM frames (2 s) after the 48,000-frame prerecorded DI.")
        if tesselator_delay_only:
            append_pcm_silence(input_path, 96000)
            print("Tesselator Delay capture check: appended 96,000 zero PCM frames (2 s) after the 48,000-frame prerecorded DI.")
        if reverse_reverb_only:
            append_pcm_silence(input_path, 96000)
            print("Reverse Reverb capture check: appended 96,000 zero PCM frames (2 s) after the 48,000-frame prerecorded DI.")
        if poly_sustain_only:
            append_pcm_silence(input_path, 96000)
            print("Poly Sustain lifecycle check: appended 96,000 zero PCM frames (2 s) after the 48,000-frame prerecorded DI.")
        make_tuner_test_audio(tuner_path)
        make_convolution_test_ir(convolution_ir_path)
        make_three_channel_convolution_test_ir(multichannel_convolution_ir_path)
        make_convolution_test_aiff(aiff_convolution_ir_path)
        make_convolution_test_aiff(aifc_convolution_ir_path, form_type=b"AIFC",
                                   channels=1, frame_count=1, samples=(16384,))
        make_convolution_test_aiff(oversized_aiff_convolution_ir_path,
                                   channels=1, frame_count=480001, samples=(16384,))
        make_cabinet_ir_test_wav(cabinet_ir_path)
        make_long_convolution_test_ir(long_convolution_ir_path)
        make_stereo_tape_echo_impulse(stereo_tape_echo_input_path)
        make_stereo_plex_delay_impulse(plex_delay_input_select_input_path)
        renderer_command = [
            str(native_renderer), "render", str(input_path), str(reference_path),
            "--gain-db", "2", "--output-gain-db", "-1",
            "--volume-position", "0.92", "--volume-min-db", "-96",
            "--volume-max-db", "0", "--volume-curve", "audio",
            "--limiter-ceiling-db", "-1", "--limiter-release-ms", "80",
            "--wah-position", "0.62", "--wah-min-hz", "350",
            "--wah-max-hz", "2200", "--wah-q", "4", "--wah-level-db", "0",
            "--touch-wah-sensitivity", "0.8", "--touch-wah-direction", "up",
            "--touch-wah-min-hz", "350", "--touch-wah-max-hz", "2200",
            "--touch-wah-q", "4", "--touch-wah-level-db", "0",
            "--touch-wah-attack-ms", "5", "--touch-wah-release-ms", "80",
            "--touch-wah-smoothing-ms", "5",
            "--overdrive-drive", "0.15", "--overdrive-level-db", "-3",
            "--overdrive-mix", "0.35",
            "--mid-overdrive-drive", "0.18", "--mid-overdrive-boost-db", "6",
            "--mid-overdrive-level-db", "-4", "--mid-overdrive-mix", "0.4",
            "--high-gain-drive", "0.75", "--high-gain-pre-low-cut-hz", "100",
            "--high-gain-pre-high-cut-hz", "9000", "--high-gain-post-tone-hz", "5200",
            "--high-gain-level-db", "-9", "--high-gain-mix", "1",
            "--round-fuzz", "0.55", "--round-fuzz-level-db", "-6",
            "--round-fuzz-mix", "0.85",
            "--tremolo-rate-hz", "4", "--tremolo-depth", "0.2",
            "--tremolo-waveform", "sine", "--tremolo-sync", "off",
            "--harmonic-tremolo-rate-hz", "4.25",
            "--harmonic-tremolo-depth", "0.8",
            "--harmonic-tremolo-crossover-hz", "950",
            "--harmonic-tremolo-waveform", "triangle",
            "--harmonic-tremolo-sync", "on",
            "--harmonic-tremolo-tempo-bpm", "96",
            "--harmonic-tremolo-beats-per-cycle", "0.5",
            "--harmonic-tremolo-stereo-alternation", "off",
            "--harmonic-tremolo-smoothing-ms", "25",
            "--auto-swell-delay", "--auto-swell-delay-time-ms", "350",
            "--auto-swell-delay-feedback", "0.25", "--auto-swell-delay-mix", "0.25",
            "--auto-swell-delay-time-mode", "milliseconds",
            "--auto-swell-delay-tap-division", "quarter",
            "--auto-swell-delay-tempo-bpm", "120",
            "--auto-swell-delay-swell-ms", "300",
            "--auto-swell-delay-mod", "0.15", "--auto-swell-delay-tone", "0.7",
            "--auto-swell-delay-sense-db", "-36", "--auto-swell-delay-taper", "normal",
            "--auto-swell-delay-dry", "off", "--auto-swell-delay-spillover", "off",
            "--chorus-rate-hz", "0.8", "--chorus-delay-ms", "15",
            "--chorus-depth-ms", "7", "--chorus-mix", "0.2",
            "--flanger-rate-hz", "0.25", "--flanger-delay-ms", "2",
            "--flanger-depth-ms", "1", "--flanger-feedback", "0.35",
             "--flanger-feedback-polarity", "negative", "--flanger-mix", "0.2",
             "--flanger-right-phase-degrees", "180",
            "--phaser-rate-hz", "0.5", "--phaser-min-hz", "250",
            "--phaser-max-hz", "1600", "--phaser-feedback", "0.15",
            "--phaser-stages", "6", "--phaser-mix", "0.2",
            "--vibrato-rate-hz", "5", "--vibrato-depth-ms", "0.35",
            "--vibrato-mix", "0.35",
            "--gate-threshold-db", "-60", "--gate-attenuation-db", "-72",
            "--gate-hysteresis-db", "3", "--gate-attack-ms", "2",
            "--gate-hold-ms", "20", "--gate-release-ms", "80",
            "--boost-db", "3",
            "--compressor-threshold-db", "-18", "--compressor-ratio", "3",
            "--compressor-knee-db", "6", "--compressor-attack-ms", "8",
            "--compressor-release-ms", "100", "--compressor-makeup-db", "0",
            "--high-pass-hz", "80", "--low-pass-hz", "12000",
            "--pedal-compressor-sensitivity", "0.45",
            "--pedal-compressor-sustain", "0.45",
            "--pedal-compressor-attack", "0.25",
            "--pedal-compressor-level-db", "0",
            "--drive", "3",
            "--eq-band1-frequency-hz", "120", "--eq-band1-gain-db", "2",
            "--eq-band1-q", "0.707",
            "--eq-band2-frequency-hz", "800", "--eq-band2-gain-db", "-1.5",
            "--eq-band2-q", "0.707",
            "--eq-band3-frequency-hz", "5000", "--eq-band3-gain-db", "1",
            "--eq-band3-q", "0.707",
            "--delay-feedback", "0.25", "--delay-mix", "0.2", "--delay-tape",
            "--delay-tape-saturation", "0.45",
            "--delay-tape-wow-depth-ms", "0.35", "--delay-tape-wow-rate-hz", "0.3",
            "--delay-tape-flutter-depth-ms", "0.08", "--delay-tape-flutter-rate-hz", "6",
            "--delay-tape-heads", "--delay-head-spacing-ms", "180",
            "--delay-heads", "all",
            "--pitch-semitones", "5",
            "--optical-compressor",
            "--optical-compressor-threshold-db", "-24",
            "--optical-compressor-ratio", "3",
            "--optical-compressor-knee-db", "6",
            "--optical-compressor-attack-ms", "10",
            "--optical-compressor-release-ms", "80",
            "--optical-compressor-program-release-ms", "600",
            "--optical-compressor-rms-window-ms", "10",
            "--optical-compressor-makeup-db", "0",
            "--fet-compressor",
            "--fet-compressor-threshold-db", "-30",
            "--fet-compressor-ratio", "5",
            "--fet-compressor-knee-db", "2",
            "--fet-compressor-attack-ms", "0.1",
            "--fet-compressor-release-ms", "50",
            "--fet-compressor-makeup-db", "0",
            "--guitar-graphic-eq", "--guitar-eq-layout", "ten",
            "--guitar-eq-q-mode", "variable", "--guitar-eq-master-q", "1.5",
            "--guitar-eq-band1-gain-db", "1.5",
            "--guitar-eq-band2-gain-db", "-1",
            "--guitar-eq-band3-gain-db", "0",
            "--guitar-eq-band4-gain-db", "1",
            "--guitar-eq-band5-gain-db", "0.5",
            "--guitar-eq-band6-gain-db", "-0.5",
            "--guitar-eq-band7-gain-db", "1",
            "--guitar-eq-band8-gain-db", "-1.5",
            "--guitar-eq-band9-gain-db", "0.75",
            "--guitar-eq-band10-gain-db", "-0.5",
            "--bass-graphic-eq", "--bass-eq-layout", "seven",
            "--bass-eq-band1-gain-db", "-1",
            "--bass-eq-band2-gain-db", "0.5",
            "--bass-eq-band3-gain-db", "2",
            "--bass-eq-band4-gain-db", "-2",
            "--bass-eq-band5-gain-db", "0.5",
            "--bass-eq-band6-gain-db", "1",
            "--bass-eq-band7-gain-db", "-0.5",
            "--shelf-tilt-eq", "--shelf-tilt-mode", "tilt",
            "--shelf-tilt-frequency-hz", "1200", "--shelf-tilt-gain-db", "2",
            "--room-reverb", "--room-size", "small", "--room-decay-s", "0.8",
            "--room-pre-delay-ms", "10", "--room-damping-hz", "6000",
            "--room-mix", "0.2", "--room-level-db", "0",
            "--hall-reverb", "--hall-decay-s", "3.2",
            "--hall-pre-delay-ms", "32", "--hall-damping-hz", "9000",
            "--hall-low-cut-hz", "100", "--hall-mix", "0.25",
            "--hall-level-db", "0",
            "--plate-reverb", "--plate-decay-s", "1.8",
            "--plate-pre-delay-ms", "0", "--plate-damping-hz", "7500",
            "--plate-diffusion", "0.82", "--plate-balance", "0.5",
            "--plate-mix", "0.2", "--plate-level-db", "0",
            "--spring-reverb", "--spring-decay-s", "2.4",
            "--spring-pre-delay-ms", "0", "--spring-damping-hz", "8000",
            "--spring-dwell", "0.35", "--spring-mix", "0.2",
            "--spring-level-db", "0",
             "--auto-swell", "--auto-swell-threshold-db", "-90",
             "--auto-swell-attack-ms", "100", "--auto-swell-release-ms", "150",
             "--auto-swell-hysteresis-db", "6", "--auto-swell-taper", "linear",
             "--auto-swell-volume", "0.9",
            "--rotary-speaker",
            "--rotary-rate-hz", "6", "--rotary-tempo-sync", "off",
            "--rotary-tempo-bpm", "120", "--rotary-beats-per-rotation", "1",
            "--rotary-speed", "slow", "--rotary-slow-speed-multiplier", "0.12",
            "--rotary-drive", "0.15", "--rotary-hi-depth", "0.75",
            "--rotary-high-level", "1", "--rotary-low-depth", "0.55",
            "--rotary-rotor-length", "0.5", "--rotary-low-rate-multi", "0.72",
            "--rotary-low-time-constant-ms", "800", "--rotary-hi-time-constant-ms", "450",
             "--rotary-low-mic-spacing", "0.4", "--rotary-high-mic-spacing", "0.75",
             "--rotary-mic-distance", "0.25",
            "--rotary-stereo-spread", "1", "--rotary-mix", "1", "--rotary-level", "1",
            "--rotary-balance", "0", "--rotary-input-select", "stereo",
            "--ring-mod", "--ring-mod-frequency-hz", "713",
            "--ring-mod-multiplier", "1.75", "--ring-mod-high-cut-hz", "9000",
            "--ring-mod-mix", "0.83",
             "--rhythmic-slicer", "--rhythmic-slicer-tempo-sync", "on",
             "--rhythmic-slicer-tempo-bpm", "120",
             "--rhythmic-slicer-division", "sixteenth",
             "--rhythmic-slicer-rate-hz", "8", "--rhythmic-slicer-depth", "0.4",
             "--rhythmic-slicer-shape", "0.15",
             "--rhythmic-slicer-attack-ms", "0.5",
             "--rhythmic-slicer-release-ms", "1",
             "--rhythmic-slicer-phase", "0",
             "--rhythmic-slicer-steps", "1,0.25,1,0.25,1,0.25,1,0.25,1,0.25,1,0.25,1,0.25,1,0.25",
              "--step-filter", "--step-filter-mode", "lowpass",
              "--step-filter-tempo-sync", "on", "--step-filter-tempo-bpm", "120",
              "--step-filter-division", "sixteenth", "--step-filter-rate-hz", "8",
              "--step-filter-min-cutoff-hz", "120", "--step-filter-max-cutoff-hz", "6000",
              "--step-filter-resonance-q", "0.707", "--step-filter-depth", "0.65",
              "--step-filter-shape", "0.4", "--step-filter-smoothing-ms", "3",
              "--step-filter-mix", "0.7", "--step-filter-phase", "0",
              "--step-filter-steps", "0,0.75,0.2,0.9,0.35,0.6,0.1,1,0.25,0.8,0.15,0.95,0.4,0.7,0.05,0.85",
              "--notch-filter", "--notch-filter-frequency-hz", "713",
              "--notch-filter-q", "6", "--notch-filter-mix", "0.72",
              "--reverse-delay", "--reverse-delay-time-ms", "350",
              "--reverse-delay-feedback", "0.25", "--reverse-delay-mix", "0.35",
              "--reverse-delay-crossfade-ms", "10",
               "--reverse-delay-time-mode", "milliseconds",
               "--reverse-delay-tempo-bpm", "120",
               "--reverse-delay-division", "quarter",
               "--reverse-delay-low-cut-hz", "0",
               "--reverse-delay-high-cut-hz", "0",
               "--reverse-delay-forward-level", "0",
               "--reverse-delay-spillover", "off",
               "--ducking-delay", "--ducking-delay-time-ms", "350",
               "--ducking-delay-feedback", "0.25", "--ducking-delay-mix", "0.25",
               "--ducking-delay-threshold-db", "-30",
               "--ducking-delay-attenuation-db", "12",
               "--ducking-delay-release-ms", "250",
               "--modulated-delay", "--modulated-delay-time-ms", "350",
               "--modulated-delay-feedback", "0.25", "--modulated-delay-mix", "0.25",
               "--modulated-delay-rate-hz", "0.8", "--modulated-delay-depth-ms", "2",
               "--modulated-delay-waveform", "sine",
               "--modulated-delay-spread-degrees", "180",
               "--modulated-delay-trigger-threshold-db", "-24",
               "--filtered-delay", "--filtered-delay-time-ms", "350",
               "--filtered-delay-feedback", "0.25", "--filtered-delay-mix", "0.25",
               "--filtered-delay-low-cut-hz", "120",
               "--filtered-delay-high-cut-hz", "6000",
              "--resonant-delay", "--resonant-delay-time-ms", "350",
              "--resonant-delay-feedback", "0.35", "--resonant-delay-mix", "0.25",
              "--resonant-delay-center-hz", "800", "--resonant-delay-q", "2",
               "--harmonic-tremolo-rate-hz", "4.25",
               "--harmonic-tremolo-depth", "0.8",
               "--harmonic-tremolo-crossover-hz", "950",
               "--harmonic-tremolo-waveform", "triangle",
               "--harmonic-tremolo-sync", "on",
               "--harmonic-tremolo-tempo-bpm", "96",
               "--harmonic-tremolo-beats-per-cycle", "0.5",
               "--harmonic-tremolo-stereo-alternation", "off",
               "--harmonic-tremolo-smoothing-ms", "25",
                "--auto-swell-delay", "--auto-swell-delay-time-ms", "350",
                "--auto-swell-delay-feedback", "0.25", "--auto-swell-delay-mix", "0.25",
                "--auto-swell-delay-time-mode", "milliseconds",
                "--auto-swell-delay-tap-division", "quarter",
                "--auto-swell-delay-tempo-bpm", "120",
                "--auto-swell-delay-swell-ms", "300",
                "--auto-swell-delay-mod", "0.15", "--auto-swell-delay-tone", "0.7",
                "--auto-swell-delay-sense-db", "-36", "--auto-swell-delay-taper", "normal",
                "--auto-swell-delay-dry", "off", "--auto-swell-delay-spillover", "off",
               "--sweep-delay", "--sweep-delay-time-ms", "350",
               "--sweep-delay-feedback", "0.25", "--sweep-delay-mix", "0.25",
               "--sweep-delay-start-hz", "250", "--sweep-delay-stop-hz", "6000",
               "--sweep-delay-resonance-q", "1.2", "--sweep-delay-rate-hz", "0.5",
               "--sweep-delay-waveform", "sine", "--sweep-delay-phase-degrees", "90",
                "--formant-filter", "--formant-filter-vowel-position", "1.5",
                "--formant-filter-q", "6", "--formant-filter-mix", "0.72",
                "--formant-filter-level-db", "-2",
                "--formant-filter-start-vowel-index", "0",
                "--formant-filter-middle-vowel-index", "2",
                "--formant-filter-end-vowel-index", "4",
                "--formant-filter-control-percent", "65",
                 "--formant-filter-control-lfo",
                 "--formant-filter-control-lfo-waveform-index", "1",
                 "--formant-filter-control-lfo-rate-hz", "1",
                 "--formant-filter-control-lfo-min-percent", "0",
                 "--formant-filter-control-lfo-max-percent", "100",
                "--formant-filter-balance-percent", "25",
                "--harmonic-resonator", "--harmonic-resonator-root-frequency-hz", "220",
                "--harmonic-resonator-decay-seconds", "0.8",
                "--harmonic-resonator-brightness", "0.7",
                "--harmonic-resonator-mix", "0.65",
                 "--multiband-compressor", "--multiband-low-mid-hz", "500",
                 "--multiband-mid-high-hz", "4000", "--multiband-slope", "db12",
                 "--multiband-low-threshold-db", "-30", "--multiband-low-ratio", "4",
                 "--multiband-low-knee-db", "0", "--multiband-low-attack-ms", "1",
                 "--multiband-low-release-ms", "30", "--multiband-low-level-db", "6",
                 "--multiband-low-detector", "peak", "--multiband-low-mute", "off",
                 "--multiband-mid-threshold-db", "-24", "--multiband-mid-ratio", "2",
                 "--multiband-mid-knee-db", "6", "--multiband-mid-attack-ms", "10",
                 "--multiband-mid-release-ms", "100", "--multiband-mid-level-db", "0",
                 "--multiband-mid-detector", "rms", "--multiband-mid-mute", "off",
                 "--multiband-high-threshold-db", "-18", "--multiband-high-ratio", "3",
                 "--multiband-high-knee-db", "3", "--multiband-high-attack-ms", "5",
                 "--multiband-high-release-ms", "250", "--multiband-high-level-db", "-2",
                 "--multiband-high-detector", "rms", "--multiband-high-mute", "off",
                 "--bit-crusher", "--bit-crusher-bit-depth", "8",
                 "--bit-crusher-sample-rate-divisor", "4", "--bit-crusher-mix", "0.65",
            "--dimension-chorus", "--dimension-chorus-version", "C",
            "--dimension-chorus-mode", "1", "--dimension-chorus-mix", "0.5",
            "--dimension-chorus-level-db", "0",
             "--triple-double-chorus", "--triple-double-chorus-preset-switch", "off",
             "--triple-double-chorus-manual-switch", "off",
             "--triple-double-chorus-rate-hz", "0.8",
             "--triple-double-chorus-left-depth-ms", "7",
             "--triple-double-chorus-center-depth-ms", "5",
             "--triple-double-chorus-right-depth-ms", "8",
             "--triple-double-chorus-feedback", "0.1",
             "--triple-double-chorus-sparkle", "0.2",
             "--triple-double-chorus-stereo-switch", "on",
             "--four-band-resonator-mode", "chord",
             "--four-band-resonator-chord", "dominant7",
             "--four-band-resonator-master-frequency", "1.1",
             "--four-band-resonator-frequencies-hz", "220,330,440,660",
             "--four-band-resonator-frequency-hz", "220",
             "--four-band-resonator-feedback", "0.65,0.55,0.45,0.35",
             "--four-band-resonator-q", "2,2.5,3,3.5",
             "--four-band-resonator-levels", "0.8,0.7,0.6,0.5",
             "--four-band-resonator-pans", "-0.75,-0.25,0.25,0.75",
             "--four-band-resonator-filter-locations", "pre,post,pre,post",
             "--four-band-resonator-input-mode", "mono",
             "--four-band-resonator-master-level", "0.9",
             "--four-band-resonator-master-pan", "-0.25",
             "--four-band-resonator-master-feedback", "0.75",
             "--four-band-resonator-master-q", "1.2",
             "--four-band-resonator-mix", "0.65",
             "--diatonic-harmonizer-mix", "0.7",
             "--diatonic-harmonizer-interval", "2",
             "--diatonic-harmonizer-key", "7",
             "--diatonic-harmonizer-scale", "major",
             "--diatonic-harmonizer-tone-hz", "8000",
             "--diatonic-harmonizer-delay-ms", "120",
             "--diatonic-harmonizer-feedback", "0.2",
             "--diatonic-harmonizer-tap-division", "free",
             "--diatonic-harmonizer-tempo-bpm", "120",
              "--pitch-arpeggiator", "--pitch-arpeggiator-run", "on",
              "--pitch-arpeggiator-trigger-threshold-dbfs", "-90",
              "--pitch-arpeggiator-mix", "0.7",
              "--pitch-arpeggiator-steps", "4",
              "--pitch-arpeggiator-division", "free",
              "--pitch-arpeggiator-step-ms", "250",
              "--pitch-arpeggiator-shifts", "0,2,4,7,0,0,0,0,0,0,0,0,0,0,0,0",
              "--mono-guitar-synth", "--mono-guitar-synth-waveform", "sawtooth",
              "--mono-guitar-synth-mix", "0.35", "--mono-guitar-synth-level", "0.5",
              "--mono-guitar-synth-gate-threshold-db", "-54",
              "--mono-guitar-synth-attack-ms", "8", "--mono-guitar-synth-release-ms", "180",
              "--mono-guitar-synth-portamento-ms", "8",
             "--grain-delay-time-ms", "350",
             "--grain-delay-feedback", "0.25", "--grain-delay-mix", "0.35",
             "--grain-delay-grain-size-ms", "80", "--grain-delay-overlap", "2",
             "--grain-delay-pitch-semitones", "7", "--grain-delay-spray-ms", "35",
             "--pitch-feedback-delay", "--pitch-feedback-delay-time-ms", "350",
             "--pitch-feedback-delay-feedback", "0.35",
             "--pitch-feedback-delay-mix", "0.25",
             "--pitch-feedback-delay-pitch-semitones", "7",
             "--feedback-generator", "--feedback-generator-type", "unison",
             "--feedback-generator-gain", "0.35",
             "--feedback-generator-attack-ms", "15",
             "--feedback-generator-release-ms", "600",
             "--feedback-generator-dry-kill", "off",
             "--feedback-generator-dry-level", "1",
             "--feedback-generator-silence-threshold-db", "-48",
             "--feedbacker", "--feedbacker-type", "unison",
             "--feedbacker-gain", "0.18", "--feedbacker-attack-ms", "35",
             "--feedbacker-release-ms", "750", "--feedbacker-dry-kill", "off",
             "--feedbacker-dry-level", "0.85",
             "--feedbacker-silence-threshold-db", "-54",
             "--feedbacker-onset-threshold-db", "-32",
             "--feedbacker-offset-threshold-db", "12",
             "--feedbacker-trails", "off",
              "--shimmer-reverb", "--shimmer-reverb-decay-seconds", "3.4",
              "--shimmer-reverb-damping-hz", "7200",
              "--shimmer-reverb-diffusion", "0.72",
              "--shimmer-reverb-feedback", "0.35",
              "--shimmer-reverb-high-pass-hz", "120",
              "--shimmer-reverb-pitch-semitones", "7",
              "--shimmer-reverb-intensity", "0.65",
              "--shimmer-reverb-mix", "0.3",
              "--shimmer-reverb-level-db", "-3",
              "--convolution-ir", str(convolution_ir_path),
              "--convolution-reverb-mix", "0.35",
              "--convolution-reverb-level-db", "-3",
               "--convolution-reverb-high-pass-hz", "96.25",
               "--convolution-reverb-low-pass-hz", "8650",
              "--five-band-eq-band1-frequency-hz", "100",
              "--five-band-eq-band1-gain-db", "1.5",
              "--five-band-eq-band1-q", "0.7",
              "--five-band-eq-band1-shape", "1",
              "--five-band-eq-band1-slope-db-per-octave", "12",
              "--five-band-eq-band2-frequency-hz", "350",
              "--five-band-eq-band2-gain-db", "-0.5",
              "--five-band-eq-band2-q", "1",
              "--five-band-eq-band3-frequency-hz", "1000",
              "--five-band-eq-band3-gain-db", "1",
              "--five-band-eq-band3-q", "0.7",
              "--five-band-eq-band4-frequency-hz", "3500",
              "--five-band-eq-band4-gain-db", "-0.5",
              "--five-band-eq-band4-q", "0.8",
              "--five-band-eq-band5-frequency-hz", "8000",
              "--five-band-eq-band5-gain-db", "0.5",
              "--five-band-eq-band5-q", "0.7",
              "--five-band-eq-band5-shape", "4",
              "--five-band-eq-band5-slope-db-per-octave", "24",
              "--stereo-crossover-frequency-hz", "500",
              "--stereo-crossover-frequency-multiplier", "x1",
              "--stereo-crossover-low-level-left-db", "0",
              "--stereo-crossover-low-level-right-db", "0",
              "--stereo-crossover-high-level-left-db", "0",
              "--stereo-crossover-high-level-right-db", "0",
              "--stereo-crossover-low-pan-left", "-1",
              "--stereo-crossover-high-pan-left", "-1",
              "--stereo-crossover-low-pan-right", "1",
              "--stereo-crossover-high-pan-right", "1",
              "--stereo-crossover-level-db", "0",
              "--stereo-crossover-balance", "0",
              "--double-take", "--double-take-doubles", "3",
              "--double-take-slop", "0.65", "--double-take-sensitivity", "0.55",
              "--double-take-dry-level", "0.75", "--double-take-wet-level", "0.45",
              "--double-take-source", "mono",
              "--eq5-graphic",
              "--eq5-band-1-db", "2", "--eq5-band-2-db", "-3",
              "--eq5-band-3-db", "6", "--eq5-band-4-db", "-3",
              "--eq5-band-5-db", "2", "--eq5-overall-gain-db", "0",
              "--optical-tremolo",
              "--optical-tremolo-variant", "optical-2",
              "--optical-tremolo-rate-hz", "5.2",
              "--optical-tremolo-depth", "0.65",
              "--optical-tremolo-lfo", "saw-down",
              "--optical-tremolo-tempo-sync", "off",
              "--optical-tremolo-tempo-bpm", "120",
              "--optical-tremolo-beats-per-cycle", "1",
              "--optical-tremolo-duty-percent", "35",
              "--optical-tremolo-shape-percent", "58",
              "--optical-tremolo-phase-degrees", "18",
              "--optical-tremolo-start-phase-degrees", "10",
              "--optical-tremolo-trigger", "off",
              "--optical-tremolo-trigger-threshold-dbfs", "-36",
              "--optical-tremolo-ducking-percent", "25",
              "--optical-tremolo-mix", "0.75",
              "--optical-tremolo-level-db", "-1",
              "--optical-tremolo-balance-percent", "0",
              "--fractal-bias-trem",
              "--fractal-bias-trem-rate-hz", "3.7",
              "--fractal-bias-trem-depth", "0.75",
              "--fractal-bias-trem-waveform", "triangle",
              "--fractal-bias-trem-tempo-sync", "off",
              "--fractal-bias-trem-tempo-bpm", "120",
              "--fractal-bias-trem-beats-per-cycle", "1",
              "--fractal-bias-trem-trigger-sync", "off",
              "--fractal-bias-trem-trigger-threshold-db", "-36",
              "--fractal-bias-trem-ducking", "0",
              "--fractal-bias-trem-bias-drive", "0.7",
              "--fractal-bias-trem-mix", "1",
              "--fractal-bias-trem-level-db", "0",
              "--fractal-bias-trem-balance", "0",
              "--fractal-bias-trem-bypass", "off",
              "--vibratone",
             "--fractal-diatonic-harmonizer",
        ]
        if sweep_delay_only:
            renderer_command = [
                str(native_renderer), "render", str(input_path), str(reference_path),
                "--sweep-delay", "--sweep-delay-time-ms", "350",
                "--sweep-delay-feedback", "0.25", "--sweep-delay-mix", "0.25",
                "--sweep-delay-start-hz", "250", "--sweep-delay-stop-hz", "6000",
                "--sweep-delay-resonance-q", "1.2", "--sweep-delay-rate-hz", "0.5",
                "--sweep-delay-waveform", "sine", "--sweep-delay-phase-degrees", "90",
            ]
        run(renderer_command, cwd=ROOT)
        if stadium_delay_trails_only:
            run([
                str(native_renderer), "render", str(input_path),
                str(delay_trails_dry_reference_path),
                "--gain-db", "2", "--output-gain-db", "-1",
                "--volume-position", "0.92", "--volume-min-db", "-96",
                "--volume-max-db", "0", "--volume-curve", "audio",
                "--gate-threshold-db", "-60", "--gate-attenuation-db", "-72",
                "--gate-hysteresis-db", "3", "--gate-attack-ms", "2",
                "--gate-hold-ms", "20", "--gate-release-ms", "80",
                "--limiter-ceiling-db", "-1", "--limiter-release-ms", "80",
            ], cwd=ROOT)
        stereo_crossover_command = [
            str(native_renderer), "render", str(input_path),
            str(stereo_crossover_reference_path),
            # The browser capture turns off every effect checkbox except the
            # crossover, including Input Trim, Output Level, and Peak Limiter.
            "--stereo-crossover-frequency-hz", "500",
            "--stereo-crossover-frequency-multiplier", "x1",
            "--stereo-crossover-low-level-left-db", "-60",
            "--stereo-crossover-low-level-right-db", "-60",
            "--stereo-crossover-high-level-left-db", "0",
            "--stereo-crossover-high-level-right-db", "0",
            "--stereo-crossover-low-pan-left", "-1",
            "--stereo-crossover-high-pan-left", "-1",
            "--stereo-crossover-low-pan-right", "1",
            "--stereo-crossover-high-pan-right", "1",
            "--stereo-crossover-level-db", "0",
            "--stereo-crossover-balance", "0",
        ]
        run(stereo_crossover_command, cwd=ROOT)
        stereo_tape_echo_command = [
            str(native_renderer), "render", str(stereo_tape_echo_input_path),
            str(stereo_tape_echo_reference_path),
            "--tape-echo-time-left-ms", "10",
            "--tape-echo-time-right-ms", "20",
            "--tape-echo-feedback", "0", "--tape-echo-mix", "1",
            "--tape-echo-record-level", "0", "--tape-echo-bias", "0",
            "--tape-echo-noise", "0", "--tape-echo-wow-flutter", "0",
        ]
        run(stereo_tape_echo_command, cwd=ROOT)
        plex_delay_input_select_command = [
            str(native_renderer), "render", str(plex_delay_input_select_input_path),
            str(plex_delay_input_select_reference_path),
            "--plex-delay", "--plex-delay-lines", "1",
            "--plex-delay-input-select", "right", "--plex-delay-mix", "1",
        ]
        run(plex_delay_input_select_command, cwd=ROOT)
        LocalWebHandler.test_files = {
            "/__test_input.wav": input_path,
            "/__test_expected.wav": reference_path,
            "/__test_stereo_crossover_expected.wav": stereo_crossover_reference_path,
            "/__test_stereo_tape_echo_input.wav": stereo_tape_echo_input_path,
            "/__test_stereo_tape_echo_expected.wav": stereo_tape_echo_reference_path,
            "/__test_plex_delay_input_select_input.wav": plex_delay_input_select_input_path,
            "/__test_plex_delay_input_select_expected.wav": plex_delay_input_select_reference_path,
            "/__test_tuner.wav": tuner_path,
            "/__test_convolution_ir.wav": convolution_ir_path,
            "/__test_convolution_ir_3ch.wav": multichannel_convolution_ir_path,
            "/__test_convolution_ir_3ch.aif": aiff_convolution_ir_path,
            "/__test_convolution_ir_aifc.aifc": aifc_convolution_ir_path,
            "/__test_convolution_ir_oversized.aif": oversized_aiff_convolution_ir_path,
            "/__test_cabinet_ir.wav": cabinet_ir_path,
            "/__test_convolution_ir_10s.wav": long_convolution_ir_path,
        }
        if convolution_ir_opus_only:
            opus_fixture_dir = ROOT / "testdata" / "convolution_ir_opus"
            opus_fixtures = {
                "/__test_convolution_ir_opus_mono.opus": opus_fixture_dir / "mono-pulse.opus",
                "/__test_convolution_ir_opus_6ch.opus": opus_fixture_dir / "six-channel.opus",
                "/__test_convolution_ir_opus_8ch.opus": opus_fixture_dir / "eight-channel.opus",
                "/__test_convolution_ir_opus_over_limit.opus": opus_fixture_dir / "over-10-seconds.opus",
            }
            missing_opus_fixtures = [str(path) for path in opus_fixtures.values()
                                     if not path.is_file()]
            if missing_opus_fixtures:
                raise SystemExit(
                    "Missing Ogg Opus test fixtures; run `make generate-convolution-ir-opus-fixtures`: "
                    + ", ".join(missing_opus_fixtures)
                )
            LocalWebHandler.test_files.update(opus_fixtures)
        if stadium_delay_trails_only:
            LocalWebHandler.test_files["/__test_delay_trails_dry.wav"] = delay_trails_dry_reference_path
        server = ThreadingHTTPServer(("127.0.0.1", 0), LocalWebHandler)
        server.daemon_threads = True
        server_thread = threading.Thread(target=server.serve_forever, daemon=True)
        server_thread.start()
        user_data = temp_dir / "chrome-profile"
        base_url = f"http://127.0.0.1:{server.server_port}"
        for route in ("/web/audio-worklet.js", "/build/web/tabletfx_wasm.js"):
            with urllib.request.urlopen(base_url + route, timeout=5) as response:
                print(f"Served {route}: HTTP {response.status}, {response.headers.get('Content-Type')}")
        with urllib.request.urlopen(base_url + "/web/worklet-smoke.js", timeout=5) as response:
            print(f"Served /web/worklet-smoke.js: HTTP {response.status}, {response.headers.get('Content-Type')}")
        LocalWebHandler.request_paths = []
        if fractal_plex_verb_only:
            url = base_url + "/web/index.html?selftest=fractal-plex-verb"
        elif enhancer_adt_only:
            url = base_url + "/web/index.html?selftest=enhancer-adt"
            if enhancer_adt_switch:
                url += "&switchOnly=1"
        elif tone_tilt_only:
            url = base_url + "/web/index.html?selftest=tone-tilt"
            if tone_tilt_switch:
                url += "&switchOnly=1"
        elif five_band_eq_only:
            url = base_url + "/web/index.html?selftest=five-band-eq"
        elif guitar_graphic_eq_only:
            url = base_url + "/web/index.html?selftest=guitar-graphic-eq"
        elif project_shimmer_verb_only:
            url = base_url + "/web/index.html?selftest=project-shimmer-verb"
        elif celestial_reverb_only:
            url = base_url + "/web/index.html?selftest=celestial-reverb"
        elif xr1_wow_flutter_only:
            url = base_url + "/web/index.html?selftest=xr1-wow-flutter"
        elif mice_distortion_only:
            url = base_url + "/web/index.html?selftest=mice-distortion"
        elif treble_booster_only:
            url = base_url + "/web/index.html?selftest=treble-booster"
        elif reel_distorted_only:
            url = base_url + "/web/index.html?selftest=reel-distorted"
        elif brit_viceroy_only:
            url = base_url + "/web/index.html?selftest=brit-viceroy"
        elif three_band_drive_only:
            cabinet_ir_only = os.environ.get(
                "TABLETFX_THREE_BAND_DRIVE_CABINET_IR_ONLY",
            ) == "1"
            mode = "three-band-drive-cabinet-ir" if cabinet_ir_only else "three-band-drive"
            url = base_url + f"/web/index.html?selftest={mode}"
        elif greer_lightspeed_only:
            url = base_url + "/web/index.html?selftest=greer-lightspeed"
        elif grunt_boost_only:
            url = base_url + "/web/index.html?selftest=grunt-boost"
        elif twelve_string_doubler_only:
            url = base_url + "/web/index.html?selftest=twelve-string-doubler"
        elif convolution_ir_multichannel_only:
            url = base_url + "/web/index.html?selftest=convolution-ir-multichannel"
        elif convolution_ir_aiff_only:
            url = base_url + "/web/index.html?selftest=convolution-ir-aiff"
        elif convolution_ir_opus_only:
            url = base_url + "/web/index.html?selftest=convolution-ir-opus"
        elif mono_guitar_synth_arpeggiator_only:
            url = base_url + "/web/index.html?selftest=audio-driven-synth"
        elif de_esser_voice_only:
            url = base_url + "/web/index.html?selftest=de-esser-voice"
        elif prime_vocal_guide_voice_only:
            url = base_url + "/web/index.html?selftest=prime-vocal-guide-voice"
        elif audio_driven_synth_only:
            url = base_url + "/web/index.html?selftest=audio-driven-synth"
        elif tone_master_tube_bias_tremolo_only:
            url = base_url + "/web/index.html?selftest=tone-master-tube-bias-tremolo"
        elif spectral_reverb_only:
            url = base_url + "/web/index.html?selftest=spectral-reverb"
        elif chamber_reverb_only:
            url = base_url + "/web/index.html?selftest=chamber-reverb"
        elif dattorro_reverb_only:
            url = base_url + "/web/index.html?selftest=dattorro-reverb"
        elif ladder_filter_only:
            url = base_url + "/web/index.html?selftest=ladder-filter"
        elif stereo_harmonic_tremolo_only:
            url = base_url + "/web/index.html?selftest=stereo-harmonic-tremolo"
        elif ratchet_only:
            url = base_url + "/web/index.html?selftest=ratchet"
        elif nam_model_worklet_only:
            url = base_url + "/web/index.html?selftest=effect-switch-continuity&namModelWorkletOnly=1"
        elif effect_switch_continuity_only:
            url = base_url + "/web/index.html?selftest=effect-switch-continuity"
            if mbc_peak_maximize_scene_only:
                url += "&mbcPeakMaximizeSceneOnly=1"
        elif global_input_stage_only:
            url = base_url + "/web/index.html?selftest=global-input-stage"
        elif session_recorder_only:
            url = base_url + "/web/index.html?selftest=tonegrid-session-recorder"
        elif multi_delay_echo_drive_only:
            url = base_url + "/web/index.html?selftest=multi-delay-echo-drive"
        elif nonlinear_reverb_only:
            url = base_url + "/web/index.html?selftest=nonlinear-reverb"
        elif heliosphere_delay_only:
            url = base_url + "/web/index.html?selftest=heliosphere-delay"
        elif dynamic_bloom_only:
            url = base_url + "/web/index.html?selftest=dynamic-bloom"
        elif crystal_echoes_only:
            url = base_url + "/web/index.html?selftest=crystal-echoes"
        elif crisscross_delay_only:
            url = base_url + "/web/index.html?selftest=crisscross-delay"
        elif tesselator_delay_only:
            url = base_url + "/web/index.html?selftest=tesselator-delay"
        elif poly_sustain_only:
            url = base_url + "/web/index.html?selftest=poly-sustain"
        elif acoustic_simulator_only:
            url = base_url + "/web/index.html?selftest=acoustic-simulator"
        elif bass_attack_softener_only:
            url = base_url + "/web/index.html?selftest=bass-attack-softener"
        elif pick_burst_only:
            url = base_url + "/web/index.html?selftest=pick-burst"
        elif porta_box424_only:
            url = base_url + "/web/index.html?selftest=porta-box424"
        elif prime_eleven_reverb_only:
            url = base_url + "/web/index.html?selftest=prime-eleven-reverb"
        elif plate_reverb_tone_only:
            url = base_url + "/web/index.html?selftest=plate-reverb-tone"
        elif spring_reverb_only:
            url = base_url + "/web/index.html?selftest=spring-reverb"
        elif hall_reverb_ducking_only:
            url = base_url + "/web/index.html?selftest=hall-reverb-ducking"
        elif hall_reverb_mod_depth_only:
            url = base_url + "/web/index.html?selftest=hall-reverb-ducking"
        elif room_reverb_tail_modes_only:
            url = base_url + "/web/index.html?selftest=room-reverb-tail-modes"
        elif reverse_reverb_only:
            url = base_url + "/web/index.html?selftest=reverse-reverb"
        elif barber_pole_phaser_only:
            url = base_url + "/web/index.html?selftest=barber-pole-phaser"
        elif bass_rack_only:
            url = base_url + "/web/index.html?selftest=bass-rack"
        elif multiband_compressor_only:
            url = base_url + "/web/index.html?selftest=multiband-compressor"
        elif compressor_gain_reduction_only:
            url = base_url + "/web/index.html?selftest=compressor-gain-reduction"
        elif pedal_compressor_sidechain_only:
            url = base_url + "/web/index.html?selftest=pedal-compressor-sidechain"
        elif optical_compressor_sidechain_only:
            url = base_url + "/web/index.html?selftest=optical-compressor-sidechain"
        elif fet_compressor_sidechain_only:
            url = base_url + "/web/index.html?selftest=fet-compressor-sidechain"
        elif muff_fuzz_only:
            url = base_url + "/web/index.html?selftest=muff-fuzz"
        elif glooper_only:
            url = base_url + "/web/index.html?selftest=glooper"
        elif shuffling_looper_only:
            url = base_url + "/web/index.html?selftest=shuffling-looper"
        elif deluxe_looper_only:
            url = base_url + "/web/index.html?selftest=deluxe-looper"
        elif phrase_looper_only:
            url = base_url + "/web/index.html?selftest=phrase-looper"
        elif cabinet_ir_filters_only:
            url = base_url + "/web/index.html?selftest=cabinet-ir-filters"
        elif fast_hard_gate_only:
            url = base_url + "/web/index.html?selftest=fast-hard-gate"
        elif noise_gate_sidechain_only:
            url = base_url + "/web/index.html?selftest=noise-gate-sidechain"
        elif gate_expander_only:
            url = base_url + "/web/index.html?selftest=gate-expander"
        elif adaptive_noise_reducer_only:
            url = base_url + "/web/index.html?selftest=adaptive-noise-reducer"
        elif studio_pan_delay_only:
            url = base_url + "/web/index.html?selftest=studio-pan-delay"
        elif essex_vibe_only:
            url = base_url + "/web/index.html?selftest=essex-vibe"
        elif euclidean_delay_only:
            url = base_url + "/web/index.html?selftest=euclidean-delay"
        elif prime_drum_machine_only:
            url = base_url + "/web/index.html?selftest=prime-drum-machine"
        elif synth_texture_reverb_only:
            url = base_url + "/web/index.html?selftest=synth-texture-reverb"
        elif stadium_delay_trails_only:
            url = base_url + "/web/index.html?selftest=stadium-delay-trails"
        elif stadium_dynamics_sidechain_only:
            url = base_url + "/web/index.html?selftest=stadium-dynamics-sidechain"
        elif stadium_tap_phaser_only:
            url = base_url + "/web/index.html?selftest=stadium-tap-phaser"
        elif stadium_tap_chorus_only:
            url = base_url + "/web/index.html?selftest=stadium-tap-chorus"
        elif formant_control_lfo_only:
            url = base_url + "/web/index.html?selftest=formant-control-lfo"
        elif volume_pedal_only:
            url = base_url + "/web/index.html?selftest=volume-pedal"
        elif mercator_distortion_only:
            url = base_url + "/web/index.html?selftest=mercator-distortion"
        elif step_tremolo_only:
            url = base_url + "/web/index.html?selftest=step-tremolo"
        elif fractal_bias_trem_only:
            url = base_url + "/web/index.html?selftest=fractal-bias-trem"
        elif vibratone_only:
            url = base_url + "/web/index.html?selftest=fender-vibratone"
        elif rotary_tone_only:
            url = base_url + "/web/index.html?selftest=rotary-tone"
        elif uni_verse_vibe_only:
            url = base_url + "/web/index.html?selftest=uni-verse-vibe"
        elif four_osc_only:
            url = base_url + "/web/index.html?selftest=four-osc-generator"
        elif poly_detune_only:
            url = base_url + "/web/index.html?selftest=poly-detune"
        elif fractal_poly_pitch_only:
            url = base_url + "/web/index.html?selftest=fractal-poly-pitch-range"
        elif fractal_pitch_global_mix_only:
            url = base_url + "/web/index.html?selftest=fractal-pitch-global-mix"
        elif headrush_drop_tune_only:
            url = base_url + "/web/index.html?selftest=headrush-drop-tune"
        elif headrush_phase_invert_only:
            url = base_url + "/web/index.html?selftest=headrush-phase-invert"
        elif fender_stereo_flanger_phase_only:
            url = base_url + "/web/index.html?selftest=fender-stereo-flanger-phase"
        elif fender_flanger_tap_division_only:
            url = base_url + "/web/index.html?selftest=fender-flanger-tap-division"
        elif fender_phaser_90_tap_division_only:
            url = base_url + "/web/index.html?selftest=fender-phaser-90-tap-division"
        elif fractal_chorus_tempo_only:
            url = base_url + "/web/index.html?selftest=fractal-chorus-controls"
        elif prime_global_eq_only:
            url = base_url + "/web/index.html?selftest=prime-global-eq"
        elif prime_rig_width_only:
            url = base_url + "/web/index.html?selftest=prime-rig-width"
        elif prime_block_mix_only:
            url = base_url + "/web/index.html?selftest=prime-block-mix"
        elif xr1_global_output_eq_only:
            url = base_url + "/web/index.html?selftest=xr1-global-output-eq"
        elif prime_bbd_delay_only:
            url = base_url + "/web/index.html?selftest=prime-bbd-delay"
        elif feedbacker_only:
            url = base_url + "/web/index.html?selftest=feedbacker"
        elif fractal_global_mix_chorus_only:
            url = base_url + "/web/index.html?selftest=fractal-global-mix-chorus"
        elif fractal_global_mix_flanger_only:
            url = base_url + "/web/index.html?selftest=fractal-global-mix-flanger"
        elif fractal_flanger_lfo_saw_only:
            url = base_url + "/web/index.html?selftest=fractal-flanger-lfo-saw"
        elif fractal_flanger_lfo_random_only:
            url = base_url + "/web/index.html?selftest=fractal-flanger-lfo-random"
        elif pitch_sequence_glide_only:
            url = base_url + "/web/index.html?selftest=pitch-sequence-glide"
        elif fender_tremolo_controls_only:
            url = base_url + "/web/index.html?selftest=fender-tremolo-controls"
        elif fender_tremolo_lfo_clip_only:
            url = base_url + "/web/index.html?selftest=fender-tremolo-lfo-clip"
        elif fractal_tremolo_ducking_only:
            url = base_url + "/web/index.html?selftest=fractal-tremolo-ducking"
        elif fractal_tremolo_start_phase_only:
            url = base_url + "/web/index.html?selftest=fractal-tremolo-start-phase"
        elif fender_tremolo_duty_cycle_only:
            url = base_url + "/web/index.html?selftest=fender-tremolo-duty-cycle"
        elif fender_harmonic_tremolo_mode_only:
            url = base_url + "/web/index.html?selftest=fender-harmonic-tremolo-mode"
        elif fractal_tzf_auto_only:
            url = base_url + "/web/index.html?selftest=fractal-tzf-auto"
        elif fender_pedal_shifter_only:
            url = base_url + "/web/index.html?selftest=fender-pedal-shifter"
        elif fender_pedal_detune_only:
            url = base_url + "/web/index.html?selftest=fender-pedal-detune"
        elif fractal_diatonic_custom_scale_only:
            url = base_url + "/web/index.html?selftest=fractal-diatonic-custom-scale"
        elif fractal_chromatic_pitch_only:
            url = base_url + "/web/index.html?selftest=fractal-chromatic-pitch"
        elif fractal_chromatic_pitch_bypass_only:
            url = base_url + "/web/index.html?selftest=fractal-chromatic-pitch-bypass"
        elif fractal_diatonic_harmonizer_only:
            url = base_url + "/web/index.html?selftest=fractal-diatonic-harmonizer"
        elif fractal_custom_shifter_only:
            url = base_url + "/web/index.html?selftest=fractal-custom-shifter"
        elif fractal_plex_detune_only:
            url = base_url + "/web/index.html?selftest=fractal-plex-detune"
        elif fractal_plex_time_lfo_only:
            url = base_url + "/web/index.html?selftest=fractal-plex-time-lfo"
        elif fractal_resonator_input_gain_only:
            url = base_url + "/web/index.html?selftest=fractal-resonator-input-gain"
        elif fractal_resonator_effect_only:
            url = base_url + "/web/index.html?selftest=fractal-resonator"
        elif fractal_three_voice_synth_mix_only:
            url = base_url + "/web/index.html?selftest=fractal-three-voice-synth-mix"
        elif fractal_phaser_global_mix_only:
            url = base_url + "/web/index.html?selftest=fractal-phaser-global-mix"
        elif fractal_global_mix_additional_only:
            url = base_url + "/web/index.html?selftest=fractal-global-mix-additional"
        elif fractal_multitap_capacity_only:
            url = base_url + "/web/index.html?selftest=fractal-multitap-global-mix&capacityOnly=1"
        elif fractal_multitap_global_mix_only:
            url = base_url + "/web/index.html?selftest=fractal-multitap-global-mix"
        elif stereo_panner_only:
            url = base_url + "/web/index.html?selftest=stereo-panner"
        elif stereo_crossover_only:
            url = base_url + "/web/index.html?selftest=stereo-crossover"
        elif mutant_filter_only:
            url = base_url + "/web/index.html?selftest=mutant-filter"
        elif stereo_filter_only:
            url = base_url + "/web/index.html?selftest=stereo-filter"
        elif volume_pan_only:
            url = base_url + "/web/index.html?selftest=volume-pan"
        else:
            url = base_url + "/web/index.html?selftest=1"
        if fractal_surround_delay_only:
            url = base_url + "/web/index.html?selftest=fractal-surround-delay"
        if sweep_delay_only:
            url = base_url + "/web/index.html?selftest=sweep-delay"
        if fractal_global_mix_delay_only:
            url = base_url + "/web/index.html?selftest=fractal-global-mix-delay"
        if standard_delay_range_only:
            url = base_url + "/web/index.html?selftest=standard-delay-range"
        if standard_delay_stereo_wet_width_only:
            url = base_url + "/web/index.html?selftest=standard-delay-stereo-wet-width"
        if delay_tap_tempo_only:
            url = base_url + "/web/index.html?selftest=delay-tap-tempo"
        if project_tap_tempo_only:
            url = base_url + "/web/index.html?selftest=project-tap-tempo"
        if fractal_megatap_global_mix_only:
            url = base_url + "/web/index.html?selftest=fractal-megatap-global-mix"
        if rhythm_tap_delay_only:
            url = base_url + "/web/index.html?selftest=rhythm-tap-delay"
        stereo_tape_echo_expression = (
            "(async()=>{"
            "const assert=(condition,message)=>{if(!condition)throw new Error(message)};"
            "const row=document.querySelector('[data-effect=\"84\"]')?.closest('.effect-row');"
            "assert(row?.dataset.category==='delay'&&row.querySelector('.effect-category-tag')?.textContent.trim()==='Delay',"
            "'Tape Echo picker entry is not categorized as Delay');"
            "const independent=document.querySelector('#tape-echo-independent-times');"
            "const shared=document.querySelector('#tape-echo-shared-time-controls');"
            "const split=document.querySelector('#tape-echo-independent-time-controls');"
            "const left=document.querySelector('#tape-echo-time-left-ms');"
            "const right=document.querySelector('#tape-echo-time-right-ms');"
            "assert(independent&&shared&&split&&left&&right,'Independent Tape Echo UI controls are missing');"
            "const posted=[],arpeggiatorPosted=[];const portPrototype=MessagePort.prototype;"
            "const originalPost=portPrototype.postMessage;"
            "portPrototype.postMessage=function(message,...transfer){"
            "if(message?.type==='pitch-arpeggiator')arpeggiatorPosted.push(message.value);"
            "if(message?.type==='tape-echo')posted.push(message.value);"
            "return originalPost.call(this,message,...transfer)};"
            "try{const arpShift=document.querySelector('#pitch-arpeggiator-step-1');"
            "assert(arpShift?.min==='-24'&&arpShift?.max==='24',"
            "'Pitch Arpeggiator UI does not expose the documented ±24-degree step range');"
            "arpShift.value='24';arpShift.dispatchEvent(new Event('input',{bubbles:true}));"
            "assert(arpeggiatorPosted.at(-1)?.[14]===24&&"
            "arpShift.parentElement.querySelector('output').value==='+24 degrees',"
            "'Pitch Arpeggiator UI did not send +24 degrees to the AudioWorklet');"
            "independent.checked=true;independent.dispatchEvent(new Event('change',{bubbles:true}));"
            "left.value='10';left.dispatchEvent(new Event('input',{bubbles:true}));"
            "right.value='20';right.dispatchEvent(new Event('input',{bubbles:true}));"
            "assert(shared.hidden&& !split.hidden,'Independent L/R controls did not become visible');"
            "assert(left.parentElement.querySelector('output').value==='10 ms'&&"
            "right.parentElement.querySelector('output').value==='20 ms','L/R control readouts are incorrect');"
            "const message=posted.at(-1);assert(message?.length===16&&message[11]===1&&"
            "message[12]===10&&message[13]===20,'UI did not send the independent L/R values to the AudioWorklet');"
            "}finally{portPrototype.postMessage=originalPost}"
            "const createModule=(await import('/build/web/tabletfx_wasm.js')).default;"
            "const module=await createModule();const sampleRate=8000;"
            "const inputResponse=await fetch('/__test_stereo_tape_echo_input.wav');"
            "const inputBytes=await inputResponse.arrayBuffer();const inputView=new DataView(inputBytes);"
            "assert(inputView.getUint16(22,true)===2&&inputView.getUint16(34,true)===16,"
            "'Stereo impulse fixture is not PCM16');const frames=(inputBytes.byteLength-44)/4;"
            "let chain=module._tf_chain_create(sampleRate,2,frames);assert(chain,'Could not create WASM chain');"
            "try{const inputOffset=module._tf_chain_input_buffer(chain)>>>2;"
            "for(let frame=0;frame<frames;frame++){for(let channel=0;channel<2;channel++){"
            "module.HEAPF32[inputOffset+frame*2+channel]=inputView.getInt16(44+(frame*2+channel)*2,true)/32768}}"
            "module._tf_chain_set_tape_echo(chain,0,350,120,4,0,1,0,0,0,0,0,1,10,20,4,4);"
            "assert(module._tf_chain_set_enabled(chain,84,1)===1,'WASM did not enable Tape Echo at index 84');"
            "assert(module._tf_chain_begin(chain,frames)===frames,'WASM chain rejected Tape Echo ramp warmup');"
            "module._tf_chain_process_effect(chain,84);module._tf_chain_reset(chain);"
            "assert(module._tf_chain_begin(chain,frames)===frames,'WASM chain rejected impulse frame count');"
            "module._tf_chain_process_effect(chain,84);module._tf_chain_finish(chain,frames);"
            "module._tf_chain_process_output_gain(chain);module._tf_chain_process_output_limiter(chain);"
            "const outputOffset=module._tf_chain_output_buffer(chain)>>>2;"
            "const actual=module.HEAPF32.slice(outputOffset,outputOffset+frames*2);"
            "assert(Math.abs(actual[80*2])>0.1&&Math.abs(actual[80*2+1])<1e-6,"
            "'WASM left channel did not echo independently at 10 ms');"
            "assert(Math.abs(actual[160*2])<1e-6&&Math.abs(actual[160*2+1])>0.05,"
            "'WASM right channel did not echo independently at 20 ms');"
            "const expectedResponse=await fetch('/__test_stereo_tape_echo_expected.wav');"
            "const expectedBytes=await expectedResponse.arrayBuffer();const expectedView=new DataView(expectedBytes);"
            "assert(expectedView.getUint16(22,true)===2&&expectedView.getUint16(34,true)===32,"
            "'Native Tape Echo reference is not stereo float32');"
            "const expected=new Float32Array(frames*2);for(let i=0;i<expected.length;i++)"
            "expected[i]=expectedView.getFloat32(44+i*4,true);let maxError=0,errorSquares=0;"
            "let firstMismatch=-1;for(let i=0;i<actual.length;i++){const error=actual[i]-expected[i];"
            "maxError=Math.max(maxError,Math.abs(error));errorSquares+=error*error;"
            "if(firstMismatch<0&&Math.abs(error)>1e-4)firstMismatch=i}"
            "const rmsError=Math.sqrt(errorSquares/actual.length);"
            "const tapSamples={wasmFrame0:[actual[0],actual[1]],nativeFrame0:[expected[0],expected[1]],"
            "wasmFrame1:[actual[2],actual[3]],nativeFrame1:[expected[2],expected[3]],"
            "wasmFrame80:[actual[160],actual[161]],nativeFrame80:[expected[160],expected[161]],"
            "wasmFrame160:[actual[320],actual[321]],nativeFrame160:[expected[320],expected[321]],firstMismatch};"
            "assert(maxError<4e-5&&rmsError<5e-6,`WASM/native Stereo Tape Echo mismatch: max ${maxError}, RMS ${rmsError}; samples ${JSON.stringify(tapSamples)}`);"
            "const plexInputSelectControl=document.querySelector('#plex-delay-input-select');"
            "assert(plexInputSelectControl?.options.length===3,'Plex Delay input selector is missing');"
            "{const previous=plexInputSelectControl.value;const messages=[];"
            "portPrototype.postMessage=function(message,...transfer){"
            "if(message?.type==='plex-delay')messages.push(message.value);"
            "return originalPost.call(this,message,...transfer)};"
            "try{plexInputSelectControl.value='2';"
            "plexInputSelectControl.dispatchEvent(new Event('change',{bubbles:true}));"
            "assert(messages.at(-1)?.inputSelect===2&&"
            "plexInputSelectControl.parentElement.querySelector('output').value==='Right',"
            "'Plex Delay input selector did not send the Right-only setting');"
            "}finally{plexInputSelectControl.value=previous;"
            "plexInputSelectControl.dispatchEvent(new Event('change',{bubbles:true}));"
            "portPrototype.postMessage=originalPost}}"
            "const plexInputResponse=await fetch('/__test_plex_delay_input_select_input.wav');"
            "const plexInputBytes=await plexInputResponse.arrayBuffer();"
            "const plexInputView=new DataView(plexInputBytes);"
            "assert(plexInputView.getUint16(22,true)===2&&plexInputView.getUint16(34,true)===16,"
            "'Plex Delay stereo impulse fixture is not PCM16');"
            "const plexFrames=(plexInputBytes.byteLength-44)/4;"
            "assert(plexFrames===frames,'Plex Delay fixture must fit the reused stereo chain');"
            "const plexChain=chain;"
            "let plexMaxError=0,plexErrorSquares=0;"
            "const plexInputOffset=module._tf_chain_input_buffer(plexChain)>>>2;"
            "for(let frame=0;frame<plexFrames;frame++){for(let channel=0;channel<2;channel++){"
            "module.HEAPF32[plexInputOffset+frame*2+channel]="
            "plexInputView.getInt16(44+(frame*2+channel)*2,true)/32768}}"
            "module._tf_chain_set_plex_delay_global(plexChain,1,120,1,1,1,3,0,20,20000,0,0,0,1,0,0,2,0,10,0,0,0,1);"
            "assert(module._tf_chain_set_enabled(plexChain,76,1)===1,"
            "'WASM did not enable Plex Matrix Delay at index 76');"
            "assert(module._tf_chain_begin(plexChain,plexFrames)===plexFrames,"
            "'WASM Plex Delay chain rejected stereo input');"
            "module._tf_chain_process_effect(plexChain,76);"
            "module._tf_chain_finish(plexChain,plexFrames);"
            "module._tf_chain_process_output_gain(plexChain);"
            "module._tf_chain_process_output_limiter(plexChain);"
            "const plexOutputOffset=module._tf_chain_output_buffer(plexChain)>>>2;"
            "const plexActual=module.HEAPF32.slice(plexOutputOffset,plexOutputOffset+plexFrames*2);"
            "const plexExpectedResponse=await fetch('/__test_plex_delay_input_select_expected.wav');"
            "const plexExpectedBytes=await plexExpectedResponse.arrayBuffer();"
            "const plexExpectedView=new DataView(plexExpectedBytes);"
            "assert(plexExpectedView.getUint16(22,true)===2&&plexExpectedView.getUint16(34,true)===32,"
            "'Native Plex Delay reference is not stereo float32');"
            "const plexExpected=new Float32Array(plexFrames*2);"
            "for(let i=0;i<plexExpected.length;i++){plexExpected[i]=plexExpectedView.getFloat32(44+i*4,true);"
            "const error=plexActual[i]-plexExpected[i];plexMaxError=Math.max(plexMaxError,Math.abs(error));"
            "plexErrorSquares+=error*error}"
            "const plexRmsError=Math.sqrt(plexErrorSquares/plexActual.length);"
            "assert(plexMaxError<4e-5&&plexRmsError<5e-6,"
            "`WASM/native Plex Delay Right-input mismatch: max ${plexMaxError}, RMS ${plexRmsError}`);"
            "const portaPreampWasmBytes=module._tf_chain_effect_memory_bytes(chain,73);"
            "assert(portaPreampWasmBytes>0,'Porta Preamp must report live WASM state bytes');"
            "module._tf_chain_destroy(chain);chain=0;"
            ""
            "const cverbRow=document.querySelector('[data-effect=\"58\"]')?.closest('.effect-row');"
            "assert(cverbRow?.dataset.category==='reverb'&&cverbRow.querySelector('.effect-category-tag')?.textContent.trim()==='Reverb',"
            "'Convolution Reverb is not categorized as Reverb');"
            "assert(document.querySelector('#convolution-ir-file')?.closest('.file-picker')?.textContent.includes('AIFF/AIF')&&"
            "document.querySelector('#convolution-ir-file')?.closest('.file-picker')?.textContent.includes('first two stored channels used'),"
            "'Convolution Reverb picker does not advertise uncompressed AIFF/AIF and first-two-channel support');"
            "const {decodePcmWave}=await import('/web/wav_decoder.js');"
            "const threeChannelResponse=await fetch('/__test_convolution_ir_3ch.wav');"
            "const threeChannelBytes=await threeChannelResponse.arrayBuffer();"
            "const decoderContext={createBuffer(channels,frames,sampleRate){"
            "const data=Array.from({length:channels},()=>new Float32Array(frames));"
            "return {numberOfChannels:channels,length:frames,sampleRate,getChannelData(channel){return data[channel]}}}};"
            "const decodedThreeChannel=decodePcmWave(decoderContext,threeChannelBytes,{"
            "maxSourceChannels:8,maxOutputChannels:2,withMetadata:true});"
            "assert(decodedThreeChannel?.sourceChannels===3&&"
            "decodedThreeChannel.audio.numberOfChannels===2,"
            "'C-Verb WAV decoder must select the first two of up to eight source channels');"
            "assert(Math.abs(decodedThreeChannel.audio.getChannelData(0)[0]-0.75)<1e-6&&"
            "Math.abs(decodedThreeChannel.audio.getChannelData(1)[0]-0.25)<1e-6,"
            "'C-Verb WAV decoder did not preserve the first two source channels');"
            "const cverbWorkletSource=await (await fetch('/web/audio-worklet.js')).text();"
            "assert(cverbWorkletSource.includes('frames > 480000'),"
            "'AudioWorklet does not accept the documented 10-second IR limit');"
            "const cverbResponse=await fetch('/__test_convolution_ir_10s.wav');"
            "const cverbBytes=await cverbResponse.arrayBuffer();const cverbView=new DataView(cverbBytes);"
            "const cverbFrames=(cverbBytes.byteLength-44)/4;"
            "assert(cverbResponse.ok&&cverbView.getUint16(22,true)===2&&"
            "cverbView.getUint16(34,true)===16&&cverbView.getUint32(24,true)===48000&&"
            "cverbFrames===480000,'Long C-Verb test fixture is not 10-second stereo PCM16 at 48 kHz');"
            "const cverbChain=module._tf_chain_create(48000,2,2048);"
            "assert(cverbChain,'Could not create the 10-second C-Verb WASM chain');"
            "let cverbPointer=module._malloc(cverbFrames*2*4);"
            "assert(cverbPointer,'Could not allocate the C-Verb IR upload buffer');"
            "let cverbLeft=0,cverbRight=0,cverbWasmBytes=0,cverbChainBytes=0;"
            "try{const cverbIrOffset=cverbPointer>>>2;"
            "for(let i=0;i<cverbFrames;i++){module.HEAPF32[cverbIrOffset+i*2]=cverbView.getInt16(44+i*4,true)/32768;"
            "module.HEAPF32[cverbIrOffset+i*2+1]=cverbView.getInt16(46+i*4,true)/32768}"
            "assert(module._tf_chain_load_convolution_reverb_ir(cverbChain,cverbPointer,cverbFrames,2,48000)===1,"
            "'WASM rejected the 10-second stereo 48 kHz C-Verb IR');"
            "module._free(cverbPointer);cverbPointer=0;"
            "module._tf_chain_set_convolution_reverb(cverbChain,1,0,0,0,0);"
            "assert(module._tf_chain_set_enabled(cverbChain,58,1)===1,"
            "'WASM did not enable Convolution Reverb at index 58');"
            "module._tf_chain_reset(cverbChain);"
            "const cverbInputOffset=module._tf_chain_input_buffer(cverbChain)>>>2;"
            "module.HEAPF32[cverbInputOffset]=0.5;module.HEAPF32[cverbInputOffset+1]=0.25;"
            "assert(module._tf_chain_begin(cverbChain,2048)===2048,"
            "'WASM C-Verb chain rejected stereo input');"
            "module._tf_chain_process_effect(cverbChain,58);"
            "module._tf_chain_finish(cverbChain,2048);"
            "module._tf_chain_process_output_gain(cverbChain);"
            "module._tf_chain_process_output_limiter(cverbChain);"
            "const cverbOutputOffset=module._tf_chain_output_buffer(cverbChain)>>>2;"
            "const cverbOutput=module.HEAPF32.slice(cverbOutputOffset,cverbOutputOffset+4096);"
            "for(let i=2;i<1024*2;i++){assert(Math.abs(cverbOutput[i])<2e-5,"
            "'10-second C-Verb produced an unexpected short-IR tail')}"
            "cverbLeft=cverbOutput[0];cverbRight=cverbOutput[1];"
            "assert(Math.abs(cverbLeft-0.25)<3e-4&&Math.abs(cverbRight-0.125)<3e-4,"
            "`10-second C-Verb WASM zero-latency output mismatch: L ${cverbLeft}, R ${cverbRight}`);"
            "const replacementFrames=2048;let replacementPointer=module._malloc(replacementFrames*2*4);"
            "assert(replacementPointer,'Could not allocate short C-Verb replacement IR upload buffer');"
            "try{const replacementOffset=replacementPointer>>>2;"
            "module.HEAPF32.fill(0,replacementOffset,replacementOffset+replacementFrames*2);"
            "module.HEAPF32[replacementOffset]=0.5;module.HEAPF32[replacementOffset+1]=0.25;"
            "assert(module._tf_chain_load_convolution_reverb_ir(cverbChain,replacementPointer,replacementFrames,2,48000)===1,"
            "'WASM could not replace the loaded 10-second C-Verb IR with a short stereo test IR');"
            "}finally{module._free(replacementPointer)}"
            "cverbWasmBytes=module.HEAPF32.buffer.byteLength;"
            "cverbChainBytes=module._tf_chain_memory_bytes(cverbChain);"
            "assert(cverbWasmBytes<=128*1024*1024,"
            "`10-second stereo C-Verb exceeded the bounded 128 MiB WASM heap: ${cverbWasmBytes}`);"
            "}finally{if(cverbPointer)module._free(cverbPointer);module._tf_chain_destroy(cverbChain)}"
            "return JSON.stringify({passed:true,category:'Delay',effectIndex:84,leftTimeMs:10,rightTimeMs:20,"
            "leftEcho:actual[160],rightEcho:actual[321],maxError,rmsError,frames,tapSamples,"
            "plexDelayInputSelect:{category:'Delay',effectIndex:76,selection:'right',"
            "maxError:plexMaxError,rmsError:Math.sqrt(plexErrorSquares/(plexFrames*2))},"
            "portaPreamp:{category:'Drive & fuzz',effectIndex:73,memoryBytes:portaPreampWasmBytes},"
            "cverb:{category:'Reverb',effectIndex:58,irFrames:cverbFrames,irSeconds:cverbFrames/48000,"
            "latencyFrames:0,outputLeft:cverbLeft,outputRight:cverbRight,"
            "wasmBytes:cverbWasmBytes,chainMemoryBytes:cverbChainBytes}});"
            "}finally{if(chain)module._tf_chain_destroy(chain)}})()"
        )
        mono_guitar_synth_arpeggiator_expression = (
            "(async()=>{"
            "const assert=(condition,message)=>{if(!condition)throw new Error(message)};"
            "const effectIndex=52;"
            "const row=document.querySelector('[data-effect=\"52\"]')?.closest('.effect-row');"
            "assert(row?.dataset.category==='synth'&&"
            "row.querySelector('.effect-category-tag')?.textContent.trim()==='Synth',"
            "'Mono Guitar Synth is missing from the Synth picker category');"
            "const expected=[4,1,0.8,-72,8,180,8,1,4,0,120,100,5,180,"
            "0,4,7,12,0,0,0,0,0,0,0,0,0,0,0,0,"
            "0,1,1,2,3,4,1,0.75,0.5,0.25,0,0,0,0];"
            "const configControls=["
            "'#mono-guitar-synth-waveform','#mono-guitar-synth-mix',"
            "'#mono-guitar-synth-level','#mono-guitar-synth-gate-threshold-db',"
            "'#mono-guitar-synth-attack-ms','#mono-guitar-synth-release-ms',"
            "'#mono-guitar-synth-portamento-ms','#mono-guitar-synth-arp-enabled',"
            "'#mono-guitar-synth-arp-steps','#mono-guitar-synth-arp-division',"
            "'#mono-guitar-synth-arp-tempo-bpm','#mono-guitar-synth-arp-gate-percent',"
            "'#mono-guitar-synth-arp-release-ms','#mono-guitar-synth-arp-free-step-ms',"
            "...Array.from({length:16},(_,index)=>'#mono-guitar-synth-arp-step-'+(index+1)),"
            "'#mono-guitar-synth-fm-algorithm','#mono-guitar-synth-fm-index',"
            "...Array.from({length:4},(_,index)=>'#mono-guitar-synth-fm-op'+(index+1)+'-ratio'),"
            "...Array.from({length:4},(_,index)=>'#mono-guitar-synth-fm-op'+(index+1)+'-level'),"
            "...Array.from({length:4},(_,index)=>'#mono-guitar-synth-fm-op'+(index+1)+'-feedback')"
            "].map(selector=>document.querySelector(selector));"
            "assert(configControls.length===44&&configControls.every(Boolean),"
            "'Mono Guitar Synth controls are incomplete');"
            "const portPrototype=MessagePort.prototype,originalPost=portPrototype.postMessage;"
            "let postedConfig=null;portPrototype.postMessage=function(message,...transfer){"
            "if(message?.type==='mono-guitar-synth')postedConfig=Array.from(message.value||[]);"
            "return originalPost.call(this,message,...transfer)};"
            "for(const box of document.querySelectorAll('[data-effect]')){"
            "box.checked=Number(box.dataset.effect)===effectIndex;"
            "box.dispatchEvent(new Event('change',{bubbles:true}))}"
            "for(let index=0;index<configControls.length;index++){"
            "const control=configControls[index],value=expected[index];"
            "if(control.type==='checkbox')control.checked=Boolean(value);"
            "else control.value=String(value);"
            "control.dispatchEvent(new Event('input',{bubbles:true}));"
            "control.dispatchEvent(new Event('change',{bubbles:true}))}"
            "assert(configControls[7].checked&&configControls[9].value==='0'&&"
            "configControls[13].value==='180','Arpeggiator mode is not enabled with the intended step rate');"
            "assert(configControls[0].value==='4'&&"
            "configControls[0].parentElement.querySelector('output').value==='PWM',"
            "'PWM selection is missing from the browser Mono Guitar Synth path');"
            "const play=document.querySelector('#play-button'),stop=document.querySelector('#stop-button');"
            "const audioStatus=document.querySelector('#audio-status');"
            "const inputBar=document.querySelector('#input-peak-bar'),outputBar=document.querySelector('#output-peak-bar');"
            "assert(play&&!play.disabled&&stop&&audioStatus&&inputBar&&outputBar,"
            "'The local guitar fixture or Play/meter controls are not ready: '+JSON.stringify({"
            "play:Boolean(play),playDisabled:play?.disabled,stop:Boolean(stop),status:Boolean(audioStatus),"
            "inputMeter:Boolean(inputBar),outputMeter:Boolean(outputBar),statusText:audioStatus?.textContent}));"
            "await new Promise(resolve=>setTimeout(resolve,250));"
            "play.click();const startedAt=performance.now();let started=false,finished=false;"
            "let inputPeak=0,outputPeak=0,outputRmsDb=-120,observations=0;"
            "let monoResource=null;"
            "while(performance.now()-startedAt<6500){"
            "const elapsed=performance.now()-startedAt;"
            "if(audioStatus.textContent.trim()==='Playing processed chain')started=true;"
            "if(started&&postedConfig===null)configControls[0].dispatchEvent(new Event('input',{bubbles:true}));"
            "if(started&&elapsed>450){inputPeak=Math.max(inputPeak,inputBar.value);"
            "const row=[...document.querySelectorAll('#load-rows tr')].find(candidate=>"
            "candidate.cells[0]?.textContent.trim().startsWith('Mono Guitar Synth'));"
            "if(row)monoResource={averagePct:row.cells[1]?.textContent.trim()||'—',"
            "peakPct:row.cells[2]?.textContent.trim()||'—',state:row.cells[3]?.textContent.trim()||'—'};"
            "outputPeak=Math.max(outputPeak,outputBar.value);"
            "const rmsText=document.querySelector('#output-rms-value')?.textContent??'';"
            "const rmsValue=Number.parseFloat(rmsText.replace(/[^0-9.+-]/g,''));"
            "if(Number.isFinite(rmsValue))outputRmsDb=Math.max(outputRmsDb,rmsValue);"
            "observations++}"
            "if(started&&audioStatus.textContent.trim()==='Playback finished'){finished=true;break}"
            "await new Promise(resolve=>setTimeout(resolve,50))}"
            "portPrototype.postMessage=originalPost;"
            "assert(started&&finished,'The normal Play path did not finish the prerecorded guitar fixture');"
            "assert(JSON.stringify(postedConfig)===JSON.stringify(expected),"
            "'The normal Play path did not send the selected v3 synth config to the AudioWorklet: '+"
            "JSON.stringify({expected,postedConfig}));"
            "assert(inputPeak>0.001,'The prerecorded guitar DI produced no measurable Play input');"
            "assert(outputPeak>0.001,`Mono Guitar Synth produced no audible metered output with arp enabled (peak ${outputPeak})`);"
            "assert(outputRmsDb>-45,`Mono Guitar Synth Play output remained too quiet (best sampled RMS ${outputRmsDb} dBFS)`);"
            "assert(monoResource&&monoResource.state!=='—',"
            "'The browser resource table did not report Mono Guitar Synth state memory: '+JSON.stringify(monoResource));"
            "assert(!window.crossOriginIsolated||(monoResource.averagePct!=='—'&&monoResource.peakPct!=='—'),"
            "'Cross-origin-isolated browser did not report per-effect callback load: '+JSON.stringify(monoResource));"
            "const createModule=(await import('/build/web/tabletfx_wasm.js')).default;"
            "const module=await createModule();const memoryChain=module._tf_chain_create(48000,2,128);"
            "assert(memoryChain,'Could not create an isolated WASM chain for synth memory reporting');"
            "let wasmStateBytes=0;try{wasmStateBytes=module._tf_chain_effect_memory_bytes(memoryChain,effectIndex)}"
            "finally{module._tf_chain_destroy(memoryChain)}"
            "assert(wasmStateBytes>0,'The WASM chain did not report Mono Guitar Synth state memory');"
            "const fmExpected=expected.slice();fmExpected[0]=9;fmExpected[30]=11;fmExpected[31]=1.7;"
            "fmExpected[32]=1;fmExpected[33]=1.5;fmExpected[34]=2;fmExpected[35]=3;"
            "fmExpected[36]=0.9;fmExpected[37]=0.7;fmExpected[38]=0.5;fmExpected[39]=0.3;"
            "fmExpected[40]=0.1;fmExpected[41]=0.2;fmExpected[42]=0.3;fmExpected[43]=0.4;"
            "postedConfig=null;portPrototype.postMessage=function(message,...transfer){"
            "if(message?.type==='mono-guitar-synth')postedConfig=Array.from(message.value||[]);"
            "return originalPost.call(this,message,...transfer)};"
            "try{for(let index=0;index<configControls.length;index++){"
            "const control=configControls[index],value=fmExpected[index];"
            "if(control.type==='checkbox')control.checked=Boolean(value);"
            "else if(index===30)control.value='routing-'+(value+1);"
            "else control.value=String(value);"
            "control.dispatchEvent(new Event('input',{bubbles:true}));"
            "control.dispatchEvent(new Event('change',{bubbles:true}))}"
            "}finally{portPrototype.postMessage=originalPost}"
            "assert(JSON.stringify(postedConfig)===JSON.stringify(fmExpected),"
            "'The AudioWorklet did not receive all configurable four-operator FM controls');"
            "assert(!document.querySelector('#mono-guitar-synth-fm-controls').hidden&&"
            "configControls[30].parentElement.querySelector('output').value==='Routing 12',"
            "'The four-operator FM panel or routing label did not update');"
            "play.click();const fmStartedAt=performance.now();let fmStarted=false,fmFinished=false;"
            "let fmOutputPeak=0,fmOutputRmsDb=-120;"
            "while(performance.now()-fmStartedAt<6500){"
            "const elapsed=performance.now()-fmStartedAt;"
            "if(audioStatus.textContent.trim()==='Playing processed chain')fmStarted=true;"
            "if(fmStarted&&elapsed>450){fmOutputPeak=Math.max(fmOutputPeak,outputBar.value);"
            "const rmsText=document.querySelector('#output-rms-value')?.textContent??'';"
            "const rmsValue=Number.parseFloat(rmsText.replace(/[^0-9.+-]/g,''));"
            "if(Number.isFinite(rmsValue))fmOutputRmsDb=Math.max(fmOutputRmsDb,rmsValue)}"
            "if(fmStarted&&audioStatus.textContent.trim()==='Playback finished'){fmFinished=true;break}"
            "await new Promise(resolve=>setTimeout(resolve,50))}"
            "assert(fmStarted&&fmFinished,'Four-operator FM did not finish through the normal Play path');"
            "assert(fmOutputPeak>0.001&&fmOutputRmsDb>-45,"
            "`Four-operator FM produced no audible Play output (peak ${fmOutputPeak}, RMS ${fmOutputRmsDb} dBFS)`);"
            "return JSON.stringify({passed:true,effect:'Mono Guitar Synth',effectIndex,"
            "category:'Synth',playPath:'normal browser Play button',input:'linked prerecorded stereo guitar DI',"
            "arpeggiator:{enabled:true,steps:4,division:'Free',freeStepMs:180,"
            "gatePercent:100,semitones:[0,4,7,12]},framesSeconds:3,"
            "inputPeak,outputPeak,outputRmsDb,fourOperatorFm:{algorithm:'routing-12',"
            "operatorRatios:fmExpected.slice(32,36),operatorLevels:fmExpected.slice(36,40),"
            "feedback:fmExpected.slice(40,44),outputPeak:fmOutputPeak,outputRmsDb:fmOutputRmsDb},"
            "browserResource:{crossOriginIsolated:Boolean(window.crossOriginIsolated),effectStateBytes:wasmStateBytes,...monoResource},"
            "meterObservations:observations,playbackStatus:audioStatus.textContent.trim()})"
            "})()"
        )
        try:
            result, stderr = run_chrome_page(
                chrome, user_data, url, temp_dir / "chrome-stderr.log",
                mono_guitar_synth_arpeggiator_expression
                if mono_guitar_synth_arpeggiator_only else
                None if convolution_ir_multichannel_only or convolution_ir_aiff_only or convolution_ir_opus_only or volume_pan_only or stereo_filter_only or stereo_panner_only or
                step_tremolo_only or
                fractal_bias_trem_only or vibratone_only or rotary_tone_only
                or uni_verse_vibe_only
                or mercator_distortion_only
                or four_osc_only or poly_detune_only or fractal_poly_pitch_only
                or fractal_pitch_global_mix_only
                or fender_pedal_shifter_only or fender_pedal_detune_only
                or fractal_diatonic_custom_scale_only
                or fractal_resonator_input_gain_only
                or fractal_surround_delay_only or fractal_plex_verb_only
                or project_shimmer_verb_only or xr1_wow_flutter_only
                or mice_distortion_only
                or treble_booster_only
                or reel_distorted_only
                or brit_viceroy_only
                or three_band_drive_only
                or greer_lightspeed_only
                or grunt_boost_only
                or twelve_string_doubler_only
                or audio_driven_synth_only
                or tone_master_tube_bias_tremolo_only
                or spectral_reverb_only
                or chamber_reverb_only
                or dattorro_reverb_only
                or ladder_filter_only
                or stereo_harmonic_tremolo_only
                or ratchet_only or effect_switch_continuity_only or tone_tilt_only
                or global_input_stage_only
                or nam_model_worklet_only or de_esser_voice_only
                or prime_vocal_guide_voice_only
                or session_recorder_only
                or nonlinear_reverb_only
                or glooper_only or phrase_looper_only or shuffling_looper_only
                or cabinet_ir_filters_only
                or crisscross_delay_only or multiband_compressor_only or bass_rack_only
                or compressor_gain_reduction_only
                or pedal_compressor_sidechain_only
                or optical_compressor_sidechain_only
                or fet_compressor_sidechain_only
                or pick_burst_only
                or rhythm_tap_delay_only
                or fractal_multitap_capacity_only
                or fractal_flanger_lfo_random_only
                else stereo_tape_echo_expression,
                timeout_seconds=180 if nam_model_worklet_only else
                    60 if de_esser_voice_only or prime_vocal_guide_voice_only else
                    60 if shuffling_looper_only or gate_expander_only or convolution_ir_opus_only or
                    treble_booster_only or reel_distorted_only or
                    brit_viceroy_only or
                    three_band_drive_only or
                    adaptive_noise_reducer_only or fractal_resonator_input_gain_only or
                    fractal_multitap_capacity_only else 360,
                post_test_report_key=(
                    "monoGuitarSynthArpeggiator"
                    if mono_guitar_synth_arpeggiator_only else
                    "pickBurst"
                    if pick_burst_only else
                    "multitapGlobalMix"
                    if fractal_multitap_capacity_only else "stereoTapeEcho"
                ),
                fake_audio_capture_path=input_path if session_recorder_only else None,
                audio_file_path=input_path if mono_guitar_synth_arpeggiator_only else None,
            )
        finally:
            server.shutdown()
            server.server_close()
            server_thread.join(timeout=2)
            LocalWebHandler.test_files = {}
        if result.get("status") != "passed":
            detail = result.get("text", "")
            requests = ", ".join(LocalWebHandler.request_paths)
            raise SystemExit(
                "Headless browser test failed: "
                + (detail or f"status={result.get('status', 'missing')}")
                + f"\nBrowser GET paths: {requests or '(none)'}"
                + ("\n" + stderr if stderr else "")
            )
        report = json.loads(result.get("text", "{}"))
        if headrush_drop_tune_only:
            drop = report.get("dropTune", {})
            if drop.get("effectId") != 22 or drop.get("playCaptures") != 2:
                raise SystemExit("Missing Drop Tune endpoint captures")
        if fender_phaser_90_tap_division_only:
            phaser = report.get("phaserTapDivision", {})
            if phaser.get("effectId") != 18 or phaser.get("playCaptures") != 6:
                raise SystemExit("Missing six Phaser Tap Division playback captures")
        if mono_guitar_synth_arpeggiator_only:
            report["monoGuitarSynthArpeggiator"] = result.get(
                "monoGuitarSynthArpeggiator"
            )
        if de_esser_voice_only or prime_vocal_guide_voice_only:
            report["voiceFixture"] = voice_fixture_info
        if fractal_multitap_capacity_only:
            print("Focused Multi-Delay 2,000 ms browser/WASM UI and local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        if de_esser_voice_only:
            print("Focused De-Esser browser/WASM Play check passed with a local MIR-1K voice excerpt.")
            print(json.dumps(report, indent=2))
        elif prime_vocal_guide_voice_only:
            print("Focused Prime Vocal Harmony guide browser/WASM Play check passed with a local MIR-1K voice excerpt.")
            print(json.dumps(report, indent=2))
        elif nam_model_worklet_only:
            print("Focused production NAM AudioWorklet local-guitar load, processing, enable/bypass, no-gap, and memory smoke passed.")
            print(json.dumps(report, indent=2))
        if studio_pan_delay_only:
            print("Focused Studio Pan Delay browser/WASM local-guitar modulation and spillover smoke passed.")
            print(json.dumps(report, indent=2))
        elif fractal_plex_verb_only:
            print("Focused project Feedback Reverb browser/WASM local-guitar Play and reset smoke passed.")
            print(json.dumps(report, indent=2))
        elif hall_reverb_ducking_only:
            print("Focused Hall Reverb Size, wet-ducking, browser/WASM local-guitar Play, control serialization, and tail smoke passed.")
            print(json.dumps(report, indent=2))
        elif hall_reverb_mod_depth_only:
            print("Focused Hall Reverb Mod Depth browser/WASM local-guitar Play, serialization, output-change, and fixed-state checks passed.")
            print(json.dumps(report, indent=2))
        elif room_reverb_tail_modes_only:
            print("Focused Room Reverb Off/Hold/Stack/Gated browser/WASM local-guitar Play checks passed.")
            print(json.dumps(report, indent=2))
        elif project_shimmer_verb_only:
            print("Focused project Shimmer Verb browser/WASM local-guitar Play, capture, and reset smoke passed (no Fractal DSP/sound parity claim).")
            print(json.dumps(report, indent=2))
        elif xr1_wow_flutter_only:
            print("Focused XR1 Wow Flutter browser/WASM local-guitar Play, modulation, and memory smoke passed (no XR1 DSP/sound parity claim).")
            print(json.dumps(report, indent=2))
        elif mice_distortion_only:
            print("Focused project-authored Mice Distortion browser/WASM local-guitar Play, control, and memory smoke passed (no XR1/RAT DSP or sound parity claim).")
            print(json.dumps(report, indent=2))
        elif treble_booster_only:
            print("Focused project-authored Treble Booster browser/WASM local-guitar Play, control, and memory smoke passed (no XRecer/Rangemaster DSP or sound parity claim).")
            print(json.dumps(report, indent=2))
        elif reel_distorted_only:
            print("Focused project-authored Reel Distorted browser/WASM local-guitar Play, switching, control, and memory smoke passed (no Helix Stadium DSP or sound parity claim).")
            print(json.dumps(report, indent=2))
        elif brit_viceroy_only:
            print("Focused project-authored Brit Viceroy browser/WASM local-Guitar-TECHS Play, control, live on/off continuity, and memory smoke passed (no Line 6/Marshall DSP, circuit, or sound parity claim).")
            print(json.dumps(report, indent=2))
        elif three_band_drive_only:
            if os.environ.get("TABLETFX_THREE_BAND_DRIVE_CABINET_IR_ONLY") == "1":
                print("Focused local Three-Band Drive cabinet FIR WAV import, fresh WASM chain, prerecorded-guitar output, and live-switching smoke passed.")
            else:
                print("Focused project-authored Three-Band Drive browser/WASM local-Guitar-TECHS Play, parameter, live on/off continuity, memory, and callback-budget smoke passed (no ToneGrid TRI-DRIVE DSP/sound parity claim).")
            print(json.dumps(report, indent=2))
        elif greer_lightspeed_only:
            print("Focused project-authored Lightspeed browser/WASM local-guitar Play, control, and memory smoke passed (no Greer/Fender DSP or sound parity claim).")
            print(json.dumps(report, indent=2))
        elif grunt_boost_only:
            print("Focused project-authored Grunt Boost browser/WASM local-guitar Play, neutral-default, control, and memory smoke passed (no Fender DSP or sound parity claim).")
            print(json.dumps(report, indent=2))
        elif twelve_string_doubler_only:
            print("Focused project-authored Twelve-String Doubler browser/WASM local-guitar Play, control, and memory smoke passed (no Line 6 DSP/sound parity claim).")
            print(json.dumps(report, indent=2))
        elif mono_guitar_synth_arpeggiator_only:
            print("Focused Mono Guitar Synth arpeggiator browser/WASM Play output test passed with the linked prerecorded guitar DI.")
            print(json.dumps(report, indent=2))
        elif audio_driven_synth_only:
            print("Focused project-authored Audio-Driven Synth Filter browser/WASM local-guitar Play, parameter, and memory smoke passed (no oscillator tracking or vendor DSP/sound parity claim).")
            print(json.dumps(report, indent=2))
        elif fractal_flanger_lfo_random_only:
            print("Focused project-authored Random Flanger LFO browser/WASM local-guitar Play/capture smoke passed.")
            print(json.dumps(report, indent=2))
        elif tone_master_tube_bias_tremolo_only:
            print("Focused project-authored Tube Bias Tremolo browser/WASM local-guitar Play, control, and memory smoke passed (no Fender DSP/sound parity claim).")
            print(json.dumps(report, indent=2))
        elif spectral_reverb_only:
            print("Focused project-authored Spectral Reverb browser/WASM local-guitar Play, control, and memory smoke passed (no Fender DSP/sound parity claim).")
            print(json.dumps(report, indent=2))
        elif chamber_reverb_only:
            print("Focused project-authored Chamber Reverb browser/WASM local-guitar Play, control, and memory smoke passed (no vendor DSP/sound parity claim).")
            print(json.dumps(report, indent=2))
        elif dattorro_reverb_only:
            print("Focused project-authored Dattorro Reverb browser/WASM local Guitar-TECHS DI Play, controls, tail, switch continuity, and memory smoke passed.")
            print(json.dumps(report, indent=2))
        elif ladder_filter_only:
            print("Focused project-authored Ladder Filter browser/WASM local-guitar Play, parameter, reset, and memory smoke passed.")
            print(json.dumps(report, indent=2))
        elif cabinet_ir_filters_only:
            print("Focused XR1 Cabinet IR HPF/LPF browser/WASM local-guitar Play and capture smoke passed.")
            print(json.dumps(report, indent=2))
        elif fast_hard_gate_only:
            print("Focused Fast Hard Gate browser/WASM local-guitar Play and reset smoke passed.")
            print(json.dumps(report, indent=2))
        elif noise_gate_sidechain_only:
            print("Focused Noise Gate synchronized-detector browser/WASM local-guitar Play and capture smoke passed.")
            print(json.dumps(report, indent=2))
        elif pedal_compressor_sidechain_only:
            print("Focused project-authored Pedal Compressor External Right browser/WASM local Guitar-TECHS DI Play/capture smoke passed (no Line 6 routing, DSP, or sound parity claim).")
            print(json.dumps(report, indent=2))
        elif optical_compressor_sidechain_only:
            print("Focused project-authored Optical Compressor External Right browser/WASM local Guitar-TECHS DI Play/capture smoke passed (no Line 6 routing, DSP, or sound parity claim).")
            print(json.dumps(report, indent=2))
        elif fet_compressor_sidechain_only:
            print("Focused project-authored FET Compressor External Right browser/WASM local Guitar-TECHS DI Play/capture smoke passed (no Line 6 routing, DSP, or sound parity claim).")
            print(json.dumps(report, indent=2))
        elif gate_expander_only:
            print("Focused project-authored Gate/Expander browser/WASM local-guitar Play, picker, parameter, and lazy-memory smoke passed.")
            print(json.dumps(report, indent=2))
        elif adaptive_noise_reducer_only:
            print("Focused project-authored Adaptive Mains Hum Reducer browser/WASM local-guitar Play, picker, hum-reduction, and lazy-memory smoke passed.")
            print(json.dumps(report, indent=2))
        elif muff_fuzz_only:
            print("Focused project-authored Two-Stage Fuzz browser/WASM local-guitar Play and capture smoke passed.")
            print(json.dumps(report, indent=2))
        elif glooper_only:
            print("Focused project-authored two-lane Glooper browser/WASM prerecorded-guitar Play and capture smoke passed.")
            print(json.dumps(report, indent=2))
        elif shuffling_looper_only:
            print("Focused project-authored Shuffling Looper one-switch transport browser/WASM local-guitar smoke passed.")
            print(json.dumps(report, indent=2))
        elif deluxe_looper_only:
            print("Focused project-authored Deluxe Looper browser/WASM -50 dB overdub and prerecorded-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif phrase_looper_only:
            print("Focused project-authored Phrase Looper Doubler Level/Half Time/Double/Cut browser/WASM local Guitar-TECHS DI Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif volume_pan_only:
            print("Focused Volume/Pan browser/WASM Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif stereo_panner_only:
            print("Focused Stereo Panner browser/WASM prerecorded-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif stereo_crossover_only:
            print("Focused Stereo Crossover browser/WASM prerecorded-guitar Play and native parity passed.")
            print(json.dumps(report, indent=2))
        elif stereo_filter_only:
            print("Focused Stereo Filter browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif stadium_dynamics_sidechain_only:
            print("Focused Stadium Dynamics sidechain browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif stadium_tap_phaser_only:
            print("Focused Stadium TAP-to-Phaser browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif stadium_tap_chorus_only:
            print("Focused Stadium TAP-to-Chorus browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif step_tremolo_only:
            print("Focused Step Tremolo browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif fractal_bias_trem_only:
            print("Focused Bias Trem browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif vibratone_only:
            print("Focused Vibratone browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif rotary_tone_only:
            print("Focused Rotary Speaker Tone browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif uni_verse_vibe_only:
            print("Focused Uni-Verse Vibe browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif four_osc_only:
            print("Focused Line 6 4 OSC Generator browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif poly_detune_only:
            print("Focused Line 6 Poly Detune browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif fractal_poly_pitch_only:
            print("Focused project-authored Poly Pitch range/output-level browser/WASM local-guitar Play test passed.")
            print(json.dumps(report, indent=2))
        elif fractal_pitch_global_mix_only:
            print("Focused Fractal-family Pitch Global Mix browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif fractal_global_mix_additional_only:
            print("Focused Fractal Plex/Ten-Tap/Reverb Global Mix browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif fender_pedal_shifter_only:
            print("Focused Fender-inspired Pedal Shifter browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif fender_pedal_detune_only:
            print("Focused Fender-inspired Pedal Detune browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif fractal_diatonic_custom_scale_only:
            print("Focused Fractal-family custom-scale browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif fractal_custom_shifter_only:
            print("Focused project-authored Custom Shifter browser/WASM local-guitar Play and capture passed.")
            print(json.dumps(report, indent=2))
        elif fractal_plex_detune_only:
            print("Focused Fractal Plex Detune/Shift browser/WASM local-guitar Play and Granule Length capture passed.")
            print(json.dumps(report, indent=2))
        elif fractal_plex_time_lfo_only:
            print("Focused Fractal Plex Delay time-LFO browser/WASM local-guitar Play capture passed.")
            print(json.dumps(report, indent=2))
        elif volume_pedal_only:
            print("Focused Volume Pedal browser/WASM local-guitar mute and toe playback smoke passed.")
            print(json.dumps(report, indent=2))
        elif mercator_distortion_only:
            print("Focused Three-Stage Distortion browser/WASM prerecorded-guitar Play/reset and timing smoke passed.")
            print(json.dumps(report, indent=2))
        elif formant_control_lfo_only:
            print("Focused Formant Control LFO browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif fractal_resonator_input_gain_only:
            print("Focused Fractal-family Resonator Input Gain browser/WASM prerecorded-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif fractal_resonator_effect_only:
            print("Focused Fractal Resonator Global Mix browser/WASM prerecorded-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
            print("Focused browser resource and maximum-IR report:")
            print(json.dumps(result.get("stereoTapeEcho", {}), indent=2))
        elif fractal_three_voice_synth_mix_only:
            print("Focused Fractal Three-Voice Synth Mix browser/WASM prerecorded-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif sweep_delay_only:
            print("Focused Sweep Delay ID42 browser/WASM local-guitar Play and native comparison passed.")
            print(json.dumps(report, indent=2))
        elif fractal_surround_delay_only:
            print("Focused Fractal Surround Delay Global Mix browser/WASM local-guitar Play smoke passed.")
            print(json.dumps(report, indent=2))
        elif rhythm_tap_delay_only:
            print("Focused project-authored Rhythm Tap Delay browser/WASM local-guitar Learn and Play smoke passed (no Fractal DSP/sound parity claim).")
            print(json.dumps(report, indent=2))
        elif pitch_sequence_glide_only:
            print("Focused Pitch Sequence Glide browser/WASM local-guitar Play/reset regression passed.")
            print(json.dumps(report, indent=2))
        else:
            print("Browser/native chain comparison passed.")
            print(json.dumps(report, indent=2))
            print("Stereo Tape Echo and C-Verb browser/WASM checks passed.")
        if "stereoTapeEcho" in result:
            print(json.dumps(result["stereoTapeEcho"], indent=2))


def inspect_web_build_path() -> None:
    path = ROOT / "scripts" / "web.py"
    lines = path.read_text(encoding="utf-8").splitlines()
    tokens = ("stereo_filter", "exported_functions", "source_files", "sources =", "source =")
    matched = [index for index, line in enumerate(lines)
               if any(token in line.lower() for token in tokens)]
    print(f"===== {path.relative_to(ROOT)} ({len(matched)} matching lines) =====")
    windows: list[tuple[int, int]] = []
    for index in matched:
        start, end = max(0, index - 3), min(len(lines), index + 4)
        if windows and start <= windows[-1][1]:
            windows[-1] = (windows[-1][0], max(windows[-1][1], end))
        else:
            windows.append((start, end))
    for start, end in windows[:20]:
        print(f"--- lines {start + 1}-{end} ---")
        for index in range(start, end):
            print(f"{index + 1:4}: {lines[index]}")


def inspect_web_smoke_path() -> None:
    path = ROOT / "web" / "app.js"
    lines = path.read_text(encoding="utf-8").splitlines()
    tokens = ("selftest", "runVolumePanBrowserSmokeTest", "runStereoFilterBrowserSmokeTest",
              "focusedReport", "volumePanSmoke", "stepTremoloSmoke", "__tabletFx")
    matched = [index for index, line in enumerate(lines)
               if any(token.lower() in line.lower() for token in tokens)]
    print(f"===== {path.relative_to(ROOT)} ({len(matched)} matching lines) =====")
    windows: list[tuple[int, int]] = []
    for index in matched:
        start, end = max(0, index - 4), min(len(lines), index + 5)
        if windows and start <= windows[-1][1]:
            windows[-1] = (windows[-1][0], max(windows[-1][1], end))
        else:
            windows.append((start, end))
    for start, end in windows[:30]:
        print(f"--- lines {start + 1}-{end} ---")
        for index in range(start, end):
            print(f"{index + 1:4}: {lines[index]}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deformer-root", type=Path)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--port", type=int, default=8001)
    parser.add_argument("--review-url", default="http://127.0.0.1:8000/web/")
    parser.add_argument("--review-output", type=Path,
                        default=Path("/tmp/multifx-ui-review-pending.png"))
    parser.add_argument("--review-width", type=int, default=1365)
    parser.add_argument("--review-height", type=int, default=900)
    parser.add_argument("--review-mobile", choices=("true", "false"), default="false")
    parser.add_argument("--review-selector", default="")
    parser.add_argument("--review-tab-start-selector", default="")
    parser.add_argument("--review-tab-count", type=int, default=0)
    parser.add_argument("--review-focus-selector", default="")
    parser.add_argument("--review-disclosure-selector", default="")
    parser.add_argument("--review-dismiss-selector", default="")
    parser.add_argument("--review-wait-selector", default="")
    parser.add_argument("--capture-test-review", action="store_true")
    parser.add_argument("action", choices=(
        "bootstrap-toolchain", "verify-toolchain", "build", "serve", "test",
        "capture-ui-review", "test-source-keys",
        "test-practice-loop", "test-practice-loop-keyboard", "test-practice-loop-route", "test-ui-workspace", "test-active-rig-switch",
        "test-preset-navigation", "test-scene-switches", "test-scene-performance", "test-workspace-route", "test-scene-mapping", "test-scene-keyboard", "test-scene-assignment-keyboard", "test-scene-library-keyboard", "test-scene-save-load-keyboard",
        "test-practice-position", "test-rig-trim", "test-rig-volume", "test-rig-gate", "test-rig-pedal-comp", "test-rig-studio", "test-rig-optical", "test-rig-fet",
        "test-rig-swell", "test-rig-rotary", "test-rig-ring", "test-rig-slicer", "test-rig-step-filter", "test-rig-notch", "test-rig-spectral", "test-rig-chamber", "test-rig-dattorro", "test-rig-formant", "test-rig-resonator", "test-rig-crusher", "test-rig-mbc", "test-rig-reverse", "test-rig-ducking", "test-rig-modulated", "test-rig-memory", "test-rig-small-hall", "test-rig-large-hall", "test-rig-studio-delay", "test-rig-texture", "test-rig-inline", "test-rig-catalog", "test-rig-handoff", "test-rig-load", "test-rig-tuner", "test-rig-boost", "test-rig-treble", "test-rig-mice", "test-rig-overdrive", "test-rig-mid-overdrive", "test-rig-high-gain", "test-rig-round-fuzz", "test-rig-soft-drive", "test-rig-tremolo", "test-rig-chorus", "test-rig-flanger", "test-rig-phaser", "test-rig-vibrato", "test-rig-peq", "test-rig-digital-delay", "test-rig-poly-pitch", "test-rig-guitar-eq", "test-rig-bass-eq", "test-rig-shelf-tilt", "test-rig-room", "test-rig-hall-reverb", "test-rig-plate", "test-rig-spring", "test-rig-filtered", "test-rig-sweep", "test-rig-dimension", "test-rig-triple", "test-rig-fourband", "test-rig-diatonic", "test-rig-arp", "test-rig-monosynth", "test-rig-note", "test-rig-grain", "test-rig-pitch-feedback", "test-rig-sustain", "test-rig-shimmer", "test-rig-convolution", "test-rig-five-eq", "test-rig-phrase", "test-rig-enhancer", "test-rig-resonant-delay", "test-rig-harmonic", "test-rig-autoswell", "test-rig-shuffle", "test-rig-tentap", "test-rig-autopan", "test-rig-megatap", "test-rig-deesser", "test-rig-dual", "test-rig-vibe", "test-rig-multidelay", "test-rig-porta", "test-rig-pseq", "test-rig-rhythm", "test-rig-plex", "test-rig-celestial", "test-rig-tri", "test-rig-cloud", "test-rig-merc", "test-rig-tzf", "test-rig-octo", "test-rig-am", "test-rig-tape", "test-rig-tape-save", "test-rig-ofuzz", "test-rig-ofuzz-save", "test-rig-ofuzz-recovery", "test-rig-xvr", "test-rig-xvr-save", "test-rig-xvr-recovery", "test-rig-rbd", "test-rig-rbd-save", "test-rig-rbd-recovery", "test-rig-rbb", "test-rig-rbb-save", "test-rig-rbb-recovery", "test-rig-ash", "test-rig-ash-save", "test-rig-ash-recovery", "test-rig-pan", "test-rig-pan-save", "test-rig-pan-recovery", "test-rig-hold", "test-rig-hold-save", "test-rig-hold-recovery", "test-rig-sfd-save", "test-rig-sfd-recovery", "test-rig-sfd", "test-rig-vp", "test-rig-vp-save", "test-rig-vp-recovery", "test-rig-sfilter", "test-rig-sfilter-save", "test-rig-sfilter-recovery", "test-rig-strem-persist", "test-rig-strem-persist-save", "test-rig-strem-persist-recovery", "test-rig-dlp-persist", "test-rig-dlp-persist-save", "test-rig-dlp-persist-recovery", "test-rig-outgain", "test-rig-peak", "test-rig-sf", "test-rig-strem", "test-rig-dlp", "test-rig-cpd", "test-rig-cir", "test-rig-odiv", "test-rig-dtake", "test-rig-eqfive", "test-rig-optrem", "test-rig-btrem", "test-rig-vibra", "test-rig-uvibe", "test-rig-osc4", "test-rig-pdet", "test-rig-heel", "test-rig-mutant", "test-rig-fchr", "test-rig-xeq", "test-rig-speq", "test-rig-fdh", "test-rig-c3d", "test-rig-fsd", "test-rig-prm", "test-rig-frs", "test-rig-ess", "test-rig-euc", "test-rig-drm", "test-rig-flr", "test-rig-tsf", "test-rig-tlp", "test-rig-ldr", "test-rig-rat", "test-rig-nlr", "test-rig-hsp", "test-rig-dbl", "test-rig-cex", "test-rig-ccx", "test-rig-tes", "test-rig-acs", "test-rig-pbx", "test-rig-elv", "test-rig-rrv", "test-rig-bpp", "test-rig-csh", "test-rig-pbd", "test-rig-fbk", "test-rig-shv", "test-rig-tsd", "test-rig-tbt", "test-rig-mbd", "test-rig-bas", "test-rig-cuts", "test-rig-wah", "test-rig-replace", "test-rig-order", "test-rig-copy-order", "test-rig-export", "test-rig-recovery", "test-rig-saved", "test-rig-drive-preset", "test-rig-capture-fir", "test-rig-capture", "test-rig-scene-share", "test-rig-scene-drives", "test-rig-move", "test-rig-drag", "test-rig-scene-order", "test-source-level", "test-source-stereo",
        "test-rig-cpd-persist", "test-rig-cpd-persist-save",
        "test-rig-cpd-persist-recovery",
        "serve-deformer", "test-deformer-practice", "test-deformer-practice-review",
        "test-deformer-practice-clear", "test-deformer-practice-clear-review",
        "test-deformer-practice-unavailable-review", "test-deformer-practice-retry-review",
        "test-deformer-practice-startup-recovery-review",
        "test-guitar-graphic-eq",
        "test-jam-fretboard",
        "test-nam-inspector",
        "web-test-nam-runtime-probe",
        "web-test-nam-runtime-audio-worklet-probe",
        "test-nam-chain",
        "test-nam-model-worklet",
        "test-jam-tracks",
        "test-jam-catalogue",
        "test-onboarding",
        "test-pedal-skins",
        "test-diagnostics",
        "test-scene-share",
        "test-preset-share",
        "test-linux-browser-preset-share",
        "test-preset-library",
        "test-preset-stage-editor",
        "test-session-project-store",
        "test-session-project-editor",
        "test-midi-controller",
        "test-learn-notebook",
        "test-tone-tilt", "test-tone-tilt-switch",
        "test-enhancer-adt", "test-enhancer-adt-switch",
        "test-five-band-eq",
        "test-volume-pan", "test-volume-pedal", "test-stereo-filter", "test-stereo-panner",
        "test-stereo-crossover",
        "test-convolution-ir-multichannel",
        "test-convolution-ir-aiff",
        "test-convolution-ir-opus",
        "test-essex-vibe",
        "test-mercator-distortion",
        "test-stadium-delay-trails",
        "test-stadium-dynamics-sidechain",
        "test-stadium-tap-phaser",
        "test-stadium-tap-chorus",
        "test-formant-control-lfo",
        "test-headrush-drop-tune",
        "test-headrush-phase-invert",
        "test-prime-block-mix",
        "test-fender-stereo-flanger-phase",
        "test-fender-flanger-tap-division",
        "test-fender-phaser-90-tap-division",
        "test-prime-global-eq",
        "test-prime-rig-width",
        "test-xr1-global-output-eq",
        "test-prime-bbd-delay", "test-feedbacker",
        "test-fractal-chorus-tempo",
        "test-fractal-global-mix-chorus",
        "test-fractal-global-mix-flanger",
        "test-fractal-flanger-lfo-saw",
        "test-fractal-flanger-lfo-random",
        "test-pitch-sequence-glide",
        "test-fender-tremolo-controls",
        "test-fender-tremolo-lfo-clip",
        "test-fractal-tremolo-ducking",
        "test-fractal-tremolo-start-phase",
        "test-fender-tremolo-duty-cycle",
        "test-fender-harmonic-tremolo-mode",
        "test-fractal-tzf-auto",
        "test-mutant-filter", "test-step-tremolo",
        "test-fractal-bias-trem",
        "test-fender-vibratone",
        "test-rotary-tone",
        "test-fender-universe-vibe",
        "test-line6-four-osc-generator",
        "test-line6-poly-detune",
        "test-fractal-poly-pitch-range",
        "test-fractal-pitch-global-mix",
        "test-fractal-global-mix-additional",
        "test-fender-pedal-shifter",
        "test-fender-pedal-detune",
        "test-fractal-diatonic-custom-scale",
        "test-fractal-chromatic-pitch",
        "test-fractal-chromatic-pitch-bypass",
        "test-fractal-diatonic-harmonizer",
        "test-fractal-custom-shifter",
        "test-fractal-plex-detune",
        "test-fractal-plex-time-lfo",
        "test-fractal-resonator-input-gain",
        "test-fractal-resonator",
        "test-fractal-three-voice-synth-mix",
        "test-fractal-multitap-global-mix",
        "test-fractal-multitap-capacity",
        "test-fractal-phaser-global-mix",
        "inspect-build-path", "inspect-smoke-path",
        "test-sweep-delay",
        "test-fractal-global-mix-delay",
        "test-standard-delay-range",
        "test-standard-delay-stereo-wet-width",
        "test-delay-tap-tempo",
        "test-project-tap-tempo",
        "test-rhythm-tap-delay",
        "test-fractal-surround-delay",
        "test-fractal-megatap-global-mix",
        "test-euclidean-delay",
        "test-studio-pan-delay",
        "test-synth-texture-reverb",
        "test-prime-drum-machine",
        "test-fast-hard-gate",
        "test-noise-gate-sidechain",
        "test-gate-expander",
        "test-adaptive-noise-reducer",
        "test-fractal-plex-verb",
        "test-project-shimmer-verb",
        "test-celestial-reverb",
        "test-xr1-wow-flutter",
        "test-mice-distortion",
        "test-treble-booster",
        "test-reel-distorted",
        "test-brit-viceroy",
        "test-three-band-drive",
        "test-greer-lightspeed",
        "test-grunt-boost",
        "test-twelve-string-doubler",
        "test-audio-driven-synth",
        "test-mono-guitar-synth-arpeggiator",
        "test-tone-master-tube-bias-tremolo",
        "test-spectral-reverb",
        "test-chamber-reverb",
        "test-dattorro-reverb",
        "test-xr1-cabinet-ir-filters",
        "test-cabinet-ir-library",
        "test-muff-fuzz",
        "test-glooper",
        "test-shuffling-looper",
        "test-deluxe-looper",
        "test-phrase-looper",
        "test-fractal-ladder-filter",
        "test-stereo-harmonic-tremolo",
        "test-ratchet",
        "test-effect-switch-continuity",
        "test-global-input-stage",
        "test-mbc-peak-maximize-scene",
        "test-session-recorder",
        "test-multi-delay-echo-drive",
        "test-nonlinear-reverb",
        "test-heliosphere-delay",
        "test-dynamic-bloom",
        "test-crystal-echoes",
        "test-crisscross-delay",
        "test-tesselator-delay",
        "test-acoustic-simulator",
        "test-de-esser-voice",
        "test-prime-vocal-guide-voice",
        "test-bass-attack-softener",
        "test-pick-burst",
        "test-poly-sustain",
        "test-porta-box424",
        "test-prime-eleven-reverb",
        "test-plate-reverb",
        "test-spring-reverb",
        "test-hall-reverb-ducking",
        "test-hall-reverb-dispersion",
        "test-hall-reverb-mod-depth",
        "test-room-reverb-tail-modes",
        "test-room-reverb-freeze",
        "test-reverse-reverb",
        "test-barber-pole-phaser",
        "test-multiband-compressor",
        "test-bass-rack",
        "test-compressor-gain-reduction",
        "test-pedal-compressor-sidechain",
        "test-optical-compressor-sidechain",
        "test-fet-compressor-sidechain",
    ))
    args = parser.parse_args()
    action = args.action
    if action == "bootstrap-toolchain":
        bootstrap_toolchain()
    elif action == "verify-toolchain":
        verify_toolchain()
    elif action == "serve":
        serve_web()
    elif action == "test-source-keys":
        with ThreadingHTTPServer(("127.0.0.1", 0), SourceReviewHandler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                capture_ui_review(f"http://127.0.0.1:{server.server_port}/web/", args.review_output,
                                  args.review_width, args.review_height, mobile=args.review_mobile == "true",
                                  dismiss_selector="#first-run-audio-setup-dismiss", source_keys=True)
            finally:
                server.shutdown()
                thread.join(timeout=5)
    elif action == "capture-ui-review":
        capture_ui_review(args.review_url, args.review_output,
                          args.review_width, args.review_height, args.review_selector,
                          args.review_dismiss_selector, args.review_wait_selector,
                          args.review_mobile == "true")
    elif action == "test":
        browser_test()
    elif action == "test-practice-loop":
        practice_loop_browser_test()
    elif action == "test-practice-loop-keyboard":
        switch_browser_test(
            "practice-loop-keyboard",
            review_output=args.review_output if args.capture_test_review else None,
            review_width=args.review_width,
            review_height=args.review_height,
            review_mobile=args.review_mobile == "true",
            review_selector=args.review_selector,
        )
    elif action == "test-ui-workspace":
        ui_workspace_browser_test()
    elif action in (
        "test-rig-cpd-persist", "test-rig-cpd-persist-save",
        "test-rig-cpd-persist-recovery",
    ):
        switch_browser_test(
            action.removeprefix("test-"),
            review_output=args.review_output if args.capture_test_review else None,
            review_width=args.review_width,
            review_height=args.review_height,
            review_mobile=args.review_mobile == "true",
            review_selector=args.review_selector,
        )
    elif action in ("test-active-rig-switch", "test-scene-switches", "test-scene-performance", "test-scene-keyboard", "test-scene-assignment-keyboard", "test-scene-library-keyboard", "test-scene-save-load-keyboard",
                    "test-workspace-route", "test-practice-loop-route", "test-scene-mapping", "test-practice-position", "test-rig-trim", "test-rig-volume",
                    "test-rig-gate", "test-rig-pedal-comp", "test-rig-studio", "test-rig-optical", "test-rig-fet",
                    "test-rig-swell", "test-rig-rotary", "test-rig-ring", "test-rig-slicer", "test-rig-step-filter", "test-rig-notch", "test-rig-spectral", "test-rig-chamber", "test-rig-dattorro", "test-rig-formant", "test-rig-resonator", "test-rig-crusher", "test-rig-mbc", "test-rig-reverse", "test-rig-ducking", "test-rig-modulated", "test-rig-memory", "test-rig-small-hall", "test-rig-large-hall", "test-rig-studio-delay", "test-rig-texture", "test-rig-inline", "test-rig-catalog", "test-rig-handoff", "test-rig-load", "test-rig-tuner", "test-rig-boost", "test-rig-treble", "test-rig-mice", "test-rig-overdrive", "test-rig-mid-overdrive", "test-rig-high-gain", "test-rig-round-fuzz", "test-rig-soft-drive", "test-rig-tremolo", "test-rig-chorus", "test-rig-flanger", "test-rig-phaser", "test-rig-vibrato", "test-rig-peq", "test-rig-digital-delay", "test-rig-poly-pitch", "test-rig-guitar-eq", "test-rig-bass-eq", "test-rig-shelf-tilt", "test-rig-room", "test-rig-hall-reverb", "test-rig-plate", "test-rig-spring", "test-rig-filtered", "test-rig-sweep", "test-rig-dimension", "test-rig-triple", "test-rig-fourband", "test-rig-diatonic", "test-rig-arp", "test-rig-monosynth", "test-rig-note", "test-rig-grain", "test-rig-pitch-feedback", "test-rig-sustain", "test-rig-shimmer", "test-rig-convolution", "test-rig-five-eq", "test-rig-phrase", "test-rig-enhancer", "test-rig-resonant-delay", "test-rig-harmonic", "test-rig-autoswell", "test-rig-shuffle", "test-rig-tentap", "test-rig-autopan", "test-rig-megatap", "test-rig-deesser", "test-rig-dual", "test-rig-vibe", "test-rig-multidelay", "test-rig-porta", "test-rig-pseq", "test-rig-rhythm", "test-rig-plex", "test-rig-celestial", "test-rig-tri", "test-rig-cloud", "test-rig-merc", "test-rig-tzf", "test-rig-octo", "test-rig-am", "test-rig-tape", "test-rig-tape-save", "test-rig-ofuzz", "test-rig-ofuzz-save", "test-rig-ofuzz-recovery", "test-rig-xvr", "test-rig-xvr-save", "test-rig-xvr-recovery", "test-rig-rbd", "test-rig-rbd-save", "test-rig-rbd-recovery", "test-rig-rbb", "test-rig-rbb-save", "test-rig-rbb-recovery", "test-rig-ash", "test-rig-ash-save", "test-rig-ash-recovery", "test-rig-pan", "test-rig-pan-save", "test-rig-pan-recovery", "test-rig-hold", "test-rig-hold-save", "test-rig-hold-recovery", "test-rig-sfd-save", "test-rig-sfd-recovery", "test-rig-sfd", "test-rig-vp", "test-rig-vp-save", "test-rig-vp-recovery", "test-rig-sfilter", "test-rig-sfilter-save", "test-rig-sfilter-recovery", "test-rig-strem-persist", "test-rig-strem-persist-save", "test-rig-strem-persist-recovery", "test-rig-dlp-persist", "test-rig-dlp-persist-save", "test-rig-dlp-persist-recovery", "test-rig-outgain", "test-rig-peak", "test-rig-sf", "test-rig-strem", "test-rig-dlp", "test-rig-cpd", "test-rig-cir", "test-rig-odiv", "test-rig-dtake", "test-rig-eqfive", "test-rig-optrem", "test-rig-btrem", "test-rig-vibra", "test-rig-uvibe", "test-rig-osc4", "test-rig-pdet", "test-rig-heel", "test-rig-mutant", "test-rig-fchr", "test-rig-xeq", "test-rig-speq", "test-rig-fdh", "test-rig-c3d", "test-rig-fsd", "test-rig-prm", "test-rig-frs", "test-rig-ess", "test-rig-euc", "test-rig-drm", "test-rig-flr", "test-rig-tsf", "test-rig-tlp", "test-rig-ldr", "test-rig-rat", "test-rig-nlr", "test-rig-hsp", "test-rig-dbl", "test-rig-cex", "test-rig-ccx", "test-rig-tes", "test-rig-acs", "test-rig-pbx", "test-rig-elv", "test-rig-rrv", "test-rig-bpp", "test-rig-csh", "test-rig-pbd", "test-rig-fbk", "test-rig-shv", "test-rig-tsd", "test-rig-tbt", "test-rig-mbd", "test-rig-bas", "test-rig-cuts", "test-rig-wah", "test-rig-replace", "test-rig-order", "test-rig-copy-order", "test-rig-export", "test-rig-recovery", "test-rig-saved", "test-rig-drive-preset", "test-rig-capture-fir", "test-rig-capture", "test-rig-scene-share", "test-rig-scene-drives", "test-rig-move", "test-rig-drag", "test-rig-scene-order", "test-source-level", "test-source-stereo"):
        switch_browser_test(
            action.removeprefix("test-"),
            review_output=args.review_output if args.capture_test_review else None,
            review_width=args.review_width,
            review_height=args.review_height,
            review_mobile=args.review_mobile == "true",
            review_selector=args.review_selector,
        )
    elif action == "test-preset-navigation":
        preset_navigation_browser_test()
    elif action == "serve-deformer":
        if args.deformer_root is None or args.checkpoint is None:
            raise SystemExit(
                "serve-deformer requires --deformer-root and --checkpoint with absolute local paths."
            )
        from deformer_practice import DeFormerPracticeError, DeFormerRunner
        from deformer_web_server import serve_deformer_web

        try:
            runner = DeFormerRunner(args.deformer_root, args.checkpoint, args.device)
        except (DeFormerPracticeError, OSError, ValueError) as error:
            raise SystemExit(str(error)) from error
        serve_deformer_web(LocalWebHandler, runner, args.port)
    elif action in (
        "test-deformer-practice", "test-deformer-practice-review",
        "test-deformer-practice-clear", "test-deformer-practice-clear-review",
        "test-deformer-practice-unavailable-review", "test-deformer-practice-retry-review",
        "test-deformer-practice-startup-recovery-review",
    ):
        deformer_practice_browser_test(
            review_output=(
                args.review_output if args.capture_test_review and
                action != "test-deformer-practice" else None
            ),
            review_width=args.review_width,
            review_height=args.review_height,
            review_mobile=args.review_mobile == "true",
            review_selector=args.review_selector or "#deformer-practice-title",
            review_tab_start_selector=args.review_tab_start_selector,
            review_tab_count=args.review_tab_count,
            review_focus_selector=args.review_focus_selector,
            review_disclosure_selector=args.review_disclosure_selector,
            selftest_mode=(
                "deformer-practice-unavailable"
                if action == "test-deformer-practice-unavailable-review"
                else "deformer-practice-retry"
                if action == "test-deformer-practice-retry-review"
                else "deformer-practice-startup-recovery"
                if action == "test-deformer-practice-startup-recovery-review"
                else "deformer-practice-clear"
                if action in ("test-deformer-practice-clear", "test-deformer-practice-clear-review")
                else "deformer-practice"
            ),
        )
    elif action == "test-guitar-graphic-eq":
        browser_test(guitar_graphic_eq_only=True)
    elif action == "test-jam-fretboard":
        jam_fretboard_browser_test()
    elif action == "test-nam-inspector":
        nam_inspector_browser_test()
    elif action == "web-test-nam-runtime-probe":
        nam_runtime_browser_probe()
    elif action == "web-test-nam-runtime-audio-worklet-probe":
        nam_runtime_audio_worklet_browser_probe()
    elif action == "test-nam-chain":
        nam_chain_browser_test()
    elif action == "test-nam-model-worklet":
        browser_test(nam_model_worklet_only=True)
    elif action == "test-jam-tracks":
        jam_tracks_browser_test()
    elif action == "test-jam-catalogue":
        node = shutil.which("node")
        if node is None:
            raise SystemExit("Node.js is required for `make -s test-jam-catalogue`")
        run([node, "--test", str(ROOT / "tests" / "test_jam_catalogue.mjs")], cwd=ROOT)
    elif action == "test-onboarding":
        onboarding_browser_test()
    elif action == "test-pedal-skins":
        pedal_skins_browser_test()
    elif action == "test-diagnostics":
        diagnostics_browser_test()
    elif action == "test-scene-share":
        scene_share_browser_test()
    elif action == "test-linux-browser-preset-share":
        preset_share_browser_test(linux=True)
    elif action == "test-preset-share":
        preset_share_browser_test()
    elif action == "test-preset-library":
        preset_library_browser_test()
    elif action == "test-preset-stage-editor":
        preset_stage_editor_browser_test()
    elif action == "test-session-project-store":
        session_project_store_browser_test()
    elif action == "test-session-project-editor":
        session_project_editor_browser_test()
    elif action == "test-midi-controller":
        midi_controller_browser_test()
    elif action == "test-learn-notebook":
        learn_notebook_browser_test()
    elif action in ("test-tone-tilt", "test-tone-tilt-switch"):
        browser_test(tone_tilt_only=True, tone_tilt_switch=action == "test-tone-tilt-switch")
    elif action in ("test-enhancer-adt", "test-enhancer-adt-switch"):
        browser_test(enhancer_adt_only=True, enhancer_adt_switch=action == "test-enhancer-adt-switch")
    elif action == "test-five-band-eq":
        browser_test(five_band_eq_only=True)
    elif action == "test-volume-pedal":
        browser_test(volume_pedal_only=True)
    elif action == "test-mercator-distortion":
        browser_test(mercator_distortion_only=True)
    elif action == "test-stadium-delay-trails":
        browser_test(stadium_delay_trails_only=True)
    elif action == "test-euclidean-delay":
        browser_test(euclidean_delay_only=True)
    elif action == "test-synth-texture-reverb":
        browser_test(synth_texture_reverb_only=True)
    elif action == "test-prime-drum-machine":
        browser_test(prime_drum_machine_only=True)
    elif action == "test-fast-hard-gate":
        browser_test(fast_hard_gate_only=True)
    elif action == "test-noise-gate-sidechain":
        browser_test(noise_gate_sidechain_only=True)
    elif action == "test-pedal-compressor-sidechain":
        browser_test(pedal_compressor_sidechain_only=True)
    elif action == "test-optical-compressor-sidechain":
        browser_test(optical_compressor_sidechain_only=True)
    elif action == "test-fet-compressor-sidechain":
        browser_test(fet_compressor_sidechain_only=True)
    elif action == "test-gate-expander":
        browser_test(gate_expander_only=True)
    elif action == "test-adaptive-noise-reducer":
        browser_test(adaptive_noise_reducer_only=True)
    elif action == "test-muff-fuzz":
        browser_test(muff_fuzz_only=True)
    elif action == "test-glooper":
        browser_test(glooper_only=True)
    elif action == "test-shuffling-looper":
        browser_test(shuffling_looper_only=True)
    elif action == "test-deluxe-looper":
        browser_test(deluxe_looper_only=True)
    elif action == "test-phrase-looper":
        browser_test(phrase_looper_only=True)
    elif action == "test-fractal-plex-verb":
        browser_test(fractal_plex_verb_only=True)
    elif action == "test-project-shimmer-verb":
        browser_test(project_shimmer_verb_only=True)
    elif action == "test-celestial-reverb":
        browser_test(celestial_reverb_only=True)
    elif action == "test-xr1-wow-flutter":
        browser_test(xr1_wow_flutter_only=True)
    elif action == "test-mice-distortion":
        browser_test(mice_distortion_only=True)
    elif action == "test-treble-booster":
        browser_test(treble_booster_only=True)
    elif action == "test-reel-distorted":
        browser_test(reel_distorted_only=True)
    elif action == "test-brit-viceroy":
        browser_test(brit_viceroy_only=True)
    elif action == "test-three-band-drive":
        browser_test(three_band_drive_only=True)
    elif action == "test-greer-lightspeed":
        browser_test(greer_lightspeed_only=True)
    elif action == "test-grunt-boost":
        browser_test(grunt_boost_only=True)
    elif action == "test-twelve-string-doubler":
        browser_test(twelve_string_doubler_only=True)
    elif action == "test-audio-driven-synth":
        browser_test(audio_driven_synth_only=True)
    elif action == "test-mono-guitar-synth-arpeggiator":
        browser_test(mono_guitar_synth_arpeggiator_only=True)
    elif action == "test-tone-master-tube-bias-tremolo":
        browser_test(tone_master_tube_bias_tremolo_only=True)
    elif action == "test-spectral-reverb":
        browser_test(spectral_reverb_only=True)
    elif action == "test-chamber-reverb":
        browser_test(chamber_reverb_only=True)
    elif action == "test-dattorro-reverb":
        browser_test(dattorro_reverb_only=True)
    elif action == "test-fractal-ladder-filter":
        browser_test(ladder_filter_only=True)
    elif action == "test-stereo-harmonic-tremolo":
        browser_test(stereo_harmonic_tremolo_only=True)
    elif action == "test-ratchet":
        browser_test(ratchet_only=True)
    elif action == "test-effect-switch-continuity":
        browser_test(effect_switch_continuity_only=True)
    elif action == "test-global-input-stage":
        browser_test(global_input_stage_only=True)
    elif action == "test-mbc-peak-maximize-scene":
        browser_test(mbc_peak_maximize_scene_only=True)
    elif action == "test-session-recorder":
        browser_test(session_recorder_only=True)
    elif action == "test-multi-delay-echo-drive":
        browser_test(multi_delay_echo_drive_only=True)
    elif action == "test-nonlinear-reverb":
        browser_test(nonlinear_reverb_only=True)
    elif action == "test-heliosphere-delay":
        browser_test(heliosphere_delay_only=True)
    elif action == "test-dynamic-bloom":
        browser_test(dynamic_bloom_only=True)
    elif action == "test-crystal-echoes":
        browser_test(crystal_echoes_only=True)
    elif action == "test-crisscross-delay":
        browser_test(crisscross_delay_only=True)
    elif action == "test-tesselator-delay":
        browser_test(tesselator_delay_only=True)
    elif action == "test-acoustic-simulator":
        browser_test(acoustic_simulator_only=True)
    elif action == "test-de-esser-voice":
        browser_test(de_esser_voice_only=True)
    elif action == "test-prime-vocal-guide-voice":
        browser_test(prime_vocal_guide_voice_only=True)
    elif action == "test-bass-attack-softener":
        browser_test(bass_attack_softener_only=True)
    elif action == "test-pick-burst":
        browser_test(pick_burst_only=True)
    elif action == "test-poly-sustain":
        browser_test(poly_sustain_only=True)
    elif action == "test-porta-box424":
        browser_test(porta_box424_only=True)
    elif action == "test-prime-eleven-reverb":
        browser_test(prime_eleven_reverb_only=True)
    elif action == "test-plate-reverb":
        browser_test(plate_reverb_tone_only=True)
    elif action == "test-spring-reverb":
        browser_test(spring_reverb_only=True)
    elif action == "test-hall-reverb-ducking":
        browser_test(hall_reverb_ducking_only=True)
    elif action == "test-hall-reverb-dispersion":
        browser_test(hall_reverb_ducking_only=True)
    elif action == "test-hall-reverb-mod-depth":
        browser_test(hall_reverb_mod_depth_only=True)
    elif action in {"test-room-reverb-tail-modes", "test-room-reverb-freeze"}:
        browser_test(room_reverb_tail_modes_only=True)
    elif action == "test-reverse-reverb":
        browser_test(reverse_reverb_only=True)
    elif action == "test-barber-pole-phaser":
        browser_test(barber_pole_phaser_only=True)
    elif action == "test-multiband-compressor":
        browser_test(multiband_compressor_only=True)
    elif action == "test-bass-rack":
        browser_test(bass_rack_only=True)
    elif action == "test-compressor-gain-reduction":
        browser_test(compressor_gain_reduction_only=True)
    elif action == "test-xr1-cabinet-ir-filters":
        browser_test(cabinet_ir_filters_only=True)
    elif action == "test-cabinet-ir-library":
        cabinet_ir_library_browser_test()
    elif action == "test-studio-pan-delay":
        browser_test(studio_pan_delay_only=True)
    elif action == "test-essex-vibe":
        browser_test(essex_vibe_only=True)
    elif action == "test-stadium-dynamics-sidechain":
        browser_test(stadium_dynamics_sidechain_only=True)
    elif action == "test-stadium-tap-phaser":
        browser_test(stadium_tap_phaser_only=True)
    elif action == "test-stadium-tap-chorus":
        browser_test(stadium_tap_chorus_only=True)
    elif action == "test-formant-control-lfo":
        browser_test(formant_control_lfo_only=True)
    elif action == "test-headrush-drop-tune":
        browser_test(headrush_drop_tune_only=True)
    elif action == "test-headrush-phase-invert":
        browser_test(headrush_phase_invert_only=True)
    elif action == "test-fender-stereo-flanger-phase":
        browser_test(fender_stereo_flanger_phase_only=True)
    elif action == "test-fender-flanger-tap-division":
        browser_test(fender_flanger_tap_division_only=True)
    elif action == "test-fender-phaser-90-tap-division":
        browser_test(fender_phaser_90_tap_division_only=True)
    elif action == "test-fractal-chorus-tempo":
        browser_test(fractal_chorus_tempo_only=True)
    elif action == "test-fractal-global-mix-chorus":
        browser_test(fractal_global_mix_chorus_only=True)
    elif action == "test-fractal-global-mix-flanger":
        browser_test(fractal_global_mix_flanger_only=True)
    elif action == "test-fractal-flanger-lfo-saw":
        browser_test(fractal_flanger_lfo_saw_only=True)
    elif action == "test-fractal-flanger-lfo-random":
        browser_test(fractal_flanger_lfo_random_only=True)
    elif action == "test-pitch-sequence-glide":
        browser_test(pitch_sequence_glide_only=True)
    elif action == "test-fender-tremolo-controls":
        browser_test(fender_tremolo_controls_only=True)
    elif action == "test-fender-tremolo-lfo-clip":
        browser_test(fender_tremolo_lfo_clip_only=True)
    elif action == "test-fractal-tremolo-ducking":
        browser_test(fractal_tremolo_ducking_only=True)
    elif action == "test-fractal-tremolo-start-phase":
        browser_test(fractal_tremolo_start_phase_only=True)
    elif action == "test-fender-tremolo-duty-cycle":
        browser_test(fender_tremolo_duty_cycle_only=True)
    elif action == "test-fender-harmonic-tremolo-mode":
        browser_test(fender_harmonic_tremolo_mode_only=True)
    elif action == "test-fractal-tzf-auto":
        browser_test(fractal_tzf_auto_only=True)
    elif action == "test-volume-pan":
        browser_test(volume_pan_only=True)
    elif action == "test-stereo-filter":
        browser_test(stereo_filter_only=True)
    elif action == "test-stereo-panner":
        browser_test(stereo_panner_only=True)
    elif action == "test-stereo-crossover":
        browser_test(stereo_crossover_only=True)
    elif action == "test-convolution-ir-multichannel":
        browser_test(convolution_ir_multichannel_only=True)
    elif action == "test-convolution-ir-aiff":
        browser_test(convolution_ir_aiff_only=True)
    elif action == "test-convolution-ir-opus":
        browser_test(convolution_ir_opus_only=True)
    elif action == "test-mutant-filter":
        browser_test(mutant_filter_only=True)
    elif action == "test-step-tremolo":
        browser_test(step_tremolo_only=True)
    elif action == "test-fractal-bias-trem":
        browser_test(fractal_bias_trem_only=True)
    elif action == "test-fender-vibratone":
        browser_test(vibratone_only=True)
    elif action == "test-rotary-tone":
        browser_test(rotary_tone_only=True)
    elif action == "test-fender-universe-vibe":
        browser_test(uni_verse_vibe_only=True)
    elif action == "test-line6-four-osc-generator":
        browser_test(four_osc_only=True)
    elif action == "test-line6-poly-detune":
        browser_test(poly_detune_only=True)
    elif action == "test-fractal-poly-pitch-range":
        browser_test(fractal_poly_pitch_only=True)
    elif action == "test-fractal-pitch-global-mix":
        browser_test(fractal_pitch_global_mix_only=True)
    elif action == "test-fender-pedal-shifter":
        browser_test(fender_pedal_shifter_only=True)
    elif action == "test-fender-pedal-detune":
        browser_test(fender_pedal_detune_only=True)
    elif action == "test-fractal-diatonic-custom-scale":
        browser_test(fractal_diatonic_custom_scale_only=True)
    elif action == "test-fractal-chromatic-pitch":
        browser_test(fractal_chromatic_pitch_only=True)
    elif action == "test-fractal-chromatic-pitch-bypass":
        browser_test(fractal_chromatic_pitch_bypass_only=True)
    elif action == "test-fractal-diatonic-harmonizer":
        browser_test(fractal_diatonic_harmonizer_only=True)
    elif action == "test-fractal-custom-shifter":
        browser_test(fractal_custom_shifter_only=True)
    elif action == "test-fractal-plex-detune":
        browser_test(fractal_plex_detune_only=True)
    elif action == "test-fractal-plex-time-lfo":
        browser_test(fractal_plex_time_lfo_only=True)
    elif action == "test-fractal-resonator-input-gain":
        browser_test(fractal_resonator_input_gain_only=True)
    elif action == "test-fractal-resonator":
        browser_test(fractal_resonator_effect_only=True)
    elif action == "test-fractal-three-voice-synth-mix":
        browser_test(fractal_three_voice_synth_mix_only=True)
    elif action == "test-fractal-multitap-global-mix":
        browser_test(fractal_multitap_global_mix_only=True)
    elif action == "test-fractal-multitap-capacity":
        browser_test(fractal_multitap_capacity_only=True)
    elif action == "test-fractal-phaser-global-mix":
        browser_test(fractal_phaser_global_mix_only=True)
    elif action == "test-fractal-global-mix-additional":
        browser_test(fractal_global_mix_additional_only=True)
    elif action == "inspect-build-path":
        inspect_web_build_path()
    elif action == "inspect-smoke-path":
        inspect_web_smoke_path()
    elif action == "test-sweep-delay":
        browser_test(sweep_delay_only=True)
    elif action == "test-fractal-global-mix-delay":
        browser_test(fractal_global_mix_delay_only=True)
    elif action == "test-standard-delay-range":
        browser_test(standard_delay_range_only=True)
    elif action == "test-standard-delay-stereo-wet-width":
        browser_test(standard_delay_stereo_wet_width_only=True)
    elif action == "test-delay-tap-tempo":
        browser_test(delay_tap_tempo_only=True)
    elif action == "test-project-tap-tempo":
        browser_test(project_tap_tempo_only=True)
    elif action == "test-rhythm-tap-delay":
        browser_test(rhythm_tap_delay_only=True)
    elif action == "test-fractal-surround-delay":
        browser_test(fractal_surround_delay_only=True)
    elif action == "test-fractal-megatap-global-mix":
        browser_test(fractal_megatap_global_mix_only=True)
    elif action == "test-prime-global-eq":
        browser_test(prime_global_eq_only=True)
    elif action == "test-prime-rig-width":
        browser_test(prime_rig_width_only=True)
    elif action == "test-prime-block-mix":
        browser_test(prime_block_mix_only=True)
    elif action == "test-xr1-global-output-eq":
        browser_test(xr1_global_output_eq_only=True)
    elif action == "test-prime-bbd-delay":
        browser_test(prime_bbd_delay_only=True)
    elif action == "test-feedbacker":
        browser_test(feedbacker_only=True)
    else:
        build_web()


if __name__ == "__main__":
    main()
