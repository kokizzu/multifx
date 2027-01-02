#!/usr/bin/env python3
"""Record the verified Octave Fuzz preset, scene, and recovery checkpoint."""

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
TASK_STARTED = datetime(2027, 1, 2, 9, 1, tzinfo=TIMEZONE)
COMPLETED_AT = datetime.now(TIMEZONE).replace(second=0, microsecond=0)
BASE_HEAD = "c62a1a7c4c03d3c94a7e588430470ac25f715696"
PREVIOUS_NAME = "Tape Echo preset, scene, and share persistence — UI-14d94"
NAME = "Octave Fuzz preset, scene, and recovery persistence — UI-14d95"
NEXT_FEATURE = (
    "Continue UI-14d catalogue-order saved-rig, scene, and portable-share acceptance with the next effect at picker "
    "ID 86. Keep UI-14d2b behind its quiet-host gate; preserve UI-14f121's existing-browser prerequisite without "
    "retrying the rejected Chorus-with-playback flow. Keep physical endpoint, human-listening, screen-reader, and "
    "sustained device-timing checks manual or gated. Preserve the separate expression-volume, footswitch-display, "
    "and general research queues."
)
STATUS = (
    "The existing project-authored Octave Fuzz at Drive & fuzz picker ID 85 now round-trips Boost, Volume, and "
    "Octave Switch through local saved-rig presets and schema-32 scenes, including portable scene-share import and "
    "draft recovery. Schema-31 scenes remain accepted and apply established project defaults. Opening a saved copy "
    "stays staged until explicit Apply. Preset Apply, scene recall, and recovery preserve the existing active source "
    "and Worklet identities. No new effect row, instrument membership, or DSP algorithm was added."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset, scene, and recovery persistence review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md exact-model Fender Tone Master Pro Octave Fuzz row, Model Guide "
            "v1.1.100 p. 26, and the existing project-authored Octave Fuzz at picker ID 85. Manufacturer firmware "
            "applicability and published numeric ranges/defaults remain unknown; this checkpoint adds persistence only."
        ),
        "runtime": (
            "Headless Chromium with the local prerecorded Guitar-TECHS stereo DI loaded by the test harness. "
            "Save, scene, and draft-recovery views were captured at 390x844 and 1280x900 with browser output muted; "
            "no physical endpoint or device was used. The source card in these harness captures remains at its "
            "initial no-file-selected presentation because the test calls the local loader directly."
        ),
    },
    "feature": (
        "Persist all three existing Octave Fuzz controls in local saved-rig presets and schema-32 scenes, support "
        "portable scene-share build/import, preserve schema-31 compatibility/defaulting, reject incomplete current "
        "scenes, and keep saved preset review and draft recovery separate from explicit audio Apply."
    ),
    "project_controls": (
        "The Drive & fuzz picker ID 85 keeps its existing project-authored controls: Boost 0–1 in 0.01 steps, "
        "default 0.55; Volume 0–2 in 0.01 steps, default 0.75; and Octave Switch 0/1, default on. These ranges, "
        "steps, and defaults are project choices, not Fender-published settings."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14d95-octave-fuzz-persistence-review` passes the live Guitar-TECHS-backed browser/WASM "
            "effect, Save Rig, preset review/explicit Apply, scene save/recall, portable scene import, schema-31 "
            "defaulting, incomplete schema-32 rejection, and tab-local draft recovery flows at phone and desktop "
            "viewports. Apply/recall/recovery retain the same source and Worklet objects. `make -s "
            "web-test-preset-process-order` passes 63/63. Native preset document, graph-runtime, and share CTest "
            "targets each pass 1/1. The same code passed the Windows MinGW cross-build, 136/136 targets; no new Wine "
            "run or native Windows audio endpoint was used."
        ),
        "visual_review": (
            "Six fresh scene, Save Rig, and recovery captures at 390x844 and 1280x900 were individually inspected. "
            "Phone controls stack and remain vertically scrollable without horizontal page clipping; desktop scenes, "
            "saved-copy controls, and the named recovery prompt fit. The recovery capture shows the prompt and its "
            "Review draft/Discard draft actions. The source card remains visibly unselected in the test harness as "
            "described above; source and Worklet continuity are automated identity assertions. Each image was marked "
            "-revied and removed through exact size/SHA reviewed-scratch plan/apply. No screenshot or video is tracked."
        ),
        "resources": (
            "Existing Octave Fuzz browser state remains 495,824 B and the existing pitch-shift alignment latency is "
            "256 frames (5.333 ms at 48 kHz). The persistence update adds no effect algorithm, callback stage, audio "
            "buffer, endpoint conversion, or fixed signal-path latency. Four whole-callback HeadlessChrome runs "
            "reported approximately 17.6–21.4% average and 37.5% peak; these coarse host-wide samples are not "
            "isolated marginal effect CPU or device timing."
        ),
        "windows": (
            "Shared preset-document/runtime and browser/WASM code cross-builds for Windows; MinGW reports 136/136 "
            "targets passed on this implementation checkpoint. No native Windows audio endpoint or new Wine run "
            "was performed for this checkpoint."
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
        "Continue UI-14d with the next catalogue-order effect at picker ID 86; preserve all independent research queues.",
    ],
    "qualification": (
        "This is a persistence and browser-flow checkpoint for the existing project-authored Octave Fuzz, not a fresh "
        "audit of every flagship effect or Fender firmware, control, DSP, or sound parity. Project ranges/defaults "
        "are not Fender settings. Browser callback timing is not a target-device CPU estimate. Direct preset-file "
        "import remains in quiet-host-gated UI-14d2b. The UI-14f121 existing-browser prerequisite, physical-device "
        "checks, and manual listening remain open."
    ),
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}
CROSSWALK_EVIDENCE = (
    "UI-14d95 verifies the three existing project controls through local saved-rig presets, schema-32 scenes, "
    "portable scene-share import, and draft recovery; schema-31 defaults and incomplete-v32 rejection pass. Saved "
    "preset review stays staged until explicit Apply, and recall/recovery preserve source and Worklet identity. "
    "Six phone/desktop captures were reviewed and removed. Existing state is 495,824 B with the existing 256-frame "
    "alignment latency; persistence adds no algorithm/callback work or fixed latency. Browser callback percentages "
    "are not marginal effect CPU or device timing. Direct preset-file import remains UI-14d2b quiet-host-gated."
)


def completion_line() -> str:
    minutes = max(0, int((COMPLETED_AT - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {COMPLETED_AT:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14d95: "
        "Octave Fuzz ID 85 now round-trips its three controls through saved rigs, schema-32 scenes, portable scene "
        "shares, and draft recovery; schema-31 defaults and incomplete-v32 rejection pass. Local Guitar-TECHS "
        "HeadlessChrome verifies Save/Open-for-review/explicit Apply and source/Worklet identity at 390x844 and "
        "1280x900. Process-order 63/63 and native document/runtime/share tests each pass 1/1; the Windows MinGW "
        "cross-build passed 136/136 on the same code. Six captures were inspected, marked -revied, and removed by "
        "exact plan/apply. Existing state is 495,824 B and the existing alignment latency is 256 frames; no new DSP "
        "algorithm or fixed latency was added, and browser timer percentages are not device CPU. Implementation "
        f"{BASE_HEAD} is published on main; this docs closeout is its successor. UI-14d2b remains quiet-host-gated; "
        "UI-14f121, physical-device, and listening gates remain open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    completed = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d95:" in line]
    if completed:
        if len(completed) != 1:
            raise ValueError("implementation checklist contains duplicate UI-14d95 completions")
        return text
    prior = [i for i, line in enumerate(lines) if line.startswith("- [x] 2027-01-02 09:01 (1:15) UI-14d94:")]
    pending = [i for i, line in enumerate(lines) if line.startswith(
        "- [ ] Continue UI-14d with the next catalogue-order effect, Octave Fuzz at picker ID 85;"
    )]
    if len(prior) != 1 or len(pending) != 1:
        raise ValueError("implementation checklist is not at the expected pre-UI-14d95 state")
    lines[prior[0] + 1 : prior[0] + 1] = [completion_line() + "\n"]
    next_row = next(i for i, line in enumerate(lines) if line.startswith(
        "- [ ] Continue UI-14d with the next catalogue-order effect, Octave Fuzz at picker ID 85;"
    ))
    lines[next_row] = (
        "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 86; keep the parent open. "
        "UI-14d2b remains quiet-host-gated. Human listening, physical hardware, OS screen-reader, and sustained "
        "device timing remain manual or gated.\n"
    )
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines) if line.startswith(
        "| [x] / partial | Fender Tone Master Pro — Drive/Fuzz: Octave Fuzz"
    )]
    if len(rows) != 1:
        raise ValueError("Octave Fuzz comparison row is missing or duplicated")
    content = lines[rows[0]].rstrip("\r\n")
    if "UI-14d95 verifies the three existing project controls" in content:
        return text
    if not content.endswith("|"):
        raise ValueError("Octave Fuzz comparison row has an unexpected ending")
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
            raise ValueError(f"{key} is invalid or already includes UI-14d95")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14d95 closes Octave Fuzz ID 85 persistence only. Continue with the next catalogue-order effect at "
        "picker ID 86; keep direct preset-file import UI-14d2b quiet-host-gated and preserve the UI-14f121 "
        "existing-browser prerequisite without retrying the rejected Chorus-with-playback flow."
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
        raise ValueError("serialized UI-14d95 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14d95")
    if state.get("previous_checkpoint_commit") != BASE_HEAD or state.get(
        "continuation_cursor", {}
    ).get("next_feature") != NEXT_FEATURE:
        raise ValueError("checkpoint lineage or UI-14 continuation is incorrect")
    if counts != (591, 359, 19):
        raise ValueError(f"research checkpoint counts differ from expected closeout: {counts}")


def base_inputs(*, allow_applied: bool = False) -> tuple[dict[str, object], str, str, str, bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14d95 implementation must match upstream main")
    status_paths = {
        line.split(maxsplit=1)[1]
        for line in git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    }
    expected_paths = {
        "make/research.mk", "scripts/record_ui14d95_octave_fuzz_persistence_checkpoint.py",
    }
    applied_paths = expected_paths | {
        "IMPLEMENTATION_CHECKLIST.md", "FLAGSHIP_EFFECT_COMPARISON.md", "research-state.json",
    }
    applied = status_paths == applied_paths
    if (status_paths != expected_paths and (not allow_applied or not applied)) or git(
        "diff", "--cached", "--name-only",
    ):
        raise ValueError(f"worktree must contain only UI-14d95 closeout files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (590, 358, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    working_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
    working_crosswalk = CROSSWALK_PATH.read_text(encoding="utf-8")
    if not applied and working_implementation != implementation_text:
        raise ValueError("working implementation checklist has unexpected edits before UI-14d95 closeout")
    validate_crosswalk(crosswalk_text)
    if not applied and working_crosswalk != crosswalk_text:
        raise ValueError("working flagship comparison has unexpected edits before UI-14d95 closeout")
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
        raise ValueError("published UI-14d95 closeout is not the clean direct successor of implementation")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if "UI-14d95:" not in read_at(head, "IMPLEMENTATION_CHECKLIST.md") or (
        "UI-14d95 verifies the three existing project controls" not in
        read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    ):
        raise ValueError("published UI-14d95 checklist or crosswalk evidence is missing")
    print("Published UI-14d95 Octave Fuzz persistence closeout verified on synchronized main.")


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
        print("UI-14d95 Octave Fuzz preset, scene, and recovery persistence closeout plan:")
        print("  Record the three existing controls in saved rigs, schema-32 scenes, portable shares, and draft recovery")
        print("  Preserve schema-31 compatibility/defaulting, strict validation, and staged review/Apply behavior")
        print("  research-state.json: completed 590 -> 591, active 358 -> 359, next research remains 19")
        print("  Continue catalogue order at picker ID 86; preserve quiet-host and manual gates")
        return
    if mode == "test":
        if applied:
            actual_implementation_text = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
            actual_lines = [line for line in actual_implementation_text.splitlines()
                            if line.startswith("- [x] ") and "UI-14d95:" in line]
            expected_lines = [line for line in next_implementation_text.splitlines()
                              if line.startswith("- [x] ") and "UI-14d95:" in line]
            if len(actual_lines) != 1 or len(expected_lines) != 1 or (
                actual_lines[0].partition(" UI-14d95: ")[2] !=
                expected_lines[0].partition(" UI-14d95: ")[2]
            ):
                raise ValueError("applied UI-14d95 completion evidence differs from the reviewed checkpoint")
            next_implementation_text = actual_implementation_text
        if next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text:
            raise ValueError("UI-14d95 did not produce the expected checklist and crosswalk changes")
        if "UI-14d95:" not in next_implementation_text or CROSSWALK_EVIDENCE not in next_crosswalk_text:
            raise ValueError("UI-14d95 evidence is missing from the checklist or crosswalk")
        if applied and (
            IMPLEMENTATION_PATH.read_text(encoding="utf-8") != next_implementation_text
            or CROSSWALK_PATH.read_text(encoding="utf-8") != next_crosswalk_text
            or STATE_PATH.read_text(encoding="utf-8") != next_state_text
        ):
            raise ValueError("applied UI-14d95 docs differ from expected rendered checkpoint")
        print("UI-14d95 checkpoint plan, research-state JSON, checklist, and crosswalk validation pass.")
        return
    if mode == "apply":
        if applied:
            raise ValueError("UI-14d95 closeout is already applied")
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied the UI-14d95 implementation, crosswalk, and research-state closeout.")
        return
    raise SystemExit("usage: record_ui14d95_octave_fuzz_persistence_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
