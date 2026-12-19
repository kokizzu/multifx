#!/usr/bin/env python3
"""Record the published, independently authored ThreeBandDrive 4x path."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from record_tonegrid_tridrive_modes_checkpoint import (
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
IMPLEMENTATION_COMMIT = "24ed9b11238b37cedb1f200557f35174367e072e"
NAME = "ToneGrid TRI-DRIVE-inspired aligned 4x Mid/High oversampling"
ROADMAP_ITEM = (
    "The project-authored ThreeBandDrive has browser/WASM and Windows controls "
    "for selectable Mid/High voices and optional aligned 4x processing. The "
    "measured 17-tap halfband path adds 12 frames (0.25 ms at 48 kHz), aligns "
    "Low/Mid/High and block-Mix dry, and crossfades quality changes over 10 ms. "
    "Still pending: integrated cabinet/IR and post-EQ, saved preset/state, "
    "Linux/Android live routes, Bass mode, and Bass Rack macros. Implement only "
    "verified project gaps with tests and CPU/memory/latency measurements; do "
    "not claim ToneGrid parity."
)
MBC_REMAINING = (
    "The project-authored ThreeBandDrive has selectable Mid/High voices and "
    "optional 4x processing in browser/WASM and the Windows live host. Its "
    "17-tap path reports 12 aligned frames (0.25 ms at 48 kHz), including Low, "
    "High, and block-Mix dry; quality changes ramp over 10 ms. Integrated "
    "cabinet/IR, post-EQ, saved preset/state, and Linux/Android live routes "
    "remain open. Bass Rack/instrument mode is separate work."
)


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full Git SHA")
    status = (
        f"Project-authored optional 4x Mid/High processing is published in "
        f"{commit}. The default remains 1x; prepared 17-tap halfband filters "
        "add 12 frames (0.25 ms at 48 kHz), with Low/Mid/High and block-Mix "
        "dry aligned and quality transitions ramped over 10 ms. Native, "
        "HeadlessChrome local-guitar Play, Windows processor, shared block-Mix, "
        "documentation, and MinGW checks pass. The stressed native 4x profile "
        "uses 1.4869% p95 of a 2.6667 ms callback budget, with 1,744 B state, "
        "zero callback allocations, and 0/20,000 deadline misses. Browser "
        "50% Mix matches its delayed dry/wet reference to 1.49e-8 maximum "
        "error; browser callback CPU remains unmeasured. No ToneGrid code or "
        "assets were copied; no DSP or sound parity is claimed. Integrated "
        "cabinet/IR, post-EQ, saved state, Linux/Android routes, Bass mode, and "
        "Bass Rack macros remain open."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "AMD Ryzen 9 5950X Release benchmark, portable Windows/WASAPI tests, "
            "407-step MinGW cross-build, and HeadlessChrome 151 using local "
            "prerecorded 48 kHz stereo Guitar-TECHS DI. No physical endpoint "
            "or human listening test was performed."
        ),
        "source_revision": {
            "pinned_main": SOURCE_MAIN,
            "unmerged_feature_bassv1": SOURCE_BRANCH,
            "source_path": "Source/Effects/TriDrive/TriDriveProcessor.h",
        },
        "feature": (
            "Add project-authored optional 4x processing to the existing "
            "ThreeBandDrive Mid/High nonlinear bands. Keep 1x as the zero-added-"
            "latency default, prepare coefficients off callback, align Low/Mid/"
            "High and block-Mix dry, and smooth quality changes. This is not a "
            "ToneGrid port or DSP/sound-parity claim."
        ),
        "category": "Drive & fuzz / TRI-DRIVE-inspired 4x processing",
        "target_effect": "ThreeBandDrive picker ID 163 / display 164",
        "project_controls": {
            "quality_modes": ["1x", "4x"],
            "default": "1x; existing neutral Soft/Soft voices and zero drive",
            "halfband_taps_per_stage": 17,
            "aligned_latency_frames": 12,
            "latency_ms_at_48khz": 0.25,
            "quality_transition_ms": 10,
            "alignment": "Low/Mid/High and generic block-Mix dry",
            "native_effect_state_bytes": 1744,
            "browser_wasm_effect_state_bytes": 1576,
            "extra_audio_buffer_bytes": 0,
            "coefficient_preparation": "constructor/control side; never callback",
            "browser_wasm": "categorized picker; no saved-preset persistence",
            "windows": "WASAPI live-host startup option --three-band-drive-oversampling 1x|4x",
        },
        "verification": {
            "native": (
                "make -s test-three-band-drive and make -s test-block-mix pass. "
                "Coverage includes measured 12-frame alignment, Low/Mid/High/dry "
                "mix phase, 50% block-Mix 1x/4x/1x transitions, chunk invariance, "
                "finite output, alias reduction, and zero process allocations."
            ),
            "windows": (
                "make -s test-windows-three-band-drive and "
                "make -s test-windows-block-mix pass. The 4x WASAPI test reports "
                "1,744 B state, 12 frames, p95 1.544% and maximum 3.848% of the "
                "2.6667 ms callback budget across 4,096 callbacks (10.923 s), "
                "with zero allocations and missed deadlines. Existing 50% Mix "
                "coverage measures 0.00190% incremental budget and zero "
                "allocations. make -s windows-cross-build completes 407 MinGW "
                "build steps, including the live host and focused tests; no "
                "physical Windows endpoint was tested."
            ),
            "browser": (
                "make -s web-test-three-band-drive passes its WASM build and "
                "HeadlessChrome 151 local Guitar-TECHS stereo-DI Play capture. "
                "At 50% block Mix, output matches 0.5 x 12-frame-delayed dry + "
                "0.5 x 4x wet to maximum absolute error 1.4901161193847656e-8. "
                "The same Worklet stays audible across effect on/off, with max "
                "adjacent-sample step 0.0117904 versus 0.0255900 allowed and "
                "stable 1,576 B effect, 103,908,636 B chain, and 120,848,384 B "
                "WASM memory."
            ),
            "performance": (
                "AMD Ryzen 9 5950X, GCC 13.3.0 Release, 48 kHz stereo/128 frames "
                "(2.66667 ms deadline), 3,000 warm-up plus 20,000 measured "
                "callbacks per profile. 4x Fuzz/Fizz p95/p99/p99.9/max is "
                "1.4869/1.9111/2.1462/2.7665% of budget; repeated 1x/4x quality "
                "switching is 1.3838/1.8522/2.2294/3.9462%. Both have 1,744 B "
                "object state, zero processing allocations, and 0/20,000 "
                "deadline misses. A synthetic 7 kHz High-Fizz probe reduces its "
                "13 kHz alias component from 0.077501 at 1x to 0.001331 at 4x "
                "(35.3007 dB). This isolated probe is not a perceptual or "
                "all-signal guarantee."
            ),
            "browser_cpu": (
                "Only two active-effect callback timing samples were available, "
                "below the 64-sample minimum. Browser DSP CPU remains unmeasured "
                "and is not inferred from desktop timings."
            ),
            "audio_boundary": (
                "All quality modes remain in the existing shared Float32 chain. "
                "The host decodes endpoint input once, all effects share that "
                "Float32 path, and final output is encoded once. No per-effect "
                "ADC/DAC, PCM conversion, callback allocation, or extra audio "
                "buffer is added."
            ),
            "implementation_commit": commit,
        },
        "remaining": [
            "Evaluate integrated cabinet/custom 512-tap IR and seven-band post-EQ as separate prepared features, with measured latency/phase alignment, bounded tail/state memory, and supported hosts.",
            "Persist the supported ThreeBandDrive controls and quality selection across native, browser/WASM, Windows, Linux, and Android; integrate supported Linux/Android live routes.",
            "Implement project-authored Bass mode and eight Bass Rack macro presets with cross-platform persistence and measured CPU/memory.",
            "Manual physical endpoint playback, listening, and sustained target-device timing remain separate from automated verification.",
        ],
        "source_urls": [
            f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_BRANCH}/Source/Effects/TriDrive/TriDriveProcessor.h",
            f"https://github.com/gbenselum/tonegrid-source/compare/{SOURCE_MAIN}...{SOURCE_BRANCH}",
        ],
        "qualification": (
            "The reference 4x implementation is on the unmerged ToneGrid "
            "feature/bassv1 branch and is not pinned ToneGrid main behavior. "
            "This independently authored oversampler does not reproduce its "
            "DSP, filters, circuit behavior, settings, or sound. ToneGrid "
            "application code is AGPL-3.0-only; no code or assets were copied."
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
    if git_text("rev-parse", "HEAD") != git_text("rev-parse", "origin/main"):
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
        raise ValueError("duplicate 4x oversampling checkpoint exists")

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
    roadmap_verification["three_band_drive_4x_oversampling"] = record["status"]
    mbc_verification["tri_drive_4x_oversampling"] = record["status"]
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
        raise ValueError("latest_audit does not match the 4x checkpoint")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to the 4x checkpoint")
    if state.get("previous_checkpoint_commit") != commit:
        raise ValueError("previous_checkpoint_commit does not match")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    roadmap = unique_record(records, ROADMAP_NAME)
    mbc = unique_record(records, MBC_NAME)
    if ROADMAP_ITEM not in roadmap.get("remaining", []):
        raise ValueError("ToneGrid roadmap does not retain its updated TRI-DRIVE item")
    if MBC_REMAINING not in mbc.get("remaining", []):
        raise ValueError("TRI-COMP checkpoint does not retain its updated TRI-DRIVE item")
    if (roadmap.get("verification", {}).get("three_band_drive_4x_oversampling") != expected["status"] or
            mbc.get("verification", {}).get("tri_drive_4x_oversampling") != expected["status"]):
        raise ValueError("ToneGrid roadmap verification is missing the published 4x path")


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
    parser.add_argument("--implementation-commit", default=IMPLEMENTATION_COMMIT)
    args = parser.parse_args()
    require_published(args.implementation_commit)
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = update_state(state, args.implementation_commit)
    if args.action == "verify":
        if updated != state:
            raise ValueError("published ThreeBandDrive 4x checkpoint is not recorded")
        print(
            "Verified published ThreeBandDrive 4x checkpoint; "
            f"completed={len(state['completed_checkpoints'])}, "
            f"active={len(state['active_goal_checkpoints'])}, "
            f"independent_queue={len(state['next_research'])}."
        )
        return 0
    if updated == state:
        print("ThreeBandDrive 4x checkpoint is already recorded.")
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
    print("Recorded the published ThreeBandDrive 4x checkpoint.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
