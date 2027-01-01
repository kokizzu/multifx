#!/usr/bin/env python3
"""Record the Formant Filter Output-page keyboard review."""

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
TASK_STARTED = datetime(2027, 1, 1, 19, 3, tzinfo=TIMEZONE)
BASE_HEAD = "11bd4ff344b29a325c549f1d2fe584916b07cd58"
PREVIOUS_NAME = "Flagship browser Notch Filter exact-value keyboard review — UI-14f116"
NAME = "Flagship browser Formant Filter Output-page keyboard review — UI-14f117"
NEXT_FEATURE = (
    "Continue UI-14c chain-first and integrated-workspace browser acceptance with the next unresolved flow. "
    "Keep quiet-host, screen-reader, physical-device, and human-listening gates separate; do not begin UI-15 "
    "until browser acceptance is complete."
)

F116_CHAIN_TEXT = (
    "UI-14f115 verifies Envelope Wah Sweep→Range→Feel keyboard navigation and fresh post-Play block telemetry "
    "at phone and desktop widths. UI-14f116 verifies the Notch Filter frequency, Q, and wet-mix exact-value keyboard path."
)
F117_CHAIN_TEXT = F116_CHAIN_TEXT + " UI-14f117 verifies Formant Filter Output-page navigation and four exact-value edits."
F116_UI14C_TEXT = (
    "UI-14f115 verifies Envelope Wah three-page keyboard navigation during local Play and a fresh post-Play block DSP row. "
    "UI-14f116 verifies Notch Filter exact-value editing and compact action visibility."
)
F117_UI14C_TEXT = F116_UI14C_TEXT + " UI-14f117 verifies Formant Filter Output-page navigation and four exact-value edits."
F116_RESPONSE_TEXT = (
    "UI-14f115 follow-up captures after Stop/Play show fresh block DSP rows at all three sizes; the initial wait "
    "was review-harness sequencing, not a reproduced product meter defect. UI-14f116 verifies Notch Filter "
    "frequency, Q, and wet-mix keyboard editing at phone and desktop sizes."
)
F117_RESPONSE_TEXT = F116_RESPONSE_TEXT + " UI-14f117 verifies Formant Filter Output-page keyboard editing at three sizes."
F116_PARENT_TEXT = (
    "UI-14f115 follow-up confirms fresh post-Play Block DSP telemetry after correcting review-harness sequencing; "
    "UI-14f116 verifies Notch Filter frequency, Q, and wet-mix keyboard editing at three sizes plus compact "
    "action-row visibility."
)
F117_PARENT_TEXT = F116_PARENT_TEXT + " UI-14f117 verifies the Formant Filter Output page and its four exact-value controls."

STATUS = (
    "Real Chromium verifies the Formant Filter Output page in the chain-first browser workspace at 320x700, "
    "390x844, and 1280x900. The retained Filter / `formant filter` query opens the selected block; keyboard "
    "Enter opens Output, then exact-value fields set Resonance Q 4→5.5, wet mix 100→78%, output level 0→−2 dB, "
    "and balance 0→−25%. Tab commits and Shift+Tab returns. Readouts and sliders agree, focus stays visible and "
    "in bounds below sticky navigation, every exact-value field is at least 44px, and the page has no horizontal "
    "overflow. A separate 320x700 capture verifies compact editor actions. The same local Guitar-TECHS source and "
    "Worklet continue with finite, non-silent 128-frame stereo output through edits and editor close."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser chain-first editor keyboard and responsive review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md chain-editing row and the open UI-14c chain-first editor, keyboard "
            "navigation, visible-focus, local Play, and phone-width requirements."
        ),
        "runtime": (
            "Headless Chromium with the existing local Guitar-TECHS-backed Formant Filter browser/WASM review at "
            "320x700, 390x844, and 1280x900, plus a separate compact action-row capture."
        ),
    },
    "feature": (
        "Verify keyboard navigation to Formant Filter Output, exact-value editing of Q, wet mix, output level, "
        "and balance, retained effect filters, compact actions, and continuous local-source playback."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f117-formant-output-keyboard-review` passes at 320x700, 390x844, and "
            "1280x900, plus a separate 320x700 action-row capture; its `web-js-check` prerequisite passes. "
            "Chromium keyboard entry changes Q 4→5.5, wet mix 100→78%, output level 0→−2 dB, and balance "
            "0→−25%; controls and readouts agree, Tab commits, Shift+Tab returns, Output is selected, and the "
            "Filter / `formant filter` query remains selected. Visible focus, four 44px targets, sticky-nav and "
            "viewport bounds, and no document horizontal overflow pass. Same-source Guitar-TECHS output remains "
            "finite and non-silent after each edit and editor close. `make -s web-test-rig-formant` also passes; "
            "its existing browser harness reports 676 B attributed effect state and one 376-callback sample "
            "window with 0.199468% average and 37.5% peak callback-deadline use, plus zero bypass error."
        ),
        "visual_review": (
            "Fresh 320x700, 390x844, and 1280x900 editor captures and a separate 320x700 action-row capture were "
            "visually inspected. Output labels, values, focus, responsive layout, and compact actions are readable. "
            "Captures were marked `-revied` and removed through exact reviewed-scratch plan/apply: 48,094 B / "
            "SHA256 `6b4c3538c8bd580e061f550abbc19a65c899b034d3ca4eed47468233de7322fd`; 66,125 B / "
            "`ec73081c3036bb55cea226f9dbd33b19e6859f2384262429ed61e3e2eb7338b2`; 90,546 B / "
            "`4857bb887e8b5995d6d4241edc41013f365144dbf1bcd00f7c8135e7afdd1e58`; and 48,341 B / "
            "`9586ded83cf7be0614b53e3c9b7327a09c534cf42a3adb8dccee71c05ac46e1e`. The exact empty output "
            "directory was separately planned and removed."
        ),
        "repository_checks": (
            "The focused three-size/action browser review, standalone `web-test-rig-formant` and its `web-js-check` "
            "prerequisite, checkpoint plan/test, docs/research verification, UI artifact and reviewed-scratch "
            "tests, research JSON validation, and `git diff --check` pass at closeout."
        ),
        "resources": (
            "Only browser test routing/capture coverage changed; no product UI, DSP, effect state, callback work, "
            "or playback latency changed. The reported memory and callback percentages are one local HeadlessChrome "
            "harness observation, not a stable native, Windows, Android, or target-device performance guarantee. "
            "This is project-authored Formant Filter keyboard and viewport coverage, not flagship UI, algorithm, "
            "or sound parity."
        ),
        "publication": (
            "Formant Filter browser review implementation `11bd4ff344b2` and the research closeout are published "
            "on upstream main."
        ),
    },
    "remaining": [NEXT_FEATURE],
    "qualification": (
        "The reviewed controls are project-authored and do not establish flagship UI, algorithm, or sound parity. "
        "Browser playback does not establish human listening, native output routing, OS screen-reader speech, "
        "physical controls, quiet-host timing, or target-device performance. The broader UI-14 parent remains open."
    ),
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}


def replace_unique(lines: list[str], prefix: str, old: str, new: str, label: str) -> None:
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1 or old not in lines[matches[0]]:
        raise ValueError(f"{label} is not at the expected pre-UI-14f117 state")
    lines[matches[0]] = lines[matches[0]].replace(old, new, 1)


def completion_line() -> str:
    now = datetime.now(TIMEZONE)
    minutes = max(0, int((now - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {now:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14f117: "
        "`make -s web-test-ui14f117-formant-output-keyboard-review` passes at 320x700, 390x844, and "
        "1280x900, plus a separate 320x700 action-row capture. Keyboard entry changes Formant Q to 5.5, wet "
        "mix to 78%, output level to −2 dB, and balance to −25%; Output selection, Tab commit, Shift+Tab return, "
        "filter retention, focus, and responsive bounds pass while the local Guitar-TECHS source/Worklet keeps "
        "producing finite, non-silent output. Four captures were inspected, marked `-revied`, and removed by exact "
        "plan/apply; the empty directory was removed too. `web-test-rig-formant`, docs/research, artifact, cleanup, "
        "checkpoint, JSON, and diff checks pass. No product DSP/memory/latency changed; UI-14 remains open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    previous = [i for i, line in enumerate(lines) if " UI-14f116:" in line and line.startswith("- [x] ")]
    if len(previous) != 1 or any("UI-14f117:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected pre-UI-14f117 state")
    lines.insert(previous[0] + 1, completion_line() + "\n")
    replace_unique(lines, "- [ ] UI-14f still needs broader keyboard and screen-reader review.",
                   F116_RESPONSE_TEXT, F117_RESPONSE_TEXT, "responsive/accessibility cursor")
    replace_unique(lines, "- [ ] Continue the chain-first editor.", F116_CHAIN_TEXT, F117_CHAIN_TEXT,
                   "chain-first editor cursor")
    replace_unique(lines, "- [ ] Continue UI-14c chain-first editing:", F116_UI14C_TEXT, F117_UI14C_TEXT,
                   "UI-14c cursor")
    replace_unique(lines, "| [ ] | `UI-14` | P0 |", F116_PARENT_TEXT, F117_PARENT_TEXT,
                   "open UI-14 parent")
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [index for index, line in enumerate(lines) if line.startswith("| Edit the chain and parameters |")]
    if len(rows) != 1 or "UI-14f117" in lines[rows[0]]:
        raise ValueError("chain-editing crosswalk row is missing or already includes UI-14f117")
    evidence = (
        " UI-14f117 verifies the project-authored Formant Filter Output-page keyboard route at 320x700, "
        "390x844, and 1280x900: Filter / `formant filter` stays selected while Q changes 4→5.5, wet mix "
        "100→78%, output level 0→−2 dB, and balance 0→−25%. Enter opens Output; Tab commits and Shift+Tab "
        "returns. Visible focus, 44px targets, compact action visibility, sticky-navigation bounds, and horizontal "
        "bounds pass while the same local Guitar-TECHS source/Worklet keeps producing finite, non-silent output. "
        "Captures were visually reviewed, marked `-revied`, and removed by exact plan/apply. This does not claim "
        "flagship parity."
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
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched Formant implementation must match upstream main")
    status_lines = git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    status_paths = {line.split(maxsplit=1)[1] for line in status_lines}
    expected_paths = {"make/research.mk", "scripts/record_ui14f117_formant_keyboard_checkpoint.py"}
    if status_paths != expected_paths or git("diff", "--cached", "--name-only"):
        raise ValueError(f"worktree must contain only the reviewed UI-14f117 checkpoint files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (581, 349, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    if "UI-14f116:" not in implementation_text or "UI-14f117" in implementation_text:
        raise ValueError("implementation checklist does not match the expected pre-UI-14f117 state")
    if F116_CHAIN_TEXT not in implementation_text or F116_UI14C_TEXT not in implementation_text:
        raise ValueError("implementation continuation cursors do not match UI-14f116")
    validate_crosswalk(crosswalk_text)
    if "UI-14f116" not in crosswalk_text or "UI-14f117" in crosswalk_text:
        raise ValueError("flagship crosswalk does not match the expected pre-UI-14f117 state")
    return state, state_text, implementation_text, crosswalk_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f117")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f117 verifies Formant Filter Output-page navigation and exact-value keyboard editing at three "
        "browser sizes with the local source and Worklet continuing. Four captures were inspected and removed. "
        "No product DSP, memory, or playback latency changed; the P0 UI-14 parent remains open."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in ("previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit",
                "continuation_cursor", "updated"):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("serialized UI-14f117 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = (len(state.get("completed_checkpoints", [])), len(state.get("active_goal_checkpoints", [])),
              len(state.get("next_research", [])))
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f117")
    if state.get("previous_checkpoint_commit") != BASE_HEAD or state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("checkpoint lineage or open UI-14 continuation is incorrect")
    if counts != (582, 350, 19):
        raise ValueError(f"research checkpoint counts differ from expected closeout: {counts}")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "HEAD^") != BASE_HEAD:
        raise ValueError("published UI-14f117 closeout is not based on its test implementation commit")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    if "UI-14f117:" not in implementation or F117_CHAIN_TEXT not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f117")
    if "UI-14f117 verifies the project-authored Formant Filter Output-page keyboard route" not in crosswalk:
        raise ValueError("published flagship crosswalk is missing UI-14f117 evidence")
    validate_crosswalk(crosswalk)
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f117")
    print("Published UI-14f117 Formant Filter browser review verified on synchronized main.")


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
        print("UI-14f117 Formant Filter Output keyboard review checkpoint plan:")
        print("  Record Output navigation, four exact-value keyboard edits, responsive layout, and local Play continuity")
        print("  Preserve no-parity, one-run callback metric, manual/device, and open UI-14 qualifications")
        print("  research-state.json: completed 581 -> 582, active 349 -> 350, next research remains 19")
        return
    if mode == "test":
        if next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text:
            raise ValueError("UI-14f117 did not produce the expected documentation changes")
        if "UI-14f117:" not in next_implementation_text or "UI-14f117" not in next_crosswalk_text:
            raise ValueError("UI-14f117 evidence is missing from the checklist or crosswalk")
        print("UI-14f117 checklist, crosswalk, research counts, and JSON round-trip pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f117 Formant Filter browser evidence; UI-14 remains open.")
        return
    raise SystemExit("Usage: record_ui14f117_formant_keyboard_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
