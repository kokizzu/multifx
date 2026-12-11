#!/usr/bin/env python3
"""Plan/apply the published Standard Delay repeat-filter research checkpoint."""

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
EXPECTED_CURRENT = "Fractal FM9-family Through-Zero Flanger — Square LFO waveform"
CHECKPOINT = {
    "name": "Melofty AXOM MAX Delay High/Low Cut release-note follow-up — generic Standard Delay ID 21",
    "date": "2026-12-11",
    "device": "Melofty AXOM MAX; installed device firmware unknown.",
    "feature": "Project-authored repeat-path Low/High Cut controls on existing Standard Delay ID 21, with no new picker row or active-model-count change.",
    "category": "Delay",
    "picker_index": 21,
    "display_number": 22,
    "documented_controls": (
        "The official MELOFTY App Store history lists app V1.9.2 on 2026-10-26 and says Delay gained High/Low Cut and divisions from 1/64 to 1/1. It does not name the affected delay model, filter topology/placement, numeric bounds/defaults, firmware requirements, or DSP. The official downloads page lists firmware/controller/app V1.9.2 dated 2026-10-27; installed device firmware remains unknown."
    ),
    "project_controls": (
        "Standard Delay ID 21 now offers a disabled-by-default project-authored repeat-path high-pass/low-pass option. Project reference cutoffs are 120 Hz / 6 kHz; project bounds are 20–1,000 Hz and 2–20 kHz at 48 kHz, with core limits tightened for lower sample rates. First-order filters affect repeats written back to the delay ring and leave the initial dry path unchanged. The controls reuse existing Delay state and add no picker item. This is related generic coverage, not an AXOM-specific model/control/DSP/sound match."
    ),
    "status": "Feature implementation commit is verified on origin/main at zero ahead/behind; native, local-guitar browser/WASM, Windows host/cross-build, documentation, and CPU/memory checks pass. Manual and target-device checks remain.",
    "verification": {
        "native": (
            "make -s test passes 168/168 CTests, 13 fixture-safety checks, 6 effect-descriptor checks, and the Chrome startup regression. make -s test-windows-host passes repeat-filter defaults, valid settings, low/high boundary rejection, wrong-effect rejection, preservation of the first 300 ms dry path, changed repeats, finite output, and zero callback allocations."
        ),
        "browser": (
            "make -s web-test-delay-tap-tempo passes HeadlessChrome 151 Play on the existing local prerecorded Guitar-TECHS stereo DI at 48 kHz / 48,000 frames. Repeat-cut defaults are Off at 120 Hz / 6 kHz; project setting 700 Hz / 2.5 kHz preserves the dry-path comparison exactly (RMS 0) and changes repeats (difference RMS 0.0605010446). Browser effect memory is 768,648 B Off and On."
        ),
        "windows": (
            "make -s test-windows-host and make -s windows-cross-build pass. The Windows WASAPI live-host command line accepts --delay-repeat-filters on|off, --delay-low-cut-hz 20..1000, and --delay-high-cut-hz 2000..20000 for --effect delay. Physical Windows endpoint playback remains untested."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo / 128 frames (2.6667 ms callback budget), 3,000 warm-up and 20,000 measured calls. One run normal Off p50/p95/p99/p99.9/max = 0.116/0.237/0.265/0.500/0.929%; On = 0.139/0.230/0.331/0.711/7.343%. Tempo-retarget-every-callback stress Off = 0.165/0.323/0.329/0.737/23.328%; On = 0.209/0.356/0.396/0.723/20.959%. All profiles report finite output, zero deadline misses, and zero processing allocations. The maxima are scheduler-sensitive; repeated paired p95 deltas vary in sign, so no precise marginal CPU percent is claimed. Native state is 768,832 B and browser effect memory is 768,648 B in either mode; there is no added ring or fixed latency. These are isolated desktop processor-call figures, not full-chain or device timing."
        ),
        "documentation": (
            "brand/MELOFTY.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, IMPLEMENTATION_CHECKLIST.md, LATENCY_AND_QUALITY.md, and research-state.json record the source, project behavior, tests, measurements, and open qualifications."
        ),
    },
    "remaining": [
        "The exact AXOM delay model, filter placement/topology, bounds/defaults, DSP, and installed firmware are undocumented in the checked sources.",
        "Human listening and physical AXOM/device comparison remain manual.",
        "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain manual.",
        "No AXOM algorithm, parameter, routing, DSP, or sound parity is claimed.",
    ],
    "official_sources": [
        {
            "title": "MELOFTY App Store version history",
            "url": "https://apps.apple.com/de/app/melofty/id6762972347?platform=ipad",
            "revision": "App V1.9.2 notes dated 2026-10-26; checked 2026-12-11. Delay High/Low Cut and 1/64–1/1 are mentioned without naming the model or controls.",
        },
        {
            "title": "Melofty official downloads",
            "url": "https://www.meloftyaudio.com/support/downloads",
            "revision": "Checked 2026-12-11. AXOM MAX firmware/controller/app V1.9.2 entries dated 2026-10-27; installed firmware is unknown.",
        },
        {
            "title": "AXOM MAX User Manual V1.7.4",
            "url": "https://cdn.rockboard.de/nos/data/erp/Artikell_PDF/Manual_PDF/Melofty/EN/MEL_AXOM_MAX_Manual_EN.pdf",
            "revision": "Exact-model manual dated 2026-08-31; it does not provide a model-specific Delay filter control table.",
        },
    ],
    "official_source": {
        "urls": [
            "https://apps.apple.com/de/app/melofty/id6762972347?platform=ipad",
            "https://www.meloftyaudio.com/support/downloads",
            "https://cdn.rockboard.de/nos/data/erp/Artikell_PDF/Manual_PDF/Melofty/EN/MEL_AXOM_MAX_Manual_EN.pdf",
        ]
    },
    "source_urls": [
        "https://apps.apple.com/de/app/melofty/id6762972347?platform=ipad",
        "https://www.meloftyaudio.com/support/downloads",
        "https://cdn.rockboard.de/nos/data/erp/Artikell_PDF/Manual_PDF/Melofty/EN/MEL_AXOM_MAX_Manual_EN.pdf",
    ],
    "qualification": (
        "This project-authored control uses existing Standard Delay ID 21 and existing repeat-filter state; it does not identify or recreate an AXOM effect. Keep exact model, algorithm, routing, firmware, numeric settings, DSP, and sound parity unknown. Physical listening and target-device verification remain open."
    ),
}


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (
            isinstance(record, dict)
            and record.get("name") == value.get("name")
            and record.get("date") == value.get("date")
        ):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def published_head() -> str:
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()
    upstream = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()
    if head != upstream:
        raise ValueError("HEAD must equal fetched origin/main before applying the published checkpoint")
    return head


def updated_state(state: dict, feature_head: str) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == CHECKPOINT["name"]:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(
            isinstance(item, dict)
            and item.get("name") == previous.get("name")
            and item.get("date") == previous.get("date")
            for item in result[key]
        ):
            result[key].append(copy.deepcopy(previous))

    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = checkpoint["status"].replace(
        "Feature implementation commit", f"Feature implementation commit {feature_head}"
    )
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        insert_or_replace(result[key], checkpoint)
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint_commit"] = feature_head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in (
            "name",
            "date",
            "category",
            "picker_index",
            "display_number",
            "status",
        )
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    feature_head = (
        published_head()
        if mode == "apply"
        else subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True, capture_output=True, text=True
        ).stdout.strip()
    )
    already_current = (
        state.get("current_checkpoint", {}).get("name") == CHECKPOINT["name"]
    )
    result = updated_state(state, feature_head)
    print(f"Checkpoint: {CHECKPOINT['name']}")
    print(f"Feature commit: {feature_head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active-goal checkpoints: {len(result['active_goal_checkpoints'])}")
    if already_current:
        print("Already current; research-state.json unchanged")
        return 0
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)
    print("Updated checkpoint history and latest/current state; research queues and cursors preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
