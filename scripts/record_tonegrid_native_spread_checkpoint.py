#!/usr/bin/env python3
"""Record the published native ToneGrid-style ADT Stereo Spread route."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap

from record_tonegrid_placement_audit_checkpoint import SOURCE_FILES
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
NAME = "ToneGrid native ADT Stereo Spread output route"
IMPLEMENTATION_COMMIT = "74e608319c91032c69775babbae9bdf113b23771"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
SOURCE_URLS = [
    f"{SOURCE_BASE}/Source/OutputDspParameters.h",
    f"{SOURCE_BASE}/Source/OutputDspNodes.h",
    f"{SOURCE_BASE}/Source/Effects/StereoSpread/StereoSpreadProcessor.h",
    f"{SOURCE_BASE}/Source/Effects/Pedalboard/PedalBoard.h",
    f"{SOURCE_BASE}/LICENSING.md",
]

VERIFICATION = {
    "native": (
        "make -s test-preset-document and test-preset-graph-runtime pass. Native "
        "preset v6 round-trips root and scene Spread settings; v1-v5 preserve "
        "prior settings with Spread off, and v5 rejects the v6 Spread field. "
        "The local prerecorded Guitar-TECHS stereo DI graph test verifies finite "
        "processing, zero callback allocations, both 128-frame crossfade blocks "
        "audible, bounded transition sample steps, audible outgoing tail, exact "
        "tail-bound acceptance, and rejection one frame below the bound."
    ),
    "portable_hosts": (
        "make -s test-wasapi-preset-graph-processor, "
        "test-linux-jack-preset-graph, and test-android-audio-boundary pass; "
        "Android boundary tests pass 8/8. make -s test-windows-preset-host "
        "passes the MinGW/Wine CLI smoke and make -s windows-cross-build passes. "
        "These are portable host/boundary checks, not physical Android or Windows "
        "device playback."
    ),
    "performance_and_memory": (
        "AMD Ryzen 9 5950X, GCC 13.3.0 Release, 48 kHz stereo, 128-frame "
        "callbacks (2.6667 ms budget), 2,000 warm-up and 20,000 measured calls "
        "on the local prerecorded Guitar-TECHS DI. ADT Spread processor-only "
        "average/p50/p95/p99/p99.9/max is 0.34071/0.34687/0.36154/0.43312/"
        "0.63041/2.10795% of budget; there are 0/20,000 deadline misses and "
        "zero process allocations. Enabled state is 5,520 B (5,336 B above the "
        "184 B disabled processor). The prepared two-graph transition adds "
        "10,672 B. This is one desktop processor-call run, not whole-graph or "
        "target-device performance."
    ),
    "audio_boundary": (
        "The input ADC and endpoint decoder run once at capture; every pedal and "
        "output processor shares the existing Float32 stream; the final render "
        "encoder and physical output DAC run once at the output boundary. Effect "
        "and preset switches keep the live stream and use a prepared 256-frame "
        "crossfade. No per-effect ADC/DAC or integer/float conversion is added."
    ),
    "documentation": (
        "PRESET_FORMAT.md records native schema v6 and v1-v5 migration; "
        "README.md and IMPLEMENTATION_CHECKLIST.md distinguish native support "
        "from the still-open browser and Android routes. "
        "make -s test-docs, make -s research-verify, jq empty research-state.json, "
        "and git diff --check pass."
    ),
}

REMAINING = [
    "Add the separate Stereo Spread output route to browser/WASM controls and scene schema, then support native-v6 import/share with local prerecorded-guitar, migration, no-gap, memory, and allocation tests.",
    "Implement per-NAM Tone Tilt and integrate the supported complete output graph on Android; full app/SDK/device behavior remains unverified.",
    "Measure browser callback CPU and repeat native/host performance on quiet and physical target devices; physical playback and human listening remain manual.",
    "ToneGrid application code is AGPL-3.0-only; no source code or content assets were copied. The project-authored route does not claim algorithm, settings beyond documented source evidence, control, or sound parity.",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Native Release benchmark on AMD Ryzen 9 5950X, GCC 13.3.0, 48 kHz "
        "stereo/128 frames using the local prerecorded Guitar-TECHS DI; no "
        "physical endpoint or ToneGrid product was tested."
    ),
    "feature": (
        "Add project-authored ADT Stereo Spread as a separate default-off, "
        "stereo-only native output route after the serial pedal graph, persist "
        "it at preset and scene level, and include its tail in prepared graph "
        "switching."
    ),
    "category": "source-inspired separate post-chain output DSP",
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "source_files": SOURCE_FILES,
    "project_controls": {
        "native_schema": 6,
        "browser_scene_schema": 12,
        "legacy_migration": "Native v1-v5 migrate with Spread disabled; a v5 document containing the v6 field is rejected.",
        "default_and_layout": "Disabled by default; requires stereo routing.",
        "settings": {
            "offset_ms": {"range": [-24, 24], "default": 15},
            "wobble_percent": {"range": [0, 100], "default": 25},
            "crossover_hz": {"range": [32.5, 520], "default": 130},
            "mix_percent": {"range": [0, 100], "default": 100},
            "wobble_enabled": True,
            "crossover_enabled": True,
            "diffuse_enabled": True,
        },
        "tail_bound": "75.2 ms maximum lead at 48 kHz: 24 ms offset + 1.2 ms wobble + 50 ms diffuser allowance, followed by the quiet window and final 256-frame ramp.",
        "switching": "Prepared off callback and applied by a 256-frame old/new graph crossfade; outgoing Spread remains audible during the bounded tail drain.",
    },
    "verification": VERIFICATION,
    "remaining": REMAINING,
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "qualification": (
        "ToneGrid application code is AGPL-3.0-only and its content has separate "
        "rights. Multifx reuses its independently authored Enhancer processor "
        "in ADT Spread mode; these project-authored controls and implementation "
        "do not claim ToneGrid code, algorithm, DSP, control, or sound parity. "
        "No ToneGrid source or assets were copied or linked."
    ),
    "status": (
        f"Native preset-v6 Stereo Spread implementation {IMPLEMENTATION_COMMIT} "
        "is published and verified on upstream main. Native, WASAPI, Linux, "
        "Android boundary, Windows cross-build/CLI, schema, continuity, tail, "
        "CPU/memory, documentation, and ledger guard checks pass. Browser/WASM "
        "persistence/import, per-NAM Tone Tilt, full Android graph integration, "
        "and physical-device checks remain open."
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
        raise ValueError("expected exactly one existing ToneGrid roadmap")
    row = matches[0]
    inventory = row.get("source_inventory")
    gap = row.get("separate_postchain_output_gap")
    if not isinstance(inventory, dict) or inventory.get("tree") != SOURCE_TREE:
        raise ValueError("pinned ToneGrid source tree changed; inspect before recording")
    if not isinstance(gap, dict) or gap.get("status") != "tracked_open":
        raise ValueError("expected the existing tracked-open output-DSP roadmap gap")
    if not all(isinstance(gap.get(key), dict) for key in (
        "native_dattorro_checkpoint", "spring_checkpoint", "placement_audit"
    )):
        raise ValueError("prior output-route and placement records must be preserved")
    return row


def checkpoint() -> dict[str, object]:
    return {
        "date": DATE,
        "implementation_commit": IMPLEMENTATION_COMMIT,
        "schema": "Native preset v6; v1-v5 migrate with the newly added Spread route disabled; browser scene schema v12 does not yet persist Spread.",
        "controls_and_tail": RECORD["project_controls"],
        "validation": VERIFICATION["native"] + " " + VERIFICATION["portable_hosts"],
        "performance": VERIFICATION["performance_and_memory"],
        "audio_boundary": VERIFICATION["audio_boundary"],
        "documentation": VERIFICATION["documentation"],
        "remaining": REMAINING,
    }


def updated_gap(old: dict[str, object]) -> dict[str, object]:
    gap = dict(old)
    gap["current_multifx"] = (
        "Native preset v6 now persists default-off modulation, delay, Dattorro "
        "Room/Plate/Large, Spring, and a separate stereo ADT Spread route at "
        "preset and scene level. Browser scene schema v12 still persists the "
        "other route families but not Spread. ToneGrid's source Tone Tilt is "
        "per NAM pedal; Multifx's serial Tone Tilt effect does not yet expose "
        "that separate per-model value. Native, WASAPI, and Linux graph switches "
        "use the prepared 256-frame handoff; both transition blocks are tested "
        "audible on local guitar. The input is decoded once, all effects share "
        "Float32, and output is encoded once at render."
    )
    gap["gap"] = (
        "Add separate Stereo Spread controls and persistence to browser/WASM "
        "scene schema v13 and native-v6 import/share; implement per-NAM Tone "
        "Tilt; then integrate the supported complete output graph on Android. "
        "Browser callback CPU, physical endpoint behavior, listening, and "
        "target-device timing remain unmeasured."
    )
    new_checkpoint = checkpoint()
    old_checkpoint = gap.get("native_spread_checkpoint")
    if old_checkpoint is not None and old_checkpoint != new_checkpoint:
        raise ValueError("existing native Stereo Spread checkpoint differs")
    gap["native_spread_checkpoint"] = new_checkpoint
    return gap


def matching_record(state: dict[str, object]) -> bool:
    matches = [row for row in records(state) if row.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate native Stereo Spread checkpoints found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing native Stereo Spread checkpoint differs")
    return True


def validate_updated(state: dict[str, object]) -> None:
    validate_guard_state(state)
    row = roadmap(state)
    gap = row["separate_postchain_output_gap"]
    if not isinstance(gap, dict) or gap.get("native_spread_checkpoint") != checkpoint():
        raise ValueError("native Stereo Spread roadmap checkpoint is missing or differs")
    if "browser/WASM" not in str(gap.get("gap")) or "per-NAM Tone Tilt" not in str(gap.get("gap")):
        raise ValueError("remaining browser or per-NAM placement work was lost")
    if not matching_record(state):
        raise ValueError("native Stereo Spread history record is missing")


def build_updated_text(original: str) -> str:
    state = json.loads(original)
    validate_guard_state(state)
    row = roadmap(state)
    old_gap = row["separate_postchain_output_gap"]
    if not isinstance(old_gap, dict):
        raise ValueError("separate output-DSP roadmap gap is malformed")
    new_gap = updated_gap(old_gap)
    if matching_record(state) and old_gap == new_gap:
        validate_updated(state)
        return original

    opening, closing, key_indent = object_bounds(original, "separate_postchain_output_gap")
    replacement_lines = json.dumps(new_gap, ensure_ascii=False, indent=2).splitlines()
    replacement = replacement_lines[0] + "\n" + "\n".join(
        key_indent + line for line in replacement_lines[1:]
    )
    updated = original[:opening] + replacement + original[closing:]
    if not matching_record(json.loads(updated)):
        array_opening, array_closing = find_array_bounds(updated, "completed_checkpoints")
        inner = updated[array_opening + 1:array_closing]
        record_json = textwrap.indent(
            json.dumps(RECORD, ensure_ascii=False, indent=2), "    "
        )
        insertion = "\n" + record_json + ("," if inner.strip() else "")
        updated = updated[:array_opening + 1] + insertion + updated[array_opening + 1:]
    updated, count = re.subn(
        r'(?m)^(  "updated"\s*:\s*)"[^"]*"',
        rf'\g<1>"{DATE}"', updated, count=1,
    )
    if count != 1:
        raise ValueError("top-level updated date was not found exactly once")
    validate_updated(json.loads(updated))
    return updated


def require_published_implementation() -> None:
    if git("branch", "--show-current") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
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
    require_published_implementation()
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    validate_guard_state(state)
    roadmap(state)
    if args.action == "verify":
        validate_updated(state)
        print(
            "Verified native ToneGrid Stereo Spread checkpoint; "
            f"completed={len(records(state))}, queue={len(state['next_research'])}, "
            "independent cursors preserved."
        )
        return 0
    updated = build_updated_text(original)
    if updated == original:
        print("Native ToneGrid Stereo Spread checkpoint is already recorded.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will update the output-route roadmap and prepend one record "
            f"({len(records(state))} -> {len(records(json.loads(updated)))} completed)"
        )
        print("will preserve all prior source evidence, independent cursors, and queued research")
    else:
        write_atomic(STATE_PATH, updated)
        print(f"Recorded native ToneGrid Stereo Spread checkpoint {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
