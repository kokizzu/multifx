#!/usr/bin/env python3
"""Focused preservation test for the isolated Glooper Time state merge."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import publish_checkpoint as publisher  # noqa: E402
import publish_isolated_checkpoint as isolated  # noqa: E402


BASE_COMMIT = "e92165d345a39a0ad514b755ed12c97ffa579754"
GLOOPER_NAME = "Fender Tone Master Pro Glooper qualitative behavior and project coverage"


class GlooperTimeResearchStateMergeTests(unittest.TestCase):
    def test_updates_only_glooper_and_preserves_cursor_and_other_records(self):
        base_text = publisher.git(
            "show", f"{BASE_COMMIT}:research-state.json"
        )
        local_text = (ROOT / "research-state.json").read_text(encoding="utf-8")
        merged_text = isolated._merge_glooper_time_research_state(
            publisher, base_text, local_text
        )
        base = json.loads(base_text)
        local = json.loads(local_text)
        merged = json.loads(merged_text)

        self.assertEqual(merged["continuation_cursor"], base["continuation_cursor"])
        self.assertEqual(merged["updated"], base["updated"])

        local_glooper = [
            row for row in local["completed_checkpoints"]
            if GLOOPER_NAME.lower() in str(row.get("name", "")).lower()
        ]
        self.assertEqual(
            len(local_glooper), 1,
            [row.get("name") for row in local["completed_checkpoints"]
             if "glooper" in str(row.get("name", "")).lower()],
        )
        glooper_name = local_glooper[0].get("name")

        for array_name in ("completed_checkpoints", "active_goal_checkpoints"):
            if array_name not in base:
                self.assertNotIn(array_name, merged)
                continue
            base_rows = base[array_name]
            merged_rows = merged[array_name]
            self.assertEqual(len(base_rows), len(merged_rows))
            base_other = [
                row for row in base_rows if row.get("name") != glooper_name
            ]
            merged_other = [
                row for row in merged_rows if row.get("name") != glooper_name
            ]
            self.assertEqual(merged_other, base_other, array_name)
            base_glooper = [
                row for row in base_rows if row.get("name") == glooper_name
            ]
            merged_glooper = [
                row for row in merged_rows if row.get("name") == glooper_name
            ]
            if not base_glooper:
                self.assertEqual(merged_rows, base_rows, array_name)
                continue
            self.assertEqual(len(base_glooper), 1, array_name)
            self.assertEqual(len(merged_glooper), 1, array_name)
            self.assertEqual(merged_glooper[0], local_glooper[0], array_name)

        for key, base_value in base.items():
            if key in {"completed_checkpoints", "active_goal_checkpoints"}:
                continue
            if key in {"latest_audit", "current_checkpoint"} and (
                isinstance(base_value, dict)
                and base_value.get("name") == glooper_name
            ):
                self.assertEqual(merged.get(key), local_glooper[0], key)
            else:
                self.assertEqual(merged.get(key), base_value, key)


if __name__ == "__main__":
    unittest.main(verbosity=2)
