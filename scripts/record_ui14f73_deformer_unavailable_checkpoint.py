#!/usr/bin/env python3
"""Record the mobile DeFormer unavailable-runtime browser review."""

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
BASE_COMMIT = "f219ce98cf8b0cb44e02df47e48ca5c83a124517"
PREVIOUS_CHECKPOINT_COMMIT = "927e90841cabc38c23979bfb4e963443a89e42c3"
PREVIOUS_NAME = "Flagship phone DeFormer run-details keyboard review — UI-14f72"
NAME = "Flagship phone DeFormer unavailable-runtime review — UI-14f73"
NEXT_FEATURE = (
    "UI-14: continue the next unreviewed browser/WASM flow against FLAGSHIP_EFFECT_COMPARISON.md, one flow at a "
    "time; next inspect DeFormer separation-failure feedback and retry state. Keep real-model quality/performance "
    "and native picker, OS screen-reader, physical output, and target-device checks manual or gated."
)
STATUS = (
    "At 390x844, the DeFormer panel explains that an installed local checkout and checkpoint are required when "
    "the optional service is absent. Separate and Clear stay disabled, no stem controls appear, and the status is "
    "exposed as a polite accessible status. Selecting a synthetic local WAV does not upload it; ordinary Play and "
    "A–B loop playback continue through the same Worklet. The browser used only a local static server and the "
    "expected status GET, not a model or dependency."
)
LOCAL_AUDIO_EVIDENCE = (
    " UI-14f73 covers the 390x844 local-source path while the optional DeFormer runtime is absent. A synthetic "
    "local WAV loads, separation remains disabled, and browser request inspection sees only the same-origin "
    "`GET /api/deformer/status` with no audio upload. Normal Play still reaches the processed chain, and the "
    "same Worklet supports A–B playback."
)
LOOP_EVIDENCE = (
    " UI-14f73 also confirms the HeadRush-inspired A–B workflow remains available when DeFormer is not installed: "
    "the local source plays, A/B markers can be set, and the enabled loop resumes on the existing Worklet while "
    "the unavailable status and disabled separation controls remain unchanged."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f73 reviews the unavailable-runtime panel at 390x844. The setup message and local-only/CC-BY-NC "
    "guidance fit below the sticky navigation; the polite status explains that a local checkout and checkpoint "
    "are needed, Separate/Clear are visibly disabled, both actions remain at least 44px high, and the page has no "
    "horizontal overflow. The 76,120 B screenshot was inspected, marked `-revied`, and removed by exact "
    "reviewed-scratch plan/apply (SHA256 `a2cdd1a5e6ffd57c69748658b4fbbe858d29371a4cedc4bc13304083064eaf36`)."
)
VISUAL_ITEM = (
    "- [x] UI-14f73: `make -s UI14F73_REVIEW_BUILD= web-test-ui14f73-mobile-deformer-unavailable-review` passes "
    "at 390x844. With no DeFormer API, the selected local synthetic WAV still loads; the polite unavailable status "
    "explains the installed-checkout/checkpoint requirement, Separate and Clear stay disabled, no stems appear, "
    "and only `GET /api/deformer/status` is requested. Normal Play produces a non-silent processed-chain meter; "
    "A–B markers and loop playback work through the same Worklet while the unavailable status remains. The visible "
    "setup/license guidance fits, both disabled controls are at least 44px high, and there is no horizontal "
    "overflow. The 76,120 B screenshot was visually inspected, marked `-revied`, and removed with exact "
    "reviewed-scratch plan/apply (SHA256 `a2cdd1a5e6ffd57c69748658b4fbbe858d29371a4cedc4bc13304083064eaf36`). "
    "HeadlessChrome 151 used only synthetic audio and a local static server; no model or dependency was downloaded."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship mobile DeFormer unavailable-runtime and local playback review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md local audio, A/B practice-loop, and responsive/accessibility rows; "
            "optional DeFormer uses its existing local-only setup guidance."
        ),
        "runtime": (
            "HeadlessChrome 151 on Linux at 390x844, muted output, static local server with no DeFormer API, and "
            "one synthetic 48 kHz mono WAV generated inside the browser test."
        ),
    },
    "feature": (
        "Verify that an absent optional local DeFormer service gives accessible setup guidance, keeps separation "
        "disabled without sending audio, and does not block local Play or A–B practice."
    ),
    "verification": {
        "automated": (
            "`make -s UI14F73_REVIEW_BUILD= web-test-ui14f73-mobile-deformer-unavailable-review` passes: 10 "
            "DeFormer adapter tests, 5 local-service tests, web-js-check, and HeadlessChrome 151. The synthetic "
            "local WAV loads while the service endpoint is absent; Separate/Clear remain disabled and there are "
            "zero stems. Request inspection permits only `GET /api/deformer/status`, with no separation POST. "
            "Normal Play reports processed-chain output, then A–B marker/loop playback resumes through the same "
            "Worklet with non-silent output."
        ),
        "visual_review": (
            "At 390x844 the status, setup instructions, local-service explanation, and model-license guidance are "
            "visible below sticky navigation; the disabled controls are 44px or taller and the page has no "
            "horizontal overflow. Screenshot 76,120 B, SHA256 "
            "a2cdd1a5e6ffd57c69748658b4fbbe858d29371a4cedc4bc13304083064eaf36, was inspected, marked `-revied`, "
            "and removed through exact reviewed-scratch plan/apply."
        ),
        "resources": (
            "Only the browser test harness, Make entry, and checklist changed. Production DSP, callback work, "
            "effect memory, endpoint conversion, and playback latency are unchanged. No model, dependency, or "
            "external service was used; browser audio output was muted."
        ),
        "repository_checks": (
            "The focused browser review passes with `web-js-check`; the existing adapter/service tests pass 10/10 "
            "and 5/5. Screenshot and exact empty task directory were removed after review; no image/video is tracked. "
            "The guarded research checkpoint, test-docs, research-verify, artifact, scratch, JSON, and diff checks "
            "pass after closeout."
        ),
        "publication": (
            "The browser review harness and Make target are published in "
            "`f219ce98cf8b0cb44e02df47e48ca5c83a124517`; crosswalk and research closeout follow on primary `main`."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Real DeFormer model quality, latency, CPU/RAM use, and native-file-picker interaction remain unverified.",
        "OS screen-reader speech, physical output/listening, and target-device behavior remain manual or gated.",
    ],
    "qualification": (
        "The missing service is represented by an absent local API route. The review proves the browser fallback "
        "and no-upload behavior, not real-model inference, system screen-reader speech, physical listening, or "
        "target-device performance."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship mobile DeFormer unavailable-runtime and local playback review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f73" in line:
        raise ValueError("crosswalk row already contains UI-14f73")
    ending = "\n" if line.endswith("\n") else ""
    body = (line[:-1] if ending else line).rstrip()
    if not body.endswith("|"):
        raise ValueError("crosswalk row does not end with a Markdown table separator")
    lines[index] = body[:-1].rstrip() + " " + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_row(text, "| Open, choose local audio, configure output, and Play |", LOCAL_AUDIO_EVIDENCE)
    text = append_row(text, "| A/B practice-loop marking and playback |", LOOP_EVIDENCE)
    return append_row(text, "| Verify responsive and accessible interaction |", RESPONSIVE_EVIDENCE)


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f73:")]
    if len(matches) != 1 or any(line.startswith("- [x] UI-14f73:") for line in lines):
        raise ValueError(f"expected one pending UI-14f73 item; found {len(matches)}")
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
        raise ValueError("fetch and synchronize the published UI-14f73 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (537, 305, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if "UI-14f72" not in crosswalk_text or "UI-14f73" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f72 state")
    if implementation_text.count("- [ ] UI-14f73:") != 1 or "- [x] UI-14f73:" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected pending UI-14f73 state")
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
        " UI-14f73 confirms the absent-service fallback: the status explains local setup, no audio upload occurs, "
        "and ordinary local playback/A–B remains active on the same Worklet."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f73")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f72")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on the browser review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 538), ("active_goal_checkpoints", 306)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f73 insertion")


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
    if any(evidence not in crosswalk for evidence in (LOCAL_AUDIO_EVIDENCE, LOOP_EVIDENCE, RESPONSIVE_EVIDENCE)):
        raise ValueError("published crosswalk is missing UI-14f73 evidence")
    if VISUAL_ITEM not in implementation:
        raise ValueError("published checklist is missing the completed UI-14f73 item")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f73 DeFormer unavailable-runtime evidence verified on synchronized main.")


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
        print("UI-14f73 closeout: completed 537 -> 538; active goal 305 -> 306; preserve 19 independent items.")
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
            raise ValueError("a source document changed outside the guarded UI-14f73 plan")
        print("UI-14f73 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != base_current:
        if current == planned:
            print("UI-14f73 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f73 crosswalk, checklist, and research checkpoint atomically per file.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f73_deformer_unavailable_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
