#!/usr/bin/env python3
"""Record the verified compact keyboard workspace route review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, replace_once, write_atomic
from record_ui14f57_compact_keyboard_rig_reorder_checkpoint import VISUAL_ITEM as PREVIOUS_VISUAL_ITEM


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "f874cb25adf5f59835348fdd61996a0574412711"
PREVIOUS_NAME = "Flagship compact keyboard live-rig reorder review — UI-14f57"
NAME = "Flagship compact integrated workspace route review — UI-14f58"
NEXT_FEATURE = (
    "UI-14f: continue responsive/accessibility review against the flagship crosswalk; keep screen-reader, physical, "
    "listening, and device-timing gates open."
)
STATUS = (
    "At 320x700, keyboard navigation completes Source/Play → Rig → Presets → Scenes → Perform → Source using the "
    "same local stereo Guitar-TECHS source and AudioWorklet. Real Tab reaches all five workspace links, reveals the "
    "horizontally scrollable A–B link at scrollLeft 18, and keeps every focused link fully visible with a 2px focus "
    "outline. The page itself remains 320px wide; navigation links are at least 44px high and each destination "
    "heading lands below the sticky bar. Presets navigation "
    "opens its first workflow disclosure; Scenes displays eight named local slots; Perform shows all eight scene tiles "
    "and accessible Exit, Stop, and Panic mute controls. Each route step, Perform exit, and return to Source is "
    "followed by 16 finite, non-silent 128-frame stereo blocks without replacing the source or Worklet."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f58 reviews the complete integrated Source/Play → Rig → Presets → Scenes → Perform → Source route at "
    "320×700. The compact workspace bar intentionally scrolls horizontally: actual Chromium Tab reaches all five "
    "links, moves the A–B link into view at scrollLeft 18, and shows an unclipped 2px focus outline. Page scrollWidth "
    "remains 320px and route targets stay below the sticky bar. Presets opens its first workflow disclosure; the scene "
    "bank shows all eight named slots and Perform keeps its eight tiles, Exit, Stop, and Panic mute controls visible. "
    "Five fresh route captures were inspected, marked `-revied`, and removed through exact reviewed-scratch plan/apply."
)
VISUAL_ITEM = (
    "- [x] UI-14f58: `make -s web-test-ui14f58-compact-workspace-route-review` passes the complete 320×700 "
    "Source/Play → Rig → Presets → Scenes → Perform → Source route. Actual Chromium Tab traverses all five workspace "
    "links, revealing the horizontally scrolling A–B link at scrollLeft 18 with visible, unclipped focus; every link "
    "and route target remains usable and the document has no horizontal overflow. Presets opens its workflow "
    "disclosure; Scenes shows eight named slots; Perform shows all eight tiles, Exit, Stop and Panic mute. The same "
    "local stereo Guitar-TECHS source and Worklet continue throughout with 16 finite, non-silent 128-frame stereo "
    "blocks after every step. Five 320×700 screenshots (Source/Play 61,875 B SHA256 "
    "`42ddf76bc733ea1a8d3ad9945e187d2c7fd87a173ccbcf3eed5b1ba6a9223780`; Rig 48,887 B "
    "`3c001e0bd951ec8414403ac8036563ab10d069e54cc82d8aaabc9b2065850046`; Presets 58,226 B "
    "`d69056ff8cca361a6004dc9512126b490f619189de343cfb1501b648f46c014f`; Scenes 41,211 B "
    "`7979b41fa895d4f755f712affa1172d1b9f9477a68071c646c8d5eafe7b5ad29`; Perform 35,578 B "
    "`cc80880b297c23d2d9500e86e7f0ce12abb2cacd75a09c96906e5df93324f585`) were visually inspected, marked `-revied`, "
    "and removed using exact reviewed-scratch plan/apply; the empty directory was separately planned and removed. "
    "The noncompact route regression also passes. Headless browser output was muted; physical output/listening, "
    "screen-reader, and target-device checks remain open. No production DSP or latency changed."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser integrated workspace route review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md workspace navigation, Source/Play, Rig, Presets, Scenes/Perform, and "
            "responsive/accessibility crosswalk; existing UI-14f41 and UI-14f43 route evidence."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700, muted output, local stereo Guitar-TECHS DI fixture "
            "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav."
        ),
    },
    "feature": (
        "Review the full compact keyboard workspace route, actual horizontal-nav Tab reveal, visible focus, "
        "route-target viewport, Perform controls, and same-source local audio continuity."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f58-compact-workspace-route-review` passes in five fresh 320x700 browser runs. "
            "Each run loads local stereo Guitar-TECHS audio and uses real Chromium Enter/Tab events to traverse "
            "Source/Play, Rig, Presets, Scenes, Perform, exit, and return. Tab reaches the five workspace links; "
            "the A–B link scrolls into view at scrollLeft 18. Focus outlines are 2px and not clipped, navigation "
            "links are at least 44px high, route headings sit below sticky navigation, and document scrollWidth "
            "remains 320px. Each route checkpoint retains the exact source and Worklet and verifies 16 finite, "
            "non-silent 128-frame stereo blocks. The default noncompact `make -s web-test-workspace-route` regression "
            "also passes at 780x437. The initial compact attempt failed because the existing route assertion rejected "
            "the expected horizontally scrollable navigation; the test now explicitly requires and verifies that "
            "compact navigation behavior."
        ),
        "visual_review": (
            "Source/Play, Rig, Presets, Scenes, and Perform screenshots at 320x700 were inspected. The source and "
            "rig remain legible, the preset workflow is reachable below sticky navigation, all eight scene slots "
            "fit in two columns, and Perform displays all eight tiles plus Exit, Stop, and Panic mute. The nav's "
            "partially visible A–B link is intentionally horizontally scrollable and actual keyboard traversal "
            "reveals it with visible focus. All five screenshots were renamed with `-revied` and removed after "
            "exact size/SHA plan/apply; the empty output directory was separately removed."
        ),
        "repository_checks": (
            "The focused Make target runs `web-js-check`. `make -s web-test-workspace-route test-ui-review-artifact "
            "test-reviewed-scratch` passes; artifact and cleanup tests pass 3/3 and 6/6. `make -s test-docs "
            "research-verify`, `jq empty research-state.json`, the guarded checkpoint verifier, and `git diff --check` "
            "pass."
        ),
        "resources": (
            "Only the workspace-route browser self-test, its capture stages, and Make review targets changed. No "
            "production UI, DSP, effect state, callback work, memory, or audio latency changed; no effect-specific "
            "DSP percentage was measured."
        ),
        "publication": "The compact route review and closeout are published on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Physical keyboard, screen-reader behavior, output/listening, and target-device timing remain manual or device-gated.",
        "Keep quiet-host-gated SYN-05, PitchEngine, and other deferred checks closed; do not retry a rejected request.",
    ],
    "qualification": (
        "Browser output is muted; finite non-silent blocks show state and software continuity, not human listening, "
        "acoustic click-free switching, or physical-device behavior."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser integrated workspace route review",
    "status": STATUS,
}


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines)
               if line.startswith("| Verify responsive and accessible interaction |")]
    if len(matches) != 1:
        raise ValueError(f"expected one responsive/access row, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f58" in line:
        raise ValueError("responsive/access row already contains UI-14f58")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("responsive/access row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + RESPONSIVE_EVIDENCE + " |" + ending
    text = "".join(lines)
    return replace_once(
        text, "\n" + PREVIOUS_VISUAL_ITEM, "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
        "visual checklist insertion after UI-14f57",
    )


def update_implementation(text: str) -> str:
    return replace_once(
        text, "\n" + PREVIOUS_VISUAL_ITEM, "\n" + PREVIOUS_VISUAL_ITEM + "\n" + VISUAL_ITEM,
        "implementation checklist insertion after UI-14f57",
    )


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
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (522, 290, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f58 is already recorded in research-state")
    if "| Verify responsive and accessible interaction |" not in crosswalk_text:
        raise ValueError("published crosswalk is missing the responsive/accessibility row")
    if "UI-14f58" in crosswalk_text or "UI-14f58" in implementation_text:
        raise ValueError("UI-14f58 is already present in a comparison checklist")
    if PREVIOUS_VISUAL_ITEM not in crosswalk_text or PREVIOUS_VISUAL_ITEM not in implementation_text:
        raise ValueError("published comparison checklists do not contain UI-14f57")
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
        " UI-14f58 checks the 320x700 integrated Source/Play, Rig, Presets, Scenes, Perform, and return route. "
        "Real Tab reveals the compact horizontally scrollable navigation with visible focus, and the same local "
        "source/Worklet stays active through all route steps. Five fresh screenshots were inspected, marked `-revied`, "
        "and removed by exact plan/apply. No production UI or DSP changed."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f58")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f57")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 523), ("active_goal_checkpoints", 291)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f58 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f58 record")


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
    if RESPONSIVE_EVIDENCE not in crosswalk or VISUAL_ITEM not in crosswalk or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk/checklist is missing UI-14f58 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f58 crosswalk and research checkpoint verified on synchronized main.")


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
        print("UI-14f58 closeout: completed 522 -> 523; active goal 290 -> 291; preserve 19 independent items.")
        print(f"Next responsive/accessibility work: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f58 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f58 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f58 plan")
        print("UI-14f58 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if (current_state, current_crosswalk, current_implementation) != (
        base_state_text, base_crosswalk, base_implementation,
    ):
        if (current_state, current_crosswalk, current_implementation) == (state_text, crosswalk, implementation):
            print("UI-14f58 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f58 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f58_compact_workspace_route_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
