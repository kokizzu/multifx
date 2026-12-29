#!/usr/bin/env python3
"""Record the verified compact effect-discovery and mapped-editor review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, replace_once, write_atomic
from record_ui14f48_local_source_output_play_checkpoint import VISUAL_ITEM as PREVIOUS_VISUAL_ITEM


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "c3051df978bab366ff3a050027cbba15d25faa52"
PARTIAL_CLOSEOUT_COMMIT = "318223ca99e3c3efe009ec4a89db84b425a4d448"
PREVIOUS_NAME = "Flagship compact local source/output/Play browser review — UI-14f48"
NAME = "Flagship compact effect discovery and mapped-editor review — UI-14f49"
NEXT_FEATURE = (
    "UI-14f50: review compact 320x700 mapped-effect numeric editing, Tab commit, Back to rig focus return, "
    "and continuous local Guitar-TECHS playback against the flagship editor crosswalk."
)
STATUS = (
    "At 320x700, six current-rig blocks use two columns so Category and Search remain visible below the sticky "
    "summary. Drive & fuzz plus treble booster shows one matching effect. Keyboard opens its mapped editor and "
    "Back to rig restores focus while the same local Guitar-TECHS source and Worklet continue."
)

DISCOVERY_EVIDENCE = (
    " UI-14f49 verifies effect discovery at 320×700: the six-block current-rig summary uses two columns, leaving "
    "Category and Search fully visible below its sticky region. Drive & fuzz plus `treble booster` shows the one "
    "matching result. The current-rig mapped editor opens inside the catalog; Back to rig returns focus to the same "
    "summary button and preserves both filters. Local Guitar-TECHS playback keeps the same source and Worklet with "
    "finite, non-silent 128-frame stereo blocks through bypass, re-enable, editor open, and return. Fresh editor and "
    "results captures were inspected, marked `-revied`, and removed with exact reviewed-scratch plan/apply; the "
    "empty output directory was separately removed. The workspace navigation remains horizontally scrollable at "
    "this width, as independently verified in UI-14f43; no document overflow is introduced."
)
EDITOR_EVIDENCE = (
    " UI-14f49 adds a compact 320×700 mapped-editor check to the chain flow: from the six-block rig summary, real "
    "Tab/Shift+Tab/Enter input opens the selected effect editor within the catalog; Enter on Back to rig restores "
    "visible focus to that same item and retains the category/search query. The current-rig summary is two columns "
    "so it no longer covers Category or Search. The same Guitar-TECHS source/Worklet continues through the handoff "
    "with finite, non-silent stereo blocks. The editor and filtered-results screenshots were inspected, marked "
    "`-revied`, and removed by exact reviewed-scratch plan/apply."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f49 reviews the filtered effect-discovery and mapped-editor handoff at 320×700. A two-column six-block "
    "sticky summary keeps Category and Search below the summary and inside the viewport; Drive & fuzz / `treble "
    "booster` leaves one visible matching result. Keyboard editor open/Back to rig preserves filters and restores "
    "focus to the same rig item while local Guitar-TECHS playback retains the same source/Worklet and finite, "
    "non-silent output. The workspace navigation remains horizontally scrollable at this width; UI-14f43 already "
    "checks keyboard traversal and visible focus for all five links. Fresh screenshots were inspected, marked "
    "`-revied`, and removed with exact reviewed-scratch plan/apply."
)
VISUAL_ITEM = (
    "- [x] UI-14f49: `make -s web-test-ui14f49-compact-discovery-review` passes in two captured states at "
    "320×700. The six-block rig summary wraps to two columns so Category and Search remain visible below it; "
    "Drive & fuzz / `treble booster` shows one matching result. Keyboard opens the mapped editor and Enter on "
    "Back to rig restores focus to the same summary item without losing filters. The same local Guitar-TECHS "
    "source/Worklet continues with finite, non-silent stereo blocks through enable, bypass, re-enable, editor "
    "open, and return. The editor and discovery screenshots were visually inspected, marked `-revied`, and "
    "removed using exact reviewed-scratch plan/apply; the empty output directory was also planned and removed. "
    "`web-js-check`, artifact 3/3, cleanup 6/6, and `git diff --check` pass. Implementation `c3051df978bab366ff3a050027cbba15d25faa52` "
    "and this closeout are published on upstream `main`. The nav remains horizontally scrollable at 320 px, with "
    "keyboard traversal/visible focus covered by UI-14f43. No DSP, defaults, or playback latency changed. "
    "Screen-reader, physical output/listening, and device timing remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser effect discovery, category/search, and mapped-editor review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md build-a-rig, chain-editing, and responsive-access rows; "
            "UI-14f15/f16/f31/f33 category, sticky summary, mapped editor, and focus-return evidence."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 with the existing local stereo Guitar-TECHS DI; "
            "browser output muted."
        ),
    },
    "feature": (
        "Verify compact category/search visibility, a filtered effect result, keyboard access to the mapped "
        "current-rig editor, Back-to-rig focus restoration, and continuous local guitar processing."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f49-compact-discovery-review` passes two captured HeadlessChrome states at "
            "320x700. It checks the filtered Treble Booster result, category/search visibility below the sticky "
            "rig summary, mapped editor selection, keyboard Back-to-rig focus restoration, retained filters, "
            "same-source/Worklet continuity, and finite non-silent 128-frame stereo blocks through effect "
            "enable/bypass/re-enable and editor open/close."
        ),
        "visual_review": (
            "The editor capture shows the two-column six-block summary and reachable Back to rig, Replace, and "
            "Bypass actions. The discovery capture shows Category and Search below the summary and the single "
            "filtered Treble Booster result. Both fresh captures were inspected, marked `-revied`, and removed "
            "through exact reviewed-scratch plan/apply; the empty output directory was separately removed."
        ),
        "repository_checks": (
            "`make -s web-js-check test-ui-review-artifact test-reviewed-scratch` passes; artifact and cleanup "
            "tests pass 3/3 and 6/6. `git diff --check` passes. The combined browser target runs the keyboard "
            "chain-first and filtered-results handoff checks at the same 320x700 viewport."
        ),
        "resources": (
            "The compact CSS change only changes the six-block summary from one to two columns below 360 px. "
            "No effect stage, DSP, default, callback work, buffer, processor memory, or playback latency changed."
        ),
        "publication": (
            "Implementation c3051df978bab366ff3a050027cbba15d25faa52 and this crosswalk/research closeout are "
            "published on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Complete the remaining browser/WASM flow reviews in UI-14 one flow at a time.",
        "Screen-reader behavior, physical output and human listening, and sustained device timing remain unverified.",
        "Keep the quiet-host gated SYN-05 and PitchEngine checks deferred; do not retry blocked requests.",
    ],
    "qualification": (
        "The browser fixture uses the existing local prerecorded Guitar-TECHS stereo DI and muted HeadlessChrome "
        "output. It verifies UI layout and software playback continuity, not human listening, screen-reader behavior, "
        "physical output, device timing, or full vendor UI parity. At 320 px the workspace navigation is "
        "horizontally scrollable; UI-14f43 separately verifies keyboard traversal and visible focus."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser effect discovery and mapped-editor review",
    "status": STATUS,
}


def append_table_evidence(text: str, row_start: str, evidence: str, label: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(row_start)]
    if len(matches) != 1:
        raise ValueError(f"expected one {label} row; found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f49" in line:
        raise ValueError(f"{label} already contains UI-14f49")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    body = body.rstrip()
    if not body.endswith("|"):
        raise ValueError(f"{label} row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk_rows(text: str) -> str:
    text = append_table_evidence(
        text,
        "| Build a rig and discover effects |",
        DISCOVERY_EVIDENCE,
        "effect-discovery flow",
    )
    text = append_table_evidence(
        text,
        "| Edit the chain and parameters |",
        EDITOR_EVIDENCE,
        "mapped-editor flow",
    )
    return append_table_evidence(
        text,
        "| Verify responsive and accessible interaction |",
        RESPONSIVE_EVIDENCE,
        "responsive-access flow",
    )


def update_crosswalk(text: str) -> str:
    text = update_crosswalk_rows(text)
    return replace_once(
        text,
        "\n" + PREVIOUS_VISUAL_ITEM,
        "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
        "visual checklist insertion after UI-14f48",
    )


def update_implementation(text: str) -> str:
    return replace_once(
        text,
        "\n" + PREVIOUS_VISUAL_ITEM,
        "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
        "visual checklist insertion after UI-14f48",
    )


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head not in (BASE_COMMIT, PARTIAL_CLOSEOUT_COMMIT) or \
            head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the UI-14f49 implementation or its recorded partial closeout")
    state_text = read_at(BASE_COMMIT, "research-state.json")
    crosswalk_text = read_at(BASE_COMMIT, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(BASE_COMMIT, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (513, 281, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(
        row.get("name") == NAME
        for key in ("completed_checkpoints", "active_goal_checkpoints")
        for row in state.get(key, [])
        if isinstance(row, dict)
    ):
        raise ValueError("UI-14f49 is already recorded in research-state")
    for row in (
        "| Build a rig and discover effects |",
        "| Edit the chain and parameters |",
        "| Verify responsive and accessible interaction |",
    ):
        if row not in crosswalk_text:
            raise ValueError(f"published flagship crosswalk is missing {row}")
    if "UI-14f49" in crosswalk_text or "UI-14f49" in implementation_text:
        raise ValueError("UI-14f49 is already present in a comparison checklist")
    if PREVIOUS_VISUAL_ITEM not in crosswalk_text:
        raise ValueError("published crosswalk does not contain the UI-14f48 visual item")
    if PREVIOUS_VISUAL_ITEM not in implementation_text:
        raise ValueError("implementation checklist does not contain the UI-14f48 visual item")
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
        " UI-14f49 verifies compact 320x700 effect discovery and mapped-editor handoff. The six-block current-rig "
        "summary uses two columns so category and search remain below the sticky summary; Drive & fuzz / treble "
        "booster shows one result. Keyboard opens the mapped editor and Back to rig restores focus to the same "
        "summary item with filters retained. The same local Guitar-TECHS source and Worklet continue through "
        "enable/bypass/re-enable and editor open/close with finite non-silent stereo blocks. The two fresh captures "
        "were inspected, marked -revied, and removed by exact plan/apply. No DSP/default/latency changed. The next "
        "compact review checks numeric parameter editing and Tab commit."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f49")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f50")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 514), ("active_goal_checkpoints", 282)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f49 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f49 record")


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
    if any(value not in crosswalk for value in (DISCOVERY_EVIDENCE, EDITOR_EVIDENCE, RESPONSIVE_EVIDENCE, VISUAL_ITEM)):
        raise ValueError("published flagship crosswalk is missing UI-14f49 evidence")
    if VISUAL_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f49")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f49 crosswalk and research checkpoint verified on synchronized main.")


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
    previous_crosswalk = update_crosswalk_rows(base_crosswalk)
    implementation = update_implementation(base_implementation)
    current_state = STATE_PATH.read_text(encoding="utf-8")
    current_crosswalk = CROSSWALK_PATH.read_text(encoding="utf-8")
    current_implementation = IMPLEMENTATION_PATH.read_text(encoding="utf-8")
    if action == "plan":
        print("UI-14f49 closeout: completed 513 -> 514; active goal 281 -> 282; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f49 plan")
        if current_crosswalk not in (base_crosswalk, previous_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f49 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f49 plan")
        print("UI-14f49 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current_state == state_text and current_crosswalk == previous_crosswalk and \
            current_implementation == implementation:
        write_atomic(CROSSWALK_PATH, crosswalk)
        print("Applied the missing UI-14f49 visual item to the existing guarded closeout.")
        return
    if current_state != base_state_text or current_crosswalk != base_crosswalk or \
            current_implementation != base_implementation:
        if current_state == state_text and current_crosswalk == crosswalk and \
                current_implementation == implementation:
            print("UI-14f49 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f49 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f49_compact_discovery_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
