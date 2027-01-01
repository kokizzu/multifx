#!/usr/bin/env python3
"""Record the Envelope Wah page-navigation browser review."""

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
TASK_STARTED = datetime(2027, 1, 1, 15, 15, tzinfo=TIMEZONE)
BASE_HEAD = "3e4dc5de3589ccac674e3260ef2aa3046ba795c5"
PREVIOUS_NAME = "Flagship browser Tube Bias Tremolo discrete keyboard review — UI-14f114"
NAME = "Flagship browser Envelope Wah page navigation and Play review — UI-14f115"
NEXT_FEATURE = (
    "Investigate why #rig-load remains Waiting for audio measurements for at least two seconds after the local "
    "Guitar-TECHS Play flow at 320x700, 390x844, and 1280x900; add a regression and fix if reproducible. Then "
    "continue UI-14c chain-first and integrated-workspace browser acceptance. Keep quiet-host, screen-reader, and "
    "physical-device gates separate; do not begin UI-15 until browser acceptance is complete."
)

F113_CHAIN_TEXT = (
    "UI-14f113 verifies Vibrato Rate, Depth, and Wet mix keyboard editing at phone and desktop widths."
)
F114_CHAIN_TEXT = (
    F113_CHAIN_TEXT + " UI-14f114 verifies Tempo Sync and Tap Division keyboard selection at phone and desktop widths."
)
F115_CHAIN_TEXT = (
    F114_CHAIN_TEXT + " UI-14f115 verifies Envelope Wah Sweep→Range→Feel page navigation at phone and desktop widths."
)
F113_UI14C_TEXT = "UI-14f113 verifies Vibrato's three exact-value keyboard controls across phone and desktop widths."
F114_UI14C_TEXT = (
    F113_UI14C_TEXT + " UI-14f114 verifies Tube Bias Tremolo's Tempo Sync and Tap Division keyboard controls "
    "across phone and desktop widths."
)
F115_UI14C_TEXT = (
    F114_UI14C_TEXT + " UI-14f115 verifies Envelope Wah's three-page keyboard route during local Play."
)
F113_RESPONSE_TEXT = (
    "UI-14f113 verifies Vibrato Rate, Depth, and Wet mix keyboard editing, display units, visible focus, retained "
    "filters, responsive bounds, and local playback at three sizes."
)
F114_RESPONSE_TEXT = (
    F113_RESPONSE_TEXT + " UI-14f114 verifies Tube Bias Tremolo Tempo Sync and Tap Division keyboard editing, "
    "visible focus, a non-overlapped editor action row, and responsive bounds at three sizes."
)
F115_RESPONSE_TEXT = (
    F114_RESPONSE_TEXT + " UI-14f115 verifies Envelope Wah page navigation during local Play at three sizes; the "
    "block DSP label still says Waiting for audio measurements after two seconds and remains an open browser issue."
)

STATUS = (
    "Real Chromium keyboard input verifies the project-authored Envelope Wah editor route at 320x700, 390x844, "
    "and 1280x900. With Filter / `envelope wah` retained, Tab/Enter moves Sweep→Range→Feel; exactly one page is "
    "selected, the unused panels are hidden, focus stays visible, all six Feel controls are at least 61px on phone "
    "and 90px on desktop, the editor action row remains below sticky navigation, and the page has no horizontal "
    "overflow. The local `rig.wav` Guitar-TECHS source is restarted and the app reports Playing processed chain. "
    "However, `#rig-load` remains `Waiting for audio measurements` after a two-second wait at all three sizes. The "
    "test's earlier effect timing output does not resolve that post-Play UI state; investigate it separately."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser effect-page keyboard and responsive review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md chain-editing and keyboard-editing rows, plus UI-14c's open "
            "chain-first editor, visible-focus, and phone-width acceptance requirements."
        ),
        "runtime": (
            "Headless Chromium using the existing local Guitar-TECHS-backed Envelope Wah browser/WASM review at "
            "320x700, 390x844, and 1280x900."
        ),
    },
    "feature": (
        "Verify retained effect filters, local-source Play status, trusted keyboard navigation through the three "
        "Envelope Wah editor pages, visible focus, responsive controls, action visibility, and horizontal bounds."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f115-envelope-wah-pages-review` passes at 320x700, 390x844, and 1280x900; "
            "`web-js-check` runs as a prerequisite and passes independently. Real Chromium Tab/Enter selects Feel "
            "through Sweep→Range→Feel while retaining Filter / `envelope wah`; the active page, visible focus, six "
            "61px phone / 90px desktop control rows, full editor action row, and no horizontal overflow are asserted. "
            "Play reports `Playing processed chain` for the same local `rig.wav`. The existing Wah regression also "
            "passes with 96 B Pedal Wah state, 636 B Envelope Wah state, and zero measured bypass error. Browser "
            "callback timing varied between runs and is coarse host telemetry, not a target-device or isolated DSP "
            "guarantee. The first strict meter-refresh assertion failed because `#rig-load` stayed at its waiting "
            "message; the final test records this as an open UI issue rather than claiming that the separate earlier "
            "effect timing output proves the resumed meter updated."
        ),
        "visual_review": (
            "Fresh 320x700, 390x844, and 1280x900 captures were visually inspected. The selected Feel page, visible "
            "focus, controls, and action row are in bounds. All three show `Waiting for audio measurements` while "
            "the separate audio status says `Playing processed chain`. Captures were marked `-revied` and removed "
            "through exact reviewed-scratch plan/apply: 41,499 B / SHA256 "
            "`e80f3ae263c6a7ce55acdf2c22d31cbebf2136095f0797028885e3b71bc5bcd1`; 58,411 B / "
            "`c018557b58587fb62ccb2372579fe7d29e9ac73aee39693b014246b7a0302d7e`; and 73,135 B / "
            "`c22d297bc3b2e0b63b23e0cb5f1b3bfeb2cc52846a278fe3027669d7e2665264`. The empty output directory was "
            "separately planned, removed, and verified absent."
        ),
        "repository_checks": (
            "The final focused browser review, its `web-js-check` prerequisite, standalone `web-js-check`, "
            "checkpoint plan/test, `test-docs`, `research-verify`, UI artifact tests, reviewed-scratch tests, JSON "
            "round-trip, and `git diff --check` pass at closeout."
        ),
        "resources": (
            "This is UI review coverage for the project-authored Envelope Wah and does not claim flagship UI, DSP, "
            "or sound parity. No product UI, DSP, memory, or playback-latency code changed. The UI does not provide "
            "a current block-load value after the captured Play restart; investigate that mismatch. The test uses "
            "muted headless audio and cannot establish human-perceived output or physical-device performance."
        ),
        "publication": "The validated UI-14f115 browser review and research closeout are published on upstream main.",
    },
    "remaining": [NEXT_FEATURE],
    "qualification": (
        "This verifies browser control behavior for the project-authored Envelope Wah, not Fender or other flagship "
        "UI/DSP/sound parity. The app reports Play active, but the block DSP label remains at its waiting text after "
        "two seconds at the reviewed sizes, and this checkpoint does not prove the restarted audio samples were "
        "heard. Native output/listening, OS screen-reader speech, quiet-host timing, and target-device behavior "
        "remain separate manual or gated checks; the broader UI-14 parent remains open."
    ),
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}


def completion_line() -> str:
    now = datetime.now(TIMEZONE)
    minutes = max(0, int((now - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {now:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14f115: "
        "`make -s web-test-ui14f115-envelope-wah-pages-review` passes at 320x700, 390x844, and 1280x900. "
        "Trusted Tab/Enter selects Feel through Sweep→Range→Feel; focus, 61px/90px controls, editor actions, and "
        "horizontal bounds pass while the local source reports Playing processed chain. `#rig-load` still says "
        "Waiting for audio measurements after two seconds at all sizes; keep this as an open browser issue. Three "
        "fresh captures were inspected, marked `-revied`, and removed using exact plan/apply; the empty directory "
        "was removed too. `web-js-check`, Wah regression, docs/research, artifact, cleanup, checkpoint, JSON, and "
        "diff checks pass. No product UI/DSP/memory/latency changed; UI-14 remains open."
    )


def replace_unique(lines: list[str], prefix: str, old: str, new: str, label: str) -> None:
    matches = [i for i, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1 or old not in lines[matches[0]]:
        raise ValueError(f"{label} is not at the expected pre-UI-14f115 state")
    lines[matches[0]] = lines[matches[0]].replace(old, new, 1)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    previous = [i for i, line in enumerate(lines) if " UI-14f114:" in line and line.startswith("- [x] ")]
    if len(previous) != 1 or any("UI-14f115:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected pre-UI-14f115 state")
    lines.insert(previous[0] + 1, completion_line() + "\n")
    replace_unique(
        lines, "| [ ] | `UI-14` | P0 |",
        "UI-14f114 verifies Tube Bias Tremolo Tempo Sync and Tap Division keyboard editing across phone and desktop widths.",
        "UI-14f114 verifies Tube Bias Tremolo Tempo Sync and Tap Division keyboard editing across phone and desktop widths; "
        "UI-14f115 verifies Envelope Wah page navigation during local Play at three sizes and exposes an unresolved "
        "block DSP waiting-status issue.",
        "open UI-14 parent",
    )
    replace_unique(lines, "- [ ] Continue the chain-first editor.", F114_CHAIN_TEXT, F115_CHAIN_TEXT,
                  "chain-first editor cursor")
    replace_unique(lines, "- [ ] Continue UI-14c chain-first editing:", F114_UI14C_TEXT, F115_UI14C_TEXT,
                  "UI-14c cursor")
    replace_unique(lines, "- [ ] UI-14f still needs broader keyboard and screen-reader review.",
                   F114_RESPONSE_TEXT, F115_RESPONSE_TEXT, "responsive/accessibility cursor")
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines) if line.startswith("| Edit the chain and parameters |")]
    if len(rows) != 1 or "UI-14f115" in lines[rows[0]]:
        raise ValueError("chain-editing crosswalk row is missing or already includes UI-14f115")
    evidence = (
        " UI-14f115 verifies the project-authored Envelope Wah page keyboard route at 320x700, 390x844, and "
        "1280x900: with Filter / `envelope wah` retained and the local Guitar-TECHS `rig.wav` source active, "
        "Tab/Enter selects Feel through Sweep→Range→Feel. Focus stays visible; all six controls and the editor "
        "actions stay in bounds below sticky navigation with no horizontal overflow. The app reports Play active, "
        "but `#rig-load` still displays Waiting for audio measurements after two seconds at all three sizes; this "
        "is an open post-resume UI gap, and the separate earlier timing output does not resolve it. Captures were "
        "visually reviewed, marked `-revied`, and removed by exact plan/apply. This does not claim flagship parity."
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
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched UI-14f115 implementation must match upstream main")
    status_lines = git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    status_paths = {line[2:].strip() for line in status_lines}
    expected_paths = {
        "make/research.mk",
        "scripts/record_ui14f115_envelope_wah_pages_checkpoint.py",
    }
    if status_paths != expected_paths or git("diff", "--cached", "--name-only"):
        raise ValueError("worktree must contain only the reviewed UI-14f115 Make target and checkpoint script")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (579, 347, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    if "UI-14f114:" not in implementation_text or "UI-14f115" in implementation_text:
        raise ValueError("implementation checklist is not at the expected pre-UI-14f115 state")
    if F114_CHAIN_TEXT not in implementation_text or F114_UI14C_TEXT not in implementation_text or \
            F114_RESPONSE_TEXT not in implementation_text:
        raise ValueError("implementation continuation cursor does not match UI-14f114")
    validate_crosswalk(crosswalk_text)
    if "UI-14f114" not in crosswalk_text:
        raise ValueError("flagship crosswalk is missing the preceding UI-14f114 evidence")
    return state, state_text, implementation_text, crosswalk_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    record = copy.deepcopy(RECORD)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f115")
        rows.insert(0, copy.deepcopy(record))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(record)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f115 verifies Envelope Wah Sweep→Range→Feel keyboard navigation with the local source reporting "
        "Play active at three browser sizes. The block DSP status nevertheless remains Waiting for audio "
        "measurements after two seconds, so investigate this browser UI gap. Captures were inspected and removed. "
        "No product UI, DSP, memory, or playback latency changed; the P0 UI-14 parent remains open."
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
        raise ValueError("serialized UI-14f115 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f115")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match the published UI-14f115 test")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor advanced past the open UI-14f115 browser issue")
    if (len(state.get("completed_checkpoints", [])), len(state.get("active_goal_checkpoints", [])),
            len(state.get("next_research", []))) != (580, 348, 19):
        raise ValueError("research checkpoint counts differ from the expected UI-14f115 closeout")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "HEAD^") != BASE_HEAD:
        raise ValueError("published UI-14f115 closeout is not based on its test implementation commit")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    if "UI-14f115:" not in implementation or "Envelope Wah page navigation" not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f115")
    if F115_CHAIN_TEXT not in implementation or F115_RESPONSE_TEXT not in implementation:
        raise ValueError("published UI-14c/accessibility continuation cursor is stale")
    if "UI-14f115 verifies the project-authored Envelope Wah page keyboard route" not in crosswalk:
        raise ValueError("published flagship crosswalk is missing UI-14f115 evidence")
    validate_crosswalk(crosswalk)
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f115")
    print("Published UI-14f115 Envelope Wah browser review verified on synchronized main; DSP-status follow-up remains open.")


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
        print("UI-14f115 Envelope Wah page review checkpoint plan:")
        print("  Record the keyboard page route, Play status, responsive bounds, and the unresolved DSP waiting label")
        print("  Preserve the project-authored effect and no-parity qualification; keep UI-14 open")
        print("  research-state.json: completed 579 -> 580, active 347 -> 348, queued remains 19")
        return
    if mode == "test":
        if (next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text or
                json.loads(next_state_text) != expected):
            raise ValueError("UI-14f115 did not produce the expected docs/research changes")
        if "UI-14f115:" not in next_implementation_text or "UI-14f115" not in next_crosswalk_text:
            raise ValueError("UI-14f115 evidence is missing from the implementation checklist or crosswalk")
        print("UI-14f115 checklist, crosswalk evidence, research counts, and JSON round-trip pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f115 Envelope Wah browser evidence and DSP-status follow-up; UI-14 remains open.")
        return
    raise SystemExit("Usage: record_ui14f115_envelope_wah_pages_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
