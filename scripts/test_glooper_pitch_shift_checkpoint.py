#!/usr/bin/env python3
"""Focused preservation tests for the Glooper pitch research checkpoint."""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import record_glooper_pitch_shift_checkpoint as record  # noqa: E402


IMPLEMENTATION_COMMIT = "a" * 40


def fixture_state() -> dict:
    previous = {"name": record.EXPECTED_CURRENT, "date": record.DATE}
    return {
        "updated": record.DATE,
        "continuation_cursor": {
            "task": "Flagship effects implementation and capability audit",
            "next_device": "Select next source-supported flagship effect",
            "next_feature": "Select the next supported effect and verify exact-model evidence.",
            "qualification": "Previous feature was published.",
        },
        "capability_audit_cursor": {"task": "independent capability cursor"},
        "next_research": [{"id": index} for index in range(19)],
        "completed_checkpoints": [copy.deepcopy(previous)],
        "active_goal_checkpoints": [copy.deepcopy(previous)],
        "previous_checkpoint_commit": "b" * 40,
        "previous_checkpoint": copy.deepcopy(previous),
        "current_checkpoint": copy.deepcopy(previous),
        "latest_audit": copy.deepcopy(previous),
        "unrelated_extension": {"keep": True},
    }


class GlooperPitchShiftCheckpointTests(unittest.TestCase):
    def test_update_records_feature_and_preserves_independent_cursors(self) -> None:
        state = fixture_state()
        result = record.updated_state(state, IMPLEMENTATION_COMMIT)
        self.assertEqual(result["current_checkpoint"]["name"], record.NAME)
        self.assertEqual(result["latest_audit"]["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(len(result["completed_checkpoints"]), 2)
        self.assertEqual(len(result["active_goal_checkpoints"]), 2)
        self.assertEqual(result["next_research"], state["next_research"])
        self.assertEqual(result["capability_audit_cursor"], state["capability_audit_cursor"])
        self.assertEqual(result["unrelated_extension"], state["unrelated_extension"])
        self.assertEqual(
            result["continuation_cursor"]["next_device"],
            state["continuation_cursor"]["next_device"],
        )
        self.assertEqual(
            result["continuation_cursor"]["next_feature"],
            state["continuation_cursor"]["next_feature"],
        )
        record.verify_state(result, IMPLEMENTATION_COMMIT)

    def test_update_rejects_changed_cursor_or_queue(self) -> None:
        state = fixture_state()
        state["next_research"].pop()
        with self.assertRaisesRegex(ValueError, "19-item"):
            record.updated_state(state, IMPLEMENTATION_COMMIT)
        state = fixture_state()
        state["continuation_cursor"]["task"] = "other task"
        with self.assertRaisesRegex(ValueError, "continuation cursor changed"):
            record.updated_state(state, IMPLEMENTATION_COMMIT)

    def test_update_is_idempotent_after_recording_same_commit(self) -> None:
        state = record.updated_state(fixture_state(), IMPLEMENTATION_COMMIT)
        self.assertEqual(record.updated_state(state, IMPLEMENTATION_COMMIT), state)


if __name__ == "__main__":
    unittest.main(verbosity=2)
