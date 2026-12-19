#!/usr/bin/env python3
"""Tests for the MBC browser scene persistence ledger guard."""

from __future__ import annotations

import copy
import json
import unittest

from record_mbc_browser_scene_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    update_state,
    verify_state,
)


def fixture_state() -> dict[str, object]:
    previous = {
        "name": "ToneGrid TRI-COMP — independent MBC sample-peak maximizer",
        "date": "2026-12-19",
        "category": "Dynamics",
    }
    return {
        "updated": "2026-12-19",
        "current_checkpoint": copy.deepcopy(previous),
        "latest_audit": copy.deepcopy(previous),
        "completed_checkpoints": [copy.deepcopy(previous)],
        "active_goal_checkpoints": [copy.deepcopy(previous)],
        "previous_checkpoint_commit": "previous",
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
        "continuation_cursor": {"next_device": "Line 6 Helix Stadium XL"},
        "capability_audit_cursor": {"next_device": "Fractal FM9 Mark II Turbo"},
    }


class MbcBrowserSceneCheckpointTests(unittest.TestCase):
    def test_records_published_browser_checkpoint_and_preserves_queues(self) -> None:
        before = fixture_state()
        after = update_state(before)
        verify_state(after)

        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["active_goal_checkpoints"][0], RECORD)
        self.assertEqual(after["previous_checkpoint"], before["current_checkpoint"])
        self.assertEqual(after["previous_checkpoint_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(after["next_research"], before["next_research"])
        self.assertEqual(after["continuation_cursor"], before["continuation_cursor"])
        self.assertEqual(after["capability_audit_cursor"], before["capability_audit_cursor"])
        self.assertEqual(len(after["completed_checkpoints"]), 2)

    def test_does_not_mutate_input_and_rejects_concurrent_state_or_duplicates(self) -> None:
        before = fixture_state()
        original = copy.deepcopy(before)
        update_state(before)
        self.assertEqual(before, original)

        changed = fixture_state()
        changed["current_checkpoint"]["name"] = "newer checkpoint"
        with self.assertRaises(ValueError):
            update_state(changed)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            update_state(duplicate)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            update_state(changed_queue)

    def test_record_states_the_measured_combined_transition_limit(self) -> None:
        combined = RECORD["verification"]["combined_transition"]
        self.assertIn("0.057218", combined)
        self.assertIn("0.025504", combined)
        self.assertIn("no silent", combined)
        self.assertIn("click-free", combined)


if __name__ == "__main__":
    unittest.main()
