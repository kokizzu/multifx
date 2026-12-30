#!/usr/bin/env python3
"""Record the verified compact preset-library accessibility review."""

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
BASE_HEAD = "c8d1336150f996dac94c85c06afe7898decd450a"
PREVIOUS_NAME = "Flagship compact empty-library save recovery review — UI-14f100"
NAME = "Flagship compact saved-preset accessibility review — UI-14f101"
NEXT_FEATURE = (
    "UI-14f102: continue the next unreviewed browser/WASM flow against the flagship crosswalk, one flow at a time, "
    "with fresh visual and behavior evidence. Keep quiet-host, physical-device, screen-reader, and human-listening "
    "checks gated."
)

STATUS = (
    "At 320x700, the saved-preset controls after empty-library recovery have stable browser accessibility roles "
    "and names. The selected After Delete record exposes a textbox, Save button, Saved presets combobox, Open for "
    "review and Delete saved preset buttons; all are focusable and enabled. The polite status live region is "
    "present. Tab moves from Save to the 44px selector with visible focus below sticky navigation and no page "
    "horizontal overflow. The same browser-local save flow preserves current audio and its Guitar-TECHS source "
    "and Worklet."
)

PRESET_EVIDENCE = (
    " UI-14f101 reviews the compact saved-preset controls after the empty-library recovery flow at 320x700. "
    "The selected After Delete copy has browser accessibility roles/names for the local-name textbox, Save, "
    "Saved presets combobox, Open for review, and Delete saved preset; each is focusable and enabled. Chromium "
    "exposes the library feedback as a polite status live region. Real Tab moves from Save to the selected "
    "preset combobox with visible focus; the 44px control is below sticky navigation and the page has no "
    "horizontal overflow. The existing UI-14f100 keyboard flow also retains its 8 dB saved copy, unchanged live "
    "audio, Guitar-TECHS source/Worklet, and 16 finite non-silent 128-frame stereo blocks. The 54,695 B capture "
    "was inspected, marked `-revied`, and removed by exact reviewed-scratch plan/apply (SHA256 "
    "`c4b42d8168b2165e8bb40ff50b5ee1e54b630ae2d94d965546c3694617632b1a`); its empty output directory was "
    "separately planned and removed. This verifies Chromium's accessibility tree, not screen-reader speech."
)

ACCESSIBILITY_EVIDENCE = (
    " UI-14f101 confirms the selected saved-preset name field, Save, preset selector, Open, and Delete have "
    "stable Chromium roles/names and keyboard focusability. The polite status role is exposed in the browser "
    "accessibility tree. The selected copy's actions are enabled; actual operating-system screen-reader speech "
    "and initial empty-library speech remain unverified. At 320x700, Tab reaches the selected preset combobox "
    "with visible focus, its 44px control is fully below the sticky navigation, and the document has no "
    "horizontal overflow. The reviewed 54,695 B capture was marked `-revied` and removed by exact "
    "reviewed-scratch plan/apply (SHA256 `c4b42d8168b2165e8bb40ff50b5ee1e54b630ae2d94d965546c3694617632b1a`)."
)

CHECKLIST_ITEM = (
    "- [x] 2026-12-30 22:56 (0:25) UI-14f101: `make -s web-test-ui14f101-preset-library-accessibility-review` "
    "passes at 320x700. After the existing empty-library recovery flow saves After Delete, Chromium reports the "
    "preset name textbox, Save, Saved presets combobox, Open, Delete, and polite status roles/names; the four "
    "actions are enabled. Trusted Tab moves from Save to the selected preset with visible focus; its 44px control "
    "fits below sticky navigation without horizontal overflow. The same UI-14f100 flow preserves saved 8 dB, "
    "live audio, Guitar-TECHS source/Worklet, and 16 finite non-silent 128-frame stereo blocks. The 54,695 B "
    "screenshot was inspected, marked `-revied`, and removed through exact plan/apply (SHA256 "
    "`c4b42d8168b2165e8bb40ff50b5ee1e54b630ae2d94d965546c3694617632b1a`); the empty directory was separately "
    "planned and removed. `web-js-check`, artifact 3/3, reviewed-scratch 10/10, docs/research, JSON, and diff "
    "checks pass. Implementation/test commit `c8d1336150f996dac94c85c06afe7898decd450a` and this closeout are "
    "verified on upstream `main` at zero ahead/behind. Browser accessibility-tree evidence does not verify "
    "screen-reader speech, physical output/listening, or target-device timing."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser preset-library accessibility review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md saved-preset and responsive/accessibility rows; UI-14f100 "
            "empty-library recovery and saved-preset keyboard behavior."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 with browser-local IndexedDB, muted output, and the "
            "repository-local prerecorded Guitar-TECHS DI source."
        ),
    },
    "feature": (
        "Review saved-preset control roles, accessible names, enabled state, polite status semantics, keyboard "
        "focus, and compact viewport fit after saving from an empty library."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f101-preset-library-accessibility-review` passes at 320x700. The "
            "UI-14f100 empty-library recovery saves After Delete and preserves the 8 dB record, live audio, "
            "Guitar-TECHS source/Worklet, and 16 finite, non-silent 128-frame stereo blocks. Chromium checks "
            "textbox/button/combobox/status roles, stable accessible names, focusability, enabled state, polite "
            "status semantics, and a trusted Tab to the selected preset control."
        ),
        "visual_review": (
            "The fresh 320x700 capture shows the selected After Delete combobox with visible keyboard focus, "
            "Open and Delete actions, and the disabled Restore NAM action without clipping or horizontal page "
            "overflow. The status text itself is below this captured viewport. The 54,695 B screenshot was "
            "inspected, marked `-revied`, and removed through exact reviewed-scratch plan/apply (SHA256 "
            "c4b42d8168b2165e8bb40ff50b5ee1e54b630ae2d94d965546c3694617632b1a); its empty directory was "
            "separately planned and removed."
        ),
        "resources": (
            "The review adds browser-test assertions only. No production UI, DSP, audio state, memory, or "
            "playback latency changed; no external model or dependency was downloaded."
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
        "Operating-system screen-reader speech, initial empty-library announcement, physical output/listening, and target-device timing remain unverified or gated.",
    ],
    "qualification": (
        "The browser accessibility tree is not operating-system assistive-technology speech validation. The "
        "status text is not in the reviewed 320x700 capture viewport. Physical audio, human listening, and "
        "target-device timing remain separate checks."
    ),
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser preset-library accessibility review",
    "status": STATUS,
}


def append_row_evidence(text: str, row_prefix: str, must_contain: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(row_prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row {row_prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if must_contain not in line or "UI-14f101" in line:
        raise ValueError(f"crosswalk row {row_prefix!r} is not at the expected pre-UI-14f101 state")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    lines[index] = body.rstrip()[:-1].rstrip() + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_row_evidence(
        text,
        "| Save, import/export and recover a preset |",
        "UI-14f100",
        PRESET_EVIDENCE,
    )
    return append_row_evidence(
        text,
        "| Verify responsive and accessible interaction |",
        "UI-14f75",
        ACCESSIBILITY_EVIDENCE,
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    previous = [index for index, line in enumerate(lines)
                if line.startswith("- [x] 2026-12-30 22:21 (0:10) UI-14f100:")]
    if len(previous) != 1 or any("UI-14f101:" in line for line in lines if line.startswith("- [x]")):
        raise ValueError("implementation checklist is not at the expected UI-14f100 state")
    ending = "\n" if lines[previous[0]].endswith("\n") else ""
    lines[previous[0] + 1:previous[0] + 1] = [CHECKLIST_ITEM + ending]
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent item, found {len(parents)}")
    old = "Next: UI-14f101 continues the next unreviewed browser/WASM flow against the flagship crosswalk."
    new = (
        "UI-14f101 verifies the saved-preset browser accessibility roles/names, enabled controls, polite status, "
        "and compact keyboard focus after empty-library recovery. Next: UI-14f102 continues the next unreviewed "
        "browser/WASM flow against the flagship crosswalk."
    )
    if old not in lines[parents[0]]:
        raise ValueError("UI-14f parent checklist does not point to UI-14f101")
    lines[parents[0]] = lines[parents[0]].replace(old, new)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main must match the published UI-14f101 implementation")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (565, 333, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("previous_checkpoint_commit") != "3cf061d20c008f7e2eabf40944dbb2bd41b069a9":
        raise ValueError("published UI-14f100 state has an unexpected previous implementation commit")
    if "UI-14f100" not in crosswalk_text or "UI-14f101" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f100 state")
    if "UI-14f100:" not in implementation_text or any(
        line.startswith("- [x]") and "UI-14f101:" in line for line in implementation_text.splitlines()
    ):
        raise ValueError("implementation checklist is not at the expected UI-14f100 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f101")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f101 verifies the compact saved-preset control roles/names and polite status in Chromium, "
        "enabled controls, visible keyboard focus, and 320x700 bounds after empty-library recovery. This is "
        "browser accessibility-tree evidence, not OS screen-reader speech; physical audio and target-device "
        "timing remain gated."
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
        raise ValueError("serialized UI-14f101 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f101")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match UI-14f101 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f102")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    if len(state.get("completed_checkpoints", [])) != 566 or len(state.get("active_goal_checkpoints", [])) != 334:
        raise ValueError("research checkpoint counts differ from expected UI-14f101 closeout")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        if not isinstance(rows, list) or rows[:2] != [RECORD, next(
            item for item in rows if item.get("name") == PREVIOUS_NAME
        )]:
            raise ValueError(f"{key} does not contain the expected UI-14f101 insertion")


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
    if PRESET_EVIDENCE not in crosswalk or ACCESSIBILITY_EVIDENCE not in crosswalk:
        raise ValueError("published crosswalk is missing UI-14f101 evidence")
    if CHECKLIST_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f101 evidence")
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f101")
    print("Published UI-14f101 preset-library accessibility review verified on synchronized main.")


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
        print("UI-14f101 closeout plan:")
        print("  FLAGSHIP_EFFECT_COMPARISON.md: update saved-preset and accessibility rows")
        print("  IMPLEMENTATION_CHECKLIST.md: record completed review and advance UI-14f cursor")
        print("  research-state.json: completed 565 -> 566, active 333 -> 334, queued remains 19")
        print("  Screenshot and empty output directory: already removed from exact reviewed paths")
        return
    if mode == "test":
        if next_crosswalk_text == crosswalk_text or next_implementation_text == implementation_text:
            raise ValueError("UI-14f101 closeout did not change both review documents")
        if json.loads(next_state_text) != expected:
            raise ValueError("UI-14f101 research JSON round-trip failed")
        print("UI-14f101 crosswalk, checklist, research counts, and JSON round-trip checks pass.")
        return
    if mode == "apply":
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f101 crosswalk, implementation checklist, and research checkpoint.")
        return
    raise SystemExit("Usage: record_ui14f101_preset_accessibility_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
