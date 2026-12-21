#!/usr/bin/env python3
"""Record the published local browser session editor in the research ledger."""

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
NAME = "ToneGrid source adoption — standalone browser session editor"
COMMIT = "7b3f583fcd61a4f02fefbd008915e6df8fe47996"


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    if commit != COMMIT:
        raise ValueError("implementation commit does not match the reviewed session editor")
    return {
        "name": NAME,
        "date": DATE,
        "category": "browser RECORD session editor and local range autosave",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "verified_at": DATE,
        },
        "feature": (
            "Add an independently authored browser editor for validated local session "
            "projects, guitar/backing frame-range erases, and conflict-safe autosave."
        ),
        "project_controls": {
            "import_and_create": (
                "The standalone browser page accepts exactly one validated manifest, "
                "dry WAV, processed WAV, and recording-start tone snapshot. It creates "
                "a bounded v1 project with that complete take on Guitar 1, and lists "
                "and reopens validated v1/v2 projects from this browser's IndexedDB."
            ),
            "timeline_edit": (
                "Start and exclusive-end values are nonnegative integer sample frames "
                "within the current session. Erase runs on Guitar 1, Guitar 2, or the "
                "attached v2 backing lane; edits preserve post-range timeline position "
                "and source offsets. The UI does not yet add/punch takes or provide "
                "ToneGrid-style waveform selection, pan, zoom, record arming, or export."
            ),
            "persistence_and_conflict": (
                "Every erase calls the existing saveIfUnchanged API. Project and index "
                "replace atomically; a stale revision remains unchanged and the user "
                "must explicitly reload. Stale documents are not merged."
            ),
            "audio_boundary": (
                "The editor validates WAV headers and updates document/IndexedDB state "
                "outside audio playback. It adds 0% callback DSP, 0 B callback audio "
                "memory, 0 endpoint conversions, and no audio latency. It does not open "
                "an audio device, decode PCM samples, render an effect chain, or restore "
                "the complete saved tone graph."
            ),
        },
        "verification": {
            "automated": (
                "make -s test-session-project-editor passes 3/3; "
                "make -s web-test-session-project-editor passes 15/15 HeadlessChrome "
                "checks against real IndexedDB, including Guitar 1, Guitar 2 and "
                "backing edits, persistence, stale-write rejection and reload. "
                "Existing session edit/document/backing/store regressions pass "
                "10/7/11/6."
            ),
            "documentation": (
                "The README source crosswalk cites the pinned RecordView and names the "
                "editor's limits. Project requirements, the dated implementation "
                "checklist, and this append-only ledger record are verified with the "
                "repository documentation and research targets."
            ),
            "publication": (
                f"Implementation {commit} is published on origin/main; a fresh fetch "
                "confirms the commit and primary branch match at zero ahead/behind."
            ),
            "resources": (
                "Session project limits remain 16 projects and 1 GiB per project/total, "
                "subject to lower browser quotas. Import and backing revalidation read "
                "bounded WAV headers; no PCM payload is decoded or copied by edits. "
                "Editor control-path CPU/RSS and full-duration browser storage throughput "
                "remain unmeasured."
            ),
        },
        "remaining": [
            "Manually exercise the real operating-system file picker, keyboard navigation, and supported browsers.",
            "Add/punch takes, waveform selection/pan/zoom, and user-facing offline export/render.",
            "Reconstruct full tone graphs and provide native Windows/Linux/Android session workflows.",
            "Measure full-duration browser heap/RSS and IndexedDB throughput; physical endpoint and listening checks remain open.",
        ],
        "official_sources": [
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/UI/RecordView.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/UI/TimelineWindow.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/RecordController.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/Model/RecordSession.h",
        ],
        "qualification": (
            "The editor is a project-authored frame-list and local-storage workflow, "
            "not ToneGrid UI, session-format, DSP, or sound parity. ToneGrid source is "
            "AGPL-3.0-only; no ToneGrid code, artwork, recordings, or other assets were copied."
        ),
        "implementation_commit": commit,
        "status": (
            f"Published in {commit}. Automated local create/open/edit/autosave and "
            "stale-write rejection are verified. Manual OS-picker/device checks and "
            "the remaining session workflow are still open."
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


def resolve_commit(requested: str | None) -> str:
    return requested or COMMIT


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
    commit = resolve_commit(arguments.commit)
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
        print("independent cursors and previous records are preserved")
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
