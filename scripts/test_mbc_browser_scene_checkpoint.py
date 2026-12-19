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
    TRANSITION_FIX_COMMIT,
    TRANSITION_FIX_RECORD,
    update_transition_state,
    update_state,
    verify_transition_state,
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

    def test_transition_fix_updates_the_existing_record_and_preserves_cursors(self) -> None:
        before = update_state(fixture_state())
        newer_checkpoint = {"name": "newer independent checkpoint", "date": "2026-12-19"}
        before["completed_checkpoints"].insert(0, copy.deepcopy(newer_checkpoint))
        original = copy.deepcopy(before)
        after = update_transition_state(before)
        verify_transition_state(after)

        self.assertEqual(before, original)
        self.assertEqual(after["latest_audit"], TRANSITION_FIX_RECORD)
        self.assertEqual(after["completed_checkpoints"][0], newer_checkpoint)
        self.assertEqual(after["completed_checkpoints"][1], TRANSITION_FIX_RECORD)
        self.assertEqual(after["active_goal_checkpoints"][0], TRANSITION_FIX_RECORD)
        self.assertEqual(after["previous_checkpoint"], before["previous_checkpoint"])
        self.assertEqual(after["previous_checkpoint_commit"], TRANSITION_FIX_COMMIT)
        self.assertEqual(after["next_research"], before["next_research"])
        self.assertEqual(after["continuation_cursor"], before["continuation_cursor"])
        self.assertEqual(after["capability_audit_cursor"], before["capability_audit_cursor"])
        self.assertEqual(len(after["completed_checkpoints"]), len(before["completed_checkpoints"]))
        self.assertEqual(len(after["active_goal_checkpoints"]), len(before["active_goal_checkpoints"]))

    def test_transition_fix_preserves_prefixed_failure_and_records_resolved_result(self) -> None:
        verification = TRANSITION_FIX_RECORD["verification"]
        self.assertIn("0.057218", verification["pre_fix_combined_transition"])
        self.assertIn("0.00993218", verification["combined_transition"])
        self.assertIn("0.02550357", verification["combined_transition"])
        self.assertIn("no silent", verification["combined_transition"])
        self.assertIn("no AudioWorklet restart", verification["combined_transition"])
        self.assertIn("0.2269%", verification["bypassed_cpu"])
        self.assertIn("0.2794%", verification["bypassed_cpu"])
        self.assertFalse(any(
            "Reduce and regression-test the combined MBC-enable" in item
            for item in TRANSITION_FIX_RECORD["remaining"]
        ))

    def test_transition_fix_rejects_concurrent_record_queue_or_checkpoint_changes(self) -> None:
        changed_checkpoint = update_state(fixture_state())
        changed_checkpoint["current_checkpoint"]["name"] = "newer checkpoint"
        with self.assertRaises(ValueError):
            update_transition_state(changed_checkpoint)

        changed_commit = update_state(fixture_state())
        changed_commit["previous_checkpoint_commit"] = "other commit"
        with self.assertRaises(ValueError):
            update_transition_state(changed_commit)

        changed_queue = update_state(fixture_state())
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            update_transition_state(changed_queue)

        changed_head = update_state(fixture_state())
        changed_head["completed_checkpoints"][0]["status"] = "concurrent edit"
        with self.assertRaises(ValueError):
            update_transition_state(changed_head)


if __name__ == "__main__":
    unittest.main()
