#!/usr/bin/env python3
"""Tests for the guarded ToneGrid source-placement ledger update."""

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
from record_tonegrid_placement_audit_checkpoint import (
    NAME,
    RECORD,
    build_updated_text,
    validate_updated,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-17"}
    roadmap = {
        "name": "ToneGrid full-source feature adoption roadmap",
        "source_inventory": {"revision": SOURCE_REVISION, "tree": SOURCE_TREE},
        "separate_postchain_output_gap": {
            "status": "tracked_open",
            "current_multifx": "Output routes are partially published.",
            "gap": "Spring, Tone Tilt, ADT, and Android remain.",
            "native_dattorro_checkpoint": {"implementation_commit": "published-dattorro"},
            "spring_checkpoint": {"implementation_commit": "published-spring"},
        },
    }
    return {
        "updated": "2026-12-17",
        "completed_checkpoints": [copy.deepcopy(CROSSWALK_RECORD), roadmap],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_device": "Line 6 Helix Stadium XL"},
        "capability_audit_cursor": {"next_feature": "capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridPlacementAuditTests(unittest.TestCase):
    def test_corrects_placement_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = json.loads(build_updated_text(json.dumps(before, indent=2) + "\n"))
        roadmap = next(
            row for row in after["completed_checkpoints"]
            if row["name"] == "ToneGrid full-source feature adoption roadmap"
        )
        gap = roadmap["separate_postchain_output_gap"]
        audit = gap["placement_audit"]

        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(RECORD["name"], NAME)
        self.assertEqual(RECORD["source_revision"], {"commit": SOURCE_REVISION, "tree": SOURCE_TREE})
        self.assertEqual(RECORD["source_files"]["pedalboard"]["blob"], "810f94b3039804ca0ef2e0da58cece329a126eda")
        self.assertIn("not a separate post-chain node", audit["source_placement"]["tone_tilt"])
        self.assertIn("separate SpreadNode", audit["source_placement"]["stereo_spread"])
        self.assertIn("per-NAM Tone Tilt", gap["gap"])
        self.assertIn("separate ADT Stereo Spread", gap["gap"])
        self.assertIn("decoded once", gap["current_multifx"])
        self.assertEqual(gap["native_dattorro_checkpoint"], before["completed_checkpoints"][1]["separate_postchain_output_gap"]["native_dattorro_checkpoint"])
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        validate_updated(after)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_text(json.dumps(fixture_state(), indent=2) + "\n")
        self.assertEqual(build_updated_text(once), once)

    def test_rejects_source_drift_or_corrupt_queue(self) -> None:
        bad_source = fixture_state()
        bad_source["completed_checkpoints"][1]["source_inventory"]["tree"] = "other-tree"
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(bad_source))

        bad_queue = fixture_state()
        bad_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(bad_queue))

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(duplicate))


if __name__ == "__main__":
    unittest.main()
