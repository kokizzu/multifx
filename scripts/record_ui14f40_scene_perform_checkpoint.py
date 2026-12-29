#!/usr/bin/env python3
"""Record the verified tablet and desktop scene/Perform browser review."""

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
BASE_COMMIT = "0465f0226fcd8a00e273b4920d5774f866eb95d8"
PREVIOUS_NAME = "Flagship browser unsupported-preset rejection and supported-order review — UI-14f39"
NAME = "Flagship browser scene assignment and Perform review — UI-14f40"
NEXT_FEATURE = (
    "UI-14f41: review the integrated local-guitar workspace route from Source and Play through "
    "Rig, Presets, scenes/Perform and back at phone and desktop widths, checking navigation, "
    "focus and same-Worklet continuity. Keep physical controller, screen-reader, output/listening, "
    "and quiet-host gates unchanged."
)
STATUS = (
    "Scene recall, pending-playback feedback, switch assignments, and the locked Perform view are "
    "reviewed at tablet and desktop widths with local Guitar-TECHS playback continuity."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser scenes, assignment, and performance review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md Stadium, HeadRush Prime, and XRecer XR1 scene, "
            "assignment, Perform, and responsive interaction crosswalk."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 800x900 and 1280x900 with local stereo Guitar-TECHS DI "
            "and the existing browser Worklet."
        ),
    },
    "feature": (
        "Review scene labels and recall, pending-playback feedback, eight switch assignments, "
        "keyboard focus, Stop/Panic mute, responsive layout, sticky navigation, and audio continuity."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-scene-tablet-desktop-review` passes all six tablet/desktop runs. "
            "Scene recall asserts `scene.status.loadedPending` while playback is stopped and "
            "checks the sticky navigation background is opaque. Live recall retains the same "
            "source and Worklet with minimum 128-frame RMS 0.013979951. Keyboard assignment "
            "save, rejected storage write, and reset preserve all scene slots and retain the "
            "same source/Worklet with 16 finite non-silent 128-frame stereo blocks after each "
            "action. Perform keyboard recall, Stop, Panic mute/release, and exit/reopen pass; "
            "the mute tail peak is zero and 16 finite non-silent blocks follow recall/release. "
            "The view asserts eight switches, 44 px controls, visible 2 px focus, and no page "
            "or scene-bank overflow. `make -s web-js-check test-localization web-test-scene-performance "
            "web-test-scene-mapping test-ui-review-artifact test-reviewed-scratch` passes, "
            "including 18 localization tests, 3 artifact tests, and 6 cleanup tests."
        ),
        "visual_review": (
            "Fresh scene-bank, switch-assignment, and Perform captures at 800x900 and 1280x900 "
            "show readable eight-slot labels, two-column tablet and four-column desktop "
            "assignments, visible keyboard focus, and all eight Perform tiles with Stop and "
            "Panic mute. The sticky navigation no longer lets scrolled text show through. "
            "All six images were inspected, marked with exact `-revied`, and removed with the "
            "reviewed-scratch plan/apply flow; the empty output directory was also removed."
        ),
        "repository_checks": (
            "`make -s test-docs research-verify` validates the synchronized crosswalk and "
            "research-state checkpoint."
        ),
        "resources": (
            "Only sticky-navigation opacity and browser acceptance tests changed. No DSP "
            "algorithm, effect state, callback work, buffer, default, output conversion, or "
            "fixed latency changed. Finite/non-silent browser captures do not establish physical "
            "controller feedback or human listening."
        ),
        "publication": (
            "The browser review target, pending-playback regression, and opaque-navigation fix "
            "are published on upstream main in the implementation commit."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Physical footswitch labels/LEDs and hardware assignments remain device-gated.",
        "Native handset file-picker, screen-reader, endpoint routing/listening, and target-device timing remain manual or device-gated.",
        "The quiet-host-gated UI-14d2b suite and separate SYN-05/PitchEngine profiles remain deferred; do not retry a failed gated request.",
    ],
    "qualification": (
        "The browser UI has eight on-screen assignment tiles; this does not establish a separate "
        "LCD above a physical footswitch or behavior on a processor. The pending status is "
        "verified before playback starts. Browser audio continuity and a zero mute-tail sample "
        "peak are automated checks, not listening or device-timing guarantees."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser scenes, assignment, and performance review",
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def base_state() -> tuple[dict[str, object], str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the published UI-14f40 implementation first")
    base_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    state = json.loads(base_text)
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("the published checkpoint is not UI-14f39")
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if counts != (504, 272, 19):
        raise ValueError(f"research counts changed to {counts}; inspect before applying")
    comparison = (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8")
    if "UI-14f40 verifies the scene bank" not in comparison or "UI-14f41 will review" not in comparison:
        raise ValueError("comparison does not record the UI-14f40 result and UI-14f41 continuation")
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
        " UI-14f40 reviews scene bank, switch assignments and Perform at 800x900 and 1280x900. "
        "All eight scene names remain readable; the assignment grid adapts from two columns to "
        "four and retains visible 2 px keyboard focus. Perform shows eight tiles, the last "
        "recalled state, Stop and Panic mute. Stopped playback shows `scene.status.loadedPending`; "
        "live scene recall preserves the Guitar-TECHS source and Worklet. Assignment save, "
        "storage-failure rejection and reset preserve scene slots and the source/Worklet, with "
        "16 finite non-silent 128-frame stereo blocks after each action. Panic mute has a zero "
        "tail peak and finite non-silent output resumes after release. Sticky navigation is "
        "opaque and is covered by a regression assertion. Six captures were reviewed, marked "
        "-revied and removed. No DSP, state, callback or latency changed. Physical switch/LED "
        "feedback remains gated. Next is the integrated browser Source/Play → Rig → Presets → "
        "scenes/Perform route at phone and desktop widths."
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
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f40")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published UI-14f40 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f41")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, expected_count in (("completed_checkpoints", 505), ("active_goal_checkpoints", 273)):
        rows = state.get(key)
        if not isinstance(rows, list) or not rows or rows[0] != RECORD or len(rows) != expected_count:
            raise ValueError(f"{key} does not contain exactly the expected UI-14f40 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f40 record")


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-ui14f40-", suffix=".tmp", delete=False,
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
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    published = json.loads(subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout)
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    verify_state(published)
    if current != published:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f40 scene/Perform checkpoint and UI-14f41 continuation verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if current.get("current_checkpoint", {}).get("name") == NAME:
        base, _ = base_state()
        if current != updated_state(base):
            raise ValueError("locally applied UI-14f40 checkpoint differs from the guarded plan")
        verify_state(current)
        print(f"UI-14f40 {action}: guarded checkpoint is already applied locally; publish it before verification.")
        return
    base, base_text = base_state()
    expected = updated_state(base)
    planned_text = render_state_text(base_text, expected)
    if action == "plan":
        print(
            f"UI-14f40: completed {len(base['completed_checkpoints'])} -> "
            f"{len(expected['completed_checkpoints'])}; active goal "
            f"{len(base['active_goal_checkpoints'])} -> {len(expected['active_goal_checkpoints'])}; "
            "preserve 19 independent items."
        )
        print(f"Next browser flow: {NEXT_FEATURE}")
    elif action == "test":
        if expected["next_research"] != base["next_research"]:
            raise ValueError("independent research queue changed")
        verify_state(expected)
        if json.loads(planned_text) != expected:
            raise ValueError("serialized checkpoint does not round-trip")
        print("UI-14f40 research-state insertion, round-trip and 19-item queue checks pass.")
    else:
        if STATE_PATH.read_text(encoding="utf-8") != base_text:
            raise ValueError("research-state.json changed; inspect before applying")
        write_atomic(planned_text)
        if json.loads(STATE_PATH.read_text(encoding="utf-8")) != expected:
            raise ValueError("applied research-state differs from the reviewed plan")
        print("Applied UI-14f40 research checkpoint atomically.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f40_scene_perform_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
