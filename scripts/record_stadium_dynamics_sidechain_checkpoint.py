#!/usr/bin/env python3
"""Plan or record the published Stadium Dynamics sidechain checkpoint."""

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
FEATURE_COMMIT = "dd0a230258fd6812f4a84b7bee86a6a6d4706e8f"
EXPECTED_CURRENT = "Fractal FM9-family Formant Control software Expression source"
NAME = "Line 6 Helix Stadium XL synchronized Dynamics detector route"
DATE = "2026-12-12"
EFFECTS_MANUAL = "https://manuals.line6.com/en/helix-stadium/live/effect-blocks"
INPUTS_MANUAL = "https://manuals.line6.com/en/helix-stadium/live/input-output-and-mix-blocks"
RELEASE_NOTES = "https://kb.line6.com/helix-stadium-1-4-release-notes"
SOURCES = [
    {
        "title": "Helix Stadium Effects manual",
        "url": EFFECTS_MANUAL,
        "revision": (
            "Live selector checked 2026-12-12: v1.4 Rev D / v1.3 Rev B / v1.2. "
            "The common Dynamics table offers Sidechain for all Dynamics except "
            "Feedbacker; Off uses block input and examples include Instrument, "
            "Mic, Return, USB, and S/PDIF. The complete source list and ranges "
            "are unpublished."
        ),
    },
    {
        "title": "Helix Stadium Inputs and Outputs manual",
        "url": INPUTS_MANUAL,
        "revision": (
            "Checked 2026-12-12. Documents separate Stadium XL Instrument 1/2, "
            "Mic, S/PDIF, and FX Return connections; it does not establish the "
            "complete Sidechain source selector or its synchronization behavior."
        ),
    },
    {
        "title": "Helix Stadium 1.4 release notes",
        "url": RELEASE_NOTES,
        "revision": (
            "Current page lists hardware v1.4.2 dated 2026-10-27 and no "
            "Sidechain-specific note. The omission does not establish unchanged "
            "behavior; installed hardware firmware is unknown."
        ),
    },
]
SOURCE_URLS = [source["url"] for source in SOURCES]

CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Line 6 Helix Stadium XL. Current documentation identifies a common "
        "Dynamics Sidechain control and separate XL inputs, but its complete "
        "source selector, synchronization behavior, exact model applicability, "
        "and installed firmware remain unknown."
    ),
    "feature": (
        "Added a project-authored synchronized stereo detector route to the "
        "existing Studio Compressor at Dynamics picker ID 6. Left is mono "
        "program audio, Right is the detector, and Left is duplicated to stereo "
        "output. No picker/model-count change."
    ),
    "picker_index": 6,
    "display_number": 7,
    "category": "Dynamics",
    "documented_controls": (
        "The live Stadium Effects manual selector lists v1.4 Rev D / v1.3 Rev B "
        "/ v1.2. Its common Dynamics table offers Sidechain except on "
        "Feedbacker; Off uses block input, with examples including Instrument, "
        "Mic, Return, USB, and S/PDIF. The full selector list and ranges are "
        "unpublished. The XL Inputs and Outputs manual documents distinct "
        "Instrument 1/2, Mic, S/PDIF, and FX Return connectors but does not "
        "map them to every Sidechain selector choice. v1.4.2 release notes "
        "dated 2026-10-27 do not mention Sidechain; installed firmware remains "
        "unknown."
    ),
    "project_controls": (
        "Project-authored Block Input remains the default, with the existing "
        "Pre-effect Dry Chain option and a new External synchronized stereo "
        "input mapping. Equal frame counts are required. Browser/WASM and the "
        "Windows WASAPI host use a preallocated detector buffer (32,768 B per "
        "browser chain and 512 B per Windows processor); the Windows path "
        "requires stereo capture. Compressor state is 64 B native / 60 B WASM. "
        "The route adds no fixed latency or process-time allocation. The "
        "current full browser chain reports 89,498,416 B, including all chain "
        "state and the external scratch, not incremental feature cost. No "
        "separate Stadium hardware buses, independent-device synchronization, "
        "detector filter, or other Dynamics routes are implemented."
    ),
    "status": (
        f"Feature commit {FEATURE_COMMIT} is verified on origin/main at zero "
        "ahead/behind. make -s test passes 169/169 CTests, 13 fixture-safety "
        "checks, six effect-descriptor checks, browser-startup check, and docs. "
        "HeadlessChrome 151 local Guitar-TECHS DI Play passes with identical "
        "stereo outputs, external-vs-default relative RMS 1.0179, 32,768 B "
        "scratch, 89,498,416 B full-chain memory, zero realtime allocations, "
        "and zero added frames. The focused Windows sidechain CTest and MinGW "
        "build pass. A separate broad Windows host rerun hit the existing Poly "
        "Sustain timing guard with 2 misses in 20,000 under heavy host CPU "
        "contention; the same host suite passed in the full CTest run. Hardware "
        "buses, listening, installed firmware, and target-device performance "
        "remain open or unknown."
    ),
    "verification": {
        "native": (
            "make -s test-stadium-dynamics-sidechain passes mono detector to "
            "stereo program, linked gain, mismatched-frame rejection, and zero "
            "processing allocations. make -s test passes 169/169 CTests."
        ),
        "browser": (
            "make -s web-test-stadium-dynamics-sidechain passes HeadlessChrome "
            "151 through the normal Play path with 48,000 frames of local "
            "Guitar-TECHS stereo DI. The test constructs two off-realtime "
            "stimulus buffers, duplicates Left as program, and multiplies "
            "Right by four with ±0.95 clipping for detection. External output "
            "channels match exactly; external-vs-default relative RMS is "
            "1.0179174602 and pre-effect-vs-default is 0.289279. Effect state "
            "is 60 B; the full chain is 89,498,416 B, including 32,768 B "
            "detector scratch. No process allocation or fixed frames are added."
        ),
        "windows": (
            "The focused tabletfx_wasapi_compressor_sidechain_tests CTest "
            "passes option parsing, stereo-only input, exact shared-Compressor "
            "output, zero callback allocations, and 512 B scratch. make -s "
            "windows-cross-build passes the MinGW shared core, live host, and "
            "offline renderer. The broader WASAPI suite passed in the full "
            "CTest run; a later isolated rerun missed the separate Poly Sustain "
            "timing threshold under heavy host CPU load, so physical Windows "
            "playback remains untested."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Release, 48 kHz stereo/128 frames (2.667 ms), "
            "3,000 warm-up and 20,000 callbacks. Block Input p50/p95/p99/p99.9/max "
            "is 0.0971/0.1114/0.1335/0.3409/0.9780%; Pre-effect Dry Chain is "
            "0.0986/0.1343/0.1583/0.4103/0.5224%; External synchronized mono "
            "detector is 0.0983/0.1313/0.1601/0.3807/1.5345% of the callback "
            "budget. All measured profiles had zero deadline misses and no "
            "processing allocations. External p95 is +0.0199 percentage points "
            "versus Block Input in this single run; scheduling variation means "
            "this is not a stable device cost."
        ),
        "documentation": (
            "Canonical source qualification is in brand/LINE6.md; the "
            "compressor row, flagship comparison, implementation checklist, "
            "latency report, and RESEARCH.md are synchronized. make -s "
            "test-docs verifies 330 source requirements and 352 tracked rows; "
            "make -s research-verify passed before this ledger update; "
            "git diff --check passes."
        ),
    },
    "remaining": [
        "The exact Stadium Sidechain source selector list and numeric ranges are unpublished.",
        "The selected hardware sources, independent-device synchronization behavior, and installed firmware remain unknown.",
        "Separate hardware Instrument/Mic/Return/USB/S/PDIF bus selection, detector filtering, and routing for other Dynamics effects are not implemented.",
        "Physical Windows playback, human listening, and target-device timing remain untested.",
        "Broader sidechain/envelope ducking remains incomplete beyond the project compressor route.",
    ],
    "official_sources": SOURCES,
    "official_source": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "The project route is a channel split over one synchronized stereo "
        "stream, not a selector for Stadium's separate hardware buses or a "
        "cross-device synchronization system. It uses project-authored "
        "compressor controls and makes no Line 6 parameter, algorithm, DSP, "
        "setting, latency, or sound-parity claim. Exact hardware source list, "
        "firmware applicability, playback, and target-device performance "
        "remain unknown or untested."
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
    if len(state.get("completed_checkpoints", [])) != 196:
        raise ValueError("completed checkpoint count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 79:
        raise ValueError("active goal checkpoint count changed; inspect before applying")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed; inspect before applying")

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
    next_feature = (
        "Next assess HeadRush Prime Vocal Harmony as a dual-source route requiring "
        "separate synchronized vocal and guitar inputs. The current product chain "
        "and host are single-stream; preserve the exact algorithm and control-table "
        "unknowns, and do not add guessed DSP. Continue the distinct-source gap "
        "audit while preserving the independent expression-volume, footswitch-display, "
        "and general research queues."
    )
    for cursor_name in ("continuation_cursor", "capability_audit_cursor"):
        cursor = result.get(cursor_name)
        if isinstance(cursor, dict):
            cursor["next_device"] = "HeadRush Prime"
            cursor["next_feature"] = next_feature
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
    print(f"Checkpoint: {NAME} (Dynamics picker ID 6)")
    print(f"Published feature commit: {FEATURE_COMMIT}")
    print(f"Publication base HEAD: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print(f"Independent research items preserved: {len(result['next_research'])}")
    print("Next: HeadRush Prime Vocal Harmony dual-source route")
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
    print("Updated latest/current/previous state, histories, and both task cursors.")
    print("Prior audit records and independent research queues were preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
