#!/usr/bin/env python3
"""Guard the append-only browser NAM AudioWorklet research checkpoint."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_multi_nam_checkpoint as previous
from record_tonegrid_browser_multi_nam_worklet_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    PROJECT_CONTROLS_APPENDIX,
    ROADMAP_REMAINING_APPENDIX,
    WORKLET_STATUS,
    build_updated_state,
    records,
)


def fixture_before_c_api() -> dict:
    roadmap = {
        "name": previous.ROADMAP_NAME,
        "date": "2026-12-16",
        "project_controls": "earlier controls",
        "remaining": [
            previous.NAM_REMAINING_PREFIX +
            " Browser IndexedDB supports local packs. Preserve separate content "
            "rights and exact-hash checks.",
            "unrelated pending work",
        ],
        "verification": {"documentation": "earlier documentation evidence"},
        "status": "earlier roadmap status",
        "status_history": ["older preserved status"],
    }
    current = {"name": previous.CURRENT_CHECKPOINT, "date": "2026-12-19"}
    return {
        "updated": "2026-12-21",
        "completed_checkpoints": [copy.deepcopy(roadmap)],
        "active_goal_checkpoints": [{"name": "unmodified active goal"}],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_device": "Line 6"},
        "capability_audit_cursor": {"next_device": "Fractal"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


def fixture_after_c_api() -> dict:
    return previous.build_updated_state(fixture_before_c_api())


class BrowserMultiNamWorkletCheckpointTests(unittest.TestCase):
    def test_records_worklet_checkpoint_and_preserves_prior_state(self) -> None:
        before = fixture_after_c_api()
        old_c_api_record = copy.deepcopy(records(before)[0])
        after = build_updated_state(before)
        self.assertEqual(len(records(after)), 3)
        self.assertEqual(records(after)[0]["name"], NAME)
        self.assertEqual(records(after)[0]["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(records(after)[0]["status"], WORKLET_STATUS)
        self.assertEqual(records(after)[1], old_c_api_record)
        roadmap = next(item for item in records(after)
                       if item.get("name") == previous.ROADMAP_NAME)
        old_roadmap = next(item for item in records(before)
                           if item.get("name") == previous.ROADMAP_NAME)
        self.assertTrue(roadmap["project_controls"].startswith(
            old_roadmap["project_controls"]))
        self.assertIn(PROJECT_CONTROLS_APPENDIX, roadmap["project_controls"])
        self.assertEqual(roadmap["status_history"], old_roadmap["status_history"])
        remaining = roadmap["remaining"][0]
        self.assertIn(ROADMAP_REMAINING_APPENDIX, remaining)
        self.assertNotIn("AudioWorklet/UI/preset path still uses slot zero", remaining)
        self.assertEqual(roadmap["remaining"][1], "unrelated pending work")
        self.assertEqual(
            roadmap["verification"]["browser_nam_two_slot_worklet"], WORKLET_STATUS
        )
        self.assertEqual(
            roadmap["verification"]["browser_nam_two_slot_c_api"],
            previous.CHECKPOINT_STATUS,
        )
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_is_idempotent(self) -> None:
        once = build_updated_state(fixture_after_c_api())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(sum(item.get("name") == NAME for item in records(once)), 1)

    def test_fails_closed_for_stale_cursor_or_missing_nam_item(self) -> None:
        stale = fixture_after_c_api()
        stale["current_checkpoint"]["name"] = "other cursor"
        with self.assertRaises(ValueError):
            build_updated_state(stale)
        missing = fixture_after_c_api()
        roadmap = next(item for item in records(missing)
                       if item.get("name") == previous.ROADMAP_NAME)
        roadmap["remaining"] = ["unrelated pending work"]
        with self.assertRaises(ValueError):
            build_updated_state(missing)

    def test_fails_closed_for_duplicate_or_different_checkpoint(self) -> None:
        once = build_updated_state(fixture_after_c_api())
        duplicate = copy.deepcopy(once)
        records(duplicate).append(copy.deepcopy(records(duplicate)[0]))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)
        changed = copy.deepcopy(once)
        next(item for item in records(changed) if item.get("name") == NAME)[
            "status"
        ] = "different evidence"
        with self.assertRaises(ValueError):
            build_updated_state(changed)


if __name__ == "__main__":
    unittest.main()
