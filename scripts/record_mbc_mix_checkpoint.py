#!/usr/bin/env python3
"""Record the published MBC phase-aligned Mix persistence checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-12-19"
NAME = "MBC phase-aligned Mix — native v9 / browser scene v15"
PREVIOUS_NAME = "MBC browser scene persistence — Peak Maximize"
PREVIOUS_COMMIT = "e1dce1719167318c9cfa3a65bca5a5badb5b556c"
IMPLEMENTATION_COMMIT = "25143eb94a81cea403c0488fd47b2a018daa3619"
STATUS = (
    "Project-authored phase-aligned dry/wet Mix is published on upstream main. "
    "Native preset schema v9 and browser scene schema v15 preserve the control; "
    "native v1-v8 and browser v1-v14 migrations default to 100% wet. The local "
    "Guitar-TECHS preset/scene path restores 60%/40%/60% without silent blocks "
    "or Worklet restart. No new audio buffer, fixed latency, processing "
    "allocation, or per-effect endpoint conversion was added. Physical listening "
    "and sustained Android/Linux/Windows device checks remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Linux Ryzen 9 5950X Release measurements and HeadlessChrome 151 using "
        "the existing local prerecorded Guitar-TECHS stereo DI; native Linux "
        "JACK and Windows WASAPI preset paths were automated, but no physical "
        "endpoint was tested."
    ),
    "feature": (
        "Add a project-authored 0-100% phase-aligned dry/wet Mix to the existing "
        "Dynamics Multiband Compressor (picker ID 45/display 46), default 100% "
        "wet with a 12 ms live ramp, and persist it through strict native preset "
        "schema v9 and browser scene schema v15. No effect row or ToneGrid DSP "
        "parity is claimed."
    ),
    "category": "Dynamics / multiband compressor mix and persistence",
    "picker_index": 45,
    "display_number": 46,
    "project_controls": {
        "parameter": "multiband-compressor.mix",
        "range_percent": [0, 100],
        "default_percent": 100,
        "live_ramp_ms": 12,
        "native_preset_schema": 9,
        "browser_scene_schema": 15,
        "native_legacy_schemas": "v1-v8 default Mix to 100% wet",
        "browser_legacy_schemas": "v1-v14 default Mix to 100% wet",
        "transition_frames": 256,
        "scope": "existing MBC block; native presets and browser scenes/share/library",
    },
    "verification": {
        "automated_targets": (
            "`make -s test-multiband-compressor test-preset-document "
            "test-preset-graph-runtime test-linux-jack-preset-graph "
            "test-windows-preset-host web-test-scene-share web-test-preset-share "
            "web-test-preset-library web-test-multiband-compressor-cached "
            "web-test-diagnostics test-docs research-verify` and "
            "`git diff --check` pass. The Windows host target includes its "
            "MinGW build and Wine CLI smoke test."
        ),
        "preset_scene_continuity": (
            "HeadlessChrome 151 with local Guitar-TECHS stereo DI imports a "
            "native v9 preset at 60% Mix, switches to a scene at 40%, and returns "
            "to 60%. The same AudioWorklet remains active, no silent blocks are "
            "reported, and effect/chain/WASM memory remains stable. Native Linux "
            "JACK and Windows saved-preset graph tests pass."
        ),
        "cpu_memory_latency": (
            "At 48 kHz stereo/128 frames on Ryzen 9 5950X Release, 50% Mix "
            "measured mean/p50/p95/p99/p99.9/max CPU of "
            "0.4131/0.4001/0.5025/0.6908/0.9462/8.9170% of the 2.667 ms "
            "callback budget; default 100% wet measured "
            "0.4833/0.4793/0.4826/0.6881/0.8097/1.6231%. Both runs had zero "
            "processing allocations and deadline misses. Scheduler variation "
            "does not support a stable incremental Mix CPU claim. Native state "
            "is 2,368 B (+24 B); active browser/WASM state is 2,348 B (+20 B). "
            "No extra audio buffer or fixed latency was added."
        ),
        "audio_boundary": (
            "The host decodes input once, processes shared Float32 through the "
            "effect chain, then encodes output once. No per-effect ADC/DAC or "
            "PCM conversion was added."
        ),
        "documentation": (
            "README.md, IMPLEMENTATION_CHECKLIST.md, and LATENCY_AND_QUALITY.md "
            "document the control, compatibility, benchmark, memory, and "
            "endpoint-conversion boundary."
        ),
    },
    "remaining": [
        "Implement and measure per-band harmonic modes only after documenting their independent controls and default behavior; this is a separate pending MBC item.",
        "Physical listening and sustained Android/Linux/Windows endpoint validation remain manual.",
    ],
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
    "qualification": (
        "The Mix control is independently authored. Similarity to a source "
        "parameter does not establish copied implementation or sound parity."
    ),
}


def git(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    if git("rev-parse", "HEAD") != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "origin/main"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def update_state(state: dict[str, object]) -> dict[str, object]:
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed; reconcile before recording")
    if state.get("latest_audit", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("latest audit changed; reconcile before recording")
    if state.get("previous_checkpoint_commit") != PREVIOUS_COMMIT:
        raise ValueError("previous checkpoint commit changed; reconcile before recording")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed; preserve it")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError(f"{key} must remain a list of objects")
        if any(row.get("name") == NAME for row in rows):
            raise ValueError(f"{NAME} already exists in {key}")

    result = copy.deepcopy(state)
    result["updated"] = DATE
    result["previous_checkpoint"] = copy.deepcopy(result["current_checkpoint"])
    result["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": "Dynamics / multiband compressor mix and persistence",
        "picker_index": 45,
        "display_number": 46,
        "status": STATUS,
    }
    result["previous_checkpoint_commit"] = IMPLEMENTATION_COMMIT
    result["latest_audit"] = copy.deepcopy(RECORD)
    result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    result["active_goal_checkpoints"].insert(0, copy.deepcopy(RECORD))
    return result


def verify_state(state: dict[str, object]) -> None:
    if state.get("latest_audit") != RECORD:
        raise ValueError("latest_audit does not match the MBC Mix checkpoint")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        if not isinstance(rows, list):
            raise ValueError(f"{key} is not a list")
        matches = [row for row in rows if row.get("name") == NAME]
        if matches != [RECORD]:
            raise ValueError(f"{key} does not contain one matching MBC Mix record")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to MBC Mix")
    if state.get("previous_checkpoint_commit") != IMPLEMENTATION_COMMIT:
        raise ValueError("previous_checkpoint_commit does not match implementation")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was changed")


def write_atomic(path: Path, state: dict[str, object]) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}-",
            suffix=".tmp",
            delete=False,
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
    action = parser.parse_args().action
    path = ROOT / "research-state.json"
    current = json.loads(path.read_text(encoding="utf-8"))
    require_published()

    if action == "verify":
        verify_state(current)
        print(
            "Verified published MBC Mix checkpoint; "
            f"completed={len(current['completed_checkpoints'])}, "
            f"active={len(current['active_goal_checkpoints'])}, "
            f"queue={len(current['next_research'])}; cursors preserved."
        )
        return 0

    updated = update_state(current)
    if action == "plan":
        print(
            f"published implementation commit: {IMPLEMENTATION_COMMIT}\n"
            f"previous checkpoint: {PREVIOUS_NAME}\n"
            f"new checkpoint: {NAME}\n"
            f"completed: {len(current['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}\n"
            f"active: {len(current['active_goal_checkpoints'])} -> "
            f"{len(updated['active_goal_checkpoints'])}\n"
            "preserves the independent 19-item research queue and cursors"
        )
    else:
        write_atomic(path, updated)
        verify_state(json.loads(path.read_text(encoding="utf-8")))
        print(f"Recorded MBC Mix checkpoint for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
