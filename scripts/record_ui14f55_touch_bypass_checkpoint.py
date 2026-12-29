#!/usr/bin/env python3
"""Record the verified compact touch bypass/re-enable review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, replace_once, write_atomic
from record_ui14f54_touch_parameter_checkpoint import VISUAL_ITEM as PREVIOUS_VISUAL_ITEM


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "84348d5e6fe91db75562a142008f59b824dd6521"
PREVIOUS_NAME = "Flagship compact touch parameter editing review — UI-14f54"
NAME = "Flagship compact touch bypass and re-enable review — UI-14f55"
NEXT_FEATURE = (
    "UI-14f56: review compact 320x700 touch drag reorder and visible signal-order feedback with local Guitar-TECHS playback."
)
STATUS = (
    "At 320x700, trusted touch bypasses Clean Boost and immediately exposes a visible Bypassed section with an Enable "
    "action. Both touch targets are at least 44px and fully visible. Touch Enable restores Clean Boost to its signal-order "
    "slot and removes the Bypassed action. The same local Guitar-TECHS source and Worklet remain active; 64 stereo "
    "128-frame blocks around bypass and 88 around re-enable are finite and non-silent. The page has no horizontal overflow."
)
CHAIN_EVIDENCE = (
    " UI-14f55 verifies the touch Bypass → visible Bypassed/Enable feedback → touch Enable flow on Clean Boost. "
    "Clean Boost leaves the enabled chain while the other block remains active, then returns to its signal-order slot and "
    "the Enable action disappears. The same local Guitar-TECHS source and Worklet are retained; transition-adjacent "
    "capture contains 64 finite, non-silent stereo 128-frame blocks around bypass and 88 around re-enable."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f55 reviews touch bypass and re-enable at 320×700. The Bypass target is 64×48px and the visible Enable target "
    "is 149×44px; each receives trusted touch/click input. The Bypassed heading and Enable feedback are checked before "
    "re-enable. The active chain remains readable and the page has no horizontal overflow. The 390×844 keyboard regression "
    "retains its visible 2px focus outline."
)
VISUAL_ITEM = (
    "- [x] UI-14f55: `make -s web-test-ui14f55-compact-touch-bypass-review` passes at 320×700. Trusted touch bypasses "
    "Clean Boost, shows the localized Bypassed heading and a visible 44px Enable target, then trusted touch restores the "
    "effect to its signal-order slot and removes Enable. The Bypass target is 64×48px; the page has no horizontal overflow. "
    "The same local Guitar-TECHS source and Worklet continue through the transitions with 64 and 88 finite, non-silent "
    "stereo 128-frame blocks, respectively. The 390×844 keyboard bypass regression also passes with visible 2px focus. "
    "Both fresh screenshots were inspected, marked `-revied`, and removed through exact reviewed-scratch plan/apply; the "
    "empty output directories were removed. `web-js-check`, artifact 3/3, cleanup 6/6, and `git diff --check` pass. "
    "No production UI, DSP algorithm, state allocation, callback work, or playback latency changed; no effect-specific DSP "
    "percentage was measured or inferred. Physical touch, output/listening, native picker, screen-reader, and device timing "
    "remain open."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser touch bypass and re-enable review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md chain-editing and responsive-access rows; UI-14f49–f54 compact discovery, "
            "parameter, add/replace, touch Add/Keep, and touch parameter evidence."
        ),
        "runtime": "HeadlessChrome on Linux at 320x700 using the existing local stereo Guitar-TECHS DI; browser output muted.",
    },
    "feature": (
        "Verify trusted touch bypass/re-enable, visible bypass-state feedback, active-rig order, continuous local playback, "
        "compact target sizing, and transition-adjacent audio continuity."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f55-compact-touch-bypass-review` passes at 320x700 and "
            "`make -s web-test-rig-keyboard-bypass-mobile-review` passes at 390x844. Trusted pointerType=touch, "
            "touchstart, and click events activate Clean Boost Bypass and Enable. The Bypassed heading and 44px Enable "
            "target appear; Clean Boost returns to its signal-order slot and Enable disappears. Capture across the touch "
            "actions contains 64 finite, non-silent stereo 128-frame blocks around bypass and 88 around re-enable; the "
            "same Guitar-TECHS source and Worklet remain active."
        ),
        "visual_review": (
            "Fresh 320x700 touch and 390x844 keyboard captures were inspected, marked `-revied`, and removed with exact "
            "reviewed-scratch plan/apply. Both output directories were empty and separately planned and removed."
        ),
        "repository_checks": (
            "Both review Make targets include `web-js-check`. `make -s test-ui-review-artifact test-reviewed-scratch` "
            "passes (3/3 artifact and 6/6 cleanup cases); `git diff --check` passes."
        ),
        "resources": (
            "This checkpoint changes the browser test harness only. It adds no processor DSP, effect state, callback work, "
            "or audio latency. Effect-specific DSP percentage was not measured or inferred. The captured audio establishes "
            "finite, non-silent blocks across the switch windows, not physical output or click-free listening."
        ),
        "publication": "This touch bypass/re-enable review and closeout are published on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Complete remaining browser/WASM flow reviews in UI-14 one flow at a time.",
        "Physical touch, native picker, keyboard/screen-reader behavior, output/listening, and sustained device timing remain unverified.",
        "Keep quiet-host gated SYN-05 and PitchEngine checks deferred; do not retry blocked requests.",
    ],
    "qualification": (
        "This is HeadlessChrome interaction and software audio-continuity evidence using a local prerecorded Guitar-TECHS "
        "stereo DI; output is muted. It does not prove physical touchscreen behavior, acoustic click-free switching, "
        "physical processor parity, or target-device timing."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser touch bypass and re-enable review",
    "status": STATUS,
}


def append_table_evidence(text: str, row_start: str, evidence: str, label: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(row_start)]
    if len(matches) != 1:
        raise ValueError(f"expected one {label} row; found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f55" in line:
        raise ValueError(f"{label} already contains UI-14f55")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError(f"{label} row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_table_evidence(text, "| Edit the chain and parameters |", CHAIN_EVIDENCE, "chain-edit")
    text = append_table_evidence(text, "| Verify responsive and accessible interaction |",
                                 RESPONSIVE_EVIDENCE, "responsive-access")
    return replace_once(text, "\n" + PREVIOUS_VISUAL_ITEM, "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
                        "visual checklist insertion after UI-14f54")


def update_implementation(text: str) -> str:
    return replace_once(text, "\n" + PREVIOUS_VISUAL_ITEM, "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
                        "visual checklist insertion after UI-14f54")


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("fetch and synchronize the published UI-14f55 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (519, 287, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f55 is already recorded in research-state")
    for row in ("| Edit the chain and parameters |", "| Verify responsive and accessible interaction |"):
        if row not in crosswalk_text:
            raise ValueError(f"published flagship crosswalk is missing {row}")
    if "UI-14f55" in crosswalk_text or "UI-14f55" in implementation_text:
        raise ValueError("UI-14f55 is already present in a comparison checklist")
    if PREVIOUS_VISUAL_ITEM not in crosswalk_text or PREVIOUS_VISUAL_ITEM not in implementation_text:
        raise ValueError("published comparison checklists do not contain UI-14f54")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result[key]
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError(f"{key} must remain a list of checkpoint objects")
        rows.insert(0, copy.deepcopy(RECORD))
    if len(result["next_research"]) != 19:
        raise ValueError("the independent research queue changed")
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f55 verifies trusted touch Bypass and Enable for Clean Boost at 320x700. The Bypassed heading and "
        "44px Enable target are visible; the effect returns to its signal-order slot after re-enable. Same-source "
        "Guitar-TECHS audio and Worklet remain active with 64 finite/non-silent stereo 128-frame blocks around bypass "
        "and 88 around re-enable. No page overflow occurs. This is audio continuity evidence, not physical or "
        "click-free listening evidence. Next: compact touch drag reorder and signal-order feedback."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in ("previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit",
                "continuation_cursor", "updated"):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("format-preserving research-state output differs from planned state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f55")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f56")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 520), ("active_goal_checkpoints", 288)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f55 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f55 record")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    verify_state(state)
    if any(value not in crosswalk for value in (CHAIN_EVIDENCE, RESPONSIVE_EVIDENCE, VISUAL_ITEM)):
        raise ValueError("published flagship crosswalk is missing UI-14f55 evidence")
    if VISUAL_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f55")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f55 crosswalk and research checkpoint verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    base, base_state_text, base_crosswalk, base_implementation = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_state_text, expected)
    crosswalk = update_crosswalk(base_crosswalk)
    implementation = update_implementation(base_implementation)
    current_state = STATE_PATH.read_text(encoding="utf-8")
    current_crosswalk = CROSSWALK_PATH.read_text(encoding="utf-8")
    current_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
    if action == "plan":
        print("UI-14f55 closeout: completed 519 -> 520; active goal 287 -> 288; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f55 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f55 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f55 plan")
        print("UI-14f55 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current_state != base_state_text or current_crosswalk != base_crosswalk or current_implementation != base_implementation:
        if current_state == state_text and current_crosswalk == crosswalk and current_implementation == implementation:
            print("UI-14f55 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f55 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f55_touch_bypass_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
