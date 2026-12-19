#!/usr/bin/env python3
"""Record the published MBC per-band harmonic-mode checkpoint."""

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
NAME = "MBC per-band harmonic modes — native v10 / browser scene v16"
PREVIOUS_NAME = "MBC phase-aligned Mix — native v9 / browser scene v15"
PREVIOUS_COMMIT = "25143eb94a81cea403c0488fd47b2a018daa3619"
IMPLEMENTATION_COMMIT = "e29f61d0773eb066d9fd29234609a26e17497e0d"
STATUS = (
    f"Project-authored per-band Clean/Dist2/Dist3 harmonic modes are published "
    f"in {IMPLEMENTATION_COMMIT} on upstream main. Clean remains the default; "
    "native preset v10 and browser scene v16 persist all three band modes, "
    "while older schemas default them to Clean. Live mode changes crossfade "
    "over 8 ms. The local Guitar-TECHS browser path restores base and partial "
    "scene state on the same AudioWorklet with no silent blocks or memory "
    "growth. No callback allocation, audio buffer, fixed latency, or per-effect "
    "endpoint conversion was added. Android full-graph preset integration, "
    "physical listening, and sustained endpoint checks remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "AMD Ryzen 9 5950X Release benchmark and HeadlessChrome 151 using the "
        "existing local prerecorded Guitar-TECHS stereo DI. Native Linux JACK "
        "and Windows WASAPI preset paths were automated; no physical endpoint "
        "was tested."
    ),
    "feature": (
        "Add independently selectable project-authored Clean, Dist2, and Dist3 "
        "harmonic shaping to each existing Low/Mid/High Dynamics Multiband "
        "Compressor band. Keep Clean as the safe default and persist the modes "
        "without adding a picker row. This is not ToneGrid DSP or sound parity."
    ),
    "category": "Dynamics / multiband compressor per-band harmonic modes",
    "picker_index": 45,
    "display_number": 46,
    "project_controls": {
        "bands": ["low", "mid", "high"],
        "modes": ["clean", "dist2", "dist3"],
        "default": "clean",
        "transition_ms": 8,
        "native_preset_schema": 10,
        "browser_scene_schema": 16,
        "native_legacy_schemas": "v1-v9 default every band to Clean",
        "browser_legacy_schemas": "v1-v15 default every band to Clean",
        "scope": "existing MBC; native presets, browser scenes/share/library, Linux and Windows saved-preset paths",
    },
    "verification": {
        "automated_targets": (
            "Passed: `make -s test-multiband-compressor test-preset-document "
            "test-preset-graph-runtime test-linux-jack-preset-graph "
            "test-windows-preset-host web-test-multiband-compressor-cached "
            "web-test-scene-share web-test-preset-share web-test-preset-library "
            "web-test-diagnostics` and `make -s test-docs`; `git diff --check` "
            "passed. The Windows preset-host target includes MinGW build and "
            "preset-host CLI smoke coverage."
        ),
        "preset_scene_continuity": (
            "HeadlessChrome 151 with local Guitar-TECHS stereo DI applies Dist2 "
            "and Dist3, imports native v10 state, and restores a partial scene "
            "override without changing Mix, Peak Maximize, or unaffected band "
            "modes. The same AudioWorklet remains active; transitions have no "
            "silent blocks and effect/chain/WASM memory remains stable at "
            "2,496 / 103,907,252 / 120,848,384 B. The existing cached full "
            "effect-switch continuity regression also passes."
        ),
        "cpu_memory_latency": (
            "AMD Ryzen 9 5950X Release at 48 kHz stereo/128 frames, 2.6667 ms "
            "callback budget, 3,000 warm-up and 20,000 measured callbacks: "
            "Clean mean/p50/p95/p99/p99.9/max is "
            "0.4331/0.4204/0.4609/0.7467/1.0459/2.1942%; Dist2 Mid is "
            "0.4259/0.4133/0.4170/0.7643/0.9698/2.0130%; Dist3 Mid is "
            "0.4196/0.4088/0.4144/0.7335/0.9345/2.0003%; switching is "
            "0.4251/0.4125/0.4586/0.7489/0.9814/5.3064%. All had zero "
            "processing allocations, deadline misses, and fixed latency. "
            "Timing noise does not establish a mode's marginal CPU cost. Native "
            "MBC state is 2,528 B (+160 B); active browser/WASM MBC state is "
            "2,496 B (+148 B)."
        ),
        "audio_boundary": (
            "Input is decoded once at the host boundary, all effects share the "
            "Float32 chain, and final output is encoded once. No per-effect "
            "ADC/DAC or PCM conversion was added."
        ),
        "documentation": (
            "README.md, IMPLEMENTATION_CHECKLIST.md, "
            "FLAGSHIP_EFFECT_COMPARISON.md, and LATENCY_AND_QUALITY.md record "
            "the modes, migrations, performance, memory, continuity, source "
            "qualification, and audio boundary."
        ),
    },
    "remaining": [
        "Integrate the browser/native preset graph into a supported Android full-graph route and test prepared no-gap switching on a target device.",
        "Perform human listening and sustained physical Linux/Windows/Android endpoint timing."
    ],
    "official_sources": [
        "https://github.com/gbenselum/tonegrid-source/tree/a148f8d77df108d98e5be14ebc354c0a29e05820",
        "https://github.com/gbenselum/tonegrid-source/tree/d1c6c58d9d4c36f3e6686228d0570c43df66004e",
    ],
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
    "qualification": (
        "The source reference is the unmerged ToneGrid feature/bassv1 snapshot; "
        "the default branch is separately pinned to d1c6c58. The original "
        "ToneGrid application is AGPL-3.0-only. These independently authored "
        "shaping modes do not claim source, algorithm, control, or sound parity."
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
        "category": "Dynamics / multiband compressor per-band harmonic modes",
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
        raise ValueError("latest_audit does not match the MBC harmonic-modes checkpoint")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        if not isinstance(rows, list):
            raise ValueError(f"{key} is not a list")
        matches = [row for row in rows if row.get("name") == NAME]
        if matches != [RECORD]:
            raise ValueError(f"{key} does not contain one matching MBC harmonic-modes record")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to MBC harmonic modes")
    if state.get("previous_checkpoint_commit") != IMPLEMENTATION_COMMIT:
        raise ValueError("previous_checkpoint_commit does not match implementation")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was changed")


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
    action = parser.parse_args().action
    path = ROOT / "research-state.json"
    current = json.loads(path.read_text(encoding="utf-8"))
    require_published()

    if action == "verify":
        verify_state(current)
        print(
            "Verified published MBC harmonic-modes checkpoint; "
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
        print(f"Recorded MBC harmonic-modes checkpoint for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
