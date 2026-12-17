"""Regression tests for the guarded browser NAM preset-binding ledger."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_nam_assets_checkpoint as nam_assets
import test_tonegrid_browser_nam_assets_checkpoint as nam_assets_test
from record_tonegrid_browser_nam_preset_binding_checkpoint import (
    BROWSER_GRAPH_GATE,
    BROWSER_NAM_CONTROL,
    BROWSER_PRESET_CONTROL,
    CHECKPOINT_STATUS,
    DATE,
    IMPLEMENTATION_COMMIT,
    NAME,
    PREVIOUS_BROWSER_NAM_CONTROL,
    PREVIOUS_BROWSER_GRAPH_GATE,
    PREVIOUS_BROWSER_PRESET_CONTROL,
    PREVIOUS_BROWSER_PRESET_CONTROL_ALT,
    PREVIOUS_STATUS_PREFIX,
    RECORD,
    STATUS_PREFIX,
    build_updated_state,
    roadmap,
)


class ToneGridBrowserNamPresetBindingCheckpointTests(unittest.TestCase):
    def setUp(self) -> None:
        self.base = nam_assets_test.fixture_state()
        target = roadmap(self.base)
        target["project_controls"] += (
            " " + PREVIOUS_BROWSER_NAM_CONTROL + " " + PREVIOUS_BROWSER_PRESET_CONTROL
            + " " + PREVIOUS_BROWSER_PRESET_CONTROL_ALT
        )
        target["status"] = PREVIOUS_STATUS_PREFIX + " Previous browser NAM status."
        self.after_previous = nam_assets.build_updated_state(self.base)
        roadmap(self.after_previous)["remaining"][1] = PREVIOUS_BROWSER_GRAPH_GATE

    def test_appends_record_and_preserves_independent_state(self) -> None:
        before = copy.deepcopy(self.after_previous)
        after = build_updated_state(before)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(after["completed_checkpoints"][1]["name"], nam_assets.NAME)
        self.assertEqual(len(after["completed_checkpoints"]), len(before["completed_checkpoints"]) + 1)
        target = roadmap(after)
        self.assertEqual(target["remaining"][1], BROWSER_GRAPH_GATE)
        self.assertIn(BROWSER_NAM_CONTROL, target["project_controls"])
        self.assertIn(BROWSER_PRESET_CONTROL, target["project_controls"])
        self.assertNotIn(PREVIOUS_BROWSER_NAM_CONTROL, target["project_controls"])
        self.assertNotIn(PREVIOUS_BROWSER_PRESET_CONTROL, target["project_controls"])
        self.assertNotIn(PREVIOUS_BROWSER_PRESET_CONTROL_ALT, target["project_controls"])
        self.assertTrue(target["status"].startswith(STATUS_PREFIX))
        self.assertEqual(target["verification"]["browser_nam_preset_binding"], CHECKPOINT_STATUS)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["source_revision"]["tonegrid_commit"], nam_assets.TONEGRID_REVISION)
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "previous_checkpoint", "previous_checkpoint_commit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(after["next_research"]), 19)

    def test_updates_only_the_expected_gate_and_is_idempotent(self) -> None:
        after = build_updated_state(self.after_previous)
        again = build_updated_state(after)
        self.assertEqual(again, after)
        self.assertEqual(after["updated"], DATE)
        self.assertEqual(
            sum(item.get("name") == NAME for item in after["completed_checkpoints"]), 1,
        )

    def test_rejects_changed_gate(self) -> None:
        changed_gate = copy.deepcopy(self.after_previous)
        roadmap(changed_gate)["remaining"][1] = "changed by another research task"
        with self.assertRaises(ValueError):
            build_updated_state(changed_gate)

        self.assertNotEqual(PREVIOUS_BROWSER_GRAPH_GATE, BROWSER_GRAPH_GATE)

    def test_rejects_duplicate_or_conflicting_record(self) -> None:
        duplicate = build_updated_state(self.after_previous)
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        conflicting = copy.deepcopy(duplicate)
        conflicting["completed_checkpoints"][-1]["status"] = "different"
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)


if __name__ == "__main__":
    unittest.main()
