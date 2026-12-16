#!/usr/bin/env python3
"""Regression tests for the append-only Linux JACK graph research record."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_linux_jack_graph_checkpoint import (
    CURRENT_CHECKPOINT,
    LIVE_HOST_REMAINING,
    LIVE_NAME,
    LIVE_RECORD,
    LIVE_ROADMAP_STATUS_SUFFIX,
    NAME,
    NEW_HOST_REMAINING,
    NEW_JAM_REMAINING,
    OLD_HOST_REMAINING,
    OLD_JAM_REMAINING,
    RECORD,
    ROADMAP_NAME,
    ROADMAP_STATUS_SUFFIX,
    JAM_STATUS_SUFFIX,
    LEGACY_JAM_SCOPE_ITEMS,
    build_updated_state,
    render_updated_state,
)


def fixture_state() -> dict:
    current = {
        "name": CURRENT_CHECKPOINT,
        "date": "2026-12-16",
        "status": "current independent checkpoint",
    }
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [NEW_HOST_REMAINING, OLD_JAM_REMAINING, "another open item"],
        "status": "ToneGrid roadmap status. " + ROADMAP_STATUS_SUFFIX + JAM_STATUS_SUFFIX,
    }
    legacy_scope_records = [
        {"name": name, "remaining": [old_item]}
        for name, old_item, _ in LEGACY_JAM_SCOPE_ITEMS
    ]
    return {
        "updated": "2026-12-16",
        "completed_checkpoints": [
            copy.deepcopy(RECORD), copy.deepcopy(roadmap), *legacy_scope_records,
            copy.deepcopy(current)
        ],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": {"name": "older independent checkpoint"},
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": {"next_feature": "Stadium audit"},
        "capability_audit_cursor": {"next_feature": "Fractal manual work"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class LinuxJackGraphCheckpointTests(unittest.TestCase):
    def test_adds_record_and_updates_only_linux_roadmap_status(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)

        self.assertEqual(after["completed_checkpoints"][0], LIVE_RECORD)
        self.assertEqual(after["completed_checkpoints"][1], RECORD)
        self.assertEqual(len(after["completed_checkpoints"]), 7)
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertIn(LIVE_HOST_REMAINING, roadmap["remaining"])
        self.assertNotIn(NEW_HOST_REMAINING, roadmap["remaining"])
        self.assertNotIn(OLD_HOST_REMAINING, roadmap["remaining"])
        self.assertIn(NEW_JAM_REMAINING, roadmap["remaining"])
        self.assertNotIn(OLD_JAM_REMAINING, roadmap["remaining"])
        self.assertEqual(roadmap["remaining"][-1], "another open item")
        self.assertIn(LIVE_ROADMAP_STATUS_SUFFIX, roadmap["status"])
        self.assertNotIn(ROADMAP_STATUS_SUFFIX, roadmap["status"])
        self.assertIn(JAM_STATUS_SUFFIX, roadmap["status"])
        for name, _, new_item in LEGACY_JAM_SCOPE_ITEMS:
            legacy = next(
                item for item in after["completed_checkpoints"]
                if item.get("name") == name
            )
            self.assertIn(new_item, legacy["remaining"])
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
        self.assertEqual(after["updated"], "2026-12-16")

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == LIVE_NAME for item in twice["completed_checkpoints"]),
            1,
        )
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]),
            1,
        )

    def test_targeted_json_edit_preserves_unrelated_compact_formatting(self) -> None:
        before = fixture_state()
        before["compact_values"] = [1, 2]
        raw = json.dumps(before, ensure_ascii=False, indent=2)
        raw = raw.replace(
            '"compact_values": [\n    1,\n    2\n  ]',
            '"compact_values": [1, 2]',
        )
        after = build_updated_state(before)
        rendered = render_updated_state(raw, before, after)

        self.assertIn('"compact_values": [1, 2]', rendered)
        self.assertEqual(json.loads(rendered), after)

    def test_rejects_changed_flagship_checkpoint_and_queue(self) -> None:
        changed_current = fixture_state()
        changed_current["current_checkpoint"]["name"] = "new concurrent item"
        with self.assertRaises(ValueError):
            build_updated_state(changed_current)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

    def test_rejects_duplicate_or_conflicting_roadmap_records(self) -> None:
        duplicate = fixture_state()
        roadmap = next(
            item for item in duplicate["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        duplicate["completed_checkpoints"].append(
            copy.deepcopy(roadmap)
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        conflicting = fixture_state()
        roadmap = next(
            item for item in conflicting["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        roadmap["remaining"].append(LIVE_HOST_REMAINING)
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)

        conflicting_jam = fixture_state()
        roadmap = next(
            item for item in conflicting_jam["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        roadmap["remaining"].append(NEW_JAM_REMAINING)
        with self.assertRaises(ValueError):
            build_updated_state(conflicting_jam)

        conflicting_history = fixture_state()
        historical = next(
            item for item in conflicting_history["completed_checkpoints"]
            if item.get("name") == LEGACY_JAM_SCOPE_ITEMS[0][0]
        )
        historical["remaining"].append(LEGACY_JAM_SCOPE_ITEMS[0][2])
        with self.assertRaises(ValueError):
            build_updated_state(conflicting_history)


if __name__ == "__main__":
    unittest.main()
