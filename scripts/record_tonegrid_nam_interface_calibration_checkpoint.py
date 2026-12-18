#!/usr/bin/env python3
"""Record the published per-model NAM interface-calibration checkpoint."""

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
DATE = "2026-12-18"
NAME = "ToneGrid source adoption — per-model NAM interface calibration"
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
    "README.md",
    "PROJECT_REQUIREMENTS.md",
    "IMPLEMENTATION_CHECKLIST.md",
    "apps/nam_model_runtime_bench.cpp",
    "include/tabletfx/audio/input_calibration_profile.hpp",
    "src/audio/input_calibration_profile.cpp",
    "include/tabletfx/nam/model_runtime.hpp",
    "src/nam/model_runtime.cpp",
    "tests/test_input_calibration_profile.cpp",
    "tests/test_nam_model_runtime.cpp",
    "scripts/run_cmake.py",
    "make/research.mk",
    "scripts/record_tonegrid_nam_interface_calibration_checkpoint.py",
    "scripts/test_tonegrid_nam_interface_calibration_checkpoint.py",
}


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            f"ToneGrid source snapshot {TONEGRID_REVISION}; local NAM A2 metadata "
            "and prerecorded Guitar-TECHS DI are test inputs, not bundled assets."
        ),
        "feature": (
            "Resolve a machine-local exact-endpoint/input calibration profile to "
            "the ADC full-scale reference and apply the documented input-level "
            "correction per supported NAM model."
        ),
        "category": "NAM interface calibration",
        "documented_controls": (
            "The pinned LevelCalibration.h defines reference dBu as the analog "
            "level represented by 0 dBFS at the instrument ADC. NamCalibrationMetadata.h "
            "validates input_level_dbu metadata. NamAmp.h applies the resulting "
            "input correction before inference; its playback path does not use "
            "the helper's outputGain function."
        ),
        "project_controls": (
            "The local profile helper derives full-scale dBu as known analog "
            "reference dBu minus measured input dBFS, only for an exact endpoint/input "
            "key and a -20..+40 dBu result. The NAM runtime applies "
            "reference dBu minus model input_level_dbu in its existing mono "
            "Float32 input copy, composing that correction with the separate "
            "-24..+24 dB user compensation. Missing profile or model metadata "
            "leaves the model at unity calibration."
        ),
        "verification": {
            "tests": (
                "`make -s test-input-calibration-profile` and "
                "`make -s test-nam-model-runtime` pass with prerecorded local "
                "Guitar-TECHS DI. Tests verify exact-key lookup, profile bounds, "
                "the A2 model's 14.76 dBu metadata, +6 dB calibration equivalence, "
                "+12 dB combined calibration/compensation equivalence, neutral "
                "missing-profile/metadata behavior, invalid-reference rejection, "
                "zero callback allocations, unchanged 1,024 B scratch, and a "
                "gapless 256-frame calibrated NAM graph handoff."
            ),
            "performance_and_memory": (
                "`make -s bench-nam-model-runtime` on AMD Ryzen 9 5950X Release, "
                "48 kHz stereo/128 frames, 1,000 warm-up and 5,000 measured "
                "blocks per run reports 6.2986% p95 of the 2.667 ms block budget "
                "for +6 dB interface calibration, 0/5,000 misses, 58,212 B "
                "reported model/wrapper lower-bound memory, and 1,024 B scratch. "
                "Equivalent +6 dB user compensation measured 6.5810% p95 in a "
                "separate run; separate short runs under a 7.27 host load average "
                "do not isolate incremental CPU or prove quiet-host/device timing. "
                "Calibration itself is computed at model setup and reuses the "
                "existing input multiply, adding no sample pass or audio buffer."
            ),
            "audio_boundary": (
                "WASAPI keeps endpoint PCM decode/encode at its input/output "
                "boundaries. NAM and intermediate effects share Float32; this "
                "calibration is per NAM model, not global capture gain. No ADC/DAC "
                "or per-effect PCM conversion is added."
            ),
        },
        "remaining": [
            "Add a user-facing measurement/profile-creation workflow and durable exact input identity for Android and Linux; the Windows saved-preset WASAPI host now matches the actual opened capture endpoint and channel-0 profile.",
            "Keep output calibration unimplemented unless a verified ToneGrid playback call site or an independently specified requirement needs it; the pinned NamAmp playback path applies only input calibration.",
            "Repeat the full NAM benchmark under controlled quiet host load and verify sustained device deadlines and physical playback manually.",
        ],
        "official_source": {"urls": SOURCES},
        "source_urls": SOURCES,
        "qualification": (
            "This is independently authored calibration support, not ToneGrid "
            "code, UI, model, capture, DSP, or sound parity. The source code is "
            "AGPL-3.0-only and third-party content has separate terms; no source "
            "or asset is copied or bundled. Electrical input calibration remains "
            "distinct from per-model listening compensation, static output "
            "normalization, and Amp EQ."
        ),
        "implementation_commit": commit,
        "status": (
            f"Implementation/docs commit {commit} is published and verified on "
            "upstream main. Focused profile/runtime tests and the NAM benchmark "
            "pass. Exact Windows capture-profile binding is recorded in the "
            "separate Windows capture-calibration checkpoint. Profile "
            "measurement/creation, Android/Linux identity, quiet-host/device "
            "timing, and physical playback remain open."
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
        raise ValueError("completed_checkpoints must remain a list of objects")


def matching_record(state: dict[str, object], commit: str) -> bool:
    expected = checkpoint(commit)
    records = state["completed_checkpoints"]
    matches = [item for item in records if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate NAM interface-calibration records found")
    if not matches:
        return False
    if matches[0] != expected:
        raise ValueError("existing NAM interface-calibration record differs")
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
        raise ValueError("duplicate NAM interface-calibration records found")
    if not matches:
        return head
    commit = matches[0].get("implementation_commit")
    if not isinstance(commit, str):
        raise ValueError("NAM interface-calibration record has no implementation commit")
    checkpoint(commit)
    return commit


def build_updated_state(
    source: dict[str, object], commit: str
) -> dict[str, object]:
    validate_state(source)
    already_recorded = matching_record(source, commit)
    result = copy.deepcopy(source)
    if already_recorded:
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
        raise ValueError("published commit lacks the validated calibration files")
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
        raise ValueError("NAM interface-calibration checkpoint is not applied")
    print(
        f"Verified {NAME}; records={len(state['completed_checkpoints'])}, "
        "Fractal checkpoint and independent cursors preserved."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
