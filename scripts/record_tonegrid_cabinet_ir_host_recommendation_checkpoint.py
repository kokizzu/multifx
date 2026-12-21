#!/usr/bin/env python3
"""Record the published Windows/Linux exact-hash Cabinet IR host routes."""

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
DATE = "2026-12-21"
NAME = "ToneGrid-inspired Windows/Linux Cabinet IR recommendation host routes"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
IMPLEMENTATION_COMMIT = "5f547dab6c45239cf6df7e499619a6e9a4eae9a7"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
TONEGRID_BASS = "a148f8d77df108d98e5be14ebc354c0a29e05820"
TONEGRID_MBC_PROPOSAL = "d37e80a8acfa8de8151a287241f48f205c21da70"
SOURCE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}"
CHECKPOINT_KEY = "cabinet_ir_recommendation_hosts"
IMPLEMENTATION_PATHS = {
    "apps/linux_jack_host.cpp",
    "apps/linux_jack_host_control.hpp",
    "apps/windows_preset_host.cpp",
    "scripts/test_windows_preset_host.py",
    "tests/test_linux_jack_host_control.cpp",
}

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Cabinet IR recommendation host controls",
    "source_revision": {
        "branch": "main",
        "commit": TONEGRID_MAIN,
        "tree": TONEGRID_TREE,
        "verified_at": DATE,
    },
    "feature": (
        "Give Windows and Linux preset hosts local exact-NAM-hash to Cabinet-IR-hash "
        "recommendations and a global lock, then attach an unlocked match to the "
        "candidate before one existing prepared graph handoff."
    ),
    "project_controls": {
        "windows": (
            "The Windows WASAPI host defaults to %LOCALAPPDATA%/Multifx/"
            "cabinet-ir-recommendations.json, accepts --cabinet-ir-recommendations FILE, "
            "and supports c (remember the active pair), l (toggle the persisted lock), "
            "and --cabinet-ir-lock on|off. Exact-hash recommendations are considered "
            "at initial preset load, NAM selection, preset recall, base/scene change, "
            "and MIDI Program Change. Manual i selection bypasses the automatic lock."
        ),
        "linux": (
            "The Linux JACK host defaults to XDG_CONFIG_HOME/multifx/"
            "cabinet-ir-recommendations.json or HOME/.config/multifx/"
            "cabinet-ir-recommendations.json and accepts "
            "--cabinet-ir-recommendations-file FILE. Live `cabinet remember "
            "<NAM-STAGE-ID>` records the current exact pair; `cabinet lock on|off` "
            "persists the global lock. Startup, NAM, MIDI Program Change, base, and "
            "scene changes can resolve an unlocked exact-hash match. Manual `cabinet "
            "next` remains available while locked."
        ),
        "identity_and_failure": (
            "Automatic lookup requires a complete noncached Cabinet IR scan and one "
            "valid configured NAM stage/model AssetRef hash. Missing, ambiguous, stale, "
            "or unmatched references do not replace the active selection. If an exact "
            "match cannot be packaged, the requested live transition is rejected and "
            "active audio remains unchanged. Invalid preference files are preserved."
        ),
        "transition": (
            "The recommendation is attached to the candidate document before one call "
            "to the existing prepared graph transition. Preference work and asset "
            "packaging stay on the control thread."
        ),
    },
    "verification": {
        "windows": (
            "make -s windows-cross-build test-windows-preset-host passes the MinGW "
            "cross-build and isolated Wine CLI smoke. The smoke checks recommendation "
            "option validation, persisted lock on/off across processes, and preservation "
            "of an invalid preference file. It does not simulate a physical Windows "
            "audio device."
        ),
        "linux": (
            "make -s test-linux-jack-host test-linux-jack-preset-graph "
            "test-linux-jack-nam-library passes 13/13 host/control tests, the "
            "prerecorded Guitar-TECHS prepared-graph regression (1/1), and the NAM "
            "CLI suite (4/4). The graph regression reports zero callback allocations "
            "and zero deadline misses; it exercises the existing prepared Cabinet "
            "handoff, not a physical JACK/PipeWire route."
        ),
        "native_store_and_attachment": (
            "make -s test-cabinet-ir-library-native "
            "test-cabinet-ir-preset-attachment test-preset-graph-cabinet-ir passes "
            "the exact-hash store, transactional attachment, and prepared Cabinet "
            "graph regression."
        ),
        "audio_boundary": (
            "The host recommendation/control path adds 0% audio-callback DSP, no "
            "effect state or audio buffer, no additional endpoint or inter-effect "
            "conversion, and no fixed latency. It preserves the shared Float32 chain: "
            "decode once at ingress, run all effects in Float32, encode once at egress."
        ),
        "not_verified": (
            "Asset-bearing automatic selection through live Windows WASAPI/Linux JACK "
            "devices, transition-overlap CPU, physical endpoint behavior, and human "
            "listening remain unverified. Existing graph regressions do not isolate "
            "the recommendation lookup as a separate DSP stage."
        ),
    },
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"{SOURCE}/Source/Content/Cabinets/CabinetFolders.h",
            f"{SOURCE}/Source/Content/Cabinets/CabinetBrowser.h",
            f"{SOURCE}/Source/CabinetState.h",
        ]
    },
    "qualification": (
        "This publishes project-authored Windows/Linux command-line and control-key "
        "routes, not complete GUI or Android parity and not verified physical playback. "
        "The pinned ToneGrid application code is AGPL-3.0-only; third-party content "
        "has separate terms. No ToneGrid source or assets were copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Windows and Linux exact-hash Cabinet IR recommendation and lock host routes "
        f"were published in {IMPLEMENTATION_COMMIT} on upstream main. Host, native "
        "store/attachment, prepared graph, and documentation checks pass. Complete "
        "asset-bearing live-host playback, graphical picker/state workflows, Android "
        "integration, overlap CPU/memory measurements, and physical listening remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def validate_state(source: dict[str, object]) -> dict[str, object]:
    for key in ("current_checkpoint", "latest_audit"):
        value = source.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before recording this checkpoint")
    if source.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("the active research checkpoint base changed")
    if not isinstance(source.get("next_research"), list) or len(source["next_research"]) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = source.get(key)
        if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
            raise ValueError(f"{key} must remain a list of checkpoint objects")
    matches = [
        item for item in source["completed_checkpoints"]
        if item.get("name") == ROADMAP_NAME
    ]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid source-adoption roadmap")
    roadmap = matches[0]
    inventory = roadmap.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != TONEGRID_MAIN:
        raise ValueError("the pinned ToneGrid main inventory changed; re-audit it")
    if inventory.get("tree") != TONEGRID_TREE:
        raise ValueError("the pinned ToneGrid source tree changed; re-audit it")
    branches = inventory.get("branch_snapshots")
    expected_branches = {
        "main": TONEGRID_MAIN,
        "feature/bassv1": TONEGRID_BASS,
        "feature/multiband_compressor": TONEGRID_MBC_PROPOSAL,
    }
    if not isinstance(branches, dict):
        raise ValueError("ToneGrid branch snapshots are missing")
    for name, revision in expected_branches.items():
        branch = branches.get(name)
        if not isinstance(branch, dict) or branch.get("revision") != revision:
            raise ValueError(f"ToneGrid {name} source pin changed; re-audit it")
    if not isinstance(roadmap.get("verification"), dict) or not isinstance(roadmap.get("remaining"), list):
        raise ValueError("ToneGrid roadmap verification or remaining list is missing")
    return roadmap


def has_record(source: dict[str, object]) -> bool:
    roadmap = validate_state(source)
    found: list[bool] = []
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        matches = [item for item in source[key] if item.get("name") == NAME]
        if len(matches) > 1:
            raise ValueError(f"duplicate {NAME} records found in {key}")
        if matches and matches[0] != RECORD:
            raise ValueError(f"existing {NAME} record differs in {key}")
        found.append(bool(matches))
    if any(found) and not all(found):
        raise ValueError("the host recommendation record is missing from one checkpoint list")
    if any(found):
        if roadmap["verification"].get(CHECKPOINT_KEY) != RECORD["status"]:
            raise ValueError("roadmap host recommendation status differs from its record")
        return True
    if CHECKPOINT_KEY in roadmap["verification"]:
        raise ValueError("roadmap host recommendation status has no matching record")
    return False


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    roadmap = validate_state(source)
    if has_record(source):
        return copy.deepcopy(source)
    result = copy.deepcopy(source)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        result[key].insert(0, copy.deepcopy(RECORD))
    updated_roadmap = next(
        item for item in result["completed_checkpoints"]
        if item.get("name") == ROADMAP_NAME
    )
    updated_roadmap["verification"][CHECKPOINT_KEY] = RECORD["status"]
    result["updated"] = DATE
    return result


def require_published_implementation() -> None:
    if not re.fullmatch(r"[0-9a-f]{40}", IMPLEMENTATION_COMMIT):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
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
    changed = set(git("show", "--format=", "--name-only", IMPLEMENTATION_COMMIT).splitlines())
    if not IMPLEMENTATION_PATHS.issubset(changed):
        raise ValueError("published implementation commit is missing required paths")
    if any(path.startswith(".github/workflows/") for path in changed):
        raise ValueError("implementation commit unexpectedly changes a workflow")


def write_atomic(updated: dict[str, object]) -> None:
    payload = json.dumps(updated, ensure_ascii=False, indent=2) + "\n"
    descriptor, name = tempfile.mkstemp(
        prefix=f".{STATE_PATH.name}.", suffix=".tmp", dir=STATE_PATH.parent
    )
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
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
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if action == "plan":
        planned = build_updated_state(current)
        print(f"Record: {NAME}")
        print(f"Implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"Completed checkpoints: {len(planned['completed_checkpoints'])}")
        print(f"Active goal checkpoints: {len(planned['active_goal_checkpoints'])}")
        print("Both research cursors and all 19 independent queued items are preserved.")
        return 0
    require_published_implementation()
    if action == "verify":
        if not has_record(current):
            raise ValueError("published Cabinet IR host recommendation record is not applied")
        print("Verified published Windows/Linux Cabinet IR recommendation host checkpoint.")
        print(f"Completed checkpoints: {len(current['completed_checkpoints'])}; queued research: 19.")
        return 0
    updated = build_updated_state(current)
    if updated == current:
        print("Cabinet IR host recommendation checkpoint is already applied; no state changed.")
        return 0
    write_atomic(updated)
    print("Applied guarded Windows/Linux Cabinet IR host recommendation record.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Cabinet IR host recommendation checkpoint failed: {error}")
        raise SystemExit(1)
