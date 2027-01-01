#!/usr/bin/env python3
"""Record Auto Swell Attack keyboard and responsive browser review."""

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
BASE_HEAD = "2d425bff59a8d7a5322967e6d75a6ab4389cc436"
PREVIOUS_NAME = "Flagship browser Optical Compressor fractional-threshold keyboard review — UI-14f108"
NAME = "Flagship browser Auto Swell Attack exact-value keyboard review — UI-14f109"
NEXT_FEATURE = (
    "UI-14c: continue chain-first editing and integrated-workspace acceptance with the next unresolved browser flow. "
    "Additional legacy numeric families, full preset acceptance, and remaining responsive/accessibility work stay open; "
    "do not begin UI-15 until the P0 browser phase is accepted. Keep physical-device, screen-reader speech, quiet-host, "
    "and human-listening gates separate."
)

STATUS = (
    "Real Chromium keyboard entry for the Auto Swell Attack exact-value field passes at 320x700, 390x844, and "
    "1280x900. Tab from the Attack slider focuses its named 1..5000 step-1 number field; typing 325 and Tab commits "
    "the value, Shift+Tab returns, and Enter on Back to rig restores focus to the same chain item while the "
    "Dynamics/auto-swell filters and same local Guitar-TECHS source/Worklet stay active with finite, non-silent stereo "
    "blocks. This is a separate keyboard/focus acceptance path and does not repeat the existing Auto Swell DSP review."
)

F108_CURSOR_TEXT = (
    "UI-14f105 confirms all ten named crosswalk rows have browser evidence but does not close the parent P0. "
    "UI-14f106 verifies Noise Gate exact-value keyboard editing; UI-14f107 verifies Pedal Compressor Attack; "
    "UI-14f108 verifies Optical Compressor fractional Threshold entry at phone, narrow-phone, and desktop widths. "
    "Other legacy numeric families, responsive/accessibility flows, and full preset/workspace acceptance remain open."
)
F109_CURSOR_TEXT = (
    "UI-14f105 confirms all ten named crosswalk rows have browser evidence but does not close the parent P0. "
    "UI-14f106 verifies Noise Gate exact-value keyboard editing; UI-14f107 verifies Pedal Compressor Attack; "
    "UI-14f108 verifies Optical Compressor fractional Threshold; UI-14f109 verifies Auto Swell Attack exact-value "
    "keyboard editing across phone and desktop widths. Other legacy numeric families, responsive/accessibility flows, "
    "and full preset/workspace acceptance remain open."
)

F109_CHECKLIST_ITEM = (
    "- [x] 2027-01-01 13:03 (0:16) UI-14f109: `make -s web-test-ui14f109-auto-swell-keyboard-review` passes at "
    "320x700, 390x844, and 1280x900. With Dynamics / `auto swell` filters retained, Chromium Tabs from Attack to "
    "its named 1..5000 step-1 exact-value field, types 325, commits on Tab, returns with Shift+Tab, and Enter on Back "
    "to rig restores focus to the same chain item. The same local Guitar-TECHS source/Worklet continues with finite, "
    "non-silent 128-frame stereo blocks. The narrow phone capture keeps the selected field and all Auto Swell controls "
    "visible; navigation retains the separately reviewed UI-14f58 horizontal-scroll behavior. Fresh captures were "
    "visually reviewed, marked `-revied`, and removed through exact size/SHA plan/apply: 48,431 B / "
    "`31ffb2ec8094a9d7981dcdff4f81f91817fb4ac486768749a837f16be362ed73`; 63,489 B / "
    "`3234ad03679e291bc730dda0a4e45730e24a0dceff493df52479f78b67d327fa`; 84,658 B / "
    "`476a0f51700dbb67c51470ce9be86da18d90f1a8cc63d06f83c2270908969ec4`. The first assertion run expected "
    "parameter state before the Tab commit; moving that assertion to the commit boundary resolved the test. "
    "`web-js-check`, docs/research, JSON, artifact/scratch, checkpoint, and diff checks pass. This keyboard review "
    "reuses the already-published Auto Swell processing evidence; no DSP, memory, or latency behavior changed. "
    "UI-14 remains open."
)

UI14_PARENT_ROW = (
    "| [ ] | `UI-14` | P0 | Rework and review the browser/WASM interface flow by flow against the flagship crosswalk; complete "
    "this phase before starting other platform UIs, preserve local-audio Play, and keep review screenshots/video "
    "outside Git using the required revise/delete/fresh-capture cycle. | [ ] | [ ] | [ ] | In progress: all ten "
    "named flagship crosswalk rows have browser/WASM evidence. UI-14f106 verifies Noise Gate exact-value entry; "
    "UI-14f107 verifies Pedal Compressor Attack keyboard entry and fixes the mobile sticky-context overlap; UI-14f108 "
    "verifies Optical Compressor fractional Threshold entry; UI-14f109 verifies Auto Swell Attack exact-value keyboard "
    "entry across phone and desktop widths. The parent P0 remains open for other legacy numeric families, broader "
    "chain-first/effect-selection and integrated-workspace acceptance, full preset/import/export/recovery flows, and "
    "remaining responsive/accessibility coverage. UI-14c161/162/164/165/168 already verify active-rig ordering, edge "
    "positions, and keyboard row navigation; do not list live reorder as missing. Keep UI-15–16 after browser acceptance; "
    "native picker, OS screen-reader speech, physical output/listening, and quiet-host/target-device timing remain "
    "separate manual or gated checks. |"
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
            "Auto Swell Attack review at 320x700, 390x844, and 1280x900."
        ),
    },
    "feature": (
        "Verify Auto Swell Attack exact-value keyboard entry, commit, focus return, filters, same-source playback, "
        "and responsive editor visibility in the chain-first workspace, without rerunning the existing DSP review."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f109-auto-swell-keyboard-review` passes at 320x700, 390x844, and 1280x900. "
            "The selected effect is ID 32 in Dynamics with `auto swell` search retained. Tab from Attack reaches its "
            "exact-value number input (min 1, max 5000, step 1, accessible Attack name, at least 44px high); typing "
            "325 and Tab commits the slider and active parameter, Shift+Tab returns, and Enter on Back to rig restores "
            "focus to the same current-rig item. The same Guitar-TECHS source and Worklet keep playing with finite, "
            "non-silent 128-frame stereo blocks. The first run checked the live parameter before the keyboard commit; "
            "the assertion now checks it after Tab, matching the exact-value field's commit boundary."
        ),
        "visual_review": (
            "Fresh 320x700, 390x844, and 1280x900 captures show the selected 325 ms Attack field with visible focus "
            "and the complete Auto Swell control group. The 320px navigation row retains its separately reviewed "
            "horizontal-scroll behavior under UI-14f58. Every capture was inspected, marked `-revied`, then removed "
            "through exact reviewed-scratch size/SHA plan/apply; the empty output directory was separately planned, "
            "removed, and verified absent. No screenshot or video is tracked."
        ),
        "repository_checks": (
            "`web-js-check`, `test-docs`, `research-verify`, research-state JSON, review-artifact, reviewed-scratch, "
            "checkpoint, and `git diff --check` pass at closeout."
        ),
        "resources": (
            "Only the browser review route/driver and its checkpoint record change. The existing Auto Swell effect/DSP "
            "review is reused; no processor default, DSP implementation, parameter state outside the review fixture, "
            "audio memory, callback work, or playback latency changes. No isolated effect DSP percentage is claimed."
        ),
        "publication": "The validated UI-14f109 implementation and closeout are published together on upstream main.",
    },
    "remaining": [NEXT_FEATURE],
    "qualification": (
        "This verifies the Auto Swell Attack keyboard/focus path as a distinct browser interaction. It does not "
        "repeat or replace prior Auto Swell DSP evidence, close the broader UI-14 parent, verify other legacy controls, "
        "or establish OS screen-reader speech, physical output/listening, quiet-host profiling, or target-device timing."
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
    f108 = [i for i, line in enumerate(lines) if line.startswith("- [x] 2027-01-01 12:45 (0:16) UI-14f108:")]
    if len(f108) != 1 or any("UI-14f109:" in line for line in lines if line.startswith("- [x]")):
        raise ValueError("implementation checklist is not at the expected pre-UI-14f109 state")
    index = f108[0]
    ending = "\n" if lines[index].endswith("\n") else ""
    lines.insert(index + 1, F109_CHECKLIST_ITEM + ending)

    parent_rows = [i for i, line in enumerate(lines) if line.startswith("| [ ] | `UI-14` | P0 |")]
    if len(parent_rows) != 1:
        raise ValueError("expected exactly one open P0 UI-14 parent row")
    lines[parent_rows[0]] = UI14_PARENT_ROW + ("\n" if lines[parent_rows[0]].endswith("\n") else "")

    chain = [i for i, line in enumerate(lines) if line.startswith("- [ ] Continue the chain-first editor.")]
    old_chain = (
        "UI-14f106 verifies Noise Gate exact-value keyboard entry; UI-14f107 verifies Pedal Compressor Attack "
        "keyboard entry and removes the phone-width sticky-context overlap; UI-14f108 verifies Optical Compressor "
        "fractional Threshold entry across phone and desktop widths. Other legacy/non-descriptor numeric families, "
        "unified live editing and broader selection remain open."
    )
    new_chain = (
        "UI-14f106 verifies Noise Gate exact-value keyboard entry; UI-14f107 verifies Pedal Compressor Attack "
        "keyboard entry and removes the phone-width sticky-context overlap; UI-14f108 verifies Optical Compressor "
        "fractional Threshold entry across phone and desktop widths; UI-14f109 verifies Auto Swell Attack exact-value "
        "keyboard editing across phone and desktop widths. Other legacy/non-descriptor numeric families, unified live "
        "editing and broader selection remain open."
    )
    if len(chain) != 1 or old_chain not in lines[chain[0]]:
        raise ValueError("chain-first editor cursor differs from the expected UI-14f108 state")
    lines[chain[0]] = lines[chain[0]].replace(old_chain, new_chain)

    responsive = [i for i, line in enumerate(lines)
                  if line.startswith("- [ ] UI-14f still needs broader keyboard and screen-reader review.")]
    if len(responsive) != 1 or F108_CURSOR_TEXT not in lines[responsive[0]]:
        raise ValueError("responsive/accessibility cursor does not point to UI-14f108")
    lines[responsive[0]] = lines[responsive[0]].replace(F108_CURSOR_TEXT, F109_CURSOR_TEXT)
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines)
            if line.startswith("| Keyboard editing and discrete parameter selection |")]
    if len(rows) != 1 or "UI-14f109" in lines[rows[0]]:
        raise ValueError("keyboard-editing crosswalk row is missing or already contains UI-14f109")
    evidence = (
        " UI-14f109 verifies Auto Swell Attack exact-value keyboard editing at 320x700, 390x844, and 1280x900: "
        "Tab from Attack reaches its named 1..5000 step-1 field, 325 ms commits on Tab, Shift+Tab returns, and Enter "
        "on Back to rig restores focus to the same chain item. Dynamics/auto-swell filters and the local Guitar-TECHS "
        "source/Worklet remain with finite, non-silent stereo blocks. Captures show the selected value, visible focus, "
        "and complete control group; captures were reviewed, marked `-revied`, and removed through exact plan/apply. "
        "This is keyboard/focus coverage and reuses the earlier Auto Swell DSP review."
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
        raise ValueError("freshly fetched upstream main must match the published UI-14f108 checkpoint")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (573, 341, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("previous_checkpoint_commit") != "43e5ab8b7e7e93c0122fffd595073eb5198bbc70":
        raise ValueError("published UI-14f108 state has an unexpected implementation commit")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("UI-14f108 cursor differs from the expected remaining browser work")
    if "UI-14f108:" not in implementation_text:
        raise ValueError("implementation checklist is missing UI-14f108")
    validate_crosswalk(crosswalk_text)
    if "UI-14f109" in crosswalk_text:
        raise ValueError("crosswalk already includes UI-14f109")
    return state, state_text, implementation_text, crosswalk_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f109")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f109 adds Auto Swell Attack exact-value keyboard evidence at 320x700, 390x844, and 1280x900, "
        "reusing the earlier effect/DSP review. Other legacy numeric families and broader browser UI-14 acceptance "
        "remain open; UI-15 stays deferred."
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
        raise ValueError("serialized UI-14f109 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f109")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match UI-14f109 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor advanced beyond the open browser UI-14 parent")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    if len(state.get("completed_checkpoints", [])) != 574 or len(state.get("active_goal_checkpoints", [])) != 342:
        raise ValueError("research checkpoint counts differ from expected UI-14f109 closeout")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        previous = next((item for item in rows if item.get("name") == PREVIOUS_NAME), None)
        if not isinstance(rows, list) or rows[:2] != [RECORD, previous] or previous is None:
            raise ValueError(f"{key} does not contain the expected UI-14f109 insertion")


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
    if F109_CHECKLIST_ITEM not in implementation or UI14_PARENT_ROW not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f109 evidence or open parent")
    if F109_CURSOR_TEXT not in implementation:
        raise ValueError("published responsive/accessibility checklist has a stale UI-14 cursor")
    if "UI-14f109 verifies Auto Swell Attack exact-value keyboard editing" not in crosswalk:
        raise ValueError("published flagship crosswalk is missing Auto Swell keyboard evidence")
    validate_crosswalk(crosswalk)
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f109")
    print("Published UI-14f109 Auto Swell keyboard review verified on synchronized main; UI-14 remains open.")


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
        print("UI-14f109 Auto Swell Attack keyboard checkpoint plan:")
        print("  Record exact-value keyboard, focus, filter, and local-playback evidence")
        print("  Reuse completed Auto Swell DSP evidence; keep the P0 UI-14 parent open")
        print("  research-state.json: completed 573 -> 574, active 341 -> 342, queued remains 19")
        print("  Continue other chain-first, preset, workspace, and responsive UI-14 browser flows")
        return
    if mode == "test":
        if (next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text or
                json.loads(next_state_text) != expected):
            raise ValueError("UI-14f109 did not produce the expected docs/research changes")
        print("UI-14f109 checklist, crosswalk evidence, research counts, and JSON round-trip pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f109 Auto Swell keyboard evidence; UI-14 remains open.")
        return
    raise SystemExit("Usage: record_ui14f109_auto_swell_keyboard_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
