"""Regression tests for the extended ToneGrid inventory ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_extended_inventory_checkpoint import (
    CHECKPOINT_STATUS,
    CURRENT_CHECKPOINT,
    DOC_COMMIT,
    NAME,
    RECORD,
    REMAINING,
    ROADMAP_NAME,
    STATUS_APPENDIX,
    SOURCE_REVISION,
    SOURCE_TREE,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-16"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": ["Continue existing NAM integration work."],
        "status": "Published the 11-family DSP crosswalk.",
        "verification": {"source_audit": "previous source inventory"},
    }
    return {
        "updated": "2026-12-16",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(current)],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older independent checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": {"next_feature": "independent source queue"},
        "capability_audit_cursor": {"next_feature": "separate capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridExtendedInventoryTests(unittest.TestCase):
    def test_appends_record_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(len(after["completed_checkpoints"]), 3)
        self.assertEqual(after["updated"], "2026-12-17")
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertEqual(
            roadmap["verification"]["extended_whole_tree_inventory"], CHECKPOINT_STATUS
        )
        self.assertTrue(roadmap["status"].endswith(STATUS_APPENDIX))
        self.assertEqual(roadmap["remaining"][-len(REMAINING):], REMAINING)
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "previous_checkpoint", "previous_checkpoint_commit", "continuation_cursor",
            "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]), 1
        )

    def test_rejects_stale_cursor_duplicates_and_conflicting_record(self) -> None:
        stale = fixture_state()
        stale["latest_audit"]["name"] = "different task"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        changed = fixture_state()
        changed["completed_checkpoints"].append({**copy.deepcopy(RECORD), "documentation_commit": "b" * 40})
        with self.assertRaises(ValueError):
            build_updated_state(changed)

    def test_pins_exact_source_and_no_copy_qualification(self) -> None:
        self.assertEqual(RECORD["source_revision"], {"commit": SOURCE_REVISION, "tree": SOURCE_TREE})
        self.assertEqual(RECORD["documentation_commit"], DOC_COMMIT)
        self.assertIn("no source repository was cloned", RECORD["verified_inventory"]["module_behavior"])
        self.assertIn("No source code or assets were copied", RECORD["verification"]["license_boundary"])
        self.assertIn("TONEX VST3", RECORD["verified_inventory"]["additional_modules"][1])


if __name__ == "__main__":
    unittest.main()
