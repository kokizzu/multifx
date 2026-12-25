#!/usr/bin/env python3
"""Record the published Bass Attack Softener offline CLI checkpoint."""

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
NAME = "Zoom B1on Defret role neighbor — Bass Attack Softener offline CLI"
PREVIOUS_NAME = "Zoom B1on Defret role neighbor — Bass Attack Softener browser persistence"
IMPLEMENTATION_COMMIT = "10d90fa607f7b7159bcdcccadbe7796a488798f9"
NEXT_FEATURE = (
    "Add Bass Attack Softener to the Windows WASAPI live host with bounded controls, "
    "compatibility and rejection tests, no-gap effect switching, callback memory/latency/"
    "CPU measurement, MinGW cross-build, and effect-specific Wine validation. Then continue "
    "the independent Bomber role candidate and remaining eligible source-backed gaps; keep "
    "recorded-bass suitability, human listening, physical endpoint playback, and sustained "
    "target-device timing manual."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "offline render CLI control path",
    "source_revision": {
        "implementation": f"kokizzu/multifx commit {IMPLEMENTATION_COMMIT}",
        "shared_effect": "Bass Attack Softener effect-version 1; six project-defined finite controls and disabled stage default.",
        "external_qualification": "The project-authored controls are not Zoom B1on Defret settings, DSP, defaults, or sound parity.",
    },
    "feature": (
        "Expose the existing Bass Attack Softener in the offline render CLI, with a "
        "disabled-by-default route, all six bounded controls, and explicit invalid-range "
        "rejection. Reuse the existing shared Float32 effect chain and endpoint conversion."
    ),
    "project_controls": (
        "Sensitivity 1.5x (0.25–4), Attack Softening 45% (0–100%), Tone 4,500 Hz "
        "(800–18,000 Hz subject to sample-rate cap), Mix 50%, Level 0 dB (−24…+12 dB), "
        "and Smoothing 10 ms (0–100 ms)."
    ),
    "verification": {
        "automated": (
            "make -s test-bass-attack-softener passes native and offline CLI CTests 1/1 each. "
            "The CLI case verifies default bypass, all six lower/upper endpoint pairs, "
            "finite output and preserved frame count, audible processing on a deterministic "
            "synthetic bass-like transient, exact zero-Mix dry identity, and rejection of "
            "each control just outside its project range."
        ),
        "audio_scope": (
            "The CLI test signal is synthetic and bass-like; it verifies command routing and "
            "does not establish real-bass suitability, fretless behavior, or correspondence "
            "to Zoom Defret."
        ),
        "resources": (
            "The CLI constructs the existing 128 B native effect state and changes no DSP. "
            "Previously measured processor evidence remains 0 fixed latency, 0 process "
            "allocations, and default/maximum median p95 of 0.109/0.110% of a 2.666667 ms "
            "48 kHz stereo/128-frame callback budget; those three-run measurements were "
            "contended-host diagnostics and are not target-device estimates."
        ),
        "windows_evidence": (
            "Previously recorded preset/FIR Wine checks do not exercise this effect. "
            "No Bass Attack Softener-specific Windows or Wine result is recorded yet."
        ),
        "documentation": (
            "make -s test-docs verifies 325 source requirements / 354 tracked rows; "
            "git diff --check passes."
        ),
        "publication": f"Offline render CLI controls and tests are published in {IMPLEMENTATION_COMMIT} on main.",
    },
    "remaining": [
        "Windows WASAPI live-host controls, migration/compatibility, no-gap switching, MinGW build, and effect-specific Wine validation remain open.",
        "A suitable recorded-bass fixture and human listening remain unavailable; the synthetic CLI signal is not bass evidence.",
        "Physical Windows, Android, and Linux endpoint playback and sustained target-device timing remain manual.",
    ],
    "qualification": (
        "This is the offline CLI route for a project-authored transient/tone processor, not "
        "a verified bass-specific, fretless, or Zoom Defret sound result. The CLI integration "
        "adds no effect stage to the shared processing chain unless explicitly selected."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Six bounded offline CLI controls and their default/range/audio acceptance checks "
        "are published and automated-tested. Windows live hosting and bass-specific "
        "evidence remain open."
    ),
}

ACTIVE_RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "Bass Attack Softener offline CLI control path",
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "The six-control offline CLI is published and passes default-bypass, endpoint, "
        "zero-Mix, finite-output, frame-count, and range-rejection tests. Windows host "
        "integration and bass-specific evidence remain open."
    ),
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Bass Attack Softener offline CLI",
    "status": (
        "Six bounded offline CLI controls are published and automated-tested; Windows "
        "live-host integration, bass-specific evidence, and manual device checks remain open."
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
            raise ValueError("existing offline CLI checkpoint differs; inspect before replacing")
        return result

    previous = copy.deepcopy(result.get("current_checkpoint"))
    previous_audit = result.get("latest_audit")
    if not isinstance(previous, dict) or previous.get("name") != PREVIOUS_NAME:
        raise ValueError("expected the published Bass Attack Softener browser checkpoint")
    if not isinstance(previous_audit, dict) or previous_audit.get("name") != PREVIOUS_NAME:
        raise ValueError("latest_audit no longer matches the expected browser checkpoint")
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
            prefix=".research-state-bass-attack-cli-", suffix=".tmp", delete=False,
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
    print("Verified offline CLI checkpoint, independent cursors, and JSON round-trip (7 checks).")


def main(action: str) -> None:
    base, base_text = published_base()
    expected = updated_state(base)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current = json.loads(current_text)
    if action == "plan":
        print(
            f"Bass Attack Softener offline CLI checkpoint: completed "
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
            f"Recorded offline CLI checkpoint: completed={len(expected['completed_checkpoints'])}, "
            f"active={len(expected['active_goal_checkpoints'])}, queued=19."
        )
        return
    if action == "verify":
        validate_state(current)
        if current != expected:
            raise ValueError("offline CLI checkpoint or continuation cursor is missing/inconsistent")
        print(
            f"Verified Bass Attack Softener offline CLI checkpoint: "
            f"completed={len(current['completed_checkpoints'])}, "
            f"active={len(current['active_goal_checkpoints'])}, queued=19."
        )
        return
    raise ValueError("usage: plan | test | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_bass_attack_softener_cli_checkpoint.py plan|test|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
