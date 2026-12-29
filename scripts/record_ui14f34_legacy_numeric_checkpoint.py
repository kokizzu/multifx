#!/usr/bin/env python3
"""Record the verified legacy numeric controls browser review."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

from record_zoom_b1on_role_crosswalk_checkpoint import (
    insert_record,
    replace_top_level_value,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-29"
BASE_COMMIT = "c40f2c96cb79d57eb1b98ce97c433a34efc3d123"
PREVIOUS_NAME = "Flagship browser chain-first current-rig editor workspace — UI-14f33"
NAME = "Flagship browser legacy numeric controls — UI-14f34"
NEXT_FEATURE = (
    "UI-14f35: verify real keyboard entry and focus return for legacy number controls while the "
    "same local playback source and Worklet remain active."
)
STATUS = (
    "Studio Pan Delay BPM and Diatonic Harmonizer custom-scale notes use their existing native "
    "number fields in the chain-first editor. At 390x844, 800x900, and 1280x900, the fields keep "
    "their bounds, step and default, use themed 44 px touch targets, and remain legible without "
    "horizontal overflow. The local Guitar-TECHS source and Worklet stay active through numeric "
    "edits; no duplicate range companion is added."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser legacy numeric control review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "ui": (
            "Chain-first effect catalog with existing native number fields for Studio Pan Delay "
            "tempo and Diatonic Harmonizer custom-scale semitones."
        ),
        "runtime": (
            "HeadlessChrome 151 at 390x844, 800x900, and 1280x900; local prerecorded stereo "
            "Guitar-TECHS DI; browser output muted."
        ),
    },
    "feature": (
        "Review numeric entry for legacy/non-descriptor controls. Preserve an existing native "
        "number field when its range, step, default, live update path, and touch layout are verified."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-rig-legacy-numeric-review` passes. It runs the Studio Pan Delay and "
            "Diatonic Harmonizer browser regressions at 390x844, 800x900, and 1280x900. Studio "
            "Pan Delay verifies category/search, selection from the current-rig chain, BPM 20–300 "
            "with default 120 and step 1, typed-input updates through the existing Worklet path, "
            "and no duplicate exact-value companion. The custom scale verifies note values 0–11, "
            "step 1, defaults, 44 px touch size, and the themed field. The same local Guitar-TECHS "
            "source remains active through the tested changes."
        ),
        "visual_review": (
            "Inspected six fresh captures at 390x844, 800x900, and 1280x900 for both effect "
            "editors. The selected controls stay in the catalog beneath the numbered chain with "
            "filters retained; number fields match the dark UI and fit without horizontal overflow. "
            "All six captures were marked `-revied` and removed through exact reviewed-scratch "
            "plan/apply; the empty private review directory was removed."
        ),
        "neighboring_regressions": (
            "`make -s web-test-rig-studio-delay web-test-rig-diatonic` passes. The review target "
            "runs `web-js-check`; `make -s test-ui-review-artifact test-reviewed-scratch test-docs "
            "research-verify` passes (3/3 artifact tests, 6/6 cleanup tests, 325/358 documentation "
            "rows, and 498 completed / 19 queued before this checkpoint)."
        ),
        "resources": (
            "Only browser UI styling, test assertions, and review capture setup changed. No DSP, "
            "processor state, callback work, audio buffers, or fixed latency changed; added DSP "
            "CPU and processor state are 0% and +0 B. Browser UI CPU and DOM memory are unmeasured."
        ),
        "repository_checks": (
            "`git diff --check` passes. Research-state insertion, JSON round-trip, queue preservation, "
            "and publication checks run through this checkpoint's plan/test/apply/verify targets."
        ),
        "publication": (
            f"Browser regressions, themed native number fields, and the viewport-review target are "
            f"published as `{BASE_COMMIT}` on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Native screen-reader announcement and physical keyboard behavior remain unverified.",
        "Physical output, human listening, and sustained target-device timing remain manual.",
        "Other browser flows and the documented remaining flagship crosswalk gaps remain open.",
    ],
    "qualification": (
        "HeadlessChrome output is muted; finite non-silent blocks establish playback continuity, "
        "not human listening or physical output. The review is not full flagship UI parity."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Browser legacy numeric control review",
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def base_state() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT:
        raise ValueError("published UI-14f34 implementation changed; reconcile first")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before recording the ledger")
    base_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    state = json.loads(base_text)
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("the published checkpoint is not UI-14f33")
    if len(state.get("completed_checkpoints", [])) != 498:
        raise ValueError("completed research count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 266:
        raise ValueError("active-goal research count changed; inspect before applying")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    comparison = (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8")
    if "UI-14f34 verifies direct native numeric fields" not in comparison:
        raise ValueError("flagship comparison does not record the f34 result")
    if "Numeric entry for legacy/non-descriptor controls remains open." in comparison:
        raise ValueError("flagship comparison still marks the f34 gap open")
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
        " UI-14f34 verifies legacy direct number inputs for Studio Pan Delay BPM and Diatonic "
        "custom-scale notes in the chain-first editor. Their bounds, steps, defaults and live "
        "updates pass; the fields use the dark theme and 44 px touch size at 390x844, 800x900, "
        "and 1280x900. The same local source and Worklet remain active. Six reviewed captures "
        "were marked -revied and removed. Next is actual keyboard entry/focus-return acceptance. "
        "Screen-reader, physical-output, listening, and device-timing gates remain open."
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
    if state.get("current_checkpoint") != CURRENT:
        raise ValueError("current_checkpoint does not identify UI-14f34")
    if state.get("latest_audit") != RECORD:
        raise ValueError("latest_audit does not match UI-14f34")
    if state.get("previous_checkpoint_commit") != BASE_COMMIT:
        raise ValueError("previous_checkpoint_commit does not match the published implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f35")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed")
    for key, expected_count in (("completed_checkpoints", 499), ("active_goal_checkpoints", 267)):
        rows = state.get(key)
        if not isinstance(rows, list) or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not begin with UI-14f34")
        if len(rows) != expected_count:
            raise ValueError(f"{key} count changed unexpectedly")
        if sum(isinstance(row, dict) and row.get("name") == NAME for row in rows) != 1:
            raise ValueError(f"{key} must contain exactly one UI-14f34 record")


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-ui14f34-", suffix=".tmp", delete=False,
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
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("freshly fetched upstream main does not match HEAD")
    published = json.loads(subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout)
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    verify_state(published)
    if current != published:
        raise ValueError("local research-state differs from published main")
    print("Published UI-14f34 legacy numeric-control checkpoint and UI-14f35 cursor verify on synchronized main.")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if current.get("current_checkpoint", {}).get("name") == NAME:
        verify_published()
        print(f"UI-14f34 {action}: checkpoint is already published and current.")
        return
    base, base_text = base_state()
    expected = updated_state(base)
    planned_text = render_state_text(base_text, expected)
    if action == "plan":
        print(
            f"UI-14f34: completed {len(base['completed_checkpoints'])} -> "
            f"{len(expected['completed_checkpoints'])}; active goal "
            f"{len(base['active_goal_checkpoints'])} -> {len(expected['active_goal_checkpoints'])}; "
            "preserve 19 independent research items."
        )
        print(f"Next browser flow: {NEXT_FEATURE}")
    elif action == "test":
        if expected["next_research"] != base["next_research"]:
            raise ValueError("independent research queue changed")
        if len(expected["completed_checkpoints"]) != len(base["completed_checkpoints"]) + 1:
            raise ValueError("completed checkpoint count did not advance once")
        if len(expected["active_goal_checkpoints"]) != len(base["active_goal_checkpoints"]) + 1:
            raise ValueError("active-goal checkpoint count did not advance once")
        verify_state(expected)
        print("UI-14f34 research-state insertion, round-trip and 19-item queue checks pass.")
    else:
        current_text = STATE_PATH.read_text(encoding="utf-8")
        if current_text != base_text:
            raise ValueError("research-state.json changed; inspect before applying")
        write_atomic(planned_text)
        if json.loads(STATE_PATH.read_text(encoding="utf-8")) != expected:
            raise ValueError("applied research-state differs from the reviewed plan")
        print("Applied UI-14f34 research checkpoint atomically.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_ui14f34_legacy_numeric_checkpoint.py plan|test|apply|verify")
    try:
        main(sys.argv[1])
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"UI-14f34 checkpoint failed: {error}") from error
