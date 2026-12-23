#!/usr/bin/env python3
"""Print bounded, line-numbered source from explicit repository-relative paths."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MAX_LINES = 320
HARD_MAX_LINES = 600
EFFECT_FILES = {
    "fractal-chromatic-pitch": (
        ("include/tabletfx/effects/fractal_chromatic_pitch.hpp", 1),
        ("src/effects/fractal_chromatic_pitch.cpp", 1),
        ("src/effects/fractal_chromatic_pitch.cpp", 321),
        ("tests/test_fractal_chromatic_pitch.cpp", 1),
        ("tests/test_fractal_chromatic_pitch.cpp", 321),
        ("apps/fractal_chromatic_pitch_bench.cpp", 1),
    ),
    "checkpoint-publication-context": (
        ("Makefile", 1),
        ("make/research.mk", 1),
        ("scripts/publish_checkpoint.py", 1),
        ("scripts/checkpoint_line_selectors.py", 1),
    ),
    "fractal-chromatic-feedback": (
        ("src/effects/fractal_chromatic_pitch.cpp", 300, 201),
        ("tests/test_fractal_chromatic_pitch.cpp", 1, 120),
        ("tests/test_fractal_chromatic_pitch.cpp", 350, 71),
    ),
}


def inspect_path(raw_path: str, max_lines: int, start_line: int = 1) -> bool:
    candidate = Path(raw_path)
    if candidate.is_absolute() or ".." in candidate.parts:
        print(f"REJECTED {raw_path}: expected a repository-relative path without '..'")
        return False

    try:
        resolved = (REPO_ROOT / candidate).resolve(strict=True)
        resolved.relative_to(REPO_ROOT)
    except (OSError, ValueError):
        print(f"REJECTED {raw_path}: missing path or path resolves outside the repository")
        return False

    if not resolved.is_file():
        print(f"REJECTED {raw_path}: not a regular file")
        return False

    try:
        lines = resolved.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as error:
        print(f"REJECTED {raw_path}: cannot read file: {error}")
        return False

    start = max(1, start_line)
    stop = min(len(lines), start - 1 + max_lines)
    print(
        f"===== {candidate.as_posix()} ({len(lines)} lines; showing {start}-{stop}) ====="
    )
    for number in range(start, stop + 1):
        line = lines[number - 1]
        print(f"{number:5}: {line}")
    if stop < len(lines):
        print(f"... truncated after line {stop}; rerun with a later range to inspect more")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-lines", type=int, default=DEFAULT_MAX_LINES)
    parser.add_argument("--effect", choices=tuple(EFFECT_FILES))
    parser.add_argument("files", nargs="*")
    args = parser.parse_args()

    if not 1 <= args.max_lines <= HARD_MAX_LINES:
        parser.error(f"--max-lines must be between 1 and {HARD_MAX_LINES}")

    if args.effect and args.files:
        parser.error("use either --effect or explicit file paths, not both")
    files = args.files or EFFECT_FILES.get(args.effect, ())
    if not files:
        parser.error("provide explicit file paths or select a named effect/context")

    ok = True
    for selection in files:
        if isinstance(selection, tuple):
            if len(selection) == 3:
                raw_path, start_line, selection_max_lines = selection
            else:
                raw_path, start_line = selection
                selection_max_lines = args.max_lines
        else:
            raw_path, start_line, selection_max_lines = selection, 1, args.max_lines
        ok = inspect_path(raw_path, selection_max_lines, start_line) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
