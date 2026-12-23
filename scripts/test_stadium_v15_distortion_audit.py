#!/usr/bin/env python3
"""Regression tests for the Stadium v1.5 research-state audit updater."""

from __future__ import annotations

import copy
import unittest

from record_stadium_v15_distortion_audit import (
    NAME,
    NEXT_FEATURE,
    PREVIOUS_NAME,
    build_updated_state,
    checkpoint,
)


def sample_state() -> dict[str, object]:
    return {
        "updated": "2026-12-19",
        "previous_checkpoint_commit": "old-sha",
        "current_checkpoint": {"name": PREVIOUS_NAME, "date": "2026-12-19"},
        "latest_audit": {"name": PREVIOUS_NAME},
        "completed_checkpoints": [{"name": "older-complete"}],
        "active_goal_checkpoints": [{"name": "older-active"}],
        "next_research": [{"id": index} for index in range(19)],
        "continuation_cursor": {
            "task": "Flagship effects",
            "next_device": "Line 6 Helix Stadium XL",
            "other": "preserve",
        },
        "other_cursor": {"next": "do not change"},
    }


class StadiumV15AuditTests(unittest.TestCase):
    def test_updates_audit_and_preserves_unrelated_queues(self) -> None:
        original = sample_state()
        state = copy.deepcopy(original)
        updated = build_updated_state(state, "doc-sha")
        expected = checkpoint("doc-sha")

        self.assertEqual(updated["current_checkpoint"]["name"], NAME)
        self.assertEqual(updated["previous_checkpoint"], original["current_checkpoint"])
        self.assertEqual(updated["latest_audit"], expected)
        self.assertEqual(updated["completed_checkpoints"][0], expected)
        self.assertEqual(updated["active_goal_checkpoints"][0], expected)
        self.assertEqual(updated["completed_checkpoints"][1:], original["completed_checkpoints"])
        self.assertEqual(updated["active_goal_checkpoints"][1:], original["active_goal_checkpoints"])
        self.assertEqual(updated["next_research"], original["next_research"])
        self.assertEqual(updated["other_cursor"], original["other_cursor"])
        self.assertEqual(updated["continuation_cursor"]["other"], "preserve")
        self.assertEqual(updated["continuation_cursor"]["next_feature"], NEXT_FEATURE)
        self.assertEqual(state, original)

    def test_rejects_moved_checkpoint(self) -> None:
        state = sample_state()
        state["current_checkpoint"] = {"name": "some newer checkpoint"}
        with self.assertRaisesRegex(ValueError, "current checkpoint changed"):
            build_updated_state(state, "doc-sha")

    def test_rejects_duplicate_record(self) -> None:
        state = sample_state()
        state["completed_checkpoints"].append({"name": NAME})
        with self.assertRaisesRegex(ValueError, "already exists"):
            build_updated_state(state, "doc-sha")

    def test_rejects_changed_independent_queue(self) -> None:
        state = sample_state()
        state["next_research"].pop()
        with self.assertRaisesRegex(ValueError, "19-item research queue changed"):
            build_updated_state(state, "doc-sha")


if __name__ == "__main__":
    unittest.main()
