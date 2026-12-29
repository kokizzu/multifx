#!/usr/bin/env python3
"""Record the current-main phone-width local audio and Play UI review."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

from record_zoom_b1on_role_crosswalk_checkpoint import (
    insert_record,
    replace_top_level_value,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-29"
BASE_COMMIT = "83dc93caf1084d580e747b6080c2dd0c1e36e263"
PREVIOUS_NAME = "Flagship browser Note Generator Save Rig and Play review — UI-14d89"
NAME = "Flagship browser local-file, output and Play flow review — UI-14f14"
NEXT_FEATURE = (
    "UI-14f15: review the phone-width Build a rig and discover effects flow at "
    "390x844 against the AXOM category/model and Stadium/FM9 categorized-search "
    "crosswalk. Check category/model discovery, active-rig context, Bypass and "
    "focus return. Keep physical-device and quiet-host timing gated."
)

STATUS = (
    "HeadlessChrome's phone-width Source flow passes with the local stereo "
    "Guitar-TECHS recording: output adjustment, Play/Stop/resume, retained play "
    "position and focus return work, and the transport stays visible at 390x844. "
    "The browser uses its system-default output route; physical endpoint choice, "
    "native file-dialog cancellation and human listening remain unverified."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "flagship browser local-source, output and transport flow review",
    "source_revision": {
        "reviewed_base_commit": BASE_COMMIT,
        "effect": "Existing Source, output level, and transport UI; no DSP or effect was changed.",
        "runtime": "HeadlessChrome 151, 390x844 mobile emulation, local 48 kHz stereo Guitar-TECHS DI.",
    },
    "feature": (
        "Review the phone-width local-file, output, Play/Stop/resume and focus-return "
        "flow against the Prime/XR1 local-practice and input/output crosswalk."
    ),
    "verification": {
        "browser": (
            "`make -s web-test-source-keys` passes at 390x844 using the 72.50 s "
            "stereo Guitar-TECHS file. Keyboard file selection and ArrowLeft output "
            "adjustment to -0.5 dB pass. Play advances to 0.597 s; Stop holds it; "
            "resume advances from 0.608 s and the second Stop holds at 0.896 s. "
            "Focus returns to Play after both Stops, and output, Play, Stop, Rewind, "
            "Panic mute and progress stay inside the viewport in each checked state."
        ),
        "visual_review": (
            "The fresh 390x844 screenshot shows the selected filename, channel/rate/duration, "
            "output level, Play focus ring, transport, mute and progress without horizontal "
            "overflow. It was inspected, renamed with exact `-revied`, and removed using "
            "the exact reviewed-scratch plan/apply workflow; the empty task directory was "
            "also reviewed and removed. No screenshot or video is tracked."
        ),
        "privacy_and_output": (
            "The test observed only bodyless local GETs for the app, WASM and Worklet; no "
            "audio upload occurred. Chrome output was muted. The app uses the browser/system "
            "default route and exposes no device picker, so headphone/speaker routing and "
            "human listening were not tested. Native file-dialog cancel behavior is not "
            "covered by DevTools file attachment."
        ),
        "repository_checks": (
            "`make -s test-ui-review-artifact`, `make -s test-docs`, `make -s research-verify`, "
            "`jq empty research-state.json`, and `git diff --check` pass. No DSP, callback, "
            "processor state, algorithmic latency, or effect resource use changed."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Physical endpoint selection/listening and native file-dialog cancellation remain manual.",
        "Other phone-width flows, complete keyboard/screen-reader review, contrast, touch-target size, and accessibility acceptance remain open.",
        "Keep the quiet-host and sustained target-device checks gated; no such test ran.",
    ],
    "qualification": (
        "This is browser UI evidence with muted HeadlessChrome, not proof of audible physical "
        "speaker/headphone routing, native file-picker behavior, vendor UI parity, or sustained "
        "device timing."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}

ACTIVE_RECORD = {
    key: RECORD[key]
    for key in ("name", "date", "category", "implementation_commit", "status")
}
CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Browser local-audio and Play UI flow review",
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


def matching(records: list[object], name: str) -> list[dict[str, object]]:
    return [item for item in records if isinstance(item, dict) and item.get("name") == name]


def updated_state(base: dict[str, object]) -> dict[str, object]:
    validate_state(base)
    result = copy.deepcopy(base)
    completed = result["completed_checkpoints"]
    active = result["active_goal_checkpoints"]
    assert isinstance(completed, list) and isinstance(active, list)
    existing = matching(completed, NAME)
    active_existing = matching(active, NAME)
    if existing or active_existing:
        if existing != [RECORD] or active_existing != [ACTIVE_RECORD]:
            raise ValueError("existing UI-14f14 checkpoint differs; inspect before replacing")
        return result

    previous = copy.deepcopy(result.get("current_checkpoint"))
    previous_audit = result.get("latest_audit")
    if not isinstance(previous, dict) or not isinstance(previous_audit, dict):
        raise ValueError("current checkpoint/latest audit must remain objects")
    if previous_audit.get("name") != PREVIOUS_NAME:
        raise ValueError("previous Note Generator UI checkpoint changed")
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


def base_state() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT:
        raise ValueError("review base is no longer the expected published commit")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before ledger work")
    text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(text), text


def render_state_text(base_text: str, updated: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", ACTIVE_RECORD)
    for key in (
        "previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint",
        "latest_audit", "continuation_cursor", "updated",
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
            prefix=".research-state-source-mobile-ui-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
        temporary_path = None
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("freshly fetched main is not synchronized")
    published = json.loads(subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout)
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if matching(published["completed_checkpoints"], NAME) != [RECORD]:
        raise ValueError("published UI-14f14 record is missing or differs")
    if matching(published["active_goal_checkpoints"], NAME) != [ACTIVE_RECORD]:
        raise ValueError("published active UI-14f14 record is missing or differs")
    if published["continuation_cursor"].get("next_feature") != NEXT_FEATURE:
        raise ValueError("published next feature differs")
    if current != published:
        raise ValueError("working research-state differs from published main")
    print("Published UI-14f14 checkpoint and next-flow cursor verify on synchronized main")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")

    base, base_text = base_state()
    expected = updated_state(base)
    planned_text = render_state_text(base_text, expected)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    if action == "plan":
        print(
            f"UI-14f14 source/play review: completed "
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
        if json.loads(planned_text) != expected:
            raise ValueError("research-state round trip failed")
        print("UI-14f14 research-state plan, insertion and 19-item queue checks pass")
    elif action == "apply":
        if current_text != base_text:
            raise ValueError("research-state.json changed; inspect before applying")
        write_atomic(planned_text)
        if json.loads(STATE_PATH.read_text(encoding="utf-8")) != expected:
            raise ValueError("applied research-state differs from plan")
        print("UI-14f14 checkpoint applied atomically")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_source_mobile_ui_checkpoint.py plan|test|apply|verify")
    main(sys.argv[1])
