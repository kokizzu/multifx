#!/usr/bin/env python3
"""Plan, apply, or verify the published Hall Mod Depth research record."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
NAME = (
    "Fender Tone Master Pro Large Hall Mod Depth — "
    "project-authored Hall Reverb mapping"
)
MODEL_GUIDE_URL = (
    "https://www.fmicassets.com/Damroot/Original/10018/"
    "OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=55"
)
GUIDE_H_URL = (
    "https://www.fmicassets.com/Damroot/Original/10146/"
    "OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf"
)
FIRMWARE_URL = (
    "https://support.fender.com/hc/en-us/articles/46768129660315-"
    "Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates"
)
PROTECTED_KEYS = (
    "current_checkpoint",
    "latest_audit",
    "continuation_cursor",
    "previous_checkpoint_commit",
    "previous_checkpoint",
    "next_research",
)

CHECKPOINT = {
    "name": NAME,
    "date": "2026-12-15",
    "device": (
        "Fender Tone Master Pro; current Model Guide H applicability and "
        "installed device firmware remain unknown."
    ),
    "feature": (
        "Project-authored late Hall modulation depth on existing Hall Reverb "
        "ID 29 / display 30; no new picker row or active-model count change."
    ),
    "category": "Reverb",
    "picker_index": 29,
    "display_number": 30,
    "documented_controls": (
        "The exact-model Tone Master Pro Model Guide v1.1.100 / Rev. A, printed "
        "p. 53 / PDF p. 55, lists Large Hall MOD DEPTH and says it adjusts "
        "modulation depth in the reverb trail. It publishes no rate, numeric "
        "range/default, waveform, topology, placement, DSP use, or latency. "
        "Fender firmware history checked 2026-12-15 lists v1.8.87 dated "
        "2026-11-23; its current notes do not mention this control. That does "
        "not establish unchanged behavior or installed firmware. The current "
        "official Guide H PDF could not be inspected, so current guide "
        "applicability remains unknown."
    ),
    "project_controls": (
        "Project-authored 0–100% control, default 0%, modulates six late comb "
        "read positions with a fixed 0.25 Hz LFO and up to ±3 ms excursion, "
        "smoothed with the existing 20 ms parameter ramp. Zero depth preserves "
        "unmodulated output exactly. No new picker row, delay buffer, fixed dry "
        "latency, or process-time allocation is added. Complete state is "
        "269,220 B native / 268,884 B active WASM at 48 kHz stereo, +24 B over "
        "the previous Hall build. Five serial Linux Release runs on a Ryzen 9 "
        "5950X measured median whole-Hall p95 callback shares of 0.590% at 0% "
        "and 0.651% at 100%; overlapping run ranges make incremental CPU cost "
        "inconclusive. These are project choices, not Fender settings, DSP, "
        "topology, or parity."
    ),
    "status": "",
    "verification": {
        "native": (
            "make -s test-hall-reverb passes bounds, exact zero-depth identity, "
            "enabled wet response, unchanged dry path, smoothing/partition "
            "behavior, finite output, fixed storage, and zero process allocations."
        ),
        "browser_wasm": (
            "make -s web-test-hall-reverb-mod-depth passes HeadlessChrome UI/WASM "
            "serialization at 0/100% and local prerecorded Guitar-TECHS stereo-DI "
            "Play/capture. Endpoint output changes; active Hall WASM state is "
            "268,884 B and remains constant across the setting change."
        ),
        "windows": (
            "make -s test-windows-hall-reverb-mod-depth passes portable WASAPI "
            "option parsing and local recorded-guitar processor tests for default, "
            "bounds, invalid/mismatched flags, finite output, stable state, "
            "immediate dry path, and zero callback allocations. make -s "
            "windows-cross-build completes 102 MinGW targets. Physical endpoint "
            "playback remains untested."
        ),
        "performance": (
            "Five serial AMD Ryzen 9 5950X Linux Release runs use 48 kHz stereo, "
            "128-frame callbacks (2.666667 ms deadline), 2,000 warm-up and 20,000 "
            "measured calls/profile. Median whole-Hall p50/p95/p99/p99.9 shares "
            "are 0.444/0.590/0.758/1.010% at 0% and 0.553/0.651/0.962/1.232% at "
            "100%; p95 ranges are 0.489–0.738% and 0.556–0.813%. Their 0.061 "
            "percentage-point median p95 difference is not stable because ranges "
            "overlap. All ten depth profiles have finite output, 0/20,000 misses, "
            "and zero callback allocations. These desktop processor calls are not "
            "Fender DSP or target-device measurements."
        ),
        "documentation": (
            "brand/FENDER.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, "
            "README.md, LATENCY_AND_QUALITY.md, and IMPLEMENTATION_CHECKLIST.md "
            "record the exact source revision, project mapping, resource results, "
            "qualifications, and manual checks."
        ),
    },
    "remaining": [
        "Human listening and comparison with a physical Tone Master Pro.",
        "Current Guide H revision/control applicability and installed firmware remain unknown.",
        "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing.",
    ],
    "official_sources": [
        {
            "title": "Tone Master Pro Model Guide v1.1.100 / Rev. A",
            "url": MODEL_GUIDE_URL,
            "revision": (
                "Exact-model guide, printed p. 53 / PDF p. 55; checked 2026-12-15. "
                "Large Hall MOD DEPTH adjusts modulation depth in the reverb "
                "trail; no rate, numeric values, or implementation details are given."
            ),
        },
        {
            "title": "Fender Tone Master Pro Model Guide H",
            "url": GUIDE_H_URL,
            "revision": (
                "Current official PDF URL checked 2026-12-15; contents were not "
                "inspectable, so revision and current Large Hall applicability "
                "remain unknown."
            ),
        },
        {
            "title": "Fender Tone Master Pro Firmware and Pro Control App Updates",
            "url": FIRMWARE_URL,
            "revision": (
                "Checked 2026-12-15. Lists firmware v1.8.87 dated 2026-11-23; "
                "current notes do not mention Large Hall Mod Depth. Installed "
                "firmware remains unknown."
            ),
        },
    ],
    "source_urls": [MODEL_GUIDE_URL, GUIDE_H_URL, FIRMWARE_URL],
    "qualification": (
        "This is a project-authored role mapping on existing Hall Reverb ID 29 / "
        "display 30. Fender publishes only the modulation-depth role, not the "
        "project rate, range, excursion, ramp, topology, DSP, latency, or sound. "
        "Current Guide H applicability and installed firmware remain unknown; "
        "active picker membership is unchanged."
    ),
}


def git_value(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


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


def updated_state(state: dict, implementation_commit: str) -> dict:
    for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")
    if len(implementation_commit) != 40:
        raise ValueError("implementation commit must be a full Git SHA")

    result = copy.deepcopy(state)
    before = {key: copy.deepcopy(state.get(key)) for key in PROTECTED_KEYS}
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["implementation_commit"] = implementation_commit
    checkpoint["status"] = (
        f"Implementation/docs commit {implementation_commit} is published and "
        "verified on origin/main. Focused native, local-guitar browser/WASM, "
        "portable Windows, MinGW, performance, and documentation checks pass; "
        "human/device checks remain open."
    )
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = CHECKPOINT["date"]
    for key, value in before.items():
        if result.get(key) != value:
            raise AssertionError(f"protected research pointer changed: {key}")
    return result


def write_state(state: dict) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="\n",
        dir=ROOT,
        prefix=".research-state-",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        json.dump(state, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.chmod(temporary_path, stat.S_IMODE(STATE_PATH.stat().st_mode))
    os.replace(temporary_path, STATE_PATH)


def verify_state(state: dict) -> None:
    for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")
    records = []
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        matches = [
            record
            for record in state[key]
            if isinstance(record, dict)
            and record.get("name") == NAME
            and record.get("date") == CHECKPOINT["date"]
        ]
        if not matches:
            raise ValueError(f"{NAME} is missing from {key}")
        records.extend(matches)
    commits = {record.get("implementation_commit") for record in records}
    if len(commits) != 1:
        raise ValueError("checkpoint records do not name the same implementation commit")
    implementation_commit = commits.pop()
    if not isinstance(implementation_commit, str) or len(implementation_commit) != 40:
        raise ValueError("the full implementation commit SHA is missing")
    result = subprocess.run(
        ["git", "merge-base", "--is-ancestor", implementation_commit, "FETCH_HEAD"],
        cwd=ROOT,
        check=False,
    )
    if result.returncode != 0:
        raise ValueError("recorded implementation commit is not on fetched origin/main")


def plan() -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    current = state.get("current_checkpoint")
    print(f"branch={git_value('branch', '--show-current')}")
    print(f"remote={git_value('remote', 'get-url', 'origin')}")
    print(f"head={git_value('rev-parse', 'HEAD')}")
    print(f"fetched_main={git_value('rev-parse', 'FETCH_HEAD')}")
    print(f"completed_before={len(state.get('completed_checkpoints', []))}")
    print(f"active_before={len(state.get('active_goal_checkpoints', []))}")
    print(f"independent_queue={len(state.get('next_research', []))}")
    current_name = current.get("name", "unknown") if isinstance(current, dict) else "unknown"
    print(f"current_checkpoint={current_name}")
    print(f"checkpoint={NAME}")
    print("Protected cursors remain unchanged; only checkpoint arrays and updated date are written.")


def apply() -> None:
    if git_value("branch", "--show-current") != "main":
        raise ValueError("apply requires the verified primary branch main")
    if not git_value("remote", "get-url", "origin").endswith(
        "kokizzu/multifx.git"
    ):
        raise ValueError("apply requires the verified kokizzu/multifx origin")
    head = git_value("rev-parse", "HEAD")
    upstream = git_value("rev-parse", "FETCH_HEAD")
    if head != upstream:
        raise ValueError("apply requires HEAD to equal freshly fetched origin/main")
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    result = updated_state(state, head)
    write_state(result)
    print(f"Recorded {NAME} for implementation {head}")


def verify() -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    verify_state(state)
    print(f"Verified {NAME} against fetched origin/main")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    {"plan": plan, "apply": apply, "verify": verify}[mode]()


if __name__ == "__main__":
    main()
