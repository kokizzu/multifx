#!/usr/bin/env python3
"""Regression tests for the guarded browser FIR authoring ledger update."""

from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
import unittest


SCRIPT = Path(__file__).with_name(
    "record_three_band_drive_browser_fir_authoring_checkpoint.py"
)
SPEC = importlib.util.spec_from_file_location("browser_fir_authoring_checkpoint", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("could not load browser FIR authoring checkpoint helper")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
COMMIT = "a" * 40


def fixture_state() -> dict[str, object]:
    previous = {
        "name": MODULE.PREVIOUS_NAME,
        "date": "2026-12-24",
        "category": "previous browser FIR preset checkpoint",
        "status": "published schema-v11 preset/share support",
    }
    roadmap = {
        "name": MODULE.ROADMAP_NAME,
        "remaining": [MODULE.ROADMAP_REMAINING_BEFORE, "unrelated roadmap item"],
    }
    return {
        "updated": "2026-12-24",
        "completed_checkpoints": [roadmap, previous],
        "active_goal_checkpoints": [previous],
        "current_checkpoint": previous,
        "latest_audit": {
            "name": MODULE.PREVIOUS_NAME,
            "implementation_commit": MODULE.PREVIOUS_COMMIT,
        },
        "previous_checkpoint": {"name": "older item"},
        "previous_checkpoint_commit": "older-commit",
        "next_research": [{"id": index} for index in range(19)],
        "continuation_cursor": {"next_feature": "old next"},
        "capability_audit_cursor": {"next_device": "preserve independent cursor"},
    }


class BrowserFirAuthoringCheckpointTests(unittest.TestCase):
    def test_records_checkpoint_and_preserves_independent_queues(self) -> None:
        source = fixture_state()
        original_queue = copy.deepcopy(source["next_research"])
        original_capability = copy.deepcopy(source["capability_audit_cursor"])
        updated = MODULE.build_updated_state(source, COMMIT)

        self.assertEqual(updated["completed_checkpoints"][0],
                         MODULE.checkpoint_record(COMMIT))
        self.assertEqual(updated["active_goal_checkpoints"][0],
                         MODULE.checkpoint_record(COMMIT))
        self.assertEqual(updated["latest_audit"]["implementation_commit"], COMMIT)
        self.assertEqual(updated["current_checkpoint"]["name"], MODULE.NAME)
        self.assertEqual(updated["previous_checkpoint"]["name"], MODULE.PREVIOUS_NAME)
        self.assertEqual(updated["previous_checkpoint_commit"], MODULE.PREVIOUS_COMMIT)
        self.assertEqual(updated["next_research"], original_queue)
        self.assertEqual(updated["capability_audit_cursor"], original_capability)
        self.assertIn(MODULE.ROADMAP_REMAINING_AFTER,
                      updated["completed_checkpoints"][1]["remaining"])
        self.assertEqual(source["current_checkpoint"]["name"], MODULE.PREVIOUS_NAME)
        MODULE.verify_state(updated, COMMIT)

    def test_is_idempotent(self) -> None:
        updated = MODULE.build_updated_state(fixture_state(), COMMIT)
        self.assertEqual(MODULE.build_updated_state(updated, COMMIT), updated)

    def test_rejects_queue_drift(self) -> None:
        source = fixture_state()
        source["next_research"].pop()
        with self.assertRaisesRegex(ValueError, "19-item research queue"):
            MODULE.build_updated_state(source, COMMIT)

    def test_rejects_changed_checkpoint_cursor(self) -> None:
        source = fixture_state()
        source["latest_audit"] = {"name": "another task"}
        with self.assertRaisesRegex(ValueError, "current checkpoint changed"):
            MODULE.build_updated_state(source, COMMIT)

    def test_rejects_changed_roadmap(self) -> None:
        source = fixture_state()
        source["completed_checkpoints"][0]["remaining"] = ["different item"]
        with self.assertRaisesRegex(ValueError, "pre-authoring roadmap item"):
            MODULE.build_updated_state(source, COMMIT)

    def test_rejects_duplicate_checkpoint_away_from_head(self) -> None:
        source = fixture_state()
        source["active_goal_checkpoints"].append({"name": MODULE.NAME})
        with self.assertRaisesRegex(ValueError, "already exists away from ledger head"):
            MODULE.build_updated_state(source, COMMIT)


if __name__ == "__main__":
    unittest.main()
