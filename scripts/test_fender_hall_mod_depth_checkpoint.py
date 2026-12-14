#!/usr/bin/env python3
"""Regression tests for the guarded Hall Mod Depth ledger update."""

from __future__ import annotations

import copy
import unittest

import record_fender_hall_mod_depth_checkpoint as checkpoint


class HallModDepthCheckpointTests(unittest.TestCase):
    def fixture(self) -> dict:
        return {
            "updated": "2026-12-15",
            "current_checkpoint": {"name": "active Stadium checkpoint", "cursor": 66},
            "latest_audit": {"name": "active Stadium audit"},
            "continuation_cursor": {"next_device": "Line 6 Helix Stadium XL"},
            "previous_checkpoint_commit": "previous-sha",
            "previous_checkpoint": {"name": "earlier checkpoint"},
            "completed_checkpoints": [{"name": "older", "date": "2026-12-01"}],
            "active_goal_checkpoints": [{"name": "older", "date": "2026-12-01"}],
            "next_research": [{"name": "independent queue", "cursor": 19}],
            "capability_audit_cursor": {"queue": "preserve exactly"},
        }

    def test_append_preserves_all_cursors_and_queues(self) -> None:
        original = self.fixture()
        protected = {
            key: copy.deepcopy(original.get(key))
            for key in checkpoint.PROTECTED_KEYS
        }
        result = checkpoint.updated_state(original, "a" * 40)

        self.assertEqual(len(result["completed_checkpoints"]), 2)
        self.assertEqual(len(result["active_goal_checkpoints"]), 2)
        self.assertEqual(result["updated"], checkpoint.CHECKPOINT["date"])
        for key, value in protected.items():
            self.assertEqual(result.get(key), value)
        self.assertEqual(result["capability_audit_cursor"], original["capability_audit_cursor"])
        self.assertEqual(result["completed_checkpoints"][-1]["implementation_commit"], "a" * 40)

    def test_same_checkpoint_update_is_idempotent(self) -> None:
        first = checkpoint.updated_state(self.fixture(), "a" * 40)
        second = checkpoint.updated_state(first, "a" * 40)
        self.assertEqual(second, first)

    def test_missing_record_lists_are_rejected(self) -> None:
        state = self.fixture()
        del state["active_goal_checkpoints"]
        with self.assertRaisesRegex(ValueError, "active_goal_checkpoints"):
            checkpoint.updated_state(state, "a" * 40)

    def test_short_implementation_sha_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "full Git SHA"):
            checkpoint.updated_state(self.fixture(), "short")


if __name__ == "__main__":
    unittest.main()
