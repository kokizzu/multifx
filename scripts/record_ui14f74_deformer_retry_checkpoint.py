#!/usr/bin/env python3
"""Record the mobile DeFormer separation-failure and retry browser review."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys

from record_ui14f72_mobile_deformer_details_checkpoint import (
    insert_record,
    read_at,
    replace_top_level_value,
    write_atomic,
)
from record_ui14f46_compact_scene_library_checkpoint import git


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CROSSWALK_PATH = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
IMPLEMENTATION_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-30"
BASE_COMMIT = "aa0ed4905df7b96e4f9e783c4ce6d313842b8174"
PREVIOUS_CHECKPOINT_COMMIT = "5cb17005109696f4a56b9560c74e8ffba9be7c83"
PREVIOUS_NAME = "Flagship phone DeFormer unavailable-runtime review — UI-14f73"
NAME = "Flagship phone DeFormer separation failure and retry review — UI-14f74"
NEXT_FEATURE = (
    "UI-14: continue the next unreviewed browser/WASM flow against FLAGSHIP_EFFECT_COMPARISON.md, one flow at a "
    "time, without repeating published rig, source/Play, preset, scene, or DeFormer coverage. Keep native picker, "
    "OS screen-reader, physical output/listening, and target-device checks manual or gated."
)
STATUS = (
    "At 390x844, a local fail-once DeFormer stub produces the existing polite separation-failure status; the "
    "selected and decoded source stays in place, Separate stays available to retry, Clear remains disabled, and "
    "no stale stem appears. The failure screenshot shows the error and retry action together below sticky "
    "navigation without horizontal overflow. The second local request succeeds with 12 aligned stems. No model "
    "or dependency was downloaded or run."
)
LOCAL_AUDIO_EVIDENCE = (
    " UI-14f74 reviews the 390x844 DeFormer retry path. The first local stub request fails; the selected WAV and "
    "decoded audio remain, a polite status says separation failed and directs the user to local server details, "
    "Clear stays disabled, and Separate remains enabled. The second request succeeds with 12 aligned stems. "
    "Request inspection confirms one status GET and exactly two separate POSTs."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f74 visually reviews the failure state below sticky navigation at 390x844: the error status and "
    "enabled Separate action are in view, the action is at least 44px high, Clear is disabled, and the page has "
    "no horizontal overflow. The 77,833 B capture was inspected, marked `-revied`, and removed through exact "
    "reviewed-scratch plan/apply (SHA256 `96e855ac87029df37edcec18f40773c1ff40c675f1ca8989101b09c89fb6fed2`)."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 11:50 (0:16) UI-14f74: `make -s UI14F74_REVIEW_BUILD= "
    "web-test-ui14f74-mobile-deformer-retry-review` passes at "
    "390x844. A checked-in fail-once local DeFormer stub first returns an inference error; the browser keeps the "
    "synthetic WAV and decoded audio selected, exposes the generic failure through its polite status without "
    "leaking the injected exception text, leaves Separate enabled, keeps Clear disabled, and shows zero stale "
    "stems. The exact failure-state screenshot was visually inspected, marked `-revied`, and removed by exact "
    "reviewed-scratch plan/apply (77,833 B; SHA256 "
    "`96e855ac87029df37edcec18f40773c1ff40c675f1ca8989101b09c89fb6fed2`). The next Separate action succeeds "
    "with 12 aligned stems. HeadlessChrome 151 used only a local service stub and synthetic 48 kHz mono audio; "
    "no model or dependency was downloaded or run. No production DSP or callback behavior changed."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship mobile DeFormer separation failure and retry review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md local audio and responsive/accessibility rows; optional DeFormer "
            "keeps its existing local-only and installed-checkpoint requirements."
        ),
        "runtime": (
            "HeadlessChrome 151 on Linux at 390x844, muted output, a 127.0.0.1 loopback fail-once stub, and one "
            "synthetic 48 kHz mono WAV generated in the browser test."
        ),
    },
    "feature": (
        "Exercise a failed local DeFormer separation through the normal browser controls, inspect its mobile "
        "feedback and preserved retry state, then retry against the same local stub."
    ),
    "verification": {
        "automated": (
            "`make -s UI14F74_REVIEW_BUILD= web-test-ui14f74-mobile-deformer-retry-review` passes: 10 adapter "
            "tests, 5 local-service tests, web-js-check, and HeadlessChrome 151. The injected first failure is "
            "followed by exactly one successful retry returning 12 aligned stems. The page retains the selected "
            "local source and reports its generic server-detail message through role=status / aria-live=polite; "
            "the retry action is enabled and Clear stays disabled."
        ),
        "visual_review": (
            "The 390x844 failure-state capture places the polite error and enabled Separate action below sticky "
            "navigation. Separate is at least 44px high, Clear is disabled, and there is no horizontal overflow. "
            "The 77,833 B screenshot was visually reviewed, marked `-revied`, and removed through exact reviewed-"
            "scratch plan/apply; SHA256 96e855ac87029df37edcec18f40773c1ff40c675f1ca8989101b09c89fb6fed2."
        ),
        "resources": (
            "Only a local fake runner and synthetic WAV were used. No model, dependency, external service, or audio "
            "download was used. The failure and retry run outside the audio callback; production DSP, effect state, "
            "callback CPU, and playback latency are unchanged."
        ),
        "repository_checks": (
            "`make -s web-js-check`, `make -s test-ui-review-artifact test-reviewed-scratch`, `make -s test-docs`, "
            "`make -s research-verify`, and `git diff --check` pass. The test harness initially assumed the raw "
            "stub exception was shown and that the base handler recorded API paths; both assumptions were corrected "
            "to verify the sanitized UI message and explicitly record GET/POST requests."
        ),
        "publication": (
            "The browser regression and review target are published in "
            "`aa0ed4905df7b96e4f9e783c4ce6d313842b8174`; crosswalk and research closeout follow on main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Real DeFormer quality, model inference speed, CPU/RAM/VRAM, and human stem listening remain unverified.",
        "Native picker, OS screen-reader speech, physical endpoint/listening, and target-device behavior remain manual or gated.",
    ],
    "qualification": (
        "The fail-once local runner verifies browser error feedback and retry mechanics, not real-model separation "
        "quality, machine-specific performance, human listening, or physical-device behavior."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship mobile DeFormer separation failure and retry review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f74" in line:
        raise ValueError("crosswalk row already contains UI-14f74")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("crosswalk row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_row(text, "| Open, choose local audio, configure output, and Play |", LOCAL_AUDIO_EVIDENCE)
    return append_row(text, "| Verify responsive and accessible interaction |", RESPONSIVE_EVIDENCE)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f74:")]
    if len(matches) != 1 or any(line.startswith("- [x] UI-14f74:") for line in lines):
        raise ValueError(f"expected one pending UI-14f74 item; found {len(matches)}")
    ending = "\n" if lines[matches[0]].endswith("\n") else ""
    lines[matches[0]] = VISUAL_ITEM + ending
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")) or head != BASE_COMMIT:
        raise ValueError("fetch and synchronize the published UI-14f74 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (538, 306, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if "UI-14f73" not in crosswalk_text or "UI-14f74" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f73 state")
    if implementation_text.count("- [ ] UI-14f74:") != 1 or "- [x] UI-14f74:" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected pending UI-14f74 state")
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
        " UI-14f74 confirms that a failed DeFormer request leaves the selected source available and exposes an "
        "enabled retry; a second local request succeeds. The failure-state viewport was captured and reviewed."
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
        raise ValueError("serialized checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f74")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f73")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on browser flow review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 539), ("active_goal_checkpoints", 307)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f74 insertion")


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
    if any(evidence not in crosswalk for evidence in (LOCAL_AUDIO_EVIDENCE, RESPONSIVE_EVIDENCE)):
        raise ValueError("published crosswalk is missing UI-14f74 evidence")
    if VISUAL_ITEM not in implementation:
        raise ValueError("published checklist is missing the completed UI-14f74 item")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f74 DeFormer failure/retry review verified on synchronized main.")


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
        print("UI-14f74 closeout: completed 538 -> 539; active goal 306 -> 307; preserve 19 independent items.")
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
            raise ValueError("a source document changed outside the guarded UI-14f74 plan")
        print("UI-14f74 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != base_current:
        if current == planned:
            print("UI-14f74 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f74 crosswalk, checklist, and research checkpoint atomically per file.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f74_deformer_retry_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
