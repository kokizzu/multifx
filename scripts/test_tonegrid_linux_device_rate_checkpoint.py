#!/usr/bin/env python3
"""Regression tests for the ToneGrid Linux JACK rate-adaptation ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_linux_device_rate_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    ROADMAP_NAME,
    RECORD,
    build_updated_state,
)


def fixture_state() -> dict:
    current = {"name": "unrelated current research checkpoint", "date": "2026-12-21"}
    roadmap = {
        "name": ROADMAP_NAME,
        "remaining": [
            "Verify physical Linux JACK/PipeWire routing and sustained device-clock drift.",
            "Keep an independent manual listening task.",
        ],
        "project_controls": "Existing source adoption controls.",
        "status": "Existing roadmap status.",
        "verification": {
            "device_rate_adaptation": "Published WASAPI device-rate evidence."
        },
    }
    return {
        "updated": "2026-12-21",
        "completed_checkpoints": [
            {"name": "older independent checkpoint"}, copy.deepcopy(roadmap)
        ],
        "active_goal_checkpoints": [{"name": "active independent goal"}],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_feature": "independent queue"},
        "capability_audit_cursor": {"next_device": "separate queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridLinuxDeviceRateCheckpointTests(unittest.TestCase):
    def test_appends_record_and_updates_only_linux_rate_roadmap_evidence(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], before["completed_checkpoints"][0])
        self.assertEqual(after["completed_checkpoints"][-1], RECORD)
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        self.assertEqual(roadmap["remaining"], before["completed_checkpoints"][1]["remaining"])
        self.assertIn(IMPLEMENTATION_COMMIT, roadmap["status"])
        self.assertIn("Linux JACK", roadmap["project_controls"])
        self.assertIn(
            IMPLEMENTATION_COMMIT,
            roadmap["verification"]["linux_device_rate_adaptation"],
        )
        for key in (
            "active_goal_checkpoints",
            "current_checkpoint",
            "latest_audit",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]),
            1,
        )

    def test_rejects_stale_or_ambiguous_source_state(self) -> None:
        mismatched = fixture_state()
        mismatched["latest_audit"]["name"] = "changed checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(mismatched)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

        duplicate_roadmap = fixture_state()
        duplicate_roadmap["completed_checkpoints"].append(
            copy.deepcopy(duplicate_roadmap["completed_checkpoints"][1])
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate_roadmap)

        changed_record = fixture_state()
        changed_record["completed_checkpoints"].append({"name": NAME})
        with self.assertRaises(ValueError):
            build_updated_state(changed_record)


if __name__ == "__main__":
    unittest.main()
