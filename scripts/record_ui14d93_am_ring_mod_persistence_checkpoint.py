#!/usr/bin/env python3
"""Record the verified AM Ring Mod scene and share persistence checkpoint."""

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
TASK_STARTED = datetime(2027, 1, 2, 6, 31, tzinfo=TIMEZONE)
COMPLETED_AT = datetime.now(TIMEZONE).replace(second=0, microsecond=0)
BASE_HEAD = "ea2fba168e97644a18d83dcd437e53c1592501bd"
PREVIOUS_NAME = "Octobot Save Rig, scene, and share persistence — UI-14d92"
NAME = "AM Ring Mod scene and share persistence — UI-14d93"
PENDING_PREFIX = "- [ ] UI-14d93:"
NEXT_FEATURE = (
    "Reconcile the durable checklist and continue the next eligible unblocked UI-14 browser/WASM item. Keep UI-14d2b "
    "behind its quiet-host gate, keep physical-device checks gated, and keep UI-14f121 blocked until an existing "
    "browser is available for its visual-only prerequisite; do not retry or repeat the rejected Chorus-with-playback "
    "flow. Preserve the separate expression-volume, footswitch-display, and general research queues."
)
STATUS = (
    "The existing project-authored AM Ring Mod at picker ID 83 now round-trips Rate, Depth, Mix, and Level through "
    "saved-rig presets, schema-30 scenes, and portable scene shares. Schema 26–29 remain accepted and apply the "
    "established AM defaults when the older scenes do not contain AM settings. Invalid ranges and off-step values "
    "are rejected. Scene recall keeps the local Guitar-TECHS source and Worklet; no effect algorithm, instrument "
    "membership, or DSP path changed."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset and scene persistence review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md AM Ring Mod row and existing project-authored picker ID 83. This verifies "
            "persistence for the existing effect; it does not claim Line 6 effect controls or DSP parity."
        ),
        "runtime": (
            "Headless Chromium on Linux with local prerecorded Guitar-TECHS audio, reviewed at 390x844 and 1280x900. "
            "Browser output was muted; no physical endpoint or device was used."
        ),
    },
    "feature": (
        "Persist the existing AM Ring Mod Rate, Depth, Mix, and Level through saved-rig presets, schema-30 scenes, "
        "and portable scene shares while retaining scene schemas 26–29 and explicit review/Apply behavior."
    ),
    "project_controls": (
        "The existing Modulation picker ID 83 keeps its project-selected ranges and defaults: Rate 0.1–2000 Hz "
        "(440 Hz), Depth 0–1 (0.5), Mix 0–1 (1), and Level −24…+12 dB (0 dB). No effect row, instrument "
        "membership, or AM algorithm changed."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14d93-am-ring-mod-persistence-review passes its web-js-check prerequisite and all "
            "four local HeadlessChrome phone/desktop cases. The Guitar-TECHS-backed test verifies saved-rig "
            "Save/Open-for-review/explicit Apply, exact schema-30 values, portable share build/import, dependency "
            "version 1, range/grid rejection, schema-26/27/28/29 parsing and defaulting on scene recall, and live "
            "source/Worklet continuity with non-silent output. `make -s web-test-rig-octo web-test-rig-merc "
            "web-test-rig-tzf web-test-rig-scene-share web-test-preset-share web-test-preset-process-order` passes; "
            "process-order is 61/61. `make -s test-ui-review-artifact test-reviewed-scratch` passes 3/3 and 10/10."
        ),
        "visual_review": (
            "Four fresh scene and Save Rig captures at 390x844 and 1280x900 were individually inspected. Phone "
            "controls fit vertically and remain scrollable without horizontal clipping; desktop scene slots form "
            "four columns and scene controls remain readable. Captures were marked -revied and removed via exact "
            "reviewed-scratch plan/apply; the empty output directory was separately planned and removed. No image "
            "or video is tracked."
        ),
        "resources": (
            "The existing AM effect state remains 56 B. This persistence update adds no algorithm, per-sample DSP "
            "work, callback work, audio buffer, effect state, endpoint conversion, or fixed signal-path latency. "
            "Scene parameters are handled in the existing control/message path. HeadlessChrome timing is "
            "timer-quantized and does not establish CPU percentage on a target device."
        ),
        "windows": (
            "The shared browser/WASM code path is platform-independent, but no Windows browser or physical audio "
            "endpoint was run for this checkpoint. No native Windows source changed; the prior UI-14d92 MinGW "
            "136/136 result was not rerun."
        ),
        "publication": (
            f"Implementation and regressions {BASE_HEAD} are published on upstream main; this research/checklist "
            "closeout is its direct successor."
        ),
    },
    "remaining": [
        "UI-14d2b remains deferred until its recorded quiet-host gate clears; no gated timing run was started.",
        "UI-14f121 remains blocked by the prior prompt-policy rejection and absent existing browser; do not retry the rejected playback flow.",
        "Physical endpoint behavior, sustained target-device timing, OS screen-reader behavior, and human listening remain manual.",
        "The broader UI-14 parent remains open; preserve the independent footswitch, expression-volume, and general research queues.",
    ],
    "qualification": (
        "This is a persistence and browser-flow checkpoint for the existing project-authored AM Ring Mod, not a "
        "fresh audit of every flagship effect or Line 6 control/DSP/sound parity. Browser timing is not a target-device "
        "CPU estimate. UI-14f121 remains blocked pending access to an existing browser for visual-only review; its "
        "rejected Chorus-with-playback flow was not retried. Device and human checks remain open."
    ),
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}


def completion_line() -> str:
    minutes = max(0, int((COMPLETED_AT - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {COMPLETED_AT:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14d93: "
        "AM Ring Mod ID 83 now round-trips Rate/Depth/Mix/Level through saved rigs, schema-30 scenes, and portable "
        "shares. HeadlessChrome verifies local Guitar-TECHS Save/Open-for-review/explicit Apply, schema-26/27/28/29 "
        "compatibility and defaulting, invalid-value rejection, portable import, and the same live source/Worklet. "
        "Scene and Save Rig flows pass at 390x844 and 1280x900; process-order passes 61/61 and related scene/share "
        "regressions pass. Four captures were inspected, marked -revied, and removed by exact plan/apply. Existing "
        "effect state remains 56 B; no new DSP or fixed latency was added, and device CPU remains unmeasured. "
        f"Implementation {BASE_HEAD} is published on main; this docs closeout is its successor. "
        "UI-14f121, quiet-host timing, physical-device, and listening gates remain open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith("- [x] 2027-01-02 06:12 (1:06) UI-14d92:")]
    pending = [i for i, line in enumerate(lines) if line.startswith(PENDING_PREFIX)]
    completed = [i for i, line in enumerate(lines) if line.startswith("- [x]") and "UI-14d93:" in line]
    if len(matches) != 1 or len(pending) > 1 or completed:
        raise ValueError("implementation checklist is not at the expected pre-UI-14d93 state")
    if pending:
        lines.pop(pending[0])
    prior = next(i for i, line in enumerate(lines) if line.startswith("- [x] 2027-01-02 06:12 (1:06) UI-14d92:"))
    lines.insert(prior + 1, completion_line() + "\n")
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    rows = [i for i, line in enumerate(lines) if line.startswith("- [x] UI-14c95: Modulation → AM Ring Mod")]
    if len(rows) != 1 or "UI-14d93" in lines[rows[0]]:
        raise ValueError("AM Ring Mod crosswalk row is missing or already updated")
    line = lines[rows[0]]
    needle = "Inline coverage reached 103 of 168 rows."
    if line.count(needle) != 1:
        raise ValueError("AM Ring Mod crosswalk row has an unexpected ending")
    evidence = (
        " UI-14d93 verifies the four existing controls through saved-rig presets, schema-30 scenes, and portable "
        "shares. Schema 26–29 remain accepted; pre-v30 scene recall applies the existing AM defaults. Invalid "
        "ranges/off-step values are rejected, and the live Guitar-TECHS source/Worklet stays active through recall. "
        "Four phone/desktop captures were inspected and removed by exact plan/apply. Existing AM state remains 56 B; "
        "this adds no DSP callback work or fixed latency, and browser timing is not device CPU."
    )
    lines[rows[0]] = line.replace(needle, needle + evidence)
    return "".join(lines)


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(
            isinstance(item, dict) and item.get("name") == NAME for item in rows
        ):
            raise ValueError(f"{key} is invalid or already includes UI-14d93")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14d93 closes only the existing AM Ring Mod preset/scene/share persistence item. Preserve the quiet-host "
        "gate for UI-14d2b, physical-device gates, and the UI-14f121 existing-browser prerequisite; do not retry its "
        "rejected Chorus-with-playback request."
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
        raise ValueError("serialized UI-14d93 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14d93")
    if state.get("previous_checkpoint_commit") != BASE_HEAD or state.get(
        "continuation_cursor", {}
    ).get("next_feature") != NEXT_FEATURE:
        raise ValueError("checkpoint lineage or UI-14 continuation is incorrect")
    if counts != (589, 357, 19):
        raise ValueError(f"research checkpoint counts differ from expected closeout: {counts}")


def base_inputs(*, allow_applied: bool = False) -> tuple[dict[str, object], str, str, str, bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14d93 implementation must match upstream main")
    status_paths = {
        line.split(maxsplit=1)[1]
        for line in git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    }
    expected_paths = {
        "Makefile", "make/research.mk", "scripts/record_ui14d93_am_ring_mod_persistence_checkpoint.py",
    }
    applied_paths = expected_paths | {
        "IMPLEMENTATION_CHECKLIST.md", "FLAGSHIP_EFFECT_COMPARISON.md", "research-state.json",
    }
    applied = status_paths == applied_paths
    if (status_paths != expected_paths and (not allow_applied or not applied)) or git(
        "diff", "--cached", "--name-only",
    ):
        raise ValueError(f"worktree must contain only the UI-14d93 closeout files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (588, 356, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    working_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
    if applied:
        if "UI-14d93:" not in working_implementation or "- [ ] UI-14d93:" in working_implementation:
            raise ValueError("applied UI-14d93 checklist completion is missing or duplicated")
    elif working_implementation != implementation_text:
        raise ValueError("working implementation checklist has unexpected edits before UI-14d93 closeout")
    validate_crosswalk(crosswalk_text)
    working_crosswalk = CROSSWALK_PATH.read_text(encoding="utf-8")
    am_row = next((line for line in working_crosswalk.splitlines() if line.startswith("- [x] UI-14c95:")), "")
    if applied:
        validate_crosswalk(working_crosswalk)
        if "UI-14d93 verifies the four existing controls" not in am_row:
            raise ValueError("applied AM Ring Mod crosswalk row is missing UI-14d93 evidence")
    elif "UI-14d93" in am_row:
        raise ValueError("AM Ring Mod crosswalk already contains UI-14d93")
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
        raise ValueError("published UI-14d93 closeout is not the clean direct successor of its implementation")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if "UI-14d93:" not in read_at(head, "IMPLEMENTATION_CHECKLIST.md") or (
        "UI-14d93 verifies the four existing controls" not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    ):
        raise ValueError("published UI-14d93 checklist or crosswalk evidence is missing")
    print("Published UI-14d93 AM Ring Mod persistence closeout verified on synchronized main.")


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
        print("UI-14d93 AM Ring Mod persistence closeout plan:")
        print("  Record Rate/Depth/Mix/Level in saved rigs, schema-30 scenes, and portable shares")
        print("  Preserve schema-26/27/28/29 compatibility, defaulting, invalid-value rejection, and source/Worklet continuity")
        print("  research-state.json: completed 588 -> 589, active 356 -> 357, next research remains 19")
        return
    if mode == "test":
        if next_implementation_text == implementation_text or next_crosswalk_text == crosswalk_text:
            raise ValueError("UI-14d93 did not produce the expected documentation changes")
        if "UI-14d93:" not in next_implementation_text or "UI-14d93 verifies the four existing controls" not in next_crosswalk_text:
            raise ValueError("UI-14d93 evidence is missing from the checklist or crosswalk")
        if applied and (
            "- [ ] UI-14d93:" in IMPLEMENTATION_PATH.read_text(encoding="utf-8")
            or not any(
                line.startswith("- [x]") and "UI-14d93:" in line
                for line in IMPLEMENTATION_PATH.read_text(encoding="utf-8").splitlines()
            )
            or CROSSWALK_PATH.read_text(encoding="utf-8") != next_crosswalk_text
            or STATE_PATH.read_text(encoding="utf-8") != next_state_text
        ):
            raise ValueError("applied UI-14d93 docs differ from expected rendered checkpoint")
        print("UI-14d93 checkpoint plan, research-state JSON, checklist, and crosswalk validation pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied the UI-14d93 implementation, crosswalk, and research-state closeout.")
        return
    raise SystemExit("usage: record_ui14d93_am_ring_mod_persistence_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
