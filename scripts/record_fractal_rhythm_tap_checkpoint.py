#!/usr/bin/env python3
"""Plan or record the published Rhythm Tap Delay integration checkpoint."""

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
    "HeadRush Prime Compressor-category gain-reduction readouts — "
    "project-authored UI and live meters"
)
CHECKPOINT = {
    "name": "Fractal FM9-family Rhythm Tap Delay — native CLI and Windows host integration",
    "date": "2026-12-11",
    "device": "Fractal FM9 family; exact Mark II Turbo applicability and installed firmware remain unknown.",
    "feature": "Project-authored native offline CLI and Windows WASAPI live-host support for existing Rhythm Tap Delay picker ID 75; no inventory change.",
    "category": "Delay",
    "picker_index": 75,
    "display_number": 76,
    "documented_controls": (
        "The November 2026 Fractal Audio Blocks Guide, printed pp. 103–104, identifies Rhythm Tap as using the Ten-Tap algorithm and documents custom relative tap times in milliseconds or quantized divisions, Learn, final-repeat pattern feedback, inherited Ten-Tap controls except Delay Time/Tempo, Number of Taps, Shuffle, and Ratio, common Mix-page parameters, and spillover. It publishes no general numeric bounds/defaults. The FM9 downloads page lists firmware v12.0 for FM9 Original/Turbo but does not separately name Mark II Turbo; installed hardware firmware is unknown."
    ),
    "project_controls": (
        "Existing project-authored Delay slot 75 supports 1–10 repeats; free 1–2,000 ms or quantized relative intervals at 20–300 BPM; Learn; final-repeat feedback 0–95%; individual tap levels; decay, stereo spread/pan, Low/High Cut, Mix, Level, and mono. Project defaults include four repeats, 220 ms intervals, 25% wet Mix, and 25% pattern feedback. The 1 MiB delay storage cap, bounds, defaults, feedback topology, and DSP are project choices. Balance, Bypass Mode, Input Gain, Global Mix, and spillover are not implemented."
    ),
    "status": "Feature commit publication is recorded after the verified push.",
    "verification": {
        "native": (
            "make -s test-rhythm-tap-delay passes focused native delay tests and offline CLI checks: free 1 ms repeats at samples 8/16 for 8 kHz input, 1/16 at 120 BPM at 125 ms/sample 1,000, and rejection of repeat count 11. Full make -s test passes 168/168 CTests, 13 fixture-safety checks, and 6 effect-descriptor checks."
        ),
        "browser": (
            "make -s web-test-rhythm-tap-delay passes HeadlessChrome 151 local Guitar-TECHS DI Play at 48 kHz stereo / 48,000 frames. Delay picker slot 75 and Learn pass; Learn records 59 ms. Enabled peak is 0.1075459 over 92,923 active samples; wet-versus-bypass RMS difference is 0.029588. Active WASM effect memory is 1,049,120 B."
        ),
        "windows": (
            "make -s test-windows-host passes parameter parsing, invalid-option rejection, stable effect ID, real callback echoes, finite output, and zero callback allocations. make -s windows-cross-build passes the MinGW Windows live-host and offline CLI targets. Physical Windows output is untested."
        ),
        "performance": (
            "AMD Ryzen 9 5950X, Linux Release, 48 kHz stereo/128 frames (2.6667 ms), 2,000 warm-up and 5,000 measured processor calls. Two make -s bench rows: p50/p95/p99/p99.9/max 0.2895/0.3484/0.5175/0.8194/1.5863% and 0.3098/0.5786/0.7673/5.0034/5.8171% of callback deadline. Native owned memory 1,049,232 B; browser active effect memory 1,049,120 B. High-percentile spread shows host timing variation; measurements do not predict device DSP. The preallocated ring is capped at 1 MiB, processing allocates nothing, and no fixed dry-path latency is added."
        ),
        "documentation": (
            "brand/FRACTAL.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, IMPLEMENTATION_CHECKLIST.md, AUDIO_COMPATIBILITY.md, LATENCY_AND_QUALITY.md, and research-state.json are synchronized. make -s test-docs verifies 330 source requirements and 352 tracked rows; make -s research-verify, jq empty research-state.json, and git diff --check pass. No workflow files changed."
        ),
    },
    "remaining": [
        "Human listening and comparison against a physical Fractal processor remain manual.",
        "Balance, Bypass Mode, Input Gain, Global Mix, and spillover are not implemented; no Fractal DSP/settings/sound parity is claimed.",
        "Exact Mark II Turbo applicability and installed firmware are unknown.",
        "Physical Windows output and sustained Android/Linux/Windows target-device timing remain manual.",
    ],
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=103",
            "revision": "November 2026 edition, printed pp. 103–104; checked 2026-12-11. Documents Rhythm Tap controls, inherited Ten-Tap controls, common Mix page and spillover; numeric bounds/defaults are not provided.",
        },
        {
            "title": "FM9 Downloads and firmware compatibility",
            "url": "https://www.fractalaudio.com/fm9-downloads/",
            "revision": "Checked 2026-12-11; firmware v12.0 listing names FM9 Original and Turbo but not Mark II Turbo separately; installed firmware unknown.",
        },
    ],
    "official_source": {
        "urls": [
            "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=103",
            "https://www.fractalaudio.com/fm9-downloads/",
        ]
    },
    "source_urls": [
        "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=103",
        "https://www.fractalaudio.com/fm9-downloads/",
    ],
    "qualification": (
        "This adds project-authored controls and host support to existing Delay picker ID 75; it does not add a model or effect row. Manufacturer documents establish parameter roles, not project numeric choices, Fractal DSP, settings, routing fidelity, or sound parity. Balance, Bypass Mode, Input Gain, Global Mix, and spillover remain unimplemented. Exact FM9 Mark II Turbo applicability and installed firmware are unknown."
    ),
}


def published_head() -> str:
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    upstream = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    if head != upstream:
        raise ValueError("HEAD must equal freshly fetched origin/main before applying the published checkpoint")
    return head


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (isinstance(record, dict) and record.get("name") == value.get("name")
                and record.get("date") == value.get("date")):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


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
        f"Feature commit {head} is verified on origin/main at zero ahead/behind. "
        "Native/CLI, local prerecorded-guitar browser/WASM, Windows host/cross-build, "
        "full tests, docs, and callback measurements pass; manual/device checks remain."
    )
    previous = copy.deepcopy(current)
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint_commit"] = head
    result["previous_checkpoint"] = previous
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
        head = published_head()
    else:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()
    already_current = state.get("current_checkpoint", {}).get("name") == CHECKPOINT["name"]
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT['name']} (Delay picker ID 75)")
    print(f"Feature HEAD: {head}")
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
    print("Updated current/latest/previous state and active/completed histories; queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
