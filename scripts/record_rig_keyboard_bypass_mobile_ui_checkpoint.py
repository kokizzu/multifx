#!/usr/bin/env python3
"""Record the phone-width keyboard bypass and re-enable browser review."""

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
BASE_COMMIT = "cb39e2b12f03074d26ec85c58b6e31295afb1a1a"
PREVIOUS_NAME = "Flagship browser phone-width keyboard rig edit — UI-14f23"
NAME = "Flagship browser phone-width keyboard bypass and resume — UI-14f24"
NEXT_FEATURE = (
    "UI-14f25: review phone-width keyboard scene recall and safe Perform controls against the "
    "flagship switch crosswalk; verify scene feedback, Stop and Panic mute with local guitar audio."
)
STATUS = (
    "At 390x844, Tab and Enter bypass Clean Boost, move focus to the remaining Studio Compressor, "
    "then reach Enable and restore Clean Boost to its signal-order slot. The Bypassed list and "
    "Enable action are visible while off, focus is visible at both actions, and the same local "
    "source and Worklet produce finite non-silent audio after bypass and re-enable."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser phone-width keyboard live-rig bypass and re-enable review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "ui": "Production current-rig block bypass buttons and Bypassed-list Enable action.",
        "runtime": "HeadlessChrome 151 at 390x844 with local prerecorded stereo Guitar-TECHS DI.",
    },
    "feature": (
        "Review keyboard access to direct live-rig bypass, focus recovery, and re-enable while "
        "local processed guitar playback remains active."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-rig-keyboard-bypass-mobile-review` passes. Tab reaches the "
            "Clean Boost Bypass button and Enter bypasses it; focus advances to Studio "
            "Compressor. The Bypassed area visibly contains an Enable action. Two further Tab "
            "events reach Enable, and Enter restores Clean Boost at its applied signal-order "
            "slot. The focused Bypass and Enable actions expose visible 2 px outlines. After "
            "both changes, the same local Guitar-TECHS source and Worklet retain 16 adjacent "
            "finite, non-silent 128-frame blocks."
        ),
        "visual_review": (
            "Inspected the fresh 390x844 production view after re-enable. Both current-rig "
            "blocks, separate Bypass controls, the focused block outline, and the surrounding "
            "rig actions are readable without horizontal overflow. During the same tested flow, "
            "the intermediate bypassed state was asserted to show one active block and an "
            "Enable action for Clean Boost. The screenshot was marked with exact `-revied` and "
            "removed through reviewed-scratch plan/apply; its empty output directory was also "
            "reviewed and removed. No screenshot or video is tracked."
        ),
        "regression": (
            "`make -s test-localization test-ui-review-artifact web-test-active-rig-switch` "
            "passes (18/18 locale and 3/3 artifact checks). The existing direct-switch suite "
            "also verifies catalog state synchronization, focus after middle/last bypass, "
            "re-enable, same source/Worklet, and non-silent local guitar output. The focused "
            "mobile target runs `web-js-check` as a prerequisite."
        ),
        "resources": (
            "This adds browser keyboard regression and screenshot coverage; it changes no audio "
            "effect, DSP state, callback processing, conversion boundary, or algorithmic latency. "
            "No new DSP percentage applies."
        ),
        "repository_checks": (
            "The focused mobile browser target, the existing active-rig switch regression, "
            "localization and review-artifact tests pass; `git diff --check`, `make -s test-docs`, "
            "and `make -s research-verify` pass after ledger application."
        ),
        "publication": f"Implementation commit {BASE_COMMIT} is published on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Native screen-reader announcements and physical switch feedback remain unverified.",
        "Physical output, human listening, and sustained target-device timing remain manual.",
        "The browser's fixed effect slots and controls are not a claim of flagship hardware parity.",
    ],
    "qualification": (
        "HeadlessChrome output is muted. Non-silent captured blocks verify continuity and state "
        "changes, not human listening, physical endpoint behavior, or target-device timing."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
ACTIVE_RECORD = {
    key: RECORD[key]
    for key in ("name", "date", "category", "implementation_commit", "status")
}
CURRENT = {key: RECORD[key] for key in ("name", "date", "category", "status")}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def matching(records: list[object], name: str) -> list[dict[str, object]]:
    return [item for item in records if isinstance(item, dict) and item.get("name") == name]


def validate_state(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx" or state.get("primary_branch") != "main":
        raise ValueError("research state repository identity or primary branch changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")
    if len(state["next_research"]) != 19:
        raise ValueError("the independent 19-item research queue changed")
    if not isinstance(state.get("continuation_cursor"), dict):
        raise ValueError("continuation_cursor must remain an object")


def base_state() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the published implementation commit before ledger work")
    text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    state = json.loads(text)
    validate_state(state)
    return state, text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    completed = result["completed_checkpoints"]
    active = result["active_goal_checkpoints"]
    if not isinstance(completed, list) or not isinstance(active, list):
        raise ValueError("checkpoint collections must remain lists")
    existing = matching(completed, NAME)
    active_existing = matching(active, NAME)
    if existing or active_existing:
        if existing != [RECORD] or active_existing != [ACTIVE_RECORD]:
            raise ValueError("existing UI-14f24 record differs; inspect before replacement")
        return result
    latest = result.get("latest_audit")
    current = result.get("current_checkpoint")
    if not isinstance(latest, dict) or latest.get("name") != PREVIOUS_NAME or not isinstance(current, dict):
        raise ValueError("latest published checkpoint is no longer UI-14f23")
    previous_commit = latest.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("UI-14f23 has no implementation commit")
    result["previous_checkpoint"] = copy.deepcopy(current)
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


def render(base_text: str, updated: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", ACTIVE_RECORD)
    for key in (
        "previous_checkpoint_commit", "previous_checkpoint", "current_checkpoint",
        "latest_audit", "continuation_cursor", "updated",
    ):
        text = replace_top_level_value(text, key, updated[key])
    if json.loads(text) != updated:
        raise ValueError("format-preserving state output differs from planned JSON")
    return text


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-rig-keyboard-bypass-ui-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
        temporary_path = None
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "apply", "verify", "test"))
    action = parser.parse_args().action
    try:
        if action == "verify":
            head = git("rev-parse", "HEAD")
            if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
                raise ValueError("fetch and synchronize main before published-ledger verification")
            published = json.loads(subprocess.run(
                ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
                check=True, capture_output=True, text=True,
            ).stdout)
            current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
            for state in (published, current):
                validate_state(state)
                if matching(state["completed_checkpoints"], NAME) != [RECORD] or \
                        matching(state["active_goal_checkpoints"], NAME) != [ACTIVE_RECORD] or \
                        state["continuation_cursor"].get("next_feature") != NEXT_FEATURE:
                    raise ValueError("published UI-14f24 record or next-flow cursor differs")
            if current != published:
                raise ValueError("working research-state differs from published main")
            print(f"Verified published {NAME}; {len(published['completed_checkpoints'])} completed checkpoints and 19 independent research items retained.")
            return 0

        base, base_text = base_state()
        proposed = updated_state(base)
        planned = render(base_text, proposed)
        if action == "plan":
            print(json.dumps({
                "base_commit": BASE_COMMIT, "previous": PREVIOUS_NAME, "checkpoint": NAME,
                "next_feature": NEXT_FEATURE,
                "completed_before": len(base["completed_checkpoints"]),
                "completed_after": len(proposed["completed_checkpoints"]),
                "research_queue": len(base["next_research"]),
            }, indent=2))
            return 0
        if action == "test":
            print("UI-14f24 checkpoint and format-preserving research-state update passed.")
            return 0
        if STATE_PATH.read_text(encoding="utf-8") != base_text:
            raise ValueError("local research-state.json differs from published base")
        write_atomic(planned)
        print(f"Recorded {NAME}; next: {NEXT_FEATURE}")
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"rig keyboard bypass checkpoint {action} failed: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
