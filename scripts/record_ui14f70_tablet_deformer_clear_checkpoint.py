#!/usr/bin/env python3
"""Record the tablet browser DeFormer clear/re-separate review."""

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
BASE_COMMIT = "02b4502f608f4140779078438b9aeaeec19ed46e"
PREVIOUS_CHECKPOINT_COMMIT = "f140ecb5f3b4b9a679030c7d25800111d3a98014"
PREVIOUS_NAME = "Flagship tablet DeFormer isolation and practice review — UI-14f69"
NAME = "Flagship tablet DeFormer clear and re-separate review — UI-14f70"
NEXT_FEATURE = (
    "UI-14: continue the next unreviewed browser/WASM flow against the flagship crosswalk; real-model DeFormer "
    "quality/performance and native picker, screen-reader, physical output/listening, and device checks remain "
    "manual or gated."
)
STATUS = (
    "At tablet 800x900, the checked-in local DeFormer stub verifies Clear stems removes the session while current "
    "isolated playback continues through the same source and Worklet. Selecting a second local source stops the "
    "old stem and resets its A–B loop, stem selection, and session; re-separation returns 12 fresh unselected "
    "stems. The earlier A–B run crosses three wraps with 220 finite, non-silent 128-frame blocks. No model or "
    "dependency is downloaded."
)
PRACTICE_EVIDENCE = (
    " UI-14f70 clears an isolated stem session while its A–B loop is playing: the session and stem buttons are "
    "removed, Clear disables, and the same source/Worklet continues without a source-ended event. Choosing a "
    "second local song then stops the old stem and resets the old loop, stem selection, and session; the new "
    "song separates into 12 unselected stems. Before Clear, the A–B loop crosses three wraps with 220 finite, "
    "non-silent 128-frame blocks. This is a checked-in stub flow, not human listening or real separation quality."
)
ISOLATION_EVIDENCE = (
    " UI-14f70 tests session lifecycle after local-source replacement. Clear stems removes the prior session but "
    "keeps its current playback running; choosing a new local file stops that stem and resets the loop and stem "
    "selection before separation. The stub returns 12 aligned stems for the new source with none selected. No "
    "model or dependency download occurs, and the test does not establish real-model quality or performance."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f70 reviews the fresh-session state at tablet 800x900. The DeFormer accordion heading sits below the "
    "sticky workspace navigation; both session actions and all 12 stem buttons fit within the viewport, meet "
    "44px minimum height, and produce no horizontal page overflow. The local-only and license notes remain "
    "visible. The 150,716 B screenshot was visually inspected, marked `-revied`, and removed through exact "
    "reviewed-scratch plan/apply (SHA256 `29347e18048fbefc51f63b1dd95122fef6fce439533d814ee28d4689564542c7`)."
)
VISUAL_ITEM = (
    "- [x] UI-14f70: `make -s web-test-ui14f70-tablet-deformer-clear-review` passes at tablet 800x900. The "
    "checked-in stub browser test clears a playing isolated stem session without stopping the same source or "
    "Worklet; Clear disables and Separate remains enabled. Selecting `local-practice-song-2.wav` stops the old "
    "stem, resets the old A–B loop and selection, and re-separation returns 12 fresh unselected stems. The prior "
    "loop crossed three wraps through 220 finite, non-silent 128-frame blocks with zero source-ended events. "
    "The accordion heading clears sticky navigation; both session actions and all 12 stems are at least 44px high "
    "and inside the 800px viewport, with no horizontal overflow. The 150,716 B screenshot was inspected, marked "
    "`-revied`, and removed by exact reviewed-scratch plan/apply (SHA256 "
    "`29347e18048fbefc51f63b1dd95122fef6fce439533d814ee28d4689564542c7`). Only a local loopback stub and "
    "synthetic mono WAVs were used; no model/dependency was downloaded and no real-model performance or human "
    "listening was measured."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser DeFormer session clear and re-separate review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md local audio, A/B practice-loop, and responsive/accessibility rows; "
            "the optional DeFormer flow uses its checked-in loopback stub for browser acceptance."
        ),
        "runtime": (
            "HeadlessChrome 151 on Linux at 800x900, muted output, local stub service, synthetic 48 kHz mono WAV "
            "created in the browser test. No model checkpoint or dependency download."
        ),
    },
    "feature": (
        "Review DeFormer Clear while an isolated stem and A–B loop are playing, source-change reset, re-separation, "
        "tablet control visibility, target sizes, and the sticky-navigation boundary."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f70-tablet-deformer-clear-review` passes after rebuilding the WebAssembly bundle. "
            "The DeFormer adapter and loopback-service tests pass. HeadlessChrome checks session removal, Clear and "
            "Separate enabled states, playback/source/Worklet continuity through Clear, fresh-source stop and reset, "
            "and a new 12-stem unselected session. The original A–B loop crosses three wraps with 220 checked "
            "128-frame blocks, zero silent/invalid blocks, and zero source-ended events during the loop. The review "
            "asserts the heading clears sticky navigation, 14 actions meet 44px minimums and fit the viewport, and "
            "document width does not overflow. `make -s web-js-check` passes."
        ),
        "visual_review": (
            "At 800x900, the expanded DeFormer summary is fully below sticky navigation, both session actions and "
            "all 12 stem buttons are visible, and local-service and license notes remain readable. The 150,716 B "
            "capture was inspected, marked `-revied`, and removed with exact reviewed-scratch plan/apply (SHA256 "
            "`29347e18048fbefc51f63b1dd95122fef6fce439533d814ee28d4689564542c7`)."
        ),
        "resources": (
            "Only a local stub service and synthetic mono WAVs were used; no model or dependency was downloaded or "
            "run. This review adds browser test coverage and a reusable capture target only; it does not change DSP, "
            "effect state, playback memory, callback work, or fixed latency. Stub timings do not establish model "
            "CPU/memory cost or real separation quality. Muted output does not establish human listening."
        ),
        "repository_checks": (
            "The tablet browser build/review target, DeFormer adapter/service/browser tests, `web-js-check`, "
            "`test-docs`, `research-verify`, JSON parsing, artifact tests, and `git diff --check` pass."
        ),
        "publication": (
            "The browser review implementation is published at `02b4502f608f4140779078438b9aeaeec19ed46e`; "
            "this crosswalk and research closeout is published in the following primary-branch commit."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Real-model DeFormer quality, startup, CPU/memory use, and measured latency remain unknown because this review used only a local stub.",
        "Native file-picker, OS screen-reader speech, physical output/listening, and target-device behavior remain manual or gated.",
    ],
    "qualification": (
        "The local service is a stub that writes synthetic aligned stems. The browser review establishes session "
        "lifecycle, accessible controls, and existing-chain continuity only; it does not validate real-model "
        "inference, model performance, human listening, native picker behavior, or physical-device use."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser DeFormer session lifecycle and responsive review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f70" in line:
        raise ValueError("crosswalk row already contains UI-14f70")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("crosswalk row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_row(text, "| A/B practice-loop marking and playback |", PRACTICE_EVIDENCE)
    text = append_row(text, "| Open, choose local audio, configure output, and Play |", ISOLATION_EVIDENCE)
    return append_row(text, "| Verify responsive and accessible interaction |", RESPONSIVE_EVIDENCE)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f69:")]
    if len(matches) != 1 or any("UI-14f70:" in line for line in lines):
        raise ValueError(f"expected one UI-14f69 entry and no UI-14f70; found {len(matches)}")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f70 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (534, 302, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if "UI-14f69" not in crosswalk_text or "UI-14f70" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f69 state")
    if "UI-14f69" not in implementation_text or "UI-14f70" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f69 state")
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
        " UI-14f70 verifies DeFormer clear-during-playback, fresh-source loop/selection reset, and "
        "12-stem re-separation in the local stub browser flow; real-model quality/performance and "
        "manual/device checks remain open."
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
        raise ValueError("serialized checkpoint differs from expected state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f70")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f69")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on the browser review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 535), ("active_goal_checkpoints", 303)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f70 insertion")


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
    if any(evidence not in crosswalk for evidence in (PRACTICE_EVIDENCE, ISOLATION_EVIDENCE, RESPONSIVE_EVIDENCE)) or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk/checklist is missing UI-14f70 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f70 tablet DeFormer clear/re-separate evidence verified on synchronized main.")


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
        print("UI-14f70 closeout: completed 534 -> 535; active goal 302 -> 303; preserve 19 independent items.")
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
            raise ValueError("a source document changed outside the guarded UI-14f70 plan")
        print("UI-14f70 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != base_current:
        if current == planned:
            print("UI-14f70 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f70 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f70_tablet_deformer_clear_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
