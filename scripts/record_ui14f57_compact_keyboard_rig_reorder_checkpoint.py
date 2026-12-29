#!/usr/bin/env python3
"""Record the verified compact keyboard live-rig reorder review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, replace_once, write_atomic
from record_ui14f56_compact_touch_rig_reorder_checkpoint import VISUAL_ITEM as PREVIOUS_VISUAL_ITEM


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "d661238e91f5325fd79471ce51106742105af844"
PREVIOUS_NAME = "Flagship compact touch live-rig reorder review — UI-14f56"
NAME = "Flagship compact keyboard live-rig reorder review — UI-14f57"
NEXT_FEATURE = (
    "UI-14f58: review the compact 320x700 keyboard route from Source through Rig, Presets, Scenes, and Perform "
    "with local Guitar-TECHS playback."
)
STATUS = (
    "At 320x700, real Chromium Tab and Enter input reorders the active Guitar-TECHS rig in both directions. "
    "Tab reaches either movement action in 9–10 steps from Back to rig; the focused action has a visible 2px "
    "outline, is at least 44px high, and remains below sticky navigation and inside the viewport. After the first "
    "move disables Earlier, focus moves to the available Later control; after reversing the move, focus returns to "
    "Earlier. Numbered positions update from block 4 to 3 and back to 4. Both Worklet transitions acknowledge "
    "512 frames; the same local Guitar-TECHS source and Worklet remain active with finite, non-silent captured "
    "windows. The document remains 320px wide."
)
CHAIN_EVIDENCE = (
    " UI-14f57 verifies the compact active-rig keyboard reorder at 320×700 using actual Chromium Tab/Enter events. "
    "Move Earlier changes the selected block from position 4 to 3; when Earlier becomes unavailable, visible focus "
    "returns to the remaining Later control. Reversing the move returns to position 4 and focus to Earlier. Both "
    "accepted Worklet transitions are 512 frames, preserve the same local Guitar-TECHS source and Worklet, and "
    "retain finite, non-silent output windows. Same-pass and fixed-position limits remain explicit."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f57 checks compact keyboard focus at 320×700: the 2px outline and at-least-44px move button stay fully "
    "inside the viewport below sticky navigation, with page scrollWidth no greater than 320px. Focus transfers to "
    "the available opposite-direction button when a move reaches its routing boundary. A fresh focused capture was "
    "visually inspected, marked `-revied`, and removed by exact reviewed-scratch plan/apply."
)
VISUAL_ITEM = (
    "- [x] UI-14f57: `make -s web-test-ui14f57-compact-keyboard-rig-reorder-review` passes at 320×700 with local "
    "stereo Guitar-TECHS DI. Actual Chromium Tab traverses from Back to rig to either move action in 9–10 steps; "
    "Enter changes the selected effect from block 4 to 3 and back to 4. At each destination the 2px "
    "keyboard focus ring remains visible below sticky navigation, within the viewport, and on a control at least "
    "44px high. When one direction becomes unavailable, focus moves to the available opposite control. The same "
    "source and Worklet continue through both accepted 512-frame transitions; captured 256-frame windows are finite "
    "and non-silent. The final compact capture shows the numbered chain and focused Move Later action. The fresh "
    "49,002-byte screenshot was inspected, marked `-revied`, and removed using exact size/SHA reviewed-scratch "
    "plan/apply; its empty directory was separately planned and removed. The focused target includes `web-js-check`; "
    "artifact 3/3, cleanup 6/6, docs/research, JSON, checkpoint verifier, and diff checks pass. Test harness and "
    "documentation only changed; no production UI, DSP, memory, callback work, or playback latency changed. No "
    "effect-specific DSP percentage was measured. Physical keyboard, screen-reader, output/listening, and "
    "target-device behavior remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser keyboard live-rig reorder review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md chain-editing and responsive-access rows; UI-14c161/162 live-rig "
            "reorder and UI-14f38 phone/tablet/desktop keyboard movement review."
        ),
        "runtime": "HeadlessChrome on Linux at 320x700 using local stereo Guitar-TECHS DI; output muted.",
    },
    "feature": (
        "Verify compact real-keyboard focus traversal to active-rig Move Earlier/Later, signal-order feedback, "
        "focus recovery at a directional boundary, and uninterrupted local playback."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f57-compact-keyboard-rig-reorder-review` passes. Chromium sends actual Tab "
            "and Enter events: 9–10 Tabs reach either move action from Back to rig across repeated runs. The selected "
            "block moves 4→3→4; after each move, focus visibly transfers to an enabled direction. Both focused "
            "buttons have a computed 2px outline, are at least 44px high, and are inside the 320x700 viewport "
            "below sticky navigation; document scrollWidth remains 320px. Each accepted transition reports 512 "
            "frames and retains the original source and Worklet. Captured 256-frame audio windows around the "
            "moves are finite and non-silent; reported minimum RMS is approximately 0.00347 and 0.00492."
        ),
        "visual_review": (
            "The fresh focused 320x700 capture shows the numbered rig, disabled Earlier action, and a visible "
            "2px outline on the available Later action. It was inspected, marked with exact `-revied` suffix, "
            "and removed by size/SHA reviewed-scratch plan/apply; the empty output directory was separately "
            "planned and removed."
        ),
        "repository_checks": (
            "The focused Make target runs `web-js-check`. `make -s test-ui-review-artifact test-reviewed-scratch` "
            "passes (3/3 artifact and 6/6 cleanup cases); `make -s test-docs research-verify`, `jq empty "
            "research-state.json`, and `git diff --check` pass."
        ),
        "resources": (
            "The changes extend the browser self-test and review target only. They add no processor DSP, state, "
            "callback work, buffers, or latency. No effect-specific DSP percentage is claimed. HeadlessChrome "
            "confirms software continuity, not acoustic click-free switching or target-device timing."
        ),
        "publication": "This compact keyboard reorder review and closeout are published on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Complete remaining browser/WASM flow reviews in UI-14 one flow at a time.",
        "Physical keyboard, screen-reader behavior, output/listening, and sustained device timing remain unverified.",
        "Keep quiet-host gated SYN-05 and PitchEngine checks deferred; do not retry blocked requests.",
    ],
    "qualification": (
        "This is real Chromium keyboard-event and software audio-continuity evidence using local prerecorded "
        "stereo Guitar-TECHS DI; browser output is muted. It does not establish physical keyboard, acoustic "
        "click-free behavior, or target-device timing."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser keyboard live-rig reorder review",
    "status": STATUS,
}


def append_table_evidence(text: str, row_start: str, evidence: str, label: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(row_start)]
    if len(matches) != 1:
        raise ValueError(f"expected one {label} row; found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f57" in line:
        raise ValueError(f"{label} already contains UI-14f57")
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
                        "visual checklist insertion after UI-14f56")


def update_implementation(text: str) -> str:
    return replace_once(text, "\n" + PREVIOUS_VISUAL_ITEM, "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
                        "visual checklist insertion after UI-14f56")


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("fetch and synchronize the published UI-14f57 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (521, 289, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f57 is already recorded in research-state")
    for row in ("| Edit the chain and parameters |", "| Verify responsive and accessible interaction |"):
        if row not in crosswalk_text:
            raise ValueError(f"published flagship crosswalk is missing {row}")
    if "UI-14f57" in crosswalk_text or "UI-14f57" in implementation_text:
        raise ValueError("UI-14f57 is already present in a comparison checklist")
    if PREVIOUS_VISUAL_ITEM not in crosswalk_text or PREVIOUS_VISUAL_ITEM not in implementation_text:
        raise ValueError("published comparison checklists do not contain UI-14f56")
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
        " UI-14f57 verifies real keyboard Tab/Enter movement at 320x700, visible 2px focus on available move "
        "controls, correct numbered positions, and focus recovery when one direction reaches a routing boundary. "
        "The same local source and Worklet continue through both accepted 512-frame transitions with finite, "
        "non-silent captured windows. No production DSP or latency changed. Next: compact full keyboard route "
        "from Source through Rig, Presets, Scenes, and Perform."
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
    current = state.get("current_checkpoint")
    if current != CURRENT:
        mismatched = ([key for key, value in CURRENT.items() if not isinstance(current, dict) or current.get(key) != value]
                      if isinstance(current, dict) else ["<not-object>"])
        raise ValueError(f"current checkpoint differs in: {', '.join(mismatched)}")
    latest = state.get("latest_audit")
    if latest != RECORD:
        if isinstance(latest, dict):
            mismatched = [key for key, value in RECORD.items() if latest.get(key) != value]
            raise ValueError(f"latest UI-14f57 audit differs in: {', '.join(mismatched)}")
        raise ValueError("latest audit is not a UI-14f57 record")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f58")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 522), ("active_goal_checkpoints", 290)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f57 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f57 record")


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
        raise ValueError("published flagship crosswalk is missing UI-14f57 evidence")
    if VISUAL_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f57")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f57 crosswalk and research checkpoint verified on synchronized main.")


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
        print("UI-14f57 closeout: completed 521 -> 522; active goal 289 -> 290; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f57 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f57 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f57 plan")
        print("UI-14f57 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current_state != base_state_text or current_crosswalk != base_crosswalk or current_implementation != base_implementation:
        if current_state == state_text and current_crosswalk == crosswalk and current_implementation == implementation:
            print("UI-14f57 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f57 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f57_compact_keyboard_rig_reorder_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
