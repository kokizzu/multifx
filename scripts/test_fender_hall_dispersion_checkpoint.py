#!/usr/bin/env python3
"""Regression tests for the guarded Hall Dispersion research-state update."""

from __future__ import annotations

import copy
import unittest

import record_fender_hall_dispersion_checkpoint as checkpoint


class HallDispersionCheckpointTests(unittest.TestCase):
    def fixture(self) -> dict:
        return {
            "updated": "2026-12-15",
            "current_checkpoint": {
                "name": checkpoint.EXPECTED_CURRENT,
                "date": "2026-12-15",
                "status": "published previous checkpoint",
            },
            "previous_checkpoint_commit": "previous-sha",
            "completed_checkpoints": [{"name": "older", "date": "2026-12-01"}],
            "active_goal_checkpoints": [{"name": "older", "date": "2026-12-01"}],
            "next_research": [{"name": "independent queue", "cursor": 7}],
            "other_cursor": {"queue": "preserve exactly"},
        }

    def test_published_checkpoint_update_preserves_other_cursors(self) -> None:
        original = self.fixture()
        queued = copy.deepcopy(original["next_research"])
        cursor = copy.deepcopy(original["other_cursor"])
        result = checkpoint.updated_state(original, "implementation-sha")

        self.assertEqual(result["current_checkpoint"]["name"], checkpoint.NAME)
        self.assertEqual(result["previous_checkpoint"]["name"], checkpoint.EXPECTED_CURRENT)
        self.assertEqual(result["previous_checkpoint_commit"], "implementation-sha")
        self.assertEqual(result["next_research"], queued)
        self.assertEqual(result["other_cursor"], cursor)
        self.assertEqual(len(result["completed_checkpoints"]), 3)
        self.assertEqual(len(result["active_goal_checkpoints"]), 2)

    def test_reapplying_same_checkpoint_is_idempotent(self) -> None:
        first = checkpoint.updated_state(self.fixture(), "implementation-sha")
        second = checkpoint.updated_state(first, "different-sha")
        self.assertEqual(second, first)

    def test_unexpected_cursor_is_rejected(self) -> None:
        state = self.fixture()
        state["current_checkpoint"]["name"] = "unexpected active checkpoint"
        with self.assertRaisesRegex(ValueError, "current checkpoint changed"):
            checkpoint.updated_state(state, "implementation-sha")


if __name__ == "__main__":
    unittest.main()
