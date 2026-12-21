#!/usr/bin/env python3
"""Guard the published bounded session timeline-edit checkpoint."""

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
from record_tonegrid_session_edit_checkpoint import (
    COMMIT,
    DATE,
    NAME,
    build_updated_state,
    checkpoint,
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


class SessionEditCheckpointTests(unittest.TestCase):
    def test_adds_exact_published_record_to_both_lists(self) -> None:
        before = fixture_state()
        after = build_updated_state(before, COMMIT)
        expected = checkpoint(COMMIT)
        self.assertEqual(expected["implementation_commit"], COMMIT)
        self.assertEqual(expected["source_revision"]["commit"], TONEGRID_MAIN)
        self.assertEqual(expected["source_revision"]["tree"], TONEGRID_TREE)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            self.assertEqual(after[key][0], expected)
            self.assertEqual(sum(item.get("name") == NAME for item in after[key]), 1)
        self.assertEqual(after["updated"], DATE)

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

    def test_is_idempotent_and_rejects_conflicting_duplicate(self) -> None:
        once = build_updated_state(fixture_state(), COMMIT)
        self.assertEqual(build_updated_state(once, COMMIT), once)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            changed = copy.deepcopy(once)
            changed[key][0]["status"] = "different published commit"
            with self.subTest(key=key), self.assertRaises(ValueError):
                build_updated_state(changed, COMMIT)

    def test_source_semantics_limits_and_audio_boundary_are_recorded(self) -> None:
        record = checkpoint(COMMIT)
        controls = record["project_controls"]
        self.assertIn("eraseInterval", controls["tonegrid_source_behavior"])
        self.assertIn("right range's source offset", controls["tonegrid_source_behavior"])
        self.assertIn("[start,end)", controls["delete_and_punch"])
        self.assertIn("track", controls["delete_and_punch"])
        self.assertIn("verified take and backing indexes", controls["document_validation"])
        self.assertIn("48 segment", controls["document_validation"])
        self.assertIn("16 KiB", controls["document_validation"])
        self.assertIn("v2 backing lane", controls["document_validation"])
        self.assertIn("0%", controls["audio_boundary"])
        self.assertIn("AudioTimeline.h", record["official_sources"][0])
        self.assertIn("RecordSession.h", record["official_sources"][1])
        self.assertIn("AGPL-3.0-only", record["qualification"])
        with self.assertRaises(ValueError):
            checkpoint("0" * 40)

    def test_rejects_invalid_commit_or_changed_source_and_queue(self) -> None:
        with self.assertRaises(ValueError):
            checkpoint("not-a-commit")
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
