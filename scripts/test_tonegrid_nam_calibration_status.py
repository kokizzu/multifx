#!/usr/bin/env python3
"""Tests for the guarded NAM calibration status checkpoint ledger writer."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_nam_calibration_status import (
    CURRENT_CHECKPOINT,
    NAME,
    build_updated_state,
    checkpoint,
    implementation_commit_for_state,
    validate_state,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-19"}
    return {
        "updated": "2026-12-19",
        "completed_checkpoints": [copy.deepcopy(current)],
        "active_goal_checkpoints": [],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint_commit": "39bb5fc6907b1f3f40512536245b3be86ab57462",
        "continuation_cursor": {"next_feature": "independent"},
        "capability_audit_cursor": {"next_feature": "independent"},
        "next_research": [{"id": f"R{i:02}"} for i in range(19)],
    }


class ToneGridNamCalibrationStatusLedgerTests(unittest.TestCase):
    def test_appends_without_advancing_independent_state(self) -> None:
        before = fixture_state()
        updated = build_updated_state(before, "a" * 40)
        self.assertEqual(updated["active_goal_checkpoints"], [checkpoint("a" * 40)])
        for key in (
            "current_checkpoint", "latest_audit", "continuation_cursor",
            "capability_audit_cursor", "next_research", "completed_checkpoints",
        ):
            self.assertEqual(updated[key], before[key], key)
        self.assertEqual(updated["updated"], "2026-12-20")

    def test_apply_is_idempotent_for_the_same_commit(self) -> None:
        once = build_updated_state(fixture_state(), "b" * 40)
        self.assertEqual(build_updated_state(once, "b" * 40), once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in once["active_goal_checkpoints"]), 1
        )

    def test_conflicting_or_duplicate_record_fails_closed(self) -> None:
        before = build_updated_state(fixture_state(), "c" * 40)
        with self.assertRaisesRegex(ValueError, "different checkpoint"):
            build_updated_state(before, "d" * 40)
        duplicate = copy.deepcopy(before)
        duplicate["active_goal_checkpoints"].append(copy.deepcopy(before["active_goal_checkpoints"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            implementation_commit_for_state(duplicate, "e" * 40)

    def test_uses_recorded_implementation_commit(self) -> None:
        before = build_updated_state(fixture_state(), "f" * 40)
        self.assertEqual(implementation_commit_for_state(before, "1" * 40), "f" * 40)

    def test_changed_queue_and_stale_checkpoint_fail_closed(self) -> None:
        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaisesRegex(ValueError, "19-item"):
            validate_state(changed_queue)
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "different checkpoint"
        with self.assertRaisesRegex(ValueError, "current_checkpoint changed"):
            validate_state(stale)

    def test_rejects_invalid_commit_ids(self) -> None:
        with self.assertRaisesRegex(ValueError, "full lowercase SHA-1"):
            checkpoint("not-a-commit")


if __name__ == "__main__":
    unittest.main()
