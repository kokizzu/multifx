#!/usr/bin/env python3
"""Record the Mono Guitar Synth Arp subdivision keyboard review."""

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
BASE_COMMIT = "d3701426946bb36d742de2d2aae76df69ba28fcd"
PREVIOUS_IMPLEMENTATION_COMMIT = "545954b50630f034bba39852535fa0516955eb13"
PREVIOUS_NAME = "Flagship active-chain Mono Synth Arp timing keyboard review — UI-14f86"
NAME = "Flagship active-chain Mono Synth Arp subdivision keyboard review — UI-14f87"
NEXT_FEATURE = (
    "UI-14f88: test keyboard switching to Mono Guitar Synth Arp Free division during local Guitar-TECHS Play; "
    "verify conditional Free step/Tempo controls, timing state, visible focus, Worklet delivery, and phone/tablet bounds."
)
STATUS = (
    "During local Guitar-TECHS Play at phone and tablet widths, keyboard focus on Step division changes Eighth "
    "to Dotted eighth, through Eighth triplet, and back to Dotted eighth. The selected label and Worklet value "
    "agree at division 8; Tempo remains 120 BPM, Gate remains 80%, Arp stays active, and the focused 44px select fits."
)
CROSSWALK_EVIDENCE = (
    " UI-14f87 verifies keyboard selection of Mono Guitar Synth Arp subdivision during local Guitar-TECHS Play "
    "at 320x700 and 800x900. Tab reaches the labelled Step division select; ArrowDown twice and ArrowUp move "
    "Eighth → Dotted eighth → Eighth triplet → Dotted eighth. The displayed label and selected option agree, "
    "and the same active Worklet receives division 8 while Tempo stays 120 BPM and Gate stays 80%. Arp remains "
    "enabled/selected, focus is visible, the select is 44px high, its row is 61px on phone / 90px on tablet, "
    "the row clears sticky navigation at y=63, and document widths are 320px / 785px. Both captures were "
    "visually inspected, marked `-revied`, and removed through exact plan/apply: 50,590 B SHA256 "
    "`8180dfad09c25f5c0a04ad3e329a48f9dfa1dc3669acbc8b931b942b5621273d`; 86,923 B SHA256 "
    "`c99c747b14cc2c34455df99357cbf6a9c9310347c6add0564b9372be43492364`."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 17:06 (0:16) UI-14f87: `make -s web-test-ui14f87-monosynth-arp-division-review` passes "
    "at 320x700 and 800x900 during local Guitar-TECHS Play. Tab reaches Step division; ArrowDown twice and "
    "ArrowUp change Eighth → Dotted eighth → Eighth triplet → Dotted eighth. The selected label and same "
    "Worklet's division 8 agree; Tempo remains 120 BPM and Gate 80%. Arp stays enabled/selected, focus remains "
    "visible, the select is 44px high, and its 61px/90px row remains below sticky navigation without horizontal "
    "overflow. Both captures were inspected, marked `-revied`, and removed by exact reviewed-scratch plan/apply; "
    "sizes and hashes are in the crosswalk. `web-js-check`, artifact 3/3 and scratch 10/10 pass. The browser "
    "whole-chain CPU samples are not effect/device DSP estimates; production UI and DSP are unchanged. "
    "Implementation/test commit d3701426946bb36d742de2d2aae76df69ba28fcd is verified on upstream main at 0/0."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Mono Synth Arp subdivision keyboard review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-editing row; UI-14f87 verifies discrete Arp subdivision "
            "selection with actual Chromium keyboard events and same-Worklet delivery."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 and 800x900 with muted browser output and repository-local "
            "prerecorded Guitar-TECHS stereo DI through the browser audio path."
        ),
    },
    "feature": (
        "Verify keyboard access to the Arp subdivision select, selected-label synchronization, same-Worklet "
        "state delivery, focus visibility, and responsive bounds while local playback continues."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f87-monosynth-arp-division-review passes its web-js-check prerequisite and two "
            "Chromium review runs. The fixture enables Arp with Eighth selected, sets Tempo 120 and Gate 80%, "
            "and starts local Guitar-TECHS Play. Real Chromium Tab focuses Step division; ArrowDown, ArrowDown, "
            "ArrowUp selects Dotted eighth, Eighth triplet, then Dotted eighth. Recorded Worklet division "
            "history is [7,8,9,8]; final config is division 8 / tempo 120 / gate 80. The option/output labels, "
            "Arp enabled/selected state, visible focus, and active playback all pass."
        ),
        "visual_review": (
            "At 320x700 the select is 44px and its row is 61px high, y=180.5..241.5; at 800x900 the row is "
            "90px high, y=181.3..271.3. Both are below sticky navigation ending at y=63 and inside the viewport; "
            "document widths are 320px and 785px. The phone nav retains its established horizontal-scroll behavior. "
            "Fresh captures were inspected, marked `-revied`, and removed by exact reviewed-scratch plan/apply: "
            "50,590 B SHA256 8180dfad09c25f5c0a04ad3e329a48f9dfa1dc3669acbc8b931b942b5621273d; "
            "86,923 B SHA256 c99c747b14cc2c34455df99357cbf6a9c9310347c6add0564b9372be43492364."
        ),
        "resources": (
            "The 48 kHz / 128-frame browser self-test reports 1,022,628 B state and 192 callbacks, average 3.71% "
            "and peak 37.5% for the whole chain on this host. These browser/timer measurements do not isolate "
            "Arp cost or predict a target device. No production processing changed."
        ),
        "repository_checks": (
            "The two-viewport focused browser test and web-js-check passed; artifact and reviewed-scratch tests, "
            "documentation/research verification, JSON parsing, and git diff checks are recorded at closeout."
        ),
        "publication": (
            "Implementation/test commit d3701426946bb36d742de2d2aae76df69ba28fcd is published on the verified "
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
    old_heading = "| Keyboard editing of numeric parameters |"
    new_heading = "| Keyboard editing and discrete parameter selection |"
    matches = [index for index, line in enumerate(lines) if line.startswith(old_heading)]
    if len(matches) != 1:
        raise ValueError(f"expected one keyboard-editing crosswalk row, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f87" in line:
        raise ValueError("crosswalk row already contains UI-14f87")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    if not body.rstrip().endswith("|"):
        raise ValueError("keyboard-editing row does not end with a Markdown table separator")
    body = body.replace(old_heading, new_heading, 1)
    lines[index] = body.rstrip()[:-1].rstrip() + CROSSWALK_EVIDENCE + " |" + ending
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    previous = [index for index, line in enumerate(lines) if line.startswith("- [x] 2026-12-30 16:50 (0:42) UI-14f86:")]
    if len(previous) != 1 or any("UI-14f87:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected UI-14f86 state")
    ending = "\n" if lines[previous[0]].endswith("\n") else ""
    lines.insert(previous[0] + 1, VISUAL_ITEM + ending)
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent checklist item, found {len(parents)}")
    old = "Next: UI-14f87 reviews keyboard selection of the Arp subdivision."
    new = "UI-14f87 verifies keyboard selection of the Arp subdivision. Next: UI-14f88 reviews switching to Free division and its conditional timing controls."
    if old not in lines[parents[0]]:
        raise ValueError("UI-14f parent checklist is not at the expected f87 continuation")
    lines[parents[0]] = lines[parents[0]].replace(old, new)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize published UI-14f87 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (551, 319, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("latest_audit", {}).get("implementation_commit") != PREVIOUS_IMPLEMENTATION_COMMIT:
        raise ValueError("published UI-14f86 implementation commit differs from the expected predecessor")
    if "UI-14f86" not in crosswalk_text or "UI-14f87" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f86 state")
    if "UI-14f86" not in implementation_text or any(
        line.startswith("- [x]") and "UI-14f87" in line for line in implementation_text.splitlines()
    ):
        raise ValueError("published implementation checklist is not at the expected UI-14f86 state")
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
        " UI-14f87 verifies actual keyboard selection of the Arp subdivision during local playback at phone and "
        "tablet widths; the selected label and same Worklet division agree, while tempo/gate, focus and viewport "
        "bounds remain correct."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in ("previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit", "continuation_cursor", "updated"):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("serialized checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f87")
    if state.get("previous_checkpoint_commit") != PREVIOUS_IMPLEMENTATION_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f86")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f88")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 552), ("active_goal_checkpoints", 320)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f87 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if CROSSWALK_EVIDENCE not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md"):
        raise ValueError("published crosswalk is missing UI-14f87 evidence")
    if VISUAL_ITEM not in read_at(head, "IMPLEMENTATION_CHECKLIST.md"):
        raise ValueError("published implementation checklist is missing UI-14f87 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f87 Arp subdivision keyboard review verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_COMMIT:
        verify_published()
        print("Published UI-14f87 closeout test is idempotent.")
        return
    base, base_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = append_crosswalk(crosswalk_text)
    implementation = update_implementation(implementation_text)
    if action == "plan":
        print("UI-14f87 closeout: completed 551 -> 552; active goal 319 -> 320; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    current = (STATE_PATH.read_text(encoding="utf-8"), CROSSWALK_PATH.read_text(encoding="utf-8"), IMPLEMENTATION_PATH.read_text(encoding="utf-8"))
    planned = (state_text, crosswalk, implementation)
    published = (base_text, crosswalk_text, implementation_text)
    if action == "test":
        verify_state(expected)
        if current not in (published, planned):
            raise ValueError("a source document changed outside the guarded UI-14f87 plan")
        print("UI-14f87 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f87 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f87 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f87_monosynth_arp_division_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
