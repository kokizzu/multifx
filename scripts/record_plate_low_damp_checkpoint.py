#!/usr/bin/env python3
"""Record the validated project-authored Plate Reverb Low Damp checkpoint."""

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
EXPECTED_CURRENT = "Fractal FM9-family Multi-Delay Input Select"
CHECKPOINT = {
    "name": "Fender Tone Master Pro — Large Plate Low Damp",
    "date": "2026-12-10",
    "device": "Fender Tone Master Pro; installed firmware unknown.",
    "feature": "Project-authored Low Damp control on the existing Plate Reverb; no new effect row or model-count change.",
    "category": "Reverb",
    "picker_index": 30,
    "display_number": 31,
    "documented_controls": "The current Tone Master Pro Model Guide H, printed p. 102 / PDF p. 104, says Low Damp adjusts low-frequency content in the reverb. It does not publish numeric range, default, response curve, pivot frequency, or signal-path position. The earlier exact-model Model Guide v1.1.100 / Rev. A describes Low Tone as a post-reverb shelf. Fender's current v1.8.87 firmware history (2026-11-23) notes a Virtual Capo correction and no Large Plate change; installed firmware remains unknown.",
    "project_controls": "Project-authored Low Damp −12…0 dB, default 0 dB; one-pole 240 Hz low shelf inside the existing eight-line feedback network before High Damp, smoothed over 20 ms. Range/default/filter/pivot/placement/ramp are project choices, not Fender settings or DSP/sound parity. The added processor state is 88 B native and 84 B active WASM relative to the earlier Tone-shelves measurement; no delay buffer, fixed latency, or process allocation is added. Shared Spectral, Shimmer, and Celestial wrapper values remain neutral.",
    "status": "Implemented and automated-verified at existing Reverb ID 30/display 31. Focused native, offline CLI, local prerecorded-guitar HeadlessChrome/WASM Play, Windows WASAPI host, full CTest, MinGW cross-build, docs/research validation, and callback benchmark pass. Physical listening/device checks remain open.",
    "verification": {
        "native": "make -s test-plate-reverb passes bounds/response, neutral identity, wet/dry mix, partition continuity, reset, finite recovery, and zero process allocations. make -s test passes 167/167 CTests, 13 fixture-safety tests, 6 descriptor tests, and Chrome startup-race regression coverage.",
        "browser": "make -s web-test-plate-reverb passes HeadlessChrome 151 browser/native comparison and local prerecorded Guitar-TECHS DI Play at 48 kHz stereo / 48,000 frames. At 100% wet, Low Damp −12 dB changes the capture by 0.0015660755 RMS / 0.0069096172 peak versus neutral; effect memory is 147,300 B active WASM. These fixture values establish a numeric change only, not listening quality or Fender parity.",
        "windows": "make -s test-windows-host passes the WASAPI live-effect/parser regression. make -s windows-cross-build compiles 109/109 MinGW targets including the shared core, offline renderer, Windows live host, and benchmark. Physical Windows playback remains untested.",
        "performance": "AMD Ryzen 9 5950X Release, 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 3,000 warm-up and 20,000 measured calls/profile. Neutral p50/p95/p99/p99.9/max is 0.890/1.129/1.442/4.197/24.342%; Low Damp −12 dB is 0.964/1.275/1.531/3.636/50.187%. Both profiles report zero misses and zero process operator-new allocations. The larger maxima are below the deadline and include host scheduling variability; these are not device or Fender DSP estimates.",
        "latency_memory": "At 48 kHz stereo, native state is 147,640 B and active WASM effect state is 147,300 B, increases of 88 B and 84 B from the Tone-shelves checkpoint. No new audio buffer, fixed dry latency, or process allocation. Predelay remains wet-only.",
        "documentation": "make -s test-docs, make -s research-verify, jq empty research-state.json, and git diff --check pass after documentation/state synchronization."
    },
    "remaining": [
        "Human listening and comparison with a physical Tone Master Pro.",
        "Installed Fender firmware is unknown; checked sources do not establish exact Low Damp range, default, curve, pivot, or placement.",
        "Physical Windows playback and sustained Android/Linux/Windows target-device timing remain manual."
    ],
    "official_sources": [
        {
            "title": "Fender Tone Master Pro Model Guide H",
            "url": "https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf#page=104",
            "revision": "Printed p. 102 / PDF p. 104, checked 2026-12-10. Date/revision not exposed in checked front matter. Low Damp role only; range/default/curve/pivot/placement not given."
        },
        {
            "title": "Fender Tone Master Pro firmware history",
            "url": "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates",
            "revision": "v1.8.87 dated 2026-11-23, checked 2026-12-10. Notes contain a Virtual Capo correction and no Large Plate change; installed firmware unknown."
        },
        {
            "title": "Fender Tone Master Pro Model Guide v1.1.100 / Rev. A",
            "url": "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=56",
            "revision": "Printed p. 54; lists Large Plate Low/High Damp and describes Low/High Tone as post-reverb shelves. Numeric controls remain unpublished."
        }
    ]
}
NEXT_CURSOR = {
    "task": "Flagship effects implementation and capability audit",
    "next_device": "HeadRush Prime",
    "next_feature": "Up Tune source audit is complete and documentation-limited. Check the next exact-source-supported HeadRush Prime control gap; when no usable parameter table exists, record the uncertainty and continue through the other flagship comparison rows.",
    "qualification": "Keep Prime v5.2 model-specific controls unknown where the guide is inaccessible or absent, preserve source/installed-firmware distinctions, and do not infer DSP/settings/sound parity. Preserve expression-volume, footswitch-display, and independent general-research queues. Existing Prime Fill Select modes and enabled-fill mask remain tested; Next Pattern behavior and device validation remain open."
}


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (isinstance(record, dict) and record.get("name") == value.get("name")
                and record.get("date") == value.get("date")):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def updated_state(state: dict, head: str) -> dict:
    current = state.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if not isinstance(state.get("completed_checkpoints"), list):
        raise ValueError("completed_checkpoints must remain a list")
    if not isinstance(state.get("active_goal_checkpoints"), list):
        raise ValueError("active_goal_checkpoints must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    if not any(
        isinstance(item, dict) and item.get("name") == previous.get("name")
        and item.get("date") == previous.get("date")
        for item in result["completed_checkpoints"]
    ):
        result["completed_checkpoints"].append(copy.deepcopy(previous))
    insert_or_replace(result["completed_checkpoints"], CHECKPOINT)
    insert_or_replace(result["active_goal_checkpoints"], CHECKPOINT)
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint_commit"] = head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: CHECKPOINT[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(CHECKPOINT)
    result["continuation_cursor"] = copy.deepcopy(NEXT_CURSOR)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT['name']} (Reverb ID 30 / display 31)")
    print(f"Previous verified HEAD: {head}")
    print(f"Next device: {NEXT_CURSOR['next_device']}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)
    print("Updated current/latest/previous state, checkpoint history, and continuation cursor.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
