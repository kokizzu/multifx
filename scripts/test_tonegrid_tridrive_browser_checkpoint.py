"""Regression tests for the ThreeBandDrive browser/WASM ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_tridrive_core_checkpoint import (
    BROWSER_MBC_REMAINING,
    BROWSER_ROADMAP_ITEM,
    MBC_NAME,
    ROADMAP_NAME,
)
from record_tonegrid_tridrive_windows_checkpoint import (
    UPDATED_MBC_REMAINING as CURRENT_MBC_REMAINING,
    UPDATED_ROADMAP_ITEM as CURRENT_ROADMAP_ITEM,
)
from record_tonegrid_tridrive_browser_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    STATUS,
    ROADMAP_APPENDIX,
    build_updated_state,
)


def fixture_state() -> dict[str, object]:
    current = {"name": "independent task"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [CURRENT_ROADMAP_ITEM],
        "verification": {"windows": "published"},
        "status": "Windows route published.",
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


class ToneGridTriDriveBrowserCheckpointTests(unittest.TestCase):
    def test_adds_checkpoint_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        roadmap = next(x for x in after["completed_checkpoints"] if x["name"] == ROADMAP_NAME)
        mbc = next(x for x in after["completed_checkpoints"] if x["name"] == MBC_NAME)
        self.assertEqual(roadmap["remaining"], [BROWSER_ROADMAP_ITEM])
        self.assertEqual(roadmap["verification"]["three_band_drive_browser_wasm"], STATUS)
        self.assertIn(ROADMAP_APPENDIX.strip(), roadmap["status"])
        self.assertEqual(mbc["remaining"], [BROWSER_MBC_REMAINING])
        for key in ("current_checkpoint", "latest_audit", "continuation_cursor", "capability_audit_cursor", "next_research"):
            self.assertEqual(after[key], before[key], key)

    def test_is_idempotent_and_rejects_queue_drift(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(sum(x.get("name") == NAME for x in once["completed_checkpoints"]), 1)
        short = fixture_state()
        short["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(short)

    def test_records_published_picker_and_timer_limitation(self) -> None:
        self.assertEqual(RECORD["verification"]["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["picker_index"], 163)
        self.assertIn("unmeasured", RECORD["verification"]["browser_performance"])
        self.assertIn("200 B", RECORD["project_implementation"]["memory"])


if __name__ == "__main__":
    unittest.main()
