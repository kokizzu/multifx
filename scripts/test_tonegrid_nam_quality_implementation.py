#!/usr/bin/env python3
"""Guard tests for the NAM A2 Full/Lite implementation ledger."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_nam_quality_implementation import (
    CURRENT_CHECKPOINT,
    IMPLEMENTATION_COMMIT,
    NAME,
    PREVIOUS_CHECKPOINT_COMMIT,
    RECORD,
    ROADMAP_NAME,
    ROADMAP_OLD_NAM_ITEM,
    ROADMAP_NEW_NAM_ITEM,
    build_updated_state,
)


def fixture_state() -> dict[str, object]:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-19", "status": "independent"}
    roadmap = {
        "name": ROADMAP_NAME,
        "source_inventory": {
            "revision": "d1c6c58d9d4c36f3e6686228d0570c43df66004e",
            "tree": "805ded65b61b76758a352598e5baf7a9a2d0cf5f",
        },
        "remaining": [ROADMAP_OLD_NAM_ITEM, "Preserve unrelated roadmap item."],
        "status": "Existing status.",
        "verification": {"older": "keep"},
    }
    return {
        "updated": "2026-12-19",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "independent previous"},
        "previous_checkpoint_commit": PREVIOUS_CHECKPOINT_COMMIT,
        "continuation_cursor": {"next_feature": "independent queue"},
        "capability_audit_cursor": {"next_feature": "separate queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class NamQualityImplementationCheckpointTests(unittest.TestCase):
    def test_appends_record_and_updates_only_named_roadmap_fields(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["updated"], "2026-12-20")
        roadmap = next(item for item in after["completed_checkpoints"] if item.get("name") == ROADMAP_NAME)
        self.assertIn(ROADMAP_NEW_NAM_ITEM, roadmap["remaining"])
        self.assertNotIn(ROADMAP_OLD_NAM_ITEM, roadmap["remaining"])
        self.assertIn("Preserve unrelated roadmap item.", roadmap["remaining"])
        self.assertEqual(roadmap["verification"]["older"], "keep")
        self.assertEqual(
            roadmap["verification"]["nam_a2_full_lite_selection"], RECORD["status"]
        )
        for key in (
            "current_checkpoint", "latest_audit", "previous_checkpoint",
            "previous_checkpoint_commit", "continuation_cursor",
            "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]),
            1,
        )

    def test_changed_guard_and_duplicate_records_fail_closed(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "changed independent checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(stale)
        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend(
            [copy.deepcopy(RECORD), copy.deepcopy(RECORD)]
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

    def test_record_names_the_published_commit(self) -> None:
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)


if __name__ == "__main__":
    unittest.main()
