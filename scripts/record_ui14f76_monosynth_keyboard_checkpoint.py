#!/usr/bin/env python3
"""Record the active-chain Four-op FM keyboard review checkpoint."""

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
BASE_COMMIT = "b4cb676cafd1a37e53ba8687bce523e438b98620"
PREVIOUS_CHECKPOINT_COMMIT = "8b6c62384dc1c30b8c26dab81dfb37a14f582353"
PREVIOUS_NAME = "Flagship phone DeFormer runtime startup recovery review — UI-14f75"
NAME = "Flagship active-chain Four-op FM keyboard edit review — UI-14f76"
NEXT_FEATURE = (
    "UI-14c: continue the remaining active-chain editor review with another distinct legacy control flow; keep "
    "the previously rejected Pedal Range request, quiet-host checks, and native-device/manual gates closed."
)
STATUS = (
    "At 390x844 and 1280x900, the active Mono Guitar Synth Four-op FM editor accepts keyboard focus from its "
    "expanded disclosure while local Guitar-TECHS playback is active. Tab reaches FM index and ArrowRight changes "
    "1.50x to 1.55x; the exact-value mirror updates, visible focus remains in the viewport, and playback status "
    "continues without page overflow."
)
KEYBOARD_EVIDENCE = (
    " UI-14f76 verifies live-chain Four-op FM keyboard editing at 390x844 and 1280x900 with the local "
    "Guitar-TECHS source playing. Trusted Chromium Tab from the expanded disclosure summary reaches FM index; "
    "ArrowRight changes 1.50x to 1.55x and the exact-value mirror updates. Both views retain visible focus, keep "
    "the 61px/90px control row below sticky navigation and inside the viewport, and have no horizontal page "
    "overflow. The post-capture status remains Playing processed chain. Fresh screenshots were inspected, marked "
    "`-revied`, and removed through exact reviewed-scratch plan/apply: 54,164 B (SHA256 "
    "`8212741bafd4007f28d06f3570151bb172567ecf07f2bf5bcf0518b32bd0dc9a`) and 106,656 B (SHA256 "
    "`646ab5e9c05c0b72763ce0750d31d9e14518e6e8f23e3c0496631a1ece7515bf`)."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 13:04 (0:14) UI-14f76: `make -s web-test-ui14f76-monosynth-keyboard-review` passes at "
    "390x844 and 1280x900. The existing Mono Guitar Synth v3 browser regression also completes its Save/Open "
    "flow after its test-local Presets link/disclosure references were declared in scope. With Four-op FM active, "
    "trusted Chromium Tab moves from the expanded disclosure summary through Operator routing to FM index; "
    "ArrowRight edits 1.50x to 1.55x and updates its exact-value mirror. The same local Guitar-TECHS playback "
    "remains active; focus is visible, the control row is 61px/90px high and below sticky navigation, and the "
    "page has no horizontal overflow. Both fresh screenshots were inspected, marked `-revied`, and removed "
    "through exact reviewed-scratch plan/apply (54,164 B, SHA256 "
    "`8212741bafd4007f28d06f3570151bb172567ecf07f2bf5bcf0518b32bd0dc9a`; 106,656 B, SHA256 "
    "`646ab5e9c05c0b72763ce0750d31d9e14518e6e8f23e3c0496631a1ece7515bf`). No effect or production DSP change."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Four-op FM keyboard edit review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-editing, selected-chain editor, and local audio rows; "
            "UI-14f76 adds a distinct live active-chain Four-op FM control interaction."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 390x844 and 1280x900, with muted browser output and the repository-local "
            "Guitar-TECHS stereo DI fixture through the browser audio path."
        ),
    },
    "feature": (
        "Review keyboard focus and live editing of the active-chain Mono Guitar Synth v3 Four-op FM index while "
        "the local prerecorded guitar source is playing."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f76-monosynth-keyboard-review` passes at 390x844 and 1280x900. The existing "
            "Mono Guitar Synth test validates default and Four-op FM controls, the schema-v13 local Save/Open "
            "copy, and explicit Apply. The focused review then starts normal Play, sends trusted Tab events from "
            "the open Four-op FM disclosure summary, reaches FM index, and sends one ArrowRight. At both sizes "
            "the slider value and exact-value mirror change from 1.50x to 1.55x while status remains Playing "
            "processed chain and keyboard focus remains visible."
        ),
        "visual_review": (
            "At 390x844, the routing selector and FM index/slider/value are readable below the 63px sticky nav; "
            "the focused control row is 61px high and the document is 390px wide. At 1280x900, the focused "
            "control row is 90px high, the document is 1265px wide, and the editor fits without horizontal "
            "overflow. The 54,164 B and 106,656 B screenshots were visually inspected, marked `-revied`, and "
            "removed through exact reviewed-scratch plan/apply; SHA256 values are recorded in the crosswalk."
        ),
        "resources": (
            "No effect, algorithm, memory layout, callback work, or fixed latency changed. The existing browser "
            "selftest reports coarse whole-callback samples (4.88% average/37.5% peak at phone width and "
            "3.52% average/37.5% peak at desktop width); these are host/browser measurements, not FM-specific "
            "DSP attribution or target-device estimates. No model or dependency was downloaded."
        ),
        "repository_checks": (
            "The focused two-viewport browser review, `web-js-check`, review-artifact tests (3/3), reviewed-scratch "
            "tests (10/10), `test-docs`, `research-verify`, JSON validation, and `git diff --check` pass. No "
            "screenshot or video is tracked."
        ),
        "publication": (
            "The test-local Save/Open scoping repair and keyboard-review target are published in "
            "`b4cb676cafd1a37e53ba8687bce523e438b98620`; this crosswalk and research closeout is a following "
            "primary-branch commit."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Native physical-keyboard and OS screen-reader speech, human listening, and physical-device timing remain manual or gated.",
    ],
    "qualification": (
        "This is a browser keyboard and layout review of the project-authored active-chain FM controls. It does not "
        "claim ASD.4OP hardware/UI parity, chord tracking, physical keyboard or screen-reader acceptance, human "
        "listening, or target-device DSP performance."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Four-op FM keyboard edit review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f76" in line:
        raise ValueError("crosswalk row already contains UI-14f76")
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
    previous = [index for index, line in enumerate(lines) if line.startswith("- [x] 2026-12-30 12:25 (0:22) UI-14f75:")]
    if len(previous) != 1 or any("UI-14f76" in line for line in lines):
        raise ValueError(f"expected one completed UI-14f75 item and no UI-14f76 item; found {len(previous)}")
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
        raise ValueError("fetch and synchronize the published UI-14f76 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (540, 308, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if "UI-14f75" not in crosswalk_text or "UI-14f76" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f75 state")
    if "UI-14f76" in implementation_text:
        raise ValueError("published implementation checklist already contains UI-14f76")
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
        " UI-14f76 reviews the active-chain Four-op FM index with real Chromium keyboard input while local guitar "
        "playback remains active at mobile and desktop viewport widths."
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
        raise ValueError("serialized checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f76")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f75")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on browser chain-editor review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 541), ("active_goal_checkpoints", 309)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f76 insertion")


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
        raise ValueError("published crosswalk or implementation checklist is missing UI-14f76 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f76 Four-op FM keyboard review verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    base, base_text, base_crosswalk, base_implementation = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = update_crosswalk(base_crosswalk)
    implementation = update_implementation(base_implementation)
    if action == "plan":
        print("UI-14f76 closeout: completed 540 -> 541; active goal 308 -> 309; preserve 19 independent items.")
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
            raise ValueError("a source document changed outside the guarded UI-14f76 plan")
        print("UI-14f76 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f76 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f76 crosswalk, checklist, and research checkpoint atomically per file.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f76_monosynth_keyboard_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
