#!/usr/bin/env python3
"""Record the published Tone Master Pro Grunt Boost implementation."""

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
EXPECTED_CURRENT = "Fender Tone Master Pro Tap Tempo source coverage — shared project BPM controller"
EXPECTED_CONTINUATION = "Select the next independent, source-supported flagship control from the current implementation checklist and comparison. Keep the Line 6 Stadium 3 OSC Synth controls blocked until an exact parameter source is available; preserve XR1, Fractal, expression-volume, footswitch-display, capability-audit, and general-research queues."
EXPECTED_IMPLEMENTATION_COMMIT = "d3034821dbb5d0ba15d69258f31df1b47d165ba8"
NEXT_FEATURE = (
    "Fractal FM9 Mark II Turbo comparison candidate: audit the documented All-Pass filter "
    "Order/stage count on existing Stereo Filter ID 96, confirm exact model and installed-firmware "
    "applicability, then implement the source-supported project control with native, browser/WASM, "
    "and Windows coverage if the current sources support it. Preserve the remaining Fractal "
    "source-scope and device/firmware qualifications."
)
CHECKPOINT = {
    "name": "Fender Tone Master Pro Grunt Boost — project-authored processor",
    "date": "2026-12-14",
    "device": "Fender Tone Master Pro comparison candidate; installed hardware firmware is unknown.",
    "feature": (
        "Add disabled-by-default Grunt Boost at Drive & fuzz ID 160 / display 161 across the "
        "shared native, browser/WASM, and Windows host paths; preserve active instrument inventory."
    ),
    "category": "Drive & fuzz",
    "picker_index": 160,
    "display_number": 161,
    "documented_controls": (
        "Fender's current update article describes Grunt as a single-knob high-gain boost that "
        "tightens low end and reaches +20 dB. The official firmware history lists introduction "
        "in v1.8.45 (2026-06-03) and current listed v1.8.87 (2026-11-23). Checked 2026-12-14; "
        "Fender does not specify the exact control name, numeric curve/default, filter cutoff, "
        "DSP, or latency. Installed firmware is unknown."
    ),
    "project_controls": (
        "Project-authored 0–20 dB gain with neutral 0 dB default, disabled in the chain by "
        "default, and a project-selected one-pole high-pass that is bypassed at 0 dB and rises "
        "linearly to 120 Hz at +20 dB. Gain and filter coefficient ramp over 10 ms. Native state "
        "is 64 B; active WASM state is 56 B; fixed latency is zero frames; process is allocation- "
        "and lock-free. These numeric choices, filter, and DSP do not claim Fender settings or "
        "sound parity."
    ),
    "verification": {
        "native_windows_processor": (
            "make -s test-grunt-boost passes the focused native regression and the portable "
            "WASAPI parser/route regression on Linux. It covers the stable effect ID, 0 dB "
            "default, inclusive 0..20 dB bounds, invalid/wrong-effect rejection, audible output, "
            "and zero callback allocations."
        ),
        "browser": (
            "make -s web-test-grunt-boost passes descriptor validation, the WASM build, and "
            "HeadlessChrome 151 local prerecorded Guitar-TECHS stereo-DI Play/capture at 48 kHz "
            "over 48,000 frames. ID 160 is disabled at 0 dB by default; neutral maximum sample "
            "difference is 5.56e-15; at +12 dB dry/boosted/difference RMS is "
            "0.0444025/0.1558318/0.1182979. Active state is 56 B and fixed latency is zero. "
            "This is project routing/curve coverage, not listening quality or Fender parity."
        ),
        "windows_cross_build": (
            "make -s windows-cross-build passes all 116 configured MinGW targets, including "
            "the Windows live host and processor test executable. The portable WASAPI test "
            "runs on Linux; Wine is unavailable, so the cross-compiled test executable and a "
            "physical Windows endpoint were not run."
        ),
        "performance": (
            "Five alternating C++/Goose runs on AMD Ryzen 9 5950X, 48 kHz stereo/128-frame "
            "callbacks, 512 warm-up and 20,000 measured callbacks per run, passed 2e-6 sample "
            "parity and reported 0/100,000 deadline misses for each gain/backend profile. C++ "
            "p95 uses 0.0154% of the 2.666667 ms budget at 0 dB and 0.0214% at +20 dB; Goose "
            "uses 0.0146% and 0.0323%. C++ is 290 ns faster at +20 dB p95 and remains the "
            "production implementation. Goose remains benchmark-only. Maxima are scheduler- "
            "sensitive and these isolated desktop call times are not device or whole-chain DSP."
        ),
        "documentation": (
            "brand/FENDER.md, EFFECTS_MATRIX.md, FLAGSHIP_EFFECT_COMPARISON.md, README.md, "
            "LATENCY_AND_QUALITY.md, and IMPLEMENTATION_CHECKLIST.md record source scope, "
            "controls, memory, latency, measurements, and limitations. make -s test-docs, "
            "make -s inspect-effect-picker, and git diff --check pass; the picker reports 161 "
            "categorized rows and Grunt Boost in Drive & fuzz."
        ),
        "broad_suite": (
            "The full make -s test run reached 183/186. Three unrelated timing-sensitive tests "
            "missed deadlines under host load: Poly Sustain 7/20,000, maximum-length convolution "
            "89/20,000, and Optical Compressor 2/16,000. Focused Grunt, Windows processor, and "
            "browser/WASM checks pass."
        ),
    },
    "remaining": [
        "Human listening and exact Tone Master Pro comparison remain manual.",
        "Installed firmware applicability, Android integration/device playback, physical Windows endpoint playback, and sustained Android/Linux/Windows timing remain unverified.",
        "Fender does not publish the Grunt gain curve, filter, DSP, or latency in the checked sources; no vendor settings or sound parity is claimed.",
    ],
    "official_sources": [
        {
            "title": "Tone Master Pro firmware update article",
            "url": "https://www.fender.com/articles/instruments/the-latest-tone-master-pro-update-is-here",
            "revision": "Checked 2026-12-14; describes the single-knob Grunt Boost, low-end tightening, and up to +20 dB.",
        },
        {
            "title": "Fender Tone Master Pro firmware and Pro Control app updates",
            "url": "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates",
            "revision": "Checked 2026-12-14; Grunt Boost introduction listed in v1.8.45 dated 2026-06-03; current listed v1.8.87 is dated 2026-11-23. Installed firmware is unknown.",
        },
    ],
    "source_urls": [
        "https://www.fender.com/articles/instruments/the-latest-tone-master-pro-update-is-here",
        "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates",
    ],
    "qualification": (
        "Grunt Boost's commercial description motivates this independent project-authored "
        "processor, but does not establish its circuit, filter, gain law, default, DSP, latency, "
        "or sound. Preserve the exact-model firmware and platform/device limitations above."
    ),
}


def git_value(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (isinstance(record, dict) and record.get("name") == value["name"]
                and record.get("date") == value["date"]):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def updated_state(state: dict, implementation_commit: str) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == CHECKPOINT["name"]:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if implementation_commit != EXPECTED_IMPLEMENTATION_COMMIT:
        raise ValueError("HEAD is not the reviewed Grunt Boost implementation commit")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    continuation = state.get("continuation_cursor")
    if (not isinstance(continuation, dict) or
            continuation.get("next_feature") != EXPECTED_CONTINUATION):
        raise ValueError("the flagship continuation cursor changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    if not any(
        isinstance(item, dict) and item.get("name") == previous.get("name")
        and item.get("date") == previous.get("date")
        for item in result["completed_checkpoints"]
    ):
        result["completed_checkpoints"].append(copy.deepcopy(previous))
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["implementation_commit"] = implementation_commit
    checkpoint["status"] = (
        f"Implementation and documentation commit {implementation_commit} is published and "
        "verified on origin/main at zero ahead/behind. Focused native, portable Windows "
        "processor, browser/WASM, and MinGW checks pass; broad-suite timing misses and the "
        "listed manual/platform/source unknowns remain."
    )
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint_commit"] = implementation_commit
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = checkpoint
    result["continuation_cursor"]["next_device"] = "Fractal FM9 Mark II Turbo — All-Pass Order control"
    result["continuation_cursor"]["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"]["qualification"] = (
        f"Grunt Boost implementation {implementation_commit} is published and verified on "
        "origin/main. Continue with the source-supported All-Pass stage-count control on "
        "existing Stereo Filter ID 96 after rechecking the exact Fractal Blocks Guide and "
        "current applicability. Keep the independent expression-volume, footswitch-display, "
        "capability-audit, XR1, Fractal source-scope, and 19-item general-research queues."
    )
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
    current = state.get("current_checkpoint", {})
    latest = state.get("latest_audit", {})
    if current.get("name") != CHECKPOINT["name"] or latest.get("name") != CHECKPOINT["name"]:
        raise ValueError("current_checkpoint/latest_audit do not identify Grunt Boost")
    for list_name in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(
            isinstance(item, dict) and item.get("name") == CHECKPOINT["name"]
            and item.get("date") == CHECKPOINT["date"]
            for item in state.get(list_name, [])
        ):
            raise ValueError(f"{list_name} is missing Grunt Boost")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    cursor = state.get("continuation_cursor", {})
    if (cursor.get("next_device") != "Fractal FM9 Mark II Turbo — All-Pass Order control" or
            cursor.get("next_feature") != NEXT_FEATURE):
        raise ValueError("continuation cursor does not identify the next All-Pass audit")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "verify":
        verify_state(state)
        print(f"Verified Grunt Boost checkpoint in {STATE_PATH}")
        return 0

    implementation_commit = git_value("rev-parse", "HEAD")
    if mode == "apply" and implementation_commit != git_value("rev-parse", "origin/main"):
        raise ValueError("HEAD must equal freshly fetched origin/main before applying the published checkpoint")
    planned = updated_state(state, implementation_commit)
    print(f"Checkpoint: {CHECKPOINT['name']} (picker ID 160 / display 161)")
    print(f"Implementation commit: {implementation_commit}")
    print(f"Completed checkpoints after apply: {len(planned['completed_checkpoints'])}")
    print(f"Active-goal checkpoints after apply: {len(planned['active_goal_checkpoints'])}")
    print(f"Independent research items preserved: {len(planned['next_research'])}")
    if state.get("current_checkpoint", {}).get("name") == CHECKPOINT["name"]:
        verify_state(state)
        print("Already current; research-state.json unchanged")
        return 0
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0
    write_state(planned)
    verify_state(json.loads(STATE_PATH.read_text(encoding="utf-8")))
    print("Updated checkpoint histories and flagship continuation cursor; other queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
