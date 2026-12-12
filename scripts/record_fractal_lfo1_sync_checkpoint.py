#!/usr/bin/env python3
"""Plan/apply the published Fractal shared-LFO1 research checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-12"
NAME = "Fractal FM9-family Chorus and Flanger LFO1 Sync — project shared phase source"
EXPECTED_CURRENT = "XRecer XR1 Phrase Looper High/Low Pass — project-authored mapping"
SOURCE_URLS = [
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
    "https://www.fractalaudio.com/downloads/manuals/FM9/FM9-Owners-Manual.pdf",
    "https://www.fractalaudio.com/fm9-downloads/",
]
SOURCES = [
    {
        "title": "Fractal Audio Blocks Guide, November 2026",
        "url": SOURCE_URLS[0],
        "revision": (
            "November 2026 PDF; Chorus LFO1 SYNC printed p. 25 and Flanger "
            "LFO1 SYNC printed p. 48. Cover names FM9."
        ),
    },
    {
        "title": "FM9 Owner's Manual v3.x",
        "url": SOURCE_URLS[1],
        "revision": (
            "Version 3.x, dated August 17, 2022; printed p. 87 describes the "
            "difference between tempo-synchronized LFO phase and the LFO1 "
            "Controller source."
        ),
    },
    {
        "title": "FM9 Downloads",
        "url": SOURCE_URLS[2],
        "revision": (
            "Checked 2026-12-12. Lists firmware v12.0 for FM9 Original and "
            "Turbo, not Mark II Turbo separately; describes the linked Blocks "
            "Guide as covering Axe-Fx III/FM3. Installed firmware is unknown."
        ),
    },
]
CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": "Fractal FM9 family; exact Mark II Turbo applicability and installed firmware unknown.",
    "feature": (
        "Project-authored shared chain phase/rate route for existing Chorus "
        "ID 16 and Manual Through-Zero Flanger ID 81; both opt in separately, "
        "default Off; no picker row or active-model-count change."
    ),
    "category": "Modulation",
    "picker_index": 16,
    "display_number": 17,
    "documented_controls": (
        "The November 2026 Fractal Audio Blocks Guide describes Chorus Rate "
        "fully counterclockwise as LFO1 SYNC (printed p. 25) and documents "
        "the same source for Flanger Rate (printed p. 48). The August 2022 "
        "FM9 v3.x Owner's Manual, printed p. 87, says ordinary Tempo sync "
        "does not align LFO phase to the Tempo LED, MIDI song position, or "
        "other tempo-synced LFOs; it describes using the LFO1 Controller "
        "source to synchronize multiple LFOs. The current downloads page "
        "lists firmware v12.0 for FM9 Original/Turbo but not Mark II Turbo "
        "separately, while describing the guide as covering Axe-Fx III/FM3. "
        "Exact Mark II Turbo applicability and installed firmware remain unknown."
    ),
    "project_controls": (
        "One project-authored phase/rate source is owned by each "
        "RealtimeEffectChain, default 0.8 Hz, bounded 0.05–8 Hz. The route is "
        "Off by default on existing Chorus ID 16 and Manual Through-Zero "
        "Flanger ID 81. Chorus quarter-note Tempo sync remains independent. "
        "TZF uses the shared source only in Auto and Off; Manual remains static. "
        "Both effects retain their own waveform and stereo phase/offset. The "
        "clock advances once per chain block across bypassed stages and resets "
        "with the chain. Separate chains are independent. It does not follow "
        "Fractal's controller, Tempo LED, MIDI song position, or external "
        "clock; this does not establish vendor algorithm or phase parity."
    ),
    "verification": {
        "native": (
            "make -s test passes all 171/171 CTest cases, 13 fixture-safety "
            "tests, six descriptor tests, and documentation checks. Focused "
            "LFO1 controller/Chorus/TZF tests cover shared sample-aligned phase, "
            "opt-in legacy identity, block partitioning, reset, rate response, "
            "Auto Depth, and zero process allocations."
        ),
        "browser": (
            "make -s web-test-fractal-chorus-tempo passes HeadlessChrome 151 "
            "Play with local prerecorded Guitar-TECHS DI at 48 kHz stereo, "
            "48,000 frames, and 17 captures. Shared-rate 0.8-to-3 Hz RMS "
            "differences: Chorus 0.0331991102; Manual TZF 0.0282105580. "
            "These show route response, not listening quality or Fractal parity. "
            "The built WASM module is 1,377,898 bytes; reported effect state is "
            "34,836 B Chorus and 15,720 B TZF."
        ),
        "windows": (
            "make -s test-windows-host passes 2/2. The live callback confirms "
            "route-off identity across shared-rate settings, route-on rate "
            "response, and zero callback allocations. make -s windows-cross-build "
            "passes the MinGW shared-core/live-host/test build. Physical Windows "
            "endpoint playback remains untested."
        ),
        "performance": (
            "make -s bench-lfo1-sync measured three interleaved Linux Release "
            "runs on Ryzen 9 5950X, 48 kHz stereo/128-frame callbacks, 3,000 "
            "warm-up and 20,000 measured calls/profile. Median-of-run p95 wall "
            "budget share: direct local 0.6135% (run range 0.5884–1.1569%), "
            "chain local 1.0823% (0.8779–1.1730%), chain shared LFO1 0.6060% "
            "(0.5891–0.9657%). All had zero deadline misses and process "
            "allocations; p95 ordering varied under scheduler load, so no stable "
            "marginal CPU claim is made. Shared controller is 16 B; chain object "
            "is 152 B; native Chorus+TZF state is 50,624 B; shared routing adds "
            "no ring, fixed latency, or process allocation. These are host "
            "measurements, not Fractal DSP or target-device performance."
        ),
        "documentation": (
            "make -s test-docs verifies 330 source requirements / 353 tracked "
            "rows. make -s research-verify, jq empty research-state.json, and "
            "git diff --check pass before applying this ledger record."
        ),
    },
    "remaining": [
        "Manual listening and a physical Fractal comparison.",
        "Exact FM9 Mark II Turbo source applicability and installed firmware.",
        "Physical Windows output and sustained Android/Linux/Windows target-device timing.",
    ],
    "official_sources": SOURCES,
    "official_source": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "The shared phase/rate route is a project-authored feature scoped to "
        "one processing chain. It is not Fractal's LFO1 Controller, Tempo, "
        "external clock, preset assignment, algorithm, DSP meter, settings, "
        "latency, or sound parity. The route adds no effect row or active model. "
        "Manual listening/device verification, exact Mark II Turbo applicability, "
        "installed firmware, and target-device timing remain open."
    ),
}


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if isinstance(record, dict) and record.get("name") == NAME and record.get("date") == DATE:
            records[index] = copy.deepcopy(value)
            return
    records.insert(0, copy.deepcopy(value))


def updated_state(state: dict, head: str) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == NAME:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")
    if len(state["completed_checkpoints"]) != 200:
        raise ValueError("completed checkpoint count changed; inspect before applying")
    if len(state["active_goal_checkpoints"]) != 83:
        raise ValueError("active goal checkpoint count changed; inspect before applying")
    if len(state["next_research"]) != 19:
        raise ValueError("independent research queue changed; inspect before applying")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Implementation commit {head} is verified on origin/main at zero "
        "ahead/behind. Native, local-DI browser/WASM, Windows callback, and "
        "MinGW automated checks pass; manual and source qualifications remain."
    )
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    active_record = {
        key: checkpoint[key]
        for key in (
            "name", "date", "device", "feature", "category", "picker_index",
            "display_number", "status",
        )
    }
    insert_or_replace(result["active_goal_checkpoints"], active_record)
    result["updated"] = DATE
    result["previous_checkpoint_commit"] = head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    # Preserve both independent audit cursors and the general research queue.
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    head = git_text("rev-parse", "HEAD")
    if mode == "apply":
        if git_text("branch", "--show-current") != "main":
            raise ValueError("research checkpoint must be applied on primary main")
        if head != git_text("rev-parse", "origin/main"):
            raise ValueError("HEAD must equal freshly fetched origin/main before apply")
        if git_text("status", "--porcelain", "--", "research-state.json"):
            raise ValueError("research-state.json already has local changes")
    result = updated_state(state, head)
    print(f"Checkpoint: {NAME}")
    print(f"Publication base: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print(f"Independent research items preserved: {len(result['next_research'])}")
    if state.get("current_checkpoint", {}).get("name") == NAME:
        print("Already recorded; research-state.json unchanged")
        return 0
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)
    print("Updated current/latest/previous state and both checkpoint histories.")
    print("Preserved both audit cursors and the independent research queue.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
