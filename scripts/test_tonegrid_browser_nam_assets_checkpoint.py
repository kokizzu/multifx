"""Regression tests for the guarded browser NAM attachment research checkpoint."""

from __future__ import annotations

import copy
import unittest

import record_tonegrid_browser_preset_library_checkpoint as preset_library
from record_tonegrid_browser_nam_assets_checkpoint import (
    ASSET_GATE,
    CHECKPOINT_STATUS,
    DOCUMENTATION_APPENDIX,
    IMPLEMENTATION_COMMIT,
    LIVE_NAM_GATE,
    NAME,
    PROJECT_CONTROLS_APPENDIX,
    RECORD,
    build_updated_state,
    roadmap,
)


def fixture_state() -> dict:
    import test_tonegrid_browser_preset_library_checkpoint as preset_library_test

    state = preset_library_test.fixture_state()
    roadmap(state)["remaining"] = [
        "Persist browser NAM assets in validated presets and the local library, then "
        "support model replacement during playback only with a bounded off-callback "
        "prepare/retire policy and measured overlap CPU, memory, tail handling, and "
        "no-gap transitions. Current file load/replacement requires stopped playback "
        "and is not saved with presets. AudioWorklet scheduling and target-device "
        "deadline safety remain unproven.",
        "Complete the 13-slot preset graph and supported stage/parameter coverage.",
        "Add browser/native external NAM assets and controller assignments only after "
        "safe loading, strict persistence, review, and cross-platform library paths are "
        "implemented; keep canonical path confinement, exact-file hashes, and creator "
        "provenance.",
    ]
    return state


class ToneGridBrowserNamAssetsCheckpointTests(unittest.TestCase):
    def test_appends_checkpoint_and_preserves_independent_state(self) -> None:
        before = fixture_state()
        parent = preset_library.build_updated_state(before)
        after = build_updated_state(before)
        records = after["completed_checkpoints"]
        self.assertEqual(records[0], RECORD)
        self.assertEqual(records[1]["name"], preset_library.NAME)
        self.assertEqual(
            len(records), len(parent["completed_checkpoints"]) + 1,
        )
        tonegrid = roadmap(after)
        self.assertEqual(tonegrid["remaining"][0], LIVE_NAM_GATE)
        self.assertEqual(tonegrid["remaining"][2], ASSET_GATE)
        self.assertEqual(
            tonegrid["verification"]["browser_nam_local_assets"], CHECKPOINT_STATUS,
        )
        self.assertTrue(tonegrid["project_controls"].endswith(PROJECT_CONTROLS_APPENDIX))
        self.assertTrue(tonegrid["verification"]["documentation"].endswith(
            DOCUMENTATION_APPENDIX,
        ))
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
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
            self.assertEqual(after[key], parent[key], key)
        self.assertEqual(len(after["next_research"]), 19)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        twice = build_updated_state(once)
        self.assertEqual(twice, once)
        self.assertEqual(
            sum(item.get("name") == NAME for item in twice["completed_checkpoints"]),
            1,
        )

    def test_rejects_changed_roadmap_and_cursors(self) -> None:
        changed = preset_library.build_updated_state(fixture_state())
        roadmap(changed)["remaining"][0] = "a different active NAM gate"
        with self.assertRaises(ValueError):
            build_updated_state(changed)

        stale = fixture_state()
        stale["current_checkpoint"]["name"] = "changed elsewhere"
        with self.assertRaises(ValueError):
            build_updated_state(stale)

    def test_rejects_duplicate_and_conflicting_checkpoint_records(self) -> None:
        duplicate = preset_library.build_updated_state(fixture_state())
        duplicate["completed_checkpoints"].extend(
            [copy.deepcopy(RECORD), copy.deepcopy(RECORD)]
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

        conflicting = preset_library.build_updated_state(fixture_state())
        conflicting["completed_checkpoints"].append(
            {**copy.deepcopy(RECORD), "status": "different"}
        )
        with self.assertRaises(ValueError):
            build_updated_state(conflicting)


if __name__ == "__main__":
    unittest.main()
