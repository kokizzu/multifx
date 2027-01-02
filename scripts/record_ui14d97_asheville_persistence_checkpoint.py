#!/usr/bin/env python3
"""Record the verified Asheville Pattrn browser preset/scene checkpoint."""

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
TASK_STARTED = datetime(2027, 1, 2, 11, 30, tzinfo=TIMEZONE)
BASE_HEAD = "935782d500868f18d084ab0c581ff8e823c50a86"
PREVIOUS_NAME = "Stereo Crossover preset, scene, and recovery persistence — UI-14d96"
NAME = "Asheville Pattrn preset, scene, and recovery persistence — UI-14d97"
NEXT_FEATURE = (
    "Continue UI-14d catalogue-order saved-rig, scene, portable-share, and recovery acceptance with Rock Box Dist "
    "at picker ID 88. Keep UI-14d2b behind its quiet-host gate; preserve UI-14f121's existing-browser prerequisite "
    "without retrying the rejected Chorus-with-playback flow. Keep physical endpoint, human-listening, "
    "screen-reader, and sustained device-timing checks manual or gated. Preserve the separate expression-volume, "
    "footswitch-display, and general research queues."
)
STATUS = (
    "The existing project-authored Asheville Pattrn at picker ID 87 round-trips all seventeen controls through "
    "local saved-rig presets and schema-34 scenes, including portable scene-share import and tab-local draft "
    "recovery. Schema-33 scenes remain accepted and apply the existing Asheville defaults. Opening a saved copy "
    "stays staged until explicit Apply. Preset Apply, scene recall, and recovery preserve the existing active source "
    "and Worklet identities. The effect, picker membership, and DSP algorithm were already present; this checkpoint "
    "adds persistence only."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset, scene, and recovery persistence review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md's existing Asheville Pattrn entry and UI-14c99 review identify the "
            "project-authored eight-band sequenced filter at picker ID 87 and preserve the Line 6/Moog model-role "
            "qualification. This checkpoint tests persistence only; it does not claim vendor control, DSP, or sound parity."
        ),
        "runtime": (
            "Headless Chromium with the local prerecorded Guitar-TECHS stereo DI loaded by the browser harness. "
            "Browser output was muted; the source card remains at its initial no-file-selected presentation because "
            "the test loads the local fixture directly. No physical endpoint or device was used."
        ),
    },
    "feature": (
        "Persist all seventeen existing Asheville Pattrn controls in local saved-rig presets and schema-34 scenes, "
        "support portable scene-share build/import, preserve schema-33 compatibility/defaulting, reject incomplete "
        "and off-step current scenes, and keep saved-preset review and tab-local recovery separate from explicit audio Apply."
    ),
    "project_controls": (
        "These are existing project-authored controls, not Line 6 or Moog settings: Bank 0/1 (BASS/MIDS, default "
        "BASS), Pattern 0–7 (default 0), eight band levels 0–1 (default 1 each, 0.01 steps), Drive 0–18 dB "
        "(default 0, 0.1 dB steps), Output −24…+12 dB (default 0, 0.1 dB steps), Mix 0–1 (default 0.5, 0.01 "
        "steps), Rate 0.05–10 Hz (default 0.75, 0.05 Hz steps), Resonance Q 0.5–12 (default 3, 0.01 steps), "
        "Envelope Shape 0–1 (default 0.5, 0.01 steps), and Smoothing 0–1000 ms (default 10 ms, 1 ms steps)."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14d97-asheville-persistence-review` passes `web-js-check`, preset process-order "
            "65/65, and six local Guitar-TECHS HeadlessChrome cases at 390x844 and 1280x900. It verifies all "
            "seventeen values in IndexedDB, Open-for-review followed by explicit Apply, schema-34 scene save/recall, "
            "portable-share build/import, schema-33 defaulting, incomplete/off-step rejection, tab-local draft "
            "recovery, and source/Worklet identity. Additional `web-test-scene-mapping`, `web-test-rig-scene-share`, "
            "Stereo Crossover, Octave Fuzz, and Tape Echo browser preset regressions pass. One supplementary Make "
            "batch stopped at an absent `web-test-rig-ash-save` convenience target after its preceding targets passed; "
            "the canonical UI-14d97 target invokes the save and recovery self-tests directly and then passed. An "
            "initial canonical attempt refused to overwrite six existing review artifacts; those files were reviewed, "
            "marked, and removed by exact plan/apply before the complete target was rerun successfully."
        ),
        "visual_review": (
            "Six final scene, Save Rig, and recovery captures at 390x844 and 1280x900 were visually inspected. "
            "Phone scene/Save Rig content uses vertical page scrolling with no horizontal overflow; desktop Save Rig "
            "content also continues below the viewport by ordinary vertical scrolling. The recovery notice and its "
            "Review draft/Discard draft actions fit at both sizes. The phone source card shows no file selected because "
            "the harness injects the local recording; automation confirms the same source and Worklet remain active. "
            "All six were marked `-revied` then removed via exact reviewed-scratch plan/apply: scene phone 65,417 B "
            "SHA256 714f7059f9eeaa3f31e9bec361caff65f13518713bb82ac83461d682b5dfd848; scene desktop 94,655 B "
            "SHA256 b490370cd774e21a58f5ae45e1cdc35bfce551435140420e2762120809c5a1fb; Save Rig phone 68,022 B "
            "SHA256 bb3d7cce1ffdc9bba75edba1eea76a1a6f34554b3c94ad51ce93841b5724a22a; Save Rig desktop 131,117 B "
            "SHA256 05a588b3674999ae5b42b6f7c832239672a7452f3a8a8b86d0f52eedff62d351; recovery phone 79,568 B "
            "SHA256 c54279b1c6213c4db5396dc5a3b0b875026cb73614182750f5e47cf014589ad6; recovery desktop 124,142 B "
            "SHA256 ada77db482ede85f46b9f014b3fe422171a4b79b2582d32c1c5e2a63418581b1. The exact empty output "
            "directory was separately planned and removed; no screenshot or video is tracked."
        ),
        "resources": (
            "This checkpoint adds persistence for an already-existing effect and no DSP algorithm, callback stage, "
            "audio buffer, endpoint conversion, or fixed signal-path latency. Existing browser-reported Asheville "
            "state is 588 B and the existing pitch-shift alignment path is 256 frames (5.333 ms at 48 kHz); neither "
            "was increased by this persistence work. No new effect DSP percentage was measured. Whole-callback "
            "HeadlessChrome timer samples are coarse and are not marginal effect CPU or target-device timing."
        ),
        "windows": (
            "The changes are shared browser/WASM preset and scene plumbing; no native Windows host source changed. "
            "No native Windows endpoint, Windows browser, or new Wine run was used for this browser-only checkpoint."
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
        "Continue UI-14d with the next catalogue-order effect at picker ID 88, Rock Box Dist; preserve all independent research queues.",
    ],
    "qualification": (
        "This is a persistence and browser-flow checkpoint for the existing project-authored Asheville Pattrn, not "
        "a fresh audit of the Line 6 Helix Stadium/Moog MuRF or a claim of vendor DSP/settings/sound parity. Project "
        "ranges/defaults remain project-authored. Browser callback timing is not a target-device CPU estimate. "
        "Direct preset-file import remains in quiet-host-gated UI-14d2b. The UI-14f121 existing-browser prerequisite, "
        "physical-device checks, and manual listening remain open."
    ),
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}
CROSSWALK_EVIDENCE = (
    " UI-14d97 verifies the seventeen existing project-authored controls through local saved-rig presets, schema-34 "
    "scenes, portable scene-share import, and tab-local recovery; schema-33 defaults and incomplete/off-step-v34 "
    "rejection pass. Saved-preset review stays staged until explicit Apply; recall and recovery preserve source and "
    "Worklet identity. Six 390x844/1280x900 captures were visually reviewed, marked `-revied`, and removed by exact "
    "plan/apply. Existing 588 B effect state and 256-frame alignment latency are unchanged; persistence adds no DSP. "
    "Browser callback timers are not marginal effect CPU or device timing. Direct preset-file import remains "
    "UI-14d2b quiet-host-gated."
)


def completion_line() -> str:
    completed_at = datetime.now(TIMEZONE).replace(second=0, microsecond=0)
    minutes = max(0, int((completed_at - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {completed_at:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14d97: "
        "Asheville Pattrn ID 87 round-trips all seventeen controls through saved rigs, schema-34 scenes, portable "
        "scene shares, and tab-local recovery; schema-33 defaults and incomplete/off-step-v34 rejection pass. Local "
        "Guitar-TECHS HeadlessChrome verifies Open-for-review/explicit Apply and source/Worklet identity at 390x844 "
        "and 1280x900. Six browser cases and process-order 65/65 pass, along with scene mapping/share and Stereo "
        "Crossover, Octave Fuzz, and Tape Echo regressions. Six captures were inspected, marked `-revied`, and "
        "removed through exact plan/apply. Existing state remains 588 B and alignment latency 256 frames; no DSP "
        "was added, and browser timer percentages are not device CPU. Implementation "
        f"{BASE_HEAD} is published on main; this docs closeout is its direct successor. UI-14d2b remains "
        "quiet-host-gated; UI-14f121, physical-device, and listening gates remain open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    completed = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d97:" in line]
    pending = [i for i, line in enumerate(lines) if line.startswith(
        "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 87, Asheville Pattrn;"
    )]
    if completed:
        if len(completed) != 1 or pending or "Asheville Pattrn ID 87 round-trips all seventeen controls" not in lines[completed[0]]:
            raise ValueError("implementation checklist has duplicate or inconsistent UI-14d97 evidence")
        return text
    prior = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d96:" in line]
    if len(prior) != 1 or len(pending) != 1:
        raise ValueError("implementation checklist is not at the expected pre-UI-14d97 state")
    lines.insert(prior[0] + 1, completion_line() + "\n")
    next_row = next(i for i, line in enumerate(lines) if line.startswith(
        "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 87, Asheville Pattrn;"
    ))
    lines[next_row] = (
        "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 88, Rock Box Dist; keep the "
        "parent open. UI-14d2b remains quiet-host-gated. Human listening, physical hardware, OS screen-reader, and "
        "sustained device timing remain manual or gated.\n"
    )
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines) if line.startswith(
        "- [x] UI-14c99: Filters & wah → Asheville Pattrn"
    )]
    if len(rows) != 1:
        raise ValueError("Asheville Pattrn crosswalk row is missing or duplicated")
    if "UI-14d97 verifies the seventeen existing project-authored controls" in lines[rows[0]]:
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
            raise ValueError(f"{key} is invalid or already includes UI-14d97")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14d97 closes Asheville Pattrn ID 87 persistence only. Continue with Rock Box Dist at picker ID 88; "
        "keep UI-14d2b quiet-host-gated and preserve UI-14f121's existing-browser prerequisite without retrying "
        "the rejected Chorus-with-playback flow."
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
        raise ValueError("serialized UI-14d97 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14d97")
    if state.get("previous_checkpoint_commit") != BASE_HEAD or state.get(
        "continuation_cursor", {}
    ).get("next_feature") != NEXT_FEATURE:
        raise ValueError("checkpoint lineage or UI-14 continuation is incorrect")
    if counts != (593, 361, 19):
        raise ValueError(f"research checkpoint counts differ from expected closeout: {counts}")


def base_inputs(*, allow_applied: bool = False) -> tuple[dict[str, object], str, str, str, bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14d97 implementation must match upstream main")
    status_paths = {
        line.split(maxsplit=1)[1]
        for line in git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    }
    expected_paths = {
        "make/research.mk", "scripts/record_ui14d97_asheville_persistence_checkpoint.py",
    }
    applied_paths = expected_paths | {
        "IMPLEMENTATION_CHECKLIST.md", "FLAGSHIP_EFFECT_COMPARISON.md", "research-state.json",
    }
    applied = status_paths == applied_paths
    if (status_paths != expected_paths and (not allow_applied or not applied)) or git(
        "diff", "--cached", "--name-only",
    ):
        raise ValueError(f"worktree must contain only UI-14d97 closeout files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (592, 360, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    working_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
    working_crosswalk = CROSSWALK_PATH.read_text(encoding="utf-8")
    if not applied and working_implementation != implementation_text:
        raise ValueError("working implementation checklist has unexpected edits before UI-14d97 closeout")
    validate_crosswalk(crosswalk_text)
    if not applied and working_crosswalk != crosswalk_text:
        raise ValueError("working flagship comparison has unexpected edits before UI-14d97 closeout")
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
        raise ValueError("published UI-14d97 closeout is not the clean direct successor of implementation")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if "UI-14d97:" not in read_at(head, "IMPLEMENTATION_CHECKLIST.md") or (
        "UI-14d97 verifies the seventeen existing project-authored controls" not in
        read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    ):
        raise ValueError("published UI-14d97 checklist or crosswalk evidence is missing")
    print("Published UI-14d97 Asheville Pattrn persistence closeout verified on synchronized main.")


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
        print("UI-14d97 Asheville Pattrn persistence closeout plan:")
        print("  Record seventeen existing controls in saved rigs, schema-34 scenes, portable shares, and recovery")
        print("  Preserve schema-33 compatibility/defaulting, strict validation, and staged review/Apply behavior")
        print("  research-state.json: completed 592 -> 593, active 360 -> 361, next research remains 19")
        print("  Continue catalogue order at picker ID 88, Rock Box Dist; preserve quiet-host and manual gates")
        return
    if mode == "test":
        if applied:
            if (
                IMPLEMENTATION_PATH.read_text(encoding="utf-8") != next_implementation_text
                or CROSSWALK_PATH.read_text(encoding="utf-8") != next_crosswalk_text
                or STATE_PATH.read_text(encoding="utf-8") != next_state_text
            ):
                raise ValueError("applied UI-14d97 docs differ from expected rendered checkpoint")
        elif next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text:
            raise ValueError("UI-14d97 did not produce the expected checklist and crosswalk changes")
        if "UI-14d97:" not in next_implementation_text or CROSSWALK_EVIDENCE not in next_crosswalk_text:
            raise ValueError("UI-14d97 evidence is missing from the checklist or crosswalk")
        print("UI-14d97 checkpoint plan, research-state JSON, checklist, and crosswalk validation pass.")
        return
    if mode == "apply":
        if applied:
            raise ValueError("UI-14d97 closeout is already applied")
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied the UI-14d97 implementation, crosswalk, and research-state closeout.")
        return
    raise SystemExit("usage: record_ui14d97_asheville_persistence_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
