#!/usr/bin/env python3
"""Record the published project-authored ThreeBandDrive post-EQ checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from record_tonegrid_tridrive_fir_checkpoint import (
    MBC_NAME,
    MBC_REMAINING as PREVIOUS_MBC_REMAINING,
    NAME as PREVIOUS_NAME,
    ROADMAP_ITEM as PREVIOUS_ROADMAP_ITEM,
    ROADMAP_NAME,
    SOURCE_BRANCH,
    SOURCE_MAIN,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-19"
NAME = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
ROADMAP_ITEM = (
    "The project-authored ThreeBandDrive now has flat-default seven-band "
    "post-EQ controls in native, browser/WASM, and Windows startup paths. "
    "The fixed-center 80/180/400/800/1600/3000/5000 Hz peaking filters are "
    "bounded to ±12 dB, smoothed over 10 ms, and add no fixed latency or "
    "processing allocation. Still pending: bounded IR import and prepared "
    "live replacement, measured FIR-to-Low/dry phase alignment, preset/state "
    "persistence, Linux/Android controls, Bass mode, and Bass Rack macros. "
    "Implement independently and do not claim ToneGrid parity."
)
MBC_REMAINING = (
    "ThreeBandDrive has project-authored Mid/High voices, aligned optional 4x "
    "processing, a native bounded custom FIR core, and a flat-default "
    "seven-band post-EQ exposed in native, browser/WASM, and Windows startup "
    "controls. The EQ is not saved in presets; custom IR import/live "
    "replacement, FIR phase alignment, and Linux/Android routes remain open. "
    "Bass Rack/instrument mode is separate work."
)


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full Git SHA")
    status = (
        f"Project-authored seven-band post-EQ is published in {commit}. It "
        "processes the complete Low+Mid+High sum after the optional Mid/High "
        "cabinet FIR, with fixed 80/180/400/800/1600/3000/5000 Hz centers, "
        "Q=0.707, a flat default, ±12 dB bounds, and 10 ms coefficient "
        "smoothing. Native, HeadlessChrome local-guitar Play, Windows host, "
        "MinGW, docs, and repository checks pass. On Ryzen 9 5950X Release at "
        "48 kHz stereo/128 frames, the EQ-only p95 uses 0.3221% of a 2.667 ms "
        "callback budget; 4x Fuzz/Fizz plus 512-tap FIR and EQ uses 5.7448%. "
        "Both profiles use 8,544 B state with zero processing allocations "
        "and deadline misses. The Windows portable WASAPI test uses 1.657% "
        "p95 with 8,544 B state, 12 frames through the surrounding 4x route, "
        "zero allocations, and 0/4,096 misses. The browser local Guitar-TECHS "
        "DI test has bit-identical neutral output and audible post-EQ change; "
        "its 8,368 B effect state and 103,915,460/120,848,384 B chain/WASM "
        "memory remain stable across switching. Browser callback CPU is "
        "unmeasured. No ToneGrid code/assets or DSP/sound parity are claimed."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "AMD Ryzen 9 5950X Release benchmark, portable WASAPI processor "
            "test, 144-target MinGW cross-build, and HeadlessChrome 151 using "
            "the existing local prerecorded 48 kHz stereo Guitar-TECHS DI. "
            "No physical endpoint or human listening test was performed."
        ),
        "source_revision": {
            "pinned_main": SOURCE_MAIN,
            "unmerged_feature_bassv1": SOURCE_BRANCH,
            "source_path": "Source/Effects/TriDrive/TriDriveProcessor.h",
        },
        "feature": (
            "Add a project-authored seven-band peaking EQ after the complete "
            "ThreeBandDrive band sum, keep every gain flat by default, bound "
            "and smooth updates, and expose supported native/browser/Windows "
            "controls. This is not a ToneGrid port or DSP/sound-parity claim."
        ),
        "category": "Drive & fuzz / TRI-DRIVE-inspired seven-band post-EQ",
        "target_effect": "ThreeBandDrive picker ID 163 / display 164",
        "project_controls": {
            "center_frequencies_hz": [80, 180, 400, 800, 1600, 3000, 5000],
            "filter": "fixed-center peaking biquads; project Q=0.707",
            "gain_range_db": [-12, 12],
            "default": "0 dB on all bands; neutral output",
            "coefficient_smoothing_ms": 10,
            "position": "after the complete Low+Mid+High sum and optional FIR",
            "native_effect_state_bytes": 8544,
            "browser_wasm_effect_state_bytes": 8368,
            "fixed_audio_buffer_bytes": 0,
            "fixed_audio_path_latency_frames": 0,
            "native": "project-authored effect parameters",
            "browser_wasm": "seven categorized picker sliders; not preset-persisted",
            "windows": "WASAPI startup option --three-band-drive-post-eq-db; not preset-persisted",
            "linux_android": "no live-host controls",
        },
        "verification": {
            "native": (
                "make -s test-three-band-drive passes exact flat-default "
                "output after startup, finite/bounded gain sanitization, "
                "frequency-selective response, coefficient smoothing, block "
                "partition invariance, finite output, and zero processing "
                "allocations."
            ),
            "performance": (
                "Ryzen 9 5950X, GCC 13.3.0 Release, 48 kHz stereo/128 frames, "
                "3,000 warm-up and 20,000 measured callbacks per profile; "
                "2.667 ms callback budget. EQ-only p50/p95/p99/p99.9/max "
                "uses 0.3101/0.3221/0.4309/0.6176/1.4348% of budget. "
                "4x Fuzz/Fizz plus 512-tap FIR and EQ uses "
                "4.4761/5.7448/6.5769/8.9200/15.3780%. Both report 8,544 B "
                "state, zero allocations, and 0/20,000 missed deadlines. "
                "These are one-host processor timings, not target-device costs."
            ),
            "windows": (
                "make -s test-windows-three-band-drive passes the portable "
                "WASAPI processor and option bounds. At 48 kHz stereo/128 "
                "frames, p95 is 1.657% and max 3.788% of the 2.6667 ms "
                "callback budget; state is 8,544 B with zero allocations and "
                "0/4,096 misses. make -s windows-cross-build builds all 144 "
                "MinGW targets. This is not physical Windows playback."
            ),
            "browser_wasm": (
                "make -s web-test-three-band-drive passes WASM build and "
                "HeadlessChrome 151 Play on the existing local Guitar-TECHS "
                "stereo DI. Neutral output is bit-identical; post-EQ change "
                "RMS difference is 0.0116606. The 50% 4x block-Mix reference "
                "error is 1.4901161193847656e-8. Switching max adjacent step "
                "is 0.0112507 versus a 0.0255900 limit; there is no Worklet "
                "restart, silent interval, or memory growth. Effect/chain/WASM "
                "memory is 8,368/103,915,460/120,848,384 B. Only three active "
                "callback samples were measurable, below the 64-sample "
                "minimum; browser DSP CPU remains unmeasured."
            ),
            "audio_boundary": (
                "The EQ stays in the shared Float32 chain after one endpoint "
                "input decode; final output is encoded once. No per-effect "
                "ADC/DAC, PCM conversion, added buffer, or fixed latency."
            ),
            "implementation_commit": commit,
        },
        "remaining": [
            "Add bounded mono IR file validation, off-callback preparation, and safe prepared live replacement; preserve the active IR on failed imports.",
            "Measure FIR group delay and phase, then define alignment for Low, block-Mix dry, and bypass paths before treating the cabinet as integrated.",
            "Persist supported ThreeBandDrive mode, FIR, and post-EQ state across native, browser/WASM, Windows, Linux, and Android routes; add supported Linux/Android controls.",
            "Implement project-authored Bass mode and eight Bass Rack macro presets with tested cross-host persistence and measured CPU/memory.",
            "Human listening, physical endpoint playback, and sustained target-device timing remain manual.",
        ],
        "source_urls": [
            f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_BRANCH}/Source/Effects/TriDrive/TriDriveProcessor.h",
            f"https://github.com/gbenselum/tonegrid-source/compare/{SOURCE_MAIN}...{SOURCE_BRANCH}",
        ],
        "qualification": (
            "The source seven-band behavior is documented on the unmerged "
            "ToneGrid feature/bassv1 branch and is not pinned ToneGrid main "
            "behavior. This independently authored filter bank does not "
            "reproduce ToneGrid DSP, implementation, controls, presets, or "
            "sound. ToneGrid application code is AGPL-3.0-only and bundled "
            "content has separate terms; no source code or assets were copied."
        ),
        "implementation_commit": commit,
        "status": status,
    }


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published(commit: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full Git SHA")
    if git_text("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git_text("rev-parse", "HEAD")
    if head != git_text("rev-parse", "origin/main") or head != git_text("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize main with origin/main first")
    for ref in ("HEAD", "FETCH_HEAD", "origin/main"):
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", commit, ref],
            cwd=ROOT, check=True, capture_output=True, text=True,
        )


def unique_record(records: list[dict[str, object]], name: str) -> dict[str, object]:
    matches = [item for item in records if item.get("name") == name]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one checkpoint named {name!r}")
    return matches[0]


def replace_once(items: list[str], previous: str, replacement: str, label: str) -> None:
    if previous in items:
        if items.count(previous) != 1:
            raise ValueError(f"duplicate {label} found")
        items[items.index(previous)] = replacement
    elif replacement not in items or items.count(replacement) != 1:
        raise ValueError(f"expected one previous or current {label}")


def update_state(state: dict[str, object], commit: str) -> dict[str, object]:
    records = state.get("completed_checkpoints")
    active = state.get("active_goal_checkpoints")
    queue = state.get("next_research")
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if (not isinstance(records, list) or not isinstance(active, list) or
            not isinstance(queue, list) or len(queue) != 19 or
            not isinstance(current, dict) or not isinstance(latest, dict)):
        raise ValueError("research checkpoint ledger shape changed")
    if latest.get("name") == NAME:
        verify_state(state, commit)
        return copy.deepcopy(state)
    if current.get("name") != PREVIOUS_NAME or latest.get("name") != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed; reconcile before recording")
    if any(item.get("name") == NAME for item in records + active):
        raise ValueError("duplicate post-EQ checkpoint exists")

    result = copy.deepcopy(state)
    roadmap = unique_record(result["completed_checkpoints"], ROADMAP_NAME)
    roadmap_remaining = roadmap.get("remaining")
    roadmap_verification = roadmap.get("verification")
    roadmap_status = roadmap.get("status")
    if (not isinstance(roadmap_remaining, list) or
            not isinstance(roadmap_verification, dict) or
            not isinstance(roadmap_status, str)):
        raise ValueError("ToneGrid roadmap changed shape")
    replace_once(roadmap_remaining, PREVIOUS_ROADMAP_ITEM, ROADMAP_ITEM,
                 "TRI-DRIVE roadmap item")

    mbc = unique_record(result["completed_checkpoints"], MBC_NAME)
    mbc_remaining = mbc.get("remaining")
    mbc_verification = mbc.get("verification")
    if not isinstance(mbc_remaining, list) or not isinstance(mbc_verification, dict):
        raise ValueError("TRI-COMP checkpoint changed shape")
    replace_once(mbc_remaining, PREVIOUS_MBC_REMAINING, MBC_REMAINING,
                 "TRI-COMP TRI-DRIVE remaining item")

    record = checkpoint(commit)
    roadmap_verification["tri_drive_seven_band_post_eq"] = record["status"]
    mbc_verification["tri_drive_seven_band_post_eq"] = record["status"]
    if record["status"] not in roadmap_status:
        roadmap["status"] = roadmap_status.rstrip() + " " + record["status"]

    result["updated"] = DATE
    result["previous_checkpoint"] = copy.deepcopy(current)
    result["previous_checkpoint_commit"] = commit
    result["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": record["category"],
        "target_effect": record["target_effect"],
        "status": record["status"],
    }
    result["latest_audit"] = copy.deepcopy(record)
    result["completed_checkpoints"].insert(0, copy.deepcopy(record))
    result["active_goal_checkpoints"].insert(0, copy.deepcopy(record))
    return result


def verify_state(state: dict[str, object], commit: str) -> None:
    expected = checkpoint(commit)
    records = state.get("completed_checkpoints")
    active = state.get("active_goal_checkpoints")
    if not isinstance(records, list) or not records or records[0] != expected:
        raise ValueError("completed checkpoint head does not match")
    if not isinstance(active, list) or not active or active[0] != expected:
        raise ValueError("active goal checkpoint head does not match")
    if state.get("latest_audit") != expected:
        raise ValueError("latest_audit does not match the post-EQ checkpoint")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to post-EQ record")
    if state.get("previous_checkpoint_commit") != commit:
        raise ValueError("previous_checkpoint_commit does not match")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    roadmap = unique_record(records, ROADMAP_NAME)
    mbc = unique_record(records, MBC_NAME)
    if ROADMAP_ITEM not in roadmap.get("remaining", []):
        raise ValueError("ToneGrid roadmap does not retain the updated TRI-DRIVE item")
    if MBC_REMAINING not in mbc.get("remaining", []):
        raise ValueError("TRI-COMP checkpoint does not retain the updated TRI-DRIVE item")
    if (roadmap.get("verification", {}).get("tri_drive_seven_band_post_eq") != expected["status"] or
            mbc.get("verification", {}).get("tri_drive_seven_band_post_eq") != expected["status"]):
        raise ValueError("roadmap or TRI-COMP verification is missing post-EQ checkpoint")


def write_atomic(path: Path, state: dict[str, object]) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(json.dumps(state, ensure_ascii=False, indent=2) + "\n")
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    parser.add_argument("--implementation-commit", required=True)
    args = parser.parse_args()
    require_published(args.implementation_commit)
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = update_state(state, args.implementation_commit)
    if args.action == "verify":
        if updated != state:
            raise ValueError("published post-EQ checkpoint is not recorded")
        print(
            "Verified published ThreeBandDrive post-EQ checkpoint; "
            f"completed={len(state['completed_checkpoints'])}, "
            f"active={len(state['active_goal_checkpoints'])}, "
            f"independent_queue={len(state['next_research'])}."
        )
        return 0
    if updated == state:
        print("ThreeBandDrive post-EQ checkpoint is already recorded.")
        return 0
    if args.action == "plan":
        print(
            f"implementation commit: {args.implementation_commit}\n"
            f"completed: {len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}\n"
            f"active: {len(state['active_goal_checkpoints'])} -> "
            f"{len(updated['active_goal_checkpoints'])}\n"
            f"independent research queue preserved: {len(updated['next_research'])}"
        )
        return 0
    write_atomic(STATE_PATH, updated)
    print("Recorded the published ThreeBandDrive seven-band post-EQ checkpoint.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
