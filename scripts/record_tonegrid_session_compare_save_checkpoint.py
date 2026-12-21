#!/usr/bin/env python3
"""Record published browser session-project stale-write protection."""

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
NAME = "ToneGrid source adoption — browser session-project compare-and-save protection"
COMMIT = "399ce55ef5c5f06689c56bfbfb86b9ec67ead3eb"


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    if commit != COMMIT:
        raise ValueError("implementation commit does not match the reviewed store change")
    return {
        "name": NAME,
        "date": DATE,
        "category": "browser RECORD session-project persistence integrity",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "verified_at": DATE,
        },
        "feature": (
            "Add optimistic compare-and-save to the bounded browser session-project "
            "store so an older editor revision cannot overwrite a newer save."
        ),
        "project_controls": {
            "comparison_and_commit": (
                "saveIfUnchanged validates the complete v1/v2 document and exact "
                "take/backing attachment sets, then compares expectedUpdatedAt "
                "with the validated current project-index timestamp inside the same "
                "IndexedDB readwrite transaction that replaces project and index. "
                "Missing or stale revisions abort before either put; the prior "
                "record remains intact."
            ),
            "revision": (
                "Expected timestamps must be nonnegative safe integers below "
                "Number.MAX_SAFE_INTEGER. A successful save chooses at least "
                "expectedUpdatedAt + 1, even when multiple edits occur in one "
                "millisecond, so the next compare detects the update."
            ),
            "audio_boundary": (
                "The write runs outside the audio callback and uses the existing "
                "validated full-project storage path; the timestamp guard does not "
                "decode or process samples and introduces no callback audio buffers, "
                "endpoint/inter-effect conversions, or latency. Callback DSP is "
                "0%, callback audio memory is 0 B, and endpoint conversions added "
                "are zero."
            ),
        },
        "verification": {
            "automated": (
                "make -s test-session-project-store passes 6/6 Node tests; "
                "make -s web-test-session-project-store passes 16/16 checks in "
                "HeadlessChrome 151 against real IndexedDB. Both cover a successful "
                "revision, stale-write rejection, retained latest content, and "
                "invalid timestamp rejection."
            ),
            "documentation": (
                "make -s test-docs verifies 326 requirements / 354 tracked rows; "
                "make -s research-verify confirms this append-only record and "
                "reports 404 completed / 19 queued; JSON validation and "
                "git diff --check pass."
            ),
            "publication": (
                f"Implementation {commit} is published on origin/main; a fresh "
                "fetch confirms the commit and primary branch match at zero "
                "ahead/behind."
            ),
            "resources": (
                "The compare-and-save path uses the same full-project replacement "
                "and validation as ordinary save. Its concurrency check allocates "
                "no decoded-sample buffer. The existing "
                "2,816 B peak WAV-header validation workspace remains the bound; "
                "control-path CPU/RSS and full-duration IndexedDB throughput are "
                "not measured."
            ),
        },
        "remaining": [
            "No user-facing session editor or automatic-save workflow calls this API yet.",
            "The API reports a stale revision; a multi-window UI must decide how to reload or merge conflicting edits.",
            "Complete tone-graph reconstruction, native Windows/Linux/Android session routes, and full-duration browser memory/throughput remain open.",
        ],
        "official_sources": [
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/Model/RecordSession.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/RecordController.h",
        ],
        "qualification": (
            "The compare-and-save guard is project-authored storage integrity "
            "behavior, not a claim of ToneGrid concurrency or file-format parity. "
            "ToneGrid is AGPL-3.0-only; no ToneGrid code or content was copied."
        ),
        "implementation_commit": commit,
        "status": (
            f"Published in {commit}. Stale saves are atomically rejected without "
            "replacing the latest browser session project; user-facing edit and "
            "conflict-resolution workflows remain open."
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
    expected_source = {"branch": "main", "commit": TONEGRID_MAIN, "tree": TONEGRID_TREE,
                       "verified_at": DATE}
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
