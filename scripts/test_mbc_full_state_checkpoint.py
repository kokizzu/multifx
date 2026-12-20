#!/usr/bin/env python3
"""Regression tests for the guarded full-MBC research-state recorder."""

from __future__ import annotations

import copy
import json
import unittest

from record_mbc_full_state_checkpoint import (
    DATE,
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    TONEGRID_MAIN,
    build_updated_text,
)


def fixture_state() -> dict:
    current = {"name": "independent current checkpoint", "date": "2026-12-19"}
    return {
        "updated": "2026-12-19",
        "completed_checkpoints": [
            {
                "name": "ToneGrid full-source feature adoption roadmap",
                "source_inventory": {"revision": TONEGRID_MAIN},
            },
            {"name": "previous source checkpoint", "detail": ["preserve", "history"]},
        ],
        "active_goal_checkpoints": [{"name": "MBC profile bank"}],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint_commit": "old-independent-commit",
        "continuation_cursor": {"next_feature": "independent queue"},
        "capability_audit_cursor": {"next_feature": "manual device audit"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class MbcFullStateCheckpointTests(unittest.TestCase):
    def test_adds_record_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        updated = json.loads(build_updated_text(json.dumps(before, indent=2) + "\n"))

        self.assertEqual(updated["updated"], DATE)
        self.assertEqual(updated["completed_checkpoints"][0], RECORD)
        self.assertEqual(RECORD["name"], NAME)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(updated["completed_checkpoints"][1:], before["completed_checkpoints"])
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "previous_checkpoint_commit", "continuation_cursor",
            "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(updated[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        first = build_updated_text(json.dumps(fixture_state(), indent=2) + "\n")
        self.assertEqual(build_updated_text(first), first)

    def test_rejects_duplicate_drift_and_changed_queue(self) -> None:
        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend(
            [copy.deepcopy(RECORD), copy.deepcopy(RECORD)]
        )
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(duplicate))

        drifted = fixture_state()
        drifted["completed_checkpoints"].append({**RECORD, "status": "changed"})
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(drifted))

        queue_changed = fixture_state()
        queue_changed["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(queue_changed))


if __name__ == "__main__":
    unittest.main()
