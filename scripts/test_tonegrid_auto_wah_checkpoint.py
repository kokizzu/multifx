#!/usr/bin/env python3
"""Regression tests for the ToneGrid Auto Wah checkpoint recorder."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_auto_wah_checkpoint import (
    CURRENT_CHECKPOINT,
    CROSSWALK_NAME,
    DATE,
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    SOURCE_REVISION,
    build_updated_text,
    validate_crosswalk_after,
)
from record_tonegrid_source_crosswalk_checkpoint import RECORD as CROSSWALK_SEED


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-16"}
    roadmap = {
        "name": "ToneGrid full-source feature adoption roadmap",
        "source_inventory": {"revision": SOURCE_REVISION},
    }
    return {
        "updated": "2026-12-16",
        "completed_checkpoints": [copy.deepcopy(CROSSWALK_SEED), roadmap],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_feature": "flagship queue"},
        "capability_audit_cursor": {"next_feature": "capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridAutoWahCheckpointTests(unittest.TestCase):
    def test_records_implementation_and_updates_only_its_source_crosswalk_row(self) -> None:
        before = fixture_state()
        before_text = json.dumps(before, ensure_ascii=False, indent=2) + "\n"
        after_text = build_updated_text(before_text)
        after = json.loads(after_text)

        self.assertEqual(after["updated"], DATE)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(after["completed_checkpoints"][1], before["completed_checkpoints"][0])
        self.assertEqual(after["completed_checkpoints"][2], before["completed_checkpoints"][1])
        crosswalk = next(r for r in after["completed_checkpoints"] if r["name"] == CROSSWALK_NAME)
        prior = before["completed_checkpoints"][0]
        self.assertEqual(crosswalk, prior)
        self.assertIn("Auto Wah implementation item", RECORD["supersedes"])
        self.assertEqual(crosswalk["official_sources"], prior["official_sources"])
        self.assertEqual(crosswalk["qualification"], prior["qualification"])
        self.assertEqual(
            crosswalk["preset_banks"]["auto_wah_voices"],
            prior["preset_banks"]["auto_wah_voices"],
        )
        validate_crosswalk_after(after)
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        first = build_updated_text(json.dumps(fixture_state(), indent=2) + "\n")
        self.assertEqual(build_updated_text(first), first)

    def test_stale_or_inconsistent_state_fails_closed(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "changed concurrently"
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(stale, indent=2) + "\n")

        changed = fixture_state()
        changed["completed_checkpoints"][1]["prior_qualification"] = "preserve this older note"
        preserved = json.loads(
            build_updated_text(json.dumps(changed, indent=2) + "\n")
        )
        self.assertEqual(preserved["completed_checkpoints"][2]["prior_qualification"],
                         "preserve this older note")

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(duplicate, indent=2) + "\n")


if __name__ == "__main__":
    unittest.main()
