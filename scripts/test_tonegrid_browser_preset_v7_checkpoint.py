"""Regression tests for the guarded native-v7 browser preset checkpoint."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_preset_library_checkpoint as library_checkpoint
from record_tonegrid_browser_preset_v7_checkpoint import (
    CHECKPOINT_STATUS,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    NAME,
    PROJECT_CONTROLS_APPENDIX,
    RECORD,
    STATUS_APPENDIX,
    build_updated_state,
)


def fixture_state() -> dict:
    import test_tonegrid_browser_preset_library_checkpoint as library_test

    return library_test.fixture_state()


class ToneGridBrowserPresetV7CheckpointTests(unittest.TestCase):
    def test_appends_one_record_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        parent = library_checkpoint.build_updated_state(before)
        after = build_updated_state(before)
        records = after["completed_checkpoints"]
        self.assertEqual(records[0], RECORD)
        self.assertEqual(records[1]["name"], library_checkpoint.NAME)
        roadmap = library_checkpoint.roadmap(after)
        self.assertTrue(roadmap["project_controls"].endswith(PROJECT_CONTROLS_APPENDIX))
        self.assertTrue(roadmap["status"].endswith(STATUS_APPENDIX))
        self.assertEqual(
            roadmap["verification"]["browser_local_preset_library_native_v7"],
            CHECKPOINT_STATUS,
        )
        self.assertTrue(roadmap["verification"]["documentation"].endswith(
            DOCUMENTATION_APPENDIX,
        ))
        self.assertEqual(len(records), len(parent["completed_checkpoints"]) + 1)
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
            self.assertEqual(after[key], parent[key], key)
        self.assertEqual(len(after["next_research"]), 19)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]),
            1,
        )

    def test_rejects_cursor_or_queue_drift(self) -> None:
        stale_cursor = fixture_state()
        stale_cursor["current_checkpoint"]["name"] = "changed elsewhere"
        with self.assertRaises(ValueError):
            build_updated_state(stale_cursor)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

    def test_rejects_duplicate_or_conflicting_records(self) -> None:
        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend(
            [copy.deepcopy(RECORD), copy.deepcopy(RECORD)]
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        conflicting = fixture_state()
        conflicting["completed_checkpoints"].append(
            {**copy.deepcopy(RECORD), "status": "conflicting"}
        )
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)


if __name__ == "__main__":
    unittest.main()
