#!/usr/bin/env python3
"""Record the published browser Web MIDI CC-control slice."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_midi_binding_file_checkpoint as midi_file


ROOT = midi_file.ROOT
STATE_PATH = midi_file.STATE_PATH
DATE = "2026-12-21"
NAME = "ToneGrid source adoption — browser Web MIDI CC Learn and toggle"
COMMIT = "05f6c95f1b01d85c78dc44aaff9b5ef3f3d57213"
REVISION = midi_file.REVISION
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{REVISION}"
APPENDIX = (
    " Browser/Web MIDI has explicit user-triggered input access with SysEx "
    "disabled, one selected input, category-grouped effect targets, and "
    "transactional Learn for global channel-specific CC toggles. A learned "
    "mapping is written to bounded browser-local storage before replacing the "
    "active map; port IDs and names stay in memory and outside presets/shares. "
    "Values crossing from below 64 to at least 64 click the existing effect "
    "checkbox and its 256-frame transition; a lower value rearms that source. "
    "The controller uses one 2,048-byte edge table and at most 64 binding "
    "records outside per-sample processing. Program Change recall and native "
    "Windows/Linux/Android device integrations remain open."
)
STATUS = (
    f"Browser Web MIDI CC selection, transactional Learn, and global toggle "
    f"bindings are published in {COMMIT}. Five Node tests and ten "
    "HeadlessChrome 151 synthetic-device checks pass, including access without "
    "SysEx, category grouping, channel/value edge behavior, conflict/write "
    "rollback, reload persistence, device-ID exclusion, removal, and input "
    "disconnect. The local Guitar-TECHS browser continuity test passes the "
    "existing 256-frame effect transition with no silent gap or Worklet "
    "restart. It adds 0% audio-callback DSP, no audio buffer, and no endpoint "
    "or inter-effect conversion; native host integration and physical MIDI "
    "verification remain open."
)
NEXT_STEP = (
    "Add browser Program Change recall only after defining stable browser "
    "preset slots; integrate native MIDI input/startup/dispatch on supported "
    "Windows, Linux, and Android hosts. Keep all toggles on the existing "
    "prepared sample-counted handoff and verify physical devices manually."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "browser global MIDI device controls",
    "source_revision": {"main": REVISION, "checked_at": DATE},
    "feature": (
        "Connect one browser MIDI input after an explicit user action, learn "
        "and persist bounded global channel/CC to effect-toggle bindings, and "
        "route rising-edge CC events through the existing effect transition."
    ),
    "documented_controls": (
        "Pinned ToneGrid MidiController.h maps Program Change to a preset/rig "
        "slot and a Control Change rising edge at value >=64 to a global pedal "
        "bypass toggle. It does not provide continuous CC parameter mapping or "
        "scene-specific controller assignments."
    ),
    "project_controls": (
        "The browser requests MIDI access only after Connect is pressed and "
        "passes sysex=false. It enumerates/selects one input, groups available "
        "effect targets by their existing picker category, and learns the next "
        "three-byte Control Change. One target and one source are allowed per "
        "binding. Conflicts keep the previous mapping. A candidate map is "
        "persisted in version-1 localStorage (at most 64 entries and a 16 KiB "
        "serialized limit) before it replaces the active bindings. Device ID "
        "and display names are not persisted. A channel-specific CC crossing "
        "from below 64 to 64 or above clicks the existing effect checkbox once; "
        "release rearms the source. Binding events and UI work stay outside the "
        "audio callback. Program Change to browser presets is not implemented."
    ),
    "verification": {
        "unit_and_browser": (
            "`make -s web-test-midi-controller` passes five Node test cases and "
            "ten HeadlessChrome 151 checks using one synthetic local MIDI input. "
            "Coverage includes explicit access with SysEx disabled, grouped "
            "targets, channel-specific CC capture, 63/64 edge and rearm, "
            "conflicting source rejection, failed-write rollback, malformed or "
            "oversized storage rejection, reload persistence, removal, device "
            "identifier exclusion, permission denial, disconnect and reconnect."
        ),
        "audio_continuity": (
            "`make -s web-test-effect-switch-continuity-cached` passes with the "
            "local prerecorded 48 kHz stereo Guitar-TECHS DI. Its effect toggle "
            "uses the existing 256-frame transition, emits no silent test block, "
            "keeps the same AudioWorklet running, and has stable chain/WASM "
            "memory. This validates the existing route used by MIDI-triggered "
            "checkbox clicks, not physical MIDI hardware."
        ),
        "resource_boundary": (
            "The browser binding controller has one fixed 2,048-byte CC-edge "
            "array, at most 64 bounded binding objects, and a 16 KiB maximum "
            "serialized document. Lookup is bounded to 64 records per control "
            "event; control-event CPU is not separately benchmarked. MIDI adds "
            "0% DSP callback work and no audio state/buffer, fixed latency, "
            "endpoint conversion, or per-effect PCM conversion."
        ),
        "repository": (
            "`make -s web-test-midi-controller`, "
            "`make -s web-test-effect-switch-continuity-cached`, docs, JSON, "
            "research-ledger and whitespace checks pass; implementation commit "
            f"{COMMIT} is verified on `origin/main`."
        ),
    },
    "remaining": [
        "Add browser Program Change recall after defining stable saved-preset slot mapping.",
        "Integrate native device selection, startup loading, transactional Learn, and prepared command dispatch on supported Windows and Linux hosts.",
        "Integrate device selection and the existing MIDI core in the Android application host when that app shell is available.",
        "Verify physical MIDI hardware, permission behavior, sustained runtime, and audible preset/effect switching manually.",
    ],
    "official_sources": {"urls": [
        f"https://github.com/gbenselum/tonegrid-source/commit/{REVISION}",
        f"{SOURCE_BASE}/Source/MidiController.h",
        "https://developer.mozilla.org/en-US/docs/Web/API/Web_MIDI_API",
        "https://developer.mozilla.org/en-US/docs/Web/API/Navigator/requestMIDIAccess",
        "https://www.w3.org/TR/webmidi/#permissions-integration",
    ]},
    "qualification": (
        "This is an independently authored browser CC-toggle subset, not "
        "ToneGrid source code, midi.xml, preset mapping, or cross-host parity. "
        "The pinned ToneGrid main application is AGPL-3.0-only; no ToneGrid "
        "code or assets were copied. Browser Web MIDI availability depends on "
        "secure context, browser support, permission, and page policy. Native "
        "host and physical-device MIDI behavior remain unverified."
    ),
    "implementation_commit": COMMIT,
    "status": STATUS,
}


def roadmap(state: dict[str, object]) -> dict[str, object]:
    return midi_file.roadmap(state)


def updated(source: dict[str, object]) -> dict[str, object]:
    rows = source.get("completed_checkpoints")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("completed_checkpoints must remain an array of objects")
    matches = [row for row in rows if row.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser Web MIDI checkpoint")
    if matches and matches[0] != RECORD:
        raise ValueError("existing browser Web MIDI checkpoint differs")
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
        raise ValueError("duplicate browser Web MIDI controls appendix")

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid verification map is missing")
    verification["browser_web_midi_cc"] = STATUS
    old_status = target.get("status")
    history = target.get("status_history")
    if not isinstance(old_status, str) or not isinstance(history, list):
        raise ValueError("ToneGrid roadmap status/history is malformed")
    marker = "Browser Web MIDI CC selection, transactional Learn"
    if marker not in old_status:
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
    target["verification"].pop("browser_web_midi_cc", None)
    target["status"] = target["status"].replace(" " + STATUS, "", 1)
    updated_state = updated(state)
    if updated_state["completed_checkpoints"][0] != RECORD:
        raise AssertionError("browser Web MIDI checkpoint was not recorded")
    if roadmap(updated_state)["source_inventory"]["midi_controller_scope"]["multifx_status"] != STATUS:
        raise AssertionError("source crosswalk status was not updated")
    if "browser_web_midi_cc" not in roadmap(updated_state)["verification"]:
        raise AssertionError("source crosswalk verification was not updated")
    if roadmap(updated_state).get("status_checked_at") != DATE:
        raise AssertionError("source crosswalk review date was not updated")
    if updated(updated_state) != updated_state:
        raise AssertionError("browser Web MIDI ledger update is not idempotent")
    if roadmap(state)["source_inventory"]["midi_controller_scope"]["multifx_status"] != original_scope_status:
        raise AssertionError("test unexpectedly mutated the source fixture")
    for key in ("next_research", "continuation_cursor", "capability_audit_cursor", "current_checkpoint", "latest_audit"):
        if updated_state[key] != state[key]:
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
    roadmap(changed)["source_inventory"]["midi_controller_scope"]["control_change"] = "changed"
    try:
        updated(changed)
    except ValueError:
        pass
    else:
        raise AssertionError("changed ToneGrid MIDI source facts were accepted")
    print("Browser Web MIDI ledger tests passed (5 checks).")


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
            midi_file.midi_core.paired.processed_only.v3.v2.write_atomic(
                STATE_PATH, json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            )
        print(f"recorded={NAME}")
    elif result != state:
        raise ValueError("browser Web MIDI checkpoint is missing")
    else:
        print(f"verified={NAME}; completed={len(state['completed_checkpoints'])}; queue=19")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
