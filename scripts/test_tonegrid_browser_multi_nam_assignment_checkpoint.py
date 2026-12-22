#!/usr/bin/env python3
"""Guard the selected-stage browser NAM assignment research record."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_multi_nam_preset_library_checkpoint as library
import test_tonegrid_browser_multi_nam_preset_library_checkpoint as library_test
from record_tonegrid_browser_multi_nam_assignment_checkpoint import (
    NAME,
    NEW_REMAINING_SUFFIX,
    RECORD,
    build_updated_state,
)


class SelectedStageBrowserNamAssignmentCheckpointTests(unittest.TestCase):
    def fixture(self) -> dict:
        prior = library_test.SavedTwoSlotNamLibraryCheckpointTests().fixture()
        return library.build_updated_state(prior)

    def test_appends_record_preserves_cursors_and_closes_only_assignment_gap(self) -> None:
        before = self.fixture()
        after = build_updated_state(before)
        self.assertEqual(library.ui.records(after)[0], RECORD)
        self.assertEqual(after["next_research"], before["next_research"])
        self.assertEqual(after["continuation_cursor"], before["continuation_cursor"])
        self.assertEqual(after["capability_audit_cursor"], before["capability_audit_cursor"])
        matches = [
            item for item in library.ui.roadmap(after)["remaining"]
            if item.startswith(library.ui.worklet.previous.NAM_REMAINING_PREFIX)
        ]
        self.assertEqual(len(matches), 1)
        self.assertTrue(matches[0].endswith(NEW_REMAINING_SUFFIX))
        self.assertNotIn("remains single-target", matches[0])
        self.assertEqual(
            library.ui.roadmap(after)["verification"]["browser_nam_two_slot_assignment"],
            RECORD["status"],
        )

    def test_is_idempotent(self) -> None:
        once = build_updated_state(self.fixture())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(sum(item.get("name") == NAME for item in library.ui.records(once)), 1)

    def test_rejects_duplicate_and_stale_remaining_state(self) -> None:
        once = build_updated_state(self.fixture())
        duplicate = copy.deepcopy(once)
        library.ui.records(duplicate).append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)
        stale = self.fixture()
        target = library.ui.roadmap(stale)
        for index, item in enumerate(target["remaining"]):
            if item.startswith(library.ui.worklet.previous.NAM_REMAINING_PREFIX):
                target["remaining"][index] = item + " unexpected change"
        with self.assertRaises(ValueError):
            build_updated_state(stale)


if __name__ == "__main__":
    unittest.main()
