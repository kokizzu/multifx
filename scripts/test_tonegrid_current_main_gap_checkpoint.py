#!/usr/bin/env python3
"""Tests for the guarded ToneGrid current-main freshness checkpoint."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_current_main_gap_checkpoint import (
    CURRENT_CHECKPOINT,
    CURRENT_NEXT_FEATURE,
    NEXT_DEVICE,
    NEXT_FEATURE,
    RECORD,
    build_updated_state,
)


def fixture_state() -> dict:
    checkpoint = {"name": CURRENT_CHECKPOINT, "date": "2026-12-25"}
    return {
        "updated": "2026-12-25",
        "completed_checkpoints": [{"name": "prior", "date": "2026-12-24"}],
        "current_checkpoint": copy.deepcopy(checkpoint),
        "latest_audit": copy.deepcopy(checkpoint),
        "continuation_cursor": {"next_feature": CURRENT_NEXT_FEATURE, "next_device": "old device"},
        "capability_audit_cursor": {"next_feature": "independent capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridCurrentMainGapCheckpointTests(unittest.TestCase):
    def test_appends_once_and_updates_only_source_cursor(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["continuation_cursor"]["next_feature"], NEXT_FEATURE)
        self.assertEqual(after["continuation_cursor"]["next_device"], NEXT_DEVICE)
        for key in ("current_checkpoint", "latest_audit", "capability_audit_cursor", "next_research"):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(after["next_research"]), 19)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)

    def test_rejects_stale_cursor_and_queue(self) -> None:
        stale = fixture_state()
        stale["continuation_cursor"]["next_feature"] = "another task"
        with self.assertRaises(ValueError):
            build_updated_state(stale)
        short_queue = fixture_state()
        short_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(short_queue)

    def test_rejects_duplicate_or_conflicting_record(self) -> None:
        duplicate = build_updated_state(fixture_state())
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)
        conflict = build_updated_state(fixture_state())
        conflict["completed_checkpoints"][0]["status"] = "changed"
        with self.assertRaises(ValueError):
            build_updated_state(conflict)


if __name__ == "__main__":
    unittest.main()
