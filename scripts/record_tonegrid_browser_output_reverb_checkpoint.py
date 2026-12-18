#!/usr/bin/env python3
"""Record the published ToneGrid-inspired browser output-reverb route."""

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


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-18"
NAME = "ToneGrid browser/WASM separate Dattorro output-reverb route"
IMPLEMENTATION_COMMIT = "55c9069962fbd28200574b2a822756567ca8069e"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
SOURCE_URLS = [
    f"{SOURCE_BASE}/Source/OutputDspParameters.h",
    f"{SOURCE_BASE}/Source/OutputDspState.h",
    f"{SOURCE_BASE}/Source/OutputDspNodes.h",
    f"{SOURCE_BASE}/Source/Effects/Reverb/ReverbParameters.h",
    f"{SOURCE_BASE}/Source/Effects/Reverb/DattorroReverbCore.h",
    f"{SOURCE_BASE}/Source/Effects/Reverb/ReverbProcessor.cpp",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "HeadlessChrome 151 with the existing local prerecorded Guitar-TECHS "
        "stereo DI; native processor timing on Ryzen 9 5950X, GCC 13.3.0, "
        "CMake Release. No physical audio device was tested."
    ),
    "feature": (
        "Persist and apply the separate default-off Dattorro Room/Plate/Large "
        "post-chain output route in browser/WASM and accept native preset v4 "
        "on the existing AudioWorklet chain, outside the 13 serial pedal slots."
    ),
    "category": "source-inspired browser/WASM output DSP and preset integration",
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "project_controls": {
        "native_preset_schema": 4,
        "browser_scene_schema": 11,
        "native_preset_import_versions": [2, 3, 4],
        "legacy_browser_schemas": [1, 10],
        "transition_frames": 256,
        "default_enabled": False,
        "modes": ["room", "plate", "large"],
        "time_seconds": [0.2, 10.0],
        "predelay_ms": [0, 100],
        "color_percent": [0, 100],
        "mix_percent": [0, 100],
        "initial_values": {
            "mode": "room",
            "time_seconds": 1.5,
            "predelay_ms": 12,
            "color_percent": 40,
            "mix_percent": 15,
        },
        "qualification": (
            "Controls are project-authored and source-referenced. The route "
            "does not claim ToneGrid DSP, topology, or sound parity."
        ),
    },
    "verification": {
        "browser_playback_and_switching": (
            "make -s web-test-effect-switch-continuity-cached passes HeadlessChrome "
            "151 with the local Guitar-TECHS stereo DI. Native-v4 preset import "
            "and schema-v11 scene settings enable and bypass Plate on the same "
            "worklet. Both transitions span 256 frames: enable maximum adjacent "
            "step 0.007376 / limit 0.027376; bypass 0.008036 / limit 0.028036. "
            "On-versus-bypass captured output difference RMS is 0.090747. No "
            "silent transition blocks or worklet restart were observed."
        ),
        "schema_and_sharing": (
            "make -s web-test-scene-share, web-test-preset-share, "
            "web-test-preset-library, and web-test-diagnostics pass. Scene v1-v10 "
            "migrations default output reverb off; future fields reject under "
            "legacy schemas before state mutation. v4 preset sharing and local "
            "library validation preserve the typed route."
        ),
        "memory": (
            "During browser switching, output-DSP memory stays 973892 B, chain "
            "memory 103834224 B, and WASM memory 120848384 B. Dattorro state "
            "contributes 165004 B; no chain-sized audio buffer is added."
        ),
        "native_processor_cpu": (
            "Repeat Ryzen 9 5950X Release benchmark at 48 kHz stereo/128 frames "
            "(2.6667 ms budget, 2000 warm-up and 20000 measured callbacks): "
            "Room/Plate/Large processor-only p95 0.95291%/1.04404%/1.15429%, "
            "0/20000 deadline misses and zero processing allocations. Maximum "
            "samples 25.28243%/7.68319%/10.19201% are isolated desktop outliers. "
            "Browser callback CPU remains unmeasured."
        ),
        "audio_boundary": (
            "The browser AudioWorklet stays Float32. Native hosts decode endpoint "
            "PCM once at capture, retain Float32 through the graph, and encode "
            "once at final render; no effect performs per-stage ADC/DAC or PCM "
            "conversion."
        ),
        "documentation": (
            "README.md, IMPLEMENTATION_CHECKLIST.md, and LATENCY_AND_QUALITY.md "
            "record schema migration, control defaults, no-gap tests, CPU and "
            "memory evidence, and remaining route/platform limits. make -s "
            "test-docs verifies 326 source requirements / 354 tracked rows."
        ),
    },
    "remaining": [
        "Browser callback CPU profiling and human reverb-quality listening remain unmeasured.",
        "Separate Spring, Tone Tilt, and ADT output placements plus Android full-graph integration remain open.",
        "Sustained physical Android, Windows, and Linux endpoint playback and target-device timing remain manual.",
        "No ToneGrid source code or third-party assets were copied; DSP and sound parity are not claimed.",
    ],
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "This is an independently authored C++/WASM route guided by the pinned "
        "ToneGrid source behavior. Room/Plate/Large mode availability and control "
        "similarity do not establish source-code, DSP, or audio parity."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Browser/WASM output-reverb schema-v11 and native-v4 import/apply are "
        f"published in {IMPLEMENTATION_COMMIT} on upstream main. Automated "
        "local-guitar playback, schema migration, and no-gap switching pass; "
        "manual listening, device timing, and the listed separate output routes "
        "remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def completed(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def validate_state(state: dict[str, object]) -> None:
    validate_guard_state(state)
    roadmap = [
        row for row in completed(state)
        if row.get("name") == "ToneGrid full-source feature adoption roadmap"
    ]
    if len(roadmap) != 1:
        raise ValueError("expected exactly one ToneGrid adoption roadmap")
    inventory = roadmap[0].get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("tree") != SOURCE_TREE:
        raise ValueError("pinned ToneGrid tree changed; inspect before recording")


def matching_record(state: dict[str, object]) -> bool:
    matches = [row for row in completed(state) if row.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser output-reverb records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing browser output-reverb record differs")
    return True


def build_updated_text(original: str) -> str:
    state = json.loads(original)
    validate_state(state)
    if matching_record(state):
        return original
    opening, closing = find_array_bounds(original, "completed_checkpoints")
    insertion = "\n" + textwrap.indent(
        json.dumps(RECORD, ensure_ascii=False, indent=2), "    "
    )
    if original[opening + 1:closing].strip():
        insertion += ","
    updated = original[:opening + 1] + insertion + original[opening + 1:]
    updated, count = re.subn(
        r'(?m)^(  "updated"\s*:\s*)"[^"]*"',
        rf'\g<1>"{DATE}"',
        updated,
        count=1,
    )
    if count != 1:
        raise ValueError("top-level updated field was not found exactly once")
    parsed = json.loads(updated)
    validate_state(parsed)
    if not matching_record(parsed):
        raise ValueError("browser output-reverb record failed validation")
    return updated


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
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
    require_published_implementation()
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    validate_state(state)
    if args.action == "verify":
        if not matching_record(state):
            raise ValueError("browser output-reverb checkpoint is not recorded")
        print(
            "Verified ToneGrid browser output-reverb checkpoint; "
            f"completed={len(completed(state))}, queue={len(state['next_research'])}, "
            "independent cursors preserved."
        )
        return 0
    updated = build_updated_text(original)
    if updated == original:
        print("ToneGrid browser output-reverb checkpoint is already recorded.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one checkpoint ({len(completed(state))} -> "
            f"{len(completed(json.loads(updated)))} completed)"
        )
        print("will preserve the ToneGrid pin, prior records, Fractal checkpoint, both cursors, and all queued work")
    else:
        write_atomic(STATE_PATH, updated)
        print(f"Recorded browser output-reverb checkpoint {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
