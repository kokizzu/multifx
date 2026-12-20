#!/usr/bin/env python3
"""Record the tested NAM embedded calibration-metadata status checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-20"
NAME = "ToneGrid-inspired NAM embedded calibration metadata status"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    return {
        "name": NAME,
        "date": DATE,
        "category": "NAM embedded input/output level metadata",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "verified_at": DATE,
        },
        "feature": (
            "Expose a read-only Missing, Partial, Complete, or Invalid status for "
            "embedded NAM input/output dBu metadata without rewriting the model."
        ),
        "project_policy": (
            "The inclusive -60..+60 dBu check is an explicit Multifx acceptance "
            "bound for automatic input calibration, not a NAM-wide file-format "
            "requirement. Out-of-policy embedded levels are shown as Invalid and "
            "leave automatic input calibration neutral. Machine-local ADC profiles "
            "remain in ProfileStore and are not copied into NAM sidecars. This "
            "status does not apply output gain."
        ),
        "verification": {
            "native_tests": (
                "make -s test-nam-model-inspector test-nam-model-runtime "
                "test-nam-model-library test-nam-model-library-preset-attachment "
                "passes. Tests cover all four states, inclusive project bounds, "
                "non-finite parser rejection, no mutation, partial metadata, "
                "out-of-policy neutral input calibration, exact neutral audio, "
                "and sidecar privacy."
            ),
            "windows": (
                "make -s windows-build-nam-model-library-preset-attachment compiles "
                "the changed inspector and runtime code with MinGW. It does not run "
                "Windows filesystem or physical WASAPI tests."
            ),
            "audio_boundary": (
                "Status is computed from model inspection metadata and adds no audio "
                "callback work, buffers, PCM conversions, or latency. The model's "
                "existing Float32 input multiply remains the sole calibration pass; "
                "invalid embedded levels leave the automatic correction at 0 dB."
            ),
        },
        "remaining": [
            "Expose the status in user-facing NAM library/model inspection flows across supported hosts.",
            "Keep endpoint profile creation and exact machine-local identity separate from model sidecars; verify physical ADC behavior manually.",
        ],
        "official_sources": {
            "urls": [
                f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
                f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/NamCalibrationMetadata.h",
                f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/UserPedalLibrary.h",
            ]
        },
        "qualification": (
            "The status and neutral fallback are project-authored and do not claim "
            "universal NAM metadata bounds or ToneGrid DSP parity. ToneGrid main "
            f"was rechecked at {TONEGRID_MAIN}. No ToneGrid code or content assets were copied."
        ),
        "implementation_commit": commit,
        "status": (
            f"Published in {commit}. Native inspector, runtime, library, and attachment "
            "regressions pass; targeted MinGW compiles the changed production code. "
            "The metadata status adds 0% callback work by construction; no CPU "
            "percentage was measured because the query is outside DSP processing."
        ),
    }


def validate_state(source: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = source.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before recording this checkpoint")
    if source.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("the implementation checkpoint base changed")
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = source.get(key)
        if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
            raise ValueError(f"{key} must remain a list of checkpoint objects")


def build_updated_state(
    source: dict[str, object], commit: str
) -> dict[str, object]:
    validate_state(source)
    expected = checkpoint(commit)
    updated = copy.deepcopy(source)
    records = updated["active_goal_checkpoints"]
    existing = [item for item in records if item.get("name") == NAME]
    if existing:
        if len(existing) != 1 or existing[0] != expected:
            raise ValueError("a different checkpoint record already exists")
        return updated
    records.append(expected)
    updated["updated"] = DATE
    return updated


def implementation_commit_for_state(source: dict[str, object], head: str) -> str:
    validate_state(source)
    if not re.fullmatch(r"[0-9a-f]{40}", head):
        raise ValueError("HEAD must be a full lowercase SHA-1")
    records = [
        item for item in source["active_goal_checkpoints"]
        if item.get("name") == NAME
    ]
    if not records:
        return head
    if len(records) != 1:
        raise ValueError("duplicate calibration-status records found")
    commit = records[0].get("implementation_commit")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("recorded implementation commit is invalid")
    return commit


def atomic_write(source: dict[str, object]) -> None:
    text = json.dumps(source, ensure_ascii=False, indent=2) + "\n"
    descriptor, temporary = tempfile.mkstemp(
        prefix="research-state.nam-calibration-status.",
        suffix=".tmp",
        dir=STATE_PATH.parent,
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


def git_head() -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    parser.add_argument("commit", nargs="?")
    arguments = parser.parse_args()
    source = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_state(source)
    recorded = implementation_commit_for_state(source, arguments.commit or git_head())
    print(f"checkpoint={NAME}")
    print(f"source_main={TONEGRID_MAIN}")
    print(f"implementation_commit={recorded}")
    print(f"research_queue={len(source['next_research'])}")
    if arguments.mode == "plan":
        return 0
    if arguments.mode == "apply":
        updated = build_updated_state(source, recorded)
        atomic_write(updated)
        print("applied=1")
        return 0
    expected = checkpoint(recorded)
    matches = [
        item for item in source["active_goal_checkpoints"]
        if item.get("name") == NAME
    ]
    if matches != [expected]:
        raise ValueError("research-state.json does not contain the verified checkpoint")
    print("verified=1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
