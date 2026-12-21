#!/usr/bin/env python3
"""Record the published native Cabinet IR recommendation control-path core."""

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
DATE = "2026-12-21"
NAME = "ToneGrid-inspired native exact-hash Cabinet IR recommendations and lock"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
IMPLEMENTATION_COMMIT = "aee863caaf77f504eb374b9149903510e379bc2a"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
TONEGRID_BASS = "a148f8d77df108d98e5be14ebc354c0a29e05820"
TONEGRID_MBC_PROPOSAL = "d37e80a8acfa8de8151a287241f48f205c21da70"
SOURCE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}"

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Cabinet IR recommendation preferences",
    "source_revision": {
        "branch": "main",
        "commit": TONEGRID_MAIN,
        "tree": TONEGRID_TREE,
        "verified_at": DATE,
    },
    "feature": (
        "Add a bounded machine-local association from exact NAM model SHA-256 to "
        "exact Cabinet IR SHA-256 and persist a lock separate from portable presets."
    ),
    "project_controls": {
        "capacity": "64 model-to-IR mappings in an 8,208-byte fixed-capacity object.",
        "identity": (
            "Both identities are lowercase SHA-256 values. A mapping can only be "
            "created or resolved against a complete, noncached Cabinet IR scan."
        ),
        "lock": (
            "The machine-local lock suppresses automatic resolution. Manual lookup "
            "and replacement remain available while locked."
        ),
        "persistence": (
            "Strict version-1 JSON is capped at 16 KiB; all 64 entries serialize to "
            "12,595 bytes. Duplicate keys, unknown fields, malformed hashes, duplicate "
            "model identities, links, oversized files, and failed writes are rejected. "
            "The host supplies the per-user path and rechecks exact bytes during the "
            "existing asset-packaging step."
        ),
        "failure": (
            "Failed parsing leaves the prior in-memory store unchanged. File save uses "
            "a bounded document and same-directory atomic replacement; a stale or "
            "incomplete library snapshot cannot create or resolve a mapping."
        ),
    },
    "verification": {
        "native": (
            "make -s test-cabinet-ir-library-native passes exact-hash, fresh/stale scan, "
            "lock/manual behavior, 64-entry capacity, malformed JSON, persistence, "
            "rollback, oversized-file, and linked-file regressions."
        ),
        "preset_attachment": (
            "make -s test-cabinet-ir-preset-attachment and "
            "make -s test-preset-graph-cabinet-ir pass existing exact-byte attachment "
            "and prepared graph handoff regressions. The store is not read in callback."
        ),
        "windows": (
            "make -s windows-cross-build passes the MinGW cross-build. This core does "
            "not yet claim Windows host preference controls or physical playback."
        ),
        "documentation": (
            "make -s test-docs verifies 326 source requirements and 354 tracked rows."
        ),
        "audio_boundary": (
            "0% audio-callback DSP, no callback allocations or buffers, no additional "
            "latency, and no endpoint or inter-effect conversion. The existing shared "
            "Float32 route remains unchanged."
        ),
        "resource_measurement": (
            "Fixed store size is 8,208 bytes and the 64-entry JSON is 12,595 bytes. "
            "Preference CPU/RSS and asset-bearing graph overlap CPU/memory are not "
            "measured by this control-path checkpoint."
        ),
    },
    "remaining": [
        "Integrate persistence, automatic exact-stage selection, remember, and lock controls into Windows and Linux hosts.",
        "Complete graphical desktop and Android app Cabinet/NAM library flows where a host UI exists.",
        "Measure asset-bearing graph steady/overlap CPU and memory, then perform physical host playback and listening checks.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"{SOURCE}/Source/CabinetState.h",
            f"{SOURCE}/Source/Content/Cabinets/CabinetBrowser.h",
            f"{SOURCE}/Source/Content/Cabinets/CabinetFolders.h",
            f"{SOURCE}/Source/CabinetProcessor.h",
        ]
    },
    "qualification": (
        "This is a project-authored control-path API, not the completed host workflow, "
        "a DSP effect, or ToneGrid code parity. The public ToneGrid source main remains "
        f"{TONEGRID_MAIN}; {TONEGRID_BASS} is unmerged feature/bassv1 and "
        f"{TONEGRID_MBC_PROPOSAL} is a separate proposal-only branch. ToneGrid original "
        "code is AGPL-3.0-only; third-party captures, IRs, presets, and media retain "
        "separate terms. No ToneGrid source or assets were copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"The native exact-hash recommendation store and lock were published in "
        f"{IMPLEMENTATION_COMMIT} on upstream main. Native, attachment, prepared-graph, "
        "documentation, and MinGW checks pass. Windows/Linux host controls, graphical "
        "flows, Android app integration, and physical playback remain open."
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
        print("Current checkpoint, both research cursors, and all 19 queued items are preserved.")
        return 0
    if stage == "apply":
        require_published_implementation()
        write_state_atomically(build_updated_state(current))
        print(f"Recorded {NAME} in research-state.json.")
        return 0
    validate_state(current)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        matches = [item for item in current[key] if item.get("name") == NAME]
        if matches != [RECORD]:
            raise ValueError(f"{NAME} is not recorded exactly once in {key}")
    print(f"Verified {NAME} in both checkpoint lists.")
    print("Current checkpoint, both cursors, and all 19 queued items are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
