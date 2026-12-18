#!/usr/bin/env python3
"""Regression tests for the published ToneGrid session-recorder ledger entry."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_scene_checkpoint as v2
import record_tonegrid_browser_scene_v3_checkpoint as v3
from record_tonegrid_session_recorder_checkpoint import (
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
            "documentation": "Existing documentation " + v3.NEW_COMPLETED_COUNT,
            "browser_effect_scene_v2": v2.CHECKPOINT_STATUS,
            "browser_effect_scene_v3": v3.CHECKPOINT_STATUS,
        },
        "remaining": ["Full preset loading remains open."],
    }
    return {
        "updated": "2026-12-16",
        "completed_checkpoints": [
            copy.deepcopy(v3.RECORD),
            copy.deepcopy(v2.RECORD),
            copy.deepcopy(roadmap),
            copy.deepcopy(current),
        ],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": {"next_feature": "flagship queue"},
        "capability_audit_cursor": {"next_feature": "capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridSessionRecorderCheckpointTests(unittest.TestCase):
    def test_adds_after_scene_v3_and_preserves_independent_state(self) -> None:
        before = v3.build_updated_state(fixture_state())
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["completed_checkpoints"][1], v3.RECORD)
        roadmap = v3.roadmap(after)
        self.assertTrue(roadmap["project_controls"].endswith(PROJECT_CONTROLS_APPENDIX))
        self.assertTrue(roadmap["status"].endswith(STATUS_APPENDIX))
        verification = roadmap["verification"]
        self.assertEqual(verification["browser_effect_scene_v3"], v3.CHECKPOINT_STATUS)
        self.assertEqual(verification["browser_session_recorder"], CHECKPOINT_STATUS)
        self.assertTrue(verification["documentation"].endswith(DOCUMENTATION_APPENDIX))
        self.assertIn(NEW_COMPLETED_COUNT, verification["documentation"])
        self.assertEqual(len(after["completed_checkpoints"]), len(before["completed_checkpoints"]) + 1)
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

    def test_apply_is_idempotent_and_keeps_scene_verifiers_compatible(self) -> None:
        once = build_updated_state(v3.build_updated_state(fixture_state()))
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(v2.build_updated_state(once), once)
        self.assertEqual(v3.matching_record(once), v3.RECORD)
        self.assertEqual(
            v3.roadmap(once)["verification"]["browser_effect_scene_v3"],
            v3.CHECKPOINT_STATUS,
        )
        self.assertEqual(
            sum(item.get("name") == NAME for item in once["completed_checkpoints"]),
            1,
        )

    def test_rejects_missing_prior_record_and_conflicting_session_record(self) -> None:
        missing = v3.build_updated_state(fixture_state())
        missing["completed_checkpoints"].pop(0)
        with self.assertRaises(ValueError):
            build_updated_state(missing)

        duplicate = v3.build_updated_state(fixture_state())
        duplicate["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        conflicting = v3.build_updated_state(fixture_state())
        conflicting["completed_checkpoints"].append({
            **copy.deepcopy(RECORD),
            "implementation_commit": "0" * 40,
        })
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)


if __name__ == "__main__":
    unittest.main()
