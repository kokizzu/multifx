#!/usr/bin/env python3
"""Guard the append-only ToneGrid Windows parameter-edit ledger checkpoint."""

from __future__ import annotations

import copy
import json
import unittest

from record_tonegrid_windows_parameter_edit_checkpoint import (
    COMMIT,
    DATE,
    DOC_COMMIT,
    NAME,
    build_updated_state,
    checkpoint,
    prepare_apply_state,
)
from record_tonegrid_nam_cli_provenance_checkpoint import STATE_PATH


def fixture_state() -> dict[str, object]:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        state[key] = [item for item in state[key] if item.get("name") != NAME]
    return state


class WindowsParameterEditCheckpointTests(unittest.TestCase):
    def test_appends_to_both_histories_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        expected = checkpoint(COMMIT)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            self.assertEqual(after[key][0], expected)
            self.assertEqual(sum(item.get("name") == NAME for item in after[key]), 1)
            self.assertEqual(after[key][1:], before[key])
        for key in (
            "continuation_cursor", "capability_audit_cursor", "current_checkpoint",
            "latest_audit", "previous_checkpoint", "previous_checkpoint_commit",
            "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(after["updated"], DATE)
        self.assertEqual(expected["implementation_commit"], COMMIT)
        self.assertEqual(expected["documentation_commit"], DOC_COMMIT)

    def test_update_is_idempotent_and_rejects_conflicting_history(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        duplicate = copy.deepcopy(once)
        duplicate["completed_checkpoints"].append(copy.deepcopy(checkpoint()))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)
        changed = copy.deepcopy(once)
        changed["active_goal_checkpoints"][0]["status"] = "unexpected"
        with self.assertRaises(ValueError):
            build_updated_state(changed)

    def test_wrong_commit_source_or_queue_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            checkpoint("0" * 40)
        changed_source = fixture_state()
        roadmap = next(
            item for item in changed_source["completed_checkpoints"]
            if item.get("name") == "ToneGrid full-source feature adoption roadmap"
        )
        roadmap["source_inventory"]["revision"] = "changed-source"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source)
        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

    def test_apply_removes_only_its_uncommitted_draft(self) -> None:
        base = fixture_state()
        draft = build_updated_state(base)
        self.assertEqual(prepare_apply_state(draft, base), base)
        with self.assertRaises(ValueError):
            prepare_apply_state(draft, draft)


def run_tests() -> None:
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        WindowsParameterEditCheckpointTests
    )
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)


if __name__ == "__main__":
    run_tests()
