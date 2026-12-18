#!/usr/bin/env python3
"""Record the published ThreeBandDrive browser/WASM picker route."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

from record_tonegrid_tridrive_core_checkpoint import (
    BROWSER_MBC_REMAINING,
    BROWSER_ROADMAP_ITEM,
    MBC_NAME,
    ROADMAP_NAME,
    SOURCE_BASE,
    SOURCE_BRANCH,
    SOURCE_MAIN,
)
from record_tonegrid_tridrive_windows_checkpoint import (
    IMPLEMENTATION_COMMIT as WINDOWS_COMMIT,
    UPDATED_MBC_REMAINING as CURRENT_MBC_REMAINING,
    UPDATED_ROADMAP_ITEM as CURRENT_ROADMAP_ITEM,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-19"
IMPLEMENTATION_COMMIT = "4a78269122406fd006f251b007a18a109edbcd3e"
NAME = "ToneGrid feature/bassv1 TRI-DRIVE browser/WASM picker route"
STATUS = (
    f"Browser/WASM route implementation {IMPLEMENTATION_COMMIT} is published. "
    "HeadlessChrome 151 verifies the categorized Drive & fuzz picker, local "
    "guitar-DI playback, neutral passthrough, effect switching, and stable "
    "memory. Browser callback CPU remains unmeasurable; physical listening "
    "remains manual."
)
ROADMAP_APPENDIX = (
    " The categorized browser/WASM picker now exposes partial ThreeBandDrive "
    "as Drive & fuzz ID 163/display 164. HeadlessChrome confirms bit-identical "
    "neutral output, driven-minus-dry RMS 0.06575, no Worklet restart or "
    "silent switching blocks, zero fixed latency, and stable 200 B effect, "
    "103,907,004 B chain, and 120,848,384 B WASM memory. Browser per-effect "
    "callback CPU remains unmeasured because no active-effect timer samples "
    "were usable. This remains independent project DSP with no ToneGrid "
    "parity claim. Linux host, saved state, and physical listening remain open."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "source_revision": {
        "pinned_main": SOURCE_MAIN,
        "unmerged_feature_bassv1": SOURCE_BRANCH,
        "source_path": "Source/Effects/TriDrive/TriDriveProcessor.h",
    },
    "feature": (
        "Expose the independent partial ThreeBandDrive core in the categorized "
        "browser/WASM picker; do not claim ToneGrid code, DSP, or sound parity."
    ),
    "category": "Drive & fuzz",
    "picker_index": 163,
    "display_number": 164,
    "project_implementation": {
        "behavior": (
            "A browser picker entry exposes crossovers, independent Mid/High "
            "drive, band levels, mute, and solo. Safe defaults are 180/2500 Hz, "
            "zero drive/gain, and no mute/solo. Processing uses the shared "
            "Float32 AudioWorklet/WASM chain with no added fixed latency."
        ),
        "memory": (
            "The enabled effect reports 200 B in WASM; chain and WASM memory "
            "remain stable at 103,907,004 B and 120,848,384 B across the tested "
            "on/off switches."
        ),
        "audio_boundary": (
            "Audio input is decoded at the host boundary, effects share "
            "Float32 samples, and output is encoded at the final boundary; no "
            "per-effect ADC/DAC or PCM conversion."
        ),
        "limitations": (
            "The base-rate nonlinear path can alias. No oversampling, named "
            "ToneGrid drive modes, cabinet/IR, post-EQ, Bass Rack, saved "
            "preset state, or sound parity is implemented."
        ),
    },
    "verification": {
        "browser": (
            "make -s web-test-three-band-drive passes the native test, WASM "
            "build, and HeadlessChrome 151 smoke with local 48 kHz stereo "
            "Guitar-TECHS DI. Neutral output is bit-identical to dry; "
            "driven-minus-dry RMS is 0.0657465. Enabling at frame 1,792 and "
            "bypassing at frame 10,368 keeps the same Worklet, produces no "
            "silent blocks, and leaves memory stable. Switch peak step is "
            "0.01066 versus the 0.02559 baseline limit."
        ),
        "browser_performance": (
            "HeadlessChrome timer yielded zero usable active-effect callback "
            "samples, so browser DSP CPU is unmeasured. The separate native "
            "20,000-call Release benchmark at 48 kHz stereo/128 frames reports "
            "p50/p95/p99/p99.9/max = 0.0990/0.1234/0.1534/0.3360/1.0811% of "
            "the 2.6667 ms budget, zero misses/allocations, 216 B state, and "
            "zero fixed latency; it is not a browser CPU estimate."
        ),
        "windows_route": (
            f"The separate Windows host route is published in {WINDOWS_COMMIT}."
        ),
        "implementation_commit": IMPLEMENTATION_COMMIT,
    },
    "remaining": [
        "Linux live-host route and persistent preset/state integration remain open.",
        "Browser per-effect CPU timing, human listening, and physical device playback remain unverified/manual.",
        "TRI-COMP harmonic/audio filtering, richer drive modes, anti-aliasing, cab/IR, post-EQ, and Bass Rack remain separate candidate gaps.",
    ],
    "source_urls": [
        f"{SOURCE_BASE}/blob/{SOURCE_BRANCH}/Source/Effects/TriDrive/TriDriveProcessor.h",
        f"{SOURCE_BASE}/compare/{SOURCE_MAIN}...{SOURCE_BRANCH}",
    ],
    "qualification": (
        "feature/bassv1 is unmerged and not ToneGrid main behavior. This "
        "independent project route copies no source/assets and claims no "
        "ToneGrid algorithm, controls, DSP, GUI, or sound parity."
    ),
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    for ref in ("HEAD", "FETCH_HEAD", "origin/main"):
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, ref],
            cwd=ROOT, check=True, capture_output=True, text=True,
        )
    if git("rev-parse", "HEAD") != git("rev-parse", "origin/main"):
        raise ValueError("synchronize main with origin/main before ledger update")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item queue changed")
    for key in ("current_checkpoint", "latest_audit", "continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    records = source.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must remain a list of objects")
    existing = [item for item in records if item.get("name") == NAME]
    if len(existing) > 1 or (existing and existing[0] != RECORD):
        raise ValueError("browser checkpoint is duplicated or differs")

    result = copy.deepcopy(source)
    updated_records = result["completed_checkpoints"]
    roadmap = [item for item in updated_records if item.get("name") == ROADMAP_NAME]
    mbc = [item for item in updated_records if item.get("name") == MBC_NAME]
    if len(roadmap) != 1 or len(mbc) != 1:
        raise ValueError("expected unique ToneGrid roadmap and TRI-COMP records")
    roadmap, mbc = roadmap[0], mbc[0]
    remaining = roadmap.get("remaining")
    verification = roadmap.get("verification")
    status = roadmap.get("status")
    if not isinstance(remaining, list) or not isinstance(verification, dict) or not isinstance(status, str):
        raise ValueError("ToneGrid roadmap fields changed shape")
    if CURRENT_ROADMAP_ITEM in remaining:
        if remaining.count(CURRENT_ROADMAP_ITEM) != 1:
            raise ValueError("duplicate Windows-stage roadmap item")
        remaining[remaining.index(CURRENT_ROADMAP_ITEM)] = BROWSER_ROADMAP_ITEM
    elif BROWSER_ROADMAP_ITEM not in remaining or remaining.count(BROWSER_ROADMAP_ITEM) != 1:
        raise ValueError("expected Windows-stage roadmap item is missing or duplicated")
    verification["three_band_drive_browser_wasm"] = STATUS
    if ROADMAP_APPENDIX.strip() not in status:
        roadmap["status"] = status.rstrip() + ROADMAP_APPENDIX

    mbc_remaining = mbc.get("remaining")
    if not isinstance(mbc_remaining, list):
        raise ValueError("TRI-COMP remaining items changed shape")
    if CURRENT_MBC_REMAINING in mbc_remaining:
        if mbc_remaining.count(CURRENT_MBC_REMAINING) != 1:
            raise ValueError("duplicate Windows-stage TRI-DRIVE item")
        mbc_remaining[mbc_remaining.index(CURRENT_MBC_REMAINING)] = BROWSER_MBC_REMAINING
    elif BROWSER_MBC_REMAINING not in mbc_remaining or mbc_remaining.count(BROWSER_MBC_REMAINING) != 1:
        raise ValueError("expected Windows-stage TRI-DRIVE item is missing or duplicated")

    if not existing:
        updated_records.insert(0, copy.deepcopy(RECORD))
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
    action = parser.parse_args().action
    require_published()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if action == "verify":
        if state != updated:
            raise ValueError("browser route checkpoint is not fully recorded")
        print(f"Verified browser/WASM checkpoint; completed={len(state['completed_checkpoints'])}, queue=19.")
    elif updated == state:
        print("Browser/WASM checkpoint is already applied.")
    elif action == "plan":
        print(f"will record {NAME}")
        print(f"completed checkpoints: {len(state['completed_checkpoints'])} -> {len(updated['completed_checkpoints'])}")
        print("both independent cursors and all 19 queued research items are preserved")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded {NAME} for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
