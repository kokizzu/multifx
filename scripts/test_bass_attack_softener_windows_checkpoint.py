#!/usr/bin/env python3
"""Guard tests for the Bass Attack Softener Windows ledger checkpoint."""

from __future__ import annotations

import copy
import unittest

from record_bass_attack_softener_windows_checkpoint import (
    ACTIVE_RECORD,
    CURRENT,
    NAME,
    RECORD,
    updated_state,
)


def fixture_state() -> dict:
    previous = {
        "name": "Zoom B1on Defret role neighbor — Bass Attack Softener offline CLI",
        "date": "2026-12-25",
        "implementation_commit": "10d90fa607f7b7159bcdcccadbe7796a488798f9",
    }
    return {
        "repository": "https://github.com/kokizzu/multifx",
        "primary_branch": "main",
        "updated": "2026-12-25",
        "completed_checkpoints": [{"name": "older"}],
        "active_goal_checkpoints": [{"name": "older active"}],
        "current_checkpoint": copy.deepcopy(previous),
        "latest_audit": copy.deepcopy(previous),
        "previous_checkpoint": {"name": "older previous"},
        "previous_checkpoint_commit": "older-commit",
        "continuation_cursor": {"next_feature": "prior task", "other": "preserve"},
        "capability_audit_cursor": {"next_device": "preserve"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class BassAttackSoftenerWindowsCheckpointTests(unittest.TestCase):
    def test_appends_checkpoint_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["active_goal_checkpoints"][0], ACTIVE_RECORD)
        self.assertEqual(after["current_checkpoint"], CURRENT)
        self.assertEqual(after["previous_checkpoint"], before["current_checkpoint"])
        self.assertEqual(
            after["previous_checkpoint_commit"],
            "10d90fa607f7b7159bcdcccadbe7796a488798f9",
        )
        self.assertEqual(after["next_research"], before["next_research"])
        self.assertEqual(after["capability_audit_cursor"], before["capability_audit_cursor"])
        self.assertEqual(after["continuation_cursor"]["other"], "preserve")
        self.assertIn("Bomber-like", after["continuation_cursor"]["next_feature"])
        self.assertEqual(len(after["completed_checkpoints"]), 2)
        self.assertEqual(len(after["active_goal_checkpoints"]), 2)

    def test_exact_replay_is_idempotent(self) -> None:
        once = updated_state(fixture_state())
        self.assertEqual(updated_state(once), once)
        self.assertEqual(sum(item.get("name") == NAME for item in once["completed_checkpoints"]), 1)

    def test_rejects_conflicting_record_and_changed_research_queue(self) -> None:
        conflict = updated_state(fixture_state())
        conflict["completed_checkpoints"][0]["status"] = "different"
        with self.assertRaises(ValueError):
            updated_state(conflict)
        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            updated_state(changed_queue)


if __name__ == "__main__":
    unittest.main()
