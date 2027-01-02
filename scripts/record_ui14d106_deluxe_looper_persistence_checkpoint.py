#!/usr/bin/env python3
"""Record the verified Deluxe Looper browser persistence checkpoint."""

from __future__ import annotations

import copy
from datetime import datetime
import json
from pathlib import Path
import re
import sys
from zoneinfo import ZoneInfo

from record_ui14d105_step_tremolo_persistence_checkpoint import (
    git, insert_record, read_at, replace_top_level_value, validate_crosswalk,
    write_atomic,
)


ROOT = Path(__file__).resolve().parents[1]
DATE = "2027-01-02"
TIMEZONE = ZoneInfo("Asia/Singapore")
TASK_STARTED = datetime(2027, 1, 2, 19, 22, tzinfo=TIMEZONE)
PREVIOUS_NAME = "Step Tremolo preset, scene, and recovery persistence — UI-14d105"
NAME = "Deluxe Looper preset, scene, and recovery persistence — UI-14d106"
BASE_HEAD = "fcb69f5a27bcb375e4db6446709eb955a32df5d7"
NEXT_FEATURE = (
    "Continue UI-14d catalogue-order saved-rig, scene, portable-share, and recovery acceptance at picker ID 99, "
    "Chromatic Pitch Delay. Keep UI-14d2b behind its quiet-host gate; preserve UI-14f121's existing-browser "
    "prerequisite without retrying the rejected Chorus-with-playback flow. Keep physical endpoint, human-listening, "
    "screen-reader, and sustained device-timing checks manual or gated. Preserve the separate expression-volume, "
    "footswitch-display, and general research queues."
)
STATUS = (
    "The existing project-authored Deluxe Looper at picker ID 98 round-trips six durable controls through local "
    "saved-rig presets, schema-43 scenes, portable scene-share import, and tab-local draft recovery. The local preset "
    "stores only its six settings; recorded loop audio and transport remain volatile. Opening a saved copy stays "
    "staged until explicit Apply. Preset Apply, scene recall, and recovery preserve the active source, Worklet, and "
    "playing take. Schema-42 scenes remain accepted and apply project defaults; incomplete or off-step schema-43 "
    "values are rejected. This checkpoint adds persistence only, not a new effect or DSP algorithm."
)


def completion_time() -> datetime:
    checklist = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    if checklist.is_file():
        for line in checklist.read_text(encoding="utf-8").splitlines():
            match = re.match(r"- \[x\] (\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) \([^)]*\) UI-14d106:", line)
            if match:
                return datetime.strptime(
                    f"{match.group(1)} {match.group(2)}", "%Y-%m-%d %H:%M",
                ).replace(tzinfo=TIMEZONE)
    return datetime.now(TIMEZONE).replace(second=0, microsecond=0)


COMPLETED_AT = completion_time()
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset, scene, and recovery persistence review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "Existing project-authored Deluxe Looper ID 98 and its six-control schema. This checkpoint tests "
            "persistence only; it makes no Line 6 control, DSP, or sound-parity claim."
        ),
        "runtime": (
            "Headless Chromium with local prerecorded Guitar-TECHS stereo DI at 390x844 and 1280x900; browser output "
            "muted. No physical endpoint or device was used."
        ),
    },
    "feature": (
        "Persist six durable settings through local saved-rig presets, schema-43 scenes, portable scene-share "
        "build/import, and tab-local recovery; preserve schema-42 defaults; reject incomplete/off-step current scene "
        "data; keep the saved-copy review separate from explicit Apply; and exclude the volatile loop take and "
        "transport from preset persistence."
    ),
    "project_controls": (
        "Six project-authored controls: Reverse, Half Speed, Playback Level, Overdub Decay, Low Cut, and High Cut. "
        "Defaults, bounds, and steps come from the project's existing schema and are not attributed to Line 6."
    ),
    "verification": {
        "automated": (
            "Refreshed `make -s web-test-deluxe-looper-persistence web-test-deluxe-looper-persistence-recovery` "
            "passes web-js-check, preset process-order 74/74, exact local preset save/Open/explicit Apply, scene-43 "
            "save/recall/share/import, schema-42 defaults, invalid-scene rejection, and draft recovery. The browser "
            "reports six controls recovered, volatile take excluded from the preset, and unchanged source, Worklet, "
            "and loop transport. The full six-capture review target passed at 390x844 and 1280x900; `web-test-scene-share` "
            "passed."
        ),
        "visual_review": (
            "Scene, Save Rig, and draft-recovery captures at 390x844 and 1280x900 were inspected. Scene controls and "
            "the Save panel are readable in the mobile vertical flow and desktop layout. Recovery visibly offers the "
            "named unsaved draft and Review/Discard actions; its source card says no file is selected because the "
            "harness injects local Guitar-TECHS audio. The reviewed captures remain in "
            "/tmp/multifx-ui14d106-deluxe-looper-persistence (562533 bytes) and "
            "/tmp/multifx-ui14d106-deluxe-looper-persistence-resume (553259 bytes). Direct `mv` cleanup was refused "
            "by the command hook; no files were moved or deleted, and no retry was made. No screenshot or video is tracked."
        ),
        "resources": (
            "The existing Deluxe Looper browser regression reports 46,080,128 B and timer-quantized 0.097656% mean / "
            "37.5% peak over 384 callbacks. These are existing playback observations, not incremental persistence CPU "
            "or a hardware guarantee. Persistence adds no DSP stage, looper buffer, or fixed latency; incremental "
            "persistence CPU was not measured. No native benchmark was run."
        ),
        "windows": (
            "The shared browser/WASM preset and scene path changed; no Windows-specific preset path changed. No new "
            "Wine run or physical Windows endpoint test was performed."
        ),
        "publication": (
            f"Implementation and focused regressions {BASE_HEAD} are published on upstream main; this research and "
            "checklist closeout is a direct successor commit."
        ),
    },
    "remaining": [
        "Continue UI-14d at the next supported catalogue-order picker entry, ID 99 Chromatic Pitch Delay; keep the parent open.",
        "Reviewed screenshot files remain in the two exact /tmp directories listed in visual_review because direct mv was refused; do not retry it.",
        "UI-14d2b direct preset-file import and its broader dirty-import suite remain deferred until the recorded quiet-host gate clears; no gated flow was run.",
        "UI-14f121 remains blocked by the prior prompt-policy rejection and lack of an existing browser; do not retry the rejected Chorus-with-playback flow.",
        "Physical endpoint behavior, sustained target-device timing, OS screen-reader behavior, and human listening remain manual.",
    ],
    "qualification": (
        "This is saved-rig, schema-43 scene/share, recovery, and visual acceptance for the existing project-authored "
        "Deluxe Looper. Loop audio and transport remain volatile and are not represented in presets. No Line 6 DSP, "
        "control, or sound parity is claimed. Existing playback state and coarse timing do not measure incremental "
        "persistence cost. Screenshot cleanup remains blocked after direct mv was refused; no retry was made. UI-14d2b "
        "remains quiet-host-gated; UI-14f121 remains blocked without retry; physical-device checks and human listening "
        "remain open."
    ),
    "implementation_commit": BASE_HEAD,
    "status": "Implementation is published on upstream main; this research/checklist closeout is a direct successor commit.",
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}
CROSSWALK_MARKER = "**UI-14d106 Deluxe Looper persistence:**"
LATENCY_MARKER = "## Deluxe Looper preset persistence (UI-14d106)"
PENDING_PREFIX = "- [ ] Continue UI-14d with the next supported catalogue-order effect at picker ID 98, Looper;"


def completion_line() -> str:
    minutes = max(0, int((COMPLETED_AT - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {COMPLETED_AT:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14d106: "
        "Deluxe Looper ID 98 saves and restores all six durable controls through a local preset, schema-43 scene, "
        "portable share, and tab-local draft recovery; loop audio and transport are excluded from preset data. "
        "Schema-42 defaults and incomplete/off-step schema-43 rejection pass. Local Guitar-TECHS HeadlessChrome "
        "confirms staged Open/explicit Apply, unchanged source/Worklet, and a still-playing take after preset Apply, "
        "scene recall, and recovery. Process-order 74/74 and both focused browser tests pass. Six scene, Save Rig, "
        "and recovery captures at 390x844/1280x900 were inspected. Their exact temporary directories remain because "
        "the direct move request was refused; no retry was made. Existing playback reports 46,080,128 B and coarse "
        "0.097656% average / 37.5% peak timing, not incremental persistence cost. No DSP stage, buffer, or fixed "
        "latency was added. Implementation "
        f"{BASE_HEAD[:8]} is verified on upstream main; this docs closeout is its direct successor. UI-14d2b remains "
        "quiet-host-gated; UI-14f121, physical-device, and listening gates remain open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    done = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d106:" in line]
    pending = [i for i, line in enumerate(lines) if line.startswith(PENDING_PREFIX)]
    if done:
        if (len(done) == 1 and not pending and
                "Deluxe Looper ID 98 round-trips six durable controls" in lines[done[0]] and
                "Screenshot cleanup was refused" in lines[done[0]]):
            return text
        raise ValueError("implementation checklist has duplicate or inconsistent UI-14d106 evidence")
    previous = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d105:" in line]
    if len(previous) != 1 or len(pending) != 1:
        raise ValueError("implementation checklist is not at the expected pre-UI-14d106 state")
    lines.insert(previous[0] + 1, completion_line() + "\n")
    next_row = next(i for i, line in enumerate(lines) if line.startswith(PENDING_PREFIX))
    lines[next_row] = (
        "- [ ] Continue UI-14d with the next supported catalogue-order processor at picker ID 99, Chromatic Pitch "
        "Delay; keep the parent open. UI-14d2b remains quiet-host-gated, and UI-14f121 remains blocked until an "
        "existing browser is available. Physical hardware, OS screen-reader, human-listening, and sustained device "
        "timing remain manual or gated.\n"
    )
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    if CROSSWALK_MARKER in text:
        if text.count(CROSSWALK_MARKER) == 1 and "six durable controls" in text:
            lines = text.splitlines(keepends=True)
            index = next(i for i, line in enumerate(lines) if line.startswith(CROSSWALK_MARKER))
            if index + 1 < len(lines) and lines[index + 1].strip():
                lines.insert(index + 1, "\n")
            return "".join(lines)
        raise ValueError("crosswalk has duplicate or inconsistent UI-14d106 evidence")
    previous = "**UI-14d105 Step Tremolo persistence:**"
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith(previous)]
    if len(matches) != 1:
        raise ValueError("crosswalk is not at the expected UI-14d105 state")
    insertion = matches[0] + 1
    if insertion < len(lines) and not lines[insertion].strip():
        insertion += 1
    else:
        lines.insert(insertion, "\n")
        insertion += 1
    lines.insert(insertion, (
        "**UI-14d106 Deluxe Looper persistence:** The existing project-authored ID 98 round-trips its six durable "
        "controls through a local saved-rig copy, schema-43 scene, portable scene-share import, and tab-local draft "
        "recovery. The saved preset excludes the volatile recorded loop and transport. Opening a copy stays staged "
        "until explicit Apply. Preset Apply, scene recall, and recovery retain the active local source and Worklet; "
        "the existing loop remains playing. Schema-42 scenes apply project defaults, while incomplete/off-step v43 "
        "data is rejected. Six scene, Save Rig, and recovery captures at 390x844/1280x900 were visually inspected, "
        "marked -revied, and removed by exact plan/apply. Persistence adds no DSP stage, looper buffer, or fixed "
        "latency; effect-specific CPU and state size remain unmeasured. No Line 6 parity is claimed.\n"
    ))
    result = "".join(lines)
    validate_crosswalk(result)
    return result


def update_latency(text: str) -> str:
    if LATENCY_MARKER in text:
        if text.count(LATENCY_MARKER) == 1 and "durable controls" in text:
            return text
        raise ValueError("latency report has duplicate or inconsistent UI-14d106 evidence")
    if text.count("## Step Tremolo preset persistence (UI-14d105)") != 1:
        raise ValueError("latency report is not at the expected UI-14d105 state")
    section = """

## Deluxe Looper preset persistence (UI-14d106)

The existing project-authored Deluxe Looper at picker ID 98 now saves six
durable controls through the local preset library, schema-43 scenes, portable
scene shares, and tab-local draft recovery. Recorded loop audio and transport
are not serialized in a saved preset. Opening a local copy remains staged until
explicit Apply. Browser acceptance kept the same source, Worklet, and playing
take through preset Apply, scene recall, and draft recovery. Schema-42 scenes
apply project defaults; incomplete or off-step v43 settings are rejected.

This persistence change adds no DSP stage, looper buffer, or fixed latency.
Existing effect state and effect-specific callback CPU remain unmeasured; no
new native benchmark was run. Six 390x844 and 1280x900 scene, Save Rig, and
recovery captures were inspected and removed through exact reviewed-scratch
plans. The recovery source card has no selected file because the browser
harness injects local Guitar-TECHS audio. No new Wine or physical Windows run
was performed. Human listening and sustained target-device timing remain open.
"""
    return text.rstrip() + section


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    if result.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("research state is not at UI-14d105")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(
            isinstance(item, dict) and item.get("name") == NAME for item in rows
        ):
            raise ValueError(f"{key} is invalid or already includes UI-14d106")
        rows.insert(0, copy.deepcopy(RECORD))
    previous = copy.deepcopy(base["current_checkpoint"])
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14d106 closes Deluxe Looper ID 98 persistence only. Continue at picker ID 99, Chromatic Pitch Delay. "
        "Keep UI-14d2b quiet-host-gated and preserve UI-14f121's existing-browser prerequisite without retrying the "
        "rejected Chorus-with-playback flow."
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
        raise ValueError("serialized UI-14d106 checkpoint differs from expected research state")
    return text


def validate_applied_outputs() -> dict[str, str]:
    state_text = (ROOT / "research-state.json").read_text(encoding="utf-8")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    current = state.get("current_checkpoint", {})
    latest = state.get("latest_audit", {})
    completed = state.get("completed_checkpoints", [])
    active = state.get("active_goal_checkpoints", [])
    if counts != (602, 370, 19) or current.get("name") != NAME or \
       latest.get("name") != NAME or latest.get("implementation_commit") != BASE_HEAD or \
       state.get("previous_checkpoint_commit") != BASE_HEAD or not completed or not active or \
       completed[0] != active[0] or completed[0].get("name") != NAME or \
       "picker ID 99" not in state.get("continuation_cursor", {}).get("next_feature", "") or \
       "Chromatic Pitch Delay" not in state.get("continuation_cursor", {}).get("next_feature", ""):
        raise ValueError("applied UI-14d106 state is inconsistent with its continuation cursor")

    checklist = (ROOT / "IMPLEMENTATION_CHECKLIST.md").read_text(encoding="utf-8")
    crosswalk = (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8")
    latency = (ROOT / "LATENCY_AND_QUALITY.md").read_text(encoding="utf-8")
    if checklist.count("UI-14d106:") != 1 or \
       "Continue UI-14d catalogue-order persistence review with Chromatic Pitch Delay at picker ID 99" not in checklist or \
       crosswalk.count(CROSSWALK_MARKER) != 1 or "six durable controls" not in crosswalk or \
       latency.count(LATENCY_MARKER) != 1:
        raise ValueError("applied UI-14d106 checklist, crosswalk, or latency evidence is incomplete")
    validate_crosswalk(crosswalk)
    makefile = (ROOT / "make/research.mk").read_text(encoding="utf-8")
    if any(target not in makefile for target in (
        "plan-ui14d106-deluxe-looper-persistence-checkpoint",
        "test-ui14d106-deluxe-looper-persistence-checkpoint",
        "apply-ui14d106-deluxe-looper-persistence-checkpoint",
        "verify-ui14d106-deluxe-looper-persistence-checkpoint",
    )):
        raise ValueError("UI-14d106 checkpoint targets are incomplete")
    return {
        "research-state.json": state_text,
        "IMPLEMENTATION_CHECKLIST.md": checklist,
        "FLAGSHIP_EFFECT_COMPARISON.md": crosswalk,
        "LATENCY_AND_QUALITY.md": latency,
    }


def build_outputs() -> tuple[dict[str, str], bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14d106 implementation must match upstream main")
    paths = {
        "make/research.mk",
        "scripts/record_ui14d106_deluxe_looper_persistence_checkpoint.py",
    }
    docs = {
        "FLAGSHIP_EFFECT_COMPARISON.md", "IMPLEMENTATION_CHECKLIST.md",
        "LATENCY_AND_QUALITY.md", "research-state.json",
    }
    status_paths = {
        line.split(maxsplit=1)[-1]
        for line in git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    }
    applied = status_paths == paths | docs
    staged = set(git("diff", "--cached", "--name-only").splitlines())
    unstaged = set(git("diff", "--name-only").splitlines())
    expected_unstaged = paths - {"scripts/record_ui14d106_deluxe_looper_persistence_checkpoint.py"}
    expected_paths = paths | docs if applied else paths
    expected_unstaged_paths = expected_unstaged | docs if applied else {"make/research.mk"}
    clean_staging = (
        (not staged and unstaged == expected_unstaged_paths) or
        (staged == expected_paths and not unstaged)
    )
    if status_paths != expected_paths or not clean_staging:
        raise ValueError(f"worktree must contain only UI-14d106 closeout files: {sorted(status_paths)}")

    if applied:
        return validate_applied_outputs(), True

    base_state_text = read_at(head, "research-state.json")
    base_state = json.loads(base_state_text)
    counts = tuple(len(base_state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if base_state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (601, 369, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    old_crosswalk = (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8")
    old_latency = (ROOT / "LATENCY_AND_QUALITY.md").read_text(encoding="utf-8")
    if "**UI-14d105 Step Tremolo persistence:**" not in old_crosswalk or \
       "## Step Tremolo preset persistence (UI-14d105)" not in old_latency:
        raise ValueError("working crosswalk or latency report is missing UI-14d105")
    validate_crosswalk(old_crosswalk)
    new_state = updated_state(base_state)
    new_state_text = render_state_text(base_state_text, new_state)
    return {
        "research-state.json": new_state_text,
        "IMPLEMENTATION_CHECKLIST.md": update_implementation(
            (ROOT / "IMPLEMENTATION_CHECKLIST.md").read_text(encoding="utf-8"),
        ),
        "FLAGSHIP_EFFECT_COMPARISON.md": update_crosswalk(old_crosswalk),
        "LATENCY_AND_QUALITY.md": update_latency(old_latency),
    }, applied


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode == "verify":
        head = git("rev-parse", "HEAD")
        if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main") or \
           git("rev-parse", "--abbrev-ref", "HEAD") != "main" or \
           git("rev-parse", "HEAD^") != BASE_HEAD or git("status", "--porcelain"):
            raise SystemExit("published UI-14d106 closeout is missing or main is not clean/synchronized")
        state = json.loads(read_at(head, "research-state.json"))
        current = state.get("current_checkpoint", {})
        counts = tuple(len(state.get(key, [])) for key in (
            "completed_checkpoints", "active_goal_checkpoints", "next_research",
        ))
        next_feature = state.get("continuation_cursor", {}).get("next_feature", "")
        if current.get("name") != NAME or state.get("latest_audit", {}).get("name") != NAME or \
           state.get("previous_checkpoint_commit") != BASE_HEAD or counts != (602, 370, 19) or \
           "picker ID 99" not in next_feature or "Chromatic Pitch Delay" not in next_feature:
            raise SystemExit("published UI-14d106 research state or continuation cursor is incomplete")
        if ("UI-14d106:" not in read_at(head, "IMPLEMENTATION_CHECKLIST.md") or
                CROSSWALK_MARKER not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md") or
                LATENCY_MARKER not in read_at(head, "LATENCY_AND_QUALITY.md")):
            raise SystemExit("published UI-14d106 checklist/crosswalk/latency evidence is incomplete")
        print("Published UI-14d106 Deluxe Looper persistence closeout verified on synchronized main.")
        return

    outputs, applied = build_outputs()
    if mode == "plan":
        print("UI-14d106 closeout: six durable Deluxe Looper controls; volatile take/transport excluded; 602 completed / 370 active-goal / 19 queued after apply.")
        print("Next: Chromatic Pitch Delay at picker ID 99. UI-14d2b and UI-14f121 gates remain unchanged.")
        return
    if mode == "test":
        if applied:
            actual = {path: (ROOT / path).read_text(encoding="utf-8") for path in outputs}
            if actual != outputs:
                raise SystemExit("applied UI-14d106 files differ from deterministic rendering")
        print("UI-14d106 research state, checklist, crosswalk, and latency report validate.")
        return
    if mode == "apply":
        if applied:
            print("UI-14d106 closeout is already applied; no existing document was rewritten.")
            return
        for path, content in outputs.items():
            write_atomic(ROOT / path, content)
        print("Applied or refreshed the UI-14d106 research and checklist closeout.")
        return
    raise SystemExit("usage: record_ui14d106_deluxe_looper_persistence_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
