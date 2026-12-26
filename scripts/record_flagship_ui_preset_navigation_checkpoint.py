#!/usr/bin/env python3
"""Record the published UI-14d1 preset-navigation checkpoint."""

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
DATE = "2026-12-26"
NAME = "Flagship browser preset import/edit navigation — UI-14d1"
IMPLEMENTATION_COMMIT = "292a37fd1b5aa0644036b0baee03d0ad1efc2002"
NEXT_FEATURE = (
    "UI-14d1 moves the Presets workspace link to the first versioned preset "
    "import/edit section and is published in "
    f"{IMPLEMENTATION_COMMIT}. Next in UI-14d, review saved/unsaved discovery, "
    "complete-rig save boundaries, import/export, and interruption/recovery; "
    "keep the remaining UI-14c chain-first editor gaps open. Then review UI-14e "
    "scene/switch performance flow and UI-14f responsive/accessibility behavior. "
    "Browser acceptance precedes graphical Linux/Windows and Android UI. Preserve "
    "local prerecorded-guitar verification, the independent 19-item research "
    "queue, expression-volume and footswitch-display queues, and the broader "
    "effect audit. SYN-05 and PitchEngine remain behind fresh quiet-host gates; "
    "do not retry the failed request or run gated profiles now."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "flagship browser preset workflow review",
    "source_revision": {
        "implementation_commit": IMPLEMENTATION_COMMIT,
        "runtime": "HeadlessChrome 151; local browser app; 1365x900 desktop screenshot.",
    },
    "feature": (
        "Make the Presets workspace navigation open the first versioned preset "
        "import/edit section before the local preset library."
    ),
    "verification": {
        "automated": (
            "`make -s web-js-check web-test-preset-navigation` passes. HeadlessChrome "
            "checks the nav href, import/edit-before-library document order, and "
            "heading position below sticky navigation (67.95 px target top; 57 px "
            "navigation bottom)."
        ),
        "visual_review": (
            "A fresh 1365x900 local-app screenshot with the first-run guide dismissed "
            "shows the import/edit heading and controls below the workspace nav. It "
            "was inspected, marked with exact `-revied`, and removed through "
            "reviewed-scratch plan/apply. The initial guide-obscured capture was also "
            "marked and removed before recapture; no screenshot or video is tracked."
        ),
        "resources": (
            "Navigation adds no DSP, callback work, preset-content mutation, audio "
            "memory, PCM conversion, or playback latency. Browser UI memory and "
            "control-path CPU are unmeasured. No audio regression was in scope for "
            "this navigation-only change."
        ),
        "publication": (
            f"Implementation and comparison/checklist documentation are published in "
            f"{IMPLEMENTATION_COMMIT} on main and verified at zero ahead/behind."
        ),
    },
    "remaining": [
        "UI-14d saved/unsaved discovery, complete-rig boundaries, import/export, and interruption/recovery flow review remains open.",
        "The remaining UI-14c chain-first editor, UI-14e performance flow, and UI-14f responsive/accessibility checks remain open.",
        "SYN-05 and PitchEngine profiles remain gated; human listening, physical comparison, and sustained device checks remain manual-only.",
    ],
    "qualification": (
        "This fixes only the Presets navigation entry point. It does not establish "
        "complete preset save/export/recovery behavior or flagship UI parity. The "
        "quiet-host and physical-device gates remain closed, and the prior failed "
        "workspace request was not retried."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Published, automated-tested, and visually reviewed. Presets opens the "
        "import/edit section before the local library; the rest of UI-14d remains open."
    ),
}

ACTIVE_RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "flagship browser preset workflow review",
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": RECORD["status"],
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, head],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def validate_state(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("research state belongs to a different repository")
    if state.get("primary_branch") != "main":
        raise ValueError("research state no longer records main as primary")
    for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")
    if len(state["next_research"]) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def matching(records: list[object]) -> list[dict[str, object]]:
    return [item for item in records if isinstance(item, dict) and item.get("name") == NAME]


def updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_state(source)
    completed = source["completed_checkpoints"]
    active = source["active_goal_checkpoints"]
    assert isinstance(completed, list) and isinstance(active, list)
    existing = matching(completed)
    active_existing = matching(active)
    if existing or active_existing:
        if existing != [RECORD] or active_existing != [ACTIVE_RECORD]:
            raise ValueError("existing UI-14d1 checkpoint differs; inspect before replacing")
        return copy.deepcopy(source)

    result = copy.deepcopy(source)
    result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    result["active_goal_checkpoints"].insert(0, copy.deepcopy(ACTIVE_RECORD))
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"] = cursor
    result["updated"] = DATE
    validate_state(result)
    return result


def base_and_expected() -> tuple[dict[str, object], str, dict[str, object]]:
    base_text = subprocess.run(
        ["git", "show", f"{IMPLEMENTATION_COMMIT}:research-state.json"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout
    base = json.loads(base_text)
    return base, base_text, updated_state(base)


def render_state(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", ACTIVE_RECORD)
    text = replace_top_level_value(text, "continuation_cursor", expected["continuation_cursor"])
    text = replace_top_level_value(text, "updated", DATE)
    if json.loads(text) != expected:
        raise ValueError("format-preserving ledger update differs from expected state")
    return text


def write_atomic(content: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-ui-preset-navigation-", suffix=".tmp", delete=False,
        ) as stream:
            stream.write(content)
            temporary_path = Path(stream.name)
        os.replace(temporary_path, STATE_PATH)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main(action: str) -> None:
    require_published_implementation()
    base, base_text, expected = base_and_expected()
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current = json.loads(current_text)
    if action == "test":
        if len(expected["completed_checkpoints"]) != len(base["completed_checkpoints"]) + 1:
            raise ValueError("test: completed checkpoint count did not increment once")
        if len(expected["active_goal_checkpoints"]) != len(base["active_goal_checkpoints"]) + 1:
            raise ValueError("test: active goal count did not increment once")
        if expected["next_research"] != base["next_research"]:
            raise ValueError("test: independent research queue changed")
        if expected["capability_audit_cursor"] != base["capability_audit_cursor"]:
            raise ValueError("test: independent capability cursor changed")
        expected_cursor = copy.deepcopy(base["continuation_cursor"])
        expected_cursor["next_feature"] = NEXT_FEATURE
        if expected["continuation_cursor"] != expected_cursor:
            raise ValueError("test: continuation cursor changed outside next_feature")
        if json.loads(render_state(base_text, expected)) != expected:
            raise ValueError("test: JSON round-trip differs from expected state")
        if updated_state(expected) != expected:
            raise ValueError("test: recording the checkpoint twice is not idempotent")
        print("Verified UI-14d1 ledger insertion, independent queues, round-trip, and idempotency (7 checks).")
        return
    if action == "plan":
        print(
            f"UI-14d1 ledger: completed {len(base['completed_checkpoints'])} -> "
            f"{len(expected['completed_checkpoints'])}; active "
            f"{len(base['active_goal_checkpoints'])} -> "
            f"{len(expected['active_goal_checkpoints'])}; queue remains 19."
        )
        return
    if action == "apply":
        if current != base and current != expected:
            raise ValueError("research-state.json has unrelated changes; inspect before applying")
        rendered = render_state(base_text, expected)
        if current_text != rendered:
            write_atomic(rendered)
        print(
            f"Recorded UI-14d1: completed={len(expected['completed_checkpoints'])}, "
            f"active={len(expected['active_goal_checkpoints'])}, queued=19."
        )
        return
    if action == "verify":
        validate_state(current)
        if current != expected:
            raise ValueError("UI-14d1 ledger checkpoint or continuation cursor is missing/inconsistent")
        print(
            f"Verified UI-14d1: completed={len(current['completed_checkpoints'])}, "
            f"active={len(current['active_goal_checkpoints'])}, queued=19."
        )
        return
    raise ValueError("usage: plan | test | apply | verify")


if __name__ == "__main__":
    import sys

    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_flagship_ui_preset_navigation_checkpoint.py plan|test|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
