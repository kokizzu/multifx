#!/usr/bin/env python3
"""Append the published Android Oboe boundary to ToneGrid adoption history."""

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
NAME = "ToneGrid source adoption — Android Oboe host callback boundary"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
IMPLEMENTATION_COMMIT = "0b601a7db88b730db4bbf94cf22e1a44095bb0f3"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_URL = (
    f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"
)
SOURCES = [
    TONEGRID_URL,
    "https://google.github.io/oboe/classoboe_1_1_full_duplex_stream.html",
    "https://google.github.io/oboe/classoboe_1_1_audio_stream_builder.html",
    "https://github.com/google/oboe/blob/main/samples/LiveEffect/README.md",
]
OLD_HOST_REMAINING = (
    "WASAPI device-rate adaptation is published at capture/render boundaries "
    "around a fixed 48 kHz float32 engine. Android/Linux live adapters, physical "
    "Windows endpoint playback, sustained device-clock drift behavior, and "
    "physical round-trip latency remain open."
)
NEW_HOST_REMAINING = (
    "WASAPI device-rate adaptation is published at capture/render boundaries "
    "around a fixed 48 kHz float32 engine. The Android Oboe callback adapter "
    "and Linux JACK/PipeWire one-effect CLI host are published; full Android "
    "app/SDK/device integration, Linux preset-graph and real-server routing, "
    "physical Windows endpoint playback, sustained device-clock drift behavior, "
    "and physical round-trip latency remain open."
)
ROADMAP_STATUS_SUFFIX = (
    "The Android Oboe callback boundary is published in "
    f"{IMPLEMENTATION_COMMIT}, and the Linux JACK/PipeWire one-effect CLI host "
    "is published in 70d03ae6810734715df3ddcdfc452eaa885938fc. These are partial "
    "host paths: Android app/device integration, Linux real-server routing, and "
    "complete no-gap preset/graph switching remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Android Oboe duplex callback boundary. No Android SDK/NDK build, APK, "
        "tablet, or physical audio route was available for this checkpoint."
    ),
    "feature": (
        "Project-authored Android Oboe stream-pair and PCM/float callback adapter "
        "for ToneGrid-inspired cross-platform DSP workflows; this is a host "
        "boundary, not ToneGrid DSP or application parity."
    ),
    "category": "host integration",
    "documented_controls": (
        "The pinned ToneGrid source describes a desktop pedalboard/NAM application "
        "and its own host workflows. Google's Oboe FullDuplexStream guidance "
        "opens playback first, then synchronizes capture with output callbacks."
    ),
    "project_controls": (
        "The adapter requests LowLatency/Shared streams, opens output before "
        "capture at the negotiated output rate, and rejects unsupported rates or "
        "channel layouts. Float32 endpoints pass directly through the processor; "
        "PCM16 capture is decoded once and PCM16 render is encoded once at the "
        "host edges. The effect graph remains float32 with no per-effect PCM, "
        "ADC, or DAC conversion. Callback state is bounded and preallocated; "
        "stream errors request paired recovery on a control thread."
    ),
    "verification": {
        "native_contract": (
            "make -s test-android-audio-boundary passes 8 contract cases and "
            "CTest 1/1 using a local Oboe API stub. It covers output-first "
            "opening, matched rates, errors from both endpoints, format fallback, "
            "single-boundary PCM conversion, float32 buffer passthrough, partial "
            "reads, bounded callbacks, reconnect requests, and no callback "
            "allocations. No dependency was downloaded."
        ),
        "performance": (
            "Ryzen 9 5950X, GNU C++ 13.3 Release, 48 kHz stereo/128 frames, "
            "2,000 warm-up and 20,000 callbacks: Float32 p95 uses 0.0105% of the "
            "2.667 ms deadline with 0 B scratch; PCM16 boundary conversion uses "
            "0.0480% p95 with 2,048 B scratch. Both runs report 0/20,000 misses "
            "and 0 allocations. These are tiny native bridge measurements, not "
            "Android, full-chain, or device performance."
        ),
        "build_and_documentation": (
            "Root CMake and Make expose the Android host target and dependency-free "
            "contract tests. make -s test-docs passes 326 requirements / 354 rows; "
            "make -s windows-cross-build reconfigures successfully with no pending "
            "MinGW targets; git diff --check passes."
        ),
        "audio_boundary": (
            "Android PCM conversion is performed at input/output host boundaries; "
            "the processor receives float32. Linux JACK/PipeWire receives planar "
            "float32 and leaves physical endpoint conversion to JACK/server. No "
            "per-effect ADC/DAC conversion is performed. Android graph-switch "
            "continuity is not yet integrated or established by this adapter test."
        ),
    },
    "remaining": [
        "Build an Android application with SDK/NDK/Oboe integration, RECORD_AUDIO permission, foreground lifecycle, and device selection; test APK and real routing on target hardware.",
        "Connect the Android callback to the prepared full preset graph and test no-silent-block effect/preset switching, tails, reconnect, CPU, and latency on a device.",
        "Complete Linux JACK/PipeWire real-server routing and full preset-graph switching; this published CLI currently exposes one selected effect.",
    ],
    "official_source": {"urls": SOURCES},
    "source_urls": SOURCES,
    "qualification": (
        "This adapter provides a float32 host boundary for independently authored "
        "DSP. It makes no ToneGrid code, sound, DSP, or application-parity claim. "
        "ToneGrid application code is AGPL-3.0-only; NAM captures, IRs, lesson "
        "media, logos, and other third-party content retain separate terms. No "
        "ToneGrid source or assets are copied or bundled. Native stub tests do not "
        "establish Android app, device, latency, or gapless full-graph behavior."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Adapter/docs commit {IMPLEMENTATION_COMMIT} is published on upstream "
        "main. Native stub-backed callback tests, documentation validation, and "
        "the Windows cross-build reconfigure pass. Android app/SDK/device and "
        "full graph-switch integration remain open."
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
    origin_main = git("rev-parse", "origin/main")
    fetched = git("rev-parse", "FETCH_HEAD")
    if head != origin_main or head != fetched:
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def has_matching_record(state: dict[str, object]) -> bool:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in records if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate Android Oboe research records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("an existing Android Oboe record differs; inspect it")
    return True


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    current = source.get("current_checkpoint")
    latest = source.get("latest_audit")
    if not isinstance(current, dict) or current.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("current flagship checkpoint changed; inspect before applying")
    if not isinstance(latest, dict) or latest.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("latest audit no longer matches the current checkpoint")
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    records = source.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    roadmaps = [item for item in records if item.get("name") == ROADMAP_NAME]
    if len(roadmaps) != 1:
        raise ValueError("expected exactly one ToneGrid adoption roadmap")

    result = copy.deepcopy(source)
    roadmap = next(
        item for item in result["completed_checkpoints"]
        if item.get("name") == ROADMAP_NAME
    )
    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list):
        raise ValueError("ToneGrid roadmap remaining work must remain a list")
    old_matches = [item for item in remaining if item == OLD_HOST_REMAINING]
    new_matches = [item for item in remaining if item == NEW_HOST_REMAINING]
    if len(old_matches) > 1 or len(new_matches) > 1 or (old_matches and new_matches):
        raise ValueError("ToneGrid host status is duplicated or inconsistent")
    if old_matches:
        remaining[remaining.index(OLD_HOST_REMAINING)] = NEW_HOST_REMAINING
    elif not new_matches:
        raise ValueError("ToneGrid host status changed; inspect before applying")

    status = roadmap.get("status")
    if not isinstance(status, str):
        raise ValueError("ToneGrid roadmap status must remain text")
    if ROADMAP_STATUS_SUFFIX not in status:
        roadmap["status"] = status.rstrip() + " " + ROADMAP_STATUS_SUFFIX

    already_recorded = has_matching_record(source)
    if not already_recorded:
        result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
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
    if not has_matching_record(state):
        raise ValueError("Android Oboe research record has not been applied")
    roadmap = [
        item for item in state["completed_checkpoints"]
        if item.get("name") == ROADMAP_NAME
    ]
    if len(roadmap) != 1:
        raise ValueError("ToneGrid adoption roadmap is missing or duplicated")
    if NEW_HOST_REMAINING not in roadmap[0].get("remaining", []):
        raise ValueError("ToneGrid host roadmap status was not updated")
    if ROADMAP_STATUS_SUFFIX not in roadmap[0].get("status", ""):
        raise ValueError("ToneGrid roadmap status does not cite the host checkpoint")
    print(
        "Verified ToneGrid Android Oboe record; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"queue={len(state['next_research'])}, "
        "both independent cursors are preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if args.action == "verify":
        verify_state()
    elif args.action == "plan":
        print(f"implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will append one ToneGrid Android host record and update one roadmap "
            f"host item ({len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])})"
        )
        print(
            "will preserve current checkpoint, latest audit, active-goal history, "
            "both independent cursors, and all 19 queued items"
        )
    else:
        if updated == state:
            print("Android Oboe research record is already applied; no state changed.")
        else:
            write_atomic(
                STATE_PATH,
                json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
            )
            print(f"Appended Android Oboe record for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
