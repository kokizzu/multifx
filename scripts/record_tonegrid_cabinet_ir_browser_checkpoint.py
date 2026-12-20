#!/usr/bin/env python3
"""Record the published browser Cabinet IR recommendation/lock/bypass slice."""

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
NAME = "ToneGrid-inspired browser Cabinet IR recommendations and preferences"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
IMPLEMENTATION_COMMIT = "46ad579152f4923617bf0fe9bb2f9417dfecc543"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
TONEGRID_BASS = "a148f8d77df108d98e5be14ebc354c0a29e05820"
TONEGRID_MBC_PROPOSAL = "d37e80a8acfa8de8151a287241f48f205c21da70"
SOURCE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}"

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser Cabinet IR recommendation and effect preferences",
    "source_revision": {
        "branch": "main",
        "commit": TONEGRID_MAIN,
        "tree": TONEGRID_TREE,
        "verified_at": DATE,
    },
    "feature": (
        "Add a browser-local exact-hash Cabinet IR recommendation for each loaded "
        "NAM model, a persisted selection lock, and a persisted Cabinet IR bypass "
        "control routed through the existing effect-switch path."
    ),
    "project_controls": {
        "recommendations": (
            "Store at most 64 full lowercase NAM SHA-256 to Cabinet IR SHA-256 "
            "recommendations in browser IndexedDB. The target IR must exist in the "
            "local library and pass exact-byte, hash, WAV, and index verification "
            "before assignment or automatic load."
        ),
        "lock": (
            "Persist a browser-local lock that suppresses automatic recommendation "
            "loads. Manual selection remains available while locked."
        ),
        "bypass": (
            "Persist bypass state and route changes through the existing effect 100 "
            "checkbox event and its sample-counted graph transition."
        ),
        "portability": (
            "Recommendation, lock, and bypass settings are browser-local; they are "
            "excluded from portable preset/share data."
        ),
    },
    "verification": {
        "browser_library": (
            "make -s test-cabinet-ir-library-browser passes ten HeadlessChrome checks "
            "for import/integrity, exact NAM-hash assignment and automatic load, "
            "lock, bypass, reload persistence, forget cleanup, and zero network or "
            "audio-device requests."
        ),
        "local_guitar": (
            "make -s web-test-cabinet-ir-library passes browser/WASM Cabinet IR "
            "library tests and HeadlessChrome Play/capture with the existing local "
            "prerecorded Guitar-TECHS stereo DI. Loading while playing is rejected "
            "without stopping playback or changing the active IR or bypass."
        ),
        "switch_continuity": (
            "make -s web-test-effect-switch-continuity-cached passes on the local "
            "prerecorded guitar with a 256-frame effect transition, no AudioWorklet "
            "restart, audible output, and stable chain/WASM memory. The preference "
            "UI reuses that existing effect event path; the test is not a physical "
            "device or dedicated callback-CPU benchmark for this control."
        ),
        "audio_boundary": (
            "0% audio-callback DSP; no effect-state or audio-buffer allocation, "
            "PCM conversion, endpoint ADC/DAC work, or algorithmic latency is added. "
            "The existing shared Float32 graph and prepared effect transition remain."
        ),
        "resource_measurement": (
            "The recommendation map is bounded to 64 model hashes. IndexedDB/hash "
            "control-thread CPU and peak browser memory are unmeasured; no work is "
            "performed in the audio callback."
        ),
    },
    "remaining": [
        "Implement native, Windows, Linux, and Android Cabinet IR selection, restore, recommendations, lock, and bypass UI/state routes.",
        "Exercise asset-bearing live-host playback and measure prepared graph-transition overlap CPU/memory on supported hosts.",
        "Run physical playback/listening and target-device checks.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"{SOURCE}/Source/Content/Cabinets/CabinetProcessor.h",
            f"{SOURCE}/Source/Content/Cabinets/CabinetState.h",
            f"{SOURCE}/Source/Content/Cabinets/CabinetBrowser.h",
        ]
    },
    "qualification": (
        "This is the browser-local recommendation, lock, and bypass slice, not a "
        "complete native or cross-platform Cabinet IR workflow or ToneGrid parity. "
        f"The public ToneGrid main pin is {TONEGRID_MAIN}; {TONEGRID_BASS} is unmerged "
        f"feature/bassv1 and {TONEGRID_MBC_PROPOSAL} is a separate proposal-only branch. "
        "ToneGrid application code is AGPL-3.0-only and third-party content has "
        "separate terms. No ToneGrid code or assets were copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Browser-local Cabinet IR exact-model recommendations, selection lock, "
        f"bypass persistence, and selection/restore were published in {IMPLEMENTATION_COMMIT} "
        "on upstream main. Ten browser checks, local-guitar WebAssembly playback, "
        "the existing gapless effect-switch regression, docs, and diff checks pass. "
        "Native/Windows/Linux/Android routes, transition overlap measurement, "
        "asset-bearing live-host tests, and physical listening remain open."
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
        print("The current checkpoint, both cursors, and all 19 independent research items are preserved.")
        return 0

    if stage == "apply":
        require_published_implementation()
        updated = build_updated_state(current)
        write_state_atomically(updated)
        print("Recorded browser Cabinet IR recommendations and preferences in research-state.json.")
        return 0

    validate_state(current)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        matches = [item for item in current[key] if item.get("name") == NAME]
        if matches != [RECORD]:
            raise ValueError(f"{NAME} is not recorded exactly once in {key}")
    print(f"Verified {NAME} in both checkpoint lists.")
    print("The current checkpoint, both cursors, and all 19 independent research items are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
