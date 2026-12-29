#!/usr/bin/env python3
"""Record and verify the compact source-control accessibility review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "ae7c8d3780d4e5cc31716eae339e34a9391b6526"
PREVIOUS_NAME = "Compact effect-position number contrast review — UI-14f59"
NAME = "Compact source playback accessibility group review — UI-14f60"
NEXT_FEATURE = (
    "UI-14f: continue browser/WASM accessibility review against the flagship crosswalk; native screen-reader, "
    "physical-output/listening, and target-device checks remain manual or device-gated."
)
STATUS = (
    "At 320x700, Chromium's accessibility tree initially exposed no named playback-controls group even though the "
    "source transport div carried aria-label=Playback controls. Adding role=group exposes role=group with the "
    "localized Playback controls name. The same local Guitar-TECHS DI and AudioWorklet remain active through the "
    "keyboard source, output, Play, Stop, resume, and Stop path; output changes to -0.5 dB and progress resumes "
    "from the stopped position."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f60 checks the actual Chromium accessibility tree for the compact Source/Play transport. The test "
    "reproduced an unnamed generic container despite its aria-label; adding role=group exposes the localized "
    "Playback controls group. At 320x700 the local source, output level, Play/Stop/Rewind/Panic controls, and "
    "progress remain in the reviewed viewport while same-source Guitar-TECHS playback continues. This browser "
    "tree check does not substitute for operating-system screen-reader use."
)
VISUAL_ITEM = (
    "- [x] UI-14f60: `make -s web-test-ui14f60-source-accessibility-review` passes at 320x700. The first run "
    "reproduced the source transport as a generic node without an accessible role or name, despite its `aria-label`; "
    "adding `role=group` exposes `group` / `Playback controls` in Chrome's accessibility tree. Actual Chromium "
    "keyboard input selects the local stereo Guitar-TECHS DI, changes output to -0.5 dB, plays, stops, resumes "
    "from the stopped position, and stops again while the same Worklet stays active. Only local same-origin asset "
    "GETs occur. The 320x700 screenshot shows the output slider, help, transport, and progress without horizontal "
    "clipping; it was inspected, marked `-revied`, and removed by exact reviewed-scratch plan/apply (56,278 B, "
    "SHA256 `1ab6a55599518644fa6920764961b99186cea9de45277372216ad4fcb98e5baf`). `web-js-check`, localization "
    "18/18, artifact 3/3, cleanup 6/6, and `git diff --check` pass. No DSP, audio callback, memory, or playback "
    "latency changed. The Chrome accessibility tree is not manual screen-reader acceptance."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Compact browser source-control accessibility review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md Source/Play and responsive/accessibility rows; published UI-14f48 "
            "compact source/output/Play route."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700, muted output, local stereo Guitar-TECHS DI fixture "
            "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav."
        ),
    },
    "feature": (
        "Expose the source playback controls as a named group in the browser accessibility tree and preserve the "
        "compact keyboard source/output/Play/Stop/resume flow."
    ),
    "verification": {
        "automated": (
            "The first `make -s web-test-ui14f60-source-accessibility-review` reproduced role=null/name=null for "
            "the source transport. After adding `role=group`, the target passes and reports `role=group name=Playback "
            "controls`. Chromium keyboard input changes output to -0.5 dB, Play/Stop/resume advances from 0.533 s "
            "to 0.547 s and then 0.832 s before Stop, and the same local source/Worklet remains active. Only known "
            "same-origin GETs are observed."
        ),
        "visual_review": (
            "A fresh 320x700 screenshot shows the localized Source navigation, selected local file, output value and "
            "slider, routing help, Play/Stop/Rewind/Panic controls, and playback progress with no horizontal clipping. "
            "The 56,278 B capture was reviewed, marked `-revied`, and removed by exact reviewed-scratch plan/apply; "
            "its empty task directory was also planned and removed."
        ),
        "repository_checks": (
            "`web-test-ui14f60-source-accessibility-review`, `test-localization` (18/18), "
            "`test-ui-review-artifact` (3/3), `test-reviewed-scratch` (6/6), and `git diff --check` pass."
        ),
        "resources": (
            "This is an accessibility-semantic HTML attribute and browser test only; DSP, processor state, callback "
            "work, effect memory, audio conversion, and playback latency are unchanged."
        ),
        "publication": "The implementation is published on upstream main; the crosswalk and ledger closeout are published with this checkpoint.",
    },
    "remaining": [
        NEXT_FEATURE,
        "The browser accessibility tree does not prove spoken output or interaction in an operating-system screen reader.",
        "Keep quiet-host SYN-05 and PitchEngine profiles closed; do not retry a rejected request.",
    ],
    "qualification": (
        "The group role/name was read from Chromium's accessibility tree. Native screen-reader speech, hardware, "
        "physical output/listening, and target-device timing remain unverified."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Compact browser source-control accessibility review",
    "status": STATUS,
}


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines)
               if line.startswith("| Verify responsive and accessible interaction |")]
    if len(matches) != 1:
        raise ValueError(f"expected one responsive/access row, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f60" in line:
        raise ValueError("responsive/access row already contains UI-14f60")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("responsive/access row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + RESPONSIVE_EVIDENCE + " |" + ending
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f59:")]
    if len(matches) != 1:
        raise ValueError(f"expected one UI-14f59 implementation item, found {len(matches)}")
    if any("UI-14f60" in line for line in lines):
        raise ValueError("implementation checklist already contains UI-14f60")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("fetch and synchronize the published UI-14f60 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (524, 292, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f60 is already recorded in research-state")
    if "UI-14f59" not in crosswalk_text or "UI-14f60" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f59 state")
    if "UI-14f59" not in implementation_text or "UI-14f60" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f59 state")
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
        " UI-14f60 exposes the compact Source/Play transport as a named `group` in Chromium's accessibility tree; "
        "the same local-guitar keyboard playback route passes. This does not close native screen-reader, physical, "
        "listening, or device checks."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f60")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f60 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on UI-14f")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 525), ("active_goal_checkpoints", 293)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f60 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f60 record")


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
    if RESPONSIVE_EVIDENCE not in crosswalk or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk/checklist is missing UI-14f60 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f60 source accessibility, crosswalk, and research checkpoint verified on synchronized main.")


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
        print("UI-14f60 closeout: completed 524 -> 525; active goal 292 -> 293; preserve 19 independent items.")
        print(f"Next responsive/accessibility work: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f60 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f60 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f60 plan")
        print("UI-14f60 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if (current_state, current_crosswalk, current_implementation) != (
        base_state_text, base_crosswalk, base_implementation,
    ):
        if (current_state, current_crosswalk, current_implementation) == (state_text, crosswalk, implementation):
            print("UI-14f60 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f60 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f60_source_accessibility_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
