#!/usr/bin/env python3
"""Record the verified Octobot preset, scene, and share persistence checkpoint."""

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
TASK_STARTED = datetime(2027, 1, 2, 5, 6, tzinfo=TIMEZONE)
COMPLETED_AT = datetime.now(TIMEZONE).replace(second=0, microsecond=0)
BASE_HEAD = "aae0ad68c1e790b7369fd494aa054b9113450943"
PREVIOUS_NAME = "Through-Zero Flanger Save Rig and scene persistence — UI-14d91"
NAME = "Octobot Save Rig, scene, and share persistence — UI-14d92"
PENDING_LINE = (
    "- [ ] UI-14d92: Add saved-rig, scene, and portable-share persistence for existing Octobot ID 82. "
    "Preserve its three project-authored branch levels, default values, category, and DSP; verify legacy schema "
    "compatibility and explicit Apply without changing live source/Worklet."
)
NEXT_FEATURE = (
    "Reconcile the durable checklist and continue the next eligible unblocked browser/WASM UI-14 item. "
    "Keep UI-14d2b behind its quiet-host gate, keep physical-device checks gated, and keep UI-14f121 blocked "
    "until an existing browser is available for its visual-only prerequisite; do not retry or repeat the rejected "
    "Chorus-with-playback flow. Preserve the separate expression-volume, footswitch-display, and general research queues."
)
STATUS = (
    "Browser/WASM persistence for the existing project-authored Octobot at picker ID 82 is verified. Its Direct, "
    "Down, and Sizzle values round-trip through a local saved-rig preset, schema-29 scene, and portable share. "
    "Opening a saved copy leaves live settings and the current Guitar-TECHS source/Worklet unchanged until explicit "
    "Apply; scene recall restores all three levels. Schema 26, 27, and 28 keep their prior accepted shapes, while "
    "incomplete schema-29 Octobot state is rejected. No effect row, instrument membership, defaults, or DSP changed."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset and scene persistence review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md Octobot implementation checkpoint and existing project-authored ID 82. "
            "This verifies persistence for that effect and does not claim Fender control or DSP parity."
        ),
        "runtime": (
            "Headless Chromium on Linux with local prerecorded Guitar-TECHS audio at 390x844 and 1280x900. "
            "Browser output was muted; no physical endpoint was used."
        ),
    },
    "feature": (
        "Persist Octobot's Direct, Down, and Sizzle branch levels in saved-rig presets, schema-29 scenes, and "
        "portable shares while preserving earlier scene shapes, explicit review/Apply, and the active audio path."
    ),
    "project_controls": (
        "The existing Drive & fuzz picker ID 82 keeps its three project-authored branch levels, defaults 0.65/0.20/0.25, "
        "category, picker position, and DSP. No new effect, effect row, or instrument membership is added."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14d92-octobot-persistence-review passes all four HeadlessChrome phone/desktop "
            "cases and its web-js-check prerequisite. The local Guitar-TECHS browser path checks Play, IndexedDB "
            "Save/Open-for-review/explicit Apply, schema-29 scene save and recall, schema-26/27/28 compatibility, "
            "incomplete schema-29 rejection, and source/Worklet continuity. `web-test-preset-process-order` passes "
            "61/61 and `web-test-preset-share` passes. Native preset document/share/runtime tests pass 1/1 each; "
            "Windows MinGW cross-build compiles 136/136 configured targets."
        ),
        "visual_review": (
            "Fresh scene and Save Rig captures at 390x844 and 1280x900 were individually inspected. Both phone "
            "views show the relevant controls without horizontal clipping; desktop views show their form panels. "
            "All four captures were marked -revied and removed through exact reviewed-scratch plan/apply. The empty "
            "output directory was also planned and removed. No screenshot or video is tracked."
        ),
        "resources": (
            "The browser Worklet state measured 988,480 B in the focused run. Persistence adds no new DSP callback "
            "work, effect state, audio buffer, endpoint conversion, or fixed latency. Browser timer samples varied "
            "and do not establish target-device CPU usage. No DSP benchmark change is claimed."
        ),
        "windows": (
            "MinGW cross-build compiles all 136 configured targets, including Windows host code. No physical Windows "
            "audio endpoint or Wine-specific preset-host test was run for this persistence checkpoint."
        ),
        "publication": (
            f"Implementation {BASE_HEAD} is published on upstream main; this research/checklist closeout is its "
            "direct successor."
        ),
    },
    "remaining": [
        "UI-14d2b remains deferred until its recorded quiet-host gate clears; no gated timing run was started.",
        "UI-14f121 remains blocked by the prior prompt-policy rejection and absent existing browser; do not retry the rejected playback flow.",
        "Physical endpoint behavior, sustained target-device timing, OS screen-reader behavior, and human listening remain manual.",
        "The broader UI-14 parent remains open; preserve the independent footswitch, expression-volume, and general research queues.",
    ],
    "qualification": (
        "This is a preset/scene/share persistence checkpoint for the existing project-authored Octobot, not a fresh "
        "audit of every flagship effect and not Fender DSP, control, or sound parity. Browser callback timing is noisy "
        "and is not a target-device CPU estimate. Physical-device behavior and human listening remain unverified."
    ),
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}


def completion_line() -> str:
    minutes = max(0, int((COMPLETED_AT - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {COMPLETED_AT:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14d92: "
        "Existing Octobot ID 82 now persists Direct/Down/Sizzle through saved rigs, schema-29 scenes, and portable "
        "shares. The local Guitar-TECHS Play flow verifies IndexedDB Save/Open-for-review/explicit Apply, scene "
        "recall, schema-26/27/28 compatibility, incomplete schema-29 rejection, and unchanged live source/Worklet. "
        "Process-order passes 61/61; native preset document/share/runtime tests pass; Windows MinGW builds 136/136. "
        "Four phone/desktop captures were visually reviewed, marked -revied, and removed by exact plan/apply. No DSP, "
        "audio state, conversion, or fixed latency changed; browser timer data is not device CPU. Implementation "
        f"{BASE_HEAD} is published on main; this docs closeout is its successor. Quiet-host/device/listening gates remain open."
    )


def expected_pending_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith("- [x]") and "UI-14d91:" in line]
    if len(matches) != 1 or "UI-14d92:" in text:
        raise ValueError("implementation checklist is not at the expected pre-UI-14d92 state")
    lines.insert(matches[0] + 1, PENDING_LINE + "\n")
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith("- [x]") and "UI-14d91:" in line]
    if len(matches) != 1 or "UI-14d92:" in text:
        raise ValueError("implementation checklist is not at the expected pre-UI-14d92 state")
    lines.insert(matches[0] + 1, completion_line() + "\n")
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    endings = [
        i for i, line in enumerate(lines)
        if "No human listening, hardware test, or Fender sound/control parity is claimed." in line
    ]
    if len(endings) != 1 or "UI-14d92 verifies Octobot" in text:
        raise ValueError("Octobot implementation paragraph is missing or already updated")
    evidence = (
        " UI-14d92 verifies Direct, Down, and Sizzle through saved-rig presets, schema-29 scenes, and portable "
        "shares. Opening for review leaves the live settings and Guitar-TECHS source/Worklet unchanged until explicit "
        "Apply; scene recall restores all three levels. Schema 26–28 keep their previous shapes and incomplete v29 "
        "state is rejected. Native preset document/share/runtime tests pass and MinGW builds 136/136 targets. Four "
        "390x844/1280x900 captures were reviewed and removed by exact plan/apply. This adds no DSP callback work, "
        "effect state, endpoint conversion, or fixed latency; browser timing is not device CPU."
    )
    index = endings[0]
    newline = "\n" if lines[index].endswith("\n") else ""
    lines[index] = lines[index].rstrip("\n") + evidence + newline
    return "".join(lines)


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(
            isinstance(item, dict) and item.get("name") == NAME for item in rows
        ):
            raise ValueError(f"{key} is invalid or already includes UI-14d92")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14d92 completes only existing Octobot preset/scene/share persistence. Preserve the quiet-host gate for "
        "UI-14d2b, physical-device gates, and the UI-14f121 existing-browser prerequisite; do not retry its rejected "
        "Chorus-with-playback request."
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
        raise ValueError("serialized UI-14d92 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14d92")
    if state.get("previous_checkpoint_commit") != BASE_HEAD or state.get(
        "continuation_cursor", {}
    ).get("next_feature") != NEXT_FEATURE:
        raise ValueError("checkpoint lineage or UI-14 continuation is incorrect")
    if counts != (588, 356, 19):
        raise ValueError(f"research checkpoint counts differ from expected closeout: {counts}")


def base_inputs(*, allow_applied: bool = False) -> tuple[dict[str, object], str, str, str, bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14d92 implementation must match upstream main")
    status_paths = {
        line.split(maxsplit=1)[1]
        for line in git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    }
    expected_paths = {
        "IMPLEMENTATION_CHECKLIST.md", "Makefile", "make/research.mk",
        "scripts/record_ui14d92_octobot_persistence_checkpoint.py",
    }
    applied_paths = expected_paths | {"FLAGSHIP_EFFECT_COMPARISON.md", "research-state.json"}
    applied = status_paths == applied_paths
    if (status_paths != expected_paths and (not allow_applied or not applied)) or git(
        "diff", "--cached", "--name-only",
    ):
        raise ValueError(f"worktree must contain only the UI-14d92 closeout files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (587, 355, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    working_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
    if applied:
        completed_lines = [
            line for line in working_implementation.splitlines()
            if line.startswith("- [x]") and "UI-14d92:" in line
        ]
        if len(completed_lines) != 1 or "- [ ] UI-14d92:" in working_implementation:
            raise ValueError("applied UI-14d92 checklist completion is missing or duplicated")
    elif working_implementation != expected_pending_implementation(implementation_text):
        raise ValueError("working implementation checklist has unexpected edits before UI-14d92 closeout")
    validate_crosswalk(crosswalk_text)
    if "UI-14d92 verifies Octobot" in crosswalk_text:
        raise ValueError("Octobot crosswalk already contains UI-14d92")
    return state, state_text, implementation_text, crosswalk_text, applied


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "HEAD^") != BASE_HEAD or git("status", "--porcelain"):
        raise ValueError("published UI-14d92 closeout is not the clean direct successor of its implementation")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if "UI-14d92:" not in read_at(head, "IMPLEMENTATION_CHECKLIST.md") or (
        "UI-14d92 verifies Direct, Down, and Sizzle" not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    ):
        raise ValueError("published UI-14d92 checklist or crosswalk evidence is missing")
    print("Published UI-14d92 Octobot persistence closeout verified on synchronized main.")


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
        print("UI-14d92 Octobot persistence closeout plan:")
        print("  Record Direct/Down/Sizzle in saved rigs, schema-29 scenes, and portable shares")
        print("  Preserve schema-26/27/28 compatibility, explicit Apply, and source/Worklet continuity")
        print("  research-state.json: completed 587 -> 588, active 355 -> 356, next research remains 19")
        return
    if mode == "test":
        if next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text:
            raise ValueError("UI-14d92 did not produce the expected documentation changes")
        if "UI-14d92:" not in next_implementation_text or "UI-14d92 verifies Direct, Down, and Sizzle" not in next_crosswalk_text:
            raise ValueError("UI-14d92 evidence is missing from the checklist or crosswalk")
        if applied and (
            "- [ ] UI-14d92:" in IMPLEMENTATION_PATH.read_text(encoding="utf-8")
            or not any(
                line.startswith("- [x]") and "UI-14d92:" in line
                for line in IMPLEMENTATION_PATH.read_text(encoding="utf-8").splitlines()
            )
            or CROSSWALK_PATH.read_text(encoding="utf-8") != next_crosswalk_text
            or STATE_PATH.read_text(encoding="utf-8") != next_state_text
        ):
            raise ValueError("applied UI-14d92 docs differ from the expected rendered checkpoint")
        print("UI-14d92 checkpoint plan, research-state JSON, checklist, and crosswalk validation pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied the UI-14d92 implementation, crosswalk, and research-state closeout.")
        return
    raise SystemExit("usage: record_ui14d92_octobot_persistence_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
