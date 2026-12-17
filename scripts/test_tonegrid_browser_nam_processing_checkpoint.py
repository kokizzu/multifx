#!/usr/bin/env python3
"""Guard tests for the production browser NAM research-state update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_browser_nam_processing_checkpoint import (
    CURRENT_CHECKPOINT,
    IMPLEMENTATION_COMMIT,
    NAME,
    NEW_PENDING,
    OLD_PENDING,
    RECORD,
    ROADMAP_NAME,
    build_updated_state,
)


def fixture_state() -> dict:
    old_status = "prior full-source roadmap status"
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [OLD_PENDING, "complete the 13-slot graph"],
        "project_controls": "Feature summary. " +
            "Browser/WASM asset/controller loading and Android app integration remain open.",
        "status": old_status,
        "status_history": [],
        "verification": {
            "browser_nam_playback": None,
            "documentation": "Earlier note: browser/WASM routing and persisted NAM preset slots remain open.",
        },
    }
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-16"}
    return {
        "updated": "2026-12-17",
        "completed_checkpoints": [copy.deepcopy(roadmap)],
        "active_goal_checkpoints": [{"name": "unmodified active goal"}],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next": "Fractal"},
        "capability_audit_cursor": {"next": "separate queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class BrowserNamProcessingCheckpointTests(unittest.TestCase):
    def test_appends_record_and_narrows_only_the_browser_nam_gate(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(len(after["completed_checkpoints"]), 2)
        updated_roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertNotIn(OLD_PENDING, updated_roadmap["remaining"])
        self.assertEqual(updated_roadmap["remaining"][0], NEW_PENDING)
        self.assertEqual(updated_roadmap["status_history"], ["prior full-source roadmap status"])
        self.assertEqual(
            updated_roadmap["verification"]["browser_nam_playback"], RECORD["status"]
        )
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in once["completed_checkpoints"]), 1
        )

    def test_fails_closed_for_stale_cursors_or_missing_original_gate(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "different cursor"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        missing = fixture_state()
        missing["completed_checkpoints"][0]["remaining"] = ["different pending work"]
        with self.assertRaises(ValueError):
            build_updated_state(missing)

    def test_fails_closed_for_duplicate_checkpoint_or_source_text(self) -> None:
        duplicate = build_updated_state(fixture_state())
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        stale_text = fixture_state()
        stale_text["completed_checkpoints"][0]["verification"]["documentation"] = "changed"
        with self.assertRaises(ValueError):
            build_updated_state(stale_text)


if __name__ == "__main__":
    unittest.main()
