#!/usr/bin/env python3
"""Record the published ToneGrid-inspired Studio Compressor bank checkpoint."""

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


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-17"
NAME = "ToneGrid Studio Compressor comparison voice bank implementation"
CROSSWALK_NAME = "ToneGrid 13-slot and output-DSP source crosswalk"
AUTO_WAH_NAME = "ToneGrid Auto Wah eight-voice bank implementation"
IMPLEMENTATION_COMMIT = "7d8c0eccafc37110d5c7ad91ebaf2c5ef750b1cc"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"

SOURCE_URLS = [
    f"https://github.com/gbenselum/tonegrid-source/tree/{SOURCE_REVISION}",
    f"{SOURCE_BASE}/Source/Effects/Pedalboard/PedalPresets.h",
    f"{SOURCE_BASE}/Source/Effects/Pedalboard/PedalDefinitions.h",
    f"{SOURCE_BASE}/Source/Effects/Compressor/CompressorProcessor.h",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Native Release benchmark on AMD Ryzen 9 5950X/GCC 13.3.0; HeadlessChrome "
        "151 and portable host checks use the local prerecorded Guitar-TECHS "
        "stereo DI. No physical audio device was tested."
    ),
    "feature": (
        "Add eight editable comparison voices to existing Studio Compressor "
        "ID 6, including parallel mix, browser schema-v6 scene persistence, "
        "native-v2 preset parameters, and Windows preset-host bounds; add no "
        "effect-picker row or DSP stage."
    ),
    "category": "source-inspired effect / Dynamics / Studio Compressor",
    "source_revision": {
        "commit": SOURCE_REVISION,
        "tree": SOURCE_TREE,
        "library_revision": "tonegrid-library-1.1.38-r2",
    },
    "supersedes": (
        "Completes the Studio Comp comparison-bank item from the pinned "
        "ToneGrid crosswalk. The historical source crosswalk and Auto Wah "
        "implementation record remain unchanged."
    ),
    "documented_controls": (
        "PedalPresets.h publishes threshold_db / ratio / attack_ms / "
        "release_ms / mix / makeup_db for Gentle (-18/2/25/150/1/2), "
        "Picking (-24/3/15/120/0.7/3), Funk (-28/4/8/80/0.8/4), "
        "Country (-30/6/3/100/1/5), Sustain (-32/5/10/240/0.9/6), "
        "Parallel (-32/8/5/160/0.4/3), Humbuckers (-14/3/20/120/0.75/2), "
        "and Fast control (-20/8/1/70/1/2)."
    ),
    "project_controls": (
        "The bank is editable and does not add a processor or picker entry. "
        "The source tuples omit Knee, so project voices retain the existing "
        "6 dB knee. Custom keeps the former parameters and full-wet default. "
        "A bounded 0..1 Mix uses the unchanged legacy full-wet branch; zero "
        "mix leaves program audio dry while detector state continues. Browser "
        "schema-v6 scenes save the tuple and older schemas migrate without "
        "inventing compressor values. Native v2 presets and the Windows host "
        "accept the same seven bounded values."
    ),
    "verification": {
        "native": (
            "make -s test-tonegrid-studio-compressor passes 1/1 with exact "
            "source tuples, unchanged Custom defaults, full/partial/dry mix, "
            "and zero process allocations. make -s test-preset-graph-runtime "
            "passes 1/1 on prerecorded Guitar-TECHS stereo DI, including "
            "invalid-mix rejection before mutation, audible 256-frame scene "
            "handoff, and zero callback allocations."
        ),
        "browser_wasm": (
            "make -s web-test-effect-switch-continuity-cached passes "
            "HeadlessChrome 151 Play/capture on local Guitar-TECHS stereo DI. "
            "It verifies saved browser scene/native-v2 preset values, schema-v5 "
            "migration, fail-before-mutation validation, audible transitions "
            "without silent blocks or worklet restart, and stable effect, chain, "
            "and WASM memory."
        ),
        "windows": (
            "make -s test-wasapi-preset-graph-processor passes 1/1. "
            "make -s test-windows-preset-host completes its MinGW build and "
            "Wine CLI smoke; the 142-target Windows cross-build passes. "
            "Physical WASAPI playback remains untested."
        ),
        "float32_boundaries": (
            "make -s test-android-audio-boundary passes 8 cases and "
            "make -s test-linux-jack-preset-graph passes. The feature remains "
            "inside the shared Float32 effect path: one endpoint input decode "
            "and one final endpoint output encode, with no per-effect ADC/DAC "
            "or PCM conversion."
        ),
        "performance_and_memory": (
            "make -s bench-tonegrid-studio-compressor on Ryzen 9 5950X Release, "
            "48 kHz stereo/128 frames (2.667 ms), with 2,000 warm-up and 20,000 "
            "measured processor calls per profile reports 72 B state, zero "
            "process allocations, and 0/20,000 callback-budget misses. Named "
            "voice p95 cost spans 0.06750..0.13350% of one callback budget; "
            "Custom p95 is 0.12413%. These isolate processor-call cost, not "
            "whole-chain or target-device use."
        ),
        "documentation": (
            "make -s test-docs verifies 326 source requirements / 354 tracked "
            "rows; jq JSON parsing and git diff --check pass."
        ),
        "audio_boundary": (
            "The compressor adds no format conversion, sample buffer, fixed "
            "latency, or picker membership. Host conversion remains at the "
            "input/output endpoints around the float32 chain."
        ),
    },
    "remaining": [
        "Compare the eight source Graphic EQ curves and expose a project-authored bank only after curve/control tests.",
        "Compare the eight source Clean Boost gains and add the project-authored bank while preserving neutral defaults.",
        "Continue the separate ToneGrid output-DSP, tuner, preset/app workflow, and gated TONEX items without changing independent research cursors.",
        "Keep the nine named ToneGrid NAM captures separately licensed, provenance-tracked, and unbundled.",
        "Human listening, physical-device playback, and target-device measurements remain manual.",
    ],
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "Only the pinned published parameter tuples are used as comparisons. "
        "Compressor DSP, the 6 dB knee, range validation, and application "
        "integration are project-authored. ToneGrid source code, presets as "
        "files, NAM captures, and third-party assets are not copied or bundled; "
        "no DSP or sound parity is claimed."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Implementation and performance documentation are published in "
        f"{IMPLEMENTATION_COMMIT} on upstream main. Native, browser/WASM, "
        "Float32 boundary, Windows, benchmark, documentation, and whitespace "
        "checks pass; listening and physical-device checks remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_main() -> None:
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


def require_historical_records_unchanged(state: dict[str, object]) -> None:
    records = completed_records(state)
    for name, seed in ((CROSSWALK_NAME, CROSSWALK_SEED), (AUTO_WAH_NAME, AUTO_WAH_SEED)):
        matches = [record for record in records if record.get("name") == name]
        if len(matches) != 1 or matches[0] != seed:
            raise ValueError(f"expected the unchanged historical record: {name}")


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [record for record in completed_records(state)
               if record.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate Studio Compressor records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing Studio Compressor record differs; inspect it")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_guard_state(source)
    require_historical_records_unchanged(source)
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
    require_published_main()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_guard_state(state)
    require_historical_records_unchanged(state)
    if matching_record(state) is None:
        raise ValueError("ToneGrid Studio Compressor checkpoint has not been applied")
    print(
        "Verified ToneGrid Studio Compressor research checkpoint; "
        f"completed={len(completed_records(state))}, "
        f"queue={len(state['next_research'])}, independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_main()
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    validate_guard_state(state)
    require_historical_records_unchanged(state)
    if args.action == "verify":
        verify_state()
        return 0
    if matching_record(state) is not None:
        print("Studio Compressor is already recorded; no state changed.")
        return 0
    updated = build_updated_text(original)
    if args.action == "plan":
        print(f"verified published implementation: {IMPLEMENTATION_COMMIT}")
        print("will prepend one Studio Compressor result while preserving the crosswalk, prior history, cursors, and queues")
    else:
        write_atomic(STATE_PATH, updated)
        print(f"Recorded {NAME}; unrelated research history and independent queues are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
