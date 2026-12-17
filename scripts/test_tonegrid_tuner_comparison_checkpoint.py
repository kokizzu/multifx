#!/usr/bin/env python3
"""Regression tests for the guarded ToneGrid tuner comparison record."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_source_crosswalk_checkpoint import (
    CURRENT_CHECKPOINT,
    SOURCE_REVISION,
    SOURCE_TREE,
)
from record_tonegrid_tuner_comparison_checkpoint import (
    IMPLEMENTATION_COMMIT,
    MANUAL_REMAINDER,
    NAME,
    RECORD,
    ROADMAP_NAME,
    STATUS,
    TUNER_RESEARCH_ITEM,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-17"}
    roadmap = {
        "name": ROADMAP_NAME,
        "source_inventory": {"revision": SOURCE_REVISION, "tree": SOURCE_TREE},
        "verification": {"prior": "preserved"},
        "remaining": [TUNER_RESEARCH_ITEM, "unrelated roadmap item"],
        "status": "prior roadmap status.",
    }
    return {
        "updated": "2026-12-17",
        "completed_checkpoints": [roadmap],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_device": "Line 6 Helix Stadium XL"},
        "capability_audit_cursor": {"next_feature": "capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridTunerComparisonCheckpointTests(unittest.TestCase):
    def test_records_comparison_and_preserves_independent_work(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)

        self.assertEqual(after["updated"], RECORD["date"])
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["source_revision"]["commit"], SOURCE_REVISION)
        self.assertEqual(RECORD["source_revision"]["tree"], SOURCE_TREE)
        self.assertIn("163,840 B", RECORD["tonegrid"]["memory"])
        self.assertIn("10,400 B", RECORD["utl_09"]["memory_and_cpu"])
        self.assertIn("58 distinct valid", RECORD["verification"]["native_test"])

        roadmap = after["completed_checkpoints"][1]
        self.assertEqual(roadmap["verification"]["prior"], "preserved")
        self.assertEqual(roadmap["verification"]["tuner_comparison"], STATUS)
        self.assertNotIn(TUNER_RESEARCH_ITEM, roadmap["remaining"])
        self.assertIn("unrelated roadmap item", roadmap["remaining"])
        self.assertIn(MANUAL_REMAINDER, roadmap["remaining"])
        self.assertEqual(roadmap["status"], "prior roadmap status. " + STATUS)
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)

    def test_fails_closed_for_stale_or_ambiguous_state(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "changed concurrently"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        wrong_tree = fixture_state()
        wrong_tree["completed_checkpoints"][0]["source_inventory"]["tree"] = "wrong"
        with self.assertRaises(ValueError):
            build_updated_state(wrong_tree)

        missing_task = fixture_state()
        missing_task["completed_checkpoints"][0]["remaining"] = ["unrelated roadmap item"]
        with self.assertRaises(ValueError):
            build_updated_state(missing_task)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend(
            [copy.deepcopy(RECORD), copy.deepcopy(RECORD)]
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)


if __name__ == "__main__":
    unittest.main()
