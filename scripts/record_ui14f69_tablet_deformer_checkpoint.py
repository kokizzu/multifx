#!/usr/bin/env python3
"""Record the tablet browser DeFormer isolation/practice review."""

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
BASE_COMMIT = "208573b1d8f2a7080c057d6734a532c2912f19ab"
PREVIOUS_NAME = "Flagship tablet A/B practice-loop review — UI-14f68"
NAME = "Flagship tablet DeFormer isolation and practice review — UI-14f69"
NEXT_FEATURE = (
    "UI-14: continue the next unreviewed browser/WASM flow against the flagship crosswalk; real-model DeFormer "
    "quality/performance, native file-picker, screen-reader, physical output/listening, and device checks remain "
    "manual or gated."
)
STATUS = (
    "At 800x900, the stub-backed local DeFormer browser flow exposes all 12 aligned stems, marks the playing "
    "electric-guitar stem as selected, and loads it through the existing local playback Worklet. Its A–B loop "
    "crosses three wraps with 201 finite, non-silent 128-frame blocks and no page overflow. No model or dependency "
    "was downloaded."
)
ISOLATION_EVIDENCE = (
    " UI-14f69 reviews optional local instrument isolation at 800x900. With the checked-in stub service, the "
    "selected local song yields 12 aligned stems; Electric guitar is visibly selected and announced as the one "
    "pressed stem, then loads through the existing local Play/Worklet chain. The local-only explanation and "
    "DeFormer license note remain visible. No model or dependency is downloaded. Real-model quality and timing "
    "are not established."
)
PRACTICE_EVIDENCE = (
    " UI-14f69 plays the isolated Electric guitar stem in the existing local chain and marks an A–B phrase. "
    "HeadlessChrome observes three wraps and 201 finite, non-silent 128-frame output blocks with the same source "
    "and Worklet; this validates browser flow continuity, not human listening or real DeFormer separation quality."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f69 reviews the expanded DeFormer panel at tablet 800x900: all 12 stem buttons, the selected Electric "
    "guitar state, local-service explanation, and license note are readable without horizontal overflow. Each stem "
    "button and both session controls are at least 44px high. The 156,802 B screenshot was inspected, marked "
    "`-revied`, and removed through exact reviewed-scratch plan/apply (SHA256 "
    "`3126e935cb277b1cde08b47e0575390c32f3390e06f30aad149347d86f6490a2`)."
)
VISUAL_ITEM = (
    "- [x] UI-14f69: `make -s web-test-ui14f69-tablet-deformer-practice-review` passes at 800x900. The "
    "stub-backed local loopback flow returns all 12 aligned stems at 48 kHz; Play Electric guitar updates the "
    "single `aria-pressed` stem state and uses the existing source and Worklet. The A–B phrase loops three times "
    "through 201 checked 128-frame blocks with zero silent/invalid blocks (minimum output peak 0.06864); no model "
    "or dependency was downloaded. Stem and session controls are 44px high; the screenshot shows local-service "
    "and license notes without horizontal spill. The fresh 156,802 B screenshot was visually inspected, marked "
    "`-revied`, and removed with exact reviewed-scratch plan/apply (SHA256 "
    "`3126e935cb277b1cde08b47e0575390c32f3390e06f30aad149347d86f6490a2`). The review exposes the existing "
    "stub flow only; real-model quality/latency, native picker, physical output/listening, OS screen-reader, and "
    "device behavior remain unverified."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser DeFormer instrument isolation and practice review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md local audio, A/B practice-loop, and responsive/accessibility rows; "
            "optional DeFormer flow uses its checked-in local loopback stub for browser acceptance."
        ),
        "runtime": (
            "HeadlessChrome 151 on Linux at 800x900, muted output, local stub service, synthetic 48 kHz mono WAV "
            "created in the browser test. No model checkpoint or dependency download."
        ),
    },
    "feature": (
        "Review the optional DeFormer stem-isolation and A–B practice flow, tablet layout, active-stem feedback, "
        "touch targets, local-only explanation, and continuous browser playback."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f69-tablet-deformer-practice-review` passes with the web build. Ten adapter and "
            "five loopback service tests pass; Chromium receives 12 aligned stems, isolates Electric guitar, and "
            "plays three A–B wraps through the same source/Worklet. It checks 201 128-frame blocks with zero "
            "silent/invalid blocks and minimum output peak 0.0686416626."
        ),
        "visual_review": (
            "At 800x900, the expanded panel shows all 12 stems, selected Electric guitar feedback, local service "
            "privacy wording, and the DeFormer license note; the page has no horizontal overflow and controls are "
            "at least 44px high. The 156,802 B capture was visually inspected, marked `-revied`, and removed by "
            "exact reviewed-scratch plan/apply (SHA256 "
            "`3126e935cb277b1cde08b47e0575390c32f3390e06f30aad149347d86f6490a2`)."
        ),
        "resources": (
            "No model or dependency was downloaded or run. Changes add active-stem accessible feedback, restore "
            "44px stem hit targets, and add browser review assertions; DSP, effect state, audio memory, callback "
            "work, and fixed playback latency do not change. Muted browser output does not establish human listening."
        ),
        "repository_checks": (
            "The tablet browser target, `web-js-check`, `test-docs`, `research-verify`, JSON parsing, and "
            "`git diff --check` pass."
        ),
        "publication": "The tablet DeFormer browser review and closeout are published on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Real-model DeFormer separation quality, model startup, CPU/memory cost, and measured latency remain unverified; this browser flow used only a stub.",
        "Native file-picker, screen-reader speech, physical output/listening, and target-device behavior remain manual or gated.",
    ],
    "qualification": (
        "The service is a local loopback stub in this test; there is no real model inference, remote upload, human "
        "listening, native picker, or physical-device performance result. The test verifies the browser interaction "
        "and processed-chain continuity only."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser DeFormer instrument isolation and practice review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f69" in line:
        raise ValueError("crosswalk row already contains UI-14f69")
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
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f68:")]
    if len(matches) != 1 or any("UI-14f69:" in line for line in lines):
        raise ValueError(f"expected one UI-14f68 entry and no UI-14f69; found {len(matches)}")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f68 checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (533, 301, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if "UI-14f68" not in crosswalk_text or "UI-14f69" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f68 state")
    if "UI-14f68" not in implementation_text or "UI-14f69" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f68 state")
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
    result["previous_checkpoint_commit"] = BASE_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += " UI-14f69 adds tablet DeFormer-stub isolation, selected-stem, and A–B browser evidence; real-model quality/performance and manual/device checks remain open."
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in ("previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit", "continuation_cursor", "updated"):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("serialized checkpoint differs from expected state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f69")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f68")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on the browser review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 534), ("active_goal_checkpoints", 302)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f69 insertion")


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
    if any(evidence not in crosswalk for evidence in (ISOLATION_EVIDENCE, PRACTICE_EVIDENCE, RESPONSIVE_EVIDENCE)) or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk/checklist is missing UI-14f69 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f69 tablet DeFormer isolation/practice evidence verified on synchronized main.")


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
        print("UI-14f69 closeout: completed 533 -> 534; active goal 301 -> 302; preserve 19 independent items.")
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
            raise ValueError("a source document changed outside the guarded UI-14f69 plan")
        print("UI-14f69 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != base_current:
        if current == planned:
            print("UI-14f69 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f69 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f69_tablet_deformer_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
