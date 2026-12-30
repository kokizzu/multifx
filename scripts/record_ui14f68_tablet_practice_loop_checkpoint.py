#!/usr/bin/env python3
"""Record the tablet-width browser A/B practice-loop review."""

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
BASE_COMMIT = "8ed600f8001d2dc9bfa92a19d0d0c47b7aed9cc2"
PREVIOUS_NAME = "Flagship tablet categorized Add/Keep and Edit next review — UI-14f67"
NAME = "Flagship tablet A/B practice-loop review — UI-14f68"
NEXT_FEATURE = (
    "UI-14: continue the next unreviewed browser/WASM flow against the flagship crosswalk; native file-picker, "
    "OS screen-reader, physical output/listening, and device checks remain manual or device-gated."
)
STATUS = (
    "At 800x900, the local Guitar-TECHS keyboard A/B practice flow marks A and B, loops the selected phrase "
    "through three wraps, and preserves its stopped position through resume. The same source and Worklet produce "
    "600 finite, non-silent 128-frame blocks with no page overflow or control overlap."
)
AB_EVIDENCE = (
    " UI-14f68 reviews the HeadRush Prime-inspired A/B practice loop at 800x900 with the local 72.50-second "
    "stereo Guitar-TECHS DI: Enter marks A and B, Set B receives keyboard focus, loop enable/Play wraps three "
    "times, and Stop/resume preserves the stopped offset and exact A/B bounds. The same source and Worklet remain "
    "active through 600 finite, non-silent 128-frame stereo blocks. Controls are 44 px high, do not overlap, and "
    "the page has no horizontal overflow. This is project-authored browser behavior, not exact HeadRush parity."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f68 adds the tablet 800x900 A/B practice-loop view. The A/B values and loop-on state, focused loop "
    "toggle, and all three 44 px controls remain together in the visible practice card without overlap or page "
    "overflow. The 136,624 B capture was inspected, marked `-revied`, and removed through exact reviewed-scratch "
    "plan/apply (SHA256 `cef26d925e8167451a5c0043c55a287f5eacfe432f1467a82b4dc3b9547531a2`)."
)
VISUAL_ITEM = (
    "- [x] UI-14f68: `make -s web-test-ui14f68-tablet-practice-loop-review` passes at 800x900. Real Chromium "
    "keyboard actions mark A at 0.288 s and B at 0.747 s, enable the loop, play through three wraps, Stop, and "
    "resume at the preserved offset. The same local 48 kHz stereo Guitar-TECHS DI and Worklet continue through "
    "600 finite, non-silent 128-frame blocks. Set B receives keyboard focus; all three loop controls are 44 px "
    "high, do not overlap, and the document has no horizontal overflow. The fresh 136,624 B screenshot shows "
    "the A/B values and loop-on state together with the focused control; it was inspected, marked `-revied`, and "
    "removed by exact reviewed-scratch plan/apply (SHA256 "
    "`cef26d925e8167451a5c0043c55a287f5eacfe432f1467a82b4dc3b9547531a2`). No production UI, DSP, memory, or "
    "playback latency changed. Native picker, screen-reader, physical endpoint/listening, and target-device checks "
    "remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser local-audio practice and responsive review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md A/B practice-loop marking and playback row; the HeadRush Prime User "
            "Guide is a workflow reference, not a source of exact project parameter parity."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 800x900 with muted output and the checked-in local stereo Guitar-TECHS DI "
            "fixture at testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav."
        ),
    },
    "feature": (
        "Review tablet A/B phrase marking, keyboard focus, looping, Stop/resume, responsive bounds, and continuous "
        "local guitar playback against the HeadRush Prime practice-flow reference."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f68-tablet-practice-loop-review` passes with `web-js-check`. Chromium reports "
            "A=0.288 s, B=0.7467 s, three wraps, 600 checked 128-frame blocks, zero invalid/silent blocks, "
            "preserved Stop/resume offset, keyboard focus on Set B, 44 px controls, no overlap, and no horizontal "
            "overflow. The source and Worklet stay the same."
        ),
        "visual_review": (
            "At 800x900 the practice card shows both phrase bounds, loop-on state, the focused loop toggle, and "
            "all three controls together. The 136,624 B image was visually reviewed, marked `-revied`, and removed "
            "through exact reviewed-scratch plan/apply (SHA256 "
            "`cef26d925e8167451a5c0043c55a287f5eacfe432f1467a82b4dc3b9547531a2`)."
        ),
        "resources": (
            "This adds browser acceptance coverage and maintenance tooling only. No DSP algorithm, processor state, "
            "callback work, audio memory, conversion, defaults, or fixed latency changed. Browser output is muted; "
            "finite/non-silent blocks do not establish human listening or target-device timing."
        ),
        "repository_checks": (
            "The tablet browser target, reviewed-scratch marking tests (10 cases), `test-docs`, `research-verify`, "
            "JSON parsing, and `git diff --check` pass."
        ),
        "publication": "The tablet A/B review target and closeout are published on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Native OS file-picker behavior, OS screen-reader output, physical endpoint routing/listening, and target-device runtime/timing remain manual or gated.",
        "The project-authored A/B browser flow is not an exact HeadRush Prime UI or audio-parity claim.",
    ],
    "qualification": (
        "HeadlessChrome output is muted. The test verifies local browser audio continuity and an A/B practice "
        "interaction, not human listening, a native file picker, physical hardware routing, or device timing."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser local-audio practice and responsive review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f68" in line:
        raise ValueError("crosswalk row already contains UI-14f68")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("crosswalk row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_row(text, "| A/B practice-loop marking and playback |", AB_EVIDENCE)
    return append_row(text, "| Verify responsive and accessible interaction |", RESPONSIVE_EVIDENCE)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f67:")]
    if len(matches) != 1 or any("UI-14f68:" in line for line in lines):
        raise ValueError(f"expected one UI-14f67 entry and no UI-14f68; found {len(matches)}")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f67 checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (532, 300, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if "UI-14f67" not in crosswalk_text or "UI-14f68" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f67 state")
    if "UI-14f67" not in implementation_text or "UI-14f68" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f67 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        result[key].insert(0, copy.deepcopy(RECORD))
    if len(result["next_research"]) != 19:
        raise ValueError("independent research queue changed")
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += " UI-14f68 adds tablet 800x900 A/B practice-loop visual and keyboard evidence; physical listening and device acceptance remain open."
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in ("previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit", "continuation_cursor", "updated"):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("serialized checkpoint differs from the expected state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f68")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published UI-14f67 target")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on the UI-14 browser review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 533), ("active_goal_checkpoints", 301)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f68 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    if AB_EVIDENCE not in crosswalk or RESPONSIVE_EVIDENCE not in crosswalk or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk/checklist is missing UI-14f68 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f68 tablet A/B practice-loop evidence verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    base, base_text, base_crosswalk, base_implementation = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = update_crosswalk(base_crosswalk)
    implementation = update_implementation(base_implementation)
    if action == "plan":
        print("UI-14f68 closeout: completed 532 -> 533; active goal 300 -> 301; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    current = (
        STATE_PATH.read_text(encoding="utf-8"),
        CROSSWALK_PATH.read_text(encoding="utf-8"),
        IMPLEMENTATION_PATH.read_text(encoding="utf-8"),
    )
    planned = (state_text, crosswalk, implementation)
    base_current = (base_text, base_crosswalk, base_implementation)
    if action == "test":
        verify_state(expected)
        if current not in (base_current, planned):
            raise ValueError("a source document changed outside the guarded UI-14f68 plan")
        print("UI-14f68 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != base_current:
        if current == planned:
            print("UI-14f68 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f68 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f68_tablet_practice_loop_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
