#!/usr/bin/env python3
"""Record the published Windows Cabinet IR library host checkpoint."""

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
NAME = "ToneGrid source adoption — Windows Cabinet IR host selection"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
TONEGRID_BASS = "a148f8d77df108d98e5be14ebc354c0a29e05820"
TONEGRID_MBC_PROPOSAL = "d37e80a8acfa8de8151a287241f48f205c21da70"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}"
CHECKPOINT_KEY = "windows_cabinet_ir_host"
IMPLEMENTATION_PATHS = {
    "CMakeLists.txt",
    "PROJECT_REQUIREMENTS.md",
    "README.md",
    "apps/windows_preset_host.cpp",
    "include/tabletfx/audio/cabinet_ir_preset_attachment.hpp",
    "src/audio/cabinet_ir_preset_attachment.cpp",
    "tests/test_cabinet_ir_preset_attachment.cpp",
}


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    status = (
        f"Implementation commit {commit} is published and verified on upstream main. "
        "The Windows WASAPI preset host lists a fresh user/factory Cabinet IR scan, "
        "accepts an explicit collection plus safe relative path for startup selection, "
        "and cycles the startup snapshot with the i control. Each attachment rechecks "
        "the source path and exact bytes, packages the exact-hash asset, and prepares "
        "the next graph off callback before the existing 256-frame sample-counted "
        "handoff. Traversal and collection mismatches reject without preset or asset "
        "mutation. Focused attachment, prepared graph, WASAPI graph, and host-support "
        "tests pass, and the MinGW Windows host builds and links. Physical Windows "
        "filesystem/audio behavior remains unverified."
    )
    return {
        "name": NAME,
        "date": DATE,
        "category": "Cabinet IR host selection",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "verified_at": DATE,
        },
        "feature": (
            "Expose the native Cabinet IR user/factory library in the Windows preset "
            "host through listing, startup selection, and live prepared-graph switching."
        ),
        "project_controls": {
            "listing": (
                "--list-cabinet-irs performs a fresh scan, prints collection-relative "
                "paths, SHA-256, audio metadata, provenance status, and license, and "
                "does not start WASAPI."
            ),
            "selection": (
                "--cabinet-ir-select user|factory RELATIVE_PATH selects the exact "
                "collection entry at startup. The i control cycles entries from the "
                "startup scan while playback runs. Each attachment rechecks source "
                "path and bytes before packaging; missing/changed sources and invalid "
                "selections leave the active graph unchanged."
            ),
            "transition": (
                "Packaging and graph preparation run on the control thread and use the "
                "existing 256-frame sample-counted graph handoff."
            ),
        },
        "verification": {
            "native_selection": (
                "make -s test-cabinet-ir-preset-attachment passes exact collection and "
                "relative-path resolution, exact-hash packaging, traversal rejection, "
                "wrong-collection rejection, unchanged-document failure behavior, and "
                "prepared audible graph transition."
            ),
            "graph_and_host": (
                "make -s test-preset-graph-cabinet-ir, "
                "test-wasapi-preset-graph-processor, and "
                "test-windows-preset-host-support pass; Windows host support is 8/8."
            ),
            "windows_build": (
                "make -s windows-cross-build compiles and links "
                "tabletfx_windows_preset_host.exe with x86_64 MinGW. It does not verify "
                "physical Windows filesystem, WASAPI playback, or interactive controls."
            ),
            "audio_boundary": (
                "The selector adds 0% callback DSP, no processor state, audio buffer, "
                "PCM conversion, endpoint ADC/DAC work, or fixed latency. Cabinet "
                "processing remains in the shared Float32 chain."
            ),
            "known_memory": (
                "The prepared attachment integration test reports 2,865 B active plus "
                "470,514 B pending known graph memory, 473,379 B combined. Allocation "
                "metadata and runtime overhead are excluded."
            ),
            "unmeasured": (
                "Prepared graph-transition CPU overlap, Windows device timing, and "
                "physical playback/listening are unmeasured."
            ),
        },
        "remaining": [
            "Add native and Linux host selection/restore routes and integrate Cabinet IR selection with Android.",
            "Verify asset-bearing Windows/Linux live playback and physical Windows/Android device behavior.",
            "Measure prepared graph-transition overlap CPU and memory, then perform physical listening checks.",
        ],
        "official_sources": {
            "urls": [
                f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
                f"{SOURCE_BASE}/Source/Content/Cabinets/CabinetFolders.h",
                f"{SOURCE_BASE}/Source/Content/Cabinets/CabinetProcessor.h",
                f"{SOURCE_BASE}/Source/Content/Cabinets/CabinetBrowser.h",
            ]
        },
        "qualification": (
            "This is a project-authored Windows command-line/control-key host route, "
            "not a native file dialog or complete ToneGrid Cabinet workflow. The "
            "source pin is public ToneGrid main; code and assets were not copied. "
            "ToneGrid source is AGPL-3.0-only and third-party content keeps separate terms."
        ),
        "implementation_commit": commit,
        "status": status,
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
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = source.get(key)
        if not isinstance(records, list) or any(not isinstance(x, dict) for x in records):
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
    expected = {
        "main": TONEGRID_MAIN,
        "feature/bassv1": TONEGRID_BASS,
        "feature/multiband_compressor": TONEGRID_MBC_PROPOSAL,
    }
    if not isinstance(branches, dict):
        raise ValueError("ToneGrid branch snapshots are missing")
    for name, revision in expected.items():
        value = branches.get(name)
        if not isinstance(value, dict) or value.get("revision") != revision:
            raise ValueError(f"ToneGrid {name} source pin changed; re-audit it")
    verification = roadmap.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification is missing")
    return roadmap


def require_published_implementation(commit: str) -> None:
    checkpoint(commit)
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and verify the published main commit before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    changed = set(git("show", "--format=", "--name-only", commit).splitlines())
    if not IMPLEMENTATION_PATHS.issubset(changed):
        raise ValueError("published implementation commit is missing required paths")
    if any(path.startswith(".github/workflows/") for path in changed):
        raise ValueError("implementation commit unexpectedly changes a workflow")


def has_record(source: dict[str, object], commit: str) -> bool:
    expected = checkpoint(commit)
    roadmap = validate_state(source)
    found: list[bool] = []
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        matches = [item for item in source[key] if item.get("name") == NAME]
        if len(matches) > 1:
            raise ValueError(f"duplicate {NAME} records found in {key}")
        if matches and matches[0] != expected:
            raise ValueError(f"existing {NAME} record differs in {key}")
        found.append(bool(matches))
    if any(found) and not all(found):
        raise ValueError("Windows Cabinet IR record is missing from one checkpoint list")
    if not any(found):
        if CHECKPOINT_KEY in roadmap["verification"]:
            raise ValueError("Windows Cabinet IR roadmap status has no matching record")
        return False
    if roadmap["verification"].get(CHECKPOINT_KEY) != expected["status"]:
        raise ValueError("Windows Cabinet IR roadmap verification differs")
    return True


def build_updated_state(source: dict[str, object], commit: str) -> dict[str, object]:
    roadmap = validate_state(source)
    if has_record(source, commit):
        return copy.deepcopy(source)
    result = copy.deepcopy(source)
    updated_roadmap = validate_state(result)
    verification = updated_roadmap["verification"]
    if CHECKPOINT_KEY in verification:
        raise ValueError(f"{CHECKPOINT_KEY} already exists with different content")
    record = checkpoint(commit)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        result[key].insert(0, copy.deepcopy(record))
    updated_roadmap["verification"][CHECKPOINT_KEY] = record["status"]
    result["updated"] = DATE
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    parser.add_argument("implementation_commit")
    args = parser.parse_args()
    require_published_implementation(args.implementation_commit)
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_state(state)
    if args.action == "verify":
        if not has_record(state, args.implementation_commit):
            raise ValueError("published Windows Cabinet IR checkpoint is not applied")
        print(
            "Verified published Windows Cabinet IR host checkpoint; "
            f"completed={len(state['completed_checkpoints'])}, "
            f"queue={len(state['next_research'])}, independent cursors preserved."
        )
        return 0
    updated = build_updated_state(state, args.implementation_commit)
    if updated == state:
        print("Windows Cabinet IR checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {args.implementation_commit}")
        print(
            "will add one checkpoint to completed_checkpoints and "
            "active_goal_checkpoints"
        )
        print(f"will update only roadmap verification.{CHECKPOINT_KEY}")
        print("will preserve the pinned source, both cursors, and all 19 queued items")
        return 0
    write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
    print("Applied guarded Windows Cabinet IR ledger; run verify before commit.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Windows Cabinet IR checkpoint failed: {error}")
        raise SystemExit(1)
