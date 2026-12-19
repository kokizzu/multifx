#!/usr/bin/env python3
"""Regression tests for the published TRI-DRIVE post-EQ ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_tridrive_fir_checkpoint import (
    MBC_NAME,
    MBC_REMAINING as PREVIOUS_MBC_REMAINING,
    NAME as PREVIOUS_NAME,
    ROADMAP_ITEM as PREVIOUS_ROADMAP_ITEM,
    ROADMAP_NAME,
)
from record_tonegrid_tridrive_post_eq_checkpoint import (
    MBC_REMAINING,
    NAME,
    ROADMAP_ITEM,
    checkpoint,
    update_state,
    verify_state,
)

TEST_COMMIT = "b" * 40


def fixture_state() -> dict[str, object]:
    previous = {"name": PREVIOUS_NAME, "date": "2026-12-19", "status": "previous"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [PREVIOUS_ROADMAP_ITEM, "Keep independent cursors."],
        "verification": {"prior": "keep"},
        "status": "Pinned ToneGrid source roadmap.",
    }
    mbc = {
        "name": MBC_NAME,
        "remaining": [PREVIOUS_MBC_REMAINING, "Keep manual listening open."],
        "verification": {"prior": "keep"},
    }
    return {
        "updated": "2026-12-19",
        "current_checkpoint": copy.deepcopy(previous),
        "latest_audit": copy.deepcopy(previous),
        "previous_checkpoint": {"name": "older"},
        "previous_checkpoint_commit": "a" * 40,
        "completed_checkpoints": [roadmap, mbc],
        "active_goal_checkpoints": [copy.deepcopy(previous)],
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
        "continuation_cursor": {"next": "independent research"},
        "capability_audit_cursor": {"next": "flagship audit"},
    }


class ToneGridTriDrivePostEqCheckpointTests(unittest.TestCase):
    def test_records_checkpoint_and_preserves_independent_work(self) -> None:
        before = fixture_state()
        after = update_state(before, TEST_COMMIT)
        expected = checkpoint(TEST_COMMIT)
        self.assertEqual(after["completed_checkpoints"][0], expected)
        self.assertEqual(after["active_goal_checkpoints"][0], expected)
        self.assertEqual(after["latest_audit"], expected)
        self.assertEqual(after["current_checkpoint"]["name"], NAME)
        self.assertEqual(after["previous_checkpoint"], before["current_checkpoint"])
        self.assertEqual(after["previous_checkpoint_commit"], TEST_COMMIT)
        for key in ("next_research", "continuation_cursor", "capability_audit_cursor"):
            self.assertEqual(after[key], before[key], key)
        roadmap = next(item for item in after["completed_checkpoints"] if item["name"] == ROADMAP_NAME)
        mbc = next(item for item in after["completed_checkpoints"] if item["name"] == MBC_NAME)
        self.assertEqual(roadmap["remaining"], [ROADMAP_ITEM, "Keep independent cursors."])
        self.assertEqual(mbc["remaining"], [MBC_REMAINING, "Keep manual listening open."])
        verify_state(after, TEST_COMMIT)

    def test_recording_is_idempotent(self) -> None:
        once = update_state(fixture_state(), TEST_COMMIT)
        self.assertEqual(update_state(once, TEST_COMMIT), once)

    def test_stale_or_duplicate_checkpoints_fail_closed(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "concurrent checkpoint"
        with self.assertRaises(ValueError):
            update_state(stale, TEST_COMMIT)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].append(copy.deepcopy(checkpoint(TEST_COMMIT)))
        with self.assertRaises(ValueError):
            update_state(duplicate, TEST_COMMIT)


if __name__ == "__main__":
    unittest.main()
