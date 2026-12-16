#!/usr/bin/env python3
"""Regression tests for the ToneGrid NAM output-DSP ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_nam_output_dsp_checkpoint import (
    CURRENT_CHECKPOINT,
    IMPLEMENTATION_COMMIT,
    NAME,
    OLD_ROADMAP_NAM_INTEGRATION,
    OLD_ROADMAP_OUTPUT_DSP,
    RECORD,
    ROADMAP_NAME,
    ROADMAP_NAM_REMAINING,
    ROADMAP_OUTPUT_DSP_REMAINING,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-16"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [
            OLD_ROADMAP_NAM_INTEGRATION,
            OLD_ROADMAP_OUTPUT_DSP,
            "Keep this separate item.",
        ],
        "project_controls": "old project controls",
        "status": "old status",
        "verification": {
            "nam_native_runtime": "previous published record",
            "documentation": "old docs",
        },
    }
    return {
        "updated": "2026-12-16",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(current)],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older independent checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": {"next_feature": "independent source queue"},
        "capability_audit_cursor": {"next_feature": "separate capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridNamOutputDspCheckpointTests(unittest.TestCase):
    def test_appends_record_and_updates_only_named_roadmap_fields(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)

        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertEqual(roadmap["remaining"][0], ROADMAP_NAM_REMAINING)
        self.assertEqual(roadmap["remaining"][1], ROADMAP_OUTPUT_DSP_REMAINING)
        self.assertIn("Keep this separate item.", roadmap["remaining"])
        self.assertEqual(
            roadmap["verification"]["nam_native_runtime"],
            "previous published record",
        )
        self.assertEqual(
            roadmap["verification"]["nam_output_dsp"], RECORD["status"]
        )
        for key in (
            "active_goal_checkpoints",
            "current_checkpoint",
            "latest_audit",
            "previous_checkpoint",
            "previous_checkpoint_commit",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(after["updated"], "2026-12-16")
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]),
            1,
        )

    def test_repairs_old_integration_wording_without_adding_duplicate_record(self) -> None:
        state = build_updated_state(fixture_state())
        roadmap = next(
            item for item in state["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        roadmap["remaining"][0] = OLD_ROADMAP_NAM_INTEGRATION

        repaired = build_updated_state(state)
        repaired_roadmap = next(
            item for item in repaired["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertEqual(repaired_roadmap["remaining"][0], ROADMAP_NAM_REMAINING)
        self.assertEqual(
            sum(item.get("name") == NAME for item in repaired["completed_checkpoints"]),
            1,
        )

    def test_stale_or_duplicate_record_fails_closed(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "concurrent checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)


if __name__ == "__main__":
    unittest.main()
