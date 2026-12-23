#!/usr/bin/env python3
"""Diagnose each Custom Shifter selector against the current source diff."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from checkpoint_line_selectors import (  # noqa: E402
    PARTIAL_CHECKPOINT_LINE_SELECTORS,
    select_exact_line_operations,
)
from publish_checkpoint import git  # noqa: E402


def main() -> int:
    path = "scripts/publish_checkpoint.py"
    diff = git("diff", "--no-ext-diff", "--unified=0", "--", path)
    operations = PARTIAL_CHECKPOINT_LINE_SELECTORS["fractal-custom-shifter"][path]
    for index, operation in enumerate(operations, 1):
        try:
            selected = select_exact_line_operations(diff, (operation,))
        except ValueError as error:
            print(f"selector {index} failed: {operation!r}: {error}")
        else:
            changed = sum(
                line.startswith(("+", "-")) and not line.startswith(("+++", "---"))
                for line in selected.splitlines()
            )
            print(f"selector {index} passed: {operation!r}; changed={changed}")
    print("Diff hunk headers:")
    print("\n".join(line for line in diff.splitlines() if line.startswith("@@ ")))
    lines = diff.splitlines()
    for marker in (
        "CHECKPOINTS = {",
        "FRACTAL_CUSTOM_SHIFTER_NAME",
        "def _expected_fractal_custom_shifter_research_state",
    ):
        indexes = [index for index, line in enumerate(lines) if marker in line]
        for index in indexes:
            print(f"Context for {marker!r}:")
            print("\n".join(lines[max(0, index - 4):index + 8]))
            print("Exact line:", repr(lines[index]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
