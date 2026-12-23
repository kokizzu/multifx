#!/usr/bin/env python3
"""Print relevant existing flagship comparison/checklist lines for research."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOCS = (
    "IMPLEMENTATION_CHECKLIST.md",
)
TERMS = re.compile(
    r"Melofty|AXOM(?:\s+MAX)?|Tone Master Pro|Helix Stadium|Fractal FM9|"
    r"HeadRush Prime|XRecer|XR1",
    re.IGNORECASE,
)
CODE_TERMS = re.compile(r"acoustic.?sim|spring.?guru|kill.?seq|splicer", re.IGNORECASE)
CODE_FILES = (
    "CMakeLists.txt",
    "make/effects.mk",
    "include/tabletfx/effects.hpp",
    "src/effects.cpp",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "include/tabletfx/effects/acoustic_simulator.hpp",
    "src/effects/acoustic_simulator.cpp",
    "tests/test_acoustic_simulator.cpp",
    "apps/acoustic_simulator_bench.cpp",
)
FLANGER_PATHS = (
    "include/tabletfx/effects/flanger.hpp",
    "include/tabletfx/effects/manual_thru_zero_flanger.hpp",
    "src/effects/flanger.cpp",
    "src/effects/manual_thru_zero_flanger.cpp",
    "tests/test_manual_thru_zero_flanger.cpp",
)
DOC_CONTEXT_FILES = {
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "research-state.json",
}


def show_flanger_diff() -> int:
    for label, arguments in (
        ("staged", ["git", "diff", "--cached", "--", *FLANGER_PATHS]),
        ("unstaged", ["git", "diff", "--", *FLANGER_PATHS]),
    ):
        result = subprocess.run(
            arguments, cwd=ROOT, check=False, capture_output=True, text=True
        )
        if result.returncode:
            print(result.stderr, file=sys.stderr)
            return result.returncode
        print(f"## {label} flanger-related patch\n{result.stdout}")
    return 0


def show_flanger_source() -> int:
    paths = (
        ROOT / "include/tabletfx/effects/manual_thru_zero_flanger.hpp",
        ROOT / "src/effects/manual_thru_zero_flanger.cpp",
    )
    terms = re.compile(r"shape_lfo|lfo_phase_cycles_|lfo_waveform|lfo_high_cut|process\(|reset_modulation_phase|advance_lfo_phase", re.IGNORECASE)
    for path in paths:
        lines = path.read_text(encoding="utf-8").splitlines()
        selected: set[int] = set()
        for index, line in enumerate(lines):
            if terms.search(line):
                selected.update(range(max(0, index - 5), min(len(lines), index + 7)))
        print(f"## {path.relative_to(ROOT)}")
        last = -2
        for index in sorted(selected):
            if index > last + 1:
                print("...")
            print(f"{index + 1}: {lines[index]}")
            last = index
    return 0


def show_doc_context(selectors: list[str]) -> int:
    if not selectors:
        print(
            "Usage: make inspect-doc-context "
            "DOC_CONTEXT='EFFECTS_MATRIX.md::keyword FLAGSHIP_EFFECT_COMPARISON.md::keyword'"
        )
        return 2
    if len(selectors) > 12:
        print("At most 12 document selectors are allowed.", file=sys.stderr)
        return 2

    for selector in selectors:
        relative, separator, keyword = selector.partition("::")
        if not separator or not keyword.strip():
            print(f"Invalid document selector: {selector!r}; expected FILE::KEYWORD", file=sys.stderr)
            return 2
        if relative not in DOC_CONTEXT_FILES:
            print(f"Document is outside the bounded allowlist: {relative}", file=sys.stderr)
            return 2
        path = ROOT / relative
        if not path.is_file():
            print(f"Missing document: {relative}", file=sys.stderr)
            return 2

        lines = path.read_text(encoding="utf-8").splitlines()
        matches = [
            index for index, line in enumerate(lines)
            if keyword.casefold() in line.casefold()
        ]
        print(f"## {relative} :: {keyword} ({len(matches)} matches; showing up to 8)")
        selected: set[int] = set()
        for index in matches[:8]:
            selected.update(range(max(0, index - 2), min(len(lines), index + 3)))
        last = -2
        for index in sorted(selected):
            if index > last + 1:
                print("...")
            line = lines[index]
            if len(line) > 1600:
                line = line[:1600] + " … [line truncated]"
            print(f"{index + 1}: {line}")
            last = index
    return 0


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "flanger-diff":
        return show_flanger_diff()
    if len(sys.argv) > 1 and sys.argv[1] == "flanger-source":
        return show_flanger_source()
    if len(sys.argv) > 1 and sys.argv[1] == "doc-context":
        return show_doc_context(sys.argv[2:])
    for relative in DOCS:
        path = ROOT / relative
        if not path.is_file():
            continue
        matches = []
        for number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            line = raw_line.rstrip()
            if not TERMS.search(line):
                continue
            if "[ ]" not in line:
                continue
            matches.append((number, line[:320]))
        print(f"## {relative}: {len(matches)} open checklist lines for selected manufacturers")
        for number, line in matches:
            print(f"{number}: {line}")
    for relative in CODE_FILES:
        path = ROOT / relative
        if not path.is_file():
            continue
        matches = [
            (number, line.rstrip()[:240])
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
            if CODE_TERMS.search(line)
        ]
        print(f"## {relative}: {len(matches)} matching implementation/target lines")
        for number, line in matches:
            print(f"{number}: {line}")
    make_paths = [ROOT / "Makefile", *sorted((ROOT / "make").glob("*.mk"))]
    for effects_make in make_paths:
        if effects_make.is_file():
            print(f"## {effects_make.relative_to(ROOT)}: flanger target declarations")
            for number, raw_line in enumerate(effects_make.read_text(encoding="utf-8").splitlines(), 1):
                line = raw_line.rstrip()
                if "flanger" in line.lower() and (":" in line or line.lstrip().startswith(".PHONY:")):
                    print(f"{number}: {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
