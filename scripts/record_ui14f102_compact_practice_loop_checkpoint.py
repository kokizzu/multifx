#!/usr/bin/env python3
"""Record the verified narrow-screen A/B practice-loop browser review."""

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
BASE_HEAD = "69b78b9e49f04e8e5ed370bf89dbf50ef1fffb4f"
PREVIOUS_NAME = "Flagship compact saved-preset accessibility review — UI-14f101"
NAME = "Flagship compact A/B practice-loop review — UI-14f102"
NEXT_FEATURE = (
    "UI-14f103: continue the next unreviewed browser/WASM flow against the flagship crosswalk, one flow at a time, "
    "with fresh visual and behavior evidence. Keep quiet-host, physical-device, screen-reader, and human-listening "
    "checks gated."
)

STATUS = (
    "At 320x700, the full local A/B phrase-practice flow remains visible below sticky navigation. Chromium marks "
    "A and B during playback, enables the loop, observes three wraps, then Stop/resume preserves the stopped "
    "offset on the same Worklet. The focused loop toggle and polite status remain visible; all three controls are "
    "44px high with no overlap or horizontal page overflow. The same local Guitar-TECHS source produces 592 "
    "finite, non-silent 128-frame stereo blocks."
)

AB_EVIDENCE = (
    " UI-14f102 reviews the full local A/B practice flow at 320x700, filling the narrow viewport left by UI-14f43's "
    "workspace-route-only check. With the 48 kHz, 72.50 s stereo Guitar-TECHS DI, Chromium marks A at 0.256 s and "
    "B at 0.704 s, enables looping, observes three wraps, stops, and resumes at the preserved 0.584 s offset. "
    "The same source and Worklet remain active through 592 finite, non-silent 128-frame stereo blocks. The polite "
    "loop status shows A/B and loop-on state; the focused toggle and all three 44px controls are fully below sticky "
    "navigation, do not overlap, and stay within the 320x700 viewport without horizontal page overflow. The fresh "
    "48,992 B screenshot was inspected, marked `-revied`, and removed through exact reviewed-scratch plan/apply "
    "(SHA256 `da5a8afcfb8b6079aff8bb8a6276c2edef90df40c274b68b7cf066c9336cff53`); its empty directory was "
    "separately planned and removed. This is project-authored practice behavior, not exact HeadRush parity."
)

ACCESSIBILITY_EVIDENCE = (
    " UI-14f102 adds the 320x700 A/B practice-loop view to the compact browser accessibility/viewport review. "
    "The heading, polite live status, A/B values, focused loop toggle, and three 44px controls are visible below "
    "sticky navigation. Stop leaves Set A/B disabled and the loop toggle enabled/pressed; controls do not overlap "
    "or create horizontal overflow. Three loop wraps, preserved Stop/resume offset, same source/Worklet, and "
    "592 finite, non-silent blocks pass. The inspected 48,992 B screenshot was marked `-revied` and removed "
    "through exact plan/apply (SHA256 `da5a8afcfb8b6079aff8bb8a6276c2edef90df40c274b68b7cf066c9336cff53`)."
)

CHECKLIST_ITEM = (
    "- [x] 2026-12-30 23:10 (0:13) UI-14f102: `make -s web-test-ui14f102-compact-practice-loop-review` "
    "passes at 320x700 with the local 48 kHz, 72.50 s stereo Guitar-TECHS DI. Keyboard marks A at 0.256 s and "
    "B at 0.704 s, enables the loop, observes three wraps, stops, then resumes at the preserved 0.584 s offset. "
    "The same source and Worklet produce 592 finite, non-silent 128-frame stereo blocks. The polite status, A/B "
    "values, focused loop toggle, and all three 44px controls fit below sticky navigation with no overlap or "
    "horizontal overflow. The 48,992 B screenshot was inspected, marked `-revied`, and removed through exact "
    "plan/apply (SHA256 `da5a8afcfb8b6079aff8bb8a6276c2edef90df40c274b68b7cf066c9336cff53`); the empty directory "
    "was separately planned and removed. `web-js-check`, artifact 3/3, reviewed-scratch 10/10, docs/research, "
    "JSON, and diff checks pass. Implementation/test commit `69b78b9e49f04e8e5ed370bf89dbf50ef1fffb4f` and this "
    "closeout are verified on upstream `main` at zero ahead/behind. No production UI, DSP, or latency changed; "
    "physical output/listening, screen-reader, and target-device behavior remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser A/B practice-loop review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md A/B practice-loop marking/playback and responsive/accessibility rows; "
            "UI-14f36 full playback at 390x844/1280x900, UI-14f43 route-only at 320x700, and UI-14f68 at 800x900."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 with the repository-local 48 kHz, 72.50 s stereo Guitar-TECHS "
            "DI; browser output muted."
        ),
    },
    "feature": (
        "Review narrow-screen A/B phrase marking, loop playback, Stop/resume, visible focus, control bounds, and "
        "source/Worklet continuity against the documented HeadRush Prime phrase-practice workflow."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f102-compact-practice-loop-review` passes at 320x700. A/B are marked at "
            "0.256/0.704 s, loop playback crosses three wraps, Stop/resume retains the 0.584 s offset, and "
            "592 finite non-silent 128-frame stereo blocks use the same Guitar-TECHS source and Worklet. The "
            "polite status, focused toggle, 44px controls, non-overlap, sticky-navigation clearance, and page "
            "width are asserted before capture."
        ),
        "visual_review": (
            "The fresh 320x700 capture shows A/B values, loop-on status, focused toggle, and all three full "
            "44px controls below sticky navigation; no controls overlap and the page has no horizontal overflow. "
            "The 48,992 B screenshot was inspected, marked `-revied`, and removed through exact reviewed-scratch "
            "plan/apply (SHA256 da5a8afcfb8b6079aff8bb8a6276c2edef90df40c274b68b7cf066c9336cff53); its empty "
            "directory was separately planned and removed."
        ),
        "resources": (
            "This adds browser review coverage only. No production UI, DSP, memory, callback, or playback-latency "
            "change was made; the existing local fixture is reused."
        ),
        "repository_checks": (
            "The focused review target includes web-js-check. UI review artifact tests pass 3/3, "
            "reviewed-scratch tests pass 10/10, documentation and research validators pass, the JSON round-trip "
            "passes, and git diff --check passes."
        ),
        "publication": (
            f"Implementation/test commit {BASE_HEAD} and the crosswalk/research closeout are verified on "
            "upstream main at zero ahead/behind."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Physical output/listening, native picker/screen-reader behavior, and sustained target-device timing remain unverified or gated.",
    ],
    "qualification": (
        "The app's browser loop is project-authored and does not claim exact HeadRush Prime behavior or sound. "
        "Muted HeadlessChrome capture cannot verify human listening, physical output routing, screen-reader "
        "speech, or device timing."
    ),
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser A/B practice-loop review",
    "status": STATUS,
}


def append_row_evidence(text: str, row_prefix: str, must_contain: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(row_prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row {row_prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if must_contain not in line or "UI-14f102" in line:
        raise ValueError(f"crosswalk row {row_prefix!r} is not at the expected pre-UI-14f102 state")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    lines[index] = body.rstrip()[:-1].rstrip() + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_row_evidence(
        text,
        "| A/B practice-loop marking and playback |",
        "UI-14f68",
        AB_EVIDENCE,
    )
    return append_row_evidence(
        text,
        "| Verify responsive and accessible interaction |",
        "UI-14f101",
        ACCESSIBILITY_EVIDENCE,
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    previous = [index for index, line in enumerate(lines)
                if line.startswith("- [x] 2026-12-30 22:56 (0:25) UI-14f101:")]
    if len(previous) != 1 or any("UI-14f102:" in line for line in lines if line.startswith("- [x]")):
        raise ValueError("implementation checklist is not at the expected UI-14f101 state")
    ending = "\n" if lines[previous[0]].endswith("\n") else ""
    lines[previous[0] + 1:previous[0] + 1] = [CHECKLIST_ITEM + ending]
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent item, found {len(parents)}")
    old = "Next: UI-14f102 continues the next unreviewed browser/WASM flow against the flagship crosswalk."
    new = (
        "UI-14f102 verifies the full narrow 320x700 A/B phrase-practice flow, loop playback, Stop/resume, "
        "visible focus, and viewport bounds. Next: UI-14f103 continues the next unreviewed browser/WASM flow "
        "against the flagship crosswalk."
    )
    if old not in lines[parents[0]]:
        raise ValueError("UI-14f parent checklist does not point to UI-14f102")
    lines[parents[0]] = lines[parents[0]].replace(old, new)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main must match the published UI-14f102 implementation")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (566, 334, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("previous_checkpoint_commit") != "c8d1336150f996dac94c85c06afe7898decd450a":
        raise ValueError("published UI-14f101 state has an unexpected previous implementation commit")
    if "UI-14f68" not in crosswalk_text or "UI-14f102" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected pre-UI-14f102 state")
    if "UI-14f101:" not in implementation_text or any(
        line.startswith("- [x]") and "UI-14f102:" in line for line in implementation_text.splitlines()
    ):
        raise ValueError("implementation checklist is not at the expected UI-14f101 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f102")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f102 verifies the full 320x700 A/B practice loop with visible status/controls, 44px targets, "
        "three wraps, Stop/resume offset retention, same source/Worklet, and 592 finite non-silent stereo blocks. "
        "Human listening, physical output and target-device behavior remain separate manual checks."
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
        raise ValueError("serialized UI-14f102 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f102")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match UI-14f102 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f103")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    if len(state.get("completed_checkpoints", [])) != 567 or len(state.get("active_goal_checkpoints", [])) != 335:
        raise ValueError("research checkpoint counts differ from expected UI-14f102 closeout")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        previous = next((item for item in rows if item.get("name") == PREVIOUS_NAME), None)
        if not isinstance(rows, list) or rows[:2] != [RECORD, previous] or previous is None:
            raise ValueError(f"{key} does not contain the expected UI-14f102 insertion")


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
        raise ValueError("published crosswalk is missing UI-14f102 evidence")
    if CHECKLIST_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f102 evidence")
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f102")
    print("Published UI-14f102 compact A/B practice-loop review verified on synchronized main.")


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
        print("UI-14f102 closeout plan:")
        print("  FLAGSHIP_EFFECT_COMPARISON.md: update A/B practice and responsive/accessibility rows")
        print("  IMPLEMENTATION_CHECKLIST.md: record completed review and advance UI-14f cursor")
        print("  research-state.json: completed 566 -> 567, active 334 -> 335, queued remains 19")
        print("  Screenshot and empty output directory: already removed from exact reviewed paths")
        return
    if mode == "test":
        if next_crosswalk_text == crosswalk_text or next_implementation_text == implementation_text:
            raise ValueError("UI-14f102 closeout did not change both review documents")
        if json.loads(next_state_text) != expected:
            raise ValueError("UI-14f102 research JSON round-trip failed")
        print("UI-14f102 crosswalk, checklist, research counts, and JSON round-trip checks pass.")
        return
    if mode == "apply":
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f102 crosswalk, implementation checklist, and research checkpoint.")
        return
    raise SystemExit("Usage: record_ui14f102_compact_practice_loop_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
