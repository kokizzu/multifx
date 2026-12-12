#!/usr/bin/env python3
"""Test XR1 slot research-state checkpoint planning without mutating the ledger."""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts/record_xr1_looper_slots_checkpoint.py"
SPEC = importlib.util.spec_from_file_location("record_xr1_looper_slots_checkpoint", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("could not load checkpoint recorder")
recorder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(recorder)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def test_checkpoint_preserves_independent_queues() -> None:
    markers = [{"device": f"queued-{index}", "feature": f"feature-{index}"}
               for index in range(19)]
    capability_cursor = {"next_device": "Fractal FM9 Mark II Turbo", "marker": "unchanged"}
    state = {
        "updated": "2026-12-13",
        "current_checkpoint": {"name": recorder.EXPECTED_CURRENT, "marker": "previous"},
        "completed_checkpoints": [],
        "active_goal_checkpoints": [],
        "next_research": markers,
        "continuation_cursor": {"next_device": "XRecer XR1", "qualification": "keep other work"},
        "capability_audit_cursor": capability_cursor,
        "expression_volume_queue": ["preserve"],
        "footswitch_display_queue": ["preserve"],
    }
    original = copy.deepcopy(state)
    updated = recorder.updated_state(state, "a" * 40)

    require(state == original, "planning must not mutate its input state")
    require(updated["current_checkpoint"]["name"] == recorder.NAME,
            "the new slots checkpoint should become current")
    require(updated["previous_checkpoint"]["name"] == recorder.EXPECTED_CURRENT,
            "the existing Prime audit should be retained as the previous checkpoint")
    require(updated["previous_checkpoint_commit"] == "a" * 40,
            "the published feature commit should be recorded as the prior checkpoint base")
    require(len(updated["completed_checkpoints"]) == 2,
            "both the prior current checkpoint and new checkpoint should be preserved")
    require(len(updated["active_goal_checkpoints"]) == 1,
            "the new checkpoint should be added to active history")
    require(updated["next_research"] == markers,
            "all 19 queued research items must remain byte-for-byte equivalent")
    require(updated["capability_audit_cursor"] == capability_cursor,
            "the independent capability cursor must remain unchanged")
    require(updated["continuation_cursor"]["next_device"] == "XRecer XR1",
            "the flagship cursor remains on XR1")
    require(updated["continuation_cursor"]["next_feature"] == recorder.NEXT_FEATURE,
            "the next XR1 layering feature should be explicit")
    require(updated["expression_volume_queue"] == ["preserve"] and
            updated["footswitch_display_queue"] == ["preserve"],
            "independent queues must remain unchanged")

    repeated = recorder.updated_state(updated, "b" * 40)
    require(repeated == updated, "reapplying the same checkpoint should be idempotent")


def main() -> None:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    current_name = state["current_checkpoint"]["name"]
    require(current_name in (recorder.EXPECTED_CURRENT, recorder.NAME),
            "current project ledger no longer matches the planned or applied checkpoint")
    test_checkpoint_preserves_independent_queues()
    result = recorder.updated_state(state, recorder.FEATURE_HEAD)
    require(result["next_research"] == state["next_research"],
            "the real project queue must remain unchanged")
    if current_name == recorder.NAME:
        require(result == state, "an already-applied checkpoint must remain idempotent")
    print("XR1 Loop File checkpoint tests passed; plan is idempotent and preserves 19 queued items and independent cursors.")


if __name__ == "__main__":
    main()
