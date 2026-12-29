#!/usr/bin/env python3
"""Record and verify the tablet-width preset draft recovery browser review."""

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
BASE_COMMIT = "4575cf9a3d058eb0bba02016c225be310cf30a21"
PREVIOUS_NAME = "Flagship tablet scene Save/Load overwrite review — UI-14f63"
NAME = "Flagship tablet preset draft recovery review — UI-14f64"
NEXT_FEATURE = (
    "UI-14: continue the next unreviewed browser/WASM flow against the flagship crosswalk; native screen-reader, "
    "physical output/listening, and device checks remain manual or device-gated."
)
STATUS = (
    "At 800x900, the browser preset recovery prompt displays the unsaved Rig order draft and separates Review draft "
    "from Discard draft. The hint states that Review restores the edited copy while live audio stays unchanged until "
    "Apply. Automated recovery coverage verifies reload, cancel-preserves-draft, malformed-draft rejection, review "
    "without live-audio application, reset/undo, and confirmed discard."
)
PRESET_EVIDENCE = (
    " UI-14f64 reviews the unsaved preset recovery prompt at 800x900. It shows the Rig order draft, explains that "
    "Review restores the edited copy while audio stays unchanged until Apply, and exposes Review draft and Discard "
    "draft actions. Automated coverage checks reload recovery, cancel preserving the draft, malformed-draft rejection, "
    "review without live-audio application, reset/undo, and confirmed discard. The reviewed capture was marked "
    "`-revied` and removed through exact reviewed-scratch plan/apply. The harness-prepared prompt does not establish "
    "OS crash recovery or native screen-reader behavior."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f64 adds tablet-width preset-draft recovery evidence at 800x900: the title, draft name, explanatory hint, "
    "and both recovery actions fit without clipping; focused Review draft and both 44px-minimum actions remain "
    "visible. The capture was reviewed, marked `-revied`, and removed by exact plan/apply. This does not establish "
    "native screen-reader or OS crash-recovery behavior."
)
VISUAL_ITEM = (
    "- [x] UI-14f64: `make -s web-test-ui14f64-tablet-preset-recovery-review` passes at 800x900 with `web-js-check`. "
    "The recovery tests verify reload, Cancel preserving the draft, malformed-draft rejection, Review staging the "
    "edited copy without changing live audio, Reset/Undo, and confirmed discard. The fresh tablet capture shows "
    "Unsaved preset in this tab, the Rig order draft, the Apply boundary explanation, and focused Review draft plus "
    "Discard draft; no clipping is visible and CSS keeps both actions at least 44px high. The image was visually "
    "inspected, marked `-revied`, and removed using exact reviewed-scratch plan/apply (128,149 B SHA256 "
    "`5ec8caf23d9cbf24e600d5bca8821dadfbe4fa2a1fb3c87b497fe12a8ecb2661`). The screenshot harness prepares the "
    "prompt for visual inspection; behavioral assertions separately exercise recovery/discard. HeadlessChrome output "
    "is muted. Native crash recovery, OS screen-reader, physical output/listening, and target-device timing remain "
    "unverified. No production UI, DSP, memory, or playback latency changed."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser preset-draft recovery review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md saved-preset recovery and responsive/accessibility rows; preset recovery "
            "UI-14f18 and copy-recovery behavior UI-14d6."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 800x900, muted output, local stereo Guitar-TECHS DI fixture "
            "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav."
        ),
    },
    "feature": "Review the tablet-width unsaved preset draft recovery/discard prompt and its live-audio boundary.",
    "verification": {
        "automated": (
            "`make -s web-test-ui14f64-tablet-preset-recovery-review` passes with `web-js-check`. The recovery test "
            "reports reload=true, live=true, discardVerified=true and covers Cancel preserving the stored draft, "
            "malformed-draft rejection, Review staging the edited copy without changing live audio, Reset/Undo, and "
            "confirmed discard."
        ),
        "visual_review": (
            "The fresh 800x900 capture shows the recovery title, Rig order draft name, explanation that Review restores "
            "the edited copy while audio stays unchanged until Apply, and focused Review draft / Discard draft actions. "
            "The 128,149 B screenshot was visually reviewed, marked `-revied`, and removed by exact reviewed-scratch "
            "plan/apply (SHA256 5ec8caf23d9cbf24e600d5bca8821dadfbe4fa2a1fb3c87b497fe12a8ecb2661); the empty task "
            "directory was separately planned and removed."
        ),
        "repository_checks": (
            "`web-test-ui14f64-tablet-preset-recovery-review`, `test-docs`, `research-verify`, "
            "`test-ui-review-artifact`, `test-reviewed-scratch`, JSON parsing, and `git diff --check` pass."
        ),
        "resources": (
            "Browser test and documentation only; no production UI, DSP algorithm, processor state, callback work, "
            "effect memory, or playback latency changed."
        ),
        "publication": "The reusable tablet review target and this closeout are published on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "OS screen-reader behavior, physical output/listening, and target-device runtime/timing remain manual or gated.",
        "The prepared screenshot does not establish native crash recovery or the behavior of a browser/OS restart outside the automated session-storage test.",
    ],
    "qualification": (
        "HeadlessChrome output is muted. The visual harness prepares the recovery prompt for a stable screenshot after "
        "behavioral tests; it does not simulate an OS crash. Browser state assertions establish draft recovery and "
        "staging behavior, not physical listening or native assistive-technology behavior."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser preset-draft recovery review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f64" in line:
        raise ValueError("crosswalk row already contains UI-14f64")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("crosswalk row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_row(text, "| Save, import/export and recover a preset |", PRESET_EVIDENCE)
    return append_row(text, "| Verify responsive and accessible interaction |", RESPONSIVE_EVIDENCE)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f63:")]
    if len(matches) != 1 or any("UI-14f64:" in line for line in lines):
        raise ValueError(f"expected one UI-14f63 entry and no UI-14f64; found {len(matches)}")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f64 review target first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (528, 296, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f64 is already recorded in research-state")
    if "UI-14f63" not in crosswalk_text or "UI-14f64" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f63 state")
    if "UI-14f63" not in implementation_text or "UI-14f64" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f63 state")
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
        " UI-14f64 reviews the tablet-width preset recovery prompt: the edited copy is staged without applying audio; "
        "Cancel preserves the draft, malformed data is rejected, Reset/Undo behavior is checked, and confirmed discard "
        "clears the draft. The prepared screenshot is visual evidence only; native crash recovery, OS screen-reader, "
        "physical output/listening, and device timing remain open."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f64")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published UI-14f64 review target")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on the browser crosswalk review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 529), ("active_goal_checkpoints", 297)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f64 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f64 record")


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
    if PRESET_EVIDENCE not in crosswalk or RESPONSIVE_EVIDENCE not in crosswalk or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk/checklist is missing UI-14f64 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f64 tablet preset recovery evidence and research checkpoint verified on synchronized main.")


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
        print("UI-14f64 closeout: completed 528 -> 529; active goal 296 -> 297; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f64 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f64 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f64 plan")
        print("UI-14f64 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if (current_state, current_crosswalk, current_implementation) != (
        base_state_text, base_crosswalk, base_implementation,
    ):
        if (current_state, current_crosswalk, current_implementation) == (state_text, crosswalk, implementation):
            print("UI-14f64 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f64 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f64_tablet_preset_recovery_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from exc
