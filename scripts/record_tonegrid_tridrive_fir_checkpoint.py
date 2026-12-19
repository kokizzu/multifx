#!/usr/bin/env python3
"""Record the published native ThreeBandDrive bounded FIR core."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from record_tonegrid_tridrive_oversampling_checkpoint import (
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
IMPLEMENTATION_COMMIT = "6be694e22a7b159ad58969a9a09362d54da75552"
NAME = "ToneGrid TRI-DRIVE-inspired native bounded cabinet FIR core"
ROADMAP_ITEM = (
    "The project-authored ThreeBandDrive has selectable Mid/High voices, "
    "optional aligned 4x processing, and a native fixed-capacity custom FIR "
    "core for 1–512 mono taps. The FIR is disabled by default and processes "
    "only the shaped Mid+High sum; its coefficients can currently be replaced "
    "only while processing is stopped, and arbitrary group delay/phase is not "
    "aligned with the Low/dry path. Still pending: safe file import and "
    "prepared live replacement, integrated post-EQ, saved preset/state, "
    "browser/WASM and Windows UI, Linux/Android routes, Bass mode, and Bass "
    "Rack macros. Implement project-authored features with tests and measured "
    "CPU/memory/latency; do not claim ToneGrid parity."
)
MBC_REMAINING = (
    "ThreeBandDrive now has project-authored Mid/High voices, aligned 4x "
    "processing, and a native bounded custom FIR core on the shaped Mid+High "
    "sum. The FIR is off by default; custom coefficients are accepted only "
    "while processing is stopped, and arbitrary IR phase/group delay is not "
    "aligned with Low/dry. File import, prepared live replacement, post-EQ, "
    "saved state, browser/Windows UI, and Linux/Android routes remain open. "
    "Bass Rack/instrument mode is separate work."
)


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full Git SHA")
    status = (
        f"The native ThreeBandDrive custom-cabinet FIR core is published in "
        f"{commit}. It stores 1–512 finite mono taps in fixed capacity, "
        "rejects coefficients outside ±16 without replacing the previous "
        "IR, is disabled by default, warms history while bypassed, and ramps "
        "enable/disable over 10 ms. It filters only the shaped Mid+High sum; "
        "the Low band remains outside the FIR. At 48 kHz stereo/128 frames, "
        "20,000 callbacks use 4.044% p95 of a 2.667 ms callback budget at "
        "512 taps and 5.651% with 4x plus FIR; effect state is 7,920 B, "
        "with zero callback allocations and deadline misses. The latest "
        "combined maximum is 65.355% of budget (1.743 ms), below the "
        "2.667 ms deadline. No ToneGrid code/assets or DSP/sound parity are "
        "claimed. This is native core only: file loading, prepared live IR "
        "replacement, phase alignment, post-EQ, UI, saved state, browser/"
        "WASM, Windows, Linux, and Android routes remain open."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "AMD Ryzen 9 5950X Release benchmark at 48 kHz stereo/128 frames "
            "with 20,000 measured callbacks per profile. The published "
            "checkpoint includes native core tests only; no browser/WASM, "
            "Windows, Linux, Android, physical endpoint, or listening test "
            "was performed for FIR integration."
        ),
        "source_revision": {
            "pinned_main": SOURCE_MAIN,
            "unmerged_feature_bassv1": SOURCE_BRANCH,
            "source_path": "Source/Effects/TriDrive/TriDriveProcessor.h",
        },
        "feature": (
            "Add a project-authored bounded custom mono FIR to the existing "
            "ThreeBandDrive shaped Mid+High sum. Keep it disabled by default, "
            "bound coefficient count and magnitude, preserve the previous IR "
            "on rejected replacement, and avoid callback allocation. This is "
            "not a ToneGrid port or DSP/sound-parity claim."
        ),
        "category": "Drive & fuzz / TRI-DRIVE-inspired custom FIR core",
        "target_effect": "ThreeBandDrive picker ID 163 / display 164",
        "project_controls": {
            "tap_count": "1..512 mono taps",
            "coefficient_validation": "finite values with abs(value) <= 16",
            "failed_replacement": "preserves the previous accepted IR",
            "default": "disabled; existing Low/Mid/High behavior unchanged",
            "processing_position": "shaped Mid+High sum; Low remains outside FIR",
            "enable_disable_transition_ms": 10,
            "native_effect_state_bytes": 7920,
            "fixed_audio_block_buffer_bytes": 0,
            "coefficient_replacement": (
                "only while processing is stopped; no live concurrent "
                "replacement guarantee"
            ),
            "phase_alignment": (
                "arbitrary FIR phase/group delay is not aligned with Low/dry"
            ),
            "browser_wasm": "no loader, UI, or saved-preset integration",
            "windows": "no custom-IR loader or UI integration",
            "linux_android": "no live-host integration",
        },
        "verification": {
            "native": (
                "make -s test-three-band-drive passes coefficient count and "
                "magnitude bounds, non-finite rejection, preservation of the "
                "prior IR on invalid replacement, scalar stereo reference, "
                "chunk invariance, default-off bit-identical output, "
                "bypass/re-enable continuity, and zero process allocations."
            ),
            "performance": (
                "AMD Ryzen 9 5950X Release, 48 kHz stereo/128 frames, "
                "20,000 callbacks, callback budget 2.667 ms. 512 taps: "
                "state 7,920 B; p50/p95/p99/p99.9/max = "
                "3.253/4.044/4.286/5.002/7.400% of budget. 4x plus 512 taps: "
                "p50/p95/p99/p99.9/max = "
                "5.259/5.651/6.655/7.976/65.355%; latest maximum 1.743 ms. "
                "Both profiles report zero processing allocations and "
                "0/20,000 deadline misses. The combined maximum is an outlier, "
                "but remains below the callback deadline. These desktop "
                "measurements are not target-device guarantees."
            ),
            "audio_boundary": (
                "The FIR consumes and produces the existing shared Float32 "
                "stream. It adds no per-effect ADC/DAC, PCM conversion, or "
                "block-format boundary; endpoint conversion stays at host "
                "capture/render edges."
            ),
            "implementation_commit": commit,
        },
        "remaining": [
            "Add strict local mono IR file parsing, format/rate/content validation, off-callback preparation, and an atomic prepared replacement path that preserves the active IR on failure.",
            "Measure arbitrary FIR phase/group delay and provide phase/latency alignment for Low, block-Mix dry, and any bypass path before enabling the integrated cabinet by default.",
            "Add the fixed seven-band post-EQ after the band sum, with flat defaults and gapless parameter updates.",
            "Integrate and persist supported ThreeBandDrive FIR/post-EQ controls in native, browser/WASM, Windows, Linux, and Android routes; measure each host and transition overlap.",
            "Manual physical endpoint playback, listening, and sustained target-device timing remain separate from automated verification.",
        ],
        "source_urls": [
            f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_BRANCH}/Source/Effects/TriDrive/TriDriveProcessor.h",
            f"https://github.com/gbenselum/tonegrid-source/compare/{SOURCE_MAIN}...{SOURCE_BRANCH}",
        ],
        "qualification": (
            "The source 512-tap FIR behavior is on unmerged ToneGrid "
            "feature/bassv1 and is not pinned ToneGrid main behavior. This "
            "independently written native core does not reproduce ToneGrid "
            "DSP, implementation, controls, or sound. ToneGrid application "
            "code is AGPL-3.0-only and its bundled content has separate terms; "
            "no source code or assets were copied."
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
        raise ValueError("duplicate native FIR checkpoint exists")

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
    roadmap_verification["three_band_drive_native_fir_core"] = record["status"]
    mbc_verification["tri_drive_native_fir_core"] = record["status"]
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
        raise ValueError("latest_audit does not match the native FIR checkpoint")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to the native FIR record")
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
    if (roadmap.get("verification", {}).get("three_band_drive_native_fir_core") != expected["status"] or
            mbc.get("verification", {}).get("tri_drive_native_fir_core") != expected["status"]):
        raise ValueError("ToneGrid roadmap verification is missing the native FIR core")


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
            raise ValueError("published native ThreeBandDrive FIR checkpoint is not recorded")
        print(
            "Verified published ThreeBandDrive native FIR checkpoint; "
            f"completed={len(state['completed_checkpoints'])}, "
            f"active={len(state['active_goal_checkpoints'])}, "
            f"independent_queue={len(state['next_research'])}."
        )
        return 0
    if updated == state:
        print("ThreeBandDrive native FIR checkpoint is already recorded.")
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
    print("Recorded the published ThreeBandDrive native FIR checkpoint.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
