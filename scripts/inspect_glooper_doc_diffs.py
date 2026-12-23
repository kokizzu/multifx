#!/usr/bin/env python3
"""Print concise worktree changes in documents touched by the Glooper checkpoint."""

from __future__ import annotations

import subprocess


DOCUMENTS = (
    "EFFECTS_MATRIX.md",
    "FLAGSHIP_EFFECT_COMPARISON.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "LATENCY_AND_QUALITY.md",
)
KEYWORDS = ("glooper", "Glooper", "GLOOPER", "picker additions")


def main() -> int:
    for path in DOCUMENTS:
        result = subprocess.run(
            ["git", "diff", "--no-ext-diff", "--unified=0", "--", path],
            check=True,
            capture_output=True,
            text=True,
        )
        lines = result.stdout.splitlines()
        print(f"=== {path} ===")
        if not lines:
            print("(no unstaged diff)")
            continue
        for line in lines:
            if line.startswith(("diff --git", "index ", "--- ", "+++ ", "@@")):
                print(line)
            elif line.startswith(("+", "-")) and not line.startswith(("+++", "---")):
                if any(keyword in line for keyword in KEYWORDS):
                    print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
