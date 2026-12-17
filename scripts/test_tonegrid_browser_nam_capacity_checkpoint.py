"""Regression tests for the guarded nine-model NAM-capacity checkpoint."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_nam_assets_checkpoint as nam_assets
from record_tonegrid_browser_nam_capacity_checkpoint import (
    CHECKPOINT_STATUS,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    NAME,
    PROJECT_CONTROLS_APPENDIX,
    RECORD,
    build_updated_state,
    roadmap,
)


def fixture_state() -> dict:
    import test_tonegrid_browser_nam_assets_checkpoint as nam_assets_test

    state = nam_assets_test.fixture_state()
    return nam_assets.build_updated_state(state)


class ToneGridBrowserNamCapacityCheckpointTests(unittest.TestCase):
    def test_appends_record_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(
            len(after["completed_checkpoints"]),
            len(before["completed_checkpoints"]) + 1,
        )
        tonegrid = roadmap(after)
        self.assertEqual(
            tonegrid["verification"]["browser_nam_capacity_nine"], CHECKPOINT_STATUS,
        )
        self.assertTrue(tonegrid["project_controls"].endswith(
            PROJECT_CONTROLS_APPENDIX,
        ))
        self.assertTrue(tonegrid["verification"]["documentation"].endswith(
            DOCUMENTATION_APPENDIX,
        ))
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
        self.assertEqual(
            tonegrid["verification"]["browser_nam_local_assets"],
            nam_assets.CHECKPOINT_STATUS,
        )

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in once["completed_checkpoints"]),
            1,
        )

    def test_rejects_conflicting_record_or_roadmap_state(self) -> None:
        conflicting = fixture_state()
        conflicting["completed_checkpoints"].append(
            {**copy.deepcopy(RECORD), "status": "different"}
        )
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)

        changed = fixture_state()
        roadmap(changed)["project_controls"] += " concurrent edit"
        altered = build_updated_state(changed)
        self.assertTrue(altered["completed_checkpoints"][0] == RECORD)
        self.assertTrue(roadmap(altered)["project_controls"].endswith(
            " concurrent edit" + PROJECT_CONTROLS_APPENDIX,
        ))

    def test_rejects_stale_independent_cursor(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "changed elsewhere"
        with self.assertRaises(ValueError):
            build_updated_state(stale)


if __name__ == "__main__":
    unittest.main()
