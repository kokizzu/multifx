#!/usr/bin/env python3
"""Record the upper Mono Guitar Synth step-bank and Step 16 keyboard review."""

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
BASE_COMMIT = "97cde8724cafcae41402fe359ab1ec783b033675"
PREVIOUS_CHECKPOINT_COMMIT = "359346d5564acf08b26f8887bd1343ca2a8fb101"
PREVIOUS_NAME = "Flagship active-chain Mono Synth step-bank and value keyboard review — UI-14f80"
NAME = "Flagship active-chain Mono Synth upper step banks and Step 16 keyboard review — UI-14f81"
NEXT_FEATURE = (
    "UI-14f82: review keyboard value persistence and focus return across the 9–12 and 13–16 Mono Guitar Synth "
    "banks during local Guitar-TECHS playback at 320x700 and 800x900; keep quiet-host checks, the rejected Pedal "
    "Range request, and native-device/manual gates closed."
)
STATUS = (
    "At 320x700 and 800x900 with 16 active steps, trusted Chromium Tab reaches the 9–12 bank after two tabs "
    "from 1–4 and the 13–16 bank after three; Enter selects each. From bank 13–16, seven tabs reach the Step 16 "
    "range control through the intervening exact-value inputs. Twelve ArrowRight presses change Step 16 from "
    "0 to +12 semitones while local Guitar-TECHS playback remains active. Focus and controls stay visible below "
    "sticky navigation, and there is no horizontal page overflow."
)
KEYBOARD_EVIDENCE = (
    " UI-14f81 verifies both upper Mono Guitar Synth step banks and the last-step keyboard edit at 320x700 and "
    "800x900 during local Guitar-TECHS Play. With 16 active steps and neutralized step values, trusted Tab moves "
    "from bank 1–4 to 9–12 (two tabs) and 13–16 (three tabs); Enter selects each bank. From 13–16, seven Tabs "
    "pass the slider and exact-value controls for Steps 13–15 and reach Step 16; twelve ArrowRight presses change "
    "its value from 0 to +12 semitones and update the exact-value mirror. Both views keep the 44px page tab and "
    "61px phone / 90px tablet Step 16 row below the 63px sticky navigation, inside the viewport, with visible "
    "focus and no horizontal page overflow. The local processed chain remains Playing. Six reviewed captures were "
    "marked `-revied` and removed through exact reviewed-scratch plan/apply: 45,995 B SHA256 "
    "`3b953f0f9ba16666162f02625f97982082e6a4395f12465a96fcaddfbed53861`; 82,764 B SHA256 "
    "`352bdcec7d7acc175f1407e76c2c373191d14d5499d50cc49fbf3bf5af0cea9f`; 46,091 B SHA256 "
    "`43979f67622295b5419182a17eaeb284fc5b9c7a74d06334d8cb33a750ac05e6`; 82,911 B SHA256 "
    "`955cccf15657a63e85163c51df7a4936eee52d67576300383c1d6b55acae51fa`; 46,287 B SHA256 "
    "`7ab7b97b57e2276febf6a21e87f09359846ea2f30abd1bc11890e167bae5c17d`; and 83,207 B SHA256 "
    "`c0f4890f951983d459b5683ec3cf4abbc0c79217f2c0a29966581530c328378a`."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 14:42 (0:19) UI-14f81: `make -s web-test-ui14f81-monosynth-banks-review` and "
    "`make -s web-test-ui14f81-monosynth-step16-high-review` pass at 320x700 and 800x900. With 16 active "
    "steps, trusted Tab reaches and Enter selects banks 9–12 and 13–16. Seven Tabs from bank 13–16 reach Step 16 "
    "after the intervening exact-value fields; twelve ArrowRight presses change 0 to +12 semitones. Playback "
    "stays active, focus and controls remain visible, and neither page overflows horizontally. Six screenshots "
    "were inspected, marked `-revied`, and removed with exact plan/apply; hashes and sizes are in the crosswalk. "
    "`web-js-check`, artifact tests (3/3), reviewed-scratch tests (10/10), docs/research validation, JSON and "
    "`git diff --check` pass. Implementation and research closeout commits are verified on upstream `main` at "
    "0/0; no DSP changed."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Mono Synth upper step banks and Step 16 keyboard review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard editing and local audio rows; UI-14f81 continues the "
            "published Steps-bank review through 9–12 and 13–16 and tests a high Step 16 value."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 and 800x900 with muted browser output and the repository-local "
            "prerecorded Guitar-TECHS stereo DI through the browser audio path."
        ),
    },
    "feature": (
        "Review keyboard selection of the 9–12 and 13–16 banks and edit Step 16 from neutral to +12 semitones "
        "while local Guitar-TECHS playback continues."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f81-monosynth-banks-review` passes four HeadlessChrome runs for both upper "
            "banks at 320x700 and 800x900. `make -s web-test-ui14f81-monosynth-step16-high-review` passes two "
            "more: seven trusted Tabs reach Step 16 after the three preceding sliders and their exact-value "
            "inputs; twelve ArrowRight presses change the range from 0 to +12 and update its mirror. Every run "
            "confirms local processed-chain playback remains active."
        ),
        "visual_review": (
            "The six final captures were visually inspected. At 320x700, the page tab is y=70.5..114.5 and Step "
            "16 is y=496.5..557.5 (61px); at 800x900, the tab is y=71.3..115.3 and Step 16 is y=409.3..499.3 "
            "(90px). All clear the 63px sticky navigation. Document widths are 320px and 785px. Screenshot "
            "hashes, sizes, and exact cleanup are recorded in the crosswalk."
        ),
        "resources": (
            "The work changes only browser review harnesses and documentation; no production UI, DSP, effect "
            "algorithm, memory layout, callback work, or fixed latency changed. Browser self-test samples are "
            "coarse whole-chain host/browser measurements, not effect-specific attribution or target-device cost. "
            "One 320x700 run reported a 150% peak callback sample; that outlier is not a reliable device or "
            "per-effect estimate. Quiet-host and physical-device gates remain closed."
        ),
        "repository_checks": (
            "The bank and Step 16 browser targets pass; `web-js-check`, review-artifact tests (3/3), "
            "reviewed-scratch tests (10/10), `test-docs`, `research-verify`, JSON validation, and `git diff --check` "
            "pass. No screenshot or video is tracked."
        ),
        "publication": (
            "The bank/Step 16 browser harness and this crosswalk/research closeout are published in consecutive "
            "commits on the existing upstream primary branch."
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
    if "UI-14f81" in line:
        raise ValueError("crosswalk row already contains UI-14f81")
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
    previous = [index for index, line in enumerate(lines) if line.startswith("- [x] 2026-12-30 14:14 (0:29) UI-14f80:")]
    if len(previous) != 1 or any("UI-14f81" in line for line in lines):
        raise ValueError(f"expected one completed UI-14f80 item and no UI-14f81 item; found {len(previous)}")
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
        raise ValueError("fetch and synchronize the published UI-14f81 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (545, 313, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if "UI-14f80" not in crosswalk_text or "UI-14f81" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f80 state")
    if "UI-14f81" in implementation_text:
        raise ValueError("published implementation checklist already contains UI-14f81")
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
        " UI-14f81 reviews keyboard selection of banks 9–12 and 13–16, then edits Step 16 to +12 semitones "
        "during local playback at compact phone and tablet widths."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f81")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f80")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on browser flow review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 546), ("active_goal_checkpoints", 314)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f81 insertion")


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
        raise ValueError("published crosswalk or implementation checklist is missing UI-14f81 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f81 upper-bank and Step 16 keyboard review verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_COMMIT:
        verify_published()
        print("Published UI-14f81 closeout test is idempotent.")
        return
    base, base_text, base_crosswalk, base_implementation = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = update_crosswalk(base_crosswalk)
    implementation = update_implementation(base_implementation)
    if action == "plan":
        print("UI-14f81 closeout: completed 545 -> 546; active goal 313 -> 314; preserve 19 independent items.")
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
            raise ValueError("a source document changed outside the guarded UI-14f81 plan")
        print("UI-14f81 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f81 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f81 crosswalk, checklist, and research checkpoint.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f81_monosynth_upper_step_banks_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
