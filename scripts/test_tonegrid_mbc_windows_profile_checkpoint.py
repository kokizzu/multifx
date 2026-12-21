#!/usr/bin/env python3
"""Regression tests for the Windows MBC profile research recorder."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_mbc_windows_profile_checkpoint import (
    DATE,
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    TONEGRID_BASSV1,
    TONEGRID_MAIN,
    build_updated_state,
    build_updated_text,
)


def fixture_state() -> dict:
    old = {"name": "preserved older source record", "details": ["keep", "all"]}
    return {
        "updated": "2026-12-20",
        "completed_checkpoints": [
            {
                "name": "ToneGrid full-source feature adoption roadmap",
                "source_inventory": {"revision": TONEGRID_MAIN},
            },
            copy.deepcopy(old),
        ],
        "active_goal_checkpoints": [copy.deepcopy(old)],
        "current_checkpoint": {"name": "independent current checkpoint"},
        "latest_audit": {"name": "independent current checkpoint"},
        "continuation_cursor": {"next_feature": "flagship queue"},
        "capability_audit_cursor": {"next_feature": "capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridMbcWindowsProfileCheckpointTests(unittest.TestCase):
    def test_appends_record_without_changing_history_or_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)

        self.assertEqual(after["updated"], DATE)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(RECORD["name"], NAME)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["source_revision"]["tonegrid_main"], TONEGRID_MAIN)
        self.assertEqual(
            RECORD["source_revision"]["unmerged_feature_bassv1"], TONEGRID_BASSV1
        )
        self.assertEqual(after["completed_checkpoints"][1:], before["completed_checkpoints"])
        for key in (
            "active_goal_checkpoints",
            "current_checkpoint",
            "latest_audit",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_text_update_is_idempotent_and_preserves_other_json(self) -> None:
        original = json.dumps(fixture_state(), ensure_ascii=False, indent=2) + "\n"
        updated = build_updated_text(original)
        parsed = json.loads(updated)
        self.assertEqual(parsed["completed_checkpoints"][0], RECORD)
        self.assertEqual(parsed["updated"], DATE)
        self.assertEqual(build_updated_text(updated), updated)

    def test_stale_source_or_duplicate_record_fails_closed(self) -> None:
        stale = fixture_state()
        stale["completed_checkpoints"][0]["source_inventory"]["revision"] = "other"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend(
            [copy.deepcopy(RECORD), copy.deepcopy(RECORD)]
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)


if __name__ == "__main__":
    unittest.main()
