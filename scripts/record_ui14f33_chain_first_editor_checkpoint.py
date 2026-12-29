#!/usr/bin/env python3
"""Record the chain-first browser editor review without replacing research history."""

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
BASE_COMMIT = "32fa523c256116d17f1ea63d4fe7135f6560abb6"
PREVIOUS_NAME = "Flagship browser keyboard access to filtered current-rig summary — UI-14f32"
NAME = "Flagship browser chain-first current-rig editor workspace — UI-14f33"
NEXT_FEATURE = (
    "UI-14f34: review numeric entry for legacy/non-descriptor effect controls in the chain-first "
    "browser workspace; add exact-value entry only where bounds, steps, defaults, and live "
    "behavior can be verified."
)
STATUS = (
    "A filtered current-rig Treble Booster item opens its existing parameter editor inside the "
    "effect catalog under the sticky numbered chain. Drive & fuzz / treble booster remain in "
    "the controls, the category/search state survives open and close, and Enter on Back to rig "
    "restores the original editor location and visible focus to the same chain item. At 390x844, "
    "800x900, and 1280x900 the editor actions and controls fit without horizontal overflow. The "
    "same local Guitar-TECHS source and Worklet stay active with 32 finite, non-silent 128-frame "
    "stereo blocks after open and close."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser chain-first editor workspace",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "ui": (
            "Sticky numbered current-rig summary, category/search controls, existing mapped "
            "effect editor, saved filter context, and focus-return behavior."
        ),
        "runtime": (
            "HeadlessChrome 151 at 390x844, 800x900, and 1280x900; local prerecorded stereo "
            "Guitar-TECHS DI; browser output muted."
        ),
    },
    "feature": (
        "Keep a selected current-rig effect and its existing parameter editor in the categorized "
        "effect-catalog workspace, preserving filters, focus return, and the current live source "
        "and Worklet."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-rig-chain-first-review` passes at 390x844, 800x900, and 1280x900. "
            "Real Chromium Tab/Shift+Tab/Enter opens the mapped Treble Booster editor, and Enter "
            "on Back to rig closes it. The test verifies the editor is within the catalog before "
            "the filtered results, the same category/search values and visible chain focus return, "
            "and no document/catalog horizontal overflow. The same local source and Worklet remain "
            "active and produce 32 finite, non-silent 128-frame stereo blocks after both open and "
            "close. A pre-fix run failed because the editor stayed outside the catalog."
        ),
        "visual_review": (
            "Fresh 390x844, 800x900, and 1280x900 views show the pinned chain, saved filters, "
            "visible Back/Replace/Bypass actions, and selected controls without clipped content. "
            "Mobile review exposed sticky-chain clipping; the editor now scrolls below the measured "
            "navigation and chain height. The catalog heading hides while the editor is docked so "
            "the edit view has one clear return action. Every captured PNG, including intermediate "
            "review and regression captures, was inspected, marked `-revied`, and removed through "
            "exact reviewed-scratch plan/apply; the empty task directory was removed."
        ),
        "neighboring_regressions": (
            "`make -s web-test-rig-handoff` and `make -s web-test-rig-keyboard-summary-review` "
            "pass after the change. `make -s test-docs` verifies 325 source requirements and 358 "
            "tracked rows. UI-artifact tests pass 3/3 and reviewed-scratch tests pass 6/6. The "
            "review target also runs the existing `web-js-check` prerequisite."
        ),
        "resources": (
            "No DSP algorithm, processor state, audio callback, buffer, endpoint conversion, or "
            "fixed latency changed. Added DSP CPU and processor state are 0% and +0 B; UI CPU and "
            "DOM-memory cost were not measured."
        ),
        "repository_checks": (
            "`git diff --check` passes. Research-state round-trip, queue preservation, JSON, and "
            "publication checks are performed by this checkpoint's plan/test/apply/verify targets."
        ),
        "publication": (
            f"Implementation, browser regression, and viewport-review target are published as "
            f"`{BASE_COMMIT}` on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Native screen-reader announcement and physical keyboard behavior remain unverified.",
        "Physical output, human listening, and sustained target-device timing remain manual.",
        "Other browser flows and the documented remaining flagship crosswalk gaps remain open.",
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
    "category": "Browser chain-first editor workspace",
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
        raise ValueError("freshly published UI-14f33 implementation changed; reconcile first")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before recording the ledger")
    base_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    state = json.loads(base_text)
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("the published checkpoint is not UI-14f32")
    if len(state.get("completed_checkpoints", [])) != 497:
        raise ValueError("completed research count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 265:
        raise ValueError("active-goal research count changed; inspect before applying")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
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
        " UI-14f33 now docks the selected mapped editor beneath the sticky current-rig chain "
        "inside the catalog at 390x844, 800x900, and 1280x900; category/search, keyboard focus "
        "return, and local audio continuity pass. The next browser gap is validated numeric entry "
        "for legacy/non-descriptor controls. Screen-reader, physical-output, listening, and "
        "target-device gates remain unchanged."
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
        raise ValueError("current_checkpoint does not identify UI-14f33")
    if state.get("latest_audit") != RECORD:
        raise ValueError("latest_audit does not match UI-14f33")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous_checkpoint_commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f34")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, expected_count in (("completed_checkpoints", 498), ("active_goal_checkpoints", 266)):
        rows = state.get(key)
        if not isinstance(rows, list) or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not begin with UI-14f33")
        if len(rows) != expected_count:
            raise ValueError(f"{key} count changed unexpectedly")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f33 record")


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-ui14f33-", suffix=".tmp", delete=False,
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
    print("Published UI-14f33 chain-first editor checkpoint and UI-14f34 cursor verify on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if current.get("current_checkpoint", {}).get("name") == NAME:
        verify_published()
        print(f"UI-14f33 {action}: checkpoint is already published and current.")
        return
    base, base_text = base_state()
    expected = updated_state(base)
    planned_text = render_state_text(base_text, expected)
    if action == "plan":
        print(
            f"UI-14f33: completed {len(base['completed_checkpoints'])} -> "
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
        print("UI-14f33 research-state insertion, round-trip and 19-item queue checks pass.")
    else:
        current_text = STATE_PATH.read_text(encoding="utf-8")
        if current_text != base_text:
            raise ValueError("research-state.json changed; inspect before applying")
        write_atomic(planned_text)
        if json.loads(STATE_PATH.read_text(encoding="utf-8")) != expected:
            raise ValueError("applied research-state differs from the reviewed plan")
        print("Applied UI-14f33 research checkpoint atomically.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f33_chain_first_editor_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"UI-14f33 checkpoint failed: {error}") from error
