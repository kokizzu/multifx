#!/usr/bin/env python3
"""Regression tests for the guarded ToneGrid correlation research record."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_correlation_checkpoint import (
    DATE,
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    SOURCE_REVISION,
    SOURCE_TREE,
    build_updated_text,
    ensure_source_state,
    matching_record,
)


def fixture_state() -> dict:
    current = {"name": "independent flagship checkpoint", "date": "2026-12-22"}
    return {
        "updated": "2026-12-22",
        "completed_checkpoints": [{"name": "older record", "value": "keep"}],
        "active_goal_checkpoints": [copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_device": "HeadRush Prime"},
        "capability_audit_cursor": {"next_feature": "independent queue"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridCorrelationCheckpointTests(unittest.TestCase):
    def test_appends_pinned_record_without_changing_independent_state(self) -> None:
        before = fixture_state()
        after = json.loads(build_updated_text(json.dumps(before, indent=2) + "\n"))
        self.assertEqual(after["updated"], DATE)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(RECORD["name"], NAME)
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["source_revision"], {
            "commit": SOURCE_REVISION, "tree": SOURCE_TREE,
        })
        self.assertEqual(after["completed_checkpoints"][1:], before["completed_checkpoints"])
        for key in (
            "active_goal_checkpoints", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        ensure_source_state(after)
        self.assertIsNotNone(matching_record(after))

    def test_update_is_idempotent(self) -> None:
        once = build_updated_text(json.dumps(fixture_state(), indent=2) + "\n")
        self.assertEqual(build_updated_text(once), once)

    def test_rejects_changed_pin_duplicate_or_inconsistent_state(self) -> None:
        changed = fixture_state()
        changed["completed_checkpoints"].append({**RECORD, "source_revision": "other"})
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(changed))

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend([copy.deepcopy(RECORD)] * 2)
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(duplicate))

        inconsistent = fixture_state()
        inconsistent["latest_audit"]["name"] = "different checkpoint"
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(inconsistent))

        changed_queue = fixture_state()
        changed_queue["next_research"] = changed_queue["next_research"][:-1]
        with self.assertRaises(ValueError):
            build_updated_text(json.dumps(changed_queue))


if __name__ == "__main__":
    unittest.main()
