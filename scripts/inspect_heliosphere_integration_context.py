#!/usr/bin/env python3
"""Print bounded, read-only context for the next Heliosphere wiring pass."""

from pathlib import Path


def show(path, needles, radius=5, max_matches=3):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    matches = [index for index, line in enumerate(lines) if any(n in line for n in needles)]
    print(f"===== {path}: matches={len(matches)} =====")
    if not matches:
        return
    chosen = set()
    for index in matches[:max_matches]:
        chosen.update(range(max(0, index - radius), min(len(lines), index + radius + 1)))
    previous = -2
    for index in sorted(chosen):
        if index > previous + 1:
            print("...")
        print(f"{index + 1}: {lines[index]}")
        previous = index


for path, needles, radius, limit in (
    ("include/tabletfx/effects.hpp", ("nonlinear_reverb",), 2, 2),
    ("src/effects.cpp", ("NonlinearReverb", "nonlinear_reverb"), 8, 3),
    ("src/web/wasm_chain.cpp", ("nonlinear_reverb", "index == 135U", "case 135U"), 3, 40),
    ("web/app.js", ("nonlinear-reverb", "Nonlinear Reverb"), 2, 40),
    ("web/audio-worklet.js", ("nonlinear-reverb", "nonlinearReverb"), 3, 12),
    ("web/index.html", ("Nonlinear Reverb", "data-effect=\"135\""), 2, 8),
    ("scripts/run_cmake.py", ("bench-nonlinear-reverb",), 7, 3),
    ("scripts/web.py", ("nonlinear_reverb_only", "test-nonlinear-reverb"), 6, 4),
    ("make/publish.mk", ("stadium-nonlinear-reverb",), 6, 3),
    ("scripts/publish_checkpoint.py", ("stadium-nonlinear-reverb",), 5, 3),
):
    show(path, needles, radius, limit)
show("scripts/run_cmake.py", ("def bench_nonlinear_reverb",), 14, 1)
