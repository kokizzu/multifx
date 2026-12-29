#!/usr/bin/env python3
"""Record the 780 px Mono Guitar Synth preset-review verification."""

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
BASE_COMMIT = "b073ab8d7d8c8b118eb32afc0a6ede433de23f05"
PREVIOUS_NAME = "Flagship browser phone-width keyboard preset save/open and Apply — UI-14f29"
NAME = "Flagship browser 780 px Mono Guitar Synth preset review — UI-14f30"
NEXT_FEATURE = (
    "UI-14f31: review the browser active-rig chain-edit flow against the flagship grid/editor crosswalk, "
    "including safe block order changes while local Guitar-TECHS playback continues. Active-rig reorder is "
    "currently an explicit gap; loaded-copy reorder remains a separate workflow."
)
STATUS = (
    "At 780x900 with mobile emulation, two current-main HeadlessChrome runs pass the Four-op FM v3 local-copy "
    "Save/Open-for-review/explicit-Apply flow while the same prerecorded Guitar-TECHS source and Worklet remain. "
    "The saved copy has 44 parameters; review does not change live audio until Apply, and captured output stays "
    "finite and non-silent. documentScrollWidth is 780 for a 780 px viewport, page overflow candidates are empty, "
    "and both preset panels fit. The 920 px fretboard is usable in its own 692 px overflow-x:auto wrapper. The "
    "earlier 855 px failure is not reproduced; its triggering conditions and cause are unknown, so no fix is claimed."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser/WASM Mono Guitar Synth preset review and responsive width",
    "source_revision": {
        "implementation_commit": "d9fc47284d4d57d2c77c1c7125f562cf392e76e8",
        "published_main_commit": BASE_COMMIT,
        "ui": "Mono Guitar Synth v3 Four-op FM local preset save, open-for-review, explicit Apply, and the existing sticky workspace navigation.",
        "runtime": "HeadlessChrome 151, 780x900 viewport with mobile emulation, prerecorded stereo Guitar-TECHS DI, muted browser output.",
    },
    "feature": (
        "Recheck the earlier 780 px page-width failure during the complete browser preset review while local "
        "processed guitar playback continues."
    ),
    "verification": {
        "automated": (
            "Two fresh `make -s web-test-rig-monosynth-review` runs at UI_REVIEW_WIDTH=780, "
            "UI_REVIEW_HEIGHT=900, and UI_REVIEW_MOBILE=true pass. Both report documentScrollWidth=780, "
            "pageContentFits=true, no pageHorizontalOverflowCandidates, and fitting import/library panels. "
            "The existing flow saves and opens the 44-value Four-op FM v3 copy for review and requires explicit "
            "Apply. The local source and Worklet stay unchanged before Apply; captured playback is finite and "
            "non-silent. The fretboard is intentionally wider than its viewport (920/692 px), has overflow-x:auto, "
            "and accepts horizontal scrolling."
        ),
        "visual_review": (
            "Inspected fresh 780x900 captures anchored on `#preset-library-title` and `#browser-preset-apply`. "
            "The library actions and staged-copy Apply/status are visible below the sticky navigation; controls fit "
            "the page. Each capture was marked with the exact `-revied` suffix, then removed through exact "
            "reviewed-scratch plan/apply. The task-owned empty scratch directory was separately planned and removed."
        ),
        "previous_failure": (
            "The previously reported documentScrollWidth=855 at viewport 780 was not reproduced on current main. "
            "The original run conditions and a root cause are unavailable; no product fix or regression cause is claimed."
        ),
        "resources": (
            "This is verification and documentation only. No DSP algorithm, effect state, callback work, audio buffer, "
            "endpoint conversion, or fixed latency changed; added DSP cost is 0%. Existing callback-percentage output "
            "varies between short HeadlessChrome runs and is not a device estimate."
        ),
        "repository_checks": (
            "The focused browser/WASM preset review passes twice. Documentation, research-state, screenshot-helper, "
            "JSON, and diff checks are run before publication."
        ),
        "publication": (
            "The prior implementation remains published as `d9fc47284d4d57d2c77c1c7125f562cf392e76e8`; this "
            "verification ledger is published separately on upstream main."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Native handset file-picker and screen-reader announcement behavior remain device/assistive-technology gated.",
        "Human listening, physical output, sustained target-device timing, and physical switch feedback remain manual.",
        "Other browser flows and full flagship interaction coverage remain open; this one flow does not establish complete UI/UX parity.",
    ],
    "qualification": (
        "HeadlessChrome output is muted; finite non-silent captured blocks verify state and continuity, not human "
        "listening or physical output. The local preset test uses the browser's IndexedDB and an in-page test fixture, "
        "not the native operating-system file picker. The previous 855 px run's exact conditions are unknown."
    ),
    "implementation_commit": "d9fc47284d4d57d2c77c1c7125f562cf392e76e8",
    "status": STATUS,
}
ACTIVE_RECORD = {
    key: RECORD[key]
    for key in ("name", "date", "category", "implementation_commit", "status")
}
CURRENT = {key: RECORD[key] for key in ("name", "date", "category", "status")}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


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
        raise ValueError("fetch and synchronize the published UI-14f29 checkpoint before ledger work")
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
            raise ValueError("existing UI-14f30 record differs; inspect before replacement")
        return result
    latest = result.get("latest_audit")
    current = result.get("current_checkpoint")
    if not isinstance(latest, dict) or latest.get("name") != PREVIOUS_NAME or not isinstance(current, dict):
        raise ValueError("latest published checkpoint is no longer UI-14f29")
    previous_commit = latest.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("UI-14f29 has no implementation commit")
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
            prefix=".research-state-monosynth-review-780-", suffix=".tmp", delete=False,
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
                    raise ValueError("published UI-14f30 record or next-flow cursor differs")
            if current != published:
                raise ValueError("working research-state differs from published main")
            print(
                f"Verified published {NAME}; {len(published['completed_checkpoints'])} completed checkpoints "
                f"and {len(published['next_research'])} independent research items retained."
            )
            return 0

        base, base_text = base_state()
        proposed = updated_state(base)
        planned = render(base_text, proposed)
        if action == "plan":
            print(json.dumps({
                "base_commit": BASE_COMMIT,
                "previous": PREVIOUS_NAME,
                "checkpoint": NAME,
                "next_feature": NEXT_FEATURE,
                "completed_before": len(base["completed_checkpoints"]),
                "completed_after": len(proposed["completed_checkpoints"]),
                "research_queue": len(base["next_research"]),
            }, indent=2))
            return 0
        if action == "test":
            print("UI-14f30 checkpoint and format-preserving research-state update passed.")
            return 0
        if STATE_PATH.read_text(encoding="utf-8") != base_text:
            raise ValueError("local research-state.json differs from published base")
        write_atomic(planned)
        print(f"Recorded {NAME}; next: {NEXT_FEATURE}")
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Mono Guitar Synth 780 px preset checkpoint {action} failed: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
