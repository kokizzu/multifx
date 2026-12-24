#!/usr/bin/env python3
"""Guard tests for the portable Cabinet IR host verification record."""

from __future__ import annotations

import copy
import unittest

from record_cabinet_ir_portable_host_checkpoint import (
    BASE_CHECKPOINT,
    BASE_PREVIOUS_COMMIT,
    DOCS_COMMIT,
    NAME,
    RECORD,
    build_updated_state,
)


def fixture_state() -> dict[str, object]:
    current = {
        "name": BASE_CHECKPOINT,
        "date": "2026-12-24",
        "category": "FIR phase alignment",
        "status": "Previous checkpoint remains qualified.",
    }
    prior = {"name": "older", "status": "preserved"}
    return {
        "repository": "https://github.com/kokizzu/multifx",
        "primary_branch": "main",
        "updated": "2026-12-24",
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "previous_checkpoint": copy.deepcopy(prior),
        "previous_checkpoint_commit": BASE_PREVIOUS_COMMIT,
        "completed_checkpoints": [copy.deepcopy(prior)],
        "active_goal_checkpoints": [copy.deepcopy(prior)],
        "continuation_cursor": {"next_feature": "preserve prior cursor"},
        "capability_audit_cursor": {"next_device": "preserve independent cursor"},
        "next_research": [{"id": index} for index in range(19)],
    }


class CabinetIrPortableHostCheckpointTests(unittest.TestCase):
    def test_records_results_and_preserves_independent_queues(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["current_checkpoint"]["name"], NAME)
        self.assertEqual(after["latest_audit"], RECORD)
        self.assertEqual(after["previous_checkpoint"], before["current_checkpoint"])
        self.assertEqual(after["previous_checkpoint_commit"], "5ae414a04c3ac9543b45605761c560fa836afb88")
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            self.assertEqual(after[key][0], RECORD)
            self.assertEqual(sum(item.get("name") == NAME for item in after[key]), 1)
        self.assertEqual(after["capability_audit_cursor"], before["capability_audit_cursor"])
        self.assertEqual(after["next_research"], before["next_research"])
        self.assertIn(DOCS_COMMIT, after["current_checkpoint"]["status"])

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)

    def test_changed_base_queue_and_duplicate_records_fail_closed(self) -> None:
        changed_base = fixture_state()
        changed_base["current_checkpoint"]["name"] = "different checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(changed_base)
        changed_commit = fixture_state()
        changed_commit["previous_checkpoint_commit"] = "unexpected"
        with self.assertRaises(ValueError):
            build_updated_state(changed_commit)
        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)
        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)


if __name__ == "__main__":
    unittest.main()
