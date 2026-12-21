#!/usr/bin/env python3
"""Guard tests for the ToneGrid skin/Audio Insert research checkpoint."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_skin_insert_checkpoint import (
    CURRENT_CHECKPOINT,
    INSERT_BLOB,
    INSERT_PATH,
    INSERT_TASK,
    NAME,
    NEW_INSERT_STATUS,
    NEW_SKIN_STATUS,
    PREVIOUS_CHECKPOINT_COMMIT,
    ROADMAP_NAME,
    SKIN_BLOBS,
    SKIN_PATHS,
    SKIN_TASK,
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
                "pedal_skins": {"paths": copy.deepcopy(SKIN_PATHS), "blob_shas": copy.deepcopy(SKIN_BLOBS), "project_status": "Multifx does not load user pedal-skin files."},
                "audio_insert": {"path": INSERT_PATH, "blob_sha": INSERT_BLOB, "project_status": "No equivalent live insert host exists. VST3 hosting is optional and disabled behind existing platform, license, trust, realtime, and resource gates."},
                "localization": {"project_status": "preserve localization status"},
            },
        },
        "remaining": [SKIN_TASK, "Unrelated task", INSERT_TASK],
    }
    current = {"name": CURRENT_CHECKPOINT, "keep": True}
    return {
        "updated": "2026-12-22",
        "completed_checkpoints": [roadmap, {"name": "older"}],
        "active_goal_checkpoints": [{"name": "other active item"}],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint_commit": PREVIOUS_CHECKPOINT_COMMIT,
        "continuation_cursor": {"next_device": "Line 6 Helix Stadium XL"},
        "capability_audit_cursor": {"next_device": "Fractal FM9 Mark II Turbo"},
        "next_research": [{"id": value} for value in range(19)],
    }


class ToneGridSkinInsertCheckpointTests(unittest.TestCase):
    def test_records_published_scope_and_preserves_other_work(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0]["name"], NAME)
        self.assertEqual(after["active_goal_checkpoints"][0]["name"], NAME)
        roadmap = after["completed_checkpoints"][1]
        extensions = roadmap["source_inventory"]["source_extensions"]
        self.assertEqual(extensions["pedal_skins"]["project_status"], NEW_SKIN_STATUS)
        self.assertEqual(extensions["audio_insert"]["project_status"], NEW_INSERT_STATUS)
        self.assertEqual(extensions["localization"]["project_status"], "preserve localization status")
        self.assertEqual(roadmap["remaining"], ["Unrelated task"])
        for key in ("current_checkpoint", "latest_audit", "previous_checkpoint_commit", "continuation_cursor", "capability_audit_cursor", "next_research"):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(sum(item.get("name") == NAME for item in once["completed_checkpoints"]), 1)
        self.assertEqual(sum(item.get("name") == NAME for item in once["active_goal_checkpoints"]), 1)

    def test_rejects_changed_source_duplicate_task_and_changed_record(self) -> None:
        changed_source = fixture_state()
        changed_source["completed_checkpoints"][0]["source_inventory"]["revision"] = "other"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source)
        duplicate_task = fixture_state()
        duplicate_task["completed_checkpoints"][0]["remaining"].append(SKIN_TASK)
        with self.assertRaises(ValueError):
            build_updated_state(duplicate_task)
        altered = build_updated_state(fixture_state())
        altered["completed_checkpoints"][0]["status"] = "changed"
        with self.assertRaises(ValueError):
            build_updated_state(altered)


if __name__ == "__main__":
    unittest.main()
