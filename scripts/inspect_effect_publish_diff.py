#!/usr/bin/env python3
"""Read-only staged, unstaged, and combined diffs for named effect checkpoints."""

from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys


REPO_ROOT = Path(__file__).resolve().parents[1]
MAX_DIFF_LINES = 800
PATHS = {
    "fractal-chromatic-pitch": (
        "make/effects.mk",
        "scripts/run_cmake.py",
        "CMakeLists.txt",
        "scripts/checkpoint_line_selectors.py",
        "scripts/test_checkpoint_line_selectors.py",
        "scripts/plan_fractal_chromatic_pitch_temp_index.py",
    ),
    "fractal-custom-shifter": (
        "FLAGSHIP_EFFECT_COMPARISON.md",
        "scripts/checkpoint_line_selectors.py",
        "scripts/publish_checkpoint.py",
        "scripts/publish_isolated_checkpoint.py",
        "make/publish.mk",
        "web/app.js",
        "src/web/wasm_chain.cpp",
    ),
}


def git_diff(args: list[str]) -> str:
    result = subprocess.run(
        ["git", "diff", *args],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "git diff failed")
    return result.stdout


def print_diff(label: str, args: list[str], path: str) -> None:
    print(f"--- {label}: {path} ---")
    diff = git_diff([*args, "--", path])
    if not diff:
        print("(no changes)")
        return
    lines = diff.splitlines()
    for line in lines[:MAX_DIFF_LINES]:
        print(line)
    if len(lines) > MAX_DIFF_LINES:
        print(f"... truncated after {MAX_DIFF_LINES} diff lines")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("selection", choices=tuple(PATHS))
    args = parser.parse_args()

    try:
        for path in PATHS[args.selection]:
            candidate = (REPO_ROOT / path).resolve()
            candidate.relative_to(REPO_ROOT)
            print_diff("cached HEAD-to-index", ["--cached", "--no-ext-diff", "--unified=0", "HEAD"], path)
            print_diff("unstaged index-to-worktree", ["--no-ext-diff", "--unified=0"], path)
            print_diff("combined HEAD-to-worktree (review only)", ["--no-ext-diff", "--unified=0", "HEAD"], path)
    except (OSError, ValueError, RuntimeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
