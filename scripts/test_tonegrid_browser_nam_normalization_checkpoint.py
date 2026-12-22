#!/usr/bin/env python3
"""Regression tests for the guarded browser NAM normalization ledger entry."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_browser_nam_normalization_checkpoint import (
    CHECKPOINT_STATUS,
    IMPLEMENTATION_COMMIT,
    NAME,
    PROJECT_CONTROLS_APPENDIX,
    RECORD,
    STATUS_APPENDIX,
    build_updated_state,
)
import record_tonegrid_browser_scene_v3_checkpoint as v3


def fixture_state() -> dict:
    existing_record = {"name": "existing checkpoint", "status": "unchanged"}
    roadmap = {
        "name": v3.ROADMAP_NAME,
        "project_controls": "existing project controls.",
        "status": "existing roadmap status.",
        "remaining": ["complete full graph editing"],
        "verification": {"documentation": "existing documentation status."},
    }
    return {
        "updated": "2026-12-22",
        "current_checkpoint": {"name": "independent active checkpoint"},
        "latest_audit": {"name": "independent latest audit"},
        "continuation_cursor": {"task": "XR1", "next_device": "HeadRush Prime"},
        "capability_audit_cursor": {"task": "Fractal", "next_device": "FM9 Mark II Turbo"},
        "next_research": [f"queued item {index}" for index in range(19)],
        "completed_checkpoints": [existing_record, roadmap],
    }


class ToneGridBrowserNamNormalizationCheckpointTests(unittest.TestCase):
    def test_adds_one_record_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["completed_checkpoints"][1], before["completed_checkpoints"][0])
        self.assertEqual(after["current_checkpoint"], before["current_checkpoint"])
        self.assertEqual(after["latest_audit"], before["latest_audit"])
        self.assertEqual(after["continuation_cursor"], before["continuation_cursor"])
        self.assertEqual(after["capability_audit_cursor"], before["capability_audit_cursor"])
        self.assertEqual(after["next_research"], before["next_research"])
        self.assertEqual(len(after["next_research"]), 19)
        roadmap = after["completed_checkpoints"][2]
        self.assertTrue(roadmap["project_controls"].endswith(PROJECT_CONTROLS_APPENDIX))
        self.assertTrue(roadmap["status"].endswith(STATUS_APPENDIX))
        self.assertEqual(
            roadmap["verification"]["browser_nam_normalization_metadata"],
            CHECKPOINT_STATUS,
        )
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(roadmap["remaining"], before["completed_checkpoints"][1]["remaining"])

    def test_is_idempotent_and_accepts_its_published_record(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]),
            1,
        )

    def test_rejects_duplicate_or_conflicting_checkpoint_records(self) -> None:
        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        conflict = fixture_state()
        conflict["completed_checkpoints"].append({**copy.deepcopy(RECORD), "status": "conflict"})
        with self.assertRaises(ValueError):
            build_updated_state(conflict)

    def test_rejects_changed_independent_queue_shape_and_roadmap(self) -> None:
        wrong_queue = fixture_state()
        wrong_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(wrong_queue)

        missing_cursor = fixture_state()
        del missing_cursor["capability_audit_cursor"]
        with self.assertRaises(ValueError):
            build_updated_state(missing_cursor)

        duplicate_roadmap = fixture_state()
        duplicate_roadmap["completed_checkpoints"].append(
            copy.deepcopy(duplicate_roadmap["completed_checkpoints"][1])
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate_roadmap)


if __name__ == "__main__":
    unittest.main()
