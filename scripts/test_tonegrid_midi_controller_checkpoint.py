#!/usr/bin/env python3
"""Regression guards for the platform-neutral MIDI core research ledger."""

from __future__ import annotations

import copy
import json
import unittest

import record_tonegrid_paired_session_recorder_checkpoint as paired
from record_tonegrid_midi_controller_checkpoint import (
    DATE,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    MULTIFX_STATUS,
    NAME,
    NEXT_STEP,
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
    inventory = roadmap["source_inventory"]
    midi_scope = inventory["midi_controller_scope"]
    midi_scope.pop("multifx_status", None)
    midi_scope.pop("next_step", None)
    roadmap["project_controls"] = roadmap["project_controls"].replace(
        PROJECT_CONTROLS_APPENDIX, "", 1,
    )
    roadmap["verification"]["documentation"] = roadmap["verification"]["documentation"].replace(
        DOCUMENTATION_APPENDIX, "", 1,
    )
    roadmap["verification"].pop("platform_neutral_midi_core", None)
    history = roadmap["status_history"]
    if roadmap["status"] == STATUS and history and history[-1].get("date") == DATE:
        roadmap["status"] = history.pop()["status"]
    return state


class ToneGridMidiControllerCheckpointTests(unittest.TestCase):
    def test_adds_record_and_preserves_source_cursors_and_research_queue(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(len(after["completed_checkpoints"]), len(before["completed_checkpoints"]) + 1)
        before_roadmap = copy.deepcopy(paired.processed_only.v3.roadmap(before))
        after_roadmap = copy.deepcopy(paired.processed_only.v3.roadmap(after))
        for roadmap in (before_roadmap, after_roadmap):
            scope = roadmap["source_inventory"]["midi_controller_scope"]
            scope.pop("multifx_status", None)
            scope.pop("next_step", None)
            roadmap["project_controls"] = roadmap["project_controls"].replace(
                PROJECT_CONTROLS_APPENDIX, "", 1,
            )
            roadmap["verification"]["documentation"] = roadmap["verification"]["documentation"].replace(
                DOCUMENTATION_APPENDIX, "", 1,
            )
            roadmap["verification"].pop("platform_neutral_midi_core", None)
            history = roadmap["status_history"]
            if roadmap["status"] == STATUS and history and history[-1].get("date") == DATE:
                roadmap["status"] = history.pop()["status"]
        self.assertEqual(after_roadmap, before_roadmap)
        previous_records = [
            item for item in before["completed_checkpoints"]
            if item.get("name") != paired.ROADMAP_NAME
        ]
        updated_records = [
            item for item in after["completed_checkpoints"]
            if item.get("name") not in (NAME, paired.ROADMAP_NAME)
        ]
        self.assertEqual(updated_records, previous_records)
        roadmap = paired.processed_only.v3.roadmap(after)
        midi_scope = roadmap["source_inventory"]["midi_controller_scope"]
        self.assertEqual(midi_scope["multifx_status"], MULTIFX_STATUS)
        self.assertEqual(midi_scope["next_step"], NEXT_STEP)
        self.assertIn(PROJECT_CONTROLS_APPENDIX, roadmap["project_controls"])
        self.assertIn(DOCUMENTATION_APPENDIX, roadmap["verification"]["documentation"])
        self.assertEqual(roadmap["verification"]["platform_neutral_midi_core"], STATUS)
        self.assertEqual(roadmap["status"], STATUS)
        self.assertEqual(after["updated"], DATE)
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(after["next_research"]), 19)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)

    def test_update_is_idempotent_and_does_not_rewrite_later_source_state(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        later = copy.deepcopy(once)
        roadmap = paired.processed_only.v3.roadmap(later)
        roadmap["status"] = "later independent source refresh"
        roadmap["project_controls"] += " Later independent control."
        roadmap["source_inventory"]["revision"] = "later-revision"
        later["next_research"].append({"id": "independent-new-item"})
        self.assertEqual(build_updated_state(later), later)

    def test_rejects_changed_source_queue_or_cursor_before_first_apply(self) -> None:
        changed_source = fixture_state()
        scope = paired.processed_only.v3.roadmap(changed_source)["source_inventory"]["midi_controller_scope"]
        scope["control_change"] = "changed"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

        missing_cursor = fixture_state()
        missing_cursor.pop("continuation_cursor")
        with self.assertRaises(ValueError):
            build_updated_state(missing_cursor)


if __name__ == "__main__":
    unittest.main()
