#!/usr/bin/env python3
"""Record the verified compact scene assignment and Perform browser review."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

from record_zoom_b1on_role_crosswalk_checkpoint import insert_record, replace_top_level_value


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "38542e227d7e6e041b44d82dd99ac19acdd2dcdf"
PREVIOUS_NAME = "Flagship compact saved-preset Open and Apply review — UI-14f44"
NAME = "Flagship compact scene assignment and Perform review — UI-14f45"
NEXT_FEATURE = (
    "UI-14f46: review the browser scene-library keyboard Export, import request, backup restore preview, Cancel, "
    "and confirmed restore at 320x700. Preserve the saved scene rows and focus, keep the same Guitar-TECHS "
    "source/Worklet and local-only boundaries, and reuse UI-14f28 behavior coverage. Screen-reader, physical "
    "controller, output/listening, and device-timing checks remain open."
)
STATUS = (
    "At 320x700, keyboard focus stays visible through all eight switch assignments and Reset, Perform recall, "
    "Stop, Panic mute, Escape, and reopen. Reset feedback fits between sticky navigation and the viewport edge. "
    "Scene recall, mute/release, assignment save/failure/reset, and Stop preserve the expected scene state and "
    "same-source Guitar-TECHS audio continuity."
)

SCENE_PENDING = (
    "UI-14f42 will review A–B loop navigation and target visibility at phone and desktop widths, "
    "reusing published loop playback/marking tests."
)
SCENE_EVIDENCE = (
    "UI-14f45 reviews compact scene assignment and Perform at 320×700. Real keyboard focus remains visible on "
    "all eight assignment selects, Reset, populated Clean/Lead scene tiles, Stop, Panic mute, Escape return, and "
    "reopen. Save, rejected storage, and reset leave all scene slots intact. Reset feedback is fully inside the "
    "viewport at y=438.5–478.5, below the sticky bar at y=63 and above the 700 px viewport edge. The same "
    "Guitar-TECHS source and Worklet produce 16 adjacent finite, non-silent 128-frame stereo blocks after each "
    "assignment save/failure/reset and live recall/mute release; Panic mute tail peak is zero. Both fresh "
    "captures were inspected, marked `-revied`, and removed through exact reviewed-scratch plan/apply, along with "
    "the empty output directory. No production UI, effect DSP, memory, or playback latency changed. Physical "
    "footswitch feedback, screen-reader behavior, output/listening, and device timing remain open. UI-14f46 will "
    "review compact scene-library Export, import, and restore."
)
RESPONSIVE_PENDING = "UI-14f45 will review compact scene assignment and Perform."
RESPONSIVE_EVIDENCE = (
    "UI-14f45 verifies compact scene assignment and Perform at 320×700. Every focused assignment and Perform "
    "control stays inside the viewport below sticky navigation. Eight slots retain their order after assignment "
    "save, simulated storage failure, and Reset; Reset feedback fits fully at y=438.5–478.5. Clean/Lead recall, "
    "Panic mute/release, Stop, Escape focus return, and reopen preserve the same Guitar-TECHS source/Worklet "
    "with 16 adjacent finite, non-silent stereo blocks at each checked transition and a zero mute-tail peak. "
    "Both captures were inspected, marked `-revied`, and removed through exact reviewed-scratch plan/apply; the "
    "empty directory was separately planned and removed. `web-js-check`, artifact 3/3, cleanup 6/6, and "
    "`git diff --check` pass. Implementation `38542e227d7e6e041b44d82dd99ac19acdd2dcdf` is published on "
    "upstream `main`. No production UI, DSP, memory, or playback latency changed. UI-14f46 will review compact "
    "scene-library Export/import/restore at 320×700."
)
VISUAL_ITEM = (
    "- [x] UI-14f45: `make -s web-test-ui14f45-compact-scene-review` passes at 320×700 with local stereo "
    "Guitar-TECHS DI. Real keyboard focus stays inside the viewport for all eight assignment fields, Reset, "
    "Clean/Lead Perform tiles, Stop, Panic mute, Escape focus return, and reopen. Assignment save, simulated "
    "storage failure, and Reset preserve all eight scene slots. Reset feedback is visible at y=438.5–478.5, "
    "below sticky navigation at y=63 and above the 700 px viewport edge. The same source and Worklet produce "
    "16 adjacent finite, non-silent 128-frame stereo blocks after assignment save/failure/reset and live "
    "recall/mute release; mute-tail peak is zero. Both fresh captures were visually inspected, marked `-revied`, "
    "and removed through exact reviewed-scratch plan/apply; the empty output directory was separately planned "
    "and removed. `web-js-check`, artifact 3/3, cleanup 6/6, and `git diff --check` pass. Implementation "
    "`38542e227d7e6e041b44d82dd99ac19acdd2dcdf` and this crosswalk/research checkpoint are published on "
    "upstream `main`. This adds browser acceptance coverage only; no production UI, DSP, memory, or playback "
    "latency changed. Screen-reader, physical footswitch, output/listening, quiet-host, and device-timing checks "
    "remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser scene assignment and Perform keyboard/live-audio review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md Stadium/Prime/XR1 scene, switch, and safe-Perform crosswalk; "
            "published UI-14f25/f26/f40 behavior and compatibility coverage reused."
        ),
        "runtime": (
            "HeadlessChrome 151 on Linux at 320x700 with local stereo Guitar-TECHS DI; browser output muted."
        ),
    },
    "feature": (
        "Review compact keyboard access to eight scene-switch assignments, saved/failure/reset feedback, "
        "Perform recall, Stop, Panic mute, and focus return while local processed guitar audio continues."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f45-compact-scene-review` passes both assignment and Perform flows at "
            "320x700. It verifies visible keyboard focus through eight switch fields, Reset, Clean/Lead recall, "
            "Stop, Panic mute/release, Escape, and reopen. Assignment save, simulated storage failure, and Reset "
            "preserve the eight scene slots. Reset status bounds are y=438.5–478.5, with sticky navigation at "
            "y=63 and viewport height 700. The same Guitar-TECHS source and Worklet yield 16 adjacent finite, "
            "non-silent 128-frame stereo blocks after assignment save/failure/reset and each live scene or mute "
            "release. Panic mute tail peak is zero."
        ),
        "visual_review": (
            "The fresh 320x700 assignment capture shows all eight fields, focused Reset, and the complete saved "
            "status. The Perform capture shows Clean/Lead, Stop, Panic mute, and focused Exit. Both were "
            "inspected, marked `-revied`, and removed through exact reviewed-scratch plan/apply; the empty output "
            "directory was also planned and removed. No image or video is tracked."
        ),
        "repository_checks": (
            "`make -s web-js-check test-ui-review-artifact test-reviewed-scratch` passes (3/3 artifact, "
            "6/6 cleanup), as does `git diff --check`. The implementation commit is verified on upstream `main` "
            "at zero ahead/behind."
        ),
        "resources": (
            "Only browser acceptance coverage, test focus behavior, and its Make capture entry point changed. "
            "No production UI, effect DSP, callback work, processor state, buffer, memory use, or playback latency "
            "changed."
        ),
        "publication": (
            "Compact scene/Perform review implementation 38542e227d7e6e041b44d82dd99ac19acdd2dcdf and this "
            "crosswalk/research closeout are published on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Physical footswitch labeling and assignment, screen-reader behavior, and human listening remain unverified.",
        "Physical output routing and target-device timing remain manual/device gated.",
        "The quiet-host-gated UI-14d2b suite and separate SYN-05/PitchEngine profiles remain deferred; do not retry a failed gated request.",
    ],
    "qualification": (
        "HeadlessChrome output is muted; finite non-silent blocks verify state and continuity, not human listening. "
        "The keyboard and viewport checks do not establish physical footswitch feedback, screen-reader behavior, "
        "hardware output, or target-device timing."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser scene assignment and Perform keyboard/live-audio review",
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
    text = replace_once(text, SCENE_PENDING, SCENE_EVIDENCE, "scene/Perform continuation")
    text = replace_once(text, RESPONSIVE_PENDING, RESPONSIVE_EVIDENCE,
                        "responsive review continuation")
    marker = "\nClose each item only after its screenshot is inspected"
    return replace_once(text, marker, "\n" + VISUAL_ITEM + marker, "visual checklist insertion point")


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f44:")]
    if len(matches) != 1 or "UI-14f45:" in text:
        raise ValueError(f"expected one UI-14f44 entry and no UI-14f45; found {len(matches)}")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the published UI-14f45 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (509, 277, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f45 is already recorded in research-state")
    if SCENE_PENDING not in crosswalk_text or RESPONSIVE_PENDING not in crosswalk_text:
        raise ValueError("published crosswalk does not leave the UI-14f45 review pending")
    if "UI-14f45:" in implementation_text:
        raise ValueError("implementation checklist already contains UI-14f45")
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
        " UI-14f45 reviews compact 320x700 assignment and Perform keyboard flow. All eight assignments, Reset, "
        "Clean/Lead recall, Stop, Panic mute/release, Escape and reopen keep visible focus. Assignment save, "
        "simulated storage failure and Reset preserve the eight scene slots; the saved status fits fully below "
        "sticky navigation. Same-source Guitar-TECHS playback remains finite and non-silent around each tested "
        "transition, with zero mute-tail peak. Screenshots were reviewed, marked -revied, and removed by exact "
        "plan/apply. No DSP, production UI, memory, or playback latency changed. Next: compact scene-library "
        "Export/import/restore at 320x700. Physical controls, screen reader, output/listening, and device timing "
        "remain open."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f45")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f46")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 510), ("active_goal_checkpoints", 278)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f45 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f45 record")


def write_atomic(path: Path, text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}.ui14f45-", suffix=".tmp", delete=False,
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
        raise ValueError("published flagship crosswalk is missing UI-14f45 evidence")
    if VISUAL_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f45")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f45 crosswalk and research checkpoint verified on synchronized main.")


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
        print(
            f"UI-14f45: completed 509 -> 510; active goal 277 -> 278; "
            "preserve 19 independent items. Record compact scene assignment and Perform evidence."
        )
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f45 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f45 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f45 plan")
        print("UI-14f45 documents, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current_state != base_state_text or current_crosswalk != base_crosswalk or \
            current_implementation != base_implementation:
        if current_state == state_text and current_crosswalk == crosswalk and \
                current_implementation == implementation:
            print("UI-14f45 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f45 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f45_compact_scene_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
