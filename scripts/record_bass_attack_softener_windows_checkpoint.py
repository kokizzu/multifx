#!/usr/bin/env python3
"""Record the published Bass Attack Softener Windows live-host checkpoint."""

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
NAME = "Zoom B1on Defret role neighbor — Bass Attack Softener Windows live host"
PREVIOUS_NAME = "Zoom B1on Defret role neighbor — Bass Attack Softener offline CLI"
IMPLEMENTATION_COMMIT = "58ca3a8383c31c4f9007e35ddeebe6e4422e1eba"
NEXT_FEATURE = (
    "Implement and verify the project-authored Bomber-like pick-triggered one-shot "
    "burst as the next independent effect. Preserve immediate dry response, bounded "
    "voices and memory, deterministic reset, explicit onset/rearm behavior, and no-gap "
    "switching. Do not map Zoom's undocumented pattern labels to invented sounds or "
    "claim Bomber parity. Then continue every eligible exact-source-supported gap; "
    "keep recorded-bass suitability, human listening, physical endpoint playback, "
    "and sustained target-device timing manual."
)


RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Windows WASAPI live-host integration",
    "source_revision": {
        "implementation": f"kokizzu/multifx commit {IMPLEMENTATION_COMMIT}",
        "effect": "Bass Attack Softener effect-version 1; project-defined six-control processor.",
        "external_qualification": "The project-authored processor is not Zoom B1on Defret settings, DSP, defaults, or sound parity.",
    },
    "feature": (
        "Expose the project-authored Bass Attack Softener in the Windows WASAPI live "
        "host with six bounded startup controls, a disabled-by-default state, and "
        "allocation-free enable/bypass transitions through the existing shared Float32 chain."
    ),
    "project_controls": (
        "Sensitivity 1.5x (0.25–4), Attack Softening 45% (0–100%), Tone 4,500 Hz "
        "(800–18,000 Hz subject to sample-rate cap), Mix 50%, Level 0 dB (−24…+12 dB), "
        "and Smoothing 10 ms (0–100 ms). Startup is bypassed unless explicitly enabled."
    ),
    "verification": {
        "native_host": (
            "make -s test-windows-host passes all 9/9 focused native WASAPI host CTests. "
            "The Bass route uses the local prerecorded Guitar-TECHS stereo DI and checks "
            "default-off sample identity, finite audible processing, option bounds and "
            "rejection, zero callback allocations, and the first four 128-frame callback "
            "blocks immediately after enable and bypass; neither transition has a silent block."
        ),
        "mingw_and_wine": (
            "make -s test-windows-bass-attack-softener completes the MinGW cross-build and "
            "passes the focused effect-specific executable under Wine using an isolated "
            "temporary prefix. The first Wine invocation exited 53 before test output; "
            "statically linking MinGW runtime libraries into this test executable fixed "
            "the launch, and the next run passed. Wine is a portable test harness, not a "
            "physical WASAPI endpoint."
        ),
        "resources": (
            "The effect owns 128 B, reports 0 fixed latency frames, and performs 0 callback "
            "allocations. Two native 256-callback smoke means were 2.852 and 3.923 us, "
            "0.10696% and 0.14710% of a 2.666667 ms 48 kHz stereo/128-frame budget; the "
            "Wine smoke mean was 3.629 us, 0.13608%. These scheduler-sensitive host "
            "observations are not percentile profiles, Windows-device CPU measurements, "
            "or target-device estimates."
        ),
        "persistence": (
            "The Windows live host has no preset load/save path and adds no persisted state. "
            "Native preset schema v11 already validates and stores the six controls and "
            "disabled flag; its existing native document and graph tests remain the "
            "saved-state compatibility evidence."
        ),
        "audio_boundary": (
            "The host decodes the endpoint input once, processes the existing shared Float32 "
            "effect chain, and encodes the final output once. This route adds no per-effect "
            "ADC/DAC, PCM conversion, or audio buffer."
        ),
        "documentation": (
            "make -s test-docs verifies 325 source requirements / 354 tracked rows; "
            "make -s research-verify verifies 460 completed checkpoints / 19 queued items "
            "before this ledger update. research-state.json parses and git diff --check passes."
        ),
        "publication": f"Windows live-host implementation, focused Wine test, and resource notes are published in {IMPLEMENTATION_COMMIT} on main.",
    },
    "remaining": [
        "A suitable recorded-bass fixture and bass-specific response evidence remain unavailable; the existing Guitar-TECHS DI is used only for routing and continuity tests.",
        "Human listening, physical Windows/WASAPI and Android/Linux playback, and sustained target-device timing remain manual.",
    ],
    "qualification": (
        "This is a project-authored transient/tone processor route, not a verified bass-specific, "
        "fretless, or Zoom Defret sound result. Wine validates the Windows test executable "
        "without opening a physical audio device."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "The Windows live host, native 9/9 suite, MinGW build, and focused Wine acceptance "
        "case are published and pass. The 128 B effect state adds 0 fixed latency and "
        "0 callback allocations; host-only mean timing remains diagnostic. Recorded-bass "
        "suitability, human listening, and physical-device checks remain open."
    ),
}

ACTIVE_RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "Bass Attack Softener Windows WASAPI live host",
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Six bounded controls run through the Windows shared Float32 route, disabled by "
        "default. Native tests, MinGW cross-build, and effect-specific Wine checks pass; "
        "recorded-bass evidence and physical endpoint checks remain open."
    ),
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Bass Attack Softener Windows WASAPI live host",
    "status": (
        "Windows WASAPI live controls, no-gap transition checks, MinGW build, and focused "
        "Wine test are published. Continue with the independent Bomber-like effect; "
        "recorded-bass and physical-device checks remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def validate_state(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("research state belongs to a different repository")
    if state.get("primary_branch") != "main":
        raise ValueError("research state no longer records main as the primary branch")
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
            raise ValueError("existing Windows checkpoint differs; inspect before replacing")
        return result

    previous = copy.deepcopy(result.get("current_checkpoint"))
    previous_audit = result.get("latest_audit")
    if not isinstance(previous, dict) or previous.get("name") != PREVIOUS_NAME:
        raise ValueError("expected the published Bass Attack Softener offline CLI checkpoint")
    if not isinstance(previous_audit, dict) or previous_audit.get("name") != PREVIOUS_NAME:
        raise ValueError("latest_audit no longer matches the expected offline CLI checkpoint")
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
            prefix=".research-state-bass-attack-windows-", suffix=".tmp", delete=False,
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
    print("Verified Windows checkpoint, independent cursors, and JSON round-trip (7 checks).")


def main(action: str) -> None:
    base, base_text = published_base()
    expected = updated_state(base)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current = json.loads(current_text)
    if action == "plan":
        print(
            f"Bass Attack Softener Windows checkpoint: completed "
            f"{len(base['completed_checkpoints'])} -> {len(expected['completed_checkpoints'])}; "
            f"active {len(base['active_goal_checkpoints'])} -> "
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
            f"Recorded Windows checkpoint: completed={len(expected['completed_checkpoints'])}, "
            f"active={len(expected['active_goal_checkpoints'])}, queued=19."
        )
        return
    if action == "verify":
        validate_state(current)
        if current != expected:
            raise ValueError("Windows checkpoint or continuation cursor is missing/inconsistent")
        print(
            f"Verified Bass Attack Softener Windows checkpoint: "
            f"completed={len(current['completed_checkpoints'])}, "
            f"active={len(current['active_goal_checkpoints'])}, queued=19."
        )
        return
    raise ValueError("usage: plan | test | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_bass_attack_softener_windows_checkpoint.py plan|test|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
