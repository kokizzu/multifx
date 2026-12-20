#!/usr/bin/env python3
"""Record the published native per-slot NAM library storage checkpoint."""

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
NAME = "ToneGrid source adoption — native per-slot NAM library storage"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
TONEGRID_BASS = "a148f8d77df108d98e5be14ebc354c0a29e05820"
TONEGRID_MBC_PROPOSAL = "d37e80a8acfa8de8151a287241f48f205c21da70"
CHECKPOINT_KEY = "user_pedal_library"
PREVIOUS_STATUS = (
    "The pinned Source/UserPedalLibrary.h behavior and platform boundary are "
    "recorded in README.md and source_inventory. Current exact-hash NAM A2 "
    "preset attachments are not treated as the separate per-slot user "
    "pedal-capture library."
)
IMPLEMENTATION_PATHS = {
    "CMakeLists.txt",
    "PROJECT_REQUIREMENTS.md",
    "README.md",
    "include/tabletfx/nam/model_library.hpp",
    "make/nam.mk",
    "src/nam/model_library.cpp",
    "tests/test_nam_model_library.cpp",
}


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    status = (
        f"Implementation commit {commit} is published and verified on upstream main. "
        "The native library provides nine per-slot collections with exact whole-file "
        "SHA-256 identities, a 32 MiB per-model limit, and 128-entry/512 MiB total "
        "bounds. Import, refresh, and slot/hash resolution validate explicit 48 kHz "
        "models against the supported mono NAM Core A2 runtime off callback. Bounded "
        "sidecars retain label and provenance; malformed, linked, missing, or changed "
        "models fail closed. Imports serialize cooperating cross-process API writers "
        "with an exclusive per-library lock; contention, unsafe lock paths, and unknown "
        "slot entries fail closed. Concurrent direct filesystem mutation is outside "
        "that lock and can still race path-based reads. Model bundles publish as a single "
        "hash-directory "
        "no-replace operation, and imports never overwrite existing content. Native "
        "library, inspector, runtime, preset-document, and graph tests pass, as does "
        "the MinGW Windows build. This adds 0% audio-callback DSP or conversion. "
        "The API does not yet provide pack import, board/preset assignment UI, "
        "interface-calibration sidecars, live replacement, or cross-host library UI."
    )
    return {
        "name": NAME,
        "date": DATE,
        "category": "NAM user library storage and validation",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "verified_at": DATE,
        },
        "feature": (
            "Add independently authored native storage, import, index refresh, and "
            "exact-hash resolution for local NAM models assigned to one of nine slots."
        ),
        "project_controls": {
            "storage": (
                "Each slot has its own content-addressed collection. A complete bundle "
                "contains the NAM document and bounded metadata/provenance sidecar, "
                "published together through a no-replace directory operation. Hard "
                "bounds are 32 MiB/model, 128 entries, and 512 MiB total."
            ),
            "validation": (
                "Import and resolution require an explicit 48000 Hz model rate and "
                "successful construction by the currently supported mono NAM Core A2 "
                "runtime. Hash, metadata, slot identity, and sidecar are rechecked; "
                "changed, missing, malformed, linked, and incomplete assets fail closed."
            ),
            "threading": (
                "Synchronous calls are control/worker-thread operations. Import and "
                "refresh also expose asynchronous wrappers. A scan candidate replaces "
                "the last-good snapshot only when traversal completes."
            ),
            "metadata_scope": (
                "The NAM document's own metadata is inspected; the sidecar stores a "
                "display label and provenance. Interface calibration profiles are not "
                "stored or assigned by this slice."
            ),
        },
        "verification": {
            "library_tests": (
                "make -s test-nam-model-library passes import, exact-hash resolution, "
                "same-byte reuse, independent slot assignment, strict explicit-48-kHz "
                "and mono A2 rejection, changed/missing-file rejection, asynchronous "
                "refresh, incomplete-scan preservation, no-replace directory collision, "
                "crash-left staged bytes/entries counting against configured bounds, "
                "cross-process lock contention and symlink rejection, and unknown-slot "
                "entry rejection."
            ),
            "regressions": (
                "make -s test-nam-model-inspector test-nam-model-runtime "
                "test-preset-document test-preset-graph-runtime passes."
            ),
            "windows_build": (
                "make -s windows-cross-build compiles and links "
                "tabletfx_nam_user_library with x86_64 MinGW. This does not claim "
                "physical Windows filesystem or WASAPI behavior."
            ),
            "audio_boundary": (
                "The library and validation APIs add 0% DSP callback work, no audio "
                "buffer or effect stage, no inter-effect conversion, and no fixed "
                "latency. Model inspection and runtime validation run off callback."
            ),
            "unmeasured": (
                "Import/refresh CPU and peak temporary NAM runtime memory are not "
                "benchmarked. Board assignment and live audio replacement are not "
                "implemented by this checkpoint."
            ),
        },
        "remaining": [
            "Prevent a same-user process that directly mutates library paths from racing path-based checks during refresh or resolution; API imports are cross-process serialized but external filesystem writers are not.",
            "Import multi-model packs transactionally and bind capture/interface calibration metadata to durable profiles.",
            "Assign resolved library models to saved native/browser graphs and expose per-slot library workflows in browser, Windows, Linux, and Android.",
            "Measure import/refresh CPU and peak memory for representative models; validate live replacement with existing no-gap handoffs on target devices.",
        ],
        "official_sources": {
            "urls": [
                f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
                f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/UserPedalLibrary.h",
            ]
        },
        "qualification": (
            "This is a partial project-authored native storage/validation API, not "
            "the full ToneGrid UserPedalLibrary or complete host/preset integration. "
            "The comparison uses pinned public main; ToneGrid source is AGPL-3.0-only, "
            "and no ToneGrid code, captures, or other licensed assets were copied. "
            "Imported `.nam` files remain user "
            "data and are not audio recordings or bundled presets."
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
        raise ValueError("NAM library record is missing from one checkpoint list")
    current_status = roadmap["verification"].get(CHECKPOINT_KEY)
    if not any(found):
        if current_status != PREVIOUS_STATUS:
            raise ValueError("NAM library roadmap status changed; inspect before applying")
        return False
    if current_status != expected["status"]:
        raise ValueError("NAM library roadmap verification differs")
    return True


def build_updated_state(source: dict[str, object], commit: str) -> dict[str, object]:
    roadmap = validate_state(source)
    if has_record(source, commit):
        return copy.deepcopy(source)
    result = copy.deepcopy(source)
    updated_roadmap = validate_state(result)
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
            raise ValueError("published native NAM library checkpoint is not applied")
        print(
            "Verified native NAM library checkpoint; "
            f"completed={len(state['completed_checkpoints'])}, "
            f"queue={len(state['next_research'])}, independent cursors preserved."
        )
        return 0
    updated = build_updated_state(state, args.implementation_commit)
    if updated == state:
        print("Native NAM library checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {args.implementation_commit}")
        print("will add one checkpoint to completed_checkpoints and active_goal_checkpoints")
        print(f"will update roadmap verification.{CHECKPOINT_KEY}")
        print("will preserve pinned source revisions, both cursors, and all 19 queued items")
        return 0
    write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
    print("Applied guarded native NAM library ledger; run verify before commit.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Native NAM library checkpoint failed: {error}")
        raise SystemExit(1)
