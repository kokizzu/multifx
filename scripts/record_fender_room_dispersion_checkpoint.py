#!/usr/bin/env python3
"""Record the published Fender Large Room Dispersion checkpoint."""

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
EXPECTED_CURRENT = "HeadRush Prime Vocal Harmony synchronized root-guide route"
CHECKPOINT = {
    "name": "Fender Tone Master Pro Large Room low-frequency Dispersion — project-authored Room Reverb mapping",
    "date": "2026-12-12",
    "device": "Fender Tone Master Pro; installed firmware unknown.",
    "feature": "Project-authored wet low-frequency Dispersion control on existing Room Reverb ID 28; no picker or active-model count change.",
    "category": "Reverb",
    "picker_index": 28,
    "display_number": 29,
    "documented_controls": "The exact-model Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 54, describes the Large Room Dispersion Switch as adjusting the amount of delay applied to low frequencies in the reverb trail. It does not publish a delay value or range, default, resolution, filter/split law, topology, placement, DSP, or latency. The current official Model Guide H could not be inspected, so applicability remains unverified. The official U.S. firmware history checked 2026-12-12 lists v1.8.87 dated 2026-11-23; its notes correct a Virtual Capo semitone issue and do not mention Large Room Dispersion. This does not establish unchanged behavior or installed firmware.",
    "project_controls": "Project-authored default-Off one-pole 250 Hz split of the wet signal, fixed 4 ms delay on the low-pass component, immediate high remainder, and a 20 ms blend ramp. Direct dry audio has no added latency; the wet low component has the intentional 4 ms delay. At 48 kHz stereo this adds 1,632 B native and 1,600 B active WASM state relative to the prior frequency-decay checkpoint; total state is 117,720 B native / 117,476 B active WASM. Storage is preallocated at construction, `process()` does not allocate, and the settled Off path skips per-sample dispersion work. These values are not Fender settings, DSP, or parity.",
    "status": "Feature commit is verified on origin/main; native, browser/WASM local-guitar Play, Windows host, MinGW, full-suite, documentation, and performance checks pass. Physical listening and device/source limits remain open.",
    "verification": {
        "native": "`make -s test-room-reverb` passes default-Off, response, mix-zero dry identity, reset, ramp/partition invariance, and zero-allocation checks; full `make -s test` passes all 170/170 CTests.",
        "browser": "`make -s web-test-room-reverb-tail-modes` passes HeadlessChrome local prerecorded stereo Guitar-TECHS DI Play through categorized Reverb ID 28. Dispersion defaults Off; On versus Off changes captured output by RMS 0.0624786. Active Room memory is 117,476 B. This verifies routing on the fixture, not product parity or listening quality.",
        "windows": "`make -s test-windows-host` passes both portable WASAPI tests, including bounded project-option parsing and the active callback route. `make -s windows-cross-build` passes the 107-step MinGW build for the shared core, live host, and tests. Physical Windows endpoint playback was not run.",
        "performance": "Three AMD Ryzen 9 5950X Release runs at 48 kHz stereo/128 frames (2.6667 ms), 3,000 warm-up and 20,000 measured calls/profile. Median-of-run p50/p95 full Room Reverb callback-budget share is 0.1721/0.3600% Off and 0.1924/0.3750% On; each profile has zero misses and zero process allocations. The small p95 difference changes sign in a scheduling-noisy paired run and is not a stable marginal-cost estimate. Total native/WASM effect state is 117,720/117,476 B, with no new dry-path latency.",
        "documentation": "`make -s test-docs` verifies 330 source requirements and 353 tracked rows. `jq empty research-state.json`, `make -s research-verify`, and `git diff --check` pass. Full tests include 13 fixture-safety checks, six descriptor checks, Chrome startup validation, and 170/170 CTests."
    },
    "remaining": [
        "Human listening and physical Tone Master Pro comparison.",
        "Current Model Guide H applicability and installed firmware remain unknown.",
        "Physical Windows playback and sustained Android/Linux/Windows device runtime/timing remain manual."
    ],
    "official_sources": [
        {
            "title": "Tone Master Pro Model Guide v1.1.100 / Rev. A",
            "url": "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=56",
            "revision": "Exact-model guide, printed p. 54 / PDF p. 56; checked 2026-12-12. Large Room Dispersion Switch delays low frequencies in the reverb trail; no numeric controls or implementation details are published."
        },
        {
            "title": "Tone Master Pro Model Guide H",
            "url": "https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf",
            "revision": "Current official PDF URL checked 2026-12-12; the document viewer could not inspect it, so current Large Room Dispersion applicability is unknown."
        },
        {
            "title": "Fender Tone Master Pro firmware and Pro Control app updates",
            "url": "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates",
            "revision": "U.S. page checked 2026-12-12. Lists v1.8.87 dated 2026-11-23; its notes do not mention Large Room Dispersion. Installed firmware is unknown."
        }
    ],
    "official_source": {
        "urls": [
            "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=56",
            "https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf",
            "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates"
        ]
    },
    "source_urls": [
        "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=56",
        "https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf",
        "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates"
    ],
    "qualification": "This project-authored role mapping is not Fender Large Room behavior. Do not transfer project values, filters, range, latency, DSP, settings, or sound to the hardware. Current Guide H applicability and installed firmware remain unknown. Picker IDs and active model counts are unchanged."
}


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (isinstance(record, dict)
                and record.get("name") == value.get("name")
                and record.get("date") == value.get("date")):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def published_head() -> str:
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True
    ).stdout.strip()
    upstream = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=ROOT, check=True,
        capture_output=True, text=True
    ).stdout.strip()
    if head != upstream:
        raise ValueError("HEAD must equal fetched origin/main before applying this checkpoint")
    return head


def updated_state(state: dict, feature_commit: str) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == CHECKPOINT["name"]:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if not isinstance(state.get("completed_checkpoints"), list):
        raise ValueError("completed_checkpoints must remain a list")
    if not isinstance(state.get("active_goal_checkpoints"), list):
        raise ValueError("active_goal_checkpoints must remain a list")
    if not isinstance(state.get("next_research"), list):
        raise ValueError("next_research must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    if not any(
        isinstance(item, dict)
        and item.get("name") == previous.get("name")
        and item.get("date") == previous.get("date")
        for item in result["completed_checkpoints"]
    ):
        result["completed_checkpoints"].append(copy.deepcopy(previous))
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Feature commit {feature_commit} is verified on origin/main at zero ahead/behind. "
        "Automated implementation/performance checks pass; human and device checks remain."
    )
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint_commit"] = feature_commit
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = checkpoint
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "apply":
        feature_commit = published_head()
    else:
        feature_commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True
        ).stdout.strip()
    already_current = state.get("current_checkpoint", {}).get("name") == CHECKPOINT["name"]
    result = updated_state(state, feature_commit)
    print(f"Checkpoint: {CHECKPOINT['name']} (Reverb ID 28 / display 29)")
    print(f"Feature commit: {feature_commit}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active-goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print(f"Continuation queue: {len(result['next_research'])} items (preserved)")
    if already_current:
        print("Already current; research-state.json unchanged")
        return 0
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
    print("Updated current/latest/previous state and checkpoint histories; continuation queue preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
