#!/usr/bin/env python3
"""Show only changed hunks relevant to the Fractal chromatic-pitch checkpoint."""

from __future__ import annotations

import subprocess


PATHS = (
    "CMakeLists.txt", "Makefile", "make/effects.mk", "make/publish.mk",
    "include/tabletfx/effects.hpp",
    "include/tabletfx/effects/fractal_chromatic_pitch.hpp",
    "src/effects.cpp", "src/effects/fractal_chromatic_pitch.cpp",
    "src/offline_render.cpp", "src/web/wasm_chain.cpp", "scripts/web.py",
    "scripts/run_cmake.py", "apps/fractal_chromatic_pitch_bench.cpp",
    "tests/test_fractal_chromatic_pitch.cpp", "tests/test_offline_cli.py",
    "web/app.js", "web/audio-worklet.js", "web/index.html",
    "FLAGSHIP_EFFECT_COMPARISON.md", "EFFECTS_MATRIX.md",
    "LATENCY_AND_QUALITY.md", "IMPLEMENTATION_CHECKLIST.md",
    "RESEARCH.md", "brand/FRACTAL.md", "research-state.json",
)
NEEDLES = (
    "FractalChromaticPitch", "fractal_chromatic_pitch",
    "fractal-chromatic-pitch", "fractalChromaticPitch",
    "Dual Chromatic", "Dual Chromatic Pitch", "Chromatic Pitch",
)


def run_git(*args: str) -> str:
    result = subprocess.run(["git", *args], check=False,
                            capture_output=True, text=True)
    if result.returncode:
        return f"<git error {result.returncode}: {result.stderr.strip()}>"
    return result.stdout


def relevant_hunks(diff: str) -> list[str]:
    header: list[str] = []
    hunks: list[list[str]] = []
    for line in diff.splitlines():
        if line.startswith("@@ "):
            hunks.append([line])
        elif hunks:
            hunks[-1].append(line)
        else:
            header.append(line)
    selected = ["\n".join(hunk) for hunk in hunks
                if any(needle in "\n".join(hunk) for needle in NEEDLES)]
    return selected


def main() -> None:
    print("Fractal Chromatic Pitch changed hunks against HEAD:")
    for path in PATHS:
        status = run_git("status", "--short", "--", path).strip()
        diff = run_git("diff", "--no-ext-diff", "--unified=3", "HEAD", "--", path)
        hunks = relevant_hunks(diff)
        if status or hunks:
            print(f"\n[{status or 'no tracked status'}] {path}")
        for hunk in hunks:
            print(hunk)
        if not hunks and status:
            print("<no keyword-matched tracked hunk; new-file or non-matching edits need review>")


if __name__ == "__main__":
    main()
