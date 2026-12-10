#!/usr/bin/env python3
"""Record the validated Fender Large Room EQ checkpoint after publication."""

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
EXPECTED_CURRENT = "Fender Tone Master Pro Large Room Diffuse — project-authored Room Reverb mapping"
CHECKPOINT = {
    "name": "Fender Tone Master Pro Large Room High/Low EQ — project-authored Room Reverb mapping",
    "date": "2026-12-11",
    "device": "Fender Tone Master Pro; installed firmware unknown.",
    "feature": "Project-authored High/Low EQ control roles on existing Room Reverb ID 28; no new effect row or model-count change.",
    "category": "Reverb",
    "picker_index": 28,
    "display_number": 29,
    "documented_controls": "The exact-model Model Guide v1.1.100 / Rev. A, printed p. 54, lists High EQ and Low EQ for Large Room but gives no numeric ranges, defaults, pivot frequencies, filter laws, or signal-path placement. The current official Model Guide H could not be inspected in the available document viewer, so applicability there remains unknown. The official firmware history checked 2026-12-11 lists v1.8.87 dated 2026-11-23 without a Large Room EQ note; this does not establish unchanged behavior or installed firmware.",
    "project_controls": "Project-authored wet-only one-pole Low and High shelves, each −12…+12 dB with neutral 0 dB default; project pivots 280 Hz and 5.2 kHz; 20 ms gain ramps. Mix 0 preserves exact dry samples; the existing ±8 Stack wet-state cap remains after EQ. Native state is 115,872 B (+64 B from the prior 115,808 B Diffuse build); active WASM effect memory is 115,656 B (+60 B from 115,596 B). No new delay buffer, fixed latency, or processing allocation. These values and mappings are not Fender settings, DSP, or sound parity.",
    "status": "Automated implementation, browser/WASM local-guitar playback, Windows, full-suite, documentation, and performance checks pass; publication is verified separately.",
    "verification": {
        "native": "make -s test-room-reverb and make -s test pass; coverage includes defaults, bounds/non-finite fallback, independent wet shelf response, 20 ms ramp partition invariance, exact dry identity at Mix 0, memory, and zero process allocations.",
        "browser": "make -s web-test-room-reverb-tail-modes passes HeadlessChrome 151 using the existing local prerecorded stereo Guitar-TECHS DI through categorized Reverb ID 28 Play. At +12 dB versus neutral, observed output-difference RMS is 0.1086502 for Low EQ and 0.00371306 for High EQ. These establish routing on this fixture, not sound quality or vendor parity.",
        "windows": "make -s test-windows-host passes portable WASAPI option/callback checks with no callback allocations; the neutral callback profile measured p50/p95/max of 0.2607/0.3038/0.3173% of a 2.6667 ms budget. make -s windows-cross-build builds the shared core, Windows live host, and tests; physical Windows playback is untested.",
        "performance": "Three AMD Ryzen 9 5950X Release runs at 48 kHz stereo/128 frames (2.6667 ms), 3,000 warm-up and 20,000 callbacks/profile. Median-of-run p50/p95/p99/p99.9/max callback-budget shares: neutral 0.1609/0.2715/0.3570/0.6345/4.6344%; Low +12 dB 0.1725/0.2171/0.2869/0.6521/2.5032%; High +12 dB 0.1725/0.2681/0.3600/1.2829/3.5034%; both +12 dB 0.1755/0.2809/0.3964/1.1171/5.7834%. All run/profile wall-clock deadline-miss counts were zero. Small and run-variable deltas do not establish a stable incremental CPU cost. One both-shelves run had a 26.9021% max scheduling outlier without a deadline miss.",
        "documentation": "brand/FENDER.md, EFFECTS_MATRIX.md, FLAGSHIP_EFFECT_COMPARISON.md, IMPLEMENTATION_CHECKLIST.md, LATENCY_AND_QUALITY.md, and research-state.json are synchronized. make -s test-docs, make -s research-verify, jq empty research-state.json, and git diff --check pass. make -s test passes the full CTest, fixture-safety, descriptor, and Chrome startup suites."
    },
    "remaining": [
        "Human listening and physical Tone Master Pro comparison.",
        "Current Guide H control applicability and installed firmware remain unknown.",
        "Physical Windows playback and sustained Android/Linux/Windows target-device timing remain manual."
    ],
    "official_sources": [
        {
            "title": "Tone Master Pro Model Guide v1.1.100 / Rev. A",
            "url": "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=56",
            "revision": "Exact-model guide, printed p. 54 / PDF p. 56; checked 2026-12-11. Large Room lists High EQ and Low EQ; numeric ranges/defaults, pivots, filter law, and placement are not published."
        },
        {
            "title": "Tone Master Pro Model Guide H",
            "url": "https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf",
            "revision": "Current official PDF URL checked 2026-12-11; unavailable to the document viewer, so current Large Room EQ applicability could not be confirmed."
        },
        {
            "title": "Fender Tone Master Pro firmware and Pro Control app updates",
            "url": "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates",
            "revision": "Checked 2026-12-11. Lists v1.8.87 dated 2026-11-23; its notes do not identify a Large Room EQ change. Installed firmware is unknown."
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
    "qualification": "The project implementation maps control roles onto its existing Schroeder-style Room Reverb; it is not Fender Large Room or Fender DSP. Do not transfer project ranges, defaults, pivots, filter law, placement, latency, or sound to the hardware. Current Guide H applicability and installed firmware remain unknown. Active instrument membership and picker IDs are unchanged."
}


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (isinstance(record, dict) and record.get("name") == value.get("name")
                and record.get("date") == value.get("date")):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def published_head() -> str:
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()
    upstream = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()
    if head != upstream:
        raise ValueError("HEAD must equal freshly fetched origin/main before applying the published checkpoint")
    return head


def updated_state(state: dict, head: str) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == CHECKPOINT["name"]:
        return copy.deepcopy(state)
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
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Commit {head} is verified on origin/main at zero ahead/behind. "
        "Automated implementation and performance checks pass; human/device checks remain."
    )
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint_commit"] = head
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
        head = published_head()
    else:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True
        ).stdout.strip()
    already_current = state.get("current_checkpoint", {}).get("name") == CHECKPOINT["name"]
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT['name']} (Reverb ID 28 / display 29)")
    print(f"Recorded HEAD: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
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
    print("Updated current/latest/previous state and both checkpoint histories; continuation queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
