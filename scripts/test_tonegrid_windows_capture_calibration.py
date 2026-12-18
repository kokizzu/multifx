#!/usr/bin/env python3
"""Regression tests for the guarded Windows capture-calibration ledger."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_nam_interface_calibration_checkpoint import (
    NAME as NAM_CALIBRATION_NAME,
    checkpoint as nam_calibration_checkpoint,
)
from record_tonegrid_windows_capture_calibration import (
    CURRENT_CHECKPOINT,
    NAME,
    build_updated_state,
    checkpoint,
    implementation_commit_for_state,
    validate_state,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-16"}
    prior = nam_calibration_checkpoint("f" * 40)
    prior["remaining"][0] = "no live host selects a matching profile yet"
    return {
        "updated": "2026-12-18",
        "completed_checkpoints": [copy.deepcopy(current), prior],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_feature": "independent"},
        "capability_audit_cursor": {"next_feature": "independent"},
        "next_research": [{"id": f"R{i:02}"} for i in range(19)],
    }


class ToneGridWindowsCaptureCalibrationTests(unittest.TestCase):
    def test_appends_record_without_advancing_other_state(self) -> None:
        before = fixture_state()
        updated = build_updated_state(before, "a" * 40)
        self.assertEqual(updated["completed_checkpoints"][0], checkpoint("a" * 40))
        self.assertEqual(len(updated["completed_checkpoints"]), 3)
        prior = next(
            item for item in updated["completed_checkpoints"]
            if item.get("name") == NAM_CALIBRATION_NAME
        )
        self.assertNotIn("no live host selects", prior["remaining"][0])
        self.assertIn("Windows capture-profile binding", prior["status"])
        for key in (
            "current_checkpoint", "latest_audit", "continuation_cursor",
            "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(updated[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state(), "b" * 40)
        self.assertEqual(build_updated_state(once, "b" * 40), once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in once["completed_checkpoints"]), 1
        )

    def test_later_ledger_head_uses_recorded_implementation(self) -> None:
        state = build_updated_state(fixture_state(), "c" * 40)
        self.assertEqual(implementation_commit_for_state(state, "d" * 40), "c" * 40)

    def test_invalid_queue_or_checkpoint_fails_closed(self) -> None:
        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaisesRegex(ValueError, "19-item"):
            validate_state(changed_queue)
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "different checkpoint"
        with self.assertRaisesRegex(ValueError, "current_checkpoint changed"):
            validate_state(stale)

    def test_invalid_commit_id_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "full lowercase SHA-1"):
            checkpoint("not-a-commit")


if __name__ == "__main__":
    unittest.main()
