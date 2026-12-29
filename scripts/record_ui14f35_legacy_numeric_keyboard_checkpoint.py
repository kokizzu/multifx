#!/usr/bin/env python3
"""Record the verified browser keyboard review for legacy numeric controls."""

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
BASE_COMMIT = "f2812fcd7e03f0bfd802f2d8dcb6c8ae3e86ae16"
PREVIOUS_NAME = "Flagship browser legacy numeric controls — UI-14f34"
NAME = "Flagship browser keyboard entry and focus for legacy numeric controls — UI-14f35"
NEXT_FEATURE = (
    "UI-14f36: review the browser A/B practice-loop flow against the HeadRush Prime crosswalk, "
    "including mark A, mark B, loop playback, Stop/resume, and phone-width controls with local guitar audio."
)
STATUS = (
    "Studio Pan Delay BPM and Diatonic Harmonizer custom-scale note entry pass the browser keyboard "
    "flow. Tab focuses each native number field, Ctrl+A/text entry changes BPM 120 to 135 or note 9 "
    "to 10, Tab commits, Shift+Tab returns to the edited field, and Enter on Back to rig restores "
    "focus to the same chain item while preserving category/search. The local Guitar-TECHS source "
    "and Worklet remain active through each change and editor close."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser keyboard and focus review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "ui": (
            "Chain-first catalog editor with existing native number fields for Studio Pan Delay BPM "
            "and Diatonic Harmonizer custom-scale notes."
        ),
        "runtime": (
            "HeadlessChrome at 390x844 and 1280x900, local prerecorded stereo Guitar-TECHS DI, "
            "muted browser output; keyboard actions use Chrome DevTools Protocol."
        ),
    },
    "feature": (
        "Verify keyboard focus, exact numeric entry/commit, return to the chain, filter retention, "
        "and local playback continuity for the legacy numeric controls reviewed in UI-14f34."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-rig-legacy-numeric-keyboard-review` passes for both controls at "
            "390x844 and 1280x900. Chromium Tab/Shift+Tab/Enter and Ctrl+A key events with "
            "Input.insertText exercise BPM 120→135 and Diatonic custom scale note 9→10; Tab commits "
            "the values, Shift+Tab returns to the field, and Enter on Back to rig returns focus to "
            "the same chain item. The category/search filters remain selected. For each control, "
            "the same Guitar-TECHS source and Worklet produce 32 finite, non-silent 128-frame stereo "
            "blocks after editing and again after closing the editor."
        ),
        "visual_review": (
            "Four fresh captures (Studio Pan Delay and Diatonic Harmonizer at 390x844 and 1280x900) "
            "show the focused number field, entered value, visible focus ring, and usable responsive "
            "layout. Each capture was inspected, marked with the exact `-revied` suffix, then removed "
            "through reviewed-scratch plan/apply; the empty task directory was removed."
        ),
        "neighboring_regressions": (
            "`make -s web-js-check test-localization web-test-rig-studio-delay web-test-rig-diatonic "
            "test-docs research-verify test-ui-review-artifact test-reviewed-scratch` passes: "
            "localization 18/18, docs 325/358, research 499 completed / 19 queued before this "
            "checkpoint, artifact 3/3, and scratch cleanup 6/6."
        ),
        "resources": (
            "This review changes browser test and capture plumbing only. It adds no DSP algorithm, "
            "processor state, callback work, audio buffer, sample conversion, or fixed latency; "
            "incremental DSP CPU and state are 0% and +0 B. Browser DOM/control CPU and memory are "
            "unmeasured. Muted HeadlessChrome output proves finite non-silent sample continuity, not "
            "physical output or human listening."
        ),
        "repository_checks": (
            "`git diff --check`, JSON validation, research-state insertion/round-trip, and queue "
            "preservation are checked by this checkpoint's plan/test/apply/verify workflow."
        ),
        "publication": (
            f"Browser keyboard regressions and viewport capture setup are published as `{BASE_COMMIT}` "
            "on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Native physical keyboard and screen-reader announcement remain unverified.",
        "Physical output, human listening, and sustained target-device timing remain manual.",
        "Other browser flows and documented flagship crosswalk gaps remain open.",
    ],
    "qualification": (
        "Chrome DevTools Protocol actions verify browser keyboard handling but do not establish "
        "physical keyboard or screen-reader behavior. The review is not full flagship UI parity."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser keyboard and focus review",
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def base_state() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if not head.startswith(BASE_COMMIT):
        raise ValueError("published UI-14f35 implementation changed; reconcile first")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before recording the ledger")
    base_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    state = json.loads(base_text)
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("the published checkpoint is not UI-14f34")
    if len(state.get("completed_checkpoints", [])) != 499:
        raise ValueError("completed research count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 267:
        raise ValueError("active-goal research count changed; inspect before applying")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    comparison = (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8")
    if "UI-14f35 verifies Studio Pan Delay BPM" not in comparison:
        raise ValueError("flagship comparison does not record the f35 result")
    if "UI-14f36 is next: review A/B marking" not in comparison:
        raise ValueError("flagship comparison does not preserve the next f36 review")
    return state, base_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result[key]
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError(f"{key} must remain a list of checkpoint objects")
        if any(row.get("name") == NAME for row in rows):
            raise ValueError(f"{NAME} already exists in {key}")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f35 verifies browser keyboard entry for Studio Pan Delay BPM (120→135) and "
        "Diatonic custom scale note 6 (9→10), Tab commit, Shift+Tab return and Enter focus recovery "
        "at 390x844 and 1280x900. The same Guitar-TECHS source and Worklet stay active; 32 finite, "
        "non-silent 128-frame stereo blocks pass after edit and close. Four fresh screenshots were "
        "reviewed, marked -revied and removed. Next is the HeadRush Prime-style A/B practice-loop "
        "browser review. Physical keyboard, screen-reader, endpoint listening and device-timing gates "
        "remain open."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in (
        "previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint",
        "latest_audit", "continuation_cursor", "updated",
    ):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("format-preserving research-state output differs from the planned state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT:
        raise ValueError("current_checkpoint does not identify UI-14f35")
    if state.get("latest_audit") != RECORD:
        raise ValueError("latest_audit does not match UI-14f35")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous_checkpoint_commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f36")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, expected_count in (("completed_checkpoints", 500), ("active_goal_checkpoints", 268)):
        rows = state.get(key)
        if not isinstance(rows, list) or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not begin with UI-14f35")
        if len(rows) != expected_count:
            raise ValueError(f"{key} count changed unexpectedly")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f35 record")


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-ui14f35-", suffix=".tmp", delete=False,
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
        raise ValueError("expected primary branch main")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    published = json.loads(subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout)
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    verify_state(published)
    if current != published:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f35 keyboard checkpoint and UI-14f36 cursor verify on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if current.get("current_checkpoint", {}).get("name") == NAME:
        verify_published()
        print(f"UI-14f35 {action}: checkpoint is already published and current.")
        return
    base, base_text = base_state()
    expected = updated_state(base)
    planned_text = render_state_text(base_text, expected)
    if action == "plan":
        print(
            f"UI-14f35: completed {len(base['completed_checkpoints'])} -> "
            f"{len(expected['completed_checkpoints'])}; active goal "
            f"{len(base['active_goal_checkpoints'])} -> {len(expected['active_goal_checkpoints'])}; "
            "preserve 19 independent research items."
        )
        print(f"Next browser flow: {NEXT_FEATURE}")
    elif action == "test":
        if expected["next_research"] != base["next_research"]:
            raise ValueError("independent research queue changed")
        if len(expected["completed_checkpoints"]) != len(base["completed_checkpoints"]) + 1:
            raise ValueError("completed checkpoint count did not advance once")
        if len(expected["active_goal_checkpoints"]) != len(base["active_goal_checkpoints"]) + 1:
            raise ValueError("active-goal checkpoint count did not advance once")
        verify_state(expected)
        print("UI-14f35 research-state insertion, round-trip and 19-item queue checks pass.")
    else:
        current_text = STATE_PATH.read_text(encoding="utf-8")
        if current_text != base_text:
            raise ValueError("research-state.json changed; inspect before applying")
        write_atomic(planned_text)
        if json.loads(STATE_PATH.read_text(encoding="utf-8")) != expected:
            raise ValueError("applied research-state differs from the reviewed plan")
        print("Applied UI-14f35 research checkpoint atomically.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f35_legacy_numeric_keyboard_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"UI-14f35 checkpoint failed: {error}") from error
