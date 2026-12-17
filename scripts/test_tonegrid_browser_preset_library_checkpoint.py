"""Regression tests for the guarded browser local preset-library ledger."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_preset_v2_checkpoint as preset_v2
from record_tonegrid_browser_preset_library_checkpoint import (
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
    import test_tonegrid_browser_preset_v2_checkpoint as preset_v2_test

    return preset_v2_test.fixture_state()


class ToneGridBrowserPresetLibraryCheckpointTests(unittest.TestCase):
    def test_appends_one_checkpoint_and_preserves_cursors_and_queue(self) -> None:
        before = fixture_state()
        parent = preset_v2.build_updated_state(before)
        after = build_updated_state(before)
        records = after["completed_checkpoints"]
        self.assertEqual(records[0], RECORD)
        self.assertEqual(records[1]["name"], preset_v2.NAME)
        roadmap = next(
            item for item in records
            if item.get("name") == preset_v2.ROADMAP_NAME
        )
        self.assertTrue(roadmap["project_controls"].endswith(PROJECT_CONTROLS_APPENDIX))
        self.assertTrue(roadmap["status"].endswith(STATUS_APPENDIX))
        self.assertEqual(
            roadmap["verification"]["browser_local_preset_library"],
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

    def test_rejects_stale_cursor_and_changed_queue(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "changed elsewhere"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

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
