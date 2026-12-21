#!/usr/bin/env python3
"""Record the published browser session-project take-punch UI."""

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
NAME = "ToneGrid source adoption — browser session take punch UI"
COMMIT = "0398c73fb38ed457c63b001a0f9a8852d62c6c96"


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    if commit != COMMIT:
        raise ValueError("implementation commit does not match the reviewed take-punch UI")
    return {
        "name": NAME,
        "date": DATE,
        "category": "browser RECORD session project imported-take punch and autosave",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "verified_at": DATE,
        },
        "feature": (
            "Add a user-facing browser action to punch a separately validated take "
            "into a selected half-open guitar-lane session range."
        ),
        "project_controls": {
            "import_and_range": (
                "The existing local file input validates one manifest, dry WAV, "
                "processed WAV, and tone snapshot. Punch rejects a take already "
                "attached to the open project, a sample-rate mismatch, an invalid "
                "session range, a backing-lane selection, and a range longer than "
                "the imported take. It uses source frame zero for the selected "
                "range and edits only Guitar 1 or Guitar 2."
            ),
            "document_and_attachments": (
                "The existing immutable session edit core revalidates the document "
                "and preserves left/right timeline and source offsets. The new "
                "take's four files and edited document go through one "
                "saveIfUnchanged project replacement. Attachment inputs are filtered "
                "to document references, so erased, unused takes and backings are "
                "not retained by that project record. A stale revision is rejected "
                "and requires reload."
            ),
            "audio_boundary": (
                "Punch, validation, metadata edits, and IndexedDB save run outside "
                "the live audio callback. The UI adds 0% callback DSP, 0 B callback "
                "audio memory, 0 endpoint/inter-effect conversions, and no live "
                "latency."
            ),
        },
        "verification": {
            "automated": (
                "make -s test-session-project-editor test-session-project-edit "
                "test-session-project-document test-session-project-mix "
                "test-session-project-render test-session-project-store passes "
                "5/10/7+11/6/5/6. make -s web-test-session-project-editor passes "
                "42/42 HeadlessChrome checks against real IndexedDB, including a "
                "second imported take, guitar-only punch, exact processed WAV bytes "
                "for the punched export, preserved split offsets, attachment pruning, "
                "backing-lane rejection, and invalidation of the prior export. "
                "make -s test-docs test-tonegrid-source-crosswalk-checkpoint passes."
            ),
            "resources": (
                "This bounded document and browser storage workflow does not run in "
                "the callback and adds 0% callback DSP, 0 B callback audio memory, "
                "zero endpoint/inter-effect conversions, and no audio latency. "
                "Additional control-path CPU/RSS and browser Blob backing-store "
                "memory were not measured."
            ),
            "publication": (
                f"Implementation {commit} is published on origin/main; a fresh "
                "fetch confirms zero ahead and zero behind."
            ),
            "documentation": (
                "README and project requirements describe imported-take punch, "
                "atomic attachment/document saving, attachment pruning, and the "
                "remaining frame-list and native-session limits."
            ),
        },
        "remaining": [
            "Waveform selection, pan/zoom, recording arming, and simultaneous multitrack capture or overdub UX.",
            "Complete tone-graph reconstruction and native Windows/Linux/Android session workflows.",
            "Measure browser-managed Blob peak memory and full-duration IndexedDB throughput.",
            "Manually exercise the OS file picker, keyboard/screen-reader behavior, physical endpoint, and listening.",
        ],
        "official_sources": [
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Core/AudioTimeline.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/Model/RecordSession.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/RecordController.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/UI/RecordView.h",
        ],
        "qualification": (
            "This independently authored browser workflow uses the project's "
            "existing take validator, edit core, renderer, and IndexedDB store; it "
            "does not claim ToneGrid UI, file-format, DSP, or sound parity. "
            "ToneGrid source is AGPL-3.0-only; no ToneGrid code or content assets "
            "were copied."
        ),
        "implementation_commit": commit,
        "status": (
            f"Published in {commit}. A second validated take can be punched into a "
            "guitar lane and saved with the changed project; old export invalidation "
            "and unused attachment pruning pass the automated browser regression. "
            "Waveform editing, native session routes, browser Blob memory, and manual "
            "checks remain open."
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
