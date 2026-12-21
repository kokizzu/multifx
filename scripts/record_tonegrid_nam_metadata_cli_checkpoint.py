#!/usr/bin/env python3
"""Record published Windows/Linux offline NAM metadata-edit commands."""

from __future__ import annotations

import argparse
import copy
import json
import re

from record_tonegrid_nam_cli_provenance_checkpoint import (
    STATE_PATH,
    TONEGRID_MAIN,
    TONEGRID_TREE,
    require_published,
    validate_state,
    write_atomic,
)


DATE = "2026-12-21"
NAME = "ToneGrid source adoption — Windows/Linux native NAM metadata CLI"
COMMIT = "8eded1e930fabcc70aa4d323cf546d9bc34ef4f5"


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    return {
        "name": NAME,
        "date": DATE,
        "category": "native Windows/Linux NAM sidecar metadata editing",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "verified_at": DATE,
        },
        "feature": (
            "Expose offline label and declared-provenance edits for one native "
            "NAM library model selected by exact slot and whole-file SHA-256."
        ),
        "project_controls": {
            "linux_command": (
                "Linux accepts --nam-model-library-user DIR with "
                "--nam-edit-metadata SLOT SHA256 LABEL ORIGIN LICENSE ATTRIBUTION. "
                "Empty provenance arguments clear the corresponding sidecar field."
            ),
            "windows_command": (
                "Windows accepts --nam-library-user DIR with "
                "--update-nam-model-metadata SLOT SHA256 LABEL and the separate "
                "--nam-origin, --nam-license, and --nam-attribution options. "
                "Empty values clear the corresponding sidecar field."
            ),
            "identity_and_atomicity": (
                "Both commands require slot 1–9 and the exact lowercase whole-file "
                "SHA-256. The library API rechecks the selected model and sidecar, "
                "validates a staged replacement, and atomically updates only the "
                "user-owned metadata.json. Invalid or stale identities leave the "
                "previous sidecar and model bytes unchanged."
            ),
            "calibration_and_provenance": (
                "Only the user label and declared origin/license/attribution can "
                "change. Embedded NAM input/output dBu values are untouched and "
                "remain distinct from machine-local interface calibration. User "
                "declarations are not independently verified license claims."
            ),
            "audio_boundary": (
                "These standalone control-path commands run before host playback "
                "or stream setup. They add 0% callback DSP, no audio buffer or "
                "effect stage, no endpoint/inter-effect conversion, and no "
                "switching latency."
            ),
        },
        "verification": {
            "linux": (
                "make -s test-linux-jack-nam-library passes 4/4 CTest cases. "
                "The temporary-library flow verifies successful label/provenance "
                "edits, empty-field clearing, fresh listing, unchanged model bytes "
                "and embedded dBu values, invalid slots/hashes, nonmatching exact "
                "hashes, missing arguments/library roots, and playback-option "
                "rejection. Exact-hash Save As carries current user provenance."
            ),
            "windows": (
                "make -s test-windows-nam-library-host passes the MinGW build and "
                "isolated Wine CLI smoke. It covers the exact slot/hash, missing "
                "fields/library, stale identity, mixed playback rejection, sidecar "
                "persistence, unchanged model bytes/hash and embedded dBu, and "
                "current provenance on saved-stage assignment. Wine is not native "
                "Windows endpoint or physical-device testing."
            ),
            "repository": (
                "git diff --check passes; implementation commit is published and "
                "verified on origin/main at zero ahead/behind."
            ),
            "resource_boundary": (
                "Metadata commands add 0% audio-callback DSP, no callback memory, "
                "endpoint conversion, or audio latency. Control-path CPU and RSS "
                "were not measured."
            ),
        },
        "remaining": [
            "Add graphical Windows/Linux per-slot and pack selection and metadata editing; the current native interfaces are offline command-line tools.",
            "Integrate model library and metadata/profile editing into an Android application shell when one exists; no Android saved-preset app shell is present.",
            "Keep interface calibration in separate durable machine-local profiles and do not interpret user declarations as license verification.",
            "Physical Windows/Linux endpoint, Android-device, firmware, and listening checks remain manual.",
        ],
        "official_sources": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/UserPedalLibrary.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/NamCalibrationMetadata.h",
        ],
        "qualification": (
            "This is an independently authored control-path interface to the "
            "native NAM metadata API. It does not copy ToneGrid code or capture "
            "assets or claim UI, license-verification, DSP, or sound parity. "
            "ToneGrid application source is AGPL-3.0-only; third-party content "
            "has separate terms."
        ),
        "implementation_commit": commit,
        "status": (
            f"Published and verified on origin/main in {commit}. Linux NAM library "
            "tests pass 4/4 and Windows MinGW/Wine host smoke passes. Both commands "
            "edit only exact-hash user sidecars outside the callback; graphical, "
            "Android, profile, and physical checks remain open."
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
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    commit = arguments.commit or COMMIT
    updated = build_updated_state(state, commit)
    if arguments.stage == "plan":
        print(f"checkpoint={NAME}")
        print(f"implementation_commit={commit}")
        print(f"completed={len(updated['completed_checkpoints'])}")
        print(f"queued={len(updated['next_research'])}")
        print("both independent source cursors and all existing records are preserved")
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
