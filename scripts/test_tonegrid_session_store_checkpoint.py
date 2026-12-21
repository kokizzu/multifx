#!/usr/bin/env python3
"""Regression tests for the guarded session-project persistence ledger update."""

from __future__ import annotations

import copy
import json
import unittest

import record_tonegrid_session_backing_checkpoint as backing
import record_tonegrid_session_manifest_checkpoint as manifest
from record_tonegrid_session_store_checkpoint import (
    DATE,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    NAME,
    PROJECT_CONTROLS_APPENDIX,
    RECORD,
    RECORDING_REMAINING,
    STATUS,
    build_updated_state,
    roadmap,
)


def fixture_state() -> dict:
    state = json.loads(manifest.STATE_PATH.read_text(encoding="utf-8"))
    state["completed_checkpoints"] = [
        record for record in state["completed_checkpoints"]
        if record.get("name") != NAME
    ]
    current = roadmap(state)
    current["status"] = backing.ROADMAP_STATUS
    current["remaining"] = [
        backing.NEW_RECORDING_REMAINING if item == RECORDING_REMAINING else item
        for item in current["remaining"]
    ]
    current["project_controls"] = current["project_controls"].replace(
        PROJECT_CONTROLS_APPENDIX, "", 1,
    )
    current["verification"]["documentation"] = current["verification"][
        "documentation"].replace(DOCUMENTATION_APPENDIX, "", 1,
    )
    current["verification"].pop("browser_session_persistence", None)
    current["recording_workflow"].pop("browser_session_persistence", None)
    current["recording_workflow"]["status"] = backing.RECORD_WORKFLOW["status"]
    if current["status_history"] and current["status_history"][-1]["status"] == backing.ROADMAP_STATUS:
        current["status_history"].pop()
    return state


class ToneGridSessionStoreCheckpointTests(unittest.TestCase):
    def test_records_checkpoint_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(
            len(after["completed_checkpoints"]), len(before["completed_checkpoints"]) + 1,
        )
        updated = roadmap(after)
        self.assertEqual(updated["status"], STATUS)
        self.assertEqual(updated["verification"]["browser_session_persistence"], STATUS)
        self.assertIn(PROJECT_CONTROLS_APPENDIX, updated["project_controls"])
        self.assertIn(DOCUMENTATION_APPENDIX, updated["verification"]["documentation"])
        self.assertEqual(updated["recording_workflow"]["browser_session_persistence"], STATUS)
        self.assertIn(RECORDING_REMAINING, updated["remaining"])
        self.assertEqual(after["updated"], DATE)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        for key in (
            "current_checkpoint", "latest_audit", "continuation_cursor",
            "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(after["next_research"]), 19)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)

    def test_rejects_duplicate_or_conflicting_record(self) -> None:
        duplicate = build_updated_state(fixture_state())
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)
        conflicting = build_updated_state(fixture_state())
        conflicting["completed_checkpoints"][0]["status"] = "changed"
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)

    def test_rejects_missing_roadmap_changed_pin_or_queue(self) -> None:
        missing = fixture_state()
        missing["completed_checkpoints"] = [
            item for item in missing["completed_checkpoints"]
            if item.get("name") != backing.ROADMAP_NAME
        ]
        with self.assertRaises(ValueError):
            build_updated_state(missing)
        changed_source = fixture_state()
        roadmap(changed_source)["source_inventory"]["revision"] = "new-revision"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source)
        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

    def test_rejects_unreviewed_roadmap_status_or_recording_item(self) -> None:
        changed_status = fixture_state()
        roadmap(changed_status)["status"] = "new roadmap state"
        with self.assertRaises(ValueError):
            build_updated_state(changed_status)
        changed_remaining = fixture_state()
        roadmap(changed_remaining)["remaining"].remove(backing.NEW_RECORDING_REMAINING)
        with self.assertRaises(ValueError):
            build_updated_state(changed_remaining)


if __name__ == "__main__":
    unittest.main()
