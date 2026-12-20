#!/usr/bin/env python3
"""Record exact-hash NAM provenance backfill and refreshed Windows CLI evidence."""

from __future__ import annotations

import argparse
import copy
import json
import re

from record_tonegrid_nam_cli_provenance_checkpoint import (
    CURRENT_CHECKPOINT,
    PREVIOUS_CHECKPOINT_COMMIT,
    ROADMAP_NAME,
    TONEGRID_MAIN,
    TONEGRID_TREE,
    require_published,
    validate_state,
    write_atomic,
)


DATE = "2026-12-20"
NAME = "ToneGrid source adoption — exact-hash NAM provenance backfill"
WINDOWS_CLI_NAME = "ToneGrid-inspired Windows NAM library CLI"
WINDOWS_UNRUN_ITEM = "Execute the authored Windows CLI integration smoke on Windows or with Wine."


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    return {
        "name": NAME,
        "date": DATE,
        "category": "native NAM user-library provenance",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "verified_at": DATE,
        },
        "feature": (
            "When a user reimports the exact same NAM model into a native per-slot "
            "library, fill empty provenance sidecar fields without replacing any "
            "existing declaration, the display label, or model bytes."
        ),
        "project_controls": {
            "merge_policy": (
                "The existing slot and whole-file SHA-256 bundle is resolved first. "
                "Only empty origin/license/attribution strings accept new user "
                "declarations. Existing nonempty values and the original label are "
                "preserved, and invalid or changed bundles fail closed."
            ),
            "atomicity": (
                "The new sidecar is staged under the library's guarded .staging "
                "directory, parsed and validated, then the old sidecar is re-read "
                "to detect concurrent changes. A platform atomic file replacement "
                "publishes metadata.json; model.nam is never rewritten."
            ),
            "licensing": (
                "Provenance remains user-declared text and is not independent "
                "verification of a model's license or attribution. Device input "
                "calibration stays in separate machine-local profiles."
            ),
            "audio_boundary": (
                "Import, hashing, sidecar parsing, staging, and replacement run on "
                "the control path. The update adds 0% callback DSP, no audio buffer, "
                "no endpoint conversion, no effect stage, and no switching latency."
            ),
        },
        "verification": {
            "native_library": (
                "make -s test-nam-model-library passes. Coverage begins with a "
                "partially empty sidecar, proves same-hash backfill fills only the "
                "blank field, proves later imports cannot overwrite populated "
                "fields or the original label, and verifies a fresh scan sees the "
                "durable result."
            ),
            "linux": (
                "make -s test-linux-jack-nam-library passes 4/4. Its CLI fixture "
                "clears one old sidecar field, reimports the exact same bytes, "
                "verifies only that field changes in list output and sidecar, checks "
                "model bytes remain identical, and follows the updated provenance "
                "through saved-stage assignment."
            ),
            "windows": (
                "make -s test-windows-preset-host passes the MinGW build and Wine "
                "integration smoke. It exercises the Windows atomic sidecar replace "
                "through import/list/assignment/rollback and verifies old declarations, "
                "the label, and model bytes remain intact. This is not physical "
                "Windows endpoint playback."
            ),
            "docs_and_state": (
                "make -s test-docs verifies 326 source requirements / 354 rows; "
                "the guarded checkpoint tests and make -s research-verify pass."
            ),
        },
        "remaining": [
            "A native Windows/Linux graphical library requires the broader Qt desktop UI shell; this checkout currently has no desktop UI shell.",
            "Android still has no app-side saved-preset and NAM library surface.",
            "Linux JACK port names remain session routing labels, not durable hardware identities; keep automatic calibration neutral unless a stable identity is available.",
            "Physical Windows/Linux/Android audio, electrical calibration, target-device timing, and listening checks remain manual."
        ],
        "official_sources": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/UserPedalLibrary.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Content/Presets/PresetTransaction.h",
        ],
        "qualification": (
            "The behavior is independently authored. It does not copy ToneGrid "
            "application code, capture content, or assets and makes no ToneGrid "
            "source, license-verification, DSP, UI, or sound-parity claim. "
            "ToneGrid application source is AGPL-3.0-only."
        ),
        "implementation_commit": commit,
        "status": (
            f"Implementation commit {commit} is published and verified on origin/main. "
            "Native, Linux, and MinGW/Wine coverage pass; physical device and broader "
            "graphical-app integration remain open."
        ),
    }


def update_windows_cli_record(record: dict[str, object]) -> None:
    verification = record.get("verification")
    remaining = record.get("remaining")
    if not isinstance(verification, dict) or not isinstance(remaining, list):
        raise ValueError("the prior Windows NAM CLI checkpoint has an unexpected shape")
    verification["windows_cli_integration"] = (
        "Re-run on 2026-12-20: make -s test-windows-preset-host passes its MinGW "
        "build and isolated Wine CLI smoke, covering exact-hash import/list, "
        "saved-stage assignment, unchanged source preset, failed-path rollback, "
        "and same-hash provenance backfill. This is Windows-binary execution under "
        "Wine on Linux, not physical Windows audio."
    )
    remaining[:] = [item for item in remaining if item != WINDOWS_UNRUN_ITEM]
    record["status"] = (
        "Implementation commit 3c2e91d58e2dd6b71c52035ffba278a6e1bf6f83 remains "
        "published and verified. The previously unrun Windows CLI integration now "
        "passes under Wine; Android application-shell integration, physical Windows "
        "playback, and transition-overlap CPU remain open."
    )


def build_updated_state(source: dict[str, object], commit: str) -> dict[str, object]:
    validate_state(source)
    expected = checkpoint(commit)
    result = copy.deepcopy(source)
    windows_records = 0
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        matches = [item for item in result[key] if item.get("name") == WINDOWS_CLI_NAME]
        if len(matches) > 1:
            raise ValueError(f"expected at most one prior Windows NAM CLI record in {key}")
        for record in matches:
            update_windows_cli_record(record)
            windows_records += 1
    if windows_records == 0:
        raise ValueError("expected a prior Windows NAM CLI record in the research ledger")

    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = result[key]
        matches = [item for item in records if item.get("name") == NAME]
        if len(matches) > 1 or (matches and matches[0] != expected):
            raise ValueError(f"an inconsistent {NAME} record already exists in {key}")
        if not matches:
            records.insert(0, copy.deepcopy(expected))
    result["updated"] = DATE
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("plan", "apply", "verify"))
    parser.add_argument("commit", nargs="?")
    arguments = parser.parse_args()

    from record_tonegrid_nam_cli_provenance_checkpoint import STATE_PATH, git

    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    commit = arguments.commit or git("rev-parse", "HEAD")
    expected = build_updated_state(state, commit)
    if arguments.stage == "plan":
        print(f"checkpoint={NAME}")
        print(f"implementation_commit={commit}")
        print(f"completed={len(expected['completed_checkpoints'])}")
        print(f"queued={len(expected['next_research'])}")
        print("prior Windows CLI evidence will be corrected; independent cursors are preserved")
        return 0
    require_published(commit)
    if arguments.stage == "apply":
        write_atomic(expected)
        print(f"recorded={NAME}")
        print(f"implementation_commit={commit}")
        return 0
    if expected != state:
        raise ValueError(f"{NAME} and refreshed Windows CLI evidence are not recorded exactly")
    print(f"verified={NAME}")
    print(f"completed={len(state['completed_checkpoints'])}")
    print(f"queued={len(state['next_research'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
