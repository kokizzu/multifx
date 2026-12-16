#!/usr/bin/env python3
"""Regression tests for the ToneGrid browser native-preset-v2 ledger entry."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_scene_v3_checkpoint as v3
from record_tonegrid_browser_preset_v2_checkpoint import (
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
    import record_tonegrid_session_recorder_checkpoint as session
    from test_tonegrid_session_recorder_checkpoint import (
        fixture_state as session_fixture,
    )

    return session.build_updated_state(session_fixture())


class ToneGridBrowserPresetV2CheckpointTests(unittest.TestCase):
    def test_appends_after_scene_v3_and_preserves_independent_research_state(self) -> None:
        import record_tonegrid_session_recorder_checkpoint as session

        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(
            after["completed_checkpoints"][1]["name"], session.NAME,
        )
        self.assertEqual(
            after["completed_checkpoints"][2]["name"], v3.NAME,
        )
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == v3.ROADMAP_NAME
        )
        self.assertTrue(roadmap["project_controls"].endswith(PROJECT_CONTROLS_APPENDIX))
        self.assertTrue(roadmap["status"].endswith(STATUS_APPENDIX))
        verification = roadmap["verification"]
        self.assertEqual(
            verification["browser_effect_scene_v3"], v3.CHECKPOINT_STATUS,
        )
        self.assertEqual(
            verification["browser_native_preset_v2"], CHECKPOINT_STATUS,
        )
        self.assertTrue(verification["documentation"].endswith(DOCUMENTATION_APPENDIX))
        self.assertIn(NEW_COMPLETED_COUNT, verification["documentation"])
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

    def test_updates_idempotently_and_keeps_scene_v3_verifier_forward_compatible(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(v3.build_updated_state(once), once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]),
            1,
        )

    def test_rejects_stale_cursor_wrong_queue_and_conflicting_records(self) -> None:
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
