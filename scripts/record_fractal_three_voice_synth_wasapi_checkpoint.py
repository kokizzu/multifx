#!/usr/bin/env python3
"""Plan, apply, and verify the published Fractal Synth WASAPI checkpoint."""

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
EXPECTED_CURRENT = (
    "Fender Tone Master Pro Large Hall High/Low EQ — "
    "project-authored Hall Reverb mapping"
)
CHECKPOINT = {
    "name": "Fractal FM9-family Three-Voice Synth — Windows WASAPI live-host route",
    "date": "2026-12-14",
    "device": "Fractal FM9-family Blocks Guide; exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
    "feature": "Expose existing project Pitch ID 78 in the Windows WASAPI live host; preserve picker membership and existing DSP.",
    "category": "Pitch / Windows host route",
    "picker_index": 78,
    "display_number": 79,
    "documented_controls": (
        "The November 2026 Fractal Blocks Guide, printed pp. 4 and 102, describes "
        "the Synth's three-oscillator monophonic tracking, global Guitar/Bass range, "
        "per-voice controls, Mix/Level/Balance, Bypass Mode, and Global Mix. The "
        "guide does not publish most bounds/defaults, exact Synth bypass choices, "
        "DSP cost, or latency. FM9 downloads list v12.0 for Original/Turbo without "
        "a separate Mark II Turbo entry; installed firmware is unknown."
    ),
    "project_controls": (
        "The Windows live host selects existing Pitch ID 78 with "
        "--effect fractal-three-voice-synth and accepts project-authored tracking, "
        "voice, output Level, Mix, Balance, Global Mix, and THRU/MUTE bypass options. "
        "It configures the existing Synth before callback processing, preserves the "
        "Guitar/Sawtooth/50%-Mix default and 96 kHz ceiling, and adds no picker row, "
        "DSP stage, effect state, fixed sample latency, or callback allocation. "
        "The existing effect-memory accessor reports 1,030,632 B at 48 kHz. This is "
        "project-authored DSP with no Fractal settings, algorithm, or sound parity."
    ),
    "status": "Implementation/docs commit is verified on origin/main at zero ahead/behind; only physical listening/device and exact firmware-applicability checks remain.",
    "verification": {
        "focused": (
            "make -s test-windows-fractal-three-voice-synth passes default and CLI "
            "settings, range/effect validation, the 96 kHz ceiling, local prerecorded "
            "Guitar-TECHS DI processing, THRU/MUTE behavior, stable state, and zero "
            "callback allocations."
        ),
        "windows": (
            "make -s test-windows-host passes the selected WASAPI host regression set; "
            "make -s windows-cross-build compiles the MinGW Windows host and test "
            "executable. Neither executes the Windows audio endpoint on this Linux host."
        ),
        "performance": (
            "Four 48 kHz stereo/128-frame Linux Release processor runs with cycled local "
            "Guitar-TECHS DI and 3,000 warm-up / 20,000 measured callbacks reports "
            "p50/p95/p99/p99.9/max ranges 11.4460-12.1998/15.6597-16.4551/"
            "17.6724-27.4511/21.7532-41.1971/43.7630-90.5113% of the "
            "2.6667 ms callback budget; all runs have 0/20,000 wall-deadline misses and zero callback "
            "allocations. Builds/tests overlapped these measurements, so timing is preliminary. "
            "A separate deterministic F#0 core benchmark reports p95/p99 "
            "14.7169/17.3806%, also with zero misses and allocations. These are desktop "
            "processor timings, not stable incremental route overhead or Fractal DSP use."
        ),
        "documentation": (
            "brand/FRACTAL.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, "
            "LATENCY_AND_QUALITY.md, IMPLEMENTATION_CHECKLIST.md, and this record "
            "preserve the exact guide revision, firmware limits, project mapping, "
            "memory/CPU measurements, and manual checks."
        ),
    },
    "remaining": [
        "Repeat the active-route CPU profile during a controlled low-load window; the four recorded runs overlapped builds/tests and are preliminary.",
        "Human listening and physical comparison with an FM9-family device remain manual.",
        "Exact FM9 Mark II Turbo guide/firmware applicability and installed firmware remain unknown.",
        "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain manual.",
    ],
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
            "revision": "November 2026, printed pp. 4 and 102; the same revision and applicability qualifications are recorded in brand/FRACTAL.md.",
        },
        {
            "title": "FM9 Downloads and firmware applicability",
            "url": "https://www.fractalaudio.com/fm9-downloads/",
            "revision": "Checked 2026-12-14 in the existing source record; firmware v12.0 is listed for Original/Turbo, not Mark II Turbo separately. Installed firmware is unknown.",
        },
    ],
    "source_urls": [
        "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=5",
        "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=103",
        "https://www.fractalaudio.com/fm9-downloads/",
    ],
    "qualification": (
        "This is a Windows live-host route for an existing project effect, not a new "
        "picker entry or DSP implementation. Project controls and measurements do not "
        "establish Fractal settings, algorithm, DSP, latency, or sound parity. Physical "
        "Windows playback, human listening, exact Mark II Turbo applicability, installed "
        "firmware, and target-device timing remain unverified."
    ),
}
NEXT_FEATURE = (
    "Select the next source-supported flagship effect from documented model coverage "
    "gaps; verify exact-model evidence before implementation, and preserve the "
    "independent 19-item general research queue and all other cursors."
)


def git_value(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (isinstance(record, dict) and record.get("name") == value["name"]
                and record.get("date") == value["date"]):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def updated_state(state: dict, implementation_commit: str) -> dict:
    current = state.get("current_checkpoint")
    if not isinstance(current, dict):
        raise ValueError("current_checkpoint must remain an object")
    if current.get("name") == CHECKPOINT["name"]:
        verify_state(state)
        return copy.deepcopy(state)
    if current.get("name") != EXPECTED_CURRENT:
        raise ValueError(
            "research-state current checkpoint changed; inspect before recording this route"
        )

    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")
    if not isinstance(state.get("continuation_cursor"), dict):
        raise ValueError("continuation_cursor must remain an object")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(state.get("latest_audit", current))
    if previous.get("name") != EXPECTED_CURRENT:
        raise ValueError("latest_audit no longer matches the expected previous checkpoint")
    insert_or_replace(result["completed_checkpoints"], previous)

    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Implementation/docs commit {implementation_commit} is verified on origin/main "
        "at zero ahead/behind; automated checks pass, while a controlled low-load CPU rerun "
        "and physical device/firmware checks remain open."
    )
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = checkpoint["date"]
    result["previous_checkpoint_commit"] = implementation_commit
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = checkpoint

    cursor = result["continuation_cursor"]
    cursor["task"] = "Flagship effects implementation and capability audit"
    cursor["next_device"] = "Select next source-supported flagship effect"
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] = (
        f"{CHECKPOINT['name']} implementation/docs commit {implementation_commit} is "
        "published and verified on origin/main. Continue the flagship coverage audit; "
        "preserve the independent 19-item general research queue and all other cursors."
    )

    for key in ("next_research", "capability_audit_cursor"):
        if result.get(key) != state.get(key):
            raise ValueError(f"{key} must remain unchanged")
    return result


def write_state(state: dict) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(state, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.chmod(temporary_path, STATE_PATH.stat().st_mode)
    os.replace(temporary_path, STATE_PATH)


def verify_state(state: dict) -> None:
    name = CHECKPOINT["name"]
    if state.get("current_checkpoint", {}).get("name") != name:
        raise ValueError("current_checkpoint does not identify the Synth WASAPI route")
    if state.get("latest_audit", {}).get("name") != name:
        raise ValueError("latest_audit does not identify the Synth WASAPI route")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    cursor = state.get("continuation_cursor", {})
    if cursor.get("next_device") != "Select next source-supported flagship effect":
        raise ValueError("the flagship continuation cursor was not preserved")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(
            isinstance(record, dict) and record.get("name") == name
            and record.get("date") == CHECKPOINT["date"]
            for record in state.get(key, [])
        ):
            raise ValueError(f"{key} is missing the Synth WASAPI checkpoint")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "verify":
        verify_state(state)
        print(f"Verified Synth WASAPI checkpoint in {STATE_PATH}")
        return 0

    head = git_value("rev-parse", "HEAD")
    planned = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT['name']}")
    if mode == "plan":
        print(f"Plan based on current HEAD: {head}")
    else:
        print(f"Published implementation commit: {head}")
    print(f"Completed checkpoints: {len(planned['completed_checkpoints'])}")
    print(f"Active-goal checkpoints: {len(planned['active_goal_checkpoints'])}")
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0

    if head != git_value("rev-parse", "origin/main"):
        raise ValueError("HEAD must equal freshly fetched origin/main before recording the published route")
    if planned != state:
        write_state(planned)
    verify_state(json.loads(STATE_PATH.read_text(encoding="utf-8")))
    print("Updated checkpoint history and current cursor; independent queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
