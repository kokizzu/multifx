#!/usr/bin/env python3
"""Plan/apply the verified XR1 Phrase Looper High/Low Pass checkpoint."""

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
    "Fender Tone Master Pro Large Room low-frequency Dispersion — "
    "project-authored Room Reverb mapping"
)
CHECKPOINT = {
    "name": "XRecer XR1 Phrase Looper High/Low Pass — project-authored mapping",
    "date": "2026-12-12",
    "device": "XRecer XR1; installed firmware and Simple Looper applicability unknown.",
    "feature": "Project-authored High Pass and Low Pass controls on existing Phrase Looper ID 60; no new picker row or active-model-count change.",
    "category": "Loop & performance",
    "picker_index": 60,
    "display_number": 61,
    "documented_controls": "The exact-model XR1 User Manual V1.1.0, dated November 2026, lists High Pass (reduces frequencies below the selected frequency) and Low Pass (reduces frequencies above it) under Looper parameters. It does not publish numeric bounds/defaults, filter slope/topology, placement, or specific firmware applicability. The manual revision is not evidence of installed firmware.",
    "project_controls": "Project-authored one-pole high-pass and low-pass controls each use 0–20,000 Hz, default Off (0), and an effective ceiling min(20,000 Hz, 0.45 × sample rate); browser steps are 100 Hz. They process only the wet loop return during playback and overdub monitoring, leaving live input and stored samples unchanged. Native state is 3,072,264 B and active browser/WASM looper memory is 3,072,200 B, each +40 B from the preceding Playback-Level state. No sample buffer, fixed latency, or process allocation is added. These are project settings/topology/placement and not XR1 parity.",
    "status": "Native, browser/WASM local-guitar, Windows processor, MinGW, full-suite, documentation, and research-state checks pass. Publication is verified separately.",
    "verification": {
        "native": "`make -s test-phrase-looper` passes Off defaults, valid/invalid cutoff handling, the 0.45 × sample-rate ceiling, high/low frequency response, unchanged sample storage, and zero process allocations. `make -s test` passes all 171/171 CTests, 13 fixture-safety tests, 6 descriptor tests, Chrome startup validation, and documentation checks.",
        "browser": "`make -s web-test-phrase-looper` passes HeadlessChrome 151 with the existing prerecorded Guitar-TECHS DI at 48 kHz stereo and picker ID 60. Latest unity loop-return RMS is 0.0682748, High Pass 1,200 Hz is 0.0118517, and Low Pass 100 Hz is 0.0386199; active WASM effect memory is 3,072,200 B. These capture-window measurements show the controls reach playback, not a transfer curve or listening-quality result.",
        "windows": "`make -s test-windows-host` passes both WASAPI CTests, including bounded CLI options, filtered loop playback, and zero allocations/deadline misses. `make -s windows-cross-build` links all 108 MinGW targets, including the live host and processor tests. These are Linux-host processor/build checks, not physical Windows audio-device playback.",
        "performance": "Five paired Linux-host WASAPI processor diagnostics each run 5,000 callbacks at 48 kHz stereo/128 frames (2.666667 ms budget). Median p95 is 0.076125% active (1,000 Hz High Pass/5,000 Hz Low Pass) versus 0.063000% Off, +0.013125 percentage points; observed paired increments range +0.010125…+0.042000 points. All runs have zero deadline misses and callback allocations. The measurements are processor-path callback-budget shares, not target-device, whole-chain CPU, or XR1 DSP.",
        "documentation": "`brand/XRECER.md`, `EFFECTS_MATRIX.md`, `FLAGSHIP_EFFECT_COMPARISON.md`, `IMPLEMENTATION_CHECKLIST.md`, `LATENCY_AND_QUALITY.md`, and `research-state.json` record the source revision, exact roles, project mapping, tests, performance, and remaining unknowns. `make -s test-docs`, `make -s research-verify`, `jq empty research-state.json`, and `git diff --check` pass.",
    },
    "remaining": [
        "Human listening and comparison with physical XR1 hardware.",
        "Installed firmware, Simple Looper applicability, and manufacturer cutoff ranges/defaults/topology/placement remain unknown.",
        "Physical Windows playback and sustained Android/Linux/Windows target-device timing remain manual.",
        "No XR1 settings, DSP, fixed-latency, or sound parity is claimed.",
    ],
    "official_sources": [
        {
            "title": "XRecer XR1 User Manual V1.1.0 — Looper page",
            "url": "https://wiki.xrecer.com/docs/looper/index.html",
            "revision": "V1.1.0, November 2026 manual revision, checked 2026-12-12. High Pass/Low Pass roles are stated; numeric bounds/defaults, topology/slope, and placement are not published.",
        },
        {
            "title": "XRecer XR1 User Manual V1.1.0 — Introduction",
            "url": "https://wiki.xrecer.com/docs/intro/index.html",
            "revision": "Confirms manual Version V1.1.0, dated November 2026; this does not establish installed firmware.",
        },
    ],
    "source_urls": [
        "https://wiki.xrecer.com/docs/looper/index.html",
        "https://wiki.xrecer.com/docs/intro/index.html",
    ],
    "official_source": {
        "urls": [
            "https://wiki.xrecer.com/docs/looper/index.html",
            "https://wiki.xrecer.com/docs/intro/index.html",
        ]
    },
    "qualification": "Project-authored filters on existing Phrase Looper ID 60. Do not transfer the project ranges, defaults, one-pole topology, wet-loop placement, memory, latency, CPU, or audio response to XR1. Manual revision is not installed-firmware evidence; Simple Looper applicability and product settings/DSP/sound parity remain unknown. No effect row or active model count changes.",
}


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (
            isinstance(record, dict)
            and record.get("name") == value.get("name")
            and record.get("date") == value.get("date")
        ):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def verified_published_head() -> str:
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    upstream = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    if head != upstream:
        raise ValueError("apply requires HEAD equal freshly fetched origin/main")
    return head


def updated_state(state: dict, head: str) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == CHECKPOINT["name"]:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")

    result = copy.deepcopy(state)
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Implementation commit {head} is verified on origin/main at zero "
        "ahead/behind. Automated checks pass; manual/device checks remain."
    )
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint"] = copy.deepcopy(current)
    result["previous_checkpoint_commit"] = head
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "apply":
        head = verified_published_head()
    else:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()
    already_current = state.get("current_checkpoint", {}).get("name") == CHECKPOINT["name"]
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT['name']} (Loop & performance ID 60 / display 61)")
    print(f"Implementation HEAD: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active-goal checkpoints: {len(result['active_goal_checkpoints'])}")
    if already_current:
        print("Already current; research-state.json unchanged")
        return 0
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)
    print("Updated completed histories, latest/current/previous checkpoint; preserved all queues.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
