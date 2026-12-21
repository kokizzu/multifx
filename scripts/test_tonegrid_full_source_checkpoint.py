"""Regression tests for the append-only ToneGrid full-source checkpoint."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_full_source_checkpoint import (
    IMPLEMENTATION_COMMIT,
    NAME,
    RECORD,
    STATE_UPDATED,
    build_updated_state,
)


def fixture_state() -> dict:
    return {
        "updated": "2026-12-19",
        "completed_checkpoints": [{"name": "prior", "date": "2026-12-19"}],
        "current_checkpoint": {"name": "flagship"},
        "latest_audit": {"name": "flagship", "result": "kept"},
        "continuation_cursor": {"next_device": "Helix Stadium XL"},
        "capability_audit_cursor": {"next_device": "Fractal FM9 Mark II Turbo"},
        "next_research": [{"id": f"model-{index}"} for index in range(19)],
    }


class ToneGridFullSourceCheckpointTests(unittest.TestCase):
    def test_appends_one_record_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["updated"], STATE_UPDATED)
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        self.assertEqual(len(after["completed_checkpoints"]), 2)
        self.assertEqual(
            after["completed_checkpoints"][0]["implementation_commit"],
            IMPLEMENTATION_COMMIT,
        )
        for key in (
            "current_checkpoint",
            "latest_audit",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(after["next_research"]), 19)
        self.assertEqual(before["completed_checkpoints"][0]["name"], "prior")

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in once["completed_checkpoints"]), 1
        )

    def test_preserves_a_newer_research_state_date(self) -> None:
        current = fixture_state()
        current["updated"] = "2026-12-22"
        added = build_updated_state(current)
        self.assertEqual(added["updated"], "2026-12-22")
        self.assertEqual(build_updated_state(added), added)

    def test_rejects_duplicate_or_conflicting_record(self) -> None:
        duplicate = build_updated_state(fixture_state())
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        conflicting = build_updated_state(fixture_state())
        conflicting["completed_checkpoints"][0]["status"] = "changed"
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)

    def test_rejects_invalid_history_shape(self) -> None:
        invalid = fixture_state()
        invalid["completed_checkpoints"] = "not a list"
        with self.assertRaises(ValueError):
            build_updated_state(invalid)


if __name__ == "__main__":
    unittest.main()
