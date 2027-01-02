#!/usr/bin/env python3
"""Record the verified Rock Box Boost browser persistence checkpoint."""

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
TASK_STARTED = datetime(2027, 1, 2, 13, 26, tzinfo=TIMEZONE)
BASE_HEAD = "144be9abe758f25de8e29972eb006757f48a8972"
PREVIOUS_NAME = "Rock Box Dist preset, scene, and recovery persistence — UI-14d98"
NAME = "Rock Box Boost preset, scene, and recovery persistence — UI-14d99"
NEXT_FEATURE = (
    "Continue UI-14d catalogue-order saved-rig, scene, portable-share, and recovery acceptance with Stereo Panner "
    "at picker ID 90. Keep UI-14d2b behind its quiet-host gate; preserve UI-14f121's existing-browser prerequisite "
    "without retrying the rejected Chorus-with-playback flow. Keep physical endpoint, human-listening, screen-reader, "
    "and sustained device-timing checks manual or gated. Preserve the separate expression-volume, footswitch-display, "
    "and general research queues."
)
STATUS = (
    "The existing project-authored Rock Box Boost at picker ID 89 round-trips Boost, Level, and smoothing through "
    "local saved-rig presets, schema-36 scenes, portable scene-share import, and tab-local draft recovery. Schema-35 "
    "scenes remain accepted and apply the Rock Box Boost defaults; incomplete and off-step schema-36 state is "
    "rejected. Opening a saved copy stays staged until explicit Apply. Preset Apply, scene recall, and recovery "
    "preserve the existing active source and Worklet identities. This checkpoint adds persistence and browser "
    "effect-memory reporting, not a DSP algorithm."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset, scene, and recovery persistence review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "The Rock Box Boost crosswalk records Helix Stadium 1.4's Boost and Level roles without numeric bounds, "
            "defaults, or DSP topology. TabletFX's numeric ranges, defaults, smoothing, and two linear gain stages "
            "are project-authored; this checkpoint tests persistence only and claims no Line 6 or Z.Vex parity."
        ),
        "runtime": (
            "Headless Chromium with the local prerecorded Guitar-TECHS stereo DI loaded by the browser harness at "
            "390x844 and 1280x900. Browser output was muted; the source card remains at its no-file-selected "
            "presentation because the harness injects the local recording. No physical endpoint or device was used."
        ),
    },
    "feature": (
        "Persist Boost, Level, and smoothing in local saved-rig presets and schema-36 scenes, support portable "
        "scene-share build/import, preserve schema-35 compatibility/defaulting, reject incomplete and off-step "
        "current scenes, and keep saved-preset review and tab-local recovery separate from explicit audio Apply."
    ),
    "project_controls": (
        "Boost 0…+24 dB (default 0 dB, 0.1 dB step), overall Level −24…+12 dB (default 0 dB, 0.1 dB step), and "
        "smoothing 0…1000 ms (default 10 ms, 1 ms step). Line 6 publishes the two control roles but no bounds, "
        "defaults, or DSP. Numeric settings and the processor topology are project-authored."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14d99-rock-box-boost-persistence-review` passes `web-js-check`, preset process-order "
            "67/67, and six local Guitar-TECHS HeadlessChrome cases at 390x844 and 1280x900. It verifies exact "
            "IndexedDB values, staged Open then explicit Apply, schema-36 scene save/recall, portable-share build/import, "
            "schema-35 defaulting, incomplete/off-step rejection, tab-local recovery, and source/Worklet identity. "
            "`make -s test-rock-box-boost` passes native CTest 1/1."
        ),
        "visual_review": (
            "Six scene, Save Rig, and recovery captures at 390x844 and 1280x900 were visually inspected. The scene "
            "and Save Rig views show Rock Box Boost in the enabled chain; the recovery prompt shows Review draft and "
            "Discard draft. Content scrolls vertically without horizontal page overflow or clipped actions. All six "
            "were marked `-revied` and removed through exact reviewed-scratch plan/apply. No screenshot or video is tracked."
        ),
        "resources": (
            "State is 64 B native and 52 B active WASM, fixed latency is zero frames, and every native run counted "
            "zero processing allocations and zero deadline misses. Three sequential Release runs used 20,000 measured "
            "callbacks after 3,000 warm-ups per profile; the measured callback-budget percentages and timer/host "
            "qualifications are recorded in LATENCY_AND_QUALITY.md. HeadlessChrome did not resolve effect-specific "
            "callback time, so browser CPU is unavailable rather than zero cost."
        ),
        "windows": (
            "The changes use shared browser/WASM preset and scene plumbing and add a native benchmark; no Windows "
            "host source or Windows-specific preset path changed. No new Wine run, Windows browser, endpoint, or "
            "physical device was used. Focused native tests and the Release benchmark pass on Linux."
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
        "Continue UI-14d with the next catalogue-order effect at picker ID 90, Stereo Panner; preserve all independent research queues.",
    ],
    "qualification": (
        "This is a saved-rig, scene/share, recovery, and browser-memory-reporting checkpoint for the existing "
        "project-authored Rock Box Boost, not a fresh Helix Stadium audit or a claim of Line 6/Z.Vex DSP, settings, "
        "or sound parity. Project ranges/defaults remain project-authored. Native callback percentages are desktop "
        "processor-call diagnostics, not device CPU; browser callback CPU is unavailable because the timer did not "
        "resolve effect-specific time. Direct preset-file import remains in quiet-host-gated UI-14d2b; the UI-14f121 "
        "existing-browser prerequisite, physical-device checks, and manual listening remain open."
    ),
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}
CROSSWALK_MARKER = "**UI-14d99 Rock Box Boost persistence:**"


def completion_line() -> str:
    completed_at = datetime.now(TIMEZONE).replace(second=0, microsecond=0)
    minutes = max(0, int((completed_at - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {completed_at:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14d99: "
        "Rock Box Boost ID 89 round-trips Boost, Level, and smoothing through saved rigs, schema-36 scenes, portable "
        "shares, and tab-local recovery; schema-35 defaults and incomplete/off-step-v36 rejection pass. Local "
        "Guitar-TECHS HeadlessChrome verifies staged Open/explicit Apply and source/Worklet identity at 390x844 and "
        "1280x900. Process-order 67/67 and native CTest 1/1 pass. Six captures were inspected, marked `-revied`, and "
        "removed by exact plan/apply. Three Release runs report 64 B native/52 B WASM state, zero allocations and "
        "deadline misses, and zero fixed latency; qualified measurements are in LATENCY_AND_QUALITY.md. Browser CPU "
        "remains unavailable because the effect-specific timer did not resolve. Implementation "
        f"{BASE_HEAD} is published on main; this docs closeout is its direct successor. UI-14d2b remains "
        "quiet-host-gated; UI-14f121, physical-device, and listening gates remain open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    done = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d99:" in line]
    pending = [i for i, line in enumerate(lines) if line.startswith(
        "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 89, Rock Box Boost;"
    )]
    if done:
        if len(done) != 1 or pending or "Rock Box Boost ID 89 round-trips" not in lines[done[0]]:
            raise ValueError("implementation checklist has duplicate or inconsistent UI-14d99 evidence")
        return text
    previous = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d98:" in line]
    if len(previous) != 1 or len(pending) != 1:
        raise ValueError("implementation checklist is not at the expected pre-UI-14d99 state")
    lines.insert(previous[0] + 1, completion_line() + "\n")
    next_row = next(i for i, line in enumerate(lines) if line.startswith(
        "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 89, Rock Box Boost;"
    ))
    lines[next_row] = (
        "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 90, Stereo Panner; keep the "
        "parent open. UI-14d2b remains quiet-host-gated. Human listening, physical hardware, OS screen-reader, and "
        "sustained device timing remain manual or gated.\n"
    )
    return "".join(lines)


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(
            isinstance(item, dict) and item.get("name") == NAME for item in rows
        ):
            raise ValueError(f"{key} is invalid or already includes UI-14d99")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14d99 closes Rock Box Boost ID 89 persistence and browser-memory reporting only. Continue with Stereo "
        "Panner at picker ID 90; keep UI-14d2b quiet-host-gated and preserve UI-14f121's existing-browser "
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
        raise ValueError("serialized UI-14d99 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14d99")
    if state.get("previous_checkpoint_commit") != BASE_HEAD or state.get(
        "continuation_cursor", {}
    ).get("next_feature") != NEXT_FEATURE:
        raise ValueError("checkpoint lineage or UI-14 continuation is incorrect")
    if counts != (595, 363, 19):
        raise ValueError(f"research checkpoint counts differ from expected closeout: {counts}")


def base_inputs(*, allow_applied: bool = False) -> tuple[dict[str, object], str, str, bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14d99 implementation must match upstream main")
    status_paths = {
        line.split(maxsplit=1)[1]
        for line in git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    }
    expected_paths = {
        "FLAGSHIP_EFFECT_COMPARISON.md", "LATENCY_AND_QUALITY.md", "make/research.mk",
        "scripts/record_ui14d99_rock_box_boost_persistence_checkpoint.py",
    }
    applied_paths = expected_paths | {"IMPLEMENTATION_CHECKLIST.md", "research-state.json"}
    applied = status_paths == applied_paths
    if (status_paths != expected_paths and (not allow_applied or not applied)) or git(
        "diff", "--cached", "--name-only",
    ):
        raise ValueError(f"worktree must contain only UI-14d99 closeout files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (594, 362, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    if CROSSWALK_MARKER not in CROSSWALK_PATH.read_text(encoding="utf-8"):
        raise ValueError("working flagship crosswalk is missing the verified UI-14d99 result")
    if "## Rock Box Boost isolated DSP measurement (UI-14d99)" not in LATENCY_PATH.read_text(encoding="utf-8"):
        raise ValueError("working latency report is missing the verified UI-14d99 measurements")
    validate_crosswalk(CROSSWALK_PATH.read_text(encoding="utf-8"))
    return state, state_text, implementation_text, applied


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "HEAD^") != BASE_HEAD or git("status", "--porcelain"):
        raise ValueError("published UI-14d99 closeout is not the clean direct successor of implementation")
    verify_state(json.loads(read_at(head, "research-state.json")))
    if "UI-14d99:" not in read_at(head, "IMPLEMENTATION_CHECKLIST.md") or (
        CROSSWALK_MARKER not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    ) or "## Rock Box Boost isolated DSP measurement (UI-14d99)" not in read_at(
        head, "LATENCY_AND_QUALITY.md",
    ):
        raise ValueError("published UI-14d99 checklist, crosswalk, or latency evidence is missing")
    print("Published UI-14d99 Rock Box Boost persistence closeout verified on synchronized main.")


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode == "verify":
        verify_published()
        return
    state, state_text, implementation_text, applied = base_inputs(allow_applied=mode == "test")
    expected_state = updated_state(state)
    next_state_text = render_state_text(state_text, expected_state)
    next_implementation_text = update_implementation(implementation_text)
    verify_state(json.loads(next_state_text))
    if mode == "plan":
        print("UI-14d99 Rock Box Boost persistence closeout plan:")
        print("  Record Boost, Level, and smoothing in saved rigs, schema-36 scenes, portable shares, and recovery")
        print("  Preserve schema-35 compatibility/defaulting, strict validation, and staged review/Apply behavior")
        print("  research-state.json: completed 594 -> 595, active 362 -> 363, next research remains 19")
        print("  Continue catalogue order at picker ID 90, Stereo Panner; preserve quiet-host and manual gates")
        return
    if mode == "test":
        if applied:
            if IMPLEMENTATION_PATH.read_text(encoding="utf-8") != next_implementation_text or (
                STATE_PATH.read_text(encoding="utf-8") != next_state_text
            ):
                raise ValueError("applied UI-14d99 docs differ from expected rendered checkpoint")
        elif next_implementation_text == implementation_text:
            raise ValueError("UI-14d99 did not update the implementation checklist")
        if "UI-14d99:" not in next_implementation_text:
            raise ValueError("UI-14d99 evidence is missing from the implementation checklist")
        print("UI-14d99 checkpoint plan, research-state JSON, checklist, crosswalk, and latency validation pass.")
        return
    if mode == "apply":
        if applied:
            raise ValueError("UI-14d99 closeout is already applied")
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied the UI-14d99 implementation checklist and research-state closeout.")
        return
    raise SystemExit("usage: record_ui14d99_rock_box_boost_persistence_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
