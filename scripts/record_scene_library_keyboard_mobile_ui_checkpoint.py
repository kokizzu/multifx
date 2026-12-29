#!/usr/bin/env python3
"""Record the phone-width scene-library import/export review."""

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
BASE_COMMIT = "edd1c0f05a18cb66f86addab0c6235156e6d8224"
PREVIOUS_NAME = "Flagship browser phone-width keyboard scene save/load — UI-14f27"
NAME = "Flagship browser phone-width keyboard scene library — UI-14f28"
NEXT_FEATURE = (
    "UI-14f29: review phone-width keyboard preset save/open, dirty-state recovery, and safe Apply against the "
    "flagship preset workflow while local guitar playback continues; native file-picker and screen-reader behavior "
    "remain device-gated."
)
STATUS = (
    "At 390x844, keyboard navigation exports the full eight-slot schema-v26 scene library to a local JSON Blob, "
    "requests Import, and opens a comparison preview before replacement. The preview identifies changed names and "
    "warns in orange when a populated saved slot will be cleared. Keyboard Cancel leaves stored scenes unchanged "
    "and returns focus to Import; a second import plus Tab/Enter restores all eight reviewed slots and updates "
    "scene-switch labels. Export, cancel, and restore preserve the same local Guitar-TECHS source and Worklet, with "
    "16 adjacent finite, non-silent 128-frame blocks after each action."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser phone-width keyboard scene library review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "ui": "Production eight-slot scene export/import buttons and destructive restore comparison dialog.",
        "runtime": "HeadlessChrome 151 at 390x844 with local prerecorded stereo Guitar-TECHS DI; browser output muted.",
    },
    "feature": (
        "Review keyboard export, import, restore preview, cancel, and confirmed restore against the flagship scene "
        "workflow while local processed guitar playback remains active."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-scene-library-keyboard-mobile-review` passes with `web-js-check` as a prerequisite. "
            "Real Enter/Tab events export `tabletfx-effect-scenes-v26.json` as a local Blob, reach Import, request "
            "the file-selection entry point, and stage an eight-slot backup without changing storage. The preview "
            "shows a changed name and one populated slot marked for clearing. Enter on Cancel preserves the prior "
            "JSON and returns focus to Import; a second selection plus Tab/Enter on Restore all writes the reviewed "
            "canonical schema and updates switch labels. The same Guitar-TECHS source and Worklet retain 16 adjacent "
            "finite, non-silent 128-frame blocks after export, cancel, and restore."
        ),
        "visual_review": (
            "Inspected the fresh production restore dialog at 390x844. All eight saved/backup rows fit; the destructive "
            "Clear slot warning is visible in orange; Cancel and Restore all are fully visible, at least 44 px high, "
            "and the focused Cancel control has a 3 px outline. No horizontal overflow. The capture was 59,936 bytes, "
            "marked `-revied`, and removed through exact reviewed-scratch plan/apply; its empty output directory was "
            "removed separately. No screenshot or video is tracked."
        ),
        "regressions": (
            "`make -s web-test-scene-share test-localization test-ui-review-artifact` passes: local scene-sharing "
            "privacy/import checks, localization 18/18, and artifact-helper tests 3/3. The focused scene-library "
            "review passes with the production Import request, Cancel focus return, confirmed restore, and live audio."
        ),
        "resources": (
            "Only browser review coverage and Make/script wiring changed; production scene behavior is unchanged. "
            "No DSP callback work, effect state, buffers, conversion boundary, or fixed latency changed, so added DSP "
            "usage is 0%. HeadlessChrome callback CPU is not inferred."
        ),
        "repository_checks": (
            "The focused review and adjacent scene/share tests pass; `git diff --check` passes. `test-docs`, "
            "`research-verify`, JSON validation, and the format-preserving checkpoint verifier run after ledger apply."
        ),
        "publication": (
            "The focused browser-test checkpoint is pushed as "
            "`edd1c0f05a18cb66f86addab0c6235156e6d8224` and verified on upstream main; this ledger records the review."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "UI-14f30: investigate and fix the already-observed 780 px Mono Guitar Synth preset-review horizontal overflow; the existing run failed its page-fit assertion and was not rerun.",
        "Native handset file-picker, screen-reader announcements, physical switch feedback, human listening, and sustained target-device timing remain manual.",
        "Other browser flows and full flagship interaction coverage remain open; this one flow does not establish complete UI/UX parity.",
    ],
    "qualification": (
        "The import button's keyboard event and request to open the native picker are checked, then a local in-page "
        "fixture supplies the selected file. Native OS picker behavior is not tested. HeadlessChrome output is muted; "
        "finite non-silent captured blocks verify state and continuity, not human listening or physical endpoint behavior."
    ),
    "implementation_commit": BASE_COMMIT,
    "status": STATUS,
}
ACTIVE_RECORD = {key: RECORD[key] for key in ("name", "date", "category", "implementation_commit", "status")}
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
            raise ValueError("existing UI-14f28 record differs; inspect before replacement")
        return result
    latest = result.get("latest_audit")
    current = result.get("current_checkpoint")
    if not isinstance(latest, dict) or latest.get("name") != PREVIOUS_NAME or not isinstance(current, dict):
        raise ValueError("latest published checkpoint is no longer UI-14f27")
    previous_commit = latest.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("UI-14f27 has no implementation commit")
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
            prefix=".research-state-scene-library-keyboard-ui-", suffix=".tmp", delete=False,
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
                    raise ValueError("published UI-14f28 record or next-flow cursor differs")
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
            print("UI-14f28 checkpoint and format-preserving research-state update passed.")
            return 0
        if STATE_PATH.read_text(encoding="utf-8") != base_text:
            raise ValueError("local research-state.json differs from published base")
        write_atomic(planned)
        print(f"Recorded {NAME}; next: {NEXT_FEATURE}")
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"scene-library keyboard checkpoint {action} failed: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
