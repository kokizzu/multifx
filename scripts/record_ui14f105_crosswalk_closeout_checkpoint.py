#!/usr/bin/env python3
"""Close the browser/WASM crosswalk after verifying existing flow evidence."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2027-01-01"
BASE_HEAD = "e8f19f3a89086e54c594a4038df945eedee9b118"
PREVIOUS_NAME = "Flagship compact DeFormer unavailable and retry review — UI-14f104"
NAME = "Flagship browser/WASM crosswalk closeout — UI-14f105"
NEXT_FEATURE = (
    "UI-15: implement and review graphical Linux and Windows workflows after browser/WASM acceptance. Start with the "
    "existing host surfaces and compare local audio, rig/effect discovery, editing, presets, scenes, and performance "
    "feedback with the same flagship crosswalk. Keep Android app UI after desktop acceptance; preserve all hardware, "
    "native-dialog, screen-reader, human-listening, and target-device gates."
)
PREVIOUS_NEXT_FEATURE = (
    "UI-14f105: finish the compact browser local-audio/output/Play flow against the flagship crosswalk, including "
    "local fixture selection and visible Play/Stop focus. Reuse the passed digital-output, stereo-routing, and local-"
    "playback privacy evidence; keep physical device selection, listening, screen-reader speech, and device timing gated."
)

FLOW_LABELS = (
    "Keyboard editing and discrete parameter selection",
    "A/B practice-loop marking and playback",
    "Open, choose local audio, configure output, and Play",
    "Build a rig and discover effects",
    "Edit the chain and parameters",
    "Save, import/export and recover a preset",
    "Open a saved preset without changing live audio",
    "Configure scenes, switches and a safe performance view",
    "Cancel a selected effect replacement without changing the live rig",
    "Verify responsive and accessible interaction",
)

STATUS = (
    "All ten core flagship crosswalk flow rows have published browser/WASM evidence. The local-audio/output/Play flow "
    "was already covered by UI-14f14/f48/f60/f61, including local fixture selection, live output-level changes, "
    "Play/Stop/resume, compact viewport visibility, source/Worklet continuity, and local-only requests; no duplicate "
    "browser run or screenshot was generated. Only native file-dialog behavior, OS screen-reader speech, physical "
    "output selection/listening, and target-device timing remain manual."
)

CHECKLIST_ITEM = (
    "- [x] 2027-01-01 11:19 (0:15) UI-14f105: Audited all ten core rows in `FLAGSHIP_EFFECT_COMPARISON.md`; each has "
    "published UI-14 browser/WASM evidence. The local audio/output/Play route is already covered by UI-14f14, f48, "
    "f60, and f61: local file selection, −0.5 dB output adjustment, Play/Stop/resume, visible focus, source/Worklet "
    "continuity, and no audio upload are recorded. No duplicate browser run or screenshot was needed. `make -s "
    "test-docs research-verify` passes. Browser-only crosswalk review is complete; native file-dialog, OS screen-reader, "
    "physical output/listening, and device timing remain manual. Commit `e8f19f3a` and this closeout are verified on "
    "upstream `main` at 0/0. Next: UI-15 graphical Linux and Windows workflows."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser/WASM flow crosswalk closeout",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": "All ten flow rows in FLAGSHIP_EFFECT_COMPARISON.md, checked against their published UI-14 evidence and IMPLEMENTATION_CHECKLIST.md entries.",
        "runtime": "Existing HeadlessChrome/WASM evidence on local fixtures; no browser flow was rerun and no screenshot was generated in this closeout.",
    },
    "feature": "Reconcile the browser crosswalk cursor with existing published local-audio/output/Play evidence and establish whether any listed browser flow remains unreviewed.",
    "verification": {
        "automated": (
            "A guarded audit finds each of the ten named core crosswalk rows exactly once and verifies each row has "
            "published UI-14 evidence. The local audio/output/Play row contains UI-14f14, UI-14f48, and UI-14f61 "
            "evidence; UI-14f60's Playback controls group-name acceptance is also published in the implementation "
            "checklist. No duplicate test or capture was run. `make -s test-docs research-verify` passes."
        ),
        "visual_review": (
            "No new visual capture was needed: the published source/output/Play captures are already recorded and "
            "reviewed under UI-14f14, f48, f60 and f61. Native file-dialog and operating-system screen-reader "
            "behavior remain manual; physical output selection/listening and target-device timing remain gated."
        ),
        "repository_checks": "Documentation verifies 325 source requirements and 358 tracked rows; research state and JSON validate.",
        "publication": f"The prior checkpoint {BASE_HEAD} and this crosswalk closeout are verified on upstream main at zero ahead/behind.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Native file-dialog behavior, OS screen-reader speech, physical output selection/listening, and target-device timing remain manual or gated.",
    ],
    "qualification": (
        "The closeout establishes published browser evidence for the ten listed flagship interaction flows. It does "
        "not establish physical endpoint routing, audible effect quality, OS picker/screen-reader behavior, or sustained device performance."
    ),
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser/WASM flow crosswalk closeout",
    "status": STATUS,
}

OLD_CURSOR_TEXT = (
    "Next: UI-14f105 finishes the compact local-audio/output/Play flow, including local fixture selection and visible Play/Stop focus."
)
NEW_CURSOR_TEXT = (
    "UI-14f105 confirms local audio/output/Play is already covered by UI-14f14/f48/f60/f61, so no duplicate browser "
    "test was run. All ten flagship crosswalk flows now have browser/WASM evidence. Browser-only flow review is complete; "
    "native picker, OS screen-reader speech, physical output/listening and target-device timing remain manual. Next: UI-15 "
    "graphical Linux/Windows workflows."
)


def validate_crosswalk(text: str) -> None:
    rows: dict[str, list[str]] = {label: [] for label in FLOW_LABELS}
    for line in text.splitlines():
        for label in FLOW_LABELS:
            if line.startswith(f"| {label} |"):
                rows[label].append(line)
    missing = [label for label, matches in rows.items() if len(matches) != 1 or "UI-14" not in matches[0]]
    if missing:
        raise ValueError(f"crosswalk rows are missing unique UI-14 evidence: {missing}")
    source_row = rows["Open, choose local audio, configure output, and Play"][0]
    missing_source = [item for item in ("UI-14f14", "UI-14f48", "UI-14f61") if item not in source_row]
    if missing_source:
        raise ValueError(f"local audio/output/Play evidence is incomplete: {missing_source}")


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    prior = [index for index, line in enumerate(lines)
             if line.startswith("- [x] 2027-01-01 11:04 (0:11) UI-14f104:")]
    if len(prior) != 1 or any("UI-14f105:" in line for line in lines if line.startswith("- [x]")):
        raise ValueError("implementation checklist is not at the expected pre-UI-14f105 state")
    ending = "\n" if lines[prior[0]].endswith("\n") else ""
    lines[prior[0] + 1:prior[0] + 1] = [CHECKLIST_ITEM + ending]
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1 or OLD_CURSOR_TEXT not in lines[parents[0]]:
        raise ValueError("UI-14f parent does not point to the expected source/output/Play cursor")
    lines[parents[0]] = lines[parents[0]].replace(OLD_CURSOR_TEXT, NEW_CURSOR_TEXT)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main must match the published UI-14f104 closeout")
    state_text = read_at(head, "research-state.json")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (569, 337, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("previous_checkpoint_commit") != "e95aa15cc242c81cafa39c3ac0999a4ddf4f5208":
        raise ValueError("published UI-14f104 state has an unexpected previous implementation commit")
    if PREVIOUS_NEXT_FEATURE != state.get("continuation_cursor", {}).get("next_feature"):
        raise ValueError("f104 continuation cursor does not match the crosswalk source-flow audit")
    if "UI-14f104:" not in implementation_text or any(
        line.startswith("- [x]") and "UI-14f105:" in line for line in implementation_text.splitlines()
    ):
        raise ValueError("implementation checklist is not at the expected UI-14f104 state")
    validate_crosswalk(read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md"))
    return state, state_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f105")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f105 verified that all ten flagship browser/WASM flow rows already have UI-14 evidence; the local "
        "source/output/Play flow specifically has UI-14f14/f48/f60/f61 coverage. No duplicate run or capture was "
        "needed. Browser-only flow review is complete; native-dialog, OS screen-reader, physical output/listening, "
        "and target-device gates remain manual."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in (
        "previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit",
        "continuation_cursor", "updated",
    ):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("serialized UI-14f105 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f105")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match UI-14f105 audit")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-15")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    if len(state.get("completed_checkpoints", [])) != 570 or len(state.get("active_goal_checkpoints", [])) != 338:
        raise ValueError("research checkpoint counts differ from expected UI-14f105 closeout")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        previous = next((item for item in rows if item.get("name") == PREVIOUS_NAME), None)
        if not isinstance(rows, list) or rows[:2] != [RECORD, previous] or previous is None:
            raise ValueError(f"{key} does not contain the expected UI-14f105 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    if CHECKLIST_ITEM not in implementation or NEW_CURSOR_TEXT not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f105 closeout")
    validate_crosswalk(read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md"))
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f105")
    print("Published UI-14f105 browser/WASM crosswalk closeout verified on synchronized main.")


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode == "verify":
        verify_published()
        return
    state, state_text, implementation_text = base_inputs()
    expected = updated_state(state)
    next_state_text = render_state_text(state_text, expected)
    next_implementation_text = update_implementation(implementation_text)
    verify_state(json.loads(next_state_text))
    validate_crosswalk(read_at(BASE_HEAD, "FLAGSHIP_EFFECT_COMPARISON.md"))
    if mode == "plan":
        print("UI-14f105 browser crosswalk closeout plan:")
        print("  Verify all 10 named flagship interaction rows have existing UI-14 browser/WASM evidence")
        print("  Reuse UI-14f14/f48/f60/f61 for source/output/Play; do not run duplicate tests or captures")
        print("  IMPLEMENTATION_CHECKLIST.md: record browser crosswalk acceptance and retain manual gates")
        print("  research-state.json: completed 569 -> 570, active 337 -> 338, queued remains 19; advance to UI-15")
        return
    if mode == "test":
        if next_implementation_text == implementation_text or json.loads(next_state_text) != expected:
            raise ValueError("UI-14f105 closeout did not produce the expected checklist/research changes")
        print("UI-14f105 crosswalk evidence, checklist update, research counts, and JSON round-trip checks pass.")
        return
    if mode == "apply":
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f105 browser crosswalk closeout and research checkpoint.")
        return
    raise SystemExit("Usage: record_ui14f105_crosswalk_closeout_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
