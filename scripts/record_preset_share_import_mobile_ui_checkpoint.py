#!/usr/bin/env python3
"""Record the production portable-share import and Apply browser review."""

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
BASE_COMMIT = "e25fa53da0b6cdb9782d8f8886716912aef6ee00"
PREVIOUS_NAME = "Flagship browser phone-width portable preset share review — UI-14f19"
NAME = "Flagship browser phone-width portable share import and Apply — UI-14f20"
NEXT_FEATURE = (
    "UI-14f21: review keyboard-only focus and activation for the phone-width portable-share "
    "import and Apply handoff; keep UI-14 open and preserve physical-device gates."
)
STATUS = (
    "The production phone-width share importer stages the valid portable preset for review. "
    "Its visible Apply action changes the live rig only after explicit activation, then shows "
    "the application result in the share panel."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser phone-width portable preset import and Apply review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "ui": "Production portable-share importer, staged preset editor, in-panel Apply action, and live app status.",
        "runtime": "HeadlessChrome 151, 390x844 mobile emulation, local 48 kHz stereo Guitar-TECHS DI.",
    },
    "feature": (
        "Import a valid portable share through the production browser UI, keep the current "
        "live preset and playback unchanged while the new copy waits for review, and apply it "
        "explicitly without replacing the source or Worklet."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-preset-share-import-mobile-review` passes both the loaded-for-review "
            "and applied phases. Before Apply, live Clean Boost stays at 12 dB while the staged "
            "copy is 8 dB; source and Worklet identity are unchanged. The in-panel Apply action "
            "then changes the live value to 8 dB on the existing chain. Sixteen adjacent 256-frame "
            "blocks are finite and non-silent. `make -s web-test-preset-share test-preset-share "
            "test-ui-review-artifact` passes; share coverage reports zero network calls, device "
            "requests, AudioContexts, audio-buffer memory, or DSP callback work."
        ),
        "visual_review": (
            "Inspected fresh 390x844 production screenshots for loaded-for-review and after-Apply "
            "states. A visible in-panel Apply preset button sits next to the import status; after "
            "activation that status mirrors the app's successful 256-frame-fade result. Both "
            "screenshots were marked `-revied` and removed through exact reviewed-scratch plan/apply; "
            "no screenshot or video is tracked."
        ),
        "behavior_and_scope": (
            "The test selects the local prerecorded Guitar-TECHS fixture through the normal Play "
            "path and loads the portable JSON through the production import input. Import does not "
            "change live gain or replace playback. Only the separate Apply action changes live gain. "
            "The app status confirms the staged shared preset is applied."
        ),
        "resources": (
            "This is a browser preset/UI change only. It adds no DSP algorithm, audio processor state, "
            "callback work, PCM conversion, audio buffer, or fixed algorithm latency. The 16-block "
            "continuity check is a focused browser observation, not sustained device timing."
        ),
        "qualification": (
            "HeadlessChrome does not establish handset file-picker behavior, screen-reader acceptance, "
            "physical endpoint listening, human listening, or sustained Android/Linux/Windows timing."
        ),
        "repository_checks": (
            "`make -s web-js-check web-test-preset-share-import-mobile-review` passes; "
            "`make -s web-test-preset-share test-preset-share test-ui-review-artifact` passes; "
            "`make -s test-docs` reports 325 source requirements and 358 tracked rows; "
            "`git diff --check` passes."
        ),
        "publication": (
            f"Implementation commit {BASE_COMMIT} is on upstream main; fetch confirms zero ahead and behind."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Keep physical controller assignment and indicator verification gated on device access.",
        "Keep screen-reader review, human listening, endpoint/device checks, and quiet-host timing open.",
        "Keep the deferred Pitch Sequence and WASAPI Poly Sustain quiet-host checks pending; do not run them on a busy host.",
        "Active catalog toggles and switch assignments remain fixed to existing effect/scene slots; this does not establish arbitrary live-chain reorder.",
    ],
    "qualification": (
        "This review covers the production browser/WASM portable-share path with local prerecorded "
        "guitar audio. It does not claim flagship sound/UI parity, handset file-picker behavior, "
        "screen-reader acceptance, physical endpoint listening, or target-device performance."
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
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def matching(records: list[object], name: str) -> list[dict[str, object]]:
    return [item for item in records if isinstance(item, dict) and item.get("name") == name]


def synchronized_head() -> str:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the published implementation commit before ledger work")
    return head


def read_published_state() -> tuple[dict[str, object], str]:
    head = synchronized_head()
    text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    state = json.loads(text)
    if state.get("repository") != "https://github.com/kokizzu/multifx" or state.get("primary_branch") != "main":
        raise ValueError("research ledger repository identity changed")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent 19-item research queue changed")
    return state, text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    completed = result.get("completed_checkpoints")
    active = result.get("active_goal_checkpoints")
    cursor = result.get("continuation_cursor")
    latest = result.get("latest_audit")
    current = result.get("current_checkpoint")
    if not isinstance(completed, list) or not isinstance(active, list) or not isinstance(cursor, dict):
        raise ValueError("research ledger checkpoint collections changed")
    if matching(completed, NAME) or matching(active, NAME):
        if matching(completed, NAME) != [RECORD] or matching(active, NAME) != [ACTIVE_RECORD]:
            raise ValueError("existing UI-14f20 record differs; inspect before replacing")
        return result
    if not isinstance(latest, dict) or latest.get("name") != PREVIOUS_NAME or not isinstance(current, dict):
        raise ValueError("the latest published checkpoint is no longer UI-14f19")
    previous_commit = latest.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("UI-14f19 has no implementation commit")
    result["previous_checkpoint"] = copy.deepcopy(current)
    result["previous_checkpoint_commit"] = previous_commit
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"] = cursor
    result["completed_checkpoints"] = [copy.deepcopy(RECORD), *completed]
    result["active_goal_checkpoints"] = [copy.deepcopy(ACTIVE_RECORD), *active]
    result["updated"] = DATE
    return result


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
            prefix=".research-state-preset-share-import-ui-", suffix=".tmp", delete=False,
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
            if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
                raise ValueError("expected primary branch main")
            head = git("rev-parse", "HEAD")
            if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
                raise ValueError("fetch and synchronize main before published-ledger verification")
            published = json.loads(subprocess.run(
                ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
                check=True, capture_output=True, text=True,
            ).stdout)
            if matching(published.get("completed_checkpoints", []), NAME) != [RECORD] or \
                    matching(published.get("active_goal_checkpoints", []), NAME) != [ACTIVE_RECORD] or \
                    published.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
                raise ValueError("published UI-14f20 research checkpoint or cursor differs")
            current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
            if matching(current.get("completed_checkpoints", []), NAME) != [RECORD] or \
                    matching(current.get("active_goal_checkpoints", []), NAME) != [ACTIVE_RECORD] or \
                    current.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
                raise ValueError("local UI-14f20 research checkpoint or cursor differs")
            print(f"Verified published {NAME}; {len(published['completed_checkpoints'])} completed checkpoints, 19 independent research items retained.")
            return 0

        published, published_text = read_published_state()
        proposed = updated_state(published)
        if action == "plan":
            print(json.dumps({
                "action": action, "base_commit": BASE_COMMIT, "previous": PREVIOUS_NAME,
                "checkpoint": NAME, "next_feature": NEXT_FEATURE,
                "completed_before": len(published["completed_checkpoints"]),
                "pending_research_items": len(published["next_research"]),
            }, indent=2))
            return 0
        if action == "test":
            rendered = render_state_text(published_text, proposed)
            if json.loads(rendered) != proposed:
                raise ValueError("test render differs from the planned checkpoint")
            if proposed.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
                raise ValueError("test lost the next UI-14 flow")
            print("UI-14f20 record and format-preserving research-state update passed.")
            return 0
        if action == "apply":
            if matching(json.loads(STATE_PATH.read_text(encoding="utf-8")).get("completed_checkpoints", []), NAME):
                raise ValueError("UI-14f20 already exists locally; use verify")
            if STATE_PATH.read_text(encoding="utf-8") != published_text:
                raise ValueError("local research-state.json differs from the fetched published base")
            write_atomic(render_state_text(published_text, proposed))
            print(f"Recorded {NAME} from {BASE_COMMIT}; next: {NEXT_FEATURE}")
            return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"preset-share import checkpoint {action} failed: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
