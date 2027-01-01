#!/usr/bin/env python3
"""Record the verified Three-Stage Distortion preset/scene persistence review."""

from __future__ import annotations

import copy
from datetime import datetime
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

from record_ui14f105_crosswalk_closeout_checkpoint import validate_crosswalk
from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
DATE = "2027-01-02"
TIMEZONE = ZoneInfo("Asia/Singapore")
TASK_STARTED = datetime(2027, 1, 2, 3, 16, tzinfo=TIMEZONE)
COMPLETED_AT = datetime(2027, 1, 2, 4, 8, tzinfo=TIMEZONE)
BASE_HEAD = "1df5211d896e2b868d8796af14c95ce5bbff668c"
PREVIOUS_NAME = "Flagship browser Three-band Compressor keyboard review — UI-14f120"
NAME = "Three-Stage Distortion Save Rig and scene persistence — UI-14d90"
NEXT_FEATURE = (
    "Continue UI-14 from the refreshed task checklist after UI-14d90. UI-14d2b remains deferred until the "
    "quiet-host gate clears; do not run gated timing or device checks. Keep UI-14f121 blocked until an existing "
    "browser is available for a visual-only check; do not retry or repeat Chorus-with-playback. Continue any "
    "independent unblocked browser work."
)

STATUS = (
    "Browser/WASM Save Rig and scene persistence for the existing project-authored Three-Stage Distortion is "
    "verified at 390x844 and 1280x900. All eight controls round-trip through an IndexedDB preset; opening a "
    "saved copy leaves live settings and the local Guitar-TECHS source/Worklet unchanged until explicit Apply. "
    "Schema 27 scenes save and restore the controls, schema 26 retains its legacy drive shape, and incomplete "
    "schema 27 state is rejected. Native preset/share/runtime tests and the MinGW Windows cross-build pass."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset and scene persistence review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md Three-stage distortion row and existing UI-14c92 review. "
            "This checkpoint covers saved-rig and scene persistence only; the effect remains project-authored."
        ),
        "runtime": (
            "Headless Chromium on Linux with the local Guitar-TECHS-backed Three-Stage Distortion route at "
            "390x844 and 1280x900. Browser output was muted; no physical endpoint was used."
        ),
    },
    "feature": (
        "Persist all eight existing Three-Stage Distortion controls in local saved-rig presets, scenes, and "
        "portable shares, including strict native validation and explicit review/Apply behavior."
    ),
    "project_controls": (
        "The existing Drive & fuzz picker ID 80 retains project defaults and ranges for Drive, Drive 2, Bass, "
        "Mid, Treble, Bright 1/2, and Level. No effect, DSP topology, or picker membership changed."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14d90-mercator-persistence-review passes its web-js-check prerequisite and four "
            "HeadlessChrome cases at 390x844/1280x900. The local Guitar-TECHS test verifies the eight typed values "
            "in IndexedDB, Open-for-review without changing live settings/source/Worklet, explicit Apply, schema-27 "
            "scene save/load, schema-26 legacy shape, and rejection of incomplete schema-27 state. "
            "make -s web-test-preset-process-order passes 59/59; web-test-preset-share passes. "
            "make -s test-preset-document test-preset-share test-preset-graph-runtime passes all three CTest cases. "
            "make -s windows-cross-build compiles all 136 MinGW targets."
        ),
        "visual_review": (
            "Fresh 390x844 and 1280x900 Save Rig and scene captures were inspected. The phone Save Rig view shows "
            "the name, save action, and status; the scene controls remain vertically scrollable without horizontal "
            "clipping. Desktop views show the saved effect and all eight scene slots. Captures were marked `-revied` "
            "and removed through exact reviewed-scratch plan/apply; the empty task directory was separately planned "
            "and removed. No screenshot or video is tracked."
        ),
        "resources": (
            "Persistence/schema and capture-harness changes add no effect DSP, callback work, processor state, audio "
            "buffer, endpoint conversion, or fixed latency. Existing Three-Stage Distortion state is unchanged. "
            "HeadlessChrome callback percentages are timer-quantized/noisy and are not a target-device CPU estimate."
        ),
        "windows": (
            "MinGW cross-build passes all 136 configured targets, including the Windows live host. No Wine-specific "
            "Mercator run or physical Windows audio endpoint was used for this persistence checkpoint."
        ),
        "publication": (
            f"Implementation {BASE_HEAD} is published on upstream main; this research/checklist closeout is its "
            "direct successor."
        ),
    },
    "remaining": [
        "UI-14d2b is deferred until its recorded quiet-host gate clears; no gated timing run was started.",
        "Physical Windows/Linux/Android endpoint behavior, sustained target-device timing, and human listening remain manual.",
        "The broader UI-14 parent remains open; preserve the independent footswitch, expression-volume, and general research queues.",
    ],
    "qualification": (
        "This is a persistence and browser-flow checkpoint for the project-authored Three-Stage Distortion, not a "
        "fresh audit of every flagship effect and not Line 6 DSP, settings, circuit, or sound parity. Automated local "
        "playback does not establish human listening or physical-device behavior. UI-14f121 remains blocked under its "
        "prior prompt-policy rejection and absent-browser prerequisite; it was not retried."
    ),
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}


def completion_line() -> str:
    minutes = max(0, int((COMPLETED_AT - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {COMPLETED_AT:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14d90: "
        "Three-Stage Distortion ID 80 now saves and restores all eight controls through browser presets and "
        "schema-27 scenes; schema-26 legacy drive shape remains valid. The local Guitar-TECHS browser test verifies "
        "IndexedDB Save/Open-for-review/explicit Apply, source/Worklet continuity, scene recall, and invalid-state "
        "rejection at phone and desktop sizes. `make -s web-test-preset-process-order` passes 59/59, "
        "`web-test-preset-share` passes, native preset/document/share/runtime tests pass, and Windows MinGW builds "
        "136/136 targets. Four captures were visually reviewed, marked `-revied`, and removed via exact "
        "reviewed-scratch plan/apply. No DSP/state/latency changed; Chrome timing is not device CPU. Commit "
        f"`{BASE_HEAD}` is published on `main`; this docs closeout is its successor. Quiet-host/device/listening gates "
        "remain open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith("- [x] UI-14d89 Note Generator")]
    if len(matches) != 1 or "UI-14d90:" in text:
        raise ValueError("implementation checklist is not at the expected pre-UI-14d90 state")
    lines.insert(matches[0] + 1, completion_line() + "\n")
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines) if line.startswith("| Three-stage distortion |")]
    if len(rows) != 1 or "UI-14d90" in lines[rows[0]]:
        raise ValueError("Three-stage distortion crosswalk row is missing or already updated")
    evidence = (
        " UI-14d90 verifies all eight existing controls through IndexedDB Save/Open-for-review/explicit Apply and "
        "schema-27 scene save/load; schema-26 legacy drive shape remains accepted and incomplete v27 state is rejected. "
        "The same local Guitar-TECHS source and Worklet stay unchanged until Apply. Native document/share/runtime tests "
        "pass and MinGW compiles all 136 targets. Four phone/desktop Save Rig and scene captures were inspected and "
        "removed through exact reviewed-scratch plan/apply. Persistence adds no DSP/state/latency; timing, physical "
        "output, and listening remain unverified. This is not Mercator DSP/settings/sound parity."
    )
    line = lines[rows[0]]
    newline = "\n" if line.endswith("\n") else ""
    content = line[:-1] if newline else line
    if not content.endswith(" |"):
        raise ValueError("Three-stage distortion crosswalk row has an unexpected terminator")
    lines[rows[0]] = content[:-2] + evidence + " |" + newline
    return "".join(lines)


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(
            isinstance(item, dict) and item.get("name") == NAME for item in rows
        ):
            raise ValueError(f"{key} is invalid or already includes UI-14d90")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14d90 closes only the existing Three-Stage Distortion preset/scene persistence item. Keep UI-14d2b "
        "deferred until its quiet-host gate clears and keep UI-14f121 blocked pending an existing browser; do not "
        "retry its rejected Chorus-with-playback request."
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
        raise ValueError("serialized UI-14d90 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14d90")
    if state.get("previous_checkpoint_commit") != BASE_HEAD or state.get("continuation_cursor", {}).get(
        "next_feature"
    ) != NEXT_FEATURE:
        raise ValueError("checkpoint lineage or UI-14 continuation is incorrect")
    if counts != (586, 354, 19):
        raise ValueError(f"research checkpoint counts differ from expected closeout: {counts}")


def base_inputs(*, allow_applied: bool = False) -> tuple[dict[str, object], str, str, str, bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14d90 implementation must match upstream main")
    status_paths = {
        line.split(maxsplit=1)[1]
        for line in git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    }
    expected_paths = {
        "Makefile", "make/research.mk", "scripts/record_ui14d90_mercator_persistence_checkpoint.py",
    }
    applied_paths = expected_paths | {
        "FLAGSHIP_EFFECT_COMPARISON.md", "IMPLEMENTATION_CHECKLIST.md", "research-state.json",
    }
    if (status_paths != expected_paths and (not allow_applied or status_paths != applied_paths)) or git(
        "diff", "--cached", "--name-only",
    ):
        raise ValueError(f"worktree must contain only the UI-14d90 checkpoint files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (585, 353, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    if "UI-14d89 Note Generator" not in implementation_text or "UI-14d90:" in implementation_text:
        raise ValueError("implementation checklist does not match pre-UI-14d90 state")
    validate_crosswalk(crosswalk_text)
    if "UI-14d90" in crosswalk_text:
        raise ValueError("flagship crosswalk already contains UI-14d90")
    return state, state_text, implementation_text, crosswalk_text, status_paths == applied_paths


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    if git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git") is False:
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "HEAD^") != BASE_HEAD or git("status", "--porcelain"):
        raise ValueError("published UI-14d90 closeout is not the clean direct successor of its implementation")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    if "UI-14d90:" not in implementation or "UI-14d90 verifies all eight existing controls" not in crosswalk:
        raise ValueError("published UI-14d90 checklist or crosswalk evidence is missing")
    print("Published UI-14d90 Three-Stage Distortion persistence closeout verified on synchronized main.")


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode == "verify":
        verify_published()
        return
    state, state_text, implementation_text, crosswalk_text, applied = base_inputs(
        allow_applied=mode == "test",
    )
    expected = updated_state(state)
    next_state_text = render_state_text(state_text, expected)
    next_implementation_text = update_implementation(implementation_text)
    next_crosswalk_text = update_crosswalk(crosswalk_text)
    verify_state(json.loads(next_state_text))
    validate_crosswalk(next_crosswalk_text)
    if mode == "plan":
        print("UI-14d90 Three-Stage Distortion persistence closeout plan:")
        print("  Record browser IndexedDB preset/scene round-trip, schema-26 compatibility, and strict schema-27 rejection")
        print("  Preserve project-authored qualification and quiet-host/device/listening gates")
        print("  research-state.json: completed 585 -> 586, active 353 -> 354, next research remains 19")
        return
    if mode == "test":
        if next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text:
            raise ValueError("UI-14d90 did not produce the expected documentation changes")
        if "UI-14d90:" not in next_implementation_text or "UI-14d90" not in next_crosswalk_text:
            raise ValueError("UI-14d90 evidence is missing from the checklist or crosswalk")
        if applied and (
            IMPLEMENTATION_PATH.read_text(encoding="utf-8") != next_implementation_text
            or CROSSWALK_PATH.read_text(encoding="utf-8") != next_crosswalk_text
            or STATE_PATH.read_text(encoding="utf-8") != next_state_text
        ):
            raise ValueError("applied UI-14d90 docs differ from the expected rendered checkpoint")
        print("UI-14d90 checkpoint plan, research-state JSON, checklist, and crosswalk validation pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied the UI-14d90 implementation, crosswalk, and research-state closeout.")
        return
    raise SystemExit("usage: record_ui14d90_mercator_persistence_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
