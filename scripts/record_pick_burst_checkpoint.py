#!/usr/bin/env python3
"""Record the published Pick Burst implementation and research checkpoint."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from record_zoom_b1on_role_crosswalk_checkpoint import (
    insert_record,
    replace_top_level_value,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-25"
NAME = "Zoom B1on Bomber role neighbor — project-authored Pick Burst"
IMPLEMENTATION_COMMIT = "bdf899a622249ba43d2de4fa194813efa91479ed"
NEXT_FEATURE = (
    "Continue the remaining eligible exact-source-supported ToneGrid effect gaps "
    "from IMPLEMENTATION_CHECKLIST.md. Require a checked exact source and an "
    "independently defined project-authored sound model before implementation. "
    "Preserve the independent 19-item research queue, expression-volume and "
    "footswitch-display queues, and flagship capability cursor; do not infer Zoom "
    "Bomber pattern parity from undocumented labels."
)


RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Special / pick-triggered one-shot role neighbor",
    "source_revision": {
        "document": "Zoom Effect Types and Parameters, 25-page PDF, © 2014; checked 2026-12-25.",
        "firmware": "The PDF has no firmware-release identifier and does not establish firmware installed on a unit.",
        "url": "https://zoomcorp.com/media/documents/E_B1on_B1Xon_FX-list_100.pdf",
        "printed_page": 17,
    },
    "feature": (
        "Add the disabled-by-default, project-authored Pick Burst effect at Special "
        "picker ID 167 / display 168 as a bounded functional neighbor to the listed "
        "Zoom B1on Bomber pick-trigger role."
    ),
    "project_controls": (
        "Threshold -24 dBFS (-48..-6); Decay 260 ms (80..1200); Power 35% (0..100); "
        "Tone 3000 Hz (300..12000, capped at 0.45 x sample rate); Mix 20% (0..100); "
        "Level -6 dB (-24..+12). A linked mono/stereo peak threshold starts one "
        "centered filtered-noise burst. Rearming requires 12 ms below 35% of threshold."
    ),
    "verification": {
        "native_and_cli": (
            "make -s test-pick-burst passes native CTest and offline CLI CTest. "
            "Coverage includes disabled default, trigger response, all six parameter "
            "endpoint pairs, zero-Mix dry identity, bounds rejection, deterministic "
            "reset, linked stereo trigger, finite output, and zero process allocations."
        ),
        "preset_and_browser": (
            "Native schema-v12 preset document/graph tests pass; schema-v11 documents "
            "without Pick Burst migrate without fabricated state, and v11 payloads "
            "containing Pick Burst reject. Browser scene schema v23, native preset v12 "
            "local copies, portable shares, and sanitized diagnostics pass. HeadlessChrome "
            "151 Play on the repository-local Guitar-TECHS stereo DI reports 76 B active "
            "WASM state, zero added latency, and zero callback processing allocations. "
            "Enable/bypass apply at frame 16384 with zero silent audible blocks and no "
            "AudioWorklet restart; zero Mix is identical and bypass differs only by "
            "7.06e-14 peak roundoff."
        ),
        "windows": (
            "make -s test-windows-pick-burst passes the post-schema-update MinGW build "
            "and focused test under Wine. It reports 80 B effect state, zero fixed-latency "
            "frames, and 2.453 us mean per 128-frame callback (0.09199% of a 48 kHz "
            "stereo callback budget). Wine is not physical Windows endpoint timing."
        ),
        "performance_and_memory": (
            "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo/128 frames, 3000 warm-up and "
            "20000 measured callbacks/profile. Default p50/p95/p99/p99.9/max is "
            "0.053/0.070/0.098/0.398/14.762%; maximum controls are "
            "0.061/0.064/0.065/0.284/1.256% of the 2.667 ms budget. Both profiles use "
            "80 B state, 0 callback allocations, and 0/20000 deadline misses. Host load "
            "was 34.07/31.45/28.30; the maximum is scheduler-contended diagnostic data, "
            "not a target-device estimate."
        ),
        "repository": (
            "make -s test-localization passes 16/16 with 83 visible descriptor controls "
            "and 57 unique parameter labels. effect-descriptor-manifest-verify confirms "
            "15 native descriptors; make -s test-docs verifies 325 source requirements / "
            "354 rows. research-verify passes before this ledger append at 461 completed / "
            "19 queued. JSON and git diff --check pass."
        ),
        "publication": f"Implementation {IMPLEMENTATION_COMMIT} is published on upstream main.",
    },
    "remaining": [
        "Human listening, physical Windows/Android/Linux playback, and sustained target-device timing remain manual.",
        "The checked Zoom PDF does not define Bomber's four named pattern sounds, trigger envelope, waveforms, or exact timing; no vendor sound/DSP/settings parity is claimed.",
    ],
    "qualification": (
        "Pick Burst is an independently authored linked-peak-triggered filtered-noise "
        "one-shot, not a reconstruction of Zoom HndGn / Arm / Bomb / Thndr. Its ranges, "
        "defaults, behavior, DSP, latency, and memory are project values. The repository "
        "local guitar DI verifies routing/trigger behavior, not physical pickup quality "
        "or human listening."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Published and verified on upstream main. Native, offline CLI, preset/scene/share, "
        "browser Play/continuity, localization, descriptor, MinGW, and Wine checks pass. "
        "Only listening and physical/device timing checks remain for this effect; the "
        "source's Bomber sounds are undocumented."
    ),
}

ACTIVE_RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "Zoom B1on Bomber role neighbor / Pick Burst",
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": "Project-authored one-shot is published and automated desktop checks pass; source-limited Bomber parity and physical listening remain open.",
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Project-authored Special effect / Pick Burst",
    "status": "Native, browser/WASM, offline, MinGW, and Wine checks pass. Continue the remaining exact-source-supported effect gaps; only manual listening and physical/device checks remain for Pick Burst.",
}

PREVIOUS_NAME = "Zoom B1on Defret role neighbor — Bass Attack Softener Windows live host"


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def validate_state(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("research state belongs to a different repository")
    if state.get("primary_branch") != "main":
        raise ValueError("research state no longer records main as primary")
    if not isinstance(state.get("completed_checkpoints"), list):
        raise ValueError("completed_checkpoints must remain a list")
    if not isinstance(state.get("active_goal_checkpoints"), list):
        raise ValueError("active_goal_checkpoints must remain a list")
    if not isinstance(state.get("next_research"), list) or len(state["next_research"]) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def matching(records: list[object]) -> list[dict[str, object]]:
    return [
        item for item in records
        if isinstance(item, dict) and item.get("name") == NAME and item.get("date") == DATE
    ]


def updated_state(base: dict[str, object]) -> dict[str, object]:
    validate_state(base)
    result = copy.deepcopy(base)
    completed = result["completed_checkpoints"]
    active = result["active_goal_checkpoints"]
    assert isinstance(completed, list) and isinstance(active, list)
    existing = matching(completed)
    active_existing = matching(active)
    if existing or active_existing:
        if existing != [RECORD] or active_existing != [ACTIVE_RECORD]:
            raise ValueError("existing Pick Burst checkpoint differs; inspect before replacing")
        return result

    previous = copy.deepcopy(result.get("current_checkpoint"))
    previous_audit = result.get("latest_audit")
    if not isinstance(previous, dict) or previous.get("name") != PREVIOUS_NAME:
        raise ValueError("expected the published Bass Attack Softener Windows checkpoint")
    if not isinstance(previous_audit, dict) or previous_audit.get("name") != PREVIOUS_NAME:
        raise ValueError("latest_audit no longer matches the Bass Attack Softener checkpoint")
    previous_commit = previous_audit.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("previous audit has no implementation commit")

    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = previous_commit
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"] = cursor
    completed.insert(0, copy.deepcopy(RECORD))
    active.insert(0, copy.deepcopy(ACTIVE_RECORD))
    result["updated"] = DATE
    validate_state(result)
    return result


def published_base() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, head],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    base_text = subprocess.run(
        ["git", "show", f"{IMPLEMENTATION_COMMIT}:research-state.json"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(base_text), base_text


def render_state_text(base_text: str, updated: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", ACTIVE_RECORD)
    for key in (
        "previous_checkpoint_commit", "latest_audit", "previous_checkpoint",
        "current_checkpoint", "continuation_cursor", "updated",
    ):
        text = replace_top_level_value(text, key, updated[key])
    if json.loads(text) != updated:
        raise ValueError("format-preserving ledger update differs from planned JSON")
    return text


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-pick-burst-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def run_tests(base: dict[str, object], base_text: str) -> None:
    updated = updated_state(base)
    if len(updated["completed_checkpoints"]) != len(base["completed_checkpoints"]) + 1:
        raise ValueError("checkpoint test: completed count did not increment once")
    if len(updated["active_goal_checkpoints"]) != len(base["active_goal_checkpoints"]) + 1:
        raise ValueError("checkpoint test: active count did not increment once")
    if updated["next_research"] != base["next_research"]:
        raise ValueError("checkpoint test: independent research queue changed")
    if updated["capability_audit_cursor"] != base["capability_audit_cursor"]:
        raise ValueError("checkpoint test: independent capability cursor changed")
    expected_cursor = copy.deepcopy(base["continuation_cursor"])
    expected_cursor["next_feature"] = NEXT_FEATURE
    if updated["continuation_cursor"] != expected_cursor:
        raise ValueError("checkpoint test: continuation cursor changed outside next_feature")
    if json.loads(render_state_text(base_text, updated)) != updated:
        raise ValueError("checkpoint test: rendered ledger differs from planned state")
    if updated_state(updated) != updated:
        raise ValueError("checkpoint test: replay is not idempotent")
    print("Verified Pick Burst checkpoint, independent cursors, and JSON round-trip (7 checks).")


def main(action: str) -> None:
    base, base_text = published_base()
    expected = updated_state(base)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current = json.loads(current_text)
    if action == "plan":
        print(
            f"Pick Burst checkpoint: completed {len(base['completed_checkpoints'])} -> "
            f"{len(expected['completed_checkpoints'])}; active "
            f"{len(base['active_goal_checkpoints'])} -> "
            f"{len(expected['active_goal_checkpoints'])}; independent queue remains 19."
        )
        return
    if action == "test":
        run_tests(base, base_text)
        return
    if action == "apply":
        if current != base and current != expected:
            raise ValueError("research-state.json has unrelated changes; inspect before applying")
        rendered = render_state_text(base_text, expected)
        if current_text != rendered:
            write_atomic(rendered)
        print(
            f"Recorded Pick Burst checkpoint: completed={len(expected['completed_checkpoints'])}, "
            f"active={len(expected['active_goal_checkpoints'])}, queued=19."
        )
        return
    if action == "verify":
        validate_state(current)
        if current != expected:
            raise ValueError("Pick Burst checkpoint or continuation cursor is missing/inconsistent")
        print(
            f"Verified Pick Burst checkpoint: completed={len(current['completed_checkpoints'])}, "
            f"active={len(current['active_goal_checkpoints'])}, queued=19."
        )
        return
    raise ValueError("usage: plan | test | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_pick_burst_checkpoint.py plan|test|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
