#!/usr/bin/env python3
"""Record published Windows MIDI host support in the ToneGrid audit ledger."""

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
NAME = "ToneGrid source adoption — native Windows WinMM MIDI host"
LINUX_NAME = "ToneGrid source adoption — native Linux JACK MIDI host"
COMMIT = "30368f99cd0b40f47eb8adcaa747f8e1637b7ca1"
REVISION = base.TONEGRID_REVISION
APPENDIX = (
    " The native Windows WASAPI preset host now accepts explicit WinMM input "
    "selection (`--list-midi-inputs`, `--midi-input INDEX`) and loads the "
    "bounded global binding map before audio starts. `m` and `k` transactionally "
    "learn Program Change preset-slot and Control Change stage-position "
    "targets; `r` reloads only while Learn is idle, and `x` cancels Learn. "
    "Program Change slots follow `--preset` argument order. CC stage targets "
    "are zero-based positions in the active preset, so moving stages changes "
    "a saved binding's target. The WinMM producer callback only validates and "
    "enqueues bounded MIDI data; serialized control-thread dispatch uses the "
    "prepared no-gap preset/effect handoff. This adds 0% audio DSP callback "
    "work, no audio buffer or endpoint conversion, and no switch latency. "
    "Linux JACK and Android app-side integrations remain separate; physical "
    "WinMM device behavior is untested."
)
OLD_README = (
    "Physical MIDI and native Windows/Linux/Android host integration remain open. "
    "Future host dispatch must use the existing prepared sample-counted no-gap "
    "handoff, keep the route running, preserve the single decode/shared "
    "Float32/final encode path, and pass audible-sample continuity tests."
)
NEW_README = (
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
STATUS = (
    f"Native Windows MIDI input, global binding startup/reload, transactional "
    f"Learn, and prepared PC/CC dispatch are published in {COMMIT}. Linux "
    "JACK integration and Android app-side integration remain separate; "
    "physical MIDI device behavior remains manual."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": "Windows x64 WinMM/WASAPI preset host; no physical MIDI device was tested.",
    "source_revision": {"main": REVISION, "checked_at": DATE},
    "feature": "Add explicit WinMM input selection, global binding startup/reload, transactional Learn, and prepared preset/effect MIDI dispatch.",
    "category": "global MIDI commands / Windows host integration",
    "project_controls": (
        "The host lists MIDI inputs and opens only an explicitly selected "
        "WinMM index. It loads the bounded global v1 binding file before audio "
        "starts, with a command-line path override. Preset Learn targets follow "
        "the `--preset` argument order; pedal Learn targets are zero-based "
        "positions in the active preset's stage order, so stage reordering "
        "changes the target. Reload is refused while Learn is armed. The "
        "WinMM callback enqueues validated short messages; serialized "
        "control-thread dispatch uses the existing prepared no-gap handoff."
    ),
    "verification": {
        "windows_host": "Windows host support tests pass 11/11, including packed message validation, startup file load, Learn commit/rollback, reload success/failure, and rejection while Learn is armed. MinGW and Wine CLI checks pass; no physical WinMM device was tested.",
        "shared_regressions": "`make -s test-midi-controller`, `make -s test-midi-binding-document`, and `make -s test-windows-switch-continuity` pass.",
        "resources": "The shared MIDI controller is 4,032 B and Win64 adapter state is 16 B. This adds 0% audio DSP callback work, no audio buffer or endpoint/inter-effect conversion, and no switching latency. Physical-device timing is unmeasured.",
    },
    "remaining": [
        "Complete native Linux JACK MIDI input and prepared command dispatch.",
        "Assess Android host integration only if an app-side audio route becomes available.",
        "Verify real MIDI devices and audible switching manually.",
    ],
    "official_sources": {"urls": [
        f"https://github.com/gbenselum/tonegrid-source/commit/{REVISION}",
        f"https://github.com/gbenselum/tonegrid-source/blob/{REVISION}/Source/MidiController.h",
    ]},
    "qualification": "Independent Windows host integration; no ToneGrid code or assets copied. CC targets use stage positions, so preset reordering can change the controlled effect. Physical MIDI behavior remains untested.",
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
        raise ValueError("existing Windows MIDI checkpoint differs or is duplicated")
    if not isinstance(source.get("next_research"), list) or len(source["next_research"]) != 19:
        raise ValueError("independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    result = copy.deepcopy(source)
    target = roadmap(result)
    later_host_checkpoint = any(row.get("name") == LINUX_NAME for row in rows)
    if not later_host_checkpoint:
        scope = target["source_inventory"]["midi_controller_scope"]
        scope["multifx_status"] = STATUS
        scope["next_step"] = (
            "Complete native Linux JACK MIDI input and prepared dispatch; keep "
            "Android open until an app-side audio host exists. Physical MIDI "
            "verification remains manual."
        )
    controls = target.get("project_controls")
    if not isinstance(controls, str):
        raise ValueError("project_controls must remain a string")
    occurrences = controls.count(APPENDIX)
    if occurrences > 1:
        raise ValueError("duplicate Windows MIDI project-controls appendix")
    if occurrences == 0:
        target["project_controls"] = controls + APPENDIX
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid verification must remain an object")
    verification["native_windows_midi_host"] = STATUS
    if not matches:
        result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def updated_readme(text: str) -> str:
    count = text.count(OLD_README)
    if count > 1:
        raise ValueError("README MIDI summary sentence is duplicated")
    if count == 1:
        return text.replace(OLD_README, NEW_README, 1)
    if NEW_README in text or "Native Windows and Linux now have MIDI input selection" in text:
        return text
    raise ValueError("README MIDI summary sentence is missing")


def run_test() -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    result = updated(state)
    matches = [row for row in result["completed_checkpoints"] if row.get("name") == NAME]
    if len(matches) != 1 or matches[0] != RECORD or updated(result) != result:
        raise AssertionError("checkpoint record or idempotence failed")
    for key in ("next_research", "continuation_cursor", "capability_audit_cursor", "current_checkpoint"):
        if result[key] != state[key]:
            raise AssertionError(f"independent state changed: {key}")
    readme = updated_readme(README_PATH.read_text(encoding="utf-8"))
    current_readme_marker = "Native Windows and Linux now have MIDI input selection"
    if (NEW_README not in readme and current_readme_marker not in readme) or OLD_README in readme:
        raise AssertionError("README replacement failed")
    altered = copy.deepcopy(state)
    roadmap(altered)["source_inventory"]["revision"] = "changed-source"
    try:
        updated(altered)
    except ValueError:
        pass
    else:
        raise AssertionError("changed source revision was accepted")
    print("Windows MIDI checkpoint tests passed (4 checks).")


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
        raise ValueError("Windows MIDI checkpoint or README update is missing")
    else:
        print(f"verified={NAME}; completed={len(state['completed_checkpoints'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
