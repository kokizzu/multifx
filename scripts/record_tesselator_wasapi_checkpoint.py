#!/usr/bin/env python3
"""Record the published Tesselator Windows-host checkpoint."""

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
FEATURE_COMMIT = "64c2b54d99e19a2c82f4dedad49bce3fd18d8d7e"
EXPECTED_CURRENT = "Windows WASAPI live-host route for project Wow Flutter ID 150"
NAME = "Windows WASAPI live-host route for project Tesselator Delay ID 140"
DATE = "2026-12-12"

SOURCE_CATALOGUE = "https://line6.com/helix-stadium-models/"
SOURCE_MANUAL = "https://manuals.line6.com/en/helix-stadium/live/effect-blocks"
SOURCE_LEGACY = "https://kb.line6.com/helix-3-15-release-notes"
SOURCE_RELEASE = "https://kb.line6.com/helix-stadium-1-4-release-notes"

CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": "Line 6 Helix Stadium XL comparison candidate; installed firmware unknown.",
    "feature": (
        "Windows WASAPI selection, project-authored startup controls, and live "
        "trigger for the existing Delay picker effect at ID 140 / display 141; "
        "no new picker row, algorithm, or active-model-count change."
    ),
    "picker_index": 140,
    "display_number": 141,
    "category": "Delay",
    "documented_controls": (
        "The current Stadium catalogue lists Tesselator as Mono/Stereo, Line 6 "
        "Original, first appearing in firmware 1.0; installed firmware is "
        "unknown. The live Effects manual page has a v1.4 Rev D selector, a "
        "firmware-v1.4 cover, and a Rev E / firmware-v1.4.1 footer; the page "
        "has category-level descriptions but no Tesselator-specific control "
        "table. The hardware v1.4.2 release notes dated 2026-10-27 do not list "
        "a Tesselator-specific change. Older Helix 3.15 notes describe the "
        "family behavior and controls; those notes do not prove current Stadium "
        "control, firmware, DSP, or sound parity."
    ),
    "project_controls": (
        "Select --effect tesselator-delay. The existing project defaults are "
        "internal bypass with continuous pre-roll, First/Last 250 ms, one "
        "forward step, boomerang off, Speed ramp at 100%, pitch 0 semitones, "
        "HP 20 Hz, LP 20 kHz, FX Level 0 dB, Level 0 dB, Normal operation, and "
        "a 5 ms transition. Space triggers playback; release returns to live "
        "input, with the host polling the key on a 5 ms control-loop cadence. "
        "Startup options expose project ranges: First/Last 20–2,000 ms, 1–50 "
        "steps, Forward/Reverse/Forward-Reverse, boomerang on/off, Speed/Pitch "
        "ramp, speed 0–200%, pitch ±12 semitones, HP/LP 20–20,000 Hz, FX and "
        "output levels −60…+12 dB, Normal/Dry Kill/Mute All, and transition "
        "0–20 ms. The bounded ring can lower the effective maximum at high "
        "sample rates. These are project-authored controls, not Line 6 settings."
    ),
    "status": (
        f"Feature commit {FEATURE_COMMIT} is verified on origin/main at zero "
        "ahead/behind. Focused Windows parser/callback tests, local prerecorded "
        "guitar capture/playback equivalence, MinGW build, browser/WASM playback, "
        "full native suite, documentation, and JSON checks pass. Physical "
        "Windows endpoint playback and human listening remain manual."
    ),
    "verification": {
        "native": (
            "make -s test passes 168/168 CTests, 13 audio-fixture safety "
            "checks, six effect-descriptor checks, the Chrome startup "
            "regression, and documentation validation (330 source requirements "
            "/ 352 tracked rows). make -s test-tesselator-delay passes the "
            "focused native effect suite. The route reuses the existing "
            "project-authored effect and does not change its native/browser DSP."
        ),
        "windows": (
            "make -s test-windows-host passes parser defaults/bounds, "
            "wrong-effect rejection, configure-before-start gating, dry "
            "pre-roll, shared-DSP captured playback, and 48,000 frames of local "
            "Guitar-TECHS stereo DI with zero callback allocations. The fixture "
            "capture playback RMS is 0.03518244 and shared-DSP error RMS is "
            "0.00000000. make -s windows-cross-build builds the MinGW Windows "
            "host. Physical WASAPI endpoint playback is untested."
        ),
        "browser": (
            "make -s web-test-tesselator-delay passes HeadlessChrome playback "
            "with the local prerecorded Guitar-TECHS DI followed by 96,000 "
            "silence frames. At Delay ID 140 / display 141 it reports 144,000 "
            "frames, 24,064 bypass pre-roll frames, requested activation at "
            "48,000 and applied activation at 48,128 (128-sample worklet "
            "scheduling quantum, not DSP latency), captured-sequence difference "
            "RMS 0.0470516717 / peak 0.1335657388, exact Mute All silence, and "
            "768,160 B active WASM effect memory. Browser/native chain comparison "
            "passes. These checks verify routing, not listening quality."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo / 128 frames, "
            "2.6667 ms callback budget, 512 warm-up and 20,000 measured active "
            "callbacks. The route p50/p95/p99/p99.9/max is "
            "0.1950/0.2021/0.2985/0.5820/2.5606% of budget. An alternating "
            "peak-limiter-only baseline has 0.0244% p95; paired p95 increment "
            "is 0.1777%. There are 0/20,000 deadline misses and zero callback "
            "allocations. The WASAPI processor object is 5,904 B; existing "
            "native Tesselator state is 768,200 B and active WASM effect memory "
            "is 768,160 B. The project dry path adds 0 fixed frames. These are "
            "host processor-call measurements, not Windows endpoint or device "
            "timing and not Line 6 DSP use."
        ),
        "documentation": (
            "brand/LINE6.md, FLAGSHIP_EFFECT_COMPARISON.md, "
            "IMPLEMENTATION_CHECKLIST.md, LATENCY_AND_QUALITY.md, and this "
            "research record document the route and qualifications. make -s "
            "test-docs verifies 330 source requirements / 352 tracked rows; "
            "make -s research-verify, jq empty research-state.json, and git diff "
            "--check pass after applying this ledger update."
        ),
    },
    "remaining": [
        "Physical Windows endpoint playback and human listening remain manual.",
        "Current Stadium Tesselator-specific controls, numeric ranges/defaults, DSP, and latency remain undocumented; installed firmware and vendor parity remain unknown.",
        "Sustained Android/Linux/Windows target-device timing remains manual.",
    ],
    "official_sources": [
        {
            "title": "Helix Stadium model catalogue",
            "url": SOURCE_CATALOGUE,
            "revision": "Checked 2026-12-08; lists Tesselator as Mono/Stereo Line 6 Original first appearing in firmware 1.0. Installed firmware is unknown.",
        },
        {
            "title": "Helix Stadium Effects manual",
            "url": SOURCE_MANUAL,
            "revision": "Live page checked 2026-12-08; selector v1.4 Rev D, cover firmware v1.4, footer Rev E / firmware v1.4.1. No Tesselator-specific table; revision labels remain inconsistent.",
        },
        {
            "title": "Helix 3.15 release notes",
            "url": SOURCE_LEGACY,
            "revision": "Legacy family-level Tesselator behavior and controls; predates Stadium and does not establish Stadium XL parity.",
        },
        {
            "title": "Helix Stadium 1.4 release notes",
            "url": SOURCE_RELEASE,
            "revision": "Hardware notes identify v1.4.2, released 2026-10-27; they list no Tesselator-specific change.",
        },
    ],
    "official_source": {
        "urls": [SOURCE_CATALOGUE, SOURCE_MANUAL, SOURCE_LEGACY, SOURCE_RELEASE]
    },
    "source_urls": [SOURCE_CATALOGUE, SOURCE_MANUAL, SOURCE_LEGACY, SOURCE_RELEASE],
    "qualification": (
        "This exposes the existing project-authored Tesselator Delay in the "
        "Windows live host. It adds no effect, picker row, or algorithm and "
        "does not establish Line 6 settings, controls, DSP use, latency, or "
        "sound parity. The 5 ms key polling and benchmark values describe this "
        "project's host path; benchmark values are not device guarantees."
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
    if len(state.get("completed_checkpoints", [])) != 191:
        raise ValueError("completed checkpoint count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 74:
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
        "Two remaining existing-effect Windows WASAPI routes: Helix Stadium "
        "Poly Sustain ID 91, then HeadRush Prime BBD Delay ID 147. Validate "
        "and publish one route at a time; preserve independent research queues."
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
    print(f"Checkpoint: {NAME} (Delay picker ID 140 / display 141)")
    print(f"Published feature commit: {FEATURE_COMMIT}")
    print(f"Publication base HEAD: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print("Next routes: Poly Sustain ID 91, Prime BBD Delay ID 147")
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
