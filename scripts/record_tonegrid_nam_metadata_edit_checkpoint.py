#!/usr/bin/env python3
"""Record the published exact-hash NAM sidecar metadata-edit API."""

from __future__ import annotations

import argparse
import copy
import json
import re

from record_tonegrid_nam_cli_provenance_checkpoint import (
    TONEGRID_MAIN,
    TONEGRID_TREE,
    git,
    require_published,
    validate_state,
    write_atomic,
)


DATE = "2026-12-21"
NAME = "ToneGrid source adoption — exact-hash NAM metadata editing API"


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    return {
        "name": NAME,
        "date": DATE,
        "category": "native NAM user-library metadata",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "verified_at": DATE,
        },
        "feature": (
            "Edit a user-owned label and declared origin/license/attribution for "
            "one existing native NAM library entry selected by its exact slot and "
            "whole-file SHA-256. Preserve the model bytes and embedded NAM "
            "calibration metadata."
        ),
        "project_controls": {
            "identity_and_fields": (
                "The API accepts only an existing slot and exact whole-file hash. "
                "It validates the bounded label and provenance fields. The text "
                "remains user-declared provenance, not independent license or "
                "attribution verification."
            ),
            "atomicity_and_threading": (
                "Resolve the stored model and sidecar before and after the "
                "cooperating-writer library lock, stage and parse the replacement "
                "sidecar, recheck the current metadata, then atomically replace "
                "only metadata.json. Sync and async APIs are control-thread work."
            ),
            "calibration_separation": (
                "Embedded input/output dBu remains in the NAM document; "
                "machine-local interface calibration stays in ProfileStore. The "
                "metadata edit cannot rewrite either source."
            ),
            "audio_boundary": (
                "This file operation adds 0% callback DSP, no audio buffer or "
                "effect stage, no endpoint or inter-effect conversion, and no "
                "switching latency."
            ),
        },
        "verification": {
            "native": (
                "make -s test-nam-model-library passes 1/1. The regression checks "
                "successful async edit and fresh-scan persistence, unchanged model "
                "bytes, and unchanged prior sidecar after wrong-slot, noninstalled "
                "or malformed hash, invalid label, oversized provenance, mismatched "
                "sidecar, stale model, and missing model rejection."
            ),
            "windows": (
                "make -s windows-build-nam-model-library-tests cross-builds the "
                "complete NAM library test executable with MinGW, including the "
                "metadata-edit regression. It is a compile/link check, not Windows "
                "filesystem runtime or physical endpoint testing."
            ),
            "switching_and_conversions": (
                "make -s test-realtime-graph-switcher "
                "test-wasapi-preset-graph-processor test-android-audio-boundary "
                "test-linux-jack-preset-graph and "
                "web-test-effect-switch-continuity-cached pass. The shared audio "
                "path stays Float32 between endpoint boundaries and switches "
                "without a silent gap."
            ),
            "documentation": (
                "make -s test-docs and git diff --check pass; the README and "
                "PROJECT_REQUIREMENTS.md distinguish sidecar user text from "
                "embedded NAM calibration and machine-local endpoint profiles."
            ),
        },
        "remaining": [
            "Expose metadata editing through the Windows/Linux host commands and a native graphical workflow; the current API is not user-facing.",
            "Keep browser and Android app-side NAM library/profile editing open until those host surfaces exist.",
            "Do not treat user-entered provenance as license verification; physical device, endpoint, and listening checks remain manual.",
        ],
        "official_sources": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/UserPedalLibrary.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/NamCalibrationMetadata.h",
        ],
        "qualification": (
            "The API is independently authored and does not copy ToneGrid code, "
            "captures, or assets or claim UI, licensing, DSP, or sound parity. "
            "ToneGrid application source is AGPL-3.0-only; third-party content "
            "has separate terms."
        ),
        "implementation_commit": commit,
        "status": (
            f"Published and verified on origin/main in {commit}. Native exact-hash "
            "library tests pass and the full test executable cross-builds with "
            "MinGW. User-facing host integration and manual platform checks remain "
            "open."
        ),
    }


def build_updated_state(source: dict[str, object], commit: str) -> dict[str, object]:
    validate_state(source)
    expected = checkpoint(commit)
    result = copy.deepcopy(source)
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
    from record_tonegrid_nam_cli_provenance_checkpoint import STATE_PATH

    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    commit = arguments.commit or git("rev-parse", "HEAD")
    updated = build_updated_state(state, commit)
    if arguments.stage == "plan":
        print(f"checkpoint={NAME}")
        print(f"implementation_commit={commit}")
        print(f"completed={len(updated['completed_checkpoints'])}")
        print(f"queued={len(updated['next_research'])}")
        print("both independent cursors and all other source records are preserved")
        return 0
    require_published(commit)
    if arguments.stage == "apply":
        write_atomic(updated)
        print(f"recorded={NAME}")
        print(f"implementation_commit={commit}")
        return 0
    if updated != state:
        raise ValueError(f"{NAME} is not present exactly once in both research lists")
    print(f"verified={NAME}")
    print(f"completed={len(state['completed_checkpoints'])}")
    print(f"queued={len(state['next_research'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
