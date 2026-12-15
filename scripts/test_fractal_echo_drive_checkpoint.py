#!/usr/bin/env python3
"""Regression tests for the Fractal Echo Drive research ledger updater."""

from __future__ import annotations

import copy
import unittest

from record_fractal_echo_drive_checkpoint import (
    APPLIED_LINES,
    DATE,
    EXPECTED_CURRENT,
    IMPLEMENTATION_COMMIT,
    LEDGER_PENDING_LINE,
    NAME,
    PREVIOUS_COMMIT,
    PENDING_LINE,
    BENCHMARK_CURRENT_NOTE,
    BENCHMARK_PREFIX,
    build_updated_state,
    published_checklist_text,
    update_checklist_text,
)


def fixture_state() -> dict:
    previous = {
        "name": EXPECTED_CURRENT,
        "date": DATE,
        "status": f"Feature commit {PREVIOUS_COMMIT} is published and verified.",
    }
    return {
        "completed_checkpoints": [copy.deepcopy(previous)],
        "active_goal_checkpoints": [],
        "next_research": [{"id": f"R{i:02d}"} for i in range(19)],
        "continuation_cursor": {
            "next_device": "Line 6 Helix Stadium XL",
            "other_cursor": {"source": "keep"},
        },
        "previous_checkpoint": {"name": "older"},
        "previous_checkpoint_commit": PREVIOUS_COMMIT,
        "current_checkpoint": {"name": EXPECTED_CURRENT, "status": previous["status"]},
        "latest_audit": copy.deepcopy(previous),
        "unrelated_independent_queue": ["expression", "display", "Shopee"],
    }


class EchoDriveCheckpointTests(unittest.TestCase):
    def test_updates_current_and_preserves_independent_queues(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["current_checkpoint"]["name"], NAME)
        self.assertEqual(after["current_checkpoint"]["picker_index"], 72)
        self.assertEqual(after["previous_checkpoint"]["name"], EXPECTED_CURRENT)
        self.assertEqual(after["previous_checkpoint_commit"], PREVIOUS_COMMIT)
        self.assertEqual(after["next_research"], before["next_research"])
        self.assertEqual(after["continuation_cursor"], before["continuation_cursor"])
        self.assertEqual(
            after["unrelated_independent_queue"], before["unrelated_independent_queue"]
        )
        self.assertEqual(after["latest_audit"]["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(len(after["completed_checkpoints"]), 2)
        self.assertEqual(len(after["active_goal_checkpoints"]), 1)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(len(twice["completed_checkpoints"]), 2)
        self.assertEqual(len(twice["active_goal_checkpoints"]), 1)
        self.assertEqual(twice["previous_checkpoint_commit"], PREVIOUS_COMMIT)

    def test_stale_checkpoint_or_queue_is_rejected(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "different concurrent checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(stale)
        short_queue = fixture_state()
        short_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(short_queue)

    def test_checklist_marker_is_safe_and_idempotent(self) -> None:
        text = f"before\n{BENCHMARK_PREFIX} previous host was busy.\n{PENDING_LINE}\nafter\n"
        updated = update_checklist_text(text)
        self.assertIn(APPLIED_LINES, updated)
        self.assertIn(BENCHMARK_CURRENT_NOTE, updated)
        self.assertEqual(update_checklist_text(updated), updated)
        with self.assertRaises(ValueError):
            update_checklist_text("unrelated checklist\n")
        self.assertIn(LEDGER_PENDING_LINE, updated)

    def test_published_commit_is_recorded_idempotently(self) -> None:
        pending = update_checklist_text(f"{BENCHMARK_PREFIX} previous host was busy.\n{PENDING_LINE}\n")
        commit = "a" * 40
        published = published_checklist_text(pending, commit)
        self.assertIn(f"Published Echo Drive research-state/checklist ledger commit `{commit}`", published)
        self.assertNotIn(LEDGER_PENDING_LINE, published)
        self.assertEqual(published_checklist_text(published, commit), published)


if __name__ == "__main__":
    unittest.main()
