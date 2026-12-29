#!/usr/bin/env python3
"""Record the verified compact scene Save/Load browser review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import (
    SCENE_EVIDENCE as PREVIOUS_SCENE_EVIDENCE,
    RESPONSIVE_EVIDENCE as PREVIOUS_RESPONSIVE_EVIDENCE,
    VISUAL_ITEM as PREVIOUS_VISUAL_ITEM,
    git,
    read_at,
    replace_once,
    write_atomic,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "be68e124bf6fcd586d4829da8ecd1b0eb3fb7e7c"
PREVIOUS_NAME = "Flagship compact scene-library Export/import/restore review — UI-14f46"
NAME = "Flagship compact scene Save/Load and overwrite review — UI-14f47"
NEXT_FEATURE = (
    "UI-14f48: review local Guitar-TECHS source, output level, Play/Stop/resume, progress, and keyboard focus "
    "at 320x700. Reuse UI-14f5/f6 and digital level/routing/privacy checks; make the system-default output "
    "route and lack of a browser device picker explicit. Native file selection, physical listening, and "
    "device timing remain gated."
)
STATUS = (
    "At 320x700, the scene Save/Load keyboard flow verifies all focused controls inside the viewport below "
    "sticky navigation, preserves saved slots through confirmation cancellation, and saves Replacement only "
    "after confirmation. Local Guitar-TECHS playback continues through save, load, cancel, and overwrite."
)

SCENE_EVIDENCE = PREVIOUS_SCENE_EVIDENCE + (
    " UI-14f47 verifies compact 320×700 scene Save/Load and overwrite. Every focused summary, slot selector, "
    "name field, Save button, and Load button remains inside the viewport below sticky navigation; Save and "
    "Load remain usable. Keyboard Save creates Practice in slot 3; Load applies it. Chromium's real overwrite "
    "confirmation is dismissed once with slot 2 Lead unchanged, then accepted to save Replacement and update "
    "the switch label. The same Guitar-TECHS source and Worklet produce 16 adjacent finite, non-silent blocks "
    "after save, load, cancel, and confirmed overwrite. The existing 390×844 flow also passes. Fresh captures "
    "were inspected, marked `-revied`, and removed through exact reviewed-scratch plan/apply; empty output "
    "directories were separately removed. Native dialog pixels/accessibility, physical output/listening, "
    "screen-reader behavior, and device timing remain unverified."
)
RESPONSIVE_EVIDENCE = PREVIOUS_RESPONSIVE_EVIDENCE + (
    " UI-14f47 verifies the compact 320×700 scene Save/Load overwrite path with actual keyboard events. "
    "Focused summary, slot, name, Save, and Load controls stay inside the viewport below sticky navigation. "
    "The real Chromium confirmation is cancelled without changing Lead, then accepted to persist Replacement; "
    "the same local Guitar-TECHS source/Worklet continues with finite, non-silent output. The 390×844 "
    "regression passes. Captures were visually reviewed, marked `-revied`, and removed with exact plan/apply. "
    "No native dialog appearance, screen-reader, physical output/listening, or device timing claim is made."
)
VISUAL_ITEM = (
    "- [x] UI-14f47: `make -s web-test-ui14f47-compact-scene-save-load-review` passes at 320×700 and "
    "`make -s web-test-scene-save-load-keyboard-mobile-review` passes at 390×844. The flow uses actual keyboard "
    "events to save Practice into slot 3, load it, return to the Clean switch, then cancel and accept a real "
    "Chromium overwrite confirmation for Lead in slot 2. Cancellation preserves the stored slot; acceptance "
    "saves Replacement and updates the switch label. Each focused summary, slot, name, Save and Load control "
    "remains inside the viewport below sticky navigation at 320×700; page overflow is rejected and controls "
    "remain at least 44 px high. Same-source Guitar-TECHS playback yields 16 adjacent finite, non-silent "
    "128-frame blocks after save/load/cancel/overwrite. Both screenshots were visually inspected, marked "
    "`-revied`, and removed through exact reviewed-scratch plan/apply; empty output directories were separately "
    "planned and removed. `web-js-check`, artifact 3/3, cleanup 6/6, and `git diff --check` pass. Implementation "
    "`be68e124bf6fcd586d4829da8ecd1b0eb3fb7e7c` and this crosswalk/research closeout are published on upstream "
    "`main`. Native dialog pixels/accessibility, screen-reader behavior, physical output/listening, and device "
    "timing remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser scene Save/Load keyboard and overwrite confirmation review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md scene/save/import and responsive-access crosswalk; "
            "UI-14f27 save/load confirmation behavior and UI-14f47 compact review."
        ),
        "runtime": "HeadlessChrome 151 on Linux at 320x700 and 390x844 with local Guitar-TECHS DI; browser output muted.",
    },
    "feature": (
        "Review compact keyboard access to saved scene Save/Load and overwrite cancellation/acceptance while "
        "local processed guitar audio continues."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f47-compact-scene-save-load-review` passes at 320x700 and "
            "`make -s web-test-scene-save-load-keyboard-mobile-review` passes at 390x844. Keyboard events save "
            "Practice in slot 3, load it, recall Clean, then dismiss and accept the real Chromium overwrite "
            "confirmation for slot 2. Cancel preserves Lead and stored bytes; accept persists Replacement and "
            "updates the switch label. Per-control viewport checks cover the focused summary, slot, name, Save, "
            "and Load controls. Finite, non-silent local Guitar-TECHS blocks continue after save/load/cancel/overwrite."
        ),
        "visual_review": (
            "The 320x700 capture shows the full scene editor, saved status, focused Save control, Load, Export, "
            "and Import within the viewport; 390x844 regression capture was also inspected. Both were marked "
            "`-revied` and removed through exact reviewed-scratch plan/apply, followed by planned removal of their "
            "empty output directories."
        ),
        "repository_checks": (
            "`make -s web-js-check test-ui-review-artifact test-reviewed-scratch` passes (3/3 artifact, 6/6 cleanup), "
            "along with `git diff --check`. The native confirmation message and decisions were checked through "
            "the DevTools driver; the native dialog pixels/accessibility are not claimed as verified."
        ),
        "resources": (
            "This checkpoint changes browser review automation only; no production UI, effect DSP, callback work, "
            "processor state, buffer, memory use, or playback latency changed."
        ),
        "publication": (
            "Compact scene Save/Load review implementation be68e124bf6fcd586d4829da8ecd1b0eb3fb7e7c and this "
            "crosswalk/research closeout are published on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Native confirmation dialog presentation/accessibility, native file picker, screen-reader, physical output/listening, and device timing remain unverified.",
        "The quiet-host-gated suites remain deferred; do not retry a failed gated request.",
    ],
    "qualification": (
        "Chromium's real JavaScript confirm is exercised by keyboard and checked through the DevTools driver; "
        "this does not verify native dialog pixels, other browsers, screen readers, or target devices. HeadlessChrome "
        "output is muted; finite non-silent blocks verify continuity, not human listening."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser scene Save/Load keyboard and overwrite confirmation review",
    "status": STATUS,
}


def update_crosswalk(text: str) -> str:
    text = replace_once(text, PREVIOUS_SCENE_EVIDENCE, SCENE_EVIDENCE, "scene Save/Load continuation")
    text = replace_once(text, PREVIOUS_RESPONSIVE_EVIDENCE, RESPONSIVE_EVIDENCE,
                        "responsive review continuation")
    return replace_once(text, "\n" + PREVIOUS_VISUAL_ITEM,
                        "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
                        "visual checklist insertion after UI-14f46")


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f46:")]
    if len(matches) != 1 or "UI-14f47:" in text:
        raise ValueError(f"expected one UI-14f46 entry and no UI-14f47; found {len(matches)}")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the published UI-14f47 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (511, 279, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f47 is already recorded in research-state")
    if PREVIOUS_SCENE_EVIDENCE not in crosswalk_text or PREVIOUS_RESPONSIVE_EVIDENCE not in crosswalk_text:
        raise ValueError("published crosswalk does not contain the UI-14f46 evidence")
    if "UI-14f47:" in implementation_text:
        raise ValueError("implementation checklist already contains UI-14f47")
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
        " UI-14f47 verifies compact 320x700 keyboard Save/Load and real Chromium overwrite cancellation/acceptance. "
        "Every focused summary, slot, name, Save and Load control remains in the viewport below sticky navigation; "
        "saved Lead remains unchanged after Cancel and Replacement is persisted after acceptance. Same-source "
        "Guitar-TECHS blocks remain finite and non-silent after save/load/cancel/overwrite. The 390x844 regression "
        "passes. Captures were reviewed and removed through exact plan/apply. The next browser review is compact "
        "local source/output/Play/resume at 320x700, reusing passed output/stereo/privacy evidence and retaining the "
        "system-default route/no-browser-device-picker limitation."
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
        raise ValueError("format-preserving research-state output differs from planned state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f47")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f48")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 512), ("active_goal_checkpoints", 280)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f47 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f47 record")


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
    if any(value not in crosswalk for value in (SCENE_EVIDENCE, RESPONSIVE_EVIDENCE, VISUAL_ITEM)):
        raise ValueError("published flagship crosswalk is missing UI-14f47 evidence")
    if VISUAL_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f47")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f47 crosswalk and research checkpoint verified on synchronized main.")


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
        print("UI-14f47: completed 511 -> 512; active goal 279 -> 280; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f47 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f47 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f47 plan")
        print("UI-14f47 docs, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current_state != base_state_text or current_crosswalk != base_crosswalk or \
            current_implementation != base_implementation:
        if current_state == state_text and current_crosswalk == crosswalk and \
                current_implementation == implementation:
            print("UI-14f47 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f47 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f47_compact_scene_save_load_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
