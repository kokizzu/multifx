#!/usr/bin/env python3
"""Plan or record the validated Prime synchronized vocal-guide checkpoint."""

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
NAME = "HeadRush Prime Vocal Harmony synchronized root-guide route"
EXPECTED_CURRENT = "Line 6 Helix Stadium XL synchronized Dynamics detector route"
SOURCE_URLS = [
    "https://support.headrushfx.com/en/support/solutions/articles/69000855449-headrush-setup-and-troubleshooting-the-vocal-harmony-effect",
    "https://support.headrushfx.com/en/support/solutions/articles/69000839530-headrush-prime-controlling-the-vocal-harmony-effect-with-your-guitar",
    "https://support.headrushfx.com/en/support/solutions/articles/69000834956-headrush-prime-what-are-the-new-signal-paths-for-rigs-",
    "https://www.headrushfx.com/downloads.html",
    "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf",
]
SOURCES = [
    {
        "title": "HeadRush Prime Vocal Harmony controls overview",
        "url": SOURCE_URLS[0],
        "revision": (
            "Support article updated 2025-09-25. It names Lead Level, Harmony "
            "Level, Humanize, Auto-Src, Scale Key/Type, Octave Split, Delay "
            "Sync, Stereo, EQ, and per-voice On/Off, Mode, Pitch, Level, Pan, "
            "Gender, Delay, and Smooth. Numeric ranges/defaults, exact algorithm, "
            "tracking/polyphony, DSP, and latency are not published there."
        ),
    },
    {
        "title": "HeadRush Prime controlling Vocal Harmony with guitar",
        "url": SOURCE_URLS[1],
        "revision": (
            "Manufacturer support article checked 2026-12-12. It instructs "
            "selecting Guitar Auto-Src, setting each voice to Auto, and choosing "
            "Lowest through Highest. It does not document chord-tracking quality "
            "or numeric settings."
        ),
    },
    {
        "title": "HeadRush Prime signal paths",
        "url": SOURCE_URLS[2],
        "revision": (
            "Manufacturer support article checked 2026-12-12. It describes "
            "separate guitar and vocal inputs in the guitar-and-vocal signal path; "
            "independent-device clock synchronization is not specified."
        ),
    },
    {
        "title": "HeadRush Prime downloads",
        "url": SOURCE_URLS[3],
        "revision": (
            "Current listing checked 2026-12-12; it lists the v5.2 User Guide "
            "and firmware. Installed device firmware is unknown."
        ),
    },
    {
        "title": "HeadRush Prime firmware v5.2.0 cumulative release notes",
        "url": SOURCE_URLS[4],
        "revision": (
            "October 2026 cumulative notes identify improved Vocal Harmony "
            "pitch tracking and sound quality as a v5.0.0 change; v5.2.0 has no "
            "Vocal Harmony-specific change. The v5.2 guide's model-specific "
            "Vocal Harmony table was not readable in this source pass."
        ),
    },
]

CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": (
        "HeadRush Prime. Current download listing names User Guide/firmware v5.2; "
        "installed firmware remains unknown. The guide's exact Vocal Harmony "
        "model table is unavailable in the reviewed source pass."
    ),
    "feature": (
        "Added project-authored synchronized stereo guide routing to the existing "
        "Diatonic Harmonizer at Pitch picker index 115: left is vocal program, "
        "right is a monophonic guitar/root-note guide. The guide selects the key "
        "while pitch tracking remains on the vocal program. No picker membership "
        "or active-model-count change."
    ),
    "category": "Pitch",
    "picker_index": 115,
    "display_number": 116,
    "documented_controls": (
        "The current Prime v5.2 downloads page lists the guide and firmware. "
        "Cumulative v5.2.0 notes say Vocal Harmony pitch tracking/sound quality "
        "improved in v5.0.0; v5.2.0 has no Vocal Harmony-specific change. The "
        "support overview names Lead/Harmony Level, Humanize, Auto-Src, Scale "
        "Key/Type, Octave Split, Delay Sync, Stereo, EQ and per-voice On/Off, "
        "Mode, Pitch, Level, Pan, Gender, Delay, Smooth. The guitar setup article "
        "says Guitar Auto-Src, voice Auto mode, and Lowest/Lower/Low/Unison/High/"
        "Higher/Highest. These sources publish no numeric ranges/defaults, exact "
        "algorithm, chord-tracking quality, polyphony, DSP, or latency. The Prime "
        "signal-path article describes separate vocal and guitar inputs; the "
        "clocking relationship of independent devices is not specified."
    ),
    "project_controls": (
        "Project-authored mode uses one synchronized stereo stream: left is the "
        "vocal program and right is a monophonic guitar/root guide; Learn selects "
        "the scale key from the right while the existing monophonic vocal tracker "
        "continues on the left. Program/manual-key mode remains the default. "
        "Browser/WASM requires stereo loaded/live input; Windows requires a "
        "single stereo WASAPI endpoint. Separate device clocks and guitar chord "
        "extraction are unsupported. Existing shifter and project controls are "
        "reused; guide history is 4,096 float samples (16,384 B). Native/WASM "
        "harmonizer state is 745,416/740,452 B. Windows reuses 512 B detector "
        "scratch; browser reuses 32,768 B chain scratch. No added fixed audio "
        "latency or process allocation. No Prime algorithm/settings/DSP/sound "
        "parity is claimed."
    ),
    "verification": {
        "native": (
            "make -s test-fractal-diatonic-harmonizer passes guide/program "
            "separation, C4 and low-C2 key learning, silent and invalid guide "
            "hold behavior, manual-key override, reset confirmation, conservative "
            "response bounds, and zero processing allocations. A preceding broad "
            "make -s test run before this guide-only CTest was registered passed "
            "168/169 CTests; its sole miss was the unrelated existing Tesselator "
            "WASAPI timing guard under heavy host contention. The newly registered "
            "guide-only CTest passes independently."
        ),
        "browser": (
            "make -s web-test-fractal-diatonic-harmonizer passes HeadlessChrome "
            "151 through the normal Play route, using the existing local stereo "
            "Guitar-TECHS DI with a synchronized C4 guide. Four active captures "
            "pass; guided-versus-default-key RMS change was 0.0216202 in the first "
            "recorded run and 0.0037880 on repeat; the repeat peak is 0.0902615. "
            "The guide is 261.625565 Hz. Capture timing affects this route smoke, "
            "so it verifies signal routing, not listening quality. Active WASM state "
            "is 740,452 B."
        ),
        "windows": (
            "make -s test-windows-fractal-diatonic-guide passes CLI route/default "
            "parsing, stereo-only validation, shared-DSP equivalence, synthetic "
            "vocal/root guide fixture across 188 callbacks, and zero callback "
            "allocations. Two 188-callback runs report mean/p95 782.844/868.434 "
            "microseconds (29.36/32.57%) and 814.326/1,749.287 microseconds "
            "(30.54/65.60% of the 2.667 ms budget), showing heavy host scheduling "
            "contention. Processor object is 6,688 B, harmonizer state 745,416 B, "
            "and reused guide scratch 512 B. make -s windows-cross-build passes "
            "111 MinGW targets. Physical Windows endpoint playback remains untested."
        ),
        "performance": (
            "Guide-to-key response bound, including tracker windows, confirmation, "
            "and the existing 256-sample shifter latency, is 1,024 samples "
            "(21.333 ms) for the tested C4 guide and 1,664 samples (34.667 ms) for "
            "the tested low C2 guide. The heavily contended paired native benchmark "
            "reported midrange p50 15.854% unguided / 18.535% guided (+2.681 points) "
            "and low-guide p50 17.355% / 24.752% (+7.397 points) of the 2.667 ms "
            "budget. p95 ordering varied: 47.222/27.019% midrange and 25.584/32.577% "
            "low; 2/5,000 misses unguided midrange and 1/5,000 guided low. Scheduling "
            "noise prevents a stable incremental CPU estimate; target-device "
            "headroom remains unknown."
        ),
        "documentation": (
            "Prime source limits and routing are recorded in brand/HEADRUSH.md; "
            "the comparison, VOC-02 checklist row, and LATENCY_AND_QUALITY.md are "
            "synchronized. Full documentation/research validation and git diff "
            "checks are run before the ledger is applied."
        ),
    },
    "remaining": [
        "Exact Prime Vocal Harmony model algorithm, numeric controls/defaults, chord behavior, polyphony, DSP, and latency remain undocumented or unverified; no device firmware is known.",
        "The project guide accepts a monophonic guitar/root note and does not decode guitar chords.",
        "Separate independently clocked capture devices are unsupported; physical Windows endpoint playback and human listening remain manual.",
        "Sustained Android/Linux/Windows target-device timing and physical Prime comparison remain manual.",
    ],
    "official_sources": SOURCES,
    "official_source": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "This project-authored route splits one synchronized stereo stream and "
        "uses a monophonic guitar note only to select a scale key. It does not "
        "implement or claim Prime's separate-device routing, guitar chord "
        "tracking, algorithm, model controls, firmware behavior, DSP, latency, "
        "or sound. Prime's v5.2 model table and installed firmware remain unknown. "
        "Picker membership and active model count are unchanged."
    ),
}


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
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
    if len(state["completed_checkpoints"]) != 197:
        raise ValueError("completed checkpoint count changed; inspect before applying")
    if len(state["active_goal_checkpoints"]) != 80:
        raise ValueError("active goal checkpoint count changed; inspect before applying")
    if len(state["next_research"]) != 19:
        raise ValueError("independent research queue changed; inspect before applying")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["status"] = (
        f"Feature/documentation commit {head} is verified on origin/main at zero "
        "ahead/behind. Focused native, browser/WASM local-guitar Play, Windows "
        "processor, and MinGW checks pass; broad native run had one unrelated "
        "Tesselator timing miss under heavy host contention. Manual and source "
        "limits remain recorded."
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
    next_feature = (
        "The synchronized Prime vocal-program/guitar-root guide route is "
        "implemented and automated-tested. Continue the exact-source six-model "
        "gap audit with the next documented, independently useful effect/control; "
        "keep Prime's unavailable model table, chord behavior, DSP, and latency "
        "unknown. Preserve the independent expression-volume, footswitch-display, "
        "and general research queues."
    )
    for cursor_name in ("continuation_cursor", "capability_audit_cursor"):
        cursor = result.get(cursor_name)
        if isinstance(cursor, dict):
            cursor["next_device"] = "HeadRush Prime"
            cursor["next_feature"] = next_feature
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
        upstream = git_text("rev-parse", "origin/main")
        if head != upstream:
            raise ValueError("HEAD must equal freshly fetched origin/main before apply")
        if git_text("status", "--porcelain", "--", "research-state.json"):
            raise ValueError("research-state.json already has local changes")
    result = updated_state(state, head)
    print(f"Checkpoint: {NAME} (Pitch picker index 115)")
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
        prefix=".research-state-", suffix=".tmp", delete=False
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)
    print("Updated current/latest/previous state, both checkpoint histories, and both audit cursors.")
    print("All prior records and the independent research queue were preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
