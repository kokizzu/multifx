#!/usr/bin/env python3
"""Record the mobile DeFormer runtime-recovery browser review."""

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
BASE_COMMIT = "64d4762f67548dfab2ca3e6e225f7dc948bdb4d2"
PREVIOUS_CHECKPOINT_COMMIT = "d86b1554b1d2c0d939b9fe0f8986dd9664f7eee9"
PREVIOUS_NAME = "Flagship phone DeFormer separation failure and retry review — UI-14f74"
NAME = "Flagship phone DeFormer runtime startup recovery review — UI-14f75"
NEXT_FEATURE = (
    "UI-14: continue one eligible browser/WASM flow from FLAGSHIP_EFFECT_COMPARISON.md; next review the next "
    "remaining UI-14c chain-edit interaction. Keep the previously rejected Pedal Range request and all "
    "native-device/manual gates closed."
)
STATUS = (
    "At 390x844, a page that first reports the optional local DeFormer service unavailable exposes a focused "
    "Check local runtime action. A second local status GET detects a service that started after page load without "
    "reloading or uploading the selected WAV. The active A–B loop keeps its source, markers, and Worklet; 18 "
    "finite, non-silent 128-frame processed blocks are observed during the check. Separation becomes available "
    "with no stale stem session."
)
LOCAL_AUDIO_EVIDENCE = (
    " UI-14f75 adds an in-panel Check local runtime action after the initial unavailable status. The user-triggered "
    "second local status GET detects a later-started service without reload or audio upload; the selected WAV, "
    "active A–B source/markers, and existing Worklet remain in place. Eighteen finite, non-silent 128-frame "
    "processed blocks were observed during the status check."
)
RESPONSIVE_EVIDENCE = (
    " UI-14f75 reviews the recovered 390x844 state below sticky navigation: the ready status and Check local "
    "runtime action are visible, trusted Chromium Tab gives that action visible focus, all three service actions "
    "are at least 44px high, and there is no horizontal overflow. The 73,156 B capture was inspected, marked "
    "`-revied`, and removed by exact reviewed-scratch plan/apply (SHA256 "
    "`0e66ad75d7fbfb49bec28cb62b50544e29a8e40795295df0a5ff4bd8c1042408`)."
)
VISUAL_ITEM = (
    "- [x] 2026-12-30 12:25 (0:22) UI-14f75: `make -s UI14F75_REVIEW_BUILD= "
    "web-test-ui14f75-mobile-deformer-startup-recovery-review` passes at 390x844. A checked-in local stub "
    "returns unavailable for the page-load status request and ready for the in-page Check local runtime action. "
    "The selected synthetic WAV and active A–B loop stay on the same source and Worklet; 18 finite, non-silent "
    "128-frame processed blocks pass while the service check completes. Separate becomes enabled without a "
    "stale session. Trusted Chromium Tab leaves visible focus on the check action; all three actions are at least "
    "44px high and the page has no horizontal overflow. The fresh 73,156 B screenshot was inspected, marked "
    "`-revied`, and removed through exact reviewed-scratch plan/apply (SHA256 "
    "`0e66ad75d7fbfb49bec28cb62b50544e29a8e40795295df0a5ff4bd8c1042408`). HeadlessChrome 151 used a local "
    "status stub and synthetic 48 kHz mono audio; no model or dependency was downloaded or run."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship mobile DeFormer runtime startup recovery review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md local audio and responsive/accessibility rows; the optional DeFormer "
            "feature remains local-only and requires a user-installed checkout and checkpoint."
        ),
        "runtime": (
            "HeadlessChrome 151 on Linux at 390x844, muted output, a 127.0.0.1 loopback status stub, and one "
            "synthetic 48 kHz mono WAV created in the browser test."
        ),
    },
    "feature": (
        "Recover the optional DeFormer panel after its page-load service check reports unavailable; keep local "
        "audio and active A–B playback continuous while the user retries the local runtime check."
    ),
    "verification": {
        "automated": (
            "`make -s UI14F75_REVIEW_BUILD= web-test-ui14f75-mobile-deformer-startup-recovery-review` passes: "
            "10 adapter tests, 5 loopback-service tests, 18 locale tests, web-js-check, and HeadlessChrome 151. "
            "The first status GET returns unavailable; the button makes exactly one additional status GET and the "
            "stub then reports ready. The selected local WAV and active A–B source, loop points, and Worklet are "
            "preserved. Eighteen processed 128-frame blocks have nonzero input/output peaks and zero invalid "
            "samples. Separate becomes enabled, Clear stays disabled, and no stem session is fabricated."
        ),
        "visual_review": (
            "The 390x844 screenshot shows the recovered ready status, local-service and license guidance, "
            "keyboard-focused Check local runtime action, and the service actions below sticky navigation. All "
            "three actions are at least 44px high and the document has no horizontal overflow. The 73,156 B "
            "capture was inspected, marked `-revied`, and removed through exact reviewed-scratch plan/apply; "
            "SHA256 0e66ad75d7fbfb49bec28cb62b50544e29a8e40795295df0a5ff4bd8c1042408."
        ),
        "resources": (
            "Only a local status stub and synthetic WAV were used. No model, dependency, external service, or audio "
            "download was used. The explicit status GET runs outside the audio callback; DSP, effect state, "
            "callback CPU, PCM conversion, and playback latency are unchanged. The first cold WebAssembly build "
            "completed before browser dispatch was corrected; its exact start time was not captured. Subsequent "
            "warm review runs reused the build and completed in about two seconds."
        ),
        "repository_checks": (
            "The focused browser target and `git diff --check` pass. `make -s test-ui-review-artifact "
            "test-reviewed-scratch test-docs research-verify`, `jq empty research-state.json`, and the focused "
            "DeFormer adapter/service and localization checks pass; after this closeout, research verification "
            "expects 540 completed checkpoints, 308 active-goal checkpoints, and the unchanged 19-item queue."
        ),
        "publication": (
            "The in-page recovery control and automated browser review are published in "
            "`64d4762f67548dfab2ca3e6e225f7dc948bdb4d2`; the research and crosswalk closeout is the following "
            "primary-branch commit."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Real DeFormer model startup/restart, separation quality, inference speed, CPU/RAM/VRAM, and stem listening remain unverified.",
        "Native picker, OS screen-reader speech, physical output/listening, and target-device behavior remain manual or gated.",
    ],
    "qualification": (
        "The local stub verifies browser recovery, focus, and continuous playback only. It does not validate real "
        "DeFormer inference, model quality or performance, OS screen-reader speech, human listening, or physical "
        "device behavior."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
CURRENT: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship mobile DeFormer runtime startup recovery review",
    "status": STATUS,
}


def append_row(text: str, prefix: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row beginning {prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if "UI-14f75" in line:
        raise ValueError("crosswalk row already contains UI-14f75")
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
    matches = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f75:")]
    if len(matches) != 1 or any(line.startswith("- [x] UI-14f75:") for line in lines):
        raise ValueError(f"expected one pending UI-14f75 item; found {len(matches)}")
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
        raise ValueError("fetch and synchronize the published UI-14f75 implementation checkpoint first")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (539, 307, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if "UI-14f74" not in crosswalk_text or "UI-14f75" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected UI-14f74 state")
    if implementation_text.count("- [ ] UI-14f75:") != 1 or "- [x] UI-14f75:" in implementation_text:
        raise ValueError("published implementation checklist is not at the expected pending UI-14f75 state")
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
        " UI-14f75 verifies a user-triggered local status recheck after startup, preserving the selected audio and "
        "same active A–B Worklet playback while the service becomes available."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f75")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("previous checkpoint commit does not match published UI-14f74")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not remain on browser flow review")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    for key, count in (("completed_checkpoints", 540), ("active_goal_checkpoints", 308)):
        rows = state.get(key)
        if not isinstance(rows, list) or len(rows) != count or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not contain the expected UI-14f75 insertion")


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
        raise ValueError("published crosswalk is missing UI-14f75 evidence")
    if VISUAL_ITEM not in implementation:
        raise ValueError("published checklist is missing the completed UI-14f75 item")
    if json.loads(STATE_PATH.read_text(encoding="utf-8")) != state:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f75 DeFormer startup-recovery evidence verified on synchronized main.")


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
        print("UI-14f75 closeout: completed 539 -> 540; active goal 307 -> 308; preserve 19 independent items.")
        print(f"Next browser flow: {NEXT_FEATURE}")
        return
    current = (
        STATE_PATH.read_text(encoding="utf-8"),
        CROSSWALK_PATH.read_text(encoding="utf-8"),
        IMPLEMENTATION_PATH.read_text(encoding="utf-8"),
    )
    planned = (state_text, crosswalk, implementation)
    published = (base_text, base_crosswalk, base_implementation)
    if action == "test":
        verify_state(expected)
        if current not in (published, planned):
            raise ValueError("a source document changed outside the guarded UI-14f75 plan")
        print("UI-14f75 crosswalk, state insertion, round-trip, and 19-item queue checks pass.")
        return
    if current != published:
        if current == planned:
            print("UI-14f75 apply: guarded closeout is already applied locally; publish before verification.")
            return
        raise ValueError("a source document changed; inspect before applying")
    write_atomic(CROSSWALK_PATH, crosswalk)
    write_atomic(IMPLEMENTATION_PATH, implementation)
    write_atomic(STATE_PATH, state_text)
    print("Applied UI-14f75 crosswalk, checklist, and research checkpoint atomically per file.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f75_deformer_recovery_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(str(error)) from error
