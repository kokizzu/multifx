#!/usr/bin/env python3
"""Plan or record the published Rhythm Tap bypass-mode checkpoint."""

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
EXPECTED_CURRENT = "Fractal FM9-family Rhythm Tap Delay — Balance"
CHECKPOINT_NAME = "Fractal FM9-family Rhythm Tap Delay — Bypass Mode"
SOURCE_URLS = [
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=4",
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=104",
    "https://www.fractalaudio.com/downloads/manuals/FM9/FM9-Owners-Manual.pdf#page=126",
    "https://www.fractalaudio.com/fm9-downloads/",
]
CHECKPOINT = {
    "name": CHECKPOINT_NAME,
    "date": "2026-12-11",
    "device": (
        "Fractal FM9 family; exact Mark II Turbo applicability and installed "
        "firmware remain unknown. The August 2022 Owner's Manual v3.x applies "
        "to Original/Turbo."
    ),
    "feature": (
        "Project-authored block bypass modes on existing Rhythm Tap Delay "
        "picker ID 75; no picker or active-model count change."
    ),
    "category": "Delay",
    "picker_index": 75,
    "display_number": 76,
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": SOURCE_URLS[0],
            "revision": (
                "November 2026; printed pp. 4–5. Checked 2026-12-11. Defines "
                "common THRU, MUTE FX IN, and MUTE IN behavior; available "
                "bypass modes vary by block."
            ),
        },
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": SOURCE_URLS[1],
            "revision": (
                "November 2026; printed p. 104. Checked 2026-12-11. Rhythm "
                "Tap Mix page lists Bypass/Bypass Mode and states block "
                "spillover capability; exact Rhythm Tap mode choices are not "
                "enumerated."
            ),
        },
        {
            "title": "FM9 Owner's Manual",
            "url": SOURCE_URLS[2],
            "revision": (
                "Version 3.x, August 17, 2022; printed pp. 121–122. The PDF "
                "cover applies to FM9 Original/Turbo. Recommends MUTE FX IN "
                "for serial time-based effect bypass and MUTE IN for parallel; "
                "preset spillover is a separate global option and requires "
                "matching block numbers/settings."
            ),
        },
        {
            "title": "FM9 Downloads",
            "url": SOURCE_URLS[3],
            "revision": (
                "Checked 2026-12-11; firmware v12.0 (2026-07-07) is listed for "
                "FM9 Original and Turbo without a separate Mark II Turbo entry."
            ),
        },
    ],
    "documented_controls": (
        "The November 2026 Blocks Guide (printed p. 104) lists Bypass and "
        "Bypass Mode on the Rhythm Tap Mix page and says the block is capable "
        "of spillover. Its common description (printed pp. 4–5) defines THRU "
        "as shunt-like pass-through and MUTE FX IN as muting only effect inputs "
        "while dry and tails continue; it notes available modes vary by block "
        "but does not enumerate Rhythm Tap's exact available modes. The August "
        "2022 FM9 Owner's Manual v3.x (Original/Turbo) recommends MUTE FX IN "
        "for series delays/reverbs and MUTE IN for parallel effects. Preset "
        "spillover is a separate global Delay/Reverb/Both option, OFF by "
        "default, and requires matching numbered blocks and compatible "
        "settings. Exact Mark II Turbo applicability and installed firmware "
        "remain unknown."
    ),
    "project_controls": (
        "Existing Delay picker ID 75 offers project-authored THRU (default) "
        "and MUTE FX IN. THRU returns bypassed audio unchanged and clears the "
        "existing delay history once when bypass begins. MUTE FX IN advances "
        "the delay with zero new input, preserves the project's dry Mix "
        "component and Balance, and lets existing repeats decay. The project's "
        "Wet Level remains on its wet path, so no exact Fractal Level/Mix/DSP "
        "parity is claimed. The app chain is serial and has no preset/scene "
        "transition mechanism; parallel MUTE IN and preset/scene spillover are "
        "not implemented. The 38-value browser/WASM vector appends bypass mode "
        "at index 37. State is 1,049,256 B native / 1,049,144 B active WASM. "
        "MUTE FX IN uses a 1,024-byte stack scratch and adds no heap state, "
        "ring storage, or fixed latency."
    ),
    "status": "",
    "verification": {
        "native": (
            "make -s test-rhythm-tap-delay passes exact THRU identity, one-time "
            "history clearing, MUTE FX IN dry path plus existing tail, and "
            "zero callback allocations; its offline CLI smoke passes."
        ),
        "browser": (
            "make -s web-test-rhythm-tap-delay passes HeadlessChrome 151 Play "
            "with the existing local prerecorded Guitar-TECHS stereo DI at "
            "48 kHz / 48,000 frames. The MUTE FX IN bypass capture has peak "
            "0.082728 and wet-versus-bypass difference RMS 0.038555; active "
            "WASM state is 1,049,144 B."
        ),
        "windows": (
            "make -s test-windows-host passes Windows option parsing, the "
            "atomic live bypass toggle, dry/tail callback output, and zero "
            "callback allocations. make -s windows-cross-build validates the "
            "MinGW Windows build. Physical endpoint playback was not run."
        ),
        "full_suite": (
            "make -s test passes the complete native CTest, fixture-safety, "
            "descriptor, and Chrome startup suites. make -s test-docs, "
            "make -s research-verify, picker checks, and git diff --check pass."
        ),
        "performance": (
            "Three 10,000-call Linux Release profiles at 48 kHz stereo/128 "
            "frames (2.667 ms budget) report MUTE FX IN p95 of 0.869–1.142%, "
            "p99 of 1.133–1.335%, and p99.9 of 1.644–3.068%; all modes have "
            "zero deadline misses and allocations. THRU's first callback clears "
            "the 1 MiB ring, then steady p95 is 0.00113%. Isolated host maxima "
            "include scheduling/timing outliers and are documented in "
            "LATENCY_AND_QUALITY.md."
        ),
        "documentation": (
            "The Fractal brand record, flagship comparison, effects matrix, "
            "README, audio compatibility, latency report, implementation "
            "checklist, and research-state ledger are synchronized."
        ),
    },
    "remaining": [
        "Human listening and comparison against a physical Fractal processor remain manual.",
        "Exact FM9 Mark II Turbo applicability and installed firmware are unknown.",
        "Parallel MUTE IN and preset/scene spillover are unsupported by the current serial chain.",
        "Physical Windows output and sustained Android/Linux/Windows device timing remain manual.",
    ],
    "official_source": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "The guide does not enumerate the precise bypass-mode choices for "
        "Rhythm Tap. TabletFX's THRU and MUTE FX IN modes are project-authored; "
        "the project has a serial effect chain, no preset/scene transition "
        "model, and a Wet Level control that remains on the wet path. No exact "
        "Fractal behavior, settings, DSP, or sound parity is claimed."
    ),
}


def git_value(*arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def updated_state(state: dict, head: str) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == CHECKPOINT_NAME:
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")

    result = copy.deepcopy(state)
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Implementation commit {head} is verified at origin/main ({head}); "
        "focused/full tests, local-guitar browser Play, Windows build, docs, "
        "research validation, and three paired performance checks pass."
    )
    previous = copy.deepcopy(current)
    result["completed_checkpoints"].append(copy.deepcopy(checkpoint))
    result["active_goal_checkpoints"].append(copy.deepcopy(checkpoint))
    result["updated"] = CHECKPOINT["date"]
    result["previous_checkpoint_commit"] = head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    cursor = result.get("capability_audit_cursor")
    if isinstance(cursor, dict):
        cursor["next_feature"] = (
            "Continue the six-model flagship comparison from its existing "
            "source-supported queue. Reconcile current picker/documentation "
            "gaps and choose the next independently testable effect; skip "
            "documentation-limited items unless new primary evidence appears. "
            "Keep the separate expression-volume, footswitch-display, and "
            "general-research cursors unchanged."
        )
    continuation = result.get("continuation_cursor")
    if isinstance(continuation, dict):
        continuation["next_feature"] = (
            "Resume the six-model comparison at the next exact-source-supported "
            "implementation gap after the Rhythm Tap bypass checkpoint. Complete "
            "and publish one feature at a time; preserve independent research queues."
        )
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
    os.replace(temporary_path, STATE_PATH)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    head = git_value("rev-parse", "HEAD")
    already_current = (
        isinstance(state.get("current_checkpoint"), dict)
        and state["current_checkpoint"].get("name") == CHECKPOINT_NAME
    )
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT_NAME} (Delay picker ID 75)")
    print(f"Feature commit: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active-goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print(f"Queued research items: {len(result['next_research'])}")
    print(f"Previous checkpoint: {EXPECTED_CURRENT}")
    if already_current:
        print("Already current; research-state.json unchanged")
        return 0
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0
    upstream = git_value("rev-parse", "origin/main")
    if head != upstream:
        raise ValueError("HEAD must equal freshly fetched origin/main before applying")
    write_state(result)
    print("Updated current/latest/previous state and histories; research queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
