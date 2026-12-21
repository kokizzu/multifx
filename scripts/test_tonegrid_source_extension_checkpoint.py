"""Regression tests for the pinned ToneGrid source extension ledger update."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_source_extension_checkpoint import (
    AUDIT_REMAINING,
    CURRENT_EXPAND_LOCALIZATION_TASK,
    CURRENT_PROCESSOR_LOCALIZATION_STATUS,
    EXPAND_LOCALIZATION_TASK,
    NAME,
    PREVIOUS_EXPAND_LOCALIZATION_TASK,
    PREVIOUS_PROCESSOR_LOCALIZATION_STATUS,
    PROCESSOR_LOCALIZATION_NAME,
    RECORD,
    REMAINING,
    SKIN_INSERT_CHECKPOINT_NAME,
    SKIN_INSERT_IMPLEMENTATION_COMMIT,
    SOURCE_FILES,
    build_updated_state,
)


def fixture_state() -> dict:
    return {
        "updated": "2026-12-21",
        "completed_checkpoints": [
            {
                "name": "ToneGrid full-source feature adoption roadmap",
                "source_inventory": {
                    "revision": "d1c6c58d9d4c36f3e6686228d0570c43df66004e",
                    "tree": "805ded65b61b76758a352598e5baf7a9a2d0cf5f",
                    "verified_at": "2026-12-21",
                },
                "remaining": ["Keep the previous unrelated roadmap item."],
                "status": "Existing roadmap status.",
            }
        ],
        "active_goal_checkpoints": [
            {
                "name": PROCESSOR_LOCALIZATION_NAME,
                "status": PREVIOUS_PROCESSOR_LOCALIZATION_STATUS,
                "remaining": [PREVIOUS_EXPAND_LOCALIZATION_TASK],
            }
        ],
        "current_checkpoint": {"name": "flagship"},
        "latest_audit": {"name": "flagship", "result": "kept"},
        "continuation_cursor": {"next_device": "HeadRush Prime"},
        "capability_audit_cursor": {"next_device": "Fractal FM9 Mark II Turbo"},
        "next_research": [{"id": f"model-{index}"} for index in range(19)],
    }


class ToneGridSourceExtensionCheckpointTests(unittest.TestCase):
    def test_adds_exact_sources_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        self.assertEqual(after["updated"], "2026-12-22")
        self.assertEqual(after["completed_checkpoints"][0], RECORD)
        roadmap = after["completed_checkpoints"][1]
        expected_extensions = copy.deepcopy(SOURCE_FILES)
        expected_extensions["localization"]["project_status"] = (
            CURRENT_PROCESSOR_LOCALIZATION_STATUS
        )
        self.assertEqual(roadmap["source_inventory"]["source_extensions"], expected_extensions)
        self.assertEqual(roadmap["source_inventory"]["verified_at"], "2026-12-22")
        self.assertEqual(roadmap["remaining"][-len(REMAINING):], REMAINING)
        self.assertEqual(roadmap["remaining"][0], "Keep the previous unrelated roadmap item.")
        active = after["active_goal_checkpoints"][0]
        self.assertEqual(active["status"], CURRENT_PROCESSOR_LOCALIZATION_STATUS)
        self.assertEqual(active["remaining"], [CURRENT_EXPAND_LOCALIZATION_TASK])
        for key in (
            "current_checkpoint", "latest_audit", "continuation_cursor",
            "capability_audit_cursor", "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(sum(item.get("name") == NAME for item in once["completed_checkpoints"]), 1)

    def test_rejects_duplicate_or_modified_record(self) -> None:
        duplicate = build_updated_state(fixture_state())
        duplicate["completed_checkpoints"].append(copy.deepcopy(RECORD))
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)
        modified = build_updated_state(fixture_state())
        modified["completed_checkpoints"][0]["status"] = "altered"
        with self.assertRaises(ValueError):
            build_updated_state(modified)

    def test_rejects_source_or_independent_cursor_drift(self) -> None:
        changed_source = fixture_state()
        changed_source["completed_checkpoints"][0]["source_inventory"]["revision"] = "other"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source)
        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

    def test_preserves_newer_per_feature_statuses_in_the_live_inventory(self) -> None:
        state = fixture_state()
        inventory = state["completed_checkpoints"][0]["source_inventory"]
        inventory["source_extensions"] = copy.deepcopy(SOURCE_FILES)
        inventory["source_extensions"]["mp3_export"]["project_status"] = (
            "MP3 route is published."
        )
        inventory["source_extensions"]["video_reference"]["project_status"] = (
            "YouTube embedding is deferred."
        )

        updated = build_updated_state(state)

        current = updated["completed_checkpoints"][1]["source_inventory"][
            "source_extensions"
        ]
        self.assertEqual(current["mp3_export"]["project_status"], "MP3 route is published.")
        self.assertEqual(
            current["video_reference"]["project_status"], "YouTube embedding is deferred."
        )
        self.assertEqual(
            current["localization"]["project_status"],
            CURRENT_PROCESSOR_LOCALIZATION_STATUS,
        )
        self.assertEqual(REMAINING, [*AUDIT_REMAINING[3:], EXPAND_LOCALIZATION_TASK])
        self.assertEqual(
            updated["completed_checkpoints"][1]["remaining"],
            ["Keep the previous unrelated roadmap item.", *REMAINING],
        )

    def test_does_not_reopen_skin_or_insert_after_later_checkpoint(self) -> None:
        state = fixture_state()
        state["completed_checkpoints"].append({
            "name": SKIN_INSERT_CHECKPOINT_NAME,
            "implementation_commit": SKIN_INSERT_IMPLEMENTATION_COMMIT,
        })

        updated = build_updated_state(state)

        roadmap = next(
            item for item in updated["completed_checkpoints"]
            if item.get("name") == "ToneGrid full-source feature adoption roadmap"
        )
        self.assertEqual(
            roadmap["remaining"],
            ["Keep the previous unrelated roadmap item.", EXPAND_LOCALIZATION_TASK],
        )

    def test_replaces_stale_localization_gap_without_touching_other_tasks(self) -> None:
        state = fixture_state()
        roadmap = state["completed_checkpoints"][0]
        roadmap["source_inventory"]["source_extensions"] = copy.deepcopy(SOURCE_FILES)
        roadmap["source_inventory"]["source_extensions"]["localization"]["project_status"] = (
            "The browser localization status is stale."
        )
        roadmap["remaining"].append(PREVIOUS_EXPAND_LOCALIZATION_TASK)

        updated = build_updated_state(state)

        updated_roadmap = updated["completed_checkpoints"][1]
        self.assertEqual(
            updated_roadmap["source_inventory"]["source_extensions"]["localization"]["project_status"],
            CURRENT_PROCESSOR_LOCALIZATION_STATUS,
        )
        self.assertNotIn(PREVIOUS_EXPAND_LOCALIZATION_TASK, updated_roadmap["remaining"])
        self.assertEqual(updated_roadmap["remaining"].count(CURRENT_EXPAND_LOCALIZATION_TASK), 1)
        self.assertEqual(updated_roadmap["remaining"][0], "Keep the previous unrelated roadmap item.")

    def test_rejects_unknown_later_skin_insert_checkpoint(self) -> None:
        state = fixture_state()
        state["completed_checkpoints"].append({
            "name": SKIN_INSERT_CHECKPOINT_NAME,
            "implementation_commit": "unknown",
        })
        with self.assertRaises(ValueError):
            build_updated_state(state)


if __name__ == "__main__":
    unittest.main()
