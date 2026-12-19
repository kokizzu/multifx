#!/usr/bin/env python3
"""Record the independently authored MBC profile-bank checkpoint."""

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
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-20"
NAME = "ToneGrid bassv1 — project-authored MBC starting profile data"
IMPLEMENTATION_COMMIT = "cedc64b9e5ff56eb6f79f3bde6b8316faaf46cc3"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_BASSV1 = "a148f8d77df108d98e5be14ebc354c0a29e05820"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_BASSV1}"
SOURCES = [
    f"https://github.com/gbenselum/tonegrid-source/compare/{TONEGRID_MAIN}...{TONEGRID_BASSV1}",
    f"{SOURCE_BASE}/Source/Effects/TriComp/TriCompProcessor.h",
    f"{SOURCE_BASE}/Source/Modules/Play/UI/BassRackView.h",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "ToneGrid public main remains pinned at "
        f"{TONEGRID_MAIN}; feature/bassv1 is an unmerged source snapshot at "
        f"{TONEGRID_BASSV1}. No physical audio device was tested."
    ),
    "feature": (
        "Add a static bank of eight complete, project-authored starting "
        "parameter snapshots for existing Dynamics Multiband Compressor "
        "ID 45, without a new picker row, DSP mode, or source-parity claim."
    ),
    "category": "ToneGrid source comparison / Multiband Compressor profile data",
    "source_revision": {
        "main": TONEGRID_MAIN,
        "unmerged_feature_bassv1": TONEGRID_BASSV1,
    },
    "documented_controls": (
        "The unmerged bassv1 branch presents eight Bass Rack macro presets; "
        "this branch is not ToneGrid main behavior. Its macro UI and version-1 "
        "Bass Rack saved-state path are separate from project data values."
    ),
    "project_controls": (
        "Neutral Default exactly matches the existing MBC constructor; the "
        "other seven complete snapshots use independently selected values and "
        "project names. Values are compile-time bounded; optional processing "
        "modes remain off. The bank is not wired to a selector or persistence, "
        "does not copy ToneGrid names/tuples, and does not represent the "
        "branch's macro bank."
    ),
    "verification": {
        "native": (
            "make -s test-multiband-compressor passes the profile-count, "
            "unique-name/ID, complete-range, clean-mode, neutral-default, "
            "and constructor-preservation checks."
        ),
        "windows": (
            "The Windows WASAPI MBC regression passes with 2,528 B effect "
            "state, 11,472 B processor state, zero callback allocations and "
            "zero deadline misses. This static data bank is not yet consumed "
            "by the Windows host."
        ),
        "switching_and_boundaries": (
            "Native realtime graph, Windows WASAPI switch continuity, Linux "
            "JACK prepared-graph switching, Android PCM boundary (8/8 cases), "
            "and HeadlessChrome 151 effect/preset continuity on local "
            "Guitar-TECHS stereo DI pass. Browser transitions are 256 frames, "
            "audible, memory-stable, and do not restart the Worklet."
        ),
        "dsp_memory_and_audio_boundary": (
            "The profile table is metadata only and is not linked into the "
            "audio-processing product path: 0% DSP callback work, 0 added "
            "per-instance/audio-state bytes, no buffer, and no fixed latency. "
            "Endpoint decode/encode remains at host boundaries with shared "
            "Float32 between effects; no per-effect ADC/DAC or PCM conversion. "
            "Browser benchmark callback time and physical-device behavior "
            "were not measured in this data-only checkpoint."
        ),
        "documentation": (
            "make -s test-docs verifies 326 requirements / 354 tracked rows; "
            "git diff --check passes."
        ),
    },
    "remaining": [
        "Expose the project-authored bank through a user-facing Bass Rack/MBC macro selector and persist its supported values.",
        "Implement and persist the remaining project-authored Bass mode across supported native, browser/WASM, Windows, Linux, and Android routes.",
        "Do not treat this data bank as ToneGrid's unmerged macro presets or as algorithm, sound, or state parity.",
        "Human listening, physical audio-device switching, and sustained target-device timing remain manual.",
    ],
    "official_sources": {"urls": SOURCES},
    "source_urls": SOURCES,
    "qualification": (
        "This is independent project-authored parameter data, not ToneGrid "
        "code, preset tuples, UI, DSP, sound, or saved-state parity. The "
        "feature/bassv1 branch is unmerged; source data and assets were not "
        "copied or bundled."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"The static profile-data implementation is published in "
        f"{IMPLEMENTATION_COMMIT} on upstream main. Its native tests, MBC "
        "Windows regression, host-boundary/switching checks, docs, and "
        "whitespace validation pass; selector/persistence and manual checks "
        "remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_main() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def validate_guard_state(state: dict[str, object]) -> None:
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or not isinstance(latest, dict):
        raise ValueError("current checkpoint and latest audit must remain objects")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must remain an array of objects")
    roadmap = next(
        (item for item in records
         if item.get("name") == "ToneGrid full-source feature adoption roadmap"),
        None,
    )
    if not isinstance(roadmap, dict):
        raise ValueError("the existing ToneGrid source roadmap record is missing")
    inventory = roadmap.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != TONEGRID_MAIN:
        raise ValueError("the pinned ToneGrid main source revision changed")


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in records if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate MBC profile-bank research records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing MBC profile-bank record differs; inspect it")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_guard_state(source)
    if matching_record(source) is not None:
        return copy.deepcopy(source)
    result = copy.deepcopy(source)
    result["updated"] = DATE
    result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    return result


def find_array_bounds(text: str) -> tuple[int, int]:
    match = re.search(r'(?m)^  "completed_checkpoints"\s*:\s*\[', text)
    if match is None:
        raise ValueError("top-level completed_checkpoints array was not found")
    opening = text.index("[", match.start())
    depth = 0
    in_string = False
    escaped = False
    for index in range(opening, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                return opening, index
    raise ValueError("completed_checkpoints array has no closing bracket")


def build_updated_text(original: str) -> str:
    source = json.loads(original)
    expected = build_updated_state(source)
    if expected == source:
        return original
    opening, _ = find_array_bounds(original)
    serialized = textwrap.indent(json.dumps(RECORD, ensure_ascii=False, indent=2), "    ")
    updated = original[:opening + 1] + "\n" + serialized + "," + original[opening + 1:]
    updated, count = re.subn(
        r'(?m)^(  "updated"\s*:\s*)"[^"]*"',
        rf'\g<1>"{DATE}"', updated, count=1,
    )
    if count != 1 or json.loads(updated) != expected:
        raise ValueError("format-preserving ledger update failed validation")
    return updated


def write_atomic(path: Path, text: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(text)
        temp_path = Path(temporary.name)
    os.replace(temp_path, path)


def verify_state() -> None:
    require_published_main()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_guard_state(state)
    if matching_record(state) is None:
        raise ValueError("MBC profile-bank checkpoint has not been applied")
    print(
        "Verified ToneGrid MBC profile-bank ledger; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"queue={len(state['next_research'])}, independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_main()
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    validate_guard_state(state)
    if action == "verify":
        verify_state()
        return 0
    if matching_record(state) is not None:
        print("MBC profile-bank result is already recorded; no state changed.")
        return 0
    updated = build_updated_text(original)
    if action == "plan":
        print(f"verified published implementation: {IMPLEMENTATION_COMMIT}")
        print("will prepend one MBC profile-bank record and preserve all cursors and queues")
    else:
        write_atomic(STATE_PATH, updated)
        print(f"Recorded {NAME}; prior history and independent queues are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
