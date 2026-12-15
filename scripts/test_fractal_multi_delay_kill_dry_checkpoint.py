#!/usr/bin/env python3
"""Regression tests for the Fractal Kill Dry ledger updater."""

from __future__ import annotations

import copy
import unittest

from record_fractal_multi_delay_kill_dry_checkpoint import (
    APPLY_PENDING,
    DATE,
    EXPECTED_CURRENT,
    IMPLEMENTATION_COMMIT,
    NAME,
    PREVIOUS_COMMIT,
    PUBLISH_PENDING,
    RECORD,
    build_updated_state,
    published_checklist_text,
    update_checklist_text,
)


def fixture_state() -> dict:
    previous = {
        "name": EXPECTED_CURRENT,
        "date": "2026-12-15",
        "status": f"Published implementation {PREVIOUS_COMMIT}",
    }
    return {
        "completed_checkpoints": [copy.deepcopy(previous)],
        "active_goal_checkpoints": [copy.deepcopy(previous)],
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
        "continuation_cursor": {"next_device": "independent general queue"},
        "capability_audit_cursor": {"next_device": "independent capability queue"},
        "previous_checkpoint": {"name": "older checkpoint"},
        "previous_checkpoint_commit": PREVIOUS_COMMIT,
        "current_checkpoint": copy.deepcopy(previous),
        "latest_audit": copy.deepcopy(previous),
    }


class KillDryCheckpointTests(unittest.TestCase):
    def test_updates_ledger_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["current_checkpoint"]["name"], NAME)
        self.assertEqual(after["current_checkpoint"]["picker_index"], 72)
        self.assertEqual(after["previous_checkpoint"]["name"], EXPECTED_CURRENT)
        self.assertEqual(after["previous_checkpoint_commit"], PREVIOUS_COMMIT)
        self.assertEqual(after["next_research"], before["next_research"])
        self.assertEqual(after["continuation_cursor"], before["continuation_cursor"])
        self.assertEqual(
            after["capability_audit_cursor"], before["capability_audit_cursor"]
        )
        self.assertEqual(after["latest_audit"]["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(len(after["completed_checkpoints"]), 2)
        self.assertEqual(len(after["active_goal_checkpoints"]), 2)

    def test_recording_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(len(twice["completed_checkpoints"]), 2)
        self.assertEqual(len(twice["active_goal_checkpoints"]), 2)
        self.assertEqual(twice["previous_checkpoint_commit"], PREVIOUS_COMMIT)
        self.assertEqual(twice["latest_audit"], RECORD)

    def test_stale_checkpoint_queue_or_cursor_is_rejected(self) -> None:
        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "concurrent checkpoint"
        with self.assertRaises(ValueError):
            build_updated_state(stale)
        short_queue = fixture_state()
        short_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(short_queue)
        missing_cursor = fixture_state()
        del missing_cursor["capability_audit_cursor"]
        with self.assertRaises(ValueError):
            build_updated_state(missing_cursor)

    def test_checklist_update_and_publication_are_guarded_and_idempotent(self) -> None:
        original = f"{APPLY_PENDING}\n{PUBLISH_PENDING}\n"
        updated = update_checklist_text(original, "2026-12-16 00:30", "0:08")
        self.assertIn("(0:08) Applied the source-qualified Kill Dry record", updated)
        self.assertEqual(
            update_checklist_text(updated, "2026-12-16 00:30", "0:08"), updated
        )
        with self.assertRaises(ValueError):
            update_checklist_text("unrelated checklist\n", "2026-12-16 00:30", "0:08")
        commit = "a" * 40
        published = published_checklist_text(
            updated, commit, "2026-12-16 00:36", "0:06"
        )
        self.assertNotIn(PUBLISH_PENDING, published)
        self.assertIn(
            f"2026-12-16 00:36 (0:06) Published Kill Dry ledger commit {commit}",
            published,
        )
        self.assertEqual(
            published_checklist_text(
                published, commit, "2026-12-16 00:36", "0:06"
            ),
            published,
        )
        legacy = (
            f"- [x] Published Kill Dry ledger commit {commit} to verified "
            "origin/main; fresh fetch confirms zero ahead/behind."
        )
        self.assertIn(
            "2026-12-16 00:36 (0:06)",
            published_checklist_text(legacy, commit, "2026-12-16 00:36", "0:06"),
        )


if __name__ == "__main__":
    unittest.main()
