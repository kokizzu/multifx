#!/usr/bin/env python3
"""Regression tests for the ToneGrid browser output-DSP ledger checkpoint."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_browser_output_dsp_checkpoint import (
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
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-17"}
    roadmap = {
        "name": "ToneGrid full-source feature adoption roadmap",
        "source_inventory": {"revision": SOURCE_REVISION, "tree": SOURCE_TREE},
    }
    return {
        "updated": "2026-12-17",
        "completed_checkpoints": [copy.deepcopy(CROSSWALK_RECORD), roadmap],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_device": "Line 6 Helix Stadium XL"},
        "capability_audit_cursor": {"next_feature": "capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridBrowserOutputDspCheckpointTests(unittest.TestCase):
    def test_adds_record_and_preserves_history_and_independent_work(self) -> None:
        before = fixture_state()
        after = json.loads(build_updated_text(json.dumps(before, indent=2) + "\n"))

        self.assertEqual(after["updated"], RECORD["date"])
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["completed_checkpoints"][1:], before["completed_checkpoints"])
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["source_revision"]["commit"], SOURCE_REVISION)
        self.assertEqual(RECORD["source_revision"]["tree"], SOURCE_TREE)
        self.assertEqual(RECORD["project_controls"]["browser_scene_schema"], 8)
        self.assertEqual(RECORD["project_controls"]["native_preset_import_version"], 3)
        self.assertEqual(RECORD["project_controls"]["transition_frames"], 256)
        self.assertIn("no silent blocks", RECORD["verification"]["automated_playback"])
        self.assertIn("808888 B", RECORD["verification"]["memory"])
        self.assertIn("No browser CPU percentage was measured", RECORD["verification"]["cpu"])
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_text(json.dumps(fixture_state(), indent=2) + "\n")
        self.assertEqual(build_updated_text(once), once)

    def test_rejects_stale_checkpoint_and_conflicting_or_duplicate_records(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "changed concurrently"
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(stale, indent=2) + "\n")

        wrong_tree = fixture_state()
        wrong_tree["completed_checkpoints"][1]["source_inventory"]["tree"] = "wrong"
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(wrong_tree, indent=2) + "\n")

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(duplicate, indent=2) + "\n")

        conflicting = fixture_state()
        conflicting["completed_checkpoints"].append({**copy.deepcopy(RECORD), "status": "different"})
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(conflicting, indent=2) + "\n")


if __name__ == "__main__":
    unittest.main()
