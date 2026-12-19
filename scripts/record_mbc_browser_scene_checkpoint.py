#!/usr/bin/env python3
"""Record browser scene persistence for the MBC peak-maximizer control."""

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
NAME = "MBC browser scene persistence — Peak Maximize"
PREVIOUS_NAME = "ToneGrid TRI-COMP — independent MBC sample-peak maximizer"
IMPLEMENTATION_COMMIT = "5ab45f9aaa973c41dfcdd7db397552fefcb1a8f3"
STATUS = (
    f"Browser scene/share persistence is published in {IMPLEMENTATION_COMMIT} "
    "on upstream main. Browser v14 retains Peak Maximize, v1-v13 scenes default "
    "it Off, and invalid values reject before mutation. No silent transition "
    "blocks or Worklet restart were observed. The combined MBC-enable plus "
    "scene restore reached a 0.057218 adjacent-sample step versus the generic "
    "0.025504 limit; it is not claimed click-free. Native/versioned preset and "
    "Windows/Linux persistence remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "HeadlessChrome 151 on Linux with the existing local prerecorded "
        "Guitar-TECHS stereo DI. No physical endpoint was tested."
    ),
    "feature": (
        "Persist the existing project-authored MBC Peak Maximize boolean in "
        "browser-local effect scenes and the reviewed portable scene-share "
        "format; add no effect row or DSP."
    ),
    "category": "Dynamics / browser scene persistence",
    "picker_index": 45,
    "display_number": 46,
    "project_controls": {
        "browser_scene_schema": 14,
        "share_schema": 1,
        "parameter": "multiband-compressor.peak_maximize",
        "type": "strict boolean",
        "default_for_legacy_schemas": False,
        "transition_frames": 256,
        "scope": "browser scenes and reviewed portable scene share only",
    },
    "verification": {
        "scene_share": (
            "make -s web-test-scene-share passes: v14 retains true through "
            "export/import, v13 browser storage remains readable without an "
            "invented MBC value, malformed values reject before mutation, and "
            "the test performs no network or device requests. Control-only "
            "persistence adds 0% DSP callback work."
        ),
        "playback_and_restore": (
            "make -s web-test-effect-switch-continuity-cached passes with the "
            "local prerecorded stereo guitar DI. A v14 restore retains true; "
            "legacy v13 restores Off. The same Worklet remains active, with "
            "no silent blocks. MBC/chain/WASM memory stays 2,328 / 103,907,084 "
            "/ 120,848,384 B. Parameter-only restore maximum step is 0.003927."
        ),
        "combined_transition": (
            "Enabling MBC and restoring Peak Maximize together has no silent "
            "blocks or Worklet restart, but measured maximum adjacent-sample "
            "step is 0.057218 against the generic 0.025504 limit. This does "
            "not meet the generic click-step bound and is not claimed "
            "click-free; investigate separately."
        ),
        "audio_boundary": (
            "This persistence change adds no processing stage or conversion. "
            "Endpoint capture decodes once, effects share Float32, and final "
            "render encodes once; no per-effect ADC/DAC or PCM conversion."
        ),
        "documentation": (
            "README.md, IMPLEMENTATION_CHECKLIST.md, and LATENCY_AND_QUALITY.md "
            "record browser schema v14, compatibility, measured continuity, "
            "and the remaining native/host persistence scope."
        ),
    },
    "remaining": [
        "Add the parameter to strict versioned native preset save/import and Windows/Linux saved-preset paths, with legacy Off defaults and continuity tests.",
        "Reduce and regression-test the combined MBC-enable plus Peak Maximize scene-restore sample step.",
        "Physical listening and sustained Android/Linux/Windows device validation remain manual.",
    ],
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
    "qualification": (
        "This is persistence for an independently project-authored Multifx "
        "control. It makes no ToneGrid source, DSP, or sound-parity claim."
    ),
}


def require_published(commit: str) -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    if git("rev-parse", "HEAD") != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, "origin/main"],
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
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed; preserve it")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError(f"{key} must remain a list of objects")
        if any(row.get("name") == NAME for row in rows):
            raise ValueError(f"{NAME} already exists in {key}")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(result["current_checkpoint"])
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": "Dynamics / browser scene persistence",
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
        raise ValueError("latest_audit does not match the browser scene checkpoint")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        if not isinstance(rows, list) or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} head does not match the browser scene checkpoint")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to browser scene persistence")
    if state.get("previous_checkpoint_commit") != IMPLEMENTATION_COMMIT:
        raise ValueError("previous_checkpoint_commit does not match the implementation")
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


def git(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published(IMPLEMENTATION_COMMIT)
    path = ROOT / "research-state.json"
    current = json.loads(path.read_text(encoding="utf-8"))

    if args.action == "verify":
        verify_state(current)
        print(
            "Verified MBC browser scene checkpoint; "
            f"completed={len(current['completed_checkpoints'])}, "
            f"queue={len(current['next_research'])}, independent cursors preserved."
        )
        return 0

    updated = update_state(current)
    if args.action == "plan":
        print(
            f"published implementation commit: {IMPLEMENTATION_COMMIT}\n"
            f"completed: {len(current['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}\n"
            f"active: {len(current['active_goal_checkpoints'])} -> "
            f"{len(updated['active_goal_checkpoints'])}\n"
            "preserves the independent 19-item queue and research cursors"
        )
    else:
        write_atomic(path, updated)
        verify_state(json.loads(path.read_text(encoding="utf-8")))
        print(f"Recorded browser scene persistence for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
