#!/usr/bin/env python3
"""Record the shared Project Tap Tempo implementation checkpoint."""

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
EXPECTED_CURRENT = "Fender Tone Master Pro Large Hall Size — project-authored Hall Reverb control"
CHECKPOINT = {
    "name": "Fender Tone Master Pro Tap Tempo source coverage — shared project BPM controller",
    "date": "2026-12-13",
    "device": "Fender Tone Master Pro comparison candidate; installed firmware is unknown.",
    "feature": "Add a browser session-level shared BPM controller to existing Standard Delay ID 21 and Studio Pan Delay ID 123; keep picker membership and both processors unchanged.",
    "category": "Delay control",
    "picker_index": 21,
    "display_number": 22,
    "related_picker_indices": [123],
    "documented_controls": (
        "Fender's official firmware history checked 2026-12-13 lists v1.8.45 as introducing "
        "the global Seamless Tap Tempo Delay preference, v1.8.58 as adding Pro Control access, "
        "and v1.8.87 (2026-11-23) as the current listed release. The exact-model Model Guide "
        "v1.1.100 / Rev. A, printed p. 50, lists Studio Delay Tap Division as selecting a "
        "subdivision of current tempo. Fender publishes no estimator, BPM bounds/defaults, "
        "eligible delay-model list, sync-switch behavior, transition, DSP, or latency; the "
        "newer linked Guide-H Studio Delay table and installed firmware remain unknown."
    ),
    "project_controls": (
        "The browser session-level Project Tempo control accepts 20–300 BPM (default 120) and "
        "uses a rolling median of up to four 200–3,000 ms tap intervals. It writes BPM to the "
        "existing Standard Delay ID 21 and Studio Pan Delay ID 123, preserving each sync switch "
        "and note division. Existing block-local tap controls also update the shared BPM and "
        "retain their local sync behavior. The value is not saved per preset; no other "
        "tempo-synced effects are linked. The Windows WASAPI T-key route dispatches to the "
        "selected delay only because that host runs one effect at a time. No processor, audio "
        "stage, ring, fixed latency, callback code, or per-sample DSP is added."
    ),
    "verification": {
        "sources": "Previously checked official Tone Master Pro Model Guide v1.1.100 / Rev. A, printed p. 50, and Fender firmware history; source revision, current listed firmware, Guide-H gap, and installed firmware remain qualified in brand/FENDER.md.",
        "browser": "make -s web-test-project-tap-tempo passes HeadlessChrome 151 with local prerecorded Guitar-TECHS stereo DI at 48 kHz. It checks the rolling median, 20/300 BPM boundaries, too-fast/too-slow/invalid resets, both local tap paths, sync/division independence, and Play/capture at 120 versus 100 BPM. The output difference is RMS 0.00776198 over 47,040 frames; active WASM memory is 6,144,648 B Standard Delay and 768,400 B Studio Pan Delay, with 0 B growth when tempo changes.",
        "windows": "make -s test-windows-host passes 7/7 selected CTests, including the shared selected-delay T-key dispatch, invalid bounds/wrong-effect rejection, guitar callback output, and zero callback allocations. The full Studio Pan Delay callback benchmark is 0.1538/0.2666/0.4916% p95/p99/max of a 2.667 ms budget with 0/10,000 misses; it is not an isolated tempo-control cost.",
        "windows_cross_build": "make -s windows-cross-build links the MinGW WASAPI live host and processor tests; physical Windows endpoint playback remains unverified.",
        "performance": "No new effect or per-sample DSP is added, so there is no incremental effect-DSP percentage. BPM changes add 0 B to either active browser effect state. Main-thread browser control event cost and physical target-device timing were not measured.",
        "documentation": "Brand, effects matrix, flagship comparison, implementation checklist, and LATENCY_AND_QUALITY.md record the scope and limitations. make -s test-docs, make -s research-verify, jq empty research-state.json, and git diff --check are required before publication.",
    },
    "remaining": [
        "Human listening, physical Tone Master Pro comparison, and physical Windows endpoint playback remain manual.",
        "The browser BPM value is not saved per preset; general preset save/load is not implemented.",
        "Fender's exact delay eligibility, algorithm, numeric behavior, current Guide-H Studio Delay controls, and installed firmware remain unknown.",
        "Other tempo-synced effects are not linked to this controller; sustained Android/Linux/Windows device timing remains manual.",
    ],
    "official_sources": [
        {
            "title": "Tone Master Pro Model Guide v1.1.100 / Rev. A",
            "url": "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=52",
            "revision": "Exact-model guide, printed p. 50 / PDF p. 52; lists Studio Delay Tap Division. The newer linked Guide-H Studio Delay table remains unread.",
        },
        {
            "title": "Fender Tone Master Pro firmware and Pro Control app updates",
            "url": "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates",
            "revision": "Checked 2026-12-13: v1.8.45 introduced the global preference, v1.8.58 added Pro Control access, and current listed v1.8.87 is dated 2026-11-23. Installed firmware is unknown.",
        },
    ],
    "source_urls": [
        "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=52",
        "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates",
    ],
    "qualification": "This is a project-authored BPM controller for two existing delay blocks, not a Fender behavior implementation. Preserve the unpublished Fender estimator, model eligibility, bounds/defaults, transition, DSP, and sound behavior as unknown; preserve the newer Guide-H and installed-firmware gaps. The browser control does not persist per preset or reach other tempo-synced effects. Windows T-key input affects the selected delay only.",
}


def git_value(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (isinstance(record, dict) and record.get("name") == value["name"]
                and record.get("date") == value["date"]):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def updated_state(state: dict, implementation_commit: str) -> dict:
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
    if not any(
        isinstance(item, dict) and item.get("name") == previous.get("name")
        and item.get("date") == previous.get("date")
        for item in result["completed_checkpoints"]
    ):
        result["completed_checkpoints"].append(copy.deepcopy(previous))
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Implementation and documentation commit {implementation_commit} is verified on "
        "origin/main at zero ahead/behind. Automated browser, Windows host, and MinGW checks "
        "pass; only the listed manual checks and vendor unknowns remain."
    )
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = checkpoint["date"]
    result["previous_checkpoint_commit"] = implementation_commit
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = checkpoint
    return result


def write_state(state: dict) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(state, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)


def verify_state(state: dict) -> None:
    current = state.get("current_checkpoint", {})
    latest = state.get("latest_audit", {})
    if current.get("name") != CHECKPOINT["name"] or latest.get("name") != CHECKPOINT["name"]:
        raise ValueError("current_checkpoint/latest_audit do not identify Project Tap Tempo")
    for list_name in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(
            isinstance(item, dict) and item.get("name") == CHECKPOINT["name"]
            and item.get("date") == CHECKPOINT["date"]
            for item in state.get(list_name, [])
        ):
            raise ValueError(f"{list_name} is missing the Project Tap Tempo checkpoint")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "verify":
        verify_state(state)
        print(f"Verified Project Tap Tempo checkpoint in {STATE_PATH}")
        return 0

    implementation_commit = git_value("rev-parse", "HEAD")
    if mode == "apply" and implementation_commit != git_value("rev-parse", "origin/main"):
        raise ValueError("HEAD must equal freshly fetched origin/main before applying the published checkpoint")
    planned = updated_state(state, implementation_commit)
    print(f"Checkpoint: {CHECKPOINT['name']} (Standard Delay ID 21; Studio Pan Delay ID 123)")
    print(f"Implementation/documentation commit: {implementation_commit}")
    print(f"Completed checkpoints after apply: {len(planned['completed_checkpoints'])}")
    print(f"Active-goal checkpoints after apply: {len(planned['active_goal_checkpoints'])}")
    if state.get("current_checkpoint", {}).get("name") == CHECKPOINT["name"]:
        verify_state(state)
        print("Already current; research-state.json unchanged")
        return 0
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0
    write_state(planned)
    verify_state(json.loads(STATE_PATH.read_text(encoding="utf-8")))
    print("Updated latest/current/previous state and checkpoint histories; independent queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
