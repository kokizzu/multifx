#!/usr/bin/env python3
"""Plan or record the published Formant software-expression checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
FEATURE_COMMIT = "d15f7f30cd38706fbc4087956f47904cfc943a6a"
EXPECTED_CURRENT = "Fractal FM9-family Multi-Delay Diffusor capacity"
NAME = "Fractal FM9-family Formant Control software Expression source"
DATE = "2026-12-12"
GUIDE = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=52"
)
DOWNLOADS = "https://www.fractalaudio.com/fm9-downloads/"
SOURCES = [
    {
        "title": "Fractal Audio Blocks Guide",
        "url": GUIDE,
        "revision": (
            "November 2026 issue; checked 2026-12-12. Printed p. 51 says "
            "Formant Control can be assigned to an LFO, expression pedal, or "
            "another modifier source. Formant-specific ranges, defaults, "
            "scaling, DSP, and latency are unpublished."
        ),
    },
    {
        "title": "FM9 Downloads",
        "url": DOWNLOADS,
        "revision": (
            "Manufacturer download listing checked 2026-12-12; v12.0 is listed "
            "for FM9 Original/Turbo but Mark II Turbo is not named separately. "
            "The compared unit's installed firmware is unknown."
        ),
    },
]
SOURCE_URLS = [source["url"] for source in SOURCES]

CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Fractal FM9 family; exact FM9 Mark II Turbo applicability and "
        "installed firmware remain unknown."
    ),
    "feature": (
        "Added a project-authored software Expression source to the existing "
        "Formant Filter at picker ID 43, preserving Manual as default. Browser "
        "position is interactive; offline CLI and Windows WASAPI provide "
        "static startup positions. No physical input or picker-count change."
    ),
    "picker_index": 43,
    "display_number": 44,
    "category": "Filter",
    "documented_controls": (
        "The November 2026 Blocks Guide, printed p. 51, says Formant Control "
        "can be assigned to an LFO, expression pedal, or another modifier "
        "source and places Start/Mid/End at minimum/center/maximum. It does "
        "not publish Formant-specific numeric ranges/defaults, scaling, DSP, "
        "or latency. FM9 Downloads lists v12.0 for Original/Turbo without "
        "separately naming Mark II Turbo; exact applicability and installed "
        "firmware remain unknown."
    ),
    "project_controls": (
        "Project-authored normalized software position maps heel 0.0 to "
        "Control 0% and toe 1.0 to Control 100%, using the existing 10 ms "
        "filter transition. No expression-specific per-sample work, audio "
        "buffer, or fixed latency is added. Native/Windows effect state is "
        "696 B and active browser/WASM effect state is 676 B."
    ),
    "status": (
        f"Feature commit {FEATURE_COMMIT} is verified on origin/main at zero "
        "ahead/behind. Focused native and browser/WASM checks pass, including "
        "168/168 CTests, offline CLI endpoint equivalence, six local-guitar "
        "browser captures, Windows host tests, and a 108-step MinGW build. "
        "Matched Manual/Expression p95 callback shares were 0.0968%/0.0975%; "
        "the single-run difference does not establish incremental CPU cost. "
        "Listening, physical input, target-device timing, exact model/firmware "
        "applicability, and hardware parity remain open or unknown."
    ),
    "verification": {
        "native_and_cli": (
            "make -s test-formant-filter passes. make -s "
            "web-test-formant-control-lfo passes documentation validation, "
            "13 fixture-safety checks, six effect-descriptor checks, Chrome "
            "startup, and 168/168 CTests. Offline CLI guitar-DI renders at "
            "expression heel/toe match equivalent manual Control positions "
            "within 0.000001 maximum sample error; native regression covers "
            "moving position, finite recovery, fixed state, and no process "
            "allocation."
        ),
        "browser": (
            "HeadlessChrome 151 used 48,000 frames of existing local "
            "Guitar-TECHS DI at 48 kHz through the normal Play path. Six "
            "captures cover Manual/LFO/expression and Thru/Mute; Expression "
            "heel-to-toe difference RMS is 0.0554548, with active effect state "
            "676 B."
        ),
        "windows": (
            "make -s test-windows-host passes 1/1, including static-position "
            "parser bounds, wrong-effect rejection, exact shared-DSP output "
            "against prerecorded guitar, and zero callback allocations. "
            "make -s windows-cross-build passes all 108 MinGW build steps. "
            "Live Windows endpoint playback is untested."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo/128-frame "
            "callbacks (2.667 ms), 2,000 warm-up/5,000 measured calls. Matched "
            "Manual p50/p95/p99/p99.9/max is "
            "0.0964/0.0968/0.0979/0.3473/0.7650%; Expression is "
            "0.0964/0.0975/0.0979/0.3266/0.4485%. The p95 difference is "
            "+0.0007 percentage points in one run and does not establish a "
            "stable incremental CPU cost. State is 696 B native and 676 B "
            "active browser/WASM. No added algorithmic latency or processing "
            "allocation is measured. These are isolated desktop processor-call "
            "shares, not target-device or Fractal DSP measurements."
        ),
        "documentation": (
            "Details are in brand/FRACTAL.md and synchronized "
            "EFFECTS_MATRIX.md, FLAGSHIP_EFFECT_COMPARISON.md, "
            "IMPLEMENTATION_CHECKLIST.md, RESEARCH.md, and "
            "LATENCY_AND_QUALITY.md. make -s test-docs verifies 330 source "
            "requirements / 352 tracked rows; make -s research-verify passes "
            "before this ledger update."
        ),
    },
    "remaining": [
        "Physical expression-pedal/MIDI input routing is not implemented.",
        "Human listening and physical Fractal comparison remain manual.",
        "Exact FM9 Mark II Turbo applicability and the comparison unit's installed firmware remain unknown.",
        "Target-device CPU/timing and physical Windows endpoint playback remain untested.",
        "EQF-13 humanizer-style movement remains unimplemented.",
    ],
    "official_sources": SOURCES,
    "official_source": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "This is a project-authored software input that maps expression "
        "position to the existing Control parameter. It is not physical "
        "pedal/MIDI routing or Fractal modifier assignment and does not claim "
        "Fractal algorithm, settings, DSP, or sound parity. Exact model and "
        "firmware applicability remain unknown."
    ),
}


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def assert_published_feature() -> str:
    if git_text("branch", "--show-current") != "main":
        raise ValueError("research checkpoint must be applied on primary main")
    head = git_text("rev-parse", "HEAD")
    upstream = git_text("rev-parse", "origin/main")
    if head != upstream:
        raise ValueError("HEAD must equal freshly fetched origin/main before apply")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", FEATURE_COMMIT, "origin/main"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return head


def prepend_or_replace(records: list, value: dict) -> None:
    records[:] = [
        record
        for record in records
        if not (
            isinstance(record, dict)
            and record.get("name") == value["name"]
            and record.get("date") == value["date"]
        )
    ]
    records.insert(0, copy.deepcopy(value))


def updated_state(state: dict) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == NAME:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if len(state.get("completed_checkpoints", [])) != 195:
        raise ValueError("completed checkpoint count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 78:
        raise ValueError("active goal checkpoint count changed; inspect before applying")

    result = copy.deepcopy(state)
    checkpoint = copy.deepcopy(CHECKPOINT)
    active_record = {
        key: checkpoint[key]
        for key in (
            "name",
            "date",
            "device",
            "feature",
            "category",
            "picker_index",
            "display_number",
            "status",
        )
    }
    prepend_or_replace(result["completed_checkpoints"], checkpoint)
    prepend_or_replace(result["active_goal_checkpoints"], active_record)
    result["updated"] = DATE
    result["previous_checkpoint_commit"] = FEATURE_COMMIT
    result["previous_checkpoint"] = copy.deepcopy(current)
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in (
            "name",
            "date",
            "category",
            "picker_index",
            "display_number",
            "status",
        )
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    next_feature = (
        "Next assess and implement a synchronized Stadium Dynamics external "
        "detector input, starting with a supported same-device multichannel "
        "route. Preserve the existing one-input defaults and do not claim "
        "support for unsynchronized independent devices. Then continue Prime "
        "Vocal Harmony second-source routing and preserve the independent "
        "expression-volume, footswitch-display, and general research queues."
    )
    for cursor_name in ("continuation_cursor", "capability_audit_cursor"):
        cursor = result.get(cursor_name)
        if isinstance(cursor, dict):
            cursor["next_device"] = "Line 6 Helix Stadium XL"
            cursor["next_feature"] = next_feature
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    head = git_text("rev-parse", "HEAD")
    if mode == "apply":
        head = assert_published_feature()
    result = updated_state(state)
    already_current = state.get("current_checkpoint", {}).get("name") == NAME
    print(f"Checkpoint: {NAME} (Filter picker ID 43)")
    print(f"Published feature commit: {FEATURE_COMMIT}")
    print(f"Publication base HEAD: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print(f"Independent research items preserved: {len(result['next_research'])}")
    print("Next: Line 6 Helix Stadium XL external detector routing")
    if already_current:
        print("Already current; research-state.json unchanged")
        return 0
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0

    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="\n",
        dir=ROOT,
        prefix=".research-state-",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)
    print("Updated latest/current/previous state, histories, and both task cursors.")
    print("Prior audit records and independent research queues were preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
