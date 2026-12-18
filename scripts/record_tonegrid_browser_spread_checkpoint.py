#!/usr/bin/env python3
"""Record the published browser/WASM ToneGrid Stereo Spread route safely."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap

from record_tonegrid_native_spread_checkpoint import records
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
NAME = "ToneGrid browser/WASM ADT Stereo Spread output route"
IMPLEMENTATION_COMMIT = "6e96618bf80c72efe4163fb09221c49e80487096"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
SOURCE_URLS = [
    f"{SOURCE_BASE}/Source/OutputDspParameters.h",
    f"{SOURCE_BASE}/Source/OutputDspNodes.h",
    f"{SOURCE_BASE}/Source/Effects/StereoSpread/StereoSpreadProcessor.h",
    f"{SOURCE_BASE}/Source/Effects/Pedalboard/PedalBoard.h",
    f"{SOURCE_BASE}/LICENSING.md",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "HeadlessChrome 151 on the local prerecorded Guitar-TECHS stereo DI; "
        "native timing from the published Ryzen 9 5950X Release run. No "
        "physical endpoint or ToneGrid product was tested."
    ),
    "feature": (
        "Persist and apply project-authored ADT Stereo Spread as a separate "
        "default-off stereo output route in browser/WASM scene schema v13 and "
        "the supported native preset v6 import/share path, outside the serial "
        "effect slots."
    ),
    "category": "source-inspired browser/WASM separate post-chain output DSP",
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "project_controls": {
        "native_preset_schema": 6,
        "browser_scene_schema": 13,
        "native_preset_import_versions": [2, 3, 4, 5, 6],
        "preset_share_envelope_version": 1,
        "preset_share_native_schema_versions": [2, 3, 4, 5, 6],
        "transition_frames": 256,
        "default_enabled": False,
        "stereo_only": True,
        "legacy_migration": (
            "Browser scene schemas v1-v12 migrate with Spread disabled; native "
            "preset v2-v5 retain their prior output settings with Spread "
            "disabled. Native v6 carries the separate route."
        ),
        "settings": {
            "offset_ms": {"range": [-24, 24], "default": 15},
            "wobble_percent": {"range": [0, 100], "default": 25},
            "crossover_hz": {"range": [32.5, 520], "default": 130},
            "mix_percent": {"range": [0, 100], "default": 100},
            "wobble_enabled": True,
            "crossover_enabled": True,
            "diffuse_enabled": True,
        },
        "qualification": (
            "Ranges and defaults are project-authored; they do not assert "
            "unpublished ToneGrid numeric limits or DSP parity."
        ),
    },
    "verification": {
        "browser_playback_and_switching": (
            "make -s web-test-effect-switch-continuity-cached passes in "
            "HeadlessChrome 151 with local prerecorded Guitar-TECHS stereo DI. "
            "Native-v6 import and scene-v13 Spread enable/bypass apply to the "
            "same AudioWorklet. Both prepared 256-frame transitions remain "
            "audible, have no silent blocks or Worklet restart, and preserve "
            "chain and WASM memory."
        ),
        "schema_and_sharing": (
            "make -s web-test-scene-share, web-test-preset-share, "
            "web-test-preset-library, web-test-diagnostics, and test-docs pass. "
            "The preset-share v1 envelope validates supported native schema "
            "v2-v6; scene v1-v12 migrations leave Spread disabled; malformed "
            "and future-version fields reject before state mutation."
        ),
        "memory": (
            "During local-guitar browser switching, output-DSP memory remains "
            "1,038,532 B, chain memory 103,906,664 B, and WASM memory "
            "120,848,384 B. No second chain-sized audio buffer or Worklet is "
            "created."
        ),
        "performance": (
            "Browser callback CPU could not be measured: HeadlessChrome exposes "
            "only millisecond-resolution timing for this callback, so the value "
            "is unavailable rather than zero. The published native processor "
            "benchmark reports 0.36154% p95 and 2.10795% max of a 2.6667 ms "
            "callback budget, zero allocations, and 0/20,000 deadline misses; "
            "this is not a browser or target-device measurement."
        ),
        "audio_boundary": (
            "Physical analog conversion is confined to the input/output "
            "endpoints; native hosts decode endpoint PCM once at capture, keep "
            "the full pedal and output graph Float32, then encode once after "
            "final processing at render. No effect performs a per-stage PCM "
            "conversion or ADC/DAC. Browser AudioWorklet buffers remain "
            "Float32. Switching retains the live stream and uses a prepared "
            "256-frame handoff."
        ),
        "documentation": (
            "PRESET_FORMAT.md, README.md, and IMPLEMENTATION_CHECKLIST.md state "
            "the scene-v13/native-v6 scope, older-schema migration, project-authored "
            "controls, stable Float32 chain, and remaining per-NAM/Android/manual "
            "work. git diff --check passes."
        ),
    },
    "remaining": [
        "Implement per-NAM Tone Tilt with compatible legacy preset defaults and live parameter updates.",
        "Integrate the supported output graph into an Android app/SDK/device path; the repository currently supplies only portable boundary tests.",
        "Browser callback CPU, physical endpoint timing, sustained target-device performance, and human listening remain unverified.",
        "ToneGrid code is AGPL-3.0-only. No source code or assets were copied; project-authored controls do not establish ToneGrid DSP or sound parity.",
    ],
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "qualification": (
        "This is an independently authored C++/WASM route guided by pinned "
        "source placement and controls. It does not claim ToneGrid code, "
        "algorithm, DSP, or sound parity."
    ),
    "status": (
        f"Browser/WASM scene-v13 Stereo Spread and supported native-v6 "
        f"import/share are published in {IMPLEMENTATION_COMMIT} on upstream "
        "main. Local prerecorded-guitar playback, schema migration, and "
        "gapless switching pass; per-NAM Tone Tilt, Android full-graph "
        "integration, browser CPU measurement, and physical checks remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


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
        raise ValueError("expected the tracked-open ToneGrid output-DSP gap")
    for key in (
        "native_dattorro_checkpoint", "spring_checkpoint", "placement_audit",
        "native_spread_checkpoint",
    ):
        if not isinstance(gap.get(key), dict):
            raise ValueError(f"prior ToneGrid record {key} must be preserved")
    return row


def checkpoint() -> dict[str, object]:
    verification = RECORD["verification"]
    if not isinstance(verification, dict):
        raise ValueError("browser Spread verification is malformed")
    return {
        "date": DATE,
        "implementation_commit": IMPLEMENTATION_COMMIT,
        "schema": RECORD["project_controls"],
        "browser_switching": verification["browser_playback_and_switching"],
        "schema_validation": verification["schema_and_sharing"],
        "memory": verification["memory"],
        "performance": verification["performance"],
        "audio_boundary": verification["audio_boundary"],
        "remaining": RECORD["remaining"],
    }


def matching_record(state: dict[str, object]) -> bool:
    matches = [row for row in records(state) if row.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser Stereo Spread checkpoints found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing browser Stereo Spread checkpoint differs")
    return True


def updated_gap(old: dict[str, object]) -> dict[str, object]:
    gap = dict(old)
    gap["current_multifx"] = (
        "Native preset v6 and browser scene schema v13 now persist a separate "
        "default-off stereo ADT Spread output route at preset/scene level. The "
        "supported native v2-v6 import/share path applies it to the existing "
        "Float32 AudioWorklet chain. Local prerecorded-guitar tests verify "
        "audible prepared 256-frame enable/bypass transitions without a silent "
        "block, Worklet restart, or memory growth. The serial effect chain and "
        "post-chain output DSP retain Float32; native endpoints convert only "
        "at capture and final render. Per-NAM Tone Tilt is still separate and "
        "open; the Android host currently has no app-level full-graph path."
    )
    gap["gap"] = (
        "Implement per-NAM Tone Tilt with legacy defaults and live updates; "
        "integrate the supported complete output graph into an Android app and "
        "verify route/device behavior. Browser callback CPU remains unavailable "
        "at the current timer resolution; physical playback, sustained "
        "target-device timing, and human listening remain manual."
    )
    existing = gap.get("browser_spread_checkpoint")
    new = checkpoint()
    if existing is not None and existing != new:
        raise ValueError("existing browser Stereo Spread checkpoint differs")
    gap["browser_spread_checkpoint"] = new
    return gap


def validate_updated(state: dict[str, object]) -> None:
    validate_guard_state(state)
    row = roadmap(state)
    gap = row["separate_postchain_output_gap"]
    if not isinstance(gap, dict) or gap.get("browser_spread_checkpoint") != checkpoint():
        raise ValueError("browser Stereo Spread roadmap checkpoint is missing or differs")
    if "per-NAM Tone Tilt" not in str(gap.get("gap")) or "Android" not in str(gap.get("gap")):
        raise ValueError("remaining per-NAM or Android work was lost")
    if not matching_record(state):
        raise ValueError("browser Stereo Spread history record is missing")


def build_updated_text(original: str) -> str:
    state = json.loads(original)
    validate_guard_state(state)
    row = roadmap(state)
    old_gap = row.get("separate_postchain_output_gap")
    if not isinstance(old_gap, dict):
        raise ValueError("ToneGrid output-DSP gap is malformed")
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
        record_json = textwrap.indent(json.dumps(RECORD, ensure_ascii=False, indent=2), "    ")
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
    action = parser.parse_args().action
    require_published_implementation()
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    validate_guard_state(state)
    roadmap(state)
    if action == "verify":
        validate_updated(state)
        print(
            "Verified browser ToneGrid Stereo Spread checkpoint; "
            f"completed={len(records(state))}, queue={len(state['next_research'])}, "
            "independent cursors preserved."
        )
        return 0
    updated = build_updated_text(original)
    if updated == original:
        print("Browser ToneGrid Stereo Spread checkpoint is already recorded.")
        return 0
    if action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will update the output-route gap and prepend one record "
            f"({len(records(state))} -> {len(records(json.loads(updated)))} completed)"
        )
        print("will preserve source pin, prior checkpoints, cursors, and queued research")
    else:
        write_atomic(STATE_PATH, updated)
        print(f"Recorded browser ToneGrid Stereo Spread checkpoint {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
