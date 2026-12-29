#!/usr/bin/env python3
"""Record keyboard acceptance for the filtered current-rig summary."""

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
BASE_COMMIT = "a9b376a714b9f5f38eeadc1be51c5f4abccbae18"
PREVIOUS_NAME = "Flagship browser current-rig selection beside filtered catalog — UI-14f31"
NAME = "Flagship browser keyboard access to filtered current-rig summary — UI-14f32"
NEXT_FEATURE = (
    "UI-14f33: keep the active effect chain and selected parameter editor together in one "
    "chain-first browser workspace while preserving catalog filters and local playback."
)
STATUS = (
    "At 390x844 and 1280x900, real Chromium Tab/Shift+Tab reaches the filtered current-rig "
    "summary item; Enter and Space both open the mapped Treble Booster editor. Closing returns "
    "keyboard-visible focus to that same button with a 2 px outline. Category/search remain "
    "Drive & fuzz and treble booster. The same local Guitar-TECHS source and Worklet remain "
    "active with 32 finite non-silent 128-frame stereo blocks after each action."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser keyboard activation and focus return",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "ui": "Filtered effect catalog, sticky numbered current-rig summary, mapped active-rig editor, and existing focus-return behavior.",
        "runtime": (
            "HeadlessChrome 151 at 390x844 and 1280x900; real Chromium Tab, Shift+Tab, Enter, "
            "and Space input; local prerecorded stereo Guitar-TECHS DI; browser output muted."
        ),
    },
    "feature": (
        "Verify keyboard focus, Enter/Space activation, editor close and focus return for an "
        "enabled current-rig summary item while category/search and local guitar playback remain."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-rig-keyboard-summary-review` passes at 390x844 and 1280x900. "
            "Chrome input events perform Tab, Shift+Tab, Enter, and Space. Both activation keys "
            "open the mapped Treble Booster editor. On close, focus returns to the same summary "
            "button with `:focus-visible` and a computed 2 px outline; category and search stay "
            "Drive & fuzz / treble booster. After each navigation, activation and return action, "
            "the same source and Worklet produce 32 finite, non-silent 128-frame stereo blocks."
        ),
        "visual_review": (
            "Inspected fresh 390x844 and 1280x900 captures. Both show the numbered chain, the "
            "filtered Treble Booster result and the 2 px focus outline without clipping. Each "
            "capture was marked with exact `-revied`, then removed with exact reviewed-scratch "
            "plan/apply; its empty output directory was also removed."
        ),
        "neighboring_regressions": (
            "`make -s test-localization test-ui-review-artifact web-test-rig-handoff` passes: "
            "localization 18/18, artifact helper 3/3, plus existing live catalog handoff and "
            "same-source guitar playback. `make -s web-js-check` runs as the review target prerequisite."
        ),
        "resources": (
            "No production UI, DSP algorithm, processor state, callback work, audio buffer, "
            "endpoint conversion, or fixed latency changed. Added DSP CPU and state are 0% and "
            "+0 B; browser UI CPU and DOM memory remain unmeasured."
        ),
        "repository_checks": (
            "Documentation, research-state, JSON, and diff checks pass after the checkpoint is "
            "recorded. The independent research queue remains 19 items."
        ),
        "publication": (
            f"Keyboard test harness and review target are published as `{BASE_COMMIT}` on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Native screen-reader announcement and physical keyboard behavior remain unverified.",
        "Physical output, human listening, and sustained target-device timing remain manual.",
        "Legacy/non-descriptor numeric entry and other browser flows remain open.",
    ],
    "qualification": (
        "HeadlessChrome output is muted; captured non-silent blocks prove flow continuity, not "
        "human listening or physical output. The review does not establish screen-reader, "
        "physical-device, or complete flagship UI parity."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Browser keyboard activation and focus return",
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
    if head != BASE_COMMIT:
        raise ValueError("freshly published UI-14f32 test commit changed; reconcile first")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before recording the ledger")
    base_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    state = json.loads(base_text)
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("the published checkpoint is not UI-14f31")
    if len(state.get("completed_checkpoints", [])) != 496:
        raise ValueError("completed research count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 264:
        raise ValueError("active-goal research count changed; inspect before applying")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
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
        " UI-14f32 keyboard Enter/Space and focus return passed at 390x844 and 1280x900. "
        "The next browser gap is a unified chain-first editor workspace; native screen-reader, "
        "physical-device, listening, and quiet-host gates remain unchanged."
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
        raise ValueError("current_checkpoint does not identify UI-14f32")
    if state.get("latest_audit") != RECORD:
        raise ValueError("latest_audit does not match UI-14f32")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous_checkpoint_commit does not match the published test commit")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f33")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        if not isinstance(rows, list) or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not begin with UI-14f32")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f32 record")


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-ui14f32-", suffix=".tmp", delete=False,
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
    print("Published UI-14f32 keyboard checkpoint and UI-14f33 cursor verify on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if current.get("current_checkpoint", {}).get("name") == NAME:
        verify_published()
        print(f"UI-14f32 {action}: checkpoint is already published and current.")
        return
    base, base_text = base_state()
    expected = updated_state(base)
    planned_text = render_state_text(base_text, expected)
    if action == "plan":
        print(
            f"UI-14f32: completed {len(base['completed_checkpoints'])} -> "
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
        print("UI-14f32 research-state insertion, round-trip and 19-item queue checks pass.")
    else:
        current_text = STATE_PATH.read_text(encoding="utf-8")
        if current_text != base_text:
            raise ValueError("research-state.json changed; inspect before applying")
        write_atomic(planned_text)
        if json.loads(STATE_PATH.read_text(encoding="utf-8")) != expected:
            raise ValueError("applied research-state differs from the reviewed plan")
        print("Applied UI-14f32 research checkpoint atomically.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f32_keyboard_summary_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"UI-14f32 checkpoint failed: {error}") from error
