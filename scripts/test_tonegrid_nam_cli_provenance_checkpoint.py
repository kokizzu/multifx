#!/usr/bin/env python3
"""Guard the Windows/Linux NAM provenance research-state checkpoint."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_nam_cli_provenance_checkpoint import (
    CURRENT_CHECKPOINT,
    NAME,
    PREVIOUS_CHECKPOINT_COMMIT,
    ROADMAP_NAME,
    TONEGRID_MAIN,
    TONEGRID_TREE,
    build_updated_state,
    checkpoint,
)


COMMIT = "bf2d5d8f037868fac82deaa1586d01129caab388"


def fixture_state() -> dict[str, object]:
    current = {"name": CURRENT_CHECKPOINT, "retained": "current data"}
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
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "continuation_cursor": {"next_device": "XR1"},
        "capability_audit_cursor": {"queue": "display audit"},
        "next_research": [{"index": index} for index in range(19)],
    }


class NamCliProvenanceCheckpointTests(unittest.TestCase):
    def test_adds_exact_record_without_changing_cursors_or_other_records(self) -> None:
        before = fixture_state()
        after = build_updated_state(before, COMMIT)
        expected = checkpoint(COMMIT)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            self.assertEqual(after[key][0], expected)
            self.assertEqual(sum(item.get("name") == NAME for item in after[key]), 1)
        for key in (
            "previous_checkpoint_commit", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(after["completed_checkpoints"]), 3)

    def test_update_is_idempotent_and_rejects_conflicting_duplicate(self) -> None:
        once = build_updated_state(fixture_state(), COMMIT)
        self.assertEqual(build_updated_state(once, COMMIT), once)
        changed = copy.deepcopy(once)
        changed["active_goal_checkpoints"][0]["status"] = "different"
        with self.assertRaises(ValueError):
            build_updated_state(changed, COMMIT)

    def test_changed_base_source_or_queue_fails_closed(self) -> None:
        mutations = (
            ("previous_checkpoint_commit", "different"),
            ("next_research", []),
            ("current_checkpoint", {"name": "different"}),
        )
        for key, value in mutations:
            changed = fixture_state()
            changed[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                build_updated_state(changed, COMMIT)
        changed_source = fixture_state()
        changed_source["completed_checkpoints"][0]["source_inventory"]["tree"] = "different"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source, COMMIT)

    def test_record_preserves_license_and_audio_qualifications(self) -> None:
        record = checkpoint(COMMIT)
        self.assertEqual(record["implementation_commit"], COMMIT)
        self.assertEqual(record["source_revision"]["commit"], TONEGRID_MAIN)
        self.assertIn("not independently", record["project_controls"]["user_declaration"])
        self.assertIn("0% audio-callback DSP", record["verification"]["audio_boundary"])
        self.assertIn("AGPL-3.0-only", record["qualification"])

    def test_invalid_commit_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            checkpoint("not-a-commit")


if __name__ == "__main__":
    unittest.main()
