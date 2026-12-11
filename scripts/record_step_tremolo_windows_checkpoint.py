#!/usr/bin/env python3
"""Plan/apply the published Step Tremolo Windows-host research checkpoint."""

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
    "Fender Tone Master Pro Seamless Tap Tempo Delay — project-authored standard Delay control"
)
CHECKPOINT = {
    "name": "Fender Tone Master Pro Step Tremolo — Windows WASAPI live host",
    "date": "2026-12-11",
    "device": "Fender Tone Master Pro comparison; installed unit firmware unknown.",
    "feature": "Project-authored Windows WASAPI live-host support for existing Modulation Step Tremolo ID 97; no picker row or active-model-count change.",
    "category": "Modulation",
    "picker_index": 97,
    "display_number": 98,
    "documented_controls": (
        "Fender's official firmware history, checked 2026-12-11, records Step Tremolo in "
        "v1.8.45 (2026-06-03), a step-effects crash fix in v1.8.58 (2026-07-15), and "
        "v1.8.87 (2026-11-23) as the current listed firmware. It publishes no per-effect "
        "parameter table, numeric bounds/defaults, DSP, or tempo behavior. Installed firmware "
        "is unknown."
    ),
    "project_controls": (
        "The existing project Step Tremolo exposes rate 0.05–20 Hz (4 Hz default), depth "
        "0–1 (0.75 default), step count 1–16 (8 default), 16 editable levels (default "
        "pattern 1, 0.75, 0.5, 0.75 repeating), and transition 0–100 ms (4 ms default). "
        "The Windows WASAPI host selects it with --effect step-tremolo and applies these "
        "project controls before audio startup. Native state is 136 B; fixed latency and "
        "processing allocations are zero. No picker row or inventory item was added."
    ),
    "status": "Automated checks pass; feature publication is recorded after the commit is pushed and verified.",
    "verification": {
        "native": (
            "make -s test-step-tremolo passes the focused Step Tremolo CTest (1/1). "
            "make -s test passes the full suite (168/168 CTests, 13 fixture-safety checks, "
            "6 effect-descriptor checks, and Chrome startup)."
        ),
        "browser": (
            "make -s web-test-step-tremolo passes HeadlessChrome 151 local Guitar-TECHS "
            "stereo DI Play at 48 kHz / 48,000 frames, existing effect ID 97, 4 steps, "
            "4 Hz, full depth, and 4 ms transition; difference RMS 0.0252989976 and peak "
            "0.1374164. The focused harness required adding Step Tremolo to its focused "
            "effect allowlist before it reached the capture assertions."
        ),
        "windows": (
            "make -s test-windows-host passes parser default/range/wrong-effect tests and "
            "shared-DSP callback equivalence across eleven 128-frame callbacks, verifies "
            "configuration is pre-runtime only, and records zero callback allocations. "
            "make -s windows-cross-build compiles the MinGW Windows live host and tests. "
            "Physical Windows endpoint playback is untested."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo / 128 frames (2.6667 ms), "
            "3,000 warm-up and 20,000 measured process() calls. Native state is 136 B; "
            "both profiles have 0 added fixed latency, 0 process allocations, and 0/20,000 "
            "deadline misses. Defaults p50/p95/p99/p99.9/max are "
            "0.014/0.017/0.026/0.030/0.453% of callback budget; stress "
            "(20 Hz, full depth, 16 steps, 100 ms transition) is "
            "0.016/0.017/0.024/0.031/0.814%. These are isolated Linux desktop processor-call "
            "measurements, not Windows endpoint or target-device guarantees."
        ),
        "documentation": (
            "brand/FENDER.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, "
            "IMPLEMENTATION_CHECKLIST.md, LATENCY_AND_QUALITY.md, and research-state.json "
            "record source limits, implementation, verification, and manual work."
        ),
    },
    "remaining": [
        "Fender Step Tremolo parameter ranges/defaults, DSP, tempo behavior, and installed firmware remain unknown.",
        "Physical Windows endpoint playback and human listening remain manual.",
        "Sustained Android/Linux/Windows target-device timing remains manual.",
        "No Fender or Stadium settings, algorithm, DSP, or sound parity is claimed.",
    ],
    "official_sources": [
        {
            "title": "Fender Tone Master Pro firmware and Pro Control app updates",
            "url": "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates",
            "revision": (
                "Checked 2026-12-11. Records the v1.8.45 Step Tremolo addition, "
                "v1.8.58 step-effects crash fix, and current listed v1.8.87 (2026-11-23). "
                "No Step Tremolo parameter table or tempo behavior is published."
            ),
        }
    ],
    "official_source": {
        "urls": [
            "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates"
        ]
    },
    "source_urls": [
        "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates"
    ],
    "qualification": (
        "This is project-authored support on existing Step Tremolo ID 97, not a new model or "
        "effect row. Fender documents release presence and a step-effects crash fix, not "
        "Step Tremolo settings, DSP, tempo behavior, or measured latency. Keep project values "
        "separate from manufacturer specifications; physical/device checks remain open."
    ),
}
NEXT_CURSOR = {
    "task": "Flagship effects implementation and capability audit",
    "next_device": "Six-model comparison audit",
    "next_feature": (
        "Reconcile the remaining six-model comparison and research queue against the current "
        "picker, then choose the next exact-source-supported implementation gap. Skip source "
        "audits already complete as documentation-limited (including Prime Up Tune and Stadium "
        "Mutant Filter) unless new primary-source evidence appears; continue one tested and "
        "published checkpoint at a time."
    ),
    "qualification": (
        "Keep model, firmware, source, and parity limits explicit; do not invent undocumented "
        "algorithms, parameter ranges, defaults, DSP, or sound parity. Continue native, local "
        "prerecorded-guitar browser/WASM, Windows, CPU/memory/latency/allocation checks. Preserve "
        "the independent expression-volume, footswitch-display, and general-research queues "
        "plus manual hardware/listening checks."
    ),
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


def published_head() -> str:
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    upstream = subprocess.run(
        ["git", "rev-parse", "origin/main"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if head != upstream:
        raise ValueError(
            "HEAD must equal freshly fetched origin/main before applying the published checkpoint"
        )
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
    previous = copy.deepcopy(current)
    if not any(
        isinstance(item, dict)
        and item.get("name") == previous.get("name")
        and item.get("date") == previous.get("date")
        for item in result["completed_checkpoints"]
    ):
        result["completed_checkpoints"].append(copy.deepcopy(previous))
    if not any(
        isinstance(item, dict)
        and item.get("name") == previous.get("name")
        and item.get("date") == previous.get("date")
        for item in result["active_goal_checkpoints"]
    ):
        result["active_goal_checkpoints"].append(copy.deepcopy(previous))

    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Feature commit {head} is verified on origin/main at zero ahead/behind. "
        "Native, local-guitar browser/WASM, Windows host/cross-build, documentation, and "
        "CPU/memory checks pass; physical playback/listening and target-device timing remain."
    )
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint_commit"] = head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in (
            "name",
            "date",
            "category",
            "picker_index",
            "display_number",
            "status",
        )
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    result["continuation_cursor"] = copy.deepcopy(NEXT_CURSOR)
    result["capability_audit_cursor"] = copy.deepcopy(NEXT_CURSOR)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    head = (
        published_head()
        if mode == "apply"
        else subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    )
    already_current = (
        state.get("current_checkpoint", {}).get("name") == CHECKPOINT["name"]
    )
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT['name']} (Modulation ID 97 / display 98)")
    print(f"Recorded HEAD: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    if already_current:
        print("Already current; research-state.json unchanged")
        return 0
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="\n",
        dir=ROOT,
        prefix=".research-state-",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)
    print("Updated current/latest/previous state and checkpoint histories; queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
