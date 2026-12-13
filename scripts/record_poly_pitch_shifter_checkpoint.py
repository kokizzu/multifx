#!/usr/bin/env python3
"""Record the verified continuous polyphonic Pedal Shifter checkpoint."""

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
DATE = "2026-12-13"
NAME = "Fender Tone Master Pro — continuous polyphonic Pedal Shifter"
EXPECTED_CURRENT = (
    "HeadRush Prime Advanced Block Edit Block Mix — project-authored linear blend"
)


def checkpoint(feature_head: str) -> dict:
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "Fender Tone Master Pro; exact Model Guide v1.1.100 / Rev. A, printed p. 68; "
            "installed hardware firmware is unknown."
        ),
        "feature": (
            "Qualify continuous polyphonic pitch position on the existing Pitch index 22 "
            "shifter and expose that processor through the Windows WASAPI live host."
        ),
        "category": "Pitch / expression",
        "picker_index": 22,
        "display_number": None,
        "documented_controls": (
            "The Model Guide says PITCH selects one of 10 intervals at maximum POSITION, "
            "with unison at minimum and the selected interval at maximum. The guide does "
            "not publish interval names, numeric bounds/defaults, or the sweep curve."
        ),
        "project_controls": (
            "TabletFX reuses its existing wet-only polyphonic STFT shifter with a "
            "project-authored continuous target range and 0–100% position. Browser uses "
            "the software slider; the Windows live host accepts target, position, Mix, and "
            "Level options and moves position with Left/Right keys. No external "
            "expression/MIDI input is connected."
        ),
        "implementation_commit": feature_head,
        "status": (
            f"Implementation and documentation commit {feature_head} is verified on "
            "upstream origin/main. Focused native, HeadlessChrome local-guitar Play/capture, "
            "Windows processor, and MinGW cross-build checks pass; CPU, memory, latency, "
            "and remaining device limits are recorded in the repository documentation."
        ),
        "verification": {
            "native": (
                "make -s test-fender-pedal-shifter and make -s "
                "test-windows-poly-pitch-shifter pass. The 48,000-frame Guitar-TECHS DI "
                "test exercises a continuous 0–100% position sweep and reports zero RMS "
                "reference error, zero callback allocations, and 5.333 ms algorithm latency."
            ),
            "browser": (
                "make -s -o web-build web-test-fender-pedal-shifter passes on HeadlessChrome "
                "151 at 48 kHz stereo with the local Guitar-TECHS DI. Heel, midpoint, toe, "
                "continuous sweep, and 50% wet/dry Mix are checked; midpoint Mix RMS error "
                "after the 4,096-frame startup window is 7.5319e-10."
            ),
            "windows": (
                "make -s windows-cross-build compiles the MinGW Windows host and processor "
                "test executable. The focused portable processor test is Linux-hosted and "
                "does not verify a physical WASAPI endpoint."
            ),
            "resources": (
                "Ryzen 9 5950X, GCC 13.3.0 Release, 48 kHz stereo / 128 frames: 5,120 "
                "individually timed processor callbacks measured p50/p95/p99/p99.9/max at "
                "18.886/24.463/27.261/35.047/92.497% of the 2.667 ms budget, with "
                "0/5,120 deadline misses and zero allocations. The effect owns 496,104 B; "
                "the WASAPI processor object is 9,576 B. This is a Linux processor-call "
                "measurement, not Windows device timing."
            ),
        },
        "source_urls": [
            "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf",
            "https://github.com/kokizzu/multifx/blob/main/IMPLEMENTATION_CHECKLIST.md",
            "https://github.com/kokizzu/multifx/blob/main/LATENCY_AND_QUALITY.md",
        ],
        "remaining": [
            "Human listening and physical guitar tests remain manual.",
            "Windows WASAPI device playback, external expression/MIDI input, and sustained "
            "Android/Linux/Windows device timing are not verified by the portable processor "
            "tests or MinGW compilation.",
            "No Fender interval-list, numeric parameter, DSP, or sound parity is claimed.",
        ],
        "qualification": (
            "This is project-authored polyphonic transposition using an existing shifter; "
            "the Windows position control is keyboard-operated until a separate physical "
            "expression/MIDI route is implemented. The processor test runs on Linux and "
            "does not represent WASAPI scheduler or endpoint latency."
        ),
    }


def published_head() -> str:
    branch = subprocess.run(
        ["git", "branch", "--show-current"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    upstream = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    if branch != "main" or head != upstream:
        raise ValueError("apply requires published main to equal freshly fetched origin/main")
    return head


def insert_or_replace(records: list, value: dict) -> None:
    for index, item in enumerate(records):
        if isinstance(item, dict) and item.get("name") == value["name"]:
            records[index] = copy.deepcopy(value)
            return
    records.insert(0, copy.deepcopy(value))


def recorded_feature_head(state: dict) -> str | None:
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        for item in state.get(key, []):
            if isinstance(item, dict) and item.get("name") == NAME:
                value = item.get("implementation_commit")
                if isinstance(value, str) and value:
                    return value
    return None


def update_state(state: dict, feature_head: str) -> dict:
    if state.get("current_checkpoint", {}).get("name") == NAME:
        feature_head = recorded_feature_head(state) or feature_head
        result = copy.deepcopy(state)
        item = checkpoint(feature_head)
        insert_or_replace(result["completed_checkpoints"], item)
        insert_or_replace(result["active_goal_checkpoints"], item)
        result["current_checkpoint"] = {
            key: item[key]
            for key in ("name", "date", "category", "picker_index", "display_number", "status")
        }
        result["latest_audit"] = copy.deepcopy(item)
        return result

    if state.get("current_checkpoint", {}).get("name") != EXPECTED_CURRENT:
        raise ValueError("current checkpoint changed; inspect research-state.json before recording")
    for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"research-state.json {key} must remain a list")
    if any(
        isinstance(item, dict) and item.get("name") == NAME
        for item in state["completed_checkpoints"]
    ):
        raise ValueError("checkpoint already exists outside current_checkpoint; inspect state")
    if any(
        isinstance(item, dict) and item.get("name") == NAME
        for item in state["active_goal_checkpoints"]
    ):
        raise ValueError("checkpoint already exists outside current_checkpoint; inspect state")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(state["current_checkpoint"])
    item = checkpoint(feature_head)
    insert_or_replace(result["completed_checkpoints"], item)
    insert_or_replace(result["active_goal_checkpoints"], item)
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = feature_head
    result["current_checkpoint"] = {
        key: item[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(item)
    return result


def verify_state(state: dict) -> None:
    feature_head = recorded_feature_head(state)
    if feature_head is None:
        raise ValueError("PIT-12 implementation record is missing from research-state.json")
    expected = checkpoint(feature_head)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key, [])
        if not any(item == expected for item in rows if isinstance(item, dict)):
            raise ValueError(f"{key} does not contain the exact PIT-12 checkpoint")
    if state.get("current_checkpoint", {}).get("name") == NAME:
        current = state["current_checkpoint"]
        for key in ("name", "date", "category", "picker_index", "display_number", "status"):
            if current.get(key) != expected[key]:
                raise ValueError(f"current_checkpoint.{key} does not match this checkpoint")
        if state.get("latest_audit") != expected:
            raise ValueError("latest_audit does not match this checkpoint")
    print(
        f"Verified {NAME}: implementation={feature_head}, "
        f"completed={len(state['completed_checkpoints'])}, "
        f"active={len(state['active_goal_checkpoints'])}, "
        f"queued={len(state['next_research'])}; research cursor preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if args.mode == "verify":
        verify_state(state)
        return 0

    if state.get("current_checkpoint", {}).get("name") == NAME:
        head = recorded_feature_head(state)
        if head is None:
            raise ValueError("current PIT-12 checkpoint lacks implementation_commit")
        if args.mode == "apply":
            published_head()
    else:
        head = published_head() if args.mode == "apply" else subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()

    result = update_state(state, head)
    print(f"Checkpoint: {NAME}")
    print(f"Implementation commit: {head}")
    print(
        f"Counts after recording: completed={len(result['completed_checkpoints'])}, "
        f"active={len(result['active_goal_checkpoints'])}, "
        f"queued={len(result['next_research'])}"
    )
    print("The independent continuation cursor and research queues are preserved.")
    if args.mode == "plan":
        print("Plan only; research-state.json unchanged. Apply after publication.")
        return 0

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)
    verify_state(result, head)
    print("Recorded the published PIT-12 checkpoint without advancing other queues.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
