#!/usr/bin/env python3
"""Record the published browser session-project WAV export in research state."""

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
NAME = "ToneGrid source adoption — browser session project stereo WAV export"
COMMIT = "cbd41458ddd307c6d96996d915f00f7330d517af"


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    if commit != COMMIT:
        raise ValueError("implementation commit does not match the reviewed session export")
    return {
        "name": NAME,
        "date": DATE,
        "category": "browser RECORD session project offline stereo WAV export",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "verified_at": DATE,
        },
        "feature": (
            "Add a user-facing offline PCM16 stereo mix export for a selected "
            "half-open browser session-project frame range."
        ),
        "project_controls": {
            "mix_and_range": (
                "Export includes every non-empty Guitar 1 and Guitar 2 lane and "
                "attached v2 backing lane over the selected half-open integer-frame "
                "range. It uses source-aligned validated WAV segments, saved backing "
                "gain/mute, per-lane headroom, and the existing safe PCM16 mixer. "
                "The local WAV output is stereo PCM16."
            ),
            "bounds_and_concurrency": (
                "Export is capped at five minutes and processes 4,096-frame blocks "
                "with at most 65,536 B transient sample workspace. The editor compares "
                "the saved revision before and after offline render; a missing or "
                "changed revision discards the result and requires reload. Existing "
                "downloads are revoked on edits, reload, replacement, or page close."
            ),
            "audio_boundary": (
                "Rendering uses local attached WAVs after capture and never changes "
                "the live graph. It adds 0% callback DSP, 0 B callback audio memory, "
                "0 endpoint/inter-effect conversions, and no live latency."
            ),
        },
        "verification": {
            "automated": (
                "make -s test-session-project-editor test-session-project-edit "
                "test-session-project-document test-session-project-mix "
                "test-session-project-render test-session-project-store passes "
                "5/10/7+11/6/5/6. make -s web-test-session-project-editor passes "
                "34/34 HeadlessChrome checks with real IndexedDB, including exact "
                "WAV bytes, safe download, invalid range, all-lane mix, "
                "stale-before-render rejection, and export invalidation after edits. "
                "A deterministic "
                "Node regression advances the revision while the render promise is "
                "pending and verifies that the post-render guard rejects the output."
            ),
            "performance": (
                "One Linux x64 Node v24.18 synthetic 60-second 48 kHz stereo "
                "two-guitar-plus-mono-backing run took 170.253 ms wall and "
                "203.604 ms process CPU (0.339% of audio duration). RSS was "
                "91,029,504 B before render and 110,002,176 B after; /usr/bin/time -v "
                "reported 108,568 KiB whole-script maximum RSS including fixture setup. "
                "CPU sums threads and may exceed wall time. Browser Blob heap and "
                "Windows performance remain unmeasured."
            ),
            "publication": (
                f"Implementation {commit} is published on origin/main; a fresh fetch "
                "confirms zero ahead and zero behind."
            ),
            "documentation": (
                "README, project requirements, and implementation checklist record "
                "the export behavior, focused tests, and the limits of the one-host "
                "offline benchmark."
            ),
        },
        "remaining": [
            "Add and overdub takes, waveform selection, pan/zoom, and simultaneous multitrack capture UX.",
            "Restore complete tone graphs and provide native Windows/Linux/Android session workflows.",
            "Measure browser-managed Blob peak heap and full-duration IndexedDB throughput.",
            "Manually exercise OS file-picker, keyboard/screen-reader, physical endpoint, and listening behavior.",
        ],
        "official_sources": [
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Core/AudioTimeline.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/Model/RecordSession.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/UI/RecordView.h",
        ],
        "qualification": (
            "This is a project-authored offline session mix and download flow, not "
            "ToneGrid UI, file-format, render, DSP, or sound parity. ToneGrid source "
            "is AGPL-3.0-only; no ToneGrid code, artwork, recordings, or other assets "
            "were copied."
        ),
        "implementation_commit": commit,
        "status": (
            f"Published in {commit}. Local mix, invalid-range handling, downloadable "
            "WAV bytes, and stale revision checks before and after rendering pass "
            "automated tests. Browser heap, native session routes, and manual checks "
            "remain open."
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


def prepare_apply_state(source: dict[str, object], base: dict[str, object]) -> dict[str, object]:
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
        print("independent cursors and prior records are preserved")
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
