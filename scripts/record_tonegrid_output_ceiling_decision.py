#!/usr/bin/env python3
"""Record why TRI-COMP does not need a duplicate output-ceiling control."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
AUDIT_NAME = "ToneGrid TRI-COMP — independent MBC sample-peak maximizer"
NOTE = (
    "Output-protection decision (checked 2026-12-19): do not add a duplicate "
    "MBC-local ceiling control. Multifx already has a separate final, stereo-linked "
    "sample-peak Peak Limiter (picker index 95/display row 96) after Output level. "
    "Browser/WASM defaults to -1 dBFS and 80 ms, with project controls for -24..0 "
    "dBFS and 5..500 ms; the Windows live processor uses the same fixed -1 dBFS / "
    "80 ms safety stage, and offline rendering exposes an optional limiter. It has "
    "zero lookahead and fixed algorithm latency, but is not true-peak limiting and "
    "can be bypassed. This verifies browser/WASM and Windows live coverage only; "
    "Android and Linux JACK live-host output protection remain unverified."
)


def update_state(source: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(source)
    for field in ("completed_checkpoints", "active_goal_checkpoints"):
        records = result.get(field)
        if not isinstance(records, list):
            raise ValueError(f"{field} must remain a list")
        matches = [record for record in records if record.get("name") == AUDIT_NAME]
        if len(matches) != 1:
            raise ValueError(f"expected one {AUDIT_NAME!r} record in {field}")
        decision = matches[0].get("output_ceiling_decision")
        if decision not in (None, NOTE):
            raise ValueError(f"{field} already has a conflicting output-ceiling decision")
        matches[0]["output_ceiling_decision"] = NOTE
    queue = result.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    return result


def write_atomic(path: Path, state: dict[str, object]) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(json.dumps(state, ensure_ascii=False, indent=2) + "\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state(state: dict[str, object]) -> None:
    for field in ("completed_checkpoints", "active_goal_checkpoints"):
        records = state.get(field)
        matches = [record for record in records if record.get("name") == AUDIT_NAME]
        if len(matches) != 1 or matches[0].get("output_ceiling_decision") != NOTE:
            raise ValueError(f"output-ceiling decision missing from {field}")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue was changed")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    original = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = update_state(original)
    verify_state(updated)
    if args.action == "verify":
        verify_state(original)
        print("Verified TRI-COMP output-ceiling decision in both research ledgers.")
    elif args.action == "plan":
        print("Target: the exact TRI-COMP source audit in both research ledgers.")
        print(NOTE)
        print("Plan only; research-state.json unchanged.")
    else:
        if updated != original:
            write_atomic(STATE_PATH, updated)
        print("Applied output-ceiling decision atomically; independent queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
