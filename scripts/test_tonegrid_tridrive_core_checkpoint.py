"""Regression tests for the partial ToneGrid TRI-DRIVE ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_tridrive_core_checkpoint import (
    IMPLEMENTATION_COMMIT,
    BROWSER_MBC_REMAINING,
    BROWSER_ROADMAP_ITEM,
    MBC_NAME,
    NAME,
    NEW_MBC_REMAINING,
    NEW_ROADMAP_ITEM,
    OLD_MBC_REMAINING,
    OLD_ROADMAP_ITEM,
    RECORD,
    ROADMAP_NAME,
    SOURCE_BRANCH,
    STATUS,
    WINDOWS_MBC_REMAINING,
    WINDOWS_ROADMAP_ITEM,
    build_updated_state,
)


def fixture_state() -> dict[str, object]:
    current = {"name": "independent current task", "date": "2026-12-19"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [OLD_ROADMAP_ITEM, "Keep Android manual validation open."],
        "status": "Previously published ToneGrid source map.",
        "verification": {"source_audit": "pinned source audit"},
    }
    mbc = {
        "name": MBC_NAME,
        "remaining": [OLD_MBC_REMAINING, "Manual listening remains open."],
        "verification": {"automated": "published compressor tests"},
    }
    return {
        "updated": "2026-12-19",
        "completed_checkpoints": [copy.deepcopy(mbc), copy.deepcopy(roadmap)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_feature": "other source queue"},
        "capability_audit_cursor": {"next_feature": "flagship queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridTriDriveCoreCheckpointTests(unittest.TestCase):
    def test_records_partial_core_and_preserves_other_queues(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(len(after["completed_checkpoints"]), 3)
        roadmap = next(item for item in after["completed_checkpoints"] if item["name"] == ROADMAP_NAME)
        mbc = next(item for item in after["completed_checkpoints"] if item["name"] == MBC_NAME)
        self.assertIn(NEW_ROADMAP_ITEM, roadmap["remaining"])
        self.assertIn(NEW_MBC_REMAINING, mbc["remaining"])
        self.assertEqual(roadmap["verification"]["three_band_drive_core"], STATUS)
        self.assertEqual(mbc["verification"]["tri_drive_native_core"], STATUS)
        for key in (
            "current_checkpoint", "latest_audit", "continuation_cursor",
            "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(sum(item.get("name") == NAME for item in twice["completed_checkpoints"]), 1)

    def test_rejects_stale_roadmap_and_conflicting_duplicate(self) -> None:
        stale = fixture_state()
        stale["completed_checkpoints"][1]["remaining"].remove(OLD_ROADMAP_ITEM)
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        conflict = fixture_state()
        conflict["completed_checkpoints"].append({**copy.deepcopy(RECORD), "implementation_commit": "b" * 40})
        with self.assertRaises(ValueError):
            build_updated_state(conflict)

    def test_pins_partial_branch_and_publication(self) -> None:
        self.assertEqual(SOURCE_BRANCH, "a148f8d77df108d98e5be14ebc354c0a29e05820")
        self.assertEqual(RECORD["verification"]["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertIn("not source-code, DSP, or sound parity", RECORD["feature"])
        self.assertIn("base-rate path can alias", RECORD["project_implementation"]["limitations"])
        self.assertEqual(RECORD["source_revision"]["unmerged_feature_bassv1"], SOURCE_BRANCH)

    def test_preserves_a_later_windows_host_checkpoint(self) -> None:
        later = build_updated_state(fixture_state())
        roadmap = next(
            item for item in later["completed_checkpoints"]
            if item["name"] == ROADMAP_NAME
        )
        roadmap["remaining"] = [WINDOWS_ROADMAP_ITEM]
        roadmap["status"] += " Later Windows-host checkpoint supersedes the open route item."
        mbc = next(
            item for item in later["completed_checkpoints"]
            if item["name"] == MBC_NAME
        )
        mbc["remaining"][0] = WINDOWS_MBC_REMAINING
        self.assertEqual(build_updated_state(later), later)

    def test_preserves_a_later_browser_checkpoint(self) -> None:
        later = build_updated_state(fixture_state())
        roadmap = next(
            item for item in later["completed_checkpoints"]
            if item["name"] == ROADMAP_NAME
        )
        roadmap["remaining"] = [BROWSER_ROADMAP_ITEM]
        roadmap["status"] += " Later browser checkpoint supersedes the open route item."
        mbc = next(
            item for item in later["completed_checkpoints"]
            if item["name"] == MBC_NAME
        )
        mbc["remaining"][0] = BROWSER_MBC_REMAINING
        self.assertEqual(build_updated_state(later), later)


if __name__ == "__main__":
    unittest.main()
