#!/usr/bin/env python3
"""Guard the browser saved-preset edit-copy ledger update."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_preset_library_checkpoint as preset_library
import test_tonegrid_browser_preset_library_checkpoint as preset_library_test
from record_tonegrid_browser_preset_edit_copy_checkpoint import (
    NAME,
    NEW_REMAINING,
    OLD_REMAINING,
    RECORD,
    STATUS,
    build_updated_state,
)


class BrowserPresetEditCopyCheckpointTests(unittest.TestCase):
    def fixture(self) -> dict:
        state = preset_library.build_updated_state(preset_library_test.fixture_state())
        preset_library.roadmap(state)["remaining"].append(OLD_REMAINING)
        return state

    def test_adds_one_record_and_preserves_independent_queues(self) -> None:
        before = self.fixture()
        after = build_updated_state(before)
        self.assertEqual(preset_library.records(after)[0], RECORD)
        self.assertEqual(len(preset_library.records(after)), len(preset_library.records(before)) + 1)
        self.assertEqual(after["next_research"], before["next_research"])
        self.assertEqual(after["continuation_cursor"], before["continuation_cursor"])
        self.assertEqual(after["capability_audit_cursor"], before["capability_audit_cursor"])
        self.assertEqual(after["current_checkpoint"], before["current_checkpoint"])
        self.assertEqual(after["latest_audit"], before["latest_audit"])
        self.assertEqual(len(after["next_research"]), 19)

        roadmap = preset_library.roadmap(after)
        self.assertIn("browser_preset_edit_copy", roadmap["verification"])
        self.assertEqual(roadmap["verification"]["browser_preset_edit_copy"], STATUS)
        self.assertEqual(sum(item == OLD_REMAINING for item in roadmap["remaining"]), 0)
        self.assertEqual(sum(item == NEW_REMAINING for item in roadmap["remaining"]), 1)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(self.fixture())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in preset_library.records(once)), 1,
        )

    def test_rejects_duplicate_conflicting_record_and_stale_remaining(self) -> None:
        once = build_updated_state(self.fixture())
        duplicate = copy.deepcopy(once)
        preset_library.records(duplicate).append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        conflict = copy.deepcopy(once)
        record = next(item for item in preset_library.records(conflict) if item.get("name") == NAME)
        record["status"] = "conflict"
        with self.assertRaises(ValueError):
            build_updated_state(conflict)

        stale = self.fixture()
        roadmap = preset_library.roadmap(stale)
        index = roadmap["remaining"].index(OLD_REMAINING)
        roadmap["remaining"][index] += " changed by another checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(stale)


if __name__ == "__main__":
    unittest.main()
