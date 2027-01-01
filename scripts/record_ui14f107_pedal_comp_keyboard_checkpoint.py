#!/usr/bin/env python3
"""Record Pedal Compressor keyboard review and its compact sticky-context fix."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

from record_ui14f105_crosswalk_closeout_checkpoint import validate_crosswalk
from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
DATE = "2027-01-01"
BASE_HEAD = "ac48e69796e2293d6613e60c487d2197c7ed3928"
PREVIOUS_NAME = "Flagship browser Noise Gate exact-value keyboard review — UI-14f106"
NAME = "Flagship browser Pedal Compressor exact-value keyboard review — UI-14f107"
PREVIOUS_NEXT_FEATURE = (
    "UI-14c: continue the browser chain-first editor review with another unresolved legacy numeric family and broader "
    "effect-selection/workspace acceptance. UI-14 remains open for the remaining UI-14c, UI-14d, and UI-14f items; "
    "do not begin UI-15 until the P0 browser phase is accepted. Keep native-dialog, OS screen-reader, physical-device, "
    "quiet-host, and human-listening gates separate."
)
NEXT_FEATURE = (
    "UI-14c: continue chain-first editing and integrated-workspace acceptance with the next unresolved browser flow. "
    "Additional legacy numeric families, full preset acceptance, and remaining responsive/accessibility work stay open; "
    "do not begin UI-15 until the P0 browser phase is accepted. Keep physical-device, screen-reader speech, quiet-host, "
    "and human-listening gates separate."
)

STATUS = (
    "Real Chromium keyboard entry for the Pedal Compressor Attack exact-value field passes at 320x700, 390x844, "
    "and 1280x900. Tab from the Attack slider focuses the named 0..100 step-1 number field; typing 37 and Tab "
    "commits 37%, Shift+Tab returns, and Enter on Back to rig restores focus to the same chain item while the "
    "Dynamics/pedal-compressor filters and same local Guitar-TECHS source/Worklet stay active. Visual review caught "
    "the sticky six-block current-rig summary covering Sensitivity on phone widths; disabling that sticky overlay "
    "while the editor is open restores the full parameter group. UI-14 remains open."
)

F106_CURSOR_TEXT = (
    "UI-14f105 confirms all ten named crosswalk rows have browser evidence but does not close the parent P0. "
    "UI-14f106 adds Noise Gate exact-value keyboard coverage at 320x700, 390x844, and 1280x900; additional legacy "
    "numeric families and other responsive/accessibility flows remain open."
)
F107_CURSOR_TEXT = (
    "UI-14f105 confirms all ten named crosswalk rows have browser evidence but does not close the parent P0. "
    "UI-14f106 verifies Noise Gate exact-value keyboard editing. UI-14f107 verifies Pedal Compressor Attack entry "
    "and removes the sticky current-rig overlap on phone widths. Additional legacy numeric families, other "
    "responsive/accessibility flows, and full preset/workspace acceptance remain open."
)

F107_CHECKLIST_ITEM = (
    "- [x] 2027-01-01 12:25 (0:09) UI-14f107: `make -s web-test-ui14f107-pedal-compressor-keyboard-review` passes "
    "at 320x700, 390x844, and 1280x900. With Dynamics / `pedal compressor` filters retained, Chromium Tabs from "
    "the Attack slider to its named 0..100 step-1 number field, types 37, commits on Tab, returns with Shift+Tab, "
    "and Enter on Back to rig restores focus to the same chain item. The same local Guitar-TECHS source/Worklet "
    "continues with finite, non-silent 128-frame stereo blocks. Visual review first found the sticky current-rig "
    "summary obscuring Sensitivity on phone widths; phone-width editor mode now makes that context non-sticky. "
    "Fresh captures at all three sizes show the full compressor controls, visible focus, and no horizontal page "
    "overflow; each was inspected, marked `-revied`, and removed through exact plan/apply. "
    "`make -s web-test-rig-pedal-comp` passes before and after the UI change; `web-js-check`, docs/research, JSON, "
    "artifact/scratch, and diff checks pass. Commit and upstream verification are recorded after publication. "
    "No DSP, memory, callback work, or playback latency changed. UI-14 remains open."
)

UI14_PARENT_ROW = (
    "| [ ] | `UI-14` | P0 | Rework and review the browser/WASM interface flow by flow against the flagship crosswalk; complete "
    "this phase before starting other platform UIs, preserve local-audio Play, and keep review screenshots/video "
    "outside Git using the required revise/delete/fresh-capture cycle. | [ ] | [ ] | [ ] | In progress: all ten "
    "named flagship crosswalk rows have browser/WASM evidence. UI-14f106 verifies Noise Gate exact-value entry; "
    "UI-14f107 verifies Pedal Compressor Attack keyboard entry and fixes the mobile sticky-context overlap. The "
    "parent P0 remains open for other legacy numeric families, broader chain-first/effect-selection and integrated-"
    "workspace acceptance, full preset/import/export/recovery flows, and remaining responsive/accessibility coverage. "
    "UI-14c161/162/164/165/168 already verify active-rig ordering, edge positions, and keyboard row navigation; do "
    "not list live reorder as missing. Keep UI-15–16 after browser acceptance; native picker, OS screen-reader speech, "
    "physical output/listening, and quiet-host/target-device timing remain separate manual or gated checks. |"
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser chain-first numeric keyboard and responsive review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-editing and chain-editing rows, plus the open UI-14c "
            "legacy/non-descriptor exact-value and phone-width acceptance requirements."
        ),
        "runtime": (
            "HeadlessChrome 151 with the local prerecorded stereo Guitar-TECHS DI; browser audio muted. "
            "Pedal Compressor Attack review at 320x700, 390x844, and 1280x900."
        ),
    },
    "feature": (
        "Verify Pedal Compressor Attack exact-value keyboard entry, commit, focus return, filters, and same-source "
        "playback in the chain-first editor; ensure the mobile sticky current-rig context does not cover Sensitivity."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f107-pedal-compressor-keyboard-review` passes at 320x700, 390x844, and "
            "1280x900. The selected effect is ID 5 in Dynamics, with `pedal compressor` search retained. Tab from "
            "Attack reaches its exact-value number input (min 0, max 100, step 1, accessible Attack name, at least "
            "44px high); typing 37 and Tab commits the range and parameter to 37%, Shift+Tab returns, and Enter on "
            "Back to rig restores focus to the same current-rig item. The same Guitar-TECHS source and Worklet keep "
            "playing with finite, non-silent 128-frame stereo blocks. The test checks that the current-rig context "
            "does not overlap the Sensitivity control. `make -s web-test-rig-pedal-comp` passes before and after the "
            "responsive CSS fix."
        ),
        "visual_review": (
            "Initial 320x700 and 390x844 phone captures exposed Sensitivity behind the sticky current-rig summary. "
            "The phone-width editor now makes that context non-sticky. Fresh 320x700, 390x844, "
            "and 1280x900 captures show all four compressor controls, visible Attack focus, no context overlap, and "
            "no horizontal page overflow. Every fresh capture was inspected, marked `-revied`, and removed through "
            "exact reviewed-scratch plan/apply; no image or video is tracked."
        ),
        "repository_checks": (
            "`web-js-check` passes as the browser-test prerequisite. Docs, research-state, JSON, review-artifact, "
            "reviewed-scratch, and `git diff --check` results are recorded in the closeout after validation."
        ),
        "resources": (
            "Only the phone-width browser layout and automated review harness change. No DSP, processor default, "
            "parameter state, audio memory, callback work, or playback latency changes; isolated target-device CPU "
            "and device timing are not claimed."
        ),
        "publication": "The validated UI-14f107 implementation and closeout are published together on upstream main.",
    },
    "remaining": [NEXT_FEATURE],
    "qualification": (
        "This verifies one more legacy numeric family and removes one phone-width editor overlap. It does not close "
        "the broader UI-14 browser parent, other legacy controls, full preset/workspace acceptance, OS screen-reader "
        "speech, physical output/listening, or target-device timing."
    ),
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser chain-first numeric keyboard and responsive review",
    "status": STATUS,
}


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    f106 = [i for i, line in enumerate(lines) if line.startswith("- [x] 2027-01-01 11:55 (0:30) UI-14f106:")]
    if len(f106) != 1 or any("UI-14f107:" in line for line in lines if line.startswith("- [x]")):
        raise ValueError("implementation checklist is not at the expected pre-UI-14f107 state")
    index = f106[0]
    ending = "\n" if lines[index].endswith("\n") else ""
    lines.insert(index + 1, F107_CHECKLIST_ITEM + ending)

    parent_rows = [i for i, line in enumerate(lines) if line.startswith("| [ ] | `UI-14` | P0 |")]
    if len(parent_rows) != 1:
        raise ValueError("expected exactly one open P0 UI-14 parent row")
    lines[parent_rows[0]] = UI14_PARENT_ROW + ("\n" if lines[parent_rows[0]].endswith("\n") else "")

    chain = [i for i, line in enumerate(lines) if line.startswith("- [ ] Continue the chain-first editor.")]
    if len(chain) != 1 or "UI-14f106 verifies Noise Gate exact-value keyboard entry; other legacy/non-descriptor numeric families" not in lines[chain[0]]:
        raise ValueError("chain-first editor cursor differs from the expected UI-14f106 state")
    lines[chain[0]] = lines[chain[0]].replace(
        "UI-14f106 verifies Noise Gate exact-value keyboard entry; other legacy/non-descriptor numeric families, "
        "unified live editing and broader selection remain open.",
        "UI-14f106 verifies Noise Gate exact-value keyboard entry; UI-14f107 verifies Pedal Compressor Attack "
        "keyboard entry and removes the phone-width sticky-context overlap. Other legacy/non-descriptor numeric "
        "families, unified live editing and broader selection remain open.",
    )

    responsive = [i for i, line in enumerate(lines)
                  if line.startswith("- [ ] UI-14f still needs broader keyboard and screen-reader review.")]
    if len(responsive) != 1 or F106_CURSOR_TEXT not in lines[responsive[0]]:
        raise ValueError("responsive/accessibility cursor does not point to UI-14f106")
    lines[responsive[0]] = lines[responsive[0]].replace(F106_CURSOR_TEXT, F107_CURSOR_TEXT)
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines)
            if line.startswith("| Keyboard editing and discrete parameter selection |")]
    if len(rows) != 1 or "UI-14f107" in lines[rows[0]]:
        raise ValueError("keyboard-editing crosswalk row is missing or already contains UI-14f107")
    evidence = (
        " UI-14f107 verifies the Pedal Compressor Attack exact-value keyboard route at 320x700, 390x844, and "
        "1280x900: Tab from Attack focuses the named 0..100 step-1 field, 37 commits on Tab, Shift+Tab returns, "
        "and Enter on Back to rig restores focus to the same chain item. The Dynamics / pedal-compressor filters "
        "and local Guitar-TECHS source/Worklet remain; captured stereo blocks are finite and non-silent. Visual "
        "review caught the sticky current-rig context hiding Sensitivity on phone widths; editor mode now makes "
        "that context non-sticky, and the fresh captures show the complete parameter group with no page overflow. "
        "All fresh captures were reviewed, marked `-revied`, and removed by exact plan/apply."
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
        raise ValueError("freshly fetched upstream main must match the published UI-14f106 checkpoint")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (571, 339, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("previous_checkpoint_commit") != "591fbcc5e96d1c9d2fd29f220c03072a7c847cf8":
        raise ValueError("published UI-14f106 state has an unexpected implementation commit")
    if state.get("continuation_cursor", {}).get("next_feature") != PREVIOUS_NEXT_FEATURE:
        raise ValueError("UI-14f106 cursor differs from the expected remaining browser work")
    if "UI-14f106:" not in implementation_text:
        raise ValueError("implementation checklist is missing UI-14f106")
    validate_crosswalk(crosswalk_text)
    if "UI-14f107" in crosswalk_text:
        raise ValueError("crosswalk already includes UI-14f107")
    return state, state_text, implementation_text, crosswalk_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f107")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f107 adds Pedal Compressor Attack keyboard evidence at 320x700, 390x844, and 1280x900 and removes "
        "the phone-width current-rig sticky overlap while the editor is open. Other legacy numeric families and "
        "broader browser UI-14 acceptance remain open; UI-15 stays deferred."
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
        raise ValueError("serialized UI-14f107 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f107")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match UI-14f107 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor advanced beyond the open browser UI-14 parent")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    if len(state.get("completed_checkpoints", [])) != 572 or len(state.get("active_goal_checkpoints", [])) != 340:
        raise ValueError("research checkpoint counts differ from expected UI-14f107 closeout")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        previous = next((item for item in rows if item.get("name") == PREVIOUS_NAME), None)
        if not isinstance(rows, list) or rows[:2] != [RECORD, previous] or previous is None:
            raise ValueError(f"{key} does not contain the expected UI-14f107 insertion")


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
    if F107_CHECKLIST_ITEM not in implementation or UI14_PARENT_ROW not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f107 evidence or open parent")
    if F107_CURSOR_TEXT not in implementation:
        raise ValueError("published responsive/accessibility checklist has a stale UI-14 cursor")
    if "UI-14f107 verifies the Pedal Compressor Attack exact-value keyboard route" not in crosswalk:
        raise ValueError("published flagship crosswalk is missing Pedal Compressor keyboard evidence")
    validate_crosswalk(crosswalk)
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f107")
    print("Published UI-14f107 Pedal Compressor browser review verified on synchronized main; UI-14 remains open.")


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
        print("UI-14f107 Pedal Compressor keyboard checkpoint plan:")
        print("  Record exact-value Attack keyboard, focus, filter, and local-playback evidence")
        print("  Keep the P0 UI-14 parent unchecked and UI-15 deferred")
        print("  Document the fixed phone-width sticky-context overlap")
        print("  research-state.json: completed 571 -> 572, active 339 -> 340, queued remains 19")
        print("  Continue other chain-first, preset, workspace, and responsive UI-14 browser flows")
        return
    if mode == "test":
        if (next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text or
                json.loads(next_state_text) != expected):
            raise ValueError("UI-14f107 did not produce the expected docs/research changes")
        print("UI-14f107 checklist, crosswalk evidence, research counts, and JSON round-trip pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f107 Pedal Compressor browser evidence; UI-14 remains open.")
        return
    raise SystemExit("Usage: record_ui14f107_pedal_comp_keyboard_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
