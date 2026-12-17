#!/usr/bin/env python3
"""Regression tests for the guarded browser NAM inspector ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_browser_nam_inspector_checkpoint import (
    CURRENT_CHECKPOINT,
    IMPLEMENTATION_COMMIT,
    NAME,
    PENDING,
    RECORD,
    ROADMAP_NAME,
    UPDATED_PENDING,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-16"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [PENDING, "complete the full preset graph"],
        "verification": {"source_audit": "prior source audit"},
    }
    return {
        "updated": "2026-12-17",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(current)],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older checkpoint"},
        "continuation_cursor": {"next": "Fractal"},
        "capability_audit_cursor": {"next": "separate queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class BrowserNamInspectorCheckpointTests(unittest.TestCase):
    def test_appends_record_and_updates_only_the_browser_metadata_wording(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(len(after["completed_checkpoints"]), 3)
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertNotIn(PENDING, roadmap["remaining"])
        self.assertEqual(roadmap["remaining"][0], UPDATED_PENDING)
        self.assertEqual(
            roadmap["verification"]["browser_nam_metadata_inspector"], RECORD["status"]
        )
        for key in (
            "active_goal_checkpoints",
            "current_checkpoint",
            "latest_audit",
            "previous_checkpoint",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]), 1
        )

    def test_fails_closed_for_stale_cursor_duplicate_or_missing_roadmap(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "new independent checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        missing = fixture_state()
        missing["completed_checkpoints"] = [
            item for item in missing["completed_checkpoints"]
            if item.get("name") != ROADMAP_NAME
        ]
        with self.assertRaises(ValueError):
            build_updated_state(missing)


if __name__ == "__main__":
    unittest.main()
