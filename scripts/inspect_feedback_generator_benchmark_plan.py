#!/usr/bin/env python3
"""Print the saved isolated Feedback Generator benchmark plan patch."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import checkpoint_line_selectors as selectors  # noqa: E402


PLAN_PREFIX = "multifx-isolated-feedback-generator-benchmark-20261203-"


def main() -> int:
    plans = sorted(Path("/tmp").glob(f"{PLAN_PREFIX}*.json"), key=lambda path: path.stat().st_mtime)
    if not plans:
        raise SystemExit(f"no saved plan found under /tmp with prefix {PLAN_PREFIX!r}")
    plan = plans[-1]
    payload = json.loads(plan.read_text(encoding="utf-8"))
    print(f"Plan: {plan}")
    print(f"Top-level keys: {', '.join(sorted(payload))}")
    for key, value in payload.items():
        if isinstance(value, str):
            print(f"{key}: {value[:500]}")
        elif isinstance(value, dict):
            print(f"{key}: object keys={', '.join(sorted(value))}")
        elif isinstance(value, list):
            print(f"{key}: list length={len(value)}")
            for item in value:
                print(f"  {item!r}")
        else:
            print(f"{key}: {value!r}")
    checkpoint = payload["checkpoint"]
    print("Exact selected unstaged hunks:")
    for relative_path in payload["paths"]:
        raw = subprocess.run(
            ["git", "diff", "--", relative_path],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        selected = selectors.select_checkpoint_line_patch(
            checkpoint, relative_path, raw,
        )
        if not selected:
            raise SystemExit(f"no selected worktree hunk for {relative_path}")
        print(f"--- {relative_path} ---")
        print(selected, end="" if selected.endswith("\n") else "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
