#!/usr/bin/env python3
"""Record the Mono Guitar Synth Arp synced-return keyboard review."""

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
BASE_COMMIT = "23d7fc8a46842df712d1487244a3eeccdce5466d"
PREVIOUS_IMPLEMENTATION_COMMIT = "04748703e7c955e774376ae70e7eafdacfe38c3d"
PREVIOUS_NAME = "Flagship active-chain Mono Synth Arp Free-division keyboard review — UI-14f88"
NAME = "Flagship active-chain Mono Synth Arp synced-return keyboard review — UI-14f89"
NEXT_FEATURE = (
    "UI-14f90: review keyboard disabling and re-enabling Mono Guitar Synth Arp during local Guitar-TECHS Play; "
    "verify values persist and the same Worklet receives each state without stopping playback."
)
STATUS = (
    "During local Guitar-TECHS Play at phone and tablet widths, ArrowDown x7 returns Arp from Free to synced "
    "Eighth. Tempo reappears/enables at 140 BPM, Free step hides/disables while retaining 251 ms, and the same "
    "Worklet receives division 7 / tempo 140 / free step 251 / gate 80."
)
CROSSWALK_EVIDENCE = (
    " UI-14f89 verifies keyboard return of Mono Guitar Synth Arp from Free to synced Eighth during local "
    "Guitar-TECHS Play at 320x700 and 800x900. Seven ArrowDown presses select Eighth; Tempo reappears/enables "
    "and retains 140 BPM, while Free step hides/disables and retains 251 ms. Tab skips the hidden Free-step "
    "control and reaches the 44px Tempo exact-value editor with visible focus. The output mirror and same Worklet "
    "agree at division 7 / tempo 140 / free step 251 / gate 80; history is [0,1,2,3,4,5,6,7]. The 61px phone / "
    "90px tablet Tempo row clears sticky navigation at y=63; document widths are 320px / 785px. Both captures "
    "were inspected, marked `-revied`, and removed through exact plan/apply: 49,926 B SHA256 "
    "`3d9aa64431045fc50abfabcae826e18439a7fc9e09ef9b7e686288b5d1fee289`; 86,318 B SHA256 "
    "`8e470588718c6a8de82491400dabee4ddae26f2c03856dd85b13ac2f66cda9d0`."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 17:33 (0:11) UI-14f89: `make -s web-test-ui14f89-monosynth-arp-synced-return-review` passes "
    "at 320x700 and 800x900 during local Guitar-TECHS Play. Seven ArrowDown presses return division Free to Eighth; "
    "Tempo reappears/enables at 140 BPM and Free step hides/disables while retaining 251 ms. Tab skips Free step "
    "and reaches the 44px Tempo exact-value editor with visible focus. The output mirror and same Worklet agree at "
    "division 7 / tempo 140 / free step 251 / gate 80. The 61px/90px row stays in-bounds below sticky navigation "
    "with no horizontal page overflow. Both screenshots were visually reviewed, marked `-revied`, and removed by "
    "exact plan/apply; sizes and hashes are in the crosswalk. `web-js-check`, artifact 3/3 and scratch 10/10 pass. "
    "Whole-chain browser CPU samples are not effect/device DSP estimates; no production DSP changed. "
    "Implementation/test commit 23d7fc8a46842df712d1487244a3eeccdce5466d is verified on upstream main at 0/0."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Mono Synth Arp synced-return keyboard review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-editing and discrete-selection row; UI-14f89 verifies "
            "conditional synced-Tempo/Free-step controls and keyboard state delivery."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 and 800x900 with muted browser output and repository-local "
            "prerecorded Guitar-TECHS stereo DI through the browser audio path."
        ),
    },
    "feature": (
        "Verify keyboard return from Free to Eighth, conditional Tempo/Free-step visibility and enabled state, "
        "retained values, output mirrors, same-Worklet config, focus, and responsive bounds during Play."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f89-monosynth-arp-synced-return-review passes its web-js-check prerequisite "
            "and two Chromium review runs. Starting from Free with Tempo 140, Free step 251, and Gate 80, real "
            "Chromium ArrowDown x7 selects Eighth. Tempo is visible/enabled and Free step hidden/disabled; the "
            "values remain 140/251/80. Tab skips Free step and reaches the Tempo exact-value field. Worklet "
            "division history is [0,1,2,3,4,5,6,7], and final config is division 7 / tempo 140 / free step 251 / "
            "gate 80. Arp remains enabled/selected and Play remains active."
        ),
        "visual_review": (
            "At 320x700 the focused Tempo row is 61px high, y=245.5..306.5; at 800x900 it is 90px high, "
            "y=181.3..271.3. Both clear sticky navigation ending at y=63 and remain in the viewport. The exact-value "
            "input is 44px high; page widths are 320px / 785px without horizontal overflow. The phone nav retains "
            "its existing horizontal-scroll behavior. Captures were inspected, marked `-revied`, and removed by "
            "exact plan/apply: 49,926 B SHA256 3d9aa64431045fc50abfabcae826e18439a7fc9e09ef9b7e686288b5d1fee289; "
            "86,318 B SHA256 8e470588718c6a8de82491400dabee4ddae26f2c03856dd85b13ac2f66cda9d0."
        ),
        "resources": (
            "The 48 kHz / 128-frame browser self-test reports 1,022,628 B state and 192 callbacks with "
            "3.13–4.30% average and 37.5% peak; wet samples use 368–376 callbacks with 3.09–4.18% average and "
            "37.5% peak for the whole chain on this host. These browser/timer measurements do not isolate Arp cost "
            "or predict target-device performance. No production processing changed."
        ),
        "repository_checks": (
            "The focused two-viewport review and web-js-check pass; artifact/reviewed-scratch, documentation, "
            "research-state, JSON, and git diff validation are recorded in the guarded closeout."
        ),
        "publication": (
            "Implementation/test commit 23d7fc8a46842df712d1487244a3eeccdce5466d is published on the verified "
            "upstream primary branch. This record is the separate comparison and research closeout."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Physical keyboard, OS screen-reader speech, human listening, and target-device runtime/timing remain manual or gated.",
    ],
    "qualification": (
        "This is browser keyboard and responsive-layout evidence for the project-authored Mono Guitar Synth "
        "editor. It does not establish physical keyboard or screen-reader acceptance, human listening, flagship "
        "hardware/UI parity, or target-device DSP performance."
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
        if line.startswith("| Keyboard editing and discrete parameter selection |")
    ]
    if len(matches) != 1:
        raise ValueError(f"expected one keyboard-editing crosswalk row, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f89" in line:
        raise ValueError("crosswalk row already contains UI-14f89")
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
        if line.startswith("- [x] 2026-12-30 17:17 (0:12) UI-14f88:")
    ]
    if len(previous) != 1 or any("UI-14f89:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected UI-14f88 state")
    ending = "\n" if lines[previous[0]].endswith("\n") else ""
    lines.insert(previous[0] + 1, VISUAL_ITEM + ending)
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent checklist item, found {len(parents)}")
    old = "Next: UI-14f89 reviews keyboard return to synced Eighth division."
    new = "UI-14f89 verifies keyboard return to Eighth. Next: UI-14f90 reviews Arp enable/disable by keyboard during Play."
    if old not in lines[parents[0]]:
        raise ValueError("UI-14f parent checklist is not at the expected f89 continuation")
    lines[parents[0]] = lines[parents[0]].replace(old, new)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize published UI-14f89 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (553, 321, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("latest_audit", {}).get("implementation_commit") != PREVIOUS_IMPLEMENTATION_COMMIT:
        raise ValueError("published UI-14f88 implementation commit differs from expected predecessor")
    if "UI-14f88" not in crosswalk_text or "UI-14f89" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f88 state")
    if "UI-14f88" not in implementation_text or any(
        line.startswith("- [x]") and "UI-14f89" in line for line in implementation_text.splitlines()
    ):
        raise ValueError("published implementation checklist is not at the expected UI-14f88 state")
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
        " UI-14f89 verifies return to synced Eighth: Tempo re-enables and retains 140 BPM, Free step hides and "
        "retains 251 ms, focus reaches the Tempo exact-value editor, and Worklet config agrees during Play."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f89")
    if state.get("previous_checkpoint_commit") != PREVIOUS_IMPLEMENTATION_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f88")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f90")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 554), ("active_goal_checkpoints", 322)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f89 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if CROSSWALK_EVIDENCE not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md"):
        raise ValueError("published crosswalk is missing UI-14f89 evidence")
    if VISUAL_ITEM not in read_at(head, "IMPLEMENTATION_CHECKLIST.md"):
        raise ValueError("published implementation checklist is missing UI-14f89 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f89 synced-return keyboard review verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_COMMIT:
        verify_published()
        print("Published UI-14f89 closeout test is idempotent.")
        return
    base, base_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = append_crosswalk(crosswalk_text)
    implementation = update_implementation(implementation_text)
    if action == "plan":
        print("UI-14f89 closeout: completed 553 -> 554; active goal 321 -> 322; preserve 19 independent items.")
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
            raise ValueError("a source document changed outside the guarded UI-14f89 plan")
        print("UI-14f89 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f89 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f89 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f89_monosynth_arp_synced_return_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
