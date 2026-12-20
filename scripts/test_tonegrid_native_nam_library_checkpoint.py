#!/usr/bin/env python3
"""Guard tests for the native per-slot NAM library research checkpoint."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_native_nam_library_checkpoint import (
    CHECKPOINT_KEY,
    NAME,
    PREVIOUS_CHECKPOINT_COMMIT,
    PREVIOUS_STATUS,
    ROADMAP_NAME,
    TONEGRID_BASS,
    TONEGRID_MAIN,
    TONEGRID_MBC_PROPOSAL,
    TONEGRID_TREE,
    build_updated_state,
    checkpoint,
)


TEST_COMMIT = "a" * 40


def fixture_state() -> dict[str, object]:
    audit = {"name": "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"}
    roadmap = {
        "name": ROADMAP_NAME,
        "source_inventory": {
            "revision": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "branch_snapshots": {
                "main": {"revision": TONEGRID_MAIN},
                "feature/bassv1": {"revision": TONEGRID_BASS},
                "feature/multiband_compressor": {"revision": TONEGRID_MBC_PROPOSAL},
            },
        },
        "verification": {CHECKPOINT_KEY: PREVIOUS_STATUS},
    }
    return {
        "updated": "2026-12-20",
        "previous_checkpoint_commit": PREVIOUS_CHECKPOINT_COMMIT,
        "current_checkpoint": copy.deepcopy(audit),
        "latest_audit": copy.deepcopy(audit),
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(audit)],
        "active_goal_checkpoints": [copy.deepcopy(audit)],
        "continuation_cursor": {"keep": "this"},
        "capability_audit_cursor": {"keep": "that"},
        "next_research": [{"id": index} for index in range(19)],
    }


class NativeNamLibraryCheckpointTests(unittest.TestCase):
    def test_adds_partial_storage_record_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before, TEST_COMMIT)
        record = checkpoint(TEST_COMMIT)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            self.assertEqual(after[key][0], record)
            self.assertEqual(sum(item.get("name") == NAME for item in after[key]), 1)
        for key in (
            "previous_checkpoint_commit",
            "current_checkpoint",
            "latest_audit",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        status = after["completed_checkpoints"][1]["verification"][CHECKPOINT_KEY]
        self.assertEqual(status, record["status"])
        self.assertIn("32 MiB", status)
        self.assertIn("not yet", status)
        self.assertIn("AGPL-3.0-only", record["qualification"])

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state(), TEST_COMMIT)
        self.assertEqual(build_updated_state(once, TEST_COMMIT), once)

    def test_changed_source_status_queue_and_duplicates_fail_closed(self) -> None:
        changed_source = fixture_state()
        changed_source["completed_checkpoints"][0]["source_inventory"]["revision"] = "other"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source, TEST_COMMIT)

        changed_status = fixture_state()
        changed_status["completed_checkpoints"][0]["verification"][CHECKPOINT_KEY] = "changed"
        with self.assertRaises(ValueError):
            build_updated_state(changed_status, TEST_COMMIT)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue, TEST_COMMIT)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend(
            [copy.deepcopy(checkpoint(TEST_COMMIT))] * 2
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate, TEST_COMMIT)

    def test_invalid_commit_identity_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            checkpoint("short")


if __name__ == "__main__":
    unittest.main()
