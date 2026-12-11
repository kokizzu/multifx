#!/usr/bin/env python3
"""Plan/apply the published Fractal-family Square LFO checkpoint."""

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
EXPECTED_CURRENT = "Fender Tone Master Pro Step Tremolo — Windows WASAPI live host"
CHECKPOINT = {
    "name": "Fractal FM9-family Through-Zero Flanger — Square LFO waveform",
    "date": "2026-12-11",
    "device": "Fractal FM9-family Blocks Guide; exact applicability to FM9 Mark II Turbo and installed firmware remain unknown.",
    "feature": "Project-authored opt-in Square LFO waveform on existing Modulation Through-Zero Flanger ID 81; no picker row or active-model-count change.",
    "category": "Modulation",
    "picker_index": 81,
    "display_number": 82,
    "documented_controls": (
        "The November 2026 Fractal Audio Blocks Guide, printed pp. 49–50 and 111, lists "
        "Square as an LFO waveform, describes LFO High Cut as damping sharp transitions, "
        "and warns that undamped square modulation can click or pop when applied to delay "
        "time. The guide's waveform reference shows the normal square at 50% duty. Its cover "
        "names FM9; the FM9 Downloads page lists firmware v12.0 for Original/Turbo and does "
        "not separately name Mark II Turbo. Installed firmware is unknown."
    ),
    "project_controls": (
        "TabletFX adds an opt-in fixed-50%-duty Square choice to the existing project "
        "Through-Zero Flanger ID 81; Sine remains the default. Square reuses the existing "
        "LFO High Cut smoother. It adds no picker row, delay storage, fixed latency, or "
        "process-time allocation. State is 15,752 B native and 15,708 B active WASM at "
        "48 kHz stereo. Project controls and response are not Fractal settings, DSP, or sound parity."
    ),
    "status": "Feature implementation commit 4333b2f53c5ca59bc378ed5292a7b63784b84525 is verified on origin/main at zero ahead/behind. The ledger update and repository validation are recorded in this checkpoint.",
    "verification": {
        "native": (
            "make -s test-fractal-tzf-auto passes focused native and offline CLI checks; "
            "the full CTest suite passes 168/168. Tests cover Square acceptance, distinct "
            "finite output, existing High Cut damping, reset, and no process allocation."
        ),
        "browser": (
            "make -s web-test-fractal-tzf-auto passes HeadlessChrome 151 Play on the "
            "existing local prerecorded Guitar-TECHS stereo DI at 48 kHz/48,000 frames. "
            "It checks Sine default, three waveform choices, UI/WASM serialization, and "
            "distinct damped-Square output (difference RMS 0.0260529190)."
        ),
        "windows": (
            "make -s test-windows-host passes Square/High Cut parsing, range and wrong-effect "
            "rejection, and WASAPI processor coverage. make -s windows-cross-build passes "
            "the MinGW build; physical Windows endpoint playback is untested."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo/128 frames (2.667 ms callback "
            "budget), 3,000 warm-up and 20,000 measured calls. With Square and 2 Hz High Cut, "
            "p50/p95/p99/p99.9/max use 0.191/0.322/0.397/0.725/2.417% of budget, with zero "
            "deadline misses. Matched Triangle/2 Hz p95 is 0.304%; this one-run difference "
            "is not a stable isolated cost estimate. No added fixed latency or delay state."
        ),
        "documentation": (
            "brand/FRACTAL.md, EFFECTS_MATRIX.md, FLAGSHIP_EFFECT_COMPARISON.md, "
            "IMPLEMENTATION_CHECKLIST.md, LATENCY_AND_QUALITY.md, and research-state.json "
            "record the evidence, project behavior, performance, and open qualifications."
        ),
    },
    "remaining": [
        "Human listening and physical Fractal comparison remain manual.",
        "Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
        "Physical Windows endpoint playback and sustained Android/Linux/Windows device timing remain manual.",
        "The 50% duty, parameter mapping, damping response, and sound are project-authored; no Fractal settings, DSP, or parity are claimed.",
    ],
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
            "revision": "November 2026 edition, printed pp. 49–50 and 111; checked 2026-12-11. Square is listed as an LFO waveform; High Cut damping and click/pop cautions are documented; normal square is 50% duty.",
        },
        {
            "title": "FM9 Downloads and firmware compatibility",
            "url": "https://www.fractalaudio.com/fm9-downloads/",
            "revision": "Checked 2026-12-11. Firmware v12.0 is listed for FM9 Original/Turbo; Mark II Turbo is not named separately. Installed firmware remains unknown.",
        },
    ],
    "official_source": {
        "urls": [
            "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
            "https://www.fractalaudio.com/fm9-downloads/",
        ]
    },
    "source_urls": [
        "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
        "https://www.fractalaudio.com/fm9-downloads/",
    ],
    "qualification": (
        "Project-authored Square LFO on existing Through-Zero Flanger ID 81, not a new "
        "effect or inventory item. Keep exact model/firmware applicability unresolved; do "
        "not claim Fractal parameter parity, DSP, routing, or sound parity. Manual and "
        "target-device checks remain open."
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
        raise ValueError("HEAD must equal freshly fetched origin/main before applying the checkpoint")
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
        result = copy.deepcopy(state)
        checkpoint = copy.deepcopy(CHECKPOINT)
        checkpoint["status"] = (
            "Feature implementation commit 4333b2f53c5ca59bc378ed5292a7b63784b84525 "
            "is verified on origin/main; automated checks pass. Human listening and "
            "device checks remain."
        )
        insert_or_replace(result["completed_checkpoints"], checkpoint)
        insert_or_replace(result["active_goal_checkpoints"], checkpoint)
        result["current_checkpoint"] = {
            key: checkpoint[key]
            for key in (
                "name", "date", "category", "picker_index", "display_number", "status"
            )
        }
        result["latest_audit"] = copy.deepcopy(checkpoint)
        return result
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(
            isinstance(item, dict)
            and item.get("name") == previous.get("name")
            and item.get("date") == previous.get("date")
            for item in result[key]
        ):
            result[key].append(copy.deepcopy(previous))

    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        "Feature implementation commit 4333b2f53c5ca59bc378ed5292a7b63784b84525 "
        "is verified on origin/main; automated checks pass. Human listening and "
        "device checks remain."
    )
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint_commit"] = head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in (
            "name", "date", "category", "picker_index", "display_number", "status"
        )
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
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT['name']} (Modulation ID 81 / display 82)")
    print(f"Recorded HEAD: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Queued research items preserved: {len(result['next_research'])}")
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
    print("Updated current/latest/previous state and checkpoint histories; research queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
