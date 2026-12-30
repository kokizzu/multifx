#!/usr/bin/env python3
"""Record the Mono Guitar Synth Arp accessibility-tree review."""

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
BASE_HEAD = "9f50691cc32ecc943e0005857872acb37b657190"
IMPLEMENTATION_COMMIT = "832608d368e016308ab9a5bfc220765063993379"
PREVIOUS_IMPLEMENTATION_COMMIT = "c5ef0d909a620686373bf4dadba5cc5afbb8d231"
PREVIOUS_NAME = "Flagship active-chain Mono Synth Arp step-release keyboard review — UI-14f91"
NEXT_FEATURE = (
    "UI-14f93: review the Free-step slider accessibility-tree name, value and range; verify the Tempo slider is "
    "not exposed while Free is selected, and check keyboard focus plus same-Worklet updates during Play."
)
STATUS = (
    "At phone and tablet widths during local Guitar-TECHS Play, Chromium exposes Arp enable as a checked checkbox, "
    "Step division as an Eighth combobox, and Tempo, Step gate, and Step release as labelled sliders with the "
    "expected values and ranges. One ArrowRight changes release 20 to 21 ms on the same Worklet."
)
CROSSWALK_EVIDENCE = (
    " UI-14f92 checks the real Chromium accessibility tree at 320x700 and 800x900 during local Guitar-TECHS Play. "
    "Arp enable is a checked `Enable arpeggiator` checkbox; Step division is a `Step division` combobox at Eighth; "
    "Tempo, Step gate, and Step release are sliders named `Tempo, beats per minute`, `Step gate, percent`, and "
    "`Step release, milliseconds`, with respective values/ranges 140/30–300, 80/5–100, and 21/1–100. Tab focuses "
    "the release slider and one ArrowRight changes 20→21 ms on the same Worklet while Play remains active. The "
    "focused control is 44px high; its row is 61px phone / 90px tablet, below sticky navigation at y=63 and inside "
    "the viewport; document widths are 320px / 785px. Captures were inspected, marked `-revied`, then removed by "
    "exact plan/apply: 48,949 B SHA256 `c85dc345d5ec0e1a9807d7e74cba224b183c22c78dec2e23be5f0350f352a8ba`; "
    "85,278 B SHA256 `9386627a22a008dbc09cdb93460dcf97b707ae0a6043780a699934350593e2d6`. Free-step slider semantics "
    "remain for UI-14f93; this browser tree check does not establish OS screen-reader speech."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 18:48 (0:30) UI-14f92: `make -s web-test-ui14f92-monosynth-arp-accessibility-review` "
    "passes at 320x700 and 800x900 during local Guitar-TECHS Play. Chromium reports the Arp checkbox checked, "
    "Step division as Eighth, and Tempo / Gate / Release as sliders with stable names and correct values/ranges. "
    "Tab focuses release; ArrowRight changes 20→21 ms on the same Worklet without stopping playback. The 44px "
    "slider and 61px/90px rows stay visible below sticky navigation, with no document overflow. Both screenshots "
    "were inspected, marked `-revied`, and removed through exact plan/apply; sizes and hashes are in the crosswalk. "
    "`web-js-check`, artifact 3/3 and scratch 10/10 pass. Free-step semantics and OS screen-reader speech remain "
    "open. No production DSP changed. Implementation/test commit 832608d368e016308ab9a5bfc220765063993379 is "
    "verified on upstream main at 0/0."
)

RECORD: dict[str, object] = {
    "name": "Flagship active-chain Mono Synth Arp accessibility-tree review — UI-14f92",
    "date": DATE,
    "category": "Flagship active-chain Mono Synth Arp accessibility-tree review",
    "source_revision": {
        "implementation_commit": IMPLEMENTATION_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-editing and discrete-selection row; UI-14f92 verifies actual "
            "Chromium accessibility-tree semantics and live control delivery during Play."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 and 800x900 with muted browser output and repository-local "
            "prerecorded Guitar-TECHS stereo DI through the browser audio path."
        ),
    },
    "feature": (
        "Verify Arp checkbox, division combobox, and Tempo/Gate/Release slider roles, names, values and ranges; "
        "visible keyboard focus, responsive bounds, and same-Worklet delivery during Play."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f92-monosynth-arp-accessibility-review passes its web-js-check prerequisite and "
            "two Chromium review runs. At both viewports the accessibility tree exposes a checked Enable "
            "arpeggiator checkbox; Step division combobox value Eighth; Tempo slider 140, range 30–300; Step gate "
            "slider 80, range 5–100; and Step release slider 21, range 1–100. Tab focuses release, one real "
            "ArrowRight changes its value from 20 to 21 ms, and the same Worklet receives the update while "
            "division 7, tempo 140, gate 80, and Play remain intact."
        ),
        "visual_review": (
            "At 320x700 and 800x900 the release slider remains 44px high and focused. Its row is 61px on phone "
            "and 90px on tablet, below sticky navigation at y=63 and inside the viewport. Document widths are "
            "320px and 785px. The phone navigation retains its existing horizontal-scroll behavior; the document "
            "has no horizontal overflow. Captures were inspected, marked `-revied`, and removed through exact "
            "plan/apply: 48,949 B SHA256 c85dc345d5ec0e1a9807d7e74cba224b183c22c78dec2e23be5f0350f352a8ba; "
            "85,278 B SHA256 9386627a22a008dbc09cdb93460dcf97b707ae0a6043780a699934350593e2d6."
        ),
        "resources": (
            "The browser self-test reports whole-chain callback telemetry only; it is not isolated to Arp and does "
            "not estimate target-device DSP use or latency. No production processing or fixed latency changed."
        ),
        "repository_checks": (
            "The focused two-viewport review and web-js-check pass; artifact/reviewed-scratch, documentation, "
            "research-state, JSON, and git diff validation are recorded in the guarded closeout."
        ),
        "publication": (
            "The UI-14f92 implementation, browser test, comparison, and research closeout were published together "
            "in commit 832608d368e016308ab9a5bfc220765063993379 on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Physical keyboard, OS screen-reader speech, human listening, and target-device runtime/timing remain manual or gated.",
    ],
    "qualification": (
        "This is Chromium accessibility-tree, keyboard, and responsive-layout evidence for the project-authored "
        "Mono Guitar Synth editor. It does not establish OS screen-reader speech, physical keyboard acceptance, "
        "human listening, flagship hardware/UI parity, or target-device DSP performance. Free-step slider "
        "semantics are not covered."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}
CURRENT = {
    "name": RECORD["name"],
    "date": DATE,
    "category": RECORD["category"],
    "status": STATUS,
}


def append_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [
        index for index, line in enumerate(lines)
        if line.startswith("| Keyboard editing and discrete parameter selection |")
    ]
    if len(matches) != 1:
        raise ValueError(f"expected one keyboard-editing crosswalk row, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f91" not in line or "UI-14f92" in line:
        raise ValueError("published crosswalk is not at the expected UI-14f91 state")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    if not body.rstrip().endswith("|"):
        raise ValueError("keyboard-editing row does not end with a Markdown table separator")
    lines[index] = body.rstrip()[:-1].rstrip() + CROSSWALK_EVIDENCE + " |" + ending
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    previous = [
        index for index, line in enumerate(lines)
        if line.startswith("- [x] 2026-12-30 18:18 (0:08) UI-14f91:")
    ]
    if len(previous) != 1 or any("UI-14f92:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected UI-14f91 state")
    ending = "\n" if lines[previous[0]].endswith("\n") else ""
    lines.insert(previous[0] + 1, VISUAL_ITEM + ending)
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent checklist item, found {len(parents)}")
    old = "Next: UI-14f92 reviews Arp control accessibility-tree semantics during Play."
    new = (
        "UI-14f92 verifies Chromium checkbox/select/slider semantics and same-Worklet updates during Play. "
        "Next: UI-14f93 reviews Free-step semantics and conditional Tempo exposure."
    )
    if old not in lines[parents[0]]:
        raise ValueError("UI-14f parent checklist is not at the expected f92 continuation")
    lines[parents[0]] = lines[parents[0]].replace(old, new)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_HEAD:
        raise ValueError("fetch and synchronize published UI-14f91 closeout first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (556, 324, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("latest_audit", {}).get("implementation_commit") != PREVIOUS_IMPLEMENTATION_COMMIT:
        raise ValueError("published UI-14f91 implementation commit differs from expected predecessor")
    if "UI-14f91" not in crosswalk_text or "UI-14f92" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f91 state")
    if "UI-14f91" not in implementation_text or any(
        line.startswith("- [x]") and "UI-14f92" in line for line in implementation_text.splitlines()
    ):
        raise ValueError("published implementation checklist is not at the expected UI-14f91 state")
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
        " UI-14f92 verifies Chromium's actual Arp accessibility-tree checkbox, combobox and slider roles, stable "
        "names, values and ranges at phone/tablet widths. One ArrowRight updates release 20→21 ms on the same "
        "Worklet during Play; OS screen-reader speech and Free-step semantics remain unverified."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in (
        "previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit",
        "continuation_cursor", "updated",
    ):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("serialized checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f92")
    if state.get("previous_checkpoint_commit") != PREVIOUS_IMPLEMENTATION_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f91")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f93")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 557), ("active_goal_checkpoints", 325)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f92 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if CROSSWALK_EVIDENCE not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md"):
        raise ValueError("published crosswalk is missing UI-14f92 evidence")
    if VISUAL_ITEM not in read_at(head, "IMPLEMENTATION_CHECKLIST.md"):
        raise ValueError("published implementation checklist is missing UI-14f92 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f92 Arp accessibility-tree review verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_HEAD:
        verify_published()
        print("Published UI-14f92 closeout test is idempotent.")
        return
    base, base_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = append_crosswalk(crosswalk_text)
    implementation = update_implementation(implementation_text)
    if action == "plan":
        print("UI-14f92 closeout: completed 556 -> 557; active goal 324 -> 325; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    current = (
        STATE_PATH.read_text(encoding="utf-8"), CROSSWALK_PATH.read_text(encoding="utf-8"),
        IMPLEMENTATION_PATH.read_text(encoding="utf-8"),
    )
    planned = (state_text, crosswalk, implementation)
    published = (base_text, crosswalk_text, implementation_text)
    if action == "test":
        verify_state(expected)
        if current not in (published, planned):
            raise ValueError("a source document changed outside the guarded UI-14f92 plan")
        print("UI-14f92 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f92 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f92 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f92_monosynth_arp_accessibility_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
