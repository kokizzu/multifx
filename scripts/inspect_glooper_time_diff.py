#!/usr/bin/env python3
"""Print changed lines on the Glooper Time implementation paths."""

from __future__ import annotations

import subprocess
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
PATHS = (
    "include/tabletfx/effects/glooper.hpp",
    "src/effects/glooper.cpp",
    "tests/test_glooper.cpp",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "LATENCY_AND_QUALITY.md",
    "research-state.json",
    "IMPLEMENTATION_CHECKLIST.md",
    "apps/glooper_bench.cpp",
    "brand/FENDER.md",
)


def git(*args: str) -> str:
    completed = subprocess.run(
        ["git", *args], cwd=ROOT, check=True, text=True, capture_output=True,
    )
    return completed.stdout


def main() -> int:
    print(f"HEAD: {git('rev-parse', 'HEAD').strip()}")
    print(f"branch: {git('branch', '--show-current').strip()}")
    print(f"upstream: {git('rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}').strip()}")
    print(f"upstream SHA: {git('rev-parse', '@{u}').strip()}")
    print("## Glooper Time paths changed against HEAD")
    changed = set(git("diff", "--name-only", "HEAD", "--", *PATHS).splitlines())
    print(f"changed candidate paths: {[ascii(candidate) for candidate in sorted(changed)]}")
    for path in sorted(changed):
        diff = git("diff", "--no-ext-diff", "--unified=0", "HEAD", "--", path)
        lines = diff.splitlines()
        hunks: list[list[str]] = []
        for line in lines:
            if line.startswith("@@"):
                hunks.append([line])
            elif hunks:
                hunks[-1].append(line)
        relevant: list[list[str]] = []
        for hunk in hunks:
            changed = [line[1:] for line in hunk[1:] if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))]
            if any(
                re.search(r"glooper|time_seconds|time_limit|glooperlanecontrols|capture time|time capture|glooper_parameters", line, re.I)
                for line in changed
            ):
                relevant.append(hunk)
        print(f"### {path}: {len(relevant)} Glooper/Time hunks of {len(hunks)} total")
        for hunk in relevant:
            for line in hunk:
                if line.startswith(("@@", "+", "-")) and not line.startswith(("+++", "---")):
                    print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
