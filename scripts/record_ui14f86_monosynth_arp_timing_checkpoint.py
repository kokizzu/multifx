#!/usr/bin/env python3
"""Record the Mono Guitar Synth Arp timing keyboard review."""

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
BASE_COMMIT = "545954b50630f034bba39852535fa0516955eb13"
PREVIOUS_IMPLEMENTATION_COMMIT = "481bdeb581f6d255b2014b99c4a278a44646c6c6"
PREVIOUS_NAME = "Flagship active-chain Mono Synth step-value boundary and invalid-entry review — UI-14f85"
NAME = "Flagship active-chain Mono Synth Arp timing keyboard review — UI-14f86"
NEXT_FEATURE = (
    "UI-14f87: review keyboard selection of Mono Guitar Synth Arp subdivision during local Guitar-TECHS Play; "
    "verify the selected division and Worklet state, visible focus, timing values, and phone/tablet bounds."
)
STATUS = (
    "During local Guitar-TECHS Play at phone and tablet widths, keyboard entry changes Arp tempo to 140 BPM; "
    "Tab reaches Gate and fifteen ArrowLeft presses change it to 65%. Visible controls and output mirrors agree, "
    "the Arp remains enabled, and the same Worklet receives division 7, tempo 140, and gate 65."
)
CROSSWALK_EVIDENCE = (
    " UI-14f86 verifies keyboard editing of Mono Guitar Synth Arp tempo and gate during local Guitar-TECHS Play "
    "at 320x700 and 800x900. Chromium text entry changes tempo to 140 BPM; Tab reaches Gate and fifteen "
    "ArrowLeft presses change its default 80% to 65%. The output mirrors agree, Arp stays enabled and selected, "
    "focus remains visible, and the same active Worklet receives division 7, tempo 140, and gate 65. Both timing "
    "rows remain below the sticky navigation at y=63 and within the viewport: 61px high on phone and 90px on "
    "tablet; document widths are 320px and 785px. Fresh screenshots were visually inspected, marked `-revied`, "
    "and removed through exact reviewed-scratch plan/apply: 48,958 B SHA256 "
    "`a0bcbe6fe3db140e20dad2ba1e32f6465888b36c494b885872f355801e1286a2`; 85,501 B SHA256 "
    "`98c329cb91fc90b584af384ba18324f3e42da2add140e08bf7fc80212317bf32`."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 16:50 (0:42) UI-14f86: `make -s web-test-ui14f86-monosynth-arp-timing-review` passes "
    "at 320x700 and 800x900 with local Guitar-TECHS Play. Chromium text entry changes Arp tempo to 140 BPM; "
    "Tab moves to Gate and fifteen ArrowLeft presses change it from 80% to 65%. The selected Arp page and "
    "enabled state persist; displayed values match, focus remains visible, and the same Worklet receives "
    "division 7, tempo 140, and gate 65. Both control rows remain within the viewport beneath sticky navigation "
    "and there is no horizontal overflow. Screenshots were visually inspected, marked `-revied`, and removed "
    "through exact reviewed-scratch plan/apply; sizes and hashes are in the crosswalk. The review target's "
    "`web-js-check` prerequisite passed. Browser whole-chain callback samples were noisy and are not effect or "
    "device DSP estimates; no production UI or DSP changed. Implementation/test commit "
    "545954b50630f034bba39852535fa0516955eb13 is verified on upstream main at 0/0."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship active-chain Mono Synth Arp timing keyboard review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md keyboard-editing row; UI-14f86 verifies Arp tempo/gate keyboard "
            "entry and same-Worklet state delivery."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700 and 800x900 with muted browser output and repository-local "
            "prerecorded Guitar-TECHS stereo DI through the browser audio path."
        ),
    },
    "feature": (
        "Verify phone/tablet keyboard editing of Mono Guitar Synth Arp tempo and gate during Play, including "
        "display mirrors, visible focus, Worklet configuration, and viewport bounds."
    ),
    "verification": {
        "automated": (
            "make -s web-test-ui14f86-monosynth-arp-timing-review passes its web-js-check prerequisite and two "
            "Chromium review runs. The fixture selects Arp, enables it, chooses division 7, sets Gate to 80%, "
            "and starts the local Guitar-TECHS source. Trusted Chromium Ctrl+A/text entry commits Tempo 140; "
            "Tab moves to Gate and fifteen ArrowLeft presses commit 65%. The DOM values and output mirrors agree; "
            "the same active Worklet receives division 7, tempo 140, and gate 65. Arp stays enabled and selected, "
            "visible focus and Play remain active, and both rows remain within the viewport."
        ),
        "visual_review": (
            "At 320x700, Tempo and Gate rows are 61px high; at 800x900 they are 90px high. Each row stays below "
            "sticky navigation ending at y=63 and inside the viewport. Document widths are 320px and 785px. "
            "Screenshots were inspected, marked `-revied`, and removed with exact reviewed-scratch plan/apply: "
            "48,958 B SHA256 a0bcbe6fe3db140e20dad2ba1e32f6465888b36c494b885872f355801e1286a2; "
            "85,501 B SHA256 98c329cb91fc90b584af384ba18324f3e42da2add140e08bf7fc80212317bf32."
        ),
        "resources": (
            "The two browser self-tests use 48 kHz and 128-frame callbacks. Whole-chain callback average/peak "
            "samples varied substantially between runs, including timer outliers; they are host/browser samples, "
            "not isolated Arp DSP cost or device estimates. No production DSP, callback, or fixed latency changed."
        ),
        "repository_checks": (
            "The focused review target and web-js-check passed before publication; artifact, reviewed-scratch, "
            "documentation, research-state, JSON, and git diff checks are part of the guarded research closeout."
        ),
        "publication": (
            "Implementation/test commit 545954b50630f034bba39852535fa0516955eb13 is published on the verified "
            "upstream primary branch. This record is the separate comparison and research closeout."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Physical keyboard, OS screen-reader speech, human listening, and target-device runtime/timing remain manual or gated.",
    ],
    "qualification": (
        "This is browser keyboard and responsive-layout evidence for the project-authored Mono Guitar Synth "
        "editor. It does not establish physical keyboard or screen-reader acceptance, human listening, flagship "
        "hardware/UI parity, or target-device DSP performance."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": RECORD["category"],
    "status": STATUS,
}


def append_crosswalk(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("| Keyboard editing of numeric parameters |")]
    if len(matches) != 1:
        raise ValueError(f"expected one keyboard-editing crosswalk row, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f86" in line:
        raise ValueError("crosswalk row already contains UI-14f86")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    if not body.rstrip().endswith("|"):
        raise ValueError("keyboard-editing row does not end with a Markdown table separator")
    lines[index] = body.rstrip()[:-1].rstrip() + CROSSWALK_EVIDENCE + " |" + ending
    return "".join(lines)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] 2026-12-30 16:12 (0:19) UI-14f85:")]
    completed = [index for index, line in enumerate(lines) if "UI-14f86:" in line and line.startswith("- [x]")]
    if len(matches) != 1 or len(completed) > 1:
        raise ValueError(f"expected one UI-14f85 item and at most one UI-14f86 item; found {len(matches)} / {len(completed)}")
    if not completed:
        ending = "\n" if lines[matches[0]].endswith("\n") else ""
        lines.insert(matches[0] + 1, VISUAL_ITEM + ending)
    elif lines[completed[0]].rstrip("\n") != VISUAL_ITEM:
        raise ValueError("existing UI-14f86 item differs from the guarded record")
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent checklist item, found {len(parents)}")
    line = lines[parents[0]]
    new = (
        " UI-14f86 verifies Arp tempo and gate keyboard editing during playback. "
        "Next: UI-14f87 reviews keyboard selection of the Arp subdivision."
    )
    if "UI-14f87" not in line:
        lines[parents[0]] = line.rstrip("\n") + new + ("\n" if line.endswith("\n") else "")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize published UI-14f86 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (550, 318, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("latest_audit", {}).get("implementation_commit") != PREVIOUS_IMPLEMENTATION_COMMIT:
        raise ValueError("published UI-14f85 implementation commit differs from the expected predecessor")
    if "UI-14f85" not in crosswalk_text or "UI-14f86" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f85 state")
    if "UI-14f85" not in implementation_text or "UI-14f86" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f85 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        result[key].insert(0, copy.deepcopy(RECORD))
    if len(result["next_research"]) != 19:
        raise ValueError("independent research queue changed")
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = PREVIOUS_IMPLEMENTATION_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f86 verifies Arp tempo/gate keyboard editing during local Guitar-TECHS playback at phone and "
        "tablet widths; the displayed values and same Worklet configuration agree, with visible focus and "
        "viewport bounds preserved."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in ("previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint", "latest_audit", "continuation_cursor", "updated"):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("serialized checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f86")
    if state.get("previous_checkpoint_commit") != PREVIOUS_IMPLEMENTATION_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f85")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f87")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 551), ("active_goal_checkpoints", 319)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f86 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    if CROSSWALK_EVIDENCE not in crosswalk or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk or implementation checklist is missing UI-14f86 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f86 Arp timing keyboard review verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    if action == "test" and git("rev-parse", "HEAD") != BASE_COMMIT:
        verify_published()
        print("Published UI-14f86 closeout test is idempotent.")
        return
    base, base_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = append_crosswalk(crosswalk_text)
    implementation = update_implementation(implementation_text)
    if action == "plan":
        print("UI-14f86 closeout: completed 550 -> 551; active goal 318 -> 319; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    current = (STATE_PATH.read_text(encoding="utf-8"), CROSSWALK_PATH.read_text(encoding="utf-8"), IMPLEMENTATION_PATH.read_text(encoding="utf-8"))
    planned = (state_text, crosswalk, implementation)
    published = (base_text, crosswalk_text, implementation_text)
    if action == "test":
        verify_state(expected)
        partially_applied = current[:2] == planned[:2] and update_implementation(current[2]) == implementation
        if current not in (published, planned) and not partially_applied:
            raise ValueError("a source document changed outside the guarded UI-14f86 plan")
        print("UI-14f86 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f86 apply: guarded closeout is already applied locally; publish before verification.")
            return
        if current[:2] == planned[:2] and update_implementation(current[2]) == implementation:
            write_atomic(IMPLEMENTATION_PATH, implementation)
            print("Updated the UI-14 parent continuation after the guarded UI-14f86 insertion.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f86 crosswalk, implementation checklist, and research checkpoint.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f86_monosynth_arp_timing_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
