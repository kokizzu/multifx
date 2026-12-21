"""Guard tests for the browser processor/preset localization ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_processor_localization_checkpoint import (
    CURRENT_STATUS,
    CURRENT_TASK,
    IMPLEMENTATION_COMMIT,
    LOCALIZATION_BLOBS,
    LOCALIZATION_PATHS,
    NAME,
    NEXT_TASK,
    PREVIOUS_STATUS,
    RECORD,
    ROADMAP_NAME,
    TONEGRID_MAIN,
    TONEGRID_TREE,
    build_updated_state,
)


def fixture_state() -> dict[str, object]:
    roadmap = {
        "name": ROADMAP_NAME,
        "source_inventory": {
            "revision": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "source_extensions": {
                "localization": {
                    "paths": copy.deepcopy(LOCALIZATION_PATHS),
                    "blob_shas": copy.deepcopy(LOCALIZATION_BLOBS),
                    "project_status": PREVIOUS_STATUS,
                },
            },
        },
        "status_history": ["legacy history entry"],
        "remaining": [CURRENT_TASK, "Keep an unrelated source task."],
    }
    current = {"name": "current", "value": "preserve"}
    return {
        "updated": "2026-12-22",
        "completed_checkpoints": [roadmap, {"name": "older"}],
        "active_goal_checkpoints": [{"name": "active item"}],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint_commit": "previous-checkpoint",
        "continuation_cursor": {"next_device": "Line 6 Helix Stadium XL"},
        "capability_audit_cursor": {"next_device": "Fractal FM9 Mark II Turbo"},
        "next_research": [{"id": index} for index in range(19)],
    }


class ToneGridProcessorLocalizationCheckpointTests(unittest.TestCase):
    def test_records_only_the_completed_surface_and_preserves_cursors(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["active_goal_checkpoints"][0], RECORD)
        roadmap = after["completed_checkpoints"][1]
        self.assertEqual(
            roadmap["source_inventory"]["source_extensions"]["localization"]["project_status"],
            CURRENT_STATUS,
        )
        self.assertEqual(roadmap["remaining"], ["Keep an unrelated source task.", NEXT_TASK])
        self.assertEqual(roadmap["status_history"][0], "legacy history entry")
        self.assertEqual(roadmap["status_history"][-1], {"date": "2026-12-22", "status": CURRENT_STATUS})
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        for key in (
            "current_checkpoint", "latest_audit", "previous_checkpoint_commit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)

    def test_preserves_a_newer_research_date(self) -> None:
        state = fixture_state()
        state["updated"] = "2026-12-23"
        self.assertEqual(build_updated_state(state)["updated"], "2026-12-23")

    def test_rejects_changed_source_revision(self) -> None:
        state = fixture_state()
        state["completed_checkpoints"][0]["source_inventory"]["revision"] = "changed"
        with self.assertRaisesRegex(ValueError, "source changed"):
            build_updated_state(state)

    def test_rejects_duplicate_open_tasks(self) -> None:
        state = fixture_state()
        state["completed_checkpoints"][0]["remaining"].append(CURRENT_TASK)
        with self.assertRaisesRegex(ValueError, "expected one open localization task"):
            build_updated_state(state)


if __name__ == "__main__":
    unittest.main()
