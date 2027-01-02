#!/usr/bin/env python3
"""Record the verified Stereo Panner browser persistence checkpoint."""

from __future__ import annotations

import copy
from datetime import datetime
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

from record_ui14d97_asheville_persistence_checkpoint import (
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
TASK_STARTED = datetime(2027, 1, 2, 14, 2, tzinfo=TIMEZONE)
COMPLETED_AT = datetime(2027, 1, 2, 14, 43, tzinfo=TIMEZONE)
BASE_HEAD = "ce188a6de4a4c79cf6e9069418531481d1647ede"
PREVIOUS_NAME = "Rock Box Boost preset, scene, and recovery persistence — UI-14d99"
NAME = "Stereo Panner preset, scene, and recovery persistence — UI-14d100"
NEXT_FEATURE = (
    "Continue UI-14d catalogue-order saved-rig, scene, portable-share, and recovery acceptance with Poly Sustain "
    "at picker ID 91. Keep UI-14d2b behind its quiet-host gate; preserve UI-14f121's existing-browser prerequisite "
    "without retrying the rejected Chorus-with-playback flow. Keep physical endpoint, human-listening, screen-reader, "
    "and sustained device-timing checks manual or gated. Preserve the separate expression-volume, footswitch-display, "
    "and general research queues."
)
STATUS = (
    "The existing project-authored Stereo Panner at picker ID 90 round-trips all fourteen controls through local "
    "saved-rig presets, schema-37 scenes, portable scene-share import, and tab-local draft recovery. Schema-36 scenes "
    "remain accepted and apply the Stereo Panner defaults; incomplete and off-step schema-37 state is rejected. "
    "Opening a saved copy stays staged until explicit Apply. Preset Apply, scene recall, and recovery preserve the "
    "existing active source and Worklet identities. This checkpoint adds persistence and acceptance evidence, not a "
    "DSP algorithm or a new picker item."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset, scene, and recovery persistence review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "This records the existing project-authored Stereo Panner persistence flow. Its fourteen controls, "
            "ranges, defaults, and DSP are not attributed to a flagship manufacturer and no vendor settings, UI, "
            "DSP, or sound parity is claimed."
        ),
        "runtime": (
            "Headless Chromium with the local prerecorded Guitar-TECHS stereo DI injected by the browser harness at "
            "390x844 and 1280x900. Browser output was muted; the source card remains at its no-file-selected "
            "presentation because the harness injects the local recording. No physical endpoint or device was used."
        ),
    },
    "feature": (
        "Persist rate, width, waveform, tempo sync, tempo, division, duty, shape, phase, center pan, ducking, level, "
        "balance, and smoothing in saved-rig presets and schema-37 scenes; support portable scene-share build/import; "
        "preserve schema-36 compatibility/defaulting; reject incomplete or off-step current scenes; and keep saved-copy "
        "review and tab-local recovery separate from explicit audio Apply."
    ),
    "project_controls": (
        "Fourteen project-authored controls: rate_hz, width_percent, waveform, tempo_sync, tempo_bpm, division, "
        "duty_cycle_percent, shape_percent, phase_degrees, pan_center_percent, ducking_percent, level_db, "
        "balance_percent, and smoothing_ms. Defaults and bounds are defined by the project schema, not copied from "
        "a related model or manufacturer."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14d100-stereo-panner-persistence-review` passes `web-js-check`, preset process-order "
            "68/68, and six local Guitar-TECHS HeadlessChrome cases at 390x844 and 1280x900. It verifies exact "
            "IndexedDB values, staged Open then explicit Apply, schema-37 scene save/recall, portable-share build/import, "
            "schema-36 defaulting, incomplete/off-step rejection, tab-local recovery, and source/Worklet identity. "
            "`make -s test-reviewed-scratch` passes 10/10 after exact capture cleanup."
        ),
        "visual_review": (
            "Six scene, Save Rig, and recovery captures at 390x844 and 1280x900 were visually inspected. Scene and "
            "Save Rig show the enabled Stereo Panner in the chain; recovery presents Review draft and Discard draft. "
            "The page scrolls vertically without horizontal overflow; controls remain available below the mobile "
            "viewport. All six were marked `-revied` and removed through exact reviewed-scratch plan/apply. No image "
            "or video is tracked."
        ),
        "resources": (
            "The existing browser test reported 116 B of active Stereo Panner effect state. This persistence-only "
            "checkpoint adds no DSP stage, effect buffer, PCM conversion, or fixed latency. Its browser timing uses a "
            "1 ms fallback timer against a 2.667 ms audio callback; the observed averages around 0.1–0.4% and peak "
            "37.5% are too coarsely quantized to claim isolated CPU use. No new native benchmark was run."
        ),
        "windows": (
            "The change uses shared browser/WASM preset and scene plumbing. The six browser cases ran under local "
            "HeadlessChrome on Linux; no native Windows UI, browser, WASAPI endpoint, or physical device was used. "
            "No Windows-specific preset path changed."
        ),
        "publication": (
            f"Implementation and regressions {BASE_HEAD} are published on upstream main; this research/checklist "
            "closeout is its direct successor."
        ),
    },
    "remaining": [
        "Continue UI-14d at the next catalogue-order picker entry, ID 91 Poly Sustain; keep the parent open.",
        "UI-14d2b direct preset-file import and its broader dirty-import suite remain deferred until the recorded quiet-host gate clears; no gated flow was run.",
        "UI-14f121 remains blocked by the prior prompt-policy rejection and lack of an existing browser; do not retry the rejected Chorus-with-playback flow.",
        "Physical endpoint behavior, sustained target-device timing, OS screen-reader behavior, and human listening remain manual.",
    ],
    "qualification": (
        "This is a saved-rig, schema-37 scene/share, recovery, and visual acceptance checkpoint for the existing "
        "project-authored Stereo Panner, not a fresh flagship audit or a claim of vendor DSP, settings, UI, or sound "
        "parity. The browser timer did not resolve effect-specific callback time, so CPU is unavailable rather than "
        "zero-cost. Direct preset-file import remains in quiet-host-gated UI-14d2b; the UI-14f121 existing-browser "
        "prerequisite, physical-device checks, and manual listening remain open."
    ),
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}
CROSSWALK_MARKER = "**UI-14d100 Stereo Panner persistence:**"
LATENCY_MARKER = "## Stereo Panner preset persistence (UI-14d100)"


def completion_line() -> str:
    minutes = max(0, int((COMPLETED_AT - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {COMPLETED_AT:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14d100: "
        "Stereo Panner ID 90 round-trips all fourteen project controls through saved rigs, schema-37 scenes, "
        "portable shares, and tab-local recovery; schema-36 defaults and incomplete/off-step-v37 rejection pass. "
        "Local Guitar-TECHS HeadlessChrome verifies staged Open/explicit Apply and source/Worklet identity at "
        "390x844 and 1280x900. Process-order passes 68/68. Six captures were inspected, marked `-revied`, and "
        "removed by exact plan/apply; reviewed-scratch tests pass 10/10. The existing state is 116 B; persistence "
        "adds no DSP stage or fixed latency. Browser CPU is unavailable because its 1 ms timer cannot resolve the "
        "2.667 ms callback. Implementation "
        f"{BASE_HEAD} is published on main; this docs closeout is its direct successor. UI-14d2b remains "
        "quiet-host-gated; UI-14f121, physical-device, and listening gates remain open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    done = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d100:" in line]
    pending_prefix = "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 90, Stereo Panner;"
    pending = [i for i, line in enumerate(lines) if line.startswith(pending_prefix)]
    if done:
        if len(done) != 1 or pending or "Stereo Panner ID 90 round-trips" not in lines[done[0]]:
            raise ValueError("implementation checklist has duplicate or inconsistent UI-14d100 evidence")
        return text
    previous = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d99:" in line]
    if len(previous) != 1 or len(pending) != 1:
        raise ValueError("implementation checklist is not at the expected pre-UI-14d100 state")
    lines.insert(previous[0] + 1, completion_line() + "\n")
    next_row = next(i for i, line in enumerate(lines) if line.startswith(pending_prefix))
    lines[next_row] = (
        "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 91, Poly Sustain; keep the "
        "parent open. UI-14d2b remains quiet-host-gated. Human listening, physical hardware, OS screen-reader, and "
        "sustained device timing remain manual or gated.\n"
    )
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    if CROSSWALK_MARKER in text:
        lines = text.splitlines(keepends=True)
        marker_line = next(i for i, line in enumerate(lines) if line.startswith(CROSSWALK_MARKER))
        if (text.count(CROSSWALK_MARKER) != 1 or "all fourteen controls" not in text or
                marker_line == 0 or lines[marker_line - 1].strip()):
            raise ValueError("crosswalk has duplicate or inconsistent UI-14d100 evidence")
        return text
    previous = "**UI-14d99 Rock Box Boost persistence:**"
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith(previous)]
    if len(matches) != 1:
        raise ValueError("crosswalk is not at the expected UI-14d99 state")
    insertion = matches[0] + 1
    if insertion < len(lines) and not lines[insertion].strip():
        insertion += 1
    else:
        lines.insert(insertion, "\n")
        insertion += 1
    lines.insert(insertion, (
        "**UI-14d100 Stereo Panner persistence:** The existing project-authored ID 90 now round-trips all fourteen "
        "controls through saved-rig presets, schema-37 scenes, portable scene-share import, and tab-local recovery. "
        "Schema-36 scenes apply the project defaults; incomplete or off-step schema-37 values are rejected. Opening "
        "a saved copy remains staged until explicit Apply, and scene recall/recovery preserve the active source and "
        "Worklet. Six HeadlessChrome scene, Save Rig, and recovery captures at 390x844 and 1280x900 were reviewed, "
        "marked `-revied`, and removed by exact plan/apply. Existing effect state is 116 B; persistence adds no DSP "
        "stage or fixed latency. The browser timer does not resolve isolated CPU. No vendor control, UI, DSP, or "
        "sound parity is claimed; UI-14d2b remains quiet-host-gated.\n"
    ))
    result = "".join(lines)
    validate_crosswalk(result)
    return result


def update_latency(text: str) -> str:
    if LATENCY_MARKER in text:
        if text.count(LATENCY_MARKER) != 1 or "1 ms fallback timer" not in text:
            raise ValueError("latency report has duplicate or inconsistent UI-14d100 evidence")
        return text
    if text.count("## Rock Box Boost isolated DSP measurement (UI-14d99)") != 1:
        raise ValueError("latency report is not at the expected UI-14d99 state")
    section = """

## Stereo Panner preset persistence (UI-14d100)

The existing project-authored Stereo Panner at picker ID 90 now persists all
fourteen controls through saved-rig presets, schema-37 scenes, portable scene
shares, and tab-local recovery. Schema-36 scenes default the new stage; invalid
current-schema values are rejected. Opening a saved copy stays staged until
explicit Apply. No audio algorithm or processor was added by this persistence
checkpoint. The browser test reports 116 B of existing active effect state; it
did not isolate native processor state or run a new native benchmark.

No new DSP stage, effect buffer, host conversion, or fixed algorithmic latency
is introduced. The browser's 1 ms fallback timer is too coarse against a
2.667 ms callback to quantify the observed approximately 0.1–0.4% averages or
37.5% peak as panner CPU; report browser CPU as unavailable, not zero. These
values do not establish target-device performance. Six 390x844 and 1280x900
scene, Save Rig, and recovery screenshots were reviewed and removed through
exact reviewed-scratch plans. Linux HeadlessChrome is not a Windows endpoint or
physical-device playback test. Human listening and sustained target-device
timing remain open.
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
            raise ValueError(f"{key} is invalid or already includes UI-14d100")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14d100 closes Stereo Panner ID 90 persistence and visual acceptance only. Continue with Poly Sustain "
        "at picker ID 91; keep UI-14d2b quiet-host-gated and preserve UI-14f121's existing-browser prerequisite "
        "without retrying the rejected Chorus-with-playback flow."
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
        raise ValueError("serialized UI-14d100 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14d100")
    if state.get("previous_checkpoint_commit") != BASE_HEAD or state.get(
        "continuation_cursor", {}
    ).get("next_feature") != NEXT_FEATURE:
        raise ValueError("checkpoint lineage or UI-14 continuation is incorrect")
    if counts != (596, 364, 19):
        raise ValueError(f"research checkpoint counts differ from expected closeout: {counts}")


def base_inputs(*, allow_applied: bool = False) -> tuple[dict[str, object], str, str, str, str, bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14d100 implementation must match upstream main")
    status_paths = {
        line.split(maxsplit=1)[-1]
        for line in git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    }
    expected_paths = {
        "make/research.mk",
        "scripts/record_ui14d100_stereo_panner_persistence_checkpoint.py",
    }
    applied_paths = expected_paths | {
        "FLAGSHIP_EFFECT_COMPARISON.md", "IMPLEMENTATION_CHECKLIST.md", "LATENCY_AND_QUALITY.md",
        "research-state.json",
    }
    applied = status_paths == applied_paths
    staged_paths = set(git("diff", "--cached", "--name-only").splitlines())
    unstaged_paths = set(git("diff", "--name-only").splitlines())
    valid_stage = not staged_paths or (allow_applied and staged_paths == applied_paths)
    valid_worktree = not unstaged_paths or (allow_applied and not staged_paths)
    if ((status_paths != expected_paths and (not allow_applied or not applied)) or
            not valid_stage or not valid_worktree):
        raise ValueError(f"worktree must contain only UI-14d100 closeout files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (595, 363, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    crosswalk_text = CROSSWALK_PATH.read_text(encoding="utf-8")
    latency_text = LATENCY_PATH.read_text(encoding="utf-8")
    if "**UI-14d99 Rock Box Boost persistence:**" not in crosswalk_text:
        raise ValueError("working flagship crosswalk is missing the verified UI-14d99 result")
    if "## Rock Box Boost isolated DSP measurement (UI-14d99)" not in latency_text:
        raise ValueError("working latency report is missing the verified UI-14d99 evidence")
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
        raise ValueError("published UI-14d100 closeout is not the clean direct successor of implementation")
    verify_state(json.loads(read_at(head, "research-state.json")))
    if "UI-14d100:" not in read_at(head, "IMPLEMENTATION_CHECKLIST.md") or (
        CROSSWALK_MARKER not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    ) or LATENCY_MARKER not in read_at(head, "LATENCY_AND_QUALITY.md"):
        raise ValueError("published UI-14d100 checklist, crosswalk, or latency evidence is missing")
    print("Published UI-14d100 Stereo Panner persistence closeout verified on synchronized main.")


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
        print("UI-14d100 Stereo Panner persistence closeout plan:")
        print("  Record all fourteen existing controls in saved rigs, schema-37 scenes, portable shares, and recovery")
        print("  Preserve schema-36 compatibility/defaulting, strict validation, and staged review/Apply behavior")
        print("  research-state.json: completed 595 -> 596, active 363 -> 364, next research remains 19")
        print("  Continue catalogue order at picker ID 91, Poly Sustain; preserve quiet-host and manual gates")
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
                raise ValueError(f"applied UI-14d100 docs differ from expected rendering: {mismatches}")
        if "UI-14d100:" not in next_implementation_text or CROSSWALK_MARKER not in next_crosswalk_text or (
            LATENCY_MARKER not in next_latency_text
        ):
            raise ValueError("UI-14d100 checklist, crosswalk, or latency evidence is incomplete")
        print("UI-14d100 checkpoint plan, research-state JSON, checklist, crosswalk, and latency validation pass.")
        return
    if mode == "apply":
        if applied:
            raise ValueError("UI-14d100 closeout is already applied")
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(LATENCY_PATH, next_latency_text)
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied the UI-14d100 research, crosswalk, latency, and implementation checklist closeout.")
        return
    raise SystemExit("usage: record_ui14d100_stereo_panner_persistence_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
