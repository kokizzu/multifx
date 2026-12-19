#!/usr/bin/env python3
"""Regression tests for the MBC profile-bank research recorder."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_mbc_profile_bank_checkpoint import (
    DATE,
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    TONEGRID_BASSV1,
    TONEGRID_MAIN,
    build_updated_text,
)


def fixture_state() -> dict:
    current = {"name": "current unrelated checkpoint", "date": "2026-12-19"}
    return {
        "updated": "2026-12-19",
        "completed_checkpoints": [
            {
                "name": "ToneGrid full-source feature adoption roadmap",
                "source_inventory": {"revision": TONEGRID_MAIN},
            },
            {"name": "older checkpoint", "detail": ["keep", "unchanged"]},
        ],
        "active_goal_checkpoints": [{"name": "an active task"}],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_feature": "flagship queue"},
        "capability_audit_cursor": {"next_feature": "capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridMbcProfileBankCheckpointTests(unittest.TestCase):
    def test_adds_record_preserving_history_and_all_independent_state(self) -> None:
        before = fixture_state()
        after = json.loads(build_updated_text(json.dumps(before, indent=2) + "\n"))

        self.assertEqual(after["updated"], DATE)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(RECORD["name"], NAME)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["source_revision"]["main"], TONEGRID_MAIN)
        self.assertEqual(
            RECORD["source_revision"]["unmerged_feature_bassv1"], TONEGRID_BASSV1
        )
        self.assertEqual(after["completed_checkpoints"][1:], before["completed_checkpoints"])
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        first = build_updated_text(json.dumps(fixture_state(), indent=2) + "\n")
        self.assertEqual(build_updated_text(first), first)

    def test_preserves_changed_state_and_rejects_stale_source_or_duplicate_record(self) -> None:
        changed = fixture_state()
        changed["current_checkpoint"]["name"] = "changed concurrently"
        preserved = json.loads(build_updated_text(json.dumps(changed, indent=2)))
        self.assertEqual(preserved["current_checkpoint"], changed["current_checkpoint"])

        wrong_revision = fixture_state()
        wrong_revision["completed_checkpoints"][0]["source_inventory"]["revision"] = "other"
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(wrong_revision, indent=2))

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(duplicate, indent=2))


if __name__ == "__main__":
    unittest.main()
