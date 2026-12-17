"""Regression tests for the guarded Windows WASAPI diagnostics ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_diagnostics_checkpoint import (
    CURRENT_CHECKPOINT,
    ROADMAP_NAME,
    SOURCE_REVISION,
    SOURCE_TREE,
)
from record_tonegrid_linux_jack_diagnostics import (
    NEW_REMAINING as OLD_REMAINING,
    PROJECT_NOTE as LINUX_PROJECT_NOTE,
    ROADMAP_STATUS as LINUX_ROADMAP_STATUS,
)
from record_tonegrid_preset_diagnostic_checkpoint import (
    validate_independent_state,
)
from record_tonegrid_windows_wasapi_diagnostics_checkpoint import (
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
        "remaining": ["Keep graph switching open.", OLD_REMAINING],
        "status": "Pinned source crosswalk. " + LINUX_ROADMAP_STATUS,
        "project_controls": "Prior browser diagnostics. " + LINUX_PROJECT_NOTE,
        "verification": {
            "local_diagnostic_export_linux_jack": LINUX_ROADMAP_STATUS,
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


class ToneGridWindowsWasapiDiagnosticsCheckpointTests(unittest.TestCase):
    def test_records_windows_snapshot_and_preserves_independent_work(self) -> None:
        before = fixture_state()
        validate_independent_state(before)
        after = build_updated_state(before)
        validate_independent_state(after)
        self.assertEqual(
            len(after["completed_checkpoints"]),
            len(before["completed_checkpoints"]) + 1,
        )
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["source_revision"],
                         {"commit": SOURCE_REVISION, "tree": SOURCE_TREE})

        updated_roadmap = after["completed_checkpoints"][1]
        self.assertEqual(
            updated_roadmap["remaining"],
            ["Keep graph switching open.", NEW_REMAINING],
        )
        self.assertEqual(
            updated_roadmap["verification"]["local_diagnostic_export_linux_jack"],
            LINUX_ROADMAP_STATUS,
        )
        self.assertEqual(
            updated_roadmap["verification"]["local_diagnostic_export_windows_wasapi"],
            ROADMAP_STATUS,
        )
        self.assertTrue(updated_roadmap["project_controls"].endswith(PROJECT_NOTE))
        self.assertTrue(updated_roadmap["status"].endswith(ROADMAP_STATUS))
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "previous_checkpoint", "previous_checkpoint_commit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)

    def test_unrecognized_remaining_item_is_rejected(self) -> None:
        before = fixture_state()
        before["completed_checkpoints"][0]["remaining"] = ["unreviewed change"]
        with self.assertRaisesRegex(ValueError, "expected one exact"):
            build_updated_state(before)


if __name__ == "__main__":
    unittest.main()
