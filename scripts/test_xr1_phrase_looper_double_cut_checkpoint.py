#!/usr/bin/env python3
"""Regression tests for the XR1 Phrase Looper Double/Cut ledger update."""

from __future__ import annotations

import copy
import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts/record_xr1_phrase_looper_double_cut_checkpoint.py"
SPEC = importlib.util.spec_from_file_location("record_xr1_phrase_looper_double_cut_checkpoint", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("could not load checkpoint updater")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class PhraseLooperDoubleCutCheckpointTests(unittest.TestCase):
    def setUp(self) -> None:
        self.state = {
            "current_checkpoint": {"name": MODULE.PREVIOUS_NAME},
            "latest_audit": {
                "name": MODULE.PREVIOUS_NAME,
                "official_sources": [
                    {"title": "XR1 Looper manual", "url": MODULE.MANUAL_URL},
                    {"title": "XR1 FAQ", "url": MODULE.FAQ_URL},
                ],
                "source_urls": [],
                "official_source": {"urls": []},
            },
            "completed_checkpoints": [
                *({"name": f"prior-{index}"} for index in range(217)),
                {"name": MODULE.PREVIOUS_NAME},
            ],
            "next_research": [{"id": index} for index in range(19)],
            "capability_audit_cursor": {"next": "unchanged"},
            "active_goal_checkpoints": [{"name": MODULE.ACTIVE_NAME}],
        }
        self.commit = "0123456789abcdef0123456789abcdef01234567"

    def test_update_appends_checkpoint_and_preserves_independent_queues(self) -> None:
        queued_before = copy.deepcopy(self.state["next_research"])
        capability_before = copy.deepcopy(self.state["capability_audit_cursor"])
        active_count_before = len(self.state["active_goal_checkpoints"])

        updated = MODULE.update_state(self.state, self.commit)

        self.assertEqual(updated["current_checkpoint"]["name"], MODULE.CHECKPOINT_NAME)
        self.assertEqual(updated["previous_checkpoint"]["name"], MODULE.PREVIOUS_NAME)
        self.assertEqual(len(updated["completed_checkpoints"]), 219)
        self.assertEqual(updated["completed_checkpoints"][-1]["name"], MODULE.CHECKPOINT_NAME)
        self.assertEqual(updated["previous_checkpoint_commit"], self.commit)
        self.assertEqual(updated["next_research"], queued_before)
        self.assertEqual(updated["capability_audit_cursor"], capability_before)
        self.assertEqual(len(updated["active_goal_checkpoints"]), active_count_before)
        self.assertEqual(len(updated["next_research"]), 19)

    def test_state_update_is_idempotent(self) -> None:
        first = MODULE.update_state(self.state, self.commit)
        second = MODULE.update_state(first, self.commit)
        self.assertEqual(first, second)

    def test_state_update_rejects_changed_cursor(self) -> None:
        stale = copy.deepcopy(self.state)
        stale["current_checkpoint"]["name"] = "unrelated work"
        with self.assertRaises(SystemExit):
            MODULE.update_state(stale, self.commit)

    def test_live_later_cursor_rejects_historical_update_without_mutation(self) -> None:
        current = MODULE.load_state()
        original = copy.deepcopy(current)
        with self.assertRaisesRegex(SystemExit, "current research item changed"):
            MODULE.update_state(current, self.commit)
        self.assertEqual(current, original)

    def test_matrix_updates_both_control_and_memory_records_once(self) -> None:
        source = MODULE.MATRIX_CONTROL_OLD + "\n" + MODULE.MATRIX_MEMORY_OLD
        once = MODULE.update_matrix(source)
        twice = MODULE.update_matrix(once)
        self.assertEqual(once, twice)
        self.assertIn("Cut at Playhead", once)
        self.assertIn("3,072,312/3,072,232 B", once)
        self.assertEqual(once.count("1,024 interleaved samples per callback"), 1)

    def test_markdown_append_helpers_are_idempotent(self) -> None:
        latency = MODULE.append_once("existing\n", MODULE.LATENCY_HEADING, MODULE.LATENCY_SECTION.strip(), "latency")
        self.assertEqual(
            MODULE.append_once(latency, MODULE.LATENCY_HEADING, MODULE.LATENCY_SECTION, "latency"),
            latency,
        )
        checklist_addition = MODULE.CHECKLIST_HEADING + "\nentry"
        checklist = MODULE.append_once("existing\n", MODULE.CHECKLIST_HEADING, checklist_addition, "checklist")
        self.assertEqual(
            MODULE.append_once(checklist, MODULE.CHECKLIST_HEADING, checklist_addition, "checklist"),
            checklist,
        )

    def test_implementation_commit_is_found_below_later_docs_commits(self) -> None:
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
        }.issubset(set(paths)))


if __name__ == "__main__":
    unittest.main()
