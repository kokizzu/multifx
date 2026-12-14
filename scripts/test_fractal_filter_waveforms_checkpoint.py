#!/usr/bin/env python3
"""Regression checks for the EQF-17 research-state update."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parent))
import record_fractal_filter_waveforms_checkpoint as checkpoint


class FractalFilterWaveformCheckpointTests(unittest.TestCase):
    def test_actual_worktree_matches_guarded_update(self) -> None:
        baseline_text = checkpoint.git(
            "show", f"{checkpoint.BASE_COMMIT}:research-state.json"
        )
        baseline = json.loads(baseline_text)
        expected = checkpoint.updated_state(baseline, checkpoint.BASE_COMMIT)
        current = json.loads(checkpoint.STATE_PATH.read_text(encoding="utf-8"))
        self.assertEqual(current, expected)

    def make_fixture(self) -> dict:
        previous = {
            "name": checkpoint.EXPECTED_CURRENT,
            "date": "2026-12-15",
            "status": (
                "Implementation/docs commit "
                "9a1540d5f8267791bc76d9a69d5f06542e4ebdfe is published."
            ),
        }
        older = {"name": "older audit", "date": "2026-12-14"}
        return {
            "updated": "2026-12-15",
            "current_checkpoint": copy.deepcopy(previous),
            "latest_audit": copy.deepcopy(previous),
            "previous_checkpoint": copy.deepcopy(older),
            "previous_checkpoint_commit": "8" * 40,
            "completed_checkpoints": [copy.deepcopy(older), copy.deepcopy(previous)],
            "active_goal_checkpoints": [copy.deepcopy(older), copy.deepcopy(previous)],
            "next_research": [{"name": f"queue item {index}"} for index in range(19)],
            "capability_audit_cursor": {"task": "manual-only capability work"},
            "continuation_cursor": {
                "task": "Flagship effects implementation and capability audit",
                "next_device": "Old device",
                "next_feature": "Old feature",
                "qualification": "Old qualification",
                "other_cursor_field": "preserve me",
            },
            "workflow": {"owner": "kokizzu"},
            "constraints": ["keep old constraint"],
        }

    def test_update_preserves_independent_queue_and_capability_cursor(self) -> None:
        original = self.make_fixture()
        updated = checkpoint.updated_state(original, checkpoint.BASE_COMMIT)

        self.assertEqual(original["current_checkpoint"]["name"], checkpoint.EXPECTED_CURRENT)
        self.assertEqual(updated["next_research"], original["next_research"])
        self.assertEqual(len(updated["next_research"]), 19)
        self.assertEqual(
            updated["capability_audit_cursor"],
            original["capability_audit_cursor"],
        )
        self.assertEqual(updated["workflow"], original["workflow"])
        self.assertEqual(updated["constraints"], original["constraints"])
        self.assertEqual(
            updated["completed_checkpoints"][:-1],
            original["completed_checkpoints"],
        )
        self.assertEqual(
            updated["active_goal_checkpoints"][:-1],
            original["active_goal_checkpoints"],
        )
        self.assertEqual(
            updated["previous_checkpoint"], original["latest_audit"]
        )
        self.assertEqual(
            updated["previous_checkpoint_commit"],
            "9a1540d5f8267791bc76d9a69d5f06542e4ebdfe",
        )
        self.assertEqual(
            updated["current_checkpoint"]["name"], checkpoint.CHECKPOINT_NAME
        )
        self.assertEqual(
            updated["continuation_cursor"]["next_feature"],
            checkpoint.NEXT_FEATURE,
        )
        for key, value in original["continuation_cursor"].items():
            if key not in {"next_device", "next_feature", "qualification"}:
                self.assertEqual(updated["continuation_cursor"][key], value)

    def test_update_is_idempotent(self) -> None:
        updated = checkpoint.updated_state(
            self.make_fixture(), checkpoint.BASE_COMMIT
        )
        repeated = checkpoint.updated_state(updated, checkpoint.BASE_COMMIT)
        self.assertEqual(repeated, updated)

    def test_rejects_changed_general_queue(self) -> None:
        changed = self.make_fixture()
        changed["next_research"].pop()
        with self.assertRaisesRegex(ValueError, "19-item research queue"):
            checkpoint.updated_state(changed, checkpoint.BASE_COMMIT)

    def test_rejects_unexpected_current_checkpoint(self) -> None:
        changed = self.make_fixture()
        changed["current_checkpoint"]["name"] = "unexpected concurrent checkpoint"
        with self.assertRaisesRegex(ValueError, "state changed"):
            checkpoint.updated_state(changed, checkpoint.BASE_COMMIT)


if __name__ == "__main__":
    unittest.main(verbosity=2)
