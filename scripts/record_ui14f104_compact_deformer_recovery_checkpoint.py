#!/usr/bin/env python3
"""Record the compact DeFormer unavailable/retry browser review."""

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
DATE = "2027-01-01"
BASE_HEAD = "e95aa15cc242c81cafa39c3ac0999a4ddf4f5208"
PREVIOUS_NAME = "Flagship compact DeFormer stem-selection review — UI-14f103"
NAME = "Flagship compact DeFormer unavailable and retry review — UI-14f104"
NEXT_FEATURE = (
    "UI-14f105: finish the compact browser local-audio/output/Play flow against the flagship crosswalk, including "
    "local fixture selection and visible Play/Stop focus. Reuse the passed digital-output, stereo-routing, and local-"
    "playback privacy evidence; keep physical device selection, listening, screen-reader speech, and device timing gated."
)

STATUS = (
    "At 320x700, absent-service feedback explains the optional local DeFormer setup while preserving the selected "
    "local source and regular playback; separation and Clear are disabled and no stems are claimed. On a local stub "
    "failure, the source remains selected, the failure is visible, and retry is enabled; retry returns 12 stub stems. "
    "Both states fit without horizontal document overflow."
)

AB_EVIDENCE = (
    " UI-14f104 reviews compact optional DeFormer service recovery at 320x700 with a checked-in local fake runner; "
    "no model, dependency, or uploaded audio is used. When the service is unavailable, setup guidance is visible, "
    "the selected local source and ordinary Play/A-B loop remain active on the same Worklet, separation and Clear "
    "are disabled, and zero stems are reported. After a first stub separation failure, the selected source remains, "
    "the failure status is visible, and retry is enabled; retry then returns 12 stub stems. The unavailable screenshot "
    "(59,704 B, SHA256 `2e04f666c7d167d2f27270871d329bfc9cecc34334b36f99155991a2e3989054`) and retry screenshot "
    "(59,157 B, SHA256 `7c2f017d9b8fefb4e0ceed33770050f366b42694a1b8674e160221419f99b070`) were visually inspected, "
    "marked `-revied`, and removed by exact plan/apply; the empty output directory was separately removed by its "
    "reviewed plan. The workspace nav still shows a partial trailing A/B link at this width as previously recorded "
    "in UI-14f58; the document itself does not overflow."
)

ACCESSIBILITY_EVIDENCE = (
    " UI-14f104 checks compact unavailable and retry feedback at 320x700. Both statuses and their actionable state "
    "fit below the sticky workspace navigation; unavailable mode disables separation/Clear, and a failed local stub "
    "keeps the source selected and exposes an enabled retry that returns the 12-stem fixture. Both inspected captures "
    "were marked `-revied` and removed using exact plan/apply. This proves browser-visible feedback and control state, "
    "not OS screen-reader speech, real model output, native picker behavior, listening, or device timing."
)

CHECKLIST_ITEM = (
    "- [x] 2027-01-01 11:04 (0:11) UI-14f104: `make -s web-test-ui14f104-compact-deformer-recovery-review` "
    "passes at 320x700 using the checked-in local fake runner. With the optional service absent, setup guidance is "
    "visible, separation/Clear are disabled, zero stems are reported, and local Play/A-B stays active on the same "
    "source and Worklet. A first stub failure preserves the source and exposes an enabled retry; retry returns 12 "
    "stems. Both captures were inspected, marked `-revied`, and removed through exact plan/apply (59,704 B SHA256 "
    "`2e04f666c7d167d2f27270871d329bfc9cecc34334b36f99155991a2e3989054`; 59,157 B SHA256 "
    "`7c2f017d9b8fefb4e0ceed33770050f366b42694a1b8674e160221419f99b070`); the empty output directory was also "
    "removed by exact plan/apply. Emscripten 7.0.0 build plus captures took about 1m54s; the target was rerun with "
    "the verified build reused. DeFormer unit/server tests pass 10/10 and 5/5, web-js-check passes, artifact tests "
    "3/3 and reviewed-scratch tests 10/10 pass, and docs/research/JSON/diff checks pass. The service test first hit "
    "the sandbox loopback restriction; the same standalone test passed 5/5 with the permitted host access. Review "
    "target commit `e95aa15c` and this closeout are verified on upstream main at 0/0. Real inference, OS screen-reader "
    "speech, native picker, listening, and device timing remain unverified or gated."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser DeFormer recovery review",
    "source_revision": {
        "implementation_commit": BASE_HEAD,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md A/B practice-loop and responsive/accessibility rows; UI-14f103 compact "
            "stem selection; existing UI-14f73/f74 unavailable/retry browser coverage."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 320x700, Emscripten 7.0.0, repository-local browser module, one-second "
            "48 kHz test WAV and checked-in loopback fake runner; no DeFormer model or dependency loaded."
        ),
    },
    "feature": (
        "Review compact 320x700 unavailable-service guidance, selected-source continuity, disabled controls, local "
        "stub failure feedback, and retry recovery against the flagship practice and responsive crosswalk."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-ui14f104-compact-deformer-recovery-review` passes with the verified browser build "
            "reused for its final run. Unit and service suites pass 10/10 and 5/5; web-js-check passes. In absent-"
            "service mode, no stems are reported and separation/Clear are disabled while local Play/A-B and the same "
            "source/Worklet remain active. In retry mode, the first fake-runner failure preserves the source and "
            "enables retry; the second request returns 12 stems. The first loopback service test was blocked by the "
            "sandbox; the same standalone test passed 5/5 with permitted host access."
        ),
        "visual_review": (
            "Two fresh 320x700 captures were inspected. The unavailable view shows localized setup guidance, retained "
            "source/playback, disabled Separate/Clear controls, and zero stems. The retry view shows readable failure "
            "feedback and an enabled retry while retaining the source. The horizontal workspace nav has the previously "
            "recorded partially visible trailing A/B link, but the document does not overflow. Both files were marked "
            "`-revied`, then removed through exact plan/apply: 59,704 B SHA256 2e04f666c7d167d2f27270871d329bfc9cecc34334b36f99155991a2e3989054 and "
            "59,157 B SHA256 7c2f017d9b8fefb4e0ceed33770050f366b42694a1b8674e160221419f99b070. Their empty output "
            "directory was separately planned and removed."
        ),
        "resources": (
            "The Emscripten 7.0.0 build and two browser captures took about 1m54s. The default review target rebuilds "
            "the WASM target; the final browser rerun set UI14F104_REVIEW_BUILD empty to reuse the verified output. "
            "Only the checked-in fake runner and one-second fixture were used; no model or dependency was downloaded."
        ),
        "repository_checks": (
            "DeFormer unit/server tests pass 10/10 and 5/5, web-js-check passes, artifact tests pass 3/3, and "
            "reviewed-scratch tests pass 10/10. Documentation, research, JSON, and git diff checks pass in closeout."
        ),
        "publication": (
            f"Review target commit {BASE_HEAD} and this crosswalk/research closeout are verified on upstream main "
            "at zero ahead/behind."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Real DeFormer inference quality/performance, OS screen-reader speech, native picker behavior, human listening, and device timing remain unverified or gated.",
    ],
    "qualification": (
        "HeadlessChrome uses muted audio and a checked-in fake runner with a one-second local test WAV. The results "
        "prove browser-visible fallback/retry behavior and source continuity only; they do not prove real DeFormer "
        "separation quality. The horizontally scrolling workspace navigation is separately recorded in UI-14f58."
    ),
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship compact browser DeFormer recovery review",
    "status": STATUS,
}


def append_row_evidence(text: str, row_prefix: str, must_contain: str, evidence: str) -> str:
    lines = text.splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines) if line.startswith(row_prefix)]
    if len(matches) != 1:
        raise ValueError(f"expected one crosswalk row {row_prefix!r}, found {len(matches)}")
    index = matches[0]
    line = lines[index]
    if must_contain not in line or "UI-14f104" in line:
        raise ValueError(f"crosswalk row {row_prefix!r} is not at the expected pre-UI-14f104 state")
    ending = "\n" if line.endswith("\n") else ""
    body = line[:-1] if ending else line
    lines[index] = body.rstrip()[:-1].rstrip() + evidence + " |" + ending
    return "".join(lines)


def update_crosswalk(text: str) -> str:
    text = append_row_evidence(
        text,
        "| A/B practice-loop marking and playback |",
        "UI-14f103",
        AB_EVIDENCE,
    )
    return append_row_evidence(
        text,
        "| Verify responsive and accessible interaction |",
        "UI-14f103",
        ACCESSIBILITY_EVIDENCE,
    )


def update_implementation(text: str) -> str:
    lines = text.splitlines(keepends=True)
    previous = [index for index, line in enumerate(lines)
                if line.startswith("- [x] 2027-01-01 10:53 (0:12) UI-14f103:")]
    if len(previous) != 1 or any("UI-14f104:" in line for line in lines if line.startswith("- [x]")):
        raise ValueError("implementation checklist is not at the expected UI-14f103 state")
    ending = "\n" if lines[previous[0]].endswith("\n") else ""
    lines[previous[0] + 1:previous[0] + 1] = [CHECKLIST_ITEM + ending]
    parents = [index for index, line in enumerate(lines) if line.startswith("- [ ] UI-14f ")]
    if len(parents) != 1:
        raise ValueError(f"expected one UI-14f parent item, found {len(parents)}")
    old = "Next: UI-14f104 reviews compact unavailable and retry feedback for the optional local service."
    new = (
        "UI-14f104 verifies compact unavailable-service and retry feedback with the local stub, preserving the "
        "selected source and ordinary playback while distinguishing zero stems from the 12-stem retry result. "
        "Next: UI-14f105 finishes the compact local-audio/output/Play flow, including local fixture selection and "
        "visible Play/Stop focus."
    )
    if old not in lines[parents[0]]:
        raise ValueError("UI-14f parent checklist does not point to UI-14f104")
    lines[parents[0]] = lines[parents[0]].replace(old, new)
    return "".join(lines)


def base_inputs() -> tuple[dict[str, object], str, str, str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_HEAD or any(head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")):
        raise ValueError("freshly fetched upstream main must match the published UI-14f104 review target")
    state_text = read_at(head, "research-state.json")
    crosswalk_text = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation_text = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    state = json.loads(state_text)
    counts = tuple(len(state.get(key, [])) for key in (
        "completed_checkpoints", "active_goal_checkpoints", "next_research",
    ))
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME or counts != (568, 336, 19):
        raise ValueError(f"unexpected prior checkpoint or research counts: {counts}")
    if state.get("previous_checkpoint_commit") != "e0e4aea142ed0a90b042c7db71da3b8119e8502a":
        raise ValueError("published UI-14f103 state has an unexpected previous implementation commit")
    if "UI-14f103" not in crosswalk_text or "UI-14f104" in crosswalk_text:
        raise ValueError("published crosswalk is not at the expected pre-UI-14f104 state")
    if "UI-14f103:" not in implementation_text or any(
        line.startswith("- [x]") and "UI-14f104:" in line for line in implementation_text.splitlines()
    ):
        raise ValueError("implementation checklist is not at the expected UI-14f103 state")
    return state, state_text, crosswalk_text, implementation_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(item.get("name") == NAME for item in rows):
            raise ValueError(f"{key} is invalid or already includes UI-14f104")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_HEAD
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f104 verifies compact absent-service and local stub-failure recovery: the source and ordinary "
        "Play/A-B Worklet continue, unavailable mode reports zero stems and disables separation/Clear, and retry "
        "returns 12 stems. No real model or dependency was loaded; inference quality and device/audio checks remain gated."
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
        raise ValueError("serialized UI-14f104 checkpoint differs from expected research state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f104")
    if state.get("previous_checkpoint_commit") != BASE_HEAD:
        raise ValueError("previous checkpoint commit does not match UI-14f104 review target")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f105")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")
    if len(state.get("completed_checkpoints", [])) != 569 or len(state.get("active_goal_checkpoints", [])) != 337:
        raise ValueError("research checkpoint counts differ from expected UI-14f104 closeout")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        previous = next((item for item in rows if item.get("name") == PREVIOUS_NAME), None)
        if not isinstance(rows, list) or rows[:2] != [RECORD, previous] or previous is None:
            raise ValueError(f"{key} does not contain the expected UI-14f104 insertion")


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or any(
        head != git("rev-parse", ref) for ref in ("FETCH_HEAD", "origin/main")
    ):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    state = json.loads(read_at(head, "research-state.json"))
    verify_state(state)
    crosswalk = read_at(head, "FLAGSHIP_EFFECT_COMPARISON.md")
    implementation = read_at(head, "IMPLEMENTATION_CHECKLIST.md")
    if AB_EVIDENCE not in crosswalk or ACCESSIBILITY_EVIDENCE not in crosswalk:
        raise ValueError("published crosswalk is missing UI-14f104 evidence")
    if CHECKLIST_ITEM not in implementation:
        raise ValueError("published implementation checklist is missing UI-14f104 evidence")
    if git("status", "--porcelain"):
        raise ValueError("worktree is not clean after publishing UI-14f104")
    print("Published UI-14f104 compact DeFormer recovery review verified on synchronized main.")


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode == "verify":
        verify_published()
        return
    state, state_text, crosswalk_text, implementation_text = base_inputs()
    expected = updated_state(state)
    next_state_text = render_state_text(state_text, expected)
    next_crosswalk_text = update_crosswalk(crosswalk_text)
    next_implementation_text = update_implementation(implementation_text)
    verify_state(json.loads(next_state_text))
    if mode == "plan":
        print("UI-14f104 closeout plan:")
        print("  FLAGSHIP_EFFECT_COMPARISON.md: update A/B practice and responsive/accessibility rows")
        print("  IMPLEMENTATION_CHECKLIST.md: record unavailable/retry review and advance UI-14f cursor")
        print("  research-state.json: completed 568 -> 569, active 336 -> 337, queued remains 19")
        print("  Two screenshots and the empty output directory: already removed from exact reviewed paths")
        return
    if mode == "test":
        if next_crosswalk_text == crosswalk_text or next_implementation_text == implementation_text:
            raise ValueError("UI-14f104 closeout did not change both review documents")
        if json.loads(next_state_text) != expected:
            raise ValueError("UI-14f104 research JSON round-trip failed")
        print("UI-14f104 crosswalk, checklist, research counts, and JSON round-trip checks pass.")
        return
    if mode == "apply":
        write_atomic(CROSSWALK_PATH, next_crosswalk_text)
        write_atomic(IMPLEMENTATION_PATH, next_implementation_text)
        write_atomic(STATE_PATH, next_state_text)
        print("Applied UI-14f104 crosswalk, implementation checklist, and research checkpoint.")
        return
    raise SystemExit("Usage: record_ui14f104_compact_deformer_recovery_checkpoint.py plan|test|apply|verify")


if __name__ == "__main__":
    main()
