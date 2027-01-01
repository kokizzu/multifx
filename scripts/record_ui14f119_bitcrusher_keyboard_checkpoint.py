#!/usr/bin/env python3
"""Record the Bit Crusher keyboard review in the project ledgers."""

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
TASK_STARTED = datetime(2027, 1, 1, 19, 36, tzinfo=TIMEZONE)
BASE_HEAD = "8e45bea16346decf677dd5c12cc2e4af4cf1ac94"
PREVIOUS_NAME = "Flagship browser Harmonic Resonator keyboard review — UI-14f118"
NAME = "Flagship browser Bit Crusher keyboard review — UI-14f119"
NEXT_FEATURE = (
    "Continue the next unreviewed browser/WASM effect-editor flow against the flagship crosswalk, beginning with "
    "Three-band Compressor exact-value keyboard entry after UI-14c26's layout review. Keep quiet-host, "
    "screen-reader, physical-device, and human-listening gates separate; do not begin UI-15 until browser "
    "acceptance is complete."
)

F118_CHAIN_TEXT = "UI-14f118 verifies Harmonic Resonator exact-value keyboard editing."
F119_CHAIN_TEXT = F118_CHAIN_TEXT + (
    " UI-14f119 verifies Bit Crusher Bit depth, Sample-rate divisor, and Wet mix exact-value keyboard editing, "
    "compact actions, and local-Play continuity."
)
F118_RESPONSE_TEXT = "UI-14f118 verifies Harmonic Resonator four-control keyboard editing at three sizes."
F119_RESPONSE_TEXT = F118_RESPONSE_TEXT + (
    " UI-14f119 verifies Bit Crusher's three exact-value keyboard controls and compact actions at three sizes."
)
F118_UI14C_TEXT = "UI-14f118 verifies four Harmonic Resonator exact-value keyboard edits."
F119_UI14C_TEXT = F118_UI14C_TEXT + (
    " UI-14f119 verifies the three Bit Crusher exact-value keyboard controls after UI-14c25's layout review."
)
F118_PARENT_TEXT = "UI-14f118 verifies Harmonic Resonator's four exact-value keyboard controls."
F119_PARENT_TEXT = F118_PARENT_TEXT + (
    " UI-14f119 verifies Bit Crusher Bit depth, Sample-rate divisor, and Wet mix keyboard controls."
)

STATUS = (
    "Real Chromium verifies Bit Crusher exact-value keyboard editing in the chain-first browser workspace at "
    "320x700, 390x844, and 1280x900. With Drive / bit crusher retained, Bit depth changes 16→11 bits, "
    "Sample-rate divisor changes 1→7, and Wet mix changes 100→63%. Tab commits, Shift+Tab returns, visible "
    "focus, three 44px fields, compact actions, responsive bounds, and no page horizontal overflow pass. The "
    "same local Guitar-TECHS source and Worklet continue with finite, non-silent 128-frame stereo output through "
    "each edit and editor close."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser chain-first editor keyboard and responsive review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md UI-14c25's existing Bit Crusher layout review; this checkpoint adds "
            "exact-value keyboard entry, focus return, and local-Play evidence."
        ),
        "runtime": (
            "Headless Chromium with the local Guitar-TECHS-backed Bit Crusher browser/WASM review at 320x700, "
            "390x844, and 1280x900, plus a separate compact action-row capture."
        ),
    },
    "feature": (
        "Verify keyboard exact-value editing for Bit depth, Sample-rate divisor, and Wet mix, retained effect "
        "filters, compact actions, and continuous local-source playback."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f119-bitcrusher-keyboard-review passes at 320x700, 390x844, and 1280x900, "
            "plus a separate 320x700 action-row capture. Chromium keyboard entry changes Bit depth 16→11 bits, "
            "Sample-rate divisor 1→7, and Wet mix 100→63%; control values and displays agree and the processor "
            "state is verified, including 0.63 wet mix. Tab commits and Shift+Tab returns; Drive / bit crusher "
            "remains selected. Focus, three 44px targets, sticky-nav/viewport bounds, compact actions, and no page "
            "horizontal overflow pass. The same local Guitar-TECHS source and Worklet retain finite, non-silent "
            "128-frame stereo output after edits and close. The unchanged make -s web-test-rig-crusher regression "
            "also passes and reports 36 B effect state, 376 callbacks, zero measured bypass error, and 0% average/"
            "peak callback use in this single coarse HeadlessChrome result."
        ),
        "visual_review": (
            "Fresh 320x700, 390x844, and 1280x900 editor captures and a separate 320x700 action-row capture were "
            "visually inspected. Labels, values, focus, desktop control placement, and compact actions are readable. "
            "All four captures were marked -revied and removed by exact reviewed-scratch plan/apply; the empty "
            "output directory was separately planned and removed."
        ),
        "repository_checks": (
            "The focused keyboard review and its web-js-check prerequisite pass. The normal Bit Crusher regression "
            "passes before and after adding the review route. The shared Harmonic Resonator keyboard review passes "
            "at all three viewports and compact actions. Checkpoint plan/test, docs/research verification, UI "
            "artifact and reviewed-scratch checks, research JSON validation, and git diff --check pass at closeout."
        ),
        "resources": (
            "Only browser test routing, keyboard automation, screenshot preparation, and review targets changed; "
            "no product UI, effect DSP, effect state, callback work, or playback latency changed. The existing "
            "Bit Crusher test reports one local browser result (36 B state; 376 callbacks; 0% average and peak "
            "budget use at its reported resolution; zero bypass error). This does not establish a device cost or "
            "performance guarantee. The effect is project-authored and does not claim Fractal settings or sound parity."
        ),
        "publication": (
            "The keyboard review harness is published in 8e45bea16346decf677dd5c12cc2e4af4cf1ac94; "
            "the research closeout is published as its direct successor on upstream main."
        ),
    },
    "remaining": [NEXT_FEATURE],
    "qualification": (
        "UI-14c25 already reviewed Bit Crusher layout and direct editing; UI-14f119 adds distinct keyboard-entry "
        "and local-Play evidence. It does not establish Fractal settings, algorithm, or sound parity. Browser "
        "playback does not establish human listening, native output routing, OS screen-reader speech, physical "
        "controls, quiet-host timing, or target-device performance. The broader UI-14 parent remains open."
    ),
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}


def replace_unique(lines: list[str], prefix: str, old: str, new: str, label: str) -> None:
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1 or old not in lines[matches[0]]:
        raise ValueError(f"{label} is not at the expected pre-UI-14f119 state")
    lines[matches[0]] = lines[matches[0]].replace(old, new, 1)


def replace_marked_unique(lines: list[str], marker: str, old: str, new: str, label: str) -> None:
    matches = [index for index, line in enumerate(lines) if marker in line]
    if len(matches) != 1 or old not in lines[matches[0]]:
        raise ValueError(f"{label} is not at the expected pre-UI-14f119 state")
    lines[matches[0]] = lines[matches[0]].replace(old, new, 1)


def completion_line() -> str:
    now = datetime.now(TIMEZONE)
    minutes = max(0, int((now - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {now:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14f119: "
        "make -s web-test-ui14f119-bitcrusher-keyboard-review passes at 320x700, 390x844, and 1280x900, "
        "plus compact actions. Bit depth changes 16→11 bits, Sample-rate divisor 1→7, and Wet mix 100→63%; "
        "Tab commits, Shift+Tab returns, and the processor state matches. The same local Guitar-TECHS source/"
        "Worklet stays finite and non-silent through edits and close. Four captures were inspected, marked "
        "-revied, and removed by exact plan/apply. The unchanged Bit Crusher regression and shared Harmonic "
        "keyboard regression pass; docs/research, artifact, cleanup, checkpoint, JSON, and diff checks pass. "
        "No product DSP or latency changed; UI-14 remains open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    previous = [i for i, line in enumerate(lines) if " UI-14f118:" in line and line.startswith("- [x] ")]
    if len(previous) != 1 or any("UI-14f119:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected pre-UI-14f119 state")
    lines.insert(previous[0] + 1, completion_line() + "\n")
    replace_unique(
        lines, "- [ ] UI-14f still needs broader keyboard and screen-reader review.",
        F118_RESPONSE_TEXT, F119_RESPONSE_TEXT, "responsive/accessibility cursor",
    )
    replace_unique(
        lines, "- [ ] Continue the chain-first editor.",
        F118_CHAIN_TEXT, F119_CHAIN_TEXT, "chain-first editor cursor",
    )
    replace_unique(
        lines, "- [ ] Continue UI-14c chain-first editing:",
        F118_UI14C_TEXT, F119_UI14C_TEXT, "UI-14c cursor",
    )
    replace_marked_unique(
        lines, "Rework and review the browser/WASM interface flow by flow against the flagship crosswalk;",
        F118_PARENT_TEXT, F119_PARENT_TEXT, "open UI-14 parent",
    )
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [index for index, line in enumerate(lines) if line.startswith("| Edit the chain and parameters |")]
    if len(rows) != 1 or "UI-14f119" in lines[rows[0]]:
        raise ValueError("chain-editing crosswalk row is missing or already includes UI-14f119")
    evidence = (
        " UI-14f119 adds Bit Crusher exact-value keyboard entry after UI-14c25's layout review. At 320x700, "
        "390x844, and 1280x900, Bit depth changes 16→11 bits, Sample-rate divisor 1→7, and Wet mix 100→63%. "
        "Tab commits and Shift+Tab returns; visible focus, three 44px targets, compact action visibility, and "
        "responsive bounds pass while the same local Guitar-TECHS source/Worklet continues with finite, "
        "non-silent output. Captures were visually reviewed, marked -revied, and removed by exact plan/apply. "
        "This is project-authored browser evidence, not Fractal settings or sound parity."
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
        raise ValueError("freshly fetched Bit Crusher implementation must match upstream main")
    status_lines = git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    status_paths = {line.split(maxsplit=1)[1] for line in status_lines}
    expected_paths = {"make/research.mk", "scripts/record_ui14f119_bitcrusher_keyboard_checkpoint.py"}
    if status_paths != expected_paths or git("diff", "--cached", "--name-only"):
        raise ValueError(f"worktree must contain only the reviewed UI-14f119 checkpoint files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(
        len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research")
    )
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (583, 351, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    if F118_CHAIN_TEXT not in implementation_text or F119_CHAIN_TEXT in implementation_text:
        raise ValueError("implementation continuation cursors do not match UI-14f118")
    if F118_UI14C_TEXT not in implementation_text or F118_PARENT_TEXT not in implementation_text:
        raise ValueError("open chain editor or UI-14 parent does not match UI-14f118")
    validate_crosswalk(crosswalk_text)
    if "UI-14f118" not in crosswalk_text or "UI-14f119" in crosswalk_text:
        raise ValueError("flagship crosswalk does not match the expected pre-UI-14f119 state")
    return state, state_text, implementation_text, crosswalk_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f119")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f119 adds Bit Crusher exact-value keyboard and local-Play evidence after UI-14c25's layout review. "
        "The project-authored effect makes no Fractal settings or sound parity claim; the coarse browser percentage "
        "is not device evidence. The P0 UI-14 parent remains open."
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
        raise ValueError("serialized UI-14f119 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f119")
    if (
        state.get("previous_checkpoint_commit") != BASE_HEAD
        or state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE
    ):
        raise ValueError("checkpoint lineage or open UI-14 continuation is incorrect")
    if counts != (584, 352, 19):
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
        raise ValueError("published UI-14f119 closeout is not based on its test implementation commit")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    if "UI-14f119:" not in implementation or F119_CHAIN_TEXT not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f119")
    if "UI-14f119 adds Bit Crusher exact-value keyboard entry" not in crosswalk:
        raise ValueError("published flagship crosswalk is missing UI-14f119 evidence")
    validate_crosswalk(crosswalk)
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f119")
    print("Published UI-14f119 Bit Crusher browser review verified on synchronized main.")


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
        print("UI-14f119 Bit Crusher keyboard review checkpoint plan:")
        print("  Record three exact-value keyboard edits, responsive layout, compact actions, and local Play continuity")
        print("  Preserve UI-14c25 layout lineage, project-authored qualification, one-run browser metric, and manual/device gates")
        print("  research-state.json: completed 583 -> 584, active 351 -> 352, next research remains 19")
        return
    if mode == "test":
        if next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text:
            raise ValueError("UI-14f119 did not produce the expected documentation changes")
        if "UI-14f119:" not in next_implementation_text or "UI-14f119" not in next_crosswalk_text:
            raise ValueError("UI-14f119 evidence is missing from the checklist or crosswalk")
        print("UI-14f119 checklist, crosswalk, research counts, and JSON round-trip pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f119 Bit Crusher browser evidence; UI-14 remains open.")
        return
    raise SystemExit("Usage: record_ui14f119_bitcrusher_keyboard_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    raise SystemExit(main())
