#!/usr/bin/env python3
"""Record published ThreeBandDrive preset and scene persistence evidence."""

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
DATE = "2026-12-20"
IMPLEMENTATION_COMMIT = "a7daf0485619a1f4749088789073573822a007be"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_BASSV1 = "a148f8d77df108d98e5be14ebc354c0a29e05820"
BASE = "https://github.com/gbenselum/tonegrid-source"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
NAME = "ToneGrid source adoption — ThreeBandDrive preset and scene persistence"

ROADMAP_REMAINING_MATCH = (
    "The project-authored ThreeBandDrive now has flat-default seven-band post-EQ controls"
)
ROADMAP_REMAINING_REPLACEMENT = (
    "ThreeBandDrive's 23 ordinary base controls now persist through native preset "
    "v1, browser scene v17, and browser native-v10 preset/share flows. User-facing "
    "custom-FIR import and prepared replacement, measured FIR phase alignment, "
    "Linux/Android live routes, Bass mode, and Bass Rack macros remain open; no "
    "ToneGrid code/assets or DSP/sound parity is claimed."
)
PROJECT_APPENDIX = (
    " ThreeBandDrive's complete 23-field ordinary base state is now validated in "
    "native preset v1 and browser native-v10 presets, browser scene schema v17, "
    "and portable preset/scene shares. Preset base values require every typed "
    "field; partial scene overrides are merged before range, choice, and 100 Hz "
    "crossover-separation validation. Invalid documents leave active state "
    "unchanged. Persistence uses the existing prepared graph and 256-frame "
    "transition path and adds no DSP callback work, sample buffer, endpoint "
    "conversion, or fixed latency. The native-only bounded custom FIR asset is "
    "not included in these records."
)
STATUS_APPENDIX = (
    f" ThreeBandDrive base preset/scene persistence is published in "
    f"{IMPLEMENTATION_COMMIT}; browser and native controls are saved without "
    "adding callback DSP or endpoint conversions."
)

STATUS = (
    f"Implementation {IMPLEMENTATION_COMMIT} persists the 23 ordinary "
    "ThreeBandDrive controls through native preset v1, browser scene schema v17, "
    "and browser native-v10 preset/share flows. Exact type/range/choice checks, "
    "100 Hz crossover separation, merged partial-scene validation, and "
    "transactional rejection pass. Browser scene/share, preset/share, diagnostic, "
    "effect, and cached continuity tests pass with local Guitar-TECHS DI. The "
    "existing AudioWorklet is retained through preset/effect switching; active "
    "browser effect state is 8,368 B. Browser callback CPU is unmeasured because "
    "only four timing callbacks were usable; persistence adds 0% DSP callback "
    "work. The prior native benchmark recorded 0.2659% p95 for default Soft/Soft, "
    "2.4267% for 4x Fuzz/Fizz, 4.0955% for 512-tap Mid+High FIR, and 7.0794% for "
    "4x+FIR+seven-band EQ, each at 8,544 B state with zero allocations and no "
    "misses in 20,000 callbacks. Linux/Android live routes, user-facing custom "
    "FIR import/replacement, phase alignment, and physical listening remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "source_revision": {
        "pinned_main": TONEGRID_MAIN,
        "unmerged_feature_bassv1": TONEGRID_BASSV1,
        "source_path": "Source/Effects/TriDrive/TriDriveProcessor.h",
        "qualification": (
        "TRI-DRIVE is only in unmerged feature/bassv1 and not shipped on main. "
        "The 23-field persistence contract is "
        "project-authored."
        ),
    },
    "feature": (
        "Persist project-authored ThreeBandDrive base controls through native "
        "preset and browser scene/share flows with strict merged-state validation."
    ),
    "category": "Drive & fuzz / saved preset and scene state",
    "schema": {
        "native_preset": 1,
        "browser_native_preset": 10,
        "browser_scene": 17,
        "portable_share_envelope": 1,
        "effect_version": 1,
        "ordinary_parameter_count": 23,
        "minimum_crossover_separation_hz": 100,
        "custom_fir_asset_included": False,
    },
    "behavior": (
        "All 23 base fields are required for a saved preset stage; scene "
        "overrides may be partial and are merged against the base before the "
        "combined crossovers are validated. Invalid values or unsupported "
        "versions reject transactionally before active audio/UI mutation. The "
        "browser scene library migrates prior schemas without fabricating a "
        "ThreeBandDrive stage."
    ),
    "audio_boundary": (
        "Persistence is control-side only and adds 0% callback DSP, no sample "
        "buffer, fixed latency, or endpoint conversion. Live effects remain in "
        "the shared Float32 chain: decode once at input and encode once at final "
        "output, with no per-effect ADC/DAC or PCM conversion."
    ),
    "memory_and_latency": (
        "HeadlessChrome reports 8,368 B active ThreeBandDrive effect state and "
        "stable chain/WASM memory through the cached preset/effect continuity "
        "test. The existing optional 4x path has 12 frames (0.25 ms at 48 kHz); "
        "persistence adds no fixed latency."
    ),
    "verification": {
        "automated": (
            "make -s web-test-scene-share, web-test-preset-share, "
            "web-test-diagnostics, web-test-three-band-drive, and "
            "web-test-effect-switch-continuity-cached pass with local "
            "prerecorded Guitar-TECHS DI. The cached continuity test completes "
            "in 1:06 with no AudioWorklet restart and stable chain/WASM memory. "
            "Scene/preset validation rejects invalid types, ranges, choices, "
            "unknown fields, and crossover pairs less than 100 Hz apart."
        ),
        "browser_performance": (
            "The browser callback timer produced only four usable samples, below "
            "the 64-sample minimum; browser effect CPU is unmeasured. The "
            "persistence path itself adds 0% callback DSP by design."
        ),
        "native_effect_performance": (
            "A separate Ryzen 9 5950X Release run at 48 kHz stereo/128 frames "
            "reported p95 callback use 0.2659% default Soft/Soft, 2.4267% 4x "
            "Fuzz/Fizz, 4.0955% 512-tap Mid+High FIR, and 7.0794% 4x+FIR+EQ. "
            "Each used 8,544 B state, zero callback allocations, and zero of "
            "20,000 missed deadlines. These are isolated native processor "
            "figures, not browser or target-device measurements."
        ),
    },
    "remaining": [
        "Add user-facing bounded custom-FIR file import, prepared replacement, and measured Low/dry phase alignment; keep its asset separate from the 23 ordinary controls.",
        "Complete Linux live-host and Android app/device integration for persisted state and no-gap transitions.",
        "Continue full browser graph editing and broader stage/parameter parity; no complete ToneGrid application parity is claimed.",
        "Physical device playback and human listening remain manual.",
    ],
    "source_urls": [
        f"{BASE}/tree/{TONEGRID_MAIN}",
        f"{BASE}/blob/{TONEGRID_MAIN}/LICENSING.md",
        f"{BASE}/blob/{TONEGRID_BASSV1}/Source/Effects/TriDrive/TriDriveProcessor.h",
    ],
    "qualification": (
        "ToneGrid original application code is AGPL-3.0-only; third-party code "
        "and content have separate terms. No ToneGrid source code, captures, "
        "presets, IRs, or artwork were copied. This is independently authored "
        "persistence and makes no ToneGrid algorithm, control, or sound-parity claim."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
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
        if git("rev-parse", ref) != git("rev-parse", "HEAD"):
            raise ValueError("synchronize main with freshly fetched origin/main")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def updated_roadmap(state: dict[str, object]) -> dict[str, object]:
    checkpoints = state.get("completed_checkpoints")
    if not isinstance(checkpoints, list) or any(
        not isinstance(record, dict) for record in checkpoints
    ):
        raise ValueError("completed_checkpoints must be a list of objects")
    matches = [record for record in checkpoints if record.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid source-adoption roadmap")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("current_checkpoint", "latest_audit", "continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    checkpoints = source.get("completed_checkpoints")
    if not isinstance(checkpoints, list) or any(
        not isinstance(record, dict) for record in checkpoints
    ):
        raise ValueError("completed_checkpoints must be a list of objects")
    existing = [record for record in checkpoints if record.get("name") == NAME]
    if len(existing) > 1 or (existing and existing[0] != RECORD):
        raise ValueError("the persistence checkpoint is duplicated or differs")

    result = copy.deepcopy(source)
    roadmap = updated_roadmap(result)
    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(item, str) for item in remaining):
        raise ValueError("roadmap remaining items must remain a string list")
    old_items = [item for item in remaining if ROADMAP_REMAINING_MATCH in item]
    if len(old_items) == 1:
        remaining[remaining.index(old_items[0])] = ROADMAP_REMAINING_REPLACEMENT
    elif not (len(old_items) == 0 and ROADMAP_REMAINING_REPLACEMENT in remaining):
        raise ValueError("expected ThreeBandDrive roadmap item is missing or duplicated")

    project_controls = roadmap.get("project_controls")
    if not isinstance(project_controls, str):
        raise ValueError("roadmap project_controls must remain a string")
    if PROJECT_APPENDIX.strip() not in project_controls:
        roadmap["project_controls"] = project_controls.rstrip() + PROJECT_APPENDIX

    verification = roadmap.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("roadmap verification must remain an object")
    previous = verification.get("three_band_drive_preset_scene_persistence")
    if previous is not None and previous != STATUS:
        raise ValueError("existing ThreeBandDrive persistence status conflicts")
    verification["three_band_drive_preset_scene_persistence"] = STATUS

    status = roadmap.get("status")
    if not isinstance(status, str):
        raise ValueError("roadmap status must remain a string")
    if STATUS_APPENDIX.strip() not in status:
        roadmap["status"] = status.rstrip() + STATUS_APPENDIX

    if not existing:
        result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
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
            raise ValueError("ThreeBandDrive preset/scene persistence is not fully recorded")
        print(f"Verified ThreeBandDrive persistence record; completed={len(state['completed_checkpoints'])}, queue=19.")
    elif updated == state:
        print("ThreeBandDrive persistence checkpoint is already applied.")
    elif action == "plan":
        print(f"will record {NAME}")
        print(f"completed checkpoints: {len(state['completed_checkpoints'])} -> {len(updated['completed_checkpoints'])}")
        print("the existing ToneGrid roadmap entry and all independent cursors/19 queued items are preserved")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded {NAME} for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
