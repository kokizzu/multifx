#!/usr/bin/env python3
"""Record the Notch Filter chain-first keyboard review."""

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
TASK_STARTED = datetime(2027, 1, 1, 18, 29, tzinfo=TIMEZONE)
BASE_HEAD = "9b01eb48d794ba770cf0b98444afaa12c680f4dc"
PREVIOUS_NAME = "Flagship browser Envelope Wah page navigation and Play review — UI-14f115"
NAME = "Flagship browser Notch Filter exact-value keyboard review — UI-14f116"
NEXT_FEATURE = (
    "Continue UI-14c chain-first and integrated-workspace browser acceptance with the next unresolved flow. "
    "Keep quiet-host, screen-reader, physical-device, and human-listening gates separate; do not begin UI-15 "
    "until browser acceptance is complete."
)

F115_CHAIN_TEXT = (
    "UI-14f115 verifies Envelope Wah Sweep→Range→Feel keyboard navigation and fresh post-Play block telemetry "
    "at phone and desktop widths."
)
F116_CHAIN_TEXT = F115_CHAIN_TEXT + " UI-14f116 verifies the Notch Filter frequency, Q, and wet-mix exact-value keyboard path."
F115_UI14C_TEXT = "UI-14f115 verifies Envelope Wah three-page keyboard navigation during local Play and a fresh post-Play block DSP row."
F116_UI14C_TEXT = F115_UI14C_TEXT + " UI-14f116 verifies Notch Filter exact-value editing and compact action visibility."
F115_RESPONSE_TEXT = (
    "UI-14f115 verifies Envelope Wah page navigation during local Play at three sizes; the block DSP label still "
    "says Waiting for audio measurements after two seconds and remains an open browser issue."
)
F116_RESPONSE_TEXT = (
    "UI-14f115 follow-up captures after Stop/Play show fresh block DSP rows at all three sizes; the initial wait "
    "was review-harness sequencing, not a reproduced product meter defect. UI-14f116 verifies Notch Filter "
    "frequency, Q, and wet-mix keyboard editing at phone and desktop sizes."
)
F115_PARENT_TEXT = (
    "UI-14f115 verifies Envelope Wah page navigation during local Play at three sizes and follow-up confirms "
    "fresh post-Play Block DSP telemetry after correcting review-harness sequencing."
)
F116_PARENT_TEXT = (
    "UI-14f115 follow-up confirms fresh post-Play Block DSP telemetry after correcting review-harness sequencing; "
    "UI-14f116 verifies Notch Filter frequency, Q, and wet-mix keyboard editing at three sizes plus compact "
    "action-row visibility."
)

STATUS = (
    "Real Chromium verifies exact-value keyboard editing for the project-authored Notch Filter in the chain-first "
    "workspace at 320x700, 390x844, and 1280x900. The retained Filter / `notch filter` query opens the active "
    "block editor; frequency 1000→713 Hz, Q 4→6.25, and wet mix 100→72% each update the control and readout, "
    "commit with Tab, and return with Shift+Tab. Focus remains visible, the focused field stays below sticky "
    "navigation and in bounds, every exact-value target is at least 44px, and there is no horizontal page overflow. "
    "A separate 320x700 capture verifies the Back to rig / Replace / Bypass and previous/next action row is visible. "
    "The same local Guitar-TECHS source and Worklet continue with finite, non-silent 128-frame stereo output after "
    "edits and editor close."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser chain-first exact-value keyboard and responsive review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md chain-editing and keyboard-editing rows, plus UI-14c's open "
            "chain-first editor, visible-focus, and phone-width acceptance requirements."
        ),
        "runtime": (
            "Headless Chromium using the existing local Guitar-TECHS-backed Notch Filter browser/WASM review at "
            "320x700, 390x844, and 1280x900, plus a separate compact action-row capture."
        ),
    },
    "feature": (
        "Verify retained effect filters, exact-value keyboard entry/commit/focus return for Notch Filter frequency, "
        "Q, and wet mix, compact action-row visibility, and continuous local-source playback."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f116-notch-keyboard-review` passes at 320x700, 390x844, and 1280x900, with an "
            "additional 320x700 action-row capture; its `web-js-check` prerequisite passes. Trusted Chromium "
            "keyboard input changes frequency to 713 Hz, Q to 6.25, and wet mix to 72%; the exact-value fields and "
            "slider/readout state agree, Tab commits, Shift+Tab returns, the Filter / `notch filter` search stays "
            "selected, focus remains visible, the focused target stays below sticky navigation and in bounds, all "
            "three 44px targets remain usable, and the document does not overflow horizontally. Same-source "
            "Guitar-TECHS output remains finite and non-silent after each edit and editor close. Standalone "
            "`make -s web-js-check` and the existing `make -s web-test-rig-notch` regression pass; the regression "
            "reports 80 B state, 320 callbacks, zero measured wet/bypass error, and finite browser output."
        ),
        "visual_review": (
            "Fresh 320x700, 390x844, and 1280x900 editor captures and a separate 320x700 action-row capture were "
            "visually inspected. Values, labels, visible keyboard focus, panel bounds, and actions are readable; "
            "the phone action row is shown in its own capture. Screenshots were marked `-revied` and removed "
            "through exact reviewed-scratch plan/apply: 52,000 B / SHA256 "
            "`3c14ea87821883d9309523b195814e399e13732f032996001c8ceca575e82170`; 69,873 B / "
            "`f3decabc596758dda06bc7a03e7a5166a47ff00110986822f92497ed28defdef`; 104,445 B / "
            "`e014f680875af3f69715d0a8e1450bb1042c1b23464c0852cd4443630268506d`; and 46,599 B / "
            "`32e7121fe8b62a3191bf8c0860b5d5905086343404bba42ff063da238afe6b23`. The exact empty output "
            "directory was separately planned and removed."
        ),
        "repository_checks": (
            "The focused browser review, standalone `web-js-check`, existing Notch Filter browser/DSP regression, "
            "checkpoint plan/test, docs/research verification, UI artifact and reviewed-scratch tests, research "
            "JSON validation, and `git diff --check` pass at closeout."
        ),
        "resources": (
            "Only browser test routing/capture coverage changed; no product UI, DSP, processor state, memory, "
            "callback work, or playback latency changed. This is project-authored Notch Filter keyboard and "
            "viewport coverage, not flagship UI/DSP/sound parity. Headless audio is muted and does not establish "
            "human-perceived output or physical-device behavior."
        ),
        "publication": (
            "Notch Filter browser review implementation `9b01eb48d794` and the research closeout are published "
            "on upstream main."
        ),
    },
    "remaining": [NEXT_FEATURE],
    "qualification": (
        "The reviewed controls are project-authored and do not establish flagship UI or sound parity. Browser "
        "playback continuity does not establish human listening, native output routing, OS screen-reader speech, "
        "physical controls, quiet-host timing, or target-device performance. The broader UI-14 parent remains open."
    ),
}
CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": RECORD["category"],
    "status": STATUS,
}


def replace_unique(lines: list[str], prefix: str, old: str, new: str, label: str) -> None:
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1 or old not in lines[matches[0]]:
        raise ValueError(f"{label} is not at the expected pre-UI-14f116 state")
    lines[matches[0]] = lines[matches[0]].replace(old, new, 1)


def completion_line() -> str:
    now = datetime.now(TIMEZONE)
    minutes = max(0, int((now - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {now:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14f116: "
        "`make -s web-test-ui14f116-notch-keyboard-review` passes at 320x700, 390x844, and 1280x900, plus a "
        "separate 320x700 action-row capture. Chromium keyboard entry changes Notch Filter frequency 1000→713 Hz, "
        "Q 4→6.25, and wet mix 100→72%; Tab commits, Shift+Tab returns, filters remain selected, focus stays "
        "visible, and no horizontal overflow occurs. The same local Guitar-TECHS source/Worklet yields finite, "
        "non-silent output after edits and close. Four captures were inspected, marked `-revied`, and removed by "
        "exact plan/apply; the empty output directory was removed too. `web-js-check`, `web-test-rig-notch`, "
        "docs/research, artifact, cleanup, checkpoint, JSON, and diff checks pass. No product UI/DSP/memory/latency "
        "changed; UI-14 remains open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    previous = [i for i, line in enumerate(lines) if " UI-14f115:" in line and line.startswith("- [x] ")]
    if len(previous) != 1 or any("UI-14f116:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected pre-UI-14f116 state")
    lines.insert(previous[0] + 1, completion_line() + "\n")
    replace_unique(lines, "- [ ] UI-14f still needs broader keyboard and screen-reader review.",
                   F115_RESPONSE_TEXT, F116_RESPONSE_TEXT, "responsive/accessibility cursor")
    replace_unique(lines, "- [ ] Continue the chain-first editor.", F115_CHAIN_TEXT, F116_CHAIN_TEXT,
                   "chain-first editor cursor")
    replace_unique(lines, "- [ ] Continue UI-14c chain-first editing:", F115_UI14C_TEXT, F116_UI14C_TEXT,
                   "UI-14c cursor")
    replace_unique(lines, "| [ ] | `UI-14` | P0 |", F115_PARENT_TEXT, F116_PARENT_TEXT,
                   "open UI-14 parent")
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [index for index, line in enumerate(lines) if line.startswith("| Edit the chain and parameters |")]
    if len(rows) != 1 or "UI-14f116" in lines[rows[0]]:
        raise ValueError("chain-editing crosswalk row is missing or already includes UI-14f116")
    evidence = (
        " UI-14f116 verifies the project-authored Notch Filter exact-value keyboard route at 320x700, 390x844, "
        "and 1280x900: Filter / `notch filter` stays selected while frequency changes 1000→713 Hz, Q 4→6.25, "
        "and wet mix 100→72%. Tab commits and Shift+Tab returns; visible focus, 44px targets, phone action-row "
        "visibility, and horizontal bounds pass while the same local Guitar-TECHS source/Worklet keeps producing "
        "finite, non-silent output. Captures were visually reviewed, marked `-revied`, and removed by exact "
        "plan/apply. This does not claim flagship parity."
    )
    line = lines[rows[0]]
    newline = "\n" if line.endswith("\n") else ""
    content = line[:-1] if newline else line
    if not content.endswith(" |"):
        raise ValueError("chain-editing crosswalk row has an unexpected terminator")
    lines[rows[0]] = content[:-2] + evidence + " |" + newline
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched Notch Filter implementation must match upstream main")
    status_lines = git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    status_paths = {line[2:].strip() for line in status_lines}
    expected_paths = {
        "make/research.mk",
        "scripts/record_ui14f116_notch_keyboard_checkpoint.py",
    }
    if status_paths != expected_paths or git("diff", "--cached", "--name-only"):
        raise ValueError(
            "worktree must contain only the reviewed UI-14f116 checkpoint target and script: "
            f"found={sorted(status_paths)} staged={git('diff', '--cached', '--name-only').splitlines()}"
        )
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (580, 348, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    if "UI-14f115:" not in implementation_text or "UI-14f116" in implementation_text:
        raise ValueError("implementation checklist does not match the expected pre-UI-14f116 state")
    if F115_CHAIN_TEXT not in implementation_text or F115_UI14C_TEXT not in implementation_text:
        raise ValueError("implementation continuation cursor does not match UI-14f115")
    validate_crosswalk(crosswalk_text)
    if "UI-14f115" not in crosswalk_text or "UI-14f116" in crosswalk_text:
        raise ValueError("flagship crosswalk does not match the expected pre-UI-14f116 state")
    return state, state_text, implementation_text, crosswalk_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f116")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f116 verifies the project-authored Notch Filter exact-value keyboard route at phone and desktop "
        "sizes with the local source and Worklet continuing. Four captures were inspected and removed. No product "
        "UI, DSP, memory, or playback latency changed; the P0 UI-14 parent remains open."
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
        raise ValueError("serialized UI-14f116 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f116")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match the published UI-14f116 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor does not preserve the open UI-14 browser goal")
    if (len(state.get("completed_checkpoints", [])), len(state.get("active_goal_checkpoints", [])),
            len(state.get("next_research", []))) != (581, 349, 19):
        raise ValueError("research checkpoint counts differ from the expected UI-14f116 closeout")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "HEAD^") != BASE_HEAD:
        raise ValueError("published UI-14f116 closeout is not based on its test implementation commit")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    if "UI-14f116:" not in implementation or F116_CHAIN_TEXT not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f116")
    if "UI-14f116 verifies the project-authored Notch Filter exact-value keyboard route" not in crosswalk:
        raise ValueError("published flagship crosswalk is missing UI-14f116 evidence")
    validate_crosswalk(crosswalk)
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f116")
    print("Published UI-14f116 Notch Filter browser review verified on synchronized main.")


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
        print("UI-14f116 Notch Filter keyboard review checkpoint plan:")
        print("  Record 713 Hz / Q 6.25 / 72% keyboard edits, compact action visibility, and local Play continuity")
        print("  Correct the superseded UI-14f115 waiting-meter note; retain no-parity and manual/device qualifications")
        print("  research-state.json: completed 580 -> 581, active 348 -> 349, next research remains 19")
        return
    if mode == "test":
        if next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text or \
                json.loads(next_state_text) != expected:
            raise ValueError("UI-14f116 did not produce the expected docs/research changes")
        if "UI-14f116:" not in next_implementation_text or "UI-14f116" not in next_crosswalk_text:
            raise ValueError("UI-14f116 evidence is missing from the implementation checklist or crosswalk")
        print("UI-14f116 checklist, crosswalk evidence, research counts, and JSON round-trip pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f116 Notch Filter browser evidence; UI-14 remains open.")
        return
    raise SystemExit("Usage: record_ui14f116_notch_keyboard_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
