#!/usr/bin/env python3
"""Record the verified Mono Guitar Synth page-selector accessibility review."""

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
BASE_HEAD = "283eae27ee99f59067b77e7b037d04d18c771ec3"
PREVIOUS_IMPL = "d10f4de6acd76e30c435137a00b82e108189cbb0"
PREVIOUS_NAME = "Flagship active-chain Perform scene-switch accessibility review — UI-14f95"
NAME = "Flagship Mono Guitar Synth page-selector accessibility review — UI-14f96"
NEXT_FEATURE = (
    "UI-14f97: continue the next unreviewed browser/WASM flow against the flagship crosswalk, one flow at a time, "
    "with fresh visual and behavior evidence; keep quiet-host and physical-device gates closed."
)
STATUS = (
    "At 320x700 and 800x900, Chromium exposes a named Synth settings group and named Voice, Track, Arp, and Steps "
    "buttons with one-hot pressed state. Six trusted keyboard activations traverse Track, Arp, Steps, Arp, Track, "
    "and Voice; each selected button matches its visible panel, focus returns to Voice, and local Guitar-TECHS Play "
    "remains active. All four page controls are 44px high and fit without horizontal overflow."
)
PUBLICATION = (
    f"Implementation/test commit {BASE_HEAD} and this crosswalk/research closeout are published on upstream main."
)
CROSSWALK_EVIDENCE = (
    " UI-14f96 verifies the Mono Guitar Synth Voice/Track/Arp/Steps selector in Chromium at 320x700 and 800x900. "
    "The named Synth settings group exposes four named buttons and their pressed states. Six trusted keyboard "
    "activations traverse Track → Arp → Steps → Arp → Track → Voice; every one-hot pressed state matches the "
    "visible panel and Voice ends selected with visible focus. All four controls are 44px high, the group stays "
    "below sticky navigation and within both viewports, and the document has no horizontal overflow. The existing "
    "local Guitar-TECHS browser/WASM Play remains active. The visible Block DSP reading is coarse whole-block "
    "browser-host telemetry (3.906% average, 37.500% peak, 998.7 KiB reported state), not isolated Mono Synth DSP "
    "or a device estimate. Captures were inspected, marked `-revied`, and removed by exact reviewed-scratch "
    "plan/apply: 47,909 B SHA256 `ac36ca5091ff60d6bd8260957b1f976cf9391a0c593202155271f353bcef62e5`; "
    "76,459 B SHA256 `f0bedf2a28415fbb65a7929b23d4440522adcc33bdaf37c37f31771e6171a0ec`."
)
CHECKLIST_ITEM = (
    "- [x] 2026-12-30 21:00 (0:29) UI-14f96: `make -s web-test-ui14f96-monosynth-page-accessibility-review` "
    "passes at 320x700 and 800x900. Chromium exposes the named Synth settings group and Voice/Track/Arp/Steps "
    "buttons with pressed state. Six trusted keyboard activations traverse Track → Arp → Steps → Arp → Track → "
    "Voice; each pressed state matches its visible panel, focus returns to Voice, and local Guitar-TECHS Play "
    "remains active. All four buttons are 44px high and both layouts fit without horizontal overflow. Fresh captures "
    "were inspected, marked `-revied`, and removed by exact plan/apply; sizes and hashes are in the crosswalk. "
    "Both captures show the coarse whole-block meter at 3.906% average / 37.500% peak and 998.7 KiB; these are "
    "browser-host whole-block values, not isolated effect or device DSP measurements. `web-js-check`, artifact "
    "tests (3/3), scratch tests (10/10), docs, research, JSON and diff checks pass. Implementation/test commit "
    "`283eae27ee99f59067b77e7b037d04d18c771ec3` and this closeout are verified on upstream main at 0/0. No "
    "production UI or DSP changed. OS screen-reader speech and physical-device acceptance remain open."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship Mono Guitar Synth page-selector accessibility review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-editing and responsive/accessibility rows; UI-14f77–f80 "
            "review page keyboard routes and UI-14f92–f95 review adjacent parameter and switch semantics."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 and 800x900 with muted output and the repository-local "
            "prerecorded Guitar-TECHS DI browser/WASM flow."
        ),
    },
    "feature": (
        "Verify page-selector names, one-hot pressed state, panel visibility, trusted forward/reverse keyboard "
        "activation, visible focus, and responsive bounds while local Guitar-TECHS Play remains active."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f96-monosynth-page-accessibility-review passes at 320x700 and 800x900. "
            "Chromium reports a named Synth settings group and named Voice/Track/Arp/Steps buttons; six trusted "
            "keyboard activations traverse Track, Arp, Steps, Arp, Track, and Voice, with each pressed state "
            "matching the only visible panel. Voice ends focused, Play remains active, and the page does not "
            "overflow horizontally. The focused target includes web-js-check."
        ),
        "visual_review": (
            "Both captures show the selected Voice page, all four page buttons, and visible keyboard focus. "
            "Buttons are 44px high; the phone and tablet layouts remain inside the viewport. Both show a resolved "
            "coarse Block DSP meter at 3.906% average, 37.500% peak, and 998.7 KiB state. Captures were inspected, "
            "marked `-revied`, and removed through exact plan/apply: 47,909 B SHA256 "
            "ac36ca5091ff60d6bd8260957b1f976cf9391a0c593202155271f353bcef62e5; 76,459 B SHA256 "
            "f0bedf2a28415fbb65a7929b23d4440522adcc33bdaf37c37f31771e6171a0ec."
        ),
        "resources": (
            "No production UI or DSP changed. The visible Block DSP percentage is coarse whole-block browser-host "
            "telemetry and cannot be attributed to Mono Guitar Synth or generalized to a target device."
        ),
        "repository_checks": (
            "The focused browser review, web-js-check, UI review artifact tests (3/3), reviewed-scratch tests "
            "(10/10), test-docs, research-verify, JSON parsing, and git diff checks pass for this closeout."
        ),
        "publication": PUBLICATION,
    },
    "remaining": [
        NEXT_FEATURE,
        "OS screen-reader speech, physical keyboard/controller behavior, output/listening, and target-device timing remain manual or gated.",
    ],
    "qualification": (
        "The page selector is a named group of toggle buttons, not a tablist; this review verifies Chromium names, "
        "pressed state, panel visibility, keyboard operation, and responsive bounds. It does not establish OS "
        "screen-reader speech, physical-device behavior, flagship UI parity, isolated effect DSP use, or sustained "
        "target-device timing."
    ),
    "implementation_commit": BASE_HEAD,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": RECORD["category"],
    "status": STATUS,
}


def update_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines)
               if line.startswith("| Keyboard editing and discrete parameter selection |")]
    if len(matches) != 1:
        raise ValueError(f"expected one keyboard-editing crosswalk row, found {len(matches)}")
    line = lines[matches[0]]
    if "UI-14f94" not in line or "UI-14f96" in line:
        raise ValueError("keyboard-editing crosswalk is not at its expected pre-UI-14f96 state")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    lines[matches[0]] = body.rstrip()[:-1].rstrip() + CROSSWALK_EVIDENCE + " |" + ending
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    prior = [index for index, line in enumerate(lines)
             if line.startswith("- [x] 2026-12-30 20:24 (0:16) UI-14f95:")]
    if len(prior) != 1 or any("UI-14f96:" in line for line in lines):
        raise ValueError("implementation checklist is not at the expected UI-14f95 state")
    ending = "\n" if lines[prior[0]].endswith("\n") else ""
    lines.insert(prior[0] + 1, CHECKLIST_ITEM + ending)
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent item, found {len(parents)}")
    old = "Next: UI-14f96 continues the next unreviewed browser/WASM flow against the flagship crosswalk."
    new = (
        "UI-14f96 verifies the Mono Guitar Synth page-selector names, pressed states, keyboard roundtrip and "
        "responsive bounds. Next: UI-14f97 continues the next unreviewed browser/WASM flow against the flagship crosswalk."
    )
    if old not in lines[parents[0]]:
        raise ValueError("UI-14f parent checklist does not point to UI-14f96")
    lines[parents[0]] = lines[parents[0]].replace(old, new)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main must match the published UI-14f96 implementation")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (560, 328, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("latest_audit", {}).get("implementation_commit") != PREVIOUS_IMPL:
        raise ValueError("UI-14f95 latest-audit implementation commit differs from expected source")
    if "UI-14f94" not in crosswalk_text or "UI-14f96" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f95 state")
    if "UI-14f95:" not in implementation_text or any(
        line.startswith("- [x]") and "UI-14f96" in line for line in implementation_text.splitlines()
    ):
        raise ValueError("published implementation checklist is not at the expected UI-14f95 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict) or rows[0].get("name") != PREVIOUS_NAME:
            raise ValueError(f"{key} is not headed by UI-14f95")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f96 verifies the named Mono Guitar Synth settings group, all four page-button names and pressed "
        "states, a trusted forward/reverse keyboard route, panel visibility, visible focus, and phone/tablet "
        "bounds during the existing local Guitar-TECHS Play flow. The coarse Block DSP display is whole-block "
        "browser-host telemetry only; it is not isolated effect or target-device evidence."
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
        raise ValueError("serialized UI-14f96 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f96")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match published UI-14f96 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f97")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 561), ("active_goal_checkpoints", 329)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f96 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    if CROSSWALK_EVIDENCE not in read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md"):
        raise ValueError("published crosswalk is missing UI-14f96 evidence")
    if CHECKLIST_ITEM not in read_at(head, "IMPLEMENTATION_CHECKLIST.md"):
        raise ValueError("published implementation checklist is missing UI-14f96 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f96 Mono Guitar Synth page accessibility review verified on main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_HEAD:
        verify_published()
        print("Published UI-14f96 closeout test is idempotent.")
        return
    base, base_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = update_crosswalk(crosswalk_text)
    implementation = update_implementation(implementation_text)
    if action == "plan":
        print("UI-14f96 closeout: completed 560 -> 561; active goal 328 -> 329; preserve 19 independent items.")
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
            raise ValueError("a source document changed outside the guarded UI-14f96 plan")
        print("UI-14f96 crosswalk, checklist, state round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f96 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f96 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (IndexError, ValueError) as error:
        print(f"UI-14f96 checkpoint rejected: {error}", file=sys.stderr)
        raise SystemExit(2)
