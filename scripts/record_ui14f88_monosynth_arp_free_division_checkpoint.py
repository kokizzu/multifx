#!/usr/bin/env python3
"""Record the Mono Guitar Synth Arp Free-division keyboard review."""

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
BASE_COMMIT = "04748703e7c955e774376ae70e7eafdacfe38c3d"
PREVIOUS_IMPLEMENTATION_COMMIT = "d3701426946bb36d742de2d2aae76df69ba28fcd"
PREVIOUS_NAME = "Flagship active-chain Mono Synth Arp subdivision keyboard review — UI-14f87"
NAME = "Flagship active-chain Mono Synth Arp Free-division keyboard review — UI-14f88"
NEXT_FEATURE = (
    "UI-14f89: review keyboard return from Free to synced Eighth Arp division during local Guitar-TECHS Play; "
    "verify Tempo re-enables, Free step hides, values persist, and the same Worklet receives the restored configuration."
)
STATUS = (
    "During local Guitar-TECHS Play at phone and tablet widths, seven ArrowUp presses change Eighth to Free. "
    "Tempo hides/disables; Free step becomes visible/enabled. Tab skips hidden Tempo, ArrowRight changes Free "
    "step 250 to 251 ms, and the output mirror and same Worklet agree."
)
CROSSWALK_EVIDENCE = (
    " UI-14f88 verifies keyboard switching of Mono Guitar Synth Arp to Free division during local Guitar-TECHS "
    "Play at 320x700 and 800x900. Seven ArrowUp presses change Eighth to Free, hiding/disabling Tempo and "
    "revealing/enabling Free step. Tab skips the hidden Tempo control; ArrowRight changes the default Free step "
    "from 250 to 251 ms. The output mirror and same Worklet config agree (division 0, tempo 120, free step 251, "
    "gate 80). Arp stays enabled/selected and visible focus reaches the 44px Free step input. Its row is 61px "
    "on phone / 90px on tablet, below sticky navigation at y=63; document widths are 320px / 785px. Both "
    "screenshots were inspected, marked `-revied`, and removed through exact plan/apply: 48,992 B SHA256 "
    "`907db22b2587e62878fd92e5ca96149a816204b0a462a583a2f7ec9f44191b86`; 84,934 B SHA256 "
    "`e79071684be0aead2e0e4acdf4725fa4db36d41608fd27965ccf9b0df58d2b61`."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 17:17 (0:12) UI-14f88: `make -s web-test-ui14f88-monosynth-arp-free-division-review` passes "
    "at 320x700 and 800x900 with local Guitar-TECHS Play. Seven ArrowUp presses change Eighth to Free; Tempo "
    "hides and disables while Free step appears and enables. Tab skips hidden Tempo, ArrowRight changes Free "
    "step 250→251 ms, and its output mirror and Worklet config agree. Arp remains enabled/selected; focus is "
    "visible on the 44px slider; the 61px/90px row stays within the viewport below sticky navigation without "
    "horizontal overflow. Both screenshots were visually reviewed, marked `-revied`, and removed by exact plan/apply; "
    "sizes and hashes are in the crosswalk. `web-js-check`, artifact 3/3 and scratch 10/10 pass. Whole-chain "
    "browser CPU samples are not effect/device DSP estimates; no production DSP changed. Implementation/test "
    "commit 04748703e7c955e774376ae70e7eafdacfe38c3d is verified on upstream main at 0/0."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Mono Synth Arp Free-division keyboard review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-editing and discrete-selection row; UI-14f88 verifies "
            "conditional Free-step/Tempo controls and keyboard state delivery."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 and 800x900 with muted browser output and repository-local "
            "prerecorded Guitar-TECHS stereo DI through the browser audio path."
        ),
    },
    "feature": (
        "Verify keyboard selection of Free division, conditional Free step/Tempo visibility and enabled state, "
        "keyboard traversal/edit, output mirror, same-Worklet config, focus, and responsive bounds during Play."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f88-monosynth-arp-free-division-review passes its web-js-check prerequisite "
            "and two Chromium review runs. Starting from Eighth, real Chromium ArrowUp×7 selects Free; Tempo "
            "is hidden/disabled and Free step is visible/enabled. Tab skips Tempo and reaches Free step; "
            "ArrowRight changes 250→251 ms. Worklet division history is [7,6,5,4,3,2,1,0], and final config "
            "is division 0 / tempo 120 / free step 251 / gate 80. Arp remains enabled/selected and Play remains active."
        ),
        "visual_review": (
            "At 320x700 the focused Free step row is 61px high, y=245.5..306.5; at 800x900 it is 90px high, "
            "y=181.3..271.3. Both clear sticky navigation ending at y=63 and remain in the viewport. The input is "
            "44px high; page widths are 320px / 785px without horizontal overflow. The phone nav retains its "
            "existing horizontal-scroll behavior. Captures were inspected, marked `-revied`, and removed by exact "
            "plan/apply: 48,992 B SHA256 907db22b2587e62878fd92e5ca96149a816204b0a462a583a2f7ec9f44191b86; "
            "84,934 B SHA256 e79071684be0aead2e0e4acdf4725fa4db36d41608fd27965ccf9b0df58d2b61."
        ),
        "resources": (
            "The 48 kHz / 128-frame browser self-test reports 1,022,628 B state and 192–193 dry callbacks with "
            "2.93–3.11% average and 37.5% peak; wet samples use 352–368 callbacks with 3.94–3.97% average and "
            "37.5% peak for the whole chain on this host. These browser/timer measurements do not "
            "isolate Arp cost or predict target-device performance. No production processing changed."
        ),
        "repository_checks": (
            "The focused two-viewport review and web-js-check pass; artifact/reviewed-scratch, documentation, "
            "research-state, JSON, and git diff validation are recorded in the guarded closeout."
        ),
        "publication": (
            "Implementation/test commit 04748703e7c955e774376ae70e7eafdacfe38c3d is published on the verified "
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
    if "UI-14f88" in line:
        raise ValueError("crosswalk row already contains UI-14f88")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    if not body.rstrip().endswith("|"):
        raise ValueError("keyboard-editing row does not end with a Markdown table separator")
    lines[index] = body.rstrip()[:-1].rstrip() + CROSSWALK_EVIDENCE + " |" + ending
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    previous = [index for index, line in enumerate(lines) if line.startswith("- [x] 2026-12-30 17:06 (0:16) UI-14f87:")]
    if len(previous) != 1 or any("UI-14f88:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected UI-14f87 state")
    ending = "\n" if lines[previous[0]].endswith("\n") else ""
    lines.insert(previous[0] + 1, VISUAL_ITEM + ending)
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent checklist item, found {len(parents)}")
    old = "Next: UI-14f88 reviews switching to Free division and its conditional timing controls."
    new = "UI-14f88 verifies Free division and conditional controls. Next: UI-14f89 reviews keyboard return to synced Eighth division."
    if old not in lines[parents[0]]:
        raise ValueError("UI-14f parent checklist is not at the expected f88 continuation")
    lines[parents[0]] = lines[parents[0]].replace(old, new)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize published UI-14f88 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (552, 320, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("latest_audit", {}).get("implementation_commit") != PREVIOUS_IMPLEMENTATION_COMMIT:
        raise ValueError("published UI-14f87 implementation commit differs from the expected predecessor")
    if "UI-14f87" not in crosswalk_text or "UI-14f88" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f87 state")
    if "UI-14f87" not in implementation_text or any(
        line.startswith("- [x]") and "UI-14f88" in line for line in implementation_text.splitlines()
    ):
        raise ValueError("published implementation checklist is not at the expected UI-14f87 state")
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
        " UI-14f88 verifies Free division's conditional controls: Tempo hides/disables, Free step appears/enables, "
        "Tab reaches Free step, and its keyboard update reaches the same Worklet during local phone/tablet playback."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f88")
    if state.get("previous_checkpoint_commit") != PREVIOUS_IMPLEMENTATION_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f87")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f89")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 553), ("active_goal_checkpoints", 321)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f88 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if CROSSWALK_EVIDENCE not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md"):
        raise ValueError("published crosswalk is missing UI-14f88 evidence")
    if VISUAL_ITEM not in read_at(head, "IMPLEMENTATION_CHECKLIST.md"):
        raise ValueError("published implementation checklist is missing UI-14f88 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f88 Free-division keyboard review verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_COMMIT:
        verify_published()
        print("Published UI-14f88 closeout test is idempotent.")
        return
    base, base_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = append_crosswalk(crosswalk_text)
    implementation = update_implementation(implementation_text)
    if action == "plan":
        print("UI-14f88 closeout: completed 552 -> 553; active goal 320 -> 321; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    current = (STATE_PATH.read_text(encoding="utf-8"), CROSSWALK_PATH.read_text(encoding="utf-8"), IMPLEMENTATION_PATH.read_text(encoding="utf-8"))
    planned = (state_text, crosswalk, implementation)
    published = (base_text, crosswalk_text, implementation_text)
    if action == "test":
        verify_state(expected)
        if current not in (published, planned):
            raise ValueError("a source document changed outside the guarded UI-14f88 plan")
        print("UI-14f88 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f88 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f88 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f88_monosynth_arp_free_division_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
