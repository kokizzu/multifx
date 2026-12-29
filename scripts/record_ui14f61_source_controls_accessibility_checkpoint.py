#!/usr/bin/env python3
"""Record and verify accessible names and playback states for Source controls."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "0a4dc82b64cb3af8798e89745232c4804ea98677"
PREVIOUS_NAME = "Compact source playback accessibility group review — UI-14f60"
NAME = "Compact source-control names and playback accessibility review — UI-14f61"
NEXT_FEATURE = (
    "UI-14f: continue browser/WASM accessibility and responsive review against the flagship crosswalk; actual "
    "screen-reader speech, physical output/listening, and target-device checks remain manual or device-gated."
)
STATUS = (
    "At 320x700, the browser accessibility tree first exposed the file picker name as `Open an audio file Decoded "
    "in this browser; nothing is uploaded.` with no separate description. Explicit label and help references now "
    "expose the concise `Open an audio file` name and the privacy note as its description. The output slider exposes "
    "its name, help, -24..12 dB range, and current value; the Play/Stop/Rewind/Panic controls and playback progress "
    "expose their names and checked idle/playing states during same-source local Guitar-TECHS playback."
)
SOURCE_EVIDENCE = (
    " UI-14f61 checks the real Chromium accessibility tree for the local file picker, global output slider, "
    "transport buttons, playback progress, and status during the compact keyboard Play/Stop/resume route. It first "
    "reproduced a verbose picker name that merged the privacy note into the name and had no description; explicit "
    "label/description references now expose `Open an audio file` and the privacy note separately. The slider is "
    "named Output level, retains the routing help, exposes -24..12 dB and updates to -0.5 dB. Stop is disabled "
    "before playback and enabled during playback; Panic mute exposes its unpressed state; the named progress bar "
    "updates within the loaded 72.50 s file range. Same-source Guitar-TECHS playback and the Worklet remain active. "
    "The browser tree check does not prove native screen-reader speech."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f61 verifies compact 320x700 accessible names and states for the audio picker, output slider, Play, "
    "Stop, Rewind, Panic mute, playback progress, and playback status in Chromium's accessibility tree. The picker "
    "name is concise and its local-only privacy note is a separate description; slider label/help/range/value and "
    "the transition from idle Stop-disabled to playing Stop-enabled with advancing progress are asserted. The same "
    "local Guitar-TECHS source and Worklet continue through keyboard output adjustment, Play, Stop, resume, and Stop."
)
VISUAL_ITEM = (
    "- [x] UI-14f61: `make -s web-test-ui14f61-source-controls-accessibility-review` passes at 320x700. The first "
    "run reproduced a verbose file-picker accessible name that combined `Open an audio file` with its privacy/help "
    "text and exposed no description. Explicit `aria-labelledby` and `aria-describedby` now expose the concise name "
    "and separate local-only description. The output slider exposes `Output level`, routing help, -24..12 dB range, "
    "default 0 and live -0.5 dB; Play, Stop, Rewind and Panic mute have their expected names/states. The progressbar "
    "exposes Playback progress, range 0..72.5 s and an advancing value during playback; Stop transitions from "
    "disabled at idle to enabled during playback and status text changes. Same-source stereo Guitar-TECHS and the "
    "AudioWorklet continue through keyboard Play/Stop/resume/Stop with only local same-origin GETs. A 320x700 "
    "screenshot was visually reviewed, marked `-revied`, and removed through exact reviewed-scratch plan/apply "
    "(56,293 B, SHA256 `c3fcc88b30f7d3045316096a8e7646ea05001b520e5ca66c6736fdb3aebfd2e0`). `web-js-check`, "
    "localization 18/18, artifact 3/3, cleanup 6/6 and `git diff --check` pass. No DSP, callback work, memory, or "
    "audio latency changed. Actual OS screen-reader behavior remains manual."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Compact browser source-control accessible names and playback state review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md Source/Play and responsive/accessibility rows; UI-14f48 compact "
            "source/output/Play route and UI-14f60 named transport group."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700, muted output, local stereo Guitar-TECHS DI fixture "
            "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav."
        ),
    },
    "feature": (
        "Separate file-picker name from privacy help and verify accessible names, range/value, pressed/disabled "
        "states, and progress updates for compact Source/Play controls."
    ),
    "verification": {
        "automated": (
            "The first `make -s web-test-ui14f61-source-controls-accessibility-review` reproduced the picker name "
            "`Open an audio file Decoded in this browser; nothing is uploaded.` and description=null. After the "
            "label/help references, Chrome reports name `Open an audio file` and description `Decoded in this browser; "
            "nothing is uploaded.`. It also reports the output slider name/range/default and -0.5 dB live value, named "
            "transport controls, disabled idle Stop, Panic mute pressed=false, the 0..72.5 s named progressbar, and "
            "Stop enabled with progress >0.5 s while status says Playing processed chain. Play/Stop/resume/Stop passes "
            "on the same local stereo source and Worklet with only known same-origin GETs."
        ),
        "visual_review": (
            "The fresh 320x700 capture shows the selected local file, output value/slider, privacy and routing help, "
            "Play/Stop/Rewind/Panic controls, and playback progress without horizontal clipping. The 56,293 B image "
            "was visually reviewed, marked `-revied`, and removed by exact reviewed-scratch plan/apply; the exact "
            "empty task directory was separately planned and removed."
        ),
        "repository_checks": (
            "`web-test-ui14f61-source-controls-accessibility-review`, `test-localization` (18/18), "
            "`test-ui-review-artifact` (3/3), `test-reviewed-scratch` (6/6), and `git diff --check` pass."
        ),
        "resources": (
            "This is accessible-label HTML and browser-test work only; no DSP algorithm, processor state, callback "
            "work, effect memory, audio conversion, or playback latency changed."
        ),
        "publication": "The implementation is published on upstream main; crosswalk and research closeout are published with this checkpoint.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Chromium's accessibility tree does not establish spoken output or interaction in NVDA, VoiceOver, TalkBack, or another OS screen reader.",
        "Physical output/listening, sustained device timing, and quiet-host SYN-05/PitchEngine work remain gated or manual.",
    ],
    "qualification": (
        "Accessible names, descriptions, roles, values, and states were verified through Chromium's accessibility "
        "tree, not a human-operated OS screen reader. The simulated local file selection does not verify native "
        "file-picker pixels or platform-specific picker accessibility."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Compact browser source-control accessible names and playback state review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f61" in line:
        raise ValueError("crosswalk row already contains UI-14f61")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("crosswalk row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_row(
        text,
        "| Open, choose local audio, configure output, and Play |",
        SOURCE_EVIDENCE,
    )
    return append_row(
        text,
        "| Verify responsive and accessible interaction |",
        RESPONSIVE_EVIDENCE,
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f60:")]
    if len(matches) != 1:
        raise ValueError(f"expected one UI-14f60 implementation item, found {len(matches)}")
    if any("UI-14f61" in line for line in lines):
        raise ValueError("implementation checklist already contains UI-14f61")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("fetch and synchronize the published UI-14f61 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (525, 293, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f61 is already recorded in research-state")
    if "UI-14f60" not in crosswalk_text or "UI-14f61" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f60 state")
    if "UI-14f60" not in implementation_text or "UI-14f61" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f60 state")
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
        " UI-14f61 separates the local audio picker's concise accessible name from its privacy description and "
        "checks source output-slider range/value, control labels/disabled/pressed states, and playback progress in "
        "Chromium's accessibility tree. This does not close native picker or OS screen-reader acceptance."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f61")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f61 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on UI-14f")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 526), ("active_goal_checkpoints", 294)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f61 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f61 record")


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
    if SOURCE_EVIDENCE not in crosswalk or RESPONSIVE_EVIDENCE not in crosswalk or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk/checklist is missing UI-14f61 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f61 source-control accessibility, crosswalk, and research checkpoint verified on synchronized main.")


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
        print("UI-14f61 closeout: completed 525 -> 526; active goal 293 -> 294; preserve 19 independent items.")
        print(f"Next responsive/accessibility work: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f61 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f61 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f61 plan")
        print("UI-14f61 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if (current_state, current_crosswalk, current_implementation) != (
        base_state_text, base_crosswalk, base_implementation,
    ):
        if (current_state, current_crosswalk, current_implementation) == (state_text, crosswalk, implementation):
            print("UI-14f61 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f61 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f61_source_controls_accessibility_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
