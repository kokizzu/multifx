#!/usr/bin/env python3
"""Regression tests for the append-only ToneGrid JAM player checkpoint."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_jam_tracks_checkpoint import (
    CURRENT_CHECKPOINT,
    MANUAL_CHECKS_TEXT,
    NAME,
    NEW_GUIDE_STATUS,
    NEW_ROADMAP_STATUS,
    OLD_GUIDE_STATUS,
    OLD_ROADMAP_STATUS,
    PENDING_TEXT,
    RECORD,
    ROADMAP_NAME,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-16"}
    guide = {"status": OLD_GUIDE_STATUS, "implementation_commit": "old-guide"}
    roadmap = {
        "name": ROADMAP_NAME,
        "status": f"Earlier audit. {OLD_ROADMAP_STATUS} Manual phone, tablet, and screen-reader checks remain open.",
        "remaining": [PENDING_TEXT, "Keep this independent task open."],
        "jam_learn_audit": {"jam_guide": guide},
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


class ToneGridJamTracksCheckpointTests(unittest.TestCase):
    def test_adds_record_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        roadmap = after["completed_checkpoints"][2]
        self.assertEqual(roadmap["remaining"], ["Keep this independent task open."])
        self.assertIn(NEW_ROADMAP_STATUS, roadmap["status"])
        self.assertEqual(roadmap["jam_learn_audit"]["jam_guide"]["status"], NEW_GUIDE_STATUS)
        self.assertEqual(
            roadmap["jam_learn_audit"]["jam_guide"]["backing_track_player"], RECORD["verification"]
        )
        self.assertEqual(roadmap["status"].count(MANUAL_CHECKS_TEXT), 1)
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

    def test_stale_or_duplicate_markers_fail_closed(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "another checkpoint"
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
