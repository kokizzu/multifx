#!/usr/bin/env python3
"""Record the phone-width keyboard scene and Perform review."""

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
BASE_COMMIT = "102b85f877b943e428bda24b3cb1aeb3972a5d6a"
PREVIOUS_NAME = "Flagship browser phone-width keyboard bypass and resume — UI-14f24"
NAME = "Flagship browser phone-width keyboard scenes and Perform — UI-14f25"
NEXT_FEATURE = (
    "UI-14f26: review the phone-width keyboard scene-assignment flow, including slot changes "
    "and reset/save feedback, against the flagship switch crosswalk; keep physical controller "
    "feedback gated on device access."
)
STATUS = (
    "At 390x844, real Tab/Enter/Shift+Tab/Escape actions open Perform, recall Clean then Lead "
    "with current-scene feedback, reach Stop and Panic mute, mute/release the same local guitar "
    "playback, stop, restore focus to Perform, and reopen. The same source and Worklet retain "
    "16 adjacent finite non-silent 128-frame blocks after scene recall and mute release; the "
    "muted tail peak is zero. Visible focus rings and layout pass."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser phone-width keyboard scene and Perform review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "ui": "Production local eight-slot scene bank and locked Perform dialog with Stop and Panic mute.",
        "runtime": "HeadlessChrome 151 at 390x844 with local prerecorded stereo Guitar-TECHS DI; browser output muted.",
    },
    "feature": (
        "Review real keyboard access to phone-width scene recall and safe Perform controls "
        "against the flagship switch crosswalk while local processed guitar playback remains active."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-scene-keyboard-mobile-review` passes. Real Tab/Enter/Shift+Tab/Escape "
            "opens Perform, recalls Clean and Lead with current-scene feedback, reaches Stop and "
            "Panic mute, mutes and releases audio, stops playback, restores focus, and reopens. "
            "After each scene recall and mute release, the same Guitar-TECHS source and Worklet "
            "retain 16 adjacent finite, non-silent 128-frame blocks; the captured muted tail peak "
            "is zero. The viewport has no horizontal overflow and controls are at least 44 px tall."
        ),
        "visual_review": (
            "Inspected the fresh 390x844 production Perform screenshot. Exit has a visible focus "
            "ring, Clean and Lead labels fit, Lead is visibly the last recalled scene, six empty "
            "slots are disabled, recall status is readable, and Stop and Panic mute fit together. "
            "The first run exposed missing focus rings on dialog buttons; the follow-up exposed "
            "the same gap on the restored Perform opener. Both now have visible focus styling. "
            "The screenshot was marked with exact `-revied` and removed through reviewed-scratch "
            "plan/apply; its empty output directory was also removed. No screenshot or video is tracked."
        ),
        "regressions": (
            "`make -s test-localization test-ui-review-artifact web-test-scene-switches "
            "web-test-scene-performance web-test-scene-mapping` passes (18/18 locale and 3/3 "
            "artifact checks); all three existing production scene regressions pass. The new "
            "mobile target runs `web-js-check` as a prerequisite."
        ),
        "resources": (
            "Only browser UI focus styling and automated review coverage changed. No DSP algorithm, "
            "effect state, audio callback, buffer, conversion boundary, or fixed latency changed; "
            "no new DSP percentage applies."
        ),
        "repository_checks": (
            "The focused keyboard browser target and existing scene, Perform, and assignment "
            "regressions pass; `make -s test-docs`, `make -s research-verify`, JSON validation, "
            "and `git diff --check` pass after ledger application."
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
        "HeadlessChrome output is muted. Finite non-silent captured blocks verify state and "
        "continuity, not human listening, physical endpoints, controller behavior, or target-device timing."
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
            raise ValueError("existing UI-14f25 record differs; inspect before replacement")
        return result
    latest = result.get("latest_audit")
    current = result.get("current_checkpoint")
    if not isinstance(latest, dict) or latest.get("name") != PREVIOUS_NAME or not isinstance(current, dict):
        raise ValueError("latest published checkpoint is no longer UI-14f24")
    previous_commit = latest.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("UI-14f24 has no implementation commit")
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
            prefix=".research-state-scene-keyboard-ui-", suffix=".tmp", delete=False,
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
                    raise ValueError("published UI-14f25 record or next-flow cursor differs")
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
            print("UI-14f25 checkpoint and format-preserving research-state update passed.")
            return 0
        if STATE_PATH.read_text(encoding="utf-8") != base_text:
            raise ValueError("local research-state.json differs from published base")
        write_atomic(planned)
        print(f"Recorded {NAME}; next: {NEXT_FEATURE}")
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"scene keyboard checkpoint {action} failed: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
