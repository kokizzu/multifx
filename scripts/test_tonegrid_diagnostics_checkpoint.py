"""Regression tests for the guarded ToneGrid diagnostics research update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_diagnostics_checkpoint import (
    CURRENT_CHECKPOINT,
    IMPLEMENTATION_COMMIT,
    NAME,
    ORIGINAL_REMAINING,
    RECORD,
    ROADMAP_NAME,
    SOURCE_REVISION,
    SOURCE_TREE,
    UPDATED_REMAINING,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-17"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [
            "Keep browser preset loading open.",
            ORIGINAL_REMAINING,
            "Implement local preset sharing.",
        ],
        "status": "Pinned ToneGrid crosswalk is published.",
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


class ToneGridDiagnosticsCheckpointTests(unittest.TestCase):
    def test_records_browser_slice_and_preserves_independent_work(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(len(after["completed_checkpoints"]), len(before["completed_checkpoints"]) + 1)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["updated"], "2026-12-17")

        updated_roadmap = after["completed_checkpoints"][1]
        self.assertEqual(
            updated_roadmap["remaining"],
            ["Keep browser preset loading open.", UPDATED_REMAINING, "Implement local preset sharing."],
        )
        self.assertIn("local_diagnostic_export_browser", updated_roadmap["verification"])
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
        conflicting["completed_checkpoints"].append({**copy.deepcopy(RECORD), "implementation_commit": "b" * 40})
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)

    def test_pins_source_and_published_implementation_scope(self) -> None:
        self.assertEqual(RECORD["source_revision"], {"commit": SOURCE_REVISION, "tree": SOURCE_TREE})
        self.assertEqual(RECORD["verification"]["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertIn("native preset-document attachment", RECORD["qualification"])
        self.assertIn("64 KiB", RECORD["verification"]["browser_test"])
        self.assertEqual(RECORD["verification"]["measurements"]["dsp_callback_load_percent"], 0)
        self.assertIn("DiagnosticReport.h", " ".join(RECORD["source_urls"]))


if __name__ == "__main__":
    unittest.main()
