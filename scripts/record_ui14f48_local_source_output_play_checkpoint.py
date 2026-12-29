#!/usr/bin/env python3
"""Record the verified compact local source/output/Play browser review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, replace_once, write_atomic
from record_ui14f47_compact_scene_save_load_checkpoint import VISUAL_ITEM as PREVIOUS_VISUAL_ITEM


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "2f5c19038ad208017dafbf974e3b88cbd8e4ede7"
PREVIOUS_NAME = "Flagship compact scene Save/Load and overwrite review — UI-14f47"
NAME = "Flagship compact local source/output/Play browser review — UI-14f48"
NEXT_FEATURE = (
    "UI-14f49: review compact 320x700 effect discovery, category/search, first mapped-effect focus, and Back to rig "
    "against the flagship crosswalk. Preserve local Guitar-TECHS playback and keep physical-device checks gated."
)
STATUS = (
    "At 320x700, the local-source flow selects the stereo Guitar-TECHS recording, adjusts digital output to -0.5 dB, "
    "and verifies Play, Stop, resume progress, visible transport, and focus return. The Source workspace tab remains "
    "fully visible after keyboard focus leaves the horizontally scrolling navigation."
)

SOURCE_EVIDENCE = (
    "UI-14f48 verifies the compact 320×700 local-source/output/Play flow using the prerecorded stereo Guitar-TECHS "
    "DI (48 kHz, 72.50 s). Real keyboard events change output to −0.5 dB, start Play, Stop, resume from the stopped "
    "position, and Stop again; the captured progress advances from 0.576 s to 0.587 s on resume and 0.864 s before "
    "the second Stop, with focus returned to Play. The output slider, Play/Stop/Rewind/Panic mute, clock, and progress "
    "remain inside the viewport. The review exposed the Source tab clipped at x=−4 while the nav began at x=10 "
    "(scrollLeft 18) after keyboard focus left the nav; the app now resets horizontal nav position on focus exit, and "
    "the regression assertion passes. Only local bodyless asset GETs were observed; the selected audio is not "
    "uploaded. The browser uses its default output route and has no device picker, so speakers/headphones are chosen "
    "in system settings. Fresh 320×700 captures were inspected, marked `-revied`, and removed through exact "
    "reviewed-scratch plan/apply. HeadlessChrome output was muted; physical routing/listening, native file-dialog "
    "presentation, screen-reader behavior, and device timing remain unverified. No DSP or audio latency changed."
)
RESPONSIVE_EVIDENCE = (
    "UI-14f48 rechecks Source at 320×700 with the real local Guitar-TECHS keyboard flow. After tabbing through the "
    "horizontal workspace navigation and into Source controls, the Source link is fully visible again; focused Play "
    "has a visible outline, and the output slider, transport, clock, and progress fit in the viewport through Play, "
    "Stop, resume, and Stop. The regression first measured Source link x=−4 against nav x=10 (scrollLeft 18); "
    "resetting nav scroll when focus exits fixed it. The local 48 kHz/72.50 s stereo file remains in-browser and only "
    "same-origin bodyless GETs occur. The system default remains the output route; there is no browser device picker. "
    "The reviewed capture was marked `-revied` and removed with exact plan/apply. Physical output/listening, native "
    "file-dialog appearance, screen-reader behavior, and device timing remain open."
)
VISUAL_ITEM = (
    "- [x] UI-14f48: `make -s web-test-ui14f48-local-source-output-play-review` passes at 320×700 with the "
    "prerecorded local stereo Guitar-TECHS DI (48 kHz, 72.50 s). Actual keyboard events set output to −0.5 dB, "
    "Play, Stop, resume from the stopped offset, and Stop again; progress advances 0.576 → 0.587 → 0.864 s and "
    "focus returns to Play. The output slider, Play/Stop/Rewind/Panic mute, clock and progress stay in view. The "
    "first run reproduced Source clipped at x=−4 against nav x=10 (scrollLeft 18); resetting nav scroll on focus "
    "exit fixes the state, and the automated regression passes. Only same-origin bodyless GETs are observed; audio "
    "is not uploaded. The browser uses the system-default route and exposes no device picker. Both 320×700 captures "
    "and the incidental desktop capture were visually inspected, marked `-revied`, and removed with exact "
    "reviewed-scratch plan/apply; the empty output directory was separately removed. `web-js-check`, artifact 3/3, "
    "cleanup 6/6, and `git diff --check` pass. Implementation `2f5c19038ad208017dafbf974e3b88cbd8e4ede7` and this "
    "closeout are published on upstream `main`. Browser output was muted, so physical listening and routing are "
    "not verified; native file-dialog presentation, screen-reader behavior, and device timing remain open. No DSP "
    "or playback latency changed."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser local-source, output, and transport review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md local-audio/output/Play and responsive-access crosswalk; "
            "UI-14a2/a3/a4/a5 and UI-14f5/f6/f14 source, output, routing, privacy, and transport evidence."
        ),
        "runtime": (
            "HeadlessChrome 151 on Linux at 320x700 with prerecorded local stereo Guitar-TECHS DI; "
            "browser audio muted."
        ),
    },
    "feature": (
        "Verify the compact browser local-source/output/Play keyboard flow and restore the first workspace link "
        "after horizontal nav scrolling ends."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f48-local-source-output-play-review` passes at 320x700. It selects the local "
            "48 kHz/72.50 s stereo Guitar-TECHS DI, changes output to -0.5 dB, and verifies Play/Stop/resume/Stop, "
            "progress advancement, transport viewport bounds, and focus return to Play. The regression check rejects "
            "a clipped Source link after focus leaves the nav. Only same-origin bodyless GETs occur; no audio upload "
            "or external request is observed."
        ),
        "visual_review": (
            "The 320x700 before-fix capture showed the Source link clipped after keyboard navigation. The post-fix "
            "capture shows Source fully visible with selected file metadata, -0.5 dB output, focused Play, visible "
            "Stop/Rewind/Panic mute, and progress. Both captures and the incidental desktop capture were visually "
            "reviewed, marked `-revied`, and removed by exact reviewed-scratch plan/apply; the empty output directory "
            "was separately removed."
        ),
        "repository_checks": (
            "`make -s web-test-ui14f48-local-source-output-play-review` includes `web-js-check` and passes. "
            "`make -s test-ui-review-artifact test-reviewed-scratch` passes (3/3 and 6/6); `git diff --check` passes."
        ),
        "resources": (
            "The source navigation change adds no effect stage, audio processing, buffer, conversion, processor "
            "memory, or playback latency. The audio route remains the browser's system-default destination."
        ),
        "publication": (
            "The browser review implementation `2f5c19038ad208017dafbf974e3b88cbd8e4ede7` and this crosswalk/research "
            "closeout are published on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Browser device selection is unavailable; system settings choose speakers/headphones. Physical route and human listening remain unverified.",
        "Native file-picker/dialog appearance, screen-reader behavior, and sustained target-device timing remain unverified.",
        "The quiet-host-gated suites remain deferred; do not retry a failed gated request.",
    ],
    "qualification": (
        "The browser test injects a local fixture through the file input and verifies the page/server request window; "
        "it does not verify the native file chooser, physical output selection, listening, screen readers, other "
        "browsers, or target-device timing. HeadlessChrome output is muted; progress is browser transport evidence, "
        "not an acoustic output measurement."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser local-source, output, and transport review",
    "status": STATUS,
}


def append_table_evidence(text: str, row_start: str, evidence: str, label: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(row_start)]
    if len(matches) != 1:
        raise ValueError(f"expected one {label} row; found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f48" in line:
        raise ValueError(f"{label} already contains UI-14f48")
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
        "| Open, choose local audio, configure output, and Play |",
        SOURCE_EVIDENCE,
        "local-source flow",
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
        "visual checklist insertion after UI-14f47",
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f47:")]
    if len(matches) != 1 or "UI-14f48:" in text:
        raise ValueError(f"expected one UI-14f47 entry and no UI-14f48; found {len(matches)}")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the published UI-14f48 implementation first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (512, 280, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f48 is already recorded in research-state")
    if "| Open, choose local audio, configure output, and Play |" not in crosswalk_text or \
            "| Verify responsive and accessible interaction |" not in crosswalk_text:
        raise ValueError("published flagship crosswalk is missing the expected local-source or responsive row")
    if "UI-14f48:" in crosswalk_text or "UI-14f48:" in implementation_text:
        raise ValueError("UI-14f48 is already present in a comparison checklist")
    if PREVIOUS_VISUAL_ITEM not in crosswalk_text:
        raise ValueError("published crosswalk does not contain the UI-14f47 visual item")
    if "- [x] UI-14f47:" not in implementation_text:
        raise ValueError("implementation checklist does not contain the UI-14f47 visual item")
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
        " UI-14f48 verifies compact 320x700 keyboard selection of the local stereo Guitar-TECHS source, -0.5 dB "
        "output, Play/Stop/resume progress, and focus return. The initial review exposed the Source tab clipped "
        "after keyboard focus left the horizontally scrolling navigation; resetting nav scroll on focus exit fixes "
        "it and the regression now passes. Only same-origin bodyless GETs occur and no audio is uploaded. The "
        "browser uses the system-default output route with no device picker. Captures were visually reviewed and "
        "removed through exact plan/apply. Physical routing/listening, native file-dialog appearance, screen-reader "
        "behavior, and device timing remain open. The next browser review is compact 320x700 effect discovery, "
        "category/search, mapped-effect focus, and Back to rig, preserving local Guitar-TECHS playback."
    )
    result["continuation_cursor"] = cursor
    return result


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", RECORD)
    for key in (
        "previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint",
        "latest_audit", "continuation_cursor", "updated",
    ):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("format-preserving research-state output differs from planned state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f48")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f49")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 513), ("active_goal_checkpoints", 281)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f48 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f48 record")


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
    if any(value not in crosswalk for value in (SOURCE_EVIDENCE, RESPONSIVE_EVIDENCE, VISUAL_ITEM)):
        raise ValueError("published flagship crosswalk is missing UI-14f48 evidence")
    if VISUAL_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f48")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f48 crosswalk and research checkpoint verified on synchronized main.")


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
        print("UI-14f48 closeout: completed 512 -> 513; active goal 280 -> 281; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f48 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f48 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f48 plan")
        print("UI-14f48 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current_state != base_state_text or current_crosswalk != base_crosswalk or \
            current_implementation != base_implementation:
        if current_state == state_text and current_crosswalk == crosswalk and \
                current_implementation == implementation:
            print("UI-14f48 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f48 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f48_local_source_output_play_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
