#!/usr/bin/env python3
"""Regression tests for the ToneGrid output-ceiling research update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_output_ceiling_decision import AUDIT_NAME, NOTE, update_state, verify_state


def record(name: str) -> dict[str, object]:
    return {"name": name, "status": "Original facts and qualifications."}


class OutputCeilingDecisionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.state = {
            "completed_checkpoints": [record(AUDIT_NAME), record("older")],
            "active_goal_checkpoints": [record(AUDIT_NAME), record("other")],
            "next_research": [{"id": index} for index in range(19)],
            "latest_audit": {"name": "unrelated latest audit"},
            "current_checkpoint": {"name": "unrelated current checkpoint"},
        }

    def test_updates_both_ledgers_and_preserves_other_state(self) -> None:
        original = copy.deepcopy(self.state)
        updated = update_state(self.state)
        verify_state(updated)
        self.assertEqual(updated["next_research"], original["next_research"])
        self.assertEqual(updated["latest_audit"], original["latest_audit"])
        self.assertEqual(updated["current_checkpoint"], original["current_checkpoint"])
        self.assertEqual(updated["completed_checkpoints"][1], original["completed_checkpoints"][1])
        self.assertEqual(updated["active_goal_checkpoints"][1], original["active_goal_checkpoints"][1])
        self.assertEqual(updated["completed_checkpoints"][0]["output_ceiling_decision"], NOTE)
        self.assertEqual(updated["active_goal_checkpoints"][0]["output_ceiling_decision"], NOTE)

    def test_update_is_idempotent(self) -> None:
        once = update_state(self.state)
        self.assertEqual(update_state(once), once)

    def test_missing_research_queue_record_fails_closed(self) -> None:
        del self.state["completed_checkpoints"][0]
        with self.assertRaises(ValueError):
            update_state(self.state)


if __name__ == "__main__":
    unittest.main()
