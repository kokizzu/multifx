"""Tests for the append-only browser NAM assignment research record."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_browser_nam_assignment_checkpoint import (
    RECORD,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": "independent current checkpoint", "value": 7}
    return {
        "updated": "2026-12-19",
        "completed_checkpoints": [copy.deepcopy(current)],
        "active_goal_checkpoints": [{"name": "independent active goal"}],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older checkpoint"},
        "continuation_cursor": {"next": "flagship"},
        "capability_audit_cursor": {"next": "capability"},
        "next_research": [{"id": f"R{index}"} for index in range(19)],
    }


class BrowserNamAssignmentLedgerTests(unittest.TestCase):
    def test_prepends_record_and_preserves_other_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(len(after["completed_checkpoints"]), 2)
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "previous_checkpoint", "continuation_cursor", "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(after["updated"], "2026-12-20")

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)

    def test_conflicting_or_duplicate_record_fails_closed(self) -> None:
        conflict = fixture_state()
        conflict["completed_checkpoints"].append({**RECORD, "status": "different"})
        with self.assertRaises(ValueError):
            build_updated_state(conflict)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend([RECORD, copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

    def test_malformed_cursor_or_queue_fails_closed(self) -> None:
        missing_cursor = fixture_state()
        missing_cursor["continuation_cursor"] = None
        with self.assertRaises(ValueError):
            build_updated_state(missing_cursor)

        missing_queue = fixture_state()
        missing_queue["next_research"] = None
        with self.assertRaises(ValueError):
            build_updated_state(missing_queue)


if __name__ == "__main__":
    unittest.main()
