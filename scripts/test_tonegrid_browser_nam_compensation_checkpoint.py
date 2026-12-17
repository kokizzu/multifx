"""Regression tests for browser NAM compensation research-ledger entries."""

from __future__ import annotations

import copy
import json
import unittest

import record_tonegrid_browser_nam_compensation_checkpoint as checkpoint


def fixture_state() -> dict:
    """Build the pre-checkpoint view from the current pinned project ledger."""
    state = json.loads(checkpoint.STATE_PATH.read_text(encoding="utf-8"))
    state["completed_checkpoints"] = [
        item for item in state["completed_checkpoints"]
        if item.get("name") not in {
            checkpoint.COMPENSATION_NAME,
            checkpoint.LIBRARY_NAME,
        }
    ]
    roadmap = checkpoint.roadmap(state)
    for key, appendix in (
        ("project_controls", checkpoint.ROADMAP_CONTROLS_APPENDIX),
        ("status", checkpoint.ROADMAP_STATUS_APPENDIX),
    ):
        if roadmap[key].endswith(appendix):
            roadmap[key] = roadmap[key][:-len(appendix)]
    verification = roadmap["verification"]
    verification.pop("browser_nam_input_compensation", None)
    verification.pop("browser_nam_compensation_library", None)
    documentation = verification["documentation"]
    if documentation.endswith(checkpoint.ROADMAP_DOCUMENTATION_APPENDIX):
        verification["documentation"] = documentation[
            :-len(checkpoint.ROADMAP_DOCUMENTATION_APPENDIX)
        ]
    previous_status = roadmap["status"]
    if previous_status.endswith(checkpoint.ROADMAP_STATUS_APPENDIX):
        previous_status = previous_status[:-len(checkpoint.ROADMAP_STATUS_APPENDIX)].rstrip()
        previous_status_history = next(
            (
                value for value in roadmap["status_history"]
                if isinstance(value, dict) and value.get("status") == previous_status
            ),
            None,
        )
        if previous_status_history is not None:
            roadmap["status_checked_at"] = previous_status_history.get(
                "date", roadmap.get("status_checked_at", "unknown")
            )
        roadmap["status_history"] = [
            value for value in roadmap["status_history"]
            if not (
                isinstance(value, dict)
                and value.get("status") == previous_status
            )
        ]
        roadmap["status"] = previous_status
    history_note_prefix = (
        f"Refreshed {checkpoint.DATE} after published browser NAM compensation commits "
    )
    roadmap["status_history"] = [
        value for value in roadmap["status_history"]
        if not (
            isinstance(value, dict)
            and isinstance(value.get("status"), str)
            and value["status"].startswith(history_note_prefix)
        )
    ]
    return state


class ToneGridBrowserNamCompensationCheckpointTests(unittest.TestCase):
    def test_appends_two_records_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = checkpoint.build_updated_state(before)
        self.assertEqual(
            after["completed_checkpoints"][:2],
            [checkpoint.LIBRARY_RECORD, checkpoint.COMPENSATION_RECORD],
        )
        original_records = [
            item for item in before["completed_checkpoints"]
            if item.get("name") != checkpoint.ROADMAP_NAME
        ]
        updated_records = [
            item for item in after["completed_checkpoints"][2:]
            if item.get("name") != checkpoint.ROADMAP_NAME
        ]
        self.assertEqual(updated_records, original_records)
        roadmap = checkpoint.roadmap(after)
        self.assertTrue(
            roadmap["project_controls"].endswith(checkpoint.ROADMAP_CONTROLS_APPENDIX)
        )
        self.assertTrue(roadmap["status"].endswith(checkpoint.ROADMAP_STATUS_APPENDIX))
        self.assertEqual(
            roadmap["verification"]["browser_nam_input_compensation"],
            checkpoint.COMPENSATION_STATUS,
        )
        self.assertEqual(
            roadmap["verification"]["browser_nam_compensation_library"],
            checkpoint.LIBRARY_STATUS,
        )
        self.assertEqual(
            roadmap["status_checked_at"], checkpoint.DATE
        )
        self.assertEqual(
            roadmap["status_history"][:len(checkpoint.roadmap(before)["status_history"])],
            checkpoint.roadmap(before)["status_history"],
        )
        for key in (
            "active_goal_checkpoints",
            "current_checkpoint",
            "latest_audit",
            "previous_checkpoint",
            "previous_checkpoint_commit",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(len(after["next_research"]), 19)

    def test_update_is_idempotent(self) -> None:
        once = checkpoint.build_updated_state(fixture_state())
        twice = checkpoint.build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == checkpoint.COMPENSATION_NAME
                for item in twice["completed_checkpoints"]),
            1,
        )
        self.assertEqual(
            sum(item.get("name") == checkpoint.LIBRARY_NAME
                for item in twice["completed_checkpoints"]),
            1,
        )

    def test_rejects_changed_source_pin_or_queue(self) -> None:
        changed_source = fixture_state()
        roadmap = checkpoint.roadmap(changed_source)
        roadmap["source_inventory"]["tree"] = "changed"
        with self.assertRaises(ValueError):
            checkpoint.build_updated_state(changed_source)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            checkpoint.build_updated_state(changed_queue)

    def test_rejects_duplicate_or_conflicting_records(self) -> None:
        duplicate = checkpoint.build_updated_state(fixture_state())
        duplicate["completed_checkpoints"].append(
            copy.deepcopy(checkpoint.COMPENSATION_RECORD)
        )
        with self.assertRaises(ValueError):
            checkpoint.build_updated_state(duplicate)

        conflicting = checkpoint.build_updated_state(fixture_state())
        conflicting["completed_checkpoints"][0]["status"] = "different"
        with self.assertRaises(ValueError):
            checkpoint.build_updated_state(conflicting)


if __name__ == "__main__":
    unittest.main()
