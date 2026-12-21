#!/usr/bin/env python3
"""Regression tests for the Linux/JACK MBC profile research recorder."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_mbc_linux_profile_checkpoint import (
    DATE,
    IMPL,
    MAIN,
    NAME,
    RECORD,
    SAVE_AS_IMPL,
    SAVE_AS_NAME,
    SAVE_AS_RECORD,
    build_updated_state,
    updated_text,
)


def fixture_state() -> dict:
    old = {"name": "older record", "details": ["preserve", "all"]}
    return {
        "updated": "2026-12-20",
        "completed_checkpoints": [
            {"name": "ToneGrid full-source feature adoption roadmap", "source_inventory": {"revision": MAIN}},
            copy.deepcopy(RECORD),
            copy.deepcopy(old),
        ],
        "active_goal_checkpoints": [copy.deepcopy(old)],
        "current_checkpoint": {"id": "current"},
        "latest_audit": {"id": "audit"},
        "continuation_cursor": {"id": "continuation"},
        "capability_audit_cursor": {"id": "capability"},
        "next_research": [{"id": f"R{i}"} for i in range(19)],
    }


class LinuxMbcProfileCheckpointTests(unittest.TestCase):
    def test_record_prepends_without_changing_history_or_queues(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["updated"], DATE)
        self.assertEqual(after["completed_checkpoints"][0], SAVE_AS_RECORD)
        self.assertEqual(RECORD["implementation_commit"], IMPL)
        self.assertEqual(SAVE_AS_RECORD["implementation_commit"], SAVE_AS_IMPL)
        self.assertEqual(after["completed_checkpoints"][1:], before["completed_checkpoints"])
        for key in ("active_goal_checkpoints", "current_checkpoint", "latest_audit", "continuation_cursor", "capability_audit_cursor", "next_research"):
            self.assertEqual(after[key], before[key], key)

    def test_text_change_is_validated_and_idempotent(self) -> None:
        original = json.dumps(fixture_state(), ensure_ascii=False, indent=2) + "\n"
        changed = updated_text(original)
        self.assertEqual(json.loads(changed)["completed_checkpoints"][0], SAVE_AS_RECORD)
        self.assertEqual(updated_text(changed), changed)

    def test_stale_source_and_duplicate_record_fail_closed(self) -> None:
        stale = fixture_state()
        stale["completed_checkpoints"][0]["source_inventory"]["revision"] = "other"
        with self.assertRaises(ValueError):
            build_updated_state(stale)
        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend([copy.deepcopy(RECORD), copy.deepcopy(RECORD)])
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        changed_record = fixture_state()
        changed_record["completed_checkpoints"].append({**SAVE_AS_RECORD, "status": "incorrect"})
        with self.assertRaises(ValueError):
            build_updated_state(changed_record)


if __name__ == "__main__":
    unittest.main()
