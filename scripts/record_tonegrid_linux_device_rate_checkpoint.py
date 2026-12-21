#!/usr/bin/env python3
"""Append Linux JACK fixed-rate support to the pinned ToneGrid research ledger."""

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
DATE = "2026-12-21"
NAME = "ToneGrid source adoption — Linux JACK device-rate adaptation"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
IMPLEMENTATION_COMMIT = "ce437bc8a8706c1ed6ff0cda2cd5712b8d0673c0"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_BASE = (
    "https://github.com/gbenselum/tonegrid-source/blob/"
    f"{TONEGRID_REVISION}"
)
ROADMAP_EVIDENCE = (
    f"Linux JACK fixed-rate graph adaptation is published in {IMPLEMENTATION_COMMIT} "
    "on upstream main. The 48 kHz Float32 graph adapts mismatched 8–192 kHz server "
    "rates once at each boundary and bypasses conversion at 48 kHz. The local A2 "
    "Guitar-TECHS run and five-rate effect-switch matrix pass without callback "
    "allocations, deadline misses, silent blocks, or converter underflows. Physical "
    "JACK/PipeWire routing, Windows endpoint playback, clock drift, round-trip "
    "latency, and listening remain manual."
)
PROJECT_CONTROLS_APPENDIX = (
    " Linux JACK now fixes the graph at 48 kHz and uses the shared bounded Float32 "
    "rate adapter at input/output boundaries for mismatched 8–192 kHz server rates; "
    "equal 48 kHz bypasses both adapters. JACK/server retains physical ADC/DAC and "
    "PCM ownership."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid source snapshot {TONEGRID_REVISION}; no device or firmware "
        "behavior parity is claimed."
    ),
    "feature": (
        "Keep the Linux JACK preset graph at 48 kHz and adapt mismatched server "
        "rates only at its Float32 input and final output boundaries."
    ),
    "category": "audio device-rate boundary",
    "documented_controls": (
        "The pinned ToneGrid DeviceRateProcessor uses a 48 kHz graph, accepts "
        "8–192 kHz endpoints, bypasses conversion at 48 kHz, and confines rate "
        "adaptation to the graph boundary."
    ),
    "project_controls": (
        "Linux JACK prepares a fixed 48 kHz graph for mono/stereo server rates "
        "from 8–192 kHz. A shared bounded 12-tap, 64-phase Float32 adapter runs "
        "once at input and once after the final effect only when rates differ; "
        "equal 48 kHz bypasses it. Preallocated converter state survives effect "
        "and preset switches. JACK/server owns physical-interface ADC/DAC and PCM "
        "format. No effect performs sample-format or device-rate conversion."
    ),
    "verification": {
        "automated": (
            "make -s test-linux-jack-preset-graph passes 1/1. It runs the local "
            "prerecorded Guitar-TECHS stereo DI through repository-local A2 NAM "
            "at 44.1 kHz for 2,000 measured 128-frame callbacks, plus generated "
            "Float32 440 Hz 8/44.1/48/96/192 kHz cases with a midpoint effect "
            "switch (512 callbacks each). The switch matrix reports no silent "
            "blocks, callback allocations, deadline misses, converter underflows, "
            "or large adjacent output steps. make -s "
            "test-wasapi-preset-graph-processor passes 1/1 and "
            "make -s test-windows-preset-host passes MinGW build plus isolated "
            "Wine CLI smoke. These checks do not exercise physical devices."
        ),
        "performance_and_memory": (
            "Linux x86_64 AMD Ryzen 9 5950X Release. Local A2 plus prerecorded "
            "Guitar-TECHS DI at 44.1 kHz stereo/128 frames measured p95/max "
            "callback-budget use 7.49583/12.16678%, with 0/2,000 misses, "
            "allocations, silent callbacks, and underflow frames. The reported "
            "route memory is 85,292 B, including 10,624 B of rate adapters and "
            "a 4,464 B Float32 workspace. Generated Clean Boost rate-matrix p95 "
            "use at 8/44.1/48/96/192 kHz was 0.23769/0.30836/0.02438/0.78008/"
            "0.77400%; adapter storage at equal 48 kHz is 0 B. These are one-host "
            "software measurements, not a hardware DSP meter or target guarantee."
        ),
        "latency_and_limits": (
            "The 44.1 kHz route reports 15 device frames (about 0.340 ms) of "
            "filter lookahead; the 8/48/96/192 kHz matrix reports 9/0/22/36 "
            "frames. This excludes JACK/PipeWire period buffering, scheduling, "
            "physical round trip, and device-clock drift compensation. Physical "
            "JACK/PipeWire and Windows endpoint playback and human listening "
            "remain unverified."
        ),
    },
    "remaining": [
        "Physical JACK/PipeWire routing, independent-device clock drift, actual round-trip latency, physical Windows playback, Android app/device routing, and human listening remain manual checks."
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_REVISION}",
            f"{SOURCE_BASE}/Source/DeviceRateProcessor.cpp",
            f"{SOURCE_BASE}/Source/DeviceRateProcessor.h",
        ]
    },
    "qualification": (
        "The Linux rate adapter is independently authored and reuses the project's "
        "existing shared Float32 boundary converter; it does not copy ToneGrid code "
        "or claim ToneGrid DSP, firmware, hardware, or sound parity. JACK/server "
        "performs physical ADC/DAC and PCM handling. Drift correction and live "
        "physical routing are not established by callback tests."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Linux JACK device-rate adaptation is published in {IMPLEMENTATION_COMMIT} "
        "on upstream main. Focused Linux, portable WASAPI, MinGW, and Wine CLI "
        "checks pass; physical-device and clock-drift checks remain manual."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    checkpoints = source.get("completed_checkpoints")
    if not isinstance(checkpoints, list) or any(
        not isinstance(item, dict) for item in checkpoints
    ):
        raise ValueError("completed_checkpoints must remain a list of objects")
    matches = [item for item in checkpoints if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate Linux device-rate records found")
    if matches and matches[0] != RECORD:
        raise ValueError("existing Linux device-rate record differs; inspect it")

    current = source.get("current_checkpoint")
    latest = source.get("latest_audit")
    if not isinstance(current, dict) or not isinstance(latest, dict):
        raise ValueError("current checkpoint/latest audit are malformed")
    if current.get("name") != latest.get("name"):
        raise ValueError("current checkpoint and latest audit are inconsistent")
    if not isinstance(source.get("continuation_cursor"), dict) or not isinstance(
        source.get("capability_audit_cursor"), dict
    ):
        raise ValueError("independent research cursors must remain objects")
    queued = source.get("next_research")
    if not isinstance(queued, list) or len(queued) != 19:
        raise ValueError("the independent 19-item research queue changed")

    roadmaps = [item for item in checkpoints if item.get("name") == ROADMAP_NAME]
    if len(roadmaps) != 1:
        raise ValueError("expected exactly one ToneGrid full-source roadmap")
    roadmap = roadmaps[0]
    project_controls = roadmap.get("project_controls")
    status = roadmap.get("status")
    verification = roadmap.get("verification")
    if not isinstance(project_controls, str) or not isinstance(status, str):
        raise ValueError("roadmap controls/status are malformed")
    if not isinstance(verification, dict):
        raise ValueError("roadmap verification must remain an object")
    recorded_evidence = verification.get("linux_device_rate_adaptation")
    if recorded_evidence not in (None, ROADMAP_EVIDENCE):
        raise ValueError("roadmap already has different Linux rate evidence")

    updated = copy.deepcopy(source)
    updated_roadmap = next(
        item for item in updated["completed_checkpoints"]
        if item.get("name") == ROADMAP_NAME
    )
    updated_roadmap["verification"]["linux_device_rate_adaptation"] = ROADMAP_EVIDENCE
    if PROJECT_CONTROLS_APPENDIX.strip() not in updated_roadmap["project_controls"]:
        updated_roadmap["project_controls"] += PROJECT_CONTROLS_APPENDIX
    status_appendix = f" {IMPLEMENTATION_COMMIT} adds Linux JACK fixed-rate adaptation."
    if status_appendix.strip() not in updated_roadmap["status"]:
        updated_roadmap["status"] += status_appendix
    if not matches:
        updated["completed_checkpoints"].append(copy.deepcopy(RECORD))
    return updated


def write_state_atomically(updated: dict[str, object]) -> None:
    payload = json.dumps(updated, indent=2, ensure_ascii=False) + "\n"
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{STATE_PATH.name}.", suffix=".tmp", dir=STATE_PATH.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as output:
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, STATE_PATH)
        directory_fd = os.open(STATE_PATH.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except BaseException:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_implementation()
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(current)
    if action == "plan":
        print(f"Implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "Will append one Linux rate checkpoint and add roadmap verification; "
            "manual device checks and independent cursors remain open."
        )
        return 0
    if action == "apply":
        write_state_atomically(updated)
        print(f"Recorded {NAME} in research-state.json.")
        return 0
    if updated != current:
        raise ValueError(f"{NAME} is missing from research-state.json")
    print(f"Verified {NAME} and its roadmap evidence.")
    print("Current checkpoint, independent cursors, and all 19 queued items remain preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
