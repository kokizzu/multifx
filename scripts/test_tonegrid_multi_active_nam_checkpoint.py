#!/usr/bin/env python3
"""Regression tests for the bounded multi-active NAM ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_multi_active_nam_checkpoint import (
    CHECKPOINT_STATUS,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    NAME,
    NEW_NAM_REMAINING,
    OLD_NAM_REMAINING,
    PROJECT_CONTROLS_APPENDIX,
    RECORD,
    ROADMAP_NAME,
    STATUS_APPENDIX,
    build_updated_state,
)


def fixture_state() -> dict:
    independent = {"name": "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [OLD_NAM_REMAINING, "Keep unrelated source queue item."],
        "project_controls": "Existing project controls.",
        "status": "Continue the source audit.",
        "verification": {"documentation": "Earlier documentation evidence."},
    }
    return {
        "updated": "2026-12-20",
        "completed_checkpoints": [copy.deepcopy(roadmap), {"name": "Older record"}],
        "active_goal_checkpoints": [{"name": "Active user goal"}],
        "current_checkpoint": copy.deepcopy(independent),
        "latest_audit": copy.deepcopy(independent),
        "previous_checkpoint": {"name": "Previous independent checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": {"next_feature": "general source queue"},
        "capability_audit_cursor": {"next_feature": "device capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridMultiActiveNamCheckpointTests(unittest.TestCase):
    def test_appends_checkpoint_and_updates_only_the_matching_roadmap(self) -> None:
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
        self.assertEqual(roadmap["remaining"][0], NEW_NAM_REMAINING)
        self.assertEqual(roadmap["remaining"][1], "Keep unrelated source queue item.")
        self.assertTrue(roadmap["project_controls"].endswith(PROJECT_CONTROLS_APPENDIX))
        self.assertTrue(roadmap["status"].endswith(STATUS_APPENDIX))
        self.assertEqual(
            roadmap["verification"]["native_multi_active_nam"], CHECKPOINT_STATUS
        )
        self.assertTrue(
            roadmap["verification"]["documentation"].endswith(DOCUMENTATION_APPENDIX)
        )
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
        self.assertEqual(after["updated"], "2026-12-21")

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]), 1
        )

    def test_stale_independent_state_fails_closed(self) -> None:
        stale_checkpoint = fixture_state()
        stale_checkpoint["current_checkpoint"]["name"] = "changed checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(stale_checkpoint)

        stale_queue = fixture_state()
        stale_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(stale_queue)

    def test_conflicting_record_or_partial_roadmap_update_fails_closed(self) -> None:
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
            "A different NAM decision must be reviewed."
        )
        with self.assertRaises(ValueError):
            build_updated_state(changed_remaining)


if __name__ == "__main__":
    unittest.main()
