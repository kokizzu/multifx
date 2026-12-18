#!/usr/bin/env python3
"""Record the pinned ToneGrid NAM/output-DSP placement correction."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap

from record_tonegrid_source_crosswalk_checkpoint import (
    SOURCE_REVISION,
    SOURCE_TREE,
    find_array_bounds,
    validate_guard_state,
)
from record_tonegrid_spring_output_checkpoint import object_bounds


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-18"
NAME = "ToneGrid placement audit — per-NAM Tone Tilt and output Stereo Spread"
PROJECT_BASELINE = "087f3c8226f719183a925e042cfa9b5977ca148f"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
SOURCE_FILES = {
    "pedalboard": {
        "path": "Source/Effects/Pedalboard/PedalBoard.h",
        "blob": "810f94b3039804ca0ef2e0da58cece329a126eda",
    },
    "tone_tilt": {
        "path": "Source/Effects/Pedalboard/ToneTilt.h",
        "blob": "b345e53684affcd35ca0a748a0f42c388d91fbd7",
    },
    "output_parameters": {
        "path": "Source/OutputDspParameters.h",
        "blob": "eeb6c4c89566bd7afb6ec5a028a3d7e66307cb71",
    },
    "output_nodes": {
        "path": "Source/OutputDspNodes.h",
        "blob": "1770028585b87147991b29212aa9f6652a4278ce",
    },
    "stereo_spread": {
        "path": "Source/Effects/StereoSpread/StereoSpreadProcessor.h",
        "blob": "58a99001d485d5dbbf98045d51361d18cf583a5c",
    },
}
SOURCE_URLS = [f"{SOURCE_BASE}/{row['path']}" for row in SOURCE_FILES.values()]

SOURCE_PLACEMENT = {
    "tone_tilt": (
        "ToneTilt.h implements a first-order, 1 kHz-prewarped, unit-magnitude tilt. "
        "PedalBoard owns one ToneTilt filter per pedal; processBlock applies the "
        "NAM pedal's tone value to that pedal's NAM output. The value is clamped "
        "to -6..+6 dB and smoothed over 20 ms. Tone Tilt is absent from "
        "OutputDspParameters and OutputDspNodes; it is not a separate post-chain node."
    ),
    "stereo_spread": (
        "Stereo Spread is a separate SpreadNode in OutputDspNodes, configured by "
        "spread fields in OutputDspParameters. Its placement is a post-chain "
        "output route, distinct from a serial picker effect."
    ),
    "pitch_engine": (
        "The mono PitchEngine is a separate pre-pedal path; its oscillator or "
        "transpose role is not another post-chain output node."
    ),
}

PROJECT_MAPPING = {
    "native_schema": 5,
    "browser_scene_schema": 12,
    "tone_tilt": (
        "Multifx has a separately authored serial Tone Tilt picker stage and "
        "persists its single gain value, but does not yet expose a separate "
        "Tone Tilt value on each NAM stage."
    ),
    "stereo_spread": (
        "Multifx has an independently authored serial ADT picker effect, but "
        "does not yet persist it as a separate output route."
    ),
    "switching_and_audio_boundary": (
        "Published graph-switch tests use prepared 256-frame transitions without "
        "silent blocks or worklet restart. The physical input is decoded once, "
        "all effects use the shared Float32 stream, and final output is encoded "
        "once; no effect performs per-pedal ADC/DAC or integer/float conversion."
    ),
}

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source commit {SOURCE_REVISION}, tree {SOURCE_TREE}; "
        f"Multifx source baseline {PROJECT_BASELINE} on main."
    ),
    "feature": (
        "Correct the source-to-project placement crosswalk for Tone Tilt and "
        "Stereo Spread before implementing the remaining ToneGrid-inspired "
        "per-NAM and output-route work."
    ),
    "category": "source audit / NAM and output-DSP placement",
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "source_files": SOURCE_FILES,
    "source_placement": SOURCE_PLACEMENT,
    "project_mapping": PROJECT_MAPPING,
    "verification": (
        "Read-only review of the exact pinned source files and their blob IDs; "
        "crosswalk, schema-version, and ledger guard tests are required before "
        "publication. No ToneGrid source/assets are copied or downloaded."
    ),
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "remaining": [
        "Represent Tone Tilt as a per-NAM-stage value and apply it after each corresponding NAM capture, with safe defaults, persistence, no callback allocation, and measured CPU/memory.",
        "Implement ADT Stereo Spread as a separately persisted output node, preserving prepared tail-aware no-gap transitions and measuring CPU/memory.",
        "Integrate the supported complete output graph on Android; physical device playback and listening remain manual.",
    ],
    "qualification": (
        "ToneGrid application code is AGPL-3.0-only. This is a read-only source "
        "placement audit; no ToneGrid code or assets were copied. Existing "
        "Multifx Tone Tilt/ADT stages are independent implementations and do "
        "not imply algorithm, control, or sound parity."
    ),
    "status": (
        "Source placements and the project mapping are corrected in the current "
        "crosswalk. Per-NAM Tone Tilt, separate ADT output routing, and Android "
        "full-graph integration remain open; switching and endpoint conversion "
        "requirements remain explicit."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [
        row for row in records(state)
        if row.get("name") == "ToneGrid full-source feature adoption roadmap"
    ]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid adoption roadmap")
    row = matches[0]
    inventory = row.get("source_inventory")
    gap = row.get("separate_postchain_output_gap")
    if not isinstance(inventory, dict) or inventory.get("tree") != SOURCE_TREE:
        raise ValueError("pinned ToneGrid source tree changed; inspect before applying")
    if not isinstance(gap, dict) or gap.get("status") != "tracked_open":
        raise ValueError("expected the existing tracked-open output-DSP gap")
    if not isinstance(gap.get("spring_checkpoint"), dict):
        raise ValueError("published Spring output checkpoint is missing")
    return row


def updated_gap(old: dict[str, object]) -> dict[str, object]:
    gap = dict(old)
    gap["current_multifx"] = (
        "Native preset v5 and browser scene schema v12 persist separate default-off "
        "modulation, delay, Dattorro Room/Plate/Large, and Spring output routes. "
        "ToneGrid's source Tone Tilt is a per-NAM-pedal filter, while its Stereo "
        "Spread is a separate OutputDsp node; Multifx's existing Tone Tilt/ADT "
        "serial picker effects do not provide either placement. Prepared graph "
        "switches retain the tested 256-frame no-gap transition. The physical "
        "input is decoded once, the chain stays Float32, and final output is "
        "encoded once."
    )
    gap["gap"] = (
        "Implement a per-NAM Tone Tilt setting and a separate ADT Stereo Spread "
        "output route, then integrate the supported full output graph on Android. "
        "Browser callback CPU, physical endpoint behavior, listening, and "
        "target-device timing remain unmeasured."
    )
    gap["placement_audit"] = {
        "date": DATE,
        "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
        "source_files": SOURCE_FILES,
        "source_placement": SOURCE_PLACEMENT,
        "project_mapping": PROJECT_MAPPING,
        "remaining": RECORD["remaining"],
    }
    return gap


def matching_record(state: dict[str, object]) -> bool:
    matches = [row for row in records(state) if row.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid placement audit records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing ToneGrid placement audit record differs")
    return True


def validate_updated(state: dict[str, object]) -> None:
    validate_guard_state(state)
    row = roadmap(state)
    gap = row["separate_postchain_output_gap"]
    if not isinstance(gap, dict):
        raise ValueError("output-DSP gap record is malformed")
    if gap.get("placement_audit") != {
        "date": DATE,
        "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
        "source_files": SOURCE_FILES,
        "source_placement": SOURCE_PLACEMENT,
        "project_mapping": PROJECT_MAPPING,
        "remaining": RECORD["remaining"],
    }:
        raise ValueError("placement audit evidence is missing or differs")
    if "per-NAM Tone Tilt" not in str(gap.get("gap")):
        raise ValueError("per-NAM Tone Tilt gap is missing")
    if "separate ADT Stereo Spread" not in str(gap.get("gap")):
        raise ValueError("separate ADT output gap is missing")
    if not matching_record(state):
        raise ValueError("ToneGrid placement audit history record is missing")


def build_updated_text(original: str) -> str:
    state = json.loads(original)
    validate_guard_state(state)
    row = roadmap(state)
    old_gap = row["separate_postchain_output_gap"]
    if not isinstance(old_gap, dict):
        raise ValueError("output-DSP gap record is malformed")
    new_gap = updated_gap(old_gap)
    if matching_record(state) and old_gap == new_gap:
        validate_updated(state)
        return original

    opening, closing, indent = object_bounds(original, "separate_postchain_output_gap")
    replacement_lines = json.dumps(new_gap, ensure_ascii=False, indent=2).splitlines()
    replacement = replacement_lines[0] + "\n" + "\n".join(
        indent + line for line in replacement_lines[1:]
    )
    updated = original[:opening] + replacement + original[closing:]
    parsed = json.loads(updated)
    validate_guard_state(parsed)
    if not matching_record(parsed):
        array_opening, _ = find_array_bounds(updated, "completed_checkpoints")
        closing_bracket = find_array_bounds(updated, "completed_checkpoints")[1]
        inner = updated[array_opening + 1:closing_bracket]
        record_json = textwrap.indent(json.dumps(RECORD, ensure_ascii=False, indent=2), "    ")
        insertion = "\n" + record_json
        if inner.strip():
            insertion += ","
        updated = updated[:array_opening + 1] + insertion + updated[array_opening + 1:]

    updated, count = re.subn(
        r'(?m)^(  "updated"\s*:\s*)"[^"]*"',
        rf'\g<1>"{DATE}"', updated, count=1,
    )
    if count != 1:
        raise ValueError("top-level updated date was not found exactly once")
    validate_updated(json.loads(updated))
    return updated


def require_synced_primary() -> None:
    if git("branch", "--show-current") != "main":
        raise ValueError("expected the verified primary branch main")
    if git("rev-parse", "HEAD") != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and fast-forward origin/main before applying this ledger")
    if git("rev-parse", "HEAD") != git("rev-parse", "origin/main"):
        raise ValueError("origin/main differs from the fetched primary branch")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", PROJECT_BASELINE, "HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def write_atomic(path: Path, content: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(content)
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_synced_primary()
    original = STATE_PATH.read_text(encoding="utf-8")
    updated = build_updated_text(original)
    if args.action == "verify":
        if updated != original:
            raise ValueError("ToneGrid placement audit is not applied")
        print("Verified pinned ToneGrid per-NAM Tone Tilt and Stereo Spread placement audit.")
    elif args.action == "plan":
        if updated == original:
            print("ToneGrid placement audit is already recorded; no state change planned.")
        else:
            print("Will update only the ToneGrid roadmap placement gap and prepend one audit record.")
    else:
        if updated == original:
            print("ToneGrid placement audit is already recorded; no state changed.")
        else:
            write_atomic(STATE_PATH, updated)
            print("Recorded ToneGrid per-NAM Tone Tilt and Stereo Spread placement audit.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
