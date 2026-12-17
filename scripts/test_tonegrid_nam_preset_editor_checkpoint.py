#!/usr/bin/env python3
"""Regression tests for the guarded NAM preset-editor ledger update."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import record_tonegrid_nam_preset_editor_checkpoint as checkpoint  # noqa: E402


class ToneGridNamPresetEditorCheckpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = json.loads(checkpoint.STATE_PATH.read_text(encoding="utf-8"))
        matches = [
            item for item in checkpoint.records(cls.source)
            if item.get("name") == checkpoint.NAME
        ]
        if matches:
            if len(matches) != 1:
                raise ValueError("expected at most one NAM preset-editor record")
            checkpoint.records(cls.source).remove(matches[0])
            board = checkpoint.roadmap(cls.source)
            board["verification"].pop("nam_preset_compensation_editor", None)
            board["remaining"] = [
                checkpoint.OLD_REMAINING if item == checkpoint.NEW_REMAINING else item
                for item in board["remaining"]
            ]
            board["status"] = board["status"].replace(
                checkpoint.NEW_STATUS, checkpoint.OLD_STATUS, 1
            )
        cls.commit = "a" * 40

    def test_appends_record_and_preserves_independent_state(self) -> None:
        before = copy.deepcopy(self.source)
        updated = checkpoint.build_updated_state(before, self.commit)
        self.assertEqual(len(checkpoint.records(updated)), len(checkpoint.records(before)) + 1)
        self.assertEqual(checkpoint.records(updated)[0], checkpoint.checkpoint(self.commit))
        for key in (
            "next_research",
            "current_checkpoint",
            "latest_audit",
            "continuation_cursor",
            "capability_audit_cursor",
        ):
            self.assertEqual(updated[key], before[key], key)
        board = checkpoint.roadmap(updated)
        self.assertEqual(board["remaining"].count(checkpoint.NEW_REMAINING), 1)
        self.assertNotIn(checkpoint.OLD_REMAINING, board["remaining"])
        self.assertEqual(
            board["verification"]["nam_preset_compensation_editor"],
            checkpoint.checkpoint(self.commit)["status"],
        )
        self.assertIn(checkpoint.NEW_STATUS, board["status"])
        self.assertTrue(checkpoint.has_record(updated, self.commit))

    def test_repeated_apply_is_idempotent(self) -> None:
        updated = checkpoint.build_updated_state(self.source, self.commit)
        self.assertEqual(checkpoint.build_updated_state(updated, self.commit), updated)

    def test_rejects_changed_independent_queue(self) -> None:
        changed = copy.deepcopy(self.source)
        changed["next_research"].pop()
        with self.assertRaisesRegex(ValueError, "19-item research queue changed"):
            checkpoint.build_updated_state(changed, self.commit)

    def test_rejects_roadmap_drift(self) -> None:
        changed = copy.deepcopy(self.source)
        checkpoint.roadmap(changed)["remaining"].remove(checkpoint.OLD_REMAINING)
        with self.assertRaisesRegex(ValueError, "ToneGrid NAM roadmap changed"):
            checkpoint.build_updated_state(changed, self.commit)

    def test_rejects_non_full_commit_id(self) -> None:
        with self.assertRaisesRegex(ValueError, "full lowercase SHA-1"):
            checkpoint.checkpoint("not-a-full-commit")


if __name__ == "__main__":
    unittest.main()
