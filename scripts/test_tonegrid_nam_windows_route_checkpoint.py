#!/usr/bin/env python3
"""Regression tests for the guarded ToneGrid Windows NAM route ledger."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import record_tonegrid_nam_windows_route_checkpoint as checkpoint  # noqa: E402


class ToneGridWindowsNamRouteCheckpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = json.loads(checkpoint.STATE_PATH.read_text(encoding="utf-8"))
        # The regression target must pass both before and after the guarded
        # apply step. Reconstruct the immediately preceding roadmap state when
        # the canonical route record is already present.
        matches = [
            item for item in checkpoint.records(cls.source)
            if item.get("name") == checkpoint.NAME
        ]
        if matches:
            if len(matches) != 1:
                raise ValueError("expected at most one Windows NAM route record")
            checkpoint.records(cls.source).remove(matches[0])
            board = checkpoint.roadmap(cls.source)
            board["project_controls"] = board["project_controls"].replace(
                checkpoint.NEW_CONTROLS, checkpoint.OLD_CONTROLS, 1
            )
            verification = board["verification"]
            verification.pop("windows_nam_live_route", None)
            docs = verification["documentation"]
            if not docs.endswith(checkpoint.DOCS_SUFFIX):
                raise ValueError("applied documentation suffix is missing")
            verification["documentation"] = docs[:-len(checkpoint.DOCS_SUFFIX)]
            board["remaining"] = [
                checkpoint.OLD_ROUTE_REMAINING if item == checkpoint.NEW_ROUTE_REMAINING
                else checkpoint.OLD_OUTPUT_ROUTE_REMAINING
                if item == checkpoint.NEW_OUTPUT_ROUTE_REMAINING
                else item
                for item in board["remaining"]
            ]
        cls.commit = "a" * 40

    def test_adds_route_record_and_preserves_independent_research(self) -> None:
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
        self.assertEqual(updated["updated"], checkpoint.DATE)
        self.assertTrue(checkpoint.has_record(updated, self.commit))

    def test_repeated_apply_is_idempotent(self) -> None:
        updated = checkpoint.build_updated_state(self.source, self.commit)
        repeated = checkpoint.build_updated_state(updated, self.commit)
        self.assertEqual(repeated, updated)

    def test_rejects_changed_independent_queue(self) -> None:
        changed = copy.deepcopy(self.source)
        changed["next_research"].pop()
        with self.assertRaisesRegex(ValueError, "19-item research queue changed"):
            checkpoint.build_updated_state(changed, self.commit)

    def test_rejects_non_full_commit_id(self) -> None:
        with self.assertRaisesRegex(ValueError, "full lowercase SHA-1"):
            checkpoint.checkpoint("not-a-full-commit")


if __name__ == "__main__":
    unittest.main()
