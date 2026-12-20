#!/usr/bin/env python3
"""Guard tests for the published browser NAM Full/Lite route."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_nam_quality_browser_checkpoint import (
    BROWSER_RECORD,
    CURRENT_CHECKPOINT,
    IMPLEMENTATION_COMMIT,
    NAME,
    NATIVE_RECORD,
    PREVIOUS_CHECKPOINT_COMMIT,
    ROADMAP_BROWSER_NAM_ITEM,
    ROADMAP_NAME,
    ROADMAP_NATIVE_NAM_ITEM,
    TONEGRID_MAIN,
    TONEGRID_TREE,
    build_updated_state,
)


def fixture_state() -> dict[str, object]:
    checkpoint = {"name": CURRENT_CHECKPOINT, "status": "preserve this checkpoint"}
    roadmap = {
        "name": ROADMAP_NAME,
        "source_inventory": {"revision": TONEGRID_MAIN, "tree": TONEGRID_TREE},
        "remaining": [ROADMAP_NATIVE_NAM_ITEM, "Keep another item."],
        "status": "newer MIDI status must stay untouched",
        "verification": {
            "nam_a2_full_lite_selection": NATIVE_RECORD["status"],
            "older_verification": "keep",
        },
    }
    return {
        "updated": "2026-12-19",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(NATIVE_RECORD)],
        "active_goal_checkpoints": [{"name": "existing active item"}],
        "current_checkpoint": copy.deepcopy(checkpoint),
        "latest_audit": copy.deepcopy(checkpoint),
        "previous_checkpoint_commit": PREVIOUS_CHECKPOINT_COMMIT,
        "continuation_cursor": {"next": "preserve"},
        "capability_audit_cursor": {"next": "preserve"},
        "next_research": [{"id": index} for index in range(19)],
    }


class NamQualityBrowserCheckpointTests(unittest.TestCase):
    def test_records_browser_route_and_updates_only_its_roadmap_item(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        roadmap = next(item for item in after["completed_checkpoints"] if item.get("name") == ROADMAP_NAME)
        self.assertIn(ROADMAP_BROWSER_NAM_ITEM, roadmap["remaining"])
        self.assertNotIn(ROADMAP_NATIVE_NAM_ITEM, roadmap["remaining"])
        self.assertEqual(roadmap["status"], before["completed_checkpoints"][0]["status"])
        self.assertEqual(roadmap["verification"]["older_verification"], "keep")
        self.assertEqual(roadmap["verification"]["nam_a2_full_lite_browser"], BROWSER_RECORD["status"])
        for key in (
            "current_checkpoint", "latest_audit", "previous_checkpoint_commit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            matches = [item for item in after[key] if item.get("name") == NAME]
            self.assertEqual(matches, [BROWSER_RECORD])
        self.assertEqual(after["updated"], BROWSER_RECORD["date"])

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)

    def test_changed_pins_queue_and_conflicting_records_fail_closed(self) -> None:
        changed_pin = fixture_state()
        changed_pin["completed_checkpoints"][0]["source_inventory"]["revision"] = "changed"
        with self.assertRaises(ValueError):
            build_updated_state(changed_pin)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

        changed_item = fixture_state()
        changed_item["completed_checkpoints"][0]["remaining"].remove(ROADMAP_NATIVE_NAM_ITEM)
        with self.assertRaises(ValueError):
            build_updated_state(changed_item)

        conflict = fixture_state()
        conflict["completed_checkpoints"].append(copy.deepcopy(BROWSER_RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(conflict)

    def test_record_pins_published_browser_implementation_and_source(self) -> None:
        self.assertEqual(BROWSER_RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(BROWSER_RECORD["source_revision"]["commit"], TONEGRID_MAIN)
        self.assertEqual(BROWSER_RECORD["source_revision"]["tree"], TONEGRID_TREE)


if __name__ == "__main__":
    unittest.main()
