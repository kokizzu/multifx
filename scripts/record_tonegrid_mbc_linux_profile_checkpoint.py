#!/usr/bin/env python3
"""Append the published Linux/JACK MBC profile-host checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / "research-state.json"
DATE = "2026-12-21"
NAME = "ToneGrid comparison — Linux/JACK MBC profile selection"
IMPL = "cc78ff5ff2fbfe3326593ce53e6546d89177cf70"
SAVE_AS_NAME = "ToneGrid comparison — Linux/JACK MBC profile Save As"
SAVE_AS_IMPL = "48cf5832cd03d2f26e1ba6742e6f9375586507e8"
MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
BASSV1 = "a148f8d77df108d98e5be14ebc354c0a29e05820"

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": f"ToneGrid main is pinned at {MAIN}; feature/bassv1 at {BASSV1} remains unmerged. Validation used Linux JACK and the checked-in local Guitar-TECHS DI, not a physical interface.",
    "feature": "Expose the independently authored eight-profile MBC bank in the Linux/JACK saved-preset host without adding an effect stage.",
    "category": "ToneGrid comparison / Linux JACK MBC profiles",
    "source_revision": {"tonegrid_main": MAIN, "unmerged_feature_bassv1": BASSV1},
    "project_controls": "`mbc-profiles` lists stable project IDs; `mbc-profile <STAGE-ID> <PROFILE-ID>` applies all 38 typed values to one complete v2 MBC stage in the active base or scene. It preserves enabled/bypass state and other stages/scenes. Changes update the in-memory document for later scene changes in this process; they do not rewrite the loaded preset or survive restart.",
    "verification": {
        "host_tests": "`make -s test-linux-jack-host` passes 13/13, including command parsing and rejection of incomplete or trailing input.",
        "prerecorded_audio_handoff": "`make -s test-linux-jack-preset-graph` passes with the checked-in local Guitar-TECHS DI. The MBC case applies a scene profile through the prepared graph bridge; four callback blocks remain finite and non-silent, adjacent steps stay below 0.75, callback allocations are zero, and retired graphs are reclaimed off callback. Tests cover all 38 typed values, rollback, bypass preservation, and independent base/scene/stage state.",
        "performance_memory_and_boundaries": "The selector adds no stage, retained MBC DSP state, steady per-sample operation, fixed latency, or per-effect/endpoint PCM conversion. General Linux JACK graph p95 is 0.02775% of a 2.6667 ms budget with zero misses; this is not isolated profile cost. Existing whole-MBC state is 2,528 B. Profile-only CPU and graph-overlap memory are unmeasured.",
        "publication": f"Implementation {IMPL} is published on origin/main at zero ahead/behind; `git diff --check` passes.",
    },
    "remaining": [
        "Linux live profile changes are process-local; native Save As for this command remains open.",
        "Android saved-preset application and scene controls remain open because no application shell is integrated.",
        "Physical Linux endpoint playback and human listening remain manual.",
        "Browser callback CPU, profile-only CPU, and transition-overlap memory remain unmeasured.",
        "Do not describe the project-authored profiles as ToneGrid macro, DSP, sound, preset, or saved-state parity.",
    ],
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{MAIN}",
        f"https://github.com/gbenselum/tonegrid-source/compare/{MAIN}...{BASSV1}",
    ],
    "qualification": "No ToneGrid source code, assets, names, or parameter tuples were copied. The compared feature/bassv1 branch is unmerged and does not describe shipped main behavior.",
    "implementation_commit": IMPL,
    "status": f"Linux/JACK MBC profile listing and active base/scene application are published in {IMPL} on origin/main. Focused host and local-guitar graph tests pass. Apply is in-session only; Android UI, physical listening, and isolated CPU/overlap-memory measurements remain open.",
}

SAVE_AS_RECORD: dict[str, object] = {
    "name": SAVE_AS_NAME,
    "date": DATE,
    "device": f"ToneGrid main is pinned at {MAIN}; validation used an offline Linux/JACK preset-host command and the checked-in local Guitar-TECHS DI graph regression, not a physical interface.",
    "feature": "Add an offline Save As path for the project-authored Linux/JACK Multiband Compressor profile bank.",
    "category": "ToneGrid comparison / Linux JACK MBC profile persistence",
    "source_revision": {"tonegrid_main": MAIN},
    "project_controls": "`--mbc-profile STAGE-ID PROFILE-ID --save-as PATH` applies all 38 typed values of one known project profile to one complete v2 Multiband Compressor stage in the preset base; optional `--scene SCENE-ID` scopes the values to that scene. Save As requires a new sibling path, preserves the source and relative asset references, and exits before opening JACK. It rejects missing/invalid profiles, invalid targets, unrelated playback/library options, and occupied destinations without writing the source.",
    "verification": {
        "offline_save_as_cli": "`make -s test-linux-jack-mbc-profile-save-as` passes 1/1. It verifies base and scene-local values, all 38 parameters, source preservation, missing Save As rejection, occupied-target preservation, and unknown-profile rejection; successful commands do not start JACK.",
        "host_and_audio_regressions": "`make -s test-linux-jack-host` passes 13/13; `make -s test-linux-jack-preset-graph` passes 1/1 on the checked-in Guitar-TECHS DI with finite/non-silent transition output, zero callback allocations, and zero deadline misses.",
        "resource_and_boundaries": "This offline document operation adds 0% audio-callback DSP, no audio buffer or endpoint/inter-effect sample conversion, and no live latency. Control-path CPU/RSS are unmeasured; existing MBC profile-only CPU and graph-overlap memory are also unmeasured.",
        "publication": f"Implementation {SAVE_AS_IMPL} is published on origin/main at zero ahead/behind; `git diff --check` passes.",
    },
    "remaining": [
        "Android saved-preset and scene profile UI remains open because there is no integrated Android application shell.",
        "Physical Linux/JACK endpoint playback and human audition remain manual.",
        "Control-path CPU/RSS, profile-only CPU, and old/new graph overlap memory remain unmeasured.",
        "Do not describe this project-authored control path as ToneGrid profile or saved-state parity.",
    ],
    "source_urls": [f"https://github.com/gbenselum/tonegrid-source/tree/{MAIN}"],
    "qualification": "No ToneGrid source code, assets, or preset data were copied. The native Save As behavior is independently authored and remains distinct from ToneGrid's controls and preset format.",
    "implementation_commit": SAVE_AS_IMPL,
    "status": f"Linux/JACK MBC profile Save As is published in {SAVE_AS_IMPL} on origin/main and covered by offline CLI, host, and prerecorded graph regressions. Android UI, physical listening, and control-path/profile-specific resource measurements remain open.",
}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def require_published_main() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    for implementation in (IMPL, SAVE_AS_IMPL):
        subprocess.run(["git", "merge-base", "--is-ancestor", implementation, "FETCH_HEAD"], cwd=ROOT, check=True, capture_output=True, text=True)


def validate(state: dict[str, object]) -> None:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must remain an object array")
    roadmap = next((item for item in records if item.get("name") == "ToneGrid full-source feature adoption roadmap"), None)
    inventory = roadmap.get("source_inventory") if isinstance(roadmap, dict) else None
    if not isinstance(inventory, dict) or inventory.get("revision") != MAIN:
        raise ValueError("pinned ToneGrid main revision changed")
    if not isinstance(state.get("next_research"), list) or len(state["next_research"]) != 19:
        raise ValueError("independent 19-item research queue changed")
    for key in ("current_checkpoint", "latest_audit", "continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    matches = [item for item in records if item.get("name") == NAME]
    if len(matches) > 1 or (matches and matches[0] != RECORD):
        raise ValueError("duplicate or changed Linux MBC checkpoint record")
    save_as_matches = [item for item in records if item.get("name") == SAVE_AS_NAME]
    if len(save_as_matches) > 1 or (save_as_matches and save_as_matches[0] != SAVE_AS_RECORD):
        raise ValueError("duplicate or changed Linux MBC Save As checkpoint record")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate(source)
    result = copy.deepcopy(source)
    if not any(item.get("name") == SAVE_AS_NAME for item in result["completed_checkpoints"]):
        result["updated"] = DATE
        result["completed_checkpoints"].insert(0, copy.deepcopy(SAVE_AS_RECORD))
    return result


def updated_text(original: str) -> str:
    source = json.loads(original)
    validate(source)
    if any(item.get("name") == SAVE_AS_NAME for item in source["completed_checkpoints"]):
        return original
    match = re.search(r'(?m)^  "completed_checkpoints"\s*:\s*\[', original)
    if match is None:
        raise ValueError("completed_checkpoints array not found")
    opening = original.index("[", match.start())
    serialized = textwrap.indent(json.dumps(SAVE_AS_RECORD, ensure_ascii=False, indent=2), "    ")
    result = original[:opening + 1] + "\n" + serialized + "," + original[opening + 1:]
    result, count = re.subn(r'(?m)^(  "updated"\s*:\s*)"[^"]*"', rf'\g<1>"{DATE}"', result, count=1)
    expected = build_updated_state(source)
    if count != 1 or json.loads(result) != expected:
        raise ValueError("ledger insertion did not preserve all other state")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_main()
    original = STATE.read_text(encoding="utf-8")
    state = json.loads(original)
    validate(state)
    present = any(item.get("name") == SAVE_AS_NAME for item in state["completed_checkpoints"])
    if action == "verify":
        if not present:
            raise ValueError("Linux MBC profile Save As record has not been applied")
        print(f"Verified Linux MBC profile Save As ledger: {len(state['completed_checkpoints'])} checkpoints; 19 queued; independent cursors preserved.")
    elif present:
        print("Linux MBC profile Save As result is already recorded; no state changed.")
    elif action == "plan":
        print(f"published implementation: {SAVE_AS_IMPL}")
        print("will prepend one Linux MBC profile Save As checkpoint while preserving history, cursors, and all 19 queued items")
    else:
        content = updated_text(original)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=STATE.parent, prefix=".research-state-", suffix=".tmp", delete=False) as temporary:
            temporary.write(content)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE)
        print(f"Recorded {SAVE_AS_NAME}; prior history and independent queues are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
