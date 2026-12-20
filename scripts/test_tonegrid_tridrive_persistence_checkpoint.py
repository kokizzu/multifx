"""Regression tests for the ThreeBandDrive persistence ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_tridrive_persistence_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    PROJECT_APPENDIX,
    RECORD,
    ROADMAP_NAME,
    ROADMAP_REMAINING_MATCH,
    ROADMAP_REMAINING_REPLACEMENT,
    STATUS,
    build_updated_state,
)


def fixture_state() -> dict[str, object]:
    current = {"name": "independent current checkpoint"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [
            ROADMAP_REMAINING_MATCH + "; old persistence remains open.",
            "Keep full browser graph editing open.",
        ],
        "project_controls": "Existing shared Float32 boundary.",
        "status": "Pinned ToneGrid main remains distinct from branch drafts.",
        "verification": {"source_audit": "done"},
    }
    return {
        "updated": "2026-12-19",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(current)],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older task"},
        "continuation_cursor": {"next": "independent feature"},
        "capability_audit_cursor": {"next": "separate capability"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridTriDrivePersistenceCheckpointTests(unittest.TestCase):
    def test_adds_record_and_updates_only_roadmap_persistence_fields(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertEqual(roadmap["remaining"][0], ROADMAP_REMAINING_REPLACEMENT)
        self.assertEqual(roadmap["remaining"][1], "Keep full browser graph editing open.")
        self.assertTrue(roadmap["project_controls"].endswith(PROJECT_APPENDIX))
        self.assertEqual(
            roadmap["verification"]["three_band_drive_preset_scene_persistence"],
            STATUS,
        )
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "previous_checkpoint", "continuation_cursor",
            "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_is_idempotent_and_rejects_queue_or_record_drift(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in once["completed_checkpoints"]),
            1,
        )
        short_queue = fixture_state()
        short_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(short_queue)
        conflicting = fixture_state()
        conflicting["completed_checkpoints"].append(
            {**copy.deepcopy(RECORD), "implementation_commit": "b" * 40}
        )
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)

    def test_records_schema_performance_and_licensing_qualification(self) -> None:
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["schema"]["ordinary_parameter_count"], 23)
        self.assertEqual(RECORD["schema"]["minimum_crossover_separation_hz"], 100)
        self.assertFalse(RECORD["schema"]["custom_fir_asset_included"])
        self.assertIn("8,368 B", RECORD["memory_and_latency"])
        self.assertIn("0%", RECORD["verification"]["browser_performance"])
        self.assertIn("AGPL-3.0-only", RECORD["qualification"])
        self.assertIn("not shipped on main", RECORD["source_revision"]["qualification"])


if __name__ == "__main__":
    unittest.main()
