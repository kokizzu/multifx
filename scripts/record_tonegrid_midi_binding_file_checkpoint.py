#!/usr/bin/env python3
"""Record published MIDI binding-file persistence in the ToneGrid ledger."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_midi_controller_checkpoint as midi_core

ROOT = midi_core.ROOT
STATE_PATH = midi_core.STATE_PATH
DATE = "2026-12-21"
NAME = "ToneGrid source adoption — bounded MIDI binding file persistence"
COMMIT = "68d4bf10e83b3c0c0bbc150c55fc783a07c8670d"
REVISION = midi_core.TONEGRID_REVISION
APPENDIX = (
    " The project-authored MIDI binding file helpers load at most 1,553 bytes "
    "before rejecting oversized input, decode transactionally, and atomically "
    "replace a same-directory file on Windows and POSIX. They run off the "
    "audio callback and add 0% DSP callback work, no audio memory, and no "
    "endpoint conversion. Device selection, startup loading, host command "
    "dispatch, and transactional Learn UI remain separate host work."
)
STATUS = (
    f"The platform-neutral MIDI command core and bounded binding-file helpers "
    f"are published in {COMMIT}; native file tests and an x64 MinGW compile "
    "pass. Hosts still need device input, startup loading, Learn UI, and "
    "preset/effect command dispatch."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "global MIDI command persistence",
    "source_revision": {"main": REVISION, "checked_at": DATE},
    "feature": "Bounded, fail-closed off-callback file I/O for the global MIDI binding map.",
    "project_controls": (
        "A fixed 1,553-byte sentinel buffer rejects input larger than the "
        "1,552-byte maximum document before decoding. Only a fully validated "
        "map replaces the caller's map. Save uses the canonical v1 encoder "
        "and same-directory atomic replacement. Missing, malformed, oversized, "
        "unreadable, and failed-replacement cases preserve the old map or "
        "destination as applicable. Both helpers are control-thread only and "
        "are not connected to host startup, device input, or Learn UI."
    ),
    "verification": {
        "native": "make -s test-midi-binding-document and make -s test-midi-controller pass; coverage includes round trip, bounds, CRC, malformed input, replacement, parent creation, failure preservation, and cleanup.",
        "windows_compile": "make -s windows-cross-build-midi-binding-document compiles and links the x64 MinGW test target; physical Windows filesystem and MIDI-device behavior are not claimed.",
        "resources": "Maximum document 1,552 B; load sentinel 1,553 B; encoder sort scratch 2,304 B. File operations are off callback: 0% DSP callback work, no audio buffer, and no endpoint conversion.",
        "repository": "make -s test-docs, make -s research-verify, jq empty research-state.json, and git diff --check pass.",
    },
    "remaining": [
        "Connect MIDI device selection and startup/reload to supported hosts.",
        "Expose transactional MIDI Learn and dispatch through prepared no-gap host handoffs.",
        "Verify physical MIDI devices and sustained host behavior manually.",
    ],
    "official_sources": {"urls": [
        f"https://github.com/gbenselum/tonegrid-source/commit/{REVISION}",
        f"https://github.com/gbenselum/tonegrid-source/blob/{REVISION}/Source/MidiController.h",
    ]},
    "qualification": "Independent Multifx persistence API; no ToneGrid source, binding documents, assets, or UI were copied.",
    "implementation_commit": COMMIT,
    "status": STATUS,
}


def roadmap(state: dict[str, object]) -> dict[str, object]:
    value = midi_core.paired.processed_only.v3.roadmap(state)
    inventory = value.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != REVISION:
        raise ValueError("pinned ToneGrid source revision changed")
    if not isinstance(inventory.get("midi_controller_scope"), dict):
        raise ValueError("pinned MIDI source scope is missing")
    return value


def updated(source: dict[str, object]) -> dict[str, object]:
    rows = source.get("completed_checkpoints")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("completed_checkpoints must remain an array of objects")
    matches = [row for row in rows if row.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate MIDI binding-file checkpoint")
    if matches:
        if matches[0] != RECORD:
            raise ValueError("existing MIDI binding-file record differs")
    if not isinstance(source.get("next_research"), list) or len(source["next_research"]) != 19:
        raise ValueError("independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    result = copy.deepcopy(source)
    target = roadmap(result)
    scope = target["source_inventory"]["midi_controller_scope"]
    scope["multifx_status"] = STATUS
    scope["next_step"] = "Integrate device input, startup/reload, Learn UI, and preset/effect dispatch per supported host."
    controls = target.get("project_controls")
    if not isinstance(controls, str):
        raise ValueError("project_controls must remain a string")
    count = controls.count(APPENDIX)
    if count == 0:
        target["project_controls"] = controls + APPENDIX
    elif count != 1:
        raise ValueError("duplicate MIDI binding-file project-controls appendix")
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid verification must remain an object")
    verification["platform_neutral_midi_core"] = STATUS
    history, old_status = target.get("status_history"), target.get("status")
    if not isinstance(history, list) or not isinstance(old_status, str):
        raise ValueError("ToneGrid status history is malformed")
    detail = "ThreeBandDrive base preset/scene persistence is published in "
    tail = ""
    if detail in old_status:
        tail = old_status[old_status.index(detail):]
    elif history and history[-1].get("date") == DATE:
        previous_status = history[-1].get("status")
        if isinstance(previous_status, str) and detail in previous_status:
            tail = previous_status[previous_status.index(detail):]
    desired_status = STATUS + (" " + tail if tail else "")
    if old_status != desired_status:
        already_recorded = bool(history) and isinstance(history[-1], dict) and (
            history[-1] == {"date": DATE, "status": old_status} or
            (history[-1].get("date") == DATE and
             isinstance(history[-1].get("status"), str) and
             detail in history[-1]["status"])
        )
        if not already_recorded:
            history.append({"date": DATE, "status": old_status})
        target["status"] = desired_status
    if not matches:
        result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def run_test() -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    state["completed_checkpoints"] = [r for r in state["completed_checkpoints"] if r.get("name") != NAME]
    target = roadmap(state)
    target["project_controls"] = target["project_controls"].replace(APPENDIX, "", 1)
    history = target["status_history"]
    if history and history[-1].get("date") == DATE:
        target["status"] = history.pop()["status"]
    result = updated(state)
    if result["completed_checkpoints"][0] != RECORD or updated(result) != result:
        raise AssertionError("record or idempotence check failed")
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
        raise AssertionError("changed source revision was accepted")
    print("MIDI binding-file checkpoint tests passed (4 checks).")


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
        raise ValueError("MIDI binding-file checkpoint is missing")
    else:
        print(f"verified={NAME}; completed={len(state['completed_checkpoints'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
