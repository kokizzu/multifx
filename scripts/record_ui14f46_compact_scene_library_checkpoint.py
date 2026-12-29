#!/usr/bin/env python3
"""Record the verified compact scene-library browser review."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "aa80b2eeddba065312fdacb05c1e96d3b6920eb5"
PREVIOUS_NAME = "Flagship compact scene assignment and Perform review — UI-14f45"
NAME = "Flagship compact scene-library Export/import/restore review — UI-14f46"
NEXT_FEATURE = (
    "UI-14f47: review compact scene Save/Load, overwrite confirmation, and focus recovery at 320x700. "
    "Reuse UI-14f27 behavior coverage, preserve scene rows and local Guitar-TECHS source/Worklet, and "
    "keep native confirmation, screen-reader, physical-controller, output/listening, and device-timing "
    "checks explicitly gated."
)
STATUS = (
    "At 320x700, the scene-library keyboard flow keeps all eight saved rows and focused actions visible "
    "through Export, Import request, restore preview, Cancel, and confirmed restore. The same local "
    "Guitar-TECHS source and Worklet continue with finite, non-silent output."
)

SCENE_PENDING = "UI-14f46 will review compact scene-library Export, import, and restore."
SCENE_EVIDENCE = (
    "UI-14f46 verifies compact scene-library Export/import/restore at 320×700. Keyboard focus stays visible "
    "through Manage scenes, slot selection, name entry, Save/Load/Export/Import, backup preview, Cancel, and "
    "confirmed Restore. Export retains all eight schema-v26 slots; the preview shows backup/current names and "
    "the orange Clear slot warning. Cancel preserves storage and returns focus to Import; confirmed restore "
    "reinstates the backup names and switch labels. The same local Guitar-TECHS source and Worklet continue "
    "through export, cancel, and restore with finite, non-silent blocks. The 390×844 keyboard/mobile "
    "regression passes. Captures were visually inspected, marked `-revied`, and removed through exact "
    "reviewed-scratch plan/apply; output directories were also removed. Native picker interaction, "
    "screen-reader behavior, physical output/listening, and device timing remain unverified."
)
RESPONSIVE_PENDING = "UI-14f46 will review compact scene-library Export/import/restore at 320×700."
RESPONSIVE_EVIDENCE = (
    "UI-14f46 checks the compact 320×700 scene-library flow: all eight saved rows and keyboard-focused "
    "actions remain visible through Export, Import request, restore preview, Cancel, and confirmed restore. "
    "The same Guitar-TECHS source and Worklet yield finite, non-silent output through each action. The "
    "390×844 keyboard/mobile regression also passes. Fresh screenshots were inspected, marked `-revied`, "
    "and removed with exact reviewed-scratch plan/apply; exact output directories were removed too. The "
    "browser-injected file selection does not verify the native file picker. Screen-reader, physical output, "
    "human listening, and target-device timing remain open."
)
VISUAL_ITEM = (
    "- [x] UI-14f46: `make -s web-test-ui14f46-compact-scene-library-review` passes at 320×700 with local "
    "stereo Guitar-TECHS DI, and `make -s web-test-scene-library-keyboard-mobile-review` passes at 390×844. "
    "Keyboard focus remains visible through all eight scene rows, Save/Load/Export/Import, restore preview, "
    "Cancel, and Restore. Export contains the schema-v26 eight-slot library; the preview shows the empty-slot "
    "warning; Cancel preserves storage and returns focus; confirmed restore reinstates backup names and "
    "switch labels. The same Guitar-TECHS source and Worklet yield finite, non-silent blocks after export, "
    "cancel, and restore. Fresh screenshots were visually inspected, marked `-revied`, and removed through "
    "exact reviewed-scratch plan/apply, with both empty output directories separately reviewed and removed. "
    "`web-js-check`, artifact 3/3, cleanup 6/6, and `git diff --check` pass. Implementation "
    "`aa80b2eeddba065312fdacb05c1e96d3b6920eb5` and this crosswalk/research closeout are published on "
    "upstream `main`. Native file-picker interaction, screen-reader behavior, physical output/listening, "
    "and device timing remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser scene-library keyboard and local-audio review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md scene/save/import and responsive-access crosswalk; "
            "UI-14f28 and UI-14f46 browser coverage."
        ),
        "runtime": "HeadlessChrome 151 on Linux at 320x700 and 390x844 with local Guitar-TECHS DI; browser output muted.",
    },
    "feature": (
        "Review the compact scene library's keyboard-visible Export, Import request, backup preview, Cancel, "
        "and confirmed restore while local processed guitar audio continues."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f46-compact-scene-library-review` passes at 320x700 and "
            "`make -s web-test-scene-library-keyboard-mobile-review` passes at 390x844. The flows verify "
            "eight schema-v26 slots, visible focus for scene/library actions, preview names and Clear slot "
            "warning, Cancel storage preservation and focus return, confirmed restore and updated switch "
            "labels, plus finite non-silent local Guitar-TECHS blocks after export, cancel, and restore."
        ),
        "visual_review": (
            "The fresh 320x700 capture shows all eight rows, the complete orange warning, and visible Cancel/Restore "
            "controls; the 390x844 regression capture was also inspected. Both were marked `-revied` and removed "
            "through exact reviewed-scratch plan/apply, followed by separately planned removal of their empty dirs."
        ),
        "repository_checks": (
            "`make -s web-js-check test-ui-review-artifact test-reviewed-scratch` passes (3/3 artifact, "
            "6/6 cleanup), along with `git diff --check`. Native file selection was injected by the browser test; "
            "the native file picker is not claimed as verified."
        ),
        "resources": (
            "This checkpoint records browser acceptance only; it changes no production UI, effect DSP, callback "
            "work, processor state, buffer, memory use, or playback latency."
        ),
        "publication": (
            "Compact scene-library browser review implementation aa80b2eeddba065312fdacb05c1e96d3b6920eb5 and "
            "this crosswalk/research closeout are published on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Native file-picker, screen-reader, physical controller/output, and human listening behavior remain unverified.",
        "Target-device timing and the separately quiet-host-gated suites remain deferred; do not retry a failed gated request.",
    ],
    "qualification": (
        "HeadlessChrome output is muted; finite non-silent blocks verify state and continuity, not human listening. "
        "Browser-injected file selection does not establish native picker behavior, and viewport/keyboard checks "
        "do not establish screen-reader or hardware behavior."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser scene-library keyboard and local-audio review",
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise ValueError(f"expected one {label}, found {count}")
    return text.replace(old, new, 1)


def read_at(head: str, path: str) -> str:
    return subprocess.run(
        ["git", "show", f"{head}:{path}"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout


def update_crosswalk(text: str) -> str:
    text = replace_once(text, SCENE_PENDING, SCENE_EVIDENCE, "scene-library continuation")
    text = replace_once(text, RESPONSIVE_PENDING, RESPONSIVE_EVIDENCE,
                        "responsive review continuation")
    marker = "\nClose each item only after its screenshot is inspected"
    return replace_once(text, marker, "\n" + VISUAL_ITEM + marker, "visual checklist insertion point")


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f45:")]
    if len(matches) != 1 or "UI-14f46:" in text:
        raise ValueError(f"expected one UI-14f45 entry and no UI-14f46; found {len(matches)}")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the published UI-14f46 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (510, 278, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f46 is already recorded in research-state")
    if SCENE_PENDING not in crosswalk_text or RESPONSIVE_PENDING not in crosswalk_text:
        raise ValueError("published crosswalk does not leave the UI-14f46 review pending")
    if "UI-14f46:" in implementation_text:
        raise ValueError("implementation checklist already contains UI-14f46")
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
        " UI-14f46 verifies compact 320x700 keyboard scene-library Export/Import/restore, the eight saved rows, "
        "Clear slot preview, Cancel storage/focus preservation, confirmed restore, and local Guitar-TECHS "
        "continuity; 390x844 regression also passes. Captures were reviewed, marked -revied and removed through "
        "exact plan/apply. Native file picker, screen-reader, physical output/listening, and device timing remain "
        "open. Next: compact scene Save/Load and overwrite confirmation at 320x700."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f46")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f47")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 511), ("active_goal_checkpoints", 279)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f46 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f46 record")


def write_atomic(path: Path, text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}.ui14f46-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, path)
        temporary_path = None
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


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
        raise ValueError("published flagship crosswalk is missing UI-14f46 evidence")
    if VISUAL_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f46")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f46 crosswalk and research checkpoint verified on synchronized main.")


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
        print("UI-14f46: completed 510 -> 511; active goal 278 -> 279; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f46 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f46 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f46 plan")
        print("UI-14f46 docs, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current_state != base_state_text or current_crosswalk != base_crosswalk or \
            current_implementation != base_implementation:
        if current_state == state_text and current_crosswalk == crosswalk and \
                current_implementation == implementation:
            print("UI-14f46 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f46 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f46_compact_scene_library_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
