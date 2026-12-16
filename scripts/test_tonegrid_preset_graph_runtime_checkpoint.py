#!/usr/bin/env python3
"""Regression tests for the native preset-runtime research-ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_preset_graph_runtime_checkpoint import (
    CHECKPOINT_STATUS,
    CURRENT_CHECKPOINT,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    NAME,
    NEW_COMPLETED_COUNT,
    OLD_COMPLETED_COUNT,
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
        "remaining": ["Keep full preset app/host integration open."],
        "project_controls": "Existing float32 endpoint boundary.",
        "status": "Continue ToneGrid application and host integration.",
        "verification": {
            "documentation": "Prior pinned-source crosswalk verification "
            + OLD_COMPLETED_COUNT,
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


class ToneGridPresetGraphRuntimeCheckpointTests(unittest.TestCase):
    def test_appends_record_and_updates_only_tonegrid_roadmap_fields(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertTrue(roadmap["project_controls"].endswith(PROJECT_CONTROLS_APPENDIX))
        self.assertEqual(
            roadmap["verification"]["native_preset_graph_runtime"], CHECKPOINT_STATUS
        )
        self.assertTrue(
            roadmap["verification"]["documentation"].endswith(DOCUMENTATION_APPENDIX)
        )
        self.assertIn(NEW_COMPLETED_COUNT, roadmap["verification"]["documentation"])
        self.assertNotIn(OLD_COMPLETED_COUNT, roadmap["verification"]["documentation"])
        self.assertTrue(roadmap["status"].endswith(STATUS_APPENDIX))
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

    def test_rejects_stale_cursor_duplicate_or_conflicting_record(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "concurrent checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend(
            [copy.deepcopy(RECORD), copy.deepcopy(RECORD)]
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        changed = fixture_state()
        changed["completed_checkpoints"].append(
            {**copy.deepcopy(RECORD), "implementation_commit": "b" * 40}
        )
        with self.assertRaises(ValueError):
            build_updated_state(changed)

    def test_keeps_full_production_preset_integration_open(self) -> None:
        state = fixture_state()
        after = build_updated_state(state)
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertEqual(
            roadmap["remaining"], ["Keep full preset app/host integration open."]
        )
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertIn("not full preset UI", PROJECT_CONTROLS_APPENDIX)


if __name__ == "__main__":
    unittest.main()
