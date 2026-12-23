#!/usr/bin/env python3
"""Read-only, focused inspection of the repository's active effect drafts."""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

EFFECTS = {
    "multiband-compressor": {
        "core": (
            "include/tabletfx/effects/multiband_compressor.hpp",
            "src/effects/multiband_compressor.cpp",
            "tests/test_multiband_compressor.cpp",
            "apps/multiband_compressor_bench.cpp",
        ),
        "shared": (
            "CMakeLists.txt",
            "EFFECTS_MATRIX.md",
            "FLAGSHIP_EFFECT_COMPARISON.md",
            "IMPLEMENTATION_CHECKLIST.md",
            "LATENCY_AND_QUALITY.md",
            "RESEARCH.md",
            "research-state.json",
            "apps/offline_render.cpp",
            "make/effects.mk",
            "make/publish.mk",
            "scripts/publish_checkpoint.py",
            "scripts/run_cmake.py",
            "scripts/web.py",
            "src/web/wasm_chain.cpp",
            "web/app.js",
            "web/audio-worklet.js",
            "web/index.html",
        ),
        "markers": re.compile(
            r"multiband|multiband_compressor|MultibandCompressor|"
            r"TwelveDbPerOctave|TwentyFourDbPerOctave|\bmuted\b|"
            r"Three.band Compressor|auto|transient",
            re.IGNORECASE,
        ),
    },
    "acoustic-simulator": {
        "core": (
            "include/tabletfx/effects/acoustic_simulator.hpp",
            "src/effects/acoustic_simulator.cpp",
            "tests/test_acoustic_simulator.cpp",
            "apps/acoustic_simulator_bench.cpp",
        ),
        "shared": (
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
            "src/web/wasm_chain.cpp",
            "web/app.js",
            "web/audio-worklet.js",
            "web/index.html",
        ),
        "markers": re.compile(
            r"acoustic simulator|acoustic_simulator|AcousticSimulator",
            re.IGNORECASE,
        ),
    },
}


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def print_context(path: str, markers: re.Pattern[str], limit: int = 180) -> None:
    source = ROOT / path
    if not source.is_file():
        return
    lines = source.read_text(encoding="utf-8", errors="replace").splitlines()
    windows: list[tuple[int, int]] = []
    for index, line in enumerate(lines):
        if markers.search(line):
            start, end = max(0, index - 2), min(len(lines), index + 3)
            if windows and start <= windows[-1][1]:
                windows[-1] = (windows[-1][0], max(windows[-1][1], end))
            else:
                windows.append((start, end))
    if not windows:
        return
    print(f"\nCurrent source context: {path}")
    emitted = 0
    for start, end in windows:
        for index in range(start, end):
            if emitted >= limit:
                print(f"  … context limit reached; {len(lines) - index} later lines omitted")
                return
            print(f"  {index + 1}: {lines[index]}")
            emitted += 1


def print_make_rules(effect: str) -> None:
    key = "multiband" if effect == "multiband-compressor" else "acoustic"
    pattern = re.compile(rf"(?:\.PHONY:|\S[^:]*:)?.*{key}.*", re.IGNORECASE)
    for path in ("make/effects.mk", "make/publish.mk"):
        source = ROOT / path
        if not source.is_file():
            continue
        selected = [
            f"  {index}: {line}"
            for index, line in enumerate(source.read_text(encoding="utf-8").splitlines(), 1)
            if pattern.search(line)
        ]
        print(f"\nMatching Makefile lines: {path}")
        print("\n".join(selected) if selected else "  none")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--effect", required=True, choices=sorted(EFFECTS))
    parser.add_argument(
        "--section", choices=("all", "core", "web"), default="all"
    )
    args = parser.parse_args()
    spec = EFFECTS[args.effect]
    paths = (*spec["core"], *spec["shared"])
    print(f"Effect draft: {args.effect}")
    status = git("status", "--short", "--", *paths).rstrip()
    print("Scoped worktree/index status:")
    print(status or "  clean")

    cached = git("diff", "--cached", "--no-ext-diff", "--unified=2", "--", *paths)
    print("\nScoped staged diff:")
    print(cached if cached else "  none")

    core_stat = git("diff", "--stat", "--", *spec["core"])
    print("\nCore draft diff summary:")
    print(core_stat if core_stat else "  none")

    markers = spec["markers"]
    if args.section == "core":
        context_paths = spec["core"]
    elif args.section == "web":
        context_paths = tuple(
            path for path in spec["shared"]
            if path in (
                "scripts/web.py", "src/web/wasm_chain.cpp", "web/app.js",
                "web/audio-worklet.js", "web/index.html",
            )
        )
    else:
        context_paths = (*spec["core"], *spec["shared"])
    print(f"\nEffect-specific {args.section} context:")
    for path in context_paths:
        focus_markers = markers
        if path == "scripts/web.py":
            focus_markers = re.compile(
                r"def browser_test|crystal_echoes_only|crisscross_delay_only|"
                r"test-crystal-echoes|test-crisscross-delay|def main"
            )
        elif path == "web/app.js":
            focus_markers = re.compile(
                r"multiband|Three.band Compressor|runCrisscrossDelayBrowserSmokeTest|"
                r"runBrowserSelfTest|selftest=crisscross-delay"
            )
        print_context(path, focus_markers, limit=320 if path == "web/app.js" else 180)
    if args.section == "all":
        print_make_rules(args.effect)


if __name__ == "__main__":
    main()
