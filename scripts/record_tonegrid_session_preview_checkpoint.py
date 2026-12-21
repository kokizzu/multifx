#!/usr/bin/env python3
"""Record the published browser rendered-session-WAV preview checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import re
import subprocess

from record_tonegrid_nam_cli_provenance_checkpoint import (
    STATE_PATH,
    TONEGRID_MAIN,
    TONEGRID_TREE,
    require_published,
    validate_state,
    write_atomic,
)


DATE = "2026-12-21"
NAME = "ToneGrid source adoption — browser rendered-session preview"
COMMIT = "11733d657b39a8d73cc5461dd5c5d90f5513c9e0"


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    if commit != COMMIT:
        raise ValueError("implementation commit does not match the reviewed session preview")
    return {
        "name": NAME,
        "date": DATE,
        "category": "browser RECORD session preview",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "verified_at": DATE,
        },
        "source_identity_review": {
            "supplied_repository": "gbenselum/tonegrid-source",
            "main_commit": TONEGRID_MAIN,
            "readme_source_home_claim": "tonegrid/tonegrid-source",
            "claimed_source_home_api_result": "404 on 2026-12-21",
            "qualification": (
                "The relationship is unverified. This records a provenance and "
                "authorization distinction, not evidence of misconduct."
            ),
        },
        "feature": (
            "Preview the already-rendered processed session WAV in the standalone "
            "browser editor without reopening live input or rebuilding the graph."
        ),
        "project_controls": {
            "preview_and_download": (
                "The player and download link share one local object URL for the "
                "same bounded offline-render Blob. An invalid replacement range "
                "leaves the previous valid preview and download intact."
            ),
            "invalidation": (
                "Stale revisions and project edits pause the player, remove its "
                "source, hide it, and revoke the stale object URL."
            ),
            "audio_boundary": (
                "The editor opens no live input and creates no AudioContext. It "
                "does not rerun the effect graph or perform inter-effect sample "
                "conversion. Browser media decoding and system endpoint playback "
                "are browser/OS managed and their memory and latency are unmeasured."
            ),
            "resources": (
                "Adds 0% audio-callback DSP and 0 B callback audio memory. Reuses "
                "the existing rendered Blob for preview and download; no second "
                "application-managed output Blob is made."
            ),
        },
        "verification": {
            "automated": (
                "make -s test-session-project-editor web-test-session-project-editor "
                "passes 5 waveform tests, 5 editor tests, and 54 HeadlessChrome "
                "checks. Coverage includes local WAV playback, exact player/download "
                "URL reuse, invalid-range preservation, stale-revision invalidation, "
                "and preview cleanup after edits. git diff --check passes."
            ),
            "publication": (
                f"Implementation {commit} is published on origin/main; a fresh fetch "
                "confirms zero ahead and zero behind."
            ),
        },
        "remaining": [
            "Add/overdub takes, recording arming, and simultaneous multitrack capture UX.",
            "Restore complete tone graphs and provide native Windows/Linux/Android session workflows.",
            "Measure browser media decoder/Blob memory and full-duration storage throughput; manually check keyboard, screen reader, OS picker, and devices.",
        ],
        "official_sources": [
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/UI/RecordView.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/UI/TimelineWindow.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/Model/RecordSession.h",
        ],
        "qualification": (
            "This project-authored preview operates on an already-rendered local WAV; "
            "it is not ToneGrid UI, file-format, DSP, or sound parity. The source "
            "declares AGPL-3.0-only application code and separate third-party terms. "
            "No source code, vendor tree, workflow, or content asset was copied."
        ),
        "implementation_commit": commit,
        "status": (
            f"Published in {commit}. The editor previews the exact rendered WAV offered "
            "for download and clears stale output safely. Full recording, graph-restore, "
            "native-session, and physical playback workflows remain open."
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


def prepare_apply_state(
    source: dict[str, object], base: dict[str, object],
) -> dict[str, object]:
    validate_state(source)
    validate_state(base)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if any(item.get("name") == NAME for item in base[key]):
            raise ValueError(f"{NAME} is already present in the committed research ledger")
    result = copy.deepcopy(source)
    expected_source = {
        "branch": "main",
        "commit": TONEGRID_MAIN,
        "tree": TONEGRID_TREE,
        "verified_at": DATE,
    }
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = result[key]
        matches = [item for item in records if item.get("name") == NAME]
        if matches and (
            len(matches) != 1 or
            matches[0].get("implementation_commit") != COMMIT or
            matches[0].get("source_revision") != expected_source
        ):
            raise ValueError(f"cannot refresh an unrelated or inconsistent {NAME} record")
        result[key] = [item for item in records if item.get("name") != NAME]
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("plan", "apply", "verify"))
    parser.add_argument("commit", nargs="?")
    arguments = parser.parse_args()
    source = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    commit = arguments.commit or COMMIT
    if arguments.stage in ("plan", "apply"):
        base_text = subprocess.run(
            ["git", "show", "HEAD:research-state.json"],
            cwd=STATE_PATH.parent,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        source = prepare_apply_state(source, json.loads(base_text))
    updated = build_updated_state(source, commit)
    if arguments.stage == "plan":
        print(f"checkpoint={NAME}")
        print(f"implementation_commit={commit}")
        print(f"completed={len(updated['completed_checkpoints'])}")
        print(f"queued={len(updated['next_research'])}")
        print("independent research cursors and prior records are preserved")
        return 0

    require_published(commit)
    if arguments.stage == "apply":
        write_atomic(updated)
        print(f"recorded={NAME}")
        print(f"implementation_commit={commit}")
        return 0
    if updated != source:
        raise ValueError(f"{NAME} is not present exactly once in both research lists")
    print(f"verified={NAME}")
    print(f"completed={len(source['completed_checkpoints'])}")
    print(f"queued={len(source['next_research'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
