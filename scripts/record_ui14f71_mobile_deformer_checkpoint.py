#!/usr/bin/env python3
"""Record the phone-size DeFormer clear/re-separate browser review."""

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
BASE_COMMIT = "7d18e6b2d825172ede9e8963290e6a737e354c5e"
PREVIOUS_CHECKPOINT_COMMIT = "55dbe6742856a9b4d9e6b9e7dd2e8a447319641d"
PREVIOUS_NAME = "Flagship tablet DeFormer clear and re-separate review — UI-14f70"
NAME = "Flagship phone DeFormer clear and re-separate review — UI-14f71"
NEXT_FEATURE = (
    "UI-14: continue the next unreviewed browser/WASM flow against FLAGSHIP_EFFECT_COMPARISON.md, one flow at a "
    "time; keep real-model DeFormer quality/performance and native picker, OS screen-reader, physical output, "
    "and device checks manual or gated."
)
STATUS = (
    "At phone 390x844 and tablet 800x900, the checked-in DeFormer stub verifies Clear stems removes the session "
    "while current isolated playback continues through the same source and Worklet. Selecting a second local "
    "source stops the old stem and resets its A–B loop, stem selection, and run-details disclosure; re-separation "
    "returns 12 fresh unselected stems. Mobile status is concise with detailed run measurements collapsed by "
    "default. Real inference and model performance remain unmeasured."
)
PRACTICE_EVIDENCE = (
    " UI-14f71 repeats the playing DeFormer stem and A–B loop lifecycle at 390x844: Clear removes the session "
    "without changing its source or Worklet; the loop crosses three wraps with 211 checked finite, non-silent "
    "128-frame blocks and zero source-ended events. Choosing a fresh local WAV stops the old stem, clears A–B "
    "markers and selection, and a new stub session returns 12 unselected stems."
)
ISOLATION_EVIDENCE = (
    " UI-14f71 reviews the phone local-audio practice path at 390x844. The completed status is a one-line "
    "source/stem summary, with full run measurements available from a collapsed disclosure; Clear and source "
    "replacement remove stale measurements. The page states the loopback-only upload and CC-BY-NC 4.0 model "
    "license. Re-separation uses only a checked-in stub and synthetic WAV; no model is downloaded."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f71 verifies 390x844 vertical reachability for Separate, Clear, and all 12 stem actions, with every "
    "button at least 44px high and no horizontal page overflow. Real Chromium Tab moves Separate → Clear and "
    "then Clear → all 12 stems through Play Strings, with visible focus at both captured endpoints. The accordion "
    "heading clears sticky navigation; privacy and license text remain readable. Run details default closed at "
    "390px and open at 800px. The three screenshots were inspected, marked `-revied`, and removed by exact "
    "reviewed-scratch plan/apply: 144,360 B (SHA256 `cdf88f609be6bba64e680c261573d9e06aaad53ad349433fe7dda1314fee62bb`), "
    "62,744 B (`67fee521f0c9458d8d543ee9953e94c0bffc7b45decf49b7da0df6f7291c4d1c`), and 58,319 B "
    "(`1efcc895dd7eaf37d2a024ccc02411e40fb1e960a7b5c3a05d383a5696022661`)."
)
VISUAL_ITEM = (
    "- [x] UI-14f71: `make -s UI14F70_REVIEW_BUILD= UI14F71_REVIEW_BUILD= "
    "web-test-ui14f70-tablet-deformer-clear-review web-test-ui14f71-mobile-deformer-clear-review` passes at "
    "800x900 and 390x844. The stub flow clears the playing isolated-stem session without stopping its source or "
    "Worklet, then a new local WAV stops the old stem, resets A–B, selection, and stale metrics, and separates to "
    "12 unselected stems. The phone summary is concise with run details collapsed; tablet details are expanded. "
    "Real Chromium Tab keeps visible focus from Separate to Clear and from Clear through all 12 stem controls to "
    "Play Strings. Phone controls remain at least 44px and vertically reachable below sticky navigation, with no "
    "horizontal overflow; local-only and CC-BY-NC text are present. Loops crossed three wraps with 201 checked "
    "tablet, 211 phone-top, and 193 phone-bottom finite, non-silent blocks and zero source-ended events. The "
    "144,360 B tablet, 62,744 B phone-top, and 58,319 B phone-bottom captures were reviewed, marked `-revied`, "
    "and removed with exact reviewed-scratch plan/apply. Only a local stub and synthetic WAVs were used; no "
    "model/dependency was downloaded or run, and no real-model performance or human listening was measured."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser phone DeFormer session, keyboard, and responsive review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md A/B practice-loop, local audio, and responsive/accessibility rows; "
            "the optional DeFormer flow uses its checked-in loopback stub for browser acceptance."
        ),
        "runtime": (
            "HeadlessChrome 151 on Linux at 800x900 and 390x844, muted output, local stub service, and synthetic "
            "48 kHz mono WAVs created in the browser test. No model checkpoint or dependency download."
        ),
    },
    "feature": (
        "Review phone DeFormer Clear while an isolated stem and A–B loop are playing, fresh-source reset, "
        "re-separation, concise status/details disclosure, actual keyboard focus, target sizes, and scrolling."
    ),
    "verification": {
        "automated": (
            "`make -s web-build` passes (Emscripten 7.0.0; approximately 3m15s). The focused browser targets "
            "reuse that successful build with `UI14F70_REVIEW_BUILD=` and `UI14F71_REVIEW_BUILD=`. Ten DeFormer "
            "adapter tests and five loopback-service tests pass. HeadlessChrome passes tablet 800x900 and phone "
            "390x844 top/bottom captures, with three A–B wraps and 201/211/193 checked finite, non-silent "
            "128-frame blocks respectively. Real Tab sequences verify visible focus on Clear and on the final "
            "Play Strings stem after traversing all 12 controls. `make -s web-js-check` and 18 locale tests pass."
        ),
        "visual_review": (
            "At 390x844, the status is a short one-line summary, the metrics disclosure stays closed until asked, "
            "and all 12 stem actions remain reachable by vertical scrolling under sticky navigation. Tablet 800x900 "
            "keeps the details expanded. Visible focus, 44px controls, local-only upload text, license text, and "
            "absence of horizontal overflow are checked. All three captures were inspected, marked `-revied`, "
            "and removed through exact reviewed-scratch plan/apply; no screenshot or video is tracked."
        ),
        "resources": (
            "The UI-only change does not modify audio processing, DSP, callback work, playback memory, or latency. "
            "A successful full WebAssembly build completed in about 3m15s. The existing tablet target began a "
            "redundant phony web-build; that second build was interrupted before test execution, then both review "
            "targets passed against the already successful build with their build prerequisite disabled. Stub "
            "timings do not establish model CPU/memory cost, real separation quality, or human listening."
        ),
        "repository_checks": (
            "The WebAssembly build, tablet and phone browser reviews, DeFormer adapter/service tests, `web-js-check`, "
            "localization (18/18), review-artifact (3/3), reviewed-scratch (10/10), `test-docs`, "
            "`research-verify`, and `git diff --check` pass. The direct `python3 -m json.tool` command was blocked "
            "by the command hook and was not retried; the project research verification is run separately."
        ),
        "publication": (
            "UI implementation and browser tests are published in `7d18e6b2d825172ede9e8963290e6a737e354c5e`; "
            "this crosswalk and research closeout is published in the following primary-branch commit."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Real-model DeFormer quality, startup, CPU/memory use, and measured latency remain unknown because this review used only a local stub.",
        "Native file-picker, OS screen-reader speech, physical output/listening, and target-device behavior remain manual or gated.",
    ],
    "qualification": (
        "The local service is a stub that writes synthetic aligned stems. Browser acceptance establishes session "
        "lifecycle, visible focus, responsive access, and existing-chain continuity only; it does not validate "
        "real-model inference, model performance, human listening, native picker behavior, or physical-device use."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser phone DeFormer session lifecycle and responsive review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f71" in line:
        raise ValueError("crosswalk row already contains UI-14f71")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("crosswalk row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_row(text, "| A/B practice-loop marking and playback |", PRACTICE_EVIDENCE)
    text = append_row(text, "| Open, choose local audio, configure output, and Play |", ISOLATION_EVIDENCE)
    return append_row(text, "| Verify responsive and accessible interaction |", RESPONSIVE_EVIDENCE)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [x] UI-14f70:")]
    if len(matches) != 1 or any("UI-14f71:" in line for line in lines):
        raise ValueError(f"expected one UI-14f70 entry and no UI-14f71; found {len(matches)}")
    lines.insert(matches[0] + 1, VISUAL_ITEM + "\n")
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f71 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (535, 303, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if "UI-14f70" not in crosswalk_text or "UI-14f71" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f70 state")
    if "UI-14f70" not in implementation_text or "UI-14f71" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected UI-14f70 state")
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
    result["previous_checkpoint_commit"] = PREVIOUS_CHECKPOINT_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f71 verifies concise mobile DeFormer status, on-demand run details, local-source reset, actual "
        "Tab focus through 12 stems, and phone/tablet responsiveness with a stub; real-model behavior and "
        "manual/device checks remain open."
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
        raise ValueError("serialized checkpoint differs from expected state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f71")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f70")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on the browser review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 536), ("active_goal_checkpoints", 304)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f71 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    if any(evidence not in crosswalk for evidence in (PRACTICE_EVIDENCE, ISOLATION_EVIDENCE, RESPONSIVE_EVIDENCE)) or VISUAL_ITEM not in implementation:
        raise ValueError("published crosswalk/checklist is missing UI-14f71 evidence")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f71 phone DeFormer clear/re-separate evidence verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    base, base_text, base_crosswalk, base_implementation = base_inputs()
    expected = updated_state(base)
    state_text = render_state_text(base_text, expected)
    crosswalk = update_crosswalk(base_crosswalk)
    implementation = update_implementation(base_implementation)
    if action == "plan":
        print("UI-14f71 closeout: completed 535 -> 536; active goal 303 -> 304; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    current = (
        STATE_PATH.read_text(encoding="utf-8"),
        CROSSWALK_PATH.read_text(encoding="utf-8"),
        IMPLEMENTATION_PATH.read_text(encoding="utf-8"),
    )
    planned = (state_text, crosswalk, implementation)
    base_current = (base_text, base_crosswalk, base_implementation)
    if action == "test":
        verify_state(expected)
        if current not in (base_current, planned):
            raise ValueError("a source document changed outside the guarded UI-14f71 plan")
        print("UI-14f71 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != base_current:
        if current == planned:
            print("UI-14f71 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f71 crosswalk and research checkpoint atomically per file.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f71_mobile_deformer_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
