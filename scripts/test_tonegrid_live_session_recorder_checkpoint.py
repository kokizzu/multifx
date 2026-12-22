#!/usr/bin/env python3
"""Regression guards for the live ToneGrid browser-recorder ledger."""

from __future__ import annotations

import copy
import json
import unittest

import record_tonegrid_paired_session_recorder_checkpoint as paired
from record_tonegrid_live_session_recorder_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    QUEUE_LENGTH,
    RECORD,
    TONEGRID_REVISION,
    build_updated_state,
    matching_record,
    require_state_guards,
)


def fixture_state() -> dict:
    state = json.loads(paired.STATE_PATH.read_text(encoding="utf-8"))
    live = matching_record(state)
    if live is not None:
        state["completed_checkpoints"].remove(live)
    return state


class ToneGridLiveSessionRecorderCheckpointTests(unittest.TestCase):
    def test_adds_exact_live_record_and_preserves_historical_and_independent_state(self) -> None:
        before = fixture_state()
        prior = paired.matching_record(before)
        self.assertIsNotNone(prior)
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(len(after["completed_checkpoints"]), len(before["completed_checkpoints"]) + 1)
        self.assertEqual(paired.matching_record(after), prior)
        self.assertEqual(after["updated"], RECORD["date"])
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "previous_checkpoint", "previous_checkpoint_commit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(after["next_research"]), QUEUE_LENGTH)
        self.assertIs(RECORD["verification"]["globalPlaybackStopDisabledDuringCapture"], True)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertTrue(all(TONEGRID_REVISION in url for url in RECORD["source_urls"]))

    def test_apply_is_idempotent_and_does_not_rewrite_pair(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(matching_record(once), RECORD)
        self.assertEqual(paired.matching_record(once), paired.matching_record(fixture_state()))
        self.assertEqual(sum(item.get("name") == NAME for item in once["completed_checkpoints"]), 1)

    def test_rejects_changed_queue_cursors_or_historical_pair(self) -> None:
        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

        changed_cursor = fixture_state()
        changed_cursor.pop("capability_audit_cursor")
        with self.assertRaises(ValueError):
            build_updated_state(changed_cursor)

        changed_pair = fixture_state()
        pair_record = next(
            item for item in changed_pair["completed_checkpoints"]
            if item.get("name") == paired.NAME
        )
        pair_record["implementation_commit"] = "0" * 40
        with self.assertRaises(ValueError):
            build_updated_state(changed_pair)

    def test_rejects_duplicate_conflict_and_preserves_current_latest(self) -> None:
        duplicate = fixture_state()
        duplicate["completed_checkpoints"].append({**copy.deepcopy(RECORD), "status": "other"})
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["current_checkpoint"], before["current_checkpoint"])
        self.assertEqual(after["latest_audit"], before["latest_audit"])
        require_state_guards(after)


if __name__ == "__main__":
    unittest.main()
