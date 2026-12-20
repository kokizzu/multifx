#!/usr/bin/env python3
"""Guard tests for the Windows Cabinet IR host research checkpoint."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_windows_cabinet_ir_checkpoint import (
    CHECKPOINT_KEY,
    IMPLEMENTATION_PATHS,
    NAME,
    PREVIOUS_CHECKPOINT_COMMIT,
    ROADMAP_NAME,
    TONEGRID_BASS,
    TONEGRID_MAIN,
    TONEGRID_MBC_PROPOSAL,
    TONEGRID_TREE,
    build_updated_state,
    checkpoint,
)


IMPLEMENTATION_COMMIT = "3248db5a06d65cadc54ee092c4f1eb126b97b482"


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


class WindowsCabinetIRCheckpointTests(unittest.TestCase):
    def test_records_published_windows_route_and_preserves_independent_state(self) -> None:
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
        self.assertEqual(
            after["completed_checkpoints"][1]["verification"][CHECKPOINT_KEY],
            record["status"],
        )
        self.assertEqual(record["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertIn("Physical Windows", record["status"])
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

    def test_records_require_full_commit_and_exact_paths(self) -> None:
        with self.assertRaises(ValueError):
            checkpoint("short")
        self.assertEqual(
            IMPLEMENTATION_PATHS,
            {
                "CMakeLists.txt",
                "PROJECT_REQUIREMENTS.md",
                "README.md",
                "apps/windows_preset_host.cpp",
                "include/tabletfx/audio/cabinet_ir_preset_attachment.hpp",
                "src/audio/cabinet_ir_preset_attachment.cpp",
                "tests/test_cabinet_ir_preset_attachment.cpp",
            },
        )


if __name__ == "__main__":
    unittest.main()
