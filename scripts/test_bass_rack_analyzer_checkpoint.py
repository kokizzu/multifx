#!/usr/bin/env python3
"""Unit tests for the guarded Bass Rack analyzer research-state update."""

from __future__ import annotations

import copy
import unittest

import record_bass_rack_analyzer_checkpoint as checkpoint


def sample_state() -> dict[str, object]:
    previous = {"name": checkpoint.PREVIOUS_NAME, "date": checkpoint.DATE, "status": "previous"}
    latest = copy.deepcopy(previous)
    item = copy.deepcopy(previous)
    return {
        "updated": checkpoint.DATE,
        "previous_checkpoint_commit": "e29f61d0773eb066d9fd29234609a26e17497e0d",
        "latest_audit": latest,
        "current_checkpoint": copy.deepcopy(previous),
        "previous_checkpoint": {"name": "older"},
        "completed_checkpoints": [item],
        "active_goal_checkpoints": [copy.deepcopy(item)],
        "next_research": [{"item": number} for number in range(19)],
        "continuation_cursor": {"next_feature": "preserve me"},
        "constraints": ["preserve me too"],
    }


class BassRackAnalyzerCheckpointTests(unittest.TestCase):
    def test_update_records_checkpoint_and_preserves_independent_queues(self) -> None:
        state = sample_state()
        old_previous = copy.deepcopy(state["current_checkpoint"])
        old_research = copy.deepcopy(state["next_research"])
        commit = "a" * 40

        updated = checkpoint.update_state(state, commit)

        self.assertEqual(updated["previous_checkpoint"], old_previous)
        self.assertEqual(updated["previous_checkpoint_commit"], commit)
        self.assertEqual(updated["latest_audit"]["implementation_commit"], commit)
        self.assertEqual(updated["completed_checkpoints"][0]["name"], checkpoint.NAME)
        self.assertEqual(updated["active_goal_checkpoints"][0]["name"], checkpoint.NAME)
        self.assertEqual(updated["next_research"], old_research)
        self.assertEqual(updated["continuation_cursor"], state["continuation_cursor"])
        self.assertEqual(updated["constraints"], state["constraints"])
        self.assertEqual(len(updated["completed_checkpoints"]), 2)
        self.assertEqual(len(updated["active_goal_checkpoints"]), 2)

    def test_refuses_unexpected_current_checkpoint(self) -> None:
        state = sample_state()
        state["current_checkpoint"]["name"] = "unexpected checkpoint"
        with self.assertRaisesRegex(ValueError, "current checkpoint changed"):
            checkpoint.update_state(state, "a" * 40)

    def test_refuses_changed_independent_queue(self) -> None:
        state = sample_state()
        state["next_research"].pop()
        with self.assertRaisesRegex(ValueError, "independent research queue changed"):
            checkpoint.update_state(state, "a" * 40)

    def test_uses_recorded_implementation_after_separate_ledger_commit(self) -> None:
        state = checkpoint.update_state(sample_state(), "d" * 40)
        self.assertEqual(checkpoint.implementation_reference(state, None), "d" * 40)
        self.assertEqual(
            checkpoint.implementation_reference(state, "requested-ref"),
            "requested-ref",
        )
        self.assertEqual(
            checkpoint.implementation_reference(sample_state(), None), "HEAD"
        )

    def test_verification_covers_both_ledgers_and_stable_audio_path(self) -> None:
        state = checkpoint.update_state(sample_state(), "b" * 40)
        checkpoint.verify_state(state, "b" * 40)
        record = state["latest_audit"]
        self.assertIn("Float32", record["verification"]["audio_boundary"])
        self.assertIn("no silent blocks", record["verification"]["continuity"])
        self.assertEqual(record["category"], "Analysis / Dynamics")
        self.assertNotIn("picker_index", record)

    def test_verification_rejects_a_changed_record(self) -> None:
        state = checkpoint.update_state(sample_state(), "c" * 40)
        state["completed_checkpoints"][0]["status"] = "altered"
        with self.assertRaisesRegex(ValueError, "completed_checkpoints head"):
            checkpoint.verify_state(state, "c" * 40)


if __name__ == "__main__":
    unittest.main()
