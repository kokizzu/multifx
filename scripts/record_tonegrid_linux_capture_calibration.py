#!/usr/bin/env python3
"""Record the published Linux JACK NAM capture-profile checkpoint."""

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
NAME = "ToneGrid source adoption — Linux JACK capture profile binding"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_BASE = (
    "https://github.com/gbenselum/tonegrid-source/blob/"
    f"{TONEGRID_REVISION}"
)
SOURCES = [
    f"{SOURCE_BASE}/Source/LevelCalibration.h",
    f"{SOURCE_BASE}/Source/NamCalibrationMetadata.h",
    f"{SOURCE_BASE}/Source/NamAmp.h",
    "https://jackaudio.org/metadata/",
    "https://jackaudio.org/api/group__Metadata.html",
]
REQUIRED_PATHS = {
    "apps/linux_jack_host.cpp",
    "apps/linux_jack_preset_host_support.hpp",
    "cmake/LinuxJackHost.cmake",
    "include/tabletfx/audio/linux_jack_preset_graph_bridge.hpp",
    "scripts/linux_jack_host.py",
    "src/audio/linux_jack_preset_graph_bridge.cpp",
    "tests/test_linux_jack_preset_graph_bridge.cpp",
    "README.md",
    "PROJECT_REQUIREMENTS.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "make/research.mk",
    "scripts/record_tonegrid_linux_capture_calibration.py",
    "scripts/test_tonegrid_linux_capture_calibration.py",
}


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            f"ToneGrid source snapshot {TONEGRID_REVISION}; local NAM A2 metadata "
            "and prerecorded Guitar-TECHS DI are test inputs. JACK host routing "
            "was tested without claiming a physical interface identity."
        ),
        "feature": (
            "Bind a machine-local NAM input-calibration profile to explicitly "
            "selected Linux JACK capture-port session keys."
        ),
        "category": "Linux JACK NAM capture profile binding",
        "documented_controls": (
            "The pinned ToneGrid LevelCalibration.h defines reference dBu as "
            "the analog level represented by 0 dBFS at the instrument ADC. "
            "NamCalibrationMetadata.h validates model input level, and NamAmp.h "
            "applies the resulting correction before inference. JACK metadata "
            "is optional and user-defined; JACK object identifiers do not "
            "provide a portable persistent hardware identity at this host boundary."
        ),
        "project_controls": (
            "Linux saved-preset mode accepts --input-calibration-profile FILE "
            "only with an explicit --capture-port for every input channel. "
            "Profile keys use the selected JACK capture-port names plus "
            "jack/capture/channel-0 or channel-1. Automatic routing, absent "
            "or unmatched keys, more than two channels, and stereo profiles "
            "with different full-scale references remain neutral because the "
            "NAM runtime accepts one calibration reference for the whole signal. "
            "The resolved value is supplied while preparing the graph on the "
            "control thread. Port names are user-selected session labels, not "
            "durable endpoint IDs; a reconnected or renamed physical device "
            "requires manual profile revalidation."
        ),
        "verification": {
            "tests": (
                "`make -s test-linux-jack-preset-graph` passes exact mono and "
                "stereo profile resolution, unknown and automatic routes, "
                "missing stereo channels, and unequal stereo references. Local "
                "prerecorded Guitar-TECHS DI through the A2 NAM example is "
                "bit-identical to equivalent +6 dB per-model compensation before "
                "and during the existing 256-frame graph replacement. The test "
                "checks audible finite output, zero callback allocations, and "
                "control-thread graph retirement. `make -s test-linux-jack-host` "
                "passes its CLI and host suite, including rejection when explicit "
                "capture ports are omitted."
            ),
            "performance_and_memory": (
                "The profile file is read and resolved before audio starts; "
                "graph configuration receives the scalar on the control thread. "
                "No audio buffer, effect stage, callback profile lookup, or "
                "process-time allocation is added. The calibration reuses the "
                "existing NAM Float32 input multiply. Its incremental CPU "
                "percentage was not isolated, so no DSP percentage is claimed. "
                "The profile document uses the existing bounded 64 KiB/64-entry "
                "store; physical-device timing and JACK server memory are not measured."
            ),
            "audio_boundary": (
                "JACK supplies the capture callback's float buffers; every "
                "effect stage remains Float32, and the final Float32 output is "
                "written once to JACK render ports. The host adds no per-effect "
                "ADC/DAC or sample-format conversion. Physical conversion occurs "
                "at the audio interface. Graph switching retains the existing "
                "256-frame fade rather than inserting a silent block."
            ),
            "manual_limitations": (
                "No physical interface, reconnect/replug identity, PipeWire "
                "device-switch scenario, electrical reference-tone measurement, "
                "or sustained device timing was tested. JACK port names are only "
                "session keys and cannot safely establish persistent hardware "
                "identity on their own. Android profile binding remains open."
            ),
        },
        "remaining": [
            "Find a privacy-safe persistent Linux/JACK/PipeWire hardware identity and verify reconnect, rename, and device-switch behavior; keep ambiguous identity neutral.",
            "Implement Android capture-device identity and profile binding.",
            "Add user-facing electrical reference-tone measurement and profile creation for supported hosts.",
            "Verify physical interface playback and sustained target-device timing manually.",
        ],
        "official_sources": {
            "urls": SOURCES,
            "revision": (
                f"Pinned public ToneGrid main snapshot {TONEGRID_REVISION}; "
                "source tree 805ded65b61b76758a352598e5baf7a9a2d0cf5f. "
                "JACK metadata and API pages were consulted for host identity limits."
            ),
        },
        "source_urls": SOURCES,
        "qualification": (
            "This is independently authored Linux host integration, not "
            "ToneGrid source, UI, models, captures, DSP, or sound parity. "
            "ToneGrid application code is AGPL-3.0-only and third-party content "
            "has separate terms; no source or asset is copied or bundled. "
            "Selected JACK port names are not persistent physical-device proof."
        ),
        "implementation_commit": commit,
        "status": (
            f"Implementation/docs commit {commit} is published and verified "
            "on upstream main. Local prerecorded-guitar exact/mismatch routing, "
            "stereo fail-neutral behavior, Float32 graph continuity, and Linux "
            "host tests pass. Persistent Linux identity, Android integration, "
            "electrical profile creation, physical playback, and device timing "
            "remain open."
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
        raise ValueError("duplicate Linux capture-calibration records found")


def matching_record(state: dict[str, object], commit: str) -> bool:
    expected = checkpoint(commit)
    matches = [
        item for item in state["completed_checkpoints"]
        if item.get("name") == NAME
    ]
    if not matches:
        return False
    if matches[0] != expected:
        raise ValueError("existing Linux capture-calibration record differs")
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
        raise ValueError("duplicate Linux capture-calibration records found")
    if not matches:
        return head
    commit = matches[0].get("implementation_commit")
    if not isinstance(commit, str):
        raise ValueError("Linux capture-calibration record has no implementation commit")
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
        raise ValueError("published commit lacks the validated Linux calibration files")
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
        raise ValueError("Linux capture-calibration checkpoint is not applied")
    print(
        f"Verified {NAME}; records={len(state['completed_checkpoints'])}, "
        "Fractal checkpoint and independent cursors preserved."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
