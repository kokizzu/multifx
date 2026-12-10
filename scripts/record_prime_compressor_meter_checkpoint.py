#!/usr/bin/env python3
"""Record the validated HeadRush Prime compressor-meter checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
import stat
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
EXPECTED_CURRENT = (
    "Fractal FM9-family Plex Delay Bypass Mode — project-authored "
    "browser/WASM and Windows controls"
)
CHECKPOINT = {
    "name": "HeadRush Prime Compressor-category gain-reduction readouts — project-authored UI and live meters",
    "date": "2026-12-11",
    "device": "HeadRush Prime; current Downloads page lists v5.2 guide/firmware; installed hardware firmware unknown.",
    "feature": "Project-authored GR / Max GR readouts for the five existing Dynamics compressor rows; no new effect or inventory-count change.",
    "category": "Dynamics",
    "picker_index": 5,
    "display_number": 6,
    "picker_indices": [5, 6, 23, 24, 45],
    "display_numbers": [6, 7, 24, 25, 46],
    "documented_controls": "Prime firmware v5.1.0 (August 2026) adds a Gain Reduction Meter to all Compressor-category effects. The cumulative v5.2.0 notes (October 2026) retain the v5.1 entry, and the current Downloads page lists the v5.2 guide and firmware. These sources do not name compressor algorithms or specify meter scale, refresh/hold behavior, smoothing, makeup reference, CPU, or memory. Installed device firmware is unknown.",
    "project_controls": "Existing Dynamics IDs 5 (Pedal Compressor), 6 (Compressor), 23 (Optical Compressor), 24 (FET Compressor), and 45 (three-band Compressor) display current applied attenuation excluding makeup. ID 45 shows the maximum among unmuted bands, excluding band/output level. Disabled effects report 0 dB. Reads use existing compressor state; browser sampling is every 16 audio callbacks. This is project-authored UI coverage, not Prime algorithm or meter parity.",
    "status": "Feature commit {head} is verified on origin/main at zero ahead/behind. Focused and full native tests, local prerecorded-guitar browser/WASM Play, Windows host tests/cross-build, docs/research checks, and CPU/memory/latency checks pass; human/device checks remain.",
    "verification": {
        "native": "make -s test-compressor-gain-reduction passes applied-reduction, makeup and band-level exclusion, read-only output identity, reset, and unchanged compressor state tests. make -s test passes 168/168 CTests, 13 fixture-safety checks, 6 descriptor checks, 1 Chrome startup-race test, and documentation verification.",
        "browser": "make -s web-test-compressor-gain-reduction passes HeadlessChrome Play on the existing local Guitar-TECHS DI at 48 kHz stereo / 48,000 frames. All five rows report reduction when enabled, disabled rows report 0 dB, outputs remain finite, and the picker labels match readings. The sub-millisecond timing probe reads 0%, below its resolution; the observed full callback peak is 37.5% of the 2.666667 ms deadline. Browser telemetry is 12,288 B; added compressor state and fixed audio latency are 0 B/0 frames.",
        "windows": "make -s test-windows-host passes all five stable IDs, live atomic meter snapshots, finite output, and zero callback allocations. make -s windows-cross-build compiles 324/324 MinGW targets including the live host. Physical Windows playback was not tested.",
        "performance": "AMD Ryzen 9 5950X Release, 48 kHz stereo / 128 frames (2.666667 ms), 3,000 warm-up + 100,000 measured callbacks/profile across five paired runs: the five-compressor path plus five reads used 0.964488% median budget; without reads 0.981955%; paired difference −0.006879 percentage points, within timing variation. Existing compressor state totals 2,176 B; the accessors add 0 B per compressor. No new audio buffer, process allocation, or fixed latency.",
        "documentation": "Prime canonical record, flagship comparison, effects matrix, latency report, implementation checklist, and research state synchronized. make -s test-docs, make -s research-verify, jq empty research-state.json, and git diff --check pass."
    },
    "remaining": [
        "Human listening and physical comparison against HeadRush Prime; hardware firmware installed on the compared unit is unknown.",
        "Prime sources do not identify the compressor algorithms or specify meter scale, smoothing/hold, refresh rate, makeup reference, CPU, or memory; no meter/DSP/sound parity is claimed.",
        "Physical Windows playback and sustained Android/Linux/Windows target-device timing remain manual."
    ],
    "official_sources": [
        {
            "title": "HeadRush Prime firmware update instructions v5.1.0",
            "url": "https://cdn.inmusicbrands.com/Software/SGEE/51/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.1.0.pdf",
            "revision": "v5.1.0, released August 2026; adds a Gain Reduction Meter to all Compressor-category effects; checked 2026-12-11."
        },
        {
            "title": "HeadRush Prime firmware update instructions v5.2.0",
            "url": "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf",
            "revision": "v5.2.0, released October 2026; cumulative notes retain the v5.1.0 meter addition; checked 2026-12-11."
        },
        {
            "title": "HeadRush Downloads",
            "url": "https://www.headrushfx.com/downloads",
            "revision": "Checked 2026-12-11; Prime section lists v5.2 updater, firmware instructions, and User Guide."
        }
    ],
    "official_source": {
        "urls": [
            "https://cdn.inmusicbrands.com/Software/SGEE/51/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.1.0.pdf",
            "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf",
            "https://www.headrushfx.com/downloads"
        ]
    },
    "source_urls": [
        "https://cdn.inmusicbrands.com/Software/SGEE/51/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.1.0.pdf",
        "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf",
        "https://www.headrushfx.com/downloads"
    ],
    "qualification": "Project-authored behavior on existing Dynamics effect IDs 5, 6, 23, 24, and 45. Prime firmware notes establish only a category-wide Gain Reduction Meter addition. Do not infer algorithm names, scale, timing, controls, DSP, or sound parity. Installed device firmware remains unknown; inventory membership is unchanged."
}
NEXT_CURSOR = {
    "task": "Flagship effects implementation and capability audit",
    "next_device": "Six-model comparison audit",
    "next_feature": "Re-audit the remaining six-model comparison records and select the next distinct exact-source-supported implementation gap. Preserve unsupported/source-limited items as explicit unknowns and continue one completed, tested, and published checkpoint at a time.",
    "qualification": "Keep model, firmware, source, and parity limits explicit; do not invent undocumented algorithms, parameter ranges, defaults, DSP, or sound parity. Continue native, local prerecorded-guitar browser/WASM, Windows, CPU/memory/latency/allocation checks. Preserve the independent expression-volume, footswitch-display, and general-research queues plus manual hardware/listening checks."
}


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
    if not any(
        isinstance(item, dict) and item.get("name") == previous.get("name")
        and item.get("date") == previous.get("date")
        for item in result["completed_checkpoints"]
    ):
        result["completed_checkpoints"].append(previous)
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = checkpoint["status"].format(head=head)
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = checkpoint["date"]
    result["previous_checkpoint_commit"] = head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = checkpoint
    result["continuation_cursor"] = copy.deepcopy(NEXT_CURSOR)
    return result


def verified_primary_head() -> str:
    branch = subprocess.run(
        ["git", "branch", "--show-current"], cwd=ROOT, check=True,
        capture_output=True, text=True
    ).stdout.strip()
    if branch != "main":
        raise ValueError(f"expected primary branch 'main'; found {branch!r}")
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True
    ).stdout.strip()
    upstream = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=ROOT, check=True,
        capture_output=True, text=True
    ).stdout.strip()
    if head != upstream:
        raise ValueError("HEAD must equal the freshly fetched origin/main before recording")
    return head


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    head = verified_primary_head()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT['name']}")
    print(f"Verified main/origin/main: {head}")
    print(f"Next device: {NEXT_CURSOR['next_device']}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0

    permissions = stat.S_IMODE(STATE_PATH.stat().st_mode)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=ROOT,
            prefix=".research-state-", suffix=".tmp", delete=False
        ) as temporary:
            json.dump(result, temporary, ensure_ascii=False, indent=2)
            temporary.write("\n")
            temporary_path = Path(temporary.name)
        os.chmod(temporary_path, permissions)
        os.replace(temporary_path, STATE_PATH)
    except BaseException:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise
    print("Updated current/latest/previous state, checkpoint history, and continuation cursor.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
