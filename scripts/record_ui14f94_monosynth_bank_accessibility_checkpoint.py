#!/usr/bin/env python3
"""Record the Mono Guitar Synth step-bank accessibility and live-edit review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic
from record_zoom_b1on_role_crosswalk_checkpoint import array_bounds


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_HEAD = "eaf0a373f76bcf6ac6d5e2d7115cd49abd97b4e8"
F93_COMMIT = "dea67279e68fc0bee504c0f8bf79b44e409727a3"
NAME = "Flagship active-chain Mono Synth step-bank accessibility and live-edit review — UI-14f94"
F93_NAME = "Flagship active-chain Mono Synth Arp Free-step accessibility-tree review — UI-14f93"
NEXT_FEATURE = (
    "UI-14f95: continue the next unreviewed browser/WASM flow against the flagship crosswalk; capture its visual and behavior evidence."
)
STATUS = (
    "At 320x700 and 800x900 during local Guitar-TECHS Play, Chromium exposes a named Synth step bank group, "
    "four buttons named 1–4, 5–8, 9–12 and 13–16 with their pressed states, and Step 5 as a slider named "
    "`Step 5 semitone shift`, value +1 in the −24…+24 range. Keyboard Tab reaches bank 5–8, Enter selects it, "
    "and ArrowRight changes Step 5 from 0 to +1 semitone on the same Worklet while Play stays active."
)
PUBLICATION = (
    f"Implementation/test commit {BASE_HEAD} and this crosswalk/research closeout are published on upstream main."
)
CROSSWALK_EVIDENCE = (
    " UI-14f94 verifies the Mono Guitar Synth step-bank controls in Chromium at 320x700 and 800x900 during local "
    "Guitar-TECHS Play. The accessibility tree exposes a group named `Synth step bank`, buttons named `1–4`, "
    "`5–8`, `9–12`, `13–16` with false/true/false/false pressed state after keyboard selection, and Step 5 as a "
    "slider named `Step 5 semitone shift`, value +1, range −24…+24. Tab reaches bank 5–8, Enter selects it, "
    "three further Tabs reach Step 5, and ArrowRight changes 0→+1 semitone with the value mirror and same Worklet "
    "updated; Play remains active and Worklet identity changes are zero. Bank buttons are 44px high; the focused "
    "step row is 61px on phone / 90px on tablet, below sticky navigation at y=63 and inside the viewport. "
    "Document widths are 320px / 785px. Captures were inspected, marked `-revied`, and removed through exact "
    "reviewed-scratch plan/apply: 45,580 B SHA256 `b5ebd540e76c24a44317eba5a21271a01ab7855546579d84092b3a9c1b32b4bc`; "
    "82,283 B SHA256 `8776b6fa39ac9f05a1cf91a1adcab1c476f1ec83ef90b366055a78f3d020f5e8`. Whole-chain callback "
    "telemetry is host-dependent and not a per-effect DSP estimate. OS screen-reader speech and physical-device "
    "acceptance remain open."
)
CHECKLIST_ITEM = (
    "- [x] 2026-12-30 19:47 (0:09) UI-14f94: `make -s web-test-ui14f94-monosynth-bank-accessibility-review` "
    "passes at 320x700 and 800x900 during local Guitar-TECHS Play. Chromium exposes the named bank group, all "
    "four button names and pressed states, and Step 5 as a named slider with value +1 and range −24…+24. "
    "Keyboard selection/editing updates the same Worklet with playback active. Both screenshots were visually "
    "reviewed, marked `-revied`, and removed by exact plan/apply; sizes and hashes are in the crosswalk. "
    "`web-js-check`, artifact 3/3, scratch 10/10, docs, research, JSON and diff checks pass. "
    f"Implementation/test commit {BASE_HEAD} and this closeout are verified on upstream main at 0/0. "
    "Whole-chain callback telemetry is not an isolated DSP estimate; no production DSP changed. OS screen-reader "
    "speech and physical-device acceptance remain open."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Mono Synth step-bank accessibility and live-edit review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-editing and discrete-selection row; UI-14f94 checks "
            "step-bank names/pressed state and a live slider edit while Play is active."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 and 800x900 with muted browser output and repository-local "
            "prerecorded Guitar-TECHS stereo DI through the browser audio path."
        ),
    },
    "feature": (
        "Verify the accessible step-bank group, button names and pressed states, Step 5 slider name/range/value, "
        "keyboard bank selection and editing, responsive bounds, and same-Worklet continuity during Play."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f94-monosynth-bank-accessibility-review passes at 320x700 and 800x900. "
            "Chromium reports group `Synth step bank`; buttons `1–4`, `5–8`, `9–12`, `13–16` with the selected "
            "5–8 button pressed; Step 5 is a slider named `Step 5 semitone shift`, value 1, range −24…+24. "
            "Tab/Enter selects bank 5–8, three further Tabs focus Step 5, and ArrowRight changes 0 to +1 "
            "semitone on the same Worklet while Play stays active."
        ),
        "visual_review": (
            "Bank buttons are 44px high. The focused step row is 61px on phone and 90px on tablet, below sticky "
            "navigation at y=63 and inside the viewport; document widths are 320px / 785px. Captures were inspected, "
            "marked `-revied`, and removed through exact reviewed-scratch plan/apply: 45,580 B SHA256 "
            "b5ebd540e76c24a44317eba5a21271a01ab7855546579d84092b3a9c1b32b4bc; 82,283 B SHA256 "
            "8776b6fa39ac9f05a1cf91a1adcab1c476f1ec83ef90b366055a78f3d020f5e8."
        ),
        "resources": (
            "Observed callback telemetry covers the full chain and varies with host load; it is not isolated to "
            "step-bank controls or the Mono Synth effect and does not estimate target-device DSP use or latency. "
            "No production processing, memory, or fixed latency changed."
        ),
        "repository_checks": (
            "The focused two-viewport browser review passed before this research closeout and was reused. "
            "web-js-check, artifact and reviewed-scratch tests, documentation, research-state, JSON, and "
            "git diff checks pass for this closeout."
        ),
        "publication": PUBLICATION,
    },
    "remaining": [
        NEXT_FEATURE,
        "Physical keyboard, OS screen-reader speech, human listening, and target-device runtime/timing remain manual or gated.",
    ],
    "qualification": (
        "This is Chromium accessibility-tree, keyboard, and responsive-layout evidence for the project-authored "
        "Mono Guitar Synth editor. It does not establish OS screen-reader speech, physical keyboard acceptance, "
        "human listening, flagship hardware/UI parity, or target-device DSP performance. Callback telemetry is "
        "whole-chain and host-dependent, not an isolated effect estimate."
    ),
    "implementation_commit": BASE_HEAD,
    "status": STATUS,
}
CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": RECORD["category"],
    "status": STATUS,
}


def append_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines)
               if line.startswith("| Keyboard editing and discrete parameter selection |")]
    if len(matches) != 1:
        raise ValueError(f"expected one keyboard-editing crosswalk row, found {len(matches)}")
    line = lines[matches[0]]
    if "UI-14f93" not in line or "UI-14f94" in line:
        raise ValueError("crosswalk is not at the expected UI-14f93 state")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    lines[matches[0]] = body.rstrip()[:-1].rstrip() + CROSSWALK_EVIDENCE + " |" + ending
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    prior = [index for index, line in enumerate(lines)
             if line.startswith("- [x] 2026-12-30 19:18 (0:06) UI-14f93:")]
    if len(prior) != 1 or any("UI-14f94:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected UI-14f93 state")
    ending = "\n" if lines[prior[0]].endswith("\n") else ""
    lines.insert(prior[0] + 1, CHECKLIST_ITEM + ending)
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent item, found {len(parents)}")
    old = "Next: UI-14f94 reviews Steps bank-selector accessibility and live editing."
    new = "UI-14f94 verifies step-bank names/pressed state and live Step 5 editing. Next: UI-14f95 continues the next unreviewed browser/WASM flow against the flagship crosswalk."
    if old not in lines[parents[0]]:
        raise ValueError("UI-14f parent checklist does not point to UI-14f94")
    lines[parents[0]] = lines[parents[0]].replace(old, new)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main must match the published UI-14f94 implementation")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != F93_NAME or counts != (558, 326, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("latest_audit", {}).get("implementation_commit") != F93_COMMIT:
        raise ValueError("UI-14f93 latest-audit implementation commit differs from the expected source")
    if "UI-14f93" not in crosswalk_text or "UI-14f94" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f93 state")
    if "UI-14f93" not in implementation_text or any(
        line.startswith("- [x]") and "UI-14f94" in line for line in implementation_text.splitlines()
    ):
        raise ValueError("published implementation checklist is not at the expected UI-14f93 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict) or rows[0].get("name") != F93_NAME:
            raise ValueError(f"{key} is not headed by UI-14f93")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = F93_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f94 verifies Chromium step-bank names/pressed state and keyboard editing of Step 5 on the same "
        "Worklet during Play at phone and tablet sizes. Whole-chain callback telemetry is host-dependent and "
        "not an isolated effect estimate."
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
        raise ValueError("serialized UI-14f94 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f94")
    if state.get("previous_checkpoint_commit") != F93_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f93 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f95")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 559), ("active_goal_checkpoints", 327)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f94 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if CROSSWALK_EVIDENCE not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md"):
        raise ValueError("published crosswalk is missing UI-14f94 evidence")
    if CHECKLIST_ITEM not in read_at(head, "IMPLEMENTATION_CHECKLIST.md"):
        raise ValueError("published implementation checklist is missing UI-14f94 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f94 step-bank accessibility review verified on main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_HEAD:
        verify_published()
        print("Published UI-14f94 closeout test is idempotent.")
        return
    base, base_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = append_crosswalk(crosswalk_text)
    implementation = update_implementation(implementation_text)
    if action == "plan":
        print("UI-14f94 closeout: completed 558 -> 559; active goal 326 -> 327; preserve 19 independent items.")
        print(f"Implementation source: {BASE_HEAD}")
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
            raise ValueError("a source document changed outside the guarded UI-14f94 plan")
        print("UI-14f94 crosswalk, checklist, state round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f94 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f94 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {Path(__file__).name} plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
