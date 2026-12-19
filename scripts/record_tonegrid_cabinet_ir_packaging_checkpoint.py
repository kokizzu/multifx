#!/usr/bin/env python3
"""Record the published native Cabinet IR preset-packaging checkpoint."""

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
NAME = "ToneGrid-inspired Cabinet IR preset asset packaging"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
IMPLEMENTATION_COMMIT = "500e64a2a59bc87d6c9339a4ff8b8d8b6dc64b8f"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
TONEGRID_BASS = "a148f8d77df108d98e5be14ebc354c0a29e05820"
TONEGRID_MBC_PROPOSAL = "d37e80a8acfa8de8151a287241f48f205c21da70"
SOURCE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}"

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Cabinet IR library preset association",
    "source_revision": {
        "branch": "main",
        "commit": TONEGRID_MAIN,
        "tree": TONEGRID_TREE,
        "verified_at": DATE,
    },
    "feature": (
        "Package one selected Cabinet IR from a complete fresh native library scan "
        "under the preset asset root and bind it with an exact-hash AssetRef."
    ),
    "project_controls": {
        "source": (
            "Only complete fresh snapshots are accepted; persistent cached metadata "
            "must be refreshed before packaging. Source path components, bytes, SHA-256, "
            "WAV metadata, and provenance bounds are revalidated."
        ),
        "destination": (
            "Write cabinet-ir/<sha256>.wav beneath the preset asset root using a "
            "same-directory temporary and atomic replacement. Reuse an existing file "
            "only when its exact bytes and SHA-256 match; reject corrupt or linked files."
        ),
        "identity": (
            "Return an impulse_response AssetRef with the full lowercase SHA-256, "
            "portable relative path, and bounded provenance. Empty provenance fields "
            "become explicit Unknown; malformed UTF-8 or oversized fields reject before "
            "creating preset assets."
        ),
    },
    "verification": {
        "native": (
            "make -s test-cabinet-ir-library-native passes exact-byte packaging, "
            "idempotent reuse, AssetRef validation, stale-cache and changed-source "
            "rejection, corrupt destination preservation, source symlink rejection, "
            "and invalid provenance rejection before output creation."
        ),
        "audio_graph": (
            "make -s test-preset-graph-cabinet-ir packages a fixture from a fresh scan, "
            "validates and loads its AssetRef, then checks audible allocation-free "
            "256-frame scene enable/bypass transitions."
        ),
        "windows": (
            "make -s windows-cross-build compiles and links the updated filesystem and "
            "packaging implementation with MinGW; Windows filesystem runtime is not "
            "claimed as tested."
        ),
        "audio_boundary": (
            "0% audio-callback DSP; no DSP state, audio buffer, PCM conversion, "
            "endpoint ADC/DAC work, or algorithmic latency is added. Packaging runs on "
            "a control/worker thread; the graph retains shared Float32 effects and the "
            "existing prepared gapless switch."
        ),
        "resource_measurement": (
            "Source WAV input is capped at 16 MiB. Control-thread packaging CPU/RSS and "
            "prepared graph-transition overlap CPU/memory are not measured."
        ),
    },
    "remaining": [
        "Add capture recommendations and persisted lock/bypass behavior.",
        "Wire native/browser/Windows/Linux/Android user/factory selection and restore; test platform filesystem behavior and asset-bearing live hosts.",
        "Measure prepared graph-transition overlap CPU/memory and perform physical playback/listening checks.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"{SOURCE}/Source/Content/Cabinets/CabinetFolders.h",
            f"{SOURCE}/Source/Content/Cabinets/CabinetBrowser.h",
        ]
    },
    "qualification": (
        "This is a native control-thread package API, not the full searchable or "
        "cross-platform Cabinet IR workflow. The public ToneGrid source main remains "
        f"{TONEGRID_MAIN}; {TONEGRID_BASS} is unmerged feature/bassv1 and "
        f"{TONEGRID_MBC_PROPOSAL} is a separate proposal-only branch. ToneGrid code "
        "is AGPL-3.0-only; third-party captures, IRs, presets, and media retain separate "
        "terms. No ToneGrid code or assets were copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Native fresh-scan Cabinet IR packaging is published in {IMPLEMENTATION_COMMIT} "
        "on upstream main. Linux packaging and gapless graph tests plus the MinGW "
        "compile/link pass. Capture recommendations, lock/bypass persistence, UI/host "
        "routes, Android, transition overlap measurement, and manual playback remain open."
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
        print("Recorded native Cabinet IR preset packaging in research-state.json.")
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
