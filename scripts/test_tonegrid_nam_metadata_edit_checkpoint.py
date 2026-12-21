#!/usr/bin/env python3
"""Guard the exact-hash NAM metadata-edit research ledger entry."""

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
from record_tonegrid_nam_metadata_edit_checkpoint import (
    DATE,
    NAME,
    build_updated_state,
    checkpoint,
)


COMMIT = "0123456789abcdef0123456789abcdef01234567"


def fixture_state() -> dict[str, object]:
    cursor = {"name": CURRENT_CHECKPOINT, "retained": True}
    roadmap = {
        "name": ROADMAP_NAME,
        "source_inventory": {"revision": TONEGRID_MAIN, "tree": TONEGRID_TREE},
    }
    return {
        "updated": "2026-12-20",
        "previous_checkpoint_commit": PREVIOUS_CHECKPOINT_COMMIT,
        "current_checkpoint": copy.deepcopy(cursor),
        "latest_audit": copy.deepcopy(cursor),
        "completed_checkpoints": [roadmap, copy.deepcopy(cursor)],
        "active_goal_checkpoints": [copy.deepcopy(cursor)],
        "continuation_cursor": {"next_device": "XR1"},
        "capability_audit_cursor": {"queue": "display audit"},
        "next_research": [{"index": index} for index in range(19)],
    }


class NamMetadataEditCheckpointTests(unittest.TestCase):
    def test_adds_one_record_to_each_research_list(self) -> None:
        before = fixture_state()
        after = build_updated_state(before, COMMIT)
        expected = checkpoint(COMMIT)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            self.assertEqual(after[key][0], expected)
            self.assertEqual(sum(item.get("name") == NAME for item in after[key]), 1)
        self.assertEqual(after["updated"], DATE)

    def test_preserves_cursors_queue_and_existing_records(self) -> None:
        before = fixture_state()
        after = build_updated_state(before, COMMIT)
        for key in (
            "previous_checkpoint_commit", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(after["completed_checkpoints"][1], before["completed_checkpoints"][0])
        self.assertEqual(after["completed_checkpoints"][2], before["completed_checkpoints"][1])
        self.assertEqual(after["active_goal_checkpoints"][1], before["active_goal_checkpoints"][0])

    def test_is_idempotent_and_rejects_conflicting_duplicate(self) -> None:
        once = build_updated_state(fixture_state(), COMMIT)
        self.assertEqual(build_updated_state(once, COMMIT), once)
        changed = copy.deepcopy(once)
        changed["completed_checkpoints"][0]["status"] = "conflicting"
        with self.assertRaises(ValueError):
            build_updated_state(changed, COMMIT)

    def test_source_pin_and_audio_boundaries_are_explicit(self) -> None:
        record = checkpoint(COMMIT)
        self.assertEqual(record["source_revision"]["commit"], TONEGRID_MAIN)
        self.assertEqual(record["source_revision"]["tree"], TONEGRID_TREE)
        self.assertIn("Embedded input/output dBu", record["project_controls"]["calibration_separation"])
        self.assertIn("0% callback DSP", record["project_controls"]["audio_boundary"])
        self.assertEqual(record["implementation_commit"], COMMIT)

    def test_invalid_commit_or_changed_source_fails_closed(self) -> None:
        with self.assertRaises(ValueError):
            checkpoint("not-a-commit")
        changed = fixture_state()
        changed["completed_checkpoints"][0]["source_inventory"]["tree"] = "other"
        with self.assertRaises(ValueError):
            build_updated_state(changed, COMMIT)


if __name__ == "__main__":
    unittest.main()
