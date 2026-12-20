#!/usr/bin/env python3
"""Regression tests for the guarded append-only ToneGrid DSP crosswalk ledger."""

from __future__ import annotations

import copy
import json
import re
import textwrap
import unittest

from record_tonegrid_source_crosswalk_checkpoint import (
    CURRENT_CHECKPOINT,
    DATE,
    DOC_BASE_COMMIT,
    GRAPHIC_EQ_PRESETS,
    NAME,
    OUTPUT_DSP,
    PEDAL_SLOTS,
    RECORD,
    SOURCE_REVISION,
    STUDIO_COMP_PRESETS,
    AUTO_WAH_PRESETS,
    build_updated_text,
    find_array_bounds,
    has_matching_record,
    validate_guard_state,
)


def fixture_state() -> dict:
    current = {"name": CURRENT_CHECKPOINT, "date": "2026-12-16"}
    roadmap = {
        "name": "ToneGrid full-source feature adoption roadmap",
        "source_inventory": {"revision": SOURCE_REVISION},
    }
    return {
        "updated": "2026-12-16",
        "completed_checkpoints": [copy.deepcopy(roadmap), {"name": "older record"}],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_feature": "flagship queue"},
        "capability_audit_cursor": {"next_feature": "capability queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridSourceCrosswalkCheckpointTests(unittest.TestCase):
    def test_inventory_covers_all_pedal_ids_banks_and_output_families(self) -> None:
        self.assertEqual(len(PEDAL_SLOTS), 13)
        self.assertEqual({row["audio_order"] for row in PEDAL_SLOTS}, set(range(1, 14)))
        self.assertEqual({row["persistent_id"] for row in PEDAL_SLOTS}, set(range(13)))
        self.assertEqual(len(OUTPUT_DSP), 8)
        self.assertEqual(len(AUTO_WAH_PRESETS), 8)
        self.assertEqual(len(STUDIO_COMP_PRESETS), 8)
        self.assertEqual(len(GRAPHIC_EQ_PRESETS), 8)
        self.assertEqual(RECORD["named_nam_assets"]["models"].__len__(), 9)
        self.assertIn("Dattorro", RECORD["reverb_mode_crosswalk"]["implementation_gap"])
        self.assertEqual(RECORD["source_revision"]["commit"], SOURCE_REVISION)
        self.assertEqual(DOC_BASE_COMMIT, "c44f25644cf46910d78384ecec5edeb9fe3fbc94")

    def test_insert_preserves_original_json_format_history_cursors_and_queue(self) -> None:
        before_state = fixture_state()
        before = json.dumps(before_state, indent=2) + "\n"
        after = build_updated_text(before)
        after_state = json.loads(after)

        self.assertEqual(after_state["updated"], DATE)
        self.assertEqual(after_state["completed_checkpoints"][0], RECORD)
        self.assertEqual(after_state["completed_checkpoints"][1:], before_state["completed_checkpoints"])
        for key in (
            "active_goal_checkpoints",
            "current_checkpoint",
            "latest_audit",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after_state[key], before_state[key], key)

        expected = re.sub(
            r'(?m)^(  "updated"\s*:\s*)"[^"]*"',
            rf'\g<1>"{DATE}"',
            before,
            count=1,
        )
        opening, _ = find_array_bounds(expected, "completed_checkpoints")
        serialized = textwrap.indent(json.dumps(RECORD, ensure_ascii=False, indent=2), "    ")
        expected = expected[:opening + 1] + "\n" + serialized + "," + expected[opening + 1:]
        self.assertEqual(after, expected)

    def test_is_idempotent_and_rejects_stale_or_duplicate_state(self) -> None:
        first = build_updated_text(json.dumps(fixture_state(), indent=2) + "\n")
        self.assertEqual(build_updated_text(first), first)
        self.assertTrue(has_matching_record(json.loads(first)))

        additive = json.loads(first)
        recorded = next(item for item in additive["completed_checkpoints"] if item["name"] == NAME)
        recorded["source_revision"]["verified_at"] = "later metadata"
        self.assertTrue(has_matching_record(additive))

        advanced = fixture_state()
        advanced_name = "later independent checkpoint"
        advanced["current_checkpoint"]["name"] = advanced_name
        advanced["latest_audit"]["name"] = advanced_name
        validate_guard_state(advanced)

        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "changed concurrently"
        with self.assertRaises(ValueError):
            validate_guard_state(stale)

        wrong_queue = fixture_state()
        wrong_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            validate_guard_state(wrong_queue)

        duplicate = json.loads(first)
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            has_matching_record(duplicate)

        changed_record = json.loads(first)
        next(item for item in changed_record["completed_checkpoints"] if item["name"] == NAME)["status"] = "edited"
        with self.assertRaises(ValueError):
            has_matching_record(changed_record)


if __name__ == "__main__":
    unittest.main()
