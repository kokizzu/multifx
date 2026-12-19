"""Regression tests for the published TRI-DRIVE native FIR checkpoint."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_tridrive_oversampling_checkpoint import (
    MBC_NAME,
    MBC_REMAINING as PREVIOUS_MBC_REMAINING,
    NAME as PREVIOUS_NAME,
    ROADMAP_ITEM as PREVIOUS_ROADMAP_ITEM,
    ROADMAP_NAME,
    SOURCE_BRANCH,
    SOURCE_MAIN,
)
from record_tonegrid_tridrive_fir_checkpoint import (
    IMPLEMENTATION_COMMIT,
    MBC_REMAINING,
    NAME,
    ROADMAP_ITEM,
    checkpoint,
    update_state,
    verify_state,
)


def fixture_state() -> dict[str, object]:
    previous = {"name": PREVIOUS_NAME, "date": "2026-12-19", "status": "previous"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [PREVIOUS_ROADMAP_ITEM, "Keep the independent research queue."],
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
        "continuation_cursor": {"next": "independent model"},
        "capability_audit_cursor": {"next": "flagship model"},
    }


class ToneGridTriDriveFirCheckpointTests(unittest.TestCase):
    def test_records_publication_and_preserves_queues(self) -> None:
        before = fixture_state()
        after = update_state(before, IMPLEMENTATION_COMMIT)
        expected = checkpoint(IMPLEMENTATION_COMMIT)
        self.assertEqual(after["completed_checkpoints"][0], expected)
        self.assertEqual(after["active_goal_checkpoints"][0], expected)
        self.assertEqual(after["latest_audit"], expected)
        self.assertEqual(after["current_checkpoint"]["name"], NAME)
        self.assertEqual(after["previous_checkpoint"], before["current_checkpoint"])
        self.assertEqual(after["previous_checkpoint_commit"], IMPLEMENTATION_COMMIT)

        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item["name"] == ROADMAP_NAME
        )
        mbc = next(item for item in after["completed_checkpoints"] if item["name"] == MBC_NAME)
        self.assertIn(ROADMAP_ITEM, roadmap["remaining"])
        self.assertIn(MBC_REMAINING, mbc["remaining"])
        self.assertEqual(roadmap["verification"]["prior"], "keep")
        self.assertEqual(mbc["verification"]["prior"], "keep")
        self.assertEqual(len(after["completed_checkpoints"]), 3)
        self.assertEqual(len(after["active_goal_checkpoints"]), 2)
        for key in ("next_research", "continuation_cursor", "capability_audit_cursor"):
            self.assertEqual(after[key], before[key], key)
        verify_state(after, IMPLEMENTATION_COMMIT)

    def test_update_is_idempotent(self) -> None:
        once = update_state(fixture_state(), IMPLEMENTATION_COMMIT)
        self.assertEqual(update_state(once, IMPLEMENTATION_COMMIT), once)

    def test_rejects_stale_or_duplicated_records_and_bad_commit(self) -> None:
        stale = fixture_state()
        stale["completed_checkpoints"][0]["remaining"].remove(PREVIOUS_ROADMAP_ITEM)
        with self.assertRaises(ValueError):
            update_state(stale, IMPLEMENTATION_COMMIT)

        duplicate = fixture_state()
        duplicate["active_goal_checkpoints"].append(checkpoint(IMPLEMENTATION_COMMIT))
        with self.assertRaises(ValueError):
            update_state(duplicate, IMPLEMENTATION_COMMIT)

        with self.assertRaises(ValueError):
            checkpoint("not-a-full-sha")

    def test_pins_source_and_qualifies_project_authored_core(self) -> None:
        record = checkpoint(IMPLEMENTATION_COMMIT)
        self.assertEqual(record["source_revision"]["pinned_main"], SOURCE_MAIN)
        self.assertEqual(record["source_revision"]["unmerged_feature_bassv1"], SOURCE_BRANCH)
        self.assertIn("not a ToneGrid port", record["feature"])
        self.assertIn("unmerged ToneGrid feature/bassv1", record["qualification"])
        self.assertIn("no source code or assets were copied", record["qualification"])
        self.assertEqual(record["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(record["project_controls"]["tap_count"], "1..512 mono taps")
        self.assertIn("arbitrary FIR phase/group delay", record["project_controls"]["phase_alignment"])
        self.assertEqual(record["project_controls"]["default"], "disabled; existing Low/Mid/High behavior unchanged")
        self.assertIn("no live concurrent replacement guarantee", record["project_controls"]["coefficient_replacement"])
        self.assertIn("65.355%", record["verification"]["performance"])


if __name__ == "__main__":
    unittest.main()
