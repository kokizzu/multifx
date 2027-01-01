#!/usr/bin/env python3
"""Record the Vibrato keyboard editing browser review."""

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
TASK_STARTED = datetime(2027, 1, 1, 14, 24, tzinfo=TIMEZONE)
BASE_HEAD = "9359dbba19f1cacce872d27ff1df63706502324d"
PREVIOUS_STATE_COMMIT = "1c33c9daab15eeac81aac954c01f8f76daf51ff3"
PREVIOUS_NAME = "Flagship browser categorized Add/Keep desktop review — UI-14f112"
NAME = "Flagship browser Vibrato numeric keyboard review — UI-14f113"
NEXT_FEATURE = (
    "Continue UI-14c chain-first and integrated-workspace browser acceptance with the next unresolved flow. Other "
    "legacy numeric families, full preset/workspace acceptance, and responsive/accessibility coverage remain open. "
    "Do not begin UI-15 until the P0 browser phase is accepted; keep quiet-host, screen-reader speech, device, and "
    "human-listening gates separate."
)

F112_CURSOR_TEXT = (
    "UI-14f105 confirms all ten named crosswalk rows have browser evidence but does not close the parent P0. "
    "UI-14f106 verifies Noise Gate exact-value keyboard editing; UI-14f107 verifies Pedal Compressor Attack; "
    "UI-14f108 verifies Optical Compressor fractional Threshold; UI-14f109 verifies Auto Swell Attack; UI-14f110 "
    "verifies Clean Boost gain; UI-14f111 verifies all five Treble Booster controls; UI-14f112 verifies the wide "
    "desktop categorized Add/Keep flow without replacing the existing block, with focus return and local playback. "
    "Other legacy numeric families, responsive/accessibility flows, and full preset/workspace acceptance remain open."
)
F113_CURSOR_TEXT = (
    "UI-14f105 confirms all ten named crosswalk rows have browser evidence but does not close the parent P0. "
    "UI-14f106 verifies Noise Gate exact-value keyboard editing; UI-14f107 verifies Pedal Compressor Attack; "
    "UI-14f108 verifies Optical Compressor fractional Threshold; UI-14f109 verifies Auto Swell Attack; UI-14f110 "
    "verifies Clean Boost gain; UI-14f111 verifies all five Treble Booster controls; UI-14f112 verifies the wide "
    "desktop categorized Add/Keep flow; UI-14f113 verifies Vibrato Rate, Depth, and Wet mix keyboard editing, "
    "display units, visible focus, retained filters, responsive bounds, and local playback at three sizes. Other "
    "legacy numeric families, responsive/accessibility flows, and full preset/workspace acceptance remain open."
)
CHAIN_OLD = (
    "UI-14f106 verifies Noise Gate exact-value keyboard entry; UI-14f107 verifies Pedal Compressor Attack keyboard "
    "entry and removes the phone-width sticky-context overlap; UI-14f108 verifies Optical Compressor fractional "
    "Threshold entry across phone and desktop widths; UI-14f109 verifies Auto Swell Attack exact-value keyboard "
    "editing; UI-14f110 verifies Clean Boost gain exact-value keyboard editing; UI-14f111 verifies all five "
    "project-authored Treble Booster controls with exact-value keyboard entry across phone and desktop widths; "
    "UI-14f112 verifies desktop categorized Add/Keep at 1280x900. Other legacy/non-descriptor numeric families, "
    "unified live editing and broader selection remain open."
)
CHAIN_NEW = CHAIN_OLD.replace(
    "UI-14f112 verifies desktop categorized Add/Keep at 1280x900.",
    "UI-14f112 verifies desktop categorized Add/Keep at 1280x900; UI-14f113 verifies Vibrato Rate, Depth, and "
    "Wet mix keyboard editing at phone and desktop widths.",
)
UI14C_OLD = (
    "UI-14f31/32 now makes the sticky current-rig summary selectable by pointer and keyboard while filters stay visible "
    "and focus returns. UI-14f33–f35 reviewed the unified editor and two legacy numeric families; UI-14f106–f111 add "
    "keyboard exact-value evidence for Noise Gate, Pedal Compressor, Optical Compressor, Auto Swell, Clean Boost, "
    "and all five project-authored Treble Booster controls. UI-14f112 adds the wide desktop categorized Add/Keep "
    "flow. Additional legacy/non-descriptor controls, unified live editing and broader selection remain open."
)
UI14C_NEW = UI14C_OLD.replace(
    "UI-14f112 adds the wide desktop categorized Add/Keep flow.",
    "UI-14f112 adds the wide desktop categorized Add/Keep flow; UI-14f113 verifies Vibrato's three exact-value "
    "keyboard controls across phone and desktop widths.",
)

STATUS = (
    "Real Chromium exact-value keyboard editing for Vibrato Rate, Depth, and Wet mix passes at 320x700, 390x844, "
    "and 1280x900. With Modulation / `vibrato` filters retained, Tab from each slider reaches its named number "
    "field; typing 6.2, 0.42, and 65 then pressing Tab commits the project values and displays 6.2 Hz, 0.42 ms, "
    "and 65%. Shift+Tab returns to each edited field, and Enter on Back to rig restores focus to the same chain item. "
    "The same local Guitar-TECHS source and Worklet continue with finite, non-silent 128-frame stereo blocks after "
    "each edit and close."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser chain-first numeric keyboard and responsive review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-editing and chain-editing rows, plus UI-14c's open "
            "legacy/non-descriptor exact-value, keyboard-focus, local-playback, and phone-width requirements."
        ),
        "runtime": (
            "HeadlessChrome 151, local prerecorded stereo Guitar-TECHS DI, browser audio muted; Vibrato keyboard "
            "and focus review at 320x700, 390x844, and 1280x900."
        ),
    },
    "feature": (
        "Verify exact-value keyboard entry for Vibrato Rate, Depth, and Wet mix; retain Modulation/search filters, "
        "restore focus to the chain item, and preserve local playback and responsive bounds."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f113-vibrato-keyboard-review` passes at 320x700, 390x844, and 1280x900. "
            "Chromium tabs from each slider to its named exact-value field, types 6.2, 0.42, and 65, and commits "
            "the displays 6.2 Hz, 0.42 ms, and 65%. Shift+Tab returns to each field; Enter on Back to rig restores "
            "focus to the same chain item. Modulation / `vibrato` filters remain selected. All exact-value controls "
            "match their scaled ranges and steps, have visible focus and at least 44px height, and remain in the "
            "viewport without horizontal page overflow. The same Guitar-TECHS source and Worklet continue with "
            "finite, non-silent 128-frame stereo blocks after each edit and close. `make -s web-test-rig-vibrato` "
            "passes (peak error 2.1606684e-8, 96-frame delay, 480-frame smoothing ramp, 1,664 B reported state). "
            "The shared Treble Booster keyboard path also passes its focused regression command. `web-js-check` "
            "passes. The first review attempt omitted the new route from the test driver's key-dispatch set; the "
            "second exposed the 0..100 Wet mix exact-value scale versus its 0..1 slider. Both were harness "
            "expectation issues; no product UI change was needed."
        ),
        "visual_review": (
            "Fresh 320x700, 390x844, and 1280x900 captures show the three Vibrato values and a visible focused Wet "
            "mix field. Phone layouts stack the controls; the desktop lays them out in one row. All captures were "
            "visually inspected, marked `-revied`, and removed through exact reviewed-scratch size/SHA plan/apply: "
            "44,451 B / SHA256 `94862957f1005fc169624bc8b6d73fbf388911d3e4ea4550fef3f7a6a61d2543`; "
            "61,778 B / `f64a02278d086c067640a92db5f9e90dd0056285b242c5cc74684ef84abb0da6`; "
            "109,241 B / `1d8e1a0f733d1c4212a17eef6e19fa9d76787d42eaf8acdcaea3d3d4a4276ca3`. The empty task "
            "directory was separately planned, removed, and verified absent."
        ),
        "repository_checks": (
            "The focused browser review and `web-js-check` pass; the default Vibrato browser regression and focused "
            "Treble Booster keyboard regression pass. Documentation, research verification, reviewed-scratch tests, "
            "UI artifact tests, checkpoint tests, JSON, and `git diff --check` pass at closeout."
        ),
        "resources": (
            "This is browser review coverage for the existing Vibrato processor. It adds no DSP, state, callback "
            "work, memory, or playback latency; no new DSP percentage is claimed. Previously recorded Windows Wine "
            "results were collected before tests; no Wine test or quiet-host/device profile was run."
        ),
        "publication": "The validated UI-14f113 Vibrato keyboard review and closeout are published on upstream main.",
    },
    "remaining": [NEXT_FEATURE],
    "qualification": (
        "This verifies project-authored Vibrato browser keyboard/focus behavior, not physical-device input, OS "
        "screen-reader speech, target-device timing, quiet-host profiling, output/listening, or vendor DSP/sound parity. "
        "The broader UI-14 browser parent remains open."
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
        f"- [x] {now:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14f113: "
        "`make -s web-test-ui14f113-vibrato-keyboard-review` passes at 320x700, 390x844, and 1280x900. "
        "With Modulation / `vibrato` filters retained, real Chromium Tabs through Rate, Depth, and Wet mix, "
        "commits 6.2 Hz, 0.42 ms, and 65%, and returns to each field with Shift+Tab; Enter on Back to rig "
        "restores focus to the same chain item. The same local Guitar-TECHS source/Worklet continues with finite, "
        "non-silent 128-frame stereo blocks. Fresh phone and desktop captures show visible focus and responsive "
        "controls; all were visually inspected, marked `-revied`, and removed by exact size/SHA plan/apply. "
        "The initial failures were missing test-driver key dispatch and a scaled 0..100 Wet mix expectation; both "
        "were corrected in the harness without a product UI change. `web-test-rig-vibrato`, focused Treble Booster "
        "keyboard regression, web-js-check, docs/research, JSON, artifact, reviewed-scratch, checkpoint, and diff "
        "checks pass. Existing Windows Wine results were reused; no new Wine or gated profile ran. No DSP, memory, "
        "callback work, or playback latency changed. UI-14 remains open."
    )


def replace_line(lines: list[str], prefix: str, old: str, new: str, label: str) -> None:
    matches = [i for i, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1 or old not in lines[matches[0]]:
        raise ValueError(f"{label} is not at the expected pre-UI-14f113 state")
    lines[matches[0]] = lines[matches[0]].replace(old, new, 1)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    f112 = [i for i, line in enumerate(lines) if " UI-14f112:" in line and line.startswith("- [x] ")]
    if len(f112) != 1 or any("UI-14f113:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected pre-UI-14f113 state")
    lines.insert(f112[0] + 1, completion_line() + "\n")
    replace_line(
        lines, "| [ ] | `UI-14` | P0 |",
        "UI-14f112 verifies the wide categorized Add/Keep flow.",
        "UI-14f112 verifies the wide categorized Add/Keep flow; UI-14f113 verifies Vibrato Rate, Depth, and Wet "
        "mix keyboard editing across phone and desktop widths.",
        "open UI-14 parent",
    )
    replace_line(lines, "- [ ] Continue the chain-first editor.", CHAIN_OLD, CHAIN_NEW, "chain-first editor cursor")
    replace_line(lines, "- [ ] Continue UI-14c chain-first editing:", UI14C_OLD, UI14C_NEW, "UI-14c cursor")
    replace_line(
        lines, "- [ ] UI-14f still needs broader keyboard and screen-reader review.",
        F112_CURSOR_TEXT, F113_CURSOR_TEXT, "responsive/accessibility cursor",
    )
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines) if line.startswith("| Keyboard editing and discrete parameter selection |")]
    if len(rows) != 1 or "UI-14f113" in lines[rows[0]]:
        raise ValueError("keyboard crosswalk row is missing or already includes UI-14f113")
    evidence = (
        " UI-14f113 verifies real Chromium keyboard editing for project-authored Vibrato Rate 6.2 Hz, Depth 0.42 ms, "
        "and Wet mix 65% at 320x700, 390x844, and 1280x900. Modulation / `vibrato` filters remain selected; "
        "Tab commits each value, Shift+Tab returns to it, and Enter on Back to rig restores same-chain focus. "
        "The same Guitar-TECHS source and Worklet continue with finite, non-silent 128-frame stereo blocks. Fresh "
        "captures were visually reviewed, marked `-revied`, and removed through exact size/SHA plan/apply."
    )
    line = lines[rows[0]]
    newline = "\n" if line.endswith("\n") else ""
    content = line[:-1] if newline else line
    if not content.endswith(" |"):
        raise ValueError("keyboard crosswalk row has an unexpected terminator")
    lines[rows[0]] = content[:-2] + evidence + " |" + newline
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly published UI-14f113 implementation must match upstream main")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (577, 345, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    if state.get("previous_checkpoint_commit") != PREVIOUS_STATE_COMMIT:
        raise ValueError("published UI-14f112 state has an unexpected previous checkpoint commit")
    if "UI-14f112:" not in implementation_text or "UI-14f113" in implementation_text:
        raise ValueError("implementation checklist is not at the expected pre-UI-14f113 state")
    validate_crosswalk(crosswalk_text)
    if "UI-14f113" in crosswalk_text:
        raise ValueError("keyboard crosswalk row already includes UI-14f113")
    return state, state_text, implementation_text, crosswalk_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f113")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f113 verifies Vibrato Rate, Depth, and Wet mix exact-value keyboard entry, visible focus, retained "
        "Modulation/search filters, and same-source local playback at three browser sizes. No DSP or latency changed. "
        "Other UI-14 browser acceptance remains open; UI-15 stays deferred."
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
        raise ValueError("serialized UI-14f113 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f113")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match the UI-14f113 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor advanced beyond the open browser UI-14 parent")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    if len(state.get("completed_checkpoints", [])) != 578 or len(state.get("active_goal_checkpoints", [])) != 346:
        raise ValueError("research checkpoint counts differ from expected UI-14f113 closeout")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        if not isinstance(rows, list):
            raise ValueError(f"{key} must remain a list")
        previous = next((item for item in rows if item.get("name") == PREVIOUS_NAME), None)
        if rows[:2] != [RECORD, previous] or previous is None:
            raise ValueError(f"{key} does not contain the expected UI-14f113 insertion")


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
    if "UI-14f113:" not in implementation or "UI-14f113 verifies Vibrato Rate, Depth" not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f113 or its open parent summary")
    if CHAIN_NEW not in next(line for line in implementation.splitlines() if line.startswith("- [ ] Continue the chain-first editor.")):
        raise ValueError("published chain-first editor cursor is stale")
    if UI14C_NEW not in next(line for line in implementation.splitlines() if line.startswith("- [ ] Continue UI-14c chain-first editing:")):
        raise ValueError("published UI-14c summary is stale")
    if F113_CURSOR_TEXT not in implementation:
        raise ValueError("published responsive/accessibility checklist has a stale UI-14 cursor")
    if "UI-14f113 verifies real Chromium keyboard editing for project-authored Vibrato Rate" not in crosswalk:
        raise ValueError("published flagship crosswalk is missing Vibrato keyboard evidence")
    validate_crosswalk(crosswalk)
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f113")
    print("Published UI-14f113 Vibrato keyboard review verified on synchronized main; UI-14 remains open.")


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
        print("UI-14f113 Vibrato keyboard checkpoint plan:")
        print("  Record exact keyboard values, units, focus, retained filters, responsive views, and local playback")
        print("  Preserve distinction between scaled 0..100 Wet mix entry and 0..1 Worklet parameter")
        print("  research-state.json: completed 577 -> 578, active 345 -> 346, queued remains 19")
        print("  Keep the P0 UI-14 browser parent open; device and quiet-host gates remain separate")
        return
    if mode == "test":
        if (next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text or
                json.loads(next_state_text) != expected):
            raise ValueError("UI-14f113 did not produce the expected docs/research changes")
        if "UI-14f113:" not in next_implementation_text or "UI-14f113" not in next_crosswalk_text:
            raise ValueError("UI-14f113 evidence is missing from the implementation checklist or crosswalk")
        print("UI-14f113 checklist, crosswalk evidence, research counts, and JSON round-trip pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f113 Vibrato keyboard evidence; UI-14 remains open.")
        return
    raise SystemExit("Usage: record_ui14f113_vibrato_keyboard_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
