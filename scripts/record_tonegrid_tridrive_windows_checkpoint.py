#!/usr/bin/env python3
"""Record the published ThreeBandDrive Windows live-host route."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

from record_tonegrid_tridrive_core_checkpoint import (
    BROWSER_MBC_REMAINING,
    BROWSER_ROADMAP_ITEM,
    MBC_NAME,
    NEW_MBC_REMAINING as CURRENT_MBC_REMAINING,
    NEW_ROADMAP_ITEM as CURRENT_ROADMAP_ITEM,
    ROADMAP_NAME,
    SOURCE_BASE,
    SOURCE_BRANCH,
    SOURCE_MAIN,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-19"
IMPLEMENTATION_COMMIT = "ce818bf4299500a2cc8a3a4b94f19455b7f96d84"
NAME = "ToneGrid feature/bassv1 TRI-DRIVE Windows live-host route"
STATUS = (
    f"Windows route implementation {IMPLEMENTATION_COMMIT} is published and "
    "its portable parser/processor test and MinGW cross-build pass. Physical "
    "WASAPI playback remains manual."
)
ROADMAP_APPENDIX = (
    " The partial ThreeBandDrive core and Windows WASAPI route are published; "
    "the project uses neutral drive defaults, a prepared 216 B processor, "
    "shared Float32 audio, zero fixed algorithmic latency, zero callback "
    "allocations, and the host's 256-frame wet transition. Browser/WASM "
    "picker and Linux host work remain open; no ToneGrid DSP or sound parity "
    "is claimed."
)
UPDATED_ROADMAP_ITEM = (
    "Continue adapting the unmerged ToneGrid feature/bassv1 head "
    "a148f8d77df108d98e5be14ebc354c0a29e05820. The partial project-authored "
    "ThreeBandDrive core and Windows WASAPI route are published; browser/WASM "
    "picker and Linux live-host integration, richer drive modes, oversampling, "
    "cab/IR, post-EQ, Bass Rack/instrument-mode interaction, TRI-COMP "
    "harmonic/audio filter behavior, and preset/state support remain open. "
    "Implement only verified gaps as independent code with automated tests, "
    "CPU/memory measurements, and gapless switching. This branch is not "
    "shipped on ToneGrid main."
)
UPDATED_MBC_REMAINING = (
    "The partial base-rate ThreeBandDrive core and Windows live-host route "
    "are published; browser picker/WASM and Linux live-host integration, "
    "richer modes, oversampling, cab/IR, post-EQ, and preset/state support "
    "remain open. Bass Rack/instrument mode remains open."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "source_revision": {
        "pinned_main": SOURCE_MAIN,
        "unmerged_feature_bassv1": SOURCE_BRANCH,
        "source_path": "Source/Effects/TriDrive/TriDriveProcessor.h",
    },
    "feature": (
        "Expose the independently authored partial ThreeBandDrive processor "
        "through the Windows WASAPI live host; no ToneGrid source, DSP, or "
        "sound parity."
    ),
    "category": "Windows live-host control / Drive & fuzz",
    "project_implementation": {
        "files": [
            "apps/windows_live_host.cpp",
            "include/tabletfx/audio/wasapi_live_effect_processor.hpp",
            "include/tabletfx/audio/wasapi_live_host_options.hpp",
            "src/audio/wasapi_live_effect_processor.cpp",
            "src/audio/wasapi_live_host_options.cpp",
        ],
        "behavior": (
            "Bounded crossover, Mid/High drive, band level, mute, and solo "
            "controls use safe neutral defaults and prepare DSP state before "
            "callbacks. Bypass/re-enable uses the existing 256-frame wet "
            "transition. Effect state is 216 B."
        ),
        "audio_boundary": (
            "WASAPI decodes endpoint PCM once at capture, shares Float32 "
            "through the effect graph, and encodes once at final output; no "
            "per-effect ADC/DAC or sample-format conversion."
        ),
        "limitations": (
            "Portable tests use local prerecorded guitar DI; physical WASAPI "
            "playback remains untested. The core is base-rate and can alias; "
            "it does not implement ToneGrid's oversampling, NAM-in-band "
            "captures, cabinet/IR, post-EQ, named modes, Bass Rack, or saved "
            "preset state."
        ),
    },
    "verification": {
        "focused_test": (
            "make -s test-windows-three-band-drive passes 1/1 with local "
            "48 kHz stereo Guitar-TECHS DI. It checks defaults and bounds, "
            "wrong-effect rejection, finite/audible output, no silent blocks "
            "around bypass/re-enable, stable effect memory, and zero callback "
            "allocations. The benchmark covers 4,096 callbacks (10.923 seconds "
            "of equivalent audio)."
        ),
        "performance": (
            "Latest Ryzen 9 5950X Release run at 48 kHz stereo/128 frames "
            "(2.6667 ms budget): p50/p95/p99/p99.9/max = "
            "0.121/0.129/0.200/0.344/1.359% of budget; 0/4,096 deadline "
            "misses, zero allocations, 216 B effect state, and zero fixed "
            "algorithmic latency. One desktop run, not a device/whole-chain "
            "guarantee."
        ),
        "windows_cross_build": (
            "make -s windows-cross-build passes with the Windows host and "
            "focused processor test executable; the verified incremental "
            "rerun had no pending build work."
        ),
        "implementation_commit": IMPLEMENTATION_COMMIT,
    },
    "remaining": [
        "Browser/WASM categorized picker integration and local prerecorded-guitar effect-switch continuity remain open.",
        "Linux live-host and saved preset/state integration remain open.",
        "TRI-COMP harmonic modes/audio high-pass, richer TRI-DRIVE modes and oversampling, cabinet/IR, post-EQ, and Bass Rack are separate gaps to assess for CPU, memory, latency, and behavior.",
        "Physical Windows playback and human listening remain manual.",
    ],
    "source_urls": [
        f"{SOURCE_BASE}/blob/{SOURCE_BRANCH}/Source/Effects/TriDrive/TriDriveProcessor.h",
        f"{SOURCE_BASE}/compare/{SOURCE_MAIN}...{SOURCE_BRANCH}",
    ],
    "qualification": (
        "feature/bassv1 is unmerged and not ToneGrid main behavior. This "
        "independent project route copies no source or assets and claims no "
        "ToneGrid algorithm, settings, GUI, DSP, or sound parity. ToneGrid "
        "application code is AGPL-3.0-only."
    ),
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    for ref in ("HEAD", "FETCH_HEAD", "origin/main"):
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, ref],
            cwd=ROOT, check=True, capture_output=True, text=True,
        )
    if git("rev-parse", "HEAD") != git("rev-parse", "origin/main"):
        raise ValueError("synchronize main with origin/main before ledger update")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item queue changed")
    for key in ("current_checkpoint", "latest_audit", "continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    records = source.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must remain a list of objects")
    existing = [item for item in records if item.get("name") == NAME]
    if len(existing) > 1 or (existing and existing[0] != RECORD):
        raise ValueError("Windows checkpoint is duplicated or differs")

    result = copy.deepcopy(source)
    updated_records = result["completed_checkpoints"]
    roadmap = [item for item in updated_records if item.get("name") == ROADMAP_NAME]
    mbc = [item for item in updated_records if item.get("name") == MBC_NAME]
    if len(roadmap) != 1 or len(mbc) != 1:
        raise ValueError("expected unique ToneGrid roadmap and TRI-COMP records")
    roadmap, mbc = roadmap[0], mbc[0]
    remaining = roadmap.get("remaining")
    verification = roadmap.get("verification")
    status = roadmap.get("status")
    if not isinstance(remaining, list) or not isinstance(verification, dict) or not isinstance(status, str):
        raise ValueError("ToneGrid roadmap fields changed shape")
    if CURRENT_ROADMAP_ITEM in remaining:
        if remaining.count(CURRENT_ROADMAP_ITEM) != 1:
            raise ValueError("duplicate old feature/bassv1 roadmap item")
        remaining[remaining.index(CURRENT_ROADMAP_ITEM)] = UPDATED_ROADMAP_ITEM
    elif UPDATED_ROADMAP_ITEM not in remaining:
        if BROWSER_ROADMAP_ITEM not in remaining or remaining.count(BROWSER_ROADMAP_ITEM) != 1:
            raise ValueError("expected feature/bassv1 roadmap item is missing or duplicated")
    elif remaining.count(UPDATED_ROADMAP_ITEM) != 1:
        raise ValueError("duplicate feature/bassv1 roadmap item")
    verification["three_band_drive_windows_host"] = STATUS
    if ROADMAP_APPENDIX.strip() not in status:
        roadmap["status"] = status.rstrip() + ROADMAP_APPENDIX

    mbc_remaining = mbc.get("remaining")
    if not isinstance(mbc_remaining, list):
        raise ValueError("TRI-COMP remaining items changed shape")
    if CURRENT_MBC_REMAINING in mbc_remaining:
        if mbc_remaining.count(CURRENT_MBC_REMAINING) != 1:
            raise ValueError("duplicate old TRI-DRIVE remaining item")
        mbc_remaining[mbc_remaining.index(CURRENT_MBC_REMAINING)] = UPDATED_MBC_REMAINING
    elif UPDATED_MBC_REMAINING not in mbc_remaining:
        if BROWSER_MBC_REMAINING not in mbc_remaining or mbc_remaining.count(BROWSER_MBC_REMAINING) != 1:
            raise ValueError("expected TRI-DRIVE remaining item is missing or duplicated")
    elif mbc_remaining.count(UPDATED_MBC_REMAINING) != 1:
        raise ValueError("duplicate TRI-DRIVE remaining item")

    if not existing:
        updated_records.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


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
    require_published()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if action == "verify":
        if state != updated:
            raise ValueError("Windows host checkpoint is not fully recorded")
        print(f"Verified Windows host checkpoint; completed={len(state['completed_checkpoints'])}, queue=19.")
    elif updated == state:
        print("Windows host checkpoint is already applied.")
    elif action == "plan":
        print(f"will record {NAME}")
        print(f"completed checkpoints: {len(state['completed_checkpoints'])} -> {len(updated['completed_checkpoints'])}")
        print("both independent cursors and all 19 queued research items are preserved")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded {NAME} for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
