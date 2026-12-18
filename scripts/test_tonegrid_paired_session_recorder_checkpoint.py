#!/usr/bin/env python3
"""Regression guards for the paired ToneGrid browser recorder ledger."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_paired_session_recorder_checkpoint import (
    DATE,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    NAME,
    PROJECT_CONTROLS_APPENDIX,
    RECORD,
    ROADMAP_NAME,
    STATUS,
    build_updated_state,
    matching_record,
)
import record_tonegrid_session_recorder_checkpoint as processed_only


def fixture_state() -> dict:
    state = json.loads(processed_only.STATE_PATH.read_text(encoding="utf-8"))
    paired = matching_record(state)
    if paired is None:
        return state
    state["completed_checkpoints"].remove(paired)
    roadmap = processed_only.v3.roadmap(state)
    roadmap["project_controls"] = roadmap["project_controls"].replace(
        PROJECT_CONTROLS_APPENDIX,
        processed_only.PROJECT_CONTROLS_APPENDIX,
        1,
    )
    roadmap["verification"]["documentation"] = roadmap["verification"]["documentation"].replace(
        DOCUMENTATION_APPENDIX,
        processed_only.DOCUMENTATION_APPENDIX,
        1,
    )
    roadmap["verification"].pop("browser_session_recorder_paired")
    history = roadmap["status_history"]
    if roadmap["status"] == STATUS and history and history[-1].get("date") == DATE:
        roadmap["status"] = history.pop()["status"]
    return state


class ToneGridPairedSessionRecorderCheckpointTests(unittest.TestCase):
    def test_appends_exact_published_record_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(len(after["completed_checkpoints"]), len(before["completed_checkpoints"]) + 1)
        before_prior = next(
            item for item in before["completed_checkpoints"]
            if item.get("name") == processed_only.NAME
        )
        after_prior = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == processed_only.NAME
        )
        self.assertEqual(after_prior, before_prior)
        roadmap = processed_only.v3.roadmap(after)
        self.assertEqual(roadmap["name"], ROADMAP_NAME)
        self.assertIn(PROJECT_CONTROLS_APPENDIX, roadmap["project_controls"])
        self.assertEqual(roadmap["verification"]["browser_session_recorder_paired"], STATUS)
        self.assertIn(DOCUMENTATION_APPENDIX, roadmap["verification"]["documentation"])
        self.assertEqual(roadmap["status"], STATUS)
        self.assertEqual(after["updated"], DATE)
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "previous_checkpoint", "previous_checkpoint_commit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(after["next_research"]), 19)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)

    def test_apply_is_idempotent_and_keeps_processed_only_record_immutable(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(matching_record(once), RECORD)
        old = next(
            item for item in once["completed_checkpoints"]
            if item.get("name") == processed_only.NAME
        )
        self.assertEqual(old["implementation_commit"], processed_only.IMPLEMENTATION_COMMIT)
        self.assertEqual(
            sum(item.get("name") == NAME for item in once["completed_checkpoints"]), 1
        )

        later = copy.deepcopy(once)
        roadmap = processed_only.v3.roadmap(later)
        roadmap["status"] = "later source roadmap refresh"
        roadmap["project_controls"] += " Later independently published control."
        roadmap["verification"]["documentation"] += " Later docs verification."
        roadmap["source_inventory"]["revision"] = "later-source-revision"
        later["next_research"].append({"id": "new-independent-research"})
        self.assertEqual(build_updated_state(later), later)

    def test_rejects_changed_source_queue_or_existing_checkpoint(self) -> None:
        changed_source = fixture_state()
        processed_only.v3.roadmap(changed_source)["source_inventory"]["revision"] = "other"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

        changed_record = fixture_state()
        old = next(
            item for item in changed_record["completed_checkpoints"]
            if item.get("name") == processed_only.NAME
        )
        old["implementation_commit"] = "0" * 40
        with self.assertRaises(ValueError):
            build_updated_state(changed_record)

    def test_rejects_partial_summary_or_conflicting_duplicate(self) -> None:
        changed = fixture_state()
        roadmap = processed_only.v3.roadmap(changed)
        roadmap["project_controls"] = roadmap["project_controls"].replace(
            processed_only.PROJECT_CONTROLS_APPENDIX,
            processed_only.PROJECT_CONTROLS_APPENDIX[:-3],
        )
        with self.assertRaises(ValueError):
            build_updated_state(changed)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].append({**copy.deepcopy(RECORD), "status": "other"})
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)


if __name__ == "__main__":
    unittest.main()
