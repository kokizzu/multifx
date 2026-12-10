#!/usr/bin/env python3
"""Record the verified XR1 Phrase Looper Playback Level checkpoint."""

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
EXPECTED_CURRENT = "HeadRush Prime Drum Machine Next Pattern modes — project-authored gestures"
TARGET_DEVICE = "XRecer XR1"
TARGET_FEATURE = "Phrase Looper Playback Level — project-authored control"

CHECKPOINT = {
    "name": "XRecer XR1 Phrase Looper Playback Level — project-authored mapping",
    "date": "2026-12-10",
    "device": "XRecer XR1; installed firmware and Simple Looper applicability unknown.",
    "feature": "Project-authored Playback Level on the existing Phrase Looper at Loop & performance picker ID 60; no new row or model-count change.",
    "category": "Loop & performance",
    "picker_index": 60,
    "display_number": 61,
    "documented_controls": "The exact XR1 User Manual V1.1.0 Looper page lists Playback Level from −50 dB to 0 dB. It does not publish a default, explain overdub-monitoring behavior, or establish that the controls apply to Simple Looper. V1.1.0 is a manual revision, not installed-firmware evidence.",
    "project_controls": "A project-authored −50…0 dB slider defaults to 0 dB for unity continuity. It scales only the loop return during playback and overdub monitoring; live input remains unity, and the stored overdub sum is independent. These are project choices and do not claim XR1 behavior, default, DSP, or sound parity.",
    "status": "Implemented and automated-verified at existing Phrase Looper ID 60. Focused native and HeadlessChrome local prerecorded-guitar tests, the Windows MinGW shared-core build, WASAPI host processor test, and callback benchmark pass. Human/device checks remain open.",
    "verification": {
        "native": "make -s test-phrase-looper passes −50…0 dB clamping, non-finite fallback, exact loop-return scaling, dry/live-input preservation, overdub-monitoring separation, stored-overdub independence, and zero process allocations. Native fixed stereo state is 3,072,224 B (3,072,000 B sample storage), +8 B; no new sample buffer or fixed latency.",
        "browser": "make -s web-test-phrase-looper passes HeadlessChrome 151 using the existing local prerecorded Guitar-TECHS DI and categorized picker ID 60. Latest unity RMS was 0.0674190; the −20 dB capture was 0.0062768 (ratio 0.09310, within the capture-window-tolerant 0.1× check). Active WASM effect memory is 3,072,160 B, +8 B. This verifies control routing and attenuation, not audio quality or XR1 parity.",
        "windows": "make -s windows-cross-build passed 102 MinGW targets, including the shared core and Phrase Looper benchmark. make -s test-windows-host passed the WASAPI live-host processor regression 1/1. These are shared-core build and host checks, not physical Windows playback or XR1 hardware validation.",
        "performance": "AMD Ryzen 9 5950X Release, 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 256 warm-up and 30,000 measured process() calls/profile. Run 1 p50/p95/p99/p99.9/max budget shares were 0.053625/0.078000/0.094125/0.558000/57.907537% at 0 dB and 0.056287/0.087000/0.103875/0.552412/169.726200% at −50 dB; the minimum-level profile had 1/30,000 deadline misses. Run 2 measured 0.034125/0.054788/0.059250/0.332250/4.351650% at 0 dB and 0.033750/0.054000/0.059625/0.255000/8.995762% at −50 dB. Run 3 measured 0.033000/0.053250/0.080250/0.301125/7.491188% at 0 dB and 0.033000/0.057375/0.072000/0.217500/1.888575% at −50 dB; runs 2 and 3 had 0/30,000 misses at both levels. p95 differences changed sign, so a stable marginal CPU cost is not established. No process allocation, added fixed latency, or buffer; detailed results are in LATENCY_AND_QUALITY.md.",
        "documentation": "The XR1 comparison, EFFECTS_MATRIX.md, IMPLEMENTATION_CHECKLIST.md, and LATENCY_AND_QUALITY.md record the manual range, project mapping, default/overdub qualifications, memory, callback measurements, and manual-only limitations. Full docs and research-state validation is completed before publication.",
    },
    "remaining": [
        "Human listening and comparison with a physical XR1; installed firmware and Simple Looper control applicability remain unknown.",
        "Sustained Android/Linux/Windows target-device timing and physical Windows playback remain manual.",
        "XR1 DSP, settings, default, overdub-monitoring behavior, latency, and sound parity are not claimed.",
    ],
    "official_sources": [
        {
            "title": "XRecer XR1 User Manual V1.1.0 — Looper page",
            "url": "https://wiki.xrecer.com/docs/looper/index.html",
            "revision": "V1.1.0, November 2026 manual revision, checked 2026-12-10. Playback Level is −50…0 dB. No default, overdub-monitoring semantics, or Simple Looper applicability is established.",
        },
        {
            "title": "XRecer XR1 official FAQ",
            "url": "https://www.xrecer.com/pages/faq",
            "revision": "Checked 2026-12-10. The FAQ describes up to four minutes per loop, eight Loop Files, and one Looper or Simple Looper per preset; device firmware applicability is not stated.",
        },
    ],
}

NEXT_CURSOR = {
    "task": "Flagship effects implementation and capability audit",
    "next_device": "Fractal FM9 family",
    "next_feature": "Implement project-authored Low Cut Slope and High Cut Slope controls on the existing Multi-Delay at Delay ID 72, using the November 2026 Blocks Guide's 6–36 dB/octave control range. Default both slopes to 6 dB/octave to preserve current one-pole behavior; benchmark matched slope settings and verify native, prerecorded-guitar browser/WASM, Windows shared-core, memory, latency, and allocation behavior.",
    "qualification": "The guide says Multi-Delay EQ affects delay sound but not dry sound and names 6–36 dB/octave slopes without defaults. Exact FM9 Mark II Turbo applicability conflicts with download-page scope; installed firmware is unknown. Project defaults, filter implementation, and sound are not Fractal parity. Preserve expression-volume, footswitch-display, and independent general-research queues, plus XR1 manual/device checks.",
}

NEXT_RESEARCH = {
    "device": "Fractal Audio FM9 family; exact Mark II Turbo applicability and installed firmware unknown.",
    "feature": "Project-authored Low Cut Slope and High Cut Slope controls on existing Multi-Delay Delay ID 72.",
    "source": "The November 2026 Fractal Audio Blocks Guide, printed p. 65 / PDF p. 66, says Multi-Delay EQ affects the delay sound but not dry sound and lists Low/High Cut Slope from 6 to 36 dB/octave. Defaults are unpublished. The Guide names FM9, but the current FM9 Downloads page describes scope as FM9 Original/Turbo and does not name Mark II Turbo; exact applicability remains unresolved.",
    "source_urls": [
        "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=66",
        "https://www.fractalaudio.com/fm9-downloads/",
        "https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit",
    ],
    "status": "Exact-source role audit complete; implementation pending. The existing Multi-Delay has one-pole low/high cut filters but no slope controls.",
    "qualification": "Use project-authored 6 dB/octave defaults to preserve current response; do not call them Fractal defaults. Steeper filters add filter state/work on the wet delay path but need not add dry-path latency or delay storage. Measure callback CPU, deadline misses, native/WASM memory, latency, and allocations. Keep exact Mark II Turbo applicability, installed firmware, and Fractal DSP/sound parity unknown.",
}


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (isinstance(record, dict) and record.get("name") == value.get("name")
                and record.get("date") == value.get("date")):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def updated_state(state: dict, head: str) -> dict:
    current = state.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    queue = state.get("next_research")
    if not isinstance(queue, list):
        raise ValueError("next_research must remain a list")
    matches = [item for item in queue if isinstance(item, dict)
               and item.get("device") == TARGET_DEVICE
               and item.get("feature") == TARGET_FEATURE]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one pending XR1 Playback Level item, found {len(matches)}")
    if not isinstance(state.get("completed_checkpoints"), list):
        raise ValueError("completed_checkpoints must remain a list")
    if not isinstance(state.get("active_goal_checkpoints"), list):
        raise ValueError("active_goal_checkpoints must remain a list")
    if any(isinstance(item, dict) and item.get("feature") == NEXT_RESEARCH["feature"]
           for item in queue):
        raise ValueError("the next Fractal slope candidate is already queued")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    completed_current = copy.deepcopy(matches[0])
    completed_current.update(copy.deepcopy(CHECKPOINT))
    insert_or_replace(result["completed_checkpoints"], completed_current)
    insert_or_replace(result["active_goal_checkpoints"], completed_current)
    result["next_research"] = [
        item for item in result["next_research"]
        if not (isinstance(item, dict) and item.get("device") == TARGET_DEVICE
                and item.get("feature") == TARGET_FEATURE)
    ]
    result["next_research"].append(copy.deepcopy(NEXT_RESEARCH))
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint_commit"] = head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: CHECKPOINT[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(CHECKPOINT)
    result["continuation_cursor"] = copy.deepcopy(NEXT_CURSOR)
    result["capability_audit_cursor"] = copy.deepcopy(NEXT_CURSOR)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT['name']} (Phrase Looper ID 60)")
    print(f"Previous verified HEAD: {head}")
    print(f"Next candidate: {NEXT_CURSOR['next_device']} / Multi-Delay cut slopes")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Queued research items: {len(result['next_research'])}")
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
    print("Updated checkpoint history, current/previous state, next-research queue, and both cursors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
