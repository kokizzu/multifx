#!/usr/bin/env python3
"""Regression tests for the Stadium source-audit ledger updater."""

from __future__ import annotations

import copy
import unittest

from record_stadium_source_audit_checkpoint import (
    NAME,
    NEXT_FEATURE,
    PREVIOUS_NAME,
    build_updated_state,
)


class StadiumSourceAuditCheckpointTests(unittest.TestCase):
    def base_state(self) -> dict[str, object]:
        return {
            "updated": "2026-12-13",
            "current_checkpoint": {
                "name": PREVIOUS_NAME,
                "date": "2026-12-13",
                "category": "global performance control",
                "status": "previous published checkpoint",
            },
            "previous_checkpoint_commit": "old-docs-commit",
            "completed_checkpoints": [{"name": "older completed"}],
            "active_goal_checkpoints": [{"name": "older active"}],
            "next_research": [{"id": i} for i in range(19)],
            "continuation_cursor": {
                "task": "Flagship effects implementation and capability audit",
                "next_device": "Line 6 Helix Stadium XL",
                "next_feature": "old feature",
                "qualification": "old qualification",
            },
            "capability_audit_cursor": {"model": "independent cursor"},
        }

    def test_adds_source_audit_and_preserves_independent_queues(self) -> None:
        state = self.base_state()
        original = copy.deepcopy(state)
        updated = build_updated_state(state, "published-docs-commit")

        self.assertEqual(state, original)
        self.assertEqual(updated["current_checkpoint"]["name"], NAME)
        self.assertEqual(updated["previous_checkpoint"]["name"], PREVIOUS_NAME)
        self.assertEqual(updated["previous_checkpoint_commit"], "published-docs-commit")
        self.assertEqual(len(updated["completed_checkpoints"]), 2)
        self.assertEqual(len(updated["active_goal_checkpoints"]), 2)
        self.assertEqual(updated["latest_audit"]["name"], NAME)
        self.assertEqual(len(updated["next_research"]), 19)
        self.assertEqual(updated["capability_audit_cursor"], state["capability_audit_cursor"])
        self.assertEqual(updated["continuation_cursor"]["next_feature"], NEXT_FEATURE)

    def test_rejects_stale_current_checkpoint(self) -> None:
        state = self.base_state()
        state["current_checkpoint"]["name"] = "other checkpoint"
        with self.assertRaisesRegex(ValueError, "current checkpoint changed"):
            build_updated_state(state, "published-docs-commit")

    def test_rejects_changed_independent_queue(self) -> None:
        state = self.base_state()
        state["next_research"].pop()
        with self.assertRaisesRegex(ValueError, "19-item research queue changed"):
            build_updated_state(state, "published-docs-commit")

    def test_rejects_duplicate_checkpoint(self) -> None:
        state = self.base_state()
        state["completed_checkpoints"].append({"name": NAME})
        with self.assertRaisesRegex(ValueError, "already exists"):
            build_updated_state(state, "published-docs-commit")


if __name__ == "__main__":
    unittest.main()
