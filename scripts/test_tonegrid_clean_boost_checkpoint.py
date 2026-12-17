#!/usr/bin/env python3
"""Regression tests for ToneGrid Clean Boost ledger recording."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_auto_wah_checkpoint import (
    CURRENT_CHECKPOINT,
    RECORD as AUTO_WAH_SEED,
)
from record_tonegrid_clean_boost_checkpoint import (
    DATE,
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    build_updated_text,
)
from record_tonegrid_guitar_graphic_eq_checkpoint import RECORD as GRAPHIC_EQ_SEED
from record_tonegrid_source_crosswalk_checkpoint import (
    RECORD as CROSSWALK_SEED,
    SOURCE_REVISION,
)
from record_tonegrid_studio_compressor_checkpoint import (
    RECORD as STUDIO_COMPRESSOR_SEED,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": DATE}
    roadmap = {
        "name": "ToneGrid full-source feature adoption roadmap",
        "source_inventory": {"revision": SOURCE_REVISION},
    }
    return {
        "updated": "2026-12-16",
        "completed_checkpoints": [
            copy.deepcopy(CROSSWALK_SEED),
            copy.deepcopy(AUTO_WAH_SEED),
            copy.deepcopy(STUDIO_COMPRESSOR_SEED),
            copy.deepcopy(GRAPHIC_EQ_SEED),
            roadmap,
        ],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_feature": "flagship queue"},
        "capability_audit_cursor": {"next_feature": "capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridCleanBoostCheckpointTests(unittest.TestCase):
    def test_adds_record_and_preserves_history_and_independent_queues(self) -> None:
        before = fixture_state()
        after = json.loads(build_updated_text(json.dumps(before, indent=2) + "\n"))

        self.assertEqual(after["updated"], DATE)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(after["completed_checkpoints"][1:], before["completed_checkpoints"])
        self.assertEqual(RECORD["source_revision"]["commit"], SOURCE_REVISION)
        self.assertEqual(RECORD["documented_controls"]["gain_db_entries"], [1, 2, 3, 4, 6, 8, 10, 12])
        self.assertIn("0 dB neutral default", RECORD["project_controls"])
        self.assertIn("0% incremental DSP load", RECORD["verification"]["performance_and_memory"])
        self.assertIn("decoded", RECORD["verification"]["float32_boundaries"])
        self.assertIn("silent transition blocks", RECORD["verification"]["browser_wasm"])
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        first = build_updated_text(json.dumps(fixture_state(), indent=2) + "\n")
        self.assertEqual(build_updated_text(first), first)

    def test_stale_state_or_duplicate_record_fails_closed(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "changed concurrently"
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(stale, indent=2) + "\n")

        changed_history = fixture_state()
        changed_history["completed_checkpoints"][0]["prior_qualification"] = "preserve"
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(changed_history, indent=2) + "\n")

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(duplicate, indent=2) + "\n")


if __name__ == "__main__":
    unittest.main()
