#!/usr/bin/env python3
"""Record published Windows/Linux NAM import provenance coverage."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-20"
NAME = "ToneGrid source adoption — Windows/Linux NAM import provenance"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"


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
            "Accept source origin, license, and attribution while importing a local "
            "model into the native Windows and Linux per-slot NAM libraries."
        ),
        "project_controls": {
            "user_declaration": (
                "Both CLI import commands require nonempty user-declared origin, "
                "license, and attribution. These fields are bounded by the existing "
                "library API and are recorded as declarations, not independently "
                "verified license claims. Missing fields fail before a library "
                "directory is created."
            ),
            "identity_and_assignment": (
                "The existing exact-whole-file-SHA-256 sidecar retains the three "
                "fields; exact-hash assignment carries the same values into the "
                "saved preset asset. Existing model bytes and source presets remain "
                "unchanged."
            ),
            "threading_and_audio": (
                "Parsing, import, hashing, metadata writes, and saved-preset "
                "assignment remain control-path work. No audio callback, endpoint "
                "conversion, or live graph state is touched."
            ),
        },
        "verification": {
            "linux": (
                "make -s test-linux-jack-nam-library passes all four import/list/"
                "selection/assignment CTest cases, including missing-provenance "
                "reject-before-mutation and sidecar-to-preset propagation."
            ),
            "windows": (
                "make -s test-windows-preset-host completes the MinGW cross-build "
                "and isolated Wine CLI smoke test, including missing-provenance "
                "reject-before-mutation and sidecar-to-preset propagation."
            ),
            "native_library": (
                "make -s test-nam-model-library "
                "test-nam-model-library-preset-attachment passes."
            ),
            "audio_boundary": (
                "This metadata-only change adds 0% audio-callback DSP, no audio "
                "buffer, no PCM/endpoint conversion, and no switching latency. "
                "Import throughput and memory were not measured because the work "
                "runs outside the audio callback."
            ),
        },
        "remaining": [
            "Add native Windows/Linux graphical library workflows and Android app-side integration; no Android saved-preset app shell currently exists.",
            "Add native transactional multi-model pack import and bind interface calibration to separate durable machine-local profiles.",
            "Measure production-size model library and live graph memory/CPU, then verify audio handoffs on target hardware and by listening.",
        ],
        "official_sources": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/UserPedalLibrary.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Content/Presets/PresetTransaction.h",
        ],
        "qualification": (
            "This is a project-authored CLI extension of Multifx's native library, "
            "not ToneGrid UI, source, license verification, capture, or product "
            "parity. ToneGrid application source is AGPL-3.0-only; no ToneGrid "
            "code or content assets were copied."
        ),
        "implementation_commit": commit,
        "status": (
            f"Published on origin/main in {commit}. Linux CTest, MinGW/Wine Windows "
            "CLI, native library, attachment, documentation, and research checks "
            "pass. Provenance survives exact-hash import and preset assignment; "
            "graphical host UI, Android, pack/calibration parity, and manual device "
            "checks remain open."
        ),
    }


def validate_state(source: dict[str, object]) -> dict[str, object]:
    for key in ("current_checkpoint", "latest_audit"):
        value = source.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before recording this checkpoint")
    if source.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("the research checkpoint base changed")
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the 19-item independent research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = source.get(key)
        if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
            raise ValueError(f"{key} must remain a list of checkpoint objects")
    roadmaps = [
        item for item in source["completed_checkpoints"]
        if item.get("name") == ROADMAP_NAME
    ]
    if len(roadmaps) != 1:
        raise ValueError("expected exactly one ToneGrid source-adoption roadmap")
    inventory = roadmaps[0].get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != TONEGRID_MAIN:
        raise ValueError("the pinned ToneGrid source revision changed")
    if inventory.get("tree") != TONEGRID_TREE:
        raise ValueError("the pinned ToneGrid source tree changed")
    return source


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


def git(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()


def require_published(commit: str) -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    if git("remote", "get-url", "origin") not in {
        "ssh://git@github.com/kokizzu/multifx.git",
        "git@github.com:kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx",
    }:
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def write_atomic(state: dict[str, object]) -> None:
    payload = json.dumps(state, ensure_ascii=False, indent=2) + "\n"
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".research-state.nam-provenance.", suffix=".tmp",
        dir=STATE_PATH.parent,
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as output:
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, STATE_PATH)
    finally:
        if temporary.exists():
            temporary.unlink()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("plan", "apply", "verify"))
    parser.add_argument("commit", nargs="?")
    arguments = parser.parse_args()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    commit = arguments.commit or git("rev-parse", "HEAD")
    expected = build_updated_state(state, commit)
    if arguments.stage == "plan":
        print(f"checkpoint={NAME}")
        print(f"implementation_commit={commit}")
        print(f"completed={len(expected['completed_checkpoints'])}")
        print(f"queued={len(expected['next_research'])}")
        print("independent cursors and all other source records are preserved")
        return 0
    require_published(commit)
    if arguments.stage == "apply":
        write_atomic(expected)
        print(f"recorded={NAME}")
        print(f"implementation_commit={commit}")
        return 0
    if expected != state:
        raise ValueError(f"{NAME} is not present exactly once in both research lists")
    print(f"verified={NAME}")
    print(f"completed={len(state['completed_checkpoints'])}")
    print(f"queued={len(state['next_research'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
