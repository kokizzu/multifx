#!/usr/bin/env python3
"""Regression tests for the XR1 Phrase Looper long-overdub checkpoint."""

from __future__ import annotations

import copy
import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts/record_xr1_long_overdub_checkpoint.py"
SPEC = importlib.util.spec_from_file_location("record_xr1_long_overdub_checkpoint", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("could not load long-overdub checkpoint updater")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class PhraseLooperLongOverdubCheckpointTests(unittest.TestCase):
    def setUp(self) -> None:
        self.state = MODULE.load_state(ROOT)
        if self.state.get("current_checkpoint", {}).get("name") == MODULE.CHECKPOINT_NAME:
            self.state["completed_checkpoints"] = self.state["completed_checkpoints"][:-1]
            self.state["current_checkpoint"] = copy.deepcopy(self.state["previous_checkpoint"])
            self.state["latest_audit"] = copy.deepcopy(self.state["completed_checkpoints"][-1])
            for item in self.state["active_goal_checkpoints"]:
                if item.get("name") == MODULE.ACTIVE_NAME:
                    item["name"] = MODULE.PREVIOUS_NAME
        self.commit = MODULE.implementation_commit(ROOT)

    def test_state_append_preserves_independent_queues(self) -> None:
        queue = copy.deepcopy(self.state["next_research"])
        capability = copy.deepcopy(self.state["capability_audit_cursor"])
        completed_before = len(self.state["completed_checkpoints"])
        active_before = len(self.state["active_goal_checkpoints"])
        updated = MODULE.update_state(self.state, self.commit)
        self.assertEqual(completed_before, 220)
        self.assertEqual(len(updated["completed_checkpoints"]), 221)
        self.assertEqual(updated["completed_checkpoints"][-1]["name"], MODULE.CHECKPOINT_NAME)
        self.assertEqual(updated["previous_checkpoint"]["name"], MODULE.PREVIOUS_NAME)
        self.assertEqual(updated["previous_checkpoint_commit"], self.commit)
        self.assertEqual(updated["next_research"], queue)
        self.assertEqual(updated["capability_audit_cursor"], capability)
        self.assertEqual(len(updated["next_research"]), 19)
        self.assertEqual(len(updated["active_goal_checkpoints"]), active_before)

    def test_state_update_is_idempotent(self) -> None:
        first = MODULE.update_state(self.state, self.commit)
        self.assertEqual(MODULE.update_state(first, self.commit), first)

    def test_state_update_rejects_stale_cursor(self) -> None:
        stale = copy.deepcopy(self.state)
        stale["current_checkpoint"]["name"] = "unrelated checkpoint"
        with self.assertRaises(SystemExit):
            MODULE.update_state(stale, self.commit)

    def test_document_transformations_are_idempotent_and_source_qualified(self) -> None:
        brand = (ROOT / MODULE.BRAND_PATH).read_text(encoding="utf-8")
        updated_brand = MODULE.update_brand(brand)
        self.assertEqual(MODULE.update_brand(updated_brand), updated_brand)
        self.assertIn("four-bar melody over a one-bar loop", updated_brand)
        self.assertIn("Simple Looper applicability", updated_brand)
        self.assertIn("3,072,328 B native / 3,072,248 B browser/WASM", updated_brand)

        comparison = (ROOT / MODULE.COMPARISON_PATH).read_text(encoding="utf-8")
        updated_comparison = MODULE.update_comparison(comparison)
        self.assertEqual(MODULE.update_comparison(updated_comparison), updated_comparison)
        self.assertIn(MODULE.MANUAL_URL, updated_comparison)

        matrix = MODULE.update_matrix((ROOT / MODULE.MATRIX_PATH).read_text(encoding="utf-8"))
        self.assertEqual(MODULE.update_matrix(matrix), matrix)
        self.assertIn("four bars over a one-bar loop", matrix)
        self.assertIn("3,072,328/3,072,248 B", matrix)

        readme = MODULE.update_readme((ROOT / MODULE.README_PATH).read_text(encoding="utf-8"))
        self.assertEqual(MODULE.update_readme(readme), readme)
        self.assertIn("long-take extension", readme)

        latency = MODULE.update_latency((ROOT / MODULE.LATENCY_PATH).read_text(encoding="utf-8"))
        self.assertEqual(MODULE.update_latency(latency), latency)
        self.assertIn("make -s test-phrase-looper-wasapi", latency)

    def test_fixture_apply_is_repeatable_and_only_touches_intended_files(self) -> None:
        paths = [MODULE.BRAND_PATH, MODULE.COMPARISON_PATH, MODULE.MATRIX_PATH,
                 MODULE.README_PATH, MODULE.LATENCY_PATH, MODULE.CHECKLIST_PATH,
                 MODULE.STATE_PATH]
        with tempfile.TemporaryDirectory(prefix="xr1-long-overdub-checkpoint-") as directory:
            fixture = Path(directory)
            for relative in paths:
                destination = fixture / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / relative, destination)
            outputs = MODULE.render_outputs(fixture, self.commit)
            self.assertEqual({path.relative_to(fixture).as_posix() for path in outputs}, set(paths))
            for path, content in outputs.items():
                MODULE.write_atomically(path, content)
            repeated = MODULE.render_outputs(fixture, self.commit)
            self.assertTrue(all(path.read_text(encoding="utf-8") == content
                                for path, content in repeated.items()))
            self.assertEqual(
                len(MODULE.load_state(fixture)["completed_checkpoints"]), 221
            )


if __name__ == "__main__":
    unittest.main()
