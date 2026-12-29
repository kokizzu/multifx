#!/usr/bin/env python3
"""Record and verify the tablet-width scene-library browser review."""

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
BASE_COMMIT = "af2c81fae5fd0bc7da0b853ae88a7a72ab3e7f37"
PREVIOUS_NAME = "Compact source-control names and playback accessibility review — UI-14f61"
NAME = "Flagship tablet scene-library restore review — UI-14f62"
NEXT_FEATURE = (
    "UI-14f: continue the next unreviewed browser/WASM flow against the flagship crosswalk; actual native file-picker, "
    "OS screen-reader, physical output/listening, and device checks remain manual or device-gated."
)
STATUS = (
    "At 800x900, the complete keyboard scene-library path exports the schema-v26 library, opens an injected backup, "
    "shows the eight-slot restore preview, cancels without changing the saved library, reopens, and restores the "
    "backup. The preview keeps the saved/backup columns, one orange Clear slot warning, focused Cancel, and Restore "
    "all visible inside the dialog. The same local Guitar-TECHS source and Worklet continue with finite, non-silent "
    "128-frame blocks after export, cancel, and restore."
)
SCENE_EVIDENCE = (
    " UI-14f62 verifies the full scene-library keyboard path at 800x900: export schema-v26 JSON, inject an import, "
    "inspect all eight saved/backup rows, cancel without storage mutation, reopen, and restore. The preview shows "
    "the single orange Clear slot warning with focused Cancel and Restore all inside the dialog. The same local "
    "Guitar-TECHS source and Worklet retain finite, non-silent stereo blocks after export, cancel, and restore. "
    "The import file is injected by the browser test; native file-picker behavior remains unverified."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f62 adds the complete eight-slot scene-library restore-preview keyboard flow at 800x900 tablet width. "
    "All rows, headings, the orange destructive-clear warning, focused Cancel, and Restore all fit within the "
    "viewport; browser assertions check dialog/table bounds, focus, action sizes, and horizontal overflow. Same-source "
    "Guitar-TECHS playback remains finite and non-silent through export, cancel, and confirmed restore."
)
VISUAL_ITEM = (
    "- [x] UI-14f62: `make -s web-test-ui14f62-tablet-scene-library-review` passes at 800x900. Real keyboard events "
    "export the schema-v26 scene library, open an injected backup, review all eight saved/backup rows including one "
    "orange Clear slot warning, Cancel without mutation, reopen, and restore. Assertions check dialog and table "
    "bounds, visible Cancel/Restore focus, at-least-44px actions, no horizontal overflow, and finite, non-silent "
    "128-frame blocks from the same Guitar-TECHS source and Worklet after export, cancel, and restore. The 800x900 "
    "capture shows the centered preview and both actions wholly inside the viewport; it was visually inspected, "
    "marked `-revied`, and removed through exact reviewed-scratch plan/apply (88,343 B SHA256 "
    "`1b122b10f5771c5e86f838b2fd6f4b6e69132417f4a0feacef23ce9beedbe250`). Browser-injected file selection does not "
    "verify a native picker. No production UI, DSP, memory, or playback latency changed."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser scene-library restore review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md scene/performance and responsive/accessibility rows; prior compact "
            "scene-library route UI-14f46 and scene Save/Load UI-14f47."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 800x900, muted output, local stereo Guitar-TECHS DI fixture "
            "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav."
        ),
    },
    "feature": (
        "Review the complete eight-slot scene-library export/import/restore keyboard route at tablet width while "
        "local processed guitar playback remains active."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f62-tablet-scene-library-review` passes at 800x900 with `web-js-check` as a "
            "prerequisite. The browser exports tabletfx-effect-scenes-v26.json, opens an in-test injected backup, "
            "checks eight rows and exactly one cleared populated slot, cancels without storage mutation, reopens, "
            "and confirms restore. Output reports the restored names, same Guitar-TECHS source/Worklet, and finite "
            "non-silent 128-frame stereo blocks after export, cancel, and restore."
        ),
        "visual_review": (
            "The 800x900 screenshot shows a centered restore dialog with all eight saved/backup rows, visible orange "
            "Clear slot warning, focused Cancel, and Restore all within the viewport. The 88,343 B image was "
            "visually reviewed, marked `-revied`, and removed by exact reviewed-scratch plan/apply; the empty task "
            "directory was separately planned and removed."
        ),
        "repository_checks": (
            "`web-test-ui14f62-tablet-scene-library-review`, `test-docs` (325/358), `research-verify`, "
            "`test-ui-review-artifact` (3/3), `test-reviewed-scratch` (6/6), JSON parsing, and `git diff --check` pass."
        ),
        "resources": (
            "This is browser-test and documentation work only; no production UI, DSP algorithm, processor state, "
            "callback work, effect memory, or playback latency changed."
        ),
        "publication": "The reusable tablet review target and this closeout are published on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "The browser test injects the selected backup; it does not verify native file-picker presentation or accessibility.",
        "OS screen-reader behavior, physical output/listening, and target-device runtime/timing remain manual or gated.",
    ],
    "qualification": (
        "HeadlessChrome output is muted; finite non-silent blocks establish audio continuity, not human listening. "
        "The injected file selection and browser focus checks do not establish native picker or OS screen-reader behavior."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser scene-library restore review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f62" in line:
        raise ValueError("crosswalk row already contains UI-14f62")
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
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f61:")]
    if len(matches) != 1 or any("UI-14f62:" in line for line in lines):
        raise ValueError(f"expected one UI-14f61 entry and no UI-14f62; found {len(matches)}")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f62 review target first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (526, 294, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f62 is already recorded in research-state")
    if "UI-14f61" not in crosswalk_text or "UI-14f62" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f61 state")
    if "UI-14f61" not in implementation_text or "UI-14f62" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f61 state")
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
        " UI-14f62 reviews the complete eight-slot scene-library keyboard export/import/restore flow at 800x900. "
        "The modal and table remain within the viewport; the clear warning and both actions are visible, and local "
        "Guitar-TECHS audio remains finite and non-silent after export, cancel, and restore. File selection is "
        "injected in the browser test. Native file picker, OS screen reader, physical output/listening, and device "
        "timing remain open."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f62")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published UI-14f62 review target")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on the UI-14f browser review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 527), ("active_goal_checkpoints", 295)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f62 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f62 record")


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
        raise ValueError("published crosswalk/checklist is missing UI-14f62 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f62 tablet scene-library evidence and research checkpoint verified on synchronized main.")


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
        print("UI-14f62 closeout: completed 526 -> 527; active goal 294 -> 295; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f62 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f62 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f62 plan")
        print("UI-14f62 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if (current_state, current_crosswalk, current_implementation) != (
        base_state_text, base_crosswalk, base_implementation,
    ):
        if (current_state, current_crosswalk, current_implementation) == (state_text, crosswalk, implementation):
            print("UI-14f62 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f62 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f62_tablet_scene_library_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from exc
