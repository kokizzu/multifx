#!/usr/bin/env python3
"""Record the published native Cabinet IR index without moving other cursors."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-20"
NAME = "ToneGrid-inspired persistent native Cabinet IR library index"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
IMPLEMENTATION_COMMIT = "cffa89b406d35c91e61aff1b643119dbf8230a25"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
TONEGRID_BASS = "a148f8d77df108d98e5be14ebc354c0a29e05820"
TONEGRID_MBC_PROPOSAL = "d37e80a8acfa8de8151a287241f48f205c21da70"
SOURCE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}"

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Cabinet IR library indexing",
    "source_revision": {
        "branch": "main",
        "commit": TONEGRID_MAIN,
        "tree": TONEGRID_TREE,
        "verified_at": DATE,
    },
    "feature": (
        "Add a bounded persistent index for the project-authored native user/factory "
        "Cabinet IR scan. Cached metadata is stale until a fresh off-callback scan "
        "revalidates file bytes."
    ),
    "project_controls": {
        "format": "Versioned JSON metadata; no WAV bytes are copied into the index.",
        "bounds": {
            "index_bytes": 1048576,
            "cached_entries": 4096,
            "cached_issues": 16384,
            "scan_entries_default": 128,
            "single_wav_bytes": 16777216,
        },
        "identity": (
            "Each entry stores its collection, canonical collection root, safe UTF-8 "
            "relative path, filename, exact WAV SHA-256, audio metadata, and explicit "
            "unknown/partial/complete provenance."
        ),
        "refresh": (
            "The synchronous API is for a control thread; the future API schedules "
            "the same bounded scan, hash, validation, serialization, and atomic sibling "
            "replacement away from the audio callback."
        ),
        "failure": (
            "Malformed cache data, traversal paths, incomplete scans, invalid roots, "
            "and failed writes leave the caller's prior snapshot unchanged. Writes use "
            "an exclusive private temporary followed by atomic replacement; failed "
            "replacement preserves the previous index file."
        ),
    },
    "verification": {
        "native": (
            "make -s test-cabinet-ir-library-native passes initial write/load, explicit "
            "stale-cache marking, async refresh, changed-file hash refresh, traversal "
            "and malformed JSON rejection, and last-good in-memory/on-disk preservation "
            "for scan and write failures."
        ),
        "audio_graph": (
            "make -s test-preset-graph-cabinet-ir passes the existing Cabinet IR preset "
            "scene/bypass handoff test: transitions remain audible and callback-safe. "
            "This index adds no audio stage or callback path."
        ),
        "windows": (
            "make -s windows-cross-build compiles and links the Windows filesystem/index "
            "implementation with MinGW. Windows runtime filesystem behavior is not "
            "claimed as tested."
        ),
        "audio_boundary": (
            "0% audio-callback DSP; no effect state, audio buffer, PCM conversion, "
            "endpoint ADC/DAC work, or algorithmic latency is added. The shared chain "
            "remains Float32 between the single endpoint input decode and final output "
            "encode."
        ),
        "resource_measurement": (
            "Index input and output are bounded to 1 MiB. Scan work remains off callback; "
            "index CPU/RSS and whole-scan CPU/RSS are not benchmarked."
        ),
    },
    "remaining": [
        "Copy/package a selected library WAV under a preset asset root and associate it by exact content hash.",
        "Add capture recommendations plus persisted lock/bypass behavior.",
        "Wire user/factory selection and restore through browser, Windows, Linux, and Android; run platform filesystem and live-host checks.",
        "Measure graph-transition overlap CPU/memory and perform physical playback/listening checks.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"{SOURCE}/Source/Content/Cabinets/CabinetFolders.h",
            f"{SOURCE}/Source/Content/Cabinets/CabinetBrowser.h",
        ]
    },
    "qualification": (
        "This is a metadata cache/refresh API, not the full user-facing Cabinet IR "
        "library workflow or ToneGrid parity. The public ToneGrid source main remains "
        f"{TONEGRID_MAIN}; {TONEGRID_BASS} is unmerged feature/bassv1 and "
        f"{TONEGRID_MBC_PROPOSAL} is a separate proposal-only branch. ToneGrid code "
        "is AGPL-3.0-only; third-party captures, IRs, presets, and media retain separate "
        "terms. No ToneGrid code or assets were copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Persistent native Cabinet IR metadata index published in {IMPLEMENTATION_COMMIT} "
        "on upstream main. Linux index tests, existing gapless Cabinet IR graph regression, "
        "MinGW compile/link, and diff checks pass. Preset association, recommendations, "
        "lock/bypass, UI/host routes, Android, and manual playback remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def validate_state(source: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        checkpoint = source.get(key)
        if not isinstance(checkpoint, dict) or checkpoint.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before recording this checkpoint")
    if source.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("the active implementation base changed; inspect before recording")
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = source.get(key)
        if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
            raise ValueError(f"{key} must remain a list of checkpoint objects")
    matches = [
        record for record in source["completed_checkpoints"]
        if record.get("name") == ROADMAP_NAME
    ]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid source-adoption roadmap")
    inventory = matches[0].get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != TONEGRID_MAIN:
        raise ValueError("the pinned ToneGrid main inventory changed; re-audit it")
    if inventory.get("tree") != TONEGRID_TREE:
        raise ValueError("the pinned ToneGrid source tree changed; re-audit it")
    branches = inventory.get("branch_snapshots")
    if not isinstance(branches, dict):
        raise ValueError("ToneGrid branch snapshots are missing")
    expected_branches = {
        "main": TONEGRID_MAIN,
        "feature/bassv1": TONEGRID_BASS,
        "feature/multiband_compressor": TONEGRID_MBC_PROPOSAL,
    }
    for name, revision in expected_branches.items():
        branch = branches.get(name)
        if not isinstance(branch, dict) or branch.get("revision") != revision:
            raise ValueError(f"ToneGrid {name} source pin changed; re-audit it")


def add_record(records: list[dict[str, object]]) -> None:
    matches = [item for item in records if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError(f"duplicate {NAME} records found")
    if matches:
        if matches[0] != RECORD:
            raise ValueError(f"existing {NAME} record differs; inspect it")
        return
    records.insert(0, copy.deepcopy(RECORD))


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_state(source)
    result = copy.deepcopy(source)
    add_record(result["completed_checkpoints"])
    add_record(result["active_goal_checkpoints"])
    result["updated"] = DATE
    return result


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and verify the pushed main commit before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def write_state_atomically(updated: dict[str, object]) -> None:
    payload = json.dumps(updated, indent=2, ensure_ascii=False) + "\n"
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{STATE_PATH.name}.", suffix=".tmp", dir=STATE_PATH.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as output:
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, STATE_PATH)
        directory_fd = os.open(STATE_PATH.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except BaseException:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("plan", "apply", "verify"))
    stage = parser.parse_args().stage
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))

    if stage == "plan":
        planned = build_updated_state(current)
        print(f"Record: {NAME}")
        print(f"Implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"Completed checkpoints: {len(planned['completed_checkpoints'])}")
        print(f"Active goal checkpoints: {len(planned['active_goal_checkpoints'])}")
        print("Current checkpoint, cursors, and all 19 independent queued items are preserved.")
        return 0

    if stage == "apply":
        require_published_implementation()
        updated = build_updated_state(current)
        write_state_atomically(updated)
        print(f"Recorded {NAME} in research-state.json.")
        return 0

    validate_state(current)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        matches = [item for item in current[key] if item.get("name") == NAME]
        if matches != [RECORD]:
            raise ValueError(f"{NAME} is not recorded exactly once in {key}")
    print(f"Verified {NAME} in both checkpoint lists.")
    print("Current checkpoint, both cursors, and all 19 independent queued items are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
