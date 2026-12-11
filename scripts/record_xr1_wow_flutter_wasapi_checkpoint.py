#!/usr/bin/env python3
"""Record the published XR1 Wow Flutter Windows-host checkpoint."""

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
FEATURE_COMMIT = "604fbe4cb405ce24eb8dacbcb5a4f80f6ca2f4aa"
EXPECTED_CURRENT = "Windows WASAPI live-host route for project Barber Pole Phaser ID 145"
NAME = "Windows WASAPI live-host route for project Wow Flutter ID 150"
DATE = "2026-12-11"
SOURCE_URL = "https://wiki.xrecer.com/docs/effect-list/index.html"


CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": "XRecer XR1 comparison candidate; installed firmware unknown.",
    "feature": (
        "Windows WASAPI selection and project-authored startup controls for the "
        "existing Modulation picker effect at ID 150 / display 151; no new "
        "picker row or active-model-count change."
    ),
    "picker_index": 150,
    "display_number": 151,
    "category": "Modulation",
    "documented_controls": (
        "The exact-model XRecer XR1 User Manual V1.1.0 Effect List page, checked "
        "2026-12-05, lists Wow Flutter under Modulation. It does not publish "
        "Wow/Flutter controls, bounds, defaults, topology, DSP use, or latency. "
        "Installed firmware is unknown."
    ),
    "project_controls": (
        "Select --effect xr1-wow-flutter. The existing project-authored "
        "defaults are Wow 0.31 Hz / 0.25 ms, Flutter 6.2 Hz / 0.10 ms, Mix "
        "25%, and smoothing 10 ms. WASAPI startup options expose bounded "
        "project controls: Wow rate 0.1–2 Hz, Wow depth 0–1 ms, Flutter rate "
        "2–12 Hz, Flutter depth 0–0.5 ms, Mix 0–1, and smoothing 0–1000 ms. "
        "The existing effect uses a dry path with zero fixed added frames and "
        "a wet tap centered at 2 ms with up to ±1.5 ms variation. These are "
        "project settings, not XR1 settings or sound parity."
    ),
    "status": (
        f"Feature commit {FEATURE_COMMIT} is verified on origin/main at zero "
        "ahead/behind. Focused WASAPI parser/callback tests, local guitar-DI "
        "equivalence, MinGW cross-build, full native suite, documentation, and "
        "research verification pass. Physical Windows endpoint playback and "
        "human listening remain manual."
    ),
    "verification": {
        "native": (
            "make -s test passes 168/168 CTests, 13 audio-fixture safety "
            "checks, six effect-descriptor checks, the Chrome startup "
            "regression, and documentation validation. This route reuses the "
            "existing Wow Flutter DSP and does not alter its native/browser "
            "algorithm."
        ),
        "windows": (
            "make -s test-windows-host passes bounded/default option parsing, "
            "wrong-effect rejection, pre-startup-only configuration, "
            "shared-DSP callback output, and 48,000 frames of existing local "
            "Guitar-TECHS DI with zero callback allocations. make -s "
            "windows-cross-build builds the MinGW Windows host and test "
            "executable. Physical WASAPI endpoint playback is untested."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo / 128 frames, "
            "2.6667 ms callback budget, 512 warm-up and 20,000 measured calls. "
            "The active route p50/p95/p99/p99.9/max is "
            "0.0660/0.0829/0.1144/0.3060/1.1089% of budget. A paired "
            "peak-limiter-only baseline has 0.0244% p95; the paired p95 "
            "increment is 0.0585%. There are 0/20,000 deadline misses and "
            "zero callback allocations. The Linux host processor object is "
            "5,840 B; native effect state is 1,736 B and active WASM effect "
            "memory is 1,704 B. Guitar-TECHS DI output-vs-dry RMS is 0.00986201 "
            "and shared-DSP error RMS is 0.00000000. These are processor-call "
            "measurements, not WASAPI endpoint timing or vendor DSP use."
        ),
        "documentation": (
            "brand/XRECER.md, FLAGSHIP_EFFECT_COMPARISON.md, "
            "IMPLEMENTATION_CHECKLIST.md, LATENCY_AND_QUALITY.md, and "
            "research-state.json record the route and limits. make -s test-docs "
            "verifies 330 source requirements / 352 tracked rows; make -s "
            "research-verify, jq empty research-state.json, and git diff "
            "--check pass after applying this ledger update."
        ),
    },
    "remaining": [
        "Physical Windows endpoint playback and human listening remain manual.",
        "The XR1 manual does not publish control values, topology, latency, or DSP; installed firmware and vendor parity remain unknown.",
        "Sustained Android/Linux/Windows target-device timing remains manual.",
    ],
    "official_sources": [
        {
            "title": "XRecer XR1 User Manual V1.1.0 — Effect List",
            "url": SOURCE_URL,
            "revision": (
                "Exact-model XR1 manual effect list; checked 2026-12-05. Lists "
                "Wow Flutter under Modulation, but publishes no parameter, "
                "DSP, topology, or latency details."
            ),
        }
    ],
    "official_source": {"urls": [SOURCE_URL]},
    "source_urls": [SOURCE_URL],
    "qualification": (
        "This exposes the existing project-authored Wow Flutter effect in the "
        "Windows live host. It adds no effect or picker row and does not "
        "establish XRecer settings, topology, DSP use, latency, or sound "
        "parity. Benchmark values are host processor-call measurements, not "
        "vendor or device guarantees."
    ),
}


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def assert_published_feature() -> str:
    if git_text("branch", "--show-current") != "main":
        raise ValueError("research checkpoint must be applied on the primary main branch")
    head = git_text("rev-parse", "HEAD")
    upstream = git_text("rev-parse", "origin/main")
    if head != upstream:
        raise ValueError("HEAD must equal freshly fetched origin/main before apply")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", FEATURE_COMMIT, "origin/main"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return head


def prepend_or_replace(records: list, value: dict) -> None:
    records[:] = [
        record
        for record in records
        if not (
            isinstance(record, dict)
            and record.get("name") == value["name"]
            and record.get("date") == value["date"]
        )
    ]
    records.insert(0, copy.deepcopy(value))


def updated_state(state: dict) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == NAME:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if len(state.get("completed_checkpoints", [])) != 190:
        raise ValueError("completed checkpoint count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 73:
        raise ValueError("active goal checkpoint count changed; inspect before applying")

    result = copy.deepcopy(state)
    checkpoint = copy.deepcopy(CHECKPOINT)
    active_record = {
        key: checkpoint[key]
        for key in (
            "name",
            "date",
            "device",
            "feature",
            "category",
            "picker_index",
            "display_number",
            "status",
        )
    }
    prepend_or_replace(result["completed_checkpoints"], checkpoint)
    prepend_or_replace(result["active_goal_checkpoints"], active_record)
    result["updated"] = DATE
    result["previous_checkpoint_commit"] = FEATURE_COMMIT
    result["previous_checkpoint"] = copy.deepcopy(current)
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
    next_routes = (
        "Three remaining existing-effect Windows WASAPI routes: Helix Stadium "
        "Tesselator ID 140, Helix Stadium Poly Sustain ID 91, then HeadRush "
        "Prime BBD Delay ID 147. Validate and publish one route at a time; "
        "preserve independent research queues."
    )
    for cursor_name in ("continuation_cursor", "capability_audit_cursor"):
        cursor = result.get(cursor_name)
        if isinstance(cursor, dict):
            cursor["next_feature"] = next_routes
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    head = git_text("rev-parse", "HEAD")
    if mode == "apply":
        head = assert_published_feature()
    result = updated_state(state)
    already_current = state.get("current_checkpoint", {}).get("name") == NAME
    print(f"Checkpoint: {NAME} (Modulation picker ID 150 / display 151)")
    print(f"Published feature commit: {FEATURE_COMMIT}")
    print(f"Publication base HEAD: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print("Next routes: Tesselator ID 140, Poly Sustain ID 91, Prime BBD Delay ID 147")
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
    print("Updated latest/current/previous state, both checkpoint histories, and route cursors.")
    print("The independent next_research queue was preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
