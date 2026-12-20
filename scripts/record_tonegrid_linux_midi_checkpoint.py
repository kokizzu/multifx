#!/usr/bin/env python3
"""Record published Linux/JACK MIDI host support in the ToneGrid audit ledger."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_midi_controller_checkpoint as base

ROOT = base.ROOT
STATE_PATH = base.STATE_PATH
README_PATH = ROOT / "README.md"
DATE = "2026-12-21"
NAME = "ToneGrid source adoption — native Linux JACK MIDI host"
ANDROID_NAME = "ToneGrid source adoption — native Android MIDI host"
COMMIT = "a90adf5d2ea38d668544699041a061a150474096"
REVISION = base.TONEGRID_REVISION
APPENDIX = (
    " The Linux JACK host accepts an explicitly named MIDI output source, "
    "loads a bounded global binding map at startup, and exposes live Learn, "
    "clear, and binding-list commands. Repeatable `--midi-preset-slot SLOT "
    "FILE` options map Program Change target slots to validated preset files. "
    "PC recall and CC toggles use the prepared graph handoff. Pedal targets "
    "are zero-based positions in the active preset stage list, so reordering "
    "stages changes the binding's effect target. The JACK process callback "
    "reads at most 256 MIDI events per block and only validates/enqueues "
    "short messages. An event-count overrun cancels Learn and disables CC "
    "toggles until restart, while Program Change remains available. File I/O "
    "and graph preparation stay on the control thread. MIDI adds 0% DSP "
    "callback work and no audio buffer or sample conversion. The control loop "
    "polls every 10 ms while MIDI is enabled; event-to-sound latency and the "
    "incremental callback cost are not measured. Physical MIDI is untested."
)
OLD_README = (
    "Native Windows now has explicit WinMM input selection, global binding "
    "startup/reload, transactional Learn, and Program Change / Control Change "
    "dispatch through the existing prepared sample-counted no-gap handoff. "
    "Program Change targets follow `--preset` argument order; CC targets are "
    "zero-based active-preset stage positions, so moving stages changes their "
    "meaning. Linux JACK integration and Android app-side integration remain "
    "open; physical MIDI testing is manual. Other host integrations must keep "
    "the route running, preserve the one-decode/shared-Float32/final-encode "
    "path, and pass audible-sample continuity tests."
)
NEW_README = (
    "Native Windows and Linux now have MIDI input selection, global binding "
    "startup, transactional Learn, Program Change recall, and CC stage toggles "
    "through prepared sample-counted no-gap graph handoffs. Windows uses "
    "`--list-midi-inputs` and `--midi-input INDEX`; Linux uses "
    "`--list-midi-ports`, `--midi-input-port NAME`, and repeatable "
    "`--midi-preset-slot SLOT FILE`. Linux loads its global map from "
    "`$XDG_CONFIG_HOME/multifx/midi-bindings.bin`, falling back to "
    "`~/.config/multifx/midi-bindings.bin`, and accepts `--midi-binding-file` "
    "to override it. Program Change slots follow each host's configured slot "
    "mapping; CC targets are zero-based active-preset stage positions, so "
    "moving stages changes their meaning. Linux bounds process-callback scans "
    "to 256 MIDI events and disables CC toggles after overrun while keeping "
    "Program Change available. MIDI adds 0% audio DSP callback work, no audio "
    "buffer or endpoint/inter-effect conversion. Linux polls its control loop "
    "every 10 ms when MIDI is enabled; event-to-sound latency and incremental "
    "callback cost are unmeasured. Android app-side MIDI integration and "
    "physical Windows/Linux MIDI verification remain open. The same shared "
    "Float32 signal path and single endpoint decode/final encode remain in use."
)
STATUS = (
    f"Linux JACK MIDI source selection, global binding load/save, transactional "
    f"Learn, PC preset-slot recall, and CC stage-position toggles are published "
    f"in {COMMIT}. The callback scan is capped at 256 events; overflow cancels "
    "Learn and disables CC toggles until restart. File I/O and graph preparation "
    "stay off callback. Physical MIDI behavior and event-to-sound latency are "
    "unmeasured."
)
SCOPE_STATUS = (
    "Browser Web MIDI supports explicit input selection, global CC Learn/toggle, "
    "and stable-ID Program Change Learn/recall. Native Windows WinMM and Linux "
    f"JACK host dispatch are published in 30368f99cd0b40f47eb8adcaa747f8e1637b7ca1 "
    f"and {COMMIT}. Both use prepared graph handoffs; Linux caps callback event "
    "scans at 256 and disables CC after an overrun while preserving PC recall. "
    "Android app-side integration is open because no app host is available. "
    "Physical MIDI behavior and event-to-sound latency remain untested."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": "Linux JACK host control tests and prerecorded local-audio preset-graph regression; no physical MIDI device or JACK server was exercised.",
    "source_revision": {"main": REVISION, "checked_at": DATE},
    "feature": "Add explicit JACK MIDI source selection, global binding load/save and Learn, mapped preset recall, and stage-position pedal toggles.",
    "category": "global MIDI commands / Linux host integration",
    "project_controls": (
        "Use `--list-midi-ports` to inspect JACK ports and "
        "`--midi-input-port NAME` to select the exact MIDI output source. The "
        "host reads its bounded global binding file at startup; Learn and clear "
        "persist on the control thread, and clear is rejected while Learn is "
        "armed. Repeatable `--midi-preset-slot SLOT FILE` maps PC targets 0–127 "
        "to validated preset files. CC pedal targets 0–63 resolve as zero-based "
        "positions in the active stage list, so reordering stages changes the "
        "target. The JACK process callback processes at most 256 events and "
        "only decodes/enqueues supported short messages. A larger event batch "
        "cancels Learn and disables CC toggles until restart; Program Change "
        "recall remains available. A 10 ms control-loop poll is used with MIDI "
        "enabled; event-to-sound latency is not measured."
    ),
    "verification": {
        "host": "`make -s test-linux-jack-host` passes all 13 CTest cases, including MIDI CLI parsing, message enqueue/PC/CC mapping, Learn preservation, bounded callback work, and fail-closed absent stage positions.",
        "prepared_graph": "`make -s test-linux-jack-preset-graph` passes the local 48 kHz stereo prepared-graph regression: 0/20,000 steady and 0/60 transition deadline misses, zero callback allocations, 0.01538% transition p95 of a 2.667 ms budget, and a non-silent transition RMS. This validates the reused graph handoff, not MIDI event-to-sound timing.",
        "resources": "The shared MIDI controller is 4,032 B including a 1,152 B queue. The Linux MIDI path adds 0% DSP callback work and no audio buffer or conversion; incremental JACK callback time and per-slot document memory are unmeasured.",
        "manual": "Real JACK MIDI source connection, physical PC/CC controls, and audible switching remain manual checks.",
    },
    "remaining": [
        "Verify actual JACK MIDI source connection, Learn/persistence, PC recall, CC toggles, and audible graph transitions on hardware.",
        "Measure event-to-sound control latency and incremental JACK callback CPU on target hardware.",
        "Add Android MIDI only when an app-side audio host is available.",
    ],
    "official_sources": {"urls": [
        f"https://github.com/gbenselum/tonegrid-source/commit/{REVISION}",
        f"https://github.com/gbenselum/tonegrid-source/blob/{REVISION}/Source/MidiController.h",
    ]},
    "qualification": "Independent Linux host integration; no ToneGrid code/assets copied. Pedal bindings use stage positions, not stable effect IDs. JACK server/device behavior and event-to-sound latency are untested.",
    "implementation_commit": COMMIT,
    "status": STATUS,
}


def roadmap(state: dict[str, object]) -> dict[str, object]:
    value = base.paired.processed_only.v3.roadmap(state)
    inventory = value.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != REVISION:
        raise ValueError("pinned ToneGrid main source revision changed")
    if not isinstance(inventory.get("midi_controller_scope"), dict):
        raise ValueError("pinned MIDI controller source scope is missing")
    return value


def updated(source: dict[str, object]) -> dict[str, object]:
    rows = source.get("completed_checkpoints")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("completed_checkpoints must remain an array of objects")
    matches = [row for row in rows if row.get("name") == NAME]
    if len(matches) > 1 or (matches and matches[0] != RECORD):
        raise ValueError("existing Linux MIDI checkpoint differs or is duplicated")
    if not isinstance(source.get("next_research"), list) or len(source["next_research"]) != 19:
        raise ValueError("independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    result = copy.deepcopy(source)
    target = roadmap(result)
    later_host_checkpoint = any(row.get("name") == ANDROID_NAME for row in rows)
    if not later_host_checkpoint:
        scope = target["source_inventory"]["midi_controller_scope"]
        scope["multifx_status"] = SCOPE_STATUS
        scope["next_step"] = (
            "Manually verify Windows and Linux MIDI devices and audible no-gap "
            "switches; measure target-device event-to-sound latency and callback "
            "overhead. Android app-side integration remains open until a native "
            "audio host exists."
        )
    controls = target.get("project_controls")
    if not isinstance(controls, str):
        raise ValueError("project_controls must remain a string")
    count = controls.count(APPENDIX)
    if count > 1:
        raise ValueError("duplicate Linux MIDI project-controls appendix")
    if count == 0:
        target["project_controls"] = controls + APPENDIX
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid verification must remain an object")
    verification["native_linux_midi_host"] = STATUS
    if not matches:
        result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def updated_readme(text: str) -> str:
    count = text.count(OLD_README)
    if count > 1:
        raise ValueError("README MIDI host summary is duplicated")
    if count == 1:
        return text.replace(OLD_README, NEW_README, 1)
    if NEW_README in text or "Native Windows and Linux now have MIDI input selection" in text:
        return text
    raise ValueError("README Windows MIDI host summary is missing")


def run_test() -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    result = updated(state)
    matches = [row for row in result["completed_checkpoints"] if row.get("name") == NAME]
    if len(matches) != 1 or matches[0] != RECORD or updated(result) != result:
        raise AssertionError("Linux MIDI record or idempotence failed")
    for key in ("next_research", "continuation_cursor", "capability_audit_cursor", "current_checkpoint"):
        if result[key] != state[key]:
            raise AssertionError(f"independent state changed: {key}")
    readme = updated_readme(README_PATH.read_text(encoding="utf-8"))
    if NEW_README not in readme or OLD_README in readme:
        raise AssertionError("README Linux MIDI replacement failed")
    altered = copy.deepcopy(state)
    roadmap(altered)["source_inventory"]["revision"] = "changed-source"
    try:
        updated(altered)
    except ValueError:
        pass
    else:
        raise AssertionError("changed ToneGrid source revision was accepted")
    print("Linux MIDI checkpoint tests passed (4 checks).")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify", "test"))
    action = parser.parse_args().action
    if action == "test":
        run_test()
        return 0
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", COMMIT, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    result = updated(state)
    old_readme = README_PATH.read_text(encoding="utf-8")
    new_readme = updated_readme(old_readme)
    if action == "plan":
        print(f"checkpoint={NAME}")
        print(f"implementation_commit={COMMIT}")
        print(f"completed_checkpoints={len(state['completed_checkpoints'])} -> {len(result['completed_checkpoints'])}")
        print(f"README.md={'update' if old_readme != new_readme else 'already current'}")
        print("next_research=19; independent cursors preserved")
    elif action == "apply":
        if result != state:
            base.paired.processed_only.v3.v2.write_atomic(
                STATE_PATH, json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            )
        if new_readme != old_readme:
            temporary = README_PATH.with_suffix(".md.tmp")
            temporary.write_text(new_readme, encoding="utf-8")
            temporary.replace(README_PATH)
        print(f"recorded={NAME}; implementation={COMMIT}")
    elif result != state or new_readme != old_readme:
        raise ValueError("Linux MIDI checkpoint or README update is missing")
    else:
        print(f"verified={NAME}; completed={len(state['completed_checkpoints'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
