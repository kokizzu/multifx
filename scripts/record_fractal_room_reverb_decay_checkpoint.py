#!/usr/bin/env python3
"""Plan or record the Fractal-family Room Reverb decay-role checkpoint."""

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
    "Fractal FM9-family Plex Delay time-LFO — project-authored Delay mapping"
)
CHECKPOINT = {
    "name": "Fractal FM9-family Reverb frequency-dependent decay — project-authored Room mapping",
    "date": "2026-12-11",
    "device": "Fractal FM9 Mark II Turbo comparison candidate; installed firmware unknown.",
    "feature": "Project-authored low/high frequency decay controls on existing Room Reverb ID 28; no new picker row or model-count change.",
    "category": "Reverb",
    "picker_index": 28,
    "display_number": 29,
    "documented_controls": (
        "The November 2026 Blocks Guide, printed p. 94, describes the Reverb block as multi-band and names Crossover Frequency, Low Freq Time, and High Freq Time for low/high decay behavior. It gives shortening high-frequency decay in an absorptive room as an example. For Spring types, the Basic page instead shows Time, Tone, Dwell, Predelay, Size, and Number of Springs. Numeric bounds/defaults and DSP cost are not published; exact FM9 Mark II Turbo applicability and installed firmware remain unknown."
    ),
    "project_controls": (
        "Project-authored one-pole split of existing damped comb feedback, Off by default. Crossover is 80 Hz to min(8 kHz, 0.4 x sample rate), 500 Hz default; Low/High Freq Time are 0.15–8 s, both 0.8 s default. Changes use a 20 ms ramp, and enabling seeds both band times from the current Decay value. Equal band times reproduce the legacy damped feedback response. Native state is 116,088 B (+216 B from 115,872 B); active browser/WASM state is 115,876 B (+220 B from 115,656 B). No new delay buffer, fixed path latency, or process allocation. These ranges/defaults/topology are project-authored, not Fractal settings or parity."
    ),
    "status": "Automated implementation, browser, Windows, and performance checks passed; publication is recorded after the feature commit is pushed.",
    "verification": {
        "native": "make -s test-room-reverb and make -s test pass; all 167 CTests, 13 fixture-safety checks, and 6 effect-descriptor checks pass. Focused tests cover defaults, bounds/non-finite fallback, distinct low/high tails, equal-time response, ramp partition invariance, reset, and no process allocations.",
        "browser": "make -s web-test-room-reverb-tail-modes passes HeadlessChrome 151 Play using existing local prerecorded stereo Guitar-TECHS DI through categorized Reverb ID 28. Default-Off/ranges and UI-to-WASM routing pass; swapped Low/High times of 3 s and 0.18 s change the captured output by RMS 0.0450108. Active Room WASM state is 115,876 B. This demonstrates fixture routing, not listening quality or hardware parity.",
        "windows": "make -s test-windows-host passes live-host option/bounds and processor output tests; make -s windows-cross-build builds and links all 102 MinGW targets, including the live host and Room benchmark. The test harness default Room callback profile measured p50/p95/max 0.2341/0.2768/0.2946% of the 2.6667 ms budget; it is not an isolated frequency-decay measurement. Physical Windows playback remains untested.",
        "performance": "Three AMD Ryzen 9 5950X Release runs at 48 kHz stereo/128 frames (2.6667 ms), 3,000 warm-up and 20,000 measured calls/profile. Median-of-run p50/p95/p99/p99.9/max callback-budget shares: Off 0.1733/0.3019/0.3540/0.5329/1.6763%; enabled equal 1.8/1.8 s 0.1890/0.2876/0.4114/0.6866/1.8450%; Low/High 3.0/0.3 s 0.1852/0.1932/0.3799/0.5153/2.6600%; 0.3/3.0 s 0.1872/0.3480/0.4163/0.7654/3.3710%. All profiles had 0/20,000 deadline misses and zero callback allocations. Median p50 increase is 0.0119–0.0157 percentage points; p95 differences vary by run, and measurements do not establish stable device DSP cost. Native state is 116,088 B in all profiles; no buffer or fixed latency is added.",
        "documentation": "brand/FRACTAL.md, EFFECTS_MATRIX.md, FLAGSHIP_EFFECT_COMPARISON.md, IMPLEMENTATION_CHECKLIST.md, LATENCY_AND_QUALITY.md, and research-state.json are synchronized. make -s test and make -s test-docs pass; make -s research-verify, jq empty research-state.json, and git diff --check are run after applying this ledger update. No workflow files changed."
    },
    "remaining": [
        "Human listening and physical Fractal comparison.",
        "Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
        "Physical Windows playback and sustained Android/Linux/Windows target-device timing remain manual.",
        "Fractal ranges, defaults, algorithm, DSP, latency, and sound parity remain unverified."
    ],
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
            "revision": "November 2026 cover; Reverb controls printed p. 94; checked 2026-12-11. Names Crossover Frequency, Low Freq Time, High Freq Time and describes their low/high decay role; Spring Basic page lists a different control set. No numeric bounds/defaults or DSP cost published."
        },
        {
            "title": "FM9 downloads and firmware",
            "url": "https://www.fractalaudio.com/fm9-downloads/",
            "revision": "Checked 2026-12-11. FM9 family listing does not separately establish Mark II Turbo firmware applicability; installed hardware firmware is unknown."
        },
        {
            "title": "FM9 Mark II Turbo product page",
            "url": "https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit",
            "revision": "Exact comparison-candidate product page; checked 2026-12-11."
        }
    ],
    "official_source": {
        "urls": [
            "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
            "https://www.fractalaudio.com/fm9-downloads/",
            "https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit"
        ]
    },
    "source_urls": [
        "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
        "https://www.fractalaudio.com/fm9-downloads/",
        "https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit"
    ],
    "qualification": "This is project-authored control-role coverage on existing Schroeder-style Room Reverb ID 28. Fractal documents parameter roles but not the project ranges/defaults, algorithm, DSP, or latency. Exact FM9 Mark II Turbo applicability and installed firmware remain unknown. Do not claim Fractal settings or sound parity; active effect membership and picker IDs are unchanged."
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
    if not isinstance(state.get("completed_checkpoints"), list):
        raise ValueError("completed_checkpoints must remain a list")
    if not isinstance(state.get("active_goal_checkpoints"), list):
        raise ValueError("active_goal_checkpoints must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Feature commit {head} is verified on origin/main at zero ahead/behind. "
        "Native, local-guitar browser/WASM, Windows, full-suite, and isolated "
        "performance checks pass; manual/device checks remain."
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
    already_current = state.get("current_checkpoint", {}).get("name") == CHECKPOINT["name"]
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT['name']} (Reverb picker ID 28)")
    print(f"Published feature HEAD: {head}")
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
    print("Updated current/latest/previous state and active/completed histories; research queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
