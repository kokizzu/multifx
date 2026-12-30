#!/usr/bin/env python3
"""Record the Mono Guitar Synth step-value boundary and invalid-entry review."""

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
BASE_COMMIT = "481bdeb581f6d255b2014b99c4a278a44646c6c6"
PREVIOUS_IMPLEMENTATION_COMMIT = "b2301d0598c5bb4fe64b89f586e07b0e4c138e92"
PREVIOUS_NAME = "Flagship active-chain Mono Synth exact-value keyboard and Tab-commit review — UI-14f84"
NAME = "Flagship active-chain Mono Synth step-value boundary and invalid-entry review — UI-14f85"
NEXT_FEATURE = (
    "UI-14f86: review phone/tablet keyboard access to Mono Guitar Synth Arp timing controls during local "
    "Guitar-TECHS Play; edit tempo and gate percentage, verify their displayed values and 44px targets, and "
    "preserve Arp state, visible focus, source/Worklet continuity, and viewport bounds."
)
STATUS = (
    "During local Guitar-TECHS Play, trusted keyboard entry into Step 13 clamps -99 to -24 and 99 to +24; "
    "nonnumeric input leaves its current value at 0. The slider and output mirror agree in each case, Step 9 "
    "remains +7, bank 13–16 remains selected, focus advances visibly to Step 14, and playback stays active."
)
CROSSWALK_EVIDENCE = (
    " UI-14f85 verifies Step 13 exact-value bounds and invalid-entry behavior during local Guitar-TECHS Play. "
    "Trusted entry of -99 commits to -24 semitones at 320x700; entry of 99 commits to +24 at 800x900; "
    "nonnumeric text leaves the original 0 value and mirror at 390x844. Each case keeps Step 9 at +7, preserves "
    "bank 13–16, advances visible focus to Step 14, and keeps playback active. The phone row is 61px and tablet "
    "row 90px high; the numeric control remains 44px high. Sticky navigation ends at y=63. Document widths stay "
    "320px, 785px, and 390px, respectively. Fresh screenshots were inspected, marked -revied, and removed by "
    "exact reviewed-scratch plan/apply: 47,014 B SHA256 76e35dbe0060d73d4e8eb3850a7e04989f293baefb21b4b9b1c9cc5ab00bc2e1; "
    "84,294 B SHA256 196da0c62c0764da1751ae94501117f392fe31854a45bc8bc9bab4183a691486; and "
    "63,091 B SHA256 98e50855499deabeae90a9284458cc8f61d50e41f7d92d51d945dd8b8ef1115f."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 16:12 (0:19) UI-14f85: make -s web-test-ui14f85-monosynth-step-boundary-review passes "
    "three real HeadlessChrome runs at 320x700, 800x900, and 390x844 during local Guitar-TECHS Play. Trusted "
    "keyboard entry of -99 clamps Step 13 to -24 semitones; 99 clamps it to +24; nonnumeric text leaves the "
    "default 0 unchanged. The range slider and exact-value mirror agree, Step 9 stays +7, bank 13–16 remains "
    "selected, focus advances visibly to Step 14, and Play remains active. Each numeric editor is 44px high; "
    "rows remain below sticky navigation and the page has no horizontal overflow. Screenshots were visually "
    "inspected, marked -revied, and removed with exact reviewed-scratch plan/apply; sizes and hashes are in the "
    "crosswalk. The f84 exact-entry regression also passes two viewports. Implementation/test commit "
    "481bdeb581f6d255b2014b99c4a278a44646c6c6 is verified on upstream main at 0/0. No production UI, DSP, "
    "memory, callback work, or fixed latency changed."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Mono Synth step-value boundary and invalid-entry review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-editing row; UI-14f85 extends exact-value commit evidence "
            "with out-of-range clamping and nonnumeric-input handling."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700, 800x900, and 390x844 with muted browser output and "
            "repository-local prerecorded Guitar-TECHS stereo DI through the browser audio path."
        ),
    },
    "feature": (
        "Review lower/upper semitone-bound handling and nonnumeric exact-value entry for Step 13, "
        "value/mirror agreement, visible focus, responsive bounds, and local playback continuity."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f85-monosynth-step-boundary-review passes three Chromium runs and its "
            "web-js-check prerequisite. The fixture selects Steps and bank 13–16, sets Step 9 to +7, and starts "
            "local Guitar-TECHS playback. Trusted Ctrl+A/text entry of -99 commits to -24 at 320x700; 99 commits "
            "to +24 at 800x900; nonnumeric text leaves 0 unchanged at 390x844. The range slider, exact-value "
            "field, and output mirror agree in each run. Focus advances to Step 14; Step 9, bank selection, active "
            "Play, and viewport bounds remain correct. The f84 exact-entry +11 commit regression also passes "
            "again at 320x700 and 800x900."
        ),
        "visual_review": (
            "The 320x700 and 390x844 Step 13 rows are 61px high; the 800x900 row is 90px high. The numeric field "
            "is 44px high in each view and remains visible with Step 13–16. Sticky navigation ends at y=63. "
            "Document widths are 320px, 785px, and 390px respectively, with no horizontal page overflow. All "
            "three fresh captures were inspected, marked -revied, and removed with exact plan/apply; their sizes "
            "and SHA256 values are recorded in the crosswalk."
        ),
        "resources": (
            "The three f85 browser runs took about 13 seconds total; the two-run f84 regression took about "
            "8 seconds. Browser self-test state is 1,022,628 B. Whole-chain callback averages were 4.1015625%, "
            "4.296875%, and 3.125%, with 37.5% peaks; these short host/browser samples are not attributed to "
            "the editor or to a target device. Only test coverage and the test harness changed; no production UI, "
            "DSP, processor state, callback work, memory layout, or fixed latency changed."
        ),
        "repository_checks": (
            "The focused f85 review, f84 regression, artifact and reviewed-scratch tests, test-docs, "
            "research-verify, JSON parsing, and git diff --check pass."
        ),
        "publication": (
            "Implementation/test commit 481bdeb581f6d255b2014b99c4a278a44646c6c6 is published on the verified "
            "upstream primary branch. This record is the separate comparison and research closeout."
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
    if "UI-14f85" in line:
        raise ValueError("crosswalk row already contains UI-14f85")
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
        if line.startswith("- [x] 2026-12-30 15:53 (0:15) UI-14f84:")
    ]
    if len(matches) != 1 or any("UI-14f85:" in line for line in lines):
        raise ValueError(f"expected one UI-14f84 item and no UI-14f85 item; found {len(matches)}")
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
        raise ValueError("fetch and synchronize published UI-14f85 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(
        len(state.get(key, []))
        for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research")
    )
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (549, 317, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("latest_audit", {}).get("implementation_commit") != PREVIOUS_IMPLEMENTATION_COMMIT:
        raise ValueError("published UI-14f84 implementation commit differs from the expected predecessor")
    if "UI-14f84" not in crosswalk_text or "UI-14f85" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f84 state")
    if "UI-14f84" not in implementation_text or "UI-14f85" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f84 state")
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
        " UI-14f85 verifies lower and upper semitone clamping and preservation after nonnumeric entry at phone "
        "and tablet widths during local Guitar-TECHS playback. Slider and exact-value mirrors agree; the "
        "adjacent Step 9 value, selected bank, focus movement, and Play state remain intact."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f85")
    if state.get("previous_checkpoint_commit") != PREVIOUS_IMPLEMENTATION_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f84")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f86")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 550), ("active_goal_checkpoints", 318)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f85 insertion")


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
        raise ValueError("published crosswalk or implementation checklist is missing UI-14f85 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f85 step-boundary and invalid-entry review verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_COMMIT:
        verify_published()
        print("Published UI-14f85 closeout test is idempotent.")
        return
    base, base_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = append_crosswalk(crosswalk_text)
    implementation = update_implementation(implementation_text)
    if action == "plan":
        print("UI-14f85 closeout: completed 549 -> 550; active goal 317 -> 318; preserve 19 independent items.")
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
            raise ValueError("a source document changed outside the guarded UI-14f85 plan")
        print("UI-14f85 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f85 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f85 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f85_monosynth_step_boundary_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
