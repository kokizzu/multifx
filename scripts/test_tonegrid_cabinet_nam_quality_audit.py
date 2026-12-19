#!/usr/bin/env python3
"""Regression tests for the guarded ToneGrid Cabinet/NAM quality audit."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_cabinet_nam_quality_audit import (
    CABINET_GAP,
    CURRENT_CHECKPOINT,
    DOC_BASE_COMMIT,
    NAME,
    NAM_QUALITY_GAP,
    RECORD,
    ROADMAP_NAME,
    SOURCE_REVISION,
    SOURCE_TREE,
    build_updated_text,
    has_matching_record,
    validate_guard_state,
)


def fixture_state() -> dict[str, object]:
    checkpoint = {"name": CURRENT_CHECKPOINT, "date": "2026-12-19"}
    roadmap = {
        "name": ROADMAP_NAME,
        "source_inventory": {"revision": SOURCE_REVISION, "tree": SOURCE_TREE},
        "remaining": ["existing source adoption work"],
    }
    return {
        "updated": "2026-12-19",
        "previous_checkpoint_commit": "39bb5fc6907b1f3f40512536245b3be86ab57462",
        "current_checkpoint": copy.deepcopy(checkpoint),
        "latest_audit": copy.deepcopy(checkpoint),
        "completed_checkpoints": [roadmap, {"name": "older checkpoint"}],
        "active_goal_checkpoints": [copy.deepcopy(checkpoint)],
        "continuation_cursor": {"next": "preserve this"},
        "capability_audit_cursor": {"next": "preserve that"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridCabinetNamQualityAuditTests(unittest.TestCase):
    def test_record_contains_exact_revision_and_unresolved_gaps(self) -> None:
        self.assertEqual(RECORD["source_revision"]["commit"], SOURCE_REVISION)
        self.assertEqual(RECORD["source_revision"]["tree"], SOURCE_TREE)
        self.assertEqual(RECORD["remaining"], [CABINET_GAP, NAM_QUALITY_GAP])
        self.assertIn("16 MiB", RECORD["cabinet_library"]["source_behavior"])
        self.assertIn("80–8000 Hz", RECORD["cabinet_library"]["source_behavior"])
        self.assertIn("defaults to Full", RECORD["nam_a2_quality"]["source_behavior"])
        self.assertIn("per-model", RECORD["nam_a2_quality"]["performance_claim"])
        self.assertEqual(DOC_BASE_COMMIT, "ea0bbd6244f9c725b71a812bc0113e2547c0ef42")

    def test_append_preserves_current_checkpoint_cursors_and_queue(self) -> None:
        before_state = fixture_state()
        before = json.dumps(before_state, indent=2) + "\n"
        after = build_updated_text(before)
        after_state = json.loads(after)

        self.assertEqual(after_state["updated"], "2026-12-19")
        self.assertEqual(after_state["completed_checkpoints"][0], RECORD)
        self.assertEqual(after_state["completed_checkpoints"][1:], before_state["completed_checkpoints"])
        for key in (
            "previous_checkpoint_commit",
            "current_checkpoint",
            "latest_audit",
            "active_goal_checkpoints",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after_state[key], before_state[key], key)
        self.assertTrue(has_matching_record(after_state))

    def test_idempotence_and_stale_state_fail_closed(self) -> None:
        first = build_updated_text(json.dumps(fixture_state(), indent=2) + "\n")
        self.assertEqual(build_updated_text(first), first)

        stale_revision = fixture_state()
        stale_revision["completed_checkpoints"][0]["source_inventory"]["revision"] = "changed"
        with self.assertRaises(ValueError):
            validate_guard_state(stale_revision)

        changed_checkpoint = fixture_state()
        changed_checkpoint["latest_audit"]["name"] = "concurrent checkpoint"
        with self.assertRaises(ValueError):
            validate_guard_state(changed_checkpoint)

        duplicate = json.loads(first)
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            has_matching_record(duplicate)


if __name__ == "__main__":
    unittest.main()
