#!/usr/bin/env python3
"""Record the published offline capture-profile creation workflow."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from record_tonegrid_nam_interface_calibration_checkpoint import (
    validate_state as validate_base_state,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-18"
NAME = "ToneGrid source adoption — recorded-reference profile creation"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
SOURCE_BASE = (
    "https://github.com/gbenselum/tonegrid-source/blob/"
    f"{TONEGRID_REVISION}"
)
SOURCES = [
    f"{SOURCE_BASE}/Source/LevelCalibration.h",
    f"{SOURCE_BASE}/Source/NamCalibrationMetadata.h",
    f"{SOURCE_BASE}/Source/NamAmp.h",
]
REQUIRED_PATHS = {
    "CMakeLists.txt",
    "README.md",
    "PROJECT_REQUIREMENTS.md",
    "DSP_PERFORMANCE_REQUIREMENTS.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "docs/linux-jack-host.md",
    "apps/linux_jack_host.cpp",
    "apps/linux_jack_preset_host_support.hpp",
    "apps/windows_preset_host.cpp",
    "apps/windows_preset_host_support.hpp",
    "cmake/LinuxJackHost.cmake",
    "scripts/linux_jack_host.py",
    "scripts/test_windows_preset_host.py",
    "include/tabletfx/audio/input_calibration_measurement.hpp",
    "src/audio/input_calibration_measurement.cpp",
    "tests/test_input_calibration_measurement.cpp",
}


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            f"ToneGrid source snapshot {TONEGRID_REVISION}; local synthetic-tone, "
            "WAV, endpoint-identity, and prerecorded Guitar-TECHS fixtures were "
            "used. No physical audio interface or electrical reference was tested."
        ),
        "source_revision": {
            "tonegrid_commit": TONEGRID_REVISION,
            "tonegrid_tree": TONEGRID_TREE,
            "platform_docs_checked": "2026-12-18",
        },
        "feature": (
            "Create bounded machine-local NAM input-calibration profiles on "
            "Windows and Linux from a recorded reference WAV with a known analog level."
        ),
        "category": "NAM input calibration / recorded reference",
        "documented_controls": (
            "The pinned ToneGrid LevelCalibration.h defines reference dBu as the "
            "analog level represented by 0 dBFS at the instrument ADC. The local "
            "reference WAV supplies measured input dBFS; known analog dBu minus "
            "measured dBFS yields full-scale dBu. NamCalibrationMetadata.h and "
            "NamAmp.h describe the model-level calibration use."
        ),
        "project_controls": (
            "Both saved-preset hosts accept a local reference WAV, an explicit "
            "known analog dBu level, optional test tone frequency (1 kHz default), "
            "and reference source (manual default). The shared offline analyzer "
            "rejects clipped, mistuned, noisy, unstable, short, or invalid captures. "
            "Windows binds the result to the actual opened WASAPI capture endpoint "
            "and wasapi/capture/channel-0; the recording channel can be selected. "
            "Linux requires an explicit capture-port name per input channel and "
            "maps WAV channels in that order to jack/capture/channel-0 or channel-1. "
            "JACK port names are session keys, not persistent device identities. "
            "The existing bounded profile store is preserved and saved atomically. "
            "Invalid measurements and unidentified routes do not mutate profiles. "
            "Stereo Linux profile creation is transactional and resolves only when "
            "both channels agree on the calibration reference."
        ),
        "verification": {
            "tests": (
                "`make -s test-input-calibration-profile "
                "test-input-calibration-measurement test-linux-jack-host "
                "test-windows-preset-host` passes, including measurement rejection, "
                "actual/synthetic WASAPI endpoint binding, explicit JACK port/channel "
                "mapping, transactional failure, CLI validation, MinGW cross-build, "
                "and Wine help/input smoke. The native profile tests verify invalid "
                "measurement and route failures leave existing output/profile state "
                "unchanged."
            ),
            "performance_and_memory": (
                "Recording analysis, profile lookup, and bounded file I/O run off "
                "the audio callback before the selected host route starts. The "
                "workflow adds 0% DSP callback CPU, no audio-chain state or buffer, "
                "and no callback profile lookup. Offline analysis wall time and "
                "physical endpoint performance are not separately benchmarked."
            ),
            "audio_boundary": (
                "Capture PCM is decoded once at the endpoint when necessary; all "
                "effects share Float32; final render is encoded once when required. "
                "The workflow adds no per-effect ADC/DAC or sample-format conversion. "
                "Preset, scene, and effect transitions use the existing prepared "
                "256-frame handoff; automated native, WASAPI, JACK, Android-boundary, "
                "Windows, and browser/WASM local-guitar tests report no silent "
                "transition blocks or callback allocations."
            ),
            "manual_limitations": (
                "This analyzes a user-supplied recording; it does not capture a live "
                "reference signal, measure analog dBu, verify hardware gain, or prove "
                "physical ADC/DAC behavior. Android app-side profile creation and "
                "persistent route mapping remain open. Linux JACK names are session "
                "labels; a PipeWire-native persistent identity provider remains open."
            ),
        },
        "remaining": [
            "Implement Android app-side profile creation and a privacy-safe mapping from its verified opened route to a user-confirmed local profile key.",
            "Add a PipeWire-native Linux provider if persistent device identity is required; keep generic JACK session keys explicit and fail-neutral.",
            "Perform a real known-level electrical reference test and verify physical endpoint gain/channel mapping manually.",
            "Measure sustained callback deadlines and underrun behavior on supported physical devices manually.",
        ],
        "official_sources": {
            "urls": SOURCES,
            "revision": (
                f"Pinned public ToneGrid main snapshot {TONEGRID_REVISION}; source "
                f"tree {TONEGRID_TREE}."
            ),
        },
        "source_urls": SOURCES,
        "qualification": (
            "This is independently authored host integration, not copied ToneGrid "
            "code, UI, DSP, models, captures, or sound parity. ToneGrid application "
            "code is AGPL-3.0-only and third-party content has separate terms; no "
            "source or asset is copied or bundled. User WAV files remain local. "
            "Offline analysis does not verify a physical analog level."
        ),
        "implementation_commit": commit,
        "status": (
            f"Implementation/docs commit {commit} is published and verified on "
            "upstream main. Windows and Linux offline profile-creation flows and "
            "focused analyzer, profile, host, no-gap, and audio-boundary checks pass. "
            "Android app integration, persistent Linux hardware identity, live "
            "electrical measurement, and physical device verification remain open."
        ),
    }


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def validate_state(state: dict[str, object]) -> None:
    validate_base_state(state)
    records = state["completed_checkpoints"]
    if sum(item.get("name") == NAME for item in records) > 1:
        raise ValueError("duplicate recorded-reference profile creation records found")


def matching_record(state: dict[str, object], commit: str) -> bool:
    expected = checkpoint(commit)
    matches = [
        item for item in state["completed_checkpoints"]
        if item.get("name") == NAME
    ]
    if not matches:
        return False
    if matches[0] != expected:
        raise ValueError("existing profile-creation record differs")
    return True


def implementation_commit_for_state(
    source: dict[str, object], head: str
) -> str:
    records = source.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must be a list")
    matches = [
        item for item in records
        if isinstance(item, dict) and item.get("name") == NAME
    ]
    if len(matches) > 1:
        raise ValueError("duplicate recorded-reference profile creation records found")
    if not matches:
        return head
    commit = matches[0].get("implementation_commit")
    if not isinstance(commit, str):
        raise ValueError("profile-creation record has no implementation commit")
    checkpoint(commit)
    return commit


def build_updated_state(
    source: dict[str, object], commit: str
) -> dict[str, object]:
    validate_state(source)
    result = copy.deepcopy(source)
    if matching_record(source, commit):
        return result
    result["updated"] = DATE
    result["completed_checkpoints"].insert(0, checkpoint(commit))
    return result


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
    if not REQUIRED_PATHS.issubset(changed):
        raise ValueError("published commit lacks required profile-creation files")
    if any(path.startswith(".github/workflows/") for path in changed):
        raise ValueError("published implementation unexpectedly changes a workflow")


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_state(state)
    commit = implementation_commit_for_state(state, git("rev-parse", "HEAD"))
    require_published_implementation(commit)
    applied = matching_record(state, commit)
    if args.action == "plan":
        print(json.dumps({"record": checkpoint(commit), "already_applied": applied}, indent=2))
        return 0
    if args.action == "apply":
        updated = build_updated_state(state, commit)
        if updated != state:
            write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded {NAME} for published implementation {commit}.")
        return 0
    if not applied:
        raise ValueError("recorded-reference profile-creation checkpoint is not applied")
    print(
        f"Verified {NAME}; records={len(state['completed_checkpoints'])}, "
        "Fractal checkpoint and independent cursors preserved."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
