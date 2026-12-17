#!/usr/bin/env python3
"""Regression tests for the guarded Windows preset-choice ledger update."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import record_tonegrid_windows_preset_choice_checkpoint as checkpoint  # noqa: E402


class WindowsPresetChoiceCheckpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = json.loads(checkpoint.STATE_PATH.read_text(encoding="utf-8"))
        records = checkpoint.records(cls.source)
        matches = [item for item in records if item.get("name") == checkpoint.NAME]
        if matches:
            if len(matches) != 1:
                raise ValueError("expected at most one Windows preset-choice record")
            records.remove(matches[0])
            checkpoint.roadmap(cls.source)["verification"].pop(
                "windows_preset_choice_editing", None
            )
        cls.commit = "a" * 40

    def test_appends_record_and_preserves_independent_state(self) -> None:
        before = copy.deepcopy(self.source)
        updated = checkpoint.build_updated_state(before, self.commit)
        self.assertEqual(
            len(checkpoint.records(updated)), len(checkpoint.records(before)) + 1
        )
        self.assertEqual(checkpoint.records(updated)[0], checkpoint.checkpoint(self.commit))
        for key in (
            "next_research",
            "current_checkpoint",
            "latest_audit",
            "continuation_cursor",
            "capability_audit_cursor",
        ):
            self.assertEqual(updated[key], before[key], key)
        self.assertEqual(
            checkpoint.roadmap(updated)["verification"]["windows_preset_choice_editing"],
            checkpoint.checkpoint(self.commit)["status"],
        )
        self.assertTrue(checkpoint.has_record(updated, self.commit))

    def test_repeated_apply_is_idempotent(self) -> None:
        updated = checkpoint.build_updated_state(self.source, self.commit)
        self.assertEqual(checkpoint.build_updated_state(updated, self.commit), updated)

    def test_rejects_changed_independent_queue(self) -> None:
        changed = copy.deepcopy(self.source)
        changed["next_research"].pop()
        with self.assertRaisesRegex(ValueError, "19-item research queue changed"):
            checkpoint.build_updated_state(changed, self.commit)

    def test_rejects_existing_partial_verification(self) -> None:
        changed = copy.deepcopy(self.source)
        checkpoint.roadmap(changed)["verification"][
            "windows_preset_choice_editing"
        ] = "partial"
        with self.assertRaisesRegex(ValueError, "verification already exists"):
            checkpoint.build_updated_state(changed, self.commit)

    def test_rejects_invalid_commit_id(self) -> None:
        with self.assertRaisesRegex(ValueError, "full lowercase SHA-1"):
            checkpoint.checkpoint("not-a-full-commit")


if __name__ == "__main__":
    unittest.main()
