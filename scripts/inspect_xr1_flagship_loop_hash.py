#!/usr/bin/env python3
"""Print exact worktree hashes for the XR1 flagship loop row operations."""

import hashlib
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PATH = "FLAGSHIP_EFFECT_COMPARISON.md"
PREFIXES = (
    "-| **Loop & performance / routing**",
    "+| **Loop & performance / routing**",
)


def main() -> int:
    result = subprocess.run(
        ["git", "diff", "--no-ext-diff", "--unified=0", "--", PATH],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    for line in result.stdout.splitlines(keepends=True):
        if line.startswith(PREFIXES):
            print(f"sha256={hashlib.sha256(line.encode('utf-8')).hexdigest()} {line.rstrip()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
