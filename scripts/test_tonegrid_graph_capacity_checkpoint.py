#!/usr/bin/env python3
"""Regression tests for the guarded ToneGrid graph-capacity ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_graph_capacity_checkpoint import (
    CONTROLS_SUFFIX,
    CURRENT_CHECKPOINT,
    DOCS_SUFFIX,
    IMPLEMENTATION_COMMIT,
    NAME,
    NEW_PRESET_ITEM,
    OLD_PRESET_ITEM,
    RECORD,
    ROADMAP_NAME,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-16"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [OLD_PRESET_ITEM, "Preserve this independent roadmap item."],
        "project_controls": "Prior ToneGrid project controls.",
        "verification": {"documentation": "Prior documentation verification."},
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


class ToneGridGraphCapacityCheckpointTests(unittest.TestCase):
    def test_appends_record_and_updates_only_named_roadmap_fields(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertEqual(roadmap["remaining"][0], NEW_PRESET_ITEM)
        self.assertIn("Preserve this independent roadmap item.", roadmap["remaining"])
        self.assertTrue(roadmap["project_controls"].endswith(CONTROLS_SUFFIX))
        self.assertTrue(roadmap["verification"]["documentation"].endswith(DOCS_SUFFIX))
        self.assertEqual(
            roadmap["verification"]["thirteen_stage_graph_capacity"], RECORD["status"]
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
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]),
            1,
        )

    def test_stale_queue_or_roadmap_fails_closed(self) -> None:
        stale_queue = fixture_state()
        stale_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(stale_queue)

        changed_roadmap = fixture_state()
        changed_roadmap["completed_checkpoints"][0]["remaining"][0] = "Changed concurrently."
        with self.assertRaises(ValueError):
            build_updated_state(changed_roadmap)

    def test_changed_existing_record_fails_closed(self) -> None:
        existing = build_updated_state(fixture_state())
        existing["completed_checkpoints"][0]["feature"] = "Unexpected edit"
        with self.assertRaises(ValueError):
            build_updated_state(existing)


if __name__ == "__main__":
    unittest.main()
