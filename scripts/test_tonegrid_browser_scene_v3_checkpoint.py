#!/usr/bin/env python3
"""Regression tests for the ToneGrid browser scene v3 ledger entry."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_scene_checkpoint as v2
from record_tonegrid_browser_scene_v3_checkpoint import (
    CHECKPOINT_STATUS,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    NAME,
    NEW_COMPLETED_COUNT,
    PROJECT_CONTROLS_APPENDIX,
    RECORD,
    STATUS_APPENDIX,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": v2.CURRENT_CHECKPOINT, "date": "2026-12-16"}
    roadmap = {
        "name": v2.ROADMAP_NAME,
        "project_controls": "Existing float32 path.",
        "status": "Continue ToneGrid application coverage.",
        "verification": {
            "documentation": "Existing documentation " + v2.OLD_COMPLETED_COUNT,
        },
        "remaining": ["Full preset loading remains open."],
    }
    return {
        "updated": "2026-12-16",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(current)],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": {"next_feature": "flagship queue"},
        "capability_audit_cursor": {"next_feature": "capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridBrowserSceneV3CheckpointTests(unittest.TestCase):
    def test_appends_after_v2_and_preserves_independent_research_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(
            after["completed_checkpoints"][1]["name"], v2.NAME,
        )
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == v2.ROADMAP_NAME
        )
        self.assertTrue(roadmap["project_controls"].endswith(PROJECT_CONTROLS_APPENDIX))
        self.assertTrue(roadmap["status"].endswith(STATUS_APPENDIX))
        verification = roadmap["verification"]
        self.assertEqual(verification["browser_effect_scene_v2"], v2.CHECKPOINT_STATUS)
        self.assertEqual(verification["browser_effect_scene_v3"], CHECKPOINT_STATUS)
        self.assertTrue(verification["documentation"].endswith(DOCUMENTATION_APPENDIX))
        self.assertIn(NEW_COMPLETED_COUNT, verification["documentation"])
        self.assertNotIn(v2.OLD_COMPLETED_COUNT, verification["documentation"])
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
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)

    def test_updates_idempotently_and_keeps_v2_verifier_forward_compatible(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(v2.build_updated_state(once), once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]),
            1,
        )

    def test_rejects_stale_cursor_changed_queue_and_conflicting_records(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "concurrent checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        wrong_queue = fixture_state()
        wrong_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(wrong_queue)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend(
            [copy.deepcopy(RECORD), copy.deepcopy(RECORD)]
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        conflicting = fixture_state()
        conflicting["completed_checkpoints"].append(
            {**copy.deepcopy(RECORD), "status": "different"}
        )
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)


if __name__ == "__main__":
    unittest.main()
