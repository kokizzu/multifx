#!/usr/bin/env python3
"""Plan/apply the published XR1-inspired Phrase Looper slot checkpoint."""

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
DATE = "2026-12-13"
FEATURE_HEAD = "5258297f66d6fbc42b397df37a8ea02bcdb2e582"
EXPECTED_CURRENT = "HeadRush Prime Up Tune — current v5.2 source audit"
NAME = "XRecer XR1 Loop Files — bounded project Phrase Looper WAV slots"
NEXT_FEATURE = (
    "Implement a separate project-authored saved-loop playback path that can layer "
    "multiple Phrase Looper slots simultaneously. Measure callback CPU, fixed and "
    "temporary memory, latency, allocations, and browser worklet scheduling; preserve "
    "the unknown XR1 file format, channel layout, installed firmware, and four-minute "
    "capacity as explicit limitations."
)

CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": "XRecer XR1; installed firmware and actual Loop File encoding/channel layout unknown.",
    "feature": (
        "Eight project-authored local WAV slots for existing Phrase Looper ID 60; "
        "no additional picker row or active-model-count change."
    ),
    "category": "Loop & performance",
    "picker_index": 60,
    "display_number": 61,
    "documented_controls": (
        "The exact-model XR1 User Manual V1.1.0 Looper page describes up to eight "
        "saved Loop Files and adding a saved file to a LOOP path. The Signal Chain "
        "page says several saved files can be layered. The official FAQ says one "
        "Looper or Simple Looper block per preset and up to four minutes per loop. "
        "The manual/FAQ do not specify Loop File format, channel layout, or stereo "
        "duration. V1.1.0 is a manual revision, not evidence of installed firmware."
    ),
    "project_controls": (
        "TabletFX stores eight project-authored IEEE float32 WAV slots, mono or stereo, "
        "8–192 kHz, 1–192,000 frames, with exact processor-rate/channel matching and "
        "no resampling. Load/save require stopped transport. Native/Windows file I/O "
        "is outside the callback; browser storage uses IndexedDB. Only one file is "
        "loaded into Phrase Looper at a time. This is not XR1 file compatibility, its "
        "four-minute limit, preset linkage, or simultaneous layering."
    ),
    "status": (
        f"Implementation/docs commit {FEATURE_HEAD} is verified on upstream origin/main "
        "at zero ahead/behind. Automated checks pass; simultaneous saved-file layering "
        "and browser scheduling impact remain open."
    ),
    "verification": {
        "native": (
            "make -s test-phrase-looper passes slot and Phrase Looper tests, including "
            "maximum 192,000-frame stereo round-trip, corrupt/oversized WAV rejection, "
            "rate/channel mismatch, stopped-only save/load, undo restoration, and zero "
            "process allocations. The maximum file is 1,536,044 B; native fixed stereo "
            "DSP state remains 3,072,280 B. Latest host-control save/load was 6.051/1.618 ms."
        ),
        "browser": (
            "make -s web-test-phrase-looper passes in HeadlessChrome 151 using the local "
            "prerecorded Guitar-TECHS DI, categorized Phrase Looper ID 60, IndexedDB "
            "round-trip, stopped-only load, maximum-size slot save/load, and audible Play "
            "capture (RMS 0.0498586 in the maximum-capacity local-guitar check). Browser "
            "effect memory remains 3,072,216 B. The message handler copies on the worklet "
            "thread outside process(); its timer falls back to 1 ms and does not establish "
            "glitch-free maximum-size transfer or temporary-memory bounds."
        ),
        "windows": (
            "make -s test-windows-phrase-looper passes 5,000 portable WASAPI processor "
            "callbacks with zero deadline misses and zero allocations; p95 budget share "
            "is 0.076162% active versus 0.063413% Off (+0.012750 percentage points). "
            "make -s windows-cross-build succeeds. The Windows host supports slot load "
            "at startup and save after stop; physical Windows endpoint playback is untested."
        ),
        "performance": (
            "No steady-state Phrase Looper process-path work, DSP storage, callback "
            "allocation, or fixed latency was added by the slot feature. Native fixed "
            "stereo state is 3,072,280 B and browser effect memory is 3,072,216 B. "
            "Eight maximum WAV files require about 12.3 MB on disk. Native save/load "
            "times are host-control I/O, not DSP utilization. The Windows callback "
            "p95 increment was +0.012750 percentage points in the current 5,000-callback "
            "portable test. Browser scheduling and transfer-time peak memory remain unmeasured."
        ),
        "documentation": (
            "brand/XRECER.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, README.md, "
            "IMPLEMENTATION_CHECKLIST.md, and LATENCY_AND_QUALITY.md describe the source "
            "scope, project limits, performance, and remaining work. make -s test-docs "
            "passes 330 source requirements and 353 tracked rows; make -s research-verify "
            "and JSON/diff checks pass after this ledger update."
        ),
    },
    "remaining": [
        "Implement and automate a separate simultaneous saved-file playback/layering path.",
        "Measure and bound browser AudioWorklet scheduling and temporary memory during maximum-size transfers; 1 ms timer readings are insufficient.",
        "XR1-compatible file format, channel layout, preset linkage, four-minute project support, and installed firmware are not established.",
        "Human listening, physical XR1 comparison, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain manual.",
        "No XR1 settings, file compatibility, DSP, latency, firmware behavior, or sound parity is claimed.",
    ],
    "official_sources": [
        {
            "title": "XRecer XR1 User Manual V1.1.0 — Looper page",
            "url": "https://wiki.xrecer.com/docs/looper/index.html",
            "revision": "V1.1.0, November 2026 manual revision; checked 2026-12-13. Describes up to eight Loop Files and adding a file to a LOOP path; exact format/channel layout are not specified.",
        },
        {
            "title": "XRecer XR1 User Manual V1.1.0 — Signal Chain page",
            "url": "https://wiki.xrecer.com/docs/fx-chain/index.html",
            "revision": "V1.1.0, November 2026 manual revision; checked 2026-12-13. Says several saved Loop Files can be layered on the LOOP path.",
        },
        {
            "title": "XRecer XR1 official FAQ",
            "url": "https://www.xrecer.com/pages/faq",
            "revision": "Checked 2026-12-13. States one Looper or Simple Looper block per preset, up to four minutes per loop, and up to eight files; does not specify format or channel configuration.",
        },
    ],
    "source_urls": [
        "https://wiki.xrecer.com/docs/looper/index.html",
        "https://wiki.xrecer.com/docs/fx-chain/index.html",
        "https://www.xrecer.com/pages/faq",
    ],
    "official_source": {
        "urls": [
            "https://wiki.xrecer.com/docs/looper/index.html",
            "https://wiki.xrecer.com/docs/fx-chain/index.html",
            "https://www.xrecer.com/pages/faq",
        ]
    },
    "qualification": (
        "Project-authored WAV persistence for existing Phrase Looper ID 60. Do not "
        "transfer project format, channel/rate limits, four-second cap, memory, callback "
        "measurements, or behavior to XR1. Manual revision is not installed-firmware "
        "evidence. The XR1 LOOP path can layer saved files according to the current "
        "manual; TabletFX simultaneous playback is unfinished. No new active model or "
        "picker row was added."
    ),
}


def replace_record(records: list, value: dict) -> None:
    for index, item in enumerate(records):
        if isinstance(item, dict) and item.get("name") == value["name"]:
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def updated_state(state: dict, head: str = FEATURE_HEAD) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == NAME:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")
    if len(state["next_research"]) != 19:
        raise ValueError("next_research changed from the expected 19 independent queued items")
    cursor = state.get("continuation_cursor")
    if not isinstance(cursor, dict) or cursor.get("next_device") != "XRecer XR1":
        raise ValueError("the independent continuation cursor is not at XRecer XR1")
    if not isinstance(state.get("capability_audit_cursor"), dict):
        raise ValueError("capability_audit_cursor must remain an object")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    if not any(
        isinstance(item, dict) and item.get("name") == previous.get("name")
        for item in result["completed_checkpoints"]
    ):
        result["completed_checkpoints"].append(previous)
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Implementation/docs commit {head} is verified on upstream origin/main at zero "
        "ahead/behind. Automated checks pass; simultaneous saved-file layering and browser "
        "maximum-transfer scheduling remain open."
    )
    replace_record(result["completed_checkpoints"], checkpoint)
    replace_record(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = head
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    result["continuation_cursor"]["next_device"] = "XRecer XR1"
    result["continuation_cursor"]["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"]["qualification"] = (
        "The published project WAV slot implementation is single-loop at a time; XR1 "
        "V1.1 documentation says several saved Loop Files can be layered on its LOOP "
        "path. Project simultaneous playback and browser transfer bounds remain the next "
        "work. Preserve the independent expression-volume, footswitch-display, capability, "
        "general-research, and manual-check queues."
    )
    return result


def published_head() -> str:
    branch = subprocess.run(
        ["git", "branch", "--show-current"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    upstream = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    if branch != "main" or head != upstream:
        raise ValueError("apply requires published main to equal freshly fetched origin/main")
    return head


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    head = published_head() if mode == "apply" else FEATURE_HEAD
    result = updated_state(state, head)
    print(f"Checkpoint: {NAME}")
    print(f"Published implementation/docs commit: {FEATURE_HEAD}")
    print(f"Ledger base: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active-goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print(f"Queued research items preserved: {len(result['next_research'])}")
    if state.get("current_checkpoint", {}).get("name") == NAME:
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
    print("Updated checkpoint history and flagship continuation cursor; all independent queues were preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
