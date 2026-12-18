#!/usr/bin/env python3
"""Record the published Windows WASAPI profile-binding checkpoint."""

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
    NAME as NAM_CALIBRATION_NAME,
    checkpoint as nam_calibration_checkpoint,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-18"
NAME = "ToneGrid source adoption — Windows capture profile binding"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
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
    "apps/windows_preset_host.cpp",
    "apps/windows_preset_host_support.hpp",
    "include/tabletfx/audio/wasapi_backend.hpp",
    "include/tabletfx/audio/wasapi_preset_graph_processor.hpp",
    "src/audio/wasapi_backend.cpp",
    "src/audio/wasapi_preset_graph_processor.cpp",
    "tests/test_wasapi_preset_graph_processor.cpp",
    "scripts/test_windows_preset_host.py",
    "README.md",
    "PROJECT_REQUIREMENTS.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "make/research.mk",
    "scripts/record_tonegrid_windows_capture_calibration.py",
    "scripts/test_tonegrid_windows_capture_calibration.py",
}


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            f"ToneGrid source snapshot {TONEGRID_REVISION}; endpoint resolution "
            "is covered with a synthetic WASAPI identity and local prerecorded "
            "Guitar-TECHS DI, not a physical Windows interface."
        ),
        "feature": (
            "Bind the machine-local input-calibration profile store to the "
            "actual opened Windows WASAPI capture endpoint and NAM runtime."
        ),
        "category": "Windows WASAPI NAM interface calibration",
        "documented_controls": (
            "The pinned ToneGrid LevelCalibration.h defines the ADC full-scale "
            "reference as the analog dBu represented by 0 dBFS. "
            "NamCalibrationMetadata.h supplies the per-model input level, and "
            "NamAmp.h applies its correction before inference."
        ),
        "project_controls": (
            "The Windows saved-preset host accepts "
            "--input-calibration-profile FILE. It reads the bounded local "
            "profile store before starting audio, obtains the opaque identity "
            "of the opened default WASAPI capture endpoint on the control path, "
            "and resolves only the exact wasapi/capture/channel-0 key. A missing, "
            "oversized, or unmatched endpoint identity leaves calibration "
            "neutral. The resolved dBu reference is passed to each supported "
            "NAM stage; the correction reuses its existing Float32 input "
            "multiply and remains separate from user input compensation and "
            "normalization."
        ),
        "verification": {
            "tests": (
                "`make -s test-wasapi-preset-graph-processor` passes on local "
                "prerecorded Guitar-TECHS DI. It verifies exact endpoint/input "
                "matching, neutral behavior for mismatched or unavailable "
                "identity, bit-identical output to equivalent +6 dB per-model "
                "NAM compensation, finite audible output, zero callback "
                "allocations, and existing 256-frame no-gap graph switching. "
                "`make -s test-windows-preset-host` passes the MinGW host build "
                "and Wine CLI/help/input-validation smoke."
            ),
            "performance_and_memory": (
                "Profile parsing and lookup occur before graph preparation on "
                "the control thread; the audio callback performs no profile "
                "I/O or lookup. The endpoint identity uses a fixed 512-byte "
                "UTF-8 buffer plus a 2-byte length in WasapiRuntimeInfo. No "
                "effect stage, callback buffer, sample pass, or process-time "
                "allocation is added. NAM calibration reuses the existing "
                "input multiply; a new incremental DSP percentage is therefore "
                "not claimed. The prior calibrated A2 benchmark remains a "
                "whole-model measurement and does not isolate incremental cost."
            ),
            "audio_boundary": (
                "WASAPI decodes endpoint PCM once at capture and encodes final "
                "output once at render. NAM and every intermediate effect share "
                "Float32; the 256-frame prepared graph handoff adds no ADC/DAC "
                "or per-effect format conversion."
            ),
            "manual_limitations": (
                "No physical Windows endpoint, electrical test-tone measurement, "
                "or sustained device timing was exercised. The profile file is "
                "consumed but no calibration wizard creates or measures it. "
                "Android/Linux durable identity integration remains open."
            ),
        },
        "remaining": [
            "Implement a user-facing analog reference-tone measurement and profile-creation workflow.",
            "Add exact, privacy-safe input identity plumbing to Android and Linux live hosts; verify physical Windows endpoint selection and input-channel semantics manually.",
            "Measure sustained target-device timing and repeat the NAM benchmark under a controlled quiet host window.",
        ],
        "official_sources": {
            "urls": SOURCES,
            "revision": (
                f"Pinned public ToneGrid main snapshot {TONEGRID_REVISION}; "
                "source tree 805ded65b61b76758a352598e5baf7a9a2d0cf5f."
            ),
        },
        "source_urls": SOURCES,
        "qualification": (
            "This is independently authored Windows host integration, not "
            "ToneGrid code, UI, models, captures, DSP, or sound parity. "
            "ToneGrid application code is AGPL-3.0-only and third-party content "
            "has separate terms; no source or asset is copied or bundled. "
            "Physical endpoint behavior and a profile measurement workflow are "
            "not verified."
        ),
        "implementation_commit": commit,
        "status": (
            f"Implementation/docs commit {commit} is published and verified "
            "on upstream main. Synthetic exact-identity/profile matching, "
            "prerecorded-guitar NAM equivalence, callback continuity, and the "
            "Windows MinGW/Wine smoke pass. Electrical profile creation, "
            "physical endpoint playback, Android/Linux identity, and device "
            "timing remain open."
        ),
    }


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def validate_state(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = state.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before applying")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must be a list of objects")
    if sum(item.get("name") == NAME for item in records) > 1:
        raise ValueError("duplicate Windows calibration records found")


def matching_record(state: dict[str, object], commit: str) -> bool:
    expected = checkpoint(commit)
    matches = [item for item in state["completed_checkpoints"] if item.get("name") == NAME]
    if not matches:
        return False
    if matches[0] != expected:
        raise ValueError("existing Windows calibration record differs")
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
        raise ValueError("duplicate Windows calibration records found")
    if not matches:
        return head
    commit = matches[0].get("implementation_commit")
    if not isinstance(commit, str):
        raise ValueError("Windows calibration record has no implementation commit")
    checkpoint(commit)
    return commit


def build_updated_state(
    source: dict[str, object], commit: str
) -> dict[str, object]:
    validate_state(source)
    result = copy.deepcopy(source)
    nam_records = [
        item for item in result["completed_checkpoints"]
        if item.get("name") == NAM_CALIBRATION_NAME
    ]
    if len(nam_records) != 1:
        raise ValueError("expected exactly one core NAM calibration record")
    nam_commit = nam_records[0].get("implementation_commit")
    if not isinstance(nam_commit, str):
        raise ValueError("core NAM calibration record has no implementation commit")
    expected_nam_record = nam_calibration_checkpoint(nam_commit)
    nam_records[0]["remaining"] = expected_nam_record["remaining"]
    nam_records[0]["status"] = expected_nam_record["status"]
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
        raise ValueError("published commit lacks the validated Windows calibration files")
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
        raise ValueError("Windows capture-calibration checkpoint is not applied")
    print(
        f"Verified {NAME}; records={len(state['completed_checkpoints'])}, "
        "Fractal checkpoint and independent cursors preserved."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
