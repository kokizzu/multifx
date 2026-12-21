#!/usr/bin/env python3
"""Guard the pinned ToneGrid browser session preview research record."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_nam_cli_provenance_checkpoint import (
    ROADMAP_NAME,
    STATE_PATH,
    TONEGRID_MAIN,
    TONEGRID_TREE,
)
from record_tonegrid_session_preview_checkpoint import (
    COMMIT,
    DATE,
    NAME,
    build_updated_state,
    checkpoint,
    prepare_apply_state,
)


def fixture_state() -> dict[str, object]:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        state[key] = [item for item in state[key] if item.get("name") != NAME]
    return state


class SessionPreviewCheckpointTests(unittest.TestCase):
    def test_records_preview_and_source_identity_in_both_lists(self) -> None:
        before = fixture_state()
        after = build_updated_state(before, COMMIT)
        expected = checkpoint(COMMIT)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            self.assertEqual(after[key][0], expected)
            self.assertEqual(sum(item.get("name") == NAME for item in after[key]), 1)
            self.assertEqual(len(after[key]), len(before[key]) + 1)
        self.assertEqual(expected["source_revision"]["commit"], TONEGRID_MAIN)
        self.assertEqual(expected["source_revision"]["tree"], TONEGRID_TREE)
        self.assertEqual(expected["source_identity_review"]["claimed_source_home_api_result"],
                         "404 on 2026-12-21")
        self.assertIn(
            "same bounded offline-render Blob",
            expected["project_controls"]["preview_and_download"],
        )
        self.assertIn("browser/OS managed", expected["project_controls"]["audio_boundary"])
        self.assertEqual(after["updated"], DATE)

    def test_preserves_roadmap_queue_cursors_and_prior_records(self) -> None:
        before = fixture_state()
        after = build_updated_state(before, COMMIT)
        for key in (
            "previous_checkpoint", "previous_checkpoint_commit", "current_checkpoint",
            "latest_audit", "continuation_cursor", "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(after["completed_checkpoints"][1:], before["completed_checkpoints"])
        self.assertEqual(after["active_goal_checkpoints"][1:], before["active_goal_checkpoints"])
        self.assertEqual(len(after["next_research"]), 19)

    def test_update_is_idempotent_and_rejects_conflicting_history(self) -> None:
        once = build_updated_state(fixture_state(), COMMIT)
        self.assertEqual(build_updated_state(once, COMMIT), once)
        duplicate = copy.deepcopy(once)
        duplicate["completed_checkpoints"].append(copy.deepcopy(checkpoint(COMMIT)))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate, COMMIT)
        changed = copy.deepcopy(once)
        changed["completed_checkpoints"][0]["status"] = "changed"
        with self.assertRaises(ValueError):
            build_updated_state(changed, COMMIT)

    def test_rejects_wrong_commit_source_or_queue(self) -> None:
        with self.assertRaises(ValueError):
            checkpoint("0" * 40)
        with self.assertRaises(ValueError):
            checkpoint("not-a-commit")
        changed_source = fixture_state()
        roadmap = next(
            item for item in changed_source["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        roadmap["source_inventory"]["revision"] = "changed source"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source, COMMIT)
        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue, COMMIT)

    def test_apply_only_refreshes_its_unpublished_reviewed_draft(self) -> None:
        base = fixture_state()
        draft = build_updated_state(base, COMMIT)
        draft["completed_checkpoints"][0]["status"] = "corrected wording"
        self.assertEqual(prepare_apply_state(draft, base), base)

    def test_apply_refuses_to_remove_a_committed_record(self) -> None:
        base = build_updated_state(fixture_state(), COMMIT)
        with self.assertRaises(ValueError):
            prepare_apply_state(base, base)


if __name__ == "__main__":
    unittest.main()
