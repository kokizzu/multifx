"""Regression tests for the guarded ToneGrid TRI-DRIVE bounds ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_tridrive_bounds_checkpoint import (
    AUDIT_NAME,
    CONTROL_SUMMARY,
    NAME,
    NEXT_REMAINING,
    OLD_REMAINING,
    RECORD,
    ROADMAP_NAME,
    SAFE_PROJECT_CONTROLS,
    SOURCE_BRANCH,
    SOURCE_MAIN,
    STATUS,
    PRECOMMIT_TEST_STATUS,
    build_updated_state,
)


def fixture_state() -> dict:
    audit = {
        "name": AUDIT_NAME,
        "tridrive": {"controls": "stale range note"},
        "bass_rack": {"range_qualification": "stale qualification"},
        "remaining": [OLD_REMAINING, "A different open feature."],
        "status": "Previous exact source audit.",
    }
    roadmap = {"name": ROADMAP_NAME, "verification": {}, "remaining": ["other adoption work"]}
    current = {"name": "independent current task", "date": "2026-12-19"}
    return {
        "updated": "2026-12-19",
        "completed_checkpoints": [copy.deepcopy(audit), copy.deepcopy(roadmap), copy.deepcopy(current)],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"task": "unrelated cursor"},
        "capability_audit_cursor": {"task": "other independent cursor"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridTriDriveBoundsCheckpointTests(unittest.TestCase):
    def test_updates_only_source_audit_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        records = after["completed_checkpoints"]
        self.assertEqual(records[0], RECORD)
        self.assertEqual(sum(item.get("name") == NAME for item in records), 1)
        audit = next(item for item in records if item.get("name") == AUDIT_NAME)
        self.assertEqual(audit["tridrive"]["controls"], CONTROL_SUMMARY)
        self.assertEqual(audit["remaining"], [NEXT_REMAINING, "A different open feature."])
        roadmap = next(item for item in records if item.get("name") == ROADMAP_NAME)
        self.assertEqual(roadmap["verification"]["tridrive_parameter_bounds"], STATUS)
        for key in ("current_checkpoint", "latest_audit", "continuation_cursor", "capability_audit_cursor", "next_research"):
            self.assertEqual(after[key], before[key], key)

    def test_is_idempotent_and_pins_the_unmerged_source(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(RECORD["source_revision"]["main"], SOURCE_MAIN)
        self.assertEqual(RECORD["source_revision"]["feature_bassv1"], SOURCE_BRANCH)
        self.assertIn("is not ToneGrid main", RECORD["qualification"])
        self.assertIn("visible UI bounds", SAFE_PROJECT_CONTROLS)

    def test_rejects_stale_source_audit_or_duplicate_records(self) -> None:
        stale = fixture_state()
        stale["completed_checkpoints"][0]["name"] = "different audit"
        with self.assertRaises(ValueError):
            build_updated_state(stale)
        duplicate = fixture_state()
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

    def test_replaces_only_its_precommit_test_plan_with_passed_results(self) -> None:
        state = fixture_state()
        previous = copy.deepcopy(RECORD)
        previous["verification"]["project_tests"] = PRECOMMIT_TEST_STATUS
        state["completed_checkpoints"].insert(0, previous)
        updated = build_updated_state(state)
        record = next(item for item in updated["completed_checkpoints"] if item.get("name") == NAME)
        self.assertEqual(record, RECORD)
        self.assertIn("Passed:", record["verification"]["project_tests"])


if __name__ == "__main__":
    unittest.main()
