#!/usr/bin/env python3
"""Regression tests for the Standard Delay capability cursor reconciliation."""

from __future__ import annotations

import copy
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts/record_standard_delay_cursor_checkpoint.py"
SPEC = importlib.util.spec_from_file_location("record_standard_delay_cursor_checkpoint", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("could not load cursor checkpoint updater")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class StandardDelayCursorCheckpointTests(unittest.TestCase):
    def setUp(self) -> None:
        self.state = json.loads((ROOT / MODULE.STATE_PATH).read_text(encoding="utf-8"))

    def test_cursor_update_only_changes_the_completed_capability_cursor_and_date(self) -> None:
        if self.state["capability_audit_cursor"] == MODULE.NEW_CURSOR:
            self.state["capability_audit_cursor"] = copy.deepcopy(MODULE.OLD_CURSOR)
        before = copy.deepcopy(self.state)
        updated = MODULE.update_state(before)
        for key, value in before.items():
            if key not in {"capability_audit_cursor", "updated"}:
                self.assertEqual(updated[key], value, key)
        self.assertEqual(updated["capability_audit_cursor"], MODULE.NEW_CURSOR)
        self.assertEqual(updated["updated"], "2026-12-13")
        self.assertEqual(updated["continuation_cursor"], before["continuation_cursor"])
        self.assertEqual(updated["next_research"], before["next_research"])
        self.assertEqual(len(updated["next_research"]), 19)

    def test_update_is_idempotent(self) -> None:
        self.state["capability_audit_cursor"] = copy.deepcopy(MODULE.OLD_CURSOR)
        first = MODULE.update_state(self.state)
        self.assertEqual(MODULE.update_state(first), first)

    def test_stale_or_changed_cursor_is_rejected(self) -> None:
        self.state["capability_audit_cursor"] = {"next_feature": "different"}
        with self.assertRaises(SystemExit):
            MODULE.update_state(self.state)

    def test_checklist_insertion_is_idempotent_and_keeps_manual_box_open(self) -> None:
        text = (ROOT / MODULE.CHECKLIST_PATH).read_text(encoding="utf-8")
        updated = MODULE.update_checklist(text)
        self.assertEqual(MODULE.update_checklist(updated), updated)
        self.assertIn("[ ] Human listening, physical Fractal comparison", updated)
        self.assertEqual(updated.count(MODULE.CHECKLIST_ADDITION), 1)

    def test_fixture_render_changes_only_the_two_checkpoint_files(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standard-delay-cursor-checkpoint-") as directory:
            fixture = Path(directory)
            for relative in (MODULE.STATE_PATH, MODULE.CHECKLIST_PATH):
                shutil.copy2(ROOT / relative, fixture / relative)
            state_path = fixture / MODULE.STATE_PATH
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["capability_audit_cursor"] = copy.deepcopy(MODULE.OLD_CURSOR)
            state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            first = MODULE.render(fixture)
            self.assertEqual(set(first), {fixture / MODULE.STATE_PATH, fixture / MODULE.CHECKLIST_PATH})
            for path, content in first.items():
                path.write_text(content, encoding="utf-8")
            self.assertEqual(MODULE.render(fixture), first)


if __name__ == "__main__":
    unittest.main()
