#!/usr/bin/env python3
"""Record the published Windows/Linux ThreeBandDrive FIR authoring checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-24"
NAME = "ThreeBandDrive Windows/Linux FIR WAV authoring"
PREVIOUS_NAME = "ThreeBandDrive native custom cabinet FIR preset v2"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
ROADMAP_REMAINING_BEFORE = (
    "ThreeBandDrive's 23 ordinary base controls persist through native preset v1, "
    "browser scene v17, and browser native-v10 preset/share flows. Native stage "
    "effect version 2 now persists up to 512 rate-bound Float32 FIR taps and "
    "scene-level enable/disable; the Windows preset Save As path preserves this "
    "state. Browser scenes and shares still omit the FIR. Windows/Linux WAV-to-preset "
    "authoring controls, Android app integration, frequency-dependent and "
    "fractional-sample phase alignment, Bass mode, and Bass Rack macros remain "
    "open; no ToneGrid code/assets or DSP/sound parity is claimed."
)
ROADMAP_REMAINING_AFTER = (
    "ThreeBandDrive's 23 ordinary base controls persist through native preset v1, "
    "browser scene v17, and browser native-v10 preset/share flows. Native stage "
    "effect version 2 persists up to 512 rate-bound Float32 FIR taps and "
    "scene-level enable/disable. Windows/Linux preset-host CLIs now author this "
    "state from mono 48 kHz WAV with 1–512 taps using explicit on/off and Save As. "
    "Browser scenes and shares still omit the FIR. Android app integration, "
    "frequency-dependent and fractional-sample phase alignment, Bass mode, and "
    "Bass Rack macros remain open; no ToneGrid code/assets or DSP/sound parity "
    "is claimed."
)
STATUS_TEMPLATE = (
    "Published in {commit} and verified on upstream main. Windows and Linux "
    "preset-host CLIs import mono 48 kHz PCM/float32 WAV into ThreeBandDrive "
    "effect v2 with 1–512 taps, require explicit on/off and Save As, preserve "
    "the source preset, and validate the candidate graph before writing. Focused "
    "Linux offline CLI tests and a MinGW/Wine Windows CLI test pass for exact "
    "tap/rate round-trip, the 512-tap boundary, bypass, duplicate/unknown stages, "
    "invalid rate, stereo, excessive taps, and incompatible mixed edits. This "
    "control-only operation adds 0% callback DSP, callback audio memory, buffering, "
    "endpoint conversion, and playback latency; temporary importer memory and "
    "control-path CPU/RSS are unmeasured. Browser scene/share persistence, Android "
    "app integration, full-band/fractional phase alignment, and physical playback "
    "remain open."
)
NEXT_FEATURE = (
    "Windows/Linux offline WAV-to-preset authoring is published. Next review the "
    "versioned browser scene/share schemas for safe native ThreeBandDrive FIR v2 "
    "round-trip, keeping session import and persisted coefficients distinct and "
    "rejecting unsupported state without mutation. Android has no app/Gradle UI "
    "boundary. Separately evaluate frequency-dependent/fractional-sample phase "
    "alignment and retain manual physical playback/listening; preserve independent "
    "device and source-research cursors."
)


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published(commit: str) -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    for ref in ("FETCH_HEAD", "origin/main"):
        if git("rev-parse", ref) != head:
            raise ValueError("fetch and synchronize main with origin/main first")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def unique_roadmap(records: list[dict[str, object]]) -> dict[str, object]:
    matches = [record for record in records if record.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source roadmap")
    return matches[0]


def checkpoint_record(commit: str) -> dict[str, object]:
    status = STATUS_TEMPLATE.format(commit=commit)
    return {
        "name": NAME,
        "date": DATE,
        "category": "ThreeBandDrive offline preset authoring",
        "feature": (
            "Import an exact-rate mono WAV into one or more ThreeBandDrive v1/v2 "
            "stages and save native v2 tap state through offline Windows/Linux "
            "preset-host commands."
        ),
        "verification": {
            "linux": (
                "make -s test-linux-jack-stage-parameter-save-as passes 1/1 "
                "without starting JACK. It verifies v1-to-v2 import, taps/rate, "
                "explicit on/off, exact 512-tap acceptance, 513-tap/stereo/wrong-rate "
                "rejection, unsupported stage, missing Save As, and rejection of "
                "mixed graph edits while preserving the source."
            ),
            "windows": (
                "make -s test-windows-preset-fir-authoring passes the MinGW host "
                "cross-build and the focused Wine CLI regression for the same "
                "authoring and rejection paths, plus duplicate-stage rejection. "
                "This is not physical Windows endpoint playback."
            ),
            "performance_and_audio_path": (
                "No realtime processor, callback state, sample buffer, graph "
                "transition, or endpoint conversion is added by offline authoring: "
                "0% incremental callback DSP and 0 frames added latency. Stored "
                "taps remain capped at 2,048 B per stage; temporary importer "
                "memory and control-path CPU/RSS are unmeasured."
            ),
            "docs_and_repository": (
                "make -s test-docs passes (325 source requirements / 354 tracked "
                "rows). The implementation and docs commit is verified on upstream "
                "main at zero ahead/behind; research-state, JSON, and diff checks "
                "are recorded in the following ledger commit."
            ),
        },
        "remaining": [
            "Browser scene/share codecs still omit native ThreeBandDrive FIR v2; the browser WAV import remains session-only.",
            "Android has no app/Gradle UI project for app-side import or saved-state integration.",
            "Frequency-dependent/fractional-sample phase alignment, physical endpoint playback, and human listening remain open.",
        ],
        "qualification": (
            "The CLI is an offline preset authoring path, not active-playback FIR "
            "replacement or a graphical editor. Input must be mono at the exact "
            "48 kHz host graph rate; normalization and resampling are not performed. "
            "No new effect algorithm or DSP/sound parity claim is introduced."
        ),
        "implementation_commit": commit,
        "status": status,
    }


def build_updated_state(source: dict[str, object], commit: str) -> dict[str, object]:
    records = source.get("completed_checkpoints")
    active = source.get("active_goal_checkpoints")
    queue = source.get("next_research")
    current = source.get("current_checkpoint")
    latest = source.get("latest_audit")
    continuation = source.get("continuation_cursor")
    if (not isinstance(records, list) or not isinstance(active, list) or
            not isinstance(queue, list) or not isinstance(current, dict) or
            not isinstance(latest, dict) or not isinstance(continuation, dict)):
        raise ValueError("research checkpoint ledger shape changed")
    if len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")

    record = checkpoint_record(commit)
    if latest.get("name") == NAME:
        verify_state(source, commit)
        return copy.deepcopy(source)
    if current.get("name") != PREVIOUS_NAME or latest.get("name") != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed; reconcile before recording")
    if source.get("previous_checkpoint_commit") != "e6c834cce62c55134b6abf7e0a2b11ecf8c3fdc7":
        raise ValueError("native FIR persistence commit changed; reconcile first")
    if any(item.get("name") == NAME for item in records + active):
        raise ValueError("FIR authoring checkpoint already exists away from ledger head")

    result = copy.deepcopy(source)
    roadmap = unique_roadmap(result["completed_checkpoints"])
    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list) or not all(isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining items changed shape")
    matches = [item for item in remaining if item == ROADMAP_REMAINING_BEFORE]
    if len(matches) != 1:
        raise ValueError("expected exactly one pre-authoring roadmap item")
    remaining[remaining.index(ROADMAP_REMAINING_BEFORE)] = ROADMAP_REMAINING_AFTER

    result["previous_checkpoint"] = copy.deepcopy(current)
    result["previous_checkpoint_commit"] = source["previous_checkpoint_commit"]
    result["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": record["category"],
        "status": record["status"],
    }
    result["latest_audit"] = copy.deepcopy(record)
    result["completed_checkpoints"].insert(0, copy.deepcopy(record))
    result["active_goal_checkpoints"].insert(0, copy.deepcopy(record))
    result["continuation_cursor"]["next_feature"] = NEXT_FEATURE
    result["updated"] = DATE
    verify_state(result, commit)
    return result


def verify_state(state: dict[str, object], commit: str) -> None:
    record = checkpoint_record(commit)
    records = state.get("completed_checkpoints")
    active = state.get("active_goal_checkpoints")
    if (not isinstance(records, list) or not records or records[0] != record or
            not isinstance(active, list) or not active or active[0] != record):
        raise ValueError("FIR authoring checkpoint is missing from ledger heads")
    if state.get("latest_audit") != record:
        raise ValueError("latest_audit does not match FIR authoring checkpoint")
    current = state.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") != NAME:
        raise ValueError("current_checkpoint does not point to FIR authoring")
    latest = state.get("latest_audit")
    if not isinstance(latest, dict) or latest.get("implementation_commit") != commit:
        raise ValueError("latest_audit is not tied to the implementation commit")
    if (state.get("previous_checkpoint_commit") !=
            "e6c834cce62c55134b6abf7e0a2b11ecf8c3fdc7" or
            state.get("previous_checkpoint", {}).get("name") != PREVIOUS_NAME):
        raise ValueError("native FIR preset v2 checkpoint was not preserved")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    roadmap = unique_roadmap(records)
    if ROADMAP_REMAINING_AFTER not in roadmap.get("remaining", []):
        raise ValueError("ToneGrid roadmap did not record host FIR authoring")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor does not point to next FIR work")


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
    parser.add_argument("--implementation-commit", required=True)
    arguments = parser.parse_args()
    require_published(arguments.implementation_commit)
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state, arguments.implementation_commit)
    if arguments.action == "verify":
        if state != updated:
            raise ValueError("FIR authoring checkpoint is not fully recorded")
        verify_state(state, arguments.implementation_commit)
        print(f"Verified {NAME}; completed={len(state['completed_checkpoints'])}, queue=19.")
    elif updated == state:
        print(f"{NAME} is already applied.")
    elif arguments.action == "plan":
        print(f"will record {NAME} for {arguments.implementation_commit}")
        print(
            f"completed checkpoints: {len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}"
        )
        print("the independent 19-item research queue is preserved")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded {NAME} for {arguments.implementation_commit}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
