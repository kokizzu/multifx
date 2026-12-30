#!/usr/bin/env python3
"""Record the upper Mono Guitar Synth bank persistence and focus review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "8c81f0e9d8461aa430ecaf797263c3e32d557ba3"
PREVIOUS_CHECKPOINT_COMMIT = "23d6c111a31ff8b7aa05815c8f5c8d8c09b042f0"
PREVIOUS_NAME = "Flagship active-chain Mono Synth upper step banks and Step 16 keyboard review — UI-14f81"
NAME = "Flagship active-chain Mono Synth bank persistence and keyboard return review — UI-14f82"
NEXT_FEATURE = (
    "UI-14f83: review changing the active Mono Guitar Synth step count down from 16 and back, including upper-bank "
    "availability and retained values during local Guitar-TECHS playback at 320x700 and 800x900; keep quiet-host, "
    "rejected Pedal Range, and native-device/manual gates closed."
)
STATUS = (
    "At 320x700 and 800x900, trusted Chromium Tab/Enter selects banks 9–12 and 13–16 during local Guitar-TECHS "
    "Play. Trusted Tab/Enter and Shift+Tab/Enter visit the adjacent upper bank and return to the selected bank. "
    "Step 9 remains +7 semitones and Step 13 remains -5 semitones with both output mirrors intact; focus returns "
    "visibly to the selected bank and playback remains active. The bank controls and edited step row stay below "
    "sticky navigation and inside the viewport, with no horizontal document overflow."
)
KEYBOARD_EVIDENCE = (
    " UI-14f82 verifies value persistence and keyboard focus return across Mono Guitar Synth upper step banks at "
    "320x700 and 800x900 during local Guitar-TECHS Play. Trusted Tab/Enter selects bank 9–12 or 13–16; a trusted "
    "Tab/Shift+Tab and Enter sequence switches to the adjacent upper bank and back. Step 9 remains +7 and Step 13 "
    "remains -5 semitones with the displayed value mirrors unchanged, the original bank selected, and visible "
    "keyboard focus restored. The same local chain remains Playing. Bank buttons are 44px; the Step 9/13 row is "
    "61px on phone and 90px on tablet. Both clear the 63px sticky navigation and have no horizontal document "
    "overflow (320px phone, 785px tablet). Four screenshots were inspected, marked `-revied`, and removed through "
    "exact reviewed-scratch plan/apply: 45,785 B SHA256 `ad42fc55ea21c5b8e8118f0739b3de3500e372f90f722cf81b83a8b8c7f5d194`; "
    "82,596 B SHA256 `4cda2f868ef808dea19e6e43394ce426510fdd62e7d60f8e05b5810e1ca8d56b`; 46,006 B SHA256 "
    "`5179e5767e6c1f7fb15b8c82734b56d39bb88770089eb3c1767218abecb37bf9`; and 82,855 B SHA256 "
    "`714f477538afe4a8770dbe0e6b3fc4ad532b2ea22273aaf8ed2e8df8872eb2e5`. The clipped trailing A–B loop label "
    "at the initial 320px horizontal navigation offset remains the previously reviewed scrollable-nav behavior; "
    "UI-14f58 separately verifies reaching and revealing that link."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 15:14 (0:32) UI-14f82: `make -s web-test-ui14f82-monosynth-bank-persistence-review` "
    "passes four HeadlessChrome runs at 320x700 and 800x900. Trusted Tab/Enter chooses each upper bank; trusted "
    "Tab/Shift+Tab and Enter traverse to the neighboring upper bank and return. Step 9 (+7) and Step 13 (-5), "
    "their mirrors, active playback, and visible focus remain correct. Four screenshots were visually inspected, "
    "marked `-revied`, and removed with exact plan/apply; hashes and sizes are in the crosswalk. `web-js-check`, "
    "artifact/scratch tests, docs/research checks, JSON and `git diff --check` pass. Harness commits are published "
    "on upstream `main`; no production UI or DSP changed."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Mono Synth bank persistence and keyboard return review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard editing and local audio rows; UI-14f82 extends the published "
            "upper-bank review with an adjacent-bank keyboard round trip and retained step-value checks."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 and 800x900 with muted browser output and the repository-local "
            "prerecorded Guitar-TECHS stereo DI through the browser audio path."
        ),
    },
    "feature": (
        "Review keyboard selection, step-value persistence, and focus return between Mono Guitar Synth banks "
        "9–12 and 13–16 while local prerecorded guitar playback continues."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f82-monosynth-bank-persistence-review` passes four HeadlessChrome runs: both "
            "upper banks at 320x700 and 800x900. Trusted Tab/Enter selects the starting bank; trusted Tab or "
            "Shift+Tab plus Enter switches to its neighboring upper bank, then returns. The browser records the "
            "selected-bank history and asserts the final focus-visible target, 44px bank control, in-viewport step "
            "row, and no horizontal overflow. Step 9 (+7), Step 13 (-5), and both exact-value outputs persist; "
            "the same local processed-chain Play state remains active."
        ),
        "visual_review": (
            "All four final screenshots were inspected. At 320x700, the bank row is y=246..291 and the Step 9/13 "
            "control row is y=301.5..362.5 (61px), below navigation at y=63. At 800x900, the bank row is y=257..302 "
            "and the Step 9/13 row is y=313.3..403.3 (90px), below navigation at y=63. Document widths are 320px "
            "and 785px. Exact artifact sizes and SHA256 values are recorded in the crosswalk."
        ),
        "resources": (
            "The final four-viewport browser target took 24.1 seconds on 2026-12-30. Two early trusted-key harness "
            "iterations stopped after 6.2 and 5.8 seconds due to a missing review-parameter pass-through and a "
            "whitespace-sensitive expected-history assertion; both harness defects were corrected before the "
            "passing run. Browser whole-callback samples are coarse host/browser timings, not incremental Mono "
            "Synth DSP measurements or target-device estimates. No production UI, DSP, effect algorithm, memory "
            "layout, callback work, or fixed latency changed. Quiet-host and device gates remain closed."
        ),
        "repository_checks": (
            "The four-view browser review and `web-js-check` pass. Review-artifact tests pass 3/3 and "
            "reviewed-scratch tests pass 10/10; `test-docs`, `research-verify`, JSON validation, and "
            "`git diff --check` pass. No screenshot or video is tracked."
        ),
        "publication": (
            "Implementation/test commits  a1977914283a3fddf67fb315349824fd85131441 and "
            "8c81f0e9d8461aa430ecaf797263c3e32d557ba3 are published; the crosswalk and research closeout is "
            "published in a following commit on the existing upstream primary branch."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Native physical keyboard and OS screen-reader speech, human listening, and physical-device timing remain manual or gated.",
    ],
    "qualification": (
        "This is browser keyboard and responsive-layout evidence for the project-authored Mono Guitar Synth "
        "editor. It does not establish physical keyboard or screen-reader acceptance, human listening, hardware/UI "
        "parity, or target-device DSP performance."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f82" in line:
        raise ValueError("crosswalk row already contains UI-14f82")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("crosswalk row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    return append_row(text, "| Keyboard editing of numeric parameters |", KEYBOARD_EVIDENCE)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    previous = [index for index, line in enumerate(lines) if line.startswith("- [x] 2026-12-30 14:42 (0:19) UI-14f81:")]
    if len(previous) != 1 or any("UI-14f82" in line for line in lines):
        raise ValueError(f"expected one completed UI-14f81 item and no UI-14f82 item; found {len(previous)}")
    ending = "\n" if lines[previous[0]].endswith("\n") else ""
    lines.insert(previous[0] + 1, VISUAL_ITEM + ending)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f82 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (546, 314, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if "UI-14f81" not in crosswalk_text or "UI-14f82" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f81 state")
    if "UI-14f81" not in implementation_text or "UI-14f82" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f81 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        result[key].insert(0, copy.deepcopy(RECORD))
    if len(result["next_research"]) != 19:
        raise ValueError("independent research queue changed")
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = PREVIOUS_CHECKPOINT_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f82 verifies the 9–12 and 13–16 Mono Guitar Synth bank value mirrors and keyboard focus return "
        "during local Guitar-TECHS playback at compact phone and tablet widths."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in (
        "previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint",
        "latest_audit", "continuation_cursor", "updated",
    ):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("serialized checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f82")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f81")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on browser flow review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 547), ("active_goal_checkpoints", 315)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f82 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    if KEYBOARD_EVIDENCE not in crosswalk or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk or implementation checklist is missing UI-14f82 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f82 bank persistence and trusted keyboard return review verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_COMMIT:
        verify_published()
        print("Published UI-14f82 closeout test is idempotent.")
        return
    base, base_text, base_crosswalk, base_implementation = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = update_crosswalk(base_crosswalk)
    implementation = update_implementation(base_implementation)
    if action == "plan":
        print("UI-14f82 closeout: completed 546 -> 547; active goal 314 -> 315; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    current = (
        STATE_PATH.read_text(encoding="utf-8"),
        CROSSWALK_PATH.read_text(encoding="utf-8"),
        IMPLEMENTATION_PATH.read_text(encoding="utf-8"),
    )
    planned = (state_text, crosswalk, implementation)
    published = (base_text, base_crosswalk, base_implementation)
    if action == "test":
        verify_state(expected)
        if current not in (published, planned):
            raise ValueError("a source document changed outside the guarded UI-14f82 plan")
        print("UI-14f82 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f82 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f82 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f82_monosynth_bank_persistence_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
