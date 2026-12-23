#!/usr/bin/env python3
"""Print bounded Ratchet draft and integration contexts for review."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def show(path: str, *needles: str, radius: int = 5, full: bool = False) -> None:
    target = ROOT / path
    if not target.is_file():
        print(f"===== {path} (missing) =====")
        return
    lines = target.read_text(encoding="utf-8").splitlines()
    print(f"===== {path} =====")
    if full:
        spans = [(1, len(lines))]
    else:
        matches = [
            index
            for index, line in enumerate(lines)
            if any(needle in line for needle in needles)
        ]
        merged: list[list[int]] = []
        for index in matches:
            start = max(0, index - radius)
            end = min(len(lines), index + radius + 1)
            if merged and start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        spans = [(start + 1, end) for start, end in merged]
    for start, end in spans:
        print(f"--- lines {start}-{end} ---")
        for number in range(start, end + 1):
            print(f"{number:5}: {lines[number - 1]}")


show("include/tabletfx/effects/ratchet.hpp", full=True)
show("src/effects/ratchet.cpp", full=True)
show("tests/test_ratchet.cpp", full=True)
show("apps/ratchet_bench.cpp", full=True)
show("CMakeLists.txt", "src/effects/stereo_harmonic_tremolo.cpp", "tabletfx_stereo_harmonic_tremolo_bench", "tabletfx_stereo_harmonic_tremolo_tests", "add_library(tabletfx_core", radius=8)
show("include/tabletfx/effects.hpp", "stereo_harmonic_tremolo.hpp", radius=3)
show("src/web/wasm_chain.cpp", "std::uint32_t effect_count", "index == 133U", "case 133U", "stereo_harmonic_tremolo_->reset()", "bytes += stereo_harmonic_tremolo_", "stereo_harmonic_tremolo_ != nullptr", "configure_stereo_harmonic_tremolo", "std::unique_ptr<tabletfx::StereoHarmonicTremolo>", "tf_chain_set_stereo_harmonic_tremolo", radius=4)
show("web/index.html", 'data-effect="133"', "aria-label=\"Stereo Harmonic Tremolo controls\"", radius=3)
show("web/app.js", "stereoHarmonicTremolo:", "const stereoHarmonicTremoloRate", "async function runStereoHarmonicTremoloBrowserSmokeTest", "category === \"modulation\"", radius=4)
show("web/app.js", "async function runStereoHarmonicTremoloBrowserSmokeTest", radius=150)
show("web/app.js", 'new URLSearchParams(location.search).get("selftest") === "stereo-harmonic-tremolo"', radius=16)
show("web/audio-worklet.js", 'index === EFFECTS.indexOf("stereo-harmonic-tremolo")', "type: \"stereo-harmonic-tremolo\"", radius=12)
show("make/effects.mk", "stereo-harmonic-tremolo", radius=4)
show("scripts/run_cmake.py", "bench_stereo_harmonic_tremolo", radius=6)
show("scripts/web.py", "stereo_harmonic_tremolo", radius=5)
show("scripts/web.py", '"test-stereo-harmonic-tremolo"', radius=12)
show("EFFECTS_MATRIX.md", "Current picker additions and classifications", "The current categorized browser picker has 134", radius=2)
show("FLAGSHIP_EFFECT_COMPARISON.md", "Line 6 Helix Stadium XL", "Stadium XL —", radius=3)
show("IMPLEMENTATION_CHECKLIST.md", "Line 6 Helix Stadium XL", "Helix Stadium XL —", radius=3)
show("LATENCY_AND_QUALITY.md", "Stereo Harmonic Tremolo", radius=2)
show("RESEARCH.md", "Line 6 Helix Stadium", radius=2)
show("research-state.json", '"feature": "Stereo Harmonic Tremolo', radius=2)
