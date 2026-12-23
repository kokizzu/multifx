#!/usr/bin/env python3
"""Show exact worktree matches for isolated documentation section selectors."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from checkpoint_line_selectors import (  # noqa: E402
    PARTIAL_CHECKPOINT_LINE_SELECTORS,
    select_exact_line_operations,
)


CHECKS = (
    ("glooper", "FLAGSHIP_EFFECT_COMPARISON.md"),
    ("glooper", "brand/FENDER.md"),
    ("tesselator-delay", "brand/LINE6.md"),
    ("fractal-crystal-echoes", "brand/FRACTAL.md"),
)


def main() -> int:
    for checkpoint, path in CHECKS:
        operations = PARTIAL_CHECKPOINT_LINE_SELECTORS.get(checkpoint, {}).get(path)
        print(f"=== {checkpoint}:{path} ===")
        if operations is None:
            print("no exact line selector")
            continue
        diff = subprocess.run(
            ["git", "diff", "HEAD", "--no-ext-diff", "--unified=0", "--", path],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        for operation in operations:
            if isinstance(operation, dict) and "span" in operation:
                marker = operation["span"].get("start")
                print("selector start:", repr(marker))
        candidates = [
            line for line in diff.splitlines()
            if line.startswith(("+", "-"))
            and not line.startswith(("+++", "---"))
            and ("Looper / performance" in line or "Glooper" in line or "Tesselator" in line or "Crystal Echoes" in line)
        ]
        for line in candidates:
            print("candidate:", repr(line))
            if path == "FLAGSHIP_EFFECT_COMPARISON.md" and "Looper / performance" in line:
                print("exact selector equality:", line in {
                    operation["span"].get("start")
                    for operation in operations
                    if isinstance(operation, dict) and "span" in operation
                })
                marker = next(
                    operation["span"].get("start")
                    for operation in operations
                    if isinstance(operation, dict)
                    and "span" in operation
                    and "Looper / performance" in operation["span"].get("start", "")
                )
                for index, (left, right) in enumerate(zip(marker, line)):
                    if left != right:
                        print(
                            "first mismatch:", index, repr(left), ord(left),
                            repr(right), ord(right), "lengths", len(marker), len(line),
                        )
                        break
        try:
            selected = select_exact_line_operations(diff, operations)
        except ValueError as error:
            print("selection error:", error)
        else:
            print("selected patch:")
            print(selected, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
