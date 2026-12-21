#!/usr/bin/env python3
"""Tests for the guarded native ToneGrid preset-share checkpoint."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_full_source_checkpoint as full_source
from record_tonegrid_native_preset_share_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    build_updated_state,
    matching_record,
    records,
)
from test_tonegrid_full_source_checkpoint import fixture_state


class ToneGridNativePresetShareCheckpointTests(unittest.TestCase):
    def base_state(self) -> dict[str, object]:
        return full_source.build_updated_state(fixture_state())

    def test_prepends_one_native_record_and_preserves_both_queues(self) -> None:
        before = self.base_state()
        after = build_updated_state(before)
        self.assertEqual(records(after)[0], RECORD)
        self.assertEqual(len(records(after)), len(records(before)) + 1)
        self.assertEqual(after["next_research"], before["next_research"])
        self.assertEqual(len(after["next_research"]), 19)
        for key in (
            "current_checkpoint", "latest_audit", "continuation_cursor",
            "capability_audit_cursor",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertIn("mail application", RECORD["source_behavior"])
        self.assertIn("No ToneGrid code or content was copied", RECORD["qualification"])

    def test_update_is_idempotent_and_prior_record_remains_valid(self) -> None:
        once = build_updated_state(self.base_state())
        self.assertEqual(build_updated_state(once), once)
        self.assertIsNotNone(matching_record(once))
        self.assertTrue(full_source.build_updated_state(once) == once)

    def test_preserves_advanced_cursors_and_rejects_queue_or_record_conflicts(self) -> None:
        changed = self.base_state()
        changed["current_checkpoint"] = {"name": "concurrent checkpoint"}
        changed["latest_audit"] = {"name": "new audit"}
        advanced = build_updated_state(changed)
        self.assertEqual(advanced["current_checkpoint"], changed["current_checkpoint"])
        self.assertEqual(advanced["latest_audit"], changed["latest_audit"])
        self.assertEqual(advanced["continuation_cursor"], changed["continuation_cursor"])
        self.assertEqual(advanced["capability_audit_cursor"], changed["capability_audit_cursor"])

        changed = self.base_state()
        changed["next_research"] = changed["next_research"][:-1]
        with self.assertRaises(ValueError):
            build_updated_state(changed)

        duplicate = build_updated_state(self.base_state())
        records(duplicate).append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            matching_record(duplicate)

        conflicting = self.base_state()
        records(conflicting).insert(0, {**RECORD, "status": "changed"})
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)


if __name__ == "__main__":
    unittest.main()
