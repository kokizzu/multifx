#!/usr/bin/env python3
"""Record the current-main Note Generator browser flow review."""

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
DATE = "2026-12-29"
NAME = "Flagship browser Note Generator Save Rig and Play review — UI-14d89"
BASE_COMMIT = "314ed278719bd68d863b2f0619bc895ae2b56e68"
NOTE_GENERATOR_COMMIT = "42f345448fda109f184852271b26867c50cd7aac"
CELESTIAL_COMMIT = "805edf09a27185c987b7f79e50fc8357046af99c"
PREVIOUS = "Celestial Reverb Save Rig persistence"
NEXT_FEATURE = (
    "UI-14f14: review the browser local-file, output, Play/Stop and focus-return "
    "flow at 390x844 against the flagship crosswalk. Keep the complete UI-14 "
    "browser parent open; preserve the quiet-host, physical-device and "
    "independent research, expression-volume and footswitch-display gates."
)

STATUS = (
    "The Note Generator's current-main browser flow passes: local 440 Hz output, "
    "preset save/reopen/apply and dry restoration remain intact, and the tested "
    "controls fit desktop and phone-width captures. Note Generator stays a "
    "project-authored free-running 1–3 oscillator source that replaces input; "
    "this is not a vendor-parity, sustained-timing or device claim."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "flagship browser preset, scene and local Play flow review",
    "source_revision": {
        "reviewed_base_commit": BASE_COMMIT,
        "behavior_commit": NOTE_GENERATOR_COMMIT,
        "effect": (
            "Existing project-authored Note Generator, catalogue index 53. "
            "No effect implementation, ID, category or default was changed."
        ),
        "runtime": "HeadlessChrome 151; local 48 kHz stereo Guitar-TECHS DI; 128-frame browser callbacks.",
    },
    "feature": (
        "Recheck Note Generator Save Rig, preset scene state, the replacement "
        "warning and local Play after newer preset-schema changes. Add a reusable "
        "desktop/mobile browser review target that leaves the tested editor visible."
    ),
    "verification": {
        "browser": (
            "`make -s web-test-rig-note` and `make -s web-test-rig-note-review` "
            "pass. The local generated tone measures 440 Hz and 0.141421 RMS; "
            "stereo channels match exactly and recalled pitch is 440 Hz. The "
            "existing Note Generator test also checks the pre-Apply input-replacement "
            "warning, one- and three-voice preset recall, bypass, and dry restoration."
        ),
        "preset_scene_and_share": (
            "`make -s web-test-preset-share web-test-preset-process-order` passes; "
            "the process-order suite is 57/57 and the Note Generator share fixture "
            "includes a scene override for voice count. UI-14d64's published native "
            "graph, browser scene, Linux interchange and Windows checks remain the "
            "verified baseline; no Wine or device test was repeated."
        ),
        "visual_review": (
            "Fresh 1280x900 desktop and 390x844 phone-width captures were inspected. "
            "The Note Generator heading, three voice tabs, output control, guidance "
            "and editor actions fit; the phone view has no horizontal overflow. "
            "Each image was renamed with the exact `-revied` suffix and removed "
            "through reviewed-scratch plan/apply. No screenshot or video is tracked."
        ),
        "resources": (
            "The existing browser test reports 160 B of stage state. Its short-run "
            "timer values rounded to 0%; no CPU percentage or sustained timing claim "
            "is made. No DSP, endpoint conversion, algorithmic latency or callback "
            "path changed in this review-target update."
        ),
        "repository_checks": (
            "The review target's `web-js-check`, `make -s test-ui-review-artifact`, "
            "desktop and phone-width browser captures, and preset share/process-order "
            "checks pass."
        ),
    },
    "remaining": [
        "UI-14f14 phone-width local-file, output, Play/Stop and focus-return review is next.",
        "The broad UI-14 browser crosswalk remains open; graphical Linux/Windows and Android app UI follow browser acceptance.",
        "Human listening, physical processor/firmware comparison and sustained Android/Linux/Windows device timing remain manual.",
        "Keep the previously gated quiet-host and device checks deferred.",
    ],
    "qualification": (
        "The free-running tone replaces input and its 1–3 generated voices do not "
        "establish guitar tracking or input-note polyphony. ASD.4OP-inspired Four-op "
        "FM is already implemented separately as waveform 9 inside Mono Guitar Synth "
        "ID 52; no ASD.4OP code or assets are imported and no parity is claimed."
    ),
    "implementation_commit": NOTE_GENERATOR_COMMIT,
    "status": STATUS,
}

ACTIVE_RECORD = {
    key: RECORD[key]
    for key in ("name", "date", "category", "implementation_commit", "status")
}
CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Browser Note Generator UI flow review",
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def validate_state(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("research state belongs to a different repository")
    if state.get("primary_branch") != "main":
        raise ValueError("research state no longer records main as primary")
    for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")
    if len(state["next_research"]) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def matching(records: list[object]) -> list[dict[str, object]]:
    return [item for item in records if isinstance(item, dict) and item.get("name") == NAME]


def published_base() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before ledger work")
    for commit in (BASE_COMMIT, NOTE_GENERATOR_COMMIT, CELESTIAL_COMMIT):
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", commit, head],
            cwd=ROOT, check=True, capture_output=True, text=True,
        )
    base_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(base_text), base_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    validate_state(base)
    result = copy.deepcopy(base)
    completed = result["completed_checkpoints"]
    active = result["active_goal_checkpoints"]
    assert isinstance(completed, list) and isinstance(active, list)
    if matching(completed) or matching(active):
        if matching(completed) != [RECORD] or matching(active) != [ACTIVE_RECORD]:
            raise ValueError("existing UI-14d89 checkpoint differs; inspect before replacing")
        return result

    previous = copy.deepcopy(result.get("current_checkpoint"))
    previous_audit = result.get("latest_audit")
    if not isinstance(previous, dict) or previous.get("name") != PREVIOUS:
        raise ValueError("previous checkpoint changed; inspect research-state.json")
    if not isinstance(previous_audit, dict) or previous_audit.get("name") != PREVIOUS:
        raise ValueError("previous latest audit changed; inspect research-state.json")
    if previous_audit.get("implementation_commit") != CELESTIAL_COMMIT:
        raise ValueError("published Celestial checkpoint changed")

    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = CELESTIAL_COMMIT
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
            prefix=".research-state-note-generator-ui-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
        temporary_path = None
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main(action: str) -> None:
    base, base_text = published_base()
    expected = updated_state(base)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current = json.loads(current_text)
    if action == "plan":
        print(
            f"UI-14d89 Note Generator browser flow: completed "
            f"{len(base['completed_checkpoints'])} -> {len(expected['completed_checkpoints'])}; "
            f"active {len(base['active_goal_checkpoints'])} -> "
            f"{len(expected['active_goal_checkpoints'])}; independent queue remains 19."
        )
        print(f"Next browser flow: {NEXT_FEATURE}")
    elif action == "test":
        if expected["next_research"] != base["next_research"]:
            raise ValueError("independent research queue changed")
        if len(expected["completed_checkpoints"]) != len(base["completed_checkpoints"]) + 1:
            raise ValueError("completed checkpoint count did not advance once")
        if len(expected["active_goal_checkpoints"]) != len(base["active_goal_checkpoints"]) + 1:
            raise ValueError("active-goal checkpoint count did not advance once")
        if json.loads(render_state_text(base_text, expected)) != expected:
            raise ValueError("research-state round trip failed")
        print("Verified UI-14d89 record, queue preservation, counts, and JSON round trip.")
    elif action == "apply":
        if current != base and current != expected:
            raise ValueError("research-state.json has unrelated changes; refusing to overwrite")
        output = render_state_text(base_text, expected)
        if current_text != output:
            write_atomic(output)
        print(
            f"Recorded UI-14d89: completed={len(expected['completed_checkpoints'])}, "
            f"active={len(expected['active_goal_checkpoints'])}, queued=19."
        )
    elif action == "verify":
        if current != expected:
            raise ValueError("UI-14d89 checkpoint or continuation cursor is missing/inconsistent")
        print(
            f"Verified UI-14d89: completed={len(current['completed_checkpoints'])}, "
            f"active={len(current['active_goal_checkpoints'])}, queued=19."
        )
    else:
        raise ValueError("usage: plan | test | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_note_generator_ui_checkpoint.py plan|test|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
