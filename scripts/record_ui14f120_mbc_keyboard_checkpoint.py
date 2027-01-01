#!/usr/bin/env python3
"""Record the Three-band Compressor browser keyboard review."""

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
TASK_STARTED = datetime(2027, 1, 1, 20, 8, tzinfo=TIMEZONE)
BASE_HEAD = "f66e0a8e1c04c2aef43cb1c9a18f5a3b22edf753"
PREVIOUS_NAME = "Flagship browser Bit Crusher keyboard review — UI-14f119"
NAME = "Flagship browser Three-band Compressor keyboard review — UI-14f120"
NEXT_FEATURE = (
    "Continue UI-14 with the next unreviewed browser/WASM effect-editor flow against FLAGSHIP_EFFECT_COMPARISON.md, "
    "after UI-14f120. Keep quiet-host, screen-reader, physical-device, and human-listening gates separate; "
    "do not begin UI-15 until browser acceptance is complete."
)

F119_CHAIN_TEXT = (
    "UI-14f119 verifies Bit Crusher Bit depth, Sample-rate divisor, and Wet mix exact-value keyboard editing, "
    "compact actions, and local-Play continuity."
)
F120_CHAIN_TEXT = F119_CHAIN_TEXT + (
    " UI-14f120 verifies Three-band Compressor Setup, Low, Mid, High, and Output page keyboard navigation and "
    "exact-value editing at three viewport sizes, compact actions, and local-Play continuity."
)
F119_RESPONSE_TEXT = (
    "UI-14f119 verifies Bit Crusher's three exact-value keyboard controls and compact actions at three sizes."
)
F120_RESPONSE_TEXT = F119_RESPONSE_TEXT + (
    " UI-14f120 verifies five Three-band Compressor exact-value controls across its five pages at three sizes."
)
F119_UI14C_TEXT = (
    "UI-14f119 verifies the three Bit Crusher exact-value keyboard controls after UI-14c25's layout review."
)
F120_UI14C_TEXT = F119_UI14C_TEXT + (
    " UI-14f120 verifies the five-page Three-band Compressor keyboard route after UI-14c26's layout review."
)
F119_PARENT_TEXT = (
    "UI-14f119 verifies Bit Crusher Bit depth, Sample-rate divisor, and Wet mix keyboard controls."
)
F120_PARENT_TEXT = F119_PARENT_TEXT + (
    " UI-14f120 verifies Three-band Compressor five-page keyboard editing and the non-overlapped desktop action row."
)

STATUS = (
    "Real Chromium verifies Three-band Compressor keyboard editing in the chain-first browser workspace at "
    "320x700, 390x844, and 1280x900. With Dynamics / three-band compressor retained, the Setup crossover "
    "changes to 315 Hz, Low threshold to -27.5 dB, Mid ratio to 3.5:1, High attack to 15.5 ms, and Output wet "
    "mix to 63%. Enter opens the Low, Mid, High, and Output pages; Tab commits each numeric value and Shift+Tab "
    "returns to the field. Visible focus, 44px targets, compact action visibility, responsive bounds, and no page "
    "horizontal overflow pass. The real editor-open path clears the desktop action row from the sticky rig summary. "
    "The same local Guitar-TECHS source and Worklet continue with finite, non-silent 128-frame stereo output."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser chain-first editor keyboard and responsive review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md UI-14c26's existing Three-band Compressor layout review; this "
            "checkpoint adds five-page exact-value keyboard entry, compact action visibility, and local-Play evidence."
        ),
        "runtime": (
            "Headless Chromium with the local Guitar-TECHS-backed Three-band Compressor browser/WASM review at "
            "320x700, 390x844, and 1280x900, plus separate 320x700 and 1280x900 action-row captures."
        ),
    },
    "feature": (
        "Verify Setup, Low, Mid, High, and Output keyboard navigation and exact-value editing, retained effect "
        "filters, compact actions, and continuous local-source playback."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f120-mbc-keyboard-review with a fresh UI14F120_MBC_REVIEW_OUTPUT_DIR passes at "
            "320x700, 390x844, and 1280x900, plus 320x700 and 1280x900 action-row captures. Chromium keyboard "
            "entry sets the Setup crossover to 315 Hz, Low threshold to -27.5 dB, Mid ratio to 3.5:1, High attack "
            "to 15.5 ms, and Output wet mix to 63%; the controls, displayed values, and processor parameters agree. "
            "Enter opens each additional page; Tab commits and Shift+Tab returns. Dynamics / three-band compressor "
            "remains selected. Visible focus, 44px targets, sticky-navigation/viewport bounds, both action rows, and "
            "no page horizontal overflow pass. The same local Guitar-TECHS source and Worklet retain finite, "
            "non-silent 128-frame stereo output through each edit and editor close. The target's web-js-check "
            "prerequisite and unchanged make -s web-test-rig-mbc regression also pass."
        ),
        "visual_review": (
            "Fresh 320x700, 390x844, and 1280x900 editor captures plus separate 320x700 and 1280x900 action-row "
            "captures were visually inspected. Values, labels, page controls, visible focus, desktop action spacing, "
            "and compact action reachability are readable. All final captures were marked -revied and removed by "
            "exact reviewed-scratch plan/apply; empty task output directories were separately planned and removed."
        ),
        "repository_checks": (
            "The focused keyboard review, its web-js-check prerequisite, and the unchanged Three-band Compressor "
            "regression pass. Checkpoint plan/test, docs/research verification, UI artifact and reviewed-scratch "
            "checks, research JSON validation, and git diff --check pass at closeout."
        ),
        "resources": (
            "Only browser test routing, keyboard automation, screenshot preparation, and review targets changed; "
            "no product UI, effect DSP, effect state, callback work, or playback latency changed. This browser UI "
            "review does not establish a target-device DSP percentage, physical output behavior, or human listening. "
            "The project-authored effect makes no flagship settings or sound parity claim."
        ),
        "publication": (
            "The keyboard review harness is published as f66e0a8e1c04c2aef43cb1c9a18f5a3b22edf753; "
            "this research closeout is its direct successor on upstream main."
        ),
    },
    "remaining": [NEXT_FEATURE],
    "qualification": (
        "UI-14c26 already reviewed Three-band Compressor layout; UI-14f120 adds distinct five-page keyboard-entry "
        "and local-Play evidence. It does not establish flagship settings or sound parity. Browser playback does not "
        "establish human listening, native output routing, OS screen-reader speech, physical controls, quiet-host "
        "timing, or target-device performance. The broader UI-14 parent remains open."
    ),
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}


def replace_unique(lines: list[str], prefix: str, old: str, new: str, label: str) -> None:
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1 or old not in lines[matches[0]]:
        raise ValueError(f"{label} is not at the expected pre-UI-14f120 state")
    lines[matches[0]] = lines[matches[0]].replace(old, new, 1)


def replace_marked_unique(lines: list[str], marker: str, old: str, new: str, label: str) -> None:
    matches = [index for index, line in enumerate(lines) if marker in line]
    if len(matches) != 1 or old not in lines[matches[0]]:
        raise ValueError(f"{label} is not at the expected pre-UI-14f120 state")
    lines[matches[0]] = lines[matches[0]].replace(old, new, 1)


def completion_line() -> str:
    now = datetime.now(TIMEZONE)
    minutes = max(0, int((now - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {now:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14f120: "
        "make -s web-test-ui14f120-mbc-keyboard-review passes at 320x700, 390x844, and 1280x900, plus compact "
        "actions. Setup crossover sets 315 Hz, Low threshold -27.5 dB, Mid ratio 3.5:1, High attack 15.5 ms, and "
        "Output wet mix 63%; Enter opens pages, Tab commits, and Shift+Tab returns. The same local Guitar-TECHS "
        "source/Worklet stays finite and non-silent through edits and close. Five final captures were inspected, "
        "marked -revied, and removed by exact plan/apply; extra harness captures were also reviewed and cleaned. "
        "The unchanged MBC regression and web-js-check pass; docs/research, artifact, cleanup, checkpoint, JSON, "
        "and diff checks pass. No product DSP or latency changed; UI-14 remains open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    previous = [i for i, line in enumerate(lines) if " UI-14f119:" in line and line.startswith("- [x] ")]
    if len(previous) != 1 or any("UI-14f120:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected pre-UI-14f120 state")
    lines.insert(previous[0] + 1, completion_line() + "\n")
    replace_unique(
        lines, "- [ ] UI-14f still needs broader keyboard and screen-reader review.",
        F119_RESPONSE_TEXT, F120_RESPONSE_TEXT, "responsive/accessibility cursor",
    )
    replace_unique(
        lines, "- [ ] Continue the chain-first editor.",
        F119_CHAIN_TEXT, F120_CHAIN_TEXT, "chain-first editor cursor",
    )
    replace_unique(
        lines, "- [ ] Continue UI-14c chain-first editing:",
        F119_UI14C_TEXT, F120_UI14C_TEXT, "UI-14c cursor",
    )
    replace_marked_unique(
        lines, "Rework and review the browser/WASM interface flow by flow against the flagship crosswalk;",
        F119_PARENT_TEXT, F120_PARENT_TEXT, "open UI-14 parent",
    )
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [index for index, line in enumerate(lines) if line.startswith("| Edit the chain and parameters |")]
    if len(rows) != 1 or "UI-14f120" in lines[rows[0]]:
        raise ValueError("chain-editing crosswalk row is missing or already includes UI-14f120")
    evidence = (
        " UI-14f120 adds Three-band Compressor five-page keyboard evidence after UI-14c26's layout review. At "
        "320x700, 390x844, and 1280x900, Setup crossover is 315 Hz, Low threshold -27.5 dB, Mid ratio 3.5:1, "
        "High attack 15.5 ms, and Output wet mix 63%. Enter opens pages, Tab commits and Shift+Tab returns; "
        "visible focus, 44px targets, responsive bounds, and no page horizontal overflow pass while the same local "
        "Guitar-TECHS source/Worklet continues with finite, non-silent output. Separate phone and desktop captures "
        "confirm the action row clears the sticky rig summary. Captures were visually reviewed, marked -revied, and "
        "removed by exact plan/apply. This is project-authored browser evidence, not flagship settings or sound parity."
    )
    line = lines[rows[0]]
    newline = "\n" if line.endswith("\n") else ""
    content = line[:-1] if newline else line
    if not content.endswith(" |"):
        raise ValueError("chain-editing crosswalk row has an unexpected terminator")
    lines[rows[0]] = content[:-2] + evidence + " |" + newline
    return "".join(lines)


def base_inputs(*, allow_applied: bool = False) -> tuple[dict[str, object], str, str, str, bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14f120 implementation must match upstream main")
    status_lines = git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    status_paths = {line.split(maxsplit=1)[1] for line in status_lines}
    expected_paths = {"make/research.mk", "scripts/record_ui14f120_mbc_keyboard_checkpoint.py"}
    applied_paths = expected_paths | {
        "FLAGSHIP_EFFECT_COMPARISON.md", "IMPLEMENTATION_CHECKLIST.md", "research-state.json",
    }
    if (status_paths != expected_paths and (not allow_applied or status_paths != applied_paths)) or git(
        "diff", "--cached", "--name-only",
    ):
        raise ValueError(f"worktree must contain only the UI-14f120 checkpoint files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(
        len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research")
    )
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (584, 352, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    if F119_CHAIN_TEXT not in implementation_text or F120_CHAIN_TEXT in implementation_text:
        raise ValueError("implementation continuation cursors do not match UI-14f119")
    if F119_UI14C_TEXT not in implementation_text or F119_PARENT_TEXT not in implementation_text:
        raise ValueError("open chain editor or UI-14 parent does not match UI-14f119")
    validate_crosswalk(crosswalk_text)
    if "UI-14f119" not in crosswalk_text or "UI-14f120" in crosswalk_text:
        raise ValueError("flagship crosswalk does not match the expected pre-UI-14f120 state")
    return state, state_text, implementation_text, crosswalk_text, status_paths == applied_paths


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f120")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f120 adds Three-band Compressor five-page browser keyboard and local-Play evidence after UI-14c26's "
        "layout review. The desktop action row is checked after the real editor-open flow; browser checks do not "
        "establish device timing or human listening. The P0 UI-14 parent remains open."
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
        raise ValueError("serialized UI-14f120 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f120")
    if (
        state.get("previous_checkpoint_commit") != BASE_HEAD
        or state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE
    ):
        raise ValueError("checkpoint lineage or open UI-14 continuation is incorrect")
    if counts != (585, 353, 19):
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
        raise ValueError("published UI-14f120 closeout is not based on its test implementation commit")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    if "UI-14f120:" not in implementation or F120_CHAIN_TEXT not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f120")
    if "UI-14f120 adds Three-band Compressor five-page keyboard evidence" not in crosswalk:
        raise ValueError("published flagship crosswalk is missing UI-14f120 evidence")
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f120")
    print("Published UI-14f120 Three-band Compressor browser review verified on synchronized main.")


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode == "verify":
        verify_published()
        return
    state, state_text, implementation_text, crosswalk_text, applied = base_inputs(allow_applied=(mode == "test"))
    expected = updated_state(state)
    next_state_text = render_state_text(state_text, expected)
    next_implementation_text = update_implementation(implementation_text)
    next_crosswalk_text = update_crosswalk(crosswalk_text)
    verify_state(json.loads(next_state_text))
    validate_crosswalk(next_crosswalk_text)
    if mode == "plan":
        print("UI-14f120 Three-band Compressor keyboard review checkpoint plan:")
        print("  Record five-page numeric keyboard editing, responsive layout, non-overlapping actions, and local Play")
        print("  Preserve UI-14c26 layout lineage, project-authored qualification, and manual/device gates")
        print("  research-state.json: completed 584 -> 585, active 352 -> 353, next research remains 19")
        return
    if mode == "test":
        if next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text:
            raise ValueError("UI-14f120 did not produce the expected documentation changes")
        if "UI-14f120:" not in next_implementation_text or "UI-14f120" not in next_crosswalk_text:
            raise ValueError("UI-14f120 evidence is missing from the checklist or crosswalk")
        if applied:
            applied_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
            generated_lines = [line for line in next_implementation_text.splitlines() if " UI-14f120:" in line]
            applied_lines = [
                line for line in applied_implementation.splitlines()
                if line.startswith("- [x] ") and " UI-14f120:" in line
            ]
            if len(generated_lines) != 1 or len(applied_lines) != 1:
                raise ValueError("applied UI-14f120 completion line is missing or duplicated")
            generated_line, applied_line = generated_lines[0], applied_lines[0]
            if generated_line.split(" UI-14f120:", 1)[1] != applied_line.split(" UI-14f120:", 1)[1]:
                raise ValueError("applied UI-14f120 completion evidence differs from the expected checkpoint")
            next_implementation_text = next_implementation_text.replace(generated_line, applied_line, 1)
            if (
                applied_implementation != next_implementation_text
                or CROSSWALK_PATH.read_text(encoding="utf-8") != next_crosswalk_text
                or STATE_PATH.read_text(encoding="utf-8") != next_state_text
            ):
                raise ValueError("applied UI-14f120 documentation differs from the expected checkpoint")
        print(
            "UI-14f120 checklist, crosswalk, research counts, and JSON round-trip pass"
            + ("; applied documents match the plan." if applied else ".")
        )
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f120 Three-band Compressor browser evidence; UI-14 remains open.")
        return
    raise SystemExit("Usage: record_ui14f120_mbc_keyboard_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    raise SystemExit(main())
