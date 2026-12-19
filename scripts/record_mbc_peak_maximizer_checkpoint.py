#!/usr/bin/env python3
"""Record the published project-authored MBC peak-maximizer checkpoint."""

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
NAME = "ToneGrid TRI-COMP — independent MBC sample-peak maximizer"
PREVIOUS_NAME = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
TRICOMP = (
    "https://github.com/gbenselum/tonegrid-source/blob/"
    "a148f8d77df108d98e5be14ebc354c0a29e05820/"
    "Source/Effects/TriComp/TriCompProcessor.h"
)
TRICOMP_DIFF = (
    "https://github.com/gbenselum/tonegrid-source/compare/"
    "d1c6c58d9d4c36f3e6686228d0570c43df66004e..."
    "a148f8d77df108d98e5be14ebc354c0a29e05820"
)


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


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
            "ToneGrid feature/bassv1 TRI-COMP is an unmerged source reference; "
            "it is not ToneGrid main behavior."
        ),
        "feature": (
            "Add a separate project-authored optional sample-peak maximizer to "
            "existing Dynamics Multiband Compressor ID 45/display 46. No picker "
            "entry or active-model membership change."
        ),
        "category": "Dynamics",
        "picker_index": 45,
        "display_number": 46,
        "documented_controls": (
            "The pinned ToneGrid feature/bassv1 TRI-COMP source documents band "
            "compression, linked gain reduction, harmonic modes, and an optional "
            "80 Hz low-band audio high-pass; it does not document a sample-peak "
            "maximizer or automatic 0 dBFS normalization. This project control "
            "is independently specified."
        ),
        "project_controls": (
            "Peak maximize is Off by default, stereo-linked, targets 0 dBFS, "
            "allows at most +24 dB, applies immediate peak reduction, and has "
            "250 ms recovery. Disable ramps gain to unity over 8 ms while "
            "retaining the sample ceiling. It has no lookahead, true-peak "
            "oversampling, audio buffer, or fixed latency."
        ),
        "verification": {
            "native_and_host": (
                "make -s test-multiband-compressor passes native sustained-tone "
                "ceiling/stereo-link/default/toggle/allocation tests, the Windows "
                "WASAPI parser/processor tests, and offline CLI coverage."
            ),
            "browser_wasm": (
                "make -s web-test-multiband-compressor-cached passes HeadlessChrome "
                "151 using local prerecorded Guitar-TECHS stereo DI. With 0.1 "
                "input peak, enabled/disabled peaks are 0.62199/0.07312, a "
                "gain multiple of 8.506. This transient does not reach the app's "
                "-1 dBFS output limiter; no full-scale result is claimed for it. "
                "WASM slot 33 maps correctly and the default remains Off."
            ),
            "continuity_and_boundaries": (
                "make -s test-realtime-graph-switcher test-preset-graph-runtime "
                "test-windows-switch-continuity test-android-audio-boundary "
                "test-linux-jack-preset-graph and "
                "make -s web-test-effect-switch-continuity-cached pass. "
                "Effect and preset handoffs stay audible on tested routes."
            ),
            "windows": "make -s windows-cross-build passes the MinGW build.",
            "performance": (
                "AMD Ryzen 9 5950X Release, 48 kHz stereo/128 frames, 3,000 "
                "warm-up and 20,000 measured callbacks: enabled p50/p95/p99/"
                "p99.9/max is 0.3773/0.3795/0.6518/0.8378/1.2150% of the "
                "2.6667 ms deadline; manual default p95 is 0.4587%. Both have "
                "zero misses and allocations; this single run does not establish "
                "an incremental CPU delta."
            ),
            "memory_latency": (
                "MBC state is 2,344 B native and 2,328 B active WASM; this adds "
                "32 B native and 28 B WASM versus the prior MBC build. No buffer, "
                "process allocation, or fixed algorithmic latency is added."
            ),
            "audio_boundary": (
                "Host capture decodes endpoint PCM once where required, effects "
                "share Float32, and final output is encoded once. No per-effect "
                "ADC, DAC, or PCM conversion is introduced."
            ),
        },
        "remaining": [
            "Human listening and physical Windows endpoint playback remain manual.",
            "Physical Android/Linux/Windows target-device timing remains unverified.",
            "Preset persistence for this new control was not asserted by these tests.",
        ],
        "official_sources": [
            {
                "title": "ToneGrid TRI-COMP source, unmerged feature/bassv1 snapshot",
                "url": TRICOMP,
                "revision": (
                    "Commit a148f8d77df108d98e5be14ebc354c0a29e05820; checked "
                    "2026-12-19. The branch is three commits ahead of pinned main "
                    "d1c6c58d9d4c36f3e6686228d0570c43df66004e and is unmerged."
                ),
            },
            {
                "title": "ToneGrid feature/bassv1 comparison",
                "url": TRICOMP_DIFF,
                "revision": "Compared to pinned ToneGrid main on 2026-12-19.",
            },
        ],
        "source_urls": [TRICOMP, TRICOMP_DIFF],
        "qualification": (
            "The optional peak maximizer is independently project-authored and "
            "is not a documented ToneGrid TRI-COMP control. No ToneGrid source, "
            "asset, algorithm, setting, DSP, or sound parity is claimed."
        ),
        "implementation_commit": commit,
        "status": (
            f"Implementation commit {commit} is published on upstream main. "
            "Focused native, offline, browser/WASM, portable Windows, preset/effect "
            "continuity, Android/Linux boundary, benchmark, and MinGW checks pass. "
            "Manual listening and physical-device checks remain open."
        ),
    }


def write_atomic(path: Path, value: dict[str, object]) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False
    ) as temporary:
        temporary.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def update_state(commit: str) -> dict[str, object]:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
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
    state["updated"] = DATE
    state["previous_checkpoint"] = previous
    state["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": "Dynamics",
        "picker_index": 45,
        "display_number": 46,
        "status": record["status"],
    }
    state["previous_checkpoint_commit"] = commit
    state["latest_audit"] = record
    state["completed_checkpoints"].insert(0, copy.deepcopy(record))
    state["active_goal_checkpoints"].insert(0, copy.deepcopy(record))
    return state


def verify(commit: str) -> None:
    require_published(commit)
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    expected = checkpoint(commit)
    if state.get("latest_audit") != expected:
        raise ValueError("latest_audit does not match the published MBC checkpoint")
    if not state.get("completed_checkpoints") or state["completed_checkpoints"][0] != expected:
        raise ValueError("completed_checkpoints head does not match")
    if not state.get("active_goal_checkpoints") or state["active_goal_checkpoints"][0] != expected:
        raise ValueError("active_goal_checkpoints head does not match")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to the MBC checkpoint")
    if state.get("previous_checkpoint_commit") != commit:
        raise ValueError("previous_checkpoint_commit does not match")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was changed")
    print(
        "Verified published MBC peak-maximizer record; "
        f"completed={len(state['completed_checkpoints'])} "
        f"active={len(state['active_goal_checkpoints'])} "
        f"independent_queue={len(state['next_research'])}."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    parser.add_argument("--implementation-commit")
    args = parser.parse_args()
    path = ROOT / "research-state.json"
    current = json.loads(path.read_text(encoding="utf-8"))
    already_recorded = (
        current.get("latest_audit", {}).get("name") == NAME
        and any(item.get("name") == NAME for item in current.get("completed_checkpoints", []))
    )
    recorded_commit = current.get("latest_audit", {}).get("implementation_commit")
    if args.implementation_commit:
        commit = git_text("rev-parse", args.implementation_commit)
    elif current.get("latest_audit", {}).get("name") == NAME and recorded_commit:
        commit = git_text("rev-parse", recorded_commit)
    else:
        commit = git_text("rev-parse", "HEAD")
    if args.action == "verify":
        verify(commit)
        return 0
    require_published(commit)
    if already_recorded:
        if current.get("previous_checkpoint_commit") != commit:
            raise ValueError("checkpoint is recorded against a different commit")
        verify(commit)
        return 0

    updated = update_state(commit)
    if args.action == "plan":
        print(
            f"implementation commit: {commit}\n"
            f"completed: {len(current['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}\n"
            f"active: {len(current['active_goal_checkpoints'])} -> "
            f"{len(updated['active_goal_checkpoints'])}\n"
            f"independent research queue preserved: {len(updated['next_research'])}"
        )
    else:
        write_atomic(path, updated)
        print(f"Updated research-state.json for published implementation {commit}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
