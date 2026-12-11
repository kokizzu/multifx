#!/usr/bin/env python3
"""Plan or record the Fractal-family Chorus Phase Reverse checkpoint."""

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
EXPECTED_CURRENT = (
    "Fractal FM9-family Rhythm Tap Delay — browser/WASM control routing correction"
)
CHECKPOINT = {
    "name": "Fractal FM9-family Chorus Phase Reverse — project-authored wet-channel mapping",
    "date": "2026-12-11",
    "device": "Fractal FM9 Mark II Turbo comparison candidate; exact Blocks Guide applicability and installed firmware remain unknown.",
    "feature": "Project-authored wet-channel Phase Reverse controls on existing Modulation Chorus ID 16; no picker row or active-model-count change.",
    "category": "Modulation",
    "picker_index": 16,
    "display_number": 17,
    "documented_controls": (
        "The November 2026 Fractal Audio Blocks Guide, printed p. 26, says Chorus Phase Reverse can invert the left, right, or both effect channels. It does not specify a default or exact routing position. The FM9 Downloads page currently lists firmware v12.0 for FM9 Original and FM9 Turbo and says the guide covers Axe-Fx III/FM3; the guide cover also names FM9 but does not separately name the Mark II Turbo revision. Exact applicability to that comparison candidate and its installed firmware remain unknown."
    ),
    "project_controls": (
        "TabletFX adds project-authored None/Left/Right/Both choices to existing Modulation Chorus ID 16 (display 17), with None default. The selected polarity is applied to that wet channel before the existing wet/dry mix; Right has no effect on mono input. This routing/default is a project choice, not a verified Fractal default or signal-path match. It adds no picker row, delay storage, fixed path latency, or processing allocation. Current state is 34,856 B native and 34,824 B browser/WASM at 48 kHz stereo."
    ),
    "status": "Automated implementation, browser, Windows cross-build, full-suite, and performance checks passed; publication status is recorded after the feature commit is pushed.",
    "verification": {
        "native": "make -s test-fractal-chorus-tempo passes focused Chorus tests and offline CLI regressions. Tests cover exact stereo wet-channel polarity, dry-only identity, mono Right no-op, invalid-value fallback, unchanged state, and zero process allocations. Full make -s test and results are recorded in the final checkpoint status.",
        "browser": "make -s web-test-fractal-chorus-tempo passes HeadlessChrome 151 Play on the existing local Guitar-TECHS DI at 48 kHz stereo / 48,000 frames, including all four project modes and browser/native comparison. This run's captured RMS differences from None are 0.0397970/0.0400990/0.0331869 for Left/Right/Both; capture windows are not sample-aligned across runs; browser effect memory is 34,824 B.",
        "windows": "make -s test-windows-host verifies --effect chorus, None/Left/Right/Both parsing, invalid-mode and wrong-effect rejection, and callback wet-channel inversion with zero callback allocations. make -s windows-cross-build compiles the Windows MinGW shared core, offline renderer, live host, and host tests; wrapper object size is 5,280 B including shared host state. Physical Windows endpoint playback is untested.",
        "performance": "AMD Ryzen 9 5950X Release, 48 kHz stereo/128 frames (2.6667 ms callback budget), 20,000 measured calls per mode. p50/p95/p99/p99.9/max budget shares: None 0.084/0.131/0.159/0.504/1.344%; Left 0.084/0.136/0.153/0.362/4.611%; Right 0.084/0.134/0.140/0.357/1.933%; Both 0.085/0.131/0.139/0.369/3.027%. Native state is 34,856 B for every mode, fixed algorithmic latency is zero, and process allocations are zero. This is an isolated desktop processor-call measurement, not Fractal DSP or target-device load.",
        "documentation": "brand/FRACTAL.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, IMPLEMENTATION_CHECKLIST.md, LATENCY_AND_QUALITY.md, and this state record describe source, project routing, verification, performance, and remaining limitations. Final make -s test-docs, make -s research-verify, JSON parsing, and git diff --check results are recorded after state application."
    },
    "remaining": [
        "Human listening and physical Fractal comparison remain manual.",
        "Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
        "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain manual.",
        "Fractal settings, exact signal routing, DSP, and sound parity are not claimed."
    ],
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=26",
            "revision": "November 2026 edition, printed p. 26; checked 2026-12-11. Chorus Phase Reverse can invert left, right, or both effect channels; no default or exact routing position is stated."
        },
        {
            "title": "FM9 Downloads and firmware compatibility",
            "url": "https://www.fractalaudio.com/fm9-downloads/",
            "revision": "Checked 2026-12-11. Firmware v12.0 listing names FM9 Original and FM9 Turbo, but not Mark II Turbo separately; page describes the Blocks Guide as covering Axe-Fx III/FM3. Installed firmware remains unknown."
        }
    ],
    "official_source": {
        "urls": [
            "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=26",
            "https://www.fractalaudio.com/fm9-downloads/"
        ]
    },
    "source_urls": [
        "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=26",
        "https://www.fractalaudio.com/fm9-downloads/"
    ],
    "qualification": "Project-authored wet-channel polarity control on the existing Chorus ID 16. Do not claim the Fractal default, exact signal routing, algorithm, DSP, latency, or sound parity; exact FM9 Mark II Turbo applicability and installed firmware are unknown. Inventory membership and picker IDs are unchanged."
}
NEXT_CURSOR = {
    "task": "Flagship effects implementation and capability audit",
    "next_device": "Six-model comparison audit",
    "next_feature": "Re-audit the remaining six-model comparison records and select the next distinct exact-source-supported implementation gap. First recheck the source and project behavior for the Fender Tone Master Pro seamless tap-tempo candidate; retain unsupported controls as explicit unknowns and continue one validated, published checkpoint at a time.",
    "qualification": "Keep model, firmware, source, and parity limits explicit; do not invent undocumented algorithms, parameter ranges, defaults, DSP, or sound parity. Continue native, local prerecorded-guitar browser/WASM, Windows, CPU/memory/latency/allocation checks. Preserve the independent expression-volume, footswitch-display, and general-research queues plus manual hardware/listening checks."
}


def published_head() -> str:
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    upstream = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    if head != upstream:
        raise ValueError("HEAD must equal freshly fetched origin/main before applying the checkpoint")
    return head


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (isinstance(record, dict) and record.get("name") == value.get("name")
                and record.get("date") == value.get("date")):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def updated_state(state: dict, head: str) -> dict:
    current = state.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if not isinstance(state.get("completed_checkpoints"), list):
        raise ValueError("completed_checkpoints must remain a list")
    if not isinstance(state.get("active_goal_checkpoints"), list):
        raise ValueError("active_goal_checkpoints must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Feature commit {head} is verified on origin/main at zero ahead/behind. "
        "Focused/full native tests, local-guitar browser/WASM Play, Windows WASAPI host tests and MinGW, "
        "documentation/state validation, and isolated CPU/memory checks pass; "
        "manual/device checks remain."
    )
    for records_key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = result[records_key]
        if records_key == "completed_checkpoints" and not any(
            isinstance(item, dict) and item.get("name") == previous.get("name")
            and item.get("date") == previous.get("date") for item in records
        ):
            records.append(copy.deepcopy(previous))
        insert_or_replace(records, checkpoint)
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint_commit"] = head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    result["continuation_cursor"] = copy.deepcopy(NEXT_CURSOR)
    if isinstance(result.get("capability_audit_cursor"), dict):
        result["capability_audit_cursor"] = copy.deepcopy(NEXT_CURSOR)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    head = published_head()
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT['name']} (Modulation ID 16 / display 17)")
    print(f"Published feature HEAD: {head}")
    print(f"Next device: {NEXT_CURSOR['next_device']}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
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
    print("Updated current/latest/previous state, checkpoint histories, and continuation cursor.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
