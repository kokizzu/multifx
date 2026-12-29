#!/usr/bin/env python3
"""Record the phone-width keyboard rig-edit browser review."""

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
BASE_COMMIT = "8d6e3acff73219b9976ef639fed9c7d43eb2def5"
PREVIOUS_NAME = "Flagship browser phone-width portable-share keyboard export — UI-14f22"
NAME = "Flagship browser phone-width keyboard rig edit — UI-14f23"
NEXT_FEATURE = (
    "UI-14f24: review the phone-width keyboard path for bypassing and re-enabling an active "
    "effect, including focus recovery and uninterrupted local-guitar playback; compare the "
    "visible controls and state feedback with the flagship crosswalk."
)
STATUS = (
    "At 390x844, real keyboard input navigates category and search, selects and enables one "
    "Treble Booster, returns to the rig, opens its editor, and changes Cutoff from 500 to "
    "510 Hz. The same prerecorded source and Worklet remain active, with 16 adjacent finite "
    "non-silent 128-frame blocks after both enable and edit. Focus indicators and layout pass."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser phone-width keyboard rig discovery and edit review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "ui": "Production effect catalog, live-rig handoff, and descriptor-backed effect editor.",
        "runtime": "HeadlessChrome 151 at 390x844 with local prerecorded stereo Guitar-TECHS DI.",
    },
    "feature": (
        "Review keyboard-only navigation from categorized effect discovery through enabling, "
        "returning to the live rig, opening an effect editor, and changing a parameter."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-rig-keyboard-edit-mobile-review` passes. Real keyboard events "
            "open the catalog, select Drive & fuzz, type the Treble Booster search, focus the "
            "single result, enable it, and traverse Clear filters and Save rig filter. Return "
            "to the rig, open the new block editor, and change Cutoff from 500 to 510 Hz. The "
            "same local audio source and Worklet remain active; 16 adjacent 128-frame blocks "
            "are finite and non-silent after enabling and after editing."
        ),
        "visual_review": (
            "Inspected a fresh production screenshot at 390x844. The editor controls fit "
            "without horizontal overflow and the focused Cutoff slider has a visible 2 px "
            "outline. The screenshot was marked with exact `-revied` and removed through the "
            "reviewed-scratch plan/apply; the empty task directory was also reviewed and "
            "removed. No screenshot or video is tracked."
        ),
        "accessibility_and_scope": (
            "The tested keyboard sequence covers category, search, result activation, return "
            "to rig, editor entry, and one parameter adjustment. It does not establish a "
            "complete keyboard-only audit, spoken screen-reader feedback, or physical switch "
            "behavior."
        ),
        "repository_checks": (
            "`make -s test-localization web-test-rig-catalog web-test-rig-handoff "
            "test-ui-review-artifact` passes (18/18 locale tests and 3/3 review-artifact "
            "tests); the focused target runs `web-js-check` as a prerequisite. `make -s "
            "test-docs research-verify` and `git diff --check` pass after this ledger update."
        ),
        "resources": (
            "This changes browser review coverage and visible keyboard focus styling only. No "
            "DSP algorithm, processor state, callback work, buffer, endpoint conversion, or "
            "fixed latency changed."
        ),
        "publication": f"Implementation commit {BASE_COMMIT} is published on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Native handset input/file-picker and screen-reader behavior remain unverified.",
        "Physical output, human listening, and sustained target-device timing remain manual.",
        "Catalog and active-rig presentation still differ from the flagship crosswalk; this single keyboard flow is not a parity claim.",
    ],
    "qualification": (
        "This checkpoint verifies one browser/WASM keyboard flow with prerecorded local guitar "
        "audio. HeadlessChrome output is muted; finite non-silent callback blocks do not establish "
        "human listening or physical endpoint behavior."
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
            raise ValueError("existing UI-14f23 record differs; inspect before replacement")
        return result
    latest = result.get("latest_audit")
    current = result.get("current_checkpoint")
    if not isinstance(latest, dict) or latest.get("name") != PREVIOUS_NAME or not isinstance(current, dict):
        raise ValueError("latest published checkpoint is no longer UI-14f22")
    previous_commit = latest.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("UI-14f22 has no implementation commit")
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
            prefix=".research-state-rig-keyboard-edit-ui-", suffix=".tmp", delete=False,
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
                    raise ValueError("published UI-14f23 record or next-flow cursor differs")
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
            print("UI-14f23 checkpoint and format-preserving research-state update passed.")
            return 0
        if STATE_PATH.read_text(encoding="utf-8") != base_text:
            raise ValueError("local research-state.json differs from published base")
        write_atomic(planned)
        print(f"Recorded {NAME}; next: {NEXT_FEATURE}")
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"rig keyboard edit checkpoint {action} failed: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
