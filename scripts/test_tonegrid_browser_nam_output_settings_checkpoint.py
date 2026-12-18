#!/usr/bin/env python3
"""Guard tests for browser NAM output-settings research updates."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_browser_nam_output_settings_checkpoint import (
    CURRENT_CHECKPOINT,
    IMPLEMENTATION_COMMIT,
    NAME,
    NEW_BROWSER_PARITY,
    NEW_BROWSER_SUPPORT,
    NEW_NAM_UNSUPPORTED,
    OLD_BROWSER_PARITY,
    OLD_BROWSER_SUPPORT,
    OLD_NAM_UNSUPPORTED,
    RECORD,
    ROADMAP_NAME,
    ROADMAP_STATUS,
    STATUS,
    build_updated_state,
)


def fixture_state() -> dict:
    old_status = "prior roadmap state"
    roadmap = {
        "name": ROADMAP_NAME,
        "source_inventory": {"revision": "d1c6c58d9d4c36f3e6686228d0570c43df66004e"},
        "project_controls": "Before. " + OLD_BROWSER_SUPPORT + " " + OLD_BROWSER_PARITY +
            " " + OLD_NAM_UNSUPPORTED + " After.",
        "status": old_status,
        "status_history": [],
        "verification": {"documentation": "older source status"},
    }
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-16"}
    return {
        "updated": "2026-12-17",
        "completed_checkpoints": [copy.deepcopy(roadmap)],
        "active_goal_checkpoints": [{"name": "unchanged active goal"}],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next": "Valeton GP-200JR"},
        "capability_audit_cursor": {"next": "independent queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class BrowserNamOutputSettingsCheckpointTests(unittest.TestCase):
    def test_appends_record_updates_only_expected_summary_and_preserves_cursors(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(len(after["completed_checkpoints"]), 2)
        updated_roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        controls = updated_roadmap["project_controls"]
        self.assertNotIn(OLD_BROWSER_SUPPORT, controls)
        self.assertNotIn(OLD_BROWSER_PARITY, controls)
        self.assertNotIn(OLD_NAM_UNSUPPORTED, controls)
        for expected in (NEW_BROWSER_SUPPORT, NEW_BROWSER_PARITY, NEW_NAM_UNSUPPORTED):
            self.assertEqual(controls.count(expected), 1)
        self.assertEqual(updated_roadmap["status_history"], ["prior roadmap state"])
        self.assertEqual(updated_roadmap["status"], ROADMAP_STATUS)
        self.assertEqual(
            updated_roadmap["verification"]["browser_nam_output_settings"], STATUS
        )
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in once["completed_checkpoints"]), 1
        )

    def test_fails_closed_for_changed_evidence_or_independent_queue(self) -> None:
        changed_source = fixture_state()
        changed_source["completed_checkpoints"][0]["source_inventory"]["revision"] = "other"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source)

        changed_controls = fixture_state()
        changed_controls["completed_checkpoints"][0]["project_controls"] = (
            changed_controls["completed_checkpoints"][0]["project_controls"].replace(
                OLD_NAM_UNSUPPORTED, "different statement"
            )
        )
        with self.assertRaises(ValueError):
            build_updated_state(changed_controls)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

    def test_rejects_a_conflicting_record_with_same_name(self) -> None:
        state = fixture_state()
        state["completed_checkpoints"].append({"name": NAME, "status": "conflict"})
        with self.assertRaises(ValueError):
            build_updated_state(state)


if __name__ == "__main__":
    unittest.main()
