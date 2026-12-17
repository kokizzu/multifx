#!/usr/bin/env python3
"""Regression tests for the ToneGrid native output DSP ledger checkpoint."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_native_output_dsp_checkpoint import (
    DATE,
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    build_updated_text,
)
from record_tonegrid_source_crosswalk_checkpoint import (
    CURRENT_CHECKPOINT,
    RECORD as CROSSWALK_RECORD,
    SOURCE_REVISION,
    SOURCE_TREE,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": DATE}
    roadmap = {
        "name": "ToneGrid full-source feature adoption roadmap",
        "source_inventory": {"revision": SOURCE_REVISION, "tree": SOURCE_TREE},
    }
    return {
        "updated": "2026-12-16",
        "completed_checkpoints": [copy.deepcopy(CROSSWALK_RECORD), roadmap],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_device": "Line 6 Helix Stadium XL"},
        "capability_audit_cursor": {"next_feature": "capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridNativeOutputDspCheckpointTests(unittest.TestCase):
    def test_adds_record_and_preserves_prior_history_and_cursors(self) -> None:
        before = fixture_state()
        after = json.loads(build_updated_text(json.dumps(before, indent=2) + "\n"))

        self.assertEqual(after["updated"], DATE)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["completed_checkpoints"][1:], before["completed_checkpoints"])
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["source_revision"]["commit"], SOURCE_REVISION)
        self.assertEqual(RECORD["source_revision"]["tree"], SOURCE_TREE)
        self.assertEqual(RECORD["documented_controls"]["modulation"]["rate_hz"], {"minimum": 0.05, "maximum": 10.0})
        self.assertEqual(RECORD["documented_controls"]["digital_delay"]["initial_values_time_feedback_mix"], [320, 25, 18])
        self.assertIn("zero operator-new allocations", RECORD["verification"]["performance_and_memory"])
        self.assertIn("Float32", RECORD["verification"]["audio_boundary"])
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_text(json.dumps(fixture_state(), indent=2) + "\n")
        self.assertEqual(build_updated_text(once), once)

    def test_stale_checkpoint_or_changed_history_fails_closed(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "changed concurrently"
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(stale, indent=2) + "\n")

        changed = fixture_state()
        changed["completed_checkpoints"][0]["qualification"] = "changed historical record"
        changed_after = json.loads(build_updated_text(json.dumps(changed, indent=2) + "\n"))
        self.assertEqual(changed_after["completed_checkpoints"][1], changed["completed_checkpoints"][0])

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(duplicate, indent=2) + "\n")


if __name__ == "__main__":
    unittest.main()
