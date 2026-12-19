"""Regression tests for the published TRI-DRIVE voice-mode ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_tridrive_core_checkpoint import (
    BROWSER_MBC_REMAINING,
    OLD_ROADMAP_ITEM,
    ROADMAP_NAME,
    SOURCE_BRANCH,
)
from record_tonegrid_tridrive_modes_checkpoint import (
    IMPLEMENTATION_COMMIT,
    MBC_NAME,
    MBC_REMAINING,
    NAME,
    PREVIOUS_NAME,
    ROADMAP_ITEM,
    checkpoint,
    update_state,
    verify_state,
)


def fixture_state() -> dict[str, object]:
    previous = {"name": PREVIOUS_NAME, "date": "2026-12-19", "status": "previous"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [OLD_ROADMAP_ITEM, "Keep the independent audit queue."],
        "verification": {},
        "status": "Pinned source roadmap.",
    }
    mbc = {
        "name": MBC_NAME,
        "remaining": [BROWSER_MBC_REMAINING, "Keep human listening open."],
        "verification": {},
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
        "continuation_cursor": {"next": "independent model"},
        "capability_audit_cursor": {"next": "flagship model"},
    }


class ToneGridTriDriveModesCheckpointTests(unittest.TestCase):
    def test_records_published_modes_and_preserves_independent_queues(self) -> None:
        before = fixture_state()
        after = update_state(before, IMPLEMENTATION_COMMIT)
        expected = checkpoint(IMPLEMENTATION_COMMIT)
        self.assertEqual(after["completed_checkpoints"][0], expected)
        self.assertEqual(after["active_goal_checkpoints"][0], expected)
        self.assertEqual(after["latest_audit"], expected)
        self.assertEqual(after["current_checkpoint"]["name"], NAME)
        self.assertEqual(after["previous_checkpoint"], before["current_checkpoint"])
        self.assertEqual(after["previous_checkpoint_commit"], IMPLEMENTATION_COMMIT)
        roadmap = next(item for item in after["completed_checkpoints"] if item["name"] == ROADMAP_NAME)
        mbc = next(item for item in after["completed_checkpoints"] if item["name"] == MBC_NAME)
        self.assertIn(ROADMAP_ITEM, roadmap["remaining"])
        self.assertIn(MBC_REMAINING, mbc["remaining"])
        self.assertEqual(len(after["completed_checkpoints"]), 3)
        self.assertEqual(len(after["active_goal_checkpoints"]), 2)
        for key in ("next_research", "continuation_cursor", "capability_audit_cursor"):
            self.assertEqual(after[key], before[key], key)
        verify_state(after, IMPLEMENTATION_COMMIT)

    def test_update_is_idempotent(self) -> None:
        once = update_state(fixture_state(), IMPLEMENTATION_COMMIT)
        self.assertEqual(update_state(once, IMPLEMENTATION_COMMIT), once)

    def test_rejects_stale_roadmap_duplicate_and_bad_commit(self) -> None:
        stale = fixture_state()
        stale["completed_checkpoints"][0]["remaining"].remove(OLD_ROADMAP_ITEM)
        with self.assertRaises(ValueError):
            update_state(stale, IMPLEMENTATION_COMMIT)

        duplicate = fixture_state()
        duplicate["active_goal_checkpoints"].append(checkpoint(IMPLEMENTATION_COMMIT))
        with self.assertRaises(ValueError):
            update_state(duplicate, IMPLEMENTATION_COMMIT)

        with self.assertRaises(ValueError):
            checkpoint("not-a-full-sha")

    def test_pins_source_and_qualification(self) -> None:
        record = checkpoint(IMPLEMENTATION_COMMIT)
        self.assertEqual(record["source_revision"]["unmerged_feature_bassv1"], SOURCE_BRANCH)
        self.assertIn("not a ToneGrid port", record["feature"])
        self.assertIn("do not reproduce its DSP", record["qualification"])
        self.assertEqual(record["implementation_commit"], IMPLEMENTATION_COMMIT)


if __name__ == "__main__":
    unittest.main()
