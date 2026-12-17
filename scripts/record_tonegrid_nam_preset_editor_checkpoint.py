#!/usr/bin/env python3
"""Record the published NAM preset editor in the ToneGrid research ledger."""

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
DATE = "2026-12-17"
NAME = "ToneGrid source adoption — editable NAM preset compensation"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_URL = (
    "https://github.com/gbenselum/tonegrid-source/blob/"
    f"{TONEGRID_REVISION}/Source/NamInputCompensation.h"
)
OLD_REMAINING = (
    "Per-interface electrical input calibration, persistent per-model NAM "
    "compensation settings, and a general session recorder remain open; native "
    "metadata-attached Amp EQ and static Amp Normalization are published. The "
    "Windows launch-time compensation control is published, while browser/WASM "
    "model-route integration remains open."
)
NEW_REMAINING = (
    "Per-interface electrical input calibration, browser/WASM NAM editing, and "
    "a general session recorder remain open; native metadata-attached Amp EQ "
    "and static Amp Normalization are published. Native v3 stage/scene "
    "compensation persists and the Windows preset host can edit/save it; "
    "browser/WASM model-route integration remains open."
)
OLD_STATUS = (
    "Per-model NAM input compensation is implemented in the native runtime and "
    "Windows launch-time route; persistent settings, device/interface "
    "calibration, and browser/WASM routing remain open."
)
NEW_STATUS = (
    "Per-model NAM input compensation is implemented in the native runtime and "
    "Windows launch-time route. Native v3 presets persist its base value and "
    "scene overrides, and the Windows preset host supports bounded editing and "
    "Save As. Electrical device/interface calibration and browser/WASM NAM "
    "editing remain open."
)


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    status = (
        f"Implementation commit {commit} is published and verified on upstream "
        "main. Native preset-v3 serialization, graph-runtime local-DI, Windows "
        "editor-range, MinGW build, and Wine CLI smoke tests pass. The editor "
        "adds 0% DSP callback work, 0 bytes of audio buffer/state, and no "
        "endpoint conversion; the existing 0 dB path and −24…+24 dB model "
        "runtime bounds are unchanged. Electrical interface calibration, "
        "browser/WASM NAM editing, and physical Windows playback remain open."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            f"ToneGrid source snapshot {TONEGRID_REVISION}; the repository-local "
            "NAM A2 model and prerecorded Guitar-TECHS DI are test fixtures."
        ),
        "feature": (
            "Expose the existing per-model NAM input-compensation value in the "
            "Windows versioned-preset editor and verify its base/scene persistence."
        ),
        "category": "NAM preset editing and persistence",
        "documented_controls": (
            "The pinned ToneGrid NamInputCompensation.h defines a neutral-default, "
            "bounded per-model listening trim. It remains separate from electrical "
            "interface calibration and post-model normalization."
        ),
        "project_controls": (
            "Native preset v3 stores `input_compensation_db` on the NAM stage and "
            "allows a per-scene override. The Windows preset host exposes the "
            "finite −24…+24 dB parameter on NAM stages, prepares edits through "
            "the existing graph transition, and writes the accepted document to "
            "the user-selected Save As path. The neutral default is unchanged."
        ),
        "verification": {
            "preset_persistence": (
                "`make -s test-preset-document` verifies neutral base state, "
                "scene override, editing of the base and scene independently, "
                "and native-v3 save/load round trips."
            ),
            "windows_editor_and_audio": (
                "`make -s test-windows-preset-host-support` verifies that only "
                "NAM input compensation is exposed for `nam-amp`, with the exact "
                "−24…+24 dB range and no numeric treatment of the model asset. "
                "`make -s test-preset-graph-runtime` passes with the local A2 NAM "
                "model and prerecorded Guitar-TECHS stereo DI; the existing "
                "prepared graph handoff remains audible and callback-allocation-free."
            ),
            "windows_build": (
                "`make -s windows-cross-build` passes the MinGW preset-host build. "
                "`make -s test-windows-preset-host` passes the Wine CLI smoke "
                "including help, invalid arguments, missing-file handling, and "
                "loaded-preset Save As protection. Neither test uses a physical "
                "WASAPI device."
            ),
            "dsp_and_audio_boundaries": (
                "The change is a control/document feature over the already tested "
                "NAM compensation runtime; additional DSP callback work is 0%, "
                "additional audio-buffer/state memory is 0 B, and fixed latency "
                "does not change. Endpoint PCM still decodes once at capture, "
                "effects remain Float32, and final PCM encodes once at render."
            ),
            "documentation": (
                "README.md and LATENCY_AND_QUALITY.md describe native-v3 stage/scene "
                "persistence and Windows editor support while keeping electrical "
                "calibration and browser/WASM NAM editing open. Documentation, "
                "research, JSON, and whitespace checks pass."
            ),
        },
        "remaining": [
            "Implement electrical interface calibration as a device-matched, machine-local profile and apply it once at the host input boundary; keep it separate from NAM listening trim and global Input Trim.",
            "Add browser/WASM NAM model loading and editing only with bounded user-selected assets, integrity/provenance checks, off-audio-thread preparation, gapless model replacement, and memory measurements.",
            "Manually verify physical Windows playback and listening; MinGW and portable callback tests do not exercise a real WASAPI endpoint.",
        ],
        "official_sources": {"urls": [TONEGRID_URL]},
        "source_urls": [TONEGRID_URL],
        "qualification": (
            "This is independently authored project behavior and does not copy "
            "ToneGrid source or assets. The project makes no ToneGrid DSP/sound "
            "parity claim. Per-model digital listening trim remains distinct from "
            "electrical dBu calibration and post-model normalization."
        ),
        "implementation_commit": commit,
        "status": status,
    }


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source roadmap")
    return matches[0]


def validate_independent_state(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = state.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before applying")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def require_published_implementation(commit: str) -> None:
    checkpoint(commit)
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    changed = set(git("show", "--format=", "--name-only", commit).splitlines())
    required = {
        "apps/windows_preset_host.cpp",
        "apps/windows_preset_host_support.hpp",
        "tests/test_preset_document.cpp",
        "tests/test_windows_preset_host_support.cpp",
    }
    if not required.issubset(changed):
        raise ValueError("published implementation commit is missing NAM editor paths")
    if any(path.startswith(".github/workflows/") for path in changed):
        raise ValueError("implementation commit unexpectedly changes a workflow")


def has_record(state: dict[str, object], commit: str) -> bool:
    expected = checkpoint(commit)
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate NAM preset-editor checkpoints found")
    if not matches:
        return False
    board = roadmap(state)
    verification = board.get("verification")
    remaining = board.get("remaining")
    status = board.get("status")
    if (
        matches[0] != expected
        or not isinstance(verification, dict)
        or verification.get("nam_preset_compensation_editor") != expected["status"]
        or not isinstance(remaining, list)
        or remaining.count(NEW_REMAINING) != 1
        or OLD_REMAINING in remaining
        or not isinstance(status, str)
        or OLD_STATUS in status
        or status.count(NEW_STATUS) != 1
    ):
        raise ValueError("ToneGrid NAM preset-editor roadmap update is incomplete")
    return True


def build_updated_state(source: dict[str, object], commit: str) -> dict[str, object]:
    validate_independent_state(source)
    if has_record(source, commit):
        return copy.deepcopy(source)
    board = roadmap(source)
    verification = board.get("verification")
    remaining = board.get("remaining")
    status = board.get("status")
    if (
        not isinstance(verification, dict)
        or "nam_preset_compensation_editor" in verification
        or not isinstance(remaining, list)
        or remaining.count(OLD_REMAINING) != 1
        or NEW_REMAINING in remaining
        or not isinstance(status, str)
        or status.count(OLD_STATUS) != 1
        or NEW_STATUS in status
    ):
        raise ValueError("ToneGrid NAM roadmap changed; inspect before applying")

    result = copy.deepcopy(source)
    updated_board = roadmap(result)
    updated_board["verification"]["nam_preset_compensation_editor"] = checkpoint(commit)["status"]
    updated_board["remaining"] = [
        NEW_REMAINING if item == OLD_REMAINING else item
        for item in updated_board["remaining"]
    ]
    updated_board["status"] = updated_board["status"].replace(
        OLD_STATUS, NEW_STATUS, 1
    )
    result["updated"] = DATE
    records(result).insert(0, checkpoint(commit))
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    parser.add_argument("implementation_commit")
    args = parser.parse_args()
    require_published_implementation(args.implementation_commit)
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if args.action == "verify":
        if not has_record(state, args.implementation_commit):
            raise ValueError("published NAM preset-editor checkpoint is not applied")
        print(
            "Verified published NAM preset-editor checkpoint; "
            f"completed={len(records(state))}, queue={len(state['next_research'])}, "
            "independent cursors preserved."
        )
        return 0
    updated = build_updated_state(state, args.implementation_commit)
    if updated == state:
        print("NAM preset-editor checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {args.implementation_commit}")
        print(f"will append one record ({len(records(state))} -> {len(records(updated))})")
        print("will update only the NAM compensation editor verification and roadmap status")
        print("will preserve the Fractal checkpoint, both cursors, and the 19-item queue")
        return 0
    write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
    print("Applied guarded NAM preset-editor ledger; run verify before commit.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"NAM preset-editor checkpoint failed: {error}")
        raise SystemExit(1)
