#!/usr/bin/env python3
"""Record the wide desktop categorized Add/Keep browser review."""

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
TASK_STARTED = datetime(2027, 1, 1, 14, 12, tzinfo=TIMEZONE)
BASE_HEAD = "1c33c9daab15eeac81aac954c01f8f76daf51ff3"
PREVIOUS_STATE_COMMIT = "7fc8481855c95ef7d01e1a681fefa0b5a413c316"
PREVIOUS_NAME = "Flagship browser Treble Booster five-control keyboard review — UI-14f111"
NAME = "Flagship browser categorized Add/Keep desktop review — UI-14f112"
NEXT_FEATURE = (
    "UI-14c: continue chain-first editing and integrated-workspace acceptance with the next unresolved browser flow. "
    "Remaining legacy numeric controls, broader effect selection, full preset/workspace acceptance, and responsive/"
    "accessibility coverage stay open; do not begin UI-15 until the P0 browser phase is accepted. Keep physical-device, "
    "screen-reader speech, quiet-host, and human-listening gates separate."
)

F111_CURSOR_TEXT = (
    "UI-14f105 confirms all ten named crosswalk rows have browser evidence but does not close the parent P0. "
    "UI-14f106 verifies Noise Gate exact-value keyboard editing; UI-14f107 verifies Pedal Compressor Attack; "
    "UI-14f108 verifies Optical Compressor fractional Threshold; UI-14f109 verifies Auto Swell Attack; UI-14f110 "
    "verifies Clean Boost gain; UI-14f111 verifies all five Treble Booster exact-value controls, keyboard focus, "
    "retained filters, responsive visibility, and local playback. Other legacy numeric families, responsive/accessibility "
    "flows, and full preset/workspace acceptance remain open."
)
F112_CURSOR_TEXT = (
    "UI-14f105 confirms all ten named crosswalk rows have browser evidence but does not close the parent P0. "
    "UI-14f106 verifies Noise Gate exact-value keyboard editing; UI-14f107 verifies Pedal Compressor Attack; "
    "UI-14f108 verifies Optical Compressor fractional Threshold; UI-14f109 verifies Auto Swell Attack; UI-14f110 "
    "verifies Clean Boost gain; UI-14f111 verifies all five Treble Booster controls; UI-14f112 verifies the wide "
    "desktop categorized Add/Keep flow without replacing the existing block, with focus return and local playback. "
    "Other legacy numeric families, responsive/accessibility flows, and full preset/workspace acceptance remain open."
)

CHAIN_OLD = (
    "UI-14f106 verifies Noise Gate exact-value keyboard entry; UI-14f107 verifies Pedal Compressor Attack keyboard "
    "entry and removes the phone-width sticky-context overlap; UI-14f108 verifies Optical Compressor fractional "
    "Threshold entry across phone and desktop widths; UI-14f109 verifies Auto Swell Attack exact-value keyboard "
    "editing; UI-14f110 verifies Clean Boost gain exact-value keyboard editing; UI-14f111 verifies all five "
    "project-authored Treble Booster controls with exact-value keyboard entry across phone and desktop widths. "
    "Other legacy/non-descriptor numeric families, unified live editing and broader selection remain open."
)
CHAIN_NEW = (
    "UI-14f106 verifies Noise Gate exact-value keyboard entry; UI-14f107 verifies Pedal Compressor Attack keyboard "
    "entry and removes the phone-width sticky-context overlap; UI-14f108 verifies Optical Compressor fractional "
    "Threshold entry across phone and desktop widths; UI-14f109 verifies Auto Swell Attack exact-value keyboard "
    "editing; UI-14f110 verifies Clean Boost gain exact-value keyboard editing; UI-14f111 verifies all five "
    "project-authored Treble Booster controls with exact-value keyboard entry across phone and desktop widths; "
    "UI-14f112 verifies desktop categorized Add/Keep at 1280x900. Other legacy/non-descriptor numeric families, "
    "unified live editing and broader selection remain open."
)
UI14C_OLD = (
    "UI-14f31/32 now makes the sticky current-rig summary selectable by pointer and keyboard while filters stay visible "
    "and focus returns. UI-14f33–f35 reviewed the unified editor and two legacy numeric families; UI-14f106–f111 add "
    "keyboard exact-value evidence for Noise Gate, Pedal Compressor, Optical Compressor, Auto Swell, Clean Boost, "
    "and all five project-authored Treble Booster controls. Additional legacy/non-descriptor controls, unified live "
    "editing and broader selection remain open."
)
UI14C_NEW = (
    "UI-14f31/32 now makes the sticky current-rig summary selectable by pointer and keyboard while filters stay visible "
    "and focus returns. UI-14f33–f35 reviewed the unified editor and two legacy numeric families; UI-14f106–f111 add "
    "keyboard exact-value evidence for Noise Gate, Pedal Compressor, Optical Compressor, Auto Swell, Clean Boost, "
    "and all five project-authored Treble Booster controls. UI-14f112 adds the wide desktop categorized Add/Keep "
    "flow. Additional legacy/non-descriptor controls, unified live editing and broader selection remain open."
)

STATUS = (
    "At 1280x900, the real Chromium categorized Add/Keep flow adds Vibrato · Modulation without replacing the "
    "existing Studio Compressor block. Search finds two Vibrato candidates; Preview and Keep commit the new block, "
    "return focus to it, and Edit next opens its Rate editor. The local Guitar-TECHS source and Worklet stay active "
    "through the 256-frame transition; 65 captured 128-frame blocks are finite and non-silent."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser categorized effect selection and responsive review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md Build a rig and discover effects row: categorized chain/grid selection, "
            "preview, Keep, focus return, and unchanged local playback."
        ),
        "runtime": (
            "HeadlessChrome 151, local prerecorded stereo Guitar-TECHS DI, browser audio muted; categorized Add/Keep "
            "and Edit next review at 1280x900."
        ),
    },
    "feature": (
        "Review wide desktop Add without replacing a block, Modulation search and two Vibrato candidates, Preview/Keep, "
        "visible focus return, the Edit next handoff, and local source/Worklet continuity."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f112-desktop-add-keep-review` passes. At 1280x900, the flow adds Vibrato · "
            "Modulation without replacing Studio Compressor, searches two matching candidates, previews and keeps "
            "Vibrato, returns focus to the new block, then opens its Rate editor through Edit next. The source and "
            "Worklet remain the same; the 256-frame transition is followed by 65 captured 128-frame blocks with "
            "zero silent or invalid blocks. Add/source/search/target/Preview and Keep/Cancel controls meet 44px "
            "height and remain within their panel; no horizontal page overflow. The existing 320x700 and 800x900 "
            "Add/Keep reviews remain separate and were not rerun."
        ),
        "visual_review": (
            "The fresh 1280x900 capture shows the existing chain context, Vibrato editor, Add without replacing a "
            "block, search query, preview action, kept status, and session scene slots. Focused Rate is visible; "
            "controls are not clipped and the wide layout remains readable. Capture (100,101 B / SHA256 "
            "`6f35cd488bbf6d172977bddfa833c4a3ca6006d69815d54b7bdeccb196185763`) was inspected, marked `-revied`, "
            "and removed through exact reviewed-scratch size/SHA plan/apply. The empty output directory was separately "
            "planned, removed, and verified absent."
        ),
        "repository_checks": (
            "`web-test-ui14f112-desktop-add-keep-review` and its `web-js-check` prerequisite pass; docs, research "
            "verification, reviewed-scratch tests, UI artifact tests, checkpoint tests, JSON, and `git diff --check` "
            "pass at closeout."
        ),
        "resources": (
            "This is browser-flow coverage for an existing Vibrato effect and adds no DSP or memory. The live preview "
            "reports 1.6 KiB effect state; block DSP is below this browser timer's resolution. A coarse whole-callback "
            "reading was 8.203% average / 37.500% peak in this browser run, not a Vibrato-only CPU figure or target-"
            "device guarantee. No processor implementation, defaults, callback work, or latency changed."
        ),
        "publication": "The validated UI-14f112 desktop Add/Keep review and closeout are published on upstream main.",
    },
    "remaining": [NEXT_FEATURE],
    "qualification": (
        "This extends the categorized Add/Keep browser review to a wide desktop viewport. It does not close the broader "
        "UI-14 parent, establish physical touch behavior, establish a per-effect DSP percentage or target-device timing, "
        "or close quiet-host, OS screen-reader, physical output/listening, and manual processor-comparison gates."
    ),
}
CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser categorized effect selection and responsive review",
    "status": STATUS,
}


def completion_line() -> str:
    now = datetime.now(TIMEZONE)
    minutes = max(0, int((now - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {now:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14f112: "
        "`make -s web-test-ui14f112-desktop-add-keep-review` passes at 1280x900. The categorized Add/Keep flow "
        "adds Vibrato · Modulation without replacing Studio Compressor; search returns two candidates, Preview/Keep "
        "commit the block, focus returns, and Edit next opens Vibrato's Rate editor. Same Guitar-TECHS source and "
        "Worklet continue over the 256-frame transition with 65 finite, non-silent 128-frame blocks. The fresh "
        "100,101 B capture was visually inspected, marked `-revied`, and removed by exact plan/apply; no screenshot "
        "is tracked. The browser reported 1.6 KiB state and block DSP below timer resolution; coarse whole-callback "
        "8.203% average / 37.500% peak is not a per-effect or target-device claim. Documentation/research, artifact, "
        "scratch, checkpoint, JSON, and diff checks pass. UI-14 remains open."
    )


def replace_line(lines: list[str], prefix: str, old: str, new: str, label: str) -> None:
    matches = [i for i, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1 or old not in lines[matches[0]]:
        raise ValueError(f"{label} is not at the expected pre-UI-14f112 state")
    lines[matches[0]] = lines[matches[0]].replace(old, new, 1)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    f111 = [i for i, line in enumerate(lines)
            if line.startswith("- [x] 2027-01-01 14:00 (0:28) UI-14f111:")]
    if len(f111) != 1 or any("UI-14f112:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected pre-UI-14f112 state")
    lines.insert(f111[0] + 1, completion_line() + "\n")
    replace_line(
        lines, "| [ ] | `UI-14` | P0 |",
        "UI-14f111 verifies all five project-authored Treble Booster controls across phone and desktop widths.",
        "UI-14f111 verifies all five project-authored Treble Booster controls across phone and desktop widths; "
        "UI-14f112 verifies the wide categorized Add/Keep flow.",
        "open UI-14 parent",
    )
    replace_line(lines, "- [ ] Continue the chain-first editor.", CHAIN_OLD, CHAIN_NEW, "chain-first editor cursor")
    replace_line(lines, "- [ ] Continue UI-14c chain-first editing:", UI14C_OLD, UI14C_NEW, "UI-14c cursor")
    replace_line(
        lines, "- [ ] UI-14f still needs broader keyboard and screen-reader review.",
        F111_CURSOR_TEXT, F112_CURSOR_TEXT, "responsive/accessibility cursor",
    )
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines) if line.startswith("| Build a rig and discover effects |")]
    if len(rows) != 1 or "UI-14f112" in lines[rows[0]]:
        raise ValueError("effect-discovery crosswalk row is missing or already includes UI-14f112")
    evidence = (
        " UI-14f112 adds the wide 1280x900 categorized Add/Keep view: Add without replacing Studio Compressor, "
        "search Vibrato in Modulation (two candidates), Preview/Keep, focus return to the added block, and the "
        "Edit next → Vibrato handoff all pass. Existing source/Worklet remain active across the 256-frame transition; "
        "65 finite, non-silent 128-frame blocks follow. The inspected capture shows the chain context, editor, add "
        "mode, query and kept status without horizontal clipping; it was marked `-revied` and removed by exact plan/apply."
    )
    line = lines[rows[0]]
    newline = "\n" if line.endswith("\n") else ""
    content = line[:-1] if newline else line
    if not content.endswith(" |"):
        raise ValueError("effect-discovery crosswalk row has an unexpected terminator")
    lines[rows[0]] = content[:-2] + evidence + " |" + newline
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main must match the published UI-14f112 implementation")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (576, 344, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    if state.get("previous_checkpoint_commit") != PREVIOUS_STATE_COMMIT:
        raise ValueError("published UI-14f111 state has an unexpected implementation commit")
    if "UI-14f111:" not in implementation_text or "UI-14f112" in implementation_text:
        raise ValueError("implementation checklist is not at the expected pre-UI-14f112 state")
    validate_crosswalk(crosswalk_text)
    if "UI-14f112" in crosswalk_text:
        raise ValueError("crosswalk already includes UI-14f112")
    return state, state_text, implementation_text, crosswalk_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f112")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f112 verifies wide desktop categorized Add/Keep, the unchanged prior chain block, two search candidates, "
        "Preview/Keep, focus return, and same-source playback over the 256-frame transition. Browser resource reads "
        "remain coarse and are not per-effect or target-device guarantees. Other UI-14 browser acceptance remains open; "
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
        raise ValueError("serialized UI-14f112 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f112")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match the UI-14f112 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor advanced beyond the open browser UI-14 parent")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    if len(state.get("completed_checkpoints", [])) != 577 or len(state.get("active_goal_checkpoints", [])) != 345:
        raise ValueError("research checkpoint counts differ from expected UI-14f112 closeout")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        previous = next((item for item in rows if item.get("name") == PREVIOUS_NAME), None)
        if not isinstance(rows, list) or rows[:2] != [RECORD, previous] or previous is None:
            raise ValueError(f"{key} does not contain the expected UI-14f112 insertion")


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
    if "UI-14f112:" not in implementation or "UI-14f112 verifies the wide categorized Add/Keep flow" not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f112 or its open parent summary")
    if CHAIN_NEW not in next(line for line in implementation.splitlines() if line.startswith("- [ ] Continue the chain-first editor.")):
        raise ValueError("published chain-first editor cursor is stale")
    if UI14C_NEW not in next(line for line in implementation.splitlines() if line.startswith("- [ ] Continue UI-14c chain-first editing:")):
        raise ValueError("published UI-14c summary is stale")
    if F112_CURSOR_TEXT not in implementation:
        raise ValueError("published responsive/accessibility checklist has a stale UI-14 cursor")
    if "UI-14f112 adds the wide 1280x900 categorized Add/Keep view" not in crosswalk:
        raise ValueError("published flagship crosswalk is missing desktop Add/Keep evidence")
    validate_crosswalk(crosswalk)
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f112")
    print("Published UI-14f112 desktop Add/Keep review verified on synchronized main; UI-14 remains open.")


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
        print("UI-14f112 desktop Add/Keep checkpoint plan:")
        print("  Record the 1280x900 categorized Add/Keep flow and preserve the existing block")
        print("  Keep browser timer readings separate from per-effect and target-device DSP claims")
        print("  research-state.json: completed 576 -> 577, active 344 -> 345, queued remains 19")
        print("  Keep the P0 UI-14 browser parent open; device and quiet-host gates remain separate")
        return
    if mode == "test":
        if (next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text or
                json.loads(next_state_text) != expected):
            raise ValueError("UI-14f112 did not produce the expected docs/research changes")
        if "UI-14f112:" not in next_implementation_text or "UI-14f112" not in next_crosswalk_text:
            raise ValueError("UI-14f112 evidence is missing from the implementation checklist or crosswalk")
        print("UI-14f112 checklist, crosswalk evidence, research counts, and JSON round-trip pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f112 desktop Add/Keep evidence; UI-14 remains open.")
        return
    raise SystemExit("Usage: record_ui14f112_desktop_add_keep_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
