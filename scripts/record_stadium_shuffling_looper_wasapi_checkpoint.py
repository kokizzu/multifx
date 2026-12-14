#!/usr/bin/env python3
"""Record the published Stadium Shuffling Looper Windows-host checkpoint."""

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
DATE = "2026-12-15"
NAME = "Line 6 Helix Stadium Shuffling Looper — Windows WASAPI live-host route"
EXPECTED_CURRENT = "HeadRush Prime Drum Machine hold-to-mute — project-authored control"
NEXT_FEATURE = (
    "Continue the source-backed flagship-effects audit one independent feature at a time. "
    "The exact Stadium 3 OSC Synth parameter view remains blocked; do not infer its controls "
    "from the model name, 3 Note Generator, or 4 OSC Generator. Select the next effect whose "
    "exact-model source supports useful implementation, and preserve the separate XR1, "
    "Fractal, expression-volume, footswitch-display, capability, and general-research queues."
)


def checkpoint(feature_head: str) -> dict:
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "Line 6 Helix Stadium XL; the live Looper manual selector offers v1.4 Rev D, "
            "v1.3 Rev B, and v1.2. The manual cover/footer and hardware release notes use "
            "additional revision labels; installed device firmware is unknown."
        ),
        "feature": (
            "Expose the existing project-authored Shuffling Looper at Loop & performance "
            "ID 65 through the Windows WASAPI live host; no picker row or active-model "
            "membership change."
        ),
        "category": "Loop & performance",
        "picker_index": 65,
        "display_number": 66,
        "documented_controls": (
            "The current Stadium Looper manual names Slices, SeqLength, Shuffle, Pitch, "
            "Reverse, Repeat, Smoothing, Seq Drift, Playback, Low Cut, High Cut, and "
            "Interval 1/2. It documents the Shuffling Looper's 60-second mono / 30-second "
            "stereo full-speed capacity, one Looper block per preset, volatile loop data, "
            "and no half-speed Shuffling mode. Many model-specific bounds/defaults remain "
            "unpublished; manual revision labels do not establish installed firmware."
        ),
        "project_controls": (
            "The disabled-by-default Windows route uses explicit project commands: R Record, "
            "E Finish recording + Play, P Play, Z Randomize, S Stop, C Clear. They do not "
            "reproduce Stadium's single-switch gestures. Existing project parameters are "
            "bounded at startup. The four-second stereo loop is preallocated before audio "
            "callbacks; a single lock-free command slot rejects overlapping requests. "
            "At 48 kHz stereo state is 1,537,488 B; algorithmic latency is zero frames; "
            "callbacks allocate nothing."
        ),
        "implementation_commit": feature_head,
        "status": (
            f"Implementation/docs commit {feature_head} is verified on origin/main at zero "
            "ahead/behind. Focused portable WASAPI tests, the 9-test Windows-host group, "
            "MinGW build, documentation validation, and research verification pass. "
            "Physical endpoint playback and listening remain manual."
        ),
        "verification": {
            "focused_wasapi": (
                "make -s test-windows-shuffling-looper passes 1/1 using one second of the "
                "existing local prerecorded Guitar-TECHS DI. Coverage includes defaults, "
                "all startup parameters, invalid bounds/NaN/wrong route, rejection above "
                "96 kHz, lock-free command behavior, record, sliced playback, randomize, "
                "stop, replay, clear, stable 1,537,488 B state, and zero callback allocations."
            ),
            "host_group": "make -s test-windows-host passes 9/9 CTests.",
            "mingw": "make -s windows-cross-build compiles the Windows host and test executable.",
            "resources": (
                "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo/128 frames (2.667 ms), "
                "three runs of 2,000 callbacks against the peak-limiter baseline. Active "
                "p95 was 0.0776%, 0.1823%, and 0.0814% of budget; median active p95 0.0814%, "
                "median incremental p95 0.0551%; zero callback allocations. The 0.1823% run "
                "is retained as a load-sensitive outlier. These processor-call measurements "
                "do not establish Windows endpoint scheduling or device performance."
            ),
            "documentation": (
                "make -s test-docs verifies 326 source requirements and 353 tracked rows; "
                "make -s research-verify, jq empty research-state.json, and git diff --check "
                "pass. The requested brand-sort-test target is absent from this checkout's "
                "Makefiles."
            ),
        },
        "remaining": [
            "Physical Windows WASAPI endpoint playback and human listening.",
            "Physical Stadium comparison, installed firmware confirmation, and sustained device timing.",
            "Exact Stadium model-specific Shuffling numeric defaults/bounds and hardware control parity remain unknown.",
        ],
        "official_sources": [
            {
                "title": "Helix Stadium live Looper manual",
                "url": "https://manuals.line6.com/en/helix-stadium/live/looper-block",
                "revision": (
                    "Selector offers v1.4 Rev D / v1.3 Rev B / v1.2; checked 2026-12-13. "
                    "The manual documents capacities, block constraints, named controls, "
                    "and volatile loop data; many Shuffling model bounds/defaults are absent."
                ),
            },
            {
                "title": "Helix Stadium effects manual",
                "url": "https://manuals.line6.com/en/helix-stadium/live/effect-blocks",
                "revision": (
                    "Selector checked 2026-12-13. Common control roles do not establish "
                    "Shuffling model-specific numeric settings."
                ),
            },
            {
                "title": "Helix Stadium model catalogue",
                "url": "https://line6.com/helix-stadium-models/",
                "revision": "Checked 2026-12-13; Looper models are listed as hardware-only.",
            },
        ],
        "source_urls": [
            "https://manuals.line6.com/en/helix-stadium/live/looper-block",
            "https://manuals.line6.com/en/helix-stadium/live/effect-blocks",
            "https://line6.com/helix-stadium-models/",
        ],
        "qualification": (
            "This is project-authored host/control coverage on the existing ID 65, not "
            "Line 6 parameter, gesture, DSP, timing, or sound parity. Automated tests use "
            "the portable processor on Linux and MinGW compiles the Windows route; neither "
            "proves physical WASAPI endpoint playback."
        ),
    }


def replace_record(records: list, value: dict) -> None:
    for index, item in enumerate(records):
        if isinstance(item, dict) and item.get("name") == value["name"]:
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def update_state(state: dict, feature_head: str) -> dict:
    if state.get("current_checkpoint", {}).get("name") == NAME:
        return copy.deepcopy(state)
    current = state.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError("current research checkpoint changed; inspect before advancing")
    completed = state.get("completed_checkpoints")
    active = state.get("active_goal_checkpoints")
    cursor = state.get("continuation_cursor")
    if not isinstance(completed, list) or not isinstance(active, list):
        raise ValueError("checkpoint history members must remain lists")
    if not isinstance(cursor, dict):
        raise ValueError("continuation_cursor must remain an object")
    if not isinstance(state.get("next_research"), list):
        raise ValueError("independent next_research queue must remain a list")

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
    result["continuation_cursor"]["next_device"] = "Line 6 Helix Stadium XL"
    result["continuation_cursor"]["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"]["qualification"] = (
        "The Windows Shuffling Looper route is published as project-authored ID 65 coverage. "
        "The Stadium manual's selector/revision labels and installed device firmware remain "
        "separate. The exact 3 OSC Synth parameter table is still absent; do not infer its "
        "controls or note behavior. Continue with another exact-source-supported feature and "
        "preserve the independent 19-item research queue and capability/expression/display cursors."
    )
    return result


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


def is_ancestor(commit: str, head: str) -> bool:
    result = subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, head],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    return result.returncode == 0


def test_update() -> None:
    original = {
        "current_checkpoint": {"name": EXPECTED_CURRENT, "date": DATE},
        "completed_checkpoints": [],
        "active_goal_checkpoints": [],
        "continuation_cursor": {"next_device": "old", "next_feature": "old"},
        "capability_audit_cursor": {"next_device": "independent"},
        "next_research": [{"id": index} for index in range(19)],
        "constraints": ["preserve"],
        "updated": "2026-12-14",
    }
    head = "a" * 40
    updated = update_state(original, head)
    assert original["current_checkpoint"]["name"] == EXPECTED_CURRENT
    assert updated["current_checkpoint"]["name"] == NAME
    assert updated["latest_audit"]["implementation_commit"] == head
    assert updated["completed_checkpoints"][-1]["name"] == NAME
    assert updated["active_goal_checkpoints"][-1]["name"] == NAME
    assert updated["previous_checkpoint"]["name"] == EXPECTED_CURRENT
    assert updated["next_research"] == original["next_research"]
    assert updated["capability_audit_cursor"] == original["capability_audit_cursor"]
    assert updated["constraints"] == original["constraints"]
    assert update_state(updated, head) == updated


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify", "test"))
    mode = parser.parse_args().mode
    if mode == "test":
        test_update()
        print("Shuffling Looper WASAPI checkpoint recorder tests passed.")
        return 0

    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "apply" or mode == "verify":
        head = published_head()
    else:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()

    if mode == "verify":
        current = state.get("current_checkpoint", {})
        latest = state.get("latest_audit", {})
        implementation_commit = latest.get("implementation_commit")
        names = [
            item.get("name") for item in state.get("completed_checkpoints", [])
            if isinstance(item, dict)
        ]
        active_names = [
            item.get("name") for item in state.get("active_goal_checkpoints", [])
            if isinstance(item, dict)
        ]
        if (
            current.get("name") != NAME or
            latest.get("name") != NAME or
            not isinstance(implementation_commit, str) or
            state.get("previous_checkpoint_commit") != implementation_commit or
            not is_ancestor(implementation_commit, head) or
            NAME not in names or NAME not in active_names or
            len(state.get("next_research", [])) != 19
        ):
            raise ValueError("published checkpoint or preserved queue does not verify")
        print(
            f"Verified implementation {implementation_commit} is published in {head}; "
            "independent queue remains 19 items."
        )
        return 0

    already_current = state.get("current_checkpoint", {}).get("name") == NAME
    result = update_state(state, head)
    print(f"Checkpoint: {NAME}")
    print(f"Published implementation/docs commit: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Active-goal checkpoints: {len(result['active_goal_checkpoints'])}")
    print(f"Queued research items preserved: {len(result['next_research'])}")
    if already_current:
        print("Already current; research-state.json unchanged")
        return 0
    if mode == "plan":
        print("Plan only; research-state.json unchanged.")
        return 0

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)
    print("Updated checkpoint histories and flagship cursor; independent queues were preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
