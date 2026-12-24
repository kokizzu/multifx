#!/usr/bin/env python3
"""Record the published, project-authored Mono Guitar Synth PWM checkpoint."""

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
NAME = "Mono Guitar Synth project-authored PWM waveform"
IMPLEMENTATION_COMMIT = "9880fd9962623d03217433361149b5d8363df44c"
PREVIOUS_CHECKPOINT = "Zoom B1on/B1Xon TabletFX role crosswalk"
NEXT_FEATURE = (
    "Persist Mono Guitar Synth waveform and controls through browser scenes/shares "
    "and native preset graphs with migration and round-trip tests; then continue "
    "remaining eligible source-backed effect work. Keep physical playback, human "
    "listening, and sustained target-device timing as manual checks."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "project-authored synth waveform and cross-platform continuity",
    "source_revision": {
        "implementation": f"kokizzu/multifx commit {IMPLEMENTATION_COMMIT}",
        "related_manufacturer_source": (
            "Zoom B1on/B1Xon Effect Types and Parameters PDF, © 2014; "
            "its PWM rate, duty cycle, and default are unpublished."
        ),
    },
    "feature": (
        "Add a separate project-authored PWM waveform to Mono Guitar Synth ID 52 "
        "with a fixed 0.5 Hz triangle duty sweep from 30% to 70%, keeping Saw as "
        "the default and Square fixed at 50% duty."
    ),
    "verification": {
        "native": "make -s test-mono-guitar-synth-arpeggiator passes CTest 1/1.",
        "windows_host": "make -s test-windows-host passes CTest 9/9; the current MinGW cross-build completes 2 incremental targets.",
        "browser": (
            "make -s web-test-effect-switch-continuity-cached passes in HeadlessChrome 151 "
            "with local prerecorded Guitar-TECHS DI. ID 52 toggles at frame 22528 with a "
            "256-frame transition; max adjacent step 0.0036010 is below 0.0236010, the "
            "AudioWorklet does not restart, and stereo capture remains identical."
        ),
        "performance": (
            "One paired Ryzen 9 5950X Linux Release run at 48 kHz stereo/128 frames "
            "reports Saw p95 5.6203% and PWM p95 5.1122% of a 2.6667 ms callback "
            "budget, each with 0/20000 misses and zero process allocations. Both "
            "profiles report 1027256 B state and 531008 B object memory; this one run "
            "does not establish a PWM CPU reduction."
        ),
        "docs": "make -s test-docs verifies 325 source requirements / 354 rows; git diff --check passes.",
        "publication": f"Implementation and docs are published in {IMPLEMENTATION_COMMIT} on main.",
    },
    "remaining": [
        "Waveform and control settings still need browser scene/share and native preset-graph persistence, migration, and round-trip tests.",
        "This is not Zoom Ba Synth algorithm, control, tracking, sound, or firmware parity; real-guitar tracking and listening remain unverified.",
        "The CPU figures are one desktop run and do not establish target-device or hard real-time performance.",
    ],
    "qualification": (
        "The project-authored waveform uses one additional phase float, no audio buffer, "
        "and no fixed audio-path delay. The existing 1024-sample pitch-analysis frame "
        "is control-response behavior, not added fixed latency."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Published and cross-platform tested as a separate PWM waveform. Persistent "
        "browser/native rig state and manual/device validation remain open."
    ),
}

ACTIVE_RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "project-authored synth waveform and cross-platform continuity",
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "PWM is available in the project-authored Mono Guitar Synth while Saw remains "
        "default; persistence and manual/device validation remain open."
    ),
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Mono Guitar Synth project-authored PWM waveform",
    "status": (
        "Published and tested across native, offline CLI, browser/WASM, and Windows "
        "paths; saved-rig persistence remains the next checkpoint."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout


def published_base() -> dict[str, object]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, head],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    return json.loads(git_text("show", f"{IMPLEMENTATION_COMMIT}:research-state.json"))


def validate_base(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("research state belongs to a different repository")
    if state.get("primary_branch") != "main":
        raise ValueError("research state no longer records main as the primary branch")
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_CHECKPOINT:
        raise ValueError("the expected prior checkpoint is no longer current")
    if len(state.get("completed_checkpoints", [])) != 452:
        raise ValueError("completed checkpoint count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 212:
        raise ValueError("active checkpoint count changed; inspect before applying")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    if not isinstance(state.get("continuation_cursor"), dict):
        raise ValueError("continuation_cursor must remain an object")
    if not isinstance(state.get("capability_audit_cursor"), dict):
        raise ValueError("capability_audit_cursor must remain an object")


def updated_state(base: dict[str, object]) -> dict[str, object]:
    validate_base(base)
    updated = copy.deepcopy(base)
    prior = copy.deepcopy(updated["current_checkpoint"])
    prior_audit = updated["latest_audit"]
    if not isinstance(prior, dict) or not isinstance(prior_audit, dict):
        raise ValueError("prior checkpoint/audit must remain objects")
    previous_commit = prior_audit.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("prior audit has no implementation commit")

    updated["previous_checkpoint"] = prior
    updated["previous_checkpoint_commit"] = previous_commit
    updated["latest_audit"] = copy.deepcopy(RECORD)
    updated["current_checkpoint"] = copy.deepcopy(CURRENT)
    cursor = copy.deepcopy(updated["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    updated["continuation_cursor"] = cursor
    updated["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    updated["active_goal_checkpoints"].insert(0, copy.deepcopy(ACTIVE_RECORD))
    updated["updated"] = DATE
    if len(updated["next_research"]) != 19:
        raise ValueError("checkpoint must preserve the 19-item independent queue")
    return updated


def render_state_text(base_text: str, updated: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", ACTIVE_RECORD)
    for key in (
        "previous_checkpoint_commit",
        "latest_audit",
        "previous_checkpoint",
        "current_checkpoint",
        "continuation_cursor",
        "updated",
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
            prefix=".research-state-mono-synth-pwm-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def run_tests(base: dict[str, object], base_text: str) -> None:
    updated = updated_state(base)
    if len(updated["completed_checkpoints"]) != 453:
        raise ValueError("checkpoint test: completed count did not increment once")
    if len(updated["active_goal_checkpoints"]) != 213:
        raise ValueError("checkpoint test: active count did not increment once")
    if updated["next_research"] != base["next_research"]:
        raise ValueError("checkpoint test: independent research queue changed")
    if updated["capability_audit_cursor"] != base["capability_audit_cursor"]:
        raise ValueError("checkpoint test: independent capability cursor changed")
    expected_cursor = copy.deepcopy(base["continuation_cursor"])
    expected_cursor["next_feature"] = NEXT_FEATURE
    if updated["continuation_cursor"] != expected_cursor:
        raise ValueError("checkpoint test: continuation cursor changed outside next_feature")
    rendered = render_state_text(base_text, updated)
    if json.loads(rendered) != updated:
        raise ValueError("checkpoint test: rendered ledger differs from planned state")
    if NAME in [item.get("name") for item in base["completed_checkpoints"]]:
        raise ValueError("checkpoint test: baseline unexpectedly already contains this item")
    print("Verified PWM checkpoint transform, queue/cursor preservation, and JSON round-trip (7 checks).")


def main(action: str) -> None:
    base = published_base()
    base_text = git_text("show", f"{IMPLEMENTATION_COMMIT}:research-state.json")
    validate_base(base)
    expected = updated_state(base)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current = json.loads(current_text)
    if action == "plan":
        print(
            f"Mono Synth PWM checkpoint: completed 452 -> 453; active 212 -> 213; "
            "queued research remains 19; capability cursor is preserved; next feature is saved-state persistence."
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
        print("Recorded Mono Guitar Synth PWM checkpoint: completed=453, active=213, queued=19.")
        return
    if action == "verify":
        if current != expected:
            raise ValueError("PWM checkpoint or continuation cursor is missing/inconsistent")
        print("Verified Mono Guitar Synth PWM checkpoint: completed=453, active=213, queued=19.")
        return
    raise ValueError("usage: plan | test | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_mono_guitar_synth_pwm_checkpoint.py plan|test|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
