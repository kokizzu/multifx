#!/usr/bin/env python3
"""Regression tests for the guarded MBC Mix research ledger update."""

from __future__ import annotations

import copy
import unittest

from record_mbc_mix_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    PREVIOUS_NAME,
    RECORD,
    update_state,
    verify_state,
)


def fixture_state() -> dict[str, object]:
    previous = {
        "name": PREVIOUS_NAME,
        "date": "2026-12-19",
        "category": "Dynamics / browser scene persistence",
    }
    return {
        "updated": "2026-12-19",
        "current_checkpoint": copy.deepcopy(previous),
        "latest_audit": copy.deepcopy(previous),
        "completed_checkpoints": [copy.deepcopy(previous)],
        "active_goal_checkpoints": [copy.deepcopy(previous)],
        "previous_checkpoint_commit": "e1dce1719167318c9cfa3a65bca5a5badb5b556c",
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
        "continuation_cursor": {"next_device": "Line 6 Helix Stadium XL"},
        "capability_audit_cursor": {"next_device": "Fractal FM9 Mark II Turbo"},
    }


class MbcMixCheckpointTests(unittest.TestCase):
    def test_records_published_checkpoint_and_preserves_queues_and_cursors(self) -> None:
        before = fixture_state()
        after = update_state(before)
        verify_state(after)

        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["active_goal_checkpoints"][0], RECORD)
        self.assertEqual(after["previous_checkpoint"], before["current_checkpoint"])
        self.assertEqual(after["previous_checkpoint_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(after["next_research"], before["next_research"])
        self.assertEqual(after["continuation_cursor"], before["continuation_cursor"])
        self.assertEqual(after["capability_audit_cursor"], before["capability_audit_cursor"])
        self.assertEqual(len(after["completed_checkpoints"]), 2)

    def test_rejects_changed_checkpoint_queue_commit_and_duplicates(self) -> None:
        changed = fixture_state()
        changed["current_checkpoint"]["name"] = "a newer checkpoint"
        with self.assertRaises(ValueError):
            update_state(changed)

        changed = fixture_state()
        changed["latest_audit"]["name"] = "a newer audit"
        with self.assertRaises(ValueError):
            update_state(changed)

        changed = fixture_state()
        changed["previous_checkpoint_commit"] = "unexpected commit"
        with self.assertRaises(ValueError):
            update_state(changed)

        changed = fixture_state()
        changed["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            update_state(changed)

        changed = fixture_state()
        changed["next_research"].pop()
        with self.assertRaises(ValueError):
            update_state(changed)

    def test_input_is_unchanged_and_record_captures_versions_cpu_and_boundary(self) -> None:
        before = fixture_state()
        original = copy.deepcopy(before)
        update_state(before)
        self.assertEqual(before, original)

        self.assertEqual(RECORD["project_controls"]["native_preset_schema"], 9)
        self.assertEqual(RECORD["project_controls"]["browser_scene_schema"], 15)
        verification = RECORD["verification"]
        self.assertIn("0.5025/", verification["cpu_memory_latency"])
        self.assertIn("2,368 B", verification["cpu_memory_latency"])
        self.assertIn("encodes output once", verification["audio_boundary"])
        self.assertIn("same AudioWorklet", verification["preset_scene_continuity"])
        self.assertIn("per-band harmonic modes", RECORD["remaining"][0])
        self.assertEqual(NAME, RECORD["name"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
