#!/usr/bin/env python3
"""Record the Tube Bias Tremolo discrete-control browser review."""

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
TASK_STARTED = datetime(2027, 1, 1, 14, 50, tzinfo=TIMEZONE)
BASE_HEAD = "d169f476a2855a3c3f41721de127e3f8b83f18ff"
PREVIOUS_NAME = "Flagship browser Vibrato numeric keyboard review — UI-14f113"
NAME = "Flagship browser Tube Bias Tremolo discrete keyboard review — UI-14f114"
NEXT_FEATURE = (
    "Continue UI-14c chain-first and integrated-workspace browser acceptance with the next unresolved flow. Other "
    "legacy and discrete control families, full preset/workspace acceptance, and responsive/accessibility coverage "
    "remain open. Do not begin UI-15 until the P0 browser phase is accepted; keep quiet-host, screen-reader speech, "
    "device, and human-listening gates separate."
)

F113_CHAIN_TEXT = (
    "UI-14f113 verifies Vibrato Rate, Depth, and Wet mix keyboard editing at phone and desktop widths."
)
F114_CHAIN_TEXT = (
    F113_CHAIN_TEXT + " UI-14f114 verifies Tempo Sync and Tap Division keyboard selection at phone and desktop widths."
)
F113_UI14C_TEXT = "UI-14f113 verifies Vibrato's three exact-value keyboard controls across phone and desktop widths."
F114_UI14C_TEXT = (
    F113_UI14C_TEXT + " UI-14f114 verifies Tube Bias Tremolo's Tempo Sync and Tap Division keyboard controls "
    "across phone and desktop widths."
)
F113_RESPONSE_TEXT = (
    "UI-14f113 verifies Vibrato Rate, Depth, and Wet mix keyboard editing, display units, visible focus, retained "
    "filters, responsive bounds, and local playback at three sizes."
)
F114_RESPONSE_TEXT = (
    F113_RESPONSE_TEXT + " UI-14f114 verifies Tube Bias Tremolo Tempo Sync and Tap Division keyboard editing, "
    "visible focus, a non-overlapped editor action row, and responsive bounds at three sizes."
)

STATUS = (
    "Real Chromium keyboard input verifies the project-authored Tube Bias Tremolo discrete-control flow at "
    "320x700, 390x844, and 1280x900. With Modulation / `tube bias` filters retained, Space switches Tempo Sync "
    "from Off to On; Tab skips the hidden manual Speed control and reaches Tap Division; ArrowDown changes Quarter "
    "to Quarter triplet. The selected value and status update, keyboard focus remains visible, the 61px Tap Division "
    "control and complete Back to rig / Replace / Bypass row stay below sticky navigation, and there is no horizontal "
    "page overflow. The review uses the app's own editor scroll; no product UI change was needed."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser chain-first discrete-control keyboard and responsive review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-editing and chain-editing rows, plus UI-14c's open "
            "discrete-control, keyboard-focus, and phone-width acceptance requirements."
        ),
        "runtime": (
            "Headless Chromium with the existing project-authored Tube Bias Tremolo browser/WASM review at "
            "320x700, 390x844, and 1280x900."
        ),
    },
    "feature": (
        "Verify effect selection, Tempo Sync keyboard switching, focus skipping the hidden manual Speed control, "
        "Tap Division keyboard selection, editor action visibility, and responsive bounds."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f114-tbt-discrete-control-review` passes at 320x700, 390x844, and 1280x900. "
            "Real Chromium Space toggles Tempo Sync Off→On, Tab skips the hidden Speed control and reaches Tap "
            "Division, and ArrowDown changes Quarter→Quarter triplet. Each view verifies the displayed control "
            "values, visible focus, 61px control height, the full editor action row below sticky navigation, and no "
            "horizontal overflow. `make -s web-test-rig-tbt` passes with zero measured bypass error; browser host "
            "timing was about 0.10% mean and 37.5% peak over 376 callbacks on the local run. This coarse whole-block "
            "host observation is not isolated effect DSP or target-device performance. `web-js-check` runs as a "
            "prerequisite of the focused UI target. The first setup exposed that the effect selftest leaves Tempo "
            "Sync enabled; the review fixture now resets it to Off and restores the documented Quarter division."
        ),
        "visual_review": (
            "Fresh 320x700, 390x844, and 1280x900 captures were visually inspected. The complete editor action row "
            "and selected Tap Division control remain visible with the app's natural scroll position. All captures "
            "were marked `-revied` and removed through exact reviewed-scratch size/SHA plan/apply: 40,523 B / "
            "SHA256 `1e887ace72db0a79c5cb78536e991ad2c395def0dca4a619e04654914f8bbb9c`; 51,619 B / "
            "`85384a11a930ee57137363608d58f3870896a5c74218c2d703da81c484f79326`; 83,538 B / "
            "`ee78ad4ec586fade3fba300b89feda2b2c066317f14040213ebdbfe0574ad6af`. The empty task directory was "
            "separately planned, removed, and verified absent."
        ),
        "repository_checks": (
            "The focused browser review, `web-js-check`, existing Tube Bias Tremolo browser/WASM regression, "
            "`test-docs`, `research-verify`, UI artifact tests, reviewed-scratch tests, checkpoint test, JSON round-trip, "
            "and `git diff --check` pass at closeout."
        ),
        "resources": (
            "This is UI review coverage for an existing effect. No DSP, allocation, audio-buffer, callback algorithm, "
            "or playback latency changed. The whole-block browser timer reading above is coarse and is not an "
            "effect-specific percentage or a device guarantee. No quiet-host or physical-device test ran."
        ),
        "publication": "The validated UI-14f114 browser review and research closeout are published on upstream main.",
    },
    "remaining": [NEXT_FEATURE],
    "qualification": (
        "This verifies browser/WASM control behavior for the project-authored Tube Bias Tremolo, not Fender UI, "
        "DSP, or sound parity. Native input, OS screen-reader speech, physical output/listening, quiet-host timing, "
        "and target-device behavior remain separate manual or gated checks; the broader UI-14 browser parent remains open."
    ),
}
CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": RECORD["category"],
    "status": STATUS,
}


def completion_line() -> str:
    now = datetime.now(TIMEZONE)
    minutes = max(0, int((now - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {now:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14f114: "
        "`make -s web-test-ui14f114-tbt-discrete-control-review` passes at 320x700, 390x844, and 1280x900. "
        "Chromium Space switches Tempo Sync Off→On; Tab skips hidden Speed and reaches Tap Division; ArrowDown "
        "changes Quarter→Quarter triplet. Visible focus, 61px control height, editor action visibility, and no "
        "horizontal overflow pass. Fresh captures were visually reviewed, marked `-revied`, and removed with exact "
        "size/SHA plan/apply. The initial state/capture setup was corrected in the harness; no product UI change was "
        "needed. Existing `web-test-rig-tbt`, artifact 3/3, reviewed-scratch 10/10, docs/research/checkpoint, JSON, "
        "and diff checks pass. The browser timer is host-wide and coarse, not effect-specific or device evidence. "
        "No DSP, memory, or playback latency changed; UI-14 remains open."
    )


def replace_unique(lines: list[str], prefix: str, old: str, new: str, label: str) -> None:
    matches = [i for i, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1 or old not in lines[matches[0]]:
        raise ValueError(f"{label} is not at the expected pre-UI-14f114 state")
    lines[matches[0]] = lines[matches[0]].replace(old, new, 1)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    previous = [i for i, line in enumerate(lines) if " UI-14f113:" in line and line.startswith("- [x] ")]
    if len(previous) != 1 or any("UI-14f114:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected pre-UI-14f114 state")
    lines.insert(previous[0] + 1, completion_line() + "\n")
    replace_unique(
        lines, "| [ ] | `UI-14` | P0 |",
        "UI-14f113 verifies Vibrato Rate, Depth, and Wet mix keyboard editing across phone and desktop widths.",
        "UI-14f113 verifies Vibrato Rate, Depth, and Wet mix keyboard editing across phone and desktop widths; "
        "UI-14f114 verifies Tube Bias Tremolo Tempo Sync and Tap Division keyboard editing across phone and desktop widths.",
        "open UI-14 parent",
    )
    replace_unique(
        lines, "- [ ] Continue the chain-first editor.", F113_CHAIN_TEXT, F114_CHAIN_TEXT,
        "chain-first editor cursor",
    )
    replace_unique(
        lines, "- [ ] Continue UI-14c chain-first editing:", F113_UI14C_TEXT, F114_UI14C_TEXT,
        "UI-14c cursor",
    )
    replace_unique(
        lines, "- [ ] UI-14f still needs broader keyboard and screen-reader review.",
        F113_RESPONSE_TEXT, F114_RESPONSE_TEXT, "responsive/accessibility cursor",
    )
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines) if line.startswith("| Keyboard editing and discrete parameter selection |")]
    if len(rows) != 1 or "UI-14f114" in lines[rows[0]]:
        raise ValueError("keyboard crosswalk row is missing or already includes UI-14f114")
    evidence = (
        " UI-14f114 verifies project-authored Tube Bias Tremolo control flow at 320x700, 390x844, and 1280x900: "
        "Space switches Tempo Sync Off→On; Tab skips the hidden manual Speed field; ArrowDown changes Tap Division "
        "from Quarter to Quarter triplet. Visible focus, a 61px target, and the full editor action row below sticky "
        "navigation pass without horizontal overflow. Fresh captures were visually reviewed, marked `-revied`, and "
        "removed through exact reviewed-scratch plan/apply. This does not claim Fender UI/DSP/sound parity."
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
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched UI-14f114 implementation must match upstream main")
    status_lines = git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    status_paths = {line[2:].strip() for line in status_lines}
    expected_paths = {
        "make/research.mk",
        "scripts/record_ui14f114_tbt_discrete_control_checkpoint.py",
    }
    if status_paths != expected_paths or git("diff", "--cached", "--name-only"):
        raise ValueError(
            "worktree must contain only the reviewed UI-14f114 Make target and checkpoint script; "
            f"found {status_lines!r}"
        )
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (578, 346, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    if "UI-14f113:" not in implementation_text or "UI-14f114" in implementation_text:
        raise ValueError("implementation checklist is not at the expected pre-UI-14f114 state")
    if (F113_CHAIN_TEXT not in implementation_text or F113_UI14C_TEXT not in implementation_text or
            F113_RESPONSE_TEXT not in implementation_text):
        raise ValueError("implementation continuation cursor does not match UI-14f113")
    validate_crosswalk(crosswalk_text)
    if "UI-14f113" not in crosswalk_text:
        raise ValueError("flagship crosswalk is missing the preceding keyboard evidence")
    return state, state_text, implementation_text, crosswalk_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    record = copy.deepcopy(RECORD)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f114")
        rows.insert(0, copy.deepcopy(record))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(record)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f114 verifies Tempo Sync and Tap Division keyboard behavior at 320x700, 390x844, and 1280x900, "
        "including focus skipping hidden Speed and the non-overlapped editor action row. The captures were reviewed "
        "and removed; no product UI, DSP, memory, or playback latency changed. The P0 UI-14 parent remains open."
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
        raise ValueError("serialized UI-14f114 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f114")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match the published UI-14f114 test")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor advanced past the open browser UI-14 parent")
    if (len(state.get("completed_checkpoints", [])), len(state.get("active_goal_checkpoints", [])),
            len(state.get("next_research", []))) != (579, 347, 19):
        raise ValueError("research checkpoint counts differ from the expected UI-14f114 closeout")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "HEAD^") != BASE_HEAD:
        raise ValueError("published UI-14f114 closeout is not based on its test implementation commit")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    if "UI-14f114:" not in implementation or "Tempo Sync and Tap Division" not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f114")
    if F114_CHAIN_TEXT not in implementation or F114_RESPONSE_TEXT not in implementation:
        raise ValueError("published UI-14c/accessibility continuation cursor is stale")
    if "UI-14f114 verifies project-authored Tube Bias Tremolo control flow" not in crosswalk:
        raise ValueError("published flagship crosswalk is missing UI-14f114 evidence")
    validate_crosswalk(crosswalk)
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f114")
    print("Published UI-14f114 Tube Bias Tremolo browser review verified on synchronized main; UI-14 remains open.")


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
        print("UI-14f114 Tube Bias Tremolo discrete-control checkpoint plan:")
        print("  Record the real keyboard flow, selected values, focus, natural scroll, and three responsive views")
        print("  Preserve the project-authored effect and non-parity qualification; keep UI-14 parent open")
        print("  research-state.json: completed 578 -> 579, active 346 -> 347, queued remains 19")
        return
    if mode == "test":
        if (next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text or
                json.loads(next_state_text) != expected):
            raise ValueError("UI-14f114 did not produce the expected docs/research changes")
        if "UI-14f114:" not in next_implementation_text or "UI-14f114" not in next_crosswalk_text:
            raise ValueError("UI-14f114 evidence is missing from the implementation checklist or crosswalk")
        print("UI-14f114 checklist, crosswalk evidence, research counts, and JSON round-trip pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f114 Tube Bias Tremolo discrete-control evidence; UI-14 remains open.")
        return
    raise SystemExit("Usage: record_ui14f114_tbt_discrete_control_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
