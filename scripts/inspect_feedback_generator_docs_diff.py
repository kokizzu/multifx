#!/usr/bin/env python3
"""Print only Feedback Generator changes from the selected documentation files."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATHS = (
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "RESEARCH.md",
    "LATENCY_AND_QUALITY.md",
    "IMPLEMENTATION_CHECKLIST.md",
)
MARKERS = (
    "feedback-generator",
    "feedback generator",
    "Feedback Generator",
    "Feedbacker",
    "1,028,992 B",
    "11.184–11.505",
)


def _print_matching_diff(label: str, args: list[str]) -> int:
    result = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--unified=0", *args, "--", *PATHS],
        cwd=ROOT,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    current_file = ""
    current_hunk: list[str] = []
    printed = 0

    def flush() -> None:
        nonlocal printed
        changed_lines = [
            line for line in current_hunk
            if (line.startswith("+") and not line.startswith("+++"))
            or (line.startswith("-") and not line.startswith("---"))
        ]
        matching_lines = [
            line for line in changed_lines
            if any(marker.casefold() in line.casefold() for marker in MARKERS)
        ]
        if current_hunk and matching_lines:
            print(current_file)
            print(current_hunk[0])
            print("\n".join(matching_lines))
            print()
            printed += 1

    print(f"===== {label} =====")
    for line in result.stdout.splitlines():
        if line.startswith("diff --git "):
            flush()
            current_file = line
            current_hunk = []
        elif line.startswith("@@ "):
            flush()
            current_hunk = [line]
        elif current_hunk:
            current_hunk.append(line)
    flush()
    print(f"Feedback Generator matching hunks: {printed}")
    return printed


def main() -> int:
    _print_matching_diff("staged index versus HEAD", ["--cached", "HEAD"])
    _print_matching_diff("worktree versus index", [])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
