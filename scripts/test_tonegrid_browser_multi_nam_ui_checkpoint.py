#!/usr/bin/env python3
"""Guard the append-only visible two-slot browser NAM checkpoint."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_multi_nam_worklet_checkpoint as worklet
import test_tonegrid_browser_multi_nam_worklet_checkpoint as worklet_test
from record_tonegrid_browser_multi_nam_ui_checkpoint import (
    NAME,
    RECORD,
    build_updated_state,
    records,
)


class VisibleTwoSlotNamUiCheckpointTests(unittest.TestCase):
    def fixture(self) -> dict:
        return worklet.build_updated_state(worklet_test.fixture_after_c_api())

    def test_appends_record_and_preserves_independent_queues(self) -> None:
        before = self.fixture()
        after = build_updated_state(before)
        self.assertEqual(records(after)[0], RECORD)
        self.assertEqual(after["next_research"], before["next_research"])
        self.assertEqual(after["continuation_cursor"], before["continuation_cursor"])
        self.assertEqual(after["capability_audit_cursor"], before["capability_audit_cursor"])
        roadmap = worklet.roadmap(after)
        nam_item = next(
            item for item in roadmap["remaining"]
            if item.startswith(worklet.previous.NAM_REMAINING_PREFIX)
        )
        self.assertIn("saved-preset/library assignment and distinct-model playback remain open", nam_item)

    def test_is_idempotent(self) -> None:
        once = build_updated_state(self.fixture())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(sum(item.get("name") == NAME for item in records(once)), 1)

    def test_rejects_changed_duplicate_or_stale_state(self) -> None:
        changed = self.fixture()
        worklet.roadmap(changed)["remaining"].append("new unexpected NAM item")
        # The unrelated item is preserved; corrupting the required suffix must fail.
        for index, item in enumerate(worklet.roadmap(changed)["remaining"]):
            if item.startswith(worklet.previous.NAM_REMAINING_PREFIX):
                worklet.roadmap(changed)["remaining"][index] = item.replace(
                    worklet.ROADMAP_REMAINING_APPENDIX, " altered"
                )
        with self.assertRaises(ValueError):
            build_updated_state(changed)
        once = build_updated_state(self.fixture())
        duplicate = copy.deepcopy(once)
        records(duplicate).append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)


if __name__ == "__main__":
    unittest.main()
