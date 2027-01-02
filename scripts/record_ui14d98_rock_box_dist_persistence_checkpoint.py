#!/usr/bin/env python3
"""Record the verified Rock Box Dist browser persistence checkpoint."""

from __future__ import annotations

import copy
from datetime import datetime
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

from record_ui14d97_asheville_persistence_checkpoint import (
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
TASK_STARTED = datetime(2027, 1, 2, 12, 11, tzinfo=TIMEZONE)
BASE_HEAD = "65e184a5d74643d88e9bb9365980929ed78b7b5d"
PREVIOUS_NAME = "Asheville Pattrn preset, scene, and recovery persistence — UI-14d97"
NAME = "Rock Box Dist preset, scene, and recovery persistence — UI-14d98"
NEXT_FEATURE = (
    "Continue UI-14d catalogue-order saved-rig, scene, portable-share, and recovery acceptance with Rock Box Boost "
    "at picker ID 89. Keep UI-14d2b behind its quiet-host gate; preserve UI-14f121's existing-browser prerequisite "
    "without retrying the rejected Chorus-with-playback flow. Keep physical endpoint, human-listening, screen-reader, "
    "and sustained device-timing checks manual or gated. Preserve the separate expression-volume, footswitch-display, "
    "and general research queues."
)
STATUS = (
    "The existing project-authored Rock Box Dist at picker ID 88 round-trips all four controls through local saved-rig "
    "presets and schema-35 scenes, with portable scene-share import and tab-local draft recovery. Schema-34 scenes "
    "remain accepted and apply the Rock Box Dist defaults; incomplete and off-step schema-35 state is rejected. "
    "Opening a saved copy stays staged until explicit Apply. Preset Apply, scene recall, and recovery preserve the "
    "existing active source and Worklet identities. The effect and picker membership were already present; this "
    "checkpoint adds persistence and missing browser effect-memory reporting, not a DSP algorithm."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset, scene, and recovery persistence review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md's Helix Stadium 1.4 Rock Box Dist entry documents Drive, Tone, and Level "
            "roles without numeric ranges/defaults or DSP. TabletFX's fourth Smoothing control and all values remain "
            "project-authored. This checkpoint verifies persistence only; it does not claim Line 6 or Z.Vex parity."
        ),
        "runtime": (
            "Headless Chromium with the local prerecorded Guitar-TECHS stereo DI loaded by the browser harness at "
            "390x844 and 1280x900. Browser output was muted; the source card remains at its no-file-selected "
            "presentation because the harness injects the local recording. No physical endpoint or device was used."
        ),
    },
    "feature": (
        "Persist the four existing Rock Box Dist controls in local saved-rig presets and schema-35 scenes, support "
        "portable scene-share build/import, preserve schema-34 compatibility/defaulting, reject incomplete and "
        "off-step current scenes, and keep saved-preset review and tab-local recovery separate from explicit audio Apply."
    ),
    "project_controls": (
        "Drive 0–1 (default 0.5, 0.01 step), Tone 0–1 (default 0.5, 0.01 step), Level −24…+12 dB (default 0 dB, "
        "0.1 dB step), and Smoothing 0–1000 ms (default 10 ms, 1 ms step). Numeric bounds/defaults and the "
        "one-pole soft-clipping topology are project-authored, not Helix Stadium or Z.Vex settings or DSP parity."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14d98-rock-box-dist-persistence-review` passes `web-js-check`, preset process-order "
            "66/66, and six local Guitar-TECHS HeadlessChrome cases at 390x844 and 1280x900. It verifies all four "
            "values in IndexedDB, Open-for-review followed by explicit Apply, schema-35 scene save/recall, portable "
            "share build/import, schema-34 defaulting, incomplete/off-step rejection, tab-local draft recovery, and "
            "source/Worklet identity. The focused Play review observes 376 stereo callbacks at 48 kHz/128 frames, "
            "reports 76 B active WASM effect state, and sees no silent blocks. `make -s web-js-check "
            "web-test-preset-process-order test-rock-box-dist` passes, with process-order 66/66 and native CTest 1/1."
        ),
        "visual_review": (
            "Six final scene, Save Rig, and recovery captures at 390x844 and 1280x900 were visually inspected. "
            "The scene and Save Rig views show the selected effect and its parameter controls; the recovery prompt "
            "shows Review draft and Discard draft. Content scrolls vertically without horizontal page overflow or "
            "clipped actions. All six were marked `-revied` and removed through the exact reviewed-scratch "
            "plan/apply flow. No screenshot or video is tracked."
        ),
        "resources": (
            "The effect reports 88 B native state and 76 B active WASM state. It adds zero fixed algorithmic latency "
            "and zero process allocations. Three sequential Release runs measured 20,000 callbacks after 3,000 "
            "warm-ups per profile; p50/p95/p99/p99.9/max percentiles as a share of the 2.666667 ms callback budget, "
            "and the host-load qualification, are recorded in LATENCY_AND_QUALITY.md. Every profile had zero "
            "deadline misses. HeadlessChrome's millisecond-fallback timer quantized effect-specific CPU to zero, so "
            "the browser CPU percentage is unavailable and is not described as zero cost."
        ),
        "windows": (
            "This checkpoint changes shared browser/WASM preset and scene plumbing and adds a native benchmark; no "
            "Windows host source or Windows-specific preset path changed. No new Wine run, Windows browser, endpoint, "
            "or physical device was used. The native Rock Box Dist test and Release benchmark pass on Linux."
        ),
        "publication": (
            f"Implementation and regressions {BASE_HEAD} are published on upstream main; this research/checklist "
            "closeout is its direct successor."
        ),
    },
    "remaining": [
        "UI-14d2b direct preset-file import and its broader dirty-import suite remain deferred until the recorded quiet-host gate clears; no gated flow was run.",
        "UI-14f121 remains blocked by the prior prompt-policy rejection and lack of an existing browser; do not retry the rejected Chorus-with-playback flow.",
        "Physical endpoint behavior, sustained target-device timing, OS screen-reader behavior, and human listening remain manual.",
        "Continue UI-14d with the next catalogue-order effect at picker ID 89, Rock Box Boost; preserve all independent research queues.",
    ],
    "qualification": (
        "This is a saved-rig, scene/share, recovery, and browser-memory-reporting checkpoint for the existing "
        "project-authored Rock Box Dist, not a fresh Helix Stadium audit or a claim of Line 6/Z.Vex DSP, settings, "
        "or sound parity. Project ranges/defaults remain project-authored. Native callback percentages are desktop "
        "processor-call diagnostics, not device CPU; browser callback CPU is unavailable because of timer resolution. "
        "Direct preset-file import remains in quiet-host-gated UI-14d2b. The UI-14f121 existing-browser prerequisite, "
        "physical-device checks, and manual listening remain open."
    ),
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}
CROSSWALK_EVIDENCE = (
    " UI-14d98 verifies all four existing project-authored controls in saved-rig presets, schema-35 scenes, portable "
    "scene-share import, and tab-local recovery; schema-34 defaults and incomplete/off-step-v35 rejection pass. "
    "Saved-preset review stays staged until explicit Apply; recall and recovery preserve source and Worklet identity. "
    "Six 390x844/1280x900 captures were reviewed, marked `-revied`, and removed by exact plan/apply. State is 88 B "
    "native / 76 B WASM with zero fixed latency and zero process allocations. The three-run native benchmark is "
    "qualified in LATENCY_AND_QUALITY.md; browser CPU remains unavailable because the timer falls back to millisecond "
    "resolution. Persistence adds no DSP. Direct preset-file import remains UI-14d2b quiet-host-gated."
)


def completion_line() -> str:
    completed_at = datetime.now(TIMEZONE).replace(second=0, microsecond=0)
    minutes = max(0, int((completed_at - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {completed_at:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14d98: "
        "Rock Box Dist ID 88 round-trips four controls through saved rigs, schema-35 scenes, portable shares, and "
        "tab-local recovery; schema-34 defaults and incomplete/off-step-v35 rejection pass. Local Guitar-TECHS "
        "HeadlessChrome verifies staged Open/explicit Apply and source/Worklet identity at 390x844 and 1280x900; "
        "six captures were reviewed, marked `-revied`, and removed by exact plan/apply. Process-order 66/66 and "
        "native CTest 1/1 pass. Three Release benchmarks report 88 B native/76 B WASM state, zero allocations and "
        "deadline misses, zero fixed latency, and qualified callback-budget percentages in LATENCY_AND_QUALITY.md. "
        f"Implementation {BASE_HEAD} is published on main; this docs closeout is its direct successor. UI-14d2b "
        "remains quiet-host-gated; UI-14f121, physical-device, and listening gates remain open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    done = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d98:" in line]
    pending = [i for i, line in enumerate(lines) if line.startswith(
        "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 88, Rock Box Dist;"
    )]
    if done:
        if len(done) != 1 or pending or "Rock Box Dist ID 88 round-trips four controls" not in lines[done[0]]:
            raise ValueError("implementation checklist has duplicate or inconsistent UI-14d98 evidence")
        return text
    previous = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d97:" in line]
    if len(previous) != 1 or len(pending) != 1:
        raise ValueError("implementation checklist is not at the expected pre-UI-14d98 state")
    lines.insert(previous[0] + 1, completion_line() + "\n")
    next_row = next(i for i, line in enumerate(lines) if line.startswith(
        "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 88, Rock Box Dist;"
    ))
    lines[next_row] = (
        "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 89, Rock Box Boost; keep the "
        "parent open. UI-14d2b remains quiet-host-gated. Human listening, physical hardware, OS screen-reader, and "
        "sustained device timing remain manual or gated.\n"
    )
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines) if line.startswith(
        "**Current Rock Box Dist checkpoint (2026-11-23):**"
    )]
    if len(rows) != 1:
        raise ValueError("Rock Box Dist crosswalk checkpoint is missing or duplicated")
    if "UI-14d98 verifies all four existing project-authored controls" in lines[rows[0]]:
        return text
    lines[rows[0]] = lines[rows[0]].rstrip("\r\n") + CROSSWALK_EVIDENCE + "\n"
    return "".join(lines)


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(
            isinstance(item, dict) and item.get("name") == NAME for item in rows
        ):
            raise ValueError(f"{key} is invalid or already includes UI-14d98")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14d98 closes Rock Box Dist ID 88 persistence and browser-memory reporting only. Continue with "
        "Rock Box Boost at picker ID 89; keep UI-14d2b quiet-host-gated and preserve UI-14f121's existing-browser "
        "prerequisite without retrying the rejected Chorus-with-playback flow."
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
        raise ValueError("serialized UI-14d98 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14d98")
    if state.get("previous_checkpoint_commit") != BASE_HEAD or state.get(
        "continuation_cursor", {}
    ).get("next_feature") != NEXT_FEATURE:
        raise ValueError("checkpoint lineage or UI-14 continuation is incorrect")
    if counts != (594, 362, 19):
        raise ValueError(f"research checkpoint counts differ from expected closeout: {counts}")


def base_inputs(*, allow_applied: bool = False) -> tuple[dict[str, object], str, str, str, bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14d98 implementation must match upstream main")
    status_paths = {
        line.split(maxsplit=1)[1]
        for line in git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    }
    expected_paths = {
        "make/research.mk", "scripts/record_ui14d98_rock_box_dist_persistence_checkpoint.py",
    }
    applied_paths = expected_paths | {
        "IMPLEMENTATION_CHECKLIST.md", "FLAGSHIP_EFFECT_COMPARISON.md", "research-state.json",
    }
    applied = status_paths == applied_paths
    if (status_paths != expected_paths and (not allow_applied or not applied)) or git(
        "diff", "--cached", "--name-only",
    ):
        raise ValueError(f"worktree must contain only UI-14d98 closeout files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (593, 361, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    working_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
    working_crosswalk = CROSSWALK_PATH.read_text(encoding="utf-8")
    if not applied and working_implementation != implementation_text:
        raise ValueError("working implementation checklist has unexpected edits before UI-14d98 closeout")
    validate_crosswalk(crosswalk_text)
    if not applied and working_crosswalk != crosswalk_text:
        raise ValueError("working flagship comparison has unexpected edits before UI-14d98 closeout")
    if applied:
        validate_crosswalk(working_crosswalk)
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
        raise ValueError("published UI-14d98 closeout is not the clean direct successor of implementation")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if "UI-14d98:" not in read_at(head, "IMPLEMENTATION_CHECKLIST.md") or (
        "UI-14d98 verifies all four existing project-authored controls" not in
        read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    ):
        raise ValueError("published UI-14d98 checklist or crosswalk evidence is missing")
    print("Published UI-14d98 Rock Box Dist persistence closeout verified on synchronized main.")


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
        print("UI-14d98 Rock Box Dist persistence closeout plan:")
        print("  Record four controls in saved rigs, schema-35 scenes, portable shares, and recovery")
        print("  Preserve schema-34 compatibility/defaulting, strict validation, and staged review/Apply behavior")
        print("  research-state.json: completed 593 -> 594, active 361 -> 362, next research remains 19")
        print("  Continue catalogue order at picker ID 89, Rock Box Boost; preserve quiet-host and manual gates")
        return
    if mode == "test":
        if applied:
            if (
                IMPLEMENTATION_PATH.read_text(encoding="utf-8") != next_implementation_text
                or CROSSWALK_PATH.read_text(encoding="utf-8") != next_crosswalk_text
                or STATE_PATH.read_text(encoding="utf-8") != next_state_text
            ):
                raise ValueError("applied UI-14d98 docs differ from expected rendered checkpoint")
        elif next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text:
            raise ValueError("UI-14d98 did not produce the expected checklist and crosswalk changes")
        if "UI-14d98:" not in next_implementation_text or CROSSWALK_EVIDENCE not in next_crosswalk_text:
            raise ValueError("UI-14d98 evidence is missing from the checklist or crosswalk")
        print("UI-14d98 checkpoint plan, research-state JSON, checklist, and crosswalk validation pass.")
        return
    if mode == "apply":
        if applied:
            raise ValueError("UI-14d98 closeout is already applied")
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied the UI-14d98 implementation, crosswalk, and research-state closeout.")
        return
    raise SystemExit("usage: record_ui14d98_rock_box_dist_persistence_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
