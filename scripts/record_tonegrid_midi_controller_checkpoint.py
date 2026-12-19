#!/usr/bin/env python3
"""Record the published platform-neutral MIDI command core checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_paired_session_recorder_checkpoint as paired


ROOT = paired.ROOT
STATE_PATH = paired.STATE_PATH
DATE = "2026-12-20"
NAME = "ToneGrid source adoption — platform-neutral MIDI command/event core"
IMPLEMENTATION_COMMIT = "036e824b856d7bf574953ea6185265bbd6f2c9af"
TONEGRID_REVISION = paired.TONEGRID_REVISION
ROADMAP_NAME = paired.ROADMAP_NAME
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}"
SOURCES = [
    f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
    f"{SOURCE_BASE}/Source/MidiController.h",
    f"{SOURCE_BASE}/README.md",
    f"{SOURCE_BASE}/LICENSING.md",
]

MULTIFX_STATUS = (
    f"A project-authored host-neutral fixed-capacity MIDI command core is "
    f"published in {IMPLEMENTATION_COMMIT}. It handles channel-specific "
    "Program Change/preset and Control Change/pedal bindings, CC rising-edge "
    "commands at value >=64, staged Learn candidates, and observable overflow "
    "recovery. It has no device I/O or audio callback integration."
)
NEXT_STEP = (
    "Add host-specific MIDI input selection, durable global binding storage, "
    "Learn UI, and preset/effect command dispatch separately for browser, "
    "Windows, Linux, and Android."
)

PROJECT_CONTROLS_APPENDIX = (
    " The project-authored MIDI command core uses a fixed 256-cell "
    "single-producer/single-consumer event queue (255 usable entries) and up "
    "to 192 unique target bindings: all 128 preset slots and 64 stable pedal "
    "IDs. Program Change recall and CC pedal-toggle edges are channel-specific; "
    "CC press is >=64 and release is <64. Learn returns a candidate map for "
    "host persistence before commit; a failed save leaves the active map "
    "unchanged. Queue overflow is reported, stale queued CCs are suppressed, "
    "and a fresh release/press is required before another toggle. The core is "
    "control-thread only: no MIDI device I/O, preset/effect host dispatch, "
    "persistent global bindings, DSP callback work, audio buffer, or sample "
    "conversion is added. Future host dispatch must use the existing prepared, "
    "sample-counted no-gap transition, preserve one input decode/shared "
    "Float32/final output encode, and pass audible-sample continuity tests; "
    "the current core does not switch audio."
)
DOCUMENTATION_APPENDIX = (
    " The platform-neutral MIDI core is published in "
    f"{IMPLEMENTATION_COMMIT}. `make -s test-midi-controller` passes the "
    "native CTest covering source validation/conflicts/capacity, PC recall, "
    "CC edge handling, Learn candidate rollback/commit, overflow resync, and "
    "3,072 ordered SPSC events. The x64 MinGW target "
    "`make -s windows-cross-build-midi-controller` compiles the same test "
    "binary successfully. Release sizes are 4 B/message, 1,152 B queue, and "
    "4,032 B complete controller. The event core adds 0% audio/DSP callback "
    "work and no audio memory; MIDI control-thread CPU is unmeasured. "
    "`make -s test-docs` verifies 326 requirements / 354 rows. Device input, "
    "binding persistence, Learn UI, host dispatch, physical hardware, and "
    "Android/Linux app integration remain open."
)
STATUS = (
    f"The platform-neutral MIDI command core is published in "
    f"{IMPLEMENTATION_COMMIT}; native tests and an x64 MinGW compile pass. "
    "The core emits commands but does not yet select a device, persist global "
    "bindings, or dispatch into host preset/effect graphs."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public main snapshot {TONEGRID_REVISION}; the Multifx "
        "control core is a project-authored platform-neutral subset."
    ),
    "feature": (
        "Add a bounded MIDI command/event layer for preset recall and pedal "
        "bypass without device I/O or audio-callback work."
    ),
    "category": "global MIDI commands / control integration",
    "documented_controls": (
        "The pinned ToneGrid MidiController.h maps Program Change to a "
        "preset/rig slot and a Control Change rising edge at value >=64 to a "
        "pedal-bypass toggle. Bindings are global in midi.xml; continuous "
        "CC-to-parameter mapping and scene-specific assignment are not provided."
    ),
    "project_controls": (
        "A fixed 256-cell SPSC queue carries validated 1–16 channel messages "
        "to a serialized control thread. BindingSet has 192 unique targets "
        "(128 preset slots and up to 64 stable pedal IDs). Program Change emits "
        "a recall command for an assigned preset target. A CC crossing from "
        "below 64 to >=64 emits one toggle for an assigned pedal target; a "
        "release below 64 rearms it. Learn proposals are staged in a candidate "
        "binding set and installed only after the host confirms persistence. "
        "Queue overflow has a visible outcome and requires a fresh CC release "
        "then press to recover without replaying stale queued CC values. The "
        "host must serialize core control methods; only enqueue is called by "
        "the MIDI producer. Device selection, durable storage, UI, and host "
        "dispatch are not integrated. Future host dispatch must use the "
        "existing prepared sample-counted no-gap transition without restarting "
        "the audio route; the current core itself does not switch audio."
    ),
    "verification": {
        "native": (
            "`make -s test-midi-controller` passes 1/1 Release CTest. Coverage "
            "includes invalid message/target rejection, duplicate source and "
            "target rebinding, full target capacity, PC recall, CC edge "
            "threshold/rearm, Learn conflict and failed/successful persistence, "
            "overflow stale-event suppression, stopped-device reset, and "
            "3,072 ordered events across an SPSC producer/consumer thread pair."
        ),
        "windows_compile": (
            "`make -s windows-cross-build-midi-controller` configures the "
            "x86_64 MinGW toolchain with BUILD_TESTING=ON and successfully "
            "builds tabletfx_midi_controller_tests.exe. This is compile-only; "
            "Windows runtime/device input is not tested."
        ),
        "memory_and_cpu": (
            "Release sizeof() is 4 B/message, 1,152 B/fixed queue, and 4,032 B "
            "MidiControllerCore. All storage is bounded. The core executes on "
            "a control thread, so it adds 0% DSP/audio callback work and no "
            "audio state, buffers, fixed latency, or endpoint conversion. "
            "Control-event CPU is not benchmarked."
        ),
        "documentation": (
            "README.md records source behavior, implemented scope, memory, and "
            "host gaps. PROJECT_REQUIREMENTS.md defines the serialized host "
            "control path and fail-safe persistence/overflow behavior. "
            "`make -s test-docs` verifies 326 requirements / 354 tracked rows; "
            "research and whitespace checks pass."
        ),
    },
    "remaining": [
        "Connect physical MIDI input selection to the single-producer enqueue path on supported hosts.",
        "Persist/reload global bindings transactionally and expose MIDI Learn in host UI.",
        "Dispatch recall/toggle commands through the existing prepared sample-counted no-gap preset/effect transition on browser, Windows, Linux, and Android; test audible continuity without restarting audio or adding conversions.",
        "Exercise real MIDI devices and sustained host/device runtime manually.",
    ],
    "official_sources": {"urls": SOURCES},
    "source_urls": SOURCES,
    "qualification": (
        "This is an independent project-authored command core, not copied "
        "ToneGrid code, mapping defaults, midi.xml, preset schema, or UI. "
        "ToneGrid's application is AGPL-3.0-only. No source code or third-party "
        "content was copied or bundled; full control mapping, persistent state, "
        "device, and cross-host parity are not claimed."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    checkpoints = state.get("completed_checkpoints")
    if not isinstance(checkpoints, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in checkpoints if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate MIDI command-core records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing MIDI command-core record differs; inspect it")
    return matches[0]


def append_once(value: object, appendix: str, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"ToneGrid roadmap {label} must remain a string")
    count = value.count(appendix)
    if count == 0:
        return value + appendix
    if count == 1:
        return value
    raise ValueError(f"duplicate MIDI command-core appendix in {label}")


def validate_scope(roadmap: dict[str, object]) -> dict[str, object]:
    inventory = roadmap.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != TONEGRID_REVISION:
        raise ValueError("pinned ToneGrid main source revision changed")
    midi_scope = inventory.get("midi_controller_scope")
    if not isinstance(midi_scope, dict):
        raise ValueError("pinned MIDI controller source scope is missing")
    expected_source = f"{SOURCE_BASE}/Source/MidiController.h"
    if (midi_scope.get("source_path") != expected_source or
            midi_scope.get("program_change") != "Selects a preset/rig slot." or
            midi_scope.get("control_change") !=
            "A rising edge at value >=64 toggles pedal bypass." or
            midi_scope.get("binding_scope") != "Bindings are global in midi.xml."):
        raise ValueError("pinned ToneGrid MIDI source facts changed; re-audit before updating")
    return midi_scope


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    checkpoints = source.get("completed_checkpoints")
    if not isinstance(checkpoints, list) or any(not isinstance(item, dict) for item in checkpoints):
        raise ValueError("completed_checkpoints must remain an array of objects")
    existing = matching_record(source)
    if existing is not None:
        return copy.deepcopy(source)

    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")

    result = copy.deepcopy(source)
    roadmap = paired.processed_only.v3.roadmap(result)
    midi_scope = validate_scope(roadmap)
    midi_scope["multifx_status"] = MULTIFX_STATUS
    midi_scope["next_step"] = NEXT_STEP
    roadmap["project_controls"] = append_once(
        roadmap.get("project_controls"), PROJECT_CONTROLS_APPENDIX, "project_controls",
    )
    old_status = roadmap.get("status")
    history = roadmap.get("status_history")
    if not isinstance(old_status, str) or not isinstance(history, list):
        raise ValueError("ToneGrid roadmap status/history must remain valid")
    if old_status != STATUS:
        history.append({"date": DATE, "status": old_status})
        roadmap["status"] = STATUS
    verification = roadmap.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    verification["platform_neutral_midi_core"] = STATUS
    verification["documentation"] = append_once(
        verification.get("documentation"), DOCUMENTATION_APPENDIX, "documentation",
    )
    result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def require_published_implementation() -> None:
    paired.require_published_implementation()
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published MIDI command-core checkpoint is not recorded")
    print(
        "Verified published ToneGrid MIDI command-core checkpoint; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"queue={len(state['next_research'])}, independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if action == "verify":
        verify_state()
        return 0
    if updated == state:
        print("MIDI command-core checkpoint is already applied; no state changed.")
        return 0
    if action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one checkpoint ({len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}) and update only MIDI source status"
        )
        print("will preserve the 19-item queue and both independent research cursors")
    else:
        paired.processed_only.v3.v2.write_atomic(
            STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded MIDI command-core implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
