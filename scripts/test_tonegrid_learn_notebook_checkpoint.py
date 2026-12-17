#!/usr/bin/env python3
"""Regression tests for the append-only ToneGrid LEARN checkpoint."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_learn_notebook_checkpoint import (
    COMPLETED_TEXT,
    CURRENT_CHECKPOINT,
    LEGACY_COMPLETED_TEXT,
    NAME,
    PENDING_TEXT,
    PLANNED_TEXT,
    RECORD,
    ROADMAP_NAME,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-16"}
    roadmap = {
        "name": ROADMAP_NAME,
        "date": "2026-12-16",
        "status": (
            f"Earlier audit. {PLANNED_TEXT} Existing qualification remains. "
            "Manual phone, tablet, and screen-reader checks remain open."
        ),
        "remaining": [PENDING_TEXT, "Keep this independent task open."],
    }
    return {
        "updated": "2026-12-16",
        "completed_checkpoints": [copy.deepcopy(current), roadmap],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": {"next_feature": "general source queue"},
        "capability_audit_cursor": {"next_feature": "capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridLearnNotebookCheckpointTests(unittest.TestCase):
    def test_adds_record_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["completed_checkpoints"][1], before["completed_checkpoints"][0])
        roadmap = after["completed_checkpoints"][2]
        self.assertEqual(roadmap["remaining"], ["Keep this independent task open."])
        self.assertIn(COMPLETED_TEXT, roadmap["status"])
        self.assertNotIn(PLANNED_TEXT, roadmap["status"])
        self.assertEqual(after["updated"], "2026-12-17")
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "previous_checkpoint", "previous_checkpoint_commit", "continuation_cursor",
            "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]), 1
        )

    def test_repairs_legacy_duplicate_manual_note_without_dropping_it(self) -> None:
        legacy = build_updated_state(fixture_state())
        legacy["completed_checkpoints"][2]["status"] = legacy["completed_checkpoints"][2]["status"].replace(
            COMPLETED_TEXT, LEGACY_COMPLETED_TEXT, 1
        )
        repaired = build_updated_state(legacy)
        status = repaired["completed_checkpoints"][2]["status"]
        self.assertEqual(status.count("Manual phone, tablet, and screen-reader checks remain open."), 1)
        self.assertEqual(status.count(COMPLETED_TEXT), 1)

    def test_stale_or_duplicate_markers_fail_closed(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "another independent checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        duplicate_pending = fixture_state()
        duplicate_pending["completed_checkpoints"][1]["remaining"].append(PENDING_TEXT)
        with self.assertRaises(ValueError):
            build_updated_state(duplicate_pending)

        duplicate_record = fixture_state()
        duplicate_record["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_state(duplicate_record)


if __name__ == "__main__":
    unittest.main()
