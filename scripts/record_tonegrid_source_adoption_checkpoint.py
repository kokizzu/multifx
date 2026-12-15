#!/usr/bin/env python3
"""Append the published ToneGrid-inspired effects checkpoint to research history."""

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
NAME = "ToneGrid source adoption — Tone Tilt and ADT Spread"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
IMPLEMENTATION_COMMIT = "3d301cd50d12d32dcdea8c5c2074fc701d140dbb"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_BASE = (
    "https://github.com/gbenselum/tonegrid-source/blob/"
    f"{TONEGRID_REVISION}"
)
SOURCES = [
    f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
    f"{SOURCE_BASE}/LICENSING.md",
    f"{SOURCE_BASE}/CONTENT.md",
    f"{SOURCE_BASE}/Source/Effects/Pedalboard/ToneTilt.h",
    f"{SOURCE_BASE}/Source/Effects/StereoSpread/StereoSpreadProcessor.h",
    f"{SOURCE_BASE}/Source/Effects/StereoSpread/SpreadControls.h",
]
NEXT_FEATURE = (
    "Continue ToneGrid adoption with the separate pre-pedal mono PitchEngine, "
    "then bounded user-supplied NAM format/inference, model-attached Amp EQ and "
    "static Amp Normalization. Audit PLAY/JAM/LEARN/RECORD, guitar calibration, "
    "recording/export, and production preset switching as distinct application "
    "features. Preserve the existing flagship cursor and independent queues."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "ToneGrid public source snapshot "
        f"{TONEGRID_REVISION}; no device firmware or ToneGrid sound parity is claimed."
    ),
    "feature": (
        "Independently authored Tone Tilt in the existing Equalizer row and ADT "
        "Spread in the existing Stereo & image Enhancer row; picker membership "
        "remains 162 rows."
    ),
    "category": "source-inspired effects",
    "documented_controls": (
        "Tone Tilt uses a fixed 1 kHz pivot and smoothed tilt gain. ADT Stereo "
        "Spread uses a mono-safe low band and a modulated/diffused delayed high "
        "band. The source application is AGPL-3.0-only; third-party captures, "
        "IRs, and other assets retain separate terms."
    ),
    "project_controls": (
        "Tone Tilt has a neutral 0 dB default, ±6 dB range, and 20 ms ramp. ADT "
        "Spread defaults to 15 ms signed offset, 25% wobble, 130 Hz crossover, "
        "crossover/wobble/diffusion enabled, and 100% wet. ADT retains centered "
        "low frequencies and warms delay/filter state while bypassed, leaving "
        "dry samples unchanged. No ToneGrid code or assets are copied."
    ),
    "verification": {
        "native_and_cli": (
            "make -s web-test-adt-spread passes the focused enhancer CTest and "
            "offline CLI regression; it also runs the repository's native/WASM "
            "chain comparison. Tone Tilt's focused native and CLI tests passed "
            "in the same implementation checkpoint."
        ),
        "browser_wasm": (
            "HeadlessChrome 151 at 48 kHz with local prerecorded stereo "
            "Guitar-TECHS DI reports ADT stereo RMS difference 0.0499941; 40 Hz "
            "dual-mono side/mid ratio 0.0080607; 256-frame scene transition has "
            "no silent block or worklet restart. After 50 ms tone, 100 ms bypass "
            "(over the 25.2 ms maximum delay), and silent re-enable, resumed peak "
            "is exactly 0 and stale audio is suppressed."
        ),
        "windows": (
            "make -s test-windows-adt-spread passes 1/1 portable WASAPI tests. "
            "make -s windows-cross-build exits successfully with no pending "
            "MinGW targets. This is not physical Windows endpoint playback."
        ),
        "performance": (
            "Ryzen 9 5950X Release, 48 kHz stereo/128 frames, 2,000 warm-up and "
            "5,000 measured blocks: ADT active p95 0.3203% and bypass state-warm "
            "p95 0.4215% of the 2.667 ms callback budget; object plus owned state "
            "5,336 B, zero fixed algorithmic latency, and no processing/callback "
            "allocations. The 4.3007% bypass maximum is a single-run timing outlier."
        ),
        "documentation_and_ledger": (
            "make -s test-docs passes (326 source requirements / 354 tracked rows); "
            "make -s research-verify passes before this record (269 completed, "
            "19 queued); jq JSON parsing and git diff --check pass."
        ),
    },
    "remaining": [
        "Add the separate pre-pedal mono PitchEngine; existing in-chain pitch blocks do not represent this topology.",
        "Build a bounded user-supplied NAM metadata path and one explicitly supported inference architecture; keep model loading/destruction off the callback.",
        "Attach Amp EQ and static Amp Normalization to validated model metadata; do not treat normalization as a compressor or limiter.",
        "Audit ToneGrid PLAY/JAM/LEARN/RECORD, local presets, guitar calibration, and recording/export as separate application features.",
        "Production preset loading and complete graph switching, human listening, hardware playback, and target-device timing remain open.",
    ],
    "official_source": {"urls": SOURCES},
    "source_urls": SOURCES,
    "qualification": (
        "These are project-authored role implementations, not ToneGrid DSP, sound, "
        "capture, preset, or firmware parity. ToneGrid's code is AGPL-3.0-only; "
        "its NAM captures, IRs, presets, illustrations, logos, and lesson media "
        "have separate terms and are not copied or bundled. General wah, studio "
        "compression, graphic EQ, and clean boost have broad Multifx counterparts; "
        "the nine named ToneGrid drive/fuzz slots are capture identities and are "
        "not reproduced by generic effects. This record is appended to history "
        "without changing the current flagship checkpoint, either research cursor, "
        "or the independent 19-item queue."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published and "
        "verified on origin/main. Focused native/CLI, browser/WASM, Windows "
        "processor, MinGW, docs, research, JSON, and whitespace checks pass; "
        "source-specific features listed in remaining are still open."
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


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    current = source.get("current_checkpoint")
    latest = source.get("latest_audit")
    if not isinstance(current, dict) or current.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("current flagship checkpoint changed; inspect before applying")
    if not isinstance(latest, dict) or latest.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("latest audit no longer matches the independent checkpoint")
    if not isinstance(source.get("next_research"), list) or len(source["next_research"]) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    records = source.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    already_recorded = has_matching_record(source)

    result = copy.deepcopy(source)
    if already_recorded:
        return result
    result["updated"] = DATE
    result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    return result


def has_matching_record(state: dict[str, object]) -> bool:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in records if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid history records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("an existing ToneGrid record differs; inspect before replacing")
    return True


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
        raise ValueError("ToneGrid research history record has not been applied")
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or not isinstance(latest, dict):
        raise ValueError("current checkpoint/latest audit are malformed")
    if current.get("name") != latest.get("name"):
        raise ValueError("current checkpoint and latest audit are inconsistent")
    print(
        "Verified published ToneGrid effects history record; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"queue={len(state['next_research'])}, "
        f"current={current['name']} remains consistent."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()

    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    already_recorded = has_matching_record(state)
    if args.action == "verify":
        verify_state()
        return 0
    if already_recorded:
        print("ToneGrid history record is already applied; no state changed.")
        return 0
    updated = build_updated_state(state)
    if args.action == "plan":
        print(f"implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will append one ToneGrid record to completed history "
            f"({len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])})"
        )
        print(
            "will preserve current checkpoint, latest audit, both research cursors, "
            "active-goal history, and all 19 queued items"
        )
    elif args.action == "apply":
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Appended ToneGrid history record for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
