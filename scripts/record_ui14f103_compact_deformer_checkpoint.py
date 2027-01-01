#!/usr/bin/env python3
"""Record the compact DeFormer stem-selection browser review."""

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
DATE = "2027-01-01"
BASE_HEAD = "e0e4aea142ed0a90b042c7db71da3b8119e8502a"
PREVIOUS_NAME = "Flagship compact A/B practice-loop review — UI-14f102"
NAME = "Flagship compact DeFormer stem-selection review — UI-14f103"
NEXT_FEATURE = (
    "UI-14f104: review the compact browser fallback/retry path when the optional local DeFormer service is absent or fails. "
    "Use only the local stub, inspect fresh 320x700 evidence, and keep model download, real inference, screen-reader speech, "
    "physical output/listening, and device timing gated."
)

STATUS = (
    "At 320x700, the optional DeFormer session summary and controls remain readable with no horizontal page overflow. "
    "Twelve stub-backed stem actions are vertically scrollable; keyboard focus traverses from Clear to the last "
    "Play Strings action and keeps its outline visible below sticky navigation. Clear preserves the current A/B "
    "playback source and Worklet; choosing another local fixture resets the old loop and stem selection before "
    "the stub returns 12 new stems."
)

AB_EVIDENCE = (
    " UI-14f103 reviews the optional DeFormer stem-selection and A/B practice flow at 320x700. The local browser "
    "test uses its checked-in loopback stub and one-second 48 kHz test WAV; no model or dependency is downloaded. "
    "The test exposes 12 stem actions, reaches the final Play Strings action by 12 real Chromium Tab events from "
    "Clear, and keeps its visible focus below sticky navigation. Across the two runs, A/B playback crosses four "
    "and three wraps with 192 and 201 finite, non-silent blocks, respectively, on the same source and Worklet. "
    "Clear leaves playback running; selecting a fresh local file stops the prior stem and resets loop and selection "
    "before the stub returns 12 new stems. The session-summary screenshot (52,691 B, SHA256 "
    "`80bec1dd380959141d95a9e228212574143cb68512db0394ed7dad32ed7e294a`) and bottom-stem screenshot "
    "(47,676 B, SHA256 `7ae11a58ef2c98d947a629fcece2a8dcccc148654a1820e7628c0c5f5c3ee174`) were visually "
    "inspected, marked `-revied`, then removed using exact plan/apply; the empty output directory was separately "
    "planned and removed. The 320px workspace navigation remains horizontally scrollable as recorded in UI-14f58; "
    "the document itself does not overflow. This stub verifies browser flow only, not real DeFormer separation quality."
)

ACCESSIBILITY_EVIDENCE = (
    " UI-14f103 adds a 320x700 review of the 12-action DeFormer stem list. Trusted Tab moves through all stem "
    "actions to Play Strings and scrolls it into view with visible focus below sticky navigation. Controls are "
    "vertically reachable and have no horizontal document overflow; the two inspected screenshots were marked "
    "`-revied` and removed with exact plan/apply. This local stub does not verify OS screen-reader speech, native "
    "file-picker behavior, actual model output, human listening, or device timing."
)

CHECKLIST_ITEM = (
    "- [x] 2027-01-01 10:53 (0:12) UI-14f103: `make -s web-test-ui14f103-compact-deformer-review` passes at "
    "320x700. The local loopback stub returns 12 stems from the one-second 48 kHz test WAV; 12 Tab events move "
    "from Clear to Play Strings, with the focused action visible below sticky navigation. The two A/B runs cross "
    "four and three wraps and produce 192/201 finite non-silent blocks on the same source and Worklet; Clear "
    "preserves playback and selecting a new local fixture resets the previous loop and stem selection. Both "
    "screenshots were inspected, marked `-revied`, and removed by exact plan/apply (52,691 B SHA256 "
    "`80bec1dd380959141d95a9e228212574143cb68512db0394ed7dad32ed7e294a`; 47,676 B SHA256 "
    "`7ae11a58ef2c98d947a629fcece2a8dcccc148654a1820e7628c0c5f5c3ee174`); the empty directory was also "
    "removed by exact plan/apply. Emscripten 7.0.0 browser build plus test/capture took 1m54s; DeFormer unit and "
    "server suites passed 10/10 and 5/5, web-js-check passed, artifact tests 3/3, scratch tests 10/10, docs and "
    "research validators, JSON, and diff checks pass. Review target commit `e0e4aea1` and this closeout are "
    "verified on upstream main at 0/0. Stub coverage does not establish real separation quality, OS screen-reader "
    "speech, native picker behavior, listening, or device timing."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser DeFormer stem-selection review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md A/B practice-loop and responsive/accessibility rows; UI-14f71 phone "
            "stem-list review at 390x844 and UI-14f72 disclosure-key review at 390x844."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700, Emscripten 7.0.0, repository-local browser module, one-second "
            "48 kHz WAV and checked-in loopback fake runner; no DeFormer model loaded."
        ),
    },
    "feature": (
        "Review compact 320x700 DeFormer session visibility, 12-stem keyboard reachability, local A/B playback "
        "continuity, clear, and fresh-source reset against the flagship practice and responsive crosswalk."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f103-compact-deformer-review` passes. Both browser runs return 12 stub stems "
            "from a one-second 48 kHz test WAV. The first loops four times with 192 checked finite non-silent "
            "blocks; the second loops three times with 201. Both retain the same source and Worklet across loop "
            "boundaries. Clear preserves playback; loading another local fixture stops the old stem and resets "
            "the old loop/selection before returning 12 new stems. Twelve real Tab events reach Play Strings."
        ),
        "visual_review": (
            "Two fresh 320x700 captures were inspected. The session view shows the ready state, 12-stem count, "
            "local-only help, and separation/clear controls. The lower view shows the final Play Strings action "
            "with visible focus and its license text; the list is vertically scrollable and the document does not "
            "overflow horizontally. Both files were marked `-revied`, then removed through exact plan/apply: "
            "52,691 B SHA256 80bec1dd380959141d95a9e228212574143cb68512db0394ed7dad32ed7e294a and "
            "47,676 B SHA256 7ae11a58ef2c98d947a629fcece2a8dcccc148654a1820e7628c0c5f5c3ee174. Their empty "
            "output directory was separately removed through plan/apply."
        ),
        "resources": (
            "The Emscripten 7.0.0 web build and two browser captures completed in 1m54s. The test uses the "
            "checked-in fake runner and one-second fixture; no model, dependency, or large audio asset was downloaded."
        ),
        "repository_checks": (
            "The focused target includes web-build, DeFormer unit/server tests, and web-js-check. Unit and server "
            "tests pass 10/10 and 5/5; artifact tests pass 3/3; reviewed-scratch tests pass 10/10. Documentation, "
            "research, JSON and git diff checks are recorded by the guarded closeout."
        ),
        "publication": (
            f"Review target commit {BASE_HEAD} and this crosswalk/research closeout are verified on upstream main "
            "at zero ahead/behind."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Real DeFormer inference quality/performance, OS screen-reader speech, native picker behavior, human listening, and device timing remain unverified or gated.",
    ],
    "qualification": (
        "HeadlessChrome uses muted audio and a checked-in fake runner with a one-second local test WAV. The results "
        "prove browser layout, focus reachability, and flow continuity only; they do not prove real DeFormer audio "
        "separation or quality. The horizontally scrolling workspace navigation is separately recorded in UI-14f58."
    ),
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser DeFormer stem-selection review",
    "status": STATUS,
}


def append_row_evidence(text: str, row_prefix: str, must_contain: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(row_prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row {row_prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if must_contain not in line or "UI-14f103" in line:
        raise ValueError(f"crosswalk row {row_prefix!r} is not at the expected pre-UI-14f103 state")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    lines[index] = body.rstrip()[:-1].rstrip() + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_row_evidence(
        text,
        "| A/B practice-loop marking and playback |",
        "UI-14f102",
        AB_EVIDENCE,
    )
    return append_row_evidence(
        text,
        "| Verify responsive and accessible interaction |",
        "UI-14f102",
        ACCESSIBILITY_EVIDENCE,
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    previous = [index for index, line in enumerate(lines)
                if line.startswith("- [x] 2026-12-30 23:10 (0:13) UI-14f102:")]
    if len(previous) != 1 or any("UI-14f103:" in line for line in lines if line.startswith("- [x]")):
        raise ValueError("implementation checklist is not at the expected UI-14f102 state")
    ending = "\n" if lines[previous[0]].endswith("\n") else ""
    lines[previous[0] + 1:previous[0] + 1] = [CHECKLIST_ITEM + ending]
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent item, found {len(parents)}")
    old = "Next: UI-14f103 continues the next unreviewed browser/WASM flow against the flagship crosswalk."
    new = (
        "UI-14f103 verifies the 320x700 DeFormer stem-list, last-action keyboard reachability, A/B playback, "
        "Clear, and fresh-source reset using only the checked-in stub. Next: UI-14f104 reviews compact unavailable "
        "and retry feedback for the optional local service."
    )
    if old not in lines[parents[0]]:
        raise ValueError("UI-14f parent checklist does not point to UI-14f103")
    lines[parents[0]] = lines[parents[0]].replace(old, new)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main must match the published UI-14f103 review target")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (567, 335, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("previous_checkpoint_commit") != "69b78b9e49f04e8e5ed370bf89dbf50ef1fffb4f":
        raise ValueError("published UI-14f102 state has an unexpected previous implementation commit")
    if "UI-14f71" not in crosswalk_text or "UI-14f102" not in crosswalk_text or "UI-14f103" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected pre-UI-14f103 state")
    if "UI-14f102:" not in implementation_text or any(
        line.startswith("- [x]") and "UI-14f103:" in line for line in implementation_text.splitlines()
    ):
        raise ValueError("implementation checklist is not at the expected UI-14f102 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f103")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f103 verifies the 320x700 DeFormer browser stem-list with the local fake runner: 12 keyboard-"
        "reachable stem actions, visible last-action focus, A/B wraps, finite non-silent blocks, Clear continuity, "
        "and fresh-source reset. No model or dependency was downloaded; real inference and device/audio checks remain open."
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
        raise ValueError("serialized UI-14f103 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f103")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match UI-14f103 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f104")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    if len(state.get("completed_checkpoints", [])) != 568 or len(state.get("active_goal_checkpoints", [])) != 336:
        raise ValueError("research checkpoint counts differ from expected UI-14f103 closeout")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        previous = next((item for item in rows if item.get("name") == PREVIOUS_NAME), None)
        if not isinstance(rows, list) or rows[:2] != [RECORD, previous] or previous is None:
            raise ValueError(f"{key} does not contain the expected UI-14f103 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    if AB_EVIDENCE not in crosswalk or ACCESSIBILITY_EVIDENCE not in crosswalk:
        raise ValueError("published crosswalk is missing UI-14f103 evidence")
    if CHECKLIST_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f103 evidence")
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f103")
    print("Published UI-14f103 compact DeFormer stem-selection review verified on synchronized main.")


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode == "verify":
        verify_published()
        return
    state, state_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(state)
    next_state_text = render_state_text(state_text, expected)
    next_crosswalk_text = update_crosswalk(crosswalk_text)
    next_implementation_text = update_implementation(implementation_text)
    verify_state(json.loads(next_state_text))
    if mode == "plan":
        print("UI-14f103 closeout plan:")
        print("  FLAGSHIP_EFFECT_COMPARISON.md: update A/B practice and responsive/accessibility rows")
        print("  IMPLEMENTATION_CHECKLIST.md: record compact stem-list review and advance UI-14f cursor")
        print("  research-state.json: completed 567 -> 568, active 335 -> 336, queued remains 19")
        print("  Two screenshots and the empty output directory: already removed from exact reviewed paths")
        return
    if mode == "test":
        if next_crosswalk_text == crosswalk_text or next_implementation_text == implementation_text:
            raise ValueError("UI-14f103 closeout did not change both review documents")
        if json.loads(next_state_text) != expected:
            raise ValueError("UI-14f103 research JSON round-trip failed")
        print("UI-14f103 crosswalk, checklist, research counts, and JSON round-trip checks pass.")
        return
    if mode == "apply":
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f103 crosswalk, implementation checklist, and research checkpoint.")
        return
    raise SystemExit("Usage: record_ui14f103_compact_deformer_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
