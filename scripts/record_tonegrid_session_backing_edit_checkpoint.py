#!/usr/bin/env python3
"""Record the published immutable browser backing-lane timeline edits."""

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
NAME = "ToneGrid source adoption — browser backing-lane timeline edits"
COMMIT = "d71b8b841e6832e23b29fbd56ea81d6780919010"


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    if commit != COMMIT:
        raise ValueError("implementation commit does not match the reviewed backing edit")
    return {
        "name": NAME,
        "date": DATE,
        "category": "browser RECORD backing-lane editing core",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "verified_at": DATE,
        },
        "feature": (
            "Add immutable bounded interval deletion and punch replacement to the "
            "browser session v2 backing lane, using only verified WAV sources "
            "already attached to the session."
        ),
        "project_controls": {
            "tonegrid_source_behavior": (
                "At the pinned revision, AudioTimeline Segment records a file, "
                "timeline start, length, and source offset. eraseInterval preserves "
                "unaffected ranges and advances a surviving right range's source "
                "offset; punch replaces overlaps and sorts the result. RecordSession "
                "contains two guitar tracks and a separate backing-file path."
            ),
            "backing_edits": (
                "eraseSessionBackingInterval removes a half-open [start,end) range "
                "without rippling later backing audio. punchSessionBackingSource "
                "replaces only backing-lane overlaps using an already attached WAV. "
                "Both operations retain split source offsets, both guitar lanes, "
                "and backing gain/mute. A WAV source reference is pruned when no "
                "segment uses it; its stored Blob is not deleted."
            ),
            "validation": (
                "Edits require a validated v2 document and reserialize/reparse "
                "through the existing document builder. They recheck the source "
                "index, attached-source membership, source bounds, integer-frame "
                "ranges, overlaps, 48-segment limit, and 16 KiB document limit. "
                "Version-1 documents reject backing edits and input objects remain "
                "unchanged on failure."
            ),
            "audio_boundary": (
                "These helpers change only bounded session metadata. They do not "
                "read, delete, copy, decode, resample, mix, or render WAV data; they "
                "add 0% callback DSP, no audio buffer or PCM conversion, and no "
                "live audio latency."
            ),
        },
        "verification": {
            "automated": (
                "make -s test-session-project-edit test-session-project-document "
                "test-session-project-mix test-session-project-render passes 10, 7, "
                "11, 6, and 5 tests. Coverage includes both split offsets, isolated "
                "guitar lanes, preserved gain/mute, complete source pruning, "
                "unattached-source rejection, source-overrun rejection, and v1 "
                "rejection."
            ),
            "documentation": (
                "make -s test-docs verifies 326 source requirements and 354 tracked "
                "rows; make -s research-verify reported 402 completed checkpoints "
                "and 19 queued items before this append-only record. git diff "
                "--check passes."
            ),
            "publication": (
                f"Implementation commit {commit} is published on origin/main; a "
                "fresh fetch confirms HEAD and origin/main match at zero "
                "ahead/behind."
            ),
            "resources": (
                "Each operation is bounded by the existing 48-segment / 16 KiB "
                "document limits and creates metadata arrays only. DSP percentage "
                "is 0% because no audio callback work is added. CPU and RSS are "
                "not measured for this off-callback document-only change."
            ),
        },
        "remaining": [
            "The API is not wired to a user-facing editor or automatic-save flow.",
            "Complete tone-graph reconstruction, simultaneous multitrack capture, and Windows/Linux/Android session routes remain open.",
            "Full-duration browser memory/throughput and physical device/picker checks remain open.",
        ],
        "official_sources": [
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Core/AudioTimeline.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/Model/RecordSession.h",
        ],
        "qualification": (
            "This is an independently authored document-edit API, not ToneGrid "
            "editor, file-lifecycle, application, or sound parity. ToneGrid source "
            "is AGPL-3.0-only; no ToneGrid code, recording, or content asset was "
            "copied."
        ),
        "implementation_commit": commit,
        "status": (
            f"Published on origin/main in {commit}. Backing-lane delete/punch and "
            "neighboring document, backing, mix, and render regressions pass; "
            "user-facing editing and native session workflows remain open."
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

    source = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    commit = arguments.commit or subprocess.run(
        ["git", "rev-parse", "HEAD"], check=True, capture_output=True,
        text=True,
    ).stdout.strip()
    updated = build_updated_state(source, commit)
    if arguments.stage == "plan":
        print(f"checkpoint={NAME}")
        print(f"implementation_commit={commit}")
        print(f"completed={len(updated['completed_checkpoints'])}")
        print(f"queued={len(updated['next_research'])}")
        print("independent cursors and prior checkpoint records are preserved")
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
