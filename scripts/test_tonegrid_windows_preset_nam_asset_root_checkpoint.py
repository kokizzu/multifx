#!/usr/bin/env python3
"""Regression tests for the guarded Windows preset NAM research checkpoint."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_windows_preset_nam_asset_root_checkpoint import (
    CURRENT_CHECKPOINT,
    NEW_CONTROLS,
    NEW_REMAINING,
    OLD_CONTROLS,
    OLD_REMAINING,
    ROADMAP_NAME,
    build_updated_state,
    checkpoint,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-17"}
    roadmap = {
        "name": ROADMAP_NAME,
        "project_controls": "Prefix. " + OLD_CONTROLS + " Suffix.",
        "remaining": [OLD_REMAINING, "Preserve this unrelated roadmap item."],
        "verification": {"documentation": "Existing published ToneGrid docs."},
        "status": "Continue source-backed work.",
    }
    return {
        "updated": "2026-12-17",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(current)],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older independent checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": {"next_feature": "preserve"},
        "capability_audit_cursor": {"next_feature": "preserve"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridWindowsPresetNamAssetRootCheckpointTests(unittest.TestCase):
    def test_appends_record_and_updates_only_the_matching_roadmap(self) -> None:
        before = fixture_state()
        updated = build_updated_state(before, "b" * 40)
        self.assertEqual(updated["completed_checkpoints"][0], checkpoint("b" * 40))
        board = next(
            item for item in updated["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertIn(NEW_CONTROLS, board["project_controls"])
        self.assertNotIn(OLD_CONTROLS, board["project_controls"])
        self.assertEqual(board["remaining"][0], NEW_REMAINING)
        self.assertEqual(
            board["remaining"][1], "Preserve this unrelated roadmap item."
        )
        self.assertEqual(
            board["verification"]["windows_saved_preset_nam_asset_root"],
            checkpoint("b" * 40)["status"],
        )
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
            self.assertEqual(updated[key], before[key], key)

    def test_repeated_apply_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state(), "b" * 40)
        twice = build_updated_state(once, "b" * 40)
        self.assertEqual(twice, once)

    def test_rejects_changed_independent_queue(self) -> None:
        changed = fixture_state()
        changed["next_research"].pop()
        with self.assertRaisesRegex(ValueError, "19-item research queue changed"):
            build_updated_state(changed, "b" * 40)

    def test_rejects_invalid_commit_id(self) -> None:
        with self.assertRaisesRegex(ValueError, "full lowercase SHA-1"):
            build_updated_state(fixture_state(), "short")


if __name__ == "__main__":
    unittest.main()
