#!/usr/bin/env python3
"""Regression tests for the append-only Android Oboe research record."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_android_oboe_checkpoint import (
    CURRENT_CHECKPOINT,
    NAME,
    NEW_HOST_REMAINING,
    OLD_HOST_REMAINING,
    RECORD,
    ROADMAP_NAME,
    ROADMAP_STATUS_SUFFIX,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {
        "name": CURRENT_CHECKPOINT,
        "date": "2026-12-16",
        "status": "current independent checkpoint",
    }
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [OLD_HOST_REMAINING, "another open item"],
        "status": "ToneGrid roadmap status.",
    }
    return {
        "updated": "2026-12-16",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(current)],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older independent checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": {"next_feature": "Stadium audit"},
        "capability_audit_cursor": {"next_feature": "Fractal manual work"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class AndroidOboeCheckpointTests(unittest.TestCase):
    def test_adds_record_and_updates_only_android_linux_roadmap_status(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)

        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(len(after["completed_checkpoints"]), 3)
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertIn(NEW_HOST_REMAINING, roadmap["remaining"])
        self.assertNotIn(OLD_HOST_REMAINING, roadmap["remaining"])
        self.assertEqual(roadmap["remaining"][-1], "another open item")
        self.assertIn(ROADMAP_STATUS_SUFFIX, roadmap["status"])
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

    def test_rejects_changed_flagship_checkpoint_and_queue(self) -> None:
        changed_current = fixture_state()
        changed_current["current_checkpoint"]["name"] = "new concurrent item"
        with self.assertRaises(ValueError):
            build_updated_state(changed_current)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

    def test_rejects_duplicate_or_conflicting_roadmap_records(self) -> None:
        duplicate = fixture_state()
        duplicate["completed_checkpoints"].append(
            copy.deepcopy(duplicate["completed_checkpoints"][0])
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        conflicting = fixture_state()
        conflicting["completed_checkpoints"][0]["remaining"].append(
            NEW_HOST_REMAINING
        )
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)


if __name__ == "__main__":
    unittest.main()
