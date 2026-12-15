#!/usr/bin/env python3
"""Tests for the guarded ToneGrid NAM inspector ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_nam_inspector_checkpoint import (
    CURRENT_CHECKPOINT,
    IMPLEMENTATION_COMMIT,
    NAME,
    PENDING_NAM_INSPECTOR,
    RECORD,
    ROADMAP_NAME,
    ROADMAP_PROJECT_CONTROLS,
    ROADMAP_REMAINING_NAM,
    ROADMAP_STATUS,
    ROADMAP_VERIFICATION,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-16"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [PENDING_NAM_INSPECTOR, "full 13-slot graph"],
        "project_controls": "prior project controls",
        "status": "prior ToneGrid status",
        "verification": {"documentation": "prior docs"},
    }
    return {
        "updated": "2026-12-16",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(current)],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": {"next_feature": "independent queue"},
        "capability_audit_cursor": {"next_feature": "separate queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridNamInspectorCheckpointTests(unittest.TestCase):
    def test_appends_record_and_updates_only_roadmap(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(len(after["completed_checkpoints"]), 3)
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertNotIn(PENDING_NAM_INSPECTOR, roadmap["remaining"])
        self.assertIn(ROADMAP_REMAINING_NAM, roadmap["remaining"])
        self.assertEqual(roadmap["project_controls"], ROADMAP_PROJECT_CONTROLS)
        self.assertEqual(roadmap["status"], ROADMAP_STATUS)
        self.assertEqual(
            roadmap["verification"]["nam_metadata_inspector"], RECORD["status"]
        )
        self.assertEqual(roadmap["verification"]["documentation"], ROADMAP_VERIFICATION)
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

    def test_stale_cursor_missing_roadmap_and_duplicate_fail_closed(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "concurrent checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        missing = fixture_state()
        missing["completed_checkpoints"] = [
            item for item in missing["completed_checkpoints"]
            if item.get("name") != ROADMAP_NAME
        ]
        with self.assertRaises(ValueError):
            build_updated_state(missing)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)


if __name__ == "__main__":
    unittest.main()
