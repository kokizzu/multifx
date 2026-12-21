#!/usr/bin/env python3
"""Record the published browser session waveform-navigation checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import re
import subprocess

from record_tonegrid_nam_cli_provenance_checkpoint import (
    STATE_PATH,
    TONEGRID_MAIN,
    TONEGRID_TREE,
    require_published,
    validate_state,
    write_atomic,
)


DATE = "2026-12-21"
NAME = "ToneGrid source adoption — browser session waveform navigation"
COMMIT = "39d946a86a287abf0a6fd7c61ab97e5397df3a9e"


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    if commit != COMMIT:
        raise ValueError("implementation commit does not match the reviewed waveform editor")
    return {
        "name": NAME,
        "date": DATE,
        "category": "browser RECORD session timeline waveform navigation",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "verified_at": DATE,
        },
        "feature": (
            "Add bounded PCM16 lane waveforms, anchored zoom, clamped pan/fit, and "
            "half-open frame selection to the standalone browser session editor."
        ),
        "project_controls": {
            "waveform_sources": (
                "Draw guitar lanes from attached processed PCM16 take WAVs and the "
                "v2 backing lane from its attached local PCM16 WAV. Scan only the "
                "intersection of each segment and the current viewport, in chunks "
                "of at most 16,384 source frames (65,536 bytes for stereo). PCM "
                "samples are reduced directly into min/max pixel peaks; the complete "
                "audio is never decoded into a retained sample buffer."
            ),
            "navigation_and_selection": (
                "Zoom is centered on the selected range and pan is clamped to session "
                "boundaries. Fit restores the whole session. Pointer drags map to "
                "ordered half-open integer sample-frame ranges; the numeric frame "
                "inputs remain available for precise keyboard entry. Selection does "
                "not autosave or alter the session document."
            ),
            "resource_bounds": (
                "At 2,048 columns the min/max and sample-count peak arrays use at most "
                "24,576 bytes per lane. Three 2,048 by 72 canvas surfaces use about "
                "1.69 MiB of pixel storage before browser overhead. The waveform UI "
                "runs outside playback and adds 0% callback DSP, 0 B callback audio "
                "memory, no endpoint conversion, and no audio latency."
            ),
        },
        "verification": {
            "automated": (
                "make -s test-session-project-editor passes 5 waveform math/PCM "
                "tests and 5 session-editor tests. make -s "
                "web-test-session-project-editor passes 48/48 HeadlessChrome checks "
                "with real IndexedDB, including PCM16 waveform drawing, pan, zoom, "
                "fit, pointer range selection, export, punch, and edit persistence. "
                "git diff --check passes."
            ),
            "performance": (
                "Three Node v24.18 synthetic scans each processed 14,400,000 frames "
                "of five-minute 48 kHz stereo PCM16 into 2,048 columns. Median wall "
                "time was 129.648 ms and median process CPU was 129.668 ms "
                "(0.04322% of five-minute duration); the largest input chunk is "
                "65,536 bytes and the peak envelope is 24,576 bytes. This helper "
                "benchmark does not measure browser Blob I/O, canvas backing memory, "
                "Windows, or a physical endpoint."
            ),
            "publication": (
                f"Implementation {commit} is published on origin/main; a fresh fetch "
                "confirms zero ahead and zero behind."
            ),
        },
        "remaining": [
            "Add or overdub takes, recording arming, and simultaneous multitrack capture UX.",
            "Restore complete tone graphs and provide native Windows/Linux/Android session workflows.",
            "Measure browser Blob/canvas memory and full-duration storage throughput; manually check keyboard, screen reader, OS picker, and devices.",
        ],
        "official_sources": [
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Core/AudioTimeline.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/Model/RecordSession.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/UI/RecordView.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/UI/TimelineWindow.h",
        ],
        "qualification": (
            "This independently authored session-project waveform view is not ToneGrid "
            "UI, file-format, DSP, or sound parity. ToneGrid source is AGPL-3.0-only; "
            "no source code or assets were copied."
        ),
        "implementation_commit": commit,
        "status": (
            f"Published in {commit}. The standalone editor renders attached local "
            "PCM16 peaks with bounded reads and supports half-open frame selection, "
            "zoom, pan, and fit. Browser memory and native session workflows remain "
            "open."
        ),
    }


def build_updated_state(source: dict[str, object], commit: str) -> dict[str, object]:
    validate_state(source)
    expected = checkpoint(commit)
    result = copy.deepcopy(source)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = result[key]
        matches = [item for item in records if item.get("name") == NAME]
        if len(matches) > 1 or (matches and matches[0] != expected):
            raise ValueError(f"an inconsistent {NAME} record already exists in {key}")
        if not matches:
            records.insert(0, copy.deepcopy(expected))
    result["updated"] = DATE
    return result


def prepare_apply_state(
    source: dict[str, object], base: dict[str, object],
) -> dict[str, object]:
    validate_state(source)
    validate_state(base)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if any(item.get("name") == NAME for item in base[key]):
            raise ValueError(f"{NAME} is already present in the committed research ledger")
    result = copy.deepcopy(source)
    expected_source = {
        "branch": "main",
        "commit": TONEGRID_MAIN,
        "tree": TONEGRID_TREE,
        "verified_at": DATE,
    }
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = result[key]
        matches = [item for item in records if item.get("name") == NAME]
        if matches and (
            len(matches) != 1 or
            matches[0].get("implementation_commit") != COMMIT or
            matches[0].get("source_revision") != expected_source
        ):
            raise ValueError(f"cannot refresh an unrelated or inconsistent {NAME} record")
        result[key] = [item for item in records if item.get("name") != NAME]
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("plan", "apply", "verify"))
    parser.add_argument("commit", nargs="?")
    arguments = parser.parse_args()
    source = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    commit = arguments.commit or COMMIT
    if arguments.stage in ("plan", "apply"):
        base_text = subprocess.run(
            ["git", "show", "HEAD:research-state.json"],
            cwd=STATE_PATH.parent,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        source = prepare_apply_state(source, json.loads(base_text))
    updated = build_updated_state(source, commit)
    if arguments.stage == "plan":
        print(f"checkpoint={NAME}")
        print(f"implementation_commit={commit}")
        print(f"completed={len(updated['completed_checkpoints'])}")
        print(f"queued={len(updated['next_research'])}")
        print("independent research cursors and prior records are preserved")
        return 0

    require_published(commit)
    if arguments.stage == "apply":
        write_atomic(updated)
        print(f"recorded={NAME}")
        print(f"implementation_commit={commit}")
        return 0
    if updated != source:
        raise ValueError(f"{NAME} is not present exactly once in both research lists")
    print(f"verified={NAME}")
    print(f"completed={len(source['completed_checkpoints'])}")
    print(f"queued={len(source['next_research'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
