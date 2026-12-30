#!/usr/bin/env python3
"""Record the Mono Guitar Synth exact-value keyboard and Tab-commit review."""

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
BASE_COMMIT = "b2301d0598c5bb4fe64b89f586e07b0e4c138e92"
PREVIOUS_IMPLEMENTATION_COMMIT = "f03a19607c5c1c7ac48dd8e7fbd0e4131a89f83e"
PREVIOUS_NAME = "Flagship active-chain Mono Synth step-count and upper-bank recall review — UI-14f83"
NAME = "Flagship active-chain Mono Synth exact-value keyboard and Tab-commit review — UI-14f84"
NEXT_FEATURE = (
    "UI-14f85: verify exact-value editor behavior at the -24/+24 semitone boundaries and adjacent-step "
    "retention during local Guitar-TECHS playback at 320x700 and 800x900; check keyboard commit, visible "
    "focus, mirrors, and invalid/out-of-range entry handling."
)
STATUS = (
    "At phone and tablet widths, the Step 13 exact-value field in bank 13–16 starts at 0 while local "
    "Guitar-TECHS playback is active. Trusted keyboard input replaces it with 11 and Tab commits the value "
    "to the range slider and +11 semitone output mirror. Step 9 remains +7, the selected bank remains 13–16, "
    "focus advances visibly to Step 14, and Play remains active."
)
CROSSWALK_EVIDENCE = (
    " UI-14f84 verifies keyboard entry and Tab commit for the Step 13 exact-value field in bank 13–16 during "
    "local Guitar-TECHS Play at 320x700 and 800x900. Starting from 0, trusted Ctrl+A/text entry changes it to "
    "11; Tab commits the range slider and output mirror to +11 semitones, leaves Step 9 at +7, preserves the "
    "selected bank, advances visible focus to Step 14, and keeps playback active. At 320px the Step 13 row is "
    "61px high (y=301.5..362.5), the exact field is 44px high at x=209..281, sticky navigation ends at y=63, "
    "and document width remains 320px. At 800x900 the row is 90px high (y=313.3..403.3), the field is 44px "
    "high at x=299.5..383.5, and document width is 785px. Both captures were inspected and removed after "
    "review marking: 47,014 B SHA256 76e35dbe0060d73d4e8eb3850a7e04989f293baefb21b4b9b1c9cc5ab00bc2e1 "
    "and 84,294 B SHA256 196da0c62c0764da1751ae94501117f392fe31854a45bc8bc9bab4183a691486."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 15:53 (0:15) UI-14f84: make -s web-test-ui14f84-monosynth-exact-value-review passes "
    "two real HeadlessChrome runs at 320x700 and 800x900 with local Guitar-TECHS Play active. Trusted "
    "Ctrl+A/text entry replaces Step 13's exact value 0 with 11, then Tab commits the range slider and output "
    "mirror to +11 semitones. Step 9 remains +7; bank 13–16 stays selected; visible focus advances to Step 14; "
    "playback remains active. Both focused views fit below sticky navigation with no horizontal page overflow. "
    "The fresh screenshots were visually inspected, marked -revied, and removed through exact reviewed-scratch "
    "plan/apply; their sizes and SHA256 values are recorded in the crosswalk. The test target's web-js-check "
    "prerequisite and git diff --check pass. Implementation/test commit b2301d0598c5bb4fe64b89f586e07b0e4c138e92 "
    "is verified on upstream main at 0/0. No production UI, DSP, memory, callback work, or fixed latency changed."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Mono Synth exact-value keyboard and Tab-commit review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard editing and local audio rows; UI-14f84 extends the Mono "
            "Guitar Synth step-bank interaction with exact-value keyboard entry and Tab commit."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 and 800x900 with muted browser output and repository-local "
            "prerecorded Guitar-TECHS stereo DI through the browser audio path."
        ),
    },
    "feature": (
        "Review exact numeric entry for Step 13 in the 13–16 bank, Tab commit to the range slider and mirror, "
        "adjacent-step retention, visible focus, layout bounds, and local playback continuity."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f84-monosynth-exact-value-review passes two Chromium runs and its web-js-check "
            "prerequisite. The fixture selects the Steps page and bank 13–16, sets Step 9 to +7, and starts local "
            "Guitar-TECHS playback. Real Tab reaches the Step 13 exact-value field; trusted Ctrl+A and text entry "
            "supply 11; Tab commits it. Assertions verify the field, range slider and mirror at +11, unchanged "
            "Step 9, selected bank, visible focus on Step 14, active Play, minimum row/field touch sizes, and "
            "viewport bounds."
        ),
        "visual_review": (
            "At 320x700 the Step 13 row is y=301.5..362.5 (61px), the numeric field is 44px high at "
            "x=209..281, sticky navigation ends at y=63, and the document width is 320px. At 800x900 the row is "
            "y=313.3..403.3 (90px), the field is 44px high at x=299.5..383.5, and document width is 785px. "
            "The fresh pre-entry captures show the focused exact-value editor and all four upper-bank steps; "
            "both were visually inspected, marked -revied, and removed using the exact reviewed-scratch plan/apply."
        ),
        "resources": (
            "The browser self-test reports 1,022,628 B and short whole-chain callback averages of 3.125% and "
            "4.296875% with 37.5% peaks at the two viewports. These timer-based whole-chain samples are not "
            "attributed to the numeric editor or to a target device. This checkpoint changes only browser test "
            "coverage and the test harness; no production UI, effect DSP, processor state, callback work, memory "
            "layout, or fixed latency changed."
        ),
        "repository_checks": (
            "The f84 browser target and web-js-check pass. UI artifact and reviewed-scratch tests, test-docs, "
            "research-verify, JSON parsing, and git diff --check are run as part of the closeout."
        ),
        "publication": (
            "Implementation/test commit b2301d0598c5bb4fe64b89f586e07b0e4c138e92 is published on the verified "
            "upstream primary branch. This record is the separate crosswalk and research closeout."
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
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": RECORD["category"],
    "status": STATUS,
}


def append_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [
        index for index, line in enumerate(lines)
        if line.startswith("| Keyboard editing of numeric parameters |")
    ]
    if len(matches) != 1:
        raise ValueError(f"expected one keyboard-editing crosswalk row, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f84" in line:
        raise ValueError("crosswalk row already contains UI-14f84")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    if not body.rstrip().endswith("|"):
        raise ValueError("keyboard-editing row does not end with a Markdown table separator")
    lines[index] = body.rstrip()[:-1].rstrip() + CROSSWALK_EVIDENCE + " |" + ending
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [
        index for index, line in enumerate(lines)
        if line.startswith("- [x] 2026-12-30 15:38 (0:24) UI-14f83:")
    ]
    if len(matches) != 1 or any("UI-14f84:" in line for line in lines):
        raise ValueError(f"expected one UI-14f83 item and no UI-14f84 item; found {len(matches)}")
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
        raise ValueError("fetch and synchronize published UI-14f84 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(
        len(state.get(key, []))
        for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research")
    )
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (548, 316, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("latest_audit", {}).get("implementation_commit") != PREVIOUS_IMPLEMENTATION_COMMIT:
        raise ValueError("published UI-14f83 implementation commit differs from the expected predecessor")
    if "UI-14f83" not in crosswalk_text or "UI-14f84" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f83 state")
    if "UI-14f83" not in implementation_text or "UI-14f84" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f83 state")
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
    result["previous_checkpoint_commit"] = PREVIOUS_IMPLEMENTATION_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f84 verifies exact numeric keyboard entry and Tab commit for Mono Guitar Synth Step 13 at "
        "320x700 and 800x900 while local Guitar-TECHS playback remains active; the range and exact-value "
        "mirrors agree at +11 semitones, adjacent Step 9 stays +7, and visible focus advances to Step 14."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f84")
    if state.get("previous_checkpoint_commit") != PREVIOUS_IMPLEMENTATION_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f83")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f85")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 549), ("active_goal_checkpoints", 317)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f84 insertion")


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
        raise ValueError("published crosswalk or implementation checklist is missing UI-14f84 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f84 exact-value keyboard review verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_COMMIT:
        verify_published()
        print("Published UI-14f84 closeout test is idempotent.")
        return
    base, base_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = append_crosswalk(crosswalk_text)
    implementation = update_implementation(implementation_text)
    if action == "plan":
        print("UI-14f84 closeout: completed 548 -> 549; active goal 316 -> 317; preserve 19 independent items.")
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
            raise ValueError("a source document changed outside the guarded UI-14f84 plan")
        print("UI-14f84 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f84 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f84 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f84_monosynth_exact_value_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
