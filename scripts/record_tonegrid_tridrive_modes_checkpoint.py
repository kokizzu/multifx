#!/usr/bin/env python3
"""Record the published project-authored ThreeBandDrive voice checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from record_tonegrid_tridrive_core_checkpoint import (
    BROWSER_MBC_REMAINING,
    OLD_ROADMAP_ITEM,
    ROADMAP_NAME,
    SOURCE_BRANCH,
    SOURCE_MAIN,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-19"
IMPLEMENTATION_COMMIT = "c6332451507cf96928656fef9e0079fb72b4184f"
NAME = "ToneGrid TRI-DRIVE-inspired project-authored Mid/High voice modes"
PREVIOUS_NAME = "Bass Rack spectrum analyzer — MBC pre/post view"
MBC_NAME = "ToneGrid bassv1 TRI-COMP subset — cross-band gain-reduction link"
ROADMAP_ITEM = (
    "The project-authored ThreeBandDrive now has base-rate selectable Mid/High "
    "voices and browser/WASM plus Windows live-host controls. Still pending: "
    "measured 4x Mid/High oversampling with Low/Mid/High/dry latency and phase "
    "alignment, cabinet/IR, post-EQ, saved preset/state support, Linux/Android "
    "live routes, Bass mode, and Bass Rack macros. Implement only verified "
    "project gaps with tests, CPU/memory/latency measurements, and gapless "
    "switching; do not claim ToneGrid parity."
)
MBC_REMAINING = (
    "The project-authored ThreeBandDrive has selectable base-rate Mid/High "
    "voices in browser/WASM and the Windows live host. Four-times oversampling "
    "with measured Low/Mid/High/dry alignment, cabinet/IR, post-EQ, saved "
    "preset/state, and Linux live-host support remain open. Bass Rack/instrument "
    "mode remains separate work."
)
MODE_NAMES = {
    "mid": ["Soft", "Tube", "Grind", "Fuzz"],
    "high": ["Soft", "Tube", "Fizz"],
}


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full Git SHA")
    status = (
        f"Project-authored ThreeBandDrive Mid/High voice selectors are published "
        f"in {commit}. Mid supports Soft/Tube/Grind/Fuzz; High supports "
        "Soft/Tube/Fizz; Soft with zero drive remains neutral. Voice changes "
        "crossfade over 10 ms. Browser/WASM and Windows WASAPI startup controls, "
        "local guitar-DI tests, native/WASAPI benchmarks, docs, and MinGW build "
        "pass. The base-rate processor adds no fixed latency or callback "
        "allocation; browser CPU is unmeasured. Four-times oversampling, "
        "cabinet/IR, post-EQ, preset/state persistence, Linux/Android routes, "
        "physical playback, and listening remain open. No ToneGrid source or "
        "assets were copied; no DSP or sound parity is claimed."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "AMD Ryzen 9 5950X Release measurements, MinGW cross-build, and "
            "HeadlessChrome 151 using the existing local prerecorded 48 kHz "
            "stereo Guitar-TECHS DI. No physical endpoint was tested."
        ),
        "source_revision": {
            "pinned_main": SOURCE_MAIN,
            "unmerged_feature_bassv1": SOURCE_BRANCH,
            "source_path": "Source/Effects/TriDrive/TriDriveProcessor.h",
        },
        "feature": (
            "Add independent project-authored base-rate Mid and High voice "
            "choices to the existing ThreeBandDrive; keep Soft/Soft with zero "
            "drive neutral and mode changes gapless. This is not a ToneGrid port "
            "or DSP/sound-parity claim."
        ),
        "category": "Drive & fuzz / TRI-DRIVE-inspired base-rate voices",
        "target_effect": "ThreeBandDrive picker ID 163 / display 164",
        "project_controls": {
            "mid_voices": MODE_NAMES["mid"],
            "high_voices": MODE_NAMES["high"],
            "default": "Soft / Soft; both drive amounts 0",
            "transition_ms": 10,
            "sample_rate_path": "base rate; no oversampling",
            "browser_wasm": "categorized picker controls, not saved-preset state",
            "windows": "WASAPI live-host startup CLI options",
            "effect_state_bytes_native": 296,
            "effect_state_bytes_browser_wasm": 284,
        },
        "verification": {
            "native": (
                "make -s test-three-band-drive passes signal, parameter bounds, "
                "mode-transition smoothness, partition invariance, finite output, "
                "reset, and process-allocation checks."
            ),
            "windows": (
                "make -s test-windows-three-band-drive passes parser and WASAPI "
                "processor checks. Its 48 kHz stereo/128-frame run reports 296 B "
                "state, p95 0.186% of the 2.6667 ms callback budget, zero fixed "
                "latency, allocations, or deadline misses. make -s "
                "windows-cross-build compiles all 144 targets, including the "
                "Windows live host and focused tests."
            ),
            "browser": (
                "make -s web-test-three-band-drive passes native tests, WASM build, "
                "and HeadlessChrome local-Guitar-TECHS smoke. Neutral output is "
                "bit-identical; Grind/Fizz versus Tube/Tube output difference RMS "
                "is 0.0980843911. Effect on/off keeps the same Worklet, with no "
                "silent blocks or restart; maximum adjacent sample step is "
                "0.00901 versus a 0.02559 limit. Active effect/chain/WASM memory "
                "is 284 / 103,907,344 / 120,848,384 B."
            ),
            "performance": (
                "Ryzen 9 5950X, GCC 13.3.0 Release, 48 kHz stereo/128 frames, "
                "3,000 warm-up plus 20,000 measured callbacks per profile: p95 "
                "callback-budget use is Soft/Soft 0.1275%, Tube/Soft 0.1493%, "
                "Grind/Soft 0.1815%, Fuzz/Soft 0.1849%, Soft/Tube 0.1189%, "
                "Soft/Fizz 0.1943%, Grind/Fizz 0.1129%, and repeated "
                "Tube/Grind/Fizz switching 0.1646%. All report 296 B state, "
                "zero fixed latency, zero allocations, and 0/20,000 deadline "
                "misses. One Soft/Fizz maximum timing outlier is 19.9678% of a "
                "callback budget (about 532 us). One desktop run is not a "
                "whole-chain or target-device guarantee."
            ),
            "browser_cpu": (
                "HeadlessChrome did not provide usable active-effect callback "
                "timing samples; browser DSP CPU remains unmeasured and is not "
                "inferred from native results."
            ),
            "audio_boundary": (
                "The host converts endpoint input to Float32 once, effects share "
                "the same Float32 chain, and final output is encoded once. "
                "Physical ADC/DAC conversion is at the endpoints; this effect "
                "adds no serial per-effect ADC/DAC or PCM conversion."
            ),
            "implementation_commit": commit,
        },
        "remaining": [
            "Measure and, if worthwhile, implement Mid/High oversampling only after verifying true latency and phase alignment with Low and dry paths; keep coefficient preparation off callback and mode switches gapless.",
            "Evaluate the integrated cabinet/custom 512-tap IR and seven-band post-EQ as separately prepared, bounded, persisted features with CPU/memory/latency measurements.",
            "Implement supported native/browser/Windows/Linux/Android saved-state and live-host routes; physical device tests remain separate.",
        ],
        "source_urls": [
            f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_BRANCH}/Source/Effects/TriDrive/TriDriveProcessor.h",
            f"https://github.com/gbenselum/tonegrid-source/compare/{SOURCE_MAIN}...{SOURCE_BRANCH}",
        ],
        "qualification": (
            "The reference implementation is on the unmerged ToneGrid "
            "feature/bassv1 branch and is not pinned ToneGrid main behavior. "
            "These independently authored voice curves do not reproduce its "
            "DSP, circuit behavior, settings, or sound. ToneGrid application "
            "code is AGPL-3.0-only; no code or assets were copied."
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


def update_state(state: dict[str, object], commit: str) -> dict[str, object]:
    records = state.get("completed_checkpoints")
    active = state.get("active_goal_checkpoints")
    queue = state.get("next_research")
    if not isinstance(records, list) or not isinstance(active, list):
        raise ValueError("checkpoint ledgers must remain lists")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or not isinstance(latest, dict):
        raise ValueError("current_checkpoint and latest_audit must remain objects")
    if latest.get("name") == NAME:
        verify_state(state, commit)
        return copy.deepcopy(state)
    if current.get("name") != PREVIOUS_NAME or latest.get("name") != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed; reconcile before recording")
    if any(item.get("name") == NAME for item in records + active):
        raise ValueError("a conflicting duplicate ThreeBandDrive checkpoint exists")

    result = copy.deepcopy(state)
    roadmap = unique_record(result["completed_checkpoints"], "ToneGrid full-source feature adoption roadmap")
    roadmap_remaining = roadmap.get("remaining")
    roadmap_verification = roadmap.get("verification")
    roadmap_status = roadmap.get("status")
    if (not isinstance(roadmap_remaining, list) or
            not isinstance(roadmap_verification, dict) or
            not isinstance(roadmap_status, str)):
        raise ValueError("ToneGrid source roadmap changed; reconcile before recording")
    if OLD_ROADMAP_ITEM in roadmap_remaining:
        if roadmap_remaining.count(OLD_ROADMAP_ITEM) != 1:
            raise ValueError("duplicate TRI-DRIVE roadmap item found")
        roadmap_remaining[roadmap_remaining.index(OLD_ROADMAP_ITEM)] = ROADMAP_ITEM
    elif ROADMAP_ITEM not in roadmap_remaining:
        raise ValueError("expected TRI-DRIVE roadmap item is missing")

    mbc = unique_record(
        result["completed_checkpoints"],
        "ToneGrid bassv1 TRI-COMP subset — cross-band gain-reduction link",
    )
    mbc_remaining = mbc.get("remaining")
    mbc_verification = mbc.get("verification")
    if not isinstance(mbc_remaining, list) or not isinstance(mbc_verification, dict):
        raise ValueError("TRI-COMP checkpoint changed; reconcile before recording")
    if BROWSER_MBC_REMAINING in mbc_remaining:
        if mbc_remaining.count(BROWSER_MBC_REMAINING) != 1:
            raise ValueError("duplicate TRI-DRIVE remaining item found")
        mbc_remaining[mbc_remaining.index(BROWSER_MBC_REMAINING)] = MBC_REMAINING
    elif MBC_REMAINING not in mbc_remaining:
        raise ValueError("expected TRI-COMP/TRI-DRIVE remaining item is missing")

    record = checkpoint(commit)
    roadmap_verification["three_band_drive_selectable_modes"] = record["status"]
    mbc_verification["tri_drive_selectable_modes"] = record["status"]
    if record["status"] not in roadmap_status:
        roadmap["status"] = roadmap_status.rstrip() + " " + record["status"]
    previous = copy.deepcopy(current)
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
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
        raise ValueError("latest_audit does not match the voice-mode checkpoint")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to voice modes")
    if state.get("previous_checkpoint_commit") != commit:
        raise ValueError("previous_checkpoint_commit does not match")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    roadmap = unique_record(records, "ToneGrid full-source feature adoption roadmap")
    mbc = unique_record(
        records,
        "ToneGrid bassv1 TRI-COMP subset — cross-band gain-reduction link",
    )
    if ROADMAP_ITEM not in roadmap.get("remaining", []):
        raise ValueError("ToneGrid roadmap does not retain the remaining TRI-DRIVE work")
    if MBC_REMAINING not in mbc.get("remaining", []):
        raise ValueError("TRI-COMP checkpoint does not retain remaining TRI-DRIVE work")
    if (roadmap.get("verification", {}).get("three_band_drive_selectable_modes") != expected["status"] or
            mbc.get("verification", {}).get("tri_drive_selectable_modes") != expected["status"]):
        raise ValueError("ToneGrid roadmap verification is missing the published modes")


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
            raise ValueError("ThreeBandDrive voice checkpoint is not fully recorded")
        print(
            "Verified published ThreeBandDrive voice checkpoint; "
            f"completed={len(state['completed_checkpoints'])}, "
            f"active={len(state['active_goal_checkpoints'])}, "
            f"independent_queue={len(state['next_research'])}."
        )
        return 0
    if updated == state:
        print("ThreeBandDrive voice checkpoint is already recorded.")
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
    print("Recorded the published ThreeBandDrive voice checkpoint.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
