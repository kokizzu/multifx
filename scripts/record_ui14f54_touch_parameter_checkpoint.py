#!/usr/bin/env python3
"""Record the verified compact touch parameter-editing review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, replace_once, write_atomic
from record_ui14f53_compact_touch_add_keep_checkpoint import VISUAL_ITEM as PREVIOUS_VISUAL_ITEM


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "a0d5b6798a887d603329afbfb19cfccf212109c5"
PREVIOUS_NAME = "Flagship compact pointer and touch Add and Keep review — UI-14f53"
NAME = "Flagship compact touch parameter editing review — UI-14f54"
NEXT_FEATURE = (
    "UI-14f55: review compact 320x700 touch bypass and re-enable of an active effect, with visible state feedback "
    "and continued local Guitar-TECHS playback."
)
STATUS = (
    "At 320x700, trusted touch drags the Vibrato Rate control from 5.0 to 8.0 Hz. The visible value and active "
    "parameter agree, and the same local Guitar-TECHS source and Worklet continue through 89 finite blocks with "
    "zero silent or invalid blocks. The paired Add transition remains 256 frames. The 94px label/control group "
    "fits the viewport and contains a 44px slider target."
)
CHAIN_EVIDENCE = (
    " UI-14f54 continues the compact Add/Keep handoff with a trusted touch drag on Vibrato Rate: 5.0→8.0 Hz. "
    "The visible readout shows 8.0 Hz and the live parameter state agrees. Trusted touch `input` and `change` "
    "events are verified; the same local Guitar-TECHS source and Worklet remain active through 89 finite, "
    "non-silent blocks. The Add transition remains 256 frames."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f54 reviews compact 320×700 touch editing of Vibrato Rate. The rate row is 94px high including its "
    "label/output layout and contains a 44px slider; it stays fully visible with no document overflow after the "
    "touch drag. The readout and parameter update together. An initial 72px upper-bound assertion was a test "
    "assumption: the 94px row is fully visible and usable, so the test now allows up to 120px."
)
VISUAL_ITEM = (
    "- [x] UI-14f54: `make -s web-test-ui14f54-compact-touch-parameter-review` passes at 320×700. Trusted touch "
    "drags Vibrato Rate from 5.0 to 8.0 Hz; the displayed `8.0 Hz`, stored parameter, and slider value agree. The "
    "same local Guitar-TECHS source/Worklet continues through 89 finite blocks with zero silent or invalid blocks; "
    "the Add transition is 256 frames. The 94px Rate row stays visible, its slider target is 44px, and the page "
    "does not overflow. The screenshot was visually inspected, marked `-revied`, and removed through exact "
    "reviewed-scratch plan/apply. UI-14f53 regression, `web-test-rig-vibrato`, artifact 3/3, cleanup 6/6, "
    "`web-js-check`, and `git diff --check` pass. Vibrato state is 1,664 B; effect-specific DSP remains below "
    "browser timer resolution. The 14.063% average / 37.500% peak sample is coarse whole-callback browser activity, "
    "not Vibrato-specific or a device estimate. The existing Vibrato test reports peak error 1.788e-8, 96-frame "
    "delay and 480-frame ramp. No production UI, DSP, state, callback work, or playback latency changed. Physical "
    "device, native picker, screen-reader, output/listening, and sustained device timing remain open."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser touch parameter editing review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md chain-editing and responsive-access rows; UI-14f49–f53 compact "
            "discovery, numeric, Add/Replace, Add/Keep, and touch-flow evidence."
        ),
        "runtime": "HeadlessChrome on Linux at 320x700 using the existing local stereo Guitar-TECHS DI; browser output muted.",
    },
    "feature": (
        "Verify touch dragging of a mapped Vibrato parameter, value feedback, active state update, local audio "
        "continuity, compact viewport behavior, and qualified browser resource telemetry."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f54-compact-touch-parameter-review` passes. It uses trusted touch to Add and "
            "Keep Vibrato, open Edit next, then drag Rate 5.0→8.0 Hz. Trusted pointerdown/touchstart/input/change "
            "events are verified; the formatted output and DEFAULT_PARAMETERS state both become 8.0. The same "
            "Guitar-TECHS source/Worklet yields 89 finite blocks and zero silent/invalid blocks."
        ),
        "visual_review": (
            "The 320x700 capture shows Vibrato Rate at 8.0 Hz with its live numeric entry, slider, remaining effect "
            "controls, and no page overflow. The image was inspected, marked `-revied`, and deleted through exact "
            "reviewed-scratch plan/apply; its empty output directory was separately planned and removed."
        ),
        "repository_checks": (
            "`make -s web-test-ui14f53-compact-add-keep-review` passes as a regression, and `make -s "
            "web-test-rig-vibrato test-ui-review-artifact test-reviewed-scratch` passes (3/3 artifact and 6/6 "
            "cleanup cases). The f54 target includes `web-js-check`; `git diff --check` passes."
        ),
        "resources": (
            "Existing Vibrato state is 1,664 B. Effect-specific browser DSP remains below timer resolution; the "
            "single 14.063% average / 37.500% peak reading is coarse whole-callback host activity and cannot be "
            "attributed to Vibrato or extrapolated to a device. The focused existing browser test reports peak error "
            "1.788e-8, 96-frame delay, and 480-frame ramp. No effect algorithm or production DSP changed."
        ),
        "layout_note": (
            "The mapped Rate label/output/slider group measures 94px high at 320x700. Its range input is at least "
            "44px high and fully visible. An initial test-only 72px upper cap rejected this usable group; the "
            "assertion was corrected to allow up to 120px while retaining the 44px lower bound and viewport checks."
        ),
        "publication": "This touch parameter review and closeout are published on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Complete remaining browser/WASM flow reviews in UI-14 one flow at a time.",
        "Physical native-select popup, keyboard/screen-reader behavior, output/listening, and sustained device timing remain unverified.",
        "Keep quiet-host gated SYN-05 and PitchEngine checks deferred; do not retry blocked requests.",
    ],
    "qualification": (
        "This is HeadlessChrome interaction and software audio-continuity evidence using a local prerecorded "
        "Guitar-TECHS stereo DI; output is muted. It verifies touch emulation with trusted events on a browser range "
        "input, not a physical touchscreen, acoustic output, physical processor parity, or target-device timing."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser touch parameter editing review",
    "status": STATUS,
}


def append_table_evidence(text: str, row_start: str, evidence: str, label: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(row_start)]
    if len(matches) != 1:
        raise ValueError(f"expected one {label} row; found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f54" in line:
        raise ValueError(f"{label} already contains UI-14f54")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError(f"{label} row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_table_evidence(text, "| Edit the chain and parameters |", CHAIN_EVIDENCE, "chain-edit")
    text = append_table_evidence(text, "| Verify responsive and accessible interaction |",
                                 RESPONSIVE_EVIDENCE, "responsive-access")
    return replace_once(text, "\n" + PREVIOUS_VISUAL_ITEM, "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
                        "visual checklist insertion after UI-14f53")


def update_implementation(text: str) -> str:
    return replace_once(text, "\n" + PREVIOUS_VISUAL_ITEM, "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
                        "visual checklist insertion after UI-14f53")


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("fetch and synchronize the published UI-14f54 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (518, 286, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f54 is already recorded in research-state")
    for row in ("| Edit the chain and parameters |", "| Verify responsive and accessible interaction |"):
        if row not in crosswalk_text:
            raise ValueError(f"published flagship crosswalk is missing {row}")
    if "UI-14f54" in crosswalk_text or "UI-14f54" in implementation_text:
        raise ValueError("UI-14f54 is already present in a comparison checklist")
    if PREVIOUS_VISUAL_ITEM not in crosswalk_text or PREVIOUS_VISUAL_ITEM not in implementation_text:
        raise ValueError("published comparison checklists do not contain UI-14f53")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result[key]
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError(f"{key} must remain a list of checkpoint objects")
        rows.insert(0, copy.deepcopy(RECORD))
    if len(result["next_research"]) != 19:
        raise ValueError("the independent research queue changed")
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f54 verifies trusted touch drag on Vibrato Rate from 5.0 to 8.0 Hz at 320x700; its formatted "
        "readout and active parameter agree. The same local Guitar-TECHS source/Worklet continues with 89 finite "
        "blocks and zero silent or invalid output. The Add transition remains 256 frames. The visible Rate group "
        "measures 94px with a 44px slider target; there is no page overflow. Vibrato state is 1,664 B; effect-specific "
        "browser DSP is below timer resolution, and 14.063% average / 37.500% peak is a coarse whole-callback sample. "
        "Next: compact touch bypass/re-enable review."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in ("previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit",
                "continuation_cursor", "updated"):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("format-preserving research-state output differs from planned state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f54")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f55")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 519), ("active_goal_checkpoints", 287)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f54 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f54 record")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    verify_state(state)
    if any(value not in crosswalk for value in (CHAIN_EVIDENCE, RESPONSIVE_EVIDENCE, VISUAL_ITEM)):
        raise ValueError("published flagship crosswalk is missing UI-14f54 evidence")
    if VISUAL_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f54")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f54 crosswalk and research checkpoint verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    base, base_state_text, base_crosswalk, base_implementation = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_state_text, expected)
    crosswalk = update_crosswalk(base_crosswalk)
    implementation = update_implementation(base_implementation)
    current_state = STATE_PATH.read_text(encoding="utf-8")
    current_crosswalk = CROSSWALK_PATH.read_text(encoding="utf-8")
    current_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
    if action == "plan":
        print("UI-14f54 closeout: completed 518 -> 519; active goal 286 -> 287; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f54 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f54 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f54 plan")
        print("UI-14f54 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current_state != base_state_text or current_crosswalk != base_crosswalk or current_implementation != base_implementation:
        if current_state == state_text and current_crosswalk == crosswalk and current_implementation == implementation:
            print("UI-14f54 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f54 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f54_touch_parameter_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
