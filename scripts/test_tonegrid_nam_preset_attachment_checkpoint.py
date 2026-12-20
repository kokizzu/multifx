#!/usr/bin/env python3
"""Guard tests for the native NAM library preset-attachment ledger."""

from __future__ import annotations

import copy
import unittest

from record_tonegrid_nam_preset_attachment_checkpoint import (
    IMPLEMENTATION_COMMIT,
    LIBRARY_NEXT_STEP,
    LIBRARY_STATUS,
    LIBRARY_VERIFICATION,
    NAME,
    PREVIOUS_CHECKPOINT_COMMIT,
    PREVIOUS_LIBRARY_STATUS,
    RECORD,
    ROADMAP_NAME,
    TONEGRID_BASS,
    TONEGRID_MAIN,
    TONEGRID_MBC_PROPOSAL,
    TONEGRID_TREE,
    build_updated_state,
)


def fixture_state() -> dict[str, object]:
    checkpoint = {"name": "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"}
    roadmap = {
        "name": ROADMAP_NAME,
        "source_inventory": {
            "revision": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "branch_snapshots": {
                "main": {"revision": TONEGRID_MAIN},
                "feature/bassv1": {"revision": TONEGRID_BASS},
                "feature/multiband_compressor": {
                    "revision": TONEGRID_MBC_PROPOSAL
                },
            },
            "user_pedal_library": {
                "source_blob_sha": "9a8311fecacd08078c80b7ac994e9b47a0fed3b1",
                "multifx_status": PREVIOUS_LIBRARY_STATUS,
                "next_step": "previous next step",
            },
        },
        "verification": {
            "user_pedal_library": (
                "Implementation commit 70e9c18950308ab7b3e839955527724ec223f623 is "
                "published and verified on upstream main. The native library provides "
                "nine per-slot collections with exact whole-file SHA-256 identities, "
                "a 32 MiB per-model limit, and 128-entry/512 MiB total bounds. Import, "
                "refresh, and slot/hash resolution validate explicit 48 kHz models "
                "against the supported mono NAM Core A2 runtime off callback. Bounded "
                "sidecars retain label and provenance; malformed, linked, missing, or "
                "changed models fail closed. Imports serialize cooperating cross-process "
                "API writers with an exclusive per-library lock; contention, unsafe lock "
                "paths, and unknown slot entries fail closed. Concurrent direct filesystem "
                "mutation is outside that lock and can still race path-based reads. Model "
                "bundles publish as a single hash-directory no-replace operation, and "
                "imports never overwrite existing content. Native library, inspector, "
                "runtime, preset-document, and graph tests pass, as does the MinGW Windows "
                "build. This adds 0% audio-callback DSP or conversion. The API does not yet "
                "provide pack import, board/preset assignment UI, interface-calibration "
                "sidecars, live replacement, or cross-host library UI."
            )
        },
    }
    return {
        "updated": "2026-12-19",
        "previous_checkpoint_commit": PREVIOUS_CHECKPOINT_COMMIT,
        "current_checkpoint": copy.deepcopy(checkpoint),
        "latest_audit": copy.deepcopy(checkpoint),
        "completed_checkpoints": [copy.deepcopy(roadmap), copy.deepcopy(checkpoint)],
        "active_goal_checkpoints": [copy.deepcopy(checkpoint)],
        "continuation_cursor": {"keep": "XR1"},
        "capability_audit_cursor": {"keep": "Fractal"},
        "next_research": [{"id": index} for index in range(19)],
    }


class NamPresetAttachmentCheckpointTests(unittest.TestCase):
    def test_records_attachment_and_updates_only_library_source_status(self) -> None:
        before = fixture_state()
        after = build_updated_state(before)
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            self.assertEqual(after[key][0], RECORD)
            self.assertEqual(sum(item.get("name") == NAME for item in after[key]), 1)
        roadmap = next(
            item for item in after["completed_checkpoints"]
            if item.get("name") == ROADMAP_NAME
        )
        library = roadmap["source_inventory"]["user_pedal_library"]
        self.assertEqual(library["multifx_status"], LIBRARY_STATUS)
        self.assertEqual(library["next_step"], LIBRARY_NEXT_STEP)
        self.assertEqual(roadmap["verification"]["user_pedal_library"], LIBRARY_VERIFICATION)
        for key in (
            "previous_checkpoint_commit",
            "current_checkpoint",
            "latest_audit",
            "continuation_cursor",
            "capability_audit_cursor",
            "next_research",
        ):
            self.assertEqual(after[key], before[key], key)

    def test_update_is_idempotent(self) -> None:
        once = build_updated_state(fixture_state())
        self.assertEqual(build_updated_state(once), once)

    def test_changed_pin_queue_and_status_fail_closed(self) -> None:
        for key, value in (
            ("previous_checkpoint_commit", "unexpected"),
            ("next_research", [{"id": 1}]),
        ):
            changed = fixture_state()
            changed[key] = value
            with self.assertRaises(ValueError):
                build_updated_state(changed)

        changed_source = fixture_state()
        changed_source["completed_checkpoints"][0]["source_inventory"]["revision"] = "other"
        with self.assertRaises(ValueError):
            build_updated_state(changed_source)

        changed_status = fixture_state()
        changed_status["completed_checkpoints"][0]["source_inventory"][
            "user_pedal_library"
        ]["source_blob_sha"] = "changed"
        with self.assertRaises(ValueError):
            build_updated_state(changed_status)

        duplicate = fixture_state()
        duplicate["completed_checkpoints"].extend(
            [copy.deepcopy(RECORD), copy.deepcopy(RECORD)]
        )
        with self.assertRaises(ValueError):
            build_updated_state(duplicate)

    def test_record_keeps_exact_source_and_published_commit(self) -> None:
        self.assertEqual(RECORD["implementation_commit"], IMPLEMENTATION_COMMIT)
        self.assertEqual(RECORD["source_revision"]["commit"], TONEGRID_MAIN)
        self.assertEqual(RECORD["source_revision"]["tree"], TONEGRID_TREE)
        self.assertIn("69,145 B", RECORD["verification"]["known_graph_memory"])
        self.assertIn("0% incremental audio-callback DSP", RECORD["verification"]["audio_boundary"])
        self.assertIn("AGPL-3.0-only", RECORD["qualification"])
        self.assertIn("No ToneGrid code or content assets were copied", RECORD["qualification"])


if __name__ == "__main__":
    unittest.main()
