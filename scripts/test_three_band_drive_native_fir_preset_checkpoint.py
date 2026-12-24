#!/usr/bin/env python3
"""Test the native ThreeBandDrive FIR preset research-ledger update."""

from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
import unittest


SCRIPT = Path(__file__).with_name(
    "record_three_band_drive_native_fir_preset_checkpoint.py"
)
SPEC = importlib.util.spec_from_file_location("fir_preset_checkpoint", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("could not load native FIR preset checkpoint helper")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def fixture_state() -> dict[str, object]:
    previous = {
        "name": MODULE.PREVIOUS_NAME,
        "date": "2026-12-24",
        "category": "previous custom FIR checkpoint",
        "status": "previous status",
    }
    roadmap = {
        "name": MODULE.ROADMAP_NAME,
        "remaining": [MODULE.ROADMAP_REMAINING_PREVIOUS, "unrelated item"],
        "verification": {},
        "status": "Existing roadmap status.",
    }
    return {
        "updated": "2026-12-24",
        "completed_checkpoints": [roadmap, previous],
        "active_goal_checkpoints": [previous],
        "current_checkpoint": previous,
        "latest_audit": previous,
        "previous_checkpoint": {"name": "older item"},
        "previous_checkpoint_commit": "old-commit",
        "next_research": [{"id": index} for index in range(19)],
        "continuation_cursor": {"task": "main task", "next_feature": "old next"},
        "capability_audit_cursor": {"task": "independent queue", "next_device": "keep"},
    }


class NativeFirPresetCheckpointTests(unittest.TestCase):
    def test_records_checkpoint_and_preserves_independent_cursors(self) -> None:
        source = fixture_state()
        original_queue = copy.deepcopy(source["next_research"])
        original_capability = copy.deepcopy(source["capability_audit_cursor"])
        updated = MODULE.build_updated_state(source)

        self.assertEqual(updated["completed_checkpoints"][0], MODULE.RECORD)
        self.assertEqual(updated["active_goal_checkpoints"][0], MODULE.RECORD)
        self.assertEqual(updated["latest_audit"], MODULE.RECORD)
        self.assertEqual(updated["current_checkpoint"]["name"], MODULE.NAME)
        self.assertEqual(updated["previous_checkpoint"]["name"], MODULE.PREVIOUS_NAME)
        self.assertEqual(
            updated["previous_checkpoint_commit"], MODULE.IMPLEMENTATION_COMMIT
        )
        self.assertEqual(updated["next_research"], original_queue)
        self.assertEqual(updated["capability_audit_cursor"], original_capability)
        self.assertIn("Windows/Linux WAV-to-preset", updated["continuation_cursor"]["next_feature"])
        self.assertIn(
            MODULE.ROADMAP_REMAINING_CURRENT,
            updated["completed_checkpoints"][1]["remaining"],
        )
        MODULE.verify_state(updated)

    def test_is_idempotent_after_application(self) -> None:
        updated = MODULE.build_updated_state(fixture_state())
        self.assertEqual(MODULE.build_updated_state(updated), updated)

    def test_rejects_queue_drift(self) -> None:
        source = fixture_state()
        source["next_research"].pop()
        with self.assertRaisesRegex(ValueError, "19-item research queue"):
            MODULE.build_updated_state(source)

    def test_rejects_a_changed_checkpoint_cursor(self) -> None:
        source = fixture_state()
        source["latest_audit"] = {"name": "another task"}
        with self.assertRaisesRegex(ValueError, "current checkpoint changed"):
            MODULE.build_updated_state(source)


if __name__ == "__main__":
    unittest.main()
