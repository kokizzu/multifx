#!/usr/bin/env python3
"""Tests for reconciling the current ToneGrid project status."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_status_refresh import (
    DATE,
    OPERATIONS_ROW,
    BRANCH_AUDIT_PARAGRAPH,
    BRANCH_SNAPSHOTS,
    CHECKLIST_AUDIT_ENTRY,
    CHECKLIST_BASS_FOLLOWUP,
    CHECKLIST_MBC_FOLLOWUP,
    CURRENT_UMBRELLA_LINE,
    MIDI_SCOPE,
    README_REPLACEMENTS,
    REMAINING,
    RECORD_NAME,
    ROADMAP_NAME,
    SOURCE_REVISION,
    SOURCE_TREE,
    STATUS,
    build_updated_readme,
    build_updated_checklist,
    build_updated_state,
    checkpoint_record,
)


CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)


def fixture_state() -> dict:
    old_status = "Earlier source inventory; onboarding and browser preset sharing remain open."
    roadmap = {
        "name": ROADMAP_NAME,
        "date": "2026-12-16",
        "status": old_status,
        "remaining": [
            "Implement first-run audio/setup onboarding.",
            "Implement user-controlled local preset share/export.",
        ],
        "status_history": ["legacy status-history entry"],
        "source_inventory": {
            "revision": SOURCE_REVISION,
            "tree": SOURCE_TREE,
            "sources": ["old pinned source"],
            "licensing_and_content_boundary": "Retain this exact qualification.",
        },
        "verification": {"old_source_check": "preserve me"},
        "qualification": "Retain old qualification.",
    }
    current = {"name": CURRENT_CHECKPOINT, "status": "unchanged"}
    return {
        "updated": "2026-12-16",
        "completed_checkpoints": [roadmap, {"name": "unrelated history", "status": "preserve"}],
        "current_checkpoint": copy.deepcopy(current),
        "latest_audit": copy.deepcopy(current),
        "continuation_cursor": {"next_feature": "preserve"},
        "capability_audit_cursor": {"next_feature": "preserve"},
        "next_research": [{"id": f"R{index:02d}"} for index in range(19)],
    }


class ToneGridStatusRefreshTests(unittest.TestCase):
    def test_readme_status_refresh_is_idempotent_and_inventories_repo_operations(self) -> None:
        readme = (
            f"Source pin {SOURCE_REVISION} / {SOURCE_TREE}\n"
            + "\n".join(old for old, _ in README_REPLACEMENTS)
            + "\n| ToneGrid area | Source behavior | Multifx status and remaining work |\n"
            + "\n| VST3 and TONE3000 | row |\n"
        )

        updated = build_updated_readme(readme)

        self.assertNotEqual(updated, readme)
        for old, new in README_REPLACEMENTS:
            self.assertNotIn(old, updated)
            self.assertIn(new, updated)
        self.assertIn(OPERATIONS_ROW, updated)
        self.assertIn("Program Change", updated)
        self.assertIn("value ≥64", updated)
        self.assertIn("It does not map continuous CC values", updated)
        self.assertIn(BRANCH_AUDIT_PARAGRAPH, updated)
        self.assertLess(updated.index(OPERATIONS_ROW), updated.index("| VST3 and TONE3000 |"))
        self.assertEqual(build_updated_readme(updated), updated)

    def test_status_records_branch_and_midi_scope_without_claiming_parity(self) -> None:
        self.assertIn("Program Change", STATUS)
        self.assertIn(">=64", STATUS)
        self.assertIn("unmerged/not shipped", STATUS)
        self.assertIn(BRANCH_SNAPSHOTS["feature/bassv1"]["revision"], BRANCH_AUDIT_PARAGRAPH)
        self.assertIn(BRANCH_SNAPSHOTS["feature/multiband_compressor"]["revision"], BRANCH_AUDIT_PARAGRAPH)
        self.assertIn(
            "Source/MidiController.h",
            "\n".join(checkpoint_record()["source_urls"]),
        )

    def test_checklist_consolidates_umbrella_and_records_branch_audit(self) -> None:
        source = (
            "- [ ] Implement every project-feasible capability in the pinned ToneGrid source crosswalk, with details.\n"
            "- [ ] Complete the pinned ToneGrid source-to-project audit and implement every project-feasible DSP, with details.\n"
            "- [ ] Complete remaining ToneGrid placement parity: native preset v7 and the supported browser importer persist per-NAM Tone Tilt.\n"
            "## ToneGrid browser NAM normalization and Amp EQ (2026-12-18)\n"
        )

        updated = build_updated_checklist(source)

        self.assertNotIn("Implement every project-feasible capability in the pinned ToneGrid source crosswalk", updated)
        self.assertNotIn("Complete the pinned ToneGrid source-to-project audit", updated)
        self.assertNotIn("Complete remaining ToneGrid placement parity", updated)
        self.assertIn(CURRENT_UMBRELLA_LINE, updated)
        self.assertIn(CHECKLIST_AUDIT_ENTRY, updated)
        self.assertIn(CHECKLIST_BASS_FOLLOWUP, updated)
        self.assertIn(CHECKLIST_MBC_FOLLOWUP, updated)
        self.assertEqual(build_updated_checklist(updated), updated)

    def test_reconciles_only_roadmap_and_preserves_source_and_independent_state(self) -> None:
        before = fixture_state()
        old_roadmap = copy.deepcopy(before["completed_checkpoints"][0])

        after = build_updated_state(before)

        refreshed = next(
            item for item in after["completed_checkpoints"] if item.get("name") == ROADMAP_NAME
        )
        self.assertEqual(refreshed["status"], STATUS)
        self.assertEqual(refreshed["status_checked_at"], DATE)
        self.assertEqual(refreshed["remaining"], REMAINING)
        self.assertEqual(len(refreshed["remaining"]), 16)
        self.assertIn("feature/bassv1", refreshed["remaining"][0])
        self.assertIn("feature/multiband_compressor", refreshed["remaining"][1])
        self.assertEqual(
            refreshed["status_history"],
            [
                "legacy status-history entry",
                {"date": "2026-12-16", "status": old_roadmap["status"]},
            ],
        )
        self.assertEqual(refreshed["source_inventory"]["sources"], old_roadmap["source_inventory"]["sources"])
        self.assertEqual(
            refreshed["source_inventory"]["licensing_and_content_boundary"],
            old_roadmap["source_inventory"]["licensing_and_content_boundary"],
        )
        self.assertEqual(refreshed["qualification"], old_roadmap["qualification"])
        self.assertEqual(refreshed["verification"]["old_source_check"], "preserve me")
        self.assertEqual(
            refreshed["source_inventory"]["repository_operations"]["status"].split(".")[0],
            "Build, installer, signing, security, and publication records are "
            "repository-maintenance practices rather than guitar-audio features",
        )
        self.assertEqual(refreshed["source_inventory"]["branch_snapshots"], BRANCH_SNAPSHOTS)
        self.assertEqual(refreshed["source_inventory"]["midi_controller_scope"], MIDI_SCOPE)
        self.assertIn("branch_and_midi_scope", refreshed["verification"])
        self.assertEqual(after["completed_checkpoints"][2:], before["completed_checkpoints"][1:])
        self.assertEqual(after["completed_checkpoints"][0], checkpoint_record())
        for key in (
            "current_checkpoint",
            "latest_audit",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after[key], before[key], key)
        self.assertEqual(after["updated"], DATE)

    def test_state_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)
        self.assertEqual(
            sum(item.get("name") == RECORD_NAME for item in once["completed_checkpoints"]),
            1,
        )

    def test_changed_pin_or_independent_queue_fails_closed(self) -> None:
        changed_pin = fixture_state()
        changed_pin["completed_checkpoints"][0]["source_inventory"]["revision"] = "other"
        with self.assertRaises(ValueError):
            build_updated_state(changed_pin)

        changed_queue = fixture_state()
        changed_queue["next_research"].pop()
        with self.assertRaises(ValueError):
            build_updated_state(changed_queue)

    def test_duplicate_roadmap_fails_closed(self) -> None:
        duplicate = fixture_state()
        duplicate["completed_checkpoints"].append(
            copy.deepcopy(duplicate["completed_checkpoints"][0])
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)


if __name__ == "__main__":
    unittest.main()
