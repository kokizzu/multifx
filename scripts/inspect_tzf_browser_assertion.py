#!/usr/bin/env python3
"""Print the local Through-Zero Flanger browser assertion and DSP mappings."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def contexts(relative: str, needles: tuple[str, ...], before: int, after: int) -> None:
    path = ROOT / relative
    lines = path.read_text(encoding="utf-8").splitlines()
    matches: list[tuple[int, str]] = []
    for needle in needles:
        for index, line in enumerate(lines):
            if needle.lower() in line.lower():
                matches.append((index, needle))
    if not matches:
        print(f"No requested markers found in {relative}.")
        return
    seen: set[int] = set()
    print(f"===== {relative} =====")
    for index, needle in matches:
        if index in seen:
            continue
        seen.add(index)
        start = max(0, index - before)
        end = min(len(lines), index + after + 1)
        print(f"--- line {index + 1}, marker {needle!r} ---")
        for line_number in range(start, end):
            print(f"{line_number + 1}: {lines[line_number]}")


def main() -> None:
    contexts(
        "web/app.js",
        (
            "Through-Zero Flanger modes/curves/high cut/bypass reset",
            "captureBypassReenable",
            "bypassResetRms",
            "const captureMode = async (mode",
        ),
        before=32,
        after=75,
    )
    contexts(
        "web/app.js",
        (
            "const manualThruZeroFlangerControls",
            "function updateManualThruZeroFlanger",
            '"manualThruZeroFlanger"',
        ),
        before=8,
        after=24,
    )
    contexts(
        "scripts/web.py",
        ("fractal_tzf_auto_only", '"test-fractal-tzf-auto"'),
        before=8,
        after=12,
    )
    contexts(
        "src/web/wasm_chain.cpp",
        (
            "parameters.lfo_high_cut_hz",
            "parameters.lfo_bypass_reset",
            "parameters.auto_depth",
        ),
        before=8,
        after=8,
    )
    contexts(
        "web/audio-worklet.js",
        ("manualThruZeroFlanger", "setManualThruZeroFlanger", "fractalAutoDepth"),
        before=10,
        after=16,
    )
    contexts(
        "apps/offline_render.cpp",
        ("ManualThruZeroFlanger", "manual-thru-zero", "lfo_high_cut"),
        before=8,
        after=14,
    )
    contexts(
        "tests/test_manual_thru_zero_flanger.cpp",
        ("lfo_high_cut_hz", "filtered_excursion", "lfo_bypass_reset"),
        before=8,
        after=15,
    )


if __name__ == "__main__":
    main()
