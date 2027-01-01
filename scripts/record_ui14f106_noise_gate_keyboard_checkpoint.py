#!/usr/bin/env python3
"""Record Noise Gate exact-value keyboard acceptance without closing UI-14 early."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

from record_ui14f105_crosswalk_closeout_checkpoint import FLOW_LABELS, validate_crosswalk
from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
DATE = "2027-01-01"
BASE_HEAD = "591fbcc5e96d1c9d2fd29f220c03072a7c847cf8"
PREVIOUS_NAME = "Flagship browser/WASM crosswalk closeout — UI-14f105"
NAME = "Flagship browser Noise Gate exact-value keyboard review — UI-14f106"
NEXT_FEATURE = (
    "UI-14c: continue the browser chain-first editor review with another unresolved legacy numeric family and broader "
    "effect-selection/workspace acceptance. UI-14 remains open for the remaining UI-14c, UI-14d, and UI-14f items; "
    "do not begin UI-15 until the P0 browser phase is accepted. Keep native-dialog, OS screen-reader, physical-device, "
    "quiet-host, and human-listening gates separate."
)
PREVIOUS_NEXT_FEATURE = (
    "UI-15: implement and review graphical Linux and Windows workflows after browser/WASM acceptance. Start with the "
    "existing host surfaces and compare local audio, rig/effect discovery, editing, presets, scenes, and performance "
    "feedback with the same flagship crosswalk. Keep Android app UI after desktop acceptance; preserve all hardware, "
    "native-dialog, screen-reader, human-listening, and target-device gates."
)

STATUS = (
    "The chain-first Noise Gate threshold exact-value field passes real Chromium keyboard editing at 320x700, "
    "390x844, and 1280x900. Tab moves from the range control to the number field, typing -74 dB and Tab commits "
    "the value, Shift+Tab returns to the field, and Enter on Back to rig returns focus to the same chain item. "
    "The dynamics/noise-gate filters remain selected and the same local Guitar-TECHS source and Worklet continue "
    "with finite, non-silent stereo blocks. UI-14 remains open: this verifies one additional numeric family, not "
    "the full browser parent or every remaining preset, workspace, responsive, and accessibility flow."
)

F105_OLD_ENDING = (
    "Browser-only crosswalk review is complete; native file-dialog, OS screen-reader, physical output/listening, "
    "and device timing remain manual. Commit `e8f19f3a` and this closeout are verified on upstream `main` at 0/0. "
    "Next: UI-15 graphical Linux and Windows workflows."
)
F105_CORRECTION = (
    "The ten-row crosswalk audit is complete, but this did not close the broader P0 UI-14 parent. Chain-first and "
    "additional legacy numeric editing, integrated workspace and full preset acceptance, and remaining responsive/"
    "accessibility flows are still tracked below. UI-15 remains after UI-14 browser acceptance."
)
F106_CHECKLIST_ITEM = (
    "- [x] 2027-01-01 11:55 (0:30) UI-14f106: `make -s web-test-rig-legacy-numeric-keyboard-review` passes for "
    "Studio Pan Delay, Noise Gate, and Diatonic Harmonizer at 390x844 and 1280x900; "
    "`make -s web-test-ui14f50-compact-numeric-editor-review` passes all three effects at 320x700. For Noise Gate, "
    "Chromium Tabs from the threshold slider to the exact-value number, types -74 dB, commits on Tab, returns with "
    "Shift+Tab, and Enter on Back to rig restores focus to the same chain item. The field keeps its -100..0 range, "
    "step 1, accessible Gate threshold name and 44px target; category/search and the same local Guitar-TECHS "
    "source/Worklet remain intact with finite non-silent 128-frame stereo blocks after edit and close. "
    "`make -s web-test-rig-gate` also passes the full six-parameter default/edit/recall regression. Nine fresh "
    "captures were inspected, marked `-revied`, and removed by exact reviewed-scratch plan/apply; both empty output "
    "directories were separately reviewed and removed. Artifact tests pass 3/3, reviewed-scratch tests 10/10, "
    "documentation 325/358, research 571 completed / 339 active / 19 queued, JSON and `git diff --check` pass. "
    "Test-only implementation `591fbcc5` and this checkpoint are verified on upstream `main` at 0/0. No production "
    "DSP, default, processor state, callback work, or playback latency changed. UI-14 remains open; UI-15 is still "
    "deferred."
)

UI14_PARENT_ROW = (
    "| [ ] | `UI-14` | P0 | Rework and review the browser/WASM interface flow by flow against the flagship crosswalk; complete "
    "this phase before starting other platform UIs, preserve local-audio Play, and keep review screenshots/video "
    "outside Git using the required revise/delete/fresh-capture cycle. | [ ] | [ ] | [ ] | In progress: all ten "
    "named flagship crosswalk rows have browser/WASM evidence, and UI-14f106 adds Noise Gate exact-value keyboard "
    "coverage at 320x700, 390x844, and 1280x900. The parent P0 remains open for additional legacy numeric families, "
    "remaining chain-first/effect-selection and integrated-workspace acceptance, full preset/import/export/recovery "
    "flows, and broader responsive/accessibility coverage. UI-14c161/162/164/165/168 already verify active-rig "
    "ordering, edge positions, and keyboard row navigation; do not list live reorder as missing. Keep UI-15–16 "
    "after browser acceptance; native picker, OS screen-reader speech, physical output/listening, and quiet-host/"
    "target-device timing remain separate manual or gated checks. |"
)

F106_CURSOR_TEXT = (
    "UI-14f105 confirms all ten named crosswalk rows have browser evidence but does not close the parent P0. "
    "UI-14f106 adds Noise Gate exact-value keyboard coverage at 320x700, 390x844, and 1280x900; additional legacy "
    "numeric families and other responsive/accessibility flows remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser chain-first exact-value keyboard review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-editing crosswalk and the open UI-14c legacy/non-descriptor "
            "numeric-entry requirement."
        ),
        "runtime": (
            "HeadlessChrome 151 with the local prerecorded stereo Guitar-TECHS DI; browser audio muted. "
            "Noise Gate exact-value review at 320x700, 390x844, and 1280x900."
        ),
    },
    "feature": (
        "Verify exact-value keyboard entry, commit, visible focus return, chain return, retained filters, and "
        "same-source playback for a legacy Noise Gate range parameter."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-rig-legacy-numeric-keyboard-review` passes six browser runs: Studio Pan Delay, "
            "Noise Gate, and Diatonic Harmonizer at 390x844 and 1280x900. `make -s "
            "web-test-ui14f50-compact-numeric-editor-review` passes all three at 320x700. Noise Gate starts at "
            "-60 dB; keyboard entry commits -74 dB through the existing range-control change path, retains "
            "dynamics/noise-gate filters, and returns focus to the same current-rig item. The tested number field "
            "is named, min -100, max 0, step 1, and at least 44px high. The same Guitar-TECHS source and Worklet "
            "produce 32 finite, non-silent 128-frame stereo blocks after editing and again after editor close. "
            "`make -s web-test-rig-gate` also passes its full tuple edit/recall regression."
        ),
        "visual_review": (
            "Nine fresh captures cover the three numeric editors at 320x700, 390x844, and 1280x900. Each was "
            "visually inspected; the Noise Gate exact-value field and visible focus fit the editor at all three "
            "sizes, with no horizontal document overflow. Every capture was marked `-revied` and removed through "
            "exact reviewed-scratch plan/apply. Both empty private output directories were separately planned "
            "and removed. No screenshot or video is tracked."
        ),
        "prior_results": (
            "Before running browser tests, existing Windows preset/FIR MinGW/Wine smoke results were read from "
            "the 2026-12-24 checklist checkpoint and reused. No Wine test was needed or rerun; an unrelated "
            "Tacticduar Chrome session was left untouched."
        ),
        "repository_checks": (
            "`web-js-check` ran as the browser-target prerequisite; `make -s test-ui-review-artifact "
            "test-reviewed-scratch` passes 3/3 and 10/10. `make -s test-docs research-verify` passes with "
            "325/358 documentation and 571 completed / 339 active / 19 queued research entries. JSON round-trip "
            "and `git diff --check` pass."
        ),
        "resources": (
            "The change is confined to browser test routing and Make review targets. No production DSP, processor "
            "default/state, audio buffers, callback work, or fixed playback latency changed; effect DSP remains "
            "unchanged. Browser control-path CPU and DOM memory are not measured by this acceptance test."
        ),
        "publication": (
            f"Noise Gate keyboard coverage is published in `{BASE_HEAD}` on upstream main; the research/checklist "
            "checkpoint is validated and published separately."
        ),
    },
    "remaining": [NEXT_FEATURE],
    "qualification": (
        "This review establishes browser/WASM keyboard behavior for one more legacy numeric family, not full "
        "flagship parity, every effect parameter, OS screen-reader speech, physical output/listening, or device "
        "timing."
    ),
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser chain-first exact-value keyboard review",
    "status": STATUS,
}


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    f105 = [index for index, line in enumerate(lines) if line.startswith("- [x] 2027-01-01 11:19 (0:15) UI-14f105:")]
    if len(f105) != 1 or any("UI-14f106:" in line for line in lines if line.startswith("- [x]")):
        raise ValueError("implementation checklist is not at the expected pre-UI-14f106 state")
    index = f105[0]
    if F105_OLD_ENDING not in lines[index]:
        raise ValueError("UI-14f105 entry does not contain its premature UI-15 cursor")
    ending = "\n" if lines[index].endswith("\n") else ""
    lines[index] = lines[index].replace(F105_OLD_ENDING, F105_CORRECTION)
    lines.insert(index + 1, F106_CHECKLIST_ITEM + ending)

    parent_rows = [i for i, line in enumerate(lines) if line.startswith("| [ ] | `UI-14` | P0 |")]
    if len(parent_rows) != 1:
        raise ValueError("expected exactly one open P0 UI-14 parent row")
    lines[parent_rows[0]] = UI14_PARENT_ROW + ("\n" if lines[parent_rows[0]].endswith("\n") else "")

    chain = [i for i, line in enumerate(lines) if line.startswith("- [ ] Continue the chain-first editor.")]
    if len(chain) != 1:
        raise ValueError("expected exactly one open chain-first editor item")
    old_chain = "Unified live editing, numeric entry for other legacy parameters and broader selection remain open."
    new_chain = (
        "UI-14f106 verifies Noise Gate exact-value keyboard entry; other legacy/non-descriptor numeric families, "
        "unified live editing and broader selection remain open."
    )
    if old_chain not in lines[chain[0]]:
        raise ValueError("chain-first item does not contain the expected legacy numeric cursor")
    lines[chain[0]] = lines[chain[0]].replace(old_chain, new_chain)

    responsive = [i for i, line in enumerate(lines) if line.startswith("- [ ] UI-14f still needs broader keyboard and screen-reader review.")]
    old_cursor = (
        "All ten flagship crosswalk flows now have browser/WASM evidence. Browser-only flow review is complete; "
        "native picker, OS screen-reader speech, physical output/listening and target-device timing remain manual. "
        "Next: UI-15 graphical Linux/Windows workflows."
    )
    if len(responsive) != 1 or old_cursor not in lines[responsive[0]]:
        raise ValueError("responsive/accessibility cursor does not point to the expected UI-14f105 item")
    lines[responsive[0]] = lines[responsive[0]].replace(old_cursor, F106_CURSOR_TEXT)
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [index for index, line in enumerate(lines)
            if line.startswith("| Keyboard editing and discrete parameter selection |")]
    if len(rows) != 1 or "UI-14f106" in lines[rows[0]]:
        raise ValueError("keyboard-editing crosswalk row is missing or already contains UI-14f106")
    evidence = (
        " UI-14f106 verifies the Noise Gate chain-first exact-value field at 320x700, 390x844, and 1280x900: "
        "Tab from the threshold slider, type -74 dB, Tab commits, Shift+Tab returns, and Enter on Back to rig "
        "restores focus to the same chain item. Category/search and the same local Guitar-TECHS source/Worklet "
        "remain intact with finite, non-silent stereo blocks. The field retains its -100..0 range, step 1, "
        "accessible name and 44px target. All nine refreshed captures were inspected, marked `-revied`, and "
        "removed through exact reviewed-scratch plan/apply."
    )
    line = lines[rows[0]]
    newline = "\n" if line.endswith("\n") else ""
    content = line[:-1] if newline else line
    if not content.endswith(" |"):
        raise ValueError("keyboard-editing crosswalk row has an unexpected terminator")
    lines[rows[0]] = content[:-2] + evidence + " |" + newline
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main must match the published UI-14f106 implementation")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (570, 338, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("previous_checkpoint_commit") != "e8f19f3a89086e54c594a4038df945eedee9b118":
        raise ValueError("published UI-14f105 state has an unexpected implementation commit")
    if state.get("continuation_cursor", {}).get("next_feature") != PREVIOUS_NEXT_FEATURE:
        raise ValueError("UI-14f105 cursor differs from the premature UI-15 handoff")
    if "UI-14f105:" not in implementation_text:
        raise ValueError("implementation checklist is missing UI-14f105")
    validate_crosswalk(crosswalk_text)
    if "UI-14f106" in crosswalk_text:
        raise ValueError("keyboard-editing row already contains UI-14f106")
    if len(FLOW_LABELS) != 10:
        raise ValueError("the core crosswalk flow inventory changed unexpectedly")
    return state, state_text, implementation_text, crosswalk_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f106")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f106 adds chain-first Noise Gate exact-value keyboard evidence at 320x700, 390x844, and 1280x900. "
        "Correction: UI-14f105 audited the ten named crosswalk rows only; it did not close the P0 UI-14 parent. "
        "Keep the remaining UI-14c/UI-14d/UI-14f browser tasks open and do not advance to UI-15 until browser "
        "acceptance is complete."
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
        raise ValueError("serialized UI-14f106 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f106")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match UI-14f106 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor advanced beyond the open browser UI-14 parent")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    if len(state.get("completed_checkpoints", [])) != 571 or len(state.get("active_goal_checkpoints", [])) != 339:
        raise ValueError("research checkpoint counts differ from expected UI-14f106 closeout")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        previous = next((item for item in rows if item.get("name") == PREVIOUS_NAME), None)
        if not isinstance(rows, list) or rows[:2] != [RECORD, previous] or previous is None:
            raise ValueError(f"{key} does not contain the expected UI-14f106 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    if F106_CHECKLIST_ITEM not in implementation or UI14_PARENT_ROW not in implementation:
        raise ValueError("published implementation checklist is missing the UI-14f106 evidence or open parent")
    if F106_CURSOR_TEXT not in implementation:
        raise ValueError("published responsive/accessibility checklist has a stale UI-14f105 cursor")
    if "UI-14f106 verifies the Noise Gate chain-first exact-value field" not in crosswalk:
        raise ValueError("published flagship crosswalk is missing Noise Gate keyboard evidence")
    validate_crosswalk(crosswalk)
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f106")
    print("Published UI-14f106 Noise Gate browser review verified on synchronized main; UI-14 remains open.")


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode == "verify":
        verify_published()
        return
    state, state_text, implementation_text, crosswalk_text = base_inputs()
    expected = updated_state(state)
    next_state_text = render_state_text(state_text, expected)
    next_implementation_text = update_implementation(implementation_text)
    next_crosswalk_text = update_crosswalk(crosswalk_text)
    verify_state(json.loads(next_state_text))
    validate_crosswalk(next_crosswalk_text)
    if mode == "plan":
        print("UI-14f106 Noise Gate exact-value keyboard review checkpoint plan:")
        print("  Preserve UI-14f105 as the ten-row crosswalk audit; correct its premature UI-15 cursor")
        print("  Add Noise Gate exact-value keyboard evidence at compact, phone, and desktop sizes")
        print("  Update the keyboard-editing crosswalk row and keep the P0 UI-14 parent unchecked")
        print("  research-state.json: completed 570 -> 571, active 338 -> 339, queued remains 19")
        print("  Continue remaining UI-14c/UI-14d/UI-14f work before UI-15")
        return
    if mode == "test":
        if (next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text or
                json.loads(next_state_text) != expected):
            raise ValueError("UI-14f106 did not produce the expected docs/research changes")
        print("UI-14f106 checklist correction, crosswalk evidence, research counts, and JSON round-trip pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f106 Noise Gate browser evidence; UI-14 remains open.")
        return
    raise SystemExit("Usage: record_ui14f106_noise_gate_keyboard_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
