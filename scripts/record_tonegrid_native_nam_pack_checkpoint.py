#!/usr/bin/env python3
"""Record the published native transactional NAM multi-model pack API."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_midi_controller_checkpoint as midi_core

ROOT = midi_core.ROOT
STATE_PATH = midi_core.STATE_PATH
DATE = "2026-12-21"
NAME = "ToneGrid source adoption — native transactional NAM multi-model packs"
COMMIT = "29e8de30cb484b35055000e23a136a940b441537"
REVISION = midi_core.TONEGRID_REVISION
STATUS = (
    f"Native transactional content-addressed NAM multi-model import, scan, "
    f"and exact pack/model-hash resolve are published in {COMMIT}. Whole-pack "
    "publication is one no-replace directory rename. Models explicitly "
    "validate 48 kHz and the supported mono A2 runtime; staged and published "
    "bytes share the 128-entry/512 MiB library limits. Native and MinGW build "
    "checks pass. Host picker/assignment integration and temporary import "
    "CPU/working-set measurements remain open."
)
APPENDIX = (
    " A separate native NAM pack API imports, scans, and resolves "
    "content-addressed multi-model packs. Each model is checked for explicit "
    "48 kHz and the supported mono A2 runtime; the complete pack becomes "
    "visible through one no-replace directory rename. Pack storage and staged "
    "bytes share the existing 128-entry/512 MiB quota. An invalid member "
    "hides the whole pack, and interrupted staging is not visible. This API "
    "is not connected to a graphical library or saved-stage assignment. It "
    "does not enter the audio callback or add audio buffers or conversions."
)
PEDAL_LIBRARY_STATUS = (
    f"Native slot storage and saved-stage assignment remain published; native "
    f"multi-model pack import/scan/resolve is now also published in {COMMIT}. "
    "Pack content is separate from the nine per-slot collections. User-facing "
    "library selection, calibration/provenance editing, and cross-host UI remain open."
)
PEDAL_LIBRARY_NEXT = (
    "Add user-facing per-slot and pack listing/import/assignment across supported "
    "browser, Windows, Linux, and Android hosts; add calibration/provenance "
    "editing only where requirements are verified. Keep the one-active-NAM "
    "graph policy until representative combinations are measured."
)
PEDAL_LIBRARY_VERIFICATION_APPENDIX = (
    f" Native multi-model pack import, scan, and exact-hash resolve are published "
    f"in {COMMIT}; `make -s test-nam-model-library` passes pack validation, "
    "whole-pack failure handling, quota, interrupted staging, and lock tests; "
    "the Windows MinGW library target compiles and links. Graphical pack "
    "selection and saved-stage assignment remain open."
)
OLD_PACK_REMAINING_CLAIM = (
    "User-facing assignment, pack import, calibration sidecars, live replacement, "
    "and cross-host library UI remain open."
)
OLD_REMAINING_PREFIX = "Implement a project-authored per-slot user NAM pedal-capture library"
NEW_REMAINING = (
    "The native nine-slot library, exact-hash saved-stage assignment, and "
    "separate multi-model pack import/scan/resolve APIs are published. User-facing "
    "library selection, graphical assignment, calibration/provenance editing, "
    "Android app support, and cross-host library parity remain open. Preserve "
    "the separate content rights, exact-hash checks, and one-active-NAM runtime "
    "policy until representative combinations are measured."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "native NAM multi-model library packs",
    "source_revision": {"main": REVISION, "checked_at": "2026-12-20"},
    "feature": "Add separate native content-addressed NAM multi-model pack import, scan, and resolve APIs.",
    "project_controls": (
        "The pack store is separate from the existing nine per-slot collections. "
        "A bounded manifest records unique model SHA-256, byte count, label, "
        "and per-model provenance. Import validates each source against explicit "
        "48 kHz and the supported mono A2 runtime, stages all files, revalidates "
        "the staged bundle, then publishes it with one no-replace directory "
        "rename. Scans expose only complete valid packs; resolution validates "
        "the full pack before returning one requested member. The shared native "
        "library limit is 128 entries and 512 MiB, including staged pack bytes. "
        "All parsing, hashing, file work, and model validation are off callback."
    ),
    "verification": {
        "native": "make -s test-nam-model-library passes import/reload/resolve, distinct hashes, deduplication, malformed later member, provenance bounds, storage quota, interrupted-stage invisibility, corrupted-member rejection, and cross-process lock checks.",
        "windows_compile": "make -s windows-build-nam-model-library-preset-attachment succeeds with the MinGW toolchain; this is compile/link verification, not a Windows runtime or filesystem test.",
        "resource_boundary": "Pack management adds 0% DSP callback work, no audio buffer, endpoint conversion, or fixed latency. Import/scan control-path CPU and temporary validation working-set memory are unmeasured.",
        "repository": "make -s test-docs verifies 326 requirements / 354 rows; make -s research-verify verifies the ledger and 19 independent queued items; JSON and whitespace checks pass.",
    },
    "remaining": [
        "Connect pack listing and explicit member selection to a graphical library or host UI.",
        "Assign a selected pack member into a saved NAM stage using existing exact-hash attachment and no-gap handoff APIs.",
        "Measure import/scan CPU and temporary working-set memory on representative multi-model packs.",
        "Add Android application-shell support where that host exists.",
    ],
    "official_sources": {"urls": [
        f"https://github.com/gbenselum/tonegrid-source/commit/{REVISION}",
        f"https://github.com/gbenselum/tonegrid-source/blob/{REVISION}/Source/UserPedalLibrary.h",
    ]},
    "qualification": "Independent native storage implementation guided by the pinned source behavior; no ToneGrid source or licensed capture assets were copied.",
    "implementation_commit": COMMIT,
    "status": STATUS,
}


def roadmap(state: dict[str, object]) -> dict[str, object]:
    value = midi_core.paired.processed_only.v3.roadmap(state)
    inventory = value.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != REVISION:
        raise ValueError("pinned ToneGrid source revision changed")
    if not isinstance(value.get("verification"), dict):
        raise ValueError("ToneGrid verification map is missing")
    return value


def updated(source: dict[str, object]) -> dict[str, object]:
    rows = source.get("completed_checkpoints")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("completed_checkpoints must remain an array of objects")
    matches = [row for row in rows if row.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate native NAM pack checkpoint")
    if matches and matches[0] != RECORD:
        raise ValueError("existing native NAM pack checkpoint differs")
    if not isinstance(source.get("next_research"), list) or len(source["next_research"]) != 19:
        raise ValueError("independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    result = copy.deepcopy(source)
    target = roadmap(result)
    target["source_inventory"]["verified_at"] = DATE
    branch_snapshots = target["source_inventory"].get("branch_snapshots")
    if not isinstance(branch_snapshots, dict):
        raise ValueError("pinned ToneGrid branch snapshots are missing")
    branch_snapshots["verified_at"] = DATE
    count = target["project_controls"].count(APPENDIX)
    if count == 0:
        target["project_controls"] += APPENDIX
    elif count != 1:
        raise ValueError("duplicate native NAM pack project-controls appendix")
    library_scope = target["source_inventory"].get("user_pedal_library")
    if not isinstance(library_scope, dict):
        raise ValueError("pinned user-pedal-library source scope is missing")
    library_scope["multifx_status"] = PEDAL_LIBRARY_STATUS
    library_scope["next_step"] = PEDAL_LIBRARY_NEXT
    target["verification"]["native_nam_multi_model_packs"] = STATUS
    old_verification = target["verification"].get("user_pedal_library")
    if not isinstance(old_verification, str):
        raise ValueError("user_pedal_library verification must remain a string")
    old_verification = old_verification.replace(
        OLD_PACK_REMAINING_CLAIM,
        "User-facing assignment, calibration sidecars, live replacement, and "
        "cross-host library UI remain open.",
    )
    target["verification"]["user_pedal_library"] = old_verification
    verification_count = old_verification.count(PEDAL_LIBRARY_VERIFICATION_APPENDIX)
    if verification_count == 0:
        target["verification"]["user_pedal_library"] = old_verification + PEDAL_LIBRARY_VERIFICATION_APPENDIX
    elif verification_count != 1:
        raise ValueError("duplicate user-pedal-library verification appendix")
    remaining = target.get("remaining")
    if not isinstance(remaining, list):
        raise ValueError("ToneGrid remaining-work list is missing")
    remaining_matches = [index for index, item in enumerate(remaining)
                         if isinstance(item, str) and item.startswith(OLD_REMAINING_PREFIX)]
    if len(remaining_matches) != 1:
        if not any(item == NEW_REMAINING for item in remaining):
            raise ValueError("expected one native per-slot NAM library remaining item")
    else:
        remaining[remaining_matches[0]] = NEW_REMAINING
    old_status = target.get("status")
    history = target.get("status_history")
    if not isinstance(old_status, str) or not isinstance(history, list):
        raise ValueError("ToneGrid status history is malformed")
    status_marker = "Native transactional content-addressed NAM multi-model import"
    if status_marker not in old_status:
        target["status"] = old_status + " " + STATUS
        history.append({"date": DATE, "status": old_status})
    if not matches:
        result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def run_test() -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    state["completed_checkpoints"] = [r for r in state["completed_checkpoints"] if r.get("name") != NAME]
    target = roadmap(state)
    target["project_controls"] = target["project_controls"].replace(APPENDIX, "", 1)
    target["verification"].pop("native_nam_multi_model_packs", None)
    result = updated(state)
    if result["completed_checkpoints"][0] != RECORD:
        raise AssertionError("native NAM pack record was not added")
    if updated(result) != result:
        raise AssertionError("native NAM pack ledger update is not idempotent")
    updated_scope = roadmap(result)["source_inventory"]["user_pedal_library"]
    if roadmap(result)["source_inventory"]["verified_at"] != DATE:
        raise AssertionError("source refs were not recorded as rechecked today")
    if COMMIT not in updated_scope["multifx_status"] or "transactional multi-model pack import" in updated_scope["next_step"]:
        raise AssertionError("user-pedal-library source status remains stale")
    if not any(item == NEW_REMAINING for item in roadmap(result)["remaining"]):
        raise AssertionError("obsolete per-slot NAM implementation task remains")
    if OLD_PACK_REMAINING_CLAIM in roadmap(result)["verification"]["user_pedal_library"]:
        raise AssertionError("obsolete pack-import remaining claim remains")
    for key in ("next_research", "continuation_cursor", "capability_audit_cursor", "current_checkpoint"):
        if result[key] != state[key]:
            raise AssertionError(f"independent field changed: {key}")
    changed = copy.deepcopy(state)
    roadmap(changed)["source_inventory"]["revision"] = "changed-source"
    try:
        updated(changed)
    except ValueError:
        pass
    else:
        raise AssertionError("changed ToneGrid source revision was accepted")
    print("Native NAM pack checkpoint tests passed (4 checks).")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify", "test"))
    action = parser.parse_args().action
    if action == "test":
        run_test()
        return 0
    subprocess.run(["git", "merge-base", "--is-ancestor", COMMIT, "origin/main"], cwd=ROOT, check=True)
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    result = updated(state)
    if action == "plan":
        print(f"checkpoint={NAME}")
        print(f"implementation_commit={COMMIT}")
        print(f"completed_checkpoints={len(state['completed_checkpoints'])} -> {len(result['completed_checkpoints'])}")
    elif action == "apply":
        if result != state:
            midi_core.paired.processed_only.v3.v2.write_atomic(STATE_PATH, json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        print(f"recorded={NAME}")
    elif result != state:
        raise ValueError("native NAM pack checkpoint is missing")
    else:
        print(f"verified={NAME}; completed={len(state['completed_checkpoints'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
