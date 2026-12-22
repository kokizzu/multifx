#!/usr/bin/env python3
"""Regression tests for the guarded pedal-skin geometry ledger writer."""

from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
import unittest


SCRIPT = Path(__file__).with_name("record_tonegrid_browser_skin_geometry_checkpoint.py")
SPEC = importlib.util.spec_from_file_location("skin_geometry_checkpoint", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("could not load the skin geometry checkpoint recorder")
RECORDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RECORDER)


COMMIT = "a" * 40


def state_fixture() -> dict[str, object]:
    return {
        "updated": "2026-12-21",
        "current_checkpoint": {"name": "active work", "opaque": [1, 2]},
        "latest_audit": {"name": "active work", "opaque": [1, 2]},
        "continuation_cursor": {"next": "same"},
        "capability_audit_cursor": {"next": "same"},
        "next_research": [{"name": "queued"}],
        "completed_checkpoints": [{"name": "older", "opaque": {"keep": True}}],
    }


class BrowserSkinGeometryCheckpointTests(unittest.TestCase):
    def test_adds_newest_record_and_preserves_active_and_queued_work(self) -> None:
        source = state_fixture()
        before = copy.deepcopy(source)

        result = RECORDER.build_updated_state(source, COMMIT)

        self.assertEqual(source, before)
        self.assertEqual(result["completed_checkpoints"][0], RECORDER.build_record(COMMIT))
        self.assertEqual(result["completed_checkpoints"][1], before["completed_checkpoints"][0])
        for key in (
            "current_checkpoint",
            "latest_audit",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(result[key], before[key])
        self.assertEqual(result["updated"], RECORDER.DATE)

    def test_exact_existing_record_is_idempotent_and_mismatch_is_rejected(self) -> None:
        source = state_fixture()
        source["completed_checkpoints"].insert(0, RECORDER.build_record(COMMIT))
        self.assertEqual(RECORDER.build_updated_state(source, COMMIT), source)

        stale = copy.deepcopy(source)
        stale["completed_checkpoints"][0]["status"] = "different"
        with self.assertRaisesRegex(ValueError, "record differs"):
            RECORDER.build_updated_state(stale, COMMIT)

    def test_duplicate_record_and_invalid_commit_are_rejected(self) -> None:
        duplicate = state_fixture()
        duplicate["completed_checkpoints"] = [
            RECORDER.build_record(COMMIT), RECORDER.build_record(COMMIT)
        ]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            RECORDER.build_updated_state(duplicate, COMMIT)
        with self.assertRaisesRegex(ValueError, "full lowercase SHA-1"):
            RECORDER.build_updated_state(state_fixture(), "not-a-commit")


if __name__ == "__main__":
    unittest.main()
