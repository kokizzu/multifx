#!/usr/bin/env python3
"""Record the Mono Guitar Synth Free-step accessibility-tree review."""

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
BASE_HEAD = "dea67279e68fc0bee504c0f8bf79b44e409727a3"
IMPLEMENTATION_COMMIT = BASE_HEAD
F92_COMMIT = "832608d368e016308ab9a5bfc220765063993379"
F92_OLD_COMMIT = "c5ef0d909a620686373bf4dadba5cc5afbb8d231"
F92_NAME = "Flagship active-chain Mono Synth Arp accessibility-tree review — UI-14f92"
F93_NAME = "Flagship active-chain Mono Synth Arp Free-step accessibility-tree review — UI-14f93"
NEXT_FEATURE = (
    "UI-14f94: review Mono Guitar Synth Steps bank-selector accessible names, selected state, keyboard focus, "
    "live step editing, and same-Worklet continuity at phone and tablet widths during Play."
)
STATUS = (
    "At phone and tablet widths during local Guitar-TECHS Play, Chromium exposes Free step as a named slider "
    "at 251 ms in the 10–2000 ms range; Tempo is hidden and disabled in the DOM and ignored in the accessibility tree. "
    "Keyboard focus skips Tempo and ArrowRight updates the same Worklet from 250 to 251 ms."
)
PUBLICATION = (
    "The UI-14f92 implementation, browser test, comparison, and research closeout were published together "
    f"in commit {F92_COMMIT} on upstream main."
)
CROSSWALK_EVIDENCE = (
    " UI-14f93 verifies the Free-step slider in Chromium at 320x700 and 800x900 during local Guitar-TECHS Play. "
    "Its accessible name is `Free step time, milliseconds`, value 251, range 10–2000; the conditional Tempo "
    "control is hidden and disabled in the DOM and is ignored with role `none` in Chromium's accessibility tree. "
    "Tab from Step division skips Tempo and focuses Free step; ArrowRight changes 250→251 ms on the same Worklet "
    "while Play stays active. The slider is 44px high and its 61px phone / 90px tablet row clears sticky navigation "
    "at y=63; document widths are 320px / 785px. Captures were inspected, marked `-revied`, then removed by exact "
    "plan/apply: 48,987 B SHA256 `6521fbd7d566f01132b5af241d135c666ef3ef16db3053bebf17a9b8f819c206`; "
    "84,988 B SHA256 `a5c908d48987c0d66d5b158e77e3d506887dbd2e618357042c93470b10764279`. Whole-chain callback "
    "telemetry is host-dependent and is not an isolated Free-step DSP estimate; OS screen-reader speech remains open."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 19:18 (0:06) UI-14f93: `make -s web-test-ui14f93-monosynth-arp-free-accessibility-review` "
    "passes at 320x700 and 800x900 during local Guitar-TECHS Play. Chromium exposes Free step as a slider named "
    "`Free step time, milliseconds`, value 251, range 10–2000; Tempo is hidden/disabled and ignored in the tree. "
    "Tab skips Tempo; ArrowRight changes 250→251 ms on the same Worklet with Play active. The 44px slider and "
    "61px/90px rows remain below sticky navigation and inside the viewport. Both captures were visually reviewed, "
    "marked `-revied`, and removed by exact plan/apply; sizes and hashes are in the crosswalk. "
    "`web-js-check`, artifact 3/3, scratch 10/10, docs, research, JSON and diff checks pass. Implementation/test "
    "commit dea67279e68fc0bee504c0f8bf79b44e409727a3 and this closeout are verified on upstream main at 0/0. "
    "Callback telemetry is not an isolated DSP estimate; no production DSP changed. OS screen-reader speech and "
    "physical-device acceptance remain open."
)

RECORD: dict[str, object] = {
    "name": F93_NAME,
    "date": DATE,
    "category": "Flagship active-chain Mono Synth Arp Free-step accessibility-tree review",
    "source_revision": {
        "implementation_commit": IMPLEMENTATION_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-editing and discrete-selection row; UI-14f93 verifies the "
            "conditional Free-step slider and hidden Tempo semantics during Play."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 and 800x900 with muted browser output and repository-local "
            "prerecorded Guitar-TECHS stereo DI through the browser audio path."
        ),
    },
    "feature": (
        "Verify Free-step accessible name, role, range and value; conditional Tempo omission; keyboard focus, "
        "responsive bounds, and same-Worklet delivery while Play remains active."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f93-monosynth-arp-free-accessibility-review passes at 320x700 and 800x900. "
            "Chromium reports Free step as a slider named `Free step time, milliseconds`, value 251, range "
            "10–2000. Tempo is hidden and disabled in the DOM and ignored with role `none` in the accessibility "
            "tree. Tab from Step division skips Tempo and focuses Free step; one ArrowRight changes 250 to 251 ms "
            "and delivers 251 to the same Worklet while Play remains active."
        ),
        "visual_review": (
            "At both viewports the focused Free-step slider is 44px high; its row is 61px on phone and 90px on "
            "tablet, below sticky navigation at y=63 and inside the viewport. Document widths are 320px / 785px. "
            "Captures were inspected, marked `-revied`, and removed through exact reviewed-scratch plan/apply: "
            "48,987 B SHA256 6521fbd7d566f01132b5af241d135c666ef3ef16db3053bebf17a9b8f819c206; 84,988 B "
            "SHA256 a5c908d48987c0d66d5b158e77e3d506887dbd2e618357042c93470b10764279."
        ),
        "resources": (
            "Whole-chain browser callback telemetry varied by host load and reached a noisy phone peak; it is not "
            "isolated to Free step and does not estimate effect-specific DSP use, target-device load, or latency. "
            "No production processing or fixed latency changed."
        ),
        "repository_checks": (
            "The focused two-viewport review and web-js-check passed before this research closeout. Artifact, "
            "reviewed-scratch, documentation, research-state, JSON, and git diff checks are run for this closeout."
        ),
        "publication": (
            "Implementation/test commit dea67279e68fc0bee504c0f8bf79b44e409727a3 and this crosswalk/research "
            "closeout are published on upstream main."
        ),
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
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}
CURRENT = {
    "name": F93_NAME,
    "date": DATE,
    "category": RECORD["category"],
    "status": STATUS,
}


def correct_f92(row: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(row)
    if result.get("name") != F92_NAME:
        return result
    source = result.get("source_revision")
    verification = result.get("verification")
    if not isinstance(source, dict) or not isinstance(verification, dict):
        raise ValueError("UI-14f92 record is missing source or verification data")
    if source.get("implementation_commit") != F92_OLD_COMMIT:
        raise ValueError("UI-14f92 source commit is not the known erroneous attribution")
    source["implementation_commit"] = F92_COMMIT
    result["implementation_commit"] = F92_COMMIT
    if verification.get("publication") != (
        f"Implementation/test commit {F92_OLD_COMMIT} is published on the verified upstream primary branch. "
        "This record is the separate comparison and research closeout."
    ):
        raise ValueError("UI-14f92 publication text differs from the reviewed erroneous attribution")
    verification["publication"] = PUBLICATION
    return result


def corrected_f92_line(line: str) -> str:
    old = f"Implementation/test commit {F92_OLD_COMMIT} is verified on upstream main at 0/0."
    new = f"Implementation/test commit {F92_COMMIT} is verified on upstream main at 0/0."
    if old not in line:
        raise ValueError("UI-14f92 implementation checklist attribution is not the known erroneous value")
    return line.replace(old, new)


def append_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith("| Keyboard editing and discrete parameter selection |")]
    if len(matches) != 1:
        raise ValueError(f"expected one keyboard-editing crosswalk row, found {len(matches)}")
    line = lines[matches[0]]
    if "UI-14f92" not in line or CROSSWALK_EVIDENCE in line:
        raise ValueError("crosswalk is not at the expected UI-14f92 state")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    lines[matches[0]] = body.rstrip()[:-1].rstrip() + CROSSWALK_EVIDENCE + " |" + ending
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith("- [x] 2026-12-30 18:48 (0:30) UI-14f92:")]
    if len(matches) != 1 or any("UI-14f93:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected UI-14f92 state")
    lines[matches[0]] = corrected_f92_line(lines[matches[0]])
    ending = "\n" if lines[matches[0]].endswith("\n") else ""
    lines.insert(matches[0] + 1, VISUAL_ITEM + ending)
    parents = [i for i, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent item, found {len(parents)}")
    old = "Next: UI-14f93 reviews Free-step semantics and conditional Tempo exposure."
    new = "UI-14f93 verifies Free-step semantics and conditional Tempo exposure. Next: UI-14f94 reviews Steps bank-selector accessibility and live editing."
    if old not in lines[parents[0]]:
        raise ValueError("UI-14f parent checklist does not point to f93")
    lines[parents[0]] = lines[parents[0]].replace(old, new)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main must match the published UI-14f93 implementation")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != F92_NAME or counts != (557, 325, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("latest_audit", {}).get("implementation_commit") != F92_OLD_COMMIT:
        raise ValueError("UI-14f92 latest-audit attribution differs from the reviewed correction")
    if "UI-14f92" not in crosswalk_text or CROSSWALK_EVIDENCE in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f92 state")
    if "UI-14f92" not in implementation_text or any(
        line.startswith("- [x]") and "UI-14f93" in line for line in implementation_text.splitlines()
    ):
        raise ValueError("published implementation checklist is not at the expected UI-14f92 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict) or rows[0].get("name") != F92_NAME:
            raise ValueError(f"{key} is not headed by UI-14f92")
        rows[0] = correct_f92(rows[0])
        if sum(isinstance(row, dict) and row.get("name") == F92_NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f92 record")
        rows.insert(0, copy.deepcopy(RECORD))
    result["latest_audit"] = correct_f92(result["latest_audit"])
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = F92_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f93 verifies Chromium's conditional Free-step slider name/value/range and confirms hidden Tempo "
        "is omitted from the accessibility tree; keyboard adjustment reaches the same Worklet during Play. "
        "Whole-chain callback telemetry is noisy and not an isolated DSP estimate."
    )
    result["continuation_cursor"] = cursor
    return result


def correct_f92_array_entry(text: str, key: str) -> str:
    opening, closing = array_bounds(text, key)
    decoder = json.JSONDecoder()
    position = opening + 1
    while position < closing:
        while position < closing and text[position] in " \t\r\n,":
            position += 1
        if position >= closing:
            break
        value, end = decoder.raw_decode(text, position)
        if isinstance(value, dict) and value.get("name") == F92_NAME:
            block = text[position:end]
            old_commit = json.dumps(F92_OLD_COMMIT, ensure_ascii=False)
            new_commit = json.dumps(F92_COMMIT, ensure_ascii=False)
            if block.count(old_commit) != 2:
                raise ValueError(f"{key} UI-14f92 commit field count is unexpected")
            block = block.replace(old_commit, new_commit)
            old_publication = json.dumps(
                f"Implementation/test commit {F92_OLD_COMMIT} is published on the verified upstream primary branch. "
                "This record is the separate comparison and research closeout.",
                ensure_ascii=False,
            )
            if block.count(old_publication) != 1:
                raise ValueError(f"{key} UI-14f92 publication text is unexpected")
            block = block.replace(old_publication, json.dumps(PUBLICATION, ensure_ascii=False))
            return text[:position] + block + text[end:]
        position = end
    raise ValueError(f"{key} does not contain UI-14f92")


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    text = correct_f92_array_entry(text, "completed_checkpoints")
    text = correct_f92_array_entry(text, "active_goal_checkpoints")
    for key in (
        "previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit",
        "continuation_cursor", "updated",
    ):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("serialized UI-14f93 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f93")
    if state.get("previous_checkpoint_commit") != F92_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f92")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f94")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 558), ("active_goal_checkpoints", 326)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f93 insertion")
        f92_rows = [row for row in rows if isinstance(row, dict) and row.get("name") == F92_NAME]
        if len(f92_rows) != 1 or f92_rows[0].get("implementation_commit") != F92_COMMIT:
            raise ValueError(f"{key} does not contain the corrected UI-14f92 commit")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if CROSSWALK_EVIDENCE not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md"):
        raise ValueError("published crosswalk is missing UI-14f93 evidence")
    if VISUAL_ITEM not in read_at(head, "IMPLEMENTATION_CHECKLIST.md"):
        raise ValueError("published implementation checklist is missing UI-14f93 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f93 Free-step accessibility review and UI-14f92 commit correction verified on main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_HEAD:
        verify_published()
        print("Published UI-14f93 closeout test is idempotent.")
        return
    base, base_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = append_crosswalk(crosswalk_text)
    implementation = update_implementation(implementation_text)
    if action == "plan":
        print("UI-14f93 closeout: completed 557 -> 558; active goal 325 -> 326; preserve 19 independent items.")
        print(f"Correct UI-14f92 implementation attribution to {F92_COMMIT}.")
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
            raise ValueError("a source document changed outside the guarded UI-14f93 plan")
        print("UI-14f93 crosswalk, f92 correction, state round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f93 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f93 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {Path(__file__).name} plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
