#!/usr/bin/env python3
"""Record the Treble Booster exact-value keyboard browser review."""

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
TASK_STARTED = datetime(2027, 1, 1, 13, 32, tzinfo=TIMEZONE)
BASE_HEAD = "7fc8481855c95ef7d01e1a681fefa0b5a413c316"
PREVIOUS_STATE_COMMIT = "52f78c97c12d8acd60f698367986c00fef36d203"
PREVIOUS_NAME = "Flagship browser Clean Boost exact-gain keyboard review — UI-14f110"
NAME = "Flagship browser Treble Booster five-control keyboard review — UI-14f111"
NEXT_FEATURE = (
    "UI-14c: continue chain-first editing and integrated-workspace acceptance with the next unresolved browser flow. "
    "Other legacy numeric families, full preset/workspace acceptance, and responsive/accessibility review stay open; "
    "do not begin UI-15 until the P0 browser phase is accepted. Keep physical-device, screen-reader speech, quiet-host, "
    "and human-listening gates separate."
)

F110_CURSOR_TEXT = (
    "UI-14f105 confirms all ten named crosswalk rows have browser evidence but does not close the parent P0. "
    "UI-14f106 verifies Noise Gate exact-value keyboard editing; UI-14f107 verifies Pedal Compressor Attack; "
    "UI-14f108 verifies Optical Compressor fractional Threshold; UI-14f109 verifies Auto Swell Attack; UI-14f110 "
    "verifies Clean Boost gain keyboard editing across phone and desktop widths. Other legacy numeric families, "
    "responsive/accessibility flows, and full preset/workspace acceptance remain open."
)
F111_CURSOR_TEXT = (
    "UI-14f105 confirms all ten named crosswalk rows have browser evidence but does not close the parent P0. "
    "UI-14f106 verifies Noise Gate exact-value keyboard editing; UI-14f107 verifies Pedal Compressor Attack; "
    "UI-14f108 verifies Optical Compressor fractional Threshold; UI-14f109 verifies Auto Swell Attack; UI-14f110 "
    "verifies Clean Boost gain; UI-14f111 verifies all five Treble Booster exact-value controls, keyboard focus, "
    "retained filters, responsive visibility, and local playback. Other legacy numeric families, responsive/accessibility "
    "flows, and full preset/workspace acceptance remain open."
)

CHAIN_OLD = (
    "UI-14f106 verifies Noise Gate exact-value keyboard entry; UI-14f107 verifies Pedal Compressor Attack keyboard "
    "entry and removes the phone-width sticky-context overlap; UI-14f108 verifies Optical Compressor fractional "
    "Threshold entry across phone and desktop widths; UI-14f109 verifies Auto Swell Attack exact-value keyboard "
    "editing; UI-14f110 verifies Clean Boost gain exact-value keyboard editing across phone and desktop widths. "
    "Other legacy/non-descriptor numeric families, unified live editing and broader selection remain open."
)
CHAIN_NEW = (
    "UI-14f106 verifies Noise Gate exact-value keyboard entry; UI-14f107 verifies Pedal Compressor Attack keyboard "
    "entry and removes the phone-width sticky-context overlap; UI-14f108 verifies Optical Compressor fractional "
    "Threshold entry across phone and desktop widths; UI-14f109 verifies Auto Swell Attack exact-value keyboard "
    "editing; UI-14f110 verifies Clean Boost gain exact-value keyboard editing; UI-14f111 verifies all five "
    "project-authored Treble Booster controls with exact-value keyboard entry across phone and desktop widths. "
    "Other legacy/non-descriptor numeric families, unified live editing and broader selection remain open."
)
UI14C_OLD = (
    "UI-14f31/32 now makes the sticky current-rig summary selectable by pointer and keyboard while filters stay visible "
    "and focus returns. UI-14f33–f35 reviewed the unified editor and two legacy numeric families; UI-14f106–f110 add "
    "keyboard exact-value evidence for Noise Gate, Pedal Compressor, Optical Compressor, Auto Swell and Clean Boost. "
    "Additional legacy/non-descriptor controls, unified live editing and broader selection remain open."
)
UI14C_NEW = (
    "UI-14f31/32 now makes the sticky current-rig summary selectable by pointer and keyboard while filters stay visible "
    "and focus returns. UI-14f33–f35 reviewed the unified editor and two legacy numeric families; UI-14f106–f111 add "
    "keyboard exact-value evidence for Noise Gate, Pedal Compressor, Optical Compressor, Auto Swell, Clean Boost, "
    "and all five project-authored Treble Booster controls. Additional legacy/non-descriptor controls, unified live "
    "editing and broader selection remain open."
)

STATUS = (
    "Real Chromium exact-value keyboard entry for all five project-authored Treble Booster controls passes at "
    "320x700, 390x844, and 1280x900. With Drive / treble-booster filters retained, Tab from each slider reaches its "
    "named number field; typing cutoff 550 Hz, boost +6.5 dB, level -3.5 dB, mix 75%, and smoothing 12 ms then "
    "pressing Tab commits the exact values and synchronized displays. Shift+Tab returns to each edited field; Enter "
    "on Back to rig restores focus to the same chain item. The local Guitar-TECHS source and Worklet continue with "
    "finite, non-silent 128-frame stereo blocks after each edit and close."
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
            "HeadlessChrome 151, local prerecorded stereo Guitar-TECHS DI, browser audio muted; Treble Booster "
            "keyboard/focus review at 320x700, 390x844, and 1280x900."
        ),
    },
    "feature": (
        "Verify exact-value keyboard entry for Treble Booster cutoff, boost, level, mix, and parameter smoothing; "
        "retain Drive/search filters, restore focus to the chain item, and preserve local playback and responsive bounds."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f111-treble-numeric-keyboard-review` and `make -s web-test-rig-treble` pass. "
            "At 320x700, 390x844, and 1280x900, Chromium Tabs from each slider to its named exact-value field, "
            "types 550, 6.5, -3.5, 75, and 12, and commits each with Tab. The display units settle to 550 Hz, "
            "+6.5 dB, -3.5 dB, 75%, and 12 ms. Shift+Tab returns to each edited field and Enter on Back to rig "
            "restores focus to the same chain item. Drive / `treble booster` filters remain selected. The same "
            "Guitar-TECHS source and Worklet continue with finite, non-silent 128-frame stereo blocks after each "
            "edit and close; all five exact-value controls are independently checked for visible focus, a 44px "
            "minimum target, matching range/step, and viewport bounds. `web-js-check` runs as a prerequisite. The "
            "first assertion expected `High-pass cutoff`, but the accessible name is the existing visible label "
            "`Cutoff`; the expectation was corrected without changing product UI, then the full three-size run passed."
        ),
        "visual_review": (
            "Fresh 320x700, 390x844, and 1280x900 captures were visually inspected. Desktop shows all five controls "
            "in a two-column layout; phone views show the focused exact-value control and adjacent values without "
            "horizontal clipping. The phone editor is vertically scrollable, and the automated review independently "
            "focuses and bounds-checks every field. Captures (47,035 B / SHA256 "
            "`c5c90789d1fd51da14b858ba5b18ac060c4c0164ecc9d4381d0973827abd1381`; 68,473 B / "
            "`7a066b1ad83f82a322ce35d86327b2c533a5b64b2efb12da0183cea45eeb2435`; 96,464 B / "
            "`585a2c3b34432750566f1f72a6fea0a4b8369fa5f074bbe1f379ffa06969e716`) were inspected, marked `-revied`, "
            "then removed with exact reviewed-scratch size/SHA plan/apply. The empty output directory was separately "
            "planned, removed, and verified absent."
        ),
        "repository_checks": (
            "`web-test-rig-treble`, `web-js-check`, reviewed-scratch tests, docs, research verification, "
            "research-state JSON, checkpoint tests, artifact checks, and `git diff --check` pass at closeout."
        ),
        "resources": (
            "This adds browser review coverage only. It does not change Treble Booster processing, defaults, "
            "processor state, callback work, memory, or latency; no new DSP percentage is claimed. It is a "
            "project-authored filter/boost/level/mix/smoothing control and does not claim an analog Rangemaster, "
            "XR1, or vendor DSP/sound-parity implementation. Previously documented Wine results were reused; no "
            "new Wine or gated performance test ran."
        ),
        "publication": "The validated UI-14f111 review and closeout are published on upstream main.",
    },
    "remaining": [NEXT_FEATURE],
    "qualification": (
        "This verifies the project-authored Treble Booster browser keyboard/focus path as a distinct legacy numeric "
        "family. It does not establish Rangemaster/XR1 hardware or DSP parity, close the broader UI-14 parent, "
        "repeat a DSP profile, or establish OS screen-reader speech, physical output/listening, quiet-host profiling, "
        "or target-device timing."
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
        f"- [x] {now:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14f111: "
        "`make -s web-test-ui14f111-treble-numeric-keyboard-review` passes at 320x700, 390x844, and 1280x900. "
        "With Drive / `treble booster` filters retained, Chromium Tabs through all five cutoff, boost, level, mix, "
        "and smoothing fields, commits 550 Hz, +6.5 dB, -3.5 dB, 75%, and 12 ms on Tab, and returns to each "
        "field with Shift+Tab; Enter on Back to rig restores focus to the same chain item. The same local "
        "Guitar-TECHS source/Worklet continues with finite, non-silent 128-frame stereo blocks. Fresh phone and "
        "desktop captures show visible focus and responsive controls without horizontal clipping; all were visually "
        "inspected, marked `-revied`, and removed by exact size/SHA plan/apply. The initial accessible-name assertion "
        "was corrected from `High-pass cutoff` to the visible `Cutoff` label; the strengthened final three-size run "
        "passes without product UI changes. `web-test-rig-treble`, web-js-check, docs/research, JSON, artifact, "
        "reviewed-scratch, checkpoint, and diff checks pass. No DSP, memory, callback work, or playback latency "
        "changed; no vendor Rangemaster/XR1 parity is claimed. UI-14 remains open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    f110 = [i for i, line in enumerate(lines)
            if line.startswith("- [x] 2027-01-01 13:27 (0:18) UI-14f110:")]
    if len(f110) != 1 or any("UI-14f111:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected pre-UI-14f111 state")
    lines.insert(f110[0] + 1, completion_line() + "\n")

    parent = [i for i, line in enumerate(lines) if line.startswith("| [ ] | `UI-14` | P0 |")]
    old_parent = "UI-14f110 verifies Clean Boost gain keyboard entry across phone and desktop widths."
    if len(parent) != 1 or "UI-14f111" in lines[parent[0]] or old_parent not in lines[parent[0]]:
        raise ValueError("expected one open UI-14 parent without UI-14f111")
    lines[parent[0]] = lines[parent[0]].replace(
        old_parent,
        "UI-14f110 verifies Clean Boost gain keyboard entry; UI-14f111 verifies all five project-authored "
        "Treble Booster controls across phone and desktop widths.",
        1,
    )

    chain = [i for i, line in enumerate(lines) if line.startswith("- [ ] Continue the chain-first editor.")]
    if len(chain) != 1 or CHAIN_OLD not in lines[chain[0]]:
        raise ValueError("chain-first editor cursor differs from the expected UI-14f110 state")
    lines[chain[0]] = lines[chain[0]].replace(CHAIN_OLD, CHAIN_NEW, 1)

    ui14c = [i for i, line in enumerate(lines) if line.startswith("- [ ] Continue UI-14c chain-first editing:")]
    if len(ui14c) != 1 or UI14C_OLD not in lines[ui14c[0]]:
        raise ValueError("UI-14c summary differs from the expected pre-UI-14f111 state")
    lines[ui14c[0]] = lines[ui14c[0]].replace(UI14C_OLD, UI14C_NEW, 1)

    responsive = [i for i, line in enumerate(lines)
                  if line.startswith("- [ ] UI-14f still needs broader keyboard and screen-reader review.")]
    if len(responsive) != 1 or F110_CURSOR_TEXT not in lines[responsive[0]]:
        raise ValueError("responsive/accessibility cursor does not point to UI-14f110")
    lines[responsive[0]] = lines[responsive[0]].replace(F110_CURSOR_TEXT, F111_CURSOR_TEXT, 1)
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines)
            if line.startswith("| Keyboard editing and discrete parameter selection |")]
    if len(rows) != 1 or "UI-14f111" in lines[rows[0]]:
        raise ValueError("keyboard-editing crosswalk row is missing or already includes UI-14f111")
    evidence = (
        " UI-14f111 verifies keyboard editing for all five project-authored Treble Booster controls at 320x700, "
        "390x844, and 1280x900: Tab reaches each exact-value number field; cutoff 550 Hz, boost +6.5 dB, level "
        "-3.5 dB, mix 75%, and smoothing 12 ms commit on Tab; Shift+Tab returns, and Enter on Back to rig restores "
        "focus to the same chain item. Drive/treble-booster filters and local Guitar-TECHS playback remain active "
        "with finite, non-silent stereo blocks. Each focused field is checked for visible focus and viewport bounds; "
        "captures were inspected, marked `-revied`, and removed by exact plan/apply. This project-authored effect "
        "does not claim Rangemaster/XR1 DSP or sound parity."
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
        raise ValueError("freshly fetched upstream main must match the published UI-14f111 implementation")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (575, 343, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    if state.get("previous_checkpoint_commit") != PREVIOUS_STATE_COMMIT:
        raise ValueError("published UI-14f110 state has an unexpected implementation commit")
    if "UI-14f110:" not in implementation_text or "UI-14f111" in implementation_text:
        raise ValueError("implementation checklist is not at the expected pre-UI-14f111 state")
    validate_crosswalk(crosswalk_text)
    if "UI-14f111" in crosswalk_text:
        raise ValueError("crosswalk already includes UI-14f111")
    return state, state_text, implementation_text, crosswalk_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f111")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f111 verifies project-authored Treble Booster keyboard editing for all five controls, filter retention, "
        "focus return, responsive visibility, and local playback at 320x700, 390x844, and 1280x900. It does not claim "
        "Rangemaster/XR1 parity. Other legacy numeric families and broader browser UI-14 acceptance remain open; "
        "UI-15 stays deferred."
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
        raise ValueError("serialized UI-14f111 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f111")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match the UI-14f111 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor advanced beyond the open browser UI-14 parent")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    if len(state.get("completed_checkpoints", [])) != 576 or len(state.get("active_goal_checkpoints", [])) != 344:
        raise ValueError("research checkpoint counts differ from expected UI-14f111 closeout")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        previous = next((item for item in rows if item.get("name") == PREVIOUS_NAME), None)
        if not isinstance(rows, list) or rows[:2] != [RECORD, previous] or previous is None:
            raise ValueError(f"{key} does not contain the expected UI-14f111 insertion")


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
    if "UI-14f111:" not in implementation or "UI-14f111 verifies all five project-authored" not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f111 or its open parent summary")
    if CHAIN_NEW not in next(line for line in implementation.splitlines() if line.startswith("- [ ] Continue the chain-first editor.")):
        raise ValueError("published chain-first editor cursor is stale")
    if UI14C_NEW not in next(line for line in implementation.splitlines() if line.startswith("- [ ] Continue UI-14c chain-first editing:")):
        raise ValueError("published UI-14c summary is stale")
    if F111_CURSOR_TEXT not in implementation:
        raise ValueError("published responsive/accessibility checklist has a stale UI-14 cursor")
    if "UI-14f111 verifies keyboard editing for all five project-authored Treble Booster controls" not in crosswalk:
        raise ValueError("published flagship crosswalk is missing Treble Booster keyboard evidence")
    validate_crosswalk(crosswalk)
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f111")
    print("Published UI-14f111 Treble Booster keyboard review verified on synchronized main; UI-14 remains open.")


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
        print("UI-14f111 Treble Booster keyboard checkpoint plan:")
        print("  Record exact-value editing, focus return, retained filters, local playback, and phone/desktop evidence")
        print("  Preserve the project-authored qualification; do not claim Rangemaster/XR1 parity")
        print("  research-state.json: completed 575 -> 576, active 343 -> 344, queued remains 19")
        print("  Keep the P0 UI-14 browser parent open; continue other chain-first and workspace flows")
        return
    if mode == "test":
        if (next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text or
                json.loads(next_state_text) != expected):
            raise ValueError("UI-14f111 did not produce the expected docs/research changes")
        if "UI-14f111:" not in next_implementation_text or "UI-14f111" not in next_crosswalk_text:
            raise ValueError("UI-14f111 evidence is missing from the implementation checklist or crosswalk")
        print("UI-14f111 checklist, crosswalk evidence, research counts, and JSON round-trip pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f111 Treble Booster keyboard evidence; UI-14 remains open.")
        return
    raise SystemExit("Usage: record_ui14f111_treble_keyboard_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
