#!/usr/bin/env python3
"""Record the phone-width catalog-to-live-rig handoff review."""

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
BASE_COMMIT = "327f0042f7006b3259c56656a0c15802438e91d3"
PREVIOUS_NAME = "Flagship browser phone-width rig and effect discovery review — UI-14f15"
NAME = "Flagship browser phone-width catalog-to-live-rig handoff — UI-14f16"
NEXT_FEATURE = (
    "UI-14f17: review the phone-width scenes and footswitch-assignment/performance flow "
    "against the flagship crosswalk; keep physical controller and indicator checks gated "
    "on device access."
)
STATUS = (
    "A sticky Current rig summary now keeps enabled count and numbered signal order beside "
    "filtered catalog results. At 390x844, Drive & fuzz plus the treble booster query leaves "
    "one checked result visible with the six-block chain summary. Enable, bypass and re-enable "
    "preserve both filters and the same local Guitar-TECHS source/Worklet; captured output has "
    "no silent 128-frame stereo blocks. The browser audio output is muted during automation."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser phone-width catalog-to-rig handoff review",
    "source_revision": {
        "reviewed_base_commit": BASE_COMMIT,
        "ui": "Effect catalog and current-rig renderer; catalog checkbox toggles stay at each effect's built-in position.",
        "runtime": "HeadlessChrome 151, 390x844 mobile emulation, local prerecorded stereo Guitar-TECHS DI; browser output muted.",
    },
    "feature": (
        "Keep current signal order visible beside category/search results and verify that "
        "catalog enable/bypass actions preserve filtered context and live guitar playback."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-rig-handoff-review` passes at 390x844. The Drive & fuzz and "
            "treble booster filters return one result; the sticky summary reports six enabled "
            "blocks in order. Enable, bypass and re-enable each preserve category/search and "
            "the same active source and Worklet. Each captured 128-frame stereo output block "
            "is finite and non-silent."
        ),
        "neighboring_regressions": (
            "`make -s web-test-rig-catalog web-test-rig-inline test-localization "
            "test-ui-review-artifact` passes. The catalog still reports 168 rows and 80 "
            "Save rig-supported blocks; inline review passes for all 168 mapped editors with "
            "local Guitar-TECHS playback. Localization passes 18/18; artifact checks pass 3/3."
        ),
        "visual_review": (
            "The 390x844 screenshot shows the sticky six-block Current rig order, Drive & fuzz "
            "category, treble booster search text, one checked result and no horizontal overflow. "
            "The capture was inspected, marked with exact `-revied`, then removed by exact "
            "reviewed-scratch plan/apply. No screenshot or video is tracked."
        ),
        "comparison_and_limits": (
            "The catalog remains a category-plus-search list rather than AXOM's separate "
            "category/model chooser. Its toggles use built-in effect positions and do not add "
            "or reorder blocks. The summary reuses active-rig checkbox/order state; no DSP "
            "algorithm, Worklet callback code, audio buffer, processor state or fixed latency "
            "changed. UI-only DOM cost is not measured. Vendor UI parity, physical controls, "
            "indicator feedback and human listening are not claimed."
        ),
        "repository_checks": (
            "`make -s test-docs research-verify` passes (325 requirements / 358 rows; "
            "480 complete / 19 queued before this record), `jq empty research-state.json`, "
            "and `git diff --check` pass. Source commit `327f0042f7006b3259c56656a0c15802438e91d3` "
            "is published on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Keep UI-14e physical switch assignment and indicator verification open until device access is available.",
        "Keep screen-reader/keyboard-only review, human listening, endpoint/device checks and quiet-host timing open.",
        "Active catalog toggles still use built-in effect positions; no catalog insert or live reorder is implied.",
    ],
    "qualification": (
        "This proves the tested browser/WASM flow on the current Linux Chrome host only. It is "
        "not a physical pedal, target-device, sustained CPU or audible listening result."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}

ACTIVE_RECORD = {
    key: RECORD[key]
    for key in ("name", "date", "category", "implementation_commit", "status")
}
CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Browser phone-width catalog-to-live-rig handoff",
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def matching(records: list[object], name: str) -> list[dict[str, object]]:
    return [item for item in records if isinstance(item, dict) and item.get("name") == name]


def validate_state(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("research state belongs to a different repository")
    if state.get("primary_branch") != "main":
        raise ValueError("research state no longer records main as primary")
    for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")
    if len(state["next_research"]) != 19:
        raise ValueError("independent 19-item research queue changed")
    if not isinstance(state.get("continuation_cursor"), dict):
        raise ValueError("continuation_cursor must remain an object")


def updated_state(base: dict[str, object]) -> dict[str, object]:
    validate_state(base)
    result = copy.deepcopy(base)
    completed = result["completed_checkpoints"]
    active = result["active_goal_checkpoints"]
    assert isinstance(completed, list) and isinstance(active, list)
    existing = matching(completed, NAME)
    active_existing = matching(active, NAME)
    if existing or active_existing:
        if existing != [RECORD] or active_existing != [ACTIVE_RECORD]:
            raise ValueError("existing UI-14f16 record differs; inspect before replacing")
        return result

    previous = result.get("current_checkpoint")
    previous_audit = result.get("latest_audit")
    if not isinstance(previous, dict) or not isinstance(previous_audit, dict):
        raise ValueError("current checkpoint/latest audit must remain objects")
    if previous_audit.get("name") != PREVIOUS_NAME:
        raise ValueError("previous UI-14f15 audit changed")
    previous_commit = previous_audit.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("previous audit has no implementation commit")

    result["previous_checkpoint"] = copy.deepcopy(previous)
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


def base_state() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT:
        raise ValueError("review base is no longer the expected published commit")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before ledger work")
    text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(text), text


def render_state_text(base_text: str, updated: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", ACTIVE_RECORD)
    for key in (
        "previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint",
        "latest_audit", "continuation_cursor", "updated",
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
            prefix=".research-state-catalog-rig-handoff-ui-", suffix=".tmp", delete=False,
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
        raise ValueError("expected verified primary branch main")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("freshly fetched main is not synchronized")
    published = json.loads(subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout)
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if matching(published["completed_checkpoints"], NAME) != [RECORD]:
        raise ValueError("published UI-14f16 record is missing or differs")
    if matching(published["active_goal_checkpoints"], NAME) != [ACTIVE_RECORD]:
        raise ValueError("published active UI-14f16 record is missing or differs")
    if published["continuation_cursor"].get("next_feature") != NEXT_FEATURE:
        raise ValueError("published next feature differs")
    if current != published:
        raise ValueError("working research-state differs from published main")
    print("Published UI-14f16 checkpoint and UI-14f17 cursor verify on synchronized main")


def main(action: str) -> None:
    if action == "verify":
        verify_published()
        return
    if action not in {"plan", "test", "apply"}:
        raise ValueError(f"unknown action: {action}")
    base, base_text = base_state()
    expected = updated_state(base)
    planned_text = render_state_text(base_text, expected)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    if action == "plan":
        print(
            f"UI-14f16 catalog-to-rig handoff: completed "
            f"{len(base['completed_checkpoints'])} -> {len(expected['completed_checkpoints'])}; "
            f"active {len(base['active_goal_checkpoints'])} -> "
            f"{len(expected['active_goal_checkpoints'])}; independent queue remains 19."
        )
        print(f"Next browser flow: {NEXT_FEATURE}")
    elif action == "test":
        if expected["next_research"] != base["next_research"]:
            raise ValueError("independent research queue changed")
        if len(expected["completed_checkpoints"]) != len(base["completed_checkpoints"]) + 1:
            raise ValueError("completed checkpoint count did not advance once")
        if len(expected["active_goal_checkpoints"]) != len(base["active_goal_checkpoints"]) + 1:
            raise ValueError("active-goal checkpoint count did not advance once")
        if json.loads(planned_text) != expected:
            raise ValueError("research-state round trip failed")
        print("UI-14f16 research-state plan, insertion and 19-item queue checks pass")
    else:
        if current_text != base_text:
            raise ValueError("research-state.json changed; inspect before applying")
        write_atomic(planned_text)
        if json.loads(STATE_PATH.read_text(encoding="utf-8")) != expected:
            raise ValueError("applied research-state differs from plan")
        print("UI-14f16 checkpoint applied atomically")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit(
            "usage: record_catalog_rig_handoff_mobile_ui_checkpoint.py plan|test|apply|verify"
        )
    main(sys.argv[1])
