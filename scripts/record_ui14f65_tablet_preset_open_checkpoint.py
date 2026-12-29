#!/usr/bin/env python3
"""Record and verify the tablet-width saved-preset review and Apply flow."""

from __future__ import annotations

import copy
import json
from pathlib import Path

from record_ui14f45_compact_scene_checkpoint import insert_record, replace_top_level_value
from record_ui14f46_compact_scene_library_checkpoint import git, read_at, write_atomic


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "f581fa4e278c1424b1b8507135ba7a33ed234e3c"
PREVIOUS_NAME = "Flagship tablet preset draft recovery review — UI-14f64"
NAME = "Flagship tablet saved-preset review and Apply — UI-14f65"
NEXT_FEATURE = (
    "UI-14: continue the next unreviewed browser/WASM flow against the flagship crosswalk; native file-picker, "
    "OS screen-reader, physical output/listening, and device checks remain manual or device-gated."
)
STATUS = (
    "At 800x900, the keyboard flow saves Practice Lead, edits the loaded copy, cancels the first Open replacement, "
    "then confirms a replacement and applies it explicitly. The saved 8 dB value remains separate from live 10 dB "
    "until Apply; afterwards the same source and Worklet continue with finite, non-silent blocks."
)
PRESET_EVIDENCE = (
    " UI-14f65 reviews the tablet 800x900 saved-preset flow. Keyboard Save creates Practice Lead; dirty-copy Open "
    "is cancelled once without replacing it, then confirmed to load for review, and only explicit Apply changes live "
    "gain from 10 dB to the saved 8 dB. The compressor → Clean Boost order remains supported, the same local "
    "Guitar-TECHS source and Worklet continue, and 64 checked 128-frame blocks remain finite and non-silent. The "
    "fresh library-focused capture shows the saved name, selector, Open, Delete, and Save controls with visible focus "
    "and no horizontal clipping. The earlier Apply-focused capture was reviewed and removed before regenerating this "
    "more useful view; both exact artifacts were marked `-revied` and removed with reviewed-scratch plan/apply. "
    "HeadlessChrome output is muted; native file-picker and OS screen-reader behavior remain unverified."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f65 adds the complete tablet-width 800x900 saved-preset keyboard path. The local library selector and "
    "focused Open action, Save, and Delete remain visible together without horizontal clipping; the Apply boundary "
    "keeps live audio unchanged until activation. The 107,972 B library-focused capture was reviewed, marked "
    "`-revied`, and removed by exact plan/apply. The first 176,961 B capture centered Apply and was superseded after "
    "visual inspection; it too was marked and removed exactly."
)
VISUAL_ITEM = (
    "- [x] UI-14f65: `make -s web-test-ui14f65-tablet-preset-open-review` passes at 800x900. Keyboard edits gain, "
    "saves Practice Lead, makes a dirty edit, cancels Open replacement, confirms Open, then explicitly Applies. "
    "Saved gain is 8 dB; live gain stays 10 dB until Apply changes it to 8 dB. The same local Guitar-TECHS source and "
    "Worklet remain active through 64 finite, non-silent 128-frame blocks, with compressor → Clean Boost order. The "
    "final 107,972 B capture shows the saved-preset library, selected Practice Lead, visible focused Open, Save and "
    "Delete controls without horizontal clipping; it was inspected, marked `-revied`, and removed by exact "
    "reviewed-scratch plan/apply (SHA256 `f820d27b883df93adcd250ea95489051e40c3cf097e4c7ccd590f3d739e23611`). An "
    "earlier Apply-centered 176,961 B capture (SHA256 `812cf2a758a3e2b0cb84cb5790db6cf09fe664d048cbaeaf715d312c4d7919f9`) "
    "was reviewed, marked and removed before the target was refined to show the library; the output directory was "
    "then removed after the final capture. HeadlessChrome output is muted; native picker, OS screen-reader, physical "
    "listening/output, and device timing remain unverified. No production UI, DSP, memory, or playback latency changed."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser saved-preset review and Apply flow",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md saved-preset Open/Apply and responsive/accessibility rows; phone keyboard "
            "review UI-14f29, compact review UI-14f44, and tablet draft recovery UI-14f64."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 800x900, muted output, local stereo Guitar-TECHS DI fixture "
            "testdata/reference_audio/guitar-techs-p3-music/P3_music/audio/directinput/directinput_01.wav."
        ),
    },
    "feature": "Review the complete tablet saved-preset Save/Open/Cancel/Confirm/Apply keyboard path with local audio active.",
    "verification": {
        "automated": (
            "`make -s web-test-ui14f65-tablet-preset-open-review` passes with `web-js-check`. Keyboard edits Clean "
            "Boost gain, saves Practice Lead, edits a dirty copy, cancels Open replacement, confirms Open, and applies "
            "the reviewed copy. Output reports savedGainDb=8, liveGainBeforeApplyDb=10, appliedGainDb=8, the same "
            "source/Worklet, compressor → Clean Boost order, 64 checked finite/non-silent blocks, and viewport 800x900."
        ),
        "visual_review": (
            "The final 800x900 capture shows the local preset library, Practice Lead selection, focused Open for review, "
            "Save and Delete controls. The 107,972 B image was inspected, marked `-revied`, and removed by exact "
            "reviewed-scratch plan/apply (SHA256 f820d27b883df93adcd250ea95489051e40c3cf097e4c7ccd590f3d739e23611). "
            "An earlier 176,961 B Apply-focused capture (SHA256 812cf2a758a3e2b0cb84cb5790db6cf09fe664d048cbaeaf715d312c4d7919f9) "
            "was inspected and removed after the selector was changed to capture the library controls. The empty task "
            "directory was separately planned and removed after the final capture."
        ),
        "repository_checks": (
            "`web-test-ui14f65-tablet-preset-open-review`, `test-ui-review-artifact` (3/3), `test-reviewed-scratch` "
            "(6/6), `test-docs`, `research-verify`, JSON parsing, and `git diff --check` pass."
        ),
        "resources": (
            "Browser test and documentation only; no production UI, DSP algorithm, processor state, callback work, "
            "effect memory, or playback latency changed."
        ),
        "publication": "The tablet review target and this closeout are published on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Native preset-file picker presentation, OS screen-reader behavior, physical output/listening, and target-device runtime/timing remain manual or gated.",
    ],
    "qualification": (
        "HeadlessChrome output is muted; finite non-silent samples establish audio continuity, not human listening. "
        "Browser keyboard and focus evidence does not establish native file-picker or OS screen-reader behavior."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship tablet browser saved-preset review and Apply flow",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f65" in line:
        raise ValueError("crosswalk row already contains UI-14f65")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("crosswalk row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_row(text, "| Open a saved preset without changing live audio |", PRESET_EVIDENCE)
    return append_row(text, "| Verify responsive and accessible interaction |", RESPONSIVE_EVIDENCE)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f64:")]
    if len(matches) != 1 or any("UI-14f65:" in line for line in lines):
        raise ValueError(f"expected one UI-14f64 entry and no UI-14f65; found {len(matches)}")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f65 review target first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (529, 297, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if any(row.get("name") == NAME for key in ("completed_checkpoints", "active_goal_checkpoints")
           for row in state.get(key, []) if isinstance(row, dict)):
        raise ValueError("UI-14f65 is already recorded in research-state")
    if "UI-14f64" not in crosswalk_text or "UI-14f65" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f64 state")
    if "UI-14f64" not in implementation_text or "UI-14f65" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f64 state")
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
        " UI-14f65 verifies tablet-width Save/Open/Cancel/Confirm/Apply with local Guitar-TECHS playback: saved 8 dB "
        "stays staged while live gain remains 10 dB, then explicit Apply changes it to 8 dB on the same source and "
        "Worklet. The final 800x900 capture shows the saved-preset library and focused Open action; earlier Apply-focused "
        "capture was superseded and removed. Native picker, screen-reader, physical output/listening, and device timing "
        "remain open."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f65")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published UI-14f65 review target")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on the browser crosswalk review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, count in (("completed_checkpoints", 530), ("active_goal_checkpoints", 298)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f65 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f65 record")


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
    if PRESET_EVIDENCE not in crosswalk or RESPONSIVE_EVIDENCE not in crosswalk or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk/checklist is missing UI-14f65 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f65 tablet saved-preset evidence and research checkpoint verified on synchronized main.")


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
        print("UI-14f65 closeout: completed 529 -> 530; active goal 297 -> 298; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    if action == "test":
        verify_state(expected)
        if json.loads(state_text) != expected or base["next_research"] != expected["next_research"]:
            raise ValueError("serialized checkpoint or independent research queue failed validation")
        if current_state not in (base_state_text, state_text):
            raise ValueError("research-state changed outside the guarded UI-14f65 plan")
        if current_crosswalk not in (base_crosswalk, crosswalk):
            raise ValueError("flagship crosswalk changed outside the guarded UI-14f65 plan")
        if current_implementation not in (base_implementation, implementation):
            raise ValueError("implementation checklist changed outside the guarded UI-14f65 plan")
        print("UI-14f65 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if (current_state, current_crosswalk, current_implementation) != (
        base_state_text, base_crosswalk, base_implementation,
    ):
        if (current_state, current_crosswalk, current_implementation) == (state_text, crosswalk, implementation):
            print("UI-14f65 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f65 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f65_tablet_preset_open_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from exc
