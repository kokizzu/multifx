#!/usr/bin/env python3
"""Regression tests for the append-only browser tone apply research record."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_browser_tone_apply_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    SNAPSHOT_COMMIT,
    SNAPSHOT_NAME,
    TONEGRID_REVISION,
    build_updated_state,
)


def fixture_state() -> dict:
    snapshot = {
        "name": SNAPSHOT_NAME,
        "implementation_commit": SNAPSHOT_COMMIT,
        "source_urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"
        ],
    }
    return {
        "updated": "2026-12-19",
        "completed_checkpoints": [copy.deepcopy(snapshot), {"name": "older record"}],
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
        "continuation_cursor": {"next_device": "Stadium"},
        "capability_audit_cursor": {"next_device": "Prime"},
        "latest_audit": {"name": "unrelated current audit"},
        "previous_checkpoint": {"name": "older cursor checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
    }


class ToneGridBrowserToneApplyCheckpointTests(unittest.TestCase):
    def test_appends_one_record_and_preserves_all_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["completed_checkpoints"][1:], before["completed_checkpoints"])
        self.assertEqual(len(after["completed_checkpoints"]), 3)
        self.assertEqual(after["completed_checkpoints"][0]["implementation_commit"], IMPLEMENTATION_COMMIT)
        for key in (
            "next_research", "continuation_cursor", "capability_audit_cursor",
            "latest_audit", "previous_checkpoint", "previous_checkpoint_commit",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(after["updated"], RECORD["date"])

    def test_is_idempotent_and_rejects_duplicate_or_conflicting_records(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        duplicate = copy.deepcopy(once)
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)
        conflicting = copy.deepcopy(once)
        conflicting["completed_checkpoints"][0]["implementation_commit"] = "0" * 40
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)

    def test_rejects_missing_prior_record_or_changed_research_queue(self) -> None:
        missing = fixture_state()
        missing["completed_checkpoints"].pop(0)
        with self.assertRaises(ValueError):
            build_updated_state(missing)
        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)


if __name__ == "__main__":
    unittest.main()
