#!/usr/bin/env python3
"""Record the verified unsupported-preset and stage-order browser review."""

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
BASE_COMMIT = "2fab85c1f3e3f50412fe5f9c94136a69e672ca40"
PREVIOUS_NAME = "Flagship browser responsive live-rig reorder and pass-boundary guidance — UI-14f38"
NAME = "Flagship browser unsupported-preset rejection and supported-order review — UI-14f39"
NEXT_FEATURE = (
    "UI-14f40: review browser scene assignment and Perform feedback at tablet and desktop widths "
    "against Stadium/Prime/XR1. Use the saved scenes and local Guitar-TECHS source; verify recall, "
    "pending playback feedback, Stop/Panic mute, assignment labels, focus, and same-Worklet "
    "continuity. Keep physical footswitch feedback and quiet-host suites deferred."
)
STATUS = (
    "The browser saved-preset flow preserves supported stage order and rejects an unsupported "
    "import before changing the active preset or audio; explicit Apply remains separate."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser preset import and supported-order review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "reference": (
            "FLAGSHIP_EFFECT_COMPARISON.md Fender preset/library, XR1 File Manager, and FM9-Edit "
            "flow crosswalk; supported browser preset schema and current local-library behavior."
        ),
        "runtime": (
            "HeadlessChrome on Linux at 390x844 and 1280x900 with local stereo Guitar-TECHS DI "
            "and the existing browser Worklet."
        ),
    },
    "feature": (
        "Verify local save/reopen order, accessible unsupported-block rejection, unchanged active "
        "preset/audio state before Apply, and responsive browser review evidence."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-preset-unsupported-order-review` passes at 390x844 and 1280x900. "
            "Save and Open for review retain the supported `compressor, clean-boost` order. A "
            "fixture with unsupported stage 2 is rejected by the live status before Apply. The "
            "test checks unchanged preset identity and JSON, visible stage order, enabled set, "
            "gain, scene, Apply state, source and Worklet, then captures 80 finite, non-silent "
            "128-frame stereo blocks. `make -s web-test-preset-edit-snapshot "
            "web-test-preset-process-order test-localization test-ui-review-artifact "
            "test-reviewed-scratch` passes (12, 26, 57, 18, 3 and 6 tests). `git diff --check` "
            "passes."
        ),
        "visual_review": (
            "Fresh 390x844 and 1280x900 captures show the stage-2 rejection, reachable Apply "
            "control, and the saved two-stage order without clipping or horizontal overflow. "
            "Each image was inspected, marked with exact `-revied`, and removed using the exact "
            "reviewed-scratch plan/apply flow; no screenshot or video is tracked."
        ),
        "repository_checks": (
            "`make -s test-docs research-verify` validates the synchronized comparison and "
            "research-state checkpoint. The broader UI-14d2b dirty-import suite remains "
            "quiet-host-gated and was not run."
        ),
        "resources": (
            "This adds browser acceptance coverage only. No DSP algorithm, effect state, callback "
            "work, buffer, default, output conversion, or fixed latency changed. Automated "
            "finite/non-silent blocks do not establish physical output routing or human listening."
        ),
        "publication": (
            "The browser acceptance test and saved-order/rejection evidence are recorded against "
            "the published implementation commit on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "UI-14d2b remains deferred until its quiet-host gate is clear; do not repeat the failed request.",
        "Native file-picker, physical keyboard/screen-reader, output routing/listening, and sustained target-device timing remain manual or device-gated.",
        "This focused preset review does not establish full flagship UI parity.",
    ],
    "qualification": (
        "The rejection fixture is synthetic and deliberately names one unsupported second stage; "
        "it does not claim broad dirty-import coverage or arbitrary preset compatibility. The "
        "explicit Apply boundary is preserved. Browser output continuity is not a listening or "
        "hardware guarantee."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Flagship browser preset import and supported-order review",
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
        raise ValueError("fetch and synchronize the published UI-14f39 implementation first")
    base_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    state = json.loads(base_text)
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("the published checkpoint is not UI-14f38")
    counts = (
        len(state.get("completed_checkpoints", [])),
        len(state.get("active_goal_checkpoints", [])),
        len(state.get("next_research", [])),
    )
    if counts != (503, 271, 19):
        raise ValueError(f"research counts changed to {counts}; inspect before applying")
    comparison = (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8")
    if "UI-14f39 verifies save/reopen preserves" not in comparison or "UI-14f40" not in comparison:
        raise ValueError("comparison does not record the verified UI-14f39 result and UI-14f40 continuation")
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
        " UI-14f39 verifies save/reopen preserves the supported compressor, clean-boost order. "
        "A synthetic unsupported second stage is rejected with accessible status before any "
        "active preset/audio change; identity/JSON, order, enabled set, gain, scene, Apply state, "
        "source and Worklet remain. Eighty finite, non-silent 128-frame stereo blocks pass at "
        "390x844 and 1280x900. Fresh captures were inspected, marked -revied and removed. No "
        "DSP or playback behavior changed. UI-14d2b remains quiet-host-gated. Next is a focused "
        "tablet/desktop browser review of scene assignments, Perform feedback, Stop/Panic mute "
        "and local playback continuity; physical footswitch feedback remains device-gated."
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
        raise ValueError("current checkpoint/latest audit do not identify UI-14f39")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous checkpoint commit does not match the published UI-14f39 implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f40")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, expected_count in (("completed_checkpoints", 504), ("active_goal_checkpoints", 272)):
        rows = state.get(key)
        if not isinstance(rows, list) or not rows or rows[0] != RECORD or len(rows) != expected_count:
            raise ValueError(f"{key} does not contain exactly the expected UI-14f39 insertion")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f39 record")


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-ui14f39-", suffix=".tmp", delete=False,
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
    print("Published UI-14f39 preset rejection checkpoint and UI-14f40 continuation verified on synchronized main.")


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
            raise ValueError("locally applied UI-14f39 checkpoint differs from the guarded plan")
        verify_state(current)
        print(f"UI-14f39 {action}: guarded checkpoint is already applied locally; publish it before verification.")
        return
    base, base_text = base_state()
    expected = updated_state(base)
    planned_text = render_state_text(base_text, expected)
    if action == "plan":
        print(
            f"UI-14f39: completed {len(base['completed_checkpoints'])} -> "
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
        print("UI-14f39 research-state insertion, round-trip and 19-item queue checks pass.")
    else:
        if STATE_PATH.read_text(encoding="utf-8") != base_text:
            raise ValueError("research-state.json changed; inspect before applying")
        write_atomic(planned_text)
        if json.loads(STATE_PATH.read_text(encoding="utf-8")) != expected:
            raise ValueError("applied research-state differs from the reviewed plan")
        print("Applied UI-14f39 research checkpoint atomically.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f39_unsupported_preset_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc
