#!/usr/bin/env python3
"""Record and verify the tablet-width categorized Add/Keep UI review."""

from __future__ import annotations

import copy
import json
from pathlib import Path

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "41d9eab763a45625647d35040db49346a1ed3d7e"
PREVIOUS_NAME = "Flagship tablet categorized Add/Replace review — UI-14f66"
NAME = "Flagship tablet categorized Add/Keep and Edit next review — UI-14f67"
NEXT_FEATURE = (
    "UI-14: continue the next unreviewed browser/WASM flow against the flagship crosswalk; native file-picker, "
    "OS screen-reader, physical output/listening, and device checks remain manual or device-gated."
)
STATUS = (
    "At 800x900, keyboard Add without replacing a block searches and selects Vibrato from the Modulation group, "
    "previews it, and keeps it as block 2 of 2. The new block receives visible focus; Enter on Edit next opens the "
    "Vibrato editor with its Rate control focused at the 5.0 Hz default. The same local Guitar-TECHS source and "
    "Worklet continue through the 256-frame transition with finite, non-silent captured blocks."
)
BUILD_EVIDENCE = (
    " UI-14f67 verifies the tablet 800x900 successful Add/Keep path: Add without replacing a block, search and "
    "select Vibrato in the Modulation group (two matches), Preview, then Keep. The active chain preserves its prior "
    "block and places Vibrato second; focus returns to the kept block. The same local Guitar-TECHS source and Worklet "
    "continue through the 256-frame transition. The live preview displays 1.6 KiB of Vibrato-owned state and coarse "
    "browser readings of 0.426% average / 37.500% peak for the block and 8.949% average / 37.500% peak for the whole "
    "callback; these timer-limited readings are not target-device estimates."
)
EDIT_EVIDENCE = (
    " UI-14f67 verifies the explicit Edit next → Vibrato handoff after Keep: keyboard Enter opens the selected "
    "Vibrato editor, focuses Rate at its 5.0 Hz default, and keeps the same source and Worklet active. Rate and "
    "depth controls, wet mix, and the Add/Keep result remain visible together."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f67 checks the successful Add/Keep and editor handoff at 800x900. The categorized search, kept-block "
    "status, previous-effect context, selected Vibrato editor, and Add panel remain visible below sticky navigation; "
    "no horizontal document overflow occurs. Source, search, grouped selector, Preview, Keep, and Cancel targets "
    "measure 44 px. The 92,164 B screenshot was visually inspected, marked -revied, and removed through exact "
    "reviewed-scratch plan/apply (SHA256 "
    "25c306539ceff3cd9558a3fd604f12b6e6e84deb5b1103e3c5bb3fe5e483e67d); its exact empty task directory was "
    "separately planned and removed."
)
VISUAL_ITEM = (
    "- [x] UI-14f67: make -s web-test-ui14f67-tablet-add-keep-review passes at 800x900, including web-js-check. "
    "Keyboard Add without replacing a block searches the Modulation group for Vibrato among two matches, previews "
    "the change, and chooses Keep. Vibrato is committed as block 2 of 2 and receives visible focus; Enter on the "
    "named Edit next → Vibrato action opens its mapped editor with Rate focused at the 5.0 Hz default. The same "
    "local Guitar-TECHS source and Worklet remain active through the 256-frame transition and 65 captured 128-frame "
    "blocks are finite and non-silent. The preview reports 1.6 KiB state and coarse browser readings of 0.426% "
    "average / 37.500% peak for block DSP and 8.949% average / 37.500% peak for the whole callback; timer-limited "
    "measurements do not establish target-device cost. The screenshot shows the previous-effect context, Vibrato "
    "editor, kept status, and Add controls below sticky navigation without horizontal overflow. It was inspected, "
    "marked -revied, and removed with exact reviewed-scratch plan/apply (92,164 B; SHA256 "
    "25c306539ceff3cd9558a3fd604f12b6e6e84deb5b1103e3c5bb3fe5e483e67d); the exact empty output directory was "
    "also planned and removed. test-ui-review-artifact passes 3/3 and test-reviewed-scratch 6/6. No production UI "
    "or DSP changed. Native picker, OS screen-reader, physical output/listening, and device timing remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser categorized Add/Keep and mapped-editor review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md build-rig/effect-discovery, chain-editing, and responsive/accessibility "
            "rows; compact successful Add/Keep and Edit next coverage UI-14f52–f54 and tablet Add/Replace UI-14f66."
        ),
        "runtime": (
            "Headless browser on Linux at 800x900 with muted output and local stereo Guitar-TECHS DI fixture "
            "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav."
        ),
    },
    "feature": (
        "Verify tablet categorized Add/Keep, signal-order insertion, keyboard focus, Edit next, sane Vibrato default, "
        "resource feedback, and continuous local audio."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f67-tablet-add-keep-review passes with web-js-check. Search exposes two "
            "Modulation matches and selects Vibrato; Preview accepts one 256-frame transition; Keep commits ordered "
            "effect IDs 6,19 and returns visible focus to Vibrato; Enter on Edit next opens the mapped editor with "
            "Rate focused at 5.0 Hz. The same source and Worklet remain active through 65 finite, non-silent "
            "128-frame blocks at 800x900."
        ),
        "resources": (
            "The visible preview reports 1.6 KiB of Vibrato-owned state. Its current browser diagnostics sample "
            "reports coarse block DSP at 0.426% average / 37.500% peak and whole-callback usage at 8.949% average / "
            "37.500% peak. These browser timer-limited observations are not exact per-effect processing cost, "
            "physical-device measurements, or target-device guarantees. No production DSP, state, callback, or "
            "latency code changed."
        ),
        "visual_review": (
            "The fresh 800x900 screenshot shows the previous-effect context, focused Vibrato Rate at 5.0 Hz, the "
            "kept status, and the categorized Add controls. Automated geometry checks place the neighbor row at least "
            "4 px below sticky navigation, keep the Rate control in the viewport, and reject horizontal overflow. "
            "The 92,164 B image was visually inspected, marked -revied, and removed with exact reviewed-scratch "
            "plan/apply (SHA256 25c306539ceff3cd9558a3fd604f12b6e6e84deb5b1103e3c5bb3fe5e483e67d); its exact empty "
            "task directory was separately planned and removed."
        ),
        "repository_checks": (
            "make -s web-test-ui14f67-tablet-add-keep-review web-js-check test-ui-review-artifact "
            "test-reviewed-scratch passes; artifact tests pass 3/3 and cleanup tests pass 6/6. The browser target "
            "itself includes web-js-check."
        ),
        "publication": "The review target is published on upstream main; this crosswalk and research closeout is recorded separately.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Native file-picker interaction, OS screen-reader behavior, physical output/listening, and target-device runtime/timing remain manual or gated.",
    ],
    "qualification": (
        "Headless browser output is muted; finite non-silent samples establish audio continuity, not human listening. "
        "The browser resource figures have coarse timing resolution and do not predict physical-device performance. "
        "Browser keyboard/focus evidence does not establish native picker or OS screen-reader behavior."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser categorized Add/Keep and mapped-editor review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f67" in line:
        raise ValueError("crosswalk row already contains UI-14f67")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("crosswalk row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_row(text, "| Build a rig and discover effects |", BUILD_EVIDENCE)
    text = append_row(text, "| Edit the chain and parameters |", EDIT_EVIDENCE)
    return append_row(text, "| Verify responsive and accessible interaction |", RESPONSIVE_EVIDENCE)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f66:")]
    if len(matches) != 1 or any("UI-14f67:" in line for line in lines):
        raise ValueError(f"expected one UI-14f66 entry and no UI-14f67; found {len(matches)}")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f67 review target first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (531, 299, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f67 is already recorded in research-state")
    if "UI-14f66" not in crosswalk_text or "UI-14f67" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f66 state")
    if "UI-14f66" not in implementation_text or "UI-14f67" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f66 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result[key]
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError(f"{key} must remain a list of checkpoint objects")
        rows.insert(0, copy.deepcopy(RECORD))
    if len(result["next_research"]) != 19:
        raise ValueError("the independent research queue changed")
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f67 verifies the tablet successful Add/Keep plus explicit Edit next handoff, the 5.0 Hz Vibrato "
        "default, same-source Worklet continuity, and a visually reviewed 800x900 capture. Its coarse browser "
        "resource sample is not a physical-device or target-device estimate."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in ("previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit",
                "continuation_cursor", "updated"):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("format-preserving research-state output differs from planned state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f67")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published UI-14f67 review target")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on the browser crosswalk review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 532), ("active_goal_checkpoints", 300)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f67 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f67 record")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    verify_state(state)
    if any(item not in crosswalk for item in (BUILD_EVIDENCE, EDIT_EVIDENCE, RESPONSIVE_EVIDENCE)) or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk/checklist is missing UI-14f67 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f67 tablet Add/Keep and Edit next evidence verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    base, base_state_text, base_crosswalk, base_implementation = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_state_text, expected)
    crosswalk = update_crosswalk(base_crosswalk)
    implementation = update_implementation(base_implementation)
    current_state = STATE_PATH.read_text(encoding="utf-8")
    current_crosswalk = CROSSWALK_PATH.read_text(encoding="utf-8")
    current_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
    if action == "plan":
        print("UI-14f67 closeout: completed 531 -> 532; active goal 299 -> 300; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f67 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f67 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f67 plan")
        print("UI-14f67 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if (current_state, current_crosswalk, current_implementation) != (
        base_state_text, base_crosswalk, base_implementation,
    ):
        if (current_state, current_crosswalk, current_implementation) == (state_text, crosswalk, implementation):
            print("UI-14f67 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f67 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f67_tablet_add_keep_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from exc
