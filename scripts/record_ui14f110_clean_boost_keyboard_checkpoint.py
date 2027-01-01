#!/usr/bin/env python3
"""Record the Clean Boost exact-value keyboard browser review."""

from __future__ import annotations

import copy
from datetime import datetime
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

from record_ui14f105_crosswalk_closeout_checkpoint import validate_crosswalk
from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
DATE = "2027-01-01"
TIMEZONE = ZoneInfo("Asia/Singapore")
TASK_STARTED = datetime(2027, 1, 1, 13, 9, tzinfo=TIMEZONE)
BASE_HEAD = "52f78c97c12d8acd60f698367986c00fef36d203"
PREVIOUS_STATE_COMMIT = "2d425bff59a8d7a5322967e6d75a6ab4389cc436"
PREVIOUS_NAME = "Flagship browser Auto Swell Attack exact-value keyboard review — UI-14f109"
NAME = "Flagship browser Clean Boost exact-gain keyboard review — UI-14f110"
NEXT_FEATURE = (
    "UI-14c: continue chain-first editing and integrated-workspace acceptance with the next unresolved browser flow. "
    "Additional legacy numeric families, full preset acceptance, and remaining responsive/accessibility work stay open; "
    "do not begin UI-15 until the P0 browser phase is accepted. Keep physical-device, screen-reader speech, quiet-host, "
    "and human-listening gates separate."
)

F109_CURSOR_TEXT = (
    "UI-14f105 confirms all ten named crosswalk rows have browser evidence but does not close the parent P0. "
    "UI-14f106 verifies Noise Gate exact-value keyboard editing; UI-14f107 verifies Pedal Compressor Attack; "
    "UI-14f108 verifies Optical Compressor fractional Threshold; UI-14f109 verifies Auto Swell Attack exact-value "
    "keyboard editing across phone and desktop widths. Other legacy numeric families, responsive/accessibility flows, "
    "and full preset/workspace acceptance remain open."
)
F110_CURSOR_TEXT = (
    "UI-14f105 confirms all ten named crosswalk rows have browser evidence but does not close the parent P0. "
    "UI-14f106 verifies Noise Gate exact-value keyboard editing; UI-14f107 verifies Pedal Compressor Attack; "
    "UI-14f108 verifies Optical Compressor fractional Threshold; UI-14f109 verifies Auto Swell Attack; UI-14f110 "
    "verifies Clean Boost gain keyboard editing across phone and desktop widths. Other legacy numeric families, "
    "responsive/accessibility flows, and full preset/workspace acceptance remain open."
)

CHAIN_OLD = (
    "UI-14f106 verifies Noise Gate exact-value keyboard entry; UI-14f107 verifies Pedal Compressor Attack keyboard "
    "entry and removes the phone-width sticky-context overlap; UI-14f108 verifies Optical Compressor fractional "
    "Threshold entry across phone and desktop widths; UI-14f109 verifies Auto Swell Attack exact-value keyboard "
    "editing across phone and desktop widths. Other legacy/non-descriptor numeric families, unified live editing and "
    "broader selection remain open."
)
CHAIN_NEW = (
    "UI-14f106 verifies Noise Gate exact-value keyboard entry; UI-14f107 verifies Pedal Compressor Attack keyboard "
    "entry and removes the phone-width sticky-context overlap; UI-14f108 verifies Optical Compressor fractional "
    "Threshold entry across phone and desktop widths; UI-14f109 verifies Auto Swell Attack exact-value keyboard "
    "editing; UI-14f110 verifies Clean Boost gain exact-value keyboard editing across phone and desktop widths. "
    "Other legacy/non-descriptor numeric families, unified live editing and broader selection remain open."
)
UI14C_OLD = (
    "UI-14f31/32 now makes the sticky current-rig summary selectable by pointer and keyboard while filters stay visible "
    "and focus returns. UI-14f33–f35 reviewed the unified editor and two legacy numeric families; additional "
    "legacy/non-descriptor controls remain open."
)
UI14C_NEW = (
    "UI-14f31/32 now makes the sticky current-rig summary selectable by pointer and keyboard while filters stay visible "
    "and focus returns. UI-14f33–f35 reviewed the unified editor and two legacy numeric families; UI-14f106–f110 add "
    "keyboard exact-value evidence for Noise Gate, Pedal Compressor, Optical Compressor, Auto Swell and Clean Boost. "
    "Additional legacy/non-descriptor controls, unified live editing and broader selection remain open."
)

STATUS = (
    "Real Chromium keyboard entry for Clean Boost gain passes at 320x700, 390x844, and 1280x900. In the filtered "
    "Drive / clean-boost chain-first editor, Tab from the 0..24 dB, 0.5 dB-step gain slider reaches its named exact "
    "number field; typing 5.5 and Tab commits the value and changes the comparison selector to Custom · 5.5 dB. "
    "Shift+Tab returns to the edited value and Enter on Back to rig restores focus to the same chain item. The local "
    "Guitar-TECHS source and Worklet continue with finite, non-silent 128-frame stereo blocks after edit and close."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser chain-first numeric keyboard and responsive review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-editing and chain-editing rows, plus UI-14c's open "
            "legacy/non-descriptor exact-value, keyboard-focus, local-playback and phone-width requirements."
        ),
        "runtime": (
            "HeadlessChrome 151, local prerecorded stereo Guitar-TECHS DI, browser audio muted; Clean Boost "
            "keyboard/focus review at 320x700, 390x844, and 1280x900."
        ),
    },
    "feature": (
        "Verify Clean Boost exact-value gain entry, 0.5 dB rounding, comparison-selector synchronization, keyboard "
        "focus return, retained Drive/search filters, same-source playback, and responsive editor visibility."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f110-clean-boost-keyboard-review` and `make -s web-test-rig-boost` pass. "
            "At 320x700, 390x844, and 1280x900, Chromium Tabs from the gain slider to its named 0..24 step-0.5 "
            "exact-value field, types 5.5, and commits on Tab. The gain display and comparison selector settle to "
            "5.5 dB / Custom; the existing Boost regression separately verifies that a 5.4 dB input rounds to "
            "5.5 dB. Shift+Tab returns to the "
            "field and Enter on Back to rig restores focus to the same current-rig item. Drive / clean-boost filters "
            "remain selected, and the same Guitar-TECHS source and Worklet continue with finite, non-silent "
            "128-frame stereo blocks after edit and close. `web-js-check` runs as a prerequisite. The first focused "
            "run exposed a missing Shift modifier in the new test driver; after adding it, the route passed, and the "
            "final run also asserts the displayed value and Custom selection."
        ),
        "visual_review": (
            "Fresh 320x700, 390x844, and 1280x900 captures show the selected 5.5 dB exact-value field with visible "
            "focus, the synchronized Custom comparison selector, reset action, enabled Clean Boost row, and no "
            "horizontal page overflow. The phone navigation retains the separately reviewed UI-14f58 "
            "horizontal-scroll behavior. Captures (47,355 B / SHA256 `e3d03c6ae4879ebbb82603d77db90096df5b25b3a7a1ff2562fbea09b71bce06`; "
            "60,273 B / `166c8b440686881f35089e43234239eebb2213a36ca9a5a07a7d47bfcb9908bd`; 101,945 B / "
            "`bf7ace1c6e2990247734cb15da2fe716dda8da25522bf7f85dc32074440c449b`) were inspected, marked `-revied`, "
            "then removed with exact reviewed-scratch size/SHA plan/apply. The empty output directory was separately "
            "planned, removed, and verified absent."
        ),
        "repository_checks": (
            "`web-test-rig-boost`, `web-js-check`, reviewed-scratch tests (10/10), docs, research verification, "
            "research-state JSON, checkpoint tests, artifact checks, and `git diff --check` pass at closeout."
        ),
        "resources": (
            "This adds browser review coverage only. It does not change Clean Boost processing, defaults, processor "
            "state, callback work, memory, or latency; no new DSP percentage is claimed. Previously documented Wine "
            "results were reused (Pick Burst 2.453 µs / 0.09199%; Bass Attack Softener 3.629 µs / 0.13608% of the "
            "48 kHz stereo/128-frame budget). No new Wine or gated performance test ran."
        ),
        "publication": "The validated UI-14f110 review and closeout are published together on upstream main.",
    },
    "remaining": [NEXT_FEATURE],
    "qualification": (
        "This verifies the Clean Boost browser keyboard/focus path as a separate legacy numeric family. It does not "
        "close the broader UI-14 parent, establish vendor hardware parity, repeat a DSP profile, or establish OS "
        "screen-reader speech, physical output/listening, quiet-host profiling, or target-device timing."
    ),
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser chain-first numeric keyboard and responsive review",
    "status": STATUS,
}


def completion_line() -> str:
    now = datetime.now(TIMEZONE)
    minutes = max(0, int((now - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {now:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14f110: "
        "`make -s web-test-ui14f110-clean-boost-keyboard-review` passes at 320x700, 390x844, and 1280x900. "
        "With Drive / `clean boost` filters retained, Chromium Tabs from Gain to its named 0..24 step-0.5 "
        "exact-value field, types 5.5, commits on Tab, then confirms the display and comparison selector show "
        "5.5 dB / Custom; Shift+Tab returns and Enter on Back to rig restores focus to the same chain item. "
        "The same local Guitar-TECHS source/Worklet continues with finite, non-silent 128-frame stereo blocks. "
        "Fresh phone and desktop captures show the focused field, selector and reset action without horizontal "
        "overflow; all were visually inspected, marked `-revied`, and removed by exact size/SHA plan/apply. "
        "The first run found a missing Shift modifier in the driver; the corrected and strengthened final run passes. "
        "`web-test-rig-boost`, web-js-check, docs/research, JSON, artifact 3/3, reviewed-scratch 10/10, checkpoint, "
        "and diff checks pass. Prior Pick Burst and Bass Attack Softener Wine evidence was reused; no new Wine or "
        "gated performance test ran. No DSP, memory, callback work, or playback latency changed. UI-14 remains open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    f109 = [i for i, line in enumerate(lines)
            if line.startswith("- [x] 2027-01-01 13:03 (0:16) UI-14f109:")]
    if len(f109) != 1 or any(line.startswith("- [x] 2027-01-01 ") and "UI-14f110:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected pre-UI-14f110 state")
    lines.insert(f109[0] + 1, completion_line() + "\n")

    parent = [i for i, line in enumerate(lines) if line.startswith("| [ ] | `UI-14` | P0 |")]
    if len(parent) != 1 or "UI-14f110" in lines[parent[0]]:
        raise ValueError("expected one open UI-14 parent without UI-14f110")
    lines[parent[0]] = lines[parent[0]].replace(
        "UI-14f109 verifies Auto Swell Attack exact-value keyboard entry across phone and desktop widths.",
        "UI-14f109 verifies Auto Swell Attack exact-value keyboard entry; UI-14f110 verifies Clean Boost gain "
        "keyboard entry across phone and desktop widths.",
        1,
    )
    if "UI-14f110" not in lines[parent[0]]:
        raise ValueError("UI-14 parent row does not contain the UI-14f110 evidence")

    chain = [i for i, line in enumerate(lines) if line.startswith("- [ ] Continue the chain-first editor.")]
    if len(chain) != 1 or CHAIN_OLD not in lines[chain[0]]:
        raise ValueError("chain-first editor cursor differs from the expected UI-14f109 state")
    lines[chain[0]] = lines[chain[0]].replace(CHAIN_OLD, CHAIN_NEW, 1)

    ui14c = [i for i, line in enumerate(lines) if line.startswith("- [ ] Continue UI-14c chain-first editing:")]
    if len(ui14c) != 1 or UI14C_OLD not in lines[ui14c[0]]:
        raise ValueError("UI-14c summary differs from the expected pre-UI-14f110 state")
    lines[ui14c[0]] = lines[ui14c[0]].replace(UI14C_OLD, UI14C_NEW, 1)

    responsive = [i for i, line in enumerate(lines)
                  if line.startswith("- [ ] UI-14f still needs broader keyboard and screen-reader review.")]
    if len(responsive) != 1 or F109_CURSOR_TEXT not in lines[responsive[0]]:
        raise ValueError("responsive/accessibility cursor does not point to UI-14f109")
    lines[responsive[0]] = lines[responsive[0]].replace(F109_CURSOR_TEXT, F110_CURSOR_TEXT, 1)
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines)
            if line.startswith("| Keyboard editing and discrete parameter selection |")]
    if len(rows) != 1 or "UI-14f110" in lines[rows[0]]:
        raise ValueError("keyboard-editing crosswalk row is missing or already includes UI-14f110")
    evidence = (
        " UI-14f110 verifies Clean Boost exact-gain keyboard editing at 320x700, 390x844, and 1280x900: Tab from "
        "the gain slider reaches its named 0..24 step-0.5 number field, 5.5 dB commits on Tab, the displayed gain "
        "and comparison selector update to 5.5 dB / Custom, Shift+Tab returns, and Enter on Back to rig restores "
        "focus to the same chain item. Drive/clean-boost filters and local Guitar-TECHS playback remain active with "
        "finite, non-silent stereo blocks. Fresh captures show visible focus and the complete control group; every "
        "capture was inspected, marked `-revied`, and removed through exact plan/apply."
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
        raise ValueError("freshly fetched upstream main must match the published UI-14f110 test implementation")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (574, 342, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    if state.get("previous_checkpoint_commit") != PREVIOUS_STATE_COMMIT:
        raise ValueError("published UI-14f109 state has an unexpected implementation commit")
    if "UI-14f109:" not in implementation_text or "UI-14f110" in implementation_text:
        raise ValueError("implementation checklist is not at the expected pre-UI-14f110 state")
    validate_crosswalk(crosswalk_text)
    if "UI-14f110" in crosswalk_text:
        raise ValueError("crosswalk already includes UI-14f110")
    return state, state_text, implementation_text, crosswalk_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f110")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f110 verifies Clean Boost exact-gain keyboard editing, Custom comparison synchronization, focus return, "
        "and local playback at 320x700, 390x844, and 1280x900. Other legacy numeric families and broader browser "
        "UI-14 acceptance remain open; UI-15 stays deferred."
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
        raise ValueError("serialized UI-14f110 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f110")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match the UI-14f110 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor advanced beyond the open browser UI-14 parent")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    if len(state.get("completed_checkpoints", [])) != 575 or len(state.get("active_goal_checkpoints", [])) != 343:
        raise ValueError("research checkpoint counts differ from expected UI-14f110 closeout")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        previous = next((item for item in rows if item.get("name") == PREVIOUS_NAME), None)
        if not isinstance(rows, list) or rows[:2] != [RECORD, previous] or previous is None:
            raise ValueError(f"{key} does not contain the expected UI-14f110 insertion")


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
    if "UI-14f110:" not in implementation or "UI-14f110 verifies Clean Boost gain keyboard entry" not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f110 or its open parent summary")
    if CHAIN_NEW not in next(line for line in implementation.splitlines() if line.startswith("- [ ] Continue the chain-first editor.")):
        raise ValueError("published chain-first editor cursor is stale")
    if UI14C_NEW not in next(line for line in implementation.splitlines() if line.startswith("- [ ] Continue UI-14c chain-first editing:")):
        raise ValueError("published UI-14c summary is stale")
    if F110_CURSOR_TEXT not in implementation:
        raise ValueError("published responsive/accessibility checklist has a stale UI-14 cursor")
    if "UI-14f110 verifies Clean Boost exact-gain keyboard editing" not in crosswalk:
        raise ValueError("published flagship crosswalk is missing Clean Boost keyboard evidence")
    validate_crosswalk(crosswalk)
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f110")
    print("Published UI-14f110 Clean Boost keyboard review verified on synchronized main; UI-14 remains open.")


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
        print("UI-14f110 Clean Boost keyboard checkpoint plan:")
        print("  Record exact-gain keyboard, comparison-selector, focus and local-playback evidence")
        print("  Reuse existing Clean Boost processing and Wine evidence; keep the P0 UI-14 parent open")
        print("  research-state.json: completed 574 -> 575, active 342 -> 343, queued remains 19")
        print("  Continue other chain-first, preset, workspace, and responsive UI-14 browser flows")
        return
    if mode == "test":
        if (next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text or
                json.loads(next_state_text) != expected):
            raise ValueError("UI-14f110 did not produce the expected docs/research changes")
        if "UI-14f110:" not in next_implementation_text or "UI-14f110" not in next_crosswalk_text:
            raise ValueError("UI-14f110 evidence is missing from the implementation checklist or crosswalk")
        print("UI-14f110 checklist, crosswalk evidence, research counts, and JSON round-trip pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f110 Clean Boost keyboard evidence; UI-14 remains open.")
        return
    raise SystemExit("Usage: record_ui14f110_clean_boost_keyboard_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
