#!/usr/bin/env python3
"""Tests for the guarded native ToneGrid Stereo Spread ledger update."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_source_crosswalk_checkpoint import (
    CURRENT_CHECKPOINT,
    RECORD as CROSSWALK_RECORD,
    SOURCE_REVISION,
    SOURCE_TREE,
)
from record_tonegrid_native_spread_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    build_updated_text,
    checkpoint,
    validate_updated,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-18"}
    placement = {"evidence": "preserve the exact prior placement audit"}
    roadmap = {
        "name": "ToneGrid full-source feature adoption roadmap",
        "source_inventory": {"revision": SOURCE_REVISION, "tree": SOURCE_TREE},
        "separate_postchain_output_gap": {
            "status": "tracked_open",
            "current_multifx": "Native v5 and browser v12 before Spread.",
            "gap": "Native Spread, browser Spread, per-NAM Tone Tilt, Android.",
            "native_dattorro_checkpoint": {"implementation_commit": "dattorro"},
            "spring_checkpoint": {"implementation_commit": "spring"},
            "placement_audit": copy.deepcopy(placement),
        },
    }
    return {
        "updated": "2026-12-18",
        "completed_checkpoints": [copy.deepcopy(CROSSWALK_RECORD), roadmap],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_device": "Line 6 Helix Stadium XL"},
        "capability_audit_cursor": {"next_feature": "capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridNativeSpreadCheckpointTests(unittest.TestCase):
    def test_records_published_native_route_and_preserves_other_state(self) -> None:
        before = fixture_state()
        after = json.loads(build_updated_text(json.dumps(before, indent=2) + "\n"))
        roadmap = next(
            row for row in after["completed_checkpoints"]
            if row["name"] == "ToneGrid full-source feature adoption roadmap"
        )
        gap = roadmap["separate_postchain_output_gap"]

        self.assertEqual(after["updated"], RECORD["date"])
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(RECORD["name"], NAME)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["source_revision"], {"commit": SOURCE_REVISION, "tree": SOURCE_TREE})
        self.assertEqual(gap["native_spread_checkpoint"], checkpoint())
        self.assertIn("browser/WASM", gap["gap"])
        self.assertIn("per-NAM Tone Tilt", gap["gap"])
        self.assertEqual(
            gap["placement_audit"],
            before["completed_checkpoints"][1]["separate_postchain_output_gap"]["placement_audit"],
        )
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        validate_updated(after)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_text(json.dumps(fixture_state(), indent=2) + "\n")
        self.assertEqual(build_updated_text(once), once)

    def test_rejects_changed_pin_duplicate_record_or_conflicting_checkpoint(self) -> None:
        changed_pin = fixture_state()
        changed_pin["completed_checkpoints"][1]["source_inventory"]["tree"] = "other"
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(changed_pin))

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(duplicate))

        conflicting = fixture_state()
        conflicting["completed_checkpoints"][1]["separate_postchain_output_gap"][
            "native_spread_checkpoint"
        ] = {"implementation_commit": "another commit"}
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(conflicting))


if __name__ == "__main__":
    unittest.main()
