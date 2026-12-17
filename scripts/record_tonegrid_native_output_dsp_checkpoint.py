#!/usr/bin/env python3
"""Record the published native ToneGrid-style output DSP route."""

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
DATE = "2026-12-17"
NAME = "ToneGrid native post-chain output modulation and delay route"
IMPLEMENTATION_COMMIT = "8bbc4220f988817cf068e23acf8af5b96ecd53ea"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
SOURCE_URLS = [
    f"{SOURCE_BASE}/Source/OutputDspParameters.h",
    f"{SOURCE_BASE}/Source/OutputDspState.h",
    f"{SOURCE_BASE}/Source/OutputDspNodes.h",
    f"{SOURCE_BASE}/Source/Effects/Modulation/ModProcessor.h",
    f"{SOURCE_BASE}/Source/Effects/Delay/DigitalDelay.h",
    f"{SOURCE_BASE}/Source/Effects/Pedalboard/PedalBoard.h",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Native Release measurements used an AMD Ryzen 9 5950X, GCC 13.3.0, "
        "48 kHz stereo, 128-frame callbacks, and the local prerecorded "
        "Guitar-TECHS stereo DI. No physical endpoint or pedal was tested."
    ),
    "feature": (
        "Add separately saved, default-off post-chain modulation and digital "
        "delay routes outside the 13 serial pedal stages and picker. Reuse the "
        "existing float DSP processors with route-specific normalized controls."
    ),
    "category": "source-inspired post-chain DSP / modulation and delay",
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "documented_controls": {
        "modulation": {
            "types": ["Chorus", "Tremolo", "Phaser", "Flanger"],
            "rate_hz": {"minimum": 0.05, "maximum": 10.0},
            "depth_percent": {"minimum": 0, "maximum": 100},
            "level_percent": {"minimum": 0, "maximum": 100},
            "initial_values_rate_depth_level": {
                "Chorus": [1.0, 35, 35],
                "Tremolo": [4.0, 55, 100],
                "Phaser": [0.6, 55, 65],
                "Flanger": [0.25, 35, 35],
            },
        },
        "digital_delay": {
            "time_ms": [1, 2000],
            "feedback_percent": [0, 95],
            "mix_percent": [0, 100],
            "initial_values_time_feedback_mix": [320, 25, 18],
        },
        "qualification": (
            "The controls are checked against the pinned source snapshot; "
            "processor mapping and runtime behavior are project-authored."
        ),
    },
    "project_controls": (
        "Native preset v3 stores output_dsp at preset level and supports an "
        "optional complete scene override. Both route enable flags default "
        "off. The order is modulation then Delay. The prepared full graph "
        "switches over 256 frames and drains outgoing delay tails under the "
        "existing bound. Existing in-chain Chorus/Flanger/Phaser retain their "
        "8 Hz ceiling; only this separate route opts into 10 Hz. Older native "
        "preset versions migrate with the routes disabled. This adds no picker "
        "entry or serial stage."
    ),
    "verification": {
        "native": (
            "make -s test-preset-document and make -s test-preset-graph-runtime "
            "pass, including v1/v2 migration, strict v3 validation, prepared "
            "scene/preset replacement, modulation and Delay Off→On/On→Off "
            "transitions, audible output, bounded sample steps, tail drain, "
            "and zero callback allocations. Focused Chorus, Flanger, and "
            "Phaser regressions pass."
        ),
        "portable_hosts": (
            "make -s test-wasapi-preset-graph-processor, "
            "make -s test-linux-jack-preset-graph, and "
            "make -s test-android-audio-boundary pass. Windows MinGW build and "
            "Wine CLI smoke pass through make -s test-windows-preset-host. "
            "These are automated host/boundary checks, not physical playback."
        ),
        "browser_wasm": (
            "Browser/WASM controls, browser scene persistence, and native-v3 "
            "browser import are a separate unfinished checkpoint at this "
            "record's implementation revision."
        ),
        "performance_and_memory": (
            "One Ryzen 9 5950X GCC 13.3.0 Release run used 2,000 warm-ups and "
            "20,000 measured calls per route at 48 kHz stereo/128 frames "
            "(2.6667 ms budget). Processor-call p95 uses 0.06413–0.09229% "
            "for individual modulation, 0.13275% for Delay, and "
            "0.16988–0.19875% for modulation plus Delay. All profiles have "
            "0/20,000 deadline misses and zero operator-new allocations. State "
            "is 112 B disabled, 35,024 B Chorus, 272 B Tremolo, 472 B Phaser, "
            "5,016 B Flanger, and 768,944 B Delay. The two-route graph switch "
            "uses 805,277 B active plus 770,733 B pending (1,579,314 B total), "
            "1,572,936 B over the disabled-route transition. The profile is "
            "processor-only, not whole-app or target-device DSP."
        ),
        "audio_boundary": (
            "WASAPI decodes endpoint PCM once at capture, keeps the graph "
            "Float32 between effects, and encodes once at final render. The "
            "route performs no per-effect ADC/DAC or PCM conversion."
        ),
        "documentation": (
            "PRESET_FORMAT.md documents the native v3 fields and migration; "
            "LATENCY_AND_QUALITY.md records complete percentiles, memory, and "
            "host-load context. make -s test-docs passed 326 source "
            "requirements / 354 tracked rows."
        ),
    },
    "remaining": [
        "Complete browser/WASM controls, scene schema migration, and native-v3 preset import/apply with local prerecorded guitar, no-gap switching, stable memory, and callback-allocation checks.",
        "Repeat performance measurements on a quiet host and on sustained physical Android, Windows, and Linux audio devices; physical playback and listening remain manual.",
        "No ToneGrid code, presets, captures, or other content assets are copied; numeric similarity does not establish DSP, sound, or device parity.",
    ],
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "This is an independently implemented, source-referenced control "
        "comparison. It does not claim ToneGrid DSP, settings beyond the "
        "recorded control values, sound parity, or target-device performance. "
        "Browser/WASM integration remains open at this checkpoint."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Native implementation {IMPLEMENTATION_COMMIT} is published and "
        "verified on upstream main. Native, Linux, Android boundary, Windows "
        "MinGW/Wine, documentation, transition, memory, and processor-budget "
        "checks pass. Browser/WASM and physical-device verification remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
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


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def matching_record(state: dict[str, object]) -> bool:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid native output DSP records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing ToneGrid native output DSP record differs; inspect it")
    return True


def build_updated_text(original: str) -> str:
    state = json.loads(original)
    validate_guard_state(state)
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
    validate_guard_state(parsed)
    if not matching_record(parsed):
        raise ValueError("new ToneGrid native output DSP record failed validation")
    return updated


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()

    require_published_implementation()
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    validate_guard_state(state)
    if args.action == "verify":
        if not matching_record(state):
            raise ValueError("ToneGrid native output DSP checkpoint is not recorded")
        print(
            "Verified ToneGrid native output DSP checkpoint; "
            f"completed={len(records(state))}, queue={len(state['next_research'])}, "
            "independent cursors preserved."
        )
        return 0

    updated = build_updated_text(original)
    if updated == original:
        print("ToneGrid native output DSP checkpoint is already recorded; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will append one native output-DSP checkpoint "
            f"({len(records(state))} -> {len(records(json.loads(updated)))} completed)"
        )
        print("prior records, current/latest checkpoint, both cursors, and all queued items are preserved")
    else:
        write_atomic(STATE_PATH, updated)
        print(f"Recorded published ToneGrid native output DSP commit {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
