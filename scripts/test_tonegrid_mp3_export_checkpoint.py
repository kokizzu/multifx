#!/usr/bin/env python3
"""Guard tests for the published ToneGrid MP3 export research update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_mp3_export_checkpoint import (
    CURRENT_CHECKPOINT,
    IMPLEMENTATION_COMMIT,
    MP3_REMAINING_TASK,
    NAME,
    NEW_STATUS,
    OLD_STATUS,
    PREVIOUS_CHECKPOINT_COMMIT,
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
                "mp3_export": {
                    "path": "Source/Core/Mp3Encoder.h",
                    "blob_sha": "c477b12d31d8e40c554aa96e3df9e1b06bfa4f03",
                    "project_status": OLD_STATUS,
                },
                "video_reference": {"project_status": "keep video gap"},
            },
        },
        "remaining": [MP3_REMAINING_TASK, "Keep other roadmap task."],
    }
    current = {"name": CURRENT_CHECKPOINT, "result": "preserve"}
    return {
        "updated": "2026-12-22",
        "completed_checkpoints": [copy.deepcopy(roadmap), {"name": "older"}],
        "active_goal_checkpoints": [{"name": "other active item"}],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint_commit": PREVIOUS_CHECKPOINT_COMMIT,
        "continuation_cursor": {"next_device": "Line 6 Helix Stadium XL"},
        "capability_audit_cursor": {"next_device": "Fractal FM9 Mark II Turbo"},
        "next_research": [{"id": index} for index in range(19)],
    }


class ToneGridMp3CheckpointTests(unittest.TestCase):
    def test_records_publication_and_removes_only_completed_mp3_task(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["active_goal_checkpoints"][0], RECORD)
        roadmap = after["completed_checkpoints"][1]
        self.assertEqual(roadmap["source_inventory"]["source_extensions"]["mp3_export"]["project_status"], NEW_STATUS)
        self.assertEqual(roadmap["remaining"], ["Keep other roadmap task."])
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        for key in (
            "current_checkpoint", "latest_audit", "previous_checkpoint_commit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            self.assertEqual(sum(item.get("name") == NAME for item in once[key]), 1)

    def test_rejects_source_drift_duplicate_task_and_changed_record(self) -> None:
        changed_source = fixture_state()
        changed_source["completed_checkpoints"][0]["source_inventory"]["tree"] = "other"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source)

        duplicate_task = fixture_state()
        duplicate_task["completed_checkpoints"][0]["remaining"].append(MP3_REMAINING_TASK)
        with self.assertRaises(ValueError):
            build_updated_state(duplicate_task)

        altered = build_updated_state(fixture_state())
        altered["completed_checkpoints"][0]["status"] = "changed"
        with self.assertRaises(ValueError):
            build_updated_state(altered)


if __name__ == "__main__":
    unittest.main()
