#!/usr/bin/env python3
"""Regression tests for the append-only native NAM runtime ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_nam_runtime_checkpoint import (
    CURRENT_CHECKPOINT,
    NAME,
    OLD_ROADMAP_NAM,
    RECORD,
    ROADMAP_NAME,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {
        "name": CURRENT_CHECKPOINT,
        "date": "2026-12-16",
        "status": "independent current checkpoint",
    }
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [
            OLD_ROADMAP_NAM,
            "Keep this unrelated roadmap item.",
        ],
        "project_controls": "old project controls",
        "status": "old roadmap status",
        "verification": {"documentation": "old documentation"},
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


class ToneGridNamRuntimeCheckpointTests(unittest.TestCase):
    def test_appends_record_and_updates_only_named_roadmap_fields(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)

        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertNotIn(OLD_ROADMAP_NAM, roadmap["remaining"])
        self.assertIn("Keep this unrelated roadmap item.", roadmap["remaining"])
        self.assertIn("nam_native_runtime", roadmap["verification"])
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

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]),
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
