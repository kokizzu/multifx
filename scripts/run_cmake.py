#!/usr/bin/env python3
"""Configure, build, test, and benchmark the native TabletFX core."""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT / "build" / "native"
WINDOWS_BUILD_DIR = ROOT / "build" / "windows-mingw"
WINDOWS_TEST_BUILD_DIR = ROOT / "build" / "windows-mingw-tests"
WINDOWS_TOOLCHAIN = ROOT / "cmake" / "toolchains" / "mingw-w64.cmake"


def find_cmake() -> str:
    candidates = [Path("/usr/bin/cmake"), Path("/usr/local/bin/cmake")]
    found = shutil.which("cmake")
    if found:
        candidates.append(Path(found))
    for candidate in candidates:
        if not candidate.is_file():
            continue
        try:
            result = subprocess.run([str(candidate), "--version"], capture_output=True, text=True, check=False)
        except OSError:
            continue
        if result.returncode == 0 and "cmake version" in result.stdout.lower():
            print(f"Using CMake: {candidate} ({result.stdout.splitlines()[0]})")
            return str(candidate)
        print(f"Skipping unusable CMake candidate {candidate}: {result.stderr.strip() or result.stdout.strip()}")
    raise SystemExit("No working CMake executable was found")


def find_ctest(cmake: str) -> str:
    candidates = [Path(cmake).with_name("ctest")]
    found = shutil.which("ctest")
    if found:
        candidates.append(Path(found))
    for candidate in candidates:
        if not candidate.is_file():
            continue
        try:
            result = subprocess.run([str(candidate), "--version"], capture_output=True, text=True, check=False)
        except OSError:
            continue
        if result.returncode == 0 and "ctest version" in result.stdout.lower():
            print(f"Using CTest: {candidate} ({result.stdout.splitlines()[0]})")
            return str(candidate)
        print(f"Skipping unusable CTest candidate {candidate}: {result.stderr.strip() or result.stdout.strip()}")
    raise SystemExit("No working CTest executable was found")


def run(command: list[str]) -> None:
    print("+ " + " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def configure(cmake: str) -> None:
    command = [cmake, "-S", str(ROOT), "-B", str(BUILD_DIR), "-DCMAKE_BUILD_TYPE=Release"]
    if shutil.which("ninja"):
        command.extend(["-G", "Ninja"])
    run(command)


def build(cmake: str, target: str = "") -> None:
    configure(cmake)
    command = [cmake, "--build", str(BUILD_DIR), "--parallel",
               str(min(4, os.cpu_count() or 1))]
    if target:
        command.extend(["--target", target])
    run(command)


def test(cmake: str, ctest: str, test_filter: str = "",
         verbose: bool = False) -> None:
    build(cmake)
    command = [ctest, "--test-dir", str(BUILD_DIR), "-C", "Release",
               "--output-on-failure"]
    test_filter = test_filter.strip()
    if test_filter:
        command.extend(["-R", test_filter])
    if verbose:
        command.append("-V")
    run(command)


def test_target(cmake: str, ctest: str, target: str, test_filter: str,
                verbose: bool = False) -> None:
    if not target or not test_filter:
        raise SystemExit("test-target requires --build-target and --test-filter")
    configure(cmake)
    run([cmake, "--build", str(BUILD_DIR), "--target", target,
         "--parallel", str(min(4, os.cpu_count() or 1))])
    command = [ctest, "--test-dir", str(BUILD_DIR), "-C", "Release",
               "--output-on-failure", "-R", test_filter]
    if verbose:
        command.append("-V")
    run(command)


def test_delay_unit(cmake: str, ctest: str) -> None:
    configure(cmake)
    run([cmake, "--build", str(BUILD_DIR), "--target", "tabletfx_delay_tests",
         "--parallel", str(min(4, os.cpu_count() or 1))])
    run([ctest, "--test-dir", str(BUILD_DIR), "-C", "Release",
         "--output-on-failure", "-R", "^tabletfx_delay_tests$"])


def build_windows(cmake: str) -> None:
    compiler = shutil.which("x86_64-w64-mingw32-g++")
    if not compiler:
        raise SystemExit("MinGW-w64 x86_64 C++ compiler is required for windows-cross-build")
    if not WINDOWS_TOOLCHAIN.is_file():
        raise SystemExit(f"Windows CMake toolchain file is missing: {WINDOWS_TOOLCHAIN}")
    command = [
        cmake, "-S", str(ROOT), "-B", str(WINDOWS_BUILD_DIR),
        "-DCMAKE_TOOLCHAIN_FILE=" + str(WINDOWS_TOOLCHAIN),
        "-DCMAKE_BUILD_TYPE=Release", "-DBUILD_TESTING=OFF",
    ]
    if shutil.which("ninja"):
        command.extend(["-G", "Ninja"])
    run(command)
    run([cmake, "--build", str(WINDOWS_BUILD_DIR), "--parallel",
         str(min(4, os.cpu_count() or 1))])


def build_windows_test_target(cmake: str, target: str) -> None:
    compiler = shutil.which("x86_64-w64-mingw32-g++")
    if not compiler:
        raise SystemExit("MinGW-w64 x86_64 C++ compiler is required for Windows test cross-build")
    if not WINDOWS_TOOLCHAIN.is_file():
        raise SystemExit(f"Windows CMake toolchain file is missing: {WINDOWS_TOOLCHAIN}")
    if not target or not target.replace("_", "").isalnum():
        raise SystemExit("Windows test cross-build requires a safe CMake target name")
    command = [
        cmake, "-S", str(ROOT), "-B", str(WINDOWS_TEST_BUILD_DIR),
        "-DCMAKE_TOOLCHAIN_FILE=" + str(WINDOWS_TOOLCHAIN),
        "-DCMAKE_BUILD_TYPE=Release", "-DBUILD_TESTING=ON",
    ]
    if shutil.which("ninja"):
        command.extend(["-G", "Ninja"])
    run(command)
    run([cmake, "--build", str(WINDOWS_TEST_BUILD_DIR), "--target", target,
         "--parallel", str(min(4, os.cpu_count() or 1))])


def bench_fractal_diatonic_harmonizer(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_diatonic_harmonizer_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_diatonic_harmonizer_bench"
    )
    run([str(executable)])


def bench_feedback_generator(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_feedback_generator_bench.exe"
        if os.name == "nt"
        else "tabletfx_feedback_generator_bench"
    )
    run([str(executable)])


def bench_feedbacker(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_feedbacker_bench.exe"
        if os.name == "nt"
        else "tabletfx_feedbacker_bench"
    )
    run([str(executable)])


def bench_mercator_distortion(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_mercator_distortion_bench.exe"
        if os.name == "nt"
        else "tabletfx_mercator_distortion_bench"
    )
    run([str(executable)])


def bench_muff_fuzz(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_muff_fuzz_bench.exe"
        if os.name == "nt"
        else "tabletfx_muff_fuzz_bench"
    )
    run([str(executable)])


def bench_mice_distortion(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_mice_distortion_bench.exe"
        if os.name == "nt"
        else "tabletfx_mice_distortion_bench"
    )
    run([str(executable)])


def bench_treble_booster(cmake: str) -> None:
    configure(cmake)
    print(f"CPU: {cpu_name()}")
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_treble_booster_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    executable = BUILD_DIR / (
        "tabletfx_treble_booster_bench.exe"
        if os.name == "nt"
        else "tabletfx_treble_booster_bench"
    )
    run([str(executable)])


def bench_reel_distorted(cmake: str) -> None:
    configure(cmake)
    print(f"CPU: {cpu_name()}")
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_reel_distorted_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    executable = BUILD_DIR / (
        "tabletfx_reel_distorted_bench.exe"
        if os.name == "nt"
        else "tabletfx_reel_distorted_bench"
    )
    run([str(executable)])


def bench_brit_viceroy(cmake: str) -> None:
    configure(cmake)
    print(f"CPU: {cpu_name()}")
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_brit_viceroy_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    executable = BUILD_DIR / (
        "tabletfx_brit_viceroy_bench.exe"
        if os.name == "nt"
        else "tabletfx_brit_viceroy_bench"
    )
    run([str(executable)])


def bench_treble_booster_language(cmake: str) -> None:
    configure(cmake)
    print(f"CPU: {cpu_name()}")
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_treble_booster_language_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    executable = BUILD_DIR / (
        "tabletfx_treble_booster_language_bench.exe"
        if os.name == "nt"
        else "tabletfx_treble_booster_language_bench"
    )
    run([str(executable)])


def bench_greer_lightspeed(cmake: str) -> None:
    configure(cmake)
    print(f"CPU: {cpu_name()}")
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_greer_lightspeed_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    executable = BUILD_DIR / (
        "tabletfx_greer_lightspeed_bench.exe"
        if os.name == "nt"
        else "tabletfx_greer_lightspeed_bench"
    )
    run([str(executable)])


def bench_grunt_boost(cmake: str) -> None:
    configure(cmake)
    print(f"CPU: {cpu_name()}")
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_grunt_boost_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    executable = BUILD_DIR / (
        "tabletfx_grunt_boost_bench.exe"
        if os.name == "nt"
        else "tabletfx_grunt_boost_bench"
    )
    run([str(executable)])


def bench_twelve_string_doubler(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_twelve_string_doubler_bench.exe"
        if os.name == "nt"
        else "tabletfx_twelve_string_doubler_bench"
    )
    run([str(executable)])


def bench_audio_driven_synth(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_audio_driven_synth_bench.exe"
        if os.name == "nt"
        else "tabletfx_audio_driven_synth_bench"
    )
    run([str(executable)])


def bench_mono_guitar_synth_arpeggiator(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_mono_guitar_synth_arpeggiator_bench.exe"
        if os.name == "nt"
        else "tabletfx_mono_guitar_synth_arpeggiator_bench"
    )
    run([str(executable)])


def bench_lfo1_sync(cmake: str) -> None:
    build(cmake, "tabletfx_lfo1_sync_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_lfo1_sync_bench.exe" if os.name == "nt"
        else "tabletfx_lfo1_sync_bench"
    )
    run([str(executable)])


def bench_shuffling_looper(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_shuffling_looper_bench.exe"
        if os.name == "nt"
        else "tabletfx_shuffling_looper_bench"
    )
    run([str(executable)])


def bench_fractal_chorus_tempo(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_chorus_tempo_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_chorus_tempo_bench"
    )
    run([str(executable)])


def bench_fractal_global_mix_flanger(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_global_mix_flanger_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_global_mix_flanger_bench"
    )
    run([str(executable)])


def bench_headrush_phaser_stereo(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_headrush_phaser_stereo_bench.exe"
        if os.name == "nt"
        else "tabletfx_headrush_phaser_stereo_bench"
    )
    run([str(executable)])


def bench_fender_memory_delay(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fender_memory_delay_bench.exe"
        if os.name == "nt"
        else "tabletfx_fender_memory_delay_bench"
    )
    run([str(executable)])


def bench_stadium_dynamics_sidechain(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_stadium_dynamics_sidechain_bench.exe"
        if os.name == "nt"
        else "tabletfx_stadium_dynamics_sidechain_bench"
    )
    run([str(executable)])


def bench_compressor_gain_reduction(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_compressor_gain_reduction_bench.exe"
        if os.name == "nt"
        else "tabletfx_compressor_gain_reduction_bench"
    )
    run([str(executable)])


def bench_auto_swell_sidechain(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_auto_swell_sidechain_bench.exe"
        if os.name == "nt"
        else "tabletfx_auto_swell_sidechain_bench"
    )
    run([str(executable)])


def bench_fast_hard_gate(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fast_hard_gate_bench.exe"
        if os.name == "nt"
        else "tabletfx_fast_hard_gate_bench"
    )
    run([str(executable)])


def bench_de_esser(cmake: str) -> None:
    build(cmake, "tabletfx_de_esser_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_de_esser_bench.exe"
        if os.name == "nt"
        else "tabletfx_de_esser_bench"
    )
    run([str(executable)])


def bench_gate_expander(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_gate_expander_bench.exe"
        if os.name == "nt"
        else "tabletfx_gate_expander_bench"
    )
    run([str(executable)])


def bench_adaptive_noise_reducer(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_adaptive_noise_reducer_bench.exe"
        if os.name == "nt"
        else "tabletfx_adaptive_noise_reducer_bench"
    )
    run([str(executable)])


def bench_plex_verb(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_plex_verb_bench.exe"
        if os.name == "nt"
        else "tabletfx_plex_verb_bench"
    )
    run([str(executable)])


def bench_shimmer_reverb(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_shimmer_reverb_bench.exe"
        if os.name == "nt"
        else "tabletfx_shimmer_reverb_bench"
    )
    run([str(executable)])


def bench_stereo_harmonic_tremolo(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / ("tabletfx_stereo_harmonic_tremolo_bench.exe" if os.name == "nt" else "tabletfx_stereo_harmonic_tremolo_bench")
    run([str(executable)])


def bench_stereo_filter_allpass(cmake: str) -> None:
    build(cmake, "tabletfx_stereo_filter_comb_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_stereo_filter_comb_bench.exe"
        if os.name == "nt"
        else "tabletfx_stereo_filter_comb_bench"
    )
    run([str(executable)])


def bench_stereo_filter_lfo_shapes(cmake: str) -> None:
    build(cmake, "tabletfx_stereo_filter_lfo_shapes_bench")
    print(f"CPU: {cpu_name()}")
    if hasattr(os, "getloadavg"):
        try:
            load = os.getloadavg()
        except OSError:
            load = None
        if load is not None:
            print("Host load average (1/5/15 min): " +
                  "/".join(f"{value:.2f}" for value in load))
    executable = BUILD_DIR / (
        "tabletfx_stereo_filter_lfo_shapes_bench.exe"
        if os.name == "nt"
        else "tabletfx_stereo_filter_lfo_shapes_bench"
    )
    run([str(executable)])


def bench_ratchet(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_ratchet_bench.exe"
        if os.name == "nt"
        else "tabletfx_ratchet_bench"
    )
    run([str(executable)])


def bench_nonlinear_reverb(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_nonlinear_reverb_bench.exe"
        if os.name == "nt"
        else "tabletfx_nonlinear_reverb_bench"
    )
    run([str(executable)])


def bench_prime_eleven_reverb(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_prime_eleven_reverb_bench.exe"
        if os.name == "nt"
        else "tabletfx_prime_eleven_reverb_bench"
    )
    run([str(executable)])


def bench_room_reverb_freeze(cmake: str) -> None:
    configure(cmake)
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_room_reverb_freeze_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_room_reverb_freeze_bench.exe"
        if os.name == "nt"
        else "tabletfx_room_reverb_freeze_bench"
    )
    run([str(executable)])


def bench_hall_reverb_diffuse(cmake: str) -> None:
    configure(cmake)
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_hall_reverb_diffuse_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_hall_reverb_diffuse_bench.exe"
        if os.name == "nt"
        else "tabletfx_hall_reverb_diffuse_bench"
    )
    run([str(executable)])


def bench_heliosphere_delay(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_heliosphere_delay_bench.exe"
        if os.name == "nt"
        else "tabletfx_heliosphere_delay_bench"
    )
    run([str(executable)])


def bench_dynamic_bloom(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_dynamic_bloom_bench.exe"
        if os.name == "nt"
        else "tabletfx_dynamic_bloom_bench"
    )
    run([str(executable)])


def bench_crystal_echoes(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_crystal_echoes_bench.exe"
        if os.name == "nt"
        else "tabletfx_crystal_echoes_bench"
    )
    run([str(executable)])


def bench_crisscross_delay(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_crisscross_delay_bench.exe"
        if os.name == "nt"
        else "tabletfx_crisscross_delay_bench"
    )
    run([str(executable)])


def bench_tesselator_delay(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_tesselator_delay_bench.exe"
        if os.name == "nt"
        else "tabletfx_tesselator_delay_bench"
    )
    run([str(executable)])


def bench_reverse_reverb(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_reverse_reverb_bench.exe"
        if os.name == "nt"
        else "tabletfx_reverse_reverb_bench"
    )
    run([str(executable)])


def bench_barber_pole_phaser(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_barber_pole_phaser_bench.exe"
        if os.name == "nt"
        else "tabletfx_barber_pole_phaser_bench"
    )
    run([str(executable)])


def bench_acoustic_simulator(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_acoustic_simulator_bench.exe"
        if os.name == "nt"
        else "tabletfx_acoustic_simulator_bench"
    )
    run([str(executable)])


def bench_bass_attack_softener(cmake: str) -> None:
    build(cmake, "tabletfx_bass_attack_softener_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_bass_attack_softener_bench.exe"
        if os.name == "nt"
        else "tabletfx_bass_attack_softener_bench"
    )
    run([str(executable)])


def bench_pick_burst(cmake: str) -> None:
    build(cmake, "tabletfx_pick_burst_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_pick_burst_bench.exe"
        if os.name == "nt"
        else "tabletfx_pick_burst_bench"
    )
    run([str(executable)])


def bench_porta_box424(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_porta_box424_bench.exe"
        if os.name == "nt"
        else "tabletfx_porta_box424_bench"
    )
    run([str(executable)])


def bench_prime_eleven_reverb(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_prime_eleven_reverb_bench.exe"
        if os.name == "nt"
        else "tabletfx_prime_eleven_reverb_bench"
    )
    run([str(executable)])


def bench_multiband_compressor(cmake: str) -> None:
    build(cmake, "tabletfx_multiband_compressor_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_multiband_compressor_bench.exe"
        if os.name == "nt"
        else "tabletfx_multiband_compressor_bench"
    )
    run([str(executable)])


def bench_fractal_ladder_filter(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_ladder_filter_bench.exe"
        if os.name == "nt"
        else "tabletfx_ladder_filter_bench"
    )
    run([str(executable)])


def bench_fractal_feedforward_comb(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_stereo_filter_comb_bench.exe"
        if os.name == "nt"
        else "tabletfx_stereo_filter_comb_bench"
    )
    run([str(executable)])


def bench_xr1_cabinet_ir_filters(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_cabinet_ir_filter_bench.exe"
        if os.name == "nt"
        else "tabletfx_cabinet_ir_filter_bench"
    )
    run([str(executable)])


def bench_headrush_phase_invert(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_headrush_phase_invert_bench.exe"
        if os.name == "nt"
        else "tabletfx_headrush_phase_invert_bench"
    )
    run([str(executable)])


def bench_porta_preamp(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_porta_preamp_bench.exe"
        if os.name == "nt"
        else "tabletfx_porta_preamp_bench"
    )
    run([str(executable)])


def bench_fractal_flanger_vco(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_flanger_vco_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_flanger_vco_bench"
    )
    run([str(executable)])


def bench_fractal_tremolo_ducking(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_tremolo_ducking_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_tremolo_ducking_bench"
    )
    run([str(executable)])


def bench_prime_global_eq(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_prime_global_eq_bench.exe"
        if os.name == "nt"
        else "tabletfx_prime_global_eq_bench"
    )
    run([str(executable)])


def bench_prime_rig_width(cmake: str) -> None:
    configure(cmake)
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_prime_rig_width_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_prime_rig_width_bench.exe"
        if os.name == "nt"
        else "tabletfx_prime_rig_width_bench"
    )
    run([str(executable)])


def bench_xr1_global_output_eq(cmake: str) -> None:
    configure(cmake)
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_xr1_global_eq_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_xr1_global_eq_bench.exe"
        if os.name == "nt"
        else "tabletfx_xr1_global_eq_bench"
    )
    run([str(executable)])


def bench_fender_harmonic_tremolo_mode(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fender_harmonic_tremolo_mode_bench.exe"
        if os.name == "nt"
        else "tabletfx_fender_harmonic_tremolo_mode_bench"
    )
    run([str(executable)])


def bench_step_tremolo(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_step_tremolo_bench.exe"
        if os.name == "nt"
        else "tabletfx_step_tremolo_bench"
    )
    run([str(executable)])


def bench_tone_master_tube_bias_tremolo(cmake: str) -> None:
    configure(cmake)
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_tone_master_tube_bias_tremolo_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_tone_master_tube_bias_tremolo_bench.exe"
        if os.name == "nt"
        else "tabletfx_tone_master_tube_bias_tremolo_bench"
    )
    run([str(executable)])


def bench_fender_tremolo_duty_cycle(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fender_tremolo_duty_cycle_bench.exe"
        if os.name == "nt"
        else "tabletfx_fender_tremolo_duty_cycle_bench"
    )
    run([str(executable)])


def bench_pitch_ring_mod(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_pitch_ring_mod_bench.exe"
        if os.name == "nt"
        else "tabletfx_pitch_ring_mod_bench"
    )
    run([str(executable)])


def bench_multi_delay_echo_drive(cmake: str) -> None:
    configure(cmake)
    print(f"CPU: {cpu_name()}")
    target = "tabletfx_multi_delay_echo_drive_bench"
    run([cmake, "--build", str(BUILD_DIR), "--target", target,
         "--parallel", str(min(4, os.cpu_count() or 1))])
    executable = BUILD_DIR / (target + (".exe" if os.name == "nt" else ""))
    run([str(executable)])


def bench_multi_delay_ringmod(cmake: str) -> None:
    configure(cmake)
    print(f"CPU: {cpu_name()}")
    target = "tabletfx_multi_delay_ringmod_bench"
    run([cmake, "--build", str(BUILD_DIR), "--target", target,
         "--parallel", str(min(4, os.cpu_count() or 1))])
    executable = BUILD_DIR / (target + (".exe" if os.name == "nt" else ""))
    run([str(executable)])


def cpu_name() -> str:
    if os.name == "nt":
        return os.environ.get("PROCESSOR_IDENTIFIER", platform.processor() or "unknown")
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace").splitlines():
            if line.lower().startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine() or "unknown"


def bench_nam_model_runtime(cmake: str) -> None:
    configure(cmake)
    target = "tabletfx_nam_model_runtime_bench"
    run([cmake, "--build", str(BUILD_DIR), "--target", target,
         "--parallel", str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (target + (".exe" if os.name == "nt" else ""))
    model = ROOT / "third_party/NeuralAmpModelerCore/example_models/A2.nam"
    guitar = ROOT / (
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav"
    )
    run([str(executable), str(model), str(guitar), "0"])
    run([str(executable), str(model), str(guitar), "6"])
    run([str(executable), str(model), str(guitar),
         "--input-calibration-reference-dbu", "20.76"])
    run([str(executable), str(model), str(guitar),
         "--input-compensation-db", "6",
         "--input-calibration-reference-dbu", "20.76"])


def bench_nam_model_library_pack(cmake: str) -> None:
    configure(cmake)
    target = "tabletfx_nam_model_library_pack_bench"
    run([cmake, "--build", str(BUILD_DIR), "--target", target,
         "--parallel", str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (target + (".exe" if os.name == "nt" else ""))
    for model_count in (1, 2, 8):
        print(f"NAM pack benchmark scenario: {model_count} local models")
        run([str(executable), "--models", str(model_count)])


def bench_cabinet_ir_library(cmake: str) -> None:
    configure(cmake)
    target = "tabletfx_cabinet_ir_library_bench"
    run([cmake, "--build", str(BUILD_DIR), "--target", target,
         "--parallel", str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (target + (".exe" if os.name == "nt" else ""))
    run([str(executable), "--run"])


def test_windows_nam_model_library_pack_bench() -> None:
    wine = shutil.which("wine")
    if wine is None:
        raise SystemExit("Windows NAM pack benchmark smoke requires Wine")
    executable = WINDOWS_TEST_BUILD_DIR / "tabletfx_nam_model_library_pack_bench.exe"
    if not executable.is_file():
        raise SystemExit(f"Windows NAM pack benchmark is missing: {executable}")
    with tempfile.TemporaryDirectory(prefix="multifx-nam-pack-bench-wine-") as prefix:
        environment = os.environ.copy()
        environment["WINEPREFIX"] = prefix
        environment.setdefault("WINEDEBUG", "-all")
        fixture = ROOT / "third_party/NeuralAmpModelerCore/example_models/A2.nam"
        wine_fixture = "Z:" + str(fixture.resolve()).replace("/", "\\")
        result = subprocess.run(
            [wine, str(executable), "--smoke", "--fixture", wine_fixture],
            cwd=ROOT, env=environment,
            capture_output=True, text=True, check=False,
        )
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="")
    required = ("audio_callback_dsp_pct=0", "operation=import",
                "operation=complete_scan", "smoke=passed")
    if result.returncode != 0 or any(value not in result.stdout for value in required):
        raise SystemExit(
            f"Windows NAM pack benchmark smoke failed with status {result.returncode}"
        )
    print("Windows NAM pack benchmark smoke passed under Wine.")


def test_windows_cabinet_ir_library_bench() -> None:
    wine = shutil.which("wine")
    if wine is None:
        raise SystemExit("Windows Cabinet IR library benchmark smoke requires Wine")
    executable = WINDOWS_TEST_BUILD_DIR / "tabletfx_cabinet_ir_library_bench.exe"
    if not executable.is_file():
        raise SystemExit(f"Windows Cabinet IR library benchmark is missing: {executable}")
    with tempfile.TemporaryDirectory(prefix="multifx-cabinet-ir-bench-wine-") as prefix:
        environment = os.environ.copy()
        environment["WINEPREFIX"] = prefix
        environment.setdefault("WINEDEBUG", "-all")
        result = subprocess.run(
            [wine, str(executable), "--smoke"],
            cwd=ROOT, env=environment,
            capture_output=True, text=True, check=False,
        )
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="")
    if result.returncode != 0 or "CABINET_IR_LIBRARY_BENCH_SMOKE_OK" not in result.stdout:
        raise SystemExit(
            "Windows Cabinet IR library benchmark smoke failed with status "
            f"{result.returncode}"
        )
    print("Windows Cabinet IR library benchmark smoke passed under Wine.")


def bench_nam_model_quality(cmake: str) -> None:
    configure(cmake)
    target = "tabletfx_nam_model_runtime_bench"
    run([cmake, "--build", str(BUILD_DIR), "--target", target,
         "--parallel", str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (target + (".exe" if os.name == "nt" else ""))
    model = ROOT / "third_party/NeuralAmpModelerCore/example_models/A2.nam"
    guitar = ROOT / (
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav"
    )
    model_sha256 = hashlib.sha256(model.read_bytes()).hexdigest()
    for quality in ("full", "lite"):
        run([str(executable), str(model), str(guitar),
             "--model-quality", quality,
             "--model-file-sha256", model_sha256,
             "--quality-only"])


def bench_preset_graph_runtime(cmake: str) -> None:
    configure(cmake)
    target = "tabletfx_preset_graph_runtime_bench"
    run([cmake, "--build", str(BUILD_DIR), "--target", target,
         "--parallel", str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (target + (".exe" if os.name == "nt" else ""))
    model = ROOT / "third_party/NeuralAmpModelerCore/example_models/A2.nam"
    guitar = ROOT / (
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav"
    )
    run([str(executable), str(guitar), str(model)])


def bench_output_dsp(cmake: str) -> None:
    build(cmake, "tabletfx_output_dsp_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_output_dsp_bench.exe"
        if os.name == "nt"
        else "tabletfx_output_dsp_bench"
    )
    guitar = ROOT / (
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav"
    )
    run([str(executable), str(guitar)])


def bench_wasapi_nam_model_route(cmake: str) -> None:
    configure(cmake)
    target = "tabletfx_wasapi_nam_model_route_bench"
    run([cmake, "--build", str(BUILD_DIR), "--target", target,
         "--parallel", str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (target + (".exe" if os.name == "nt" else ""))
    model = ROOT / "third_party/NeuralAmpModelerCore/example_models/A2.nam"
    guitar = ROOT / (
        "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/"
        "directinput/directinput_01.wav"
    )
    run([str(executable), str(model), str(guitar)])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=(
            "bench-euclidean-delay",
            "bench-fractal-global-mix-delay",
            "bench-delay-tap-tempo",
            "bench-standard-delay-range",
            "bench-rhythm-tap-input-gain",
            "bench-fractal-surround-delay",
            "bench-fractal-plex-detune",
            "bench-plex-delay-time-lfo",
            "bench-fractal-megatap-global-mix",
            "bench-fractal-multitap-global-mix",
            "bench-fractal-phaser-global-mix",
            "bench-fractal-global-mix-additional",
            "bench-resonator",
            "bench-studio-pan-delay",
            "bench-essex-vibe",
            "bench-synth-texture-reverb",
            "bench-spectral-reverb",
            "bench-chamber-reverb",
            "bench-plate-reverb",
            "bench-dattorro-reverb",
            "bench-envelope-wah",
            "bench-tonegrid-studio-compressor",
            "bench-spring-reverb-wet-tone",
            "bench-celestial-reverb",
            "bench-room-reverb-freeze",
            "bench-hall-reverb-diffuse",
            "bench-hall-reverb-dispersion",
            "bench-prime-drum-machine",
            "bench-multi-delay-echo-drive",
            "bench-multi-delay-ringmod",
            "test-delay-unit",
            "test-target",
            "test-plex-delay-bypass-metrics",
            "bench-headrush-bbd-mode",
            "bench-shelf-tilt-eq",
            "bench-guitar-graphic-eq",
            "bench-adt-spread",
            "bench-rotary-tone",
            "bench-nam-model-runtime",
            "bench-nam-model-library-pack",
            "bench-cabinet-ir-library",
            "test-windows-cabinet-ir-library-bench",
            "test-windows-nam-model-library-pack-bench",
            "bench-nam-model-quality",
            "bench-preset-graph-runtime",
            "bench-output-dsp",
            "bench-wasapi-nam-model-route",
            "bench-pre-pedal-pitch-engine",
            "configure",
            "build",
            "test",
            "bench",
                 "bench-fractal-diatonic-harmonizer",
                 "bench-fractal-three-voice-synth-mix",
                 "bench-fractal-three-voice-synth-bass",
                  "bench-feedback-generator", "bench-feedbacker", "bench-shuffling-looper",
                   "bench-fractal-chorus-tempo", "bench-fender-tremolo-duty-cycle",
                  "bench-pitch-ring-mod", "bench-headrush-phaser-stereo",
                  "bench-stadium-dynamics-sidechain",
                  "bench-compressor-gain-reduction",
            "bench-auto-swell-sidechain",
            "bench-fast-hard-gate",
            "bench-de-esser",
            "bench-gate-expander",
            "bench-adaptive-noise-reducer",
            "bench-plex-verb",
            "bench-shimmer-reverb",
            "bench-fractal-ladder-filter",
            "bench-fractal-feedforward-comb",
            "bench-stereo-filter-allpass",
            "bench-stereo-filter-lfo-shapes",
            "bench-stereo-harmonic-tremolo",
             "bench-ratchet",
             "bench-nonlinear-reverb",
              "bench-prime-eleven-reverb",
              "bench-prime-bbd-delay",
              "bench-reverse-reverb",
              "bench-barber-pole-phaser",
             "bench-heliosphere-delay",
             "bench-dynamic-bloom",
             "bench-crystal-echoes",
              "bench-fractal-chromatic-pitch",
              "bench-fractal-chromatic-pitch-profiles",
              "bench-fractal-chromatic-pitch-balance",
              "bench-fractal-chromatic-pitch-global-mix",
              "bench-fractal-chromatic-pitch-bypass",
             "bench-crisscross-delay",
             "bench-tesselator-delay",
             "bench-acoustic-simulator",
             "bench-bass-attack-softener",
             "bench-pick-burst",
             "bench-porta-box424",
        "bench-multiband-compressor",
            "bench-xr1-cabinet-ir-filters",
                  "bench-headrush-phase-invert",
                  "bench-fractal-global-mix-flanger",
                  "bench-fender-memory-delay",
                  "bench-fractal-flanger-vco", "bench-prime-global-eq",
                  "bench-prime-rig-width",
                  "bench-xr1-global-output-eq",
                 "bench-fender-harmonic-tremolo-mode",
                 "bench-step-tremolo",
                 "bench-tone-master-tube-bias-tremolo",
                  "bench-fractal-tremolo-ducking",
                   "bench-mercator-distortion",
                   "bench-muff-fuzz",
            "bench-mice-distortion",
            "bench-treble-booster",
            "bench-reel-distorted",
            "bench-brit-viceroy",
            "bench-treble-booster-language",
            "bench-greer-lightspeed",
            "bench-grunt-boost",
            "bench-twelve-string-doubler",
            "bench-audio-driven-synth",
            "bench-mono-guitar-synth-arpeggiator",
            "bench-lfo1-sync",
            "bench-glooper",
            "bench-deluxe-looper",
            "bench-phrase-looper",
            "bench-porta-preamp",
            "bench-poly-sustain",
                  "windows-build", "windows-test-build-target"),
    )
    parser.add_argument("--test-filter", default="")
    parser.add_argument("--build-target", default="")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    action = args.action
    cmake = find_cmake()
    ctest = find_ctest(cmake) if action in ("test", "test-delay-unit", "test-target") else None
    if action == "configure":
        configure(cmake)
    elif action == "build":
        build(cmake, args.build_target)
    elif action == "test":
        test(cmake, ctest or "ctest", args.test_filter, args.verbose)
    elif action == "test-delay-unit":
        test_delay_unit(cmake, ctest or "ctest")
    elif action == "test-target":
        test_target(cmake, ctest or "ctest", args.build_target,
                    args.test_filter, args.verbose)
    elif action == "test-plex-delay-bypass-metrics":
        test_target(cmake, find_ctest(cmake), "tabletfx_plex_delay_tests",
                    "^tabletfx_plex_delay_tests$", True)
    elif action == "bench":
        build(cmake)
        print(f"CPU: {cpu_name()}")
        executable = BUILD_DIR / ("tabletfx_offline.exe" if os.name == "nt" else "tabletfx_offline")
        run([str(executable), "--bench"])
        xr1_benchmark = BUILD_DIR / (
            "tabletfx_xr1_global_eq_bench.exe"
            if os.name == "nt"
            else "tabletfx_xr1_global_eq_bench"
        )
        run([str(xr1_benchmark)])
        pitch_mix_benchmark = BUILD_DIR / (
            "tabletfx_fender_virtual_capo_mix_bench.exe"
            if os.name == "nt"
            else "tabletfx_fender_virtual_capo_mix_bench"
        )
        run([str(pitch_mix_benchmark)])
        panner_benchmark = BUILD_DIR / (
            "tabletfx_stereo_panner_bench.exe"
            if os.name == "nt"
            else "tabletfx_stereo_panner_bench"
        )
        run([str(panner_benchmark)])
        tone_master_3d_benchmark = BUILD_DIR / (
            "tabletfx_tone_master_pro_3d_chorus_bench.exe"
            if os.name == "nt"
            else "tabletfx_tone_master_pro_3d_chorus_bench"
        )
        run([str(tone_master_3d_benchmark)])
        fractal_surround_delay_benchmark = BUILD_DIR / (
            "tabletfx_fractal_surround_delay_bench.exe"
            if os.name == "nt"
            else "tabletfx_fractal_surround_delay_bench"
        )
        run([str(fractal_surround_delay_benchmark)])
        fractal_plex_shift_benchmark = BUILD_DIR / (
            "tabletfx_fractal_plex_shift_bench.exe"
            if os.name == "nt"
            else "tabletfx_fractal_plex_shift_bench"
        )
        run([str(fractal_plex_shift_benchmark)])
        fender_memory_delay_benchmark = BUILD_DIR / (
            "tabletfx_fender_memory_delay_bench.exe"
            if os.name == "nt"
            else "tabletfx_fender_memory_delay_bench"
        )
        run([str(fender_memory_delay_benchmark)])
        tone_master_small_hall_benchmark = BUILD_DIR / (
            "tabletfx_tone_master_small_hall_bench.exe"
            if os.name == "nt"
            else "tabletfx_tone_master_small_hall_bench"
        )
        run([str(tone_master_small_hall_benchmark)])
        tone_master_modulated_large_hall_benchmark = BUILD_DIR / (
            "tabletfx_tone_master_modulated_large_hall_bench.exe"
            if os.name == "nt"
            else "tabletfx_tone_master_modulated_large_hall_bench"
        )
        run([str(tone_master_modulated_large_hall_benchmark)])
        pitch_ring_mod_benchmark = BUILD_DIR / (
            "tabletfx_pitch_ring_mod_bench.exe"
            if os.name == "nt"
            else "tabletfx_pitch_ring_mod_bench"
        )
        run([str(pitch_ring_mod_benchmark)])
        essex_vibe_benchmark = BUILD_DIR / (
            "tabletfx_essex_vibe_bench.exe"
            if os.name == "nt"
            else "tabletfx_essex_vibe_bench"
        )
        run([str(essex_vibe_benchmark)])
    elif action == "bench-fractal-diatonic-harmonizer":
        bench_fractal_diatonic_harmonizer(cmake)
    elif action == "bench-feedback-generator":
        bench_feedback_generator(cmake)
    elif action == "bench-feedbacker":
        bench_feedbacker(cmake)
    elif action == "bench-mercator-distortion":
        bench_mercator_distortion(cmake)
    elif action == "bench-muff-fuzz":
        bench_muff_fuzz(cmake)
    elif action == "bench-mice-distortion":
        bench_mice_distortion(cmake)
    elif action == "bench-treble-booster":
        bench_treble_booster(cmake)
    elif action == "bench-reel-distorted":
        bench_reel_distorted(cmake)
    elif action == "bench-brit-viceroy":
        bench_brit_viceroy(cmake)
    elif action == "bench-treble-booster-language":
        bench_treble_booster_language(cmake)
    elif action == "bench-greer-lightspeed":
        bench_greer_lightspeed(cmake)
    elif action == "bench-grunt-boost":
        bench_grunt_boost(cmake)
    elif action == "bench-twelve-string-doubler":
        bench_twelve_string_doubler(cmake)
    elif action == "bench-audio-driven-synth":
        bench_audio_driven_synth(cmake)
    elif action == "bench-mono-guitar-synth-arpeggiator":
        bench_mono_guitar_synth_arpeggiator(cmake)
    elif action == "bench-lfo1-sync":
        bench_lfo1_sync(cmake)
    elif action == "bench-glooper":
        bench_glooper(cmake)
    elif action == "bench-deluxe-looper":
        bench_deluxe_looper(cmake)
    elif action == "bench-phrase-looper":
        bench_phrase_looper(cmake)
    elif action == "bench-poly-sustain":
        bench_poly_sustain(cmake)
    elif action == "bench-porta-preamp":
        bench_porta_preamp(cmake)
    elif action == "bench-shuffling-looper":
        bench_shuffling_looper(cmake)
    elif action == "bench-fractal-chorus-tempo":
        bench_fractal_chorus_tempo(cmake)
    elif action == "bench-fractal-global-mix-flanger":
        bench_fractal_global_mix_flanger(cmake)
    elif action == "bench-fender-tremolo-duty-cycle":
        bench_fender_tremolo_duty_cycle(cmake)
    elif action == "bench-pitch-ring-mod":
        bench_pitch_ring_mod(cmake)
    elif action == "bench-headrush-phaser-stereo":
        bench_headrush_phaser_stereo(cmake)
    elif action == "bench-fender-memory-delay":
        bench_fender_memory_delay(cmake)
    elif action == "bench-stadium-dynamics-sidechain":
        bench_stadium_dynamics_sidechain(cmake)
    elif action == "bench-compressor-gain-reduction":
        bench_compressor_gain_reduction(cmake)
    elif action == "bench-auto-swell-sidechain":
        bench_auto_swell_sidechain(cmake)
    elif action == "bench-fast-hard-gate":
        bench_fast_hard_gate(cmake)
    elif action == "bench-de-esser":
        bench_de_esser(cmake)
    elif action == "bench-gate-expander":
        bench_gate_expander(cmake)
    elif action == "bench-adaptive-noise-reducer":
        bench_adaptive_noise_reducer(cmake)
    elif action == "bench-plex-verb":
        bench_plex_verb(cmake)
    elif action == "bench-shimmer-reverb":
        bench_shimmer_reverb(cmake)
    elif action == "bench-fractal-ladder-filter":
        bench_fractal_ladder_filter(cmake)
    elif action == "bench-fractal-feedforward-comb":
        bench_fractal_feedforward_comb(cmake)
    elif action == "bench-stereo-filter-allpass":
        bench_stereo_filter_allpass(cmake)
    elif action == "bench-stereo-filter-lfo-shapes":
        bench_stereo_filter_lfo_shapes(cmake)
    elif action == "bench-stereo-harmonic-tremolo":
        bench_stereo_harmonic_tremolo(cmake)
    elif action == "bench-ratchet":
        bench_ratchet(cmake)
    elif action == "bench-nonlinear-reverb":
        bench_nonlinear_reverb(cmake)
    elif action == "bench-prime-eleven-reverb":
        bench_prime_eleven_reverb(cmake)
    elif action == "bench-prime-bbd-delay":
        build(cmake)
        print(f"CPU: {cpu_name()}")
        executable = BUILD_DIR / (
            "tabletfx_prime_bbd_delay_bench.exe"
            if os.name == "nt"
            else "tabletfx_prime_bbd_delay_bench"
        )
        run([str(executable)])
    elif action == "bench-heliosphere-delay":
        bench_heliosphere_delay(cmake)
    elif action == "bench-dynamic-bloom":
        bench_dynamic_bloom(cmake)
    elif action == "bench-crystal-echoes":
        bench_crystal_echoes(cmake)
    elif action == "bench-fractal-chromatic-pitch":
        bench_fractal_chromatic_pitch(cmake)
    elif action == "bench-fractal-chromatic-pitch-profiles":
        bench_fractal_chromatic_pitch_profiles(cmake)
    elif action == "bench-fractal-chromatic-pitch-balance":
        bench_fractal_chromatic_pitch_balance(cmake)
    elif action == "bench-fractal-chromatic-pitch-global-mix":
        bench_fractal_chromatic_pitch_global_mix(cmake)
    elif action == "bench-fractal-chromatic-pitch-bypass":
        bench_fractal_chromatic_pitch_bypass(cmake)
    elif action == "bench-pre-pedal-pitch-engine":
        build(cmake, "tabletfx_pre_pedal_pitch_engine_bench")
        print(f"CPU: {cpu_name()}")
        executable = BUILD_DIR / (
            "tabletfx_pre_pedal_pitch_engine_bench.exe"
            if os.name == "nt"
            else "tabletfx_pre_pedal_pitch_engine_bench"
        )
        run([str(executable)])
    elif action == "bench-crisscross-delay":
        bench_crisscross_delay(cmake)
    elif action == "bench-tesselator-delay":
        bench_tesselator_delay(cmake)
    elif action == "bench-reverse-reverb":
        bench_reverse_reverb(cmake)
    elif action == "bench-barber-pole-phaser":
        bench_barber_pole_phaser(cmake)
    elif action == "bench-acoustic-simulator":
        bench_acoustic_simulator(cmake)
    elif action == "bench-bass-attack-softener":
        bench_bass_attack_softener(cmake)
    elif action == "bench-pick-burst":
        bench_pick_burst(cmake)
    elif action == "bench-porta-box424":
        bench_porta_box424(cmake)
    elif action == "bench-multiband-compressor":
        bench_multiband_compressor(cmake)
    elif action == "bench-xr1-cabinet-ir-filters":
        bench_xr1_cabinet_ir_filters(cmake)
    elif action == "bench-headrush-phase-invert":
        bench_headrush_phase_invert(cmake)
    elif action == "bench-fractal-flanger-vco":
        bench_fractal_flanger_vco(cmake)
    elif action == "bench-prime-global-eq":
        bench_prime_global_eq(cmake)
    elif action == "bench-prime-rig-width":
        bench_prime_rig_width(cmake)
    elif action == "bench-xr1-global-output-eq":
        bench_xr1_global_output_eq(cmake)
    elif action == "bench-fender-harmonic-tremolo-mode":
        bench_fender_harmonic_tremolo_mode(cmake)
    elif action == "bench-step-tremolo":
        bench_step_tremolo(cmake)
    elif action == "bench-tone-master-tube-bias-tremolo":
        bench_tone_master_tube_bias_tremolo(cmake)
    elif action == "bench-fractal-tremolo-ducking":
        bench_fractal_tremolo_ducking(cmake)
    elif action == "windows-build":
        build_windows(cmake)
    elif action == "windows-test-build-target":
        build_windows_test_target(cmake, args.build_target)
    elif action == "bench-fractal-global-mix-delay":
        bench_fractal_global_mix_delay(cmake)
    elif action == "bench-delay-tap-tempo":
        bench_delay_tap_tempo(cmake)
    elif action == "bench-standard-delay-range":
        bench_standard_delay_range(cmake)
    elif action == "bench-rhythm-tap-input-gain":
        bench_rhythm_tap_input_gain(cmake)
    elif action == "bench-fractal-surround-delay":
        bench_fractal_surround_delay(cmake)
    elif action == "bench-fractal-plex-detune":
        bench_fractal_plex_detune(cmake)
    elif action == "bench-plex-delay-time-lfo":
        bench_plex_delay_time_lfo(cmake)
    elif action == "bench-fractal-megatap-global-mix":
        bench_fractal_megatap_global_mix(cmake)
    elif action == "bench-fractal-multitap-global-mix":
        bench_fractal_multitap_global_mix(cmake)
    elif action == "bench-fractal-phaser-global-mix":
        bench_fractal_phaser_global_mix(cmake)
    elif action == "bench-fractal-global-mix-additional":
        bench_fractal_global_mix_additional(cmake)
    elif action == "bench-resonator":
        bench_resonator(cmake)
    elif action == "bench-studio-pan-delay":
        bench_studio_pan_delay(cmake)
    elif action == "bench-essex-vibe":
        bench_essex_vibe(cmake)
    elif action == "bench-synth-texture-reverb":
        bench_synth_texture_reverb(cmake)
    elif action == "bench-spectral-reverb":
        bench_spectral_reverb(cmake)
    elif action == "bench-chamber-reverb":
        bench_chamber_reverb(cmake)
    elif action == "bench-plate-reverb":
        bench_plate_reverb(cmake)
    elif action == "bench-dattorro-reverb":
        bench_dattorro_reverb(cmake)
    elif action == "bench-envelope-wah":
        bench_envelope_wah(cmake)
    elif action == "bench-tonegrid-studio-compressor":
        bench_tonegrid_studio_compressor(cmake)
    elif action == "bench-spring-reverb-wet-tone":
        bench_spring_reverb_wet_tone(cmake)
    elif action == "bench-celestial-reverb":
        bench_celestial_reverb(cmake)
    elif action == "bench-room-reverb-freeze":
        bench_room_reverb_freeze(cmake)
    elif action in {"bench-hall-reverb-diffuse", "bench-hall-reverb-dispersion"}:
        bench_hall_reverb_diffuse(cmake)
    elif action == "bench-prime-drum-machine":
        bench_prime_drum_machine(cmake)
    elif action == "bench-multi-delay-echo-drive":
        bench_multi_delay_echo_drive(cmake)
    elif action == "bench-multi-delay-ringmod":
        bench_multi_delay_ringmod(cmake)
    elif action == "bench-fractal-three-voice-synth-mix":
        bench_fractal_three_voice_synth_mix(cmake)
    elif action == "bench-fractal-three-voice-synth-bass":
        bench_fractal_three_voice_synth_bass(cmake)
    elif action == "bench-euclidean-delay":
        bench_euclidean_delay(cmake)
    elif action == "bench-headrush-bbd-mode":
        bench_headrush_bbd_mode(cmake)
    elif action == "bench-shelf-tilt-eq":
        bench_shelf_tilt_eq(cmake)
    elif action == "bench-guitar-graphic-eq":
        bench_guitar_graphic_eq(cmake)
    elif action == "bench-adt-spread":
        bench_adt_spread(cmake)
    elif action == "bench-rotary-tone":
        bench_rotary_tone(cmake)
    elif action == "bench-nam-model-runtime":
        bench_nam_model_runtime(cmake)
    elif action == "bench-nam-model-library-pack":
        bench_nam_model_library_pack(cmake)
    elif action == "bench-cabinet-ir-library":
        bench_cabinet_ir_library(cmake)
    elif action == "test-windows-cabinet-ir-library-bench":
        test_windows_cabinet_ir_library_bench()
    elif action == "test-windows-nam-model-library-pack-bench":
        test_windows_nam_model_library_pack_bench()
    elif action == "bench-nam-model-quality":
        bench_nam_model_quality(cmake)
    elif action == "bench-preset-graph-runtime":
        bench_preset_graph_runtime(cmake)
    elif action == "bench-output-dsp":
        bench_output_dsp(cmake)
    elif action == "bench-wasapi-nam-model-route":
        bench_wasapi_nam_model_route(cmake)


def bench_fractal_global_mix_delay(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_global_mix_delay_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_global_mix_delay_bench"
    )
    run([str(executable)])


def bench_delay_tap_tempo(cmake: str) -> None:
    build(cmake, "tabletfx_delay_tap_tempo_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_delay_tap_tempo_bench.exe"
        if os.name == "nt"
        else "tabletfx_delay_tap_tempo_bench"
    )
    run([str(executable)])


def bench_standard_delay_range(cmake: str) -> None:
    build(cmake, "tabletfx_standard_delay_range_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_standard_delay_range_bench.exe"
        if os.name == "nt"
        else "tabletfx_standard_delay_range_bench"
    )
    run([str(executable)])


def bench_rhythm_tap_input_gain(cmake: str) -> None:
    build(cmake, "tabletfx_rhythm_tap_input_gain_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_rhythm_tap_input_gain_bench.exe"
        if os.name == "nt"
        else "tabletfx_rhythm_tap_input_gain_bench"
    )
    run([str(executable)])


def bench_fractal_surround_delay(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_surround_delay_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_surround_delay_bench"
    )
    run([str(executable)])


def bench_fractal_plex_detune(cmake: str) -> None:
    configure(cmake)
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_fractal_plex_shift_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_plex_shift_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_plex_shift_bench"
    )
    run([str(executable)])


def bench_plex_delay_time_lfo(cmake: str) -> None:
    configure(cmake)
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_plex_delay_time_lfo_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_plex_delay_time_lfo_bench.exe"
        if os.name == "nt"
        else "tabletfx_plex_delay_time_lfo_bench"
    )
    run([str(executable)])


def bench_fractal_megatap_global_mix(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_megatap_global_mix_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_megatap_global_mix_bench"
    )
    run([str(executable)])


def bench_fractal_multitap_global_mix(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_multitap_global_mix_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_multitap_global_mix_bench"
    )
    run([str(executable)])


def bench_fractal_phaser_global_mix(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_phaser_global_mix_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_phaser_global_mix_bench"
    )
    run([str(executable)])


def bench_fractal_global_mix_additional(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_global_mix_additional_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_global_mix_additional_bench"
    )
    run([str(executable)])


def bench_resonator(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_resonator_bench.exe" if os.name == "nt" else "tabletfx_resonator_bench"
    )
    run([str(executable)])


def bench_studio_pan_delay(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_studio_pan_delay_bench.exe"
        if os.name == "nt"
        else "tabletfx_studio_pan_delay_bench"
    )
    run([str(executable)])


def bench_essex_vibe(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_essex_vibe_bench.exe" if os.name == "nt" else "tabletfx_essex_vibe_bench"
    )
    run([str(executable)])


def bench_synth_texture_reverb(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_synth_texture_reverb_bench.exe"
        if os.name == "nt"
        else "tabletfx_synth_texture_reverb_bench"
    )
    run([str(executable)])


def bench_spectral_reverb(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_spectral_reverb_bench.exe"
        if os.name == "nt"
        else "tabletfx_spectral_reverb_bench"
    )
    run([str(executable)])


def bench_chamber_reverb(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_chamber_reverb_bench.exe"
        if os.name == "nt"
        else "tabletfx_chamber_reverb_bench"
    )
    run([str(executable)])


def bench_plate_reverb(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_plate_reverb_bench.exe"
        if os.name == "nt"
        else "tabletfx_plate_reverb_bench"
    )
    run([str(executable)])


def bench_dattorro_reverb(cmake: str) -> None:
    build(cmake, "tabletfx_dattorro_reverb_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_dattorro_reverb_bench.exe"
        if os.name == "nt"
        else "tabletfx_dattorro_reverb_bench"
    )
    run([str(executable)])


def bench_envelope_wah(cmake: str) -> None:
    build(cmake, "tabletfx_envelope_wah_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_envelope_wah_bench.exe"
        if os.name == "nt"
        else "tabletfx_envelope_wah_bench"
    )
    run([str(executable)])


def bench_tonegrid_studio_compressor(cmake: str) -> None:
    build(cmake, "tabletfx_studio_compressor_bank_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_studio_compressor_bank_bench.exe"
        if os.name == "nt"
        else "tabletfx_studio_compressor_bank_bench"
    )
    run([str(executable)])


def bench_spring_reverb_wet_tone(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_spring_reverb_wet_tone_bench.exe"
        if os.name == "nt"
        else "tabletfx_spring_reverb_wet_tone_bench"
    )
    run([str(executable)])


def bench_celestial_reverb(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_celestial_reverb_bench.exe"
        if os.name == "nt"
        else "tabletfx_celestial_reverb_bench"
    )
    run([str(executable)])


def bench_prime_drum_machine(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_prime_drum_machine_bench.exe"
        if os.name == "nt"
        else "tabletfx_prime_drum_machine_bench"
    )
    run([str(executable)])


def bench_fractal_three_voice_synth_mix(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_three_voice_synth_mix_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_three_voice_synth_mix_bench"
    )
    run([str(executable)])


def bench_fractal_three_voice_synth_bass(cmake: str) -> None:
    configure(cmake)
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_fractal_three_voice_synth_bass_latency_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_three_voice_synth_bass_latency_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_three_voice_synth_bass_latency_bench"
    )
    run([str(executable)])


def bench_fractal_chromatic_pitch(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_chromatic_pitch_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_chromatic_pitch_bench"
    )
    run([str(executable)])


def bench_fractal_chromatic_pitch_profiles(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_chromatic_pitch_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_chromatic_pitch_bench"
    )
    run([str(executable), "--profiles-only"])


def bench_fractal_chromatic_pitch_balance(cmake: str) -> None:
    build(cmake, "tabletfx_fractal_chromatic_pitch_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_chromatic_pitch_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_chromatic_pitch_bench"
    )
    run([str(executable), "--balance-only"])


def bench_fractal_chromatic_pitch_global_mix(cmake: str) -> None:
    build(cmake, "tabletfx_fractal_chromatic_pitch_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_chromatic_pitch_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_chromatic_pitch_bench"
    )
    run([str(executable), "--global-mix-only"])


def bench_fractal_chromatic_pitch_bypass(cmake: str) -> None:
    build(cmake, "tabletfx_fractal_chromatic_pitch_bench")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_fractal_chromatic_pitch_bench.exe"
        if os.name == "nt"
        else "tabletfx_fractal_chromatic_pitch_bench"
    )
    run([str(executable), "--bypass-only"])


def bench_euclidean_delay(cmake: str) -> None:
    build(cmake)
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_euclidean_delay_bench.exe"
        if os.name == "nt"
        else "tabletfx_euclidean_delay_bench"
    )
    run([str(executable)])


def bench_headrush_bbd_mode(cmake: str) -> None:
    configure(cmake)
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_headrush_bbd_mode_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_headrush_bbd_mode_bench.exe"
        if os.name == "nt"
        else "tabletfx_headrush_bbd_mode_bench"
    )
    run([str(executable)])


def bench_shelf_tilt_eq(cmake: str) -> None:
    build(cmake, "tabletfx_offline")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_offline.exe" if os.name == "nt" else "tabletfx_offline"
    )
    run([str(executable), "--bench-shelf-tilt-eq"])


def bench_guitar_graphic_eq(cmake: str) -> None:
    build(cmake, "tabletfx_offline")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_offline.exe" if os.name == "nt" else "tabletfx_offline"
    )
    run([str(executable), "--bench-guitar-graphic-eq"])


def bench_adt_spread(cmake: str) -> None:
    build(cmake, "tabletfx_offline")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_offline.exe" if os.name == "nt" else "tabletfx_offline"
    )
    run([str(executable), "--bench-adt-spread"])


def bench_rotary_tone(cmake: str) -> None:
    build(cmake, "tabletfx_offline")
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_offline.exe" if os.name == "nt" else "tabletfx_offline"
    )
    run([str(executable), "--bench-rotary-tone"])


def bench_glooper(cmake: str) -> None:
    configure(cmake)
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_glooper_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_glooper_bench.exe" if os.name == "nt" else "tabletfx_glooper_bench"
    )
    run([str(executable)])


def bench_deluxe_looper(cmake: str) -> None:
    configure(cmake)
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_deluxe_looper_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_deluxe_looper_bench.exe"
        if os.name == "nt"
        else "tabletfx_deluxe_looper_bench"
    )
    run([str(executable)])


def bench_phrase_looper(cmake: str) -> None:
    configure(cmake)
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_phrase_looper_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_phrase_looper_bench.exe"
        if os.name == "nt"
        else "tabletfx_phrase_looper_bench"
    )
    run([str(executable)])


def bench_poly_sustain(cmake: str) -> None:
    configure(cmake)
    run([cmake, "--build", str(BUILD_DIR), "--target",
         "tabletfx_poly_sustain_bench", "--parallel",
         str(min(4, os.cpu_count() or 1))])
    print(f"CPU: {cpu_name()}")
    executable = BUILD_DIR / (
        "tabletfx_poly_sustain_bench.exe"
        if os.name == "nt"
        else "tabletfx_poly_sustain_bench"
    )
    run([str(executable)])


if __name__ == "__main__":
    main()
