#!/usr/bin/env python3
"""Record the verified Perform scene-switch accessibility review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_HEAD = "d10f4de6acd76e30c435137a00b82e108189cbb0"
PREVIOUS_IMPL = "eaf0a373f76bcf6ac6d5e2d7115cd49abd97b4e8"
PREVIOUS_NAME = "Flagship active-chain Mono Synth step-bank accessibility and live-edit review — UI-14f94"
NAME = "Flagship active-chain Perform scene-switch accessibility review — UI-14f95"
NEXT_FEATURE = (
    "UI-14f96: continue the next unreviewed browser/WASM flow against the flagship crosswalk, one flow at a time, "
    "with fresh visual and behavior evidence; keep quiet-host and physical-device gates closed."
)
STATUS = (
    "At 320x700 and 800x900, Chromium exposes a named Performance dialog and named eight-slot scene group, "
    "labelled Clean/Lead switches, and disabled empty slots. Keyboard Enter recalls Clean; the button name says "
    "Last recalled Clean, the DOM current state is true, and a polite status reports the loaded scene. The existing "
    "scene-keyboard test verifies local Guitar-TECHS Play, Clean/Lead recall, Stop, and 16 adjacent finite, "
    "non-silent 128-frame blocks after each live scene transition."
)
PUBLICATION = (
    f"Implementation/test commit {BASE_HEAD} and this crosswalk/research closeout are published on upstream main."
)
CROSSWALK_EVIDENCE = (
    " UI-14f95 verifies the Perform scene-switch accessibility flow in Chromium at 320x700 and 800x900. The "
    "accessibility tree exposes a named `Performance · edits locked` dialog and `Effect scenes · eight local slots` "
    "group, named Clean/Lead buttons, and a disabled Empty slot. Enter recalls Clean; its DOM `aria-current` is "
    "true and its accessible name includes `Last recalled Clean`, while the polite status reads `Loaded Clean · "
    "256-frame effect fades.` Chromium does not expose a separate current-state AX property for these buttons, so "
    "the visible/accessible last-recalled label and live status provide the state feedback. Phone layout uses two "
    "columns with 91px-high switches; tablet layout uses four columns. Both dialogs and banks fit without horizontal "
    "overflow, with visible keyboard focus. The existing scene-keyboard test exercises local Guitar-TECHS Play, "
    "Clean/Lead recall, Stop, and 16 adjacent finite, non-silent 128-frame blocks after each live scene transition; "
    "the screenshot is captured after the test stops playback. Captures were inspected, marked `-revied`, and "
    "removed through exact reviewed-scratch plan/apply: 38,579 B SHA256 "
    "`caf40869f34aacb9776f17bbc820270205b88228470f4853d28ff296bf352a6a`; 54,917 B SHA256 "
    "`fe42323854e51f0b403be4bf2eecf9391f033de483c0e4b56a7c2c94ca251760`. OS screen-reader speech, physical "
    "footswitches, hardware output/listening, and target-device timing remain open."
)
CHECKLIST_ITEM = (
    "- [x] 2026-12-30 20:18 (0:11) UI-14f95: `make -s web-test-ui14f95-perform-switch-accessibility-review` "
    "passes at 320x700 and 800x900. Chromium exposes the named Perform dialog and eight-slot group, Clean/Lead "
    "button names, and disabled Empty slots. Keyboard Enter recalls Clean; its name says `Last recalled Clean`, "
    "DOM `aria-current` is true, and the polite status reports `Loaded Clean`. The existing scene-keyboard test "
    "verified local Guitar-TECHS Play/recall/Stop and finite, non-silent blocks through both scene transitions. "
    "Both screenshots were visually reviewed, marked `-revied`, and removed by exact plan/apply; sizes and hashes "
    "are in the crosswalk. `make -s web-js-check test-ui-review-artifact test-reviewed-scratch`, docs, research, "
    "JSON and diff checks pass. Implementation/test commit `d10f4de6acd76e30c435137a00b82e108189cbb0` and this "
    "closeout are verified on upstream main at 0/0. The AX tree does not expose a separate `aria-current` "
    "property; last-recalled text and live status provide state feedback. OS screen-reader speech, physical "
    "footswitches, hardware output/listening, and target-device timing remain open."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Perform scene-switch accessibility review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md scene/switch/performance crosswalk; UI-14f95 checks Perform dialog, "
            "scene switch names/current feedback, disabled empty slots, keyboard recall, and phone/tablet layout."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 and 800x900 with muted browser output and repository-local "
            "prerecorded Guitar-TECHS stereo DI through the browser audio path."
        ),
    },
    "feature": (
        "Verify accessible Perform and scene-switch names, current-scene feedback, disabled empty slots, keyboard "
        "recall, live-region status, responsive layout, and the existing same-source Play/recall/Stop scenario."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f95-perform-switch-accessibility-review passes at 320x700 and 800x900. "
            "Chromium reports a named dialog and scene group; the Clean button name includes Last recalled Clean, "
            "the Lead button has its own name, and an Empty button is disabled. Keyboard Enter recalls Clean, "
            "DOM aria-current becomes true, and the polite status updates. The existing scene-keyboard test "
            "checks local Guitar-TECHS Play and non-silent finite 128-frame blocks after live Clean/Lead recalls."
        ),
        "visual_review": (
            "At 320x700, the two-column scene bank uses 91px-high switches and remains inside the modal; at "
            "800x900 the bank uses four columns. Both viewports pass bounds and no-horizontal-overflow checks, "
            "with visible keyboard focus. Captures were inspected, marked `-revied`, then removed through exact "
            "reviewed-scratch plan/apply: 38,579 B SHA256 caf40869f34aacb9776f17bbc820270205b88228470f4853d28ff296bf352a6a; "
            "54,917 B SHA256 fe42323854e51f0b403be4bf2eecf9391f033de483c0e4b56a7c2c94ca251760."
        ),
        "resources": (
            "This browser review changes no DSP, effect state, audio buffers, callback work, memory use, or playback "
            "latency. Existing whole-chain audio checks do not estimate per-effect or target-device DSP use."
        ),
        "repository_checks": (
            "The focused two-viewport browser test passes. web-js-check, UI review artifact tests (3/3), "
            "reviewed-scratch tests (10/10), test-docs, research-verify, JSON parsing, and git diff checks pass "
            "for this closeout."
        ),
        "publication": PUBLICATION,
    },
    "remaining": [
        NEXT_FEATURE,
        "OS screen-reader speech, physical footswitch behavior, hardware output/listening, and target-device timing remain manual or gated.",
    ],
    "qualification": (
        "This is Chromium accessibility-tree, keyboard, and responsive browser evidence. Chromium did not expose "
        "a distinct current-state AX property for the scene buttons; their accessible Last recalled label and the "
        "polite status provide state feedback. This does not establish OS screen-reader speech, physical "
        "footswitch behavior, hardware output/listening, flagship hardware/UI parity, or target-device timing."
    ),
    "implementation_commit": BASE_HEAD,
    "status": STATUS,
}
CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": RECORD["category"],
    "status": STATUS,
}


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise ValueError(f"expected one {label}, found {count}")
    return text.replace(old, new, 1)


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines)
               if line.startswith("| Configure scenes, switches and a safe performance view |")]
    if len(matches) != 1:
        raise ValueError(f"expected one scene/Perform crosswalk row, found {len(matches)}")
    line = lines[matches[0]]
    if "UI-14f63" not in line or "UI-14f95" in line:
        raise ValueError("scene/Perform crosswalk is not at its expected pre-UI-14f95 state")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    lines[matches[0]] = body.rstrip()[:-1].rstrip() + CROSSWALK_EVIDENCE + " |" + ending
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    prior = [index for index, line in enumerate(lines)
             if line.startswith("- [x] 2026-12-30 19:47 (0:09) UI-14f94:")]
    if len(prior) != 1 or any("UI-14f95:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected UI-14f94 state")
    ending = "\n" if lines[prior[0]].endswith("\n") else ""
    lines.insert(prior[0] + 1, CHECKLIST_ITEM + ending)
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent item, found {len(parents)}")
    old = "Next: UI-14f95 continues the next unreviewed browser/WASM flow against the flagship crosswalk."
    new = "UI-14f95 verifies Perform scene-switch names, state feedback, disabled slots and keyboard recall. Next: UI-14f96 continues the next unreviewed browser/WASM flow against the flagship crosswalk."
    if old not in lines[parents[0]]:
        raise ValueError("UI-14f parent checklist does not point to UI-14f95")
    lines[parents[0]] = lines[parents[0]].replace(old, new)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main must match the published UI-14f95 implementation")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (559, 327, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("latest_audit", {}).get("implementation_commit") != PREVIOUS_IMPL:
        raise ValueError("UI-14f94 latest-audit implementation commit differs from expected source")
    if "UI-14f94" not in crosswalk_text or "UI-14f95" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f94 state")
    if "UI-14f94:" not in implementation_text or any(
        line.startswith("- [x]") and "UI-14f95" in line for line in implementation_text.splitlines()
    ):
        raise ValueError("published implementation checklist is not at the expected UI-14f94 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict) or rows[0].get("name") != PREVIOUS_NAME:
            raise ValueError(f"{key} is not headed by UI-14f94")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f95 verifies a named Perform dialog and eight-slot group, named scene buttons, disabled empty "
        "slots, Clean current feedback, keyboard recall, responsive phone/tablet bounds, and the existing local "
        "Guitar-TECHS Play/recall/Stop scenario. Chromium exposes last-recalled text and a polite status but no "
        "separate current-state AX property."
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
        raise ValueError("serialized UI-14f95 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f95")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match published UI-14f95 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f96")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 560), ("active_goal_checkpoints", 328)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f95 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if CROSSWALK_EVIDENCE not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md"):
        raise ValueError("published crosswalk is missing UI-14f95 evidence")
    if CHECKLIST_ITEM not in read_at(head, "IMPLEMENTATION_CHECKLIST.md"):
        raise ValueError("published implementation checklist is missing UI-14f95 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f95 Perform accessibility review verified on main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_HEAD:
        verify_published()
        print("Published UI-14f95 closeout test is idempotent.")
        return
    base, base_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = update_crosswalk(crosswalk_text)
    implementation = update_implementation(implementation_text)
    if action == "plan":
        print("UI-14f95 closeout: completed 559 -> 560; active goal 327 -> 328; preserve 19 independent items.")
        print(f"Implementation source: {BASE_HEAD}")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    current = (
        STATE_PATH.read_text(encoding="utf-8"), CROSSWALK_PATH.read_text(encoding="utf-8"),
        IMPLEMENTATION_PATH.read_text(encoding="utf-8"),
    )
    planned = (state_text, crosswalk, implementation)
    published = (base_text, crosswalk_text, implementation_text)
    if action == "test":
        verify_state(expected)
        if current not in (published, planned):
            raise ValueError("a source document changed outside the guarded UI-14f95 plan")
        print("UI-14f95 crosswalk, checklist, state round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f95 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f95 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (IndexError, ValueError) as error:
        print(f"UI-14f95 checkpoint rejected: {error}", file=sys.stderr)
        raise SystemExit(2)
