#!/usr/bin/env python3
"""Regression tests for the Dattorro browser/WASM research-ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_dattorro_browser_checkpoint import (
    CHECKPOINT_STATUS,
    CURRENT_CHECKPOINT,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    NAME,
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
        "remaining": ["Keep scene/native-v2 parameter persistence open."],
        "project_controls": "Earlier 162-slot picker and float32 boundary.",
        "status": "Continue the pinned ToneGrid adoption audit.",
        "verification": {
            "documentation": "Previous crosswalk verification; 290 completed / 19 queued."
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


class ToneGridDattorroBrowserCheckpointTests(unittest.TestCase):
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
            roadmap["verification"]["dattorro_browser_wasm"], CHECKPOINT_STATUS
        )
        self.assertTrue(roadmap["verification"]["documentation"].endswith(DOCUMENTATION_APPENDIX))
        self.assertTrue(roadmap["status"].endswith(STATUS_APPENDIX))
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "previous_checkpoint", "previous_checkpoint_commit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(after["updated"], "2026-12-17")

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

    def test_preserves_tonegrid_license_and_unfinished_persistence(self) -> None:
        after = build_updated_state(fixture_state())
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertIn("no ToneGrid", RECORD["qualification"])
        self.assertTrue(any("persist" in item.lower() for item in RECORD["remaining"]))
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertEqual(
            roadmap["remaining"], ["Keep scene/native-v2 parameter persistence open."]
        )


if __name__ == "__main__":
    unittest.main()
