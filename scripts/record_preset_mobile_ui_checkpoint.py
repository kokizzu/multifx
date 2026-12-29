#!/usr/bin/env python3
"""Record the phone-width saved-preset and recovery review."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

from record_zoom_b1on_role_crosswalk_checkpoint import insert_record, replace_top_level_value


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-29"
BASE_COMMIT = "e89b22d001da8935065ec1a2d7e76d931905c7aa"
PREVIOUS_NAME = "Flagship browser phone-width scenes and switch performance — UI-14f17"
NAME = "Flagship browser phone-width preset library and recovery review — UI-14f18"
NEXT_FEATURE = (
    "UI-14f19: review phone-width portable preset import/export and share, including "
    "validation feedback and the explicit-Apply boundary; keep the UI-14 parent open."
)
STATUS = (
    "At 390x844, the local library presents Save as new copy, a selected saved preset, "
    "and Open for review without horizontal overflow. The recovery prompt clearly offers "
    "Review draft or Discard draft and explains that audio stays unchanged until Apply. "
    "Browser save, recovery, export, navigation, and artifact checks pass."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser phone-width preset library and recovery review",
    "source_revision": {
        "reviewed_base_commit": BASE_COMMIT,
        "ui": "Local preset Save as new copy, selected-record Open for review, and tab-local recovery prompt.",
        "runtime": "HeadlessChrome 151, 390x844 mobile emulation; isolated IndexedDB/sessionStorage fixtures; no user audio file or external request.",
    },
    "feature": (
        "Review the phone-width preset library and interruption recovery against the "
        "flagship editor/library crosswalk, preserving the separate explicit Apply action."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-rig-capture` passes (live=true, supported=80). `make -s "
            "web-test-preset-mobile-review` and `make -s web-test-rig-recovery "
            "web-test-rig-export web-test-preset-navigation` pass. "
            "The recovery result reports reload=true, live=true, discardVerified=true; export "
            "reports one reviewed download and two stale-review rejections. `make -s "
            "test-ui-review-artifact` passes 3/3."
        ),
        "visual_review": (
            "Inspected fresh 390x844 views of the local library and recovery prompt. The "
            "library keeps Save, selected preset, Open for review, and Delete readable; the "
            "recovery prompt keeps its preset name, explanation, Review draft and Discard "
            "draft visible with Review draft focused. Both fit horizontally; the longer library "
            "continues vertically by normal page scrolling. Captures were marked `-revied`, "
            "then removed using exact reviewed-scratch plan/apply; the empty task directory "
            "was removed as well. No screenshot or video is tracked."
        ),
        "behavior_and_scope": (
            "Existing focused tests verify save-as-copy, invalid-name feedback, newer edits "
            "during a save, Reset/Undo, deletion confirmation and focus return, draft cancel, "
            "malformed-draft rejection, valid draft review without automatic audio apply, and "
            "reviewed export invalidation after parameter or order changes. `web-test-rig-capture` "
            "confirms live capture with 80 of 168 supported effects. No DSP, processor state, "
            "callback work, endpoint conversion, or algorithm latency changed."
        ),
        "capture_iteration": (
            "An early recovery-capture setup failed before screenshot capture because its "
            "CDP expression lacked an invocation wrapper; a later optional Open-to-Apply "
            "capture timed out while the existing dirty-draft guard was active. That redundant "
            "third capture was removed. The final two-screen target passes and leaves no output."
        ),
        "repository_checks": (
            "`git diff --check` passes. Implementation/capture target commit "
            "e89b22d001da8935065ec1a2d7e76d931905c7aa is on upstream main at zero ahead/behind. "
            "This browser emulation does not establish screen-reader, physical-device, endpoint, "
            "or human-listening acceptance."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Keep physical controller assignment and indicator verification gated on device access.",
        "Keep screen-reader/keyboard-only review, human listening, endpoint/device checks, and quiet-host timing open.",
        "Active catalog toggles and switch assignments remain fixed to existing effect/scene slots; this does not establish arbitrary live-chain reorder.",
    ],
    "qualification": (
        "The review checks the browser workflow and local-only boundary. It does not claim "
        "flagship UI parity, assistive-technology acceptance, audible playback, or device timing."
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
    "category": "Browser phone-width preset library and recovery review",
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def matching(records: list[object], name: str) -> list[dict[str, object]]:
    return [item for item in records if isinstance(item, dict) and item.get("name") == name]


def validate_state(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("research state belongs to a different repository")
    if state.get("primary_branch") != "main":
        raise ValueError("research state no longer records main as primary")
    for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")
    if len(state["next_research"]) != 19:
        raise ValueError("independent 19-item research queue changed")
    if not isinstance(state.get("continuation_cursor"), dict):
        raise ValueError("continuation_cursor must remain an object")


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
            raise ValueError("existing UI-14f18 record differs; inspect before replacing")
        return result

    previous = result.get("current_checkpoint")
    previous_audit = result.get("latest_audit")
    if not isinstance(previous, dict) or not isinstance(previous_audit, dict):
        raise ValueError("current checkpoint/latest audit must remain objects")
    if previous_audit.get("name") != PREVIOUS_NAME:
        raise ValueError("previous UI-14f17 audit changed")
    previous_commit = previous_audit.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("previous audit has no implementation commit")

    result["previous_checkpoint"] = copy.deepcopy(previous)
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
            prefix=".research-state-preset-mobile-ui-", suffix=".tmp", delete=False,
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
        raise ValueError("published UI-14f18 record is missing or differs")
    if matching(published["active_goal_checkpoints"], NAME) != [ACTIVE_RECORD]:
        raise ValueError("published active UI-14f18 record is missing or differs")
    if published["continuation_cursor"].get("next_feature") != NEXT_FEATURE:
        raise ValueError("published next feature differs")
    if current != published:
        raise ValueError("working research-state differs from published main")
    print("Published UI-14f18 checkpoint and UI-14f19 cursor verify on synchronized main")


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
            f"UI-14f18 preset/mobile review: completed "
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
        print("UI-14f18 research-state insertion and 19-item queue checks pass")
    elif action == "apply":
        if current_text != base_text:
            raise ValueError("research-state.json changed; inspect before applying")
        write_atomic(planned_text)
        if json.loads(STATE_PATH.read_text(encoding="utf-8")) != expected:
            raise ValueError("applied research-state differs from plan")
        print("UI-14f18 checkpoint applied atomically")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_preset_mobile_ui_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"preset mobile UI checkpoint failed: {error}") from error
