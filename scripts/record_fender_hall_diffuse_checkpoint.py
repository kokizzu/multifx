#!/usr/bin/env python3
"""Record the validated Hall Diffuse checkpoint after its feature commit is published."""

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
EXPECTED_CURRENT = "Fractal FM9-family Rhythm Tap Delay — Bypass Mode"
CHECKPOINT = {
    "name": "Fender Tone Master Pro Large Hall Diffuse — project-authored Hall Reverb mapping",
    "date": "2026-12-11",
    "device": "Fender Tone Master Pro; current Guide H applicability and installed firmware are unknown.",
    "feature": "Project-authored Diffuse control on existing Hall Reverb at Reverb picker ID 29 / display 30; no new row or active-model-count change.",
    "category": "Reverb",
    "picker_index": 29,
    "display_number": 30,
    "documented_controls": (
        "The exact-model Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 53, "
        "lists Diffuse for Large Hall and describes it as adjusting the build-up of echo "
        "density and reverb reflections. It publishes no numeric range/default, transfer "
        "curve, internal topology, DSP cost, or latency. The current official firmware "
        "history lists v1.8.87 dated 2026-11-23; its notes do not identify a Large Hall "
        "Diffuse change, which does not prove unchanged behavior or installed firmware. "
        "Current Guide H applicability remains unverified."
    ),
    "project_controls": (
        "Project-authored Diffuse is 0–90%, default 72%, mapped linearly to the coefficient "
        "of the existing two allpass diffuser stages. The 72% default maps to the prior "
        "fixed 0.72 coefficient; changes use the existing 20 ms parameter ramp. No picker "
        "row, new buffer, fixed dry latency, or process allocation is added. Native effect "
        "state is 193,820 B (+16 B); active browser/WASM Hall state is 193,580 B. These are "
        "project values and implementation details, not Fender settings, DSP, or sound parity."
    ),
    "status": "Automated native, local-guitar browser/WASM Play, Windows host/build, full-suite, documentation, and performance checks pass; upstream publication is recorded after the implementation commit.",
    "verification": {
        "native": "make -s test-hall-reverb passes default preservation/equivalence, bounds and non-finite fallback, endpoint response, smoothed callback partitioning, finite output, reset, and zero process allocations. make -s test passes all 168/168 CTests.",
        "browser": "make -s web-test-hall-reverb-diffuse passes HeadlessChrome 151 using the existing local prerecorded Guitar-TECHS stereo DI at categorized Reverb ID 29. Independent 72% versus 90% Play captures produced output-difference RMS 0.0028690–0.0213028 across 34,816 compared samples; capture metrics vary by invocation. Active Hall state reports 193,580 B. This is a routing/output smoke, not sound quality or Fender parity; the focused native test verifies the endpoint response directly.",
        "windows": "make -s test-windows-host passes Hall option parsing, 0/72/90% callback behavior, default equivalence, invalid/wrong-effect rejection, finite output, and zero callback allocations. make -s windows-cross-build builds the MinGW Windows live host and tests. Physical Windows endpoint playback is untested.",
        "full_suite": "make -s test passes 168/168 CTests, 13 audio-fixture safety tests, 6 effect-descriptor checks, the Chrome startup regression, and documentation validation (330 source requirements / 352 tracked rows). make -s test-docs, make -s research-verify, jq empty research-state.json, and git diff --check pass.",
        "performance": "Three AMD Ryzen 9 5950X Linux Release runs at 48 kHz stereo/128 frames (2.666667 ms deadline), 2,000 warm-up and 20,000 measured callbacks/profile. Median-of-run default p50/p95/p99/p99.9/max is 0.197/0.323/0.386/0.621/5.993% of the callback budget. The 0% and 90% profiles are tabulated in LATENCY_AND_QUALITY.md. All profiles have finite output, zero deadline misses, and zero process allocations. Native state is 193,820 B, active WASM state 193,580 B, and added fixed dry latency 0 samples. These are isolated processor-call shares, not Fender DSP use or a device guarantee.",
        "documentation": "brand/FENDER.md, EFFECTS_MATRIX.md, FLAGSHIP_EFFECT_COMPARISON.md, IMPLEMENTATION_CHECKLIST.md, LATENCY_AND_QUALITY.md, RESEARCH.md, and this state record document the source revision, limitations, implementation, measurements, and remaining manual checks.",
    },
    "remaining": [
        "Human listening and comparison with a physical Tone Master Pro remain manual.",
        "Current Guide H control applicability and installed hardware firmware are unknown.",
        "Physical Windows playback and sustained Android/Linux/Windows target-device timing remain manual.",
    ],
    "official_sources": [
        {
            "title": "Tone Master Pro Model Guide v1.1.100 / Rev. A",
            "url": "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=55",
            "revision": "Exact-model guide; printed p. 53 / PDF p. 55. Checked 2026-12-11. Large Hall lists Diffuse as echo-density/reflection build-up; numeric range/default, curve, topology, DSP, and latency are unpublished.",
        },
        {
            "title": "Fender Tone Master Pro Model Guide H",
            "url": "https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf",
            "revision": "Current official PDF URL checked 2026-12-11; available viewer could not inspect the document, so applicability of the v1.1.100 Large Hall table remains unknown.",
        },
        {
            "title": "Fender Tone Master Pro firmware and Pro Control app updates",
            "url": "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates",
            "revision": "Checked 2026-12-11. Lists v1.8.87 dated 2026-11-23; its notes do not identify a Large Hall Diffuse change. Installed firmware is unknown.",
        },
    ],
    "source_urls": [
        "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=55",
        "https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf",
        "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates",
    ],
    "qualification": "This is a project-authored control on the existing Hall Reverb. The source does not publish the Fender range, default, curve, topology, DSP, or latency; do not transfer project values or claim Fender settings, algorithm, DSP, or sound parity. Current Guide H applicability and installed firmware remain unknown. Picker membership and active model count are unchanged.",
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
        result["completed_checkpoints"].append(previous)
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Implementation commit {head} is verified on origin/main at zero ahead/behind. "
        "All automated implementation/performance checks pass; remaining items are manual/source applicability checks."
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
    print(f"Checkpoint: {CHECKPOINT['name']} (Reverb ID 29 / display 30)")
    print(f"Recorded implementation HEAD: {head}")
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
    print("Updated latest/current checkpoint and both histories; continuation queues were preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
