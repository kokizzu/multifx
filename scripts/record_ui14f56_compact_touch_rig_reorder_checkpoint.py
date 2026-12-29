#!/usr/bin/env python3
"""Record the verified compact touch live-rig reorder review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, replace_once, write_atomic
from record_ui14f55_touch_bypass_checkpoint import VISUAL_ITEM as PREVIOUS_VISUAL_ITEM


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "901d19e6985e36cd2b9c72c5c239b52c90d5825f"
PREVIOUS_NAME = "Flagship compact touch bypass and re-enable review — UI-14f55"
NAME = "Flagship compact touch live-rig reorder review — UI-14f56"
NEXT_FEATURE = (
    "UI-14f57: review compact 320x700 keyboard reorder controls and visible focus with local Guitar-TECHS playback."
)
STATUS = (
    "At 320x700, a trusted touch drag moves Transparent Overdrive after Studio Compressor in the live rig. The touch "
    "handle is 44x61px; the in-viewport Clean Boost target shows the teal drop-after border before release. Numbered "
    "signal order updates after the drop. A 512-frame transition retains the same Guitar-TECHS source and Worklet; "
    "all sampled transition windows are finite and non-silent. The page remains 320px wide, edge-scroll cancellation "
    "passes, and the test restores the original seven-block rig before its final capture."
)
CHAIN_EVIDENCE = (
    " UI-14f56 verifies a real trusted touch drag in the active rig at 320×700. Transparent Overdrive moves after "
    "Studio Compressor; before release the Clean Boost drop-after target shows a teal insertion border and changed "
    "background. After release, numbered order and directional arrows match the active chain. The prepared 512-frame "
    "transition keeps the same local Guitar-TECHS source and Worklet, with finite, non-silent transition windows. "
    "Touch cancellation and edge-scroll cancellation leave no drag classes or reordered blocks."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f56 reviews compact touch reorder at 320×700. The drag grip is 44×61px, the target is fully within the "
    "viewport below sticky navigation, the visible drop-after marker is verified before pointer release, and page "
    "scrollWidth remains 320px. The edge-scroll/cancel regression stays at the same 320×700 viewport and the final "
    "capture restores the seven-block fixture."
)
VISUAL_ITEM = (
    "- [x] UI-14f56: `make -s web-test-ui14f56-compact-touch-rig-reorder-review` passes at 320×700 with the local "
    "stereo Guitar-TECHS DI. Trusted touch pointerdown/up moves Transparent Overdrive after Studio Compressor. "
    "Before release, the Clean Boost drop-after target is fully visible at x=39…213, has a teal inset marker and "
    "highlighted background; the 44×61px grip and 48px target meet touch size. The document remains 320px wide. "
    "Post-drop numbering/directional arrows match active signal order; the prepared transition is 512 frames, the "
    "same source and Worklet remain active, and 12 adjacent 256-frame windows are finite and non-silent. Touch and "
    "edge-scroll cancellation preserve order and clear transient highlights. The seven-block fixture is restored. "
    "Both fresh captures (live insertion marker and final rig) were inspected, marked `-revied`, and removed by exact "
    "reviewed-scratch plan/apply; the empty output directory was separately planned and removed. `web-js-check`, "
    "artifact 3/3, cleanup 6/6, checkpoint tests, docs/research, JSON, and `git diff --check` pass. No production DSP, "
    "state allocation, callback work, or playback latency changed; no effect-specific DSP percentage was measured. "
    "Physical touch, output/listening, screen-reader behavior, and target-device timing remain open."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser touch live-rig reorder review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md chain-editing and responsive-access rows; UI-14c161/162 live-rig "
            "pointer/touch reorder and UI-14f38 multi-viewport reorder review."
        ),
        "runtime": "HeadlessChrome on Linux at 320x700 using local stereo Guitar-TECHS DI; output muted.",
    },
    "feature": (
        "Verify compact trusted touch drag ordering, insertion feedback before release, numbered signal order, "
        "cancellation, edge scroll, and uninterrupted local playback."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f56-compact-touch-rig-reorder-review` passes. The browser driver sends real "
            "touch events; the test records trusted pointerdown/up. Before release, the Clean Boost target has "
            "`.drag-target.drop-after`, a teal inset box shadow and highlighted background at 320x700. Its bounds "
            "are x=39…213, y=407…455; the grip is 44x61px and the page width is 320px. After moving Transparent "
            "Overdrive after Studio Compressor, numbered positions and arrows match `0,1,6,9,10,94,95`. The same "
            "source and Worklet remain; the prepared transition is 512 frames and the 12 adjacent 256-frame "
            "windows around it are finite/non-silent. Touch cancel and 320x700 edge-scroll cancel preserve order; "
            "the fixture restores its seven original blocks before completion."
        ),
        "visual_review": (
            "The live insertion-marker capture and final seven-block rig capture were inspected at 320x700. Both "
            "were marked with exact `-revied` suffixes and removed with reviewed-scratch plan/apply; the empty "
            "output directory was separately planned and removed."
        ),
        "repository_checks": (
            "The focused Make target runs `web-js-check`. `make -s test-ui-review-artifact test-reviewed-scratch` "
            "passes (3/3 artifact and 6/6 cleanup tests); `make -s test-docs research-verify`, `jq empty "
            "research-state.json`, and `git diff --check` pass."
        ),
        "resources": (
            "The review changes test harness/self-test code only. It adds no processor DSP, effect state, callback "
            "work, audio buffer, or latency. No effect-specific DSP percentage is claimed. HeadlessChrome confirms "
            "software transition continuity, not acoustic click-free behavior or target-device timing."
        ),
        "publication": "This compact touch reorder review and closeout are published on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Complete remaining browser/WASM flow reviews in UI-14 one flow at a time.",
        "Physical touch, output/listening, screen-reader behavior, and sustained device timing remain unverified.",
        "Keep quiet-host gated SYN-05 and PitchEngine checks deferred; do not retry blocked requests.",
    ],
    "qualification": (
        "This is trusted HeadlessChrome touch-event and software audio-continuity evidence with the local prerecorded "
        "stereo Guitar-TECHS DI; browser output is muted. It does not establish physical touchscreen behavior, "
        "acoustic output, click-free listening, or target-device timing."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser touch live-rig reorder review",
    "status": STATUS,
}


def append_table_evidence(text: str, row_start: str, evidence: str, label: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(row_start)]
    if len(matches) != 1:
        raise ValueError(f"expected one {label} row; found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f56" in line:
        raise ValueError(f"{label} already contains UI-14f56")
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
                        "visual checklist insertion after UI-14f55")


def update_implementation(text: str) -> str:
    return replace_once(text, "\n" + PREVIOUS_VISUAL_ITEM, "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
                        "visual checklist insertion after UI-14f55")


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("fetch and synchronize the published UI-14f56 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (520, 288, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f56 is already recorded in research-state")
    for row in ("| Edit the chain and parameters |", "| Verify responsive and accessible interaction |"):
        if row not in crosswalk_text:
            raise ValueError(f"published flagship crosswalk is missing {row}")
    if "UI-14f56" in crosswalk_text or "UI-14f56" in implementation_text:
        raise ValueError("UI-14f56 is already present in a comparison checklist")
    if PREVIOUS_VISUAL_ITEM not in crosswalk_text or PREVIOUS_VISUAL_ITEM not in implementation_text:
        raise ValueError("published comparison checklists do not contain UI-14f55")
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
        " UI-14f56 verifies trusted compact touch reorder at 320x700, its visible teal drop-after marker, 44x61px "
        "grip, correct numbered signal order, and a 512-frame live transition with finite/non-silent sample windows. "
        "Touch and edge-scroll cancellation preserve order; the fixture restores seven original blocks. No target "
        "device or acoustic click behavior is proven. Next: compact keyboard reorder controls and visible focus."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f56")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f57")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 521), ("active_goal_checkpoints", 289)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f56 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f56 record")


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
        raise ValueError("published flagship crosswalk is missing UI-14f56 evidence")
    if VISUAL_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f56")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f56 crosswalk and research checkpoint verified on synchronized main.")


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
        print("UI-14f56 closeout: completed 520 -> 521; active goal 288 -> 289; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f56 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f56 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f56 plan")
        print("UI-14f56 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current_state != base_state_text or current_crosswalk != base_crosswalk or current_implementation != base_implementation:
        if current_state == state_text and current_crosswalk == crosswalk and current_implementation == implementation:
            print("UI-14f56 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f56 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f56_compact_touch_rig_reorder_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
