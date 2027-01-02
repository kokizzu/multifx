#!/usr/bin/env python3
"""Record the verified Tape Echo preset and scene persistence checkpoint."""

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
TASK_STARTED = datetime(2027, 1, 2, 7, 46, tzinfo=TIMEZONE)
COMPLETED_AT = datetime.now(TIMEZONE).replace(second=0, microsecond=0)
BASE_HEAD = "d6a521de7500bc524bf19639ddcdf1618c924fab"
PREVIOUS_NAME = "AM Ring Mod scene and share persistence — UI-14d93"
NAME = "Tape Echo preset, scene, and share persistence — UI-14d94"
NEXT_FEATURE = (
    "Continue UI-14d catalogue-order saved-rig, scene, and portable-share acceptance with Octave Fuzz at picker ID 85. "
    "Keep UI-14d2b behind its quiet-host gate; preserve UI-14f121's existing-browser prerequisite without retrying "
    "the rejected Chorus-with-playback flow. Keep physical endpoint, human-listening, screen-reader, and sustained "
    "device-timing checks manual or gated. Preserve the separate expression-volume, footswitch-display, and general "
    "research queues."
)
STATUS = (
    "The existing project-authored Tape Echo at picker ID 84 now round-trips all sixteen timing, tape, stereo, and "
    "spillover controls through local saved-rig presets, schema-31 scenes, and portable scene shares. Schema-30 scenes "
    "remain accepted and apply established project defaults for Tape Echo. Save/Open-for-review/explicit Apply and "
    "scene recall preserve the local Guitar-TECHS source and Worklet; invalid, missing, and off-step controls are "
    "rejected. No effect row, instrument membership, algorithm, or DSP path changed."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset and scene persistence review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md exact-model Fender Tone Master Pro Stereo Tape Echo row, Model Guide "
            "v1.1.100 pp. 49–50, and the existing project-authored Tape Echo at picker ID 84. Published source roles "
            "are distinguished from project-selected ranges, defaults, and DSP; this adds persistence only."
        ),
        "runtime": (
            "Headless Chromium on Linux with the existing local prerecorded Guitar-TECHS stereo DI. Scene and Save "
            "Rig captures were reviewed at 390x844 and 1280x900 with muted browser output; no physical endpoint "
            "or device was used."
        ),
    },
    "feature": (
        "Persist all sixteen existing Tape Echo controls in local saved-rig presets, schema-31 scenes, and portable "
        "scene shares. Preserve schema-30 scene compatibility/defaulting, reject invalid shapes and values, and keep "
        "opening a preset staged until the user explicitly applies it."
    ),
    "project_controls": (
        "The Delay picker ID 84 keeps its existing controls and project-selected values: time mode 0/1; time and "
        "independent left/right times 1–2000 ms, 1 ms steps, 350 ms defaults; tempo 20–300 BPM, default 120; tap "
        "divisions 0–13, default 4; feedback 0–0.95 by 0.01, default 0.35; Mix 0–1/default 0.25; Record Level "
        "0–1/default 0.25; Tape Bias 0–1/default 0.35; Tape Noise 0–1/default 0; Wow/Flutter 0–1/default 0.15; "
        "Spillover and Independent Stereo Times default off. These numeric ranges/defaults are project choices and "
        "are not Fender-published specifications."
    ),
    "verification": {
        "automated": (
            "make -s web-test-rig-tape web-test-rig-tape-save passes the local Guitar-TECHS Play and persistence "
            "flows. Persistence covers IndexedDB save, open-for-review without live mutation, explicit Apply, exact "
            "sixteen-control schema-31 scene save/recall, portable scene build/import with parameter dependency "
            "version 1, schema-30 defaulting, invalid/missing state rejection, and source/Worklet continuity. "
            "`make -s web-test-preset-process-order` passes 62/62; native preset document, graph-runtime, and share "
            "CTest targets pass 1/1 each; browser scene-share and preset-share regressions pass, including privacy "
            "and schema compatibility. `make -s windows-cross-build` succeeds; the existing build was up to date."
        ),
        "visual_review": (
            "Four fresh scene and Save Rig captures at 390x844 and 1280x900 were individually inspected. Scene "
            "slots and saved preset controls were visible at both sizes; phone content remained vertically scrollable "
            "without horizontal clipping. Each capture was marked -revied and removed by exact size/SHA reviewed-"
            "scratch plan/apply. No screenshot or video is tracked."
        ),
        "resources": (
            "Tape Echo active browser state remains 768,212 B. This persistence update adds no effect algorithm, "
            "process-time DSP, callback work, audio buffer, endpoint conversion, or fixed signal-path latency. "
            "HeadlessChrome reported 0.60–0.82% average and 37.5% peak for whole-callback timer samples; those "
            "coarse host-wide values are not isolated effect CPU or device timing."
        ),
        "windows": (
            "The shared document/runtime and browser/WASM paths are platform-independent. MinGW cross-build passes "
            "with no pending rebuild actions. No native Windows audio endpoint or new Wine run was performed for "
            "this checkpoint; prior Wine evidence was not used as a new runtime result."
        ),
        "publication": (
            f"Implementation and regressions {BASE_HEAD} are published on upstream main; this research/checklist "
            "closeout is intended as its direct successor."
        ),
    },
    "remaining": [
        "UI-14d2b remains deferred until its recorded quiet-host gate clears; no gated timing run was started.",
        "UI-14f121 remains blocked by the prior prompt-policy rejection and lack of an existing browser; do not retry the rejected playback flow.",
        "Physical endpoint behavior, sustained target-device timing, OS screen-reader behavior, and human listening remain manual.",
        "Continue UI-14d with the next catalogue-order effect, Octave Fuzz at picker ID 85; preserve all independent research queues.",
    ],
    "qualification": (
        "This is a persistence and browser-flow checkpoint for the existing project-authored Tape Echo, not a fresh "
        "audit of every flagship effect or Fender control/DSP/sound parity. Project numeric ranges/defaults are not "
        "Fender settings. Browser callback timing is not a target-device CPU estimate. The quiet-host gate, browser "
        "access prerequisite, physical-device checks, and manual listening remain open."
    ),
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}


def completion_line() -> str:
    minutes = max(0, int((COMPLETED_AT - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {COMPLETED_AT:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14d94: "
        "Tape Echo ID 84 now round-trips all sixteen controls through saved rigs, schema-31 scenes, and portable "
        "shares; schema-30 scenes remain compatible and default Tape Echo. Local Guitar-TECHS HeadlessChrome verifies "
        "Save/Open-for-review/explicit Apply, scene recall/import, invalid-state rejection, and the same live "
        "source/Worklet. Save and scene flows pass at 390x844 and 1280x900; process-order passes 62/62, native "
        "document/runtime/share tests and browser share regressions pass, and Windows MinGW cross-build succeeds. "
        "Four captures were reviewed, marked -revied, and removed by exact plan/apply. Existing state is 768,212 B; "
        "no new DSP, buffer, endpoint conversion, or fixed latency was added, and device CPU is unmeasured. "
        f"Implementation {BASE_HEAD} is published on main; this docs closeout is its successor. "
        "UI-14d2b remains quiet-host-gated; UI-14f121, physical-device, and listening gates remain open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    prior = [i for i, line in enumerate(lines) if line.startswith("- [x] 2027-01-02 07:12 (0:41) UI-14d93:")]
    pending = [i for i, line in enumerate(lines) if line.startswith("- [ ] Continue the UI-14d preset/scene review with the next catalogue-order effect;")]
    if len(prior) != 1 or len(pending) != 1 or any("UI-14d94:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected pre-UI-14d94 state")
    lines[prior[0] + 1 : prior[0] + 1] = [completion_line() + "\n"]
    # Locate the still-open sequential continuation again after inserting the completion line.
    next_row = next(i for i, line in enumerate(lines) if line.startswith("- [ ] Continue the UI-14d preset/scene review with the next catalogue-order effect;"))
    lines[next_row] = (
        "- [ ] Continue UI-14d with the next catalogue-order effect, Octave Fuzz at picker ID 85; keep the parent "
        "open. UI-14d2b remains quiet-host-gated. Human listening, physical hardware, OS screen-reader, and sustained "
        "device timing remain manual or gated.\n"
    )
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines) if line.startswith(
        "| [x] / partial | Fender Tone Master Pro — Delay: Stereo Tape Echo"
    )]
    if len(rows) != 1 or "UI-14d94" in lines[rows[0]]:
        raise ValueError("Stereo Tape Echo comparison row is missing or already updated")
    line = lines[rows[0]]
    content = line.rstrip("\r\n")
    if not content.endswith("remain. |"):
        raise ValueError("Stereo Tape Echo comparison row has an unexpected ending")
    evidence = (
        " UI-14d94 verifies all sixteen existing project controls through local saved-rig presets, schema-31 scenes, "
        "and portable shares; schema-30 scene defaults and invalid-value rejection pass. Opening a saved copy is "
        "staged until explicit Apply, and local Guitar-TECHS source/Worklet identity is preserved. Four phone/desktop "
        "captures were reviewed and removed. Existing state remains 768,212 B; this adds no DSP callback work or "
        "fixed latency. Project settings are not Fender ranges or sound parity."
    )
    lines[rows[0]] = content[:-2] + evidence + " |\n"
    return "".join(lines)


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(
            isinstance(item, dict) and item.get("name") == NAME for item in rows
        ):
            raise ValueError(f"{key} is invalid or already includes UI-14d94")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14d94 closes only Tape Echo ID 84 persistence. Continue with Octave Fuzz ID 85; keep UI-14d2b "
        "quiet-host-gated and preserve the UI-14f121 existing-browser prerequisite without retrying the rejected "
        "Chorus-with-playback flow."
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
        raise ValueError("serialized UI-14d94 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14d94")
    if state.get("previous_checkpoint_commit") != BASE_HEAD or state.get(
        "continuation_cursor", {}
    ).get("next_feature") != NEXT_FEATURE:
        raise ValueError("checkpoint lineage or UI-14 continuation is incorrect")
    if counts != (590, 358, 19):
        raise ValueError(f"research checkpoint counts differ from expected closeout: {counts}")


def base_inputs(*, allow_applied: bool = False) -> tuple[dict[str, object], str, str, str, bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14d94 implementation must match upstream main")
    status_paths = {
        line.split(maxsplit=1)[1]
        for line in git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    }
    expected_paths = {
        "make/research.mk", "scripts/record_ui14d94_tape_echo_persistence_checkpoint.py",
    }
    applied_paths = expected_paths | {
        "IMPLEMENTATION_CHECKLIST.md", "FLAGSHIP_EFFECT_COMPARISON.md", "research-state.json",
    }
    applied = status_paths == applied_paths
    if (status_paths != expected_paths and (not allow_applied or not applied)) or git(
        "diff", "--cached", "--name-only",
    ):
        raise ValueError(f"worktree must contain only UI-14d94 closeout files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (589, 357, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    working_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
    if applied:
        if "UI-14d94:" not in working_implementation or any(
            line.startswith("- [ ]") and "UI-14d94:" in line
            for line in working_implementation.splitlines()
        ):
            raise ValueError("applied UI-14d94 checklist completion is missing or duplicated")
    elif working_implementation != implementation_text:
        raise ValueError("working implementation checklist has unexpected edits before UI-14d94 closeout")
    validate_crosswalk(crosswalk_text)
    working_crosswalk = CROSSWALK_PATH.read_text(encoding="utf-8")
    row = next((line for line in working_crosswalk.splitlines() if line.startswith(
        "| [x] / partial | Fender Tone Master Pro — Delay: Stereo Tape Echo"
    )), "")
    if applied:
        validate_crosswalk(working_crosswalk)
        if "UI-14d94 verifies all sixteen existing project controls" not in row:
            raise ValueError("applied Stereo Tape Echo crosswalk evidence is missing")
    elif "UI-14d94" in row:
        raise ValueError("Stereo Tape Echo crosswalk already contains UI-14d94")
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
        raise ValueError("published UI-14d94 closeout is not the clean direct successor of implementation")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if "UI-14d94:" not in read_at(head, "IMPLEMENTATION_CHECKLIST.md") or (
        "UI-14d94 verifies all sixteen existing project controls" not in
        read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    ):
        raise ValueError("published UI-14d94 checklist or crosswalk evidence is missing")
    print("Published UI-14d94 Tape Echo persistence closeout verified on synchronized main.")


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
        print("UI-14d94 Tape Echo preset, scene, and share persistence closeout plan:")
        print("  Record all sixteen existing project controls in saved rigs, schema-31 scenes, and portable shares")
        print("  Preserve schema-30 compatibility/defaulting, strict validation, and staged review/Apply")
        print("  research-state.json: completed 589 -> 590, active 357 -> 358, next research remains 19")
        print("  Continue catalogue order with Octave Fuzz ID 85; preserve quiet-host and manual gates")
        return
    if mode == "test":
        if next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text:
            raise ValueError("UI-14d94 did not produce the expected documentation changes")
        if "UI-14d94:" not in next_implementation_text or "UI-14d94 verifies all sixteen existing project controls" not in next_crosswalk_text:
            raise ValueError("UI-14d94 evidence is missing from the checklist or crosswalk")
        if applied and (
            "UI-14d94:" not in IMPLEMENTATION_PATH.read_text(encoding="utf-8")
            or CROSSWALK_PATH.read_text(encoding="utf-8") != next_crosswalk_text
            or STATE_PATH.read_text(encoding="utf-8") != next_state_text
        ):
            raise ValueError("applied UI-14d94 docs differ from expected rendered checkpoint")
        print("UI-14d94 checkpoint plan, research-state JSON, checklist, and crosswalk validation pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied the UI-14d94 implementation, crosswalk, and research-state closeout.")
        return
    raise SystemExit("usage: record_ui14d94_tape_echo_persistence_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
