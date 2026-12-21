#!/usr/bin/env python3
"""Regression tests for the session backing-lane ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_session_backing_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    NEW_CONTROLLER_REMAINING,
    NEW_RECORDING_REMAINING,
    OLD_CONTROLLER_REMAINING,
    OLD_MIDI_LEARN_REMAINING,
    OLD_RECORDING_REMAINING,
    OLD_ROADMAP_STATUS,
    RECORD,
    RECORD_WORKFLOW,
    ROADMAP_NAME,
    ROADMAP_STATUS,
    build_updated_state,
)


def fixture_state() -> dict:
    cursor = {"task": "keep independent cursor", "next_device": "existing model"}
    roadmap = {
        "name": ROADMAP_NAME,
        "status": OLD_ROADMAP_STATUS,
        "status_checked_at": "2026-12-21",
        "remaining": [
            OLD_CONTROLLER_REMAINING,
            OLD_MIDI_LEARN_REMAINING,
            OLD_RECORDING_REMAINING,
            "Unrelated roadmap item remains unchanged.",
        ],
    }
    current = {"name": "Keep the general research checkpoint"}
    return {
        "updated": "2026-12-20",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(current)],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older independent checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": copy.deepcopy(cursor),
        "capability_audit_cursor": {"next_feature": "another capability"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridSessionBackingCheckpointTests(unittest.TestCase):
    def test_records_backing_lane_and_reconciles_stale_roadmap_items(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        roadmap = next(
            item for item in after["completed_checkpoints"] if item.get("name") == ROADMAP_NAME
        )
        self.assertEqual(roadmap["status"], ROADMAP_STATUS)
        self.assertEqual(roadmap["recording_workflow"], RECORD_WORKFLOW)
        self.assertEqual(
            roadmap["remaining"],
            [NEW_CONTROLLER_REMAINING, NEW_RECORDING_REMAINING,
             "Unrelated roadmap item remains unchanged."],
        )
        self.assertEqual(after["updated"], "2026-12-21")
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "previous_checkpoint", "previous_checkpoint_commit", "continuation_cursor",
            "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(after["next_research"]), 19)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]), 1
        )

    def test_stale_or_duplicate_state_fails_closed(self) -> None:
        short_queue = fixture_state()
        short_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(short_queue)

        duplicate_roadmap = fixture_state()
        duplicate_roadmap["completed_checkpoints"].append(
            copy.deepcopy(duplicate_roadmap["completed_checkpoints"][0])
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate_roadmap)

        changed_status = fixture_state()
        changed_status["completed_checkpoints"][0]["status"] = "changed concurrently"
        with self.assertRaises(ValueError):
            build_updated_state(changed_status)

        unexpected_learn = fixture_state()
        unexpected_learn["completed_checkpoints"][0]["remaining"].append(
            OLD_MIDI_LEARN_REMAINING
        )
        with self.assertRaises(ValueError):
            build_updated_state(unexpected_learn)

        duplicate_record = fixture_state()
        duplicate_record["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_state(duplicate_record)


if __name__ == "__main__":
    unittest.main()
