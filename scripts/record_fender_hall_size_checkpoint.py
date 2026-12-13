#!/usr/bin/env python3
"""Record and verify the published Fender Large Hall Size checkpoint."""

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
EXPECTED_CURRENT = "Fractal FM9-family Sweep Delay — November 2026 source revision audit"
CHECKPOINT = {
    "name": "Fender Tone Master Pro Large Hall Size — project-authored Hall Reverb control",
    "date": "2026-12-13",
    "device": "Fender Tone Master Pro; current Guide H applicability and installed firmware remain unknown.",
    "feature": "Project-authored Hall Size on existing Hall Reverb at Reverb picker ID 29 / display 30; no new picker row or active-model-count change.",
    "category": "Reverb control",
    "picker_index": 29,
    "display_number": 30,
    "documented_controls": (
        "The exact-model Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 53, "
        "lists Hall Size for Large Hall and describes it as adjusting the size of hall "
        "reverb reflections. The guide publishes no numeric range/default, mapping, "
        "algorithm, topology, DSP cost, or latency. The current official firmware page "
        "lists v1.8.87 dated 2026-11-23; its current entry does not identify a Hall Size "
        "change. This does not establish unchanged behavior or installed firmware. "
        "Current Guide H applicability remains unknown."
    ),
    "project_controls": (
        "Project-authored Hall Size is 50–150%, default 100%; the default reproduces the "
        "pre-control output bit-for-bit. It scales existing comb/diffuser reflection times, "
        "retargets comb feedback to preserve selected decay, and uses the existing 20 ms "
        "parameter ramp. Construction-time storage covers the maximum setting: 267,508 B "
        "native and 267,204 B active browser/WASM at 48 kHz stereo (+73,704/+73,624 B). "
        "No picker row, added fixed dry latency, or process allocation. These are project "
        "choices and measurements, not Fender settings, topology, DSP, or sound parity."
    ),
    "status": "Native, browser/WASM local-guitar Play, Windows live-host, MinGW, docs, and CPU/memory checks pass; publication is verified separately.",
    "verification": {
        "native": "make -s test-hall-reverb passes the old-output fingerprint, default identity, bounds/non-finite fallback, 50/150% response, smoothing/partition invariance, fixed storage, finite output, reset, and zero process allocations.",
        "browser": "make -s web-test-hall-reverb-size passes browser/WASM Play on existing local prerecorded Guitar-TECHS stereo DI through Reverb ID 29. The UI serializes 50/150%; repeated 100% versus 150% Play captures differ by RMS 0.0109676–0.0200338 across 34,816–36,864 samples. Active Hall state is 267,204 B. This is a routing/output smoke, not listening quality or Fender parity.",
        "windows": "make -s test-five-band-eq passes the portable WASAPI processor regression, including size default/bounds, different 50/150% output, finite callback samples, and zero callback allocations. make -s windows-cross-build builds the MinGW Windows host/tests in 106 steps; physical Windows playback remains untested.",
        "performance": "make -s bench-hall-reverb-size, AMD Ryzen 9 5950X Release, 48 kHz stereo/128 frames, 2,000 warm-up and 20,000 callbacks/profile. One run began at host load averages 25.52/24.65/20.41. The complete Hall processor at Size 100%/Diffuse 72% used 0.402/0.974/1.905/2.432/8.434% p50/p95/p99/p99.9/max of the 2.667 ms deadline; Size 50% and 150% p95 were 0.939% and 0.747%. All profiles had zero misses and allocations. Host contention makes the setting-to-setting CPU delta inconclusive; these are not Fender DSP or device estimates.",
        "documentation": "EFFECTS_MATRIX.md, FLAGSHIP_EFFECT_COMPARISON.md, IMPLEMENTATION_CHECKLIST.md, LATENCY_AND_QUALITY.md, RESEARCH.md, brand/FENDER.md, and research-state.json record the source limits, control, memory, and performance. Documentation/research validators and git diff --check pass after the ledger update.",
    },
    "remaining": [
        "Human listening and comparison with a physical Tone Master Pro remain manual.",
        "Current Guide H applicability and installed hardware firmware are unknown.",
        "Physical Windows playback and sustained Android/Linux/Windows target-device timing remain manual.",
    ],
    "official_sources": [
        {
            "title": "Tone Master Pro Model Guide v1.1.100 / Rev. A",
            "url": "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=55",
            "revision": "Exact-model guide, printed p. 53 / PDF p. 55; checked 2026-12-13. Large Hall lists Hall Size as adjusting reverb-reflection size; numeric range/default and implementation details are unpublished.",
        },
        {
            "title": "Fender Tone Master Pro firmware and Pro Control app updates",
            "url": "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates",
            "revision": "Checked 2026-12-13. Lists v1.8.87 dated 2026-11-23; its current release entry does not identify a Hall Size change. Installed firmware remains unknown.",
        },
    ],
    "source_urls": [
        "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=55",
        "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates",
    ],
    "qualification": "Hall Size is a project-authored role mapping on the existing Hall Reverb. Do not transfer its range, default, delay scaling, feedback law, DSP, latency, or sound to Fender hardware. The source publishes none of those implementation details. Current Guide H applicability and installed firmware remain unknown; picker membership and declared active model count are unchanged.",
}


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (isinstance(record, dict) and record.get("name") == value["name"]
                and record.get("date") == value["date"]):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def git_value(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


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
        f"Implementation commit {head} is verified on origin/main at zero ahead/behind. "
        "Automated checks pass; only manual listening/device and source-applicability checks remain."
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


def write_state(state: dict) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(state, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)


def verify_state(state: dict) -> None:
    name = CHECKPOINT["name"]
    current = state.get("current_checkpoint", {})
    latest = state.get("latest_audit", {})
    if current.get("name") != name or latest.get("name") != name:
        raise ValueError("current_checkpoint/latest_audit do not identify Hall Size")
    for list_name in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(
            isinstance(item, dict) and item.get("name") == name
            and item.get("date") == CHECKPOINT["date"]
            for item in state.get(list_name, [])
        ):
            raise ValueError(f"{list_name} is missing the Hall Size checkpoint")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "verify":
        verify_state(state)
        print(f"Verified Hall Size checkpoint in {STATE_PATH}")
        return 0

    head = git_value("rev-parse", "HEAD")
    if mode == "apply":
        upstream = git_value("rev-parse", "origin/main")
        if head != upstream:
            raise ValueError("HEAD must equal freshly fetched origin/main before applying the published checkpoint")
    planned = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT['name']} (Reverb ID 29 / display 30)")
    print(f"Recorded implementation HEAD: {head}")
    print(f"Completed checkpoints: {len(planned['completed_checkpoints'])}")
    print(f"Active-goal checkpoints: {len(planned['active_goal_checkpoints'])}")
    if state.get("current_checkpoint", {}).get("name") == CHECKPOINT["name"]:
        verify_state(state)
        print("Already current; research-state.json unchanged")
        return 0
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0
    write_state(planned)
    verify_state(json.loads(STATE_PATH.read_text(encoding="utf-8")))
    print("Updated latest/current/previous state and checkpoint histories; research queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
