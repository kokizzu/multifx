#!/usr/bin/env python3
"""Regression tests for the guarded native NAM slot graph ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_native_nam_slot_graph_checkpoint import (
    CHECKPOINT_STATUS,
    CURRENT_CHECKPOINT,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    NAME,
    NEW_GRAPH_REMAINING,
    OLD_GRAPH_REMAINING,
    PROJECT_CONTROLS_APPENDIX,
    RECORD,
    ROADMAP_NAME,
    STATUS_APPENDIX,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-16"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [OLD_GRAPH_REMAINING, "Preserve the separate app-workflow gate."],
        "project_controls": "Existing native graph controls.",
        "status": "Continue source-adoption work.",
        "verification": {
            "documentation": "Prior research verification: 318 completed / 19 queued."
        },
    }
    return {
        "updated": "2026-12-18",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(current)],
        "active_goal_checkpoints": [{"name": "unmodified active goal"}],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older independent checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": {"next_feature": "independent source queue"},
        "capability_audit_cursor": {"next_feature": "separate capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridNativeNamSlotGraphCheckpointTests(unittest.TestCase):
    def test_appends_record_and_updates_only_native_graph_roadmap(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(
            len(after["completed_checkpoints"]), len(before["completed_checkpoints"]) + 1
        )
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertEqual(roadmap["remaining"][0], NEW_GRAPH_REMAINING)
        self.assertEqual(
            roadmap["remaining"][1], "Preserve the separate app-workflow gate."
        )
        self.assertTrue(roadmap["project_controls"].endswith(PROJECT_CONTROLS_APPENDIX))
        self.assertTrue(roadmap["status"].endswith(STATUS_APPENDIX))
        self.assertEqual(
            roadmap["verification"]["native_nam_slot_graph"], CHECKPOINT_STATUS
        )
        self.assertTrue(
            roadmap["verification"]["documentation"].endswith(DOCUMENTATION_APPENDIX)
        )
        self.assertIn("319 completed checkpoints / 19 queued", DOCUMENTATION_APPENDIX)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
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
        self.assertEqual(len(after["next_research"]), 19)
        self.assertEqual(after["updated"], "2026-12-18")

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]),
            1,
        )

    def test_stale_cursor_or_queue_fails_closed(self) -> None:
        stale_cursor = fixture_state()
        stale_cursor["current_checkpoint"]["name"] = "changed elsewhere"
        with self.assertRaises(ValueError):
            build_updated_state(stale_cursor)

        stale_queue = fixture_state()
        stale_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(stale_queue)

    def test_conflicting_record_or_roadmap_update_fails_closed(self) -> None:
        conflicting_record = build_updated_state(fixture_state())
        conflicting_record["completed_checkpoints"][0]["feature"] = "changed"
        with self.assertRaises(ValueError):
            build_updated_state(conflicting_record)

        partial_roadmap = fixture_state()
        partial_roadmap["completed_checkpoints"][0]["project_controls"] += (
            PROJECT_CONTROLS_APPENDIX.strip()
        )
        with self.assertRaises(ValueError):
            build_updated_state(partial_roadmap)

        changed_remaining = fixture_state()
        changed_remaining["completed_checkpoints"][0]["remaining"][0] = (
            "A different gate now occupies this position."
        )
        with self.assertRaises(ValueError):
            build_updated_state(changed_remaining)


if __name__ == "__main__":
    unittest.main()
