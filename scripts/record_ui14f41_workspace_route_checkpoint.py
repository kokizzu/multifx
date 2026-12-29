#!/usr/bin/env python3
"""Record the verified integrated workspace-route browser review."""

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
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-29"
BASE_COMMIT = "8dfadf1baa9ce04039b9aa2d54149aba1e98a643"
PREVIOUS_NAME = "Flagship browser scene assignment and Perform review — UI-14f40"
NAME = "Flagship integrated workspace route review — UI-14f41"
NEXT_FEATURE = (
    "UI-14f42: review A–B loop route navigation and target visibility at phone and desktop widths, "
    "reusing published A/B marking and playback tests. Check link focus, sticky-target alignment, "
    "and same-source/Worklet continuity. Keep native file-picker, screen-reader, output/listening, "
    "physical-controller, and quiet-host gates unchanged."
)
STATUS = (
    "The integrated Source/Play, Rig, Presets, Scenes, and Perform route is reviewed at phone and "
    "desktop widths with keyboard focus and local Guitar-TECHS audio continuity."
)

OLD_SCENE_ROUTE = (
    "UI-14f41 will review the integrated local-guitar workspace route from Source and Play through "
    "Rig, Presets, scenes/Perform and back at phone and desktop widths, checking navigation, focus "
    "and same-Worklet continuity. Physical controller feedback and listening remain open."
)
NEW_SCENE_ROUTE = (
    "UI-14f41 reviews the integrated local-guitar workspace route from Source and Play through Rig, "
    "Presets, Scenes, Perform and back at 390×844 and 1280×900. All five navigation links remain "
    "visible at phone width; real Enter follows Source/Play → Rig → Presets → Scenes → Perform → "
    "close → Source, and each step preserves the same local stereo Guitar-TECHS source and Worklet "
    "with 16 finite, non-silent 128-frame stereo blocks. The test verifies focused route links, "
    "sticky-target alignment and the opened Presets disclosure. Eight fresh captures were inspected, "
    "marked `-revied`, and removed through exact reviewed-scratch plan/apply. Fixed phone navigation "
    "clipping and a delayed scroll/focus race. Physical footswitch feedback, screen-reader behavior "
    "and listening remain open. UI-14f42 will review A–B loop navigation and target visibility at "
    "phone and desktop widths, reusing published loop playback/marking tests."
)
OLD_RESPONSIVE_ROUTE = (
    "UI-14f41 will review the integrated Source-to-Rig-to-Presets-to-Perform browser route at phone "
    "and desktop widths."
)
NEW_RESPONSIVE_ROUTE = (
    "UI-14f41 reviews the integrated Source/Play → Rig → Presets → Scenes/Perform route at 390×844 "
    "and 1280×900; all five navigation links fit on phone, route focus and sticky scroll alignment "
    "pass, and same-source/Worklet audio remains finite and non-silent across seven steps. UI-14f42 "
    "will review A–B loop route visibility and navigation. Native picker, screen-reader, contrast, "
    "physical output and device checks remain open."
)
NEW_VISUAL_ITEM = (
    "- [x] UI-14f41: `make -s web-test-ui14f41-workspace-route-review` passes at 390×844 and "
    "1280×900. All five workspace links fit at phone width; real Enter follows Source/Play → Rig → "
    "Presets → Scenes → Perform → close → Source with visible route focus and sticky-target alignment. "
    "One local stereo Guitar-TECHS source and Worklet persist through seven route steps, each followed "
    "by 16 finite, non-silent 128-frame stereo blocks. Eight captures were inspected, marked `-revied`, "
    "and removed through exact reviewed-scratch plan/apply. Fixed phone navigation clipping and a "
    "delayed scroll/focus race. Focused web, localization, artifact, cleanup, documentation, research, "
    "and diff checks pass. Implementation `8dfadf1baa9ce04039b9aa2d54149aba1e98a643` is published on "
    "upstream `main`. No DSP, defaults, or audio latency changed. Screen-reader, native picker, physical "
    "controller/output, human listening and device-timing checks remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser workspace navigation and playback review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md Source/Play, Rig, Presets, Scenes/Perform, navigation, "
            "focus, and responsive workspace crosswalk."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 390x844 and 1280x900 with local stereo Guitar-TECHS DI "
            "and the existing browser Worklet."
        ),
    },
    "feature": (
        "Review the integrated Source/Play → Rig → Presets → Scenes → Perform → Source route, "
        "workspace-link visibility, keyboard focus, sticky-target alignment, and audio continuity."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f41-workspace-route-review` passes at 390x844 and 1280x900. "
            "Real Chromium Enter events follow the seven-step route, open the Presets disclosure, "
            "and check visible current-link focus and sticky-target alignment. One local stereo "
            "Guitar-TECHS source and Worklet remain in place; each route step is followed by 16 "
            "finite, non-silent 128-frame stereo blocks. `make -s web-js-check web-test-workspace-route "
            "web-test-ui-workspace test-localization test-ui-review-artifact test-reviewed-scratch` "
            "passes, including 18 locale tests, 3 artifact tests, and 6 cleanup tests."
        ),
        "visual_review": (
            "Eight fresh screenshots across the Source/Play, Rig, Presets, Scenes, and Perform "
            "route at 390x844 and 1280x900 were inspected. All five navigation links fit at phone "
            "width, the focused route link is visible, sticky-target alignment is correct, and the "
            "Presets disclosure is open at its destination. Every image was marked `-revied` and "
            "removed through exact reviewed-scratch plan/apply."
        ),
        "repository_checks": (
            "`make -s test-docs research-verify` validates the synchronized crosswalk and "
            "research-state checkpoint; `git diff --check` passes."
        ),
        "resources": (
            "The browser review fixes workspace navigation only. No DSP algorithm, effect state, "
            "callback work, buffer, default, output conversion, or fixed audio latency changed. "
            "Finite/non-silent browser blocks do not establish physical output or human listening."
        ),
        "publication": (
            "The route review and phone-navigation corrections are published on upstream main in "
            "implementation commit 8dfadf1baa9ce04039b9aa2d54149aba1e98a643."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Physical footswitch labels/LEDs and hardware assignments remain device-gated.",
        "Native handset file-picker, screen-reader, endpoint routing/listening, and target-device timing remain manual or device-gated.",
        "The quiet-host-gated UI-14d2b suite and separate SYN-05/PitchEngine profiles remain deferred; do not retry a failed gated request.",
    ],
    "qualification": (
        "The seven route steps use keyboard navigation at two browser viewport sizes with a local "
        "stereo Guitar-TECHS fixture. Browser continuity and finite/non-silent output blocks do not "
        "establish native file-picker, screen-reader, physical-output, listening, or target-device behavior."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser workspace navigation and playback review",
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise ValueError(f"expected one {label}, found {count}")
    return text.replace(old, new, 1)


def update_crosswalk(text: str) -> str:
    text = replace_once(text, OLD_SCENE_ROUTE, NEW_SCENE_ROUTE, "scene-route continuation")
    text = replace_once(text, OLD_RESPONSIVE_ROUTE, NEW_RESPONSIVE_ROUTE, "responsive-route continuation")
    marker = "\nClose each item only after its screenshot is inspected"
    text = replace_once(text, marker, "\n" + NEW_VISUAL_ITEM + marker, "visual checklist insertion point")
    return text


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [
        index for index, line in enumerate(lines)
        if line.startswith("- [x] 2026-12-29 22:01 (0:13) UI-14f40:")
    ]
    if len(matches) != 1:
        raise ValueError(f"expected one implementation f40 entry, found {len(matches)}")
    if "UI-14f41:" in text:
        raise ValueError("implementation checklist already contains UI-14f41")
    lines.insert(matches[0] + 1, NEW_VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the published UI-14f41 implementation first")
    state_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    crosswalk_text = subprocess.run(
        ["git", "show", f"{head}:FLAGSHIP_EFFECT_COMPARISON.md"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    implementation_text = subprocess.run(
        ["git", "show", f"{head}:IMPLEMENTATION_CHECKLIST.md"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    state = json.loads(state_text)
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("the published checkpoint is not UI-14f40")
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if counts != (505, 273, 19):
        raise ValueError(f"research counts changed to {counts}; inspect before applying")
    if "UI-14f41 will review" not in crosswalk_text:
        raise ValueError("the published crosswalk does not leave UI-14f41 pending")
    if "UI-14f41:" in implementation_text:
        raise ValueError("the implementation checklist already contains UI-14f41")
    return state, state_text, crosswalk_text, implementation_text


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
        " UI-14f41 reviews Source/Play → Rig → Presets → Scenes → Perform → Source at 390x844 "
        "and 1280x900 with real keyboard Enter. All five nav links fit on phone; visible route "
        "focus, sticky-target alignment, and the opened Presets disclosure pass. One local stereo "
        "Guitar-TECHS source and Worklet remain across seven route steps, with 16 finite, "
        "non-silent 128-frame stereo blocks after each. Eight captures were inspected, marked "
        "-revied and removed through reviewed-scratch plan/apply. Fixed phone navigation clipping "
        "and a delayed scroll/focus race. No DSP, default, or audio latency changed. Physical "
        "controller, native picker, screen-reader, output/listening, and device timing remain open. "
        "Next: review A–B loop route navigation/target visibility, reusing the published loop playback tests."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f41")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f42")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, expected_count in (("completed_checkpoints", 506), ("active_goal_checkpoints", 274)):
        rows = state.get(key)
        if not isinstance(rows, list) or not rows or rows[0] != RECORD or len(rows) != expected_count:
            raise ValueError(f"{key} does not contain exactly the expected UI-14f41 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f41 record")


def write_atomic(path: Path, text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}.ui14f41-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, path)
        temporary_path = None
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    crosswalk_text = subprocess.run(
        ["git", "show", f"{head}:FLAGSHIP_EFFECT_COMPARISON.md"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    implementation_text = subprocess.run(
        ["git", "show", f"{head}:IMPLEMENTATION_CHECKLIST.md"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    state = json.loads(state_text)
    verify_state(state)
    if (
        NEW_SCENE_ROUTE not in crosswalk_text
        or NEW_RESPONSIVE_ROUTE not in crosswalk_text
        or NEW_VISUAL_ITEM not in crosswalk_text
        or OLD_SCENE_ROUTE in crosswalk_text
        or OLD_RESPONSIVE_ROUTE in crosswalk_text
    ):
        raise ValueError("published flagship crosswalk is missing the UI-14f41 closeout")
    if NEW_VISUAL_ITEM not in implementation_text:
        raise ValueError("published implementation checklist is missing the UI-14f41 closeout")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f41 crosswalk and research checkpoint verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    base, base_state_text, base_crosswalk_text, base_implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_state_text, expected)
    crosswalk_text = update_crosswalk(base_crosswalk_text)
    implementation_text = update_implementation(base_implementation_text)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current_crosswalk = CROSSWALK_PATH.read_text(encoding="utf-8")
    current_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
    if action == "plan":
        print(
            f"UI-14f41: completed {len(base['completed_checkpoints'])} -> "
            f"{len(expected['completed_checkpoints'])}; active goal "
            f"{len(base['active_goal_checkpoints'])} -> {len(expected['active_goal_checkpoints'])}; "
            "preserve 19 independent items. Update crosswalk and implementation evidence."
        )
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected:
            raise ValueError("serialized research checkpoint does not round-trip")
        if base["next_research"] != expected["next_research"]:
            raise ValueError("independent research queue changed")
        if current_text not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f41 plan")
        if current_crosswalk not in (base_crosswalk_text, crosswalk_text):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f41 plan")
        if current_implementation not in (base_implementation_text, implementation_text):
            raise ValueError("implementation checklist changed outside the guarded UI-14f41 plan")
        print("UI-14f41 documents, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current_text != base_state_text or current_crosswalk != base_crosswalk_text or current_implementation != base_implementation_text:
        if current_text == state_text and current_crosswalk == crosswalk_text and current_implementation == implementation_text:
            print("UI-14f41 apply: guarded closeout is already applied locally; publish it before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk_text)
    write_atomic(IMPLEMENTATION_PATH, implementation_text)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f41 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f41_workspace_route_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
