#!/usr/bin/env python3
"""Regression tests for the ToneGrid browser scene-v9 ledger entry."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_scene_checkpoint as v2
from record_tonegrid_browser_scene_v9_checkpoint import (
    CHECKPOINT_STATUS,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    NAME,
    PROJECT_CONTROLS_APPENDIX,
    RECORD,
    STATUS_APPENDIX,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {
        "name": v2.CURRENT_CHECKPOINT,
        "date": "2026-12-16",
        "category": "Delay",
    }
    roadmap = {
        "name": v2.ROADMAP_NAME,
        "project_controls": "Existing Float32 path.",
        "status": "Continue ToneGrid application coverage.",
        "verification": {"documentation": "Existing docs."},
        "remaining": ["Browser NAM assets remain open."],
    }
    return {
        "updated": "2026-12-17",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(current)],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": {"next_device": "Helix Stadium XL"},
        "capability_audit_cursor": {"next_device": "Fractal FM9 Mark II Turbo"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridBrowserSceneV9CheckpointTests(unittest.TestCase):
    def test_appends_v9_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == v2.ROADMAP_NAME
        )
        self.assertTrue(roadmap["project_controls"].endswith(PROJECT_CONTROLS_APPENDIX))
        self.assertTrue(roadmap["status"].endswith(STATUS_APPENDIX))
        self.assertEqual(
            roadmap["verification"]["browser_effect_scene_v9"], CHECKPOINT_STATUS
        )
        self.assertTrue(
            roadmap["verification"]["documentation"].endswith(DOCUMENTATION_APPENDIX)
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
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)

    def test_is_idempotent_and_rejects_conflicting_checkpoint(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        duplicate = copy.deepcopy(once)
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)
        conflict = copy.deepcopy(once)
        conflict["completed_checkpoints"][0]["status"] = "different"
        with self.assertRaises(ValueError):
            build_updated_state(conflict)

    def test_rejects_stale_checkpoint_and_changed_queue(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "concurrent checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(stale)
        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)


if __name__ == "__main__":
    unittest.main()
