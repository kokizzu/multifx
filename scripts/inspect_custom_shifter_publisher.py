#!/usr/bin/env python3
"""Print exact Fractal Custom Shifter candidate diffs for checkpoint review."""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FEATURE_MARKERS = (
    "fractal_custom_shifter", "fractal-custom-shifter", "Custom Shifter",
    "custom shifter", "Crystal Echoes", "ID 146", "picker contains 147",
    "EFFECT_NAMES.length !== 147", "expectedEffectIds = Array.from({ length: 147",
)
PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "README.md",
    "RESEARCH.md",
    "brand/FRACTAL.md",
    "include/tabletfx/effects/fractal_custom_shifter.hpp",
    "make/effects.mk",
    "make/publish.mk",
    "research-state.json",
    "scripts/benchmark_fractal_custom_shifter.py",
    "scripts/checkpoint_line_selectors.py",
    "scripts/publish_checkpoint.py",
    "scripts/publish_isolated_checkpoint.py",
    "scripts/run_cmake.py",
    "scripts/test_checkpoint_line_selectors.py",
    "scripts/web.py",
    "src/effects/fractal_custom_shifter.cpp",
    "src/web/wasm_chain.cpp",
    "tests/test_fractal_custom_shifter.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout


def main() -> None:
    status = git("status", "--porcelain=v1", "--untracked-files=all")
    untracked = {
        line[3:] for line in status.splitlines() if line.startswith("?? ")
    }
    print("===== exact Custom Shifter candidates vs HEAD =====")
    for path in (tuple(sys.argv[1:]) or PATHS):
        if path in untracked:
            data = (ROOT / path).read_bytes()
            print(f"UNTRACKED {path} bytes={len(data)} sha256={hashlib.sha256(data).hexdigest()}")
            continue
        if path == "web/app.js":
            path_status = next(
                (line[:2] for line in status.splitlines() if line[3:] == path), "??",
            )
            print(f"===== {path} staged/unstaged status={path_status} =====")
            for label, args in (
                ("staged", ("diff", "--cached", "--no-ext-diff", "--unified=0")),
                ("unstaged", ("diff", "--no-ext-diff", "--unified=0")),
            ):
                stage_diff = git(*args, "--", path)
                print(f"--- {label} ---")
                for hunk in re.split(r"(?=^@@ )", stage_diff, flags=re.MULTILINE):
                    if not hunk.startswith("@@ "):
                        continue
                    changed = [
                        line for line in hunk.splitlines()
                        if (line.startswith("+") and not line.startswith("+++"))
                        or (line.startswith("-") and not line.startswith("---"))
                    ]
                    header = hunk.splitlines()[0]
                    if "EFFECT_NAMES" not in header and not any(
                        marker in line for marker in FEATURE_MARKERS for line in changed
                    ):
                        continue
                    print(header)
                    for index, line in enumerate(changed):
                        digest = hashlib.sha256((line + "\n").encode()).hexdigest()
                        excerpt = line if len(line) <= 240 else line[:237] + "..."
                        print(f"  {index:03d} sha256={digest} {excerpt}")
            continue
        diff = git("diff", "HEAD", "--no-ext-diff", "--unified=0", "--", path)
        if not diff:
            continue
        print(f"===== {path} =====")
        for hunk in re.split(r"(?=^@@ )", diff, flags=re.MULTILINE):
            if not hunk.startswith("@@ "):
                continue
            changed = [
                line for line in hunk.splitlines()
                if (line.startswith("+") and not line.startswith("+++"))
                or (line.startswith("-") and not line.startswith("---"))
            ]
            if not any(marker in line for marker in FEATURE_MARKERS for line in changed):
                continue
            digest = hashlib.sha256(
                ("\n".join(changed) + "\n").encode("utf-8")
            ).hexdigest()
            print(f"{hunk.splitlines()[0]} count={len(changed)} sha256={digest}")
            for index, line in enumerate(changed):
                line_hash = hashlib.sha256((line + "\n").encode("utf-8")).hexdigest()
                print(f"  {index:03d} sha256={line_hash} {line}")
        if path == "web/app.js":
            path_status = next(
                (line[:2] for line in status.splitlines() if line[3:] == path), "??",
            )
            print(f"===== {path} staged/unstaged status={path_status} =====")
            for label, args in (
                ("staged", ("diff", "--cached", "--no-ext-diff", "--unified=0")),
                ("unstaged", ("diff", "--no-ext-diff", "--unified=0")),
            ):
                stage_diff = git(*args, "--", path)
                print(f"--- {label} ---")
                for hunk in re.split(r"(?=^@@ )", stage_diff, flags=re.MULTILINE):
                    if not hunk.startswith("@@ "):
                        continue
                    changed = [
                        line for line in hunk.splitlines()
                        if (line.startswith("+") and not line.startswith("+++"))
                        or (line.startswith("-") and not line.startswith("---"))
                    ]
                    if "EFFECT_NAMES" not in hunk.splitlines()[0] and not any(
                        marker in line for marker in FEATURE_MARKERS for line in changed
                    ):
                        continue
                    print(hunk.splitlines()[0])
                    for index, line in enumerate(changed):
                        digest = hashlib.sha256((line + "\n").encode()).hexdigest()
                        excerpt = line if len(line) <= 240 else line[:237] + "..."
                        print(f"  {index:03d} sha256={digest} {excerpt}")
    selectors = (ROOT / "scripts/checkpoint_line_selectors.py").read_text().splitlines()
    print("===== selector implementation =====")
    for index, line in enumerate(selectors[1770:1830], start=1771):
        print(f"{index:5d}: {line}")


if __name__ == "__main__":
    main()
