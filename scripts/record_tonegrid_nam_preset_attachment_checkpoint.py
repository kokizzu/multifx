#!/usr/bin/env python3
"""Record the published native user-NAM preset attachment checkpoint."""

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
NAME = "ToneGrid-inspired native NAM library preset attachment"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
IMPLEMENTATION_COMMIT = "f95d11b177b66a4043853b40040a84192b64d1d6"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
TONEGRID_BASS = "a148f8d77df108d98e5be14ebc354c0a29e05820"
TONEGRID_MBC_PROPOSAL = "d37e80a8acfa8de8151a287241f48f205c21da70"
PREVIOUS_LIBRARY_STATUS = (
    "Opt-in exact-hash NAM A2 model attachments exist for saved presets, but they "
    "are not a personal NAM pedal-capture library assignable per board slot."
)
LIBRARY_STATUS = (
    f"Native storage now provides nine bounded, content-addressed NAM A2 slots, and "
    f"the preset-assignment API is published in {IMPLEMENTATION_COMMIT}. It requires "
    "a complete fresh scan, re-resolves the selected slot/hash, packages exact bytes "
    "under the preset asset root without replacement, and transactionally updates an "
    "explicit existing NAM stage plus its scene model references. NAM v2 quality "
    "identity follows the new exact hash. This is native API coverage only: no user "
    "library or board-assignment UI, pack import, interface-calibration sidecar, or "
    "cross-host library workflow is claimed; one-active-NAM runtime limits remain."
)
LIBRARY_NEXT_STEP = (
    "Add user-facing per-slot import and assignment across supported browser, Windows, "
    "Linux, and Android paths; add transactional multi-model pack import and safe "
    "calibration/provenance metadata only where exact project requirements support it. "
    "Keep the one-active-NAM graph policy until representative combinations are measured."
)
PREVIOUS_LIBRARY_VERIFICATION = (
    "Implementation commit 70e9c18950308ab7b3e839955527724ec223f623 is published "
    "and verified on upstream main. The native library provides nine per-slot "
    "collections with exact whole-file SHA-256 identities, a 32 MiB per-model limit, "
    "and 128-entry/512 MiB total bounds. Import, refresh, and slot/hash resolution "
    "validate explicit 48 kHz models against the supported mono NAM Core A2 runtime "
    "off callback. Bounded sidecars retain label and provenance; malformed, linked, "
    "missing, or changed models fail closed. Imports serialize cooperating "
    "cross-process API writers with an exclusive per-library lock; contention, unsafe "
    "lock paths, and unknown slot entries fail closed. Concurrent direct filesystem "
    "mutation is outside that lock and can still race path-based reads. Model bundles "
    "publish as a single hash-directory no-replace operation, and imports never "
    "overwrite existing content. Native library, inspector, runtime, preset-document, "
    "and graph tests pass, as does the MinGW Windows build. This adds 0% audio-callback "
    "DSP or conversion. The API does not yet provide pack import, board/preset "
    "assignment UI, interface-calibration sidecars, live replacement, or cross-host "
    "library UI."
)
LIBRARY_VERIFICATION = (
    f"Native nine-slot NAM storage and transactional preset-stage attachment are "
    f"published; the attachment API is in {IMPLEMENTATION_COMMIT}. A fresh complete "
    "scan is re-resolved by slot/hash, exact bytes are copied under a preset asset root "
    "without replacement, and the explicit NAM stage plus all scene model references "
    "are updated. NAM v2 exact-hash quality identity follows the model. Five native "
    "NAM/preset targets and the local Guitar-TECHS prepared graph handoff regression "
    "pass; the x64 MinGW test target compiles and links. User-facing assignment, pack "
    "import, calibration sidecars, live replacement, and cross-host library UI remain "
    "open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "NAM user library to saved-preset association",
    "source_revision": {
        "branch": "main",
        "commit": TONEGRID_MAIN,
        "tree": TONEGRID_TREE,
        "verified_at": DATE,
    },
    "feature": (
        "Attach one fresh, hash-verified entry from the native per-slot user NAM "
        "library to an explicitly selected existing native NAM preset stage."
    ),
    "project_controls": {
        "selection": (
            "Require a complete fresh scan and an entry matching the scanned slot, "
            "relative path, and SHA-256. Re-resolve the slot/hash and read the exact "
            "bounded source bytes with no-follow final-file semantics before packaging."
        ),
        "assignment": (
            "Require an explicit existing `nam-amp` stage ID. Update its base model "
            "AssetRef and every existing scene model override for that stage while "
            "preserving other parameters, scenes, and stages. NAM v2 quality identity "
            "is synchronized to the new model hash; per-scene quality identity is "
            "not supported by the preset schema."
        ),
        "transaction": (
            "Validate the candidate preset before asset publication, then package the "
            "exact bytes as a content-addressed no-replace asset and commit the document "
            "only after packaging succeeds. Changed or linked sources, unsafe asset "
            "roots, invalid scans, missing stages, and rejected documents do not mutate "
            "the preset or publish a replacement asset."
        ),
        "threading": (
            "Scanning, re-resolution, hashing, file reads, asset packaging, and preset "
            "validation are control/worker-thread operations, never audio-callback work."
        ),
    },
    "verification": {
        "native": (
            "make -s test-nam-model-library test-nam-model-runtime test-preset-document "
            "test-preset-graph-runtime test-nam-model-library-preset-attachment passes. "
            "Coverage includes fresh selection, exact-byte packaging, repeated reuse, "
            "multiple NAM stages, base/all-scene model references, NAM v2 hash binding "
            "with a Lite scene choice, JSON round-trip, and stale/changed/traversal/link "
            "rejection without preset mutation."
        ),
        "prepared_audio_handoff": (
            "The focused local Guitar-TECHS stereo DI test prepares the attached graph "
            "off callback and requests it through the existing sample-counted graph "
            "switcher. Eight 128-frame blocks stay finite and audible, include outgoing "
            "and incoming output during transition, converge to an independently prepared "
            "NAM reference, keep adjacent sample steps below 1.0, and count zero callback "
            "allocations."
        ),
        "known_graph_memory": (
            "For the small checked-in test NAM fixture, the prepared handoff reports "
            "1,925 B active graph, 63,900 B pending graph, and 69,145 B combined known "
            "graph memory. This fixture measurement is not a bound for user models; "
            "peak memory for a maximum-size 32 MiB model and allocator/runtime overhead "
            "remain unmeasured."
        ),
        "windows": (
            "make -s windows-build-nam-model-library-preset-attachment compiles and "
            "links the Windows NAM attachment test with x86_64 MinGW. It does not run "
            "the Windows filesystem regression or claim physical WASAPI validation."
        ),
        "audio_boundary": (
            "The attachment API adds 0% incremental audio-callback DSP, no effect stage, "
            "audio buffer, fixed latency, or endpoint/inter-effect conversion. The "
            "existing one input decode, shared Float32 processing, final output encode, "
            "and prepared no-gap handoff remain unchanged. CPU for off-callback file "
            "packaging is not benchmarked."
        ),
    },
    "remaining": [
        "Expose native per-slot NAM library import and preset-stage assignment through browser, Windows, Linux, and Android user-facing flows.",
        "Add safe multi-model pack import and interface-calibration metadata without embedding licensed captures or mixing machine-local profiles into model sidecars.",
        "Measure representative NAM graph preparation/overlap memory and CPU before changing the one-active-engine limit; run manual listening and physical-device checks.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/UserPedalLibrary.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Effects/Pedalboard/PedalBoard.h",
        ]
    },
    "qualification": (
        "This project-authored native assignment API is a partial user-library "
        "workflow, not full ToneGrid library, board-slot, UI, or multi-model pack parity. "
        f"ToneGrid main remains {TONEGRID_MAIN}; {TONEGRID_BASS} is unmerged "
        "feature/bassv1 and "
        f"{TONEGRID_MBC_PROPOSAL} is a separate proposal-only branch. ToneGrid "
        "application code is AGPL-3.0-only and third-party captures/presets/media have "
        "separate terms. No ToneGrid code or content assets were copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"The native transactional NAM library-to-preset attachment is published in "
        f"{IMPLEMENTATION_COMMIT} on upstream main. Five native NAM/preset targets, "
        "local Guitar-TECHS prepared handoff regression, and targeted MinGW Windows "
        "test build pass. Small-fixture overlap is 69,145 B of known graph memory; "
        "attachment adds 0% callback DSP. User-facing library/assignment UI, pack import, "
        "calibration sidecars, representative maximum-model memory, and physical-device "
        "behavior remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def validate_state(source: dict[str, object]) -> dict[str, object]:
    for key in ("current_checkpoint", "latest_audit"):
        checkpoint = source.get(key)
        if not isinstance(checkpoint, dict) or checkpoint.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before recording this checkpoint")
    if source.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("the implementation checkpoint base changed")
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

    roads = [
        item for item in source["completed_checkpoints"]
        if item.get("name") == ROADMAP_NAME
    ]
    if len(roads) != 1:
        raise ValueError("expected exactly one ToneGrid feature adoption roadmap")
    roadmap = roads[0]
    inventory = roadmap.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != TONEGRID_MAIN:
        raise ValueError("the pinned ToneGrid main revision changed")
    if inventory.get("tree") != TONEGRID_TREE:
        raise ValueError("the pinned ToneGrid source tree changed")
    branches = inventory.get("branch_snapshots")
    expected = {
        "main": TONEGRID_MAIN,
        "feature/bassv1": TONEGRID_BASS,
        "feature/multiband_compressor": TONEGRID_MBC_PROPOSAL,
    }
    if not isinstance(branches, dict):
        raise ValueError("ToneGrid branch snapshots are missing")
    for name, revision in expected.items():
        branch = branches.get(name)
        if not isinstance(branch, dict) or branch.get("revision") != revision:
            raise ValueError(f"ToneGrid {name} source revision changed")
    library = inventory.get("user_pedal_library")
    if not isinstance(library, dict) or library.get("multifx_status") not in (
        PREVIOUS_LIBRARY_STATUS,
        LIBRARY_STATUS,
    ):
        raise ValueError("the user NAM library source status changed; inspect first")
    if library.get("source_blob_sha") != "9a8311fecacd08078c80b7ac994e9b47a0fed3b1":
        raise ValueError("the pinned UserPedalLibrary.h source blob changed")
    verification = roadmap.get("verification")
    if not isinstance(verification, dict) or verification.get(
        "user_pedal_library"
    ) not in (PREVIOUS_LIBRARY_VERIFICATION, LIBRARY_VERIFICATION):
        raise ValueError("the user NAM library verification status changed")
    return source


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_state(source)
    updated = copy.deepcopy(source)
    roadmap = next(
        item for item in updated["completed_checkpoints"]
        if item.get("name") == ROADMAP_NAME
    )
    inventory = roadmap["source_inventory"]
    library = inventory["user_pedal_library"]
    library["multifx_status"] = LIBRARY_STATUS
    library["next_step"] = LIBRARY_NEXT_STEP
    roadmap["verification"]["user_pedal_library"] = LIBRARY_VERIFICATION

    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = updated[key]
        matches = [item for item in records if item.get("name") == NAME]
        if len(matches) > 1:
            raise ValueError(f"duplicate {NAME} records found")
        if matches and matches[0] != RECORD:
            raise ValueError(f"existing {NAME} record differs; inspect before updating")
        if not matches:
            records.insert(0, copy.deepcopy(RECORD))
    updated["updated"] = DATE
    return updated


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and verify the pushed main commit first")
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
    args = parser.parse_args()
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    planned = build_updated_state(current)

    if args.stage == "plan":
        print(f"Record: {NAME}")
        print(f"Implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"Completed checkpoints: {len(planned['completed_checkpoints'])}")
        print(f"Active goal checkpoints: {len(planned['active_goal_checkpoints'])}")
        print("Both cursors and all 19 independent queued items are preserved.")
        return 0

    if args.stage == "apply":
        require_published_implementation()
        write_state_atomically(planned)
        print("Recorded the native NAM preset attachment and source status.")
        return 0

    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        expected_records = [item for item in planned[key] if item.get("name") == NAME]
        actual_records = [item for item in current[key] if item.get("name") == NAME]
        if actual_records != expected_records:
            raise ValueError(f"{NAME} is not recorded exactly once in {key}")
    print(f"Verified {NAME} and the user NAM library source status.")
    print("Both cursors and all 19 independent queued items are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
