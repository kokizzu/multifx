#!/usr/bin/env python3
"""Record and verify the Step Tremolo persistence checkpoint."""

from __future__ import annotations

import copy
from datetime import datetime
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

from record_ui14d102_step_filter_delay_persistence_checkpoint import (
    git, insert_record, read_at, replace_top_level_value, validate_crosswalk, write_atomic,
)

ROOT = Path(__file__).resolve().parents[1]
DATE = "2027-01-02"
TIMEZONE = ZoneInfo("Asia/Singapore")
TASK_STARTED = datetime(2027, 1, 2, 18, 8, tzinfo=TIMEZONE)
COMPLETED_AT = datetime(2027, 1, 2, 18, 45, tzinfo=TIMEZONE)
BASE_HEAD = "35de7d88f31ad055b0cc335968316d4ea393b5b3"
CLOSEOUT_COMMIT = "d9c967e9aa3ab513b109fdbedcf3cb8acc8178f4"
PREVIOUS_NAME = "Stereo Filter preset, scene, and recovery persistence — UI-14d104"
NAME = "Step Tremolo preset, scene, and recovery persistence — UI-14d105"
NEXT_FEATURE = (
    "Continue UI-14d catalogue-order persistence review at picker ID 98, Deluxe Looper. Check whether its durable "
    "controls can be saved and restored while keeping volatile recorded loop audio and transport state out of presets; "
    "record any deliberate exclusion before advancing. Keep UI-14d2b behind its quiet-host gate; preserve UI-14f121's "
    "existing-browser prerequisite without retrying the rejected Chorus-with-playback flow. Keep physical endpoint, "
    "human-listening, screen-reader, and sustained device-timing checks manual or gated. Preserve the separate "
    "expression-volume, footswitch-display, and general research queues."
)
STATUS = (
    "The existing project-authored Step Tremolo processor at picker ID 97 round-trips all twenty controls through "
    "local saved-rig presets, schema-42 scenes, portable scene-share import, and tab-local draft recovery. Schema-41 "
    "scenes remain accepted and apply project defaults; schema-42 rejects incomplete or off-step controls. Opening a "
    "saved copy stays staged until explicit Apply. Preset Apply, scene recall, and recovery preserve the existing active "
    "source and Worklet identities. This persistence checkpoint adds no DSP algorithm or picker item."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset, scene, and recovery persistence review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": "Existing project-authored Step Tremolo ID 97 and its twenty-control schema; persistence only, with no manufacturer control, DSP, or sound-parity claim.",
        "runtime": "Headless Chromium with local prerecorded Guitar-TECHS stereo DI at 390x844 and 1280x900; browser output muted; no physical endpoint or device used.",
    },
    "feature": "Persist all twenty Step Tremolo controls through saved-rig presets, schema-42 scenes, portable scene-share import, and tab-local recovery; retain schema-41 defaults; reject incomplete/off-step v42 state; keep staged review separate from explicit Apply.",
    "project_controls": "Twenty existing project-authored controls: rate, depth, step count, sixteen step levels, and transition smoothing. Values and bounds come from the project schema, not a manufacturer.",
    "verification": {
        "automated": "make -s web-test-ui14d105-step-tremolo-persistence-review passes web-js-check, process-order 73/73, and six HeadlessChrome cases at 390x844/1280x900. They verify exact saved values, staged Open/explicit Apply into the live Worklet, schema-42 scenes, portable shares, schema-41 defaults, invalid-state rejection, recovery, and source/Worklet identity. Step Tremolo base/save/recovery cases pass; reviewed-artifact 3/3 and reviewed-scratch 10/10 pass after capture cleanup.",
        "visual_review": "Six scene, Save Rig, and recovery captures at 390x844 and 1280x900 were inspected. Controls are readable without visible horizontal clipping; the phone view scrolls vertically. Recovery's source card has no selected file because the harness injects local Guitar-TECHS audio. All captures were marked -revied and removed through exact size/hash-checked plan/apply; no image/video is tracked.",
        "resources": "Persistence adds no DSP stage, audio buffer, or fixed latency. Existing Step Tremolo state size and effect-specific browser CPU are not isolated; both remain unresolved. No new native benchmark was run.",
        "windows": "Shared browser/WASM preset and scene plumbing changed; no Windows-specific preset path changed. No new Wine run or physical Windows endpoint test was performed; prior Wine results were not rerun.",
        "publication": f"Implementation and regressions {BASE_HEAD} are published on upstream main; this research/checklist closeout is a separate direct successor commit.",
    },
    "remaining": [
        "Continue UI-14d at picker ID 98, Deluxe Looper; determine whether durable controls can persist while recorded loop audio and transport remain volatile.",
        "UI-14d2b direct preset-file import and its broader dirty-import suite remain deferred until the recorded quiet-host gate clears; no gated flow was run.",
        "UI-14f121 remains blocked by the prior prompt-policy rejection and lack of an existing browser; do not retry the rejected Chorus-with-playback flow.",
        "Physical endpoint behavior, sustained target-device timing, OS screen-reader behavior, and human listening remain manual.",
    ],
    "qualification": "Saved-rig, schema-42 scene/share, recovery, and visual acceptance for existing project-authored Step Tremolo; no manufacturer parity. Existing effect state and browser CPU are unmeasured. UI-14d2b remains quiet-host-gated; UI-14f121 remains blocked; physical-device checks and human listening remain open.",
    "implementation_commit": BASE_HEAD,
    "status": "Implementation is published on upstream main; this research/checklist closeout is a separate successor commit.",
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}
CROSSWALK_MARKER = "**UI-14d105 Step Tremolo persistence:**"
LATENCY_MARKER = "## Step Tremolo preset persistence (UI-14d105)"
PENDING_PREFIX = "- [ ] Continue UI-14d with the next supported catalogue-order effect at picker ID 97, Step Tremolo;"


def completion_line() -> str:
    minutes = int((COMPLETED_AT - TASK_STARTED).total_seconds() // 60)
    return (
        f"- [x] {COMPLETED_AT:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14d105: "
        "Step Tremolo ID 97 round-trips all 20 controls through saved rigs, schema-42 scenes, portable shares, and "
        "tab-local recovery; schema-41 defaults and incomplete/off-step rejection pass. Local Guitar-TECHS HeadlessChrome "
        "verifies staged Open/explicit Apply, all twenty Worklet values, and source/Worklet identity at 390x844 and "
        "1280x900. Process-order passes 73/73; base/save/recovery browser tests pass. Six captures were visually "
        "inspected, marked -revied, and removed by exact size/hash-checked plan/apply; artifact tests pass 3/3 and "
        "reviewed-scratch tests 10/10. Existing effect-state size and browser CPU are unresolved; persistence adds no "
        "DSP stage, buffer, or fixed latency. Implementation "
        f"{BASE_HEAD} is verified on upstream main; this docs closeout is its direct successor. UI-14d2b remains "
        "quiet-host-gated; UI-14f121, physical-device, and listening gates remain open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    done = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d105:" in line]
    pending = [i for i, line in enumerate(lines) if line.startswith(PENDING_PREFIX)]
    if done:
        if len(done) == 1 and not pending and "Step Tremolo ID 97 round-trips all 20 controls" in lines[done[0]]:
            return text
        raise ValueError("implementation checklist has duplicate or inconsistent UI-14d105 evidence")
    previous = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d104:" in line]
    if len(previous) != 1 or len(pending) != 1:
        raise ValueError("implementation checklist is not at the expected pre-UI-14d105 state")
    lines.insert(previous[0] + 1, completion_line() + "\n")
    next_row = next(i for i, line in enumerate(lines) if line.startswith(PENDING_PREFIX))
    lines[next_row] = (
        "- [ ] Continue UI-14d catalogue-order persistence review at picker ID 98, Deluxe Looper; determine whether "
        "its durable controls can be restored while recorded loop audio and transport remain volatile. Keep the parent "
        "open. UI-14d2b remains quiet-host-gated. Human listening, physical hardware, OS screen-reader, and sustained "
        "device timing remain manual or gated.\n"
    )
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    if CROSSWALK_MARKER in text:
        if text.count(CROSSWALK_MARKER) == 1 and "all twenty controls" in text:
            return text
        raise ValueError("crosswalk has duplicate or inconsistent UI-14d105 evidence")
    previous = "**UI-14d104 Stereo Filter persistence:**"
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith(previous)]
    if len(matches) != 1:
        raise ValueError("crosswalk is not at the expected UI-14d104 state")
    insertion = matches[0] + 1
    if insertion < len(lines) and not lines[insertion].strip():
        insertion += 1
    else:
        lines.insert(insertion, "\n")
        insertion += 1
    lines.insert(insertion, (
        "**UI-14d105 Step Tremolo persistence:** The existing project-authored ID 97 round-trips all twenty controls "
        "through saved-rig presets, schema-42 scenes, portable scene-share import, and tab-local recovery. Schema-41 "
        "scenes apply project defaults; incomplete or off-step schema-42 values are rejected. Opening a saved copy "
        "remains staged until explicit Apply, and scene recall/recovery preserve the active source and Worklet. Six "
        "HeadlessChrome scene, Save Rig, and recovery captures at 390x844 and 1280x900 were reviewed, marked -revied, "
        "and removed by exact size/hash-checked plan/apply. Existing effect-state size and browser CPU remain unresolved. "
        "Persistence adds no DSP stage, audio buffer, or fixed latency. No manufacturer parity is claimed; UI-14d2b "
        "remains quiet-host-gated.\n"
    ))
    result = "".join(lines)
    validate_crosswalk(result)
    return result


def update_latency(text: str) -> str:
    if LATENCY_MARKER in text:
        if text.count(LATENCY_MARKER) == 1 and "twenty controls" in text:
            return text
        raise ValueError("latency report has duplicate or inconsistent UI-14d105 evidence")
    if text.count("## Stereo Filter preset persistence (UI-14d104)") != 1:
        raise ValueError("latency report is not at the expected UI-14d104 state")
    section = """

## Step Tremolo preset persistence (UI-14d105)

The existing project-authored Step Tremolo at picker ID 97 now persists all
twenty controls through saved-rig presets, schema-42 scenes, portable scene
shares, and tab-local recovery. Schema-41 scenes apply project defaults;
incomplete or off-step schema-42 values are rejected. Opening a saved copy
stays staged until explicit Apply. Persistence adds no DSP stage, audio buffer,
or fixed latency.

The browser review does not isolate existing Step Tremolo processor-state size
or effect-specific CPU; both remain unresolved. No new native benchmark was
run. Six 390x844 and 1280x900 scene, Save Rig, and recovery captures were
visually reviewed and removed through exact size/hash-checked reviewed-scratch
plans. The recovery source card shows no selected file because the harness
injects local Guitar-TECHS audio. No Windows-specific preset path changed and
no new Wine run was performed. Human listening and sustained target-device
timing remain open.
"""
    return text.rstrip() + section


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(isinstance(item, dict) and item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14d105")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14d105 closes Step Tremolo ID 97 persistence and visual acceptance only. Continue with Deluxe Looper at "
        "picker ID 98, preserving volatile loop audio/transport state and determining whether its durable controls have "
        "a safe preset/scene representation. Keep UI-14d2b quiet-host-gated and preserve UI-14f121's existing-browser "
        "prerequisite without retrying the rejected Chorus-with-playback flow."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in ("previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit", "continuation_cursor", "updated"):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("serialized UI-14d105 checkpoint differs from expected research state")
    return text


def build_outputs() -> tuple[dict[str, str], bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14d105 implementation must match upstream main")
    paths = {
        "make/research.mk", "scripts/record_ui14d105_step_tremolo_persistence_checkpoint.py",
    }
    docs = {"FLAGSHIP_EFFECT_COMPARISON.md", "IMPLEMENTATION_CHECKLIST.md", "LATENCY_AND_QUALITY.md", "research-state.json"}
    status_paths = {line.split(maxsplit=1)[-1] for line in git("status", "--porcelain=v1", "--untracked-files=all").splitlines()}
    applied = status_paths == paths | docs
    staged = set(git("diff", "--cached", "--name-only").splitlines())
    unstaged = set(git("diff", "--name-only").splitlines())
    if staged or (status_paths != paths and not applied) or unstaged != (paths - {"scripts/record_ui14d105_step_tremolo_persistence_checkpoint.py"} | docs if applied else {"make/research.mk"}):
        raise ValueError(f"worktree must contain only UI-14d105 closeout files: {sorted(status_paths)}")
    base_state_text = read_at(head, "research-state.json")
    base_state = json.loads(base_state_text)
    counts = tuple(len(base_state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if base_state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (600, 368, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    old_crosswalk = (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8")
    old_latency = (ROOT / "LATENCY_AND_QUALITY.md").read_text(encoding="utf-8")
    if "**UI-14d104 Stereo Filter persistence:**" not in old_crosswalk or "## Stereo Filter preset persistence (UI-14d104)" not in old_latency:
        raise ValueError("working crosswalk or latency report is missing UI-14d104")
    validate_crosswalk(old_crosswalk)
    new_state = copy.deepcopy(base_state)
    previous = copy.deepcopy(new_state["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        new_state[key].insert(0, copy.deepcopy(RECORD))
    new_state["updated"] = DATE
    new_state["previous_checkpoint"] = previous
    new_state["previous_checkpoint_commit"] = BASE_HEAD
    new_state["current_checkpoint"] = copy.deepcopy(CURRENT)
    new_state["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(new_state["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += " UI-14d105 closes Step Tremolo ID 97 persistence and visual acceptance only; continue with Deluxe Looper ID 98, preserving volatile loop audio and transport and checking durable settings support. UI-14d2b stays quiet-host-gated; UI-14f121 remains blocked without retry."
    new_state["continuation_cursor"] = cursor
    new_state_text = insert_record(base_state_text, "completed_checkpoints", RECORD)
    new_state_text = insert_record(new_state_text, "active_goal_checkpoints", RECORD)
    for key in ("previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit", "continuation_cursor", "updated"):
        new_state_text = replace_top_level_value(new_state_text, key, new_state[key])
    if json.loads(new_state_text) != new_state:
        raise ValueError("rendered research state differs from the expected checkpoint")
    return {
        "research-state.json": new_state_text,
        "IMPLEMENTATION_CHECKLIST.md": update_implementation(read_at(head, "IMPLEMENTATION_CHECKLIST.md")),
        "FLAGSHIP_EFFECT_COMPARISON.md": update_crosswalk(old_crosswalk),
        "LATENCY_AND_QUALITY.md": update_latency(old_latency),
    }, applied


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode == "verify":
        head = git("rev-parse", "HEAD")
        if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main") or git("rev-parse", "--abbrev-ref", "HEAD") != "main":
            raise SystemExit("freshly fetched upstream main does not match HEAD")
        if git("merge-base", "--is-ancestor", CLOSEOUT_COMMIT, "HEAD") is None or git("status", "--porcelain"):
            raise SystemExit("published UI-14d105 closeout is missing or the worktree is not clean")
        state = json.loads(read_at(head, "research-state.json"))
        current = state.get("current_checkpoint", {})
        counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
        if (current.get("name") != NAME or current.get("date") != DATE or
                current.get("category") != RECORD["category"] or
                state.get("latest_audit", {}).get("name") != NAME or
                state.get("previous_checkpoint_commit") != BASE_HEAD or counts != (601, 369, 19)):
            raise SystemExit("published research state does not identify UI-14d105")
        if ("UI-14d105:" not in read_at(head, "IMPLEMENTATION_CHECKLIST.md") or
                CROSSWALK_MARKER not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md") or
                LATENCY_MARKER not in read_at(head, "LATENCY_AND_QUALITY.md")):
            raise SystemExit("published UI-14d105 checklist/crosswalk/latency evidence is incomplete")
        print("Published UI-14d105 Step Tremolo persistence closeout verified on synchronized main.")
        return
    outputs, applied = build_outputs()
    if mode == "plan":
        print("UI-14d105 closeout: 20 Step Tremolo controls; schema-42 persistence; staged explicit Apply; 601 completed / 369 active / 19 queued.")
        print("Next: inspect Deluxe Looper ID 98 durable settings; keep volatile loop audio and transport out of preset state.")
        return
    if mode == "test":
        if applied:
            actual = {path: (ROOT / path).read_text(encoding="utf-8") for path in outputs}
            if actual != outputs:
                raise SystemExit("applied UI-14d105 files differ from their deterministic rendering")
        print("UI-14d105 research state, checklist, crosswalk, and latency report validate.")
        return
    if mode == "apply":
        if applied:
            raise SystemExit("UI-14d105 closeout is already applied")
        for path, content in outputs.items():
            write_atomic(ROOT / path, content)
        print("Applied the UI-14d105 research and checklist closeout.")
        return
    raise SystemExit("usage: record_ui14d105_step_tremolo_persistence_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
