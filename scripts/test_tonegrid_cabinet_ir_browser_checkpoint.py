#!/usr/bin/env python3
"""Guard tests for the browser Cabinet IR implementation record."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_cabinet_ir_browser_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    PREVIOUS_CHECKPOINT_COMMIT,
    RECORD,
    ROADMAP_NAME,
    TONEGRID_BASS,
    TONEGRID_MAIN,
    TONEGRID_MBC_PROPOSAL,
    TONEGRID_TREE,
    build_updated_state,
)


def fixture_state() -> dict[str, object]:
    checkpoint = {"name": "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"}
    roadmap = {
        "name": ROADMAP_NAME,
        "source_inventory": {
            "revision": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "branch_snapshots": {
                "main": {"revision": TONEGRID_MAIN},
                "feature/bassv1": {"revision": TONEGRID_BASS},
                "feature/multiband_compressor": {
                    "revision": TONEGRID_MBC_PROPOSAL
                },
            },
        },
    }
    return {
        "updated": "2026-12-19",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(checkpoint)],
        "active_goal_checkpoints": [copy.deepcopy(checkpoint)],
        "current_checkpoint": copy.deepcopy(checkpoint),
        "latest_audit": copy.deepcopy(checkpoint),
        "previous_checkpoint_commit": PREVIOUS_CHECKPOINT_COMMIT,
        "continuation_cursor": {"next": "retain"},
        "capability_audit_cursor": {"next": "also retain"},
        "next_research": [{"id": index} for index in range(19)],
    }


class CabinetIRBrowserCheckpointTests(unittest.TestCase):
    def test_adds_both_records_without_advancing_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            self.assertEqual(after[key][0], RECORD)
            self.assertEqual(sum(item.get("name") == NAME for item in after[key]), 1)
        for key in (
            "current_checkpoint",
            "latest_audit",
            "previous_checkpoint_commit",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(after["updated"], RECORD["date"])

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)

    def test_changed_source_queue_base_and_duplicates_fail_closed(self) -> None:
        stale = fixture_state()
        stale["previous_checkpoint_commit"] = "unexpected"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

        changed_pin = fixture_state()
        changed_pin["completed_checkpoints"][0]["source_inventory"]["tree"] = "unexpected"
        with self.assertRaises(ValueError):
            build_updated_state(changed_pin)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend(
            [copy.deepcopy(RECORD), copy.deepcopy(RECORD)]
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

    def test_record_pins_implementation_and_bounded_audio_safe_behavior(self) -> None:
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["source_revision"]["commit"], TONEGRID_MAIN)
        self.assertEqual(RECORD["source_revision"]["tree"], TONEGRID_TREE)
        self.assertIn("64", RECORD["project_controls"]["recommendations"])
        self.assertIn("0% audio-callback DSP", RECORD["verification"]["audio_boundary"])
        self.assertIn("not a physical", RECORD["verification"]["switch_continuity"])


if __name__ == "__main__":
    unittest.main()
