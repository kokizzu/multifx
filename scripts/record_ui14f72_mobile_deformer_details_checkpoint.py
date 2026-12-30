#!/usr/bin/env python3
"""Record mobile DeFormer run-details keyboard review evidence."""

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
BASE_COMMIT = "01951cefd29a1c1dc2e6a20f9e363c9fe94055c6"
PREVIOUS_CHECKPOINT_COMMIT = "f127d68fafbdeea8885537845987321033315ba9"
PREVIOUS_NAME = "Flagship phone DeFormer clear and re-separate review — UI-14f71"
NAME = "Flagship phone DeFormer run-details keyboard review — UI-14f72"
NEXT_FEATURE = (
    "UI-14: continue the next unreviewed browser/WASM flow against FLAGSHIP_EFFECT_COMPARISON.md, one flow at a "
    "time; keep real-model DeFormer quality/performance and native picker, OS screen-reader, physical output, "
    "and device checks manual or gated."
)
STATUS = (
    "At 390x844, trusted Chromium Enter opens the mobile DeFormer run-details disclosure and exposes the timing "
    "and memory summary without horizontal overflow. Space closes it while the same selected electric-guitar "
    "stem, 12-stem session, local processed-audio status, and A–B loop remain intact. This review uses the "
    "checked-in loopback stub and synthetic audio, not a real separation model."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f72 reviews the 390x844 mobile Run details disclosure with trusted Chromium key events: Enter opens "
    "the timing/RSS summary with visible focus, all text inside the viewport, and no horizontal page overflow; "
    "Space closes it while the selected Electric guitar stem, all 12 stem controls, processed-audio status, and "
    "enabled A–B loop remain unchanged. The expanded-state capture was visually reviewed, marked `-revied`, and "
    "removed through exact reviewed-scratch plan/apply (69,818 B, SHA256 "
    "`c12914ea45d0b180b034c51e654ce59ae16e848e5628fc4c8281197b19913bda`)."
)
VISUAL_ITEM = (
    "- [x] UI-14f72: `make -s UI14F72_REVIEW_BUILD= web-test-ui14f72-mobile-deformer-run-details-review` passes "
    "at 390x844. HeadlessChrome 151 uses trusted Enter/char/keyup input to open the collapsed Run details "
    "disclosure and trusted Space input to close it. The open view keeps timing/RSS text inside the viewport with "
    "no horizontal overflow and visible focus. Space preserves the same 12-stem list, selected Electric guitar "
    "stem, processed-audio status, detailed metrics, and enabled A–B loop. The local stub run reports 3 loop wraps "
    "and 217 finite, non-silent 128-frame blocks before the disclosure interaction; this is not real-model or "
    "physical-device performance. Its 69,818 B expanded-state screenshot was inspected, marked `-revied`, and "
    "removed by exact plan/apply (SHA256 `c12914ea45d0b180b034c51e654ce59ae16e848e5628fc4c8281197b19913bda`). "
    "The review used only a checked-in loopback stub and synthetic WAVs; no model or dependency was downloaded."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship mobile DeFormer run-details keyboard disclosure review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md responsive/accessibility, A/B practice-loop, and local audio rows; "
            "the optional DeFormer review uses the checked-in loopback stub."
        ),
        "runtime": (
            "HeadlessChrome 151 on Linux at 390x844, muted browser output, local stub service, and synthetic "
            "48 kHz mono WAVs produced by the browser test. No model checkpoint or dependency download."
        ),
    },
    "feature": (
        "Verify mobile Enter/Space activation and visible focus for the run-details disclosure while preserving "
        "the selected stem, session controls, playback status, run metrics, and active A–B loop."
    ),
    "verification": {
        "automated": (
            "`make -s UI14F72_REVIEW_BUILD= web-test-ui14f72-mobile-deformer-run-details-review` passes. Ten "
            "DeFormer adapter tests and five loopback-service tests pass. HeadlessChrome 151 opens the collapsed "
            "summary with trusted Enter/char/keyup and closes it with trusted Space keyDown/keyUp. The run's "
            "existing loop check observed three wraps across 217 finite, non-silent 128-frame blocks with zero "
            "source-ended events; the disclosure check preserves all 12 stems, the same selected stem, exact "
            "visible run/session text, and the active A–B loop."
        ),
        "visual_review": (
            "The expanded phone screenshot at 390x844 shows the timing/RSS measurements below the focused Run "
            "details summary, readable local-service/license guidance, and no horizontal overflow. The capture "
            "was 69,818 B (SHA256 c12914ea45d0b180b034c51e654ce59ae16e848e5628fc4c8281197b19913bda), inspected, "
            "marked `-revied`, and removed with exact reviewed-scratch plan/apply."
        ),
        "resources": (
            "Only browser-test interaction and assertions changed; production DSP, callback work, fixed latency, "
            "and playback memory are unchanged. The review reused the already successful WebAssembly bundle. "
            "Stub metrics are not real-model CPU/memory cost, physical-device timing, or human listening evidence."
        ),
        "repository_checks": (
            "The focused phone browser review and DeFormer adapter/service tests pass, as do `web-js-check`, "
            "review-artifact (3/3), reviewed-scratch (10/10), `test-docs`, `research-verify`, and `git diff --check`. "
            "No screenshot or video is tracked."
        ),
        "publication": (
            "The browser test and Make entry are published in `01951cefd29a1c1dc2e6a20f9e363c9fe94055c6`; "
            "this crosswalk and research closeout is published in the following primary-branch commit."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Real-model DeFormer quality, startup, CPU/memory use, and measured latency remain unknown because this review used only a local stub.",
        "Native file-picker, OS screen-reader speech, physical output/listening, and target-device behavior remain manual or gated.",
    ],
    "qualification": (
        "The test server is a stub that writes synthetic aligned stems. The keyboard review verifies the visible "
        "disclosure and preserved browser session state only; it does not validate real inference, model resource "
        "use, human listening, native picker behavior, or physical-device use."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship mobile DeFormer run-details keyboard disclosure review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f72" in line:
        raise ValueError("crosswalk row already contains UI-14f72")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("crosswalk row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    return append_row(text, "| Verify responsive and accessible interaction |", RESPONSIVE_EVIDENCE)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f72:")]
    if len(matches) != 1 or any(line.startswith("- [x] UI-14f72:") for line in lines):
        raise ValueError(f"expected one pending UI-14f72 item; found {len(matches)}")
    ending = "\n" if lines[matches[0]].endswith("\n") else ""
    lines[matches[0]] = VISUAL_ITEM + ending
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f72 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (536, 304, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if "UI-14f71" not in crosswalk_text or "UI-14f72" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f71 state")
    if "UI-14f71" not in implementation_text or implementation_text.count("- [ ] UI-14f72:") != 1:
        raise ValueError("published implementation checklist is not at the expected UI-14f72 pending state")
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
        " UI-14f72 verifies mobile Enter/Space disclosure keys while the visible 12-stem selection and "
        "stub-backed A–B playback state remain unchanged; real-model and manual/device checks stay open."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f72")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f71")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on the browser review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 537), ("active_goal_checkpoints", 305)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f72 insertion")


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
    if RESPONSIVE_EVIDENCE not in crosswalk or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk/checklist is missing UI-14f72 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f72 mobile DeFormer keyboard disclosure evidence verified on synchronized main.")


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
        print("UI-14f72 closeout: completed 536 -> 537; active goal 304 -> 305; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    current = (
        STATE_PATH.read_text(encoding="utf-8"),
        CROSSWALK_PATH.read_text(encoding="utf-8"),
        IMPLEMENTATION_PATH.read_text(encoding="utf-8"),
    )
    planned = (state_text, crosswalk, implementation)
    base_current = (base_text, base_crosswalk, base_implementation)
    if action == "test":
        verify_state(expected)
        if current not in (base_current, planned):
            raise ValueError("a source document changed outside the guarded UI-14f72 plan")
        print("UI-14f72 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != base_current:
        if current == planned:
            print("UI-14f72 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f72 crosswalk, checklist, and research checkpoint atomically per file.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f72_mobile_deformer_details_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
