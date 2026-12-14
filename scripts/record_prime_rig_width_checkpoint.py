#!/usr/bin/env python3
"""Record the published HeadRush Prime Rig Width implementation."""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
EXPECTED_CURRENT = "Fractal FM9-family Chromatic Pitch Balance — Pitch ID 112"
EXPECTED_NEXT_FEATURE = (
    "Continue the existing source-backed flagship queue after Fractal Chromatic Pitch Balance. "
    "Preserve picker membership, verify exact-model sources, and record native/browser/WASM "
    "local-guitar playback/Windows checks, DSP percentage, memory, latency, and allocations. "
    "Keep the independent 19-item research queue and all other cursors unchanged."
)
NEXT_FEATURE = (
    "Continue the existing source-backed flagship queue after HeadRush Prime Rig Width. "
    "Select an eligible exact-model feature with usable manufacturer evidence; preserve picker "
    "membership and record native/browser/WASM local-guitar playback, Windows checks, DSP "
    "percentage, memory, latency, and allocations. Keep the independent 19-item research queue "
    "and all other cursors unchanged."
)
CHECKPOINT = {
    "name": "HeadRush Prime Rig Width — project-authored global output control",
    "date": "2026-12-14",
    "device": "HeadRush Prime; exact v5.2 behavior and installed firmware are unknown.",
    "feature": (
        "Add a project-authored global output-width setting across browser/WASM and the Windows "
        "WASAPI selected-effect host; keep it outside the effect picker and do not change inventory."
    ),
    "category": "Global output",
    "documented_controls": (
        "The inspectable exact-model Prime User Guide v4.1.0, §4.3.3 / printed p. 20, says Rig "
        "Width affects stereo signals only: 0% produces mono, 100% uses the full stereo field, "
        "and mono input is unaffected. The guide does not state complete numeric bounds or an "
        "intermediate response curve. Its §4.4.2 Out (Guitar/Vocal) description / printed p. 27 "
        "places Rig Width among output settings but does not establish headphone or alternate-output "
        "coverage. The current Downloads page lists a v5.2 guide and firmware; the guide could not be "
        "text-inspected here and readable v5.2.0 release notes do not revisit Rig Width. This does "
        "not establish unchanged v5.2 behavior. DSP cost, latency, and installed firmware are unknown."
    ),
    "project_controls": (
        "A session-level project-authored linear mid/side side-signal scale, 0–100%, defaults to "
        "100% exact no-op; 0% averages stereo to mono; mono and unsupported channel layouts pass "
        "unchanged. Browser slider/reset and Windows startup-only --prime-rig-width 0..100 are "
        "implemented. The width processor holds 4 B, adds no audio buffer, process allocation, or "
        "fixed sample latency. No picker row or active inventory count changes. Numeric behavior "
        "and interpolation are project choices, not Prime settings or parity."
    ),
    "verification": {
        "native": (
            "make -s test-prime-rig-width passes exact 100% stereo passthrough, 50% linear side "
            "scaling, 0% mono, mono passthrough, invalid-control preservation, unsupported-channel "
            "passthrough, and zero processing allocations."
        ),
        "browser_wasm": (
            "make -s web-test-prime-rig-width passes HeadlessChrome 151 at 48 kHz using existing "
            "local prerecorded Guitar-TECHS DI. It checks browser Play/capture at 0%, exact 100/50/0 "
            "synthetic WASM stereo math, 4 B width state, and reset acknowledged by the audio "
            "worklet. The guitar fixture is dual-mono, so actual stereo-width change on recorded "
            "guitar playback is not demonstrated."
        ),
        "windows": (
            "make -s test-windows-prime-rig-width passes the portable WASAPI option parser and "
            "processor route, including 0% mono, 50% stereo, valid/invalid bounds, and no process "
            "allocations. Physical Windows endpoint playback is not tested."
        ),
        "mingw": (
            "make -s windows-cross-build passes; the incremental MinGW build compiled/linked the "
            "prime width benchmark, WASAPI processor/parser, Windows live host, and processor tests "
            "in 9 changed build steps. This is cross-compilation, not executing on Windows."
        ),
        "performance": (
            "make -s bench-prime-rig-width on AMD Ryzen 9 5950X GCC Release, 48 kHz stereo/128 "
            "frames (2.666667 ms callback budget), 64 independent callback buffers per timed batch, "
            "three rounds of 10,000 measured batches/profile. Median-of-rounds p95 batch-mean "
            "process times: 0.00187 us at 100% (0.00007% budget), 0.05531 us at 50% (0.00207%), "
            "and 0.03062 us at 0% (0.00115%). State is 4 B, no added allocation or fixed latency. "
            "Batched throughput figures are not individual-callback worst-case or device guarantees."
        ),
        "documentation": (
            "brand/HEADRUSH.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, "
            "LATENCY_AND_QUALITY.md, and IMPLEMENTATION_CHECKLIST.md record source qualifications, "
            "project controls, tests, CPU/memory/latency, and the dual-mono fixture limitation. "
            "make -s test-docs verifies 328 source requirements / 353 tracked rows; "
            "make -s research-verify verifies 248 completed / 19 queued before the ledger update; "
            "jq empty and git diff --check pass."
        ),
    },
    "remaining": [
        "Use stereo guitar material for browser playback and verify the audible 50% width change; the available local guitar fixture is dual-mono.",
        "Verify current Prime v5.2 Rig Width behavior and the compared device's installed firmware.",
        "Confirm Prime output-bus and headphone routing, listen on hardware, and test physical Windows endpoint playback.",
        "Measure sustained Android/Linux/Windows target-device timing; desktop processor-call measurements are not device guarantees.",
    ],
    "official_sources": [
        {
            "title": "HeadRush Prime User Guide v4.1.0",
            "url": "https://cdn.inmusicbrands.com/Software/SGEE/HeadRush%20Prime%20-%20User%20Guide%20-%20v4.1.0.pdf#page=19",
            "revision": "§4.3.3, printed p. 20; says 0% produces mono, 100% uses the full stereo field, and mono input is unaffected. §4.4.2 Out (Guitar/Vocal), printed p. 27, places Rig Width among output settings. Complete numeric bounds, intermediate response, headphone/alternate-output routing, DSP, and latency are not specified.",
        },
        {
            "title": "HeadRush Downloads",
            "url": "https://www.headrushfx.com/downloads",
            "revision": "Checked 2026-12-14; lists Prime v5.2 guide and firmware. Listing does not establish the compared unit's installed firmware.",
        },
        {
            "title": "HeadRush Prime Firmware Update Instructions v5.2.0",
            "url": "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf",
            "revision": "October 2026; the readable notes do not revisit Rig Width, so unchanged v5.2 behavior is not established.",
        },
    ],
    "source_urls": [
        "https://cdn.inmusicbrands.com/Software/SGEE/HeadRush%20Prime%20-%20User%20Guide%20-%20v4.1.0.pdf#page=19",
        "https://www.headrushfx.com/downloads",
        "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf",
    ],
    "qualification": (
        "Rig Width semantics are taken from the exact-model v4.1.0 guide only. The linear mid/side "
        "implementation and 100% default are project-authored; do not infer v5.2 retention, Prime "
        "headphone/output routing, DSP, latency, or sound parity. Preserve dual-mono browser-fixture, "
        "firmware, and hardware-check limitations."
    ),
}


def git_value(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if isinstance(record, dict) and record.get("name") == value["name"]:
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def updated_state(state: dict, implementation_commit: str) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == CHECKPOINT["name"]:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if not re.fullmatch(r"[0-9a-f]{40}", implementation_commit):
        raise ValueError("implementation commit must be a full 40-character SHA")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    cursor = state.get("continuation_cursor")
    if not isinstance(cursor, dict) or cursor.get("next_feature") != EXPECTED_NEXT_FEATURE:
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
        f"Implementation/docs commit {implementation_commit} is published and verified on "
        "origin/main at zero ahead/behind. Native, local-DI browser/WASM, portable Windows, "
        "MinGW, docs, and performance checks pass; the dual-mono fixture, exact v5.2 behavior, "
        "firmware, physical routing/listening, and sustained device timing remain open."
    )
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint_commit"] = implementation_commit
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "status")
    }
    result["latest_audit"] = checkpoint
    result["continuation_cursor"]["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"]["qualification"] = (
        f"Prime Rig Width implementation/docs commit {implementation_commit} is published and "
        "verified on origin/main. Continue with an exact-model, source-supported flagship gap; "
        "preserve current firmware/source qualifications and manual device checks. Keep the "
        "independent 19-item research queue, expression-volume, footswitch-display, capability-"
        "audit, XR1, and other cursors unchanged."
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
        raise ValueError("current_checkpoint/latest_audit do not identify Prime Rig Width")
    for list_name in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(
            isinstance(item, dict) and item.get("name") == CHECKPOINT["name"]
            and item.get("date") == CHECKPOINT["date"]
            for item in state.get(list_name, [])
        ):
            raise ValueError(f"{list_name} is missing Prime Rig Width")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("the flagship continuation cursor was not updated")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "verify":
        verify_state(state)
        print(f"Verified Prime Rig Width checkpoint in {STATE_PATH}")
        return 0

    implementation_commit = git_value("rev-parse", "HEAD")
    if mode == "apply" and implementation_commit != git_value("rev-parse", "origin/main"):
        raise ValueError("HEAD must equal origin/main after publishing the implementation checkpoint")
    planned = updated_state(state, implementation_commit)
    print(f"Checkpoint: {CHECKPOINT['name']}")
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
    print("Updated checkpoint histories and flagship cursor; all other queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
