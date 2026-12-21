#!/usr/bin/env python3
"""Guard append-only research for browser backing-lane timeline edits."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_nam_cli_provenance_checkpoint import (
    CURRENT_CHECKPOINT,
    PREVIOUS_CHECKPOINT_COMMIT,
    ROADMAP_NAME,
    TONEGRID_MAIN,
    TONEGRID_TREE,
)
from record_tonegrid_session_backing_edit_checkpoint import (
    COMMIT,
    DATE,
    NAME,
    build_updated_state,
    checkpoint,
    resolve_commit,
)


def fixture_state() -> dict[str, object]:
    cursor = {"name": CURRENT_CHECKPOINT, "retained": True}
    roadmap = {
        "name": ROADMAP_NAME,
        "source_inventory": {"revision": TONEGRID_MAIN, "tree": TONEGRID_TREE},
    }
    return {
        "updated": DATE,
        "previous_checkpoint_commit": PREVIOUS_CHECKPOINT_COMMIT,
        "current_checkpoint": copy.deepcopy(cursor),
        "latest_audit": copy.deepcopy(cursor),
        "completed_checkpoints": [roadmap, copy.deepcopy(cursor)],
        "active_goal_checkpoints": [copy.deepcopy(cursor)],
        "continuation_cursor": {"next_device": "XR1"},
        "capability_audit_cursor": {"queue": "display audit"},
        "next_research": [{"index": index} for index in range(19)],
    }


class SessionBackingEditCheckpointTests(unittest.TestCase):
    def test_default_verification_commit_is_the_implementation_commit(self) -> None:
        self.assertEqual(resolve_commit(None), COMMIT)
        self.assertEqual(resolve_commit("a" * 40), "a" * 40)

    def test_adds_exact_published_record_to_both_lists(self) -> None:
        after = build_updated_state(fixture_state(), COMMIT)
        expected = checkpoint(COMMIT)
        self.assertEqual(expected["source_revision"]["commit"], TONEGRID_MAIN)
        self.assertEqual(expected["source_revision"]["tree"], TONEGRID_TREE)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            self.assertEqual(after[key][0], expected)
            self.assertEqual(sum(item.get("name") == NAME for item in after[key]), 1)

    def test_preserves_both_cursors_queue_and_prior_records(self) -> None:
        before = fixture_state()
        after = build_updated_state(before, COMMIT)
        for key in (
            "previous_checkpoint_commit", "current_checkpoint", "latest_audit",
            "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(after["completed_checkpoints"][1:], before["completed_checkpoints"])
        self.assertEqual(after["active_goal_checkpoints"][1:], before["active_goal_checkpoints"])
        self.assertEqual(len(after["next_research"]), 19)

    def test_is_idempotent_and_rejects_a_conflicting_duplicate(self) -> None:
        once = build_updated_state(fixture_state(), COMMIT)
        self.assertEqual(build_updated_state(once, COMMIT), once)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            changed = copy.deepcopy(once)
            changed[key][0]["status"] = "different published commit"
            with self.subTest(key=key), self.assertRaises(ValueError):
                build_updated_state(changed, COMMIT)

    def test_records_source_controls_limits_license_and_zero_callback_work(self) -> None:
        record = checkpoint(COMMIT)
        controls = record["project_controls"]
        self.assertIn("right range's source", controls["tonegrid_source_behavior"])
        self.assertIn("already attached", controls["backing_edits"])
        self.assertIn("both guitar lanes", controls["backing_edits"])
        self.assertIn("48-segment", controls["validation"])
        self.assertIn("pruned", controls["backing_edits"])
        self.assertIn("0%", controls["audio_boundary"])
        self.assertIn("AudioTimeline.h", record["official_sources"][0])
        self.assertIn("RecordSession.h", record["official_sources"][1])
        self.assertIn("AGPL-3.0-only", record["qualification"])
        self.assertEqual(record["implementation_commit"], COMMIT)

    def test_rejects_invalid_commit_and_changed_source_or_queue(self) -> None:
        with self.assertRaises(ValueError):
            checkpoint("not-a-commit")
        with self.assertRaises(ValueError):
            checkpoint("0" * 40)
        changed_source = fixture_state()
        changed_source["completed_checkpoints"][0]["source_inventory"]["tree"] = "other"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source, COMMIT)
        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue, COMMIT)


if __name__ == "__main__":
    unittest.main()
