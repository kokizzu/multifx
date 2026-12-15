#!/usr/bin/env python3
"""Regression tests for the ToneGrid PitchEngine research ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_pre_pedal_pitch_checkpoint import (
    CURRENT_CHECKPOINT,
    NAME,
    PENDING_PITCH,
    QUIET_BENCH,
    RECORD,
    ROADMAP_NAME,
    ROADMAP_PROJECT_CONTROLS,
    ROADMAP_STATUS,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {
        "name": CURRENT_CHECKPOINT,
        "date": "2026-12-16",
        "status": "independent current checkpoint",
    }
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [PENDING_PITCH, "full 13-slot graph"],
        "project_controls": "pre-pedal pitch implementation is still pending",
        "status": "ToneGrid adoption is in progress",
        "verification": {"source_audit": "pinned", "documentation": "prior state"},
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


class ToneGridPitchEngineCheckpointTests(unittest.TestCase):
    def test_adds_checkpoint_and_updates_only_the_tonegrid_roadmap(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)

        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(len(after["completed_checkpoints"]), 3)
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertNotIn(PENDING_PITCH, roadmap["remaining"])
        self.assertIn(QUIET_BENCH, roadmap["remaining"])
        self.assertEqual(roadmap["project_controls"], ROADMAP_PROJECT_CONTROLS)
        self.assertEqual(roadmap["status"], ROADMAP_STATUS)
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

    def test_recording_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]),
            1,
        )

    def test_stale_cursor_missing_roadmap_and_duplicate_fail_closed(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "concurrent checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        missing = fixture_state()
        missing["completed_checkpoints"] = [
            item for item in missing["completed_checkpoints"]
            if item.get("name") != ROADMAP_NAME
        ]
        with self.assertRaises(ValueError):
            build_updated_state(missing)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)


if __name__ == "__main__":
    unittest.main()
