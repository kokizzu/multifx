#!/usr/bin/env python3
"""Guard regressions for the local browser session editor ledger entry."""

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
from record_tonegrid_session_editor_checkpoint import (
    COMMIT,
    DATE,
    NAME,
    build_updated_state,
    checkpoint,
    prepare_apply_state,
    resolve_commit,
)


def fixture_state() -> dict[str, object]:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        state[key] = [item for item in state[key] if item.get("name") != NAME]
    return state


class SessionEditorCheckpointTests(unittest.TestCase):
    def test_records_pinned_editor_checkpoint_in_both_lists(self) -> None:
        before = fixture_state()
        after = build_updated_state(before, COMMIT)
        expected = checkpoint(COMMIT)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            self.assertEqual(after[key][0], expected)
            self.assertEqual(sum(item.get("name") == NAME for item in after[key]), 1)
        self.assertEqual(expected["source_revision"]["commit"], TONEGRID_MAIN)
        self.assertEqual(expected["source_revision"]["tree"], TONEGRID_TREE)
        self.assertIn("RecordView.h", expected["official_sources"][0])
        self.assertEqual(after["updated"], DATE)

    def test_preserves_cursors_queue_and_all_prior_records(self) -> None:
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

    def test_update_is_idempotent_and_rejects_inconsistent_records(self) -> None:
        once = build_updated_state(fixture_state(), COMMIT)
        self.assertEqual(build_updated_state(once, COMMIT), once)
        duplicate = copy.deepcopy(once)
        duplicate["completed_checkpoints"].append(copy.deepcopy(checkpoint(COMMIT)))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate, COMMIT)
        conflict = copy.deepcopy(once)
        conflict["active_goal_checkpoints"][0]["status"] = "different result"
        with self.assertRaises(ValueError):
            build_updated_state(conflict, COMMIT)

    def test_rejects_other_implementation_source_or_queue(self) -> None:
        with self.assertRaises(ValueError):
            checkpoint("0" * 40)
        with self.assertRaises(ValueError):
            checkpoint("not-a-commit")
        changed_source = fixture_state()
        roadmap = next(
            item for item in changed_source["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        roadmap["source_inventory"]["revision"] = "new source"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source, COMMIT)
        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue, COMMIT)

    def test_apply_refreshes_only_its_reviewed_unpublished_draft(self) -> None:
        base = fixture_state()
        draft = build_updated_state(base, COMMIT)
        draft["completed_checkpoints"][0]["project_controls"]["timeline_edit"] = (
            "Corrected description."
        )
        self.assertEqual(prepare_apply_state(draft, base), base)

    def test_apply_refuses_to_remove_a_committed_record(self) -> None:
        base = build_updated_state(fixture_state(), COMMIT)
        with self.assertRaises(ValueError):
            prepare_apply_state(base, base)

    def test_default_commit_is_the_reviewed_implementation(self) -> None:
        self.assertEqual(resolve_commit(None), COMMIT)
        self.assertEqual(resolve_commit("a" * 40), "a" * 40)


if __name__ == "__main__":
    unittest.main()
