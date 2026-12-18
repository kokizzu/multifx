"""Regression tests for the ThreeBandDrive Windows-host ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_tridrive_core_checkpoint import (
    BROWSER_MBC_REMAINING,
    BROWSER_ROADMAP_ITEM,
    MBC_NAME,
    NEW_MBC_REMAINING as CURRENT_MBC_REMAINING,
    NEW_ROADMAP_ITEM as CURRENT_ROADMAP_ITEM,
    ROADMAP_NAME,
)
from record_tonegrid_tridrive_windows_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    UPDATED_MBC_REMAINING,
    UPDATED_ROADMAP_ITEM,
    RECORD,
    STATUS,
    build_updated_state,
)


def fixture_state() -> dict[str, object]:
    current = {"name": "independent task"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [CURRENT_ROADMAP_ITEM],
        "verification": {"source_audit": "pinned source"},
        "status": "ToneGrid roadmap status.",
    }
    mbc = {"name": MBC_NAME, "remaining": [CURRENT_MBC_REMAINING]}
    return {
        "updated": "2026-12-19",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(mbc)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next": "other task"},
        "capability_audit_cursor": {"next": "separate audit"},
        "next_research": [{"id": f"R{i:02d}"} for i in range(19)],
    }


class ToneGridTriDriveWindowsCheckpointTests(unittest.TestCase):
    def test_adds_checkpoint_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        roadmap = next(x for x in after["completed_checkpoints"] if x["name"] == ROADMAP_NAME)
        mbc = next(x for x in after["completed_checkpoints"] if x["name"] == MBC_NAME)
        self.assertEqual(roadmap["remaining"], [UPDATED_ROADMAP_ITEM])
        self.assertEqual(roadmap["verification"]["three_band_drive_windows_host"], STATUS)
        self.assertEqual(mbc["remaining"], [UPDATED_MBC_REMAINING])
        for key in ("current_checkpoint", "latest_audit", "continuation_cursor", "capability_audit_cursor", "next_research"):
            self.assertEqual(after[key], before[key], key)

    def test_is_idempotent_and_keeps_one_record(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(sum(x.get("name") == NAME for x in once["completed_checkpoints"]), 1)

    def test_rejects_unexpected_queue_and_duplicate_record(self) -> None:
        short_queue = fixture_state()
        short_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(short_queue)
        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

    def test_records_published_windows_checkpoint(self) -> None:
        self.assertEqual(RECORD["verification"]["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertIn("0/4,096 deadline misses", RECORD["verification"]["performance"])
        self.assertIn("Float32", RECORD["project_implementation"]["audio_boundary"])

    def test_preserves_a_later_browser_checkpoint(self) -> None:
        later = build_updated_state(fixture_state())
        roadmap = next(x for x in later["completed_checkpoints"] if x["name"] == ROADMAP_NAME)
        roadmap["remaining"] = [BROWSER_ROADMAP_ITEM]
        roadmap["status"] += " Later browser route checkpoint supersedes this Windows checkpoint."
        mbc = next(x for x in later["completed_checkpoints"] if x["name"] == MBC_NAME)
        mbc["remaining"] = [BROWSER_MBC_REMAINING]
        self.assertEqual(build_updated_state(later), later)


if __name__ == "__main__":
    unittest.main()
