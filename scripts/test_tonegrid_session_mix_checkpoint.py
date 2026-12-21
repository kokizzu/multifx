#!/usr/bin/env python3
"""Regression tests for the guarded browser session-mix research record."""

from __future__ import annotations

import copy
import json
import unittest

import record_tonegrid_session_manifest_checkpoint as manifest
from record_tonegrid_session_mix_checkpoint import (
    DATE,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    NAME,
    PROJECT_CONTROLS_APPENDIX,
    RECORD,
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
    source_roadmap = roadmap(state)
    source_roadmap["project_controls"] = source_roadmap["project_controls"].replace(
        PROJECT_CONTROLS_APPENDIX, "", 1,
    )
    source_roadmap["verification"]["documentation"] = source_roadmap[
        "verification"]["documentation"].replace(DOCUMENTATION_APPENDIX, "", 1)
    source_roadmap["verification"].pop("browser_session_mix", None)
    if source_roadmap["status"] == STATUS and source_roadmap["status_history"]:
        source_roadmap["status"] = source_roadmap["status_history"].pop()["status"]
    return state


class ToneGridSessionMixCheckpointTests(unittest.TestCase):
    def test_records_mix_and_preserves_independent_research_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(
            len(after["completed_checkpoints"]), len(before["completed_checkpoints"]) + 1,
        )
        after_roadmap = roadmap(after)
        self.assertIn(PROJECT_CONTROLS_APPENDIX, after_roadmap["project_controls"])
        self.assertIn(
            DOCUMENTATION_APPENDIX, after_roadmap["verification"]["documentation"],
        )
        self.assertEqual(after_roadmap["verification"]["browser_session_mix"], STATUS)
        self.assertEqual(after_roadmap["status"], STATUS)
        self.assertEqual(after["updated"], DATE)
        for key in (
            "current_checkpoint", "latest_audit", "continuation_cursor",
            "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(after["next_research"]), 19)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)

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

    def test_rejects_missing_roadmap_changed_source_or_queue(self) -> None:
        missing = fixture_state()
        missing["completed_checkpoints"] = [
            record for record in missing["completed_checkpoints"]
            if record.get("name") != "ToneGrid full-source feature adoption roadmap"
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


if __name__ == "__main__":
    unittest.main()
