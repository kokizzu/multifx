#!/usr/bin/env python3
"""Record the phone-width browser effect-discovery UI review."""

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
BASE_COMMIT = "a01b7a06a02c7b8dcb79eea96d2abacef503ca13"
PREVIOUS_NAME = "Flagship browser local-file, output and Play flow review — UI-14f14"
NAME = "Flagship browser phone-width rig and effect discovery review — UI-14f15"
NEXT_FEATURE = (
    "UI-14f16: review and improve the phone-width catalog-to-active-rig handoff at "
    "390x844: preserve filtered context while showing the resulting rig state, then "
    "test enable/bypass and local guitar continuity. Keep fixed-slot ordering as a "
    "separate documented limitation."
)

STATUS = (
    "Phone-width effect discovery passes for category/search, the matching supported "
    "result, keyboard focus and return to the rig; the local-guitar inline-edit/bypass "
    "test also passes across all 168 mapped editors. The catalog is a separate view "
    "with a Back to rig link, and active blocks remain in built-in slots."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "flagship browser rig discovery and phone-width category/search review",
    "source_revision": {
        "reviewed_base_commit": BASE_COMMIT,
        "effect": "Existing category/search catalog and inline rig editors; no DSP or effect changed.",
        "runtime": "HeadlessChrome 151, 390x844 mobile emulation, local prerecorded stereo Guitar-TECHS DI for inline playback.",
    },
    "feature": (
        "Review mobile category and model discovery, result focus and return to the rig "
        "against the AXOM category/model and Stadium/FM9 categorized-search crosswalk."
    ),
    "verification": {
        "catalog": (
            "`make -s web-test-rig-discovery-review` passes. The catalog reports 168 rows "
            "with 80 Save rig-supported blocks; Drive & fuzz plus the treble booster query "
            "returns one result. Enter focuses the matching row, Escape returns to Search, "
            "Back to rig restores focus to Current rig and preserves the match, and Clear "
            "filters restores the original set. The 390x844 review preparation re-establishes "
            "the exact category/query/result before capture."
        ),
        "inline_and_audio": (
            "`make -s web-test-rig-inline` passes all 168 mapped editors with the local "
            "Guitar-TECHS DI. The reviewed live edit acknowledges Worklet state at offset "
            "69632 while retaining source and Worklet identity and finite non-silent output; "
            "Stop and inline bypass also pass. This is continuity/edit evidence, not a latency "
            "or CPU benchmark."
        ),
        "visual_review": (
            "At 390x844, Category and Search stack, the Drive & fuzz filter and one readable "
            "result fit, the Back to rig route stays visible, and no horizontal overflow is "
            "visible. The catalog does not show the active chain beside its results. The "
            "screenshot was inspected, marked with exact `-revied`, and removed by exact "
            "reviewed-scratch plan/apply; its empty task directory was also reviewed and "
            "removed. No screenshot or video is tracked."
        ),
        "difference_and_scope": (
            "TabletFX uses a category selector plus text search, rather than AXOM's separate "
            "category and model lists. Discovery returns to the current rig through a link; "
            "active effects retain built-in positions. The next mobile handoff review remains "
            "open, and no whole-product UI parity is claimed."
        ),
        "repository_checks": (
            "`make -s web-test-rig-discovery-review web-test-rig-inline`, `make -s test-docs`, "
            "`make -s research-verify`, `jq empty research-state.json`, and `git diff --check` "
            "pass. No effect DSP, callback, processor state, algorithmic latency or effect "
            "resource use changed."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "The active chain is not shown beside catalog search; the catalog returns to it through Back to rig.",
        "Active blocks remain in built-in slots; loaded-copy order controls do not establish live-chain reorder.",
        "Physical control feedback, endpoint listening, complete accessibility review and quiet-host/target-device timing remain open.",
    ],
    "qualification": (
        "This browser flow uses category plus text search and a separate rig-return link; it "
        "does not establish AXOM, Stadium, FM9, or any other vendor UI parity. Built-in active "
        "effect positions remain a documented project limitation."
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
    "category": "Browser mobile rig and effect discovery review",
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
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


def matching(records: list[object], name: str) -> list[dict[str, object]]:
    return [item for item in records if isinstance(item, dict) and item.get("name") == name]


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
            raise ValueError("existing UI-14f15 checkpoint differs; inspect before replacing")
        return result

    previous = copy.deepcopy(result.get("current_checkpoint"))
    previous_audit = result.get("latest_audit")
    if not isinstance(previous, dict) or not isinstance(previous_audit, dict):
        raise ValueError("current checkpoint/latest audit must remain objects")
    if previous_audit.get("name") != PREVIOUS_NAME:
        raise ValueError("previous UI-14f14 checkpoint changed")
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
            prefix=".research-state-effect-discovery-ui-", suffix=".tmp", delete=False,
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
        raise ValueError("published UI-14f15 record is missing or differs")
    if matching(published["active_goal_checkpoints"], NAME) != [ACTIVE_RECORD]:
        raise ValueError("published active UI-14f15 record is missing or differs")
    if published["continuation_cursor"].get("next_feature") != NEXT_FEATURE:
        raise ValueError("published next feature differs")
    if current != published:
        raise ValueError("working research-state differs from published main")
    print("Published UI-14f15 checkpoint and next-flow cursor verify on synchronized main")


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
            f"UI-14f15 mobile discovery review: completed "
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
        print("UI-14f15 research-state plan, insertion and 19-item queue checks pass")
    elif action == "apply":
        if current_text != base_text:
            raise ValueError("research-state.json changed; inspect before applying")
        write_atomic(planned_text)
        if json.loads(STATE_PATH.read_text(encoding="utf-8")) != expected:
            raise ValueError("applied research-state differs from plan")
        print("UI-14f15 checkpoint applied atomically")


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("usage: record_effect_discovery_mobile_ui_checkpoint.py plan|test|apply|verify")
    main(sys.argv[1])
