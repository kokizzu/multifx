#!/usr/bin/env python3
"""Record the published Mono Guitar Synth preset-persistence checkpoint."""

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
NAME = "Mono Guitar Synth preset persistence and transition continuity"
IMPLEMENTATION_COMMIT = "a0b6a248e8a3b48e5e05e048ef40e52a7cf9a3f6"
PREVIOUS_CHECKPOINT = "Mono Guitar Synth project-authored PWM waveform"
EXPECTED_NEXT_FEATURE = (
    "Persist Mono Guitar Synth waveform and controls through browser scenes/shares "
    "and native preset graphs with migration and round-trip tests; then continue "
    "remaining eligible source-backed effect work. Keep physical playback, human "
    "listening, and sustained target-device timing as manual checks."
)
NEXT_FEATURE = (
    "Review the unmatched Zoom B1on/B1Xon Z-Organ, Defret, and Bomber roles for "
    "useful project-authored processors; define and test their audio behavior "
    "before implementation without claiming manufacturer sound or setting parity."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "native/browser preset persistence and live transition continuity",
    "source_revision": {
        "implementation": f"kokizzu/multifx commit {IMPLEMENTATION_COMMIT}",
        "native_schema": "Preset v11, Mono Guitar Synth effect v1.",
        "browser_schema": "Preset v11 and scene v20; schema-v19 scenes remain importable without synthesizing old synth state.",
    },
    "feature": (
        "Persist all 30 project-authored Mono Guitar Synth controls, including PWM, "
        "through native presets, browser scene storage, browser preset copies, "
        "portable shares, diagnostics, and the prepared live Worklet."
    ),
    "verification": {
        "native": (
            "make -s test-mono-guitar-synth-arpeggiator passes the native "
            "configuration-transition CTest; the full native suite passes 265/265."
        ),
        "browser_persistence": (
            "make -s web-test-scene-share web-test-preset-share web-test-diagnostics "
            "passes. All 30 controls round-trip, older scene imports remain readable, "
            "and validated Apply reuses the existing Worklet."
        ),
        "browser_audio": (
            "make -s web-test-mono-guitar-synth-arpeggiator passes in HeadlessChrome "
            "151 with the local prerecorded Guitar-TECHS stereo DI; the four-note "
            "arpeggiator produces audible output through normal Play."
        ),
        "windows": "make -s windows-cross-build passes all 181 MinGW targets.",
        "transition_and_performance": (
            "A changed synth configuration blends the previous processed-signal "
            "delta into the new configuration over 256 frames, with no callback "
            "allocation, audio buffer, fixed audio latency, or Worklet restart. "
            "One Linux Release Ryzen 9 5950X run at 48 kHz stereo/128 frames measured "
            "base, scene, and alternating-transition CPU-clock p95/p99.9 at "
            "5.5125/7.4625%, 5.2125/6.7875%, and 5.1750/7.5750% of budget; each "
            "profile had 0/20,000 deadline misses and zero process allocations. "
            "Effect state increased by 32 B. These are one-host measurements."
        ),
        "docs": "make -s test-docs verifies 325 source requirements / 354 rows; git diff --check passes.",
        "full_switch_suite": (
            "The latest make -s web-test-effect-switch-continuity-cached attempt "
            "timed out at the Spectral Reverb tail-reset case before reaching this "
            "synth scenario; the focused synth and persistence tests pass."
        ),
        "publication": f"Implementation and docs are published in {IMPLEMENTATION_COMMIT} on main.",
    },
    "remaining": [
        "Rerun the complete effect-switch continuity browser suite on a quiet host; the latest attempt stopped before the synth scenario at Spectral Reverb tail reset.",
        "Human listening, physical guitar tracking, and sustained Android/Linux/Windows target-device timing remain manual.",
    ],
    "qualification": (
        "The 256-frame parameter crossfade adds 32 B of effect state and no fixed "
        "audio latency or callback allocation. The existing 1,024-frame pitch "
        "analysis window is control-response behavior, not added playback delay."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "All synth controls are published across native/browser preset paths and "
        "the focused audio tests pass; one unrelated full-suite timeout still needs "
        "a quiet-host rerun. Manual/device validation remains open."
    ),
}

ACTIVE_RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "native/browser preset persistence and live transition continuity",
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "All 30 controls persist across native presets, browser scenes, local copies, "
        "and portable shares; focused continuity and prerecorded-guitar Play tests pass."
    ),
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Mono Guitar Synth native/browser saved-state and transition checkpoint",
    "status": (
        "Native preset v11/effect v1 and browser preset v11/scene v20 preserve all "
        "30 controls; schema-v19 scene import remains compatible. Focused playback "
        "and transition coverage passes."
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


def published_base() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, head],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    base_text = git_text("show", f"{IMPLEMENTATION_COMMIT}:research-state.json")
    return json.loads(base_text), base_text


def validate_base(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("research state belongs to a different repository")
    if state.get("primary_branch") != "main":
        raise ValueError("research state no longer records main as the primary branch")
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_CHECKPOINT:
        raise ValueError("the expected prior checkpoint is no longer current")
    if len(state.get("completed_checkpoints", [])) != 453:
        raise ValueError("completed checkpoint count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 213:
        raise ValueError("active checkpoint count changed; inspect before applying")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    cursor = state.get("continuation_cursor")
    if not isinstance(cursor, dict) or cursor.get("next_feature") != EXPECTED_NEXT_FEATURE:
        raise ValueError("continuation cursor changed; inspect before applying")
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
    return updated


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
            prefix=".research-state-mono-synth-persistence-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def run_tests(base: dict[str, object], base_text: str) -> None:
    updated = updated_state(base)
    if len(updated["completed_checkpoints"]) != 454:
        raise ValueError("checkpoint test: completed count did not increment once")
    if len(updated["active_goal_checkpoints"]) != 214:
        raise ValueError("checkpoint test: active count did not increment once")
    if updated["next_research"] != base["next_research"]:
        raise ValueError("checkpoint test: independent research queue changed")
    if updated["capability_audit_cursor"] != base["capability_audit_cursor"]:
        raise ValueError("checkpoint test: capability cursor changed")
    expected_cursor = copy.deepcopy(base["continuation_cursor"])
    expected_cursor["next_feature"] = NEXT_FEATURE
    if updated["continuation_cursor"] != expected_cursor:
        raise ValueError("checkpoint test: continuation cursor changed outside next_feature")
    if any(item.get("name") == NAME for item in base["completed_checkpoints"]):
        raise ValueError("checkpoint test: baseline unexpectedly has this checkpoint")
    rendered = render_state_text(base_text, updated)
    if json.loads(rendered) != updated:
        raise ValueError("checkpoint test: rendered ledger differs from planned state")
    print("Verified synth-persistence ledger transform, queue/cursor preservation, and JSON round-trip (7 checks).")


def main(action: str) -> None:
    base, base_text = published_base()
    validate_base(base)
    expected = updated_state(base)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current = json.loads(current_text)
    if action == "plan":
        print(
            "Mono Guitar Synth persistence checkpoint: completed 453 -> 454; "
            "active 213 -> 214; queued research remains 19; independent capability "
            "cursor is preserved; next feature is Zoom's unmatched Z-Organ, Defret, and Bomber roles."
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
        print("Recorded Mono Guitar Synth persistence: completed=454, active=214, queued=19.")
        return
    if action == "verify":
        if current != expected:
            raise ValueError("synth persistence checkpoint or continuation cursor is missing/inconsistent")
        print("Verified Mono Guitar Synth persistence: completed=454, active=214, queued=19.")
        return
    raise ValueError("usage: plan | test | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_mono_guitar_synth_persistence_checkpoint.py plan|test|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
