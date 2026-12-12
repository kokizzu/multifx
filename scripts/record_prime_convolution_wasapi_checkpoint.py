#!/usr/bin/env python3
"""Record the bounded Windows live-host Convolution Reverb checkpoint."""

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
DATE = "2026-12-13"
NAME = "HeadRush Prime C-Verb — bounded Windows live WASAPI Convolution Reverb"
EXPECTED_CURRENT = "HeadRush Prime C-Verb — browser-only bounded Ogg Opus IR import"
EXPECTED_NEXT = (
    "Measure whether live Windows WASAPI Convolution Reverb can meet the callback deadline "
    "and memory limits at 48 kHz stereo. Verify the current maximum-length IR path, callback "
    "allocation behavior, and focused host timing; implement a live route only if the measured "
    "design is safe, otherwise record the exact limitation. Do not claim physical endpoint "
    "support without playback verification."
)
NEXT_FEATURE = (
    "Continue the HeadRush Prime source-backed in-chain effect gap audit from the exact-model "
    "v5.2.0 documentation. Keep undocumented Up Tune ranges, defaults, tracking, latency, and "
    "DSP explicitly unknown; implement only a separately verified feature with focused native, "
    "browser/local-guitar, Windows, and resource tests. Physical Windows playback of C-Verb "
    "remains a manual check."
)


def checkpoint(feature_head: str) -> dict:
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "HeadRush Prime C-Verb, based on the v5.0.0 User Guide; the current v5.2.0 "
            "notes list no C-Verb change, and installed hardware firmware is unknown."
        ),
        "feature": (
            "Expose the existing project Convolution Reverb through the Windows live WASAPI "
            "host with a measured two-second IR and 48 kHz endpoint bound."
        ),
        "category": "Reverb",
        "picker_index": 58,
        "display_number": None,
        "documented_controls": (
            "The exact-model Prime v5.0.0 User Guide §4.4.2 / printed p. 25 documents C-Verb "
            "WAV/AIF/OPUS files, first-two-channel handling for multichannel IRs, one instance "
            "per rig, a 10-second limit, and CPU use dependent on IR length. The v5.2.0 update "
            "notes checked 2026-12-12 list no C-Verb change. The guide does not specify the "
            "container mapping family or multichannel downmix."
        ),
        "project_controls": (
            "The Windows host loads local WAV or uncompressed AIFF/AIF IRs up to two seconds "
            "and rejects endpoint rates above 48 kHz. The measured 10-second stereo profile "
            "used 15,888,856 B and missed the 2.666667 ms callback deadline twice in 20,000 "
            "calls. At the supported two-second 48 kHz stereo maximum, the dense IR state is "
            "3,565,080 B. Ogg Opus remains browser-only."
        ),
        "status": (
            f"Implementation and documentation commit {feature_head} is verified on upstream "
            "origin/main. Focused WASAPI parser/processor tests, local prerecorded-guitar "
            "signal-difference check, MinGW cross-build, native convolver tests, offline CLI, "
            "docs, and research verification pass. Physical endpoint playback and listening "
            "remain open."
        ),
        "verification": {
            "wasapi": (
                "make -s test-windows-convolution-reverb and make -s test-windows-host pass. "
                "The focused route test verifies option parsing, WAV/AIFF bounds, 96 kHz "
                "endpoint rejection, zero-frame impulse response, local 48,000-frame "
                "Guitar-TECHS fixture output difference RMS 0.01360366, and zero callback "
                "allocations. This is processor coverage, not physical endpoint playback."
            ),
            "benchmark": (
                "Four Linux Release runs on Ryzen 9 5950X at 48 kHz stereo/128 frames, "
                "3,000 warm-up plus 20,000 measured callbacks each: p95 3.3439%, 3.0905%, "
                "3.1163%, and 2.9408%; maximum 83.5459%, 69.6368%, 72.0091%, and 66.5268%; "
                "all had 0/20,000 deadline misses and zero callback allocations. These are "
                "processor-call measurements, not a Windows real-time guarantee."
            ),
            "windows_build": "make -s windows-cross-build passes the MinGW live-host build.",
            "core": (
                "make -s test-convolution-reverb and make -s test-convolution-reverb-cli pass."
            ),
            "documentation": (
                "make -s test-docs, make -s research-verify, jq empty research-state.json, "
                "and git diff --check pass."
            ),
        },
        "source_urls": [
            "https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf",
            "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf",
            "https://learn.microsoft.com/en-us/windows/win32/medfound/supported-media-formats-in-media-foundation",
            "https://github.com/kokizzu/multifx/blob/main/LATENCY_AND_QUALITY.md",
            "https://github.com/kokizzu/multifx/blob/main/IMPLEMENTATION_CHECKLIST.md",
        ],
        "qualification": (
            "This is a project-authored Windows host bound selected from measured desktop "
            "processor timing and memory, not a Prime limit or a target-device guarantee. "
            "The benchmark does not include COM/device scheduling or prove that every Windows "
            "endpoint is stable. Physical WASAPI playback and listening remain manual. Windows "
            "Opus decoding is not implemented; no codec dependency was added."
        ),
    }


def replace_record(records: list, value: dict) -> None:
    for index, item in enumerate(records):
        if isinstance(item, dict) and item.get("name") == value["name"]:
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def published_head() -> str:
    branch = subprocess.run(
        ["git", "branch", "--show-current"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    upstream = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    if branch != "main" or head != upstream:
        raise ValueError("apply requires published main to equal freshly fetched origin/main")
    return head


def update_state(state: dict, feature_head: str) -> dict:
    if state.get("current_checkpoint", {}).get("name") == NAME:
        return copy.deepcopy(state)
    current = state.get("current_checkpoint")
    cursor = state.get("continuation_cursor", {})
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError("current checkpoint changed; inspect research-state.json before advancing")
    if cursor.get("next_feature") != EXPECTED_NEXT:
        raise ValueError("continuation cursor changed; preserve it and review before advancing")
    completed = state.get("completed_checkpoints")
    active = state.get("active_goal_checkpoints")
    if not isinstance(completed, list) or not isinstance(active, list):
        raise ValueError("checkpoint history members must remain lists")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    if not any(
        isinstance(item, dict) and item.get("name") == previous.get("name")
        for item in result["completed_checkpoints"]
    ):
        result["completed_checkpoints"].append(copy.deepcopy(previous))

    item = checkpoint(feature_head)
    replace_record(result["completed_checkpoints"], item)
    replace_record(result["active_goal_checkpoints"], item)
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = feature_head
    result["current_checkpoint"] = {
        key: item[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(item)
    result["continuation_cursor"]["next_device"] = "HeadRush Prime"
    result["continuation_cursor"]["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"]["qualification"] = (
        "Windows live C-Verb accepts WAV or uncompressed AIFF/AIF up to two seconds at "
        "endpoint rates up to 48 kHz. The ten-second profile exceeded the callback deadline "
        "in two of 20,000 measured calls; four repeated two-second runs had no misses or "
        "callback allocations. This is Linux processor timing, not physical Windows endpoint "
        "verification. Preserve the independent expression-volume, footswitch-display, "
        "general-research, capability-audit, and manual-check queues."
    )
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
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()
    )
    already_current = state.get("current_checkpoint", {}).get("name") == NAME
    result = update_state(state, feature_head)
    print(f"Checkpoint: {NAME}")
    print(f"Feature implementation commit: {feature_head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active-goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print(f"Queued research items preserved: {len(result['next_research'])}")
    if already_current:
        print("Already current; research-state.json unchanged")
        return 0
    if mode == "plan":
        print("Plan only; research-state.json unchanged. Apply after the implementation is pushed.")
        return 0

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)
    print("Recorded the published checkpoint and advanced only the flagship-effects cursor.")
    print("Independent research, capability, expression-volume, and display queues remain unchanged.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
