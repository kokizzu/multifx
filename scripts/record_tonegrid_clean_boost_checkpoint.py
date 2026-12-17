#!/usr/bin/env python3
"""Record the published ToneGrid Clean Boost gain-comparison result."""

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
from record_tonegrid_guitar_graphic_eq_checkpoint import RECORD as GRAPHIC_EQ_SEED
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
NAME = "ToneGrid Clean Boost eight-gain comparison bank implementation"
IMPLEMENTATION_COMMIT = "70063feb558de9aea4925ca38672fb6399566c2e"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
SOURCE_URLS = [
    f"{SOURCE_BASE}/Source/Effects/Pedalboard/PedalDefinitions.h",
    f"{SOURCE_BASE}/Source/Effects/Pedalboard/PedalPresets.h",
    f"{SOURCE_BASE}/LICENSING.md",
]
GAINS_DB = [1, 2, 3, 4, 6, 8, 10, 12]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "HeadlessChrome 151 and native/WASAPI/Windows-host tests use the local "
        "prerecorded Guitar-TECHS stereo DI where applicable. No physical "
        "audio endpoint or pedal was tested."
    ),
    "feature": (
        "Expose the pinned ToneGrid Clean Boost gain values as a comparison "
        "selector on existing Multifx Clean Boost ID 9; add no effect row or "
        "DSP stage."
    ),
    "category": "source-inspired effect / Clean Boost",
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "documented_controls": {
        "gain_db_entries": GAINS_DB,
        "entry_names": "The source does not name the eight entries.",
        "recommendation": "+1 dB (source preset index 0).",
        "source_default": "The source pedalboard disables pedal slots by default.",
    },
    "project_controls": (
        "The browser comparison selector updates the existing clean-boost "
        "gain_db parameter. Multifx retains its 0 dB neutral default, current "
        "enable state, continuous 0…+24 dB / 0.5 dB slider, 10 ms gain ramp, "
        "scene-v7 and strict native-v2 saved fields. Manual values outside the "
        "comparison entries show Custom. No comparison selector is claimed "
        "for the native Windows host UI."
    ),
    "verification": {
        "native": (
            "make -s test-clean-boost passes 1/1; make -s "
            "test-preset-graph-runtime passes 1/1 with the existing prepared "
            "graph handoff and no silent preset-transition samples."
        ),
        "browser_wasm": (
            "make -s web-test-tonegrid-clean-boost-bank passes on HeadlessChrome "
            "151, 48 kHz stereo, 48,000 frames of local Guitar-TECHS DI. It "
            "selects all eight entries through the UI/worklet barrier, checks "
            "manual +5.5 dB Custom behavior, saved +6 dB scene/native-v2 "
            "restore, audible 256-frame scene/preset transitions, bounded "
            "sample steps, no silent transition blocks, no worklet restart, "
            "and unchanged processor/chain/WASM memory."
        ),
        "windows": (
            "make -s test-wasapi-preset-graph-processor passes 1/1 with zero "
            "callback allocations and 0.009% p95 of a 2.667 ms deadline; "
            "make -s test-windows-preset-host passes the MinGW build and Wine "
            "CLI smoke. Physical WASAPI playback remains untested."
        ),
        "float32_boundaries": (
            "No sample-format or host path changed. Endpoint PCM is decoded "
            "once before the shared Float32 chain and encoded once after its "
            "final stage; effects perform no inter-stage ADC/DAC or PCM "
            "conversion."
        ),
        "performance_and_memory": (
            "The comparison control adds no processor, per-block work, "
            "callback allocation, fixed latency, buffer, or DSP state: 0% "
            "incremental DSP load. Existing Clean Boost state is 48 B native "
            "and 36 B in the browser. Browser selection leaves the effect, "
            "102,859,676 B chain, and 120,848,384 B WASM memory unchanged. The "
            "existing processor's latest Linux p50/p95 is 0.0060/0.0064% of a "
            "2.667 ms callback; this UI-only change does not rerun DSP."
        ),
        "documentation": (
            "make -s test-docs verifies 326 source requirements / 354 tracked "
            "rows. make -s research-verify verifies 296 earlier completed / "
            "19 queued checkpoints before this record; JSON and git diff "
            "checks pass."
        ),
    },
    "remaining": [
        "Human listening, physical Windows/Android/Linux playback, and sustained target-device timing remain manual.",
        "The pinned AGPL-3.0-only license does not separately classify these numeric vectors; no ToneGrid code or preset file is copied, and no DSP or sound parity is claimed.",
        "Continue the independent post-chain output-DSP, tuner, app-workflow, and optional integration items; preserve all research cursors and the separate NAM asset licensing work.",
    ],
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "Gain values are source-derived comparison data from the pinned "
        "snapshot. The project selector, parameter routing, persistence, and "
        "audio transition are independently implemented. Numeric-vector "
        "licensing is not separately classified by the pinned license. No "
        "ToneGrid code, preset file, NAM capture, or media is copied or "
        "bundled; no DSP, control, latency, or sound parity is claimed."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"The Clean Boost gain comparison is published in {IMPLEMENTATION_COMMIT} "
        "on upstream main. Native and browser/WASM tests, browser scene/native-v2 "
        "restore, Windows preset-host smoke, graph continuity, boundary, docs, "
        "and research-ledger checks pass; physical playback and listening remain "
        "open."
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
        GRAPHIC_EQ_SEED,
    )
    records = completed_records(state)
    for seed in seeds:
        matches = [record for record in records if record.get("name") == seed.get("name")]
        if len(matches) != 1 or matches[0] != seed:
            raise ValueError(f"expected unchanged historical record: {seed['name']}")


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [record for record in completed_records(state) if record.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid Clean Boost records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing ToneGrid Clean Boost record differs; inspect it")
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
        raise ValueError("ToneGrid Clean Boost checkpoint has not been applied")
    print(
        "Verified ToneGrid Clean Boost research checkpoint; "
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
        print("ToneGrid Clean Boost is already recorded; no state changed.")
        return 0
    updated = build_updated_text(original)
    if args.action == "plan":
        print(f"verified published implementation: {IMPLEMENTATION_COMMIT}")
        print("will prepend one Clean Boost result and preserve history, cursors, and queues")
    else:
        write_atomic(STATE_PATH, updated)
        print(f"Recorded {NAME}; prior records and independent queues are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
