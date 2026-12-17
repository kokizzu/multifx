"""Regression tests for the guarded Linux JACK diagnostics ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_diagnostics_checkpoint import (
    CURRENT_CHECKPOINT,
    ROADMAP_NAME,
    SOURCE_REVISION,
    SOURCE_TREE,
)
from record_tonegrid_preset_diagnostic_checkpoint import (
    ROADMAP_STATUS as PRESET_SUMMARY_STATUS,
    NEW_REMAINING as OLD_REMAINING,
)
from record_tonegrid_linux_jack_diagnostics import (
    IMPLEMENTATION_COMMIT,
    NAME,
    NEW_REMAINING,
    PROJECT_NOTE,
    RECORD,
    ROADMAP_STATUS,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-17"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": ["Keep full graph switching open.", OLD_REMAINING],
        "status": "Pinned ToneGrid crosswalk is published. " + PRESET_SUMMARY_STATUS,
        "project_controls": "Published browser diagnostics. ",
        "verification": {
            "local_diagnostic_export_preset_summary_browser": PRESET_SUMMARY_STATUS,
        },
    }
    return {
        "updated": "2026-12-17",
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


class ToneGridLinuxJackDiagnosticsCheckpointTests(unittest.TestCase):
    def test_records_linux_host_scope_and_preserves_independent_work(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(len(after["completed_checkpoints"]), len(before["completed_checkpoints"]) + 1)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["updated"], "2026-12-17")

        updated_roadmap = after["completed_checkpoints"][1]
        self.assertEqual(
            updated_roadmap["remaining"],
            ["Keep full graph switching open.", NEW_REMAINING],
        )
        self.assertEqual(
            updated_roadmap["verification"]["local_diagnostic_export_preset_summary_browser"],
            PRESET_SUMMARY_STATUS,
        )
        self.assertEqual(
            updated_roadmap["verification"]["local_diagnostic_export_linux_jack"],
            ROADMAP_STATUS,
        )
        self.assertTrue(updated_roadmap["project_controls"].endswith(PROJECT_NOTE))
        self.assertIn(PRESET_SUMMARY_STATUS, updated_roadmap["status"])
        self.assertTrue(updated_roadmap["status"].endswith(ROADMAP_STATUS))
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
        self.assertEqual(sum(item.get("name") == NAME for item in twice["completed_checkpoints"]), 1)

    def test_rejects_stale_state_or_changed_queue(self) -> None:
        stale = fixture_state()
        stale["latest_audit"]["name"] = "different task"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

    def test_rejects_duplicate_or_conflicting_record(self) -> None:
        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        conflicting = fixture_state()
        conflicting["completed_checkpoints"].append(
            {**copy.deepcopy(RECORD), "implementation_commit": "b" * 40}
        )
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)

    def test_pins_source_and_published_implementation(self) -> None:
        self.assertEqual(RECORD["source_revision"], {"commit": SOURCE_REVISION, "tree": SOURCE_TREE})
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["verification"]["measurements"]["maximum_report_bytes"], 512)
        self.assertEqual(RECORD["verification"]["measurements"]["report_control_callback_load_percent"], 0)


if __name__ == "__main__":
    unittest.main()
