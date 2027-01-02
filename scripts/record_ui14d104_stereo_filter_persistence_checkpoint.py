#!/usr/bin/env python3
"""Record the verified Stereo Filter browser persistence checkpoint."""

from __future__ import annotations

import copy
from datetime import datetime
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

from record_ui14d102_step_filter_delay_persistence_checkpoint import (
    git, insert_record, read_at, replace_top_level_value, validate_crosswalk,
    write_atomic,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
LATENCY_PATH = ROOT / "LATENCY_AND_QUALITY.md"
DATE = "2027-01-02"
TIMEZONE = ZoneInfo("Asia/Singapore")
TASK_STARTED = datetime(2027, 1, 2, 17, 14, tzinfo=TIMEZONE)
COMPLETED_AT = datetime(2027, 1, 2, 18, 8, tzinfo=TIMEZONE)
BASE_HEAD = "6dc7e7e9626717274710b9b97613709dbb3e4a04"
PREVIOUS_NAME = "Volume/Pan preset, scene, and recovery persistence — UI-14d103"
NAME = "Stereo Filter preset, scene, and recovery persistence — UI-14d104"
NEXT_FEATURE = (
    "Continue UI-14d catalogue-order saved-rig, scene, portable-share, and recovery acceptance with the next "
    "supported processor at picker ID 97, Step Tremolo. Keep UI-14d2b behind its quiet-host gate; preserve "
    "UI-14f121's existing-browser prerequisite without retrying the rejected Chorus-with-playback flow. Keep "
    "physical endpoint, human-listening, screen-reader, and sustained device-timing checks manual or gated. "
    "Preserve the separate expression-volume, footswitch-display, and general research queues."
)
STATUS = (
    "The existing project-authored Stereo Filter processor at picker ID 96 round-trips all thirty-nine controls "
    "through local saved-rig presets, schema-41 scenes, portable scene-share import, and tab-local draft recovery. "
    "Schema-40 scenes remain accepted and apply project defaults; schema-41 rejects missing or off-step controls. "
    "Opening a saved copy stays staged until explicit Apply. Preset Apply, scene recall, and recovery preserve the "
    "existing active source and Worklet identities. This persistence checkpoint adds no DSP algorithm or picker item."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset, scene, and recovery persistence review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "The existing project-authored Stereo Filter at picker ID 96 and its thirty-nine-control schema are "
            "recorded in the current implementation. This checkpoint tests persistence only; it makes no manufacturer "
            "control, DSP, or sound-parity claim."
        ),
        "runtime": (
            "Headless Chromium with the local prerecorded Guitar-TECHS stereo DI injected by the browser harness at "
            "390x844 and 1280x900. Browser output was muted. No physical endpoint or device was used."
        ),
    },
    "feature": (
        "Persist all thirty-nine existing Stereo Filter controls through local saved-rig presets and schema-41 scenes; "
        "support portable scene-share build/import; preserve schema-40 compatibility/defaulting; reject incomplete or "
        "off-step current scenes; and keep saved-copy review and tab-local recovery separate from explicit audio Apply."
    ),
    "project_controls": (
        "Thirty-nine project-authored controls spanning the existing Stereo Filter types, frequency/order/Q/gain, "
        "cutoffs, pan/phase/delay, LFO and tempo settings, detector response, ladder controls, mix, and all-pass "
        "settings. Defaults, bounds, and steps come from the project's existing schema and are not attributed to a "
        "manufacturer."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14d104-stereo-filter-persistence-review passes web-js-check, preset process-order "
            "72/72, and six local Guitar-TECHS HeadlessChrome cases at 390x844 and 1280x900. The cases verify exact "
            "IndexedDB values, staged Open then explicit Apply, schema-41 scene save/recall, portable scene-share "
            "build/import, schema-40 defaults, missing/off-step rejection, tab-local recovery, and source/Worklet "
            "identity. The refreshed web-js-check, process-order, three Stereo Filter base/save/recovery cases, and "
            "three neighboring Rock Box Dist regressions pass; artifact tests pass 3/3 and reviewed-scratch tests "
            "pass 10/10 after exact capture cleanup."
        ),
        "visual_review": (
            "Six scene, Save Rig, and recovery captures at 390x844 and 1280x900 were visually inspected. Controls "
            "remain readable without visible horizontal clipping; the phone view scrolls vertically. Recovery's "
            "source card shows no selected file because the harness injects local Guitar-TECHS audio. All six captures "
            "were marked -revied and removed through exact plan/apply; no image or video is tracked."
        ),
        "resources": (
            "This persistence change adds no processor-state field, DSP stage, audio buffer, or fixed latency. The "
            "existing Stereo Filter state is not isolated by this browser review. Browser timer measurements cannot "
            "resolve effect-specific CPU percentage, so CPU remains unmeasured. No new native benchmark was run."
        ),
        "windows": (
            "The change uses shared browser/WASM preset and scene plumbing. No Windows-specific preset path changed. "
            "No new Wine run or physical Windows endpoint test was performed; existing Wine results were not rerun."
        ),
        "publication": (
            f"Implementation and regressions {BASE_HEAD} are published on upstream main; this research/checklist "
            "closeout is a separate direct successor commit."
        ),
    },
    "remaining": [
        "Continue UI-14d at the next supported catalogue-order picker entry, ID 97 Step Tremolo; keep the parent open.",
        "UI-14d2b direct preset-file import and its broader dirty-import suite remain deferred until the recorded quiet-host gate clears; no gated flow was run.",
        "UI-14f121 remains blocked by the prior prompt-policy rejection and lack of an existing browser; do not retry the rejected Chorus-with-playback flow.",
        "Physical endpoint behavior, sustained target-device timing, OS screen-reader behavior, and human listening remain manual.",
    ],
    "qualification": (
        "This is saved-rig, schema-41 scene/share, recovery, and visual acceptance for the existing project-authored "
        "Stereo Filter. It does not add an effect or claim manufacturer control, DSP, or sound parity. The existing "
        "effect's processor-state size is not isolated by this review, and browser timing does not resolve effect-specific "
        "CPU. Direct preset-file import remains in quiet-host-gated UI-14d2b; the UI-14f121 existing-browser prerequisite, "
        "physical-device checks, and human listening remain open."
    ),
    "implementation_commit": BASE_HEAD,
    "status": "Implementation is published on upstream main; the research and checklist closeout is a separate successor commit.",
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}
CROSSWALK_MARKER = "**UI-14d104 Stereo Filter persistence:**"
LATENCY_MARKER = "## Stereo Filter preset persistence (UI-14d104)"
PENDING_PREFIX = "- [ ] Continue UI-14d with the next supported catalogue-order effect at picker ID 96, Stereo Filter;"


def completion_line() -> str:
    minutes = max(0, int((COMPLETED_AT - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {COMPLETED_AT:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14d104: "
        "Stereo Filter ID 96 round-trips all 39 project controls through saved rigs, schema-41 scenes, portable "
        "shares, and tab-local recovery; schema-40 defaults and missing/off-step rejection pass. Local Guitar-TECHS "
        "HeadlessChrome verifies staged Open/explicit Apply and source/Worklet identity at 390x844 and 1280x900. "
        "Process-order passes 72/72; base/save/recovery browser tests pass. Six captures were inspected, marked "
        "-revied, and removed by exact plan/apply; artifact tests pass 3/3 and reviewed-scratch tests 10/10. Existing "
        "effect-state size and browser CPU are unresolved; persistence adds no processor state, DSP stage, or fixed "
        "latency. Implementation "
        f"{BASE_HEAD} is published on main; this docs closeout is its direct successor. UI-14d2b remains "
        "quiet-host-gated; UI-14f121, physical-device, and listening gates remain open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    done = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d104:" in line]
    pending = [i for i, line in enumerate(lines) if line.startswith(PENDING_PREFIX)]
    if done:
        if len(done) != 1 or pending or "Stereo Filter ID 96 round-trips all 39 project controls" not in lines[done[0]]:
            raise ValueError("implementation checklist has duplicate or inconsistent UI-14d104 evidence")
        return text
    previous = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d103:" in line]
    if len(previous) != 1 or len(pending) != 1:
        raise ValueError("implementation checklist is not at the expected pre-UI-14d104 state")
    lines.insert(previous[0] + 1, completion_line() + "\n")
    next_row = next(i for i, line in enumerate(lines) if line.startswith(PENDING_PREFIX))
    lines[next_row] = (
        "- [ ] Continue UI-14d with the next supported catalogue-order effect at picker ID 97, Step Tremolo; "
        "keep the parent open. UI-14d2b remains quiet-host-gated. Human listening, physical hardware, OS screen-reader, "
        "and sustained device timing remain manual or gated.\n"
    )
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    if CROSSWALK_MARKER in text:
        if text.count(CROSSWALK_MARKER) != 1 or "all thirty-nine controls" not in text:
            raise ValueError("crosswalk has duplicate or inconsistent UI-14d104 evidence")
        return text
    previous = "**UI-14d103 Volume/Pan persistence:**"
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith(previous)]
    if len(matches) != 1:
        raise ValueError("crosswalk is not at the expected UI-14d103 state")
    insertion = matches[0] + 1
    if insertion < len(lines) and not lines[insertion].strip():
        insertion += 1
    else:
        lines.insert(insertion, "\n")
        insertion += 1
    lines.insert(insertion, (
        "**UI-14d104 Stereo Filter persistence:** The existing project-authored ID 96 round-trips all thirty-nine "
        "controls through saved-rig presets, schema-41 scenes, portable scene-share import, and tab-local recovery. "
        "Schema-40 scenes apply project defaults; missing or off-step schema-41 values are rejected. Opening a saved "
        "copy remains staged until explicit Apply, and scene recall/recovery preserve the active source and Worklet. "
        "Six HeadlessChrome scene, Save Rig, and recovery captures at 390x844 and 1280x900 were reviewed, marked "
        "-revied, and removed by exact plan/apply. Existing effect-state size and browser CPU remain unresolved. "
        "Persistence adds no processor state, DSP stage, or fixed latency. No manufacturer parity is claimed; "
        "UI-14d2b remains quiet-host-gated.\n"
    ))
    result = "".join(lines)
    validate_crosswalk(result)
    return result


def update_latency(text: str) -> str:
    if LATENCY_MARKER in text:
        if text.count(LATENCY_MARKER) != 1 or "thirty-nine controls" not in text:
            raise ValueError("latency report has duplicate or inconsistent UI-14d104 evidence")
        return text
    if text.count("## Volume/Pan preset persistence (UI-14d103)") != 1:
        raise ValueError("latency report is not at the expected UI-14d103 state")
    section = """

## Stereo Filter preset persistence (UI-14d104)

The existing project-authored Stereo Filter at picker ID 96 now persists all
thirty-nine controls through saved-rig presets, schema-41 scenes, portable
scene shares, and tab-local recovery. Schema-40 scenes apply project defaults;
missing or off-step schema-41 values are rejected. Opening a saved copy stays
staged until explicit Apply. Persistence adds no processor state, DSP stage,
audio buffer, or fixed latency.

The browser review does not isolate the existing Stereo Filter state or its
CPU. Its timer cannot resolve effect-specific CPU percentage, so CPU remains
unmeasured. No new native benchmark was run. Six 390x844 and 1280x900 scene,
Save Rig, and recovery captures were visually reviewed and removed through
exact reviewed-scratch plans. The recovery source card shows no selected file
because the harness injects local Guitar-TECHS audio. No Windows-specific
preset path changed and no new Wine run was performed. Human listening and
sustained target-device timing remain open.
"""
    return text.rstrip() + section


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(
            isinstance(item, dict) and item.get("name") == NAME for item in rows
        ):
            raise ValueError(f"{key} is invalid or already includes UI-14d104")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14d104 closes Stereo Filter ID 96 persistence and visual acceptance only. Continue with the next "
        "supported catalogue-order processor, Step Tremolo at ID 97. Keep UI-14d2b quiet-host-gated and preserve "
        "UI-14f121's existing-browser prerequisite without retrying the rejected Chorus-with-playback flow."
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
        raise ValueError("serialized UI-14d104 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14d104")
    if state.get("previous_checkpoint_commit") != BASE_HEAD or state.get(
        "continuation_cursor", {}
    ).get("next_feature") != NEXT_FEATURE:
        raise ValueError("checkpoint lineage or UI-14 continuation is incorrect")
    if counts != (600, 368, 19):
        raise ValueError(f"research checkpoint counts differ from expected closeout: {counts}")


def base_inputs(*, allow_applied: bool = False) -> tuple[dict[str, object], str, str, str, str, bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14d104 implementation must match upstream main")
    status_paths = {
        line.split(maxsplit=1)[-1]
        for line in git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    }
    expected_paths = {
        "make/research.mk",
        "scripts/record_ui14d104_stereo_filter_persistence_checkpoint.py",
    }
    applied_paths = expected_paths | {
        "FLAGSHIP_EFFECT_COMPARISON.md", "IMPLEMENTATION_CHECKLIST.md", "LATENCY_AND_QUALITY.md",
        "research-state.json",
    }
    applied = status_paths == applied_paths
    staged_paths = set(git("diff", "--cached", "--name-only").splitlines())
    unstaged_paths = set(git("diff", "--name-only").splitlines())
    expected_unstaged = (
        {"make/research.mk", "FLAGSHIP_EFFECT_COMPARISON.md", "IMPLEMENTATION_CHECKLIST.md",
         "LATENCY_AND_QUALITY.md", "research-state.json"}
        if applied else {"make/research.mk"}
    )
    if ((status_paths != expected_paths and (not allow_applied or not applied)) or
            staged_paths or unstaged_paths != expected_unstaged):
        raise ValueError(f"worktree must contain only UI-14d104 closeout files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (599, 367, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    crosswalk_text = CROSSWALK_PATH.read_text(encoding="utf-8")
    latency_text = LATENCY_PATH.read_text(encoding="utf-8")
    if "**UI-14d103 Volume/Pan persistence:**" not in crosswalk_text:
        raise ValueError("working flagship crosswalk is missing the verified UI-14d103 result")
    if "## Volume/Pan preset persistence (UI-14d103)" not in latency_text:
        raise ValueError("working latency report is missing the verified UI-14d103 evidence")
    validate_crosswalk(crosswalk_text)
    return state, state_text, implementation_text, crosswalk_text, latency_text, applied


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "HEAD^") != BASE_HEAD or git("status", "--porcelain"):
        raise ValueError("published UI-14d104 closeout is not the clean direct successor of implementation")
    verify_state(json.loads(read_at(head, "research-state.json")))
    if "UI-14d104:" not in read_at(head, "IMPLEMENTATION_CHECKLIST.md") or (
        CROSSWALK_MARKER not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    ) or LATENCY_MARKER not in read_at(head, "LATENCY_AND_QUALITY.md"):
        raise ValueError("published UI-14d104 checklist, crosswalk, or latency evidence is missing")
    print("Published UI-14d104 Stereo Filter persistence closeout verified on synchronized main.")


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode == "verify":
        verify_published()
        return
    state, state_text, implementation_text, crosswalk_text, latency_text, applied = base_inputs(
        allow_applied=mode == "test",
    )
    expected_state = updated_state(state)
    next_state_text = render_state_text(state_text, expected_state)
    next_implementation_text = update_implementation(implementation_text)
    next_crosswalk_text = update_crosswalk(crosswalk_text)
    next_latency_text = update_latency(latency_text)
    verify_state(json.loads(next_state_text))
    if mode == "plan":
        print("UI-14d104 Stereo Filter persistence closeout plan:")
        print("  Record all thirty-nine existing controls in saved rigs, schema-41 scenes, portable shares, and recovery")
        print("  Preserve schema-40 defaults, strict validation, and staged review/Apply behavior")
        print("  research-state.json: completed 599 -> 600, active 367 -> 368, next research remains 19")
        print("  Continue catalogue order at supported picker ID 97, Step Tremolo")
        return
    if mode == "test":
        if applied:
            actual = {
                "IMPLEMENTATION_CHECKLIST.md": IMPLEMENTATION_PATH.read_text(encoding="utf-8"),
                "research-state.json": STATE_PATH.read_text(encoding="utf-8"),
                "FLAGSHIP_EFFECT_COMPARISON.md": CROSSWALK_PATH.read_text(encoding="utf-8"),
                "LATENCY_AND_QUALITY.md": LATENCY_PATH.read_text(encoding="utf-8"),
            }
            expected = {
                "IMPLEMENTATION_CHECKLIST.md": next_implementation_text,
                "research-state.json": next_state_text,
                "FLAGSHIP_EFFECT_COMPARISON.md": next_crosswalk_text,
                "LATENCY_AND_QUALITY.md": next_latency_text,
            }
            mismatches = sorted(path for path in expected if actual[path] != expected[path])
            if mismatches:
                raise ValueError(f"applied UI-14d104 docs differ from expected rendering: {mismatches}")
        if "UI-14d104:" not in next_implementation_text or CROSSWALK_MARKER not in next_crosswalk_text or (
            LATENCY_MARKER not in next_latency_text
        ):
            raise ValueError("UI-14d104 checklist, crosswalk, or latency evidence is incomplete")
        print("UI-14d104 checkpoint plan, research-state JSON, checklist, crosswalk, and latency validation pass.")
        return
    if mode == "apply":
        if applied:
            raise ValueError("UI-14d104 closeout is already applied")
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(LATENCY_PATH, next_latency_text)
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied the UI-14d104 research, crosswalk, latency, and implementation checklist closeout.")
        return
    raise SystemExit("usage: record_ui14d104_stereo_filter_persistence_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
