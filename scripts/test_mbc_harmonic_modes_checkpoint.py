#!/usr/bin/env python3
"""Regression tests for the guarded MBC harmonic-mode ledger update."""

from __future__ import annotations

import copy
import unittest

from record_mbc_harmonic_modes_checkpoint import (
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
        "category": "Dynamics / multiband compressor mix and persistence",
    }
    return {
        "updated": "2026-12-19",
        "current_checkpoint": copy.deepcopy(previous),
        "latest_audit": copy.deepcopy(previous),
        "completed_checkpoints": [copy.deepcopy(previous)],
        "active_goal_checkpoints": [copy.deepcopy(previous)],
        "previous_checkpoint_commit": "25143eb94a81cea403c0488fd47b2a018daa3619",
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
        "continuation_cursor": {"next_device": "Line 6 Helix Stadium XL"},
        "capability_audit_cursor": {"next_device": "Fractal FM9 Mark II Turbo"},
    }


class MbcHarmonicModesCheckpointTests(unittest.TestCase):
    def test_records_checkpoint_and_preserves_queues_and_cursors(self) -> None:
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

    def test_rejects_changed_checkpoint_queue_and_duplicate(self) -> None:
        changed = fixture_state()
        changed["current_checkpoint"]["name"] = "newer checkpoint"
        with self.assertRaises(ValueError):
            update_state(changed)

        changed = fixture_state()
        changed["previous_checkpoint_commit"] = "unexpected"
        with self.assertRaises(ValueError):
            update_state(changed)

        changed = fixture_state()
        changed["next_research"].pop()
        with self.assertRaises(ValueError):
            update_state(changed)

        changed = fixture_state()
        changed["active_goal_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            update_state(changed)

    def test_input_is_unchanged_and_record_captures_modes_and_audio_contract(self) -> None:
        before = fixture_state()
        original = copy.deepcopy(before)
        update_state(before)
        self.assertEqual(before, original)

        controls = RECORD["project_controls"]
        self.assertEqual(controls["native_preset_schema"], 10)
        self.assertEqual(controls["browser_scene_schema"], 16)
        self.assertEqual(controls["default"], "clean")
        self.assertEqual(controls["transition_ms"], 8)
        verification = RECORD["verification"]
        self.assertIn("0.4259/0.4133/0.4170/", verification["cpu_memory_latency"])
        self.assertIn("2,528 B", verification["cpu_memory_latency"])
        self.assertIn("output is encoded once", verification["audio_boundary"])
        self.assertIn("same AudioWorklet", verification["preset_scene_continuity"])
        self.assertIn("no silent blocks", verification["preset_scene_continuity"])
        self.assertEqual(NAME, RECORD["name"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
