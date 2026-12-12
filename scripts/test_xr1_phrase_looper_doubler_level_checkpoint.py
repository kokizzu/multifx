#!/usr/bin/env python3
"""Regression tests for the XR1 Phrase Looper Doubler Level checkpoint."""

from __future__ import annotations

import copy
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts/record_xr1_phrase_looper_doubler_level_checkpoint.py"
SPEC = importlib.util.spec_from_file_location("record_xr1_phrase_looper_doubler_level_checkpoint", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("could not load checkpoint updater")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class PhraseLooperDoublerLevelCheckpointTests(unittest.TestCase):
    def setUp(self) -> None:
        self.state = MODULE.load_state(ROOT)
        if self.state.get("current_checkpoint", {}).get("name") == MODULE.CHECKPOINT_NAME:
            self.state["completed_checkpoints"] = self.state["completed_checkpoints"][:-1]
            self.state["current_checkpoint"] = copy.deepcopy(self.state["previous_checkpoint"])
            self.state["latest_audit"] = copy.deepcopy(self.state["completed_checkpoints"][-1])
            self.state["active_goal_checkpoints"] = [
                item for item in self.state["active_goal_checkpoints"]
                if item.get("name") != MODULE.ACTIVE_NAME
            ]
        self.commit = "0123456789abcdef0123456789abcdef01234567"

    def test_state_append_preserves_independent_queues(self) -> None:
        queue = copy.deepcopy(self.state["next_research"])
        capability = copy.deepcopy(self.state["capability_audit_cursor"])
        completed_before = len(self.state["completed_checkpoints"])
        active_before = len(self.state["active_goal_checkpoints"])
        updated = MODULE.update_state(self.state, self.commit)
        self.assertEqual(completed_before, 219)
        self.assertEqual(len(updated["completed_checkpoints"]), 220)
        self.assertEqual(updated["completed_checkpoints"][-1]["name"], MODULE.CHECKPOINT_NAME)
        self.assertEqual(updated["previous_checkpoint"]["name"], MODULE.PREVIOUS_NAME)
        self.assertEqual(updated["previous_checkpoint_commit"], self.commit)
        self.assertEqual(updated["next_research"], queue)
        self.assertEqual(updated["capability_audit_cursor"], capability)
        self.assertEqual(len(updated["next_research"]), 19)
        self.assertEqual(len(updated["active_goal_checkpoints"]), active_before + 1)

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
        self.assertIn("installed firmware", updated_brand)
        self.assertIn("Simple Looper applicability", updated_brand)
        self.assertIn("3,072,320 B", updated_brand)

        comparison = (ROOT / MODULE.COMPARISON_PATH).read_text(encoding="utf-8")
        updated_comparison = MODULE.update_comparison(comparison)
        self.assertEqual(MODULE.update_comparison(updated_comparison), updated_comparison)
        self.assertIn(MODULE.MANUAL_URL, updated_comparison)

        matrix = MODULE.update_matrix((ROOT / MODULE.MATRIX_PATH).read_text(encoding="utf-8"))
        self.assertEqual(MODULE.update_matrix(matrix), matrix)
        self.assertIn("0.079875/1.528163%", matrix)

        readme = MODULE.update_readme((ROOT / MODULE.README_PATH).read_text(encoding="utf-8"))
        self.assertEqual(MODULE.update_readme(readme), readme)
        self.assertIn("Doubler Level", readme)

    def test_fixture_render_is_repeatable_and_only_touches_intended_files(self) -> None:
        paths = [MODULE.BRAND_PATH, MODULE.COMPARISON_PATH, MODULE.MATRIX_PATH,
                 MODULE.README_PATH, MODULE.LATENCY_PATH, MODULE.CHECKLIST_PATH,
                 MODULE.STATE_PATH]
        with tempfile.TemporaryDirectory(prefix="xr1-doubler-level-checkpoint-") as directory:
            fixture = Path(directory)
            for relative in paths:
                destination = fixture / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                if relative == MODULE.STATE_PATH:
                    destination.write_text(
                        json.dumps(self.state, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8",
                    )
                else:
                    shutil.copy2(ROOT / relative, destination)
            first = MODULE.render_outputs(fixture, self.commit)
            self.assertEqual(set(first), {fixture / relative for relative in paths})
            MODULE.write_outputs(first)
            second = MODULE.render_outputs(fixture, self.commit)
            self.assertEqual(first, second)
            state = json.loads((fixture / MODULE.STATE_PATH).read_text(encoding="utf-8"))
            MODULE.verify_state(state, self.commit)
            self.assertIn(MODULE.LATENCY_HEADING, (fixture / MODULE.LATENCY_PATH).read_text(encoding="utf-8"))

    def test_implementation_commit_contains_native_wasm_windows_and_regression_tests(self) -> None:
        commit = MODULE.implementation_commit()
        paths = MODULE.subprocess.run(
            ["git", "show", "--format=", "--name-only", commit], cwd=ROOT,
            text=True, check=True, stdout=MODULE.subprocess.PIPE,
            stderr=MODULE.subprocess.PIPE,
        ).stdout.splitlines()
        self.assertTrue({
            "include/tabletfx/effects/looper.hpp",
            "src/web/wasm_chain.cpp",
            "src/audio/wasapi_live_effect_processor.cpp",
            "apps/windows_live_host.cpp",
            "tests/test_looper.cpp",
            "tests/test_wasapi_live_effect_processor.cpp",
        }.issubset(set(paths)))


if __name__ == "__main__":
    unittest.main()
