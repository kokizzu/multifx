#!/usr/bin/env python3
"""Guard exact-hash NAM provenance backfill research-state updates."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_nam_cli_provenance_checkpoint import (
    CURRENT_CHECKPOINT,
    PREVIOUS_CHECKPOINT_COMMIT,
    ROADMAP_NAME,
    TONEGRID_MAIN,
    TONEGRID_TREE,
)
from record_tonegrid_nam_provenance_backfill_checkpoint import (
    DATE,
    NAME,
    WINDOWS_CLI_NAME,
    WINDOWS_UNRUN_ITEM,
    build_updated_state,
    checkpoint,
)


COMMIT = "0f7b2d3e56b56484d95de49ef9e680b0622cfade"


def fixture_state() -> dict[str, object]:
    current = {"name": CURRENT_CHECKPOINT, "retained": "cursor state"}
    windows_cli = {
        "name": WINDOWS_CLI_NAME,
        "verification": {"windows_cli_integration": "not executed"},
        "remaining": [WINDOWS_UNRUN_ITEM, "keep the physical Windows check open"],
        "status": "the old Wine result was unavailable",
    }
    roadmap = {
        "name": ROADMAP_NAME,
        "source_inventory": {"revision": TONEGRID_MAIN, "tree": TONEGRID_TREE},
    }
    return {
        "updated": "2026-12-19",
        "previous_checkpoint_commit": PREVIOUS_CHECKPOINT_COMMIT,
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(current)],
        "active_goal_checkpoints": [copy.deepcopy(windows_cli), copy.deepcopy(current)],
        "continuation_cursor": {"next_device": "XR1"},
        "capability_audit_cursor": {"queue": "display audit"},
        "next_research": [{"index": index} for index in range(19)],
    }


class NamProvenanceBackfillCheckpointTests(unittest.TestCase):
    def test_adds_checkpoint_and_updates_prior_wine_evidence(self) -> None:
        before = fixture_state()
        after = build_updated_state(before, COMMIT)
        expected = checkpoint(COMMIT)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            self.assertEqual(after[key][0], expected)
            self.assertEqual(sum(item.get("name") == NAME for item in after[key]), 1)
        prior = next(
            item for item in after["active_goal_checkpoints"]
            if item.get("name") == WINDOWS_CLI_NAME
        )
        self.assertIn("passes", prior["verification"]["windows_cli_integration"])
        self.assertNotIn(WINDOWS_UNRUN_ITEM, prior["remaining"])
        self.assertIn("physical Windows playback", prior["status"])
        self.assertEqual(after["updated"], DATE)
        self.assertEqual(len(after["completed_checkpoints"]), 3)
        self.assertEqual(len(after["active_goal_checkpoints"]), 3)

    def test_preserves_sources_cursors_and_unrelated_records(self) -> None:
        before = fixture_state()
        after = build_updated_state(before, COMMIT)
        for key in (
            "previous_checkpoint_commit", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(after["completed_checkpoints"][1], before["completed_checkpoints"][0])
        self.assertEqual(after["completed_checkpoints"][2], before["completed_checkpoints"][1])
        self.assertEqual(after["active_goal_checkpoints"][1]["name"], WINDOWS_CLI_NAME)
        self.assertEqual(after["active_goal_checkpoints"][2], before["active_goal_checkpoints"][1])

    def test_is_idempotent_and_rejects_conflicting_duplicate(self) -> None:
        once = build_updated_state(fixture_state(), COMMIT)
        self.assertEqual(build_updated_state(once, COMMIT), once)
        changed = copy.deepcopy(once)
        changed["completed_checkpoints"][0]["status"] = "conflicting"
        with self.assertRaises(ValueError):
            build_updated_state(changed, COMMIT)

    def test_checkpoint_preserves_pin_atomicity_and_audio_boundary(self) -> None:
        record = checkpoint(COMMIT)
        self.assertEqual(record["source_revision"]["commit"], TONEGRID_MAIN)
        self.assertIn("0% callback DSP", record["project_controls"]["audio_boundary"])
        self.assertIn("atomic", record["project_controls"]["atomicity"])
        self.assertIn("AGPL-3.0-only", record["qualification"])
        self.assertEqual(record["implementation_commit"], COMMIT)

    def test_invalid_commit_and_changed_source_fail_closed(self) -> None:
        with self.assertRaises(ValueError):
            checkpoint("not-a-commit")
        changed = fixture_state()
        changed["completed_checkpoints"][0]["source_inventory"]["tree"] = "different"
        with self.assertRaises(ValueError):
            build_updated_state(changed, COMMIT)


if __name__ == "__main__":
    unittest.main()
