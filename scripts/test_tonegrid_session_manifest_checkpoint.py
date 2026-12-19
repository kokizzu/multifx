#!/usr/bin/env python3
"""Regression tests for the local paired-session manifest ledger."""

from __future__ import annotations

import copy
import json
import unittest

import record_tonegrid_paired_session_recorder_checkpoint as paired
from record_tonegrid_session_manifest_checkpoint import (
    DATE,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    NAME,
    PROJECT_CONTROLS_APPENDIX,
    RECORD,
    STATUS,
    build_updated_state,
)


def fixture_state() -> dict:
    state = json.loads(paired.STATE_PATH.read_text(encoding="utf-8"))
    state["completed_checkpoints"] = [
        item for item in state["completed_checkpoints"] if item.get("name") != NAME
    ]
    roadmap = paired.processed_only.v3.roadmap(state)
    roadmap["project_controls"] = roadmap["project_controls"].replace(
        PROJECT_CONTROLS_APPENDIX, "", 1,
    )
    roadmap["verification"]["documentation"] = roadmap["verification"]["documentation"].replace(
        DOCUMENTATION_APPENDIX, "", 1,
    )
    roadmap["verification"].pop("browser_session_recorder_manifest", None)
    history = roadmap["status_history"]
    if roadmap["status"] == STATUS and history and history[-1].get("date") == DATE:
        roadmap["status"] = history.pop()["status"]
    return state


class ToneGridSessionManifestCheckpointTests(unittest.TestCase):
    def test_adds_manifest_record_and_preserves_prior_state_and_queues(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(len(after["completed_checkpoints"]), len(before["completed_checkpoints"]) + 1)
        previous = paired.matching_record(before)
        self.assertIsNotNone(previous)
        self.assertEqual(paired.matching_record(after), previous)
        roadmap = paired.processed_only.v3.roadmap(after)
        self.assertIn(PROJECT_CONTROLS_APPENDIX, roadmap["project_controls"])
        self.assertIn(DOCUMENTATION_APPENDIX, roadmap["verification"]["documentation"])
        self.assertEqual(roadmap["verification"]["browser_session_recorder_manifest"], STATUS)
        self.assertEqual(roadmap["status"], STATUS)
        self.assertEqual(after["updated"], DATE)
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(after["next_research"]), 19)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)

    def test_update_is_idempotent_and_does_not_refresh_a_later_roadmap(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        later = copy.deepcopy(once)
        roadmap = paired.processed_only.v3.roadmap(later)
        roadmap["status"] = "later source refresh"
        roadmap["project_controls"] += " Later independent control."
        roadmap["source_inventory"]["revision"] = "later-revision"
        later["next_research"].append({"id": "new-independent-item"})
        self.assertEqual(build_updated_state(later), later)

    def test_rejects_missing_prior_record_changed_source_or_queue(self) -> None:
        missing = fixture_state()
        missing["completed_checkpoints"] = [
            item for item in missing["completed_checkpoints"]
            if item.get("name") != paired.NAME
        ]
        with self.assertRaises(ValueError):
            build_updated_state(missing)

        changed_source = fixture_state()
        paired.processed_only.v3.roadmap(changed_source)["source_inventory"]["revision"] = "other"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)


if __name__ == "__main__":
    unittest.main()
