#!/usr/bin/env python3
"""Plan, apply, or verify the published Hall EQ research-state checkpoint."""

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
EXPECTED_CURRENT = "Fractal FM9-family Chromatic Pitch Tracking/Detector Source — documented gap"
NEXT_FEATURE = (
    "Select the next source-supported flagship effect from documented model "
    "coverage gaps; verify exact-model evidence before implementation, and "
    "preserve the independent 19-item general research queue and all other "
    "cursors."
)
CHECKPOINT = {
    "name": "Fender Tone Master Pro Large Hall High/Low EQ — project-authored Hall Reverb mapping",
    "date": "2026-12-14",
    "device": "Fender Tone Master Pro; current Model Guide H revision/applicability and installed firmware remain unknown.",
    "feature": "Project-authored wet-reflection Low/High EQ on existing Reverb picker ID 29 / display 30; no new picker row or active-model-count change.",
    "category": "Reverb",
    "picker_index": 29,
    "display_number": 30,
    "documented_controls": (
        "The exact-model Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 53, "
        "lists HIGH EQ and LOW EQ for Large Hall and says they adjust high and low "
        "frequencies of the reverb reflections. It does not publish ranges, defaults, "
        "filter shape, pivots, processing placement, DSP use, or latency. The official "
        "firmware/app page checked 2026-12-14 lists firmware v1.8.87 (2026-11-23), "
        "Pro Control v1.8.11.10280 for Windows and v1.8.11.10267 for macOS; current "
        "release notes do not identify a Large Hall EQ change. This does not prove "
        "unchanged behavior or installed firmware. The current Guide H PDF could not "
        "be inspected, so its revision and applicability remain unknown."
    ),
    "project_controls": (
        "Project-authored one-pole complementary Low/High shelves apply to wet "
        "reflections after the diffuser and before ducking/mix. Each ranges −12…+12 dB "
        "with a neutral 0 dB default; coefficient frequencies are 250 Hz (Low) and "
        "5 kHz (High), and changes reuse the existing 20 ms ramp. Exact neutral output "
        "and direct audio remain unchanged. Native/active-WASM complete effect state "
        "is 267,564/267,260 B at 48 kHz stereo (+56 B in each path), with no added "
        "delay buffer, fixed latency, or processing allocation. These are project "
        "choices, not Fender ranges, filters, placement, settings, DSP, or sound parity."
    ),
    "status": "Implementation commit is recorded after ordinary push to origin/main and fresh zero-ahead/behind verification.",
    "verification": {
        "native": "make -s test-hall-reverb passes defaults/bounds/non-finite fallback, exact neutral identity, dry-path identity, wet response, low/high frequency selectivity, smoothed callback partitioning, finite output, reset, fixed memory, and zero process allocations.",
        "browser": "make -s web-test-hall-reverb-eq passes HeadlessChrome browser/WASM Play/capture with the existing local prerecorded Guitar-TECHS stereo DI through Reverb ID 29. UI serializes ±12 dB endpoints. +6 dB Low/−6 dB High differs from neutral capture by RMS 0.0099975 over 33,792 samples; active Hall state is 267,260 B. This verifies routing/output change, not listening quality or Fender parity.",
        "windows": "make -s test-windows-host passes 7/7 selected tests, including Hall EQ option bounds and rejection, response change, finite output, and zero callback allocations. make -s windows-cross-build compiles all 107 MinGW steps including core, live host, offline renderer, processor tests, and benchmark. Physical Windows output is untested.",
        "performance": "Three AMD Ryzen 9 5950X Release runs at 48 kHz stereo / 128 frames (2.666667 ms callback deadline), 2,000 warm-up and 20,000 measured callbacks/profile. Complete Hall p95 uses 0.491–0.722% of the callback budget for independent Low/High endpoint settings and both at +12 dB. All tested profiles have 0/20,000 deadline misses and zero process allocations; the maximum measured call used 17.652% of the budget. Run variation overlaps neutral, so no stable marginal CPU cost is claimed. Whole effect memory is 267,564 B native / 267,260 B active WASM; added fixed dry latency is 0 frames. These are desktop processor-call measurements, not Fender DSP or target-device estimates.",
        "documentation": "brand/FENDER.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, LATENCY_AND_QUALITY.md, IMPLEMENTATION_CHECKLIST.md, and this research record document source revision, controls, project mapping, measurements, qualifications, and manual checks. make -s test-docs reports 328 source requirements / 353 tracked rows; make -s research-verify and jq empty research-state.json pass after applying this record; git diff --check passes.",
    },
    "remaining": [
        "Human listening and comparison against a physical Tone Master Pro remain manual.",
        "The current Guide H revision/control applicability and installed hardware firmware remain unknown.",
        "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain manual.",
    ],
    "official_sources": [
        {
            "title": "Tone Master Pro Model Guide v1.1.100 / Rev. A",
            "url": "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=55",
            "revision": "Exact-model guide, printed p. 53 / PDF p. 55; checked 2026-12-14. Large Hall HIGH EQ adjusts high frequencies and LOW EQ adjusts low frequencies of reverb reflections. No numeric ranges/defaults, filter curves/pivots, placement, DSP, or latency are stated.",
        },
        {
            "title": "Fender Tone Master Pro Model Guide H",
            "url": "https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf",
            "revision": "Current Fender-linked PDF URL checked 2026-12-14; available reader did not expose its contents, so revision and current Large Hall control applicability remain unknown.",
        },
        {
            "title": "Fender Tone Master Pro Firmware and Pro Control App Updates",
            "url": "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates",
            "revision": "Checked 2026-12-14. Current page lists firmware v1.8.87 dated 2026-11-23, Pro Control v1.8.11.10280 for Windows and v1.8.11.10267 for macOS; current release notes do not identify a Large Hall EQ change. Installed firmware is unknown.",
        },
    ],
    "source_urls": [
        "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=55",
        "https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf",
        "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates",
    ],
    "qualification": "This is a project-authored role mapping on existing Hall Reverb ID 29 / display 30. Fender publishes only the high/low reflection roles, not the project ranges, defaults, filter curves, coefficient frequencies, placement, DSP, or latency. Do not infer settings or sound parity. Current Guide H applicability and installed firmware remain unknown; inventory membership is unchanged.",
}


def git_value(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (isinstance(record, dict) and record.get("name") == value.get("name")
                and record.get("date") == value.get("date")):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def updated_state(state: dict, head: str) -> dict:
    current = state.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") not in (
        EXPECTED_CURRENT, CHECKPOINT["name"]
    ):
        raise ValueError("research-state current checkpoint changed; inspect and reconcile before recording Hall EQ")
    if not isinstance(state.get("completed_checkpoints"), list):
        raise ValueError("completed_checkpoints must remain a list")
    if not isinstance(state.get("active_goal_checkpoints"), list):
        raise ValueError("active_goal_checkpoints must remain a list")

    result = copy.deepcopy(state)
    if current.get("name") == EXPECTED_CURRENT:
        previous = copy.deepcopy(current)
        if not any(
            isinstance(item, dict) and item.get("name") == previous.get("name")
            and item.get("date") == previous.get("date")
            for item in result["completed_checkpoints"]
        ):
            result["completed_checkpoints"].append(copy.deepcopy(previous))
        checkpoint = copy.deepcopy(CHECKPOINT)
        checkpoint["status"] = (
            f"Implementation commit {head} is verified on origin/main at zero ahead/behind. "
            "Automated native, browser/WASM, Windows-host, MinGW, performance, and docs checks pass; only manual listening/device and current-guide applicability checks remain."
        )
        insert_or_replace(result["completed_checkpoints"], checkpoint)
        insert_or_replace(result["active_goal_checkpoints"], checkpoint)
        result["updated"] = checkpoint["date"]
        result["previous_checkpoint_commit"] = head
        result["previous_checkpoint"] = previous
        result["current_checkpoint"] = {
            key: checkpoint[key]
            for key in ("name", "date", "category", "picker_index", "display_number", "status")
        }
        result["latest_audit"] = checkpoint
    else:
        latest = result.get("latest_audit", {})
        if latest.get("name") != CHECKPOINT["name"]:
            raise ValueError("Hall EQ is current but latest_audit differs; inspect before reconciling")

    cursor = result.get("continuation_cursor")
    if not isinstance(cursor, dict):
        raise ValueError("continuation_cursor must remain an object")
    cursor["task"] = "Flagship effects implementation and capability audit"
    cursor["next_device"] = "Select next source-supported flagship effect"
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] = (
        f"{CHECKPOINT['name']} implementation/docs commit {head} is published and "
        "verified on origin/main. Select the next source-supported flagship effect "
        "from documented coverage gaps; preserve the independent 19-item general "
        "research queue and all other cursors."
    )
    if len(result.get("next_research", [])) != 19:
        raise ValueError("independent 19-item general research queue changed")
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
    current = state.get("current_checkpoint", {})
    latest = state.get("latest_audit", {})
    if current.get("name") != name or latest.get("name") != name:
        raise ValueError("current_checkpoint/latest_audit do not identify Hall EQ")
    cursor = state.get("continuation_cursor", {})
    if cursor.get("next_device") != "Select next source-supported flagship effect":
        raise ValueError("continuation_cursor was not advanced beyond Hall EQ")
    if cursor.get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation_cursor next feature differs")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent 19-item general research queue changed")
    for list_name in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(
            isinstance(item, dict) and item.get("name") == name
            and item.get("date") == CHECKPOINT["date"]
            for item in state.get(list_name, [])
        ):
            raise ValueError(f"{list_name} is missing the Hall EQ checkpoint")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "verify":
        verify_state(state)
        print(f"Verified Hall EQ checkpoint in {STATE_PATH}")
        return 0

    head = git_value("rev-parse", "HEAD")
    if mode == "apply" and head != git_value("rev-parse", "origin/main"):
        raise ValueError("HEAD must equal freshly fetched origin/main before applying the published checkpoint")
    planned = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT['name']} (Reverb ID 29 / display 30)")
    print(f"Recorded implementation HEAD: {head}")
    print(f"Completed checkpoints: {len(planned['completed_checkpoints'])}")
    print(f"Active-goal checkpoints: {len(planned['active_goal_checkpoints'])}")
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0
    write_state(planned)
    verify_state(json.loads(STATE_PATH.read_text(encoding="utf-8")))
    print("Updated latest/current/previous state and checkpoint histories; queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
