#!/usr/bin/env python3
"""Record the published native Cabinet IR preset-attachment checkpoint."""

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
NAME = "ToneGrid-inspired native Cabinet IR preset attachment"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
IMPLEMENTATION_COMMIT = "c9b750721625c556e56e76cb8f6adb51afc200b6"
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
        "Attach one selected entry from a complete fresh native Cabinet IR scan "
        "to the existing Cabinet IR preset stage using its exact-hash AssetRef."
    ),
    "project_controls": {
        "source": (
            "Reject incomplete or persistent-cache-only snapshots and entries not "
            "present in the supplied fresh snapshot. The existing package API then "
            "rechecks source path safety, bytes, SHA-256, WAV metadata, and provenance."
        ),
        "association": (
            "Require exactly one existing cabinet-ir stage and exactly one asset-valued "
            "ir parameter. Update its base value and every scene override for the same "
            "stage, while preserving unrelated settings and stages."
        ),
        "transaction": (
            "Validate the original and candidate documents before packaging and commit "
            "the candidate only after exact-hash packaging succeeds. Missing or "
            "ambiguous stages, malformed parameters, changed assets, ID collisions, "
            "and asset-capacity failure leave the document unchanged."
        ),
    },
    "verification": {
        "native": (
            "make -s test-cabinet-ir-preset-attachment passes base/scene association, "
            "preservation of unrelated settings, exact-byte packaging, repeated-use "
            "reuse, JSON round-trip, stale-cache and changed-file rejection, missing "
            "and ambiguous stage rejection, malformed parameter rejection, content-ID "
            "collision rejection, and full asset-capacity rejection."
        ),
        "audio_graph": (
            "The focused integration test prepares and switches the attached IR through "
            "PresetGraphRuntime at 48 kHz stereo / 128 frames. All eight callbacks are "
            "finite and audible; maximum adjacent-sample change is below 0.1. The "
            "existing test-preset-graph-cabinet-ir regression also passes."
        ),
        "known_transition_memory": (
            "The attachment integration test reports 2,865 B active and 470,514 B "
            "pending known graph memory (473,379 B combined) while the graph is prepared. "
            "This excludes allocator metadata and external runtime overhead."
        ),
        "windows": (
            "make -s windows-cross-build compiles and links the portable attachment "
            "implementation with x86_64 MinGW; Windows filesystem and WASAPI runtime "
            "behavior are not claimed as tested."
        ),
        "audio_boundary": (
            "0% additional audio-callback DSP; no effect processor, audio state, buffer, "
            "PCM conversion, endpoint ADC/DAC work, or fixed latency is added. Scan, "
            "hash, packaging, and document validation stay on the control thread."
        ),
        "documentation": (
            "make -s test-docs passes with 326 source requirements / 354 tracked rows. "
            "make -s research-verify and git diff --check pass after this ledger update."
        ),
        "unmeasured": (
            "Cabinet DSP callback CPU is unchanged by this attachment helper. CPU for "
            "the active Cabinet graph and prepared graph-transition overlap was not "
            "measured in this checkpoint."
        ),
    },
    "remaining": [
        "Add native/Windows/Linux Cabinet library picker, restore, recommendation, lock, and bypass host routes.",
        "Verify asset-bearing Windows/Linux live-host playback and integrate the full Cabinet workflow with Android.",
        "Measure prepared graph-transition overlap CPU on supported hosts and perform physical playback/listening checks.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"{SOURCE}/Source/Content/Cabinets/CabinetFolders.h",
            f"{SOURCE}/Source/Content/Cabinets/CabinetProcessor.h",
            f"{SOURCE}/Source/Content/Cabinets/CabinetState.h",
            f"{SOURCE}/Source/Content/Cabinets/CabinetBrowser.h",
        ]
    },
    "qualification": (
        "This is a project-authored native preset association helper, not the full "
        "Cabinet library UI or ToneGrid parity. The public ToneGrid source main remains "
        f"{TONEGRID_MAIN}; {TONEGRID_BASS} is unmerged feature/bassv1 and "
        f"{TONEGRID_MBC_PROPOSAL} is a separate proposal-only branch. ToneGrid code "
        "is AGPL-3.0-only, and third-party captures, IRs, presets, and media retain "
        "separate terms. No ToneGrid code or assets were copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"The native transactional Cabinet IR preset attachment is published in "
        f"{IMPLEMENTATION_COMMIT} on upstream main. Native exact-hash/document/scene "
        "tests, prepared-graph continuity and overlap-memory reporting, existing "
        "Cabinet library and graph regressions, MinGW compilation, documentation, and "
        "repository checks pass. User-facing native/Windows/Linux selection, Android "
        "integration, graph-overlap CPU timing, and physical playback remain open."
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
        item for item in source["completed_checkpoints"]
        if item.get("name") == ROADMAP_NAME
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


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_state(source)
    updated = copy.deepcopy(source)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = updated[key]
        matches = [item for item in records if item.get("name") == NAME]
        if len(matches) > 1:
            raise ValueError(f"duplicate {NAME} records found")
        if matches and matches[0] != RECORD:
            raise ValueError(f"existing {NAME} record differs; inspect it")
        if not matches:
            records.insert(0, copy.deepcopy(RECORD))
    updated["updated"] = DATE
    return updated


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
        print("Recorded native Cabinet IR preset attachment in research-state.json.")
        return 0

    verified = build_updated_state(current)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        expected = [item for item in verified[key] if item.get("name") == NAME]
        actual = [item for item in current[key] if item.get("name") == NAME]
        if actual != expected:
            raise ValueError(f"{NAME} is not recorded exactly once in {key}")
    print(f"Verified {NAME} in both checkpoint lists.")
    print("Current checkpoint, both cursors, and all 19 independent queued items are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
