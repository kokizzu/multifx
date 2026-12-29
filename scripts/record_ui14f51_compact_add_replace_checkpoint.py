#!/usr/bin/env python3
"""Record the verified compact categorized Add/Replace browser review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, replace_once, write_atomic
from record_ui14f50_compact_numeric_checkpoint import VISUAL_ITEM as PREVIOUS_VISUAL_ITEM


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "7c577aa21800d325602bda73f7f74296a926d1a9"
PREVIOUS_NAME = "Flagship compact numeric-editor keyboard review — UI-14f50"
NAME = "Flagship compact categorized Add/Replace and cancellation review — UI-14f51"
NEXT_FEATURE = (
    "UI-14f52: review compact 320x700 successful Add and Keep/commit states after categorized effect selection, "
    "keyboard focus recovery, and local Guitar-TECHS playback."
)
STATUS = (
    "At 320x700, categorized Add and Replace browser paths pass. The keyboard Replace flow selects Transparent "
    "Overdrive in Drive, previews it, then cancels; the exact prior rig and focus return while the same local "
    "Guitar-TECHS source and Worklet continue with 185 captured blocks and zero silent or invalid blocks."
)

BUILD_EVIDENCE = (
    " UI-14f51 verifies the compact 320×700 categorized Add/Replace path: the normal browser regression covers "
    "Add and Replace, and the keyboard path replaces Studio Compressor with `Transparent Overdrive · Drive`. "
    "Preview then Cancel restores the exact active rig and focus to the prior block; the same local Guitar-TECHS "
    "source and Worklet remain active. The reviewed keyboard capture reports 185 blocks and zero silent or invalid "
    "blocks. Its screenshot was inspected, marked `-revied`, and removed with exact reviewed-scratch plan/apply."
)
CHAIN_EVIDENCE = (
    " UI-14f51 adds a 320×700 keyboard review of the categorized replacement path: search narrows the grouped "
    "selector to Transparent Overdrive in Drive, Preview switches the selected block, and Cancel restores the exact "
    "prior rig and focus. Both paired transitions remain 256 frames; the same Guitar-TECHS source/Worklet continues "
    "through 185 captured blocks with no silent or invalid block."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f51 checks the categorized Add/Replace controls at 320×700. Search, grouped effect selector, Preview, "
    "and Keep/Cancel controls are at least 44 px high, fit inside the panel, and produce no page overflow. Real "
    "keyboard focus stays visible through search, selection, preview, Cancel, and return to the original active-rig "
    "item. The same local Guitar-TECHS source/Worklet continues with zero silent or invalid blocks in 185 captures. "
    "One screenshot was inspected, marked `-revied`, and removed with exact plan/apply; physical keyboard and "
    "screen-reader behavior remain unverified."
)
VISUAL_ITEM = (
    "- [x] UI-14f51: `make -s web-test-ui14f51-compact-add-replace-review` passes at 320×700. The normal "
    "categorized flow covers Add and Replace; the keyboard flow finds Transparent Overdrive in Drive, previews the "
    "replacement, then cancels and restores the exact rig plus focus to the prior block. The same local Guitar-TECHS "
    "source/Worklet stays active; 185 captured blocks have zero silent or invalid blocks and both paired transitions "
    "remain 256 frames. Search, selector, Preview, and Keep/Cancel controls are 44 px tall, fit inside the panel, "
    "and do not overflow. The fresh screenshot was visually inspected, marked `-revied`, and removed through exact "
    "reviewed-scratch plan/apply; the empty output directory was separately removed. `web-js-check`, artifact 3/3, "
    "cleanup 6/6, and `git diff --check` pass. The review target is published in "
    "`7c577aa21800d325602bda73f7f74296a926d1a9`; this closeout is published on upstream `main`. No production UI, "
    "DSP, defaults, processor state, memory, or playback latency changed. Physical keyboard, screen-reader, "
    "output/listening, and device timing remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser categorized Add/Replace and cancellation review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md build-rig, chain-editing, and responsive-access rows; UI-14f37 "
            "categorized Add/Replace keyboard evidence and UI-14f49/f50 compact discovery/editor evidence."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 with the existing local stereo Guitar-TECHS DI; browser output muted."
        ),
    },
    "feature": (
        "Verify compact categorized Add/Replace, keyboard effect selection, live replacement preview cancellation, "
        "focus restoration, and uninterrupted local guitar processing."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f51-compact-add-replace-review` passes its normal Add/Replace regression and "
            "keyboard replacement review at 320x700. Keyboard search finds only Transparent Overdrive in Drive; "
            "ArrowDown selects it, Preview changes both paired blocks with a 256-frame transition, and Tab/Enter on "
            "Cancel restores the exact original enabled rig and focus to its original block. The same source and "
            "Worklet stay active; 185 captured blocks have zero silent or invalid blocks. Controls are 44 px high, "
            "inside the panel, and the page does not overflow."
        ),
        "visual_review": (
            "The 320x700 capture shows the categorized replacement selector, search, selected effect, Preview, and "
            "the announced cancellation state. The screenshot was inspected, marked `-revied`, and removed through "
            "exact reviewed-scratch plan/apply; the empty output directory was separately planned and removed."
        ),
        "repository_checks": (
            "The focused Make target includes `web-js-check`; HeadlessChrome Add/Replace and keyboard Cancel checks "
            "pass. `make -s test-ui-review-artifact test-reviewed-scratch` passes (3/3 and 6/6), and `git diff --check` passes."
        ),
        "resources": (
            "This adds a browser review target and documentation only. No production UI, effect algorithm/default, "
            "processor state, callback work, audio buffer, memory use, or playback latency changed."
        ),
        "publication": (
            "Compact Add/Replace review target `7c577aa21800d325602bda73f7f74296a926d1a9` and its crosswalk/research "
            "closeout are published on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Complete the remaining browser/WASM flow reviews in UI-14 one flow at a time.",
        "Physical keyboard/screen-reader behavior, output/listening, and sustained device timing remain unverified.",
        "Keep the quiet-host gated SYN-05 and PitchEngine checks deferred; do not retry blocked requests.",
    ],
    "qualification": (
        "The review verifies browser interaction and software audio continuity with the existing local prerecorded "
        "Guitar-TECHS stereo DI. HeadlessChrome output is muted; this does not verify acoustic output, physical "
        "controllers, screen readers, target-device timing, or full vendor UI parity."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser categorized Add/Replace and cancellation review",
    "status": STATUS,
}


def append_table_evidence(text: str, row_start: str, evidence: str, label: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(row_start)]
    if len(matches) != 1:
        raise ValueError(f"expected one {label} row; found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f51" in line:
        raise ValueError(f"{label} already contains UI-14f51")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    body = body.rstrip()
    if not body.endswith("|"):
        raise ValueError(f"{label} row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_table_evidence(
        text,
        "| Build a rig and discover effects |",
        BUILD_EVIDENCE,
        "categorized Add/Replace flow",
    )
    text = append_table_evidence(
        text,
        "| Edit the chain and parameters |",
        CHAIN_EVIDENCE,
        "chain-edit flow",
    )
    text = append_table_evidence(
        text,
        "| Verify responsive and accessible interaction |",
        RESPONSIVE_EVIDENCE,
        "responsive-access flow",
    )
    return replace_once(
        text,
        "\n" + PREVIOUS_VISUAL_ITEM,
        "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
        "visual checklist insertion after UI-14f50",
    )


def update_implementation(text: str) -> str:
    return replace_once(
        text,
        "\n" + PREVIOUS_VISUAL_ITEM,
        "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
        "visual checklist insertion after UI-14f50",
    )


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the published UI-14f51 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (515, 283, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(
        row.get("name") == NAME
        for key in ("completed_checkpoints", "active_goal_checkpoints")
        for row in state.get(key, [])
        if isinstance(row, dict)
    ):
        raise ValueError("UI-14f51 is already recorded in research-state")
    for row in (
        "| Build a rig and discover effects |",
        "| Edit the chain and parameters |",
        "| Verify responsive and accessible interaction |",
    ):
        if row not in crosswalk_text:
            raise ValueError(f"published flagship crosswalk is missing {row}")
    if "UI-14f51" in crosswalk_text or "UI-14f51" in implementation_text:
        raise ValueError("UI-14f51 is already present in a comparison checklist")
    if PREVIOUS_VISUAL_ITEM not in crosswalk_text or PREVIOUS_VISUAL_ITEM not in implementation_text:
        raise ValueError("published comparison checklists do not contain the UI-14f50 visual item")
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
        " UI-14f51 reviews the compact 320x700 categorized Add/Replace path. The normal regression covers Add and "
        "Replace; keyboard replacement of Studio Compressor with Transparent Overdrive (Drive), Preview, and Cancel "
        "restores the exact rig and prior-block focus. The same local Guitar-TECHS source and Worklet continue through "
        "185 captured blocks with zero silent or invalid blocks, and both paired transitions remain 256 frames. "
        "The next compact review checks successful Add and Keep/commit states."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in (
        "previous_checkpoint_commit",
        "previous_checkpoint",
        "current_checkpoint",
        "latest_audit",
        "continuation_cursor",
        "updated",
    ):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("format-preserving research-state output differs from planned state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f51")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f52")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 516), ("active_goal_checkpoints", 284)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f51 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f51 record")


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
    if any(value not in crosswalk for value in (BUILD_EVIDENCE, CHAIN_EVIDENCE, RESPONSIVE_EVIDENCE, VISUAL_ITEM)):
        raise ValueError("published flagship crosswalk is missing UI-14f51 evidence")
    if VISUAL_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f51")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f51 crosswalk and research checkpoint verified on synchronized main.")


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
        print("UI-14f51 closeout: completed 515 -> 516; active goal 283 -> 284; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f51 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f51 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f51 plan")
        print("UI-14f51 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current_state != base_state_text or current_crosswalk != base_crosswalk or \
            current_implementation != base_implementation:
        if current_state == state_text and current_crosswalk == crosswalk and \
                current_implementation == implementation:
            print("UI-14f51 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f51 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f51_compact_add_replace_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
