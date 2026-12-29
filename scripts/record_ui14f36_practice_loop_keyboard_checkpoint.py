#!/usr/bin/env python3
"""Record the verified browser A/B practice-loop review with local guitar."""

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
BASE_COMMIT = "d21abc324e9c179f294a007eb0ea5b836d90b46e"
PREVIOUS_NAME = "Flagship browser keyboard entry and focus for legacy numeric controls — UI-14f35"
NAME = "Flagship browser A/B practice loop on local guitar — UI-14f36"
NEXT_FEATURE = (
    "UI-14f37: review the categorized effect-picker add/replace and cancellation flow at phone and "
    "desktop widths while local Guitar-TECHS playback continues. Check keyboard focus, category/search, "
    "and that a canceled replacement leaves the active rig unchanged."
)
STATUS = (
    "The local stereo Guitar-TECHS A/B practice loop passes keyboard marking, Tab focus, loop playback, "
    "Stop, and resume without replacing the Worklet. Mobile and desktop controls fit with visible focus."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser local-audio practice and keyboard review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": "HeadRush Prime User Guide 5.2 is listed; the cited FAQ documents the touch rig and performance surface.",
        "runtime": (
            "HeadlessChrome 151 on Linux at 390x844 and 1280x900; local prerecorded stereo "
            "Guitar-TECHS DI, muted output, with keyboard actions sent through Chrome DevTools Protocol."
        ),
    },
    "feature": (
        "Review A/B phrase marking, Tab focus, loop enable/playback, Stop/resume, responsive controls, "
        "and processed audio continuity against the HeadRush Prime practice-flow reference."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-practice-loop-keyboard-review` passes at 390x844 and 1280x900 with the "
            "72.50-second, 48 kHz stereo Guitar-TECHS DI. Real Chromium Enter marks A and B, Tab moves "
            "from Set A to Set B with visible focus, and Enter drives Stop, loop enable, Play, Stop, and "
            "resume. Both viewports observe three loop wraps and 0 silent/invalid blocks among 440 and "
            "616 measured 128-frame blocks. The same source remains during marking, the same Worklet "
            "remains through loop/resume, and resume retains the stopped offset and exact A/B points. "
            "`make -s web-test-practice-position` also passes on the real local fixture; "
            "`make -s web-smoke-practice-loop` passes its separate synthetic-WAV regression."
        ),
        "visual_review": (
            "Fresh 390x844 and 1280x900 captures show the enabled A/B loop and visible keyboard focus. "
            "All three practice controls are at least 44 px high; status and title do not overlap, "
            "controls do not overlap, and the document has no horizontal overflow. Both screenshots "
            "were inspected, marked with the exact `-revied` suffix, and removed through reviewed-scratch "
            "plan/apply. No screenshot or video is tracked."
        ),
        "resources": (
            "This adds browser acceptance coverage only, not a production DSP effect or audio-path change. "
            "Incremental callback DSP CPU is 0%; additional effect state is +0 B; no fixed latency was "
            "added. Browser test/control CPU and UI memory are unmeasured. Muted HeadlessChrome proves "
            "finite, non-silent block continuity, not endpoint routing or human listening."
        ),
        "repository_checks": (
            "`make -s web-js-check web-test-practice-loop-keyboard-review` passes at both viewports; "
            "`make -s test-ui-review-artifact test-reviewed-scratch` passes 3/3 and 6/6. The test "
            "checkpoint verifies JSON round-trip and preservation of the 19-item independent queue."
        ),
        "publication": f"Browser keyboard review coverage is published as `{BASE_COMMIT}` on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Native OS file-picker behavior and physical keyboard/screen-reader feedback remain unverified.",
        "Physical output routing, human listening, and target-device timing remain manual.",
        "This HeadRush-inspired flow review does not establish full flagship UI parity.",
    ],
    "qualification": (
        "The local file is supplied through the browser file input from a checked-in fixture; native file "
        "chooser cancellation is not simulated. The review verifies one browser flow and is not a claim "
        "of exact HeadRush Prime parity or physical audio continuity."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser local-audio practice and keyboard review",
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
        raise ValueError("published UI-14f36 implementation changed; reconcile first")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before recording the ledger")
    base_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    state = json.loads(base_text)
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("the published checkpoint is not UI-14f35")
    if len(state.get("completed_checkpoints", [])) != 500:
        raise ValueError("completed research count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 268:
        raise ValueError("active-goal research count changed; inspect before applying")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    comparison = (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8")
    if "UI-14f35 verifies Studio Pan Delay BPM" not in comparison:
        raise ValueError("flagship comparison does not record the f35 result")
    if "UI-14f36 is next: review A/B marking" not in comparison:
        raise ValueError("flagship comparison does not preserve the f36 review")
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
        " UI-14f36 verifies local Guitar-TECHS A/B marking, keyboard focus, loop playback, Stop/resume, "
        "44 px controls, no overlap/overflow, and 0 silent/invalid output blocks across three wraps at "
        "390x844 and 1280x900. The same Worklet remains across loop and resume; screenshots were "
        "reviewed and removed. Next is the categorized effect-picker add/replace and cancellation flow. "
        "Native file chooser, physical keyboard/screen-reader, physical output/listening and device "
        "timing remain open."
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
        raise ValueError("current_checkpoint does not identify UI-14f36")
    if state.get("latest_audit") != RECORD:
        raise ValueError("latest_audit does not match UI-14f36")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous_checkpoint_commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f37")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, expected_count in (("completed_checkpoints", 501), ("active_goal_checkpoints", 269)):
        rows = state.get(key)
        if not isinstance(rows, list) or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not begin with UI-14f36")
        if len(rows) != expected_count:
            raise ValueError(f"{key} count changed unexpectedly")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f36 record")


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-ui14f36-", suffix=".tmp", delete=False,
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
    print("Published UI-14f36 keyboard practice-loop checkpoint and UI-14f37 cursor verify on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if current.get("current_checkpoint", {}).get("name") == NAME:
        verify_published()
        print(f"UI-14f36 {action}: checkpoint is already published and current.")
        return
    base, base_text = base_state()
    expected = updated_state(base)
    planned_text = render_state_text(base_text, expected)
    if action == "plan":
        print(
            f"UI-14f36: completed {len(base['completed_checkpoints'])} -> "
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
        print("UI-14f36 research-state insertion, round-trip and 19-item queue checks pass.")
    else:
        current_text = STATE_PATH.read_text(encoding="utf-8")
        if current_text != base_text:
            raise ValueError("research-state.json changed; inspect before applying")
        write_atomic(planned_text)
        if json.loads(STATE_PATH.read_text(encoding="utf-8")) != expected:
            raise ValueError("applied research-state differs from the reviewed plan")
        print("Applied UI-14f36 research checkpoint atomically.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f36_practice_loop_keyboard_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"UI-14f36 checkpoint failed: {error}") from error
