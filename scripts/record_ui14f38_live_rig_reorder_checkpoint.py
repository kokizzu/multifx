#!/usr/bin/env python3
"""Record the verified responsive live-rig reorder review."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

from record_zoom_b1on_role_crosswalk_checkpoint import insert_record, replace_top_level_value


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-29"
BASE_COMMIT = "263b784c0b509eb76622ae7cbab46e0a67943ebe"
PREVIOUS_NAME = "Flagship browser categorized effect replacement and cancellation — UI-14f37"
NAME = "Flagship browser responsive live-rig reorder and pass-boundary guidance — UI-14f38"
NEXT_FEATURE = (
    "UI-14f39: review unsupported-block disclosure and supported-order preservation in the browser "
    "preset replacement/save flow against Fender/XR1/FM9-Edit. Use a focused local Guitar-TECHS "
    "review, keep live audio unchanged until explicit Apply, and leave the broader UI-14d2b "
    "quiet-host-gated suite deferred."
)
STATUS = (
    "Live-rig Earlier/Later movement is visually reviewed at phone, tablet and desktop sizes. "
    "Real Chromium Enter activation preserves the source and Worklet; the same-pass restriction "
    "is now visible in both built-in locales."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser live-rig editing and responsive flow review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md AXOM MAX, Helix Stadium XL, XRecer XR1 chain-editing "
            "crosswalk; published UI-14c161/162/168 movement coverage."
        ),
        "runtime": (
            "HeadlessChrome 151 on Linux at 390x844, 800x900 and 1280x900 with local stereo "
            "Guitar-TECHS DI and the existing browser Worklet."
        ),
    },
    "feature": (
        "Review live-rig Earlier/Later movement, real keyboard activation, signal order, pass "
        "boundaries, visible status, responsive controls, and local audio continuity."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-rig-reorder-review` passes at 390x844, 800x900 and 1280x900. "
            "Chrome DevTools Protocol sends real Enter key events to the focused Earlier and Later "
            "buttons; both moves retain their existing 512-frame transitions, the same source and "
            "the same Worklet, with visible keyboard focus. The regression checks the same-pass "
            "explanation when one adjacent move is unavailable and reuses the published "
            "UI-14c161/162/168 Earlier/Later, pointer/touch-drag, and keyboard-row-navigation "
            "coverage. `make -s web-js-check test-localization web-test-rig-move "
            "test-ui-review-artifact test-reviewed-scratch` passes, including localization 18/18, "
            "artifact checks 3/3 and cleanup checks 6/6."
        ),
        "visual_review": (
            "Fresh phone, tablet and desktop screenshots show the disabled direction with the "
            "localized same-pass explanation, readable signal position, 44 px movement controls, "
            "visible keyboard focus, and no overlap or horizontal page overflow. Each image was "
            "inspected, marked with exact `-revied`, and removed through reviewed-scratch "
            "plan/apply; no screenshot or video is tracked."
        ),
        "repository_checks": (
            "`git diff --check` passes. No `comparison-plan`, `comparison-apply`, or "
            "`comparison-verify` targets are defined in the repository Makefiles, so the existing "
            "flagship crosswalk was synchronized directly and validated through `make -s test-docs`."
        ),
        "resources": (
            "This adds status copy and browser-test coverage only. No DSP algorithm, audio state, "
            "callback work, buffer, effect default or fixed latency changed. The muted browser "
            "capture checks finite nonzero output continuity, not physical routing or listening."
        ),
        "publication": (
            "The visible same-pass guidance is published as `a42efef1ff28ef93eafe44bd74df8202569e8057`; "
            "real keyboard movement coverage is published as `263b784c0b509eb76622ae7cbab46e0a67943ebe` "
            "on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Native physical keyboard and screen-reader behavior remain unverified.",
        "Physical output routing, human listening and sustained target-device timing remain manual.",
        "This responsive browser flow does not establish full flagship UI parity.",
    ],
    "qualification": (
        "The review reuses published UI-14c162 pointer/touch-drag and UI-14c168 keyboard-row "
        "navigation regressions; it does not claim those were rerun here. The new CDP Enter checks "
        "activate focused move buttons and show focus, but do not substitute for a physical keyboard "
        "or assistive-technology review. Same-pass movement and fixed route endpoints are preserved."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser live-rig editing and responsive flow review",
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def base_state() -> tuple[dict[str, object], str]:
    if not git("remote", "get-url", "origin").endswith("github.com/kokizzu/multifx.git"):
        raise ValueError("origin is not kokizzu/multifx")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the published UI-14f38 implementation first")
    base_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    state = json.loads(base_text)
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("the published checkpoint is not UI-14f37")
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if counts != (502, 270, 19):
        raise ValueError(f"research counts changed to {counts}; inspect before applying")
    comparison = (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8")
    if "UI-14f38 verifies live-rig reorder at 390" not in comparison or "UI-14f39 reviews unsupported-block disclosure" not in comparison:
        raise ValueError("comparison does not record the verified f38 result and next flow")
    return state, base_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result[key]
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError(f"{key} must remain a list of checkpoint objects")
        if any(row.get("name") == NAME for row in rows):
            raise ValueError(f"{NAME} already exists in {key}")
        rows.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = BASE_COMMIT
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] += (
        " UI-14f38 verifies live-rig reorder at 390x844, 800x900 and 1280x900. Real Chromium Enter "
        "moves Earlier/Later with visible focus and 512-frame transitions while preserving the "
        "source and Worklet. UI-14c162/168 pointer/touch-drag and keyboard-row-navigation coverage "
        "is reused. The reviewed UI now explains that movement stays within the same pass; fixed "
        "routing remains. Screenshots were marked -revied and removed. No DSP or latency changed. "
        "Next is focused unsupported-block disclosure and supported-order preservation in the "
        "browser preset replacement/save flow; the broader UI-14d2b suite remains quiet-host-gated."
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
        raise ValueError("format-preserving research-state output differs from the planned state")
    return text


def verify_state(state: dict[str, object]) -> None:
    if state.get("current_checkpoint") != CURRENT or state.get("latest_audit") != RECORD:
        raise ValueError("current checkpoint/latest audit do not identify UI-14f38")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published f38 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f39")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, expected_count in (("completed_checkpoints", 503), ("active_goal_checkpoints", 271)):
        rows = state.get(key)
        if not isinstance(rows, list) or not rows or rows[0] != RECORD or len(rows) != expected_count:
            raise ValueError(f"{key} does not contain exactly the expected UI-14f38 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f38 record")


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-ui14f38-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
        temporary_path = None
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def verify_published() -> None:
    head = git("rev-parse", "HEAD")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    published = json.loads(subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout)
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    verify_state(published)
    if current != published:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f38 reorder checkpoint and UI-14f39 continuation verified on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if current.get("current_checkpoint", {}).get("name") == NAME:
        base, _ = base_state()
        if current != updated_state(base):
            raise ValueError("locally applied UI-14f38 checkpoint differs from the guarded plan")
        verify_state(current)
        print(f"UI-14f38 {action}: guarded checkpoint is already applied locally; publish it before verification.")
        return
    base, base_text = base_state()
    expected = updated_state(base)
    planned_text = render_state_text(base_text, expected)
    if action == "plan":
        print(
            f"UI-14f38: completed {len(base['completed_checkpoints'])} -> "
            f"{len(expected['completed_checkpoints'])}; active goal "
            f"{len(base['active_goal_checkpoints'])} -> {len(expected['active_goal_checkpoints'])}; "
            "preserve 19 independent items."
        )
        print(f"Next browser flow: {NEXT_FEATURE}")
    elif action == "test":
        if expected["next_research"] != base["next_research"]:
            raise ValueError("independent research queue changed")
        verify_state(expected)
        if json.loads(planned_text) != expected:
            raise ValueError("serialized checkpoint does not round-trip")
        print("UI-14f38 research-state insertion, round-trip and 19-item queue checks pass.")
    else:
        if STATE_PATH.read_text(encoding="utf-8") != base_text:
            raise ValueError("research-state.json changed; inspect before applying")
        write_atomic(planned_text)
        if json.loads(STATE_PATH.read_text(encoding="utf-8")) != expected:
            raise ValueError("applied research-state differs from the reviewed plan")
        print("Applied UI-14f38 research checkpoint atomically.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f38_live_rig_reorder_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
