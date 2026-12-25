#!/usr/bin/env python3
"""Record the published browser preset stage-order checkpoint."""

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
DATE = "2026-12-25"
NAME = "Browser native-preset stage ordering within existing Worklet passes"
PREVIOUS_NAME = "Zoom B1on Bomber role neighbor — project-authored Pick Burst"
IMPLEMENTATION_COMMIT = "d9d4cd55ce25911e34e3ad913cfb974fd7dc18df"
NEXT_FEATURE = (
    "Continue the remaining eligible exact-source-supported ToneGrid effect gaps "
    "from IMPLEMENTATION_CHECKLIST.md. Require a checked exact source and an "
    "independently defined project-authored sound model before implementation. "
    "Preserve the independent 19-item research queue, expression-volume and "
    "footswitch-display queues, and flagship capability cursor; do not infer Zoom "
    "Bomber pattern parity from undocumented labels."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "browser native-preset process order",
    "source_revision": {
        "implementation": f"kokizzu/multifx commit {IMPLEMENTATION_COMMIT}",
        "format": "Native preset schema v12; stable built-in stage IDs and existing NAM final slots.",
        "runtime": "Browser AudioWorklet uses the existing shared Float32 chain and its pipeline/extra-effect passes.",
    },
    "feature": (
        "Allow a loaded browser preset copy to reorder supported built-in stages "
        "within the existing pipeline or extra-effect pass and apply the saved "
        "order through precomputed Worklet schedules."
    ),
    "verification": {
        "automated": (
            "make -s web-check-preset-library-syntax web-test-preset-process-order "
            "web-smoke-preset-stage-editor passes: 4 process-order tests, 23 preset "
            "edit snapshot tests, and HeadlessChrome save/reopen/explicit-Apply smoke. "
            "The production smoke verifies stable scene/controller/asset references, "
            "schema-v12 local library persistence, and the loaded order reaching Apply."
        ),
        "full_suite": (
            "make -s web-test-preset-stage-editor web-test-preset-library passed with "
            "the full WASM build in the implementation run; make -s test-docs "
            "research-verify, jq empty research-state.json, and git diff --check pass "
            "after the ledger update."
        ),
        "resources": (
            "The two Uint16Array schedules total 360 B at the current 168-effect "
            "layout plus JavaScript object metadata. The default process order is "
            "unchanged; no new DSP stage, audio buffer, callback allocation, endpoint "
            "or inter-effect conversion, or fixed latency is added. The incremental "
            "callback CPU delta from indexed schedule reads is unmeasured."
        ),
        "publication": f"Implementation is published in {IMPLEMENTATION_COMMIT} on main and verified at zero ahead/behind.",
    },
    "remaining": [
        "Incremental callback CPU from the process-order schedule lookup has not been isolated; this change adds no DSP algorithm.",
    ],
    "qualification": (
        "Moves are limited to the existing processing pass, cannot cross the "
        "pipeline/extra-effect boundary, and leave NAM stages in the dedicated "
        "final-slot swap. Changed order is applied only while playback is stopped."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Browser stage-order editing, schema-v12 local save/reopen, stable-ID "
        "references, Worklet application, and stopped-playback guard are automated "
        "tested and published; indexed-schedule callback CPU delta remains unmeasured."
    ),
}

ACTIVE_RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "browser native-preset process order",
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": RECORD["status"],
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Browser preset stage order within existing processing passes",
    "status": RECORD["status"],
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
    if not isinstance(state.get("completed_checkpoints"), list):
        raise ValueError("completed_checkpoints must remain a list")
    if not isinstance(state.get("active_goal_checkpoints"), list):
        raise ValueError("active_goal_checkpoints must remain a list")
    if not isinstance(state.get("next_research"), list) or len(state["next_research"]) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def matching(records: list[object]) -> list[dict[str, object]]:
    return [
        item for item in records
        if isinstance(item, dict) and item.get("name") == NAME and item.get("date") == DATE
    ]


def updated_state(base: dict[str, object]) -> dict[str, object]:
    validate_state(base)
    result = copy.deepcopy(base)
    completed = result["completed_checkpoints"]
    active = result["active_goal_checkpoints"]
    assert isinstance(completed, list) and isinstance(active, list)
    existing = matching(completed)
    active_existing = matching(active)
    if existing or active_existing:
        if existing != [RECORD] or active_existing != [ACTIVE_RECORD]:
            raise ValueError("existing stage-order checkpoint differs; inspect before replacing")
        return result

    previous = copy.deepcopy(result.get("current_checkpoint"))
    previous_audit = result.get("latest_audit")
    if not isinstance(previous, dict) or previous.get("name") != PREVIOUS_NAME:
        raise ValueError("expected the published Pick Burst checkpoint")
    if not isinstance(previous_audit, dict) or previous_audit.get("name") != PREVIOUS_NAME:
        raise ValueError("latest_audit no longer matches the expected Pick Burst checkpoint")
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
        ["git", "show", f"{IMPLEMENTATION_COMMIT}:research-state.json"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(base_text), base_text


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
            prefix=".research-state-browser-preset-order-", suffix=".tmp", delete=False,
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
            f"Browser preset stage-order checkpoint: completed "
            f"{len(base['completed_checkpoints'])} -> {len(expected['completed_checkpoints'])}; "
            f"active {len(base['active_goal_checkpoints'])} -> "
            f"{len(expected['active_goal_checkpoints'])}; independent queue remains 19."
        )
        return
    if action == "test":
        if len(expected["completed_checkpoints"]) != len(base["completed_checkpoints"]) + 1:
            raise ValueError("checkpoint test: completed count did not increment once")
        if len(expected["active_goal_checkpoints"]) != len(base["active_goal_checkpoints"]) + 1:
            raise ValueError("checkpoint test: active count did not increment once")
        if expected["next_research"] != base["next_research"]:
            raise ValueError("checkpoint test: independent research queue changed")
        expected_cursor = copy.deepcopy(base["continuation_cursor"])
        expected_cursor["next_feature"] = NEXT_FEATURE
        if expected["continuation_cursor"] != expected_cursor:
            raise ValueError("checkpoint test: continuation cursor changed outside next_feature")
        if json.loads(render_state_text(base_text, expected)) != expected:
            raise ValueError("checkpoint test: rendered ledger differs from expected state")
        if updated_state(expected) != expected:
            raise ValueError("checkpoint test: replay is not idempotent")
        print("Verified stage-order checkpoint, queue preservation, and JSON round-trip (6 checks).")
        return
    if action == "apply":
        if current != base and current != expected:
            raise ValueError("research-state.json has unrelated changes; inspect before applying")
        rendered = render_state_text(base_text, expected)
        if current_text != rendered:
            write_atomic(rendered)
        print(
            f"Recorded stage-order checkpoint: completed={len(expected['completed_checkpoints'])}, "
            f"active={len(expected['active_goal_checkpoints'])}, queued=19."
        )
        return
    if action == "verify":
        validate_state(current)
        if current != expected:
            raise ValueError("stage-order checkpoint or continuation cursor is missing/inconsistent")
        print(
            f"Verified browser preset stage-order checkpoint: "
            f"completed={len(current['completed_checkpoints'])}, "
            f"active={len(current['active_goal_checkpoints'])}, queued=19."
        )
        return
    raise ValueError("usage: plan | test | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_browser_preset_stage_order_checkpoint.py plan|test|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
