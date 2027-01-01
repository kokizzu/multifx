#!/usr/bin/env python3
"""Record the verified Through-Zero Flanger preset and scene persistence checkpoint."""

from __future__ import annotations

import copy
from datetime import datetime
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

from record_ui14d90_mercator_persistence_checkpoint import (
    git,
    insert_record,
    read_at,
    replace_top_level_value,
    validate_crosswalk,
    write_atomic,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
DATE = "2027-01-02"
TIMEZONE = ZoneInfo("Asia/Singapore")
TASK_STARTED = datetime(2027, 1, 2, 4, 8, tzinfo=TIMEZONE)
COMPLETED_AT = datetime.now(TIMEZONE).replace(second=0, microsecond=0)
BASE_HEAD = "23ca43e56536cc4a40f4038ee458fe42862d4470"
PREVIOUS_NAME = "Three-Stage Distortion Save Rig and scene persistence — UI-14d90"
NAME = "Through-Zero Flanger Save Rig and scene persistence — UI-14d91"
NEXT_FEATURE = (
    "Continue the next eligible UI-14 browser acceptance item from the refreshed checklist after UI-14d91. "
    "Keep UI-14d2b deferred until the recorded quiet-host gate clears and keep UI-14f121 blocked until an "
    "existing browser is available for its visual-only prerequisite; do not retry or repeat Chorus-with-playback. "
    "Preserve all physical-device, quiet-host, screen-reader, listening, Android, and desktop gates."
)
STATUS = (
    "Browser/WASM Save Rig and scene persistence for the existing project-authored Through-Zero Flanger at "
    "picker ID 81 is verified at 390x844 and 1280x900. All 24 controls round-trip through an IndexedDB preset; "
    "opening the saved copy leaves live settings and the local Guitar-TECHS source/Worklet unchanged until "
    "explicit Apply. Schema 28 scenes save and restore the controls, schema 27 preserves its Mercator-only "
    "shape, schema 26 retains its legacy drive shape, and incomplete schema 28 state is rejected. Portable "
    "sharing preserves all controls and scene overrides. Native preset/share/runtime tests and the MinGW "
    "Windows cross-build pass."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset and scene persistence review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md Flanger row and existing Through-Zero Flanger ID 81 records. "
            "This checkpoint verifies persistence for the existing project-authored effect; it adds no effect "
            "row or claimed Fractal DSP/settings/sound parity."
        ),
        "runtime": (
            "Headless Chromium on Linux with the local Guitar-TECHS-backed Mercator and Through-Zero Flanger "
            "route at 390x844 and 1280x900. Browser output was muted; no physical endpoint was used."
        ),
    },
    "feature": (
        "Persist all 24 existing Through-Zero Flanger controls in local saved-rig presets, schema-28 scenes, "
        "and portable shares, including strict native validation and explicit review/Apply behavior."
    ),
    "project_controls": (
        "The existing Modulation picker ID 81 keeps its project-authored Through-Zero Flanger controls, defaults, "
        "ranges, effect membership, category, and DSP. The v28 scene adds its ordered 24-value vector alongside "
        "the v27 Mercator vector; schemas 26 and 27 keep their prior accepted shapes."
    ),
    "verification": {
        "automated": (
            "make -s test-preset-document test-preset-share test-preset-graph-runtime "
            "web-test-preset-process-order web-test-preset-share web-test-rig-merc windows-cross-build "
            "diff-check passes. Process-order passes 60/60; each native preset document, preset share, and "
            "preset graph runtime CTest passes 1/1; MinGW compiles all 136 configured Windows targets. "
            "HeadlessChrome verifies IndexedDB Save/Open-for-review/explicit Apply for Mercator plus all 24 "
            "Through-Zero controls, schema-28 scene save/load, schema-27 and schema-26 compatibility, rejection "
            "of a schema-28 scene missing Through-Zero controls, portable-share round-trip with a scene override, "
            "and source/Worklet continuity."
        ),
        "visual_review": (
            "Fresh Save Rig and scene captures at 390x844 and 1280x900 were individually inspected. The phone "
            "scene controls remain vertically scrollable without horizontal clipping; Save feedback, rig order, "
            "and the two enabled blocks are visible in the reviewed states. Desktop scene controls and all eight "
            "slots fit across the workspace. Captures were marked -revied and removed through exact reviewed-scratch "
            "plan/apply; the empty output directory was separately planned and removed. No screenshot or video is tracked."
        ),
        "resources": (
            "Persistence adds no effect DSP callback work, processor state, audio buffer, endpoint conversion, or "
            "fixed latency. The existing effect state and previously recorded measurements are unchanged. "
            "HeadlessChrome callback percentages are timer-quantized and are not a target-device CPU estimate."
        ),
        "windows": (
            "MinGW cross-build passes all 136 configured targets, including Windows host code. No Wine-specific "
            "preset-host run or physical Windows audio endpoint was used for this persistence checkpoint."
        ),
        "publication": (
            f"Implementation {BASE_HEAD} is published on upstream main; this research/checklist closeout is its "
            "direct successor."
        ),
    },
    "remaining": [
        "UI-14d2b remains deferred until its recorded quiet-host gate clears; no gated timing run was started.",
        "UI-14f121 remains blocked by the prior prompt-policy rejection and absent existing browser; do not retry the rejected playback flow.",
        "Physical Windows/Linux/Android endpoint behavior, sustained target-device timing, OS screen-reader behavior, and human listening remain manual.",
        "The broader UI-14 parent remains open; preserve the independent footswitch, expression-volume, and general research queues.",
    ],
    "qualification": (
        "This is a persistence and browser-flow checkpoint for the existing project-authored Through-Zero Flanger, "
        "not a fresh audit of every flagship effect and not Fractal DSP, settings, circuit, or sound parity. "
        "Automated local playback does not establish human listening or physical-device behavior. The prior "
        "Chorus-with-playback request remains blocked and was not retried."
    ),
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}


def completion_line() -> str:
    minutes = max(0, int((COMPLETED_AT - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {COMPLETED_AT:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14d91: "
        "Through-Zero Flanger ID 81 now saves all 24 controls in browser presets, schema-28 scenes, and portable "
        "shares. The local Guitar-TECHS browser test verifies IndexedDB Save/Open-for-review/explicit Apply, "
        "source/Worklet continuity, scene recall, portable override, schema-27/26 compatibility, and incomplete "
        "v28 rejection. Process-order passes 60/60, native document/share/runtime tests pass, and Windows MinGW "
        "builds 136/136 targets. Four phone/desktop captures were visually inspected, marked -revied, and removed "
        "through exact reviewed-scratch plan/apply. No DSP/state/latency changed; browser timing is not device CPU. "
        f"Implementation {BASE_HEAD} is published on main; this docs closeout is its successor. Quiet-host, "
        "device, screen-reader, and listening gates remain open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith("- [x]") and "UI-14d90:" in line]
    if len(matches) != 1 or "UI-14d91:" in text:
        raise ValueError("implementation checklist is not at the expected pre-UI-14d91 state")
    lines.insert(matches[0] + 1, completion_line() + "\n")
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines) if line.startswith("| Flanger | 31 | 2 |")]
    if len(rows) != 1 or "UI-14d91" in lines[rows[0]]:
        raise ValueError("Flanger crosswalk row is missing or already updated")
    evidence = (
        " UI-14d91 verifies all 24 existing ID 81 controls through IndexedDB Save/Open-for-review/explicit Apply, "
        "schema-28 scene save/load, and portable-share round-trip with a scene override; schema 27 remains "
        "Mercator-only and schema 26 keeps its legacy drive shape. A schema-28 scene missing the TZF vector is "
        "rejected. The local Guitar-TECHS source and Worklet stay unchanged until Apply. Native document/share/"
        "runtime tests pass and MinGW compiles all 136 targets. Four phone/desktop Save Rig and scene captures "
        "were inspected and removed through exact reviewed-scratch plan/apply. Persistence adds no DSP/state/"
        "latency; timing, physical output, screen-reader behavior, and listening remain unverified. This is not "
        "Fractal DSP/settings/sound parity."
    )
    line = lines[rows[0]]
    newline = "\n" if line.endswith("\n") else ""
    content = line[:-1] if newline else line
    if not content.endswith(" |"):
        raise ValueError("Flanger crosswalk row has an unexpected terminator")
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
            raise ValueError(f"{key} is invalid or already includes UI-14d91")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14d91 closes only the existing Through-Zero Flanger preset/scene/share persistence item. Preserve "
        "the quiet-host gate for UI-14d2b and keep UI-14f121 blocked until an existing browser is available; do "
        "not retry its rejected Chorus-with-playback request."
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
        raise ValueError("serialized UI-14d91 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14d91")
    if state.get("previous_checkpoint_commit") != BASE_HEAD or state.get("continuation_cursor", {}).get(
        "next_feature"
    ) != NEXT_FEATURE:
        raise ValueError("checkpoint lineage or UI-14 continuation is incorrect")
    if counts != (587, 355, 19):
        raise ValueError(f"research checkpoint counts differ from expected closeout: {counts}")


def base_inputs(*, allow_applied: bool = False) -> tuple[dict[str, object], str, str, str, bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14d91 implementation must match upstream main")
    status_paths = {
        line.split(maxsplit=1)[1]
        for line in git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    }
    expected_paths = {
        "Makefile", "make/research.mk", "scripts/record_ui14d91_tzf_persistence_checkpoint.py",
    }
    applied_paths = expected_paths | {
        "FLAGSHIP_EFFECT_COMPARISON.md", "IMPLEMENTATION_CHECKLIST.md", "research-state.json",
    }
    if (status_paths != expected_paths and (not allow_applied or status_paths != applied_paths)) or git(
        "diff", "--cached", "--name-only",
    ):
        raise ValueError(f"worktree must contain only the UI-14d91 checkpoint files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (586, 354, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    if "UI-14d90:" not in implementation_text or "UI-14d91:" in implementation_text:
        raise ValueError("implementation checklist does not match pre-UI-14d91 state")
    validate_crosswalk(crosswalk_text)
    flanger_rows = [
        line for line in crosswalk_text.splitlines()
        if line.startswith("| Flanger | 31 | 2 |")
    ]
    if len(flanger_rows) != 1 or "UI-14d91" in flanger_rows[0]:
        raise ValueError("flagship Flanger row already contains UI-14d91 or is missing")
    return state, state_text, implementation_text, crosswalk_text, status_paths == applied_paths


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "HEAD^") != BASE_HEAD or git("status", "--porcelain"):
        raise ValueError("published UI-14d91 closeout is not the clean direct successor of its implementation")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    if "UI-14d91:" not in implementation or "UI-14d91 verifies all 24 existing ID 81 controls" not in crosswalk:
        raise ValueError("published UI-14d91 checklist or crosswalk evidence is missing")
    print("Published UI-14d91 Through-Zero Flanger persistence closeout verified on synchronized main.")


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
        print("UI-14d91 Through-Zero Flanger persistence closeout plan:")
        print("  Record all 24 controls through saved preset, schema-28 scene, and portable share")
        print("  Preserve schema-26/27 compatibility, source/Worklet continuity, and manual/device gates")
        print("  research-state.json: completed 586 -> 587, active 354 -> 355, next research remains 19")
        return
    if mode == "test":
        if next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text:
            raise ValueError("UI-14d91 did not produce the expected documentation changes")
        if "UI-14d91:" not in next_implementation_text or "UI-14d91" not in next_crosswalk_text:
            raise ValueError("UI-14d91 evidence is missing from the checklist or crosswalk")
        if applied and (
            IMPLEMENTATION_PATH.read_text(encoding="utf-8") != next_implementation_text
            or CROSSWALK_PATH.read_text(encoding="utf-8") != next_crosswalk_text
            or STATE_PATH.read_text(encoding="utf-8") != next_state_text
        ):
            raise ValueError("applied UI-14d91 docs differ from the expected rendered checkpoint")
        print("UI-14d91 checkpoint plan, research-state JSON, checklist, and crosswalk validation pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied the UI-14d91 implementation, crosswalk, and research-state closeout.")
        return
    raise SystemExit("usage: record_ui14d91_tzf_persistence_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
