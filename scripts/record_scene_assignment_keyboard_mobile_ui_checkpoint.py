#!/usr/bin/env python3
"""Record the phone-width keyboard scene-assignment review."""

from __future__ import annotations

import argparse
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
BASE_COMMIT = "e65f739255fe34ea07d4c05620378107e3eb7006"
PREVIOUS_NAME = "Flagship browser phone-width keyboard scenes and Perform — UI-14f25"
NAME = "Flagship browser phone-width keyboard scene assignment — UI-14f26"
NEXT_FEATURE = (
    "UI-14f27: review phone-width keyboard scene save/load, overwrite confirmation, and slot "
    "feedback against the flagship scene flow while local guitar playback continues; keep physical "
    "controller feedback gated on device access."
)
STATUS = (
    "At 390x844, real Enter opens Assign switches, Tab reaches Switch 1, ArrowDown saves a slot "
    "swap, and the next ArrowDown exercises failed storage: the previous mapping remains and the "
    "failure is announced. Tab x8 reaches Reset; Enter restores and saves the default layout. All "
    "eight labels fit, keyboard focus is visible, and original scene slots remain unchanged. The "
    "same local Guitar-TECHS source and Worklet retain 16 adjacent finite non-silent 128-frame "
    "blocks after save, failed save, and reset."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser phone-width keyboard scene assignment review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "ui": "Production eight-slot scene bank, browser-local switch map, saved/failure feedback, and reset control.",
        "runtime": "HeadlessChrome 151 at 390x844 with local prerecorded stereo Guitar-TECHS DI; browser output muted.",
    },
    "feature": (
        "Review keyboard access to switch assignment, successful and failed persistence feedback, "
        "and reset against the flagship switch flow while local processed guitar playback remains active."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-scene-assignment-keyboard-mobile-review` passes. Real Enter/Tab/ArrowDown "
            "events open the assignment panel, swap Switch 1 and Switch 2, and display saved feedback. "
            "A simulated local-storage failure preserves the last saved map and displays failure feedback. "
            "Tab x8 reaches Reset and Enter restores and persists the default map. Eight scene slots stay "
            "unchanged; all assignment targets meet the 44 px minimum and keyboard focus is visible. "
            "The same Guitar-TECHS source and Worklet retain 16 adjacent finite, non-silent 128-frame "
            "blocks after successful save, failed save, and reset."
        ),
        "visual_review": (
            "Inspected the fresh 390x844 production capture. All eight assignment labels fit in two "
            "columns, labels and values remain readable, the reset control and saved status fit, and "
            "Reset has a visible focus ring. The first run found a missing focus ring on the Assign "
            "switches summary; the next found the missing Reset ring. Both now pass. The screenshot "
            "was marked with exact `-revied` and removed through reviewed-scratch plan/apply; its empty "
            "output directory was removed as a separately reviewed selection. No screenshot or video is tracked."
        ),
        "regressions": (
            "`make -s test-localization test-ui-review-artifact web-test-scene-mapping "
            "web-test-scene-performance web-test-scene-switches` passes (18/18 locale, 3/3 artifact). "
            "The existing mapping and scene/Perform browser flows retain their local-audio recall checks. "
            "The new target runs `web-js-check` as a prerequisite."
        ),
        "resources": (
            "Only browser scene-assignment presentation and review coverage changed. Assignment metadata "
            "does not enter the audio callback; no DSP percentage, effect state, buffer, conversion boundary, "
            "or fixed latency changed."
        ),
        "repository_checks": (
            "The focused keyboard assignment browser target, scene mapping, scene Perform, and scene-switch "
            "regressions pass; `test-localization`, `test-ui-review-artifact`, `test-docs`, `research-verify`, "
            "JSON validation, and `git diff --check` pass after ledger application."
        ),
        "publication": f"Implementation commit {BASE_COMMIT} is pushed and verified on upstream main; this ledger records its review result.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Physical switch labels, LEDs, screen-reader announcements, and controller feedback remain unverified.",
        "Physical output, human listening, and sustained target-device timing remain manual.",
        "The browser's fixed effect slots and controls do not establish flagship hardware UI parity.",
    ],
    "qualification": (
        "HeadlessChrome output is muted. Finite non-silent captured blocks verify state and continuity, "
        "not human listening, physical endpoints, controller behavior, or target-device timing."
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
            raise ValueError("existing UI-14f26 record differs; inspect before replacement")
        return result
    latest = result.get("latest_audit")
    current = result.get("current_checkpoint")
    if not isinstance(latest, dict) or latest.get("name") != PREVIOUS_NAME or not isinstance(current, dict):
        raise ValueError("latest published checkpoint is no longer UI-14f25")
    previous_commit = latest.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("UI-14f25 has no implementation commit")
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
            prefix=".research-state-scene-assignment-keyboard-ui-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
        temporary_path = None
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "apply", "verify", "test"))
    action = parser.parse_args().action
    try:
        if action == "verify":
            head = git("rev-parse", "HEAD")
            if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
                raise ValueError("fetch and synchronize main before published-ledger verification")
            published_text = subprocess.run(
                ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
                check=True, capture_output=True, text=True,
            ).stdout
            published = json.loads(published_text)
            current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
            for state in (published, current):
                validate_state(state)
                if matching(state["completed_checkpoints"], NAME) != [RECORD] or \
                        matching(state["active_goal_checkpoints"], NAME) != [ACTIVE_RECORD] or \
                        state["continuation_cursor"].get("next_feature") != NEXT_FEATURE:
                    raise ValueError("published UI-14f26 record or next-flow cursor differs")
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
            print("UI-14f26 checkpoint and format-preserving research-state update passed.")
            return 0
        if STATE_PATH.read_text(encoding="utf-8") != base_text:
            raise ValueError("local research-state.json differs from published base")
        write_atomic(planned)
        print(f"Recorded {NAME}; next: {NEXT_FEATURE}")
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"scene assignment keyboard checkpoint {action} failed: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
