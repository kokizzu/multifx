#!/usr/bin/env python3
"""Record the Mono Guitar Synth active-step count and bank recall review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "f03a19607c5c1c7ac48dd8e7fbd0e4131a89f83e"
PREVIOUS_CHECKPOINT_COMMIT = "8c81f0e9d8461aa430ecaf797263c3e32d557ba3"
PREVIOUS_NAME = "Flagship active-chain Mono Synth bank persistence and keyboard return review — UI-14f82"
NAME = "Flagship active-chain Mono Synth step-count and upper-bank recall review — UI-14f83"
NEXT_FEATURE = (
    "UI-14f84: verify exact numeric keyboard entry and commit for Mono Guitar Synth Step 13 in bank 13–16 "
    "during local Guitar-TECHS playback at 320x700 and 800x900; check the numeric/range mirrors, bank state, "
    "visible focus, and viewport bounds while preserving quiet-host, rejected Pedal Range, and device/manual gates."
)
STATUS = (
    "At phone and tablet widths, the active-step slider changes 16 steps to 8 while local Guitar-TECHS playback "
    "continues. Banks 9–12 and 13–16 disable, selection returns to 5–8, and Step 9 (+7) and Step 13 (-5) remain "
    "stored with their exact-value mirrors. Focus remains visible on the slider. Trusted keyboard input restores "
    "16 steps and selects bank 13–16 with both values intact and playback still active."
)
CROSSWALK_EVIDENCE = (
    " UI-14f83 verifies changing the Mono Guitar Synth active-step count from 16 to 8 with trusted keyboard input "
    "at 320x700 and 800x900 during local Guitar-TECHS Play. Banks 9–12 and 13–16 disable, selection moves to "
    "5–8, and Step 9 (+7 semitones) and Step 13 (-5 semitones) plus their exact-value mirrors remain stored. "
    "Visible focus stays on the 8-step slider; the 61px phone / 90px tablet slider row and 44px bank row remain "
    "below 63px sticky navigation and in-bounds, with no document overflow (320px / 785px). After capture, eight "
    "trusted ArrowRight presses restore 16, then Tab×5 and Enter select 13–16 with both values and Play intact. "
    "The two screenshots were inspected, marked `-revied`, and removed by exact reviewed-scratch plan/apply: "
    "45,736 B SHA256 `fed7983920b9cf3133d9826ba8175b4d3f05ca83701be6d715e9250f5a7ab1bc` and "
    "82,532 B SHA256 `6aaa3b93b249f1f2bcd2bf903ff9ab7fd8028e1de0d7d310b9987855e829ab58`."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 15:38 (0:24) UI-14f83: `make -s web-test-ui14f83-monosynth-step-count-banks-review` "
    "passes at 320x700 and 800x900. During local Guitar-TECHS Play, trusted ArrowLeft presses change 16 active "
    "steps to 8, disable banks 9–12 and 13–16, return selection to 5–8, and preserve Step 9 (+7) and Step 13 "
    "(-5) with both mirrors. Focus remains visible and the slider/bank controls fit below sticky navigation. "
    "After the screenshot, trusted ArrowRight presses restore 16 and Tab/Enter reselect bank 13–16 with both "
    "values intact and playback active. The f82 bank-persistence regression passes all four phone/tablet runs. "
    "Both f83 screenshots were inspected, marked `-revied`, and removed by exact plan/apply; sizes and hashes "
    "are recorded in the crosswalk. `web-js-check`, artifact/scratch, docs/research, JSON and `git diff --check` "
    "pass. Implementation `f03a19607c5c1c7ac48dd8e7fbd0e4131a89f83e` and the documentation closeout are "
    "verified on upstream `main` at 0/0. No production UI, DSP, memory, callback work, or fixed latency changed."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Mono Synth step-count and upper-bank recall review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard editing and local audio rows; UI-14f83 extends the published "
            "Mono Synth step-bank flow with active-count reduction, disabled upper banks, retained values, and recall."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 and 800x900 with muted browser output and repository-local "
            "prerecorded Guitar-TECHS stereo DI through the browser audio path."
        ),
    },
    "feature": (
        "Review active-step count changes from 16 to 8 and back, upper-bank availability, retained step values, "
        "visible keyboard focus, and local playback continuity."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f83-monosynth-step-count-banks-review` passes two real Chromium runs. The "
            "test configures 16 active steps, Step 9 at +7 and Step 13 at -5, then starts the local processed "
            "chain. Trusted Tab and eight ArrowLeft presses reduce the count to 8; the test checks disabled "
            "upper banks, automatic selection of 5–8, retained values/mirrors, visible slider focus, viewport "
            "bounds, and active Play. After capture, eight ArrowRight presses and Tab×5/Enter restore 16 and "
            "select bank 13–16. `make -s web-test-ui14f82-monosynth-bank-persistence-review` also passes its "
            "four phone/tablet regression runs."
        ),
        "visual_review": (
            "The 320x700 capture shows the 8-step count, selected 5–8 bank, and disabled 9–12/13–16 banks. "
            "The slider row is y=126.5..187.5 (61px), bank row y=245.5..289.5 (44px), navigation bottom y=63, "
            "and document width 320px. At 800x900 the slider row is y=127.3..217.3 (90px), bank row "
            "y=257.3..301.3 (44px), navigation bottom y=63, and document width 785px. Both captures are within "
            "the viewport and have no horizontal document overflow; both were inspected and removed after exact "
            "reviewed-scratch marking. Their exact sizes and SHA256 values are in the crosswalk."
        ),
        "resources": (
            "The two-viewport f83 browser target took 11.9 seconds; the four-run f82 bank-persistence regression "
            "took 28.7 seconds on 2026-12-30. These are browser-test wall times. No production UI, effect DSP, "
            "processor state, memory layout, callback work, or fixed latency changed. Browser self-test callback "
            "timings are whole-chain host/browser samples and are not attributed to this interaction."
        ),
        "repository_checks": (
            "`web-js-check`, UI review artifact tests, reviewed-scratch tests, `test-docs`, `research-verify`, "
            "JSON parsing, and `git diff --check` pass. The f83 harness implementation commit is verified on "
            "upstream `main` at zero ahead/behind; no screenshot or video is tracked."
        ),
        "publication": (
            "Implementation/test commit `f03a19607c5c1c7ac48dd8e7fbd0e4131a89f83e` is published on the "
            "existing upstream primary branch. This record is the separate, append-only crosswalk and research "
            "closeout; publication is verified on synchronized `main`."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Physical keyboard, OS screen-reader speech, human listening, and target-device runtime/timing remain manual or gated.",
    ],
    "qualification": (
        "This is browser keyboard and responsive-layout evidence for the project-authored Mono Guitar Synth "
        "editor. It does not establish physical keyboard or screen-reader acceptance, human listening, hardware/UI "
        "parity, or target-device DSP performance."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}


def append_row(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("| Keyboard editing of numeric parameters |")]
    if len(matches) != 1:
        raise ValueError(f"expected one keyboard-editing crosswalk row, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f83" in line:
        raise ValueError("crosswalk row already contains UI-14f83")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    if not body.rstrip().endswith("|"):
        raise ValueError("keyboard-editing row does not end with a Markdown table separator")
    lines[index] = body.rstrip()[:-1].rstrip() + CROSSWALK_EVIDENCE + " |" + ending
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] 2026-12-30 15:14 (0:32) UI-14f82:")]
    if len(matches) != 1 or any("UI-14f83:" in line for line in lines):
        raise ValueError(f"expected one completed UI-14f82 item and no UI-14f83 item; found {len(matches)}")
    ending = "\n" if lines[matches[0]].endswith("\n") else ""
    lines.insert(matches[0] + 1, VISUAL_ITEM + ending)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f83 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (547, 315, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("latest_audit", {}).get("implementation_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("published UI-14f82 implementation commit differs from the expected predecessor")
    if "UI-14f82" not in crosswalk_text or "UI-14f83" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f82 state")
    if "UI-14f82" not in implementation_text or "UI-14f83" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f82 state")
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
    result["previous_checkpoint_commit"] = PREVIOUS_CHECKPOINT_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f83 verifies the Mono Guitar Synth active-step count changes from 16 to 8 and back during "
        "local playback, upper-bank disable/re-enable, retained Step 9/13 values, and visible keyboard focus."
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
        raise ValueError("serialized checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f83")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f82")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f84")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 548), ("active_goal_checkpoints", 316)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f83 insertion")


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
    if CROSSWALK_EVIDENCE not in crosswalk or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk or implementation checklist is missing UI-14f83 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f83 step-count and upper-bank recall review verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_COMMIT:
        verify_published()
        print("Published UI-14f83 closeout test is idempotent.")
        return
    base, base_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = append_row(crosswalk_text)
    implementation = update_implementation(implementation_text)
    if action == "plan":
        print("UI-14f83 closeout: completed 547 -> 548; active goal 315 -> 316; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    current = (
        STATE_PATH.read_text(encoding="utf-8"),
        CROSSWALK_PATH.read_text(encoding="utf-8"),
        IMPLEMENTATION_PATH.read_text(encoding="utf-8"),
    )
    planned = (state_text, crosswalk, implementation)
    published = (base_text, crosswalk_text, implementation_text)
    if action == "test":
        verify_state(expected)
        if current not in (published, planned):
            raise ValueError("a source document changed outside the guarded UI-14f83 plan")
        print("UI-14f83 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f83 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f83 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f83_monosynth_step_count_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
