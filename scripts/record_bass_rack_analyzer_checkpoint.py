#!/usr/bin/env python3
"""Record the published project-authored Bass Rack analyzer checkpoint."""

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
NAME = "Bass Rack spectrum analyzer — MBC pre/post view"
PREVIOUS_NAME = "MBC per-band harmonic modes — native v10 / browser scene v16"
TONEGRID_SOURCE = (
    "https://github.com/gbenselum/tonegrid-source/blob/"
    "a148f8d77df108d98e5be14ebc354c0a29e05820/"
    "Source/Modules/Play/UI/BassRackView.h"
)
TONEGRID_FIFO = (
    "https://github.com/gbenselum/tonegrid-source/blob/"
    "a148f8d77df108d98e5be14ebc354c0a29e05820/"
    "Source/Effects/Multiband/SpectrumFifo.h"
)


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def implementation_reference(
    state: dict[str, object], requested: str | None
) -> str:
    if requested:
        return requested
    latest = state.get("latest_audit", {})
    if latest.get("name") == NAME and latest.get("implementation_commit"):
        return latest["implementation_commit"]
    return "HEAD"


def require_published(commit: str) -> None:
    for reference in ("HEAD", "origin/main"):
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", commit, reference], cwd=ROOT
        )
        if result.returncode != 0:
            raise ValueError(f"implementation commit is not an ancestor of {reference}")


def checkpoint(commit: str) -> dict[str, object]:
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "HeadlessChrome 151 on Linux using the existing local prerecorded "
            "Guitar-TECHS stereo DI; MinGW cross-build passed. No physical "
            "audio endpoint was tested."
        ),
        "feature": (
            "Add a project-authored pre/post spectrum and Low/Mid/High gain-"
            "reduction view to existing Dynamics Multiband Compressor ID "
            "45/display 46. No effect-picker row or active-model membership "
            "change. This is an analysis view, not ToneGrid DSP or sound parity."
        ),
        "category": "Analysis / Dynamics",
        "target_effect": "Existing Dynamics Multiband Compressor ID 45/display 46",
        "documented_source": (
            "The unmerged ToneGrid feature/bassv1 Bass Rack displays pre/post "
            "2048-point spectra, band handles, and gain reduction. Its source "
            "FIFO has no producer/consumer snapshot or slot-ownership protocol; "
            "the branch is not ToneGrid main behavior."
        ),
        "project_controls": (
            "A collapsible browser/WASM panel captures the in-place shared "
            "Float32 signal before and after MBC and its three band gain-"
            "reduction values. An 8,192-frame single-producer/single-consumer "
            "SharedArrayBuffer ring carries seven floats per frame. A Dedicated "
            "Worker computes Hann-windowed 2,048-frame stereo spectra and draws "
            "with OffscreenCanvas; it consumes the newest window and drops stale "
            "frames. Capture stops while the panel is collapsed. No source FIFO, "
            "ToneGrid code/assets, effect row, preset data, audio stage, or fixed "
            "audio latency is added."
        ),
        "verification": {
            "automated": (
                "`make -s test-bass-rack` and `make -s web-smoke-bass-rack` pass; "
                "the browser test uses local prerecorded stereo Guitar-TECHS DI "
                "and verifies bounded snapshots, FFT, band meters, live-heap "
                "non-mutation, and audible output within a 5% separate-capture "
                "RMS tolerance."
            ),
            "continuity": (
                "`make -s web-test-effect-switch-continuity-cached` passes with "
                "no silent blocks, AudioWorklet restart, or chain/WASM memory "
                "growth. This is an automated browser signal-path result, not "
                "physical endpoint listening."
            ),
            "windows": (
                "`make -s windows-cross-build` passes and compiles the shared "
                "MBC per-band reporting API for MinGW. The analysis panel is a "
                "browser/WASM UI; no native Windows chart exists."
            ),
            "cpu_memory_latency": (
                "HeadlessChrome 151 worker FFT/canvas time measured 1.08% of "
                "wall-time. The 8,192-frame ring uses 229,408 B; preallocated "
                "AudioWorklet tap scratch uses 65,536 B; worker backing stores "
                "use 1,128,000 B including the 800x300 canvas estimate. Total "
                "known backing memory is 1,422,944 B (about 1.36 MiB), excluding "
                "JavaScript runtime/object overhead. The Worklet timer rounded "
                "capture-off and capture-on MBC p95 to 1,000,000 ns (37.5% of "
                "the 2.6667 ms budget); its 1 ms resolution cannot establish an "
                "incremental callback CPU delta. No fixed audio latency or "
                "callback allocation is added."
            ),
            "audio_boundary": (
                "Hardware ADC is at capture and DAC at render; each host converts "
                "endpoint PCM to Float32 once before the graph and encodes the "
                "final output once. Effects share the same Float32 stream. The "
                "Bass Rack tap is an observational copy and adds no per-effect "
                "ADC, DAC, PCM-format, or device-rate conversion."
            ),
        },
        "remaining": [
            "Manual listening and physical endpoint playback remain open.",
            "Physical Android/Linux/Windows target-device timing remains unverified.",
            "The eight macro presets and saved Bass Rack state are a separate implementation item.",
            "Native Windows chart UI is not implemented; MinGW validates the shared MBC API only.",
        ],
        "official_sources": [
            {
                "title": "ToneGrid Bass Rack view, unmerged feature/bassv1 snapshot",
                "url": TONEGRID_SOURCE,
                "revision": (
                    "Commit a148f8d77df108d98e5be14ebc354c0a29e05820; checked "
                    "2026-12-19. This branch is unmerged and is not ToneGrid main behavior."
                ),
            },
            {
                "title": "ToneGrid spectrum FIFO, unmerged feature/bassv1 snapshot",
                "url": TONEGRID_FIFO,
                "revision": (
                    "Commit a148f8d77df108d98e5be14ebc354c0a29e05820; inspected "
                    "2026-12-19. Multifx does not copy its unsynchronized FIFO."
                ),
            },
        ],
        "source_urls": [TONEGRID_SOURCE, TONEGRID_FIFO],
        "qualification": (
            "This independently authored analysis view does not reproduce the "
            "source's 30 Hz presentation, band handles, macro presets, saved "
            "state, FFT implementation, DSP, or sound. No ToneGrid code or assets "
            "were copied; its application source is AGPL-3.0-only."
        ),
        "implementation_commit": commit,
        "status": (
            f"Implementation commit {commit} is published on upstream main. "
            "Snapshot-ring, FFT, panel, browser/WASM, effect/preset continuity, "
            "Windows cross-build, documentation, and research checks pass. "
            "Manual listening, physical endpoints, macro presets, and saved "
            "Bass Rack state remain open."
        ),
    }


def update_state(state: dict[str, object], commit: str) -> dict[str, object]:
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed; reconcile before recording")
    if state.get("latest_audit", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("latest audit changed; reconcile before recording")
    if any(item.get("name") == NAME for item in state.get("completed_checkpoints", [])):
        raise ValueError("checkpoint already exists in completed_checkpoints")
    if any(item.get("name") == NAME for item in state.get("active_goal_checkpoints", [])):
        raise ValueError("checkpoint already exists in active_goal_checkpoints")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed; preserve and reconcile it")

    record = checkpoint(commit)
    previous = copy.deepcopy(state["current_checkpoint"])
    result = copy.deepcopy(state)
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": "Analysis / Dynamics",
        "target_effect": "Existing Dynamics Multiband Compressor ID 45/display 46",
        "status": record["status"],
    }
    result["previous_checkpoint_commit"] = commit
    result["latest_audit"] = copy.deepcopy(record)
    result["completed_checkpoints"].insert(0, copy.deepcopy(record))
    result["active_goal_checkpoints"].insert(0, copy.deepcopy(record))
    return result


def verify_state(state: dict[str, object], commit: str) -> None:
    expected = checkpoint(commit)
    if state.get("latest_audit") != expected:
        raise ValueError("latest_audit does not match the published Bass Rack checkpoint")
    if not state.get("completed_checkpoints") or state["completed_checkpoints"][0] != expected:
        raise ValueError("completed_checkpoints head does not match")
    if not state.get("active_goal_checkpoints") or state["active_goal_checkpoints"][0] != expected:
        raise ValueError("active_goal_checkpoints head does not match")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to Bass Rack analyzer")
    if state.get("previous_checkpoint_commit") != commit:
        raise ValueError("previous_checkpoint_commit does not match")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was changed")


def write_atomic(path: Path, state: dict[str, object]) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False
    ) as temporary:
        temporary.write(json.dumps(state, ensure_ascii=False, indent=2) + "\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    parser.add_argument("--implementation-commit")
    args = parser.parse_args()
    path = ROOT / "research-state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    commit = git_text(
        "rev-parse", implementation_reference(state, args.implementation_commit)
    )
    require_published(commit)

    if args.action == "verify":
        verify_state(state, commit)
        print(
            "Verified published Bass Rack analyzer record; "
            f"completed={len(state['completed_checkpoints'])} "
            f"active={len(state['active_goal_checkpoints'])} "
            f"independent_queue={len(state['next_research'])}."
        )
        return 0

    if state.get("latest_audit", {}).get("name") == NAME:
        if args.action != "plan":
            verify_state(state, commit)
        print("Bass Rack analyzer checkpoint is already recorded.")
        return 0

    updated = update_state(state, commit)
    if args.action == "plan":
        print(
            f"implementation commit: {commit}\n"
            f"completed: {len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}\n"
            f"active: {len(state['active_goal_checkpoints'])} -> "
            f"{len(updated['active_goal_checkpoints'])}\n"
            f"independent research queue preserved: {len(updated['next_research'])}"
        )
    else:
        write_atomic(path, updated)
        print("Updated research-state.json with the published Bass Rack checkpoint.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
