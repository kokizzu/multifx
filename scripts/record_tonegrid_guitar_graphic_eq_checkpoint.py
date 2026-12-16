#!/usr/bin/env python3
"""Record the published ToneGrid Graphic EQ comparison-bank result."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap

from record_tonegrid_auto_wah_checkpoint import (
    CURRENT_CHECKPOINT,
    RECORD as AUTO_WAH_SEED,
)
from record_tonegrid_source_crosswalk_checkpoint import (
    RECORD as CROSSWALK_SEED,
    SOURCE_REVISION,
    SOURCE_TREE,
    find_array_bounds,
    validate_guard_state,
)
from record_tonegrid_studio_compressor_checkpoint import (
    RECORD as STUDIO_COMPRESSOR_SEED,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-17"
NAME = "ToneGrid Guitar Graphic EQ eight-voice comparison bank implementation"
IMPLEMENTATION_COMMIT = "bf59a46bfdca1306c6de105d52df7b980f7d167d"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
SOURCE_URLS = [
    f"{SOURCE_BASE}/Source/Effects/GraphicEq/GraphicEqProcessor.h",
    f"{SOURCE_BASE}/LICENSING.md",
]
GRAPHIC_EQ_VOICES = {
    "Flat": [0, 0, 0, 0, 0, 0, 0],
    "Mid Push": [-2, -1, 1, 4, 2, 0, -1],
    "Tight Rhythm": [-6, -3, 0, 1, 2, 1, -2],
    "Warm Lead": [0, 1, 2, 3, 1, -2, -4],
    "Scoop": [2, 1, -2, -4, -2, 1, 2],
    "Bright Clean": [-2, -1, 0, 0, 1, 2, 3],
    "Tame Bite": [0, 0, 1, 1, 0, -3, -5],
    "Hollowbody": [-5, -3, -1, 1, 2, 1, -1],
}

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "HeadlessChrome 151 and native/WASAPI/Android/Linux checks use local "
        "prerecorded Guitar-TECHS stereo DI. CPU benchmark: AMD Ryzen 9 "
        "5950X Release at 48 kHz stereo / 128 frames; no physical audio device "
        "was tested."
    ),
    "feature": (
        "Add eight editable source-comparison voices to existing Guitar "
        "Graphic EQ ID 25, including scene/native-v2 preset persistence, "
        "without adding an effect row or processing stage."
    ),
    "category": "source-inspired effect / Guitar Graphic EQ",
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "supersedes": (
        "Completes the Graphic EQ comparison-bank item from the pinned "
        "ToneGrid crosswalk. Historical crosswalk, Auto Wah, and Studio "
        "Compressor records remain unchanged."
    ),
    "documented_controls": {
        "frequency_centers_hz": [100, 200, 400, 800, 1600, 3200, 6400],
        "gain_db_by_voice": GRAPHIC_EQ_VOICES,
        "source_formula": (
            "GraphicEqProcessor.h uses fixed-frequency RBJ constant-Q peaking "
            "sections. Its alpha coefficient implies Q approximately 1.414; "
            "Q is derived from the formula, not stated as a preset parameter."
        ),
        "source_behavior_not_adopted": (
            "The source's 20 ms gain smoothing and coefficient refresh cadence "
            "are not Multifx behavior."
        ),
    },
    "project_controls": (
        "The eight vectors are selectable as editable project comparison "
        "voices. Flat is the existing neutral default; manual edits select "
        "Custom. Existing five/seven/ten-band layouts, shelves, and Variable-Q "
        "remain available. Runtime parameter changes crossfade two fixed "
        "filter paths over 256 frames without allocation. Scene schema v7 and "
        "strict native-v2 preset import store the supported controls."
    ),
    "verification": {
        "native": (
            "make -s test-guitar-graphic-eq passes 1/1 with curve, bounds, "
            "control, reset, and transition coverage; process allocation count "
            "is zero."
        ),
        "browser_wasm": (
            "make -s web-smoke-guitar-graphic-eq passes HeadlessChrome 151 "
            "Play/capture for all eight voices, manual edit-to-Custom, and "
            "response checks on local Guitar-TECHS DI. "
            "make -s web-test-effect-switch-continuity-cached passes scene "
            "schema-v7 and native-v2 persistence, older-scene migration, "
            "malformed-input rejection before mutation, audible 256-frame "
            "switches without silent gaps or worklet restart, and stable memory."
        ),
        "windows": (
            "make -s test-wasapi-preset-graph-processor passes 1/1; "
            "make -s test-windows-preset-host passes its MinGW build and Wine "
            "CLI smoke; make -s test-windows-host passes 9/9 and the 334-target "
            "Windows cross-build. Physical WASAPI playback remains untested."
        ),
        "android_linux": (
            "make -s test-android-audio-boundary passes 8 cases; "
            "make -s test-linux-jack-host passes 7/7; "
            "make -s test-linux-jack-preset-graph passes 1/1. Android and "
            "Linux device playback remain untested."
        ),
        "float32_boundaries": (
            "The effect remains in the Float32 chain. Endpoint PCM is decoded "
            "once at input and encoded once after the final effect; there is no "
            "per-effect ADC/DAC or PCM conversion."
        ),
        "performance_and_memory": (
            "make -s bench-guitar-graphic-eq reports 848 B native state, 832 B "
            "active browser effect state, zero added latency, and zero process "
            "allocations. Ryzen 9 5950X Release, 48 kHz stereo/128 frames, "
            "2,000 warm-up/5,000 measured: seven-band Mid Push p50/p95/p99/"
            "p99.9/max uses 0.1433/0.1440/0.2861/0.7489/1.3827% of the "
            "2.667 ms budget; ten-band Variable-Q shelves use "
            "0.2340/0.3353/0.4358/1.3388/5.5029%; first 128/256 transition "
            "frames use 0.4579/0.5843/0.7947/1.3718/3.7254%. These are "
            "isolated desktop processor timings, not whole-chain or target-"
            "device estimates."
        ),
        "documentation": (
            "make -s test-docs verifies 326 source requirements / 354 tracked "
            "rows; make -s research-verify verifies 295 prior checkpoints / "
            "19 queued items before this new ledger record; JSON and "
            "git diff --check pass."
        ),
    },
    "remaining": [
        "Compare the pinned eight Clean Boost gain entries and expose a project-authored bank while preserving the neutral default.",
        "Continue the independently authored post-chain DSP, tuner, preset/app workflow, and gated integration items in the ToneGrid roadmap.",
        "ToneGrid's original application code is AGPL-3.0-only; the pinned license file does not separately classify these numeric vectors. No DSP code or preset file was copied, and no DSP/sound parity is claimed.",
        "Human listening, physical-device playback, exact installed firmware, and sustained target-device timing remain manual or unknown.",
    ],
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "Preset vectors and fixed-band parameters are source-derived comparison "
        "data; the filter implementation, UI, persistence, and crossfade are "
        "independently implemented. ToneGrid source code, preset files, NAM "
        "captures, and licensed assets are not copied or bundled. Numeric-vector "
        "license classification is not explicit in the pinned license file. "
        "No DSP, control, latency, or sound parity is claimed."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Implementation and performance documentation are published in "
        f"{IMPLEMENTATION_COMMIT} on upstream main. Native, browser/WASM local-"
        "guitar Play, Windows, Android/Linux host contracts, benchmark, docs, "
        "and continuity checks pass; listening and physical-device checks "
        "remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_synchronized_main() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def completed_records(state: dict[str, object]) -> list[dict[str, object]]:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must be a list of objects")
    return records


def require_prior_records_unchanged(state: dict[str, object]) -> None:
    seeds = (
        CROSSWALK_SEED,
        AUTO_WAH_SEED,
        STUDIO_COMPRESSOR_SEED,
    )
    records = completed_records(state)
    for seed in seeds:
        matches = [record for record in records if record.get("name") == seed.get("name")]
        if len(matches) != 1 or matches[0] != seed:
            raise ValueError(f"expected the unchanged historical record: {seed['name']}")


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [record for record in completed_records(state) if record.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid Graphic EQ records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing ToneGrid Graphic EQ record differs; inspect it")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_guard_state(source)
    require_prior_records_unchanged(source)
    if matching_record(source) is not None:
        return copy.deepcopy(source)
    result = copy.deepcopy(source)
    result["updated"] = DATE
    result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    return result


def build_updated_text(text: str) -> str:
    source = json.loads(text)
    updated_state = build_updated_state(source)
    if updated_state == source:
        return text
    opening, closing = find_array_bounds(text, "completed_checkpoints")
    serialized = textwrap.indent(json.dumps(RECORD, ensure_ascii=False, indent=2), "    ")
    insertion = "\n" + serialized
    if text[opening + 1:closing].strip():
        insertion += ","
    updated = text[:opening + 1] + insertion + text[opening + 1:]
    updated, count = re.subn(
        r'(?m)^(  "updated"\s*:\s*)"[^"]*"',
        rf'\g<1>"{DATE}"',
        updated,
        count=1,
    )
    if count != 1 or json.loads(updated) != updated_state:
        raise ValueError("format-preserving research update differs from expected state")
    return updated


def write_atomic(path: Path, text: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(text)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state() -> None:
    require_synchronized_main()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_guard_state(state)
    require_prior_records_unchanged(state)
    if matching_record(state) is None:
        raise ValueError("ToneGrid Graphic EQ checkpoint has not been applied")
    print(
        "Verified ToneGrid Graphic EQ research checkpoint; "
        f"completed={len(completed_records(state))}, "
        f"queue={len(state['next_research'])}, independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_synchronized_main()
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    validate_guard_state(state)
    require_prior_records_unchanged(state)
    if args.action == "verify":
        verify_state()
        return 0
    if matching_record(state) is not None:
        print("ToneGrid Graphic EQ is already recorded; no state changed.")
        return 0
    updated = build_updated_text(original)
    if args.action == "plan":
        print(f"verified published implementation: {IMPLEMENTATION_COMMIT}")
        print("will prepend one Graphic EQ result while preserving history, cursors, and queues")
    else:
        write_atomic(STATE_PATH, updated)
        print(f"Recorded {NAME}; unrelated history and independent queues are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
