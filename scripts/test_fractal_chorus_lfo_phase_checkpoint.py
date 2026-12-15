#!/usr/bin/env python3
"""Regression checks for the Chorus LFO Phase research-state recorder."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parent))
import record_fractal_chorus_lfo_phase_checkpoint as checkpoint


class ChorusLfoPhaseCheckpointTests(unittest.TestCase):
    def test_actual_state_matches_published_feature_checkpoint(self) -> None:
        state = json.loads(checkpoint.STATE_PATH.read_text(encoding="utf-8"))
        head = checkpoint.git("rev-parse", "HEAD")
        self.assertEqual(state["current_checkpoint"]["name"], checkpoint.CHECKPOINT_NAME)
        self.assertEqual(state["previous_checkpoint_commit"], head)
        self.assertEqual(state["latest_audit"]["implementation_commit"], head)
        self.assertEqual(checkpoint.updated_state(state, head), state)

    def make_state(self) -> dict:
        previous = {
            "name": checkpoint.EXPECTED_CURRENT,
            "date": "2026-12-15",
            "status": "Published prior checkpoint.",
        }
        earlier = {"name": "Earlier published checkpoint", "date": "2026-12-14"}
        return {
            "updated": "2026-12-15",
            "current_checkpoint": copy.deepcopy(previous),
            "previous_checkpoint": copy.deepcopy(earlier),
            "previous_checkpoint_commit": "1" * 40,
            "latest_audit": copy.deepcopy(previous),
            "completed_checkpoints": [copy.deepcopy(earlier), copy.deepcopy(previous)],
            "active_goal_checkpoints": [copy.deepcopy(earlier), copy.deepcopy(previous)],
            "next_research": [{"id": index} for index in range(19)],
            "continuation_cursor": {
                "task": "Flagship effects implementation and capability audit",
                "next_device": "Line 6 Helix Stadium XL",
                "next_feature": "Preserve this cursor",
            },
            "capability_audit_cursor": {
                "task": "Fractal FM9 manual follow-up",
                "next_device": "Fractal FM9 Mark II Turbo",
            },
        }

    def test_update_preserves_independent_queues_and_cursors(self) -> None:
        original = self.make_state()
        updated = checkpoint.updated_state(original, "2" * 40)
        self.assertEqual(updated["continuation_cursor"], original["continuation_cursor"])
        self.assertEqual(updated["capability_audit_cursor"], original["capability_audit_cursor"])
        self.assertEqual(updated["next_research"], original["next_research"])
        self.assertEqual(len(updated["completed_checkpoints"]), 3)
        self.assertEqual(len(updated["active_goal_checkpoints"]), 3)
        self.assertEqual(updated["previous_checkpoint"], original["current_checkpoint"])
        self.assertEqual(updated["previous_checkpoint_commit"], "2" * 40)
        self.assertEqual(updated["current_checkpoint"]["name"], checkpoint.CHECKPOINT_NAME)
        self.assertEqual(updated["latest_audit"]["implementation_commit"], "2" * 40)

    def test_update_is_idempotent(self) -> None:
        first = checkpoint.updated_state(self.make_state(), "2" * 40)
        self.assertEqual(checkpoint.updated_state(first, "2" * 40), first)

    def test_unexpected_current_checkpoint_fails_closed(self) -> None:
        state = self.make_state()
        state["current_checkpoint"]["name"] = "unexpected concurrent update"
        with self.assertRaisesRegex(ValueError, "state changed"):
            checkpoint.updated_state(state, "2" * 40)


if __name__ == "__main__":
    unittest.main(verbosity=2)
