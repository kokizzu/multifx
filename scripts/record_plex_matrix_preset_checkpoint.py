#!/usr/bin/env python3
"""Record the published Plex Matrix Delay preset/scene checkpoint."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from record_zoom_b1on_role_crosswalk_checkpoint import (
    insert_record,
    replace_top_level_value,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-29"
NAME = "Flagship browser Plex Matrix Delay preset and scene recall — UI-14d86"
IMPLEMENTATION_COMMIT = "7d71e4e3cf201b3d4c383194e60b9372fcae454b"
NEXT_FEATURE = (
    "UI-14d87: continue Save rig review with the next unsupported effect in "
    "catalogue order; preserve the UI-14d parent until its remaining preset and "
    "scene flows are checked. Then continue UI-14e scene/switch performance and "
    "UI-14f responsive/accessibility reviews. Browser acceptance precedes graphical "
    "Linux/Windows and Android UI. Keep physical-device listening/timing and the "
    "quiet-host SYN-05/PitchEngine gates separate; do not retry the rejected request. "
    "Preserve the independent research, expression-volume, footswitch-display, and "
    "effect capability queues."
)

STATUS = (
    "All 104 Plex controls, dormant line 8 settings, nine-value scene recall, base "
    "restore, local stereo-guitar Play, and the 320/800/1280 px preset flow are "
    "automated-tested and visually reviewed. Native and portable preset paths pass; "
    "Windows is compile-verified. The change adds no DSP, processor state, or fixed "
    "latency. Manual listening and hardware/device checks remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "flagship browser preset and scene review",
    "source_revision": {
        "implementation": f"kokizzu/multifx commit {IMPLEMENTATION_COMMIT}",
        "format": "Native preset schema v12; Plex Matrix Delay effect ID 76; all eight lines retained.",
        "runtime": "HeadlessChrome 151, local prerecorded Guitar-TECHS stereo DI, 48 kHz, 128-frame callbacks.",
    },
    "feature": (
        "Persist and restore the complete 104-value Plex Matrix Delay state, including "
        "inactive line controls, in browser capture, native graph construction, scene "
        "overrides, and portable preset share. Keep the base preset exact after scene recall."
    ),
    "verification": {
        "browser_audio": (
            "make -s web-test-rig-plex passes with wet stereo output, identity bypass, "
            "104 saved controls, nine scene override controls, exact base restoration, "
            "continuous source/Worklet identity, and no silent transition blocks. The "
            "short browser sample reports 1,312,392 B stage state; mix-zero average/peak "
            "is 0.586%/37.5%, and wet average/peak is 0.299%/37.5% of callback budget. "
            "These are noisy browser observations, not target-device DSP estimates."
        ),
        "native_and_share": (
            "The verified implementation run passed test-preset-document, "
            "test-preset-share, test-preset-graph-runtime, web-test-preset-share, "
            "web-test-preset-process-order, and test-linux-browser-preset-share."
        ),
        "windows": "windows-cross-build passed; Windows coverage is compile-only.",
        "visual_review": (
            "The Presets navigation and import/edit section passed at 320x780, "
            "800x650, and 1280x650. The collapsed advanced tools open before a measured "
            "post-layout scroll; the heading clears sticky navigation and controls do not clip."
        ),
        "repository_checks": (
            "make -s web-js-check web-test-preset-navigation, make -s test-docs "
            "research-verify, jq empty research-state.json, and git diff --check pass."
        ),
        "publication": f"Commit {IMPLEMENTATION_COMMIT} is published on main and verified at zero ahead/behind.",
    },
    "remaining": [
        "Human listening, physical processor comparison, installed firmware, and sustained target-device timing remain manual.",
        "Other Save rig effects and the UI-14 parent flows remain open; continue from the next unchecked effect in catalogue order.",
    ],
    "qualification": (
        "Plex Matrix Delay is an existing project-authored processor. This checkpoint "
        "adds preset and scene persistence, not a new algorithm or Fractal preset/DSP/sound parity."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}

ACTIVE_RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "flagship browser preset and scene review",
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Browser Plex Matrix Delay preset and scene recall",
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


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
    return [
        item for item in records
        if isinstance(item, dict) and item.get("name") == NAME and item.get("date") == DATE
    ]


def published_base() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, head],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    base_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(base_text), base_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    validate_state(base)
    result = copy.deepcopy(base)
    completed = result["completed_checkpoints"]
    active = result["active_goal_checkpoints"]
    assert isinstance(completed, list) and isinstance(active, list)
    if matching(completed) or matching(active):
        if matching(completed) != [RECORD] or matching(active) != [ACTIVE_RECORD]:
            raise ValueError("existing Plex preset checkpoint differs; inspect before replacing")
        return result

    previous = copy.deepcopy(result.get("current_checkpoint"))
    previous_audit = result.get("latest_audit")
    if not isinstance(previous, dict) or not isinstance(previous_audit, dict):
        raise ValueError("current checkpoint or latest audit is missing")
    previous_commit = previous_audit.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("previous audit has no implementation commit")

    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = previous_commit
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"] = cursor
    completed.insert(0, copy.deepcopy(RECORD))
    active.insert(0, copy.deepcopy(ACTIVE_RECORD))
    result["updated"] = DATE
    validate_state(result)
    return result


def render_state_text(base_text: str, updated: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", ACTIVE_RECORD)
    for key in (
        "previous_checkpoint_commit", "latest_audit", "previous_checkpoint",
        "current_checkpoint", "continuation_cursor", "updated",
    ):
        text = replace_top_level_value(text, key, updated[key])
    if json.loads(text) != updated:
        raise ValueError("format-preserving ledger update differs from planned JSON")
    return text


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-plex-preset-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main(action: str) -> None:
    base, base_text = published_base()
    expected = updated_state(base)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current = json.loads(current_text)
    if action == "plan":
        print(
            f"Plex preset checkpoint: completed {len(base['completed_checkpoints'])} -> "
            f"{len(expected['completed_checkpoints'])}; active "
            f"{len(base['active_goal_checkpoints'])} -> {len(expected['active_goal_checkpoints'])}; "
            "independent queue remains 19."
        )
        return
    if action == "test":
        if len(expected["completed_checkpoints"]) != len(base["completed_checkpoints"]) + 1:
            raise ValueError("checkpoint test: completed count did not increment once")
        if len(expected["active_goal_checkpoints"]) != len(base["active_goal_checkpoints"]) + 1:
            raise ValueError("checkpoint test: active count did not increment once")
        if expected["next_research"] != base["next_research"]:
            raise ValueError("checkpoint test: independent research queue changed")
        cursor = copy.deepcopy(base["continuation_cursor"])
        cursor["next_feature"] = NEXT_FEATURE
        if expected["continuation_cursor"] != cursor:
            raise ValueError("checkpoint test: continuation cursor changed outside next_feature")
        if json.loads(render_state_text(base_text, expected)) != expected:
            raise ValueError("checkpoint test: rendered ledger differs from expected state")
        if updated_state(expected) != expected:
            raise ValueError("checkpoint test: replay is not idempotent")
        print("Verified Plex preset ledger, queue preservation, and JSON round-trip (6 checks).")
        return
    if action == "apply":
        if current != base and current != expected:
            raise ValueError("research-state.json has unrelated changes; inspect before applying")
        rendered = render_state_text(base_text, expected)
        if current_text != rendered:
            write_atomic(rendered)
        print(
            f"Recorded Plex preset checkpoint: completed={len(expected['completed_checkpoints'])}, "
            f"active={len(expected['active_goal_checkpoints'])}, queued=19."
        )
        return
    if action == "verify":
        validate_state(current)
        if current != expected:
            raise ValueError("Plex preset checkpoint or continuation cursor is missing/inconsistent")
        print(
            f"Verified Plex preset checkpoint: completed={len(current['completed_checkpoints'])}, "
            f"active={len(current['active_goal_checkpoints'])}, queued=19."
        )
        return
    raise ValueError("usage: plan | test | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_plex_matrix_preset_checkpoint.py plan|test|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
