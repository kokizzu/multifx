#!/usr/bin/env python3
"""Record the verified Stereo Crossover preset, scene, and recovery checkpoint."""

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
TASK_STARTED = datetime(2027, 1, 2, 10, 6, tzinfo=TIMEZONE)
COMPLETED_AT = datetime.now(TIMEZONE).replace(second=0, microsecond=0)
BASE_HEAD = "a26fedd2e1007f0670bd6993ba9b894ea9a0091f"
PREVIOUS_NAME = "Octave Fuzz preset, scene, and recovery persistence — UI-14d95"
NAME = "Stereo Crossover preset, scene, and recovery persistence — UI-14d96"
NEXT_FEATURE = (
    "Continue UI-14d catalogue-order saved-rig, scene, and portable-share acceptance with the next effect at picker "
    "ID 87, Asheville Pattrn. Keep UI-14d2b behind its quiet-host gate; preserve UI-14f121's existing-browser "
    "prerequisite without retrying the rejected Chorus-with-playback flow. Keep physical endpoint, human-listening, "
    "screen-reader, and sustained device-timing checks manual or gated. Preserve the separate expression-volume, "
    "footswitch-display, and general research queues."
)
STATUS = (
    "The existing project-authored Stereo Crossover at Crossover picker ID 86 now round-trips all twelve controls "
    "through local saved-rig presets and schema-33 scenes, including portable scene-share import and tab-local draft "
    "recovery. Schema-32 scenes remain accepted and apply the established project defaults. Opening a saved copy "
    "stays staged until explicit Apply. Preset Apply, scene recall, and recovery preserve the existing active source "
    "and Worklet identities. No effect row, instrument membership, or DSP algorithm was added."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset, scene, and recovery persistence review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md's Fractal FM9-family XVR row identifies the documented two-way stereo "
            "crossover control roles and preserves the Mark II Turbo firmware applicability qualification. The "
            "existing project-authored Stereo Crossover is at Crossover picker ID 86; this checkpoint verifies "
            "persistence only and makes no Fractal DSP/settings/sound parity claim."
        ),
        "runtime": (
            "Headless Chromium with the local prerecorded Guitar-TECHS stereo DI loaded by the browser harness. "
            "The audio output was muted; the harness loaded the fixture directly, so the source card displays "
            "no-file-selected. No physical endpoint or device was used."
        ),
    },
    "feature": (
        "Persist the twelve existing Stereo Crossover controls in local saved-rig presets and schema-33 scenes, "
        "support portable scene-share build/import, preserve schema-32 defaulting, reject incomplete and out-of-range "
        "current scenes, and keep saved-preset review and tab-local recovery separate from explicit audio Apply."
    ),
    "project_controls": (
        "The existing project-authored control ranges/defaults remain base Frequency 20–2,000 Hz in 1 Hz steps "
        "(500 Hz default), ×1/×10 multiplier (×1 default), four L/R low/high levels −60…+12 dB in 0.1 dB steps "
        "(0 dB defaults), four low/high input pan positions −1…+1 in 0.01 steps (left inputs −1, right inputs +1), "
        "output Level −60…+12 dB in 0.1 dB steps (0 dB), and Balance −1…+1 in 0.01 steps (center). These are "
        "project settings, not Fractal-published ranges/defaults."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14d96-stereo-crossover-persistence-review` passes six HeadlessChrome runs at "
            "390x844 and 1280x900. The local Guitar-TECHS flow checks all twelve values in IndexedDB, staged "
            "Open-for-review followed by explicit Apply, schema-33 scene save/recall, portable-share build/import, "
            "schema-32 defaulting, incomplete/out-of-range rejection, tab-local draft recovery, and source/Worklet "
            "identity. `make -s web-test-scene-mapping web-test-rig-scene-order web-test-rig-scene-drives "
            "web-test-rig-merc web-test-rig-octo web-test-rig-tape web-test-rig-ofuzz web-test-rig-xvr "
            "web-test-rig-xvr-save web-test-rig-xvr-recovery web-test-preset-process-order` passes; process-order "
            "reports 64/64. Existing Wine evidence was collected first: the repository records a passed Windows "
            "preset-host MinGW/Wine smoke and identifies the later failure marker as stale after a passing native "
            "rerun. No Wine test was rerun for this browser-only persistence change."
        ),
        "visual_review": (
            "Six fresh scene, Save Rig, and recovery captures at 390x844 and 1280x900 were inspected. Phone scene "
            "and Save Rig controls use ordinary vertical scrolling and show no horizontal page overflow; desktop "
            "controls fit; the recovery prompt and both actions fit at both sizes. The phone captures show the "
            "source card in its initial unselected presentation because the harness loads the fixture directly, "
            "while automated checks confirm the same source and Worklet remain active. Each image was marked "
            "-revied and removed by exact reviewed-scratch plan/apply. No screenshot or video is tracked."
        ),
        "resources": (
            "Existing Stereo Crossover state remains 224 B; the pre-existing pitch-shift alignment path remains "
            "256 frames (5.333 ms at 48 kHz). Persistence adds no DSP algorithm, callback stage, audio buffer, "
            "endpoint conversion, or fixed signal-path latency. The browser run reports a coarse whole-callback "
            "average near 0.20% and peak 37.5% for its host sample; this is not marginal Stereo Crossover CPU or "
            "target-device timing. No DSP percentage change applies because this checkpoint adds no DSP."
        ),
        "windows": (
            "The change is in shared browser/WASM preset and scene plumbing; no native Windows host code changed. "
            "No new native Windows endpoint or Wine run was used for this checkpoint. The collected historical "
            "Windows smoke result is recorded above and is not presented as a fresh run."
        ),
        "publication": (
            f"Implementation and regressions {BASE_HEAD} are published on upstream main; this research/checklist "
            "closeout is intended as its direct successor."
        ),
    },
    "remaining": [
        "UI-14d2b direct preset-file import and its broader dirty-import suite remain deferred until the recorded quiet-host gate clears; no gated flow was run.",
        "UI-14f121 remains blocked by the prior prompt-policy rejection and lack of an existing browser; do not retry the rejected Chorus-with-playback flow.",
        "Physical endpoint behavior, sustained target-device timing, OS screen-reader behavior, and human listening remain manual.",
        "Continue UI-14d with the next catalogue-order effect at picker ID 87, Asheville Pattrn; preserve all independent research queues.",
    ],
    "qualification": (
        "This is a persistence and browser-flow checkpoint for the existing project-authored Stereo Crossover, not "
        "a fresh audit of the Fractal effect or a claim of Fractal DSP/settings/sound parity. Project ranges/defaults "
        "are not Fractal settings. Browser callback timing is not a target-device CPU estimate. Direct preset-file "
        "import remains in quiet-host-gated UI-14d2b. The UI-14f121 existing-browser prerequisite, physical-device "
        "checks, and manual listening remain open."
    ),
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}
CROSSWALK_EVIDENCE = (
    "UI-14d96 verifies the twelve existing project controls through local saved-rig presets, schema-33 scenes, "
    "portable scene-share import, and tab-local recovery; schema-32 defaults and incomplete/out-of-range-v33 "
    "rejection pass. Saved preset review stays staged until explicit Apply, and recall/recovery preserve source and "
    "Worklet identity. Six phone/desktop captures were reviewed and removed. Existing state remains 224 B and the "
    "existing 256-frame alignment latency is unchanged; persistence adds no DSP work or fixed latency. Browser "
    "callback percentages are not marginal effect CPU or device timing. Direct preset-file import remains "
    "UI-14d2b quiet-host-gated."
)


def completion_line() -> str:
    minutes = max(0, int((COMPLETED_AT - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {COMPLETED_AT:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14d96: "
        "Stereo Crossover ID 86 round-trips all twelve controls through saved rigs, schema-33 scenes, portable "
        "scene shares, and tab-local draft recovery; schema-32 defaults and incomplete/out-of-range-v33 rejection "
        "pass. Local Guitar-TECHS HeadlessChrome verifies Save/Open-for-review/explicit Apply and source/Worklet "
        "identity at 390x844 and 1280x900. Eleven related browser targets and process-order 64/64 pass. Six "
        "captures were inspected, marked -revied, and removed by exact plan/apply. State remains 224 B and the "
        "existing alignment latency is 256 frames; no DSP algorithm or fixed latency was added, and browser "
        "callback percentages are not device CPU. Implementation "
        f"{BASE_HEAD} is published on main; this docs closeout is its successor. UI-14d2b remains quiet-host-gated; "
        "UI-14f121, physical-device, and listening gates remain open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    completed = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d96:" in line]
    if completed:
        if len(completed) != 1:
            raise ValueError("implementation checklist contains duplicate UI-14d96 completions")
        return text
    prior = [i for i, line in enumerate(lines) if line.startswith("- [x] 2027-01-02 10:01 (1:00) UI-14d95:")]
    pending = [i for i, line in enumerate(lines) if line.startswith(
        "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 86;"
    )]
    if len(prior) != 1 or len(pending) != 1:
        raise ValueError("implementation checklist is not at the expected pre-UI-14d96 state")
    lines[prior[0] + 1 : prior[0] + 1] = [completion_line() + "\n"]
    next_row = next(i for i, line in enumerate(lines) if line.startswith(
        "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 86;"
    ))
    lines[next_row] = (
        "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 87, Asheville Pattrn; keep the "
        "parent open. UI-14d2b remains quiet-host-gated. Human listening, physical hardware, OS screen-reader, and "
        "sustained device timing remain manual or gated.\n"
    )
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines) if line.startswith(
        "| [x] / partial | Fractal FM9 family — Utility/frequency split: XVR two-way stereo crossover"
    )]
    if len(rows) != 1:
        raise ValueError("Fractal XVR comparison row is missing or duplicated")
    content = lines[rows[0]].rstrip("\r\n")
    if "UI-14d96 verifies the twelve existing project controls" in content:
        return text
    if not content.endswith("|"):
        raise ValueError("Fractal XVR comparison row has an unexpected ending")
    lines[rows[0]] = content[:-1].rstrip() + " " + CROSSWALK_EVIDENCE + " |\n"
    return "".join(lines)


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(
            isinstance(item, dict) and item.get("name") == NAME for item in rows
        ):
            raise ValueError(f"{key} is invalid or already includes UI-14d96")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14d96 closes Stereo Crossover ID 86 persistence only. Continue with Asheville Pattrn at picker ID 87; "
        "keep direct preset-file import UI-14d2b quiet-host-gated and preserve the UI-14f121 existing-browser "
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
        raise ValueError("serialized UI-14d96 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14d96")
    if state.get("previous_checkpoint_commit") != BASE_HEAD or state.get(
        "continuation_cursor", {}
    ).get("next_feature") != NEXT_FEATURE:
        raise ValueError("checkpoint lineage or UI-14 continuation is incorrect")
    if counts != (592, 360, 19):
        raise ValueError(f"research checkpoint counts differ from expected closeout: {counts}")


def base_inputs(*, allow_applied: bool = False) -> tuple[dict[str, object], str, str, str, bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14d96 implementation must match upstream main")
    status_paths = {
        line.split(maxsplit=1)[1]
        for line in git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    }
    expected_paths = {
        "make/research.mk", "scripts/record_ui14d96_stereo_crossover_persistence_checkpoint.py",
    }
    applied_paths = expected_paths | {
        "IMPLEMENTATION_CHECKLIST.md", "FLAGSHIP_EFFECT_COMPARISON.md", "research-state.json",
    }
    applied = status_paths == applied_paths
    if (status_paths != expected_paths and (not allow_applied or not applied)) or git(
        "diff", "--cached", "--name-only",
    ):
        raise ValueError(f"worktree must contain only UI-14d96 closeout files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (591, 359, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    working_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
    working_crosswalk = CROSSWALK_PATH.read_text(encoding="utf-8")
    if not applied and working_implementation != implementation_text:
        raise ValueError("working implementation checklist has unexpected edits before UI-14d96 closeout")
    validate_crosswalk(crosswalk_text)
    if not applied and working_crosswalk != crosswalk_text:
        raise ValueError("working flagship comparison has unexpected edits before UI-14d96 closeout")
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
        raise ValueError("published UI-14d96 closeout is not the clean direct successor of implementation")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if "UI-14d96:" not in read_at(head, "IMPLEMENTATION_CHECKLIST.md") or (
        "UI-14d96 verifies the twelve existing project controls" not in
        read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    ):
        raise ValueError("published UI-14d96 checklist or crosswalk evidence is missing")
    print("Published UI-14d96 Stereo Crossover persistence closeout verified on synchronized main.")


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
        print("UI-14d96 Stereo Crossover persistence closeout plan:")
        print("  Record the twelve existing controls in saved rigs, schema-33 scenes, portable shares, and draft recovery")
        print("  Preserve schema-32 compatibility/defaulting, strict validation, and staged review/Apply behavior")
        print("  research-state.json: completed 591 -> 592, active 359 -> 360, next research remains 19")
        print("  Continue catalogue order at picker ID 87, Asheville Pattrn; preserve quiet-host and manual gates")
        return
    if mode == "test":
        if applied:
            actual_implementation_text = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
            actual_lines = [line for line in actual_implementation_text.splitlines()
                            if line.startswith("- [x] ") and "UI-14d96:" in line]
            expected_lines = [line for line in next_implementation_text.splitlines()
                              if line.startswith("- [x] ") and "UI-14d96:" in line]
            if len(actual_lines) != 1 or len(expected_lines) != 1 or (
                actual_lines[0].partition(" UI-14d96: ")[2] !=
                expected_lines[0].partition(" UI-14d96: ")[2]
            ):
                raise ValueError("applied UI-14d96 completion evidence differs from the reviewed checkpoint")
            next_implementation_text = actual_implementation_text
        if next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text:
            raise ValueError("UI-14d96 did not produce the expected checklist and crosswalk changes")
        if "UI-14d96:" not in next_implementation_text or CROSSWALK_EVIDENCE not in next_crosswalk_text:
            raise ValueError("UI-14d96 evidence is missing from the checklist or crosswalk")
        if applied and (
            IMPLEMENTATION_PATH.read_text(encoding="utf-8") != next_implementation_text
            or CROSSWALK_PATH.read_text(encoding="utf-8") != next_crosswalk_text
            or STATE_PATH.read_text(encoding="utf-8") != next_state_text
        ):
            raise ValueError("applied UI-14d96 docs differ from expected rendered checkpoint")
        print("UI-14d96 checkpoint plan, research-state JSON, checklist, and crosswalk validation pass.")
        return
    if mode == "apply":
        if applied:
            raise ValueError("UI-14d96 closeout is already applied")
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied the UI-14d96 implementation, crosswalk, and research-state closeout.")
        return
    raise SystemExit("usage: record_ui14d96_stereo_crossover_persistence_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
