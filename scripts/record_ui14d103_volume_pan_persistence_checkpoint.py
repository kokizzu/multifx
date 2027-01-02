#!/usr/bin/env python3
"""Record the verified Volume/Pan browser persistence checkpoint."""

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
TASK_STARTED = datetime(2027, 1, 2, 16, 34, tzinfo=TIMEZONE)
COMPLETED_AT = datetime(2027, 1, 2, 17, 14, tzinfo=TIMEZONE)
BASE_HEAD = "db425aab7058fe4bb3e8b23d45262b96fa7ba2a9"
PREVIOUS_NAME = "Step Filter Delay preset, scene, and recovery persistence — UI-14d102"
NAME = "Volume/Pan preset, scene, and recovery persistence — UI-14d103"
NEXT_FEATURE = (
    "Continue UI-14d catalogue-order saved-rig, scene, portable-share, and recovery acceptance with the next "
    "supported processor at picker ID 96, Stereo Filter; IDs 94 and 95 are host controls, not effect-chain slots. "
    "Keep UI-14d2b behind its quiet-host gate; preserve UI-14f121's existing-browser prerequisite without retrying "
    "the rejected Chorus-with-playback flow. Keep physical endpoint, human-listening, screen-reader, and sustained "
    "device-timing checks manual or gated. Preserve the separate expression-volume, footswitch-display, and general "
    "research queues."
)
STATUS = (
    "The existing project-authored Volume/Pan processor at picker ID 93 round-trips all eleven controls through "
    "local saved-rig presets, schema-40 scenes, portable scene-share import, and tab-local draft recovery. Schema-39 "
    "scenes remain accepted and apply project defaults; schema-40 rejects missing or off-step controls. Opening a "
    "saved copy stays staged until explicit Apply. Preset Apply, scene recall, and recovery preserve the existing "
    "active source and Worklet identities. This persistence checkpoint adds no DSP algorithm or picker item."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset, scene, and recovery persistence review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "The existing project-authored Volume/Pan at picker ID 93 and its eleven-control schema are recorded "
            "in the current implementation. This checkpoint tests persistence only; it makes no manufacturer control, "
            "DSP, or sound-parity claim."
        ),
        "runtime": (
            "Headless Chromium with the local prerecorded Guitar-TECHS stereo DI injected by the browser harness at "
            "390x844 and 1280x900. Browser output was muted. No physical endpoint or device was used."
        ),
    },
    "feature": (
        "Persist all eleven existing Volume/Pan controls through local saved-rig presets and schema-40 scenes; "
        "support portable scene-share build/import; preserve schema-39 compatibility/defaulting; reject incomplete "
        "or off-step current scenes; and keep saved-copy review and tab-local recovery separate from explicit audio Apply."
    ),
    "project_controls": (
        "Eleven project-authored controls: position, minimum and maximum dB, taper, balance, input select, left and "
        "right pan, output level, bypass state, and bypass mode. Defaults and bounds come from the project's existing "
        "schema and are not attributed to a manufacturer."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14d103-volume-pan-persistence-review passes web-js-check, preset process-order "
            "71/71, and six local Guitar-TECHS HeadlessChrome cases at 390x844 and 1280x900. The cases verify exact "
            "IndexedDB values, staged Open then explicit Apply, schema-40 scene save/recall, portable scene-share "
            "build/import, schema-39 defaults, missing/off-step rejection, tab-local recovery, and source/Worklet "
            "identity. Volume/Pan base, save, and recovery regressions pass; artifact tests pass 3/3 and "
            "reviewed-scratch tests pass 10/10 after exact capture cleanup."
        ),
        "visual_review": (
            "Six scene, Save Rig, and recovery captures at 390x844 and 1280x900 were visually inspected. Controls "
            "remain readable without visible horizontal clipping; the phone view scrolls vertically. Recovery's "
            "source card shows no selected file because the harness injects local Guitar-TECHS audio. All six captures "
            "were marked -revied and removed through exact plan/apply; no image or video is tracked."
        ),
        "resources": (
            "The browser harness reports 76 B for effect state in this run; this value is not isolated to persistence. "
            "The change adds no DSP stage, audio buffer, or fixed latency. Browser timer measurements cannot resolve "
            "effect-specific CPU percentage, so CPU remains unmeasured. No new native benchmark was run."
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
        "Continue UI-14d at the next supported catalogue-order picker entry, ID 96 Stereo Filter; keep the parent open.",
        "UI-14d2b direct preset-file import and its broader dirty-import suite remain deferred until the recorded quiet-host gate clears; no gated flow was run.",
        "UI-14f121 remains blocked by the prior prompt-policy rejection and lack of an existing browser; do not retry the rejected Chorus-with-playback flow.",
        "Physical endpoint behavior, sustained target-device timing, OS screen-reader behavior, and human listening remain manual.",
    ],
    "qualification": (
        "This is saved-rig, schema-40 scene/share, recovery, and visual acceptance for the existing project-authored "
        "Volume/Pan. It does not add an effect or claim manufacturer control, DSP, or sound parity. The reported "
        "browser effect-state size is not isolated to persistence, and browser timing does not resolve effect-specific "
        "CPU. Direct preset-file import remains in quiet-host-gated UI-14d2b; the UI-14f121 existing-browser prerequisite, "
        "physical-device checks, and human listening remain open."
    ),
    "implementation_commit": BASE_HEAD,
    "status": "Implementation is published on upstream main; the research and checklist closeout is a separate successor commit.",
}
CURRENT = {"name": NAME, "date": DATE, "category": RECORD["category"], "status": STATUS}
CROSSWALK_MARKER = "**UI-14d103 Volume/Pan persistence:**"
LATENCY_MARKER = "## Volume/Pan preset persistence (UI-14d103)"


def completion_line() -> str:
    minutes = max(0, int((COMPLETED_AT - TASK_STARTED).total_seconds() // 60))
    return (
        f"- [x] {COMPLETED_AT:%Y-%m-%d %H:%M} ({minutes // 60}:{minutes % 60:02d}) UI-14d103: "
        "Volume/Pan ID 93 round-trips all eleven project controls through saved rigs, schema-40 scenes, portable "
        "shares, and tab-local recovery; schema-39 defaults and missing/off-step rejection pass. Local Guitar-TECHS "
        "HeadlessChrome verifies staged Open/explicit Apply and source/Worklet identity at 390x844 and 1280x900. "
        "Process-order passes 71/71; base/save/recovery browser tests pass. Six captures were inspected, marked "
        "-revied, and removed by exact plan/apply; artifact tests pass 3/3 and reviewed-scratch tests 10/10. Browser "
        "state is 76 B but not isolated to this change; CPU is unresolved. Persistence adds no DSP stage or fixed "
        "latency. Implementation "
        f"{BASE_HEAD} is published on main; this docs closeout is its direct successor. UI-14d2b remains "
        "quiet-host-gated; UI-14f121, physical-device, and listening gates remain open."
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    done = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d103:" in line]
    pending_prefix = "- [ ] Continue UI-14d with the next catalogue-order effect at picker ID 93, Volume/Pan;"
    pending = [i for i, line in enumerate(lines) if line.startswith(pending_prefix)]
    if done:
        if len(done) != 1 or pending or "Volume/Pan ID 93 round-trips all eleven project controls" not in lines[done[0]]:
            raise ValueError("implementation checklist has duplicate or inconsistent UI-14d103 evidence")
        return text
    previous = [i for i, line in enumerate(lines) if line.startswith("- [x] ") and "UI-14d102:" in line]
    if len(previous) != 1 or len(pending) != 1:
        raise ValueError("implementation checklist is not at the expected pre-UI-14d103 state")
    lines.insert(previous[0] + 1, completion_line() + "\n")
    next_row = next(i for i, line in enumerate(lines) if line.startswith(pending_prefix))
    lines[next_row] = (
        "- [ ] Continue UI-14d with the next supported catalogue-order effect at picker ID 96, Stereo Filter; "
        "picker IDs 94–95 are host controls. Keep the parent open. UI-14d2b remains quiet-host-gated. Human listening, "
        "physical hardware, OS screen-reader, and sustained device timing remain manual or gated.\n"
    )
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    if CROSSWALK_MARKER in text:
        if text.count(CROSSWALK_MARKER) != 1 or "all eleven controls" not in text:
            raise ValueError("crosswalk has duplicate or inconsistent UI-14d103 evidence")
        return text
    previous = "**UI-14d102 Step Filter Delay persistence:**"
    lines = text.splitlines(keepends=True)
    matches = [i for i, line in enumerate(lines) if line.startswith(previous)]
    if len(matches) != 1:
        raise ValueError("crosswalk is not at the expected UI-14d102 state")
    insertion = matches[0] + 1
    if insertion < len(lines) and not lines[insertion].strip():
        insertion += 1
    else:
        lines.insert(insertion, "\n")
        insertion += 1
    lines.insert(insertion, (
        "**UI-14d103 Volume/Pan persistence:** The existing project-authored ID 93 round-trips all eleven controls "
        "through saved-rig presets, schema-40 scenes, portable scene-share import, and tab-local recovery. Schema-39 "
        "scenes apply project defaults; missing or off-step schema-40 values are rejected. Opening a saved copy remains "
        "staged until explicit Apply, and scene recall/recovery preserve the active source and Worklet. Six HeadlessChrome "
        "scene, Save Rig, and recovery captures at 390x844 and 1280x900 were reviewed, marked -revied, and removed by "
        "exact plan/apply. Browser effect-state is reported as 76 B but is not isolated to persistence; CPU remains "
        "unresolved. Persistence adds no DSP stage or fixed latency. No manufacturer parity is claimed; UI-14d2b remains "
        "quiet-host-gated.\n"
    ))
    result = "".join(lines)
    validate_crosswalk(result)
    return result


def update_latency(text: str) -> str:
    if LATENCY_MARKER in text:
        if text.count(LATENCY_MARKER) != 1 or "76 B" not in text:
            raise ValueError("latency report has duplicate or inconsistent UI-14d103 evidence")
        return text
    if text.count("## Step Filter Delay preset persistence (UI-14d102)") != 1:
        raise ValueError("latency report is not at the expected UI-14d102 state")
    section = """

## Volume/Pan preset persistence (UI-14d103)

The existing project-authored Volume/Pan at picker ID 93 now persists all
eleven controls through saved-rig presets, schema-40 scenes, portable scene
shares, and tab-local recovery. Schema-39 scenes apply project defaults;
missing or off-step schema-40 values are rejected. Opening a saved copy stays
staged until explicit Apply. Persistence adds no DSP stage, audio buffer, or
fixed latency.

The browser harness reports 76 B of effect state in this run. This is not
isolated to Volume/Pan or attributed to the persistence change. Its timer
cannot resolve effect-specific CPU percentage, so CPU remains unmeasured. No
new native benchmark was run. Six 390x844 and 1280x900 scene, Save Rig, and
recovery captures were visually reviewed and removed through exact
reviewed-scratch plans. The recovery source card shows no selected file because
the harness injects local Guitar-TECHS audio. No Windows-specific preset path
changed and no new Wine run was performed. Human listening and sustained
target-device timing remain open.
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
            raise ValueError(f"{key} is invalid or already includes UI-14d103")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14d103 closes Volume/Pan ID 93 persistence and visual acceptance only. Continue with the next supported "
        "catalogue-order processor, Stereo Filter at ID 96; IDs 94–95 are host controls. Keep UI-14d2b quiet-host-gated "
        "and preserve UI-14f121's existing-browser prerequisite without retrying the rejected Chorus-with-playback flow."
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
        raise ValueError("serialized UI-14d103 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit", {}).get("name") != NAME:
        raise ValueError("current checkpoint/latest audit do not identify UI-14d103")
    if state.get("previous_checkpoint_commit") != BASE_HEAD or state.get(
        "continuation_cursor", {}
    ).get("next_feature") != NEXT_FEATURE:
        raise ValueError("checkpoint lineage or UI-14 continuation is incorrect")
    if counts != (599, 367, 19):
        raise ValueError(f"research checkpoint counts differ from expected closeout: {counts}")


def base_inputs(*, allow_applied: bool = False) -> tuple[dict[str, object], str, str, str, str, bool]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != BASE_HEAD or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched UI-14d103 implementation must match upstream main")
    status_paths = {
        line.split(maxsplit=1)[-1]
        for line in git("status", "--porcelain=v1", "--untracked-files=all").splitlines()
    }
    expected_paths = {
        "make/research.mk",
        "scripts/record_ui14d103_volume_pan_persistence_checkpoint.py",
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
        raise ValueError(f"worktree must contain only UI-14d103 closeout files: {sorted(status_paths)}")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (598, 366, 19):
        raise ValueError(f"unexpected previous checkpoint or research counts: {counts}")
    crosswalk_text = CROSSWALK_PATH.read_text(encoding="utf-8")
    latency_text = LATENCY_PATH.read_text(encoding="utf-8")
    if "**UI-14d102 Step Filter Delay persistence:**" not in crosswalk_text:
        raise ValueError("working flagship crosswalk is missing the verified UI-14d102 result")
    if "## Step Filter Delay preset persistence (UI-14d102)" not in latency_text:
        raise ValueError("working latency report is missing the verified UI-14d102 evidence")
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
        raise ValueError("published UI-14d103 closeout is not the clean direct successor of implementation")
    verify_state(json.loads(read_at(head, "research-state.json")))
    if "UI-14d103:" not in read_at(head, "IMPLEMENTATION_CHECKLIST.md") or (
        CROSSWALK_MARKER not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    ) or LATENCY_MARKER not in read_at(head, "LATENCY_AND_QUALITY.md"):
        raise ValueError("published UI-14d103 checklist, crosswalk, or latency evidence is missing")
    print("Published UI-14d103 Volume/Pan persistence closeout verified on synchronized main.")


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
        print("UI-14d103 Volume/Pan persistence closeout plan:")
        print("  Record all eleven existing controls in saved rigs, schema-40 scenes, portable shares, and recovery")
        print("  Preserve schema-39 defaults, strict validation, and staged review/Apply behavior")
        print("  research-state.json: completed 598 -> 599, active 366 -> 367, next research remains 19")
        print("  Continue catalogue order at supported picker ID 96, Stereo Filter; picker IDs 94-95 are host controls")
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
                raise ValueError(f"applied UI-14d103 docs differ from expected rendering: {mismatches}")
        if "UI-14d103:" not in next_implementation_text or CROSSWALK_MARKER not in next_crosswalk_text or (
            LATENCY_MARKER not in next_latency_text
        ):
            raise ValueError("UI-14d103 checklist, crosswalk, or latency evidence is incomplete")
        print("UI-14d103 checkpoint plan, research-state JSON, checklist, crosswalk, and latency validation pass.")
        return
    if mode == "apply":
        if applied:
            raise ValueError("UI-14d103 closeout is already applied")
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(LATENCY_PATH, next_latency_text)
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied the UI-14d103 research, crosswalk, latency, and implementation checklist closeout.")
        return
    raise SystemExit("usage: record_ui14d103_volume_pan_persistence_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
