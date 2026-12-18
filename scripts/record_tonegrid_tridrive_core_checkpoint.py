#!/usr/bin/env python3
"""Record the published partial TRI-DRIVE-inspired native core."""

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
DATE = "2026-12-19"
NAME = "ToneGrid feature/bassv1 TRI-DRIVE partial native core"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
MBC_NAME = "ToneGrid bassv1 TRI-COMP subset — cross-band gain-reduction link"
IMPLEMENTATION_COMMIT = "e585301d9be0d7a8e9098a2fc7a21b36b6a74100"
SOURCE_BASE = "https://github.com/gbenselum/tonegrid-source"
SOURCE_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_BRANCH = "a148f8d77df108d98e5be14ebc354c0a29e05820"

OLD_ROADMAP_ITEM = (
    "Compare the unmerged ToneGrid feature/bassv1 head "
    "a148f8d77df108d98e5be14ebc354c0a29e05820 with Multifx's existing "
    "instrument-mode, Bass, and multiband DSP. Review Bass Rack interaction, "
    "TRI-COMP/TRI-DRIVE behavior, three-band processing, preset/state "
    "serialization, and tests; implement only verified project gaps as "
    "independent code with automated tests, CPU/memory measurements, and "
    "gapless switching. This branch is not shipped on ToneGrid main."
)
NEW_ROADMAP_ITEM = (
    "Continue adapting the unmerged ToneGrid feature/bassv1 head "
    "a148f8d77df108d98e5be14ebc354c0a29e05820. The partial project-authored "
    "ThreeBandDrive core is published, while browser/WASM picker integration, "
    "Windows/Linux live-host routes, richer drive modes, oversampling, cab/IR, "
    "post-EQ, Bass Rack/instrument-mode interaction, TRI-COMP harmonic/audio "
    "filter behavior, and preset/state support remain open. Implement only "
    "verified gaps as independent code with automated tests, CPU/memory "
    "measurements, and gapless switching. This branch is not shipped on "
    "ToneGrid main."
)
WINDOWS_ROADMAP_ITEM = (
    "Continue adapting the unmerged ToneGrid feature/bassv1 head "
    "a148f8d77df108d98e5be14ebc354c0a29e05820. The partial project-authored "
    "ThreeBandDrive core and Windows WASAPI route are published; browser/WASM "
    "picker and Linux live-host integration, richer drive modes, oversampling, "
    "cab/IR, post-EQ, Bass Rack/instrument-mode interaction, TRI-COMP "
    "harmonic/audio filter behavior, and preset/state support remain open. "
    "Implement only verified gaps as independent code with automated tests, "
    "CPU/memory measurements, and gapless switching. This branch is not "
    "shipped on ToneGrid main."
)
BROWSER_ROADMAP_ITEM = (
    "Continue adapting the unmerged ToneGrid feature/bassv1 head "
    "a148f8d77df108d98e5be14ebc354c0a29e05820. The partial project-authored "
    "ThreeBandDrive core, Windows WASAPI route, and browser/WASM picker are "
    "published; Linux live-host integration, richer drive modes, oversampling, "
    "cab/IR, post-EQ, Bass Rack/instrument-mode interaction, TRI-COMP "
    "harmonic/audio filter behavior, and preset/state support remain open. "
    "Implement only verified gaps as independent code with automated tests, "
    "CPU/memory measurements, and gapless switching. This branch is not "
    "shipped on ToneGrid main."
)
OLD_MBC_REMAINING = (
    "TRI-DRIVE split-band processing, Bass Rack/instrument mode, and "
    "preset/state integration remain open."
)
NEW_MBC_REMAINING = (
    "A partial base-rate ThreeBandDrive core is published but lacks browser "
    "picker and live-host integration, richer modes, oversampling, cab/IR, "
    "post-EQ, and preset/state support. Bass Rack/instrument mode remains "
    "open."
)
WINDOWS_MBC_REMAINING = (
    "The partial base-rate ThreeBandDrive core and Windows live-host route "
    "are published; browser picker/WASM and Linux live-host integration, "
    "richer modes, oversampling, cab/IR, post-EQ, and preset/state support "
    "remain open. Bass Rack/instrument mode remains open."
)
BROWSER_MBC_REMAINING = (
    "The partial base-rate ThreeBandDrive core, Windows host route, and "
    "browser/WASM picker are published; Linux live-host integration, richer "
    "modes, oversampling, cab/IR, post-EQ, and preset/state support remain "
    "open. Bass Rack/instrument mode remains open."
)
STATUS = (
    "A project-authored ThreeBandDrive native core is published in "
    f"{IMPLEMENTATION_COMMIT}. It provides complementary three-band splits, "
    "a clean low band, separate base-rate Mid/High shaping, safe neutral "
    "defaults, 10 ms parameter ramps, and no added fixed latency or process "
    "allocations. It is a partial core only: no picker/browser/Windows/Linux "
    "route, oversampling, cabinet/IR, named modes, post-EQ, saved preset, "
    "Bass Rack, or ToneGrid DSP/sound parity is claimed."
)
ROADMAP_APPENDIX = " " + STATUS

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "source_revision": {
        "pinned_main": SOURCE_MAIN,
        "unmerged_feature_bassv1": SOURCE_BRANCH,
    },
    "feature": (
        "Independently authored, partial native three-band drive core inspired "
        "by the unmerged TRI-DRIVE branch; not source-code, DSP, or sound parity."
    ),
    "category": "Drive & fuzz / branch-only feature adaptation",
    "project_implementation": {
        "files": [
            "include/tabletfx/effects/three_band_drive.hpp",
            "src/effects/three_band_drive.cpp",
        ],
        "behavior": (
            "Two complementary cascaded one-pole splits separate Low/Mid/High. "
            "Low stays clean; Mid and High have independent normalized base-rate "
            "shaping. Default drive is zero, controls ramp over 10 ms, and mono "
            "or stereo processing uses bounded preallocated state."
        ),
        "limitations": (
            "Not exposed by the effect picker, browser/WASM, Windows/Linux live "
            "hosts, or presets. It omits oversampling, selectable saturation "
            "modes, cabinet/IR, post-EQ, and Bass Rack/instrument mode. The "
            "nonlinear base-rate path can alias."
        ),
    },
    "verification": {
        "focused_test": "make -s test-three-band-drive passes the native signal, bounds, reset, and process-allocation checks.",
        "benchmark": (
            "make -s bench-three-band-drive on AMD Ryzen 9 5950X, GCC 13.3.0, "
            "CMake Release, 48 kHz stereo/128 frames (2.6667 ms budget), "
            "3,000 warm-up plus 20,000 measured callbacks: p50/p95/p99/p99.9/"
            "max = 0.0900/0.1129/0.1733/0.3169/1.1554% of deadline; 0/20,000 "
            "misses, zero allocations, 216 B object/state, zero fixed latency. "
            "One desktop run; not a device or whole-chain guarantee."
        ),
        "implementation_commit": IMPLEMENTATION_COMMIT,
        "audio_boundary": (
            "The core operates on shared float32 samples. Host/device input is "
            "decoded once before the chain and output is encoded once after it; "
            "there is no per-effect ADC/DAC or sample-format conversion."
        ),
    },
    "remaining": [
        "Integrate into the categorized picker and browser/WASM AudioWorklet; verify local prerecorded-guitar Play and effect-switch continuity.",
        "Add and test the Windows live-host route, preserving the existing input/output conversion boundary.",
        "Review source-branch oversampling, selectable drive modes, cabinet/IR, post-EQ, Bass Rack/instrument mode, and preset-state work as separate useful gaps; do not assume full parity is desirable.",
    ],
    "source_urls": [
        f"{SOURCE_BASE}/tree/{SOURCE_BRANCH}",
        f"{SOURCE_BASE}/compare/{SOURCE_MAIN}...{SOURCE_BRANCH}",
    ],
    "qualification": (
        "The compared TRI-DRIVE code is on an unmerged feature branch, not "
        "pinned ToneGrid main. This project-authored subset is not a port of "
        "ToneGrid code and makes no algorithm, settings, or sound-parity claim. "
        "ToneGrid application code is AGPL-3.0-only; no source or content assets "
        "were copied."
    ),
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    for ref in ("HEAD", "FETCH_HEAD", "origin/main"):
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, ref],
            cwd=ROOT, check=True, capture_output=True, text=True,
        )
    if git("rev-parse", "HEAD") != git("rev-parse", "origin/main"):
        raise ValueError("synchronize main with origin/main before ledger work")


def completed(state: dict[str, object]) -> list[dict[str, object]]:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return records


def unique_record(records: list[dict[str, object]], name: str) -> dict[str, object]:
    matches = [item for item in records if item.get("name") == name]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one existing checkpoint named {name!r}")
    return matches[0]


def validate_independent_state(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = state.get(key)
        if not isinstance(value, dict):
            raise ValueError(f"{key} must remain an object")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def append_exact(value: str, addition: str, description: str) -> str:
    if value.endswith(addition):
        return value
    if addition.strip() in value:
        return value
    return value.rstrip() + addition


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    source_records = completed(source)
    prior_matches = [item for item in source_records if item.get("name") == NAME]
    if len(prior_matches) > 1:
        raise ValueError("duplicate ThreeBandDrive records found")
    if prior_matches and prior_matches[0] != RECORD:
        raise ValueError("existing ThreeBandDrive record differs")

    result = copy.deepcopy(source)
    records = completed(result)
    roadmap = unique_record(records, ROADMAP_NAME)
    verification = roadmap.get("verification")
    remaining = roadmap.get("remaining")
    status = roadmap.get("status")
    if not isinstance(verification, dict) or not isinstance(remaining, list) or not isinstance(status, str):
        raise ValueError("ToneGrid roadmap fields changed; inspect before applying")
    previous_status = verification.get("three_band_drive_core")
    if previous_status is not None and previous_status != STATUS:
        raise ValueError("existing ThreeBandDrive roadmap status differs")
    verification["three_band_drive_core"] = STATUS

    if OLD_ROADMAP_ITEM in remaining:
        if remaining.count(OLD_ROADMAP_ITEM) != 1:
            raise ValueError("duplicate old ToneGrid roadmap item found")
        remaining[remaining.index(OLD_ROADMAP_ITEM)] = NEW_ROADMAP_ITEM
    elif NEW_ROADMAP_ITEM not in remaining:
        if WINDOWS_ROADMAP_ITEM not in remaining and BROWSER_ROADMAP_ITEM not in remaining:
            raise ValueError("expected ToneGrid branch roadmap item is missing")
        superseding = BROWSER_ROADMAP_ITEM if BROWSER_ROADMAP_ITEM in remaining else WINDOWS_ROADMAP_ITEM
        if remaining.count(superseding) != 1:
            raise ValueError("duplicate superseding ToneGrid branch roadmap item found")
    elif remaining.count(NEW_ROADMAP_ITEM) != 1:
        raise ValueError("duplicate updated ToneGrid roadmap item found")
    roadmap["status"] = append_exact(status, ROADMAP_APPENDIX, "roadmap")

    mbc = unique_record(records, MBC_NAME)
    mbc_remaining = mbc.get("remaining")
    mbc_verification = mbc.get("verification")
    if not isinstance(mbc_remaining, list) or not isinstance(mbc_verification, dict):
        raise ValueError("TRI-COMP checkpoint fields changed; inspect before applying")
    if OLD_MBC_REMAINING in mbc_remaining:
        if mbc_remaining.count(OLD_MBC_REMAINING) != 1:
            raise ValueError("duplicate TRI-DRIVE remaining item found")
        mbc_remaining[mbc_remaining.index(OLD_MBC_REMAINING)] = NEW_MBC_REMAINING
    elif NEW_MBC_REMAINING not in mbc_remaining:
        if WINDOWS_MBC_REMAINING not in mbc_remaining and BROWSER_MBC_REMAINING not in mbc_remaining:
            raise ValueError("expected TRI-DRIVE remaining item is missing")
        superseding_mbc = BROWSER_MBC_REMAINING if BROWSER_MBC_REMAINING in mbc_remaining else WINDOWS_MBC_REMAINING
        if mbc_remaining.count(superseding_mbc) != 1:
            raise ValueError("duplicate superseding TRI-DRIVE remaining item found")
    elif mbc_remaining.count(NEW_MBC_REMAINING) != 1:
        raise ValueError("duplicate updated TRI-DRIVE remaining item found")
    previous = mbc_verification.get("tri_drive_native_core")
    if previous is not None and previous != STATUS:
        raise ValueError("existing TRI-DRIVE verification differs")
    mbc_verification["tri_drive_native_core"] = STATUS

    if not prior_matches:
        records.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def write_atomic(path: Path, content: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(content)
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if args.action == "verify":
        if updated != state:
            raise ValueError("ThreeBandDrive checkpoint is not fully recorded")
        print(
            "Verified partial ToneGrid TRI-DRIVE core checkpoint; "
            f"completed={len(completed(state))}, queue={len(state['next_research'])}, "
            "independent cursors preserved."
        )
        return 0
    if updated == state:
        print("ThreeBandDrive checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"will record {NAME}")
        print(f"completed checkpoints: {len(completed(state))} -> {len(completed(updated))}")
        print("will update only the ToneGrid roadmap and TRI-COMP remaining note")
        print("will preserve both independent cursors and all 19 queued research items")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded {NAME} for published implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
