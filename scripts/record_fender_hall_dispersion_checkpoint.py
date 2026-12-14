#!/usr/bin/env python3
"""Plan, apply, or verify the published Hall Dispersion research checkpoint."""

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
    "Fender Tone Master Pro Large Hall Dispersion — "
    "project-authored Hall Reverb mapping"
)
EXPECTED_CURRENT = (
    "XR1 and HeadRush Treble Booster — "
    "project-authored Drive & fuzz ID 161"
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

CHECKPOINT = {
    "name": NAME,
    "date": "2026-12-15",
    "device": (
        "Fender Tone Master Pro; current Model Guide H applicability and "
        "installed device firmware remain unknown."
    ),
    "feature": (
        "Project-authored wet low-frequency tail dispersion on existing Hall "
        "Reverb ID 29 / display 30; no new picker row or active-model count change."
    ),
    "category": "Reverb",
    "picker_index": 29,
    "display_number": 30,
    "documented_controls": (
        "The exact-model Tone Master Pro Model Guide v1.1.100 / Rev. A, printed "
        "p. 53 / PDF p. 55, lists the Large Hall DISPERSION SWITCH and says it "
        "adjusts the amount of delay applied to low frequencies in the reverb "
        "trail. It publishes no amount/range, default, resolution, split/filter "
        "law, topology, placement, DSP use, or latency. Fender firmware history "
        "checked 2026-12-15 lists v1.8.87 dated 2026-11-23; its current notes do "
        "not mention this control. That does not establish unchanged behavior or "
        "installed firmware. The current official Guide H PDF could not be "
        "inspected, so current guide applicability remains unknown."
    ),
    "project_controls": (
        "Project-authored, default-Off wet-tail control: one-pole 250 Hz split, "
        "fixed 4 ms delay on the low component, immediate high remainder, and a "
        "20 ms blend ramp. The direct dry signal remains immediate; only the wet "
        "low component is delayed. The ring is fixed and allocated at "
        "construction in both switch states; processing allocates nothing, and "
        "the settled Off path skips the added per-sample work. At 48 kHz stereo, "
        "complete state is 269,196 B native / 268,860 B active WASM, an increase "
        "of 1,632 / 1,600 B from the previous Hall EQ state. These are project "
        "choices, not Fender settings, DSP, topology, or parity."
    ),
    "status": "",
    "verification": {
        "native": (
            "make -s test-hall-reverb passes exact default-Off output identity, "
            "enabled wet response, dry-path identity, stereo block-partition "
            "invariance, fixed preallocated memory, finite output, and zero "
            "process allocations."
        ),
        "browser_wasm": (
            "make -s web-test-hall-reverb-dispersion passes HeadlessChrome 151 "
            "UI/WASM serialization and local Guitar-TECHS stereo-DI Play/capture. "
            "Off is the default; On changes captured output with RMS difference "
            "0.0068118886 over 34,816 samples. Active Hall state is 268,860 B."
        ),
        "windows": (
            "make -s test-windows-hall-reverb-dispersion passes portable WASAPI "
            "flag parsing/validation, local prerecorded guitar processing, fixed "
            "state, unchanged dry route, finite output, and zero callback "
            "allocations. make -s windows-cross-build compiles the MinGW Windows "
            "host and tests; physical Windows endpoint playback remains untested."
        ),
        "performance": (
            "Five serial AMD Ryzen 9 5950X Linux Release runs use 48 kHz stereo, "
            "128-frame callbacks (2.666667 ms deadline), 2,000 warm-up and 20,000 "
            "measured calls/profile. Median whole-Hall p50/p95 shares are "
            "0.413%/0.419% Off and 0.499%/0.504% On. Run p95 ranges are "
            "0.417–1.096% Off and 0.502–1.112% On. Their median p95 difference "
            "is 2.26 us / 0.085 percentage points, but the ranges overlap under "
            "observed CPU contention, so no stable incremental CPU cost is "
            "claimed. All ten profiles have finite output, 0/20,000 deadline "
            "misses, and zero allocations. These are desktop processor-call "
            "shares, not Fender DSP or target-device guarantees."
        ),
        "documentation": (
            "brand/FENDER.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, "
            "README.md, LATENCY_AND_QUALITY.md, and IMPLEMENTATION_CHECKLIST.md "
            "record the exact source revision, project mapping, measurements, "
            "limitations, and remaining manual checks."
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
                "Large Hall Dispersion Switch adjusts low-frequency delay in the "
                "reverb trail; no numeric or implementation details are given."
            ),
        },
        {
            "title": "Fender Tone Master Pro Model Guide H",
            "url": GUIDE_H_URL,
            "revision": (
                "Current official PDF URL checked 2026-12-15; its contents were "
                "not inspectable, so revision and current Large Hall applicability "
                "remain unknown."
            ),
        },
        {
            "title": "Fender Tone Master Pro Firmware and Pro Control App Updates",
            "url": FIRMWARE_URL,
            "revision": (
                "Checked 2026-12-15. Lists v1.8.87 dated 2026-11-23; current "
                "notes do not mention Large Hall Dispersion. Installed firmware "
                "is unknown."
            ),
        },
    ],
    "source_urls": [MODEL_GUIDE_URL, GUIDE_H_URL, FIRMWARE_URL],
    "qualification": (
        "This is a project-authored role mapping on existing Hall Reverb ID 29 / "
        "display 30. Fender publishes only the low-frequency tail-delay role, "
        "not the project split, delay, ramp, setting, topology, DSP, latency, or "
        "sound. Current Guide H applicability and installed firmware remain "
        "unknown; active picker membership is unchanged."
    ),
}


def git_value(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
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
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == NAME:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(
            "research-state current checkpoint changed; inspect/reconcile before "
            "recording Hall Dispersion"
        )
    for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    insert_or_replace(result["completed_checkpoints"], previous)
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Implementation/docs commit {implementation_commit} is published and "
        "verified on origin/main. Automated native, browser/WASM, portable "
        "Windows, MinGW, performance, and documentation checks pass; manual "
        "listening/device checks remain open."
    )
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = CHECKPOINT["date"]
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
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or current.get("name") != NAME:
        raise ValueError("current_checkpoint does not identify Hall Dispersion")
    if not isinstance(latest, dict) or latest.get("name") != NAME:
        raise ValueError("latest_audit does not identify Hall Dispersion")
    implementation_commit = state.get("previous_checkpoint_commit")
    if not isinstance(implementation_commit, str) or not implementation_commit:
        raise ValueError("the implementation commit is missing from research state")
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", implementation_commit, "origin/main"],
        cwd=ROOT,
        check=False,
    )
    if ancestor.returncode != 0:
        raise ValueError("recorded implementation commit is not on fetched origin/main")
    for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")
    if not any(item.get("name") == NAME for item in state["completed_checkpoints"]):
        raise ValueError("Hall Dispersion is missing from completed_checkpoints")
    if not any(item.get("name") == NAME for item in state["active_goal_checkpoints"]):
        raise ValueError("Hall Dispersion is missing from active_goal_checkpoints")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "verify":
        verify_state(state)
        print(f"Verified Hall Dispersion checkpoint in {STATE_PATH}")
        return 0

    head = git_value("rev-parse", "HEAD")
    if mode == "apply" and head != git_value("rev-parse", "origin/main"):
        raise ValueError("HEAD must equal freshly fetched origin/main before applying")
    planned = updated_state(state, head)
    print(f"Checkpoint: {NAME} (Reverb ID 29 / display 30)")
    print(f"Implementation commit: {head}")
    print(f"Completed checkpoints: {len(planned['completed_checkpoints'])}")
    print(f"Active-goal checkpoints: {len(planned['active_goal_checkpoints'])}")
    print(f"Independent research queue: {len(planned['next_research'])} items (preserved)")
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0
    write_state(planned)
    verify_state(json.loads(STATE_PATH.read_text(encoding="utf-8")))
    print("Updated checkpoint history/current pointers; independent queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
