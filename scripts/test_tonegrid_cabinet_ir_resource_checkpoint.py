#!/usr/bin/env python3
"""Guard tests for native Cabinet IR resource checkpoint recording."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_cabinet_ir_index_checkpoint import (
    PREVIOUS_CHECKPOINT_COMMIT,
    ROADMAP_NAME,
    TONEGRID_BASS,
    TONEGRID_MAIN,
    TONEGRID_MBC_PROPOSAL,
    TONEGRID_TREE,
)
from record_tonegrid_cabinet_ir_resource_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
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
        "updated": "2026-12-20",
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(checkpoint)],
        "active_goal_checkpoints": [copy.deepcopy(checkpoint)],
        "current_checkpoint": copy.deepcopy(checkpoint),
        "latest_audit": copy.deepcopy(checkpoint),
        "previous_checkpoint_commit": PREVIOUS_CHECKPOINT_COMMIT,
        "continuation_cursor": {"next": "preserve"},
        "capability_audit_cursor": {"next": "also preserve"},
        "next_research": [{"id": index} for index in range(19)],
    }


class CabinetIrResourceCheckpointTests(unittest.TestCase):
    def test_adds_record_without_advancing_other_cursors(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            self.assertEqual(after[key][0], RECORD)
            self.assertEqual(sum(item.get("name") == NAME for item in after[key]), 1)
        for key in (
            "current_checkpoint", "latest_audit", "previous_checkpoint_commit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(after["updated"], RECORD["date"])

    def test_recording_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)

    def test_stale_queue_pins_and_duplicate_records_fail_closed(self) -> None:
        stale = fixture_state()
        stale["previous_checkpoint_commit"] = "unexpected"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend(
            [copy.deepcopy(RECORD), copy.deepcopy(RECORD)]
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

    def test_record_pins_source_and_published_implementation(self) -> None:
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["source_revision"]["main"], TONEGRID_MAIN)
        self.assertEqual(RECORD["source_revision"]["tree"], TONEGRID_TREE)
        self.assertEqual(RECORD["limits"]["library_entries"], 128)
        self.assertEqual(RECORD["limits"]["scanned_bytes"], 512 * 1024 * 1024)
        self.assertIn("not ToneGrid resource use", RECORD["qualification"])


if __name__ == "__main__":
    unittest.main()
