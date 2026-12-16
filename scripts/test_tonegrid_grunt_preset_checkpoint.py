#!/usr/bin/env python3
"""Regression tests for the Grunt Boost preset-v2 research-ledger entry."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_preset_v2_checkpoint as previous
from record_tonegrid_grunt_preset_checkpoint import (
    CHECKPOINT_STATUS,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    NAME,
    NEW_COMPLETED_COUNT,
    PROJECT_CONTROLS_APPENDIX,
    RECORD,
    STATUS_APPENDIX,
    build_updated_state,
)


def fixture_state() -> dict:
    from test_tonegrid_browser_preset_v2_checkpoint import fixture_state as prior_fixture

    return previous.build_updated_state(prior_fixture())


class ToneGridGruntPresetCheckpointTests(unittest.TestCase):
    def test_appends_and_preserves_independent_research_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        before_records = [
            item for item in before["completed_checkpoints"]
            if item.get("name") != previous.ROADMAP_NAME
        ]
        after_records = [
            item for item in after["completed_checkpoints"][1:]
            if item.get("name") != previous.ROADMAP_NAME
        ]
        self.assertEqual(after_records, before_records)
        before_roadmap = next(
            item for item in before["completed_checkpoints"]
            if item.get("name") == previous.ROADMAP_NAME
        )
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == previous.ROADMAP_NAME
        )
        self.assertEqual(
            roadmap["project_controls"],
            before_roadmap["project_controls"].rstrip() + PROJECT_CONTROLS_APPENDIX,
        )
        self.assertEqual(
            roadmap["status"], before_roadmap["status"].rstrip() + STATUS_APPENDIX,
        )
        self.assertTrue(roadmap["project_controls"].endswith(PROJECT_CONTROLS_APPENDIX))
        self.assertTrue(roadmap["status"].endswith(STATUS_APPENDIX))
        verification = roadmap["verification"]
        before_verification = before_roadmap["verification"]
        self.assertEqual(
            verification["native_browser_grunt_preset_v2"], CHECKPOINT_STATUS,
        )
        for key, value in before_verification.items():
            if key == "documentation":
                continue
            self.assertEqual(verification[key], value, key)
        self.assertTrue(verification["documentation"].endswith(DOCUMENTATION_APPENDIX))
        self.assertIn(NEW_COMPLETED_COUNT, verification["documentation"])
        self.assertEqual(after["updated"], "2026-12-16")
        for key in (
            "active_goal_checkpoints",
            "current_checkpoint",
            "latest_audit",
            "previous_checkpoint",
            "previous_checkpoint_commit",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_idempotent_and_rejects_a_changed_existing_record(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        altered = copy.deepcopy(once)
        altered["completed_checkpoints"][0]["status"] += " altered"
        with self.assertRaisesRegex(ValueError, "existing Grunt Boost"):
            build_updated_state(altered)

    def test_requires_prior_browser_v2_record(self) -> None:
        state = fixture_state()
        state["completed_checkpoints"] = [
            item for item in state["completed_checkpoints"]
            if item.get("name") != previous.NAME
        ]
        with self.assertRaisesRegex(ValueError, "browser preset-v2 checkpoint"):
            build_updated_state(state)

    def test_commit_hash_is_the_published_implementation(self) -> None:
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)


if __name__ == "__main__":
    unittest.main()
