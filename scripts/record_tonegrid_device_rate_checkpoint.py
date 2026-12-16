#!/usr/bin/env python3
"""Record the published WASAPI device-rate adapter in research-state.json."""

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
DATE = "2026-12-16"
NAME = "ToneGrid source adoption — WASAPI device-rate adaptation"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
IMPLEMENTATION_COMMIT = "e731014fe37752c0359c94b5ee8a088e3ff6d718"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}"
OLD_REMAINING = "Add tested device-rate adaptation at capture/render boundaries where required."
NEW_REMAINING = (
    "WASAPI device-rate adaptation is published at capture/render boundaries around a "
    "fixed 48 kHz float32 engine. Android/Linux live adapters, physical Windows endpoint "
    "playback, sustained device-clock drift behavior, and physical round-trip latency "
    "remain open."
)
CONTROLS_APPENDIX = (
    " WASAPI runs the effect graph at 48 kHz and resamples only mismatched capture/render "
    "boundaries; effects remain float32 between one endpoint PCM decode and one final "
    "output PCM encode."
)
OLD_STATUS_TEXT = "full presets, rate adaptation, calibration, recording"
NEW_STATUS_TEXT = "full presets, calibration, recording"
STATUS_APPENDIX = f" WASAPI device-rate adaptation is published in {IMPLEMENTATION_COMMIT}."
DOCS_APPENDIX = (
    " The 48 kHz WASAPI boundary converter, its measured CPU and memory, zero-allocation "
    "tests, and physical-device/clock-drift limitations are recorded in the checklist "
    "and latency report."
)

CHECKPOINT_STATUS = (
    f"Boundary-only WASAPI conversion is published in {IMPLEMENTATION_COMMIT} on "
    "upstream main. The full suite passes 216/216 CTests plus audio-fixture, effect "
    "manifest, documentation, and browser-startup checks; focused portable Windows-host "
    "and NAM-route suites pass 9/9 and 1/1, and the incremental MinGW build passes 37 "
    "steps. Physical Windows endpoint playback, sustained clock drift, and physical "
    "round-trip latency remain manual."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": f"ToneGrid source snapshot {TONEGRID_REVISION}; no ToneGrid hardware or firmware parity is claimed.",
    "feature": (
        "Implement bounded sample-rate conversion at the WASAPI capture and render "
        "boundaries around a fixed 48 kHz float32 effect graph."
    ),
    "category": "audio device-rate boundary",
    "documented_controls": (
        "The pinned ToneGrid DeviceRateProcessor uses a 48 kHz graph rate, accepts "
        "endpoint rates from 8–192 kHz, bypasses resampling at 48 kHz, and keeps "
        "conversion at the stereo graph boundary. Its wrapper probes resampler latency "
        "and reports peak frames."
    ),
    "project_controls": (
        "WASAPI fixes the graph at 48 kHz. A preallocated bounded 12-tap, 64-phase "
        "windowed-sinc adapter converts only mismatched capture input to 48 kHz and "
        "final float output to the render-device rate. Equal-rate 48 kHz uses the "
        "existing direct block path. Supported PCM is decoded once at capture, every "
        "effect remains float32, and output PCM is encoded once at render. No effect "
        "performs endpoint conversion."
    ),
    "verification": {
        "automated": (
            "make -s test passes 216/216 CTests, 13 audio-fixture checks, 6 effect "
            "manifest checks, documentation validation (326 source requirements / "
            "354 tracked rows), and browser startup. The portable adapter tests cover "
            "bit-exact equal-rate copies, 44.1→48 and 48→44.1 kHz 440 Hz continuity, "
            "96→48 kHz alias rejection, supported rates/channels, 64 consecutive "
            "sixfold 8→48 kHz capture packets, NAM dry passthrough while preparation "
            "is pending, and zero callback allocations. Focused Windows-host and NAM "
            "route checks pass 9/9 and 1/1. The incremental MinGW cross-build passes "
            "37 targets; this is compile coverage, not physical Windows execution."
        ),
        "performance_and_memory": (
            "AMD Ryzen 9 5950X, GCC Release, 44.1→48 kHz stereo, 20,000 128-frame "
            "engine blocks. The final full-suite run measured 85.934 ms total, or "
            "0.16113% average one-core real-time CPU. Per-callback budget use at "
            "p50/p95/p99/p99.9/max was 0.13688/0.25238/0.30788/0.70088/10.85843%; "
            "there were zero callback allocations and zero deadline overruns. The "
            "adapter uses 7,168 B for its stereo FIFO and coefficients plus a 112 B "
            "object. At 8 kHz capture, one 128-frame packet needs 810 stereo output "
            "frames (6,480 B) of conversion scratch plus 1,024 B of PCM decode scratch; "
            "known boundary working storage totals 14,784 B, excluding the capture "
            "ring and other backend state."
        ),
        "latency_and_limits": (
            "The filter reports zero lookahead for equal 48 kHz devices and about "
            "0.325 ms combined input/output lookahead for 44.1 kHz capture/render; "
            "this excludes endpoint buffers, scheduling, drift, and electrical round "
            "trip. Results are desktop measurements, not hardware DSP use or a device "
            "real-time guarantee. Physical Windows capture/render, sustained clock "
            "drift, and round-trip latency remain unverified."
        ),
        "documentation": (
            "IMPLEMENTATION_CHECKLIST.md, LATENCY_AND_QUALITY.md, "
            "PROJECT_REQUIREMENTS.md, and README.md record the boundary policy, "
            "source pin, implementation, measurements, and manual limits."
        ),
    },
    "remaining": [
        "Physical Windows endpoint playback at mismatched rates, sustained independent-device clock drift, and electrical round-trip latency remain manual.",
        "Android/Linux live audio adapters and their device-rate boundary conversion remain open.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"{TONEGRID_BASE}/Source/DeviceRateProcessor.cpp",
            f"{TONEGRID_BASE}/Source/DeviceRateProcessor.h",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"{TONEGRID_BASE}/Source/DeviceRateProcessor.cpp",
        f"{TONEGRID_BASE}/Source/DeviceRateProcessor.h",
    ],
    "qualification": (
        "This is an independent bounded resampler implementation informed by the pinned "
        "ToneGrid device-rate boundary, not copied ToneGrid code or DSP parity. The "
        "benchmark is one desktop run and does not establish physical-device behavior, "
        "clock-drift correction, or electrical round-trip latency. No ToneGrid code or "
        "third-party audio assets are included."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    fetched = git("rev-parse", "FETCH_HEAD")
    if head != git("rev-parse", "origin/main") or head != fetched:
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def _records(state: dict[str, object]) -> list[dict[str, object]]:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return records


def _roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in _records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source roadmap record")
    return matches[0]


def _validate_independent_state(state: dict[str, object]) -> None:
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


def _matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in _records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid device-rate records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing ToneGrid device-rate record differs; inspect it")
    return matches[0]


def _apply_roadmap_update(roadmap: dict[str, object]) -> bool:
    changed = False
    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining items must remain a string list")
    old_count = remaining.count(OLD_REMAINING)
    new_count = remaining.count(NEW_REMAINING)
    if old_count == 1 and new_count == 0:
        roadmap["remaining"] = [
            NEW_REMAINING if item == OLD_REMAINING else item for item in remaining
        ]
        changed = True
    elif old_count != 0 or new_count != 1:
        raise ValueError("the ToneGrid device-rate roadmap item changed; inspect before applying")

    controls = roadmap.get("project_controls")
    if not isinstance(controls, str):
        raise ValueError("ToneGrid roadmap project_controls must remain a string")
    if not controls.endswith(CONTROLS_APPENDIX):
        if CONTROLS_APPENDIX.strip() in controls:
            raise ValueError("partial device-rate project-controls wording found")
        roadmap["project_controls"] = controls.rstrip() + CONTROLS_APPENDIX
        changed = True

    status = roadmap.get("status")
    if not isinstance(status, str):
        raise ValueError("ToneGrid roadmap status must remain a string")
    if STATUS_APPENDIX not in status:
        if status.count(OLD_STATUS_TEXT) != 1:
            raise ValueError("ToneGrid roadmap status changed; inspect before applying")
        status = status.replace(OLD_STATUS_TEXT, NEW_STATUS_TEXT)
        roadmap["status"] = status + STATUS_APPENDIX
        changed = True

    verification = roadmap.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    previous = verification.get("device_rate_adaptation")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing device-rate roadmap verification differs")
    if previous is None:
        verification["device_rate_adaptation"] = CHECKPOINT_STATUS
        changed = True

    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("ToneGrid roadmap documentation verification must remain a string")
    if not documentation.endswith(DOCS_APPENDIX):
        if DOCS_APPENDIX.strip() in documentation:
            raise ValueError("partial device-rate documentation note found")
        verification["documentation"] = documentation.rstrip() + DOCS_APPENDIX
        changed = True
    return changed


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    _validate_independent_state(source)
    existing = _matching_record(source)
    result = copy.deepcopy(source)
    roadmap = _roadmap(result)
    changed = _apply_roadmap_update(roadmap)
    if existing is None:
        _records(result).insert(0, copy.deepcopy(RECORD))
        changed = True
    if not changed:
        return copy.deepcopy(source)
    result["updated"] = DATE
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="\n",
        dir=path.parent,
        prefix=f".{path.name}-",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    _validate_independent_state(state)
    updated = build_updated_state(state)
    if updated != state:
        raise ValueError("published ToneGrid device-rate checkpoint has not been applied")
    print(
        "Verified published ToneGrid device-rate checkpoint; "
        f"completed={len(_records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()

    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    _validate_independent_state(state)
    if args.action == "verify":
        verify_state()
        return 0
    updated = build_updated_state(state)
    if updated == state:
        print("ToneGrid device-rate record and roadmap are already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will append one device-rate checkpoint ({len(_records(state))} -> "
            f"{len(_records(updated))}) and update the exact roadmap item"
        )
        print(
            "will preserve the other roadmap items, prior records, active/current "
            "checkpoints, independent cursors, and all 19 queued research items"
        )
    elif args.action == "apply":
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded ToneGrid device-rate commit {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
