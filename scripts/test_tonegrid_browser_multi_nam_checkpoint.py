#!/usr/bin/env python3
"""Guard tests for the production browser two-slot NAM ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_browser_multi_nam_checkpoint import (
    CHECKPOINT_STATUS,
    CURRENT_CHECKPOINT,
    IMPLEMENTATION_COMMIT,
    NAME,
    PROJECT_CONTROLS_APPENDIX,
    ROADMAP_NAME,
    ROADMAP_REMAINING_APPENDIX,
    STATUS_APPENDIX,
    build_updated_state,
    records,
)


NAM_REMAINING = (
    "The native nine-slot library and exact-hash saved-stage assignment are published. "
    "Browser IndexedDB supports local multi-model pack import and loading; native "
    "Windows/Linux CLIs import, list, and assign exact-hash pack members into a new "
    "saved preset. Native scenes now allow up to four active NAM engines; the "
    "repeated local-A2 runs had no misses at four, while a nine-active diagnostic "
    "exceeded the callback budget. Graphical per-slot/pack selection, durable "
    "calibration/provenance editing, Android app support, distinct-capture and "
    "lower-power-device validation, and broader cross-host library parity remain "
    "open. Preserve separate content rights and exact-hash checks."
)


def fixture_state() -> dict:
    roadmap = {
        "name": ROADMAP_NAME,
        "date": "2026-12-16",
        "project_controls": "earlier controls",
        "remaining": [NAM_REMAINING, "unrelated pending work"],
        "verification": {"documentation": "earlier documentation evidence"},
        "status": "earlier roadmap status",
        "status_history": ["older preserved status"],
    }
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-19"}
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


class BrowserMultiNamCheckpointTests(unittest.TestCase):
    def test_records_checkpoint_and_updates_only_related_roadmap_fields(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(len(records(after)), 2)
        self.assertEqual(records(after)[0]["name"], NAME)
        self.assertEqual(records(after)[0]["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(records(after)[0]["status"], CHECKPOINT_STATUS)
        roadmap = next(item for item in records(after) if item.get("name") == ROADMAP_NAME)
        old_roadmap = before["completed_checkpoints"][0]
        self.assertTrue(roadmap["project_controls"].startswith(old_roadmap["project_controls"]))
        self.assertIn(PROJECT_CONTROLS_APPENDIX, roadmap["project_controls"])
        self.assertIn(STATUS_APPENDIX, roadmap["status"])
        self.assertEqual(roadmap["status_history"], old_roadmap["status_history"])
        self.assertIn(ROADMAP_REMAINING_APPENDIX, roadmap["remaining"][0])
        self.assertEqual(roadmap["remaining"][1], "unrelated pending work")
        self.assertEqual(
            roadmap["verification"]["browser_nam_two_slot_c_api"], CHECKPOINT_STATUS
        )
        self.assertEqual(roadmap["verification"]["documentation"],
                         old_roadmap["verification"]["documentation"] +
                         " The latest local Guitar-TECHS test loads two identical A2 "
                         "models, sums their reported 58,780 B per-slot memory lower "
                         "bounds to 117,560 B, and measures 1,200 dual-slot calls at "
                         "0.840 ms p95 / 31.50% and 1.365 ms max / 51.19% of a 2.667 ms "
                         "block budget. These are main-thread C API timings, not "
                         "AudioWorklet scheduling evidence; separate-model and "
                         "target-device measurements remain open.")
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(sum(item.get("name") == NAME for item in records(once)), 1)

    def test_fails_closed_for_stale_cursor_or_missing_related_item(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "other research cursor"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        missing = fixture_state()
        missing["completed_checkpoints"][0]["remaining"] = ["unrelated pending work"]
        with self.assertRaises(ValueError):
            build_updated_state(missing)

    def test_fails_closed_for_duplicate_or_different_existing_checkpoint(self) -> None:
        duplicate = build_updated_state(fixture_state())
        duplicate["completed_checkpoints"].append(copy.deepcopy(records(duplicate)[0]))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        changed = build_updated_state(fixture_state())
        changed["completed_checkpoints"][0]["status"] = "different evidence"
        with self.assertRaises(ValueError):
            build_updated_state(changed)


if __name__ == "__main__":
    unittest.main()
