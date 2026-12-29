#!/usr/bin/env python3
"""Record the verified compact numeric-editor keyboard review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, replace_once, write_atomic
from record_ui14f49_compact_discovery_checkpoint import VISUAL_ITEM as PREVIOUS_VISUAL_ITEM


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "e7f692e3d98119da530d03f75e4da66977dfe2c1"
PREVIOUS_NAME = "Flagship compact effect discovery and mapped-editor review — UI-14f49"
NAME = "Flagship compact numeric-editor keyboard review — UI-14f50"
NEXT_FEATURE = (
    "UI-14f51: review compact 320x700 categorized Add/Replace, cancellation, focus, and continuous local "
    "Guitar-TECHS playback against the flagship rig-building flow."
)
STATUS = (
    "At 320x700, real keyboard editing changes Studio Pan Delay BPM from 120 to 135 and Diatonic custom-scale "
    "note 6 from 9 to 10. Tab commits, Shift+Tab returns to the field, and Enter on Back to rig returns focus "
    "to the same chain item while the local Guitar-TECHS source and Worklet continue."
)

NUMERIC_EVIDENCE = (
    " UI-14f50 verifies compact keyboard editing at 320×700 in Studio Pan Delay and Diatonic Harmonizer. Studio "
    "BPM changes 120→135; custom-scale note 6 changes 9→10. Real Chromium keyboard input and Tab commit each "
    "value, Shift+Tab returns focus to the edited field, and Enter on Back to rig restores focus to the same "
    "current-rig item with the category/search filters retained. Both focused numeric controls remain inside the "
    "viewport with visible keyboard focus. The same local Guitar-TECHS source and Worklet continue with finite, "
    "non-silent 128-frame stereo blocks after editing and editor close. Both screenshots were inspected, marked "
    "`-revied`, and removed using exact reviewed-scratch plan/apply; the empty output directory was separately removed."
)
CHAIN_EVIDENCE = (
    " UI-14f50 extends compact chain editing at 320×700 with two native numeric fields. Studio Pan Delay BPM "
    "120→135 and Diatonic custom-scale note 6 9→10 are entered through real keyboard events; Tab commits, "
    "Shift+Tab returns, and Enter on Back to rig returns to the selected chain item. Category/search remain "
    "selected and the same local Guitar-TECHS source/Worklet produces finite, non-silent stereo output after "
    "both edits and editor close. Fresh screenshots show each focused field; both were inspected, marked "
    "`-revied`, and removed with exact plan/apply."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f50 reviews mapped numeric editing at 320×700. Studio Pan Delay BPM 120→135 and Diatonic custom-scale "
    "note 6 9→10 both pass real keyboard entry and Tab commit; Shift+Tab returns to the field and Enter on Back "
    "to rig restores chain-item focus. Each focused numeric field stays inside the viewport with a visible outline, "
    "category/search remain retained, and the same local Guitar-TECHS source/Worklet continues with finite, "
    "non-silent stereo output. Both inspected captures were marked `-revied` and removed through exact "
    "reviewed-scratch plan/apply. Physical keyboard and screen-reader behavior remain unverified."
)
VISUAL_ITEM = (
    "- [x] UI-14f50: `make -s web-test-ui14f50-compact-numeric-editor-review` passes in Studio Pan Delay and "
    "Diatonic Harmonizer at 320×700. Real keyboard entry changes BPM 120→135 and custom-scale note 6 9→10; "
    "Tab commits, Shift+Tab returns to the edited field, and Enter on Back to rig restores focus to the same "
    "chain item while category/search remain selected. Each focused field stays within the viewport with a visible "
    "outline. The same local Guitar-TECHS source/Worklet produces finite, non-silent 128-frame stereo blocks after "
    "editing and editor close. Both captures were visually inspected, marked `-revied`, and removed through exact "
    "reviewed-scratch plan/apply; the empty output directory was separately planned and removed. `web-js-check`, "
    "artifact 3/3, cleanup 6/6, and `git diff --check` pass. The reusable review target is published in "
    "`e7f692e3d98119da530d03f75e4da66977dfe2c1`; this closeout is published on upstream `main`. No DSP, default, "
    "processor state, or playback latency changed. Physical keyboard, screen-reader, output/listening, and device "
    "timing remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser numeric-editor keyboard review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-numeric-editing, chain-editing, and responsive-access rows; "
            "UI-14f34/f35 parameter and keyboard commit/focus-return evidence."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 with the existing local stereo Guitar-TECHS DI; "
            "browser output muted."
        ),
    },
    "feature": (
        "Verify compact real-keyboard entry and commit for native numeric effect controls, visible focus, "
        "Back-to-rig focus return, and continuous local guitar processing."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f50-compact-numeric-editor-review` passes at 320x700 for Studio Pan Delay "
            "and Diatonic Harmonizer. Keyboard input changes BPM 120 to 135 and custom-scale note 6 from 9 to 10; "
            "Tab commits the live parameter, Shift+Tab returns, and Enter on Back to rig restores focus to the "
            "same current-rig item. The query/category stay intact, the focused numeric control is within the "
            "viewport with a visible outline, and the same Guitar-TECHS source/Worklet remains active with finite "
            "non-silent 128-frame stereo blocks after edit and close."
        ),
        "visual_review": (
            "The Studio Pan Delay capture shows the focused 135 BPM native number field and its tap division, "
            "feedback, and mix controls. The Diatonic capture shows the focused sixth note field alongside the "
            "adjacent scale-note controls and the filtered effect row. Both captures were visually inspected, "
            "marked `-revied`, and removed through exact reviewed-scratch plan/apply; the empty output directory "
            "was separately removed."
        ),
        "repository_checks": (
            "The focused Make target includes `web-js-check` and both HeadlessChrome tests pass. "
            "`make -s test-ui-review-artifact test-reviewed-scratch` passes (3/3 and 6/6), and `git diff --check` passes."
        ),
        "resources": (
            "This adds a browser review target only. No production UI, effect algorithm, default, processor state, "
            "callback work, audio buffer, memory use, or playback latency changed."
        ),
        "publication": (
            "Compact numeric review target e7f692e3d98119da530d03f75e4da66977dfe2c1 and this crosswalk/research "
            "closeout are published on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Complete the remaining browser/WASM flow reviews in UI-14 one flow at a time.",
        "Physical keyboard/screen-reader behavior, output/listening, and sustained device timing remain unverified.",
        "Keep the quiet-host gated SYN-05 and PitchEngine checks deferred; do not retry blocked requests.",
    ],
    "qualification": (
        "The review verifies browser keyboard behavior and software audio continuity with the existing local "
        "prerecorded Guitar-TECHS stereo DI. HeadlessChrome output is muted; this does not verify acoustic output, "
        "physical controllers, screen readers, target-device timing, or full vendor UI parity."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser numeric-editor keyboard review",
    "status": STATUS,
}


def append_table_evidence(text: str, row_start: str, evidence: str, label: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(row_start)]
    if len(matches) != 1:
        raise ValueError(f"expected one {label} row; found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f50" in line:
        raise ValueError(f"{label} already contains UI-14f50")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    body = body.rstrip()
    if not body.endswith("|"):
        raise ValueError(f"{label} row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_table_evidence(
        text,
        "| Keyboard editing of numeric parameters |",
        NUMERIC_EVIDENCE,
        "numeric-editor flow",
    )
    text = append_table_evidence(
        text,
        "| Edit the chain and parameters |",
        CHAIN_EVIDENCE,
        "chain-editor flow",
    )
    text = append_table_evidence(
        text,
        "| Verify responsive and accessible interaction |",
        RESPONSIVE_EVIDENCE,
        "responsive-access flow",
    )
    return replace_once(
        text,
        "\n" + PREVIOUS_VISUAL_ITEM,
        "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
        "visual checklist insertion after UI-14f49",
    )


def update_implementation(text: str) -> str:
    return replace_once(
        text,
        "\n" + PREVIOUS_VISUAL_ITEM,
        "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
        "visual checklist insertion after UI-14f49",
    )


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the published UI-14f50 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (514, 282, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(
        row.get("name") == NAME
        for key in ("completed_checkpoints", "active_goal_checkpoints")
        for row in state.get(key, [])
        if isinstance(row, dict)
    ):
        raise ValueError("UI-14f50 is already recorded in research-state")
    for row in (
        "| Keyboard editing of numeric parameters |",
        "| Edit the chain and parameters |",
        "| Verify responsive and accessible interaction |",
    ):
        if row not in crosswalk_text:
            raise ValueError(f"published flagship crosswalk is missing {row}")
    if "UI-14f50" in crosswalk_text or "UI-14f50" in implementation_text:
        raise ValueError("UI-14f50 is already present in a comparison checklist")
    if PREVIOUS_VISUAL_ITEM not in crosswalk_text or PREVIOUS_VISUAL_ITEM not in implementation_text:
        raise ValueError("published comparison checklists do not contain the UI-14f49 visual item")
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
        " UI-14f50 verifies compact 320x700 keyboard editing of Studio Pan Delay BPM (120 to 135) and "
        "Diatonic custom-scale note 6 (9 to 10). Tab commits, Shift+Tab returns to the field, and Enter on Back "
        "to rig restores focus to the same chain item while filters remain. The same local Guitar-TECHS source "
        "and Worklet continue with finite non-silent stereo blocks. Both screenshots were inspected and removed "
        "with exact `-revied` plan/apply. The next compact review checks categorized Add/Replace and cancellation."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in (
        "previous_checkpoint_commit",
        "previous_checkpoint",
        "current_checkpoint",
        "latest_audit",
        "continuation_cursor",
        "updated",
    ):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("format-preserving research-state output differs from planned state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f50")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f51")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 515), ("active_goal_checkpoints", 283)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f50 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f50 record")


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
    if any(value not in crosswalk for value in (NUMERIC_EVIDENCE, CHAIN_EVIDENCE, RESPONSIVE_EVIDENCE, VISUAL_ITEM)):
        raise ValueError("published flagship crosswalk is missing UI-14f50 evidence")
    if VISUAL_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f50")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f50 crosswalk and research checkpoint verified on synchronized main.")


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
        print("UI-14f50 closeout: completed 514 -> 515; active goal 282 -> 283; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f50 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f50 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f50 plan")
        print("UI-14f50 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current_state != base_state_text or current_crosswalk != base_crosswalk or \
            current_implementation != base_implementation:
        if current_state == state_text and current_crosswalk == crosswalk and \
                current_implementation == implementation:
            print("UI-14f50 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f50 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f50_compact_numeric_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
