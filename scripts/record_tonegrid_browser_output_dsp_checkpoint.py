#!/usr/bin/env python3
"""Record the published ToneGrid-style browser output-DSP route."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap

from record_tonegrid_source_crosswalk_checkpoint import (
    SOURCE_REVISION,
    SOURCE_TREE,
    find_array_bounds,
    validate_guard_state,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-17"
NAME = "ToneGrid browser/WASM post-chain output modulation and delay route"
IMPLEMENTATION_COMMIT = "1d053c279a606fdd947d05c93dff366aeffcbb42"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
SOURCE_URLS = [
    f"{SOURCE_BASE}/Source/OutputDspParameters.h",
    f"{SOURCE_BASE}/Source/OutputDspState.h",
    f"{SOURCE_BASE}/Source/OutputDspNodes.h",
    f"{SOURCE_BASE}/Source/Effects/Modulation/ModProcessor.h",
    f"{SOURCE_BASE}/Source/Effects/Delay/DigitalDelay.h",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "HeadlessChrome 151, 48 kHz stereo AudioWorklet, and the local "
        "prerecorded Guitar-TECHS DI fixture. This is automated browser "
        "playback, not physical audio-device or listening verification."
    ),
    "feature": (
        "Expose and persist the separate post-chain modulation and digital "
        "delay routes in browser/WASM. These routes remain outside the 13 "
        "serial pedal slots and picker, are default-off, and use the existing "
        "Float32 worklet without restarting it for scene or supported preset "
        "changes."
    ),
    "category": "source-inspired browser/WASM output DSP and preset integration",
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "project_controls": {
        "browser_scene_schema": 8,
        "native_preset_import_version": 3,
        "transition_frames": 256,
        "modulation_order": ["Chorus", "Tremolo", "Phaser", "Flanger"],
        "modulation_rate_hz": [0.05, 10.0],
        "delay_time_ms": [1, 2000],
        "delay_feedback_percent": [0, 95],
        "delay_mix_percent": [0, 100],
        "initial_output_routes_enabled": False,
        "qualification": (
            "Browser scene v8 stores the separate output route. The strict "
            "native-v3 importer applies the supported output-DSP subset; it "
            "does not establish full native-preset, graph-editing, or "
            "cross-platform parity."
        ),
    },
    "verification": {
        "automated_playback": (
            "make -s web-test-effect-switch-continuity passed after a full "
            "WASM build in HeadlessChrome 151 with the local prerecorded "
            "48 kHz stereo Guitar-TECHS DI. Scene modulation/delay enable at "
            "frame 4608 had a maximum adjacent-sample step of 0.00452388 "
            "against a 0.02452388 limit and surrounding RMS 0.01109. Scene "
            "bypass at frame 4096 had a 0.00433034 step against a 0.02342742 "
            "limit and surrounding RMS 0.04322. A native-v3 Tremolo plus "
            "65 ms Delay preset applied at frame 4608 had a 0.00282713 step "
            "against a 0.02282713 limit and surrounding RMS 0.026158. Each "
            "route remained audible through the 256-frame transition; there "
            "were no silent blocks, worklet restarts, or memory growth during "
            "the tested changes."
        ),
        "memory": (
            "At the tested prepared state, output-DSP state was 808888 B, the "
            "effect chain was 103668788 B, and WASM memory was 120848384 B. "
            "These are measured browser allocation/state totals for this "
            "configuration, not target-device memory guarantees."
        ),
        "cpu": (
            "No browser CPU percentage was measured for this route. The "
            "separate native processor benchmark reported modulation at "
            "0.06413-0.09229% and Delay at 0.13275% p95 of a 2.667 ms "
            "48 kHz/128-frame callback on a Ryzen 9 5950X; those processor-only "
            "figures are not browser, whole-chain, or target-device costs."
        ),
        "audio_boundary": (
            "Browser processing stays Float32 inside the existing AudioWorklet. "
            "On the native WASAPI route, endpoint PCM is decoded once at input, "
            "kept Float32 through the effect graph, and encoded once at final "
            "output. No per-effect ADC/DAC or PCM conversion is introduced."
        ),
        "documentation": (
            "README.md and IMPLEMENTATION_CHECKLIST.md describe browser scene "
            "schema v8, native-v3 import, no-gap local-guitar playback, and "
            "remaining physical-device checks."
        ),
    },
    "remaining": [
        "Manual listening and sustained playback on physical Android, Windows, and Linux devices remain open; verify endpoint rate changes and clock drift on real hardware.",
        "Measure browser route CPU on representative hardware. Native processor-only CPU figures do not estimate the browser worklet or whole application.",
        "Full browser graph editing, general effect-parameter persistence, and cross-platform preset/scene parity remain separate roadmap items.",
    ],
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "This is a source-referenced, independently implemented browser route. "
        "It does not claim ToneGrid DSP, sound parity, or physical-device "
        "performance. ToneGrid code, presets, captures, IRs, and other content "
        "assets were not copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Browser/WASM output-DSP controls, scene schema v8, and supported "
        f"native-v3 import/apply are published in {IMPLEMENTATION_COMMIT} and "
        "verified on upstream main. Automated local-guitar transitions pass "
        "without silent blocks, worklet restart, or memory growth; physical "
        "device listening and browser CPU profiling remain open."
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
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def validate_research_state(state: dict[str, object]) -> None:
    validate_guard_state(state)
    matches = [
        item for item in records(state)
        if item.get("name") == "ToneGrid full-source feature adoption roadmap"
    ]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid source-adoption roadmap")
    inventory = matches[0].get("source_inventory")
    if not isinstance(inventory, dict):
        raise ValueError("ToneGrid source inventory is missing")
    if inventory.get("revision") != SOURCE_REVISION or inventory.get("tree") != SOURCE_TREE:
        raise ValueError("pinned ToneGrid source revision/tree changed; inspect before applying")


def matching_record(state: dict[str, object]) -> bool:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid browser output-DSP records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing ToneGrid browser output-DSP record differs; inspect it")
    return True


def build_updated_text(original: str) -> str:
    state = json.loads(original)
    validate_research_state(state)
    if matching_record(state):
        return original
    opening, closing = find_array_bounds(original, "completed_checkpoints")
    insertion = "\n" + textwrap.indent(
        json.dumps(RECORD, ensure_ascii=False, indent=2), "    "
    )
    if original[opening + 1:closing].strip():
        insertion += ","
    updated = original[:opening + 1] + insertion + original[opening + 1:]
    updated, count = re.subn(
        r'(?m)^(  "updated"\s*:\s*)"[^"]*"',
        rf'\g<1>"{DATE}"',
        updated,
        count=1,
    )
    if count != 1:
        raise ValueError("top-level updated field was not found exactly once")
    parsed = json.loads(updated)
    validate_research_state(parsed)
    if not matching_record(parsed):
        raise ValueError("new ToneGrid browser output-DSP record failed validation")
    return updated


def write_atomic(path: Path, content: str) -> None:
    temporary_path: Path | None = None
    try:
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
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()

    require_published_implementation()
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    validate_research_state(state)
    if args.action == "verify":
        if not matching_record(state):
            raise ValueError("ToneGrid browser output-DSP checkpoint is not recorded")
        print(
            "Verified ToneGrid browser output-DSP checkpoint; "
            f"completed={len(records(state))}, queue={len(state['next_research'])}, "
            "independent cursors preserved."
        )
        return 0

    updated = build_updated_text(original)
    if updated == original:
        print("ToneGrid browser output-DSP checkpoint is already recorded; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will append one browser output-DSP checkpoint "
            f"({len(records(state))} -> {len(records(json.loads(updated)))} completed)"
        )
        print("prior records, current/latest checkpoint, both cursors, and all queued items are preserved")
    else:
        write_atomic(STATE_PATH, updated)
        print(f"Recorded published ToneGrid browser output-DSP commit {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
