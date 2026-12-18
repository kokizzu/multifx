#!/usr/bin/env python3
"""Regression tests for the guarded ToneGrid Spring output checkpoint."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_source_crosswalk_checkpoint import (
    CURRENT_CHECKPOINT,
    RECORD as CROSSWALK_RECORD,
    SOURCE_REVISION,
    SOURCE_TREE,
)
from record_tonegrid_spring_output_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    build_updated_text,
    validate_updated,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-17"}
    roadmap = {
        "name": "ToneGrid full-source feature adoption roadmap",
        "source_inventory": {"revision": SOURCE_REVISION, "tree": SOURCE_TREE},
        "separate_postchain_output_gap": {
            "status": "tracked_open",
            "current_multifx": "Native v4 Dattorro route only.",
            "gap": "Spring, Tone Tilt, ADT, and Android remain.",
            "native_dattorro_checkpoint": {
                "implementation_commit": "published-dattorro",
            },
        },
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


class ToneGridSpringOutputCheckpointTests(unittest.TestCase):
    def test_updates_gap_and_prepends_record_without_mutating_other_state(self) -> None:
        before = fixture_state()
        after = json.loads(build_updated_text(json.dumps(before, indent=2) + "\n"))
        roadmap_before = before["completed_checkpoints"][1]
        roadmap_after = next(
            row for row in after["completed_checkpoints"]
            if row["name"] == "ToneGrid full-source feature adoption roadmap"
        )
        gap = roadmap_after["separate_postchain_output_gap"]

        self.assertEqual(after["updated"], RECORD["date"])
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["completed_checkpoints"][1]["name"], CROSSWALK_RECORD["name"])
        self.assertEqual(
            [row for row in after["completed_checkpoints"][1:]
             if row["name"] != "ToneGrid full-source feature adoption roadmap"],
            [row for row in before["completed_checkpoints"]
             if row["name"] != "ToneGrid full-source feature adoption roadmap"],
        )
        self.assertEqual(RECORD["name"], NAME)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["source_revision"], {"commit": SOURCE_REVISION, "tree": SOURCE_TREE})
        self.assertEqual(RECORD["project_controls"]["native_schema"], 5)
        self.assertEqual(RECORD["project_controls"]["browser_scene_schema"], 12)
        self.assertFalse(RECORD["project_controls"]["spring_enabled_by_default"])
        self.assertEqual(gap["status"], "tracked_open")
        self.assertIn("Tone Tilt and ADT", gap["gap"])
        self.assertEqual(
            gap["native_dattorro_checkpoint"],
            roadmap_before["separate_postchain_output_gap"]["native_dattorro_checkpoint"],
        )
        self.assertEqual(
            gap["spring_checkpoint"]["implementation_commit"], IMPLEMENTATION_COMMIT
        )
        self.assertIn("59,652 B", RECORD["verification"]["performance_and_memory"])
        self.assertIn("Float32", RECORD["verification"]["audio_boundary"])
        validate_updated(after)
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_text(json.dumps(fixture_state(), indent=2) + "\n")
        self.assertEqual(build_updated_text(once), once)

    def test_rejects_drift_duplicate_and_conflicting_checkpoint(self) -> None:
        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(changed_queue, indent=2) + "\n")

        changed_pin = fixture_state()
        changed_pin["completed_checkpoints"][1]["source_inventory"]["tree"] = "other-tree"
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(changed_pin, indent=2) + "\n")

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(duplicate, indent=2) + "\n")

        conflict = fixture_state()
        conflicting_gap = conflict["completed_checkpoints"][1]["separate_postchain_output_gap"]
        conflicting_gap["spring_checkpoint"] = {"implementation_commit": "other"}
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(conflict, indent=2) + "\n")


if __name__ == "__main__":
    unittest.main()
