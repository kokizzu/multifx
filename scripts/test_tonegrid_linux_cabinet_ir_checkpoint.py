#!/usr/bin/env python3
"""Guard tests for the Linux JACK Cabinet IR host research checkpoint."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_linux_cabinet_ir_checkpoint import (
    CHECKPOINT_KEY,
    IMPLEMENTATION_PATHS,
    NAME,
    PREVIOUS_CHECKPOINT_COMMIT,
    REMAINING_ITEM,
    ROADMAP_NAME,
    TONEGRID_BASS,
    TONEGRID_MAIN,
    TONEGRID_MBC_PROPOSAL,
    TONEGRID_TREE,
    build_updated_state,
    checkpoint,
)


IMPLEMENTATION_COMMIT = "af2ec9cffc26e1f63d0641f4f5f2e916331ca998"


def fixture_state() -> dict[str, object]:
    audit = {"name": "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"}
    roadmap = {
        "name": ROADMAP_NAME,
        "source_inventory": {
            "revision": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "branch_snapshots": {
                "main": {"revision": TONEGRID_MAIN},
                "feature/bassv1": {"revision": TONEGRID_BASS},
                "feature/multiband_compressor": {"revision": TONEGRID_MBC_PROPOSAL},
            },
        },
        "verification": {"existing": "keep"},
        "remaining": ["preserve previous open work"],
    }
    return {
        "updated": "2026-12-20",
        "previous_checkpoint_commit": PREVIOUS_CHECKPOINT_COMMIT,
        "current_checkpoint": copy.deepcopy(audit),
        "latest_audit": copy.deepcopy(audit),
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(audit)],
        "active_goal_checkpoints": [copy.deepcopy(audit)],
        "continuation_cursor": {"next": "preserve"},
        "capability_audit_cursor": {"next": "also preserve"},
        "next_research": [{"id": index} for index in range(19)],
    }


class LinuxCabinetIRCheckpointTests(unittest.TestCase):
    def test_records_published_linux_route_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before, IMPLEMENTATION_COMMIT)
        record = checkpoint(IMPLEMENTATION_COMMIT)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            self.assertEqual(after[key][0], record)
            self.assertEqual(sum(item.get("name") == NAME for item in after[key]), 1)
        for key in (
            "previous_checkpoint_commit",
            "current_checkpoint",
            "latest_audit",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        roadmap = after["completed_checkpoints"][1]
        self.assertEqual(roadmap["verification"][CHECKPOINT_KEY], record["status"])
        self.assertIn(REMAINING_ITEM, roadmap["remaining"])
        self.assertEqual(roadmap["remaining"][0], "preserve previous open work")
        self.assertEqual(record["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertIn("962620 B prepared overlap", record["status"])
        self.assertIn("overlap CPU was not isolated", record["status"])
        self.assertNotIn("workflow", " ".join(IMPLEMENTATION_PATHS).lower())

    def test_apply_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state(), IMPLEMENTATION_COMMIT)
        self.assertEqual(build_updated_state(once, IMPLEMENTATION_COMMIT), once)

    def test_changed_source_queue_and_duplicate_records_fail_closed(self) -> None:
        changed_source = fixture_state()
        changed_source["completed_checkpoints"][0]["source_inventory"]["revision"] = "other"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source, IMPLEMENTATION_COMMIT)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue, IMPLEMENTATION_COMMIT)

        duplicate = fixture_state()
        duplicate["active_goal_checkpoints"].extend(
            [copy.deepcopy(checkpoint(IMPLEMENTATION_COMMIT))] * 2
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate, IMPLEMENTATION_COMMIT)

    def test_requires_full_commit_and_exact_implementation_paths(self) -> None:
        with self.assertRaises(ValueError):
            checkpoint("short")
        self.assertEqual(
            IMPLEMENTATION_PATHS,
            {
                "apps/linux_jack_host.cpp",
                "apps/linux_jack_host_control.hpp",
                "apps/linux_jack_preset_host_support.hpp",
                "cmake/LinuxJackHost.cmake",
                "scripts/linux_jack_host.py",
                "tests/test_linux_jack_host_control.cpp",
                "tests/test_linux_jack_preset_graph_bridge.cpp",
            },
        )


if __name__ == "__main__":
    unittest.main()
