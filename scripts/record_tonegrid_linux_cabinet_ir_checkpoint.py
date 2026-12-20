#!/usr/bin/env python3
"""Record the published Linux JACK Cabinet IR host checkpoint safely."""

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
NAME = "ToneGrid source adoption — Linux JACK Cabinet IR host selection"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
TONEGRID_BASS = "a148f8d77df108d98e5be14ebc354c0a29e05820"
TONEGRID_MBC_PROPOSAL = "d37e80a8acfa8de8151a287241f48f205c21da70"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}"
CHECKPOINT_KEY = "linux_cabinet_ir_host"
IMPLEMENTATION_PATHS = {
    "apps/linux_jack_host.cpp",
    "apps/linux_jack_host_control.hpp",
    "apps/linux_jack_preset_host_support.hpp",
    "cmake/LinuxJackHost.cmake",
    "scripts/linux_jack_host.py",
    "tests/test_linux_jack_host_control.cpp",
    "tests/test_linux_jack_preset_graph_bridge.cpp",
}
REMAINING_ITEM = (
    "Complete Cabinet IR host parity beyond the published browser preferences and "
    "Windows/Linux CLI routes: native and desktop graphical picker/state flows, "
    "Android app integration, asset-bearing live-host playback, and measured "
    "transition-overlap CPU/memory plus physical listening checks."
)


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    status = (
        f"Implementation commit {commit} is published and verified on upstream main. "
        "The Linux JACK preset CLI lists a fresh user/factory Cabinet IR scan without "
        "opening JACK, accepts an explicit collection plus safe relative path for "
        "startup selection, and cycles the scan with `cabinet next`. Live selection "
        "starts from the saved base document, keeps the active named scene, updates "
        "the base and every scene IR reference, and requests the existing prepared "
        "sample-counted graph handoff. The test-only generated IR selection and local "
        "prerecorded Guitar-TECHS stereo DI regression report 491792 B settled graph, "
        "962620 B prepared overlap, zero callback allocations, and maximum adjacent "
        "sample step 0.00912251. Selection adds 0% callback DSP; Cabinet transition "
        "overlap CPU was not isolated. Physical JACK/PipeWire playback and listening "
        "remain unverified."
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
            "Expose the project-authored native Cabinet IR user/factory library in "
            "the Linux JACK saved-preset host through listing, startup selection, "
            "and live prepared-graph switching."
        ),
        "project_controls": {
            "listing": (
                "--list-cabinet-irs scans configured user/factory roots and prints "
                "collection-relative paths and validated sample rate, channel, and "
                "frame metadata before any JACK connection."
            ),
            "startup_selection": (
                "--cabinet-ir-select user|factory RELATIVE_PATH requires --preset "
                "and resolves only against a complete fresh scan. The native attach "
                "helper rechecks source identity/bytes and packages the exact-hash "
                "asset under the preset root before graph preparation."
            ),
            "live_selection": (
                "The stdin command `cabinet next` cycles the startup scan. It begins "
                "from the saved base document, preserves the currently active scene, "
                "updates the base plus every scene Cabinet IR reference, and uses the "
                "existing prepared graph handoff. Rejected selection leaves the "
                "active graph and preset unchanged."
            ),
        },
        "verification": {
            "linux_host": (
                "make -s test-linux-jack-host passes all 13 CLI/control tests, "
                "including list-without-JACK and selection-requires-preset cases."
            ),
            "prerecorded_guitar_graph": (
                "make -s test-linux-jack-preset-graph passes its local prerecorded "
                "48 kHz stereo Guitar-TECHS DI Cabinet selection regression with two "
                "generated temporary mono IR WAVs. It checks scene preservation, "
                "base and all scene references, rejected-selection rollback, finite "
                "audible output, zero callback allocations, and the prepared handoff."
            ),
            "known_graph_memory": (
                "The Cabinet handoff regression reports 491792 B settled graph, "
                "962620 B prepared old/new overlap, and 492244 B after reclaim. "
                "Allocator metadata and external runtime memory are excluded."
            ),
            "sample_continuity": (
                "Across the Cabinet handoff regression, maximum adjacent output "
                "sample step is 0.00912251; no callback allocation or silent test "
                "block is observed. This automated regression does not replace "
                "physical playback or listening."
            ),
            "audio_boundary": (
                "The selection control adds 0% audio-callback DSP and no processor, "
                "audio buffer, PCM conversion, endpoint ADC/DAC work, or fixed "
                "latency. The existing graph continues to decode once at input, run "
                "effects in shared Float32, and encode once at final output."
            ),
            "unmeasured": (
                "Cabinet graph-transition overlap CPU was not isolated by this "
                "checkpoint. Physical JACK/PipeWire server/device playback, "
                "endpoint continuity, and human listening remain unverified."
            ),
        },
        "remaining": [REMAINING_ITEM],
        "official_sources": {
            "urls": [
                f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
                f"{SOURCE_BASE}/Source/Content/Cabinets/CabinetFolders.h",
                f"{SOURCE_BASE}/Source/Content/Cabinets/CabinetProcessor.h",
                f"{SOURCE_BASE}/Source/Content/Cabinets/CabinetState.h",
                f"{SOURCE_BASE}/Source/Content/Cabinets/CabinetBrowser.h",
            ]
        },
        "qualification": (
            "This is a project-authored Linux JACK command-line host route, not a "
            "graphical file picker or complete ToneGrid Cabinet workflow. ToneGrid "
            "main is pinned to the verified public source revision; no source code, "
            "IRs, captures, or other assets were copied. ToneGrid application source "
            "is AGPL-3.0-only and third-party content keeps separate terms."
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
    if not isinstance(roadmap.get("verification"), dict):
        raise ValueError("ToneGrid roadmap verification is missing")
    if not isinstance(roadmap.get("remaining"), list):
        raise ValueError("ToneGrid roadmap remaining list is missing")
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
        raise ValueError("Linux Cabinet IR record is missing from one checkpoint list")
    if not any(found):
        if CHECKPOINT_KEY in roadmap["verification"]:
            raise ValueError("Linux Cabinet IR roadmap status has no matching record")
        return False
    if roadmap["verification"].get(CHECKPOINT_KEY) != expected["status"]:
        raise ValueError("Linux Cabinet IR roadmap verification differs")
    if REMAINING_ITEM not in roadmap["remaining"]:
        raise ValueError("Cabinet IR roadmap remaining item is missing")
    return True


def build_updated_state(source: dict[str, object], commit: str) -> dict[str, object]:
    roadmap = validate_state(source)
    if has_record(source, commit):
        return copy.deepcopy(source)
    result = copy.deepcopy(source)
    updated_roadmap = validate_state(result)
    if CHECKPOINT_KEY in updated_roadmap["verification"]:
        raise ValueError(f"{CHECKPOINT_KEY} already exists with different content")
    record = checkpoint(commit)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        result[key].insert(0, copy.deepcopy(record))
    updated_roadmap["verification"][CHECKPOINT_KEY] = record["status"]
    if REMAINING_ITEM not in updated_roadmap["remaining"]:
        updated_roadmap["remaining"].append(REMAINING_ITEM)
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
            raise ValueError("published Linux Cabinet IR checkpoint is not applied")
        print(
            "Verified published Linux JACK Cabinet IR host checkpoint; "
            f"completed={len(state['completed_checkpoints'])}, "
            f"queue={len(state['next_research'])}, independent cursors preserved."
        )
        return 0
    updated = build_updated_state(state, args.implementation_commit)
    if updated == state:
        print("Linux Cabinet IR checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {args.implementation_commit}")
        print("will add one Linux host record to both checkpoint lists")
        print(f"will update only roadmap verification.{CHECKPOINT_KEY}")
        print("will add one explicit remaining Cabinet workflow item")
        print("will preserve the pinned source, both cursors, and all 19 queued items")
        return 0
    write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
    print("Applied guarded Linux Cabinet IR ledger; run verify before commit.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Linux Cabinet IR checkpoint failed: {error}")
        raise SystemExit(1)
