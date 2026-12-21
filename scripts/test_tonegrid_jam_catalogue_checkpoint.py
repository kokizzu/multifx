#!/usr/bin/env python3
"""Regression tests for the append-only JAM metadata catalogue ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_jam_catalogue_checkpoint import (
    DATE,
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    ROADMAP_NAME,
    ROADMAP_SUMMARY,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": "Keep current checkpoint", "date": "2026-12-20"}
    guide = {"status": "Existing guide and player record.", "implementation_commit": "old-guide"}
    roadmap = {
        "name": ROADMAP_NAME,
        "status": "Earlier source adoption review.",
        "remaining": ["Preserve this independent work item."],
        "jam_learn_audit": {"jam_guide": guide},
    }
    return {
        "updated": "2026-12-20",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(current)],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": {"next_feature": "general research"},
        "capability_audit_cursor": {"next_feature": "capability research"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridJamCatalogueCheckpointTests(unittest.TestCase):
    def test_adds_catalogue_record_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        roadmap = next(
            item for item in after["completed_checkpoints"] if item.get("name") == ROADMAP_NAME
        )
        self.assertEqual(
            roadmap["jam_learn_audit"]["jam_guide"]["backing_track_catalogue"],
            ROADMAP_SUMMARY,
        )
        self.assertEqual(after["updated"], DATE)
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "previous_checkpoint", "previous_checkpoint_commit", "continuation_cursor",
            "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(after["next_research"]), 19)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]), 1
        )
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)

    def test_stale_or_duplicate_state_fails_closed(self) -> None:
        short_queue = fixture_state()
        short_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(short_queue)

        duplicate_roadmap = fixture_state()
        duplicate_roadmap["completed_checkpoints"].append(
            copy.deepcopy(duplicate_roadmap["completed_checkpoints"][0])
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate_roadmap)

        duplicate_record = fixture_state()
        duplicate_record["completed_checkpoints"].extend([
            copy.deepcopy(RECORD), copy.deepcopy(RECORD)
        ])
        with self.assertRaises(ValueError):
            build_updated_state(duplicate_record)

        unexpected_summary = fixture_state()
        unexpected_summary["completed_checkpoints"][0]["jam_learn_audit"]["jam_guide"] = {
            "backing_track_catalogue": {"status": "changed concurrently"}
        }
        with self.assertRaises(ValueError):
            build_updated_state(unexpected_summary)


if __name__ == "__main__":
    unittest.main()
