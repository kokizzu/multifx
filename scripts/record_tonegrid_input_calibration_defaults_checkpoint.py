#!/usr/bin/env python3
"""Record durable user-local NAM interface-calibration defaults."""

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
DATE = "2026-12-20"
NAME = "ToneGrid-inspired per-user input-calibration defaults"
IMPLEMENTATION_COMMIT = "c4ab357fb383c46d8e7587d46e1278e2d25ccfc3"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "NAM interface calibration and user-local profile persistence",
    "source_revision": {
        "main": TONEGRID_MAIN,
        "checked_at": DATE,
    },
    "feature": (
        "Load the existing bounded, machine-local NAM input-calibration store "
        "from a per-user Windows/Linux default path, while preserving an explicit "
        "path override and neutral behavior for missing or invalid stores."
    ),
    "project_controls": (
        "Windows uses %LOCALAPPDATA%/Multifx/input-calibration.json. Linux uses "
        "$XDG_CONFIG_HOME/multifx/input-calibration.json, falling back to "
        "$HOME/.config/multifx/input-calibration.json. "
        "--input-calibration-profile FILE overrides either path. Linux resolves "
        "the default only in saved-preset mode with exactly one explicitly "
        "selected capture-port label per channel; these labels are session keys, "
        "not durable physical-device identities. Missing profiles are neutral. "
        "Malformed/unreadable profiles warn and remain neutral; profile creation "
        "refuses to overwrite an unreadable store. Saving creates missing parent "
        "directories and retains atomic file replacement."
    ),
    "verification": {
        "profiles": (
            "make -s test-input-calibration-profile and "
            "make -s test-input-calibration-measurement pass. Coverage includes "
            "absolute platform roots, XDG/HOME fallback, explicit override, "
            "missing/loaded/invalid stores, parent creation, and bounded exact "
            "Windows/JACK route identities."
        ),
        "hosts": (
            "make -s test-linux-jack-host passes 13/13, including isolated XDG "
            "default-store selection; make -s test-windows-preset-host passes its "
            "MinGW/Wine CLI smoke. Native profile tests cover the Windows path "
            "helper and override selector; Wine checks the default-path help text "
            "and option parser, not a real WASAPI endpoint."
        ),
        "audio_route": (
            "Native preset/WASAPI graph, Linux JACK, Android boundary, browser "
            "local-guitar continuity, and Windows switch-continuity targets pass. "
            "The profile is read and resolved on the control path. It adds 0% "
            "callback DSP, no audio buffer, no endpoint PCM conversion, and no "
            "effect-switch latency. Physical interface identity/calibration "
            "remains host-dependent and is not inferred."
        ),
        "repository": (
            "make -s test-docs verifies 326 requirements / 354 rows; "
            "make -s research-verify verifies the research ledger; "
            "git diff --check passes."
        ),
    },
    "remaining": [
        "Verify actual electrical calibration and physical Windows/JACK endpoints manually.",
        "Android app-side profile creation and durable Android/Linux physical-device identity remain open.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/UserPedalLibrary.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/NamCalibrationMetadata.h",
        ]
    },
    "qualification": (
        "This is independent Multifx profile-path and host behavior. No ToneGrid "
        "code, assets, captures, or calibration values were copied. JACK port "
        "labels do not prove a persistent physical interface identity."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Implementation {IMPLEMENTATION_COMMIT} is published on kokizzu/multifx "
        "main. Linux and Windows host checks plus calibration/profile and "
        "cross-platform audio-switch regressions pass; manual physical endpoint "
        "verification remains open."
    ),
}


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("active_goal_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("active_goal_checkpoints must remain a list of objects")
    return value


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(source)
    matches = [item for item in records(result) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate calibration-default checkpoint records found")
    if matches and matches[0] != RECORD:
        raise ValueError("existing calibration-default checkpoint differs")
    if not matches:
        records(result).append(copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def git_text(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()


def require_published_implementation() -> None:
    if git_text("symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    if git_text("remote", "get-url", "origin") not in {
        "ssh://git@github.com/kokizzu/multifx.git",
        "git@github.com:kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx",
    }:
        raise ValueError("origin is not kokizzu/multifx")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "origin/main"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def atomic_write(state: dict[str, object]) -> None:
    text = json.dumps(state, ensure_ascii=False, indent=2) + "\n"
    descriptor, temporary = tempfile.mkstemp(
        prefix="research-state.input-calibration-defaults.",
        suffix=".tmp", dir=STATE_PATH.parent,
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, STATE_PATH)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def run_tests() -> None:
    source = {
        "active_goal_checkpoints": [],
        "next_research": [{"id": "independent-1"}],
        "continuation_cursor": {"next": "keep"},
        "capability_audit_cursor": {"next": "also-keep"},
        "current_checkpoint": {"name": "independent-current"},
    }
    updated = build_updated_state(source)
    if len(records(updated)) != 1 or records(updated)[0] != RECORD:
        raise AssertionError("the checkpoint is not appended exactly once")
    for key in ("next_research", "continuation_cursor", "capability_audit_cursor", "current_checkpoint"):
        if updated[key] != source[key]:
            raise AssertionError(f"independent state field changed: {key}")
    if build_updated_state(updated) != updated:
        raise AssertionError("recording the same checkpoint is not idempotent")
    conflicting = copy.deepcopy(updated)
    records(conflicting)[0]["status"] = "different"
    try:
        build_updated_state(conflicting)
    except ValueError:
        pass
    else:
        raise AssertionError("a conflicting checkpoint was not rejected")
    print("Calibration-default checkpoint tests passed (4 checks).")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify", "test"))
    arguments = parser.parse_args()
    if arguments.action == "test":
        run_tests()
        return 0
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if arguments.action == "plan":
        print(f"checkpoint={NAME}")
        print(f"implementation_commit={IMPLEMENTATION_COMMIT}")
        print(f"active_goal_checkpoints={len(records(state))} -> {len(records(updated))}")
        print(f"research_queue_preserved={len(state['next_research'])}")
        return 0
    if arguments.action == "apply":
        atomic_write(updated)
        print(f"recorded={NAME}")
        return 0
    if updated != state:
        raise ValueError("calibration-default checkpoint is missing from research-state.json")
    print(f"verified={NAME}; active_goal_checkpoints={len(records(state))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
