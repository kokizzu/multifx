#!/usr/bin/env python3
"""Regression tests for the ToneGrid device-rate ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_device_rate_checkpoint import (
    CHECKPOINT_STATUS,
    CONTROLS_APPENDIX,
    CURRENT_CHECKPOINT,
    IMPLEMENTATION_COMMIT,
    NAME,
    NEW_REMAINING,
    OLD_REMAINING,
    RECORD,
    ROADMAP_NAME,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-16"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [OLD_REMAINING, "Keep this independent item."],
        "project_controls": "Existing WASAPI and float32 controls.",
        "status": "Continue with full presets, rate adaptation, calibration, recording.",
        "verification": {"documentation": "Prior documentation evidence."},
    }
    return {
        "updated": "2026-12-16",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(current)],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older independent checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": {"next_feature": "independent source queue"},
        "capability_audit_cursor": {"next_feature": "separate capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridDeviceRateCheckpointTests(unittest.TestCase):
    def test_appends_checkpoint_and_updates_only_device_rate_roadmap_fields(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertEqual(roadmap["remaining"][0], NEW_REMAINING)
        self.assertEqual(roadmap["remaining"][1], "Keep this independent item.")
        self.assertTrue(roadmap["project_controls"].endswith(CONTROLS_APPENDIX))
        self.assertIn(IMPLEMENTATION_COMMIT, roadmap["status"])
        self.assertEqual(
            roadmap["verification"]["device_rate_adaptation"], CHECKPOINT_STATUS
        )
        self.assertTrue(roadmap["verification"]["documentation"].endswith("physical-device/clock-drift limitations are recorded in the checklist and latency report."))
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
        self.assertEqual(after["updated"], "2026-12-16")

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]),
            1,
        )

    def test_rejects_stale_current_checkpoint_duplicate_or_changed_scope(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "concurrent checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        partial = fixture_state()
        partial["completed_checkpoints"].append(copy.deepcopy(RECORD))
        repaired = build_updated_state(partial)
        self.assertEqual(
            sum(item.get("name") == NAME for item in repaired["completed_checkpoints"]),
            1,
        )
        self.assertEqual(
            next(
                item for item in repaired["completed_checkpoints"]
                if item.get("name") == ROADMAP_NAME
            )["remaining"][0],
            NEW_REMAINING,
        )

        changed = fixture_state()
        changed["completed_checkpoints"][0]["remaining"][0] = "A new unrelated item."
        with self.assertRaises(ValueError):
            build_updated_state(changed)


if __name__ == "__main__":
    unittest.main()
