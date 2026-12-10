#!/usr/bin/env python3
"""Record the published Plex Delay time-LFO implementation checkpoint."""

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
    "Fender Tone Master Pro Large Room High/Low EQ — "
    "project-authored Room Reverb mapping"
)
CHECKPOINT = {
    "name": "Fractal FM9-family Plex Delay time-LFO — project-authored Delay mapping",
    "date": "2026-12-11",
    "device": "Fractal FM9 Mark II Turbo comparison candidate; installed firmware unknown.",
    "feature": "Project-authored delay-time LFO inside existing Delay picker ID 76; no new row or model-count change.",
    "category": "Delay",
    "picker_index": 76,
    "documented_controls": (
        "The November 2026 Blocks Guide, printed p. 90, lists Plex Delay LFO Rate, "
        "Depth, and Tempo sync, and describes chorus-like modulation. It does not "
        "publish waveform, numeric bounds/defaults, detailed routing, or DSP cost. "
        "The official FM9 downloads page lists v12.0 (2026-07-07) for FM9 Original/Turbo, "
        "not Mark II Turbo separately; exact revision applicability and installed "
        "firmware remain unknown."
    ),
    "project_controls": (
        "Project-authored sine LFO, Off with zero depth by default; rate 0.05–10 Hz "
        "(0.50 Hz default), depth 0–8 ms (0 default), and 14 project tempo divisions. "
        "A shared phase/sine calculation drives bounded fractional reads on active "
        "delay lines and a 5 ms depth ramp. Zero depth preserves the integer-read path. "
        "No picker row, delay ring, fixed latency, or processing allocation is added. "
        "Native processor state is 1,312,536 B (+136 B); active WASM effect memory is "
        "1,312,392 B. Values and mapping are project choices, not Fractal settings, "
        "DSP, routing, or sound parity."
    ),
    "status": "Automated native, offline CLI, local-guitar browser/WASM, Windows, and isolated performance checks passed; feature commit is verified separately.",
    "verification": {
        "native": "make -s test-plex-delay-modulation passes focused native tests for Off/zero-depth identity, bounds, output change, tempo sync, deterministic reset, fixed memory, and zero process allocations. make -s test passes all 167 CTests.",
        "offline_cli": "make -s test-plex-delay-modulation passes the prerecorded CLI On/Off render check; tempo-synced 4 ms depth output-difference RMS is 0.025117.",
        "browser": "make -s web-test-fractal-plex-time-lfo passes HeadlessChrome 151 Play on existing local prerecorded stereo Guitar-TECHS DI, 48 kHz / 48,000 frames, categorized Delay ID 76. Free-rate and quarter-note/120-BPM output-difference RMS are 0.00041004 and 0.00039355; active WASM effect memory remains 1,312,392 B.",
        "windows": "make -s test-windows-host passes WASAPI parser/callback tests; make -s windows-cross-build succeeds. Physical Windows audio playback remains untested.",
        "performance": "AMD Ryzen 9 5950X Release, GCC 13.3, 48 kHz stereo, 128-frame callback (2.6667 ms), 3,000 warm-up, 20,000 measured calls/profile, three runs. Median-of-run p50/p95/p99/p99.9/max as callback-budget percent: one line Off 0.1200/0.2186/0.2603/0.5925/4.8332%; On 0.1751/0.3008/0.4013/0.7242/5.5670%; eight lines Off 0.2453/0.7467/1.0718/1.5559/5.3443%; On 0.4639/1.0875/1.5458/2.4462/4.9899%. All profiles had 0/20,000 deadline misses. These are isolated processor-call measurements, not whole-chain or target-device estimates.",
        "documentation": "make -s test-docs reports 330 source requirements / 352 tracked rows. After ledger update, make -s research-verify, jq empty research-state.json, and git diff --check pass. No workflow files changed.",
    },
    "remaining": [
        "Human listening and direct physical Fractal comparison.",
        "Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
        "The combined Plex Detune browser target still fails its separate MUTE FX IN dry-path Mix scaling assertion; cause is undetermined.",
        "Physical Windows playback and sustained Android/Linux/Windows target-device timing remain manual.",
        "Fractal settings, DSP, routing, and sound parity remain unverified.",
    ],
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
            "revision": "November 2026 cover; Plex Delay printed p. 90; checked 2026-12-11. Lists LFO Rate, Depth, Tempo sync and chorus-like modulation; no waveform, numeric bounds/defaults, detailed routing, or DSP cost.",
        },
        {
            "title": "FM9 downloads and firmware",
            "url": "https://www.fractalaudio.com/fm9-downloads/",
            "revision": "Checked 2026-12-11; v12.0 dated 2026-07-07 lists FM9 Original/Turbo but does not separately name Mark II Turbo. Installed firmware unknown.",
        },
        {
            "title": "FM9 Mark II Turbo product page",
            "url": "https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit",
            "revision": "Exact comparison-candidate revision; checked 2026-12-11.",
        },
    ],
    "qualification": "This is role coverage in the project-authored existing Delay ID 76. The documented source establishes control names and a chorus-like role only. Do not transfer project waveform, ranges, defaults, routing, CPU, latency, or sound to Fractal hardware. Exact Mark II Turbo applicability and installed firmware remain unknown; active inventory membership is unchanged.",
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
        f"Feature commit ae3e79dba9340a906e38595bfcfb5f2a98ae2073 is verified "
        f"on origin/main at zero ahead/behind (recorded HEAD {head}). Automated "
        "native, CLI, browser/WASM, Windows, and desktop performance checks pass; "
        "human/device checks remain. The combined Plex bypass browser assertion "
        "is still under investigation."
    )
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint_commit"] = head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "status")
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    head = published_head() if mode == "apply" else subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    already_current = (
        state.get("current_checkpoint", {}).get("name") == CHECKPOINT["name"]
    )
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT['name']} (Delay picker ID 76)")
    print(f"Feature commit: ae3e79dba9340a906e38595bfcfb5f2a98ae2073")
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
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)
    print("Updated current/latest/previous state and both checkpoint histories; queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
