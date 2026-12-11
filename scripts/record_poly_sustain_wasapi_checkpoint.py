#!/usr/bin/env python3
"""Record the published Poly Sustain Windows-host checkpoint."""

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
FEATURE_COMMIT = "303ab3d646ec696a9fba064efbec66286bf85836"
EXPECTED_CURRENT = "Windows WASAPI live-host route for project Tesselator Delay ID 140"
NAME = "Windows WASAPI live-host route for project Poly Sustain ID 91"
DATE = "2026-12-12"

SOURCES = [
    {
        "title": "Helix Stadium model catalogue",
        "url": "https://line6.com/helix-stadium-models/",
        "revision": (
            "Checked 2026-12-08; lists Poly Sustain as a mono, polyphonic, "
            "DSP-intensive Delay first available in Stadium firmware 1.0. "
            "Installed firmware is unknown."
        ),
    },
    {
        "title": "Helix Stadium practice drones and harmony beds",
        "url": "https://blog.line6.com/2026/08/17/perfect-practice-with-helix-stadium-part-2-creating-drones-and-harmony-beds/",
        "revision": (
            "Published 2026-08-17; demonstrates held chords and names Attack "
            "and Decay. Example settings are not published ranges or defaults."
        ),
    },
    {
        "title": "Helix Stadium Effects manual",
        "url": "https://manuals.line6.com/en/helix-stadium/live/effect-blocks",
        "revision": (
            "Live page checked 2026-12-08; no Poly Sustain-specific control "
            "table. Firmware/version labels on the manual page are inconsistent."
        ),
    },
    {
        "title": "Helix Stadium 1.4 release notes",
        "url": "https://kb.line6.com/helix-stadium-1-4-release-notes",
        "revision": (
            "Hardware notes identify v1.4.2, released 2026-10-27; no "
            "Poly Sustain-specific change is listed."
        ),
    },
    {
        "title": "HX Effects 3.80 Owner's Manual, Rev D",
        "url": "https://line6.com/data/6/0a00051afdbe673ccc8bdcf2d/application/pdf/HX%20Effects%203.80%20Owner%27s%20Manual%20-%20English%20.pdf",
        "revision": (
            "Applies to HX Effects firmware 3.80; pp. 39-40 group Poly Sustain "
            "with the one-per-path DSP-limited blocks. This HX Effects limit "
            "does not establish Stadium behavior."
        ),
    },
]
SOURCE_URLS = [source["url"] for source in SOURCES]

CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Project-authored Poly Sustain in the Line 6 capability comparison; "
        "no physical processor or installed firmware was tested."
    ),
    "feature": (
        "Windows WASAPI selection, project-authored startup controls, and "
        "hold/release trigger for existing Delay picker ID 91 / display 92; "
        "no new effect, picker row, algorithm, or active-model-count change."
    ),
    "picker_index": 91,
    "display_number": 92,
    "category": "Delay",
    "documented_controls": (
        "The Stadium catalogue lists Poly Sustain as a mono, polyphonic, "
        "DSP-intensive Delay first appearing in firmware 1.0. Line 6's "
        "2026-08-17 article demonstrates held chords and names Attack and "
        "Decay, but does not publish ranges or defaults. The checked live "
        "Effects manual has no model-specific control table; v1.4.2 notes "
        "list no Poly Sustain-specific change; installed firmware is unknown. "
        "The HX Effects 3.80 Rev D manual separately puts Poly Sustain in a "
        "one-per-path group; that HX limit is not transferred to Stadium."
    ),
    "project_controls": (
        "Select --effect poly-sustain. Startup options expose project-authored "
        "interval semitones -12..12, attack 0..2,000 ms, decay 0..10,000 ms, "
        "FX level 0..1, output level -24..+12 dB, and Normal/Dry Kill/Mute "
        "All operation. Defaults preserve the existing effect parameters. "
        "The bypassed stage pre-rolls captured history; Space down sustains "
        "and Space up starts release. These are project controls, not Line 6 "
        "settings or ranges."
    ),
    "status": (
        f"Feature commit {FEATURE_COMMIT} is verified on origin/main at zero "
        "ahead/behind. Focused Windows parser/callback tests, local "
        "prerecorded-guitar output equivalence, MinGW cross-build, browser/WASM "
        "playback, full native suite, documentation, and research verification "
        "pass. Physical Windows endpoint playback and human listening remain "
        "manual; no Line 6 DSP/settings/sound parity is claimed."
    ),
    "verification": {
        "native": (
            "make -s test-poly-sustain passes. make -s test passes 168/168 "
            "CTests, 13 audio-fixture safety checks, six effect-descriptor "
            "checks, Chrome startup regression, and project docs. No DSP "
            "algorithm, picker row, or active model count changed."
        ),
        "windows": (
            "make -s test-windows-host passes defaults/bounds, wrong-effect "
            "rejection, configure-before-start gating, high-sample-rate "
            "rejection, transparent pre-roll, hold/release shared-DSP output, "
            "and 48,000 frames of local Guitar-TECHS stereo DI with zero "
            "callback allocations. Held fixture RMS is 0.03809628 and shared "
            "DSP error RMS is 0. make -s windows-cross-build builds the MinGW "
            "Windows host and test. Physical endpoint playback is untested."
        ),
        "browser": (
            "make -s web-test-poly-sustain passes HeadlessChrome playback with "
            "48,000 frames of local Guitar-TECHS DI followed by 96,000 silent "
            "frames. The hold/release lifecycle, bypass scheduling, reset, and "
            "native/browser comparison pass; held output RMS is "
            "0.000532095279 and active WASM effect memory is 548,140 B. This "
            "validates routing and lifecycle, not listening quality."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo / 128 frames, "
            "2.6667 ms callback budget, 512 warm-ups and 20,000 measured "
            "callbacks. WASAPI processor p50/p95/p99/p99.9/max is "
            "9.5706/10.9814/13.9744/17.5343/60.1981% of budget; alternating "
            "limiter-only baseline p95 is 0.0240% and paired p95 increment is "
            "10.9556%. There are 0/20,000 deadline misses and zero callback "
            "allocations. Processor object is 5,952 B; existing native effect "
            "state is 552,824 B. Dry path adds 0 fixed frames; wet shifter "
            "reports 256 frames / 5.333 ms, with onset dependent on window, "
            "loop, and envelope. Native/WASM state is +8 B from earlier reports; "
            "the layout difference is not isolated. These are Linux host-call "
            "measurements, not Windows endpoint or Line 6 DSP use."
        ),
        "documentation": (
            "FLAGSHIP_EFFECT_COMPARISON.md, IMPLEMENTATION_CHECKLIST.md, "
            "LATENCY_AND_QUALITY.md, and this research record contain the "
            "route and qualifications. make -s test-docs, make -s research-verify, "
            "jq empty research-state.json, and git diff --check pass after "
            "applying this checkpoint."
        ),
    },
    "remaining": [
        "Physical Windows endpoint playback and human listening remain manual.",
        "Installed Line 6 firmware and model-specific control ranges/defaults remain unknown.",
        "Sustained Android/Linux/Windows target-device timing remains manual.",
    ],
    "official_sources": SOURCES,
    "official_source": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "This exposes the existing project-authored Poly Sustain effect in "
        "the Windows live host. It changes no effect algorithm or picker row, "
        "adds no fixed dry-path latency or callback allocation, and does not "
        "establish Line 6 controls, DSP use, latency, or sound parity. Linux "
        "callback timings are not Windows endpoint or device guarantees."
    ),
}


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def assert_published_feature() -> str:
    if git_text("branch", "--show-current") != "main":
        raise ValueError("research checkpoint must be applied on primary main")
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
    if len(state.get("completed_checkpoints", [])) != 192:
        raise ValueError("completed checkpoint count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 75:
        raise ValueError("active goal checkpoint count changed; inspect before applying")

    result = copy.deepcopy(state)
    current = copy.deepcopy(current)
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
    result["previous_checkpoint"] = current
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
    next_route = (
        "One remaining confirmed Windows WASAPI route: HeadRush Prime BBD "
        "Delay ID 147. Validate and publish it, then continue the six-model "
        "comparison and other eligible source-backed work; preserve independent "
        "research queues."
    )
    for cursor_name in ("continuation_cursor", "capability_audit_cursor"):
        cursor = result.get(cursor_name)
        if isinstance(cursor, dict):
            cursor["next_feature"] = next_route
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
    print(f"Checkpoint: {NAME} (Delay picker ID 91 / display 92)")
    print(f"Published feature commit: {FEATURE_COMMIT}")
    print(f"Publication base HEAD: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print("Next confirmed route: Prime BBD Delay ID 147")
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
    print("Updated latest/current/previous state, both histories, and route cursors.")
    print("Independent research queues and prior records were preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
