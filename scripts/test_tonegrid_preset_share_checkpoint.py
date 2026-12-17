#!/usr/bin/env python3
"""Regression tests for the guarded browser preset-share research entry."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_preset_v2_checkpoint as previous
from record_tonegrid_preset_share_checkpoint import (
    CHECKPOINT_STATUS,
    DATE,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    NAME,
    PROJECT_CONTROLS_APPENDIX,
    RECORD,
    STATUS_APPENDIX,
    build_updated_state,
    records,
    roadmap,
)
from test_tonegrid_browser_preset_v2_checkpoint import fixture_state as previous_fixture


def fixture_state() -> dict:
    return previous_fixture()


class ToneGridBrowserPresetShareCheckpointTests(unittest.TestCase):
    def test_adds_record_and_preserves_prior_records_and_independent_state(self) -> None:
        before = fixture_state()
        base = previous.build_updated_state(before)
        after = build_updated_state(before)

        self.assertEqual(records(after)[0], RECORD)
        self.assertEqual(len(records(after)), len(records(base)) + 1)
        target = roadmap(after)
        self.assertTrue(target["project_controls"].endswith(PROJECT_CONTROLS_APPENDIX))
        self.assertTrue(target["status"].endswith(STATUS_APPENDIX))
        self.assertEqual(
            target["verification"]["browser_native_preset_share_v1"],
            CHECKPOINT_STATUS,
        )
        self.assertTrue(
            target["verification"]["documentation"].endswith(DOCUMENTATION_APPENDIX)
        )
        for key in (
            "active_goal_checkpoints",
            "current_checkpoint",
            "latest_audit",
            "previous_checkpoint",
            "previous_checkpoint_commit",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(after["next_research"]), 19)
        self.assertEqual(after["updated"], DATE)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)

    def test_is_idempotent_and_preserves_previous_checkpoint_verifiers(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        prior_recheck = previous.build_updated_state(once)
        self.assertEqual(records(prior_recheck), records(once))
        self.assertEqual(prior_recheck["current_checkpoint"], once["current_checkpoint"])
        self.assertEqual(prior_recheck["next_research"], once["next_research"])
        self.assertEqual(sum(item.get("name") == NAME for item in records(twice)), 1)

    def test_rejects_stale_cursor_queue_and_conflicting_record(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "concurrent research checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        wrong_queue = fixture_state()
        wrong_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(wrong_queue)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend(
            [copy.deepcopy(RECORD), copy.deepcopy(RECORD)]
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        conflicting = fixture_state()
        conflicting["completed_checkpoints"].append(
            {**copy.deepcopy(RECORD), "status": "different"}
        )
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)


if __name__ == "__main__":
    unittest.main()
