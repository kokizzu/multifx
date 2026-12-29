#!/usr/bin/env python3
"""Record the verified compact pointer/touch Add and Keep review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, replace_once, write_atomic
from record_ui14f52_compact_add_keep_checkpoint import VISUAL_ITEM as PREVIOUS_VISUAL_ITEM


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "e0d4f87bdb247cc9ffdc72d5ec76986e087c2f2f"
PREVIOUS_NAME = "Flagship compact successful Add and Keep keyboard review — UI-14f52"
NAME = "Flagship compact pointer and touch Add and Keep review — UI-14f53"
NEXT_FEATURE = (
    "UI-14f54: review compact 320x700 pointer/touch editing of a mapped effect parameter, with visible value "
    "feedback and continued local Guitar-TECHS playback."
)
STATUS = (
    "At 320x700, trusted mobile-touch input completes the compact Add/Keep path and the visible Edit next → "
    "Vibrato handoff. The same local Guitar-TECHS source and Worklet continue with 77 finite blocks and zero silent "
    "or invalid blocks; the paired transition is 256 frames. All eight reviewed controls receive trusted touch "
    "events, meet 44px, and fit without page overflow. HeadlessChrome uses keyboard input to choose native-select "
    "options after touching the controls, so the real mobile native popup remains unverified."
)

BUILD_EVIDENCE = (
    " UI-14f53 verifies the compact 320×700 Add/Keep flow with trusted pointerType=touch events: touch the current "
    "block, Add/Replace, search and grouped effect selector, Preview, Keep, then the visible Edit next → Vibrato "
    "handoff. The two matching candidates and selected Vibrato feedback are checked; HeadlessChrome sends keyboard "
    "input to choose native-select options after touching those controls, so the physical mobile picker popup remains "
    "unverified."
)
CHAIN_EVIDENCE = (
    " UI-14f53 completes Add/Keep and immediately opens the kept Vibrato editor through Edit next → Vibrato. The "
    "same local Guitar-TECHS source and Worklet continue through 77 finite blocks with zero silent or invalid "
    "blocks; the paired transition is 256 frames."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f53 exercises eight visible controls with trusted touch events at 320×700. Each target is at least 44px "
    "high and the page does not overflow through Add, search, selection, Preview, Keep and editor handoff. Native "
    "select options are chosen by keyboard in HeadlessChrome after touch; a real mobile native-select popup remains "
    "a manual check."
)
VISUAL_ITEM = (
    "- [x] UI-14f53: `make -s web-test-ui14f53-compact-add-keep-review` passes at 320×700. Eight controls "
    "receive trusted pointerType=touch events through Add/Replace, search, grouped selection, Preview, Keep, and "
    "Edit next → Vibrato. The same Guitar-TECHS source/Worklet produces 77 finite blocks with zero silent or "
    "invalid blocks; the paired transition is 256 frames. All targets are at least 44px and the page does not "
    "overflow. HeadlessChrome requires keyboard input to choose native-select options after touch, so the real "
    "mobile popup remains open. State is 1.6 KiB; the 7.422% average / 37.500% peak callback sample is a coarse "
    "whole-browser measurement, not Vibrato-specific DSP or a device estimate. Fresh screenshots were visually "
    "reviewed, marked `-revied`, and removed through exact reviewed-scratch plan/apply; UI-14f52 keyboard regression, "
    "artifact 3/3, cleanup 6/6, `web-js-check`, and `git diff --check` pass. Review code is published in "
    "`e0d4f87bdb247cc9ffdc72d5ec76986e087c2f2f`; this closeout is published on upstream `main`. No production UI, "
    "DSP, callback work, processor state, or playback latency changed. Physical native-picker, screen-reader, "
    "output/listening, and device-timing checks remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser categorized Add and Keep review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md build-rig, chain-editing, and responsive-access rows; UI-14f51/f52 "
            "compact Add/Replace and keyboard Add/Keep reviews."
        ),
        "runtime": "HeadlessChrome on Linux at 320x700 using the existing local stereo Guitar-TECHS DI; browser output muted.",
    },
    "feature": (
        "Verify trusted pointer/touch Add and Keep, categorized selection feedback, Edit next handoff, local audio "
        "continuity, compact layout, and qualified browser resource telemetry."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f53-compact-add-keep-review` passes at 320x700 and reruns the UI-14f52 keyboard "
            "regression. Eight controls receive trusted touch events. Search finds two Vibrato candidates; Preview "
            "and Keep install the effect, then Edit next opens its editor. The same source and Worklet stay active "
            "through 77 finite blocks with zero silent or invalid blocks; the paired transition is 256 frames."
        ),
        "visual_review": (
            "Fresh 320x700 captures were visually inspected. They show the compact effect editor after the Add/Keep "
            "handoff and the visible selected-effect flow; each image was marked with exact `-revied` and removed "
            "using the reviewed-scratch plan/apply targets, followed by exact empty-directory cleanup."
        ),
        "repository_checks": (
            "The focused Make target includes `web-js-check`. UI-14f52 keyboard Add/Keep regression passes; "
            "`make -s test-ui-review-artifact test-reviewed-scratch` passes (3/3 and 6/6), and `git diff --check` passes."
        ),
        "resources": (
            "Per-effect state is 1.6 KiB. The 7.422% average / 37.500% peak reading is one coarse whole-callback "
            "browser-host sample and cannot isolate Vibrato DSP or predict a target device. This checkpoint changes "
            "test and documentation only, with no production callback, processor state, or audio-latency change."
        ),
        "input_limit": (
            "Trusted touch reaches both native select controls, but HeadlessChrome chooses their options with "
            "keyboard events. Physical mobile native-select popup behavior remains unverified."
        ),
        "publication": (
            "The pointer/touch Add/Keep review is published in `e0d4f87bdb247cc9ffdc72d5ec76986e087c2f2f`; this "
            "crosswalk and research closeout is published on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Complete remaining browser/WASM flow reviews in UI-14 one flow at a time.",
        "Real mobile native-select popup, physical keyboard/screen-reader behavior, output/listening, and sustained device timing remain unverified.",
        "Keep quiet-host gated SYN-05 and PitchEngine checks deferred; do not retry blocked requests.",
    ],
    "qualification": (
        "This is HeadlessChrome interaction and software audio-continuity evidence using the existing local prerecorded "
        "Guitar-TECHS stereo DI. Browser output is muted. Touch events are trusted, but native-select option choice "
        "uses keyboard input in this environment. No physical mobile popup, acoustic output, target-device timing, or "
        "complete flagship UI parity is established."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser categorized Add and Keep review",
    "status": STATUS,
}


def append_table_evidence(text: str, row_start: str, evidence: str, label: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(row_start)]
    if len(matches) != 1:
        raise ValueError(f"expected one {label} row; found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f53" in line:
        raise ValueError(f"{label} already contains UI-14f53")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    body = body.rstrip()
    if not body.endswith("|"):
        raise ValueError(f"{label} row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_comparison(text: str) -> str:
    text = append_table_evidence(text, "| Build a rig and discover effects |", BUILD_EVIDENCE, "rig-building")
    text = append_table_evidence(text, "| Edit the chain and parameters |", CHAIN_EVIDENCE, "chain-edit")
    text = append_table_evidence(text, "| Verify responsive and accessible interaction |", RESPONSIVE_EVIDENCE, "responsive-access")
    return replace_once(text, "\n" + PREVIOUS_VISUAL_ITEM, "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
                        "visual checklist insertion after UI-14f52")


def update_implementation(text: str) -> str:
    return replace_once(text, "\n" + PREVIOUS_VISUAL_ITEM, "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
                        "visual checklist insertion after UI-14f52")


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f53 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (517, 285, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f53 is already recorded in research-state")
    for row in ("| Build a rig and discover effects |", "| Edit the chain and parameters |",
                "| Verify responsive and accessible interaction |"):
        if row not in crosswalk_text:
            raise ValueError(f"published flagship crosswalk is missing {row}")
    if "UI-14f53" in crosswalk_text or "UI-14f53" in implementation_text:
        raise ValueError("UI-14f53 is already present in a comparison checklist")
    if PREVIOUS_VISUAL_ITEM not in crosswalk_text or PREVIOUS_VISUAL_ITEM not in implementation_text:
        raise ValueError("published comparison checklists do not contain UI-14f52")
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
        " UI-14f53 verifies eight trusted pointerType=touch actions through compact Add/Keep and the Edit next → "
        "Vibrato handoff at 320x700. The same local Guitar-TECHS source/Worklet yields 77 finite blocks with zero "
        "silent or invalid blocks and a 256-frame paired transition. Targets are 44px with no page overflow. "
        "Native select options require keyboard input in HeadlessChrome after touching; physical mobile popup "
        "behavior remains unverified. The 7.422% average / 37.500% peak reading is aggregate browser callback "
        "activity, not effect-specific or device DSP. Next: review touch editing of a mapped parameter."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f53")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f54")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 518), ("active_goal_checkpoints", 286)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f53 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f53 record")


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
    if any(value not in crosswalk for value in (BUILD_EVIDENCE, CHAIN_EVIDENCE, RESPONSIVE_EVIDENCE, VISUAL_ITEM)):
        raise ValueError("published flagship crosswalk is missing UI-14f53 evidence")
    if VISUAL_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f53")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f53 crosswalk and research checkpoint verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    base, base_state_text, base_crosswalk, base_implementation = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_state_text, expected)
    crosswalk = update_comparison(base_crosswalk)
    implementation = update_implementation(base_implementation)
    current_state = STATE_PATH.read_text(encoding="utf-8")
    current_crosswalk = CROSSWALK_PATH.read_text(encoding="utf-8")
    current_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
    if action == "plan":
        print("UI-14f53 closeout: completed 517 -> 518; active goal 285 -> 286; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f53 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f53 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f53 plan")
        print("UI-14f53 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current_state != base_state_text or current_crosswalk != base_crosswalk or current_implementation != base_implementation:
        if current_state == state_text and current_crosswalk == crosswalk and current_implementation == implementation:
            print("UI-14f53 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f53 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f53_compact_touch_add_keep_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
