#!/usr/bin/env python3
"""Read-only inventory of the local Custom Shifter UI/WASM delta."""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PATHS = (
    "CMakeLists.txt",
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
    "Makefile",
    "RESEARCH.md",
    "make/effects.mk",
    "make/publish.mk",
    "research-state.json",
    "scripts/checkpoint_line_selectors.py",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)
MARKERS = (
    "Custom Shifter",
    "custom shifter",
    "fractalCustomShifter",
    "fractal_custom_shifter",
    "fractal-custom-shifter",
    "data-effect=\"146\"",
    "146U",
)
SOURCE_PATHS = (
    "scripts/publish_isolated_checkpoint.py",
    "scripts/checkpoint_line_selectors.py",
    "CMakeLists.txt",
    "Makefile",
    "make/effects.mk",
    "scripts/run_cmake.py",
    "scripts/web.py",
    "src/web/wasm_chain.cpp",
    "web/app.js",
    "web/audio-worklet.js",
    "web/index.html",
)


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, check=True, text=True, capture_output=True
    )
    return result.stdout


def main() -> int:
    planner_lines = (ROOT / "scripts/plan_custom_shifter_ui_fix.py").read_text(encoding="utf-8").splitlines()
    print("private planner source excerpt:")
    for number in range(95, min(len(planner_lines), 195)):
        print(f"  {number + 1}: {planner_lines[number]}")
    return 0

    head = git("rev-parse", "HEAD").strip()
    remote_main = git("rev-parse", "refs/remotes/origin/main").strip()
    remote_url = git("remote", "get-url", "origin").strip()
    index_path = ROOT / ".git" / "index"
    index_hash = hashlib.sha256(index_path.read_bytes()).hexdigest()
    print(f"HEAD={head}")
    print(f"origin/main={remote_main}")
    print(f"origin={remote_url}")
    print(f"real_index_sha256={index_hash}")
    print("status:")
    print(git("status", "--short", "--", *PATHS), end="")
    print("source marker counts (remote-base HEAD vs worktree):")
    for path in SOURCE_PATHS:
        base_text = git("show", f"HEAD:{path}")
        current_text = (ROOT / path).read_text(encoding="utf-8")
        base_count = sum(base_text.count(marker) for marker in MARKERS)
        current_count = sum(current_text.count(marker) for marker in MARKERS)
        print(f"{path}: {base_count} -> {current_count}")
    selector_lines = (ROOT / "scripts/checkpoint_line_selectors.py").read_text(encoding="utf-8").splitlines()
    selector_start = next(
        index for index, line in enumerate(selector_lines)
        if line.startswith("def select_exact_line_operations(")
    )
    print("selector API:")
    for number in range(selector_start, min(len(selector_lines), selector_start + 180)):
        print(f"  {number + 1}: {selector_lines[number]}")
    planner_lines = (ROOT / "scripts/plan_custom_shifter_ui_fix.py").read_text(encoding="utf-8").splitlines()
    print("private planner source excerpt:")
    for number in range(90, min(len(planner_lines), 175)):
        print(f"  {number + 1}: {planner_lines[number]}")

    diff = git("diff", "--no-ext-diff", "--unified=3", "HEAD", "--", *PATHS)
    if not diff:
        print("No worktree diff on candidate integration paths.")
        return 0

    current_path = ""
    hunk_lines: list[str] = []
    hunk_matches = False

    def flush() -> None:
        if not hunk_lines or not hunk_matches:
            return
        print(f"--- selected-marker hunk in {current_path} ---")
        print(hunk_lines[0])
        for line in hunk_lines[1:]:
            if line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                if current_path == "web/index.html" or any(marker in line for marker in MARKERS):
                    print(line)

    for line in diff.splitlines():
        if line.startswith("diff --git "):
            flush()
            hunk_lines = []
            hunk_matches = False
            parts = line.split()
            current_path = parts[3][2:] if len(parts) >= 4 else "?"
            continue
        if line.startswith("@@ "):
            flush()
            hunk_lines = [line]
            hunk_matches = False
            continue
        if hunk_lines:
            hunk_lines.append(line)
            if any(marker in line for marker in MARKERS):
                hunk_matches = True
    flush()
    print(f"real_index_sha256_after={hashlib.sha256(index_path.read_bytes()).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
