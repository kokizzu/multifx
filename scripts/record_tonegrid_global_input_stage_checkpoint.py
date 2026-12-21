#!/usr/bin/env python3
"""Record the published ToneGrid global input gate/output peak checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_browser_preset_library_checkpoint as preset_library


ROOT = preset_library.ROOT
STATE_PATH = preset_library.STATE_PATH
DATE = "2026-12-21"
NAME = "ToneGrid global InputStage gate and final OutputPeak host routes"
IMPLEMENTATION_COMMIT = "dc4a2c205c438028d4bc9799bc5d51999d660a6f"
MAIN_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{MAIN_REVISION}"
PREVIOUS_PERFORMANCE = (
    "On the local Linux Release host, the portable WASAPI processor's empty "
    "48 kHz stereo/128-frame graph measures p95 at 0.037125% of callback "
    "budget with gate off and 0.022125% with gate on at -62 dBFS: +0.01575 "
    "percentage points, with zero deadline misses. A Linux/JACK preset-graph "
    "run reports 0.02925% p95 of the 2.667 ms deadline, 8,192 B workspace, "
    "zero callback allocations, and 0/2,000 misses. The browser's 1 ms "
    "timer cannot measure useful callback CPU; no isolated gate-only browser "
    "memory delta is claimed."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Global input gate and final output metering",
    "source_revision": {
        "main": MAIN_REVISION,
        "checked_at": DATE,
        "source_paths": ["Source/InputStage.h", "Source/OutputPeak.h"],
    },
    "feature": (
        "Add an independently authored global input gate and final-output "
        "held peak across the existing browser, Linux/JACK, and Windows/WASAPI "
        "routes without changing the endpoint conversion boundary or adding "
        "another preset/scene stage."
    ),
    "project_controls": {
        "position": "after global input trim and before the replaceable preset graph",
        "input_gain_db": {"default": 0, "range": [-24, 12], "smoothing_ms": 10},
        "output_gain_db": {"default": 0, "range": [-24, 12], "smoothing_ms": 10},
        "gate": {
            "default": "off",
            "threshold_dbfs": {"default": -62, "range": [-80, -20]},
            "hysteresis_db": 6,
            "attack_ms": 2,
            "detector_release_ms": 20,
            "hold_ms": 30,
            "close_release_ms": 80,
        },
        "input_peak_position": "post-trim, pre-gate",
        "output_peak_position": "after the complete final host output route and global output level",
        "persistence": (
            "Browser controls use a separate localStorage key outside effect scenes. "
            "Linux and Windows persist gain/gate settings in per-user "
            "global-audio.json. Peak reads are transient and consume/reset the hold."
        ),
        "memory_and_latency": (
            "The gate uses fixed state, adds no audio sample workspace or callback "
            "allocation, and adds no fixed algorithmic latency or endpoint conversion."
        ),
    },
    "verification": {
        "automated": (
            "The combined native settings, preset-graph runtime, WASAPI processor, "
            "Linux/JACK bridge and host, Windows MinGW/Wine host, Android boundary, "
            "browser local Guitar-TECHS DI global-input-stage, browser effect/preset "
            "switch-continuity, and whitespace checks pass. Browser coverage verifies "
            "gate-open/closed output, post-trim/pre-gate input metering, raw-input "
            "tuner behavior, tuner-mute final metering, persistence outside scenes, "
            "and no AudioWorklet restart."
        ),
        "performance": (
            "On the local Linux Release host, the portable WASAPI processor's empty "
            "48 kHz stereo/128-frame graph measures p95 at 0.022125% of callback "
            "budget with gate off and 0.037875% with gate on at -62 dBFS: +0.01575 "
            "percentage points, with zero deadline misses. A Linux/JACK preset-graph "
            "run reports 0.02925% p95 of the 2.667 ms deadline, 8,192 B workspace, "
            "zero callback allocations, and 0/2,000 misses. The browser's 1 ms "
            "timer cannot measure useful callback CPU; no isolated gate-only browser "
            "memory delta is claimed."
        ),
        "boundary": (
            "Each host retains one input endpoint boundary, shared Float32 processing, "
            "and one final output boundary. Effect/preset/scene switch tests pass "
            "without silent blocks or browser Worklet restart."
        ),
        "publication": (
            f"Implementation {IMPLEMENTATION_COMMIT} is published on "
            "kokizzu/multifx main."
        ),
    },
    "remaining": [
        "Android has boundary tests but no app-side gate or meter controls.",
        "Physical JACK/PipeWire and WASAPI playback, hardware tuning, and human listening remain manual.",
        "Sustained target-device DSP timing and browser gate-only CPU/memory deltas remain unmeasured.",
        "A distinct recorder-playback path is not claimed; the browser regression covers raw tuner input, tuner mute, and final route metering.",
    ],
    "source_urls": [
        f"{SOURCE_BASE}/Source/InputStage.h",
        f"{SOURCE_BASE}/Source/OutputPeak.h",
    ],
    "qualification": (
        "This is project-authored behavior informed by the pinned source, not a "
        "ToneGrid code, settings, DSP, or sound port. The project gain range, "
        "smoothing, host controls, persistence, and meter API are not claimed as "
        "ToneGrid parity. ToneGrid application code is AGPL-3.0-only and content "
        "assets have separate terms; no ToneGrid source or assets were copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "The global gate and final held-output peak are published in browser, "
        "Linux/JACK, and Windows/WASAPI routes. Automated tests pass and native "
        "gate CPU is measured on one local desktop test host. Android app-side "
        "integration, physical endpoints, listening, sustained device timing, "
        "and browser callback CPU remain open."
    ),
}


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(source)
    matches = [item for item in records(result) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate global input/output checkpoint found")
    if matches:
        if matches[0] != RECORD:
            previous = copy.deepcopy(RECORD)
            verification = previous["verification"]
            assert isinstance(verification, dict)
            verification["performance"] = PREVIOUS_PERFORMANCE
            if matches[0] != previous:
                raise ValueError("existing global input/output checkpoint differs")
            for index, item in enumerate(records(result)):
                if item.get("name") == NAME:
                    records(result)[index] = copy.deepcopy(RECORD)
                    break
    else:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
    if git_text("symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    if git_text("remote", "get-url", "origin") not in {
        "ssh://git@github.com/kokizzu/multifx.git",
        "git@github.com:kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx",
    }:
        raise ValueError("origin is not kokizzu/multifx")
    if git_text("rev-parse", "origin/main") != git_text("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch origin main before applying this checkpoint")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if updated == state:
        print(
            "Global input/output checkpoint already recorded; "
            f"completed={len(records(state))}, queue={len(state['next_research'])}."
        )
        return 0
    if args.action == "plan":
        print(f"published implementation: {IMPLEMENTATION_COMMIT}")
        existing = [item for item in records(state) if item.get("name") == NAME]
        if existing:
            print(
                "will refresh the existing local checkpoint's measured run values; "
                f"completed count stays {len(records(state))}, and queue/cursors are preserved"
            )
        else:
            print(
                f"will prepend one source checkpoint ({len(records(state))} -> "
                f"{len(records(updated))}); current checkpoint, queue, and both cursors are preserved"
            )
    elif args.action == "apply":
        preset_library.preset_v2.v3.v2.write_atomic(
            STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n"
        )
        print(f"Recorded global input gate and final output peak {IMPLEMENTATION_COMMIT}")
    else:
        raise ValueError("global input/output checkpoint is not recorded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
