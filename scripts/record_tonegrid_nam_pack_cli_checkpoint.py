#!/usr/bin/env python3
"""Record published native Windows/Linux NAM pack CLI support."""

from __future__ import annotations

import argparse
import copy
import json

import record_tonegrid_native_nam_pack_checkpoint as native_core
import record_tonegrid_nam_cli_provenance_checkpoint as cli_core


ROOT = native_core.ROOT
STATE_PATH = native_core.STATE_PATH
DATE = "2026-12-21"
NAME = "ToneGrid source adoption — Windows/Linux native NAM pack CLI"
COMMIT = "b75f56095d637e830b43353df8a730a7dc837243"
REVISION = native_core.REVISION
OLD_REMAINING = native_core.NEW_REMAINING
NEW_REMAINING = (
    "The native nine-slot library and exact-hash saved-stage assignment are "
    "published. Browser IndexedDB supports local multi-model pack import and "
    "loading; native Windows/Linux CLIs import and list fully validated packs. "
    "Native graphical per-slot/pack selection, native pack-member saved-stage "
    "assignment, durable calibration/provenance editing, Android app support, "
    "and broader cross-host library parity remain open. Preserve separate "
    "content rights, exact-hash checks, and one-active-NAM runtime policy until "
    "representative combinations are measured."
)

OLD_STATUS = native_core.PEDAL_LIBRARY_STATUS
NEW_STATUS = (
    f"Native slot storage and exact-hash saved-stage assignment remain published; "
    f"native multi-model pack import/scan/resolve is published in {native_core.COMMIT} and "
    f"Windows/Linux CLI pack import/list is published in {COMMIT}. Pack content "
    "is separate from the nine per-slot collections. Browser IndexedDB has its "
    "own local pack flow. Native graphical selection, pack-member saved-stage "
    "assignment, calibration/provenance editing, and Android app support remain "
    "open."
)
OLD_NEXT_STEP = native_core.PEDAL_LIBRARY_NEXT
NEW_NEXT_STEP = (
    "Add native graphical per-slot and pack selection plus safe pack-member "
    "saved-stage assignment. Bind calibration only to verified durable, "
    "machine-local profiles and integrate the library in an Android app shell "
    "when one exists. Keep the one-active-NAM graph policy until representative "
    "combinations are measured."
)

OLD_NATIVE_PACK_STATUS = native_core.STATUS
NEW_NATIVE_PACK_STATUS = (
    OLD_NATIVE_PACK_STATUS + " Native Windows/Linux host CLIs also provide "
    "multi-source pack import and verified listing in " + COMMIT + "; pack "
    "member assignment and graphical native library selection remain open."
)
OLD_PACK_APPENDIX = native_core.PEDAL_LIBRARY_VERIFICATION_APPENDIX
NEW_PACK_APPENDIX = OLD_PACK_APPENDIX.replace(
    "Graphical pack selection and saved-stage assignment remain open.",
    f"Windows/Linux CLI import/list is published in {COMMIT}; graphical pack "
    "selection and native pack-member saved-stage assignment remain open.",
)
CLI_STATUS = (
    f"Native Windows/Linux host CLIs now import and list verified transactional "
    f"NAM packs in {COMMIT}; this control path adds 0% audio-callback DSP."
)
CLI_APPENDIX = (
    " Native Windows and Linux host CLIs expose explicit multi-model pack "
    "import and verified listing. Each imported model receives the user-declared "
    "origin, license, and attribution, and output includes its exact file hash. "
    "Malformed or provenance-free requests fail before creating the library. "
    "These operations run outside the audio callback and add 0% callback DSP, "
    "no audio buffers, endpoint conversion, or fixed latency. Pack-member saved-"
    "stage assignment and graphical native library UI remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "native Windows/Linux NAM pack CLI",
    "source_revision": {
        "main": REVISION,
        "checked_at": DATE,
        "source": "Source/UserPedalLibrary.h",
    },
    "feature": (
        "Expose the native transactional multi-model NAM pack API through the "
        "Windows preset-host and Linux JACK host command-line interfaces."
    ),
    "project_controls": {
        "import": (
            "Linux accepts repeatable --nam-pack-source FILE LABEL arguments; "
            "Windows accepts repeatable --nam-pack-model SOURCE LABEL arguments "
            "with --import-nam-pack. Both require a user-declared nonempty origin, "
            "license, and attribution for every pack member. These declarations "
            "are not independently verified license claims."
        ),
        "listing": (
            "Both hosts list only complete packs accepted by the exact-hash pack "
            "scanner, including each entry's hash, byte size, label, and provenance."
        ),
        "failure_behavior": (
            "Missing or option-like arguments and missing provenance reject before "
            "creating the library directory. Existing whole-pack transactional "
            "publication and shared storage bounds remain in the API."
        ),
        "audio_boundary": (
            "Parsing, validation, file copying, hashing, and listing run on the "
            "host control path. No audio callback work, effect state, audio buffer, "
            "endpoint conversion, or switching latency is added."
        ),
    },
    "verification": {
        "linux": (
            "make -s test-linux-jack-nam-library passes 4/4 cases. The CLI test "
            "imports and lists two local A2 model entries, checks their distinct "
            "hashes, labels, and provenance, and rejects missing provenance and "
            "option-like arguments before library creation. No JACK server is needed."
        ),
        "windows": (
            "make -s test-windows-nam-library-host passes the MinGW build and "
            "isolated Wine smoke, including exact-byte two-model pack import/list "
            "and reject-before-mutation checks for missing provenance and labels."
        ),
        "resource_boundary": (
            "Pack CLI operations add 0% audio-callback DSP, no audio memory, "
            "endpoint conversion, or fixed latency. Import/scan control-path CPU "
            "and temporary validation working-set memory remain unmeasured."
        ),
        "repository": (
            "git diff --check passes; implementation commit is verified on "
            "origin/main at zero ahead/behind."
        ),
    },
    "remaining": [
        "Add graphical native per-slot/pack selection and exact-hash assignment of a pack member into a saved stage.",
        "Measure representative pack import/scan CPU and temporary working-set memory.",
        "Add Android application-shell library integration and verify supported host parity.",
    ],
    "official_sources": [
        f"https://github.com/gbenselum/tonegrid-source/commit/{REVISION}",
        f"https://github.com/gbenselum/tonegrid-source/blob/{REVISION}/Source/UserPedalLibrary.h",
    ],
    "qualification": (
        "This is an independently authored CLI integration of the native pack API. "
        "It does not copy ToneGrid code or licensed capture assets, verify user-"
        "declared licenses, implement graphical picker parity, or assign pack "
        "members to saved stages."
    ),
    "implementation_commit": COMMIT,
    "status": (
        f"Published in {COMMIT} on origin/main. Linux 4/4 host CLI tests and the "
        "Windows MinGW/Wine smoke pass with local fixtures. Graphical native "
        "selection, native pack-member assignment, calibration-profile editing, "
        "Android integration, and import/scan resource measurements remain open."
    ),
}


def updated(source: dict[str, object], commit: str = COMMIT) -> dict[str, object]:
    if commit != COMMIT:
        raise ValueError("unexpected native NAM pack CLI commit")
    if not isinstance(source.get("next_research"), list) or len(source["next_research"]) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    rows = source.get("completed_checkpoints")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("completed_checkpoints must remain an array of objects")
    roadmap = native_core.roadmap(source)
    inventory = roadmap.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != REVISION:
        raise ValueError("pinned ToneGrid main revision changed")
    library = inventory.get("user_pedal_library")
    if not isinstance(library, dict):
        raise ValueError("pinned user-pedal-library source scope is missing")

    result = copy.deepcopy(source)
    target = native_core.roadmap(result)
    target_inventory = target["source_inventory"]
    target_inventory["verified_at"] = DATE
    snapshots = target_inventory.get("branch_snapshots")
    if not isinstance(snapshots, dict):
        raise ValueError("ToneGrid branch snapshots are missing")
    snapshots["verified_at"] = DATE

    target_library = target_inventory["user_pedal_library"]
    if target_library.get("multifx_status") == OLD_STATUS:
        target_library["multifx_status"] = NEW_STATUS
    elif target_library.get("multifx_status") != NEW_STATUS:
        raise ValueError("user-pedal-library status changed; reconcile before recording")
    if target_library.get("next_step") == OLD_NEXT_STEP:
        target_library["next_step"] = NEW_NEXT_STEP
    elif target_library.get("next_step") != NEW_NEXT_STEP:
        raise ValueError("user-pedal-library next step changed; reconcile before recording")

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid verification map is missing")
    pack_verification = verification.get("native_nam_multi_model_packs")
    if pack_verification == OLD_NATIVE_PACK_STATUS:
        verification["native_nam_multi_model_packs"] = NEW_NATIVE_PACK_STATUS
    elif pack_verification != NEW_NATIVE_PACK_STATUS:
        raise ValueError("native NAM pack verification changed; reconcile before recording")
    library_verification = verification.get("user_pedal_library")
    if not isinstance(library_verification, str):
        raise ValueError("user-pedal-library verification must remain a string")
    if OLD_PACK_APPENDIX in library_verification:
        library_verification = library_verification.replace(
            OLD_PACK_APPENDIX, NEW_PACK_APPENDIX, 1
        )
    elif NEW_PACK_APPENDIX not in library_verification:
        raise ValueError("expected native NAM pack verification appendix is missing")
    verification["user_pedal_library"] = library_verification

    project_controls = target.get("project_controls")
    if not isinstance(project_controls, str):
        raise ValueError("ToneGrid project-controls crosswalk is missing")
    if CLI_APPENDIX not in project_controls:
        project_controls += CLI_APPENDIX
    if project_controls.count(CLI_APPENDIX) != 1:
        raise ValueError("duplicate native NAM pack CLI project-controls appendix")
    target["project_controls"] = project_controls

    remaining = target.get("remaining")
    if not isinstance(remaining, list):
        raise ValueError("ToneGrid remaining-work list is missing")
    if OLD_REMAINING in remaining:
        remaining[remaining.index(OLD_REMAINING)] = NEW_REMAINING
    elif NEW_REMAINING not in remaining:
        raise ValueError("expected native NAM library remaining item is missing")
    if remaining.count(NEW_REMAINING) != 1:
        raise ValueError("duplicate native NAM library remaining item")

    old_status = target.get("status")
    history = target.get("status_history")
    if not isinstance(old_status, str) or not isinstance(history, list):
        raise ValueError("ToneGrid status history is malformed")
    if CLI_STATUS not in old_status:
        target["status"] = old_status + " " + CLI_STATUS
        history.append({"date": DATE, "status": old_status})

    matches = [row for row in result["completed_checkpoints"] if row.get("name") == NAME]
    if len(matches) > 1 or (matches and matches[0] != RECORD):
        raise ValueError("inconsistent NAM pack CLI checkpoint already exists")
    if not matches:
        result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def run_test() -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    result = updated(state)
    if result["completed_checkpoints"][0] != RECORD:
        raise AssertionError("NAM pack CLI record was not inserted")
    if updated(result) != result:
        raise AssertionError("NAM pack CLI ledger update is not idempotent")
    if result["next_research"] != state["next_research"]:
        raise AssertionError("independent research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor", "current_checkpoint"):
        if result[key] != state[key]:
            raise AssertionError(f"independent field changed: {key}")
    target = native_core.roadmap(result)
    library = target["source_inventory"]["user_pedal_library"]
    if COMMIT not in library["multifx_status"] or "Windows/Linux CLI" not in library["multifx_status"]:
        raise AssertionError("user-pedal-library host status was not reconciled")
    if OLD_REMAINING in target["remaining"] or NEW_REMAINING not in target["remaining"]:
        raise AssertionError("stale native library continuation remains")
    changed = copy.deepcopy(state)
    native_core.roadmap(changed)["source_inventory"]["revision"] = "changed-source"
    try:
        updated(changed)
    except ValueError:
        pass
    else:
        raise AssertionError("changed ToneGrid source revision was accepted")
    changed = copy.deepcopy(state)
    changed["next_research"].append({"unexpected": True})
    try:
        updated(changed)
    except ValueError:
        pass
    else:
        raise AssertionError("changed independent research queue was accepted")
    print("ToneGrid native NAM pack CLI checkpoint tests passed (7 checks).")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("plan", "apply", "verify", "test"))
    arguments = parser.parse_args()
    if arguments.stage == "test":
        run_test()
        return 0
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    result = updated(state)
    if arguments.stage == "plan":
        print(f"checkpoint={NAME}")
        print(f"implementation_commit={COMMIT}")
        print(f"completed={len(state['completed_checkpoints'])} -> {len(result['completed_checkpoints'])}")
        print("source revision, branch snapshots, all research cursors, and queue are guarded")
        return 0
    cli_core.require_published(COMMIT)
    if arguments.stage == "apply":
        if result != state:
            cli_core.write_atomic(result)
        print(f"recorded={NAME}")
        print(f"implementation_commit={COMMIT}")
        return 0
    if result != state:
        raise ValueError(f"{NAME} is not recorded exactly")
    print(f"verified={NAME}")
    print(f"completed={len(state['completed_checkpoints'])}")
    print(f"queued={len(state['next_research'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
