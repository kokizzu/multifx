#!/usr/bin/env python3
"""Regression tests for the Studio Compressor checkpoint recorder."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_auto_wah_checkpoint import (
    CURRENT_CHECKPOINT,
    RECORD as AUTO_WAH_SEED,
)
from record_tonegrid_studio_compressor_checkpoint import (
    AUTO_WAH_NAME,
    CROSSWALK_NAME,
    DATE,
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    build_updated_text,
)
from record_tonegrid_source_crosswalk_checkpoint import (
    RECORD as CROSSWALK_SEED,
    SOURCE_REVISION,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-16"}
    roadmap = {
        "name": "ToneGrid full-source feature adoption roadmap",
        "source_inventory": {"revision": SOURCE_REVISION},
    }
    return {
        "updated": "2026-12-16",
        "completed_checkpoints": [
            copy.deepcopy(CROSSWALK_SEED),
            copy.deepcopy(AUTO_WAH_SEED),
            roadmap,
        ],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_feature": "flagship queue"},
        "capability_audit_cursor": {"next_feature": "capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridStudioCompressorCheckpointTests(unittest.TestCase):
    def test_adds_checkpoint_and_preserves_history_and_cursors(self) -> None:
        before = fixture_state()
        after = json.loads(build_updated_text(json.dumps(before, indent=2) + "\n"))

        self.assertEqual(after["updated"], DATE)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(after["completed_checkpoints"][1], before["completed_checkpoints"][0])
        self.assertEqual(after["completed_checkpoints"][2], before["completed_checkpoints"][1])
        self.assertEqual(CROSSWALK_NAME, CROSSWALK_SEED["name"])
        self.assertEqual(AUTO_WAH_NAME, AUTO_WAH_SEED["name"])
        self.assertEqual(RECORD["source_revision"]["commit"], SOURCE_REVISION)
        self.assertEqual(len(RECORD["remaining"]), 5)
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        first = build_updated_text(json.dumps(fixture_state(), indent=2) + "\n")
        self.assertEqual(build_updated_text(first), first)

    def test_stale_conflicting_or_duplicate_state_fails_closed(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "changed concurrently"
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(stale, indent=2) + "\n")

        changed_history = fixture_state()
        changed_history["completed_checkpoints"][0]["prior_qualification"] = "preserve"
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(changed_history, indent=2) + "\n")

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend(
            [copy.deepcopy(RECORD), copy.deepcopy(RECORD)]
        )
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(duplicate, indent=2) + "\n")


if __name__ == "__main__":
    unittest.main()
