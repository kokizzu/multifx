#!/usr/bin/env python3
"""Record the published browser Web MIDI Program Change preset-recall slice."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_browser_web_midi_checkpoint as browser_cc


ROOT = browser_cc.ROOT
STATE_PATH = browser_cc.STATE_PATH
DATE = "2026-12-21"
NAME = "ToneGrid source adoption — browser Web MIDI Program Change preset recall"
COMMIT = "bd302bf85db9fe7eb587747875e69fc641d05eae"
REVISION = browser_cc.REVISION
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{REVISION}"
APPENDIX = (
    " Browser Web MIDI now also supports channel-specific Program Change "
    "Learn and recall for up to 16 saved local preset IDs. Its separate "
    "version-1 localStorage document is capped at 16 mappings / 4 KiB; it "
    "rejects duplicate preset targets and channel/program sources, and does "
    "not persist device IDs. Recall reopens and validates the IndexedDB "
    "record, then uses the existing prepared preset-apply route. Attached NAM "
    "bytes are not loaded automatically; existing exact-model hash checks "
    "must pass or audio remains unchanged. Native Windows/Linux/Android host "
    "input, startup, and command dispatch remain open."
)
STATUS = (
    f"Browser Web MIDI Program Change Learn and preset recall are published "
    f"in {COMMIT}. The saved channel/program binding targets one stable local "
    "preset ID, and recall revalidates that IndexedDB record before using the "
    "prepared preset apply path. Eight Node tests and 15 HeadlessChrome 151 "
    "synthetic-input checks pass; the local preset-library test covers "
    "stable-ID recall, concurrent-recall rejection, persistence, and audio "
    "isolation. The prerecorded Guitar-TECHS 48 kHz stereo browser continuity "
    "test passes with 256-frame transitions, no silent test block, no Worklet "
    "restart, and stable chain memory. MIDI remains outside the callback and "
    "adds 0% callback DSP, no audio buffer/conversion, and no switch latency. "
    "Physical MIDI and native host integrations remain open."
)
NEXT_STEP = (
    "Integrate native MIDI device selection, startup/reload, transactional "
    "Learn, and prepared command dispatch on supported Windows and Linux "
    "hosts; integrate Android when its app shell exposes the audio route. "
    "Verify real browser/native MIDI devices and audible switches manually."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "browser global MIDI preset recall",
    "source_revision": {"main": REVISION, "checked_at": DATE},
    "feature": (
        "Learn a channel-specific MIDI Program Change and persist its mapping "
        "to one stable browser-local preset ID; recall the validated local "
        "record through the existing prepared preset-apply route."
    ),
    "documented_controls": (
        "At the pinned ToneGrid main revision, MidiController.h enqueues "
        "Program Change and the controller resolves the message through a "
        "global binding to a preset/rig slot. RigSupport.h declares 128 slots "
        "and MIDI Program Change values 0 through 127; channel identity is "
        "retained by the MIDI binding."
    ),
    "project_controls": (
        "After explicit Web MIDI permission and input selection, the browser "
        "can learn one channel 1-16 / Program Change 0-127 pair for one stable "
        "local preset ID. The separate version-1 localStorage map accepts at "
        "most 16 mappings / 4 KiB, matching the browser library's 16-record "
        "bound. A preset ID and a channel/program source can each appear only "
        "once; conflicts and failed writes keep the old active map. No port ID "
        "or display name is persisted. A received Program Change looks up the "
        "saved ID, reloads and validates its IndexedDB record, and passes it "
        "through the existing validated app apply path. The route does not "
        "restore NAM bytes automatically; a saved NAM stage must pass the "
        "existing exact-loaded-model hash checks or the audio state is left "
        "unchanged. A one-at-a-time guard ignores a second recall while the "
        "first record is being prepared. MIDI work remains on the control/UI "
        "path, outside the audio callback."
    ),
    "verification": {
        "controller": (
            "`make -s web-test-midi-controller` passes eight Node tests and "
            "15 HeadlessChrome 151 checks with a synthetic local MIDI input. "
            "Coverage includes explicit access with SysEx disabled, stable-ID "
            "Learn, channel/program-specific recall, duplicate-source and "
            "target rejection, storage rollback and malformed/oversized "
            "documents, reload persistence, removal, disconnect, and device-ID "
            "exclusion."
        ),
        "preset_library": (
            "`make -s web-test-preset-library` passes in HeadlessChrome 151. "
            "A learned stable local ID is reopened and sent through the mock "
            "app's existing apply bridge; two rapid Program Change events "
            "produce only one preset application. The run reports "
            "midiProgramRecallUsesApplyRoute=true, applyCalls=2, and zero "
            "network requests, MIDI device requests, or AudioContexts."
        ),
        "audio_continuity": (
            "`make -s web-test-effect-switch-continuity-cached` passes with "
            "local prerecorded 48 kHz stereo Guitar-TECHS DI: the existing "
            "256-frame transitions have no silent test block, the same "
            "AudioWorklet remains running, and chain memory is stable across "
            "switches. This verifies the existing prepared route, not a "
            "physical MIDI device."
        ),
        "resource_boundary": (
            "MIDI mapping and validation are outside sample processing. The "
            "Program Change map is capped at 16 entries / 4 KiB. This feature "
            "adds 0% audio-callback DSP, no audio buffer, endpoint/inter-effect "
            "conversion, or fixed switch latency. Control-event CPU is not "
            "separately benchmarked."
        ),
        "repository": (
            "`make -s web-test-midi-controller`, `make -s "
            "web-test-preset-library`, `make -s "
            "web-test-effect-switch-continuity-cached`, and `git diff --check` "
            f"pass; implementation commit {COMMIT} is verified on `origin/main`."
        ),
    },
    "remaining": [
        "Integrate native MIDI device selection, startup/reload, transactional Learn, and prepared command dispatch on supported Windows and Linux hosts.",
        "Integrate device selection and the existing MIDI core in the Android application host when that app shell exposes the audio route.",
        "Verify physical browser/native MIDI hardware, permissions, sustained runtime, and audible preset switching manually.",
    ],
    "official_sources": {"urls": [
        f"https://github.com/gbenselum/tonegrid-source/commit/{REVISION}",
        f"{SOURCE_BASE}/Source/MidiController.h",
        f"{SOURCE_BASE}/Source/RigSupport.h",
        "https://developer.mozilla.org/en-US/docs/Web/API/Web_MIDI_API",
        "https://developer.mozilla.org/en-US/docs/Web/API/Navigator/requestMIDIAccess",
        "https://www.w3.org/TR/webmidi/#permissions-integration",
    ]},
    "qualification": (
        "This is an independently authored browser subset, not ToneGrid code, "
        "midi.xml, preset data, UI, or a claim of full cross-host parity. The "
        "pinned ToneGrid main application is AGPL-3.0-only; no ToneGrid source "
        "or assets were copied. Web MIDI depends on secure-context/browser "
        "support, permission, and page policy. Synthetic-browser and "
        "prerecorded-audio checks do not verify physical MIDI hardware."
    ),
    "implementation_commit": COMMIT,
    "status": STATUS,
}


def roadmap(state: dict[str, object]) -> dict[str, object]:
    return browser_cc.roadmap(state)


def updated(source: dict[str, object]) -> dict[str, object]:
    rows = source.get("completed_checkpoints")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("completed_checkpoints must remain an array of objects")
    matches = [row for row in rows if row.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser Program Change checkpoint")
    if matches and matches[0] != RECORD:
        raise ValueError("existing browser Program Change checkpoint differs")
    if not isinstance(source.get("next_research"), list) or len(source["next_research"]) != 19:
        raise ValueError("independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")

    result = copy.deepcopy(source)
    target = roadmap(result)
    inventory = target.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != REVISION:
        raise ValueError("pinned ToneGrid source revision changed")
    scope = inventory.get("midi_controller_scope")
    if not isinstance(scope, dict) or (
        scope.get("source_path") != f"{SOURCE_BASE}/Source/MidiController.h" or
        scope.get("program_change") != "Selects a preset/rig slot." or
        scope.get("control_change") != "A rising edge at value >=64 toggles pedal bypass." or
        scope.get("binding_scope") != "Bindings are global in midi.xml."
    ):
        raise ValueError("pinned ToneGrid MIDI source facts changed; re-audit before apply")

    scope["multifx_status"] = STATUS
    scope["next_step"] = NEXT_STEP
    controls = target.get("project_controls")
    if not isinstance(controls, str):
        raise ValueError("ToneGrid roadmap project_controls must remain a string")
    appendix_count = controls.count(APPENDIX)
    if appendix_count == 0:
        target["project_controls"] = controls + APPENDIX
    elif appendix_count != 1:
        raise ValueError("duplicate browser Program Change controls appendix")

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid verification map is missing")
    verification["browser_web_midi_program_change"] = STATUS
    old_status = target.get("status")
    history = target.get("status_history")
    if not isinstance(old_status, str) or not isinstance(history, list):
        raise ValueError("ToneGrid roadmap status/history is malformed")
    if "Browser Web MIDI Program Change Learn and preset recall are published" not in old_status:
        history.append({"date": DATE, "status": old_status})
        target["status"] = old_status + " " + STATUS
    if not matches:
        result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    if "status_checked_at" in target:
        target["status_checked_at"] = DATE
    return result


def run_test() -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    state["completed_checkpoints"] = [
        row for row in state["completed_checkpoints"] if row.get("name") != NAME
    ]
    target = roadmap(state)
    original_scope_status = target["source_inventory"]["midi_controller_scope"]["multifx_status"]
    target["project_controls"] = target["project_controls"].replace(APPENDIX, "", 1)
    target["verification"].pop("browser_web_midi_program_change", None)
    target["status"] = target["status"].replace(" " + STATUS, "", 1)

    result = updated(state)
    if result["completed_checkpoints"][0] != RECORD:
        raise AssertionError("browser Program Change checkpoint was not recorded")
    if roadmap(result)["source_inventory"]["midi_controller_scope"]["multifx_status"] != STATUS:
        raise AssertionError("source MIDI status was not updated")
    if "browser_web_midi_program_change" not in roadmap(result)["verification"]:
        raise AssertionError("source verification was not updated")
    if roadmap(result).get("status_checked_at") != DATE:
        raise AssertionError("source review date was not updated")
    if updated(result) != result:
        raise AssertionError("browser Program Change ledger update is not idempotent")
    if roadmap(state)["source_inventory"]["midi_controller_scope"]["multifx_status"] != original_scope_status:
        raise AssertionError("test unexpectedly mutated its source fixture")
    for key in ("next_research", "continuation_cursor", "capability_audit_cursor", "current_checkpoint", "latest_audit"):
        if result[key] != state[key]:
            raise AssertionError(f"independent state changed: {key}")

    changed = copy.deepcopy(state)
    roadmap(changed)["source_inventory"]["revision"] = "changed-source"
    try:
        updated(changed)
    except ValueError:
        pass
    else:
        raise AssertionError("changed ToneGrid source revision was accepted")
    changed = copy.deepcopy(state)
    roadmap(changed)["source_inventory"]["midi_controller_scope"]["program_change"] = "changed"
    try:
        updated(changed)
    except ValueError:
        pass
    else:
        raise AssertionError("changed ToneGrid MIDI source facts were accepted")
    print("Browser Web MIDI Program Change ledger tests passed (5 checks).")


def require_published_implementation() -> None:
    branch = subprocess.run(
        ["git", "symbolic-ref", "--short", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    remote = subprocess.run(
        ["git", "remote", "get-url", "origin"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    if branch != "main":
        raise ValueError("expected the verified primary branch main")
    if remote not in {
        "ssh://git@github.com/kokizzu/multifx.git",
        "git@github.com:kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx",
    }:
        raise ValueError("origin is not kokizzu/multifx")
    for ref in ("origin/main", "FETCH_HEAD"):
        value = subprocess.run(
            ["git", "rev-parse", ref], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()
        if head != value:
            raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", COMMIT, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify", "test"))
    action = parser.parse_args().action
    if action == "test":
        run_test()
        return 0
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    result = updated(state)
    if action == "plan":
        print(f"checkpoint={NAME}")
        print(f"implementation_commit={COMMIT}")
        print(f"completed_checkpoints={len(state['completed_checkpoints'])} -> {len(result['completed_checkpoints'])}")
    elif action == "apply":
        if result != state:
            browser_cc.midi_file.midi_core.paired.processed_only.v3.v2.write_atomic(
                STATE_PATH, json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            )
        print(f"recorded={NAME}")
    elif result != state:
        raise ValueError("browser Program Change checkpoint is missing")
    else:
        print(f"verified={NAME}; completed={len(state['completed_checkpoints'])}; queue=19")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
