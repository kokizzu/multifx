#!/usr/bin/env python3
"""Guard the saved two-slot browser NAM preset/library checkpoint."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_multi_nam_ui_checkpoint as ui
import test_tonegrid_browser_multi_nam_ui_checkpoint as ui_test
from record_tonegrid_browser_multi_nam_preset_library_checkpoint import NAME, NEW_REMAINING_SUFFIX, RECORD, build_updated_state


class SavedTwoSlotNamLibraryCheckpointTests(unittest.TestCase):
    def fixture(self) -> dict:
        return ui.build_updated_state(ui_test.VisibleTwoSlotNamUiCheckpointTests().fixture())

    def test_appends_record_preserves_cursors_and_updates_only_nam_item(self) -> None:
        before = self.fixture()
        after = build_updated_state(before)
        self.assertEqual(ui.records(after)[0], RECORD)
        self.assertEqual(after["next_research"], before["next_research"])
        self.assertEqual(after["continuation_cursor"], before["continuation_cursor"])
        self.assertEqual(after["capability_audit_cursor"], before["capability_audit_cursor"])
        matches = [item for item in ui.roadmap(after)["remaining"] if item.startswith(ui.worklet.previous.NAM_REMAINING_PREFIX)]
        self.assertEqual(len(matches), 1)
        self.assertTrue(matches[0].endswith(NEW_REMAINING_SUFFIX))

    def test_is_idempotent(self) -> None:
        once = build_updated_state(self.fixture())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(sum(item.get("name") == NAME for item in ui.records(once)), 1)

    def test_rejects_duplicate_and_stale_remaining_state(self) -> None:
        once = build_updated_state(self.fixture())
        duplicate = copy.deepcopy(once)
        ui.records(duplicate).append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)
        stale = self.fixture()
        target = ui.roadmap(stale)
        for index, item in enumerate(target["remaining"]):
            if item.startswith(ui.worklet.previous.NAM_REMAINING_PREFIX):
                target["remaining"][index] = item + " unexpected change"
        with self.assertRaises(ValueError):
            build_updated_state(stale)


if __name__ == "__main__":
    unittest.main()
