#!/usr/bin/env python3
"""Record and verify the tablet-width categorized Add/Replace UI review."""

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
BASE_COMMIT = "b8df1054b90e328b269f15918fe393895547fc36"
PREVIOUS_NAME = "Flagship tablet saved-preset review and Apply — UI-14f65"
NAME = "Flagship tablet categorized Add/Replace review — UI-14f66"
NEXT_FEATURE = (
    "UI-14: continue the next unreviewed browser/WASM flow against the flagship crosswalk; native file-picker, "
    "OS screen-reader, physical output/listening, and device checks remain manual or device-gated."
)
STATUS = (
    "At 800x900, keyboard Replace filters the grouped effect picker to Transparent Overdrive in Drive, previews "
    "the atomic 256-frame replacement, then Cancel restores the exact rig and original block focus. The same local "
    "Guitar-TECHS source and Worklet remain active through both transitions with finite, non-silent captured blocks."
)
BUILD_EVIDENCE = (
    " UI-14f66 reviews categorized Add/Replace at 800x900: keyboard Replace on Studio Compressor, search for "
    "Transparent Overdrive, confirm the sole Drive-category candidate, Preview, then Cancel. Cancel restores the "
    "exact prior enabled-block set and original active-block focus while retaining the same local Guitar-TECHS "
    "source and Worklet."
)
EDIT_EVIDENCE = (
    " UI-14f66 verifies keyboard focus through search, the grouped selector, and Preview; after Preview, Keep receives "
    "focus and Tab moves to Cancel with visible focus. Preview and Cancel controls each measure 44 px high without "
    "overlap; Cancel announces restoration and returns focus to the original block. Across both 256-frame transitions, "
    "184 captured 128-frame blocks are finite and non-silent."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f66 tablet capture at 800x900 shows the categorized Add/Replace panel, Studio Compressor source, "
    "Transparent Overdrive search/result, focused selector, and cancellation status without horizontal clipping. "
    "All measured source/search/selector/Preview controls fit within the panel at 44 px high; Keep/Cancel are "
    "separately measured while the preview is active. The 94,852 B screenshot was visually inspected, marked "
    "`-revied`, and removed with exact reviewed-scratch plan/apply (SHA256 "
    "`a6e9402336e0a21a956ce1d473df2b88de13e5da6078e4a97d6bf6fc304da3d5`)."
)
VISUAL_ITEM = (
    "- [x] UI-14f66: `make -s web-test-ui14f66-tablet-add-replace-review` passes at 800x900, including `web-js-check`. "
    "Keyboard Replace selects Studio Compressor, search narrows the grouped picker to Transparent Overdrive · Drive, "
    "and Preview starts the atomic change. Cancel restores the exact rig, live Guitar-TECHS source and Worklet, and "
    "focus to the original block. Both 256-frame transitions retain 184 finite, non-silent 128-frame blocks. All "
    "source/search/selector/Preview controls measure 44 px high and fit within the panel; active-preview Keep/Cancel "
    "measure 44 px and do not overlap. The 800x900 screenshot shows the selected effect and visible focus, cancellation "
    "status, and no horizontal clipping. It was inspected, marked `-revied`, and removed with exact reviewed-scratch "
    "plan/apply (94,852 B; SHA256 `a6e9402336e0a21a956ce1d473df2b88de13e5da6078e4a97d6bf6fc304da3d5`); its empty "
    "task directory was separately planned and removed. `test-ui-review-artifact` passes 3/3 and `test-reviewed-scratch` "
    "6/6. No production UI, DSP, memory, or playback latency changed. Native file-picker, screen-reader, physical "
    "output/listening, and device timing remain unverified."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser categorized Add/Replace review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md build-rig/effect-discovery, chain-editing, and responsive/accessibility "
            "rows; compact categorized Add/Replace UI-14f51 and tablet preset flows UI-14f62–f65."
        ),
        "runtime": (
            "Headless browser on Linux at 800x900 with muted output and the local stereo Guitar-TECHS DI fixture "
            "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav."
        ),
    },
    "feature": "Review the tablet categorized Add/Replace keyboard, Preview/Cancel, focus, and playback flow.",
    "verification": {
        "automated": (
            "`make -s web-test-ui14f66-tablet-add-replace-review` passes with `web-js-check`. Search narrows to "
            "Transparent Overdrive in Drive; Preview and Cancel each transition both replacement blocks over 256 "
            "frames; Cancel restores the exact initial rig and active-block focus. The same source/Worklet remain "
            "active, with 184 finite, non-silent captured 128-frame blocks at 800x900. Source, search, grouped "
            "selector, and Preview controls are 44 px high; measured Keep/Cancel are 44 px, non-overlapping, and "
            "inside the panel."
        ),
        "visual_review": (
            "The 800x900 capture shows the selected replacement search/result, focused grouped selector, Preview "
            "action, cancellation announcement, and downstream scene controls without document horizontal overflow. "
            "The 94,852 B image was inspected, marked `-revied`, then removed using exact reviewed-scratch plan/apply "
            "(SHA256 a6e9402336e0a21a956ce1d473df2b88de13e5da6078e4a97d6bf6fc304da3d5); its empty task directory "
            "was separately planned and removed."
        ),
        "repository_checks": (
            "`make -s web-test-ui14f66-tablet-add-replace-review`, `test-ui-review-artifact` (3/3), "
            "`test-reviewed-scratch` (6/6), `test-docs`, `research-verify`, JSON parsing, and `git diff --check` pass."
        ),
        "resources": (
            "Browser review and documentation only; no production UI, DSP algorithm, processor state, callback work, "
            "effect memory, or playback latency changed."
        ),
        "publication": "The review target is published on upstream main; this crosswalk and research closeout is recorded separately.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Native file-picker presentation, OS screen-reader behavior, physical output/listening, and target-device runtime/timing remain manual or gated.",
    ],
    "qualification": (
        "Headless browser output is muted; finite non-silent samples establish audio continuity, not human listening. "
        "Browser keyboard and focus evidence does not establish native file-picker or OS screen-reader behavior."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser categorized Add/Replace review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f66" in line:
        raise ValueError("crosswalk row already contains UI-14f66")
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
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f65:")]
    if len(matches) != 1 or any("UI-14f66:" in line for line in lines):
        raise ValueError(f"expected one UI-14f65 entry and no UI-14f66; found {len(matches)}")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f66 review target first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (530, 298, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f66 is already recorded in research-state")
    if "UI-14f65" not in crosswalk_text or "UI-14f66" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f65 state")
    if "UI-14f65" not in implementation_text or "UI-14f66" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f65 state")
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
        " UI-14f66 verifies tablet-width categorized effect replacement at 800x900, visible keyboard focus, "
        "44 px controls, exact Cancel restoration, and same-source Guitar-TECHS playback through finite, non-silent "
        "128-frame blocks. Native picker, screen-reader, physical output/listening, and device timing remain open."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f66")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published UI-14f66 review target")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on the browser crosswalk review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 531), ("active_goal_checkpoints", 299)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f66 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f66 record")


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
        raise ValueError("published crosswalk/checklist is missing UI-14f66 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f66 tablet Add/Replace evidence and research checkpoint verified on synchronized main.")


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
        print("UI-14f66 closeout: completed 530 -> 531; active goal 298 -> 299; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f66 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f66 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f66 plan")
        print("UI-14f66 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if (current_state, current_crosswalk, current_implementation) != (
        base_state_text, base_crosswalk, base_implementation,
    ):
        if (current_state, current_crosswalk, current_implementation) == (state_text, crosswalk, implementation):
            print("UI-14f66 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f66 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f66_tablet_add_replace_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from exc
