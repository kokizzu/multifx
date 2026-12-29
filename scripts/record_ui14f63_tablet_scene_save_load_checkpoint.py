#!/usr/bin/env python3
"""Record and verify the tablet-width scene Save/Load browser review."""

from __future__ import annotations

import copy
import json
from pathlib import Path

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "51e6333bd3105a5f8c93c5409ab1f5c563720e33"
PREVIOUS_NAME = "Flagship tablet scene-library restore review — UI-14f62"
NAME = "Flagship tablet scene Save/Load overwrite review — UI-14f63"
NEXT_FEATURE = (
    "UI-14f: continue the next unreviewed browser/WASM flow against the flagship crosswalk; actual native file-picker, "
    "OS screen-reader, physical output/listening, and device checks remain manual or device-gated."
)
STATUS = (
    "At 800x900, keyboard Save/Load stores Practice in empty slot 3 and loads it into the active rig, then recalls "
    "Clean and replaces occupied Lead in slot 2 with Replacement. The first real Chromium overwrite confirmation "
    "is cancelled without changing storage; the second is accepted and updates the scene-switch label. Focus remains "
    "visible on the Save/Load controls and the same local Guitar-TECHS source and Worklet continue with finite, "
    "non-silent 128-frame blocks after save, load, cancel, and accepted overwrite."
)
SCENE_EVIDENCE = (
    " UI-14f63 reviews tablet-width 800x900 scene Save/Load: keyboard-save Practice in empty slot 3, load it, "
    "recall Clean, and overwrite occupied Lead with Replacement. Cancel preserves the stored scene; accepting the "
    "second real Chromium confirm updates storage and the visible switch label. Same-source Guitar-TECHS playback "
    "and Worklet remain finite and non-silent after every operation. Chromium's native confirm was driven through "
    "the DevTools test driver; native prompt pixels and OS interaction remain unverified."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f63 adds the tablet-width scene Save/Load and overwrite route at 800x900. The active scene editor keeps "
    "slot/name fields, Save, Load, Export, and Import visible with keyboard focus, no horizontal document overflow, "
    "and action targets at least 44px high. Cancel then accepted overwrite preserve the expected scene values and "
    "same-source local guitar playback; native confirmation pixels remain unverified."
)
VISUAL_ITEM = (
    "- [x] UI-14f63: `make -s web-test-ui14f63-tablet-scene-save-load-review` passes at 800x900. Real keyboard "
    "events save Practice to slot 3, load it, recall Clean, then open the actual Chromium overwrite confirmation for "
    "Lead in slot 2. The first confirmation is cancelled with slot storage unchanged; the second is accepted and "
    "persists Replacement with visible status and an updated switch label. Checks retain Clean/Replacement/Practice, "
    "same Guitar-TECHS source/Worklet, finite non-silent 128-frame blocks after save/load/cancel/overwrite, no "
    "horizontal page overflow, and at-least-44px scene controls. The 800x900 capture shows the focused Save control, "
    "slot/name fields and Save/Load actions within the editor; it was visually inspected, marked `-revied`, and "
    "removed through exact reviewed-scratch plan/apply (85,840 B SHA256 "
    "`2f87eca3624fa8dbce5277202296456e8bf85214b5dc086f69aa642a74aff0dc`). Native confirmation pixels/OS behavior "
    "remain unverified. No production UI, DSP, memory, or playback latency changed."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser scene Save/Load overwrite review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md scene/performance and responsive/accessibility rows; compact scene "
            "Save/Load UI-14f47 and tablet scene-library restore UI-14f62."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 800x900, muted output, local stereo Guitar-TECHS DI fixture "
            "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav."
        ),
    },
    "feature": (
        "Review scene Save/Load, storage-safe overwrite Cancel/Confirm, visible feedback, and local audio continuity "
        "at tablet width."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f63-tablet-scene-save-load-review` passes at 800x900 with `web-js-check` as a "
            "prerequisite. Keyboard input saves Practice in slot 3 and loads it, recalls Clean, then opens the real "
            "Chromium overwrite confirmation twice for Lead in slot 2. Cancel leaves persisted state unchanged; "
            "acceptance stores Replacement and updates the switch label. The browser reports Clean/Replacement/Practice "
            "and 16 adjacent finite, non-silent 128-frame blocks after save, load, cancel, and confirmed overwrite."
        ),
        "visual_review": (
            "The fresh 800x900 screenshot shows the scene editor, focused Save button, slot/name fields, and visible "
            "Save, Load, Export, and Import actions. The 85,840 B image was visually reviewed, marked `-revied`, and "
            "removed by exact reviewed-scratch plan/apply; the empty task directory was separately planned and removed."
        ),
        "repository_checks": (
            "`web-test-ui14f63-tablet-scene-save-load-review`, `test-ui-review-artifact` (3/3), "
            "`test-reviewed-scratch` (6/6), `test-docs` (325/358), `research-verify`, JSON parsing, and "
            "`git diff --check` pass."
        ),
        "resources": (
            "This is browser-test and documentation work only; no production UI, DSP algorithm, processor state, "
            "callback work, effect memory, or playback latency changed."
        ),
        "publication": "The reusable tablet review target and this closeout are published on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "The native confirmation was opened and driven in Chromium through DevTools; OS-specific dialog appearance and interaction remain unverified.",
        "OS screen-reader behavior, physical output/listening, and target-device runtime/timing remain manual or gated.",
    ],
    "qualification": (
        "HeadlessChrome output is muted; finite non-silent blocks establish audio continuity, not human listening. "
        "DevTools-driven confirmation proves the browser confirm path and state result, not physical keyboard or OS dialog behavior."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser scene Save/Load overwrite review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f63" in line:
        raise ValueError("crosswalk row already contains UI-14f63")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("crosswalk row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_row(text, "| Configure scenes, switches and a safe performance view |", SCENE_EVIDENCE)
    return append_row(text, "| Verify responsive and accessible interaction |", RESPONSIVE_EVIDENCE)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f62:")]
    if len(matches) != 1 or any("UI-14f63:" in line for line in lines):
        raise ValueError(f"expected one UI-14f62 entry and no UI-14f63; found {len(matches)}")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f63 review target first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (527, 295, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f63 is already recorded in research-state")
    if "UI-14f62" not in crosswalk_text or "UI-14f63" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f62 state")
    if "UI-14f62" not in implementation_text or "UI-14f63" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f62 state")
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
        " UI-14f63 reviews tablet-width scene Save/Load: save/load Practice, recall Clean, cancel the first "
        "overwrite of Lead, then accept the second and verify Replacement. The same Guitar-TECHS source and Worklet "
        "remain active with finite, non-silent 128-frame blocks. Native confirmation was driven through DevTools; "
        "OS prompt pixels/interaction, screen-reader, physical output/listening, and device timing remain open."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f63")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published UI-14f63 review target")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on the UI-14f browser review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 528), ("active_goal_checkpoints", 296)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f63 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f63 record")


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
    if SCENE_EVIDENCE not in crosswalk or RESPONSIVE_EVIDENCE not in crosswalk or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk/checklist is missing UI-14f63 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f63 tablet scene Save/Load evidence and research checkpoint verified on synchronized main.")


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
        print("UI-14f63 closeout: completed 527 -> 528; active goal 295 -> 296; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f63 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f63 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f63 plan")
        print("UI-14f63 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if (current_state, current_crosswalk, current_implementation) != (
        base_state_text, base_crosswalk, base_implementation,
    ):
        if (current_state, current_crosswalk, current_implementation) == (state_text, crosswalk, implementation):
            print("UI-14f63 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f63 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f63_tablet_scene_save_load_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from exc
