#!/usr/bin/env python3
"""Record the verified categorized effect replacement browser review."""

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
BASE_COMMIT = "a83a20b7715cc4e1ed7182b14eb214083a2f3b83"
PREVIOUS_NAME = "Flagship browser A/B practice loop on local guitar — UI-14f36"
NAME = "Flagship browser categorized effect replacement and cancellation — UI-14f37"
NEXT_FEATURE = (
    "UI-14f38: review live-rig block reorder as one browser flow against AXOM/Stadium/XR1. "
    "Use local Guitar-TECHS playback at phone, tablet, and desktop widths; verify keyboard and "
    "pointer/touch reorder, visible signal order, fixed routing limits, and unchanged source/Worklet."
)
STATUS = (
    "The categorized Add/Replace picker is searchable and its keyboard replacement/cancellation "
    "flow passes at phone and desktop widths while local Guitar-TECHS playback continues. Cancel "
    "restores the exact rig and retains the same source and Worklet."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser categorized effect discovery and live-rig review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": "Current FLAGSHIP_EFFECT_COMPARISON.md AXOM MAX, Helix Stadium XL, and XRecer XR1 effect-discovery crosswalk.",
        "runtime": "HeadlessChrome 151 on Linux at 390x844 and 1280x900 with local stereo Guitar-TECHS DI; real keyboard events via Chrome DevTools Protocol.",
    },
    "feature": (
        "Review grouped effect search, Add/Replace keyboard interaction, responsive controls, "
        "cancel restoration, and live audio continuity in the active rig."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-rig-replace-keyboard-review` passes at 390x844 and 1280x900. "
            "Searching `Transparent Overdrive` finds the Drive group; real Chromium keyboard "
            "navigation opens Replace, edits the search, selects a filtered effect, previews, and "
            "cancels. Cancel restores the exact rig. The same Guitar-TECHS source and Worklet "
            "remain active; both Add/Replace transitions retain their existing 256-frame switch. "
            "There are 0 silent or invalid blocks among 185 mobile and 177 desktop 128-frame "
            "captures. All tested controls are 44 px high; there is no page overflow or control overlap."
        ),
        "visual_review": (
            "Fresh phone and desktop captures show the categorized searchable picker, focused "
            "keyboard controls, and usable Replace/Cancel actions. Both images were inspected, "
            "marked with the exact `-revied` suffix, and removed through reviewed-scratch plan/apply; "
            "no screenshot or video is tracked."
        ),
        "repository_checks": (
            "`make -s web-js-check test-localization web-test-ui-workspace test-ui-review-artifact` "
            "passes; localization is 18/18 and artifact checks are 3/3. The project review also "
            "confirms category grouping, focus behavior, exact cancel restoration, and local playback."
        ),
        "resources": (
            "This adds a browser control-path search filter and review coverage only. No DSP "
            "algorithm, audio state, callback work, buffer, endpoint conversion, effect default, or "
            "fixed latency changed. The existing replacement switch remains 256 frames. Browser "
            "control-path CPU and DOM memory are unmeasured."
        ),
        "publication": f"The searchable effect picker and keyboard review are published as `{BASE_COMMIT}` on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Native file-picker behavior, physical keyboard, and screen-reader feedback remain unverified.",
        "Physical output routing, human listening, and sustained target-device timing remain manual.",
        "This single browser flow does not establish complete flagship UI parity.",
    ],
    "qualification": (
        "The filter narrows existing grouped catalog choices and does not change effect membership. "
        "Muted HeadlessChrome output proves finite, non-silent block continuity rather than endpoint "
        "routing or human listening. The flow is not a claim of vendor UI parity."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser categorized effect discovery and live-rig review",
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def base_state() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the published UI-14f37 implementation first")
    base_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    state = json.loads(base_text)
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("the published checkpoint is not UI-14f36")
    if (len(state.get("completed_checkpoints", [])), len(state.get("active_goal_checkpoints", [])), len(state.get("next_research", []))) != (501, 269, 19):
        raise ValueError("research counts changed; inspect before applying")
    comparison = (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8")
    if not any(marker in comparison for marker in (
        "UI-14f37 is next: review category/search",
        "UI-14f37 verifies searchable category-grouped Add/Replace",
    )):
        raise ValueError("comparison does not contain the UI-14f37 row")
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
        " UI-14f37 adds categorized search and verifies keyboard Add/Replace/cancel at 390x844 and "
        "1280x900 while local Guitar-TECHS playback continues. Cancel restores the exact rig; the "
        "same source and Worklet remain, with 256-frame switching and 0 silent/invalid blocks. All "
        "tested controls are 44 px; reviewed screenshots were removed. Next is the active-rig reorder "
        "flow at phone, tablet, and desktop widths. Native picker, screen-reader, endpoint listening, "
        "and target-device timing remain open."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in ("previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit", "continuation_cursor", "updated"):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("format-preserving research-state output differs from the planned state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f37")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f37 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f38")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, expected_count in (("completed_checkpoints", 502), ("active_goal_checkpoints", 270)):
        rows = state.get(key)
        if not isinstance(rows, list) or not rows or rows[0] != RECORD or len(rows) != expected_count:
            raise ValueError(f"{key} does not contain exactly the expected UI-14f37 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f37 record")


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
                                         prefix=".research-state-ui14f37-", suffix=".tmp", delete=False) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
        temporary_path = None
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    published = json.loads(subprocess.run(["git", "show", f"{head}:research-state.json"], cwd=ROOT,
                                          check=True, capture_output=True, text=True).stdout)
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    verify_state(published)
    if current != published:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f37 effect-picker checkpoint and UI-14f38 cursor verify on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if current.get("current_checkpoint", {}).get("name") == NAME:
        if action == "verify":
            verify_published()
            return
        base, _ = base_state()
        if current != updated_state(base):
            raise ValueError("locally applied UI-14f37 checkpoint differs from the guarded plan")
        verify_state(current)
        print(f"UI-14f37 {action}: guarded checkpoint is already applied locally; publish it before verification.")
        return
    base, base_text = base_state()
    expected = updated_state(base)
    planned_text = render_state_text(base_text, expected)
    if action == "plan":
        print(f"UI-14f37: completed {len(base['completed_checkpoints'])} -> {len(expected['completed_checkpoints'])}; active goal {len(base['active_goal_checkpoints'])} -> {len(expected['active_goal_checkpoints'])}; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
    elif action == "test":
        if expected["next_research"] != base["next_research"]:
            raise ValueError("independent research queue changed")
        verify_state(expected)
        if json.loads(planned_text) != expected:
            raise ValueError("serialized checkpoint does not round-trip")
        print("UI-14f37 research-state insertion, round-trip and 19-item queue checks pass.")
    else:
        if STATE_PATH.read_text(encoding="utf-8") != base_text:
            raise ValueError("research-state.json changed; inspect before applying")
        write_atomic(planned_text)
        if json.loads(STATE_PATH.read_text(encoding="utf-8")) != expected:
            raise ValueError("applied research-state differs from reviewed plan")
        print("Applied UI-14f37 research checkpoint atomically.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f37_rig_replace_keyboard_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
