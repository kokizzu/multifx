#!/usr/bin/env python3
"""Regression tests for the append-only in-memory NAM research record."""

from __future__ import annotations

import copy
import json
import unittest

from record_nam_memory_loader_checkpoint import (
    CAPABILITY_DEVICE,
    CONTINUATION_DEVICE,
    CURRENT_CHECKPOINT,
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    STATE_PATH,
    TONEGRID_PIN_RECORD,
    TONEGRID_REVISION,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {
        "name": CURRENT_CHECKPOINT,
        "date": "2026-12-16",
        "status": "independent current checkpoint",
    }
    old_checkpoint = {
        "name": "Prior independently qualified source record",
        "source_urls": ["https://example.invalid/previous-source"],
        "qualification": "Preserve this source qualification verbatim.",
    }
    tonegrid_pin = {
        "name": TONEGRID_PIN_RECORD,
        "source_revision": {"commit": TONEGRID_REVISION, "tree": "pinned-tree"},
        "source_urls": ["https://example.invalid/pinned-tonegrid-source"],
        "qualification": "Preserve the ToneGrid pin and its source qualification.",
    }
    return {
        "updated": "2026-12-17",
        "completed_checkpoints": [
            copy.deepcopy(current),
            copy.deepcopy(tonegrid_pin),
            copy.deepcopy(old_checkpoint),
        ],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": copy.deepcopy(old_checkpoint),
        "previous_checkpoint_commit": "a" * 40,
        "continuation_cursor": {"next_device": CONTINUATION_DEVICE},
        "capability_audit_cursor": {"next_device": CAPABILITY_DEVICE},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
        "constraints": {"source_qualification": "Keep previous qualifications."},
    }


class NamMemoryLoaderCheckpointTests(unittest.TestCase):
    def test_only_the_new_record_is_added_to_the_fixture(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)

        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["completed_checkpoints"][1:], before["completed_checkpoints"])
        self.assertEqual(set(after), set(before))
        for key in before:
            if key != "completed_checkpoints":
                self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(after["next_research"]), 19)

    def test_actual_state_preserves_queue_cursors_tonegrid_pin_and_sources(self) -> None:
        actual = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        matches = [
            index for index, item in enumerate(actual["completed_checkpoints"])
            if item.get("name") == NAME
        ]
        self.assertEqual(len(matches), 1)
        self.assertEqual(actual["completed_checkpoints"][matches[0]], RECORD)

        before = copy.deepcopy(actual)
        before["completed_checkpoints"].pop(matches[0])
        after = build_updated_state(before)
        self.assertEqual(after, actual)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["completed_checkpoints"][1:], before["completed_checkpoints"])
        for key in before:
            if key != "completed_checkpoints":
                self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(before["next_research"]), 19)
        self.assertEqual(before["continuation_cursor"]["next_device"], CONTINUATION_DEVICE)
        self.assertEqual(before["capability_audit_cursor"]["next_device"], CAPABILITY_DEVICE)
        tonegrid = [
            item for item in before["completed_checkpoints"]
            if item.get("name") == TONEGRID_PIN_RECORD
        ]
        self.assertEqual(len(tonegrid), 1)
        self.assertEqual(tonegrid[0]["source_revision"]["commit"], TONEGRID_REVISION)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]),
            1,
        )

    def test_stale_cursor_or_conflicting_duplicate_fails_closed(self) -> None:
        stale = fixture_state()
        stale["capability_audit_cursor"]["next_device"] = "Another device"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

    def test_record_has_required_measurement_and_open_gate_qualifications(self) -> None:
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        verification = RECORD["verification"]
        self.assertIn("6.1963%", verification["performance"])
        self.assertIn("6.2177%", verification["performance"])
        self.assertIn("0/5,000", verification["performance"])
        self.assertIn("58,188 B", verification["memory"])
        self.assertIn("3,440,640 B", verification["memory"])
        self.assertIn("host load was not recorded", verification["open_host_gates"].lower())
        self.assertIn("Browser/WASM playback", verification["open_host_gates"])
        self.assertIn("no-gap", verification["open_host_gates"])
        self.assertEqual(len(RECORD["remaining"]), 3)


if __name__ == "__main__":
    unittest.main()
