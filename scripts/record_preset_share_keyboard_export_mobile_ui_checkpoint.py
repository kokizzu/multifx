#!/usr/bin/env python3
"""Record the phone-width portable-share keyboard export review."""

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
BASE_COMMIT = "b516b0a8300d1391c4b0905a91075cc7247d02ec"
PREVIOUS_NAME = "Flagship browser phone-width portable-share keyboard handoff — UI-14f21"
NAME = "Flagship browser phone-width portable-share keyboard export — UI-14f22"
NEXT_FEATURE = (
    "UI-14f23: review the phone-width keyboard flow from categorized effect discovery "
    "through selecting and editing one live-rig effect; record focus, layout, and audio "
    "acceptance evidence and keep UI-14 open."
)
STATUS = (
    "At 390x844, 19 real keyboard events traverse portable-share disclosure, format help, "
    "preview, consent, stale-download rejection, recovery, and final Download. Stale edited "
    "preset data produces no file, clears consent and preview with an explicit status; a "
    "fresh review then downloads exactly one local blob. Visible focus outlines pass."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser phone-width portable-share keyboard export review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "ui": "Production portable-share disclosure, JSON export preview, review consent, Download action, and stale-preview guard.",
        "runtime": "HeadlessChrome 151 at 390x844; local preset fixture and browser-created download blob.",
    },
    "feature": (
        "Review keyboard-only preparation, consent, stale-export rejection and recovery, "
        "and local download through the production portable-share UI."
    ),
    "verification": {
        "automated": (
            "`make -s test-localization web-test-preset-share test-preset-share "
            "web-test-preset-share-keyboard-mobile-review "
            "web-test-preset-share-keyboard-export-mobile-review test-ui-review-artifact` "
            "passes; localization is 18/18 and artifact helpers are 3/3. The export flow "
            "sends 19 Tab/Enter/Space events, requires `:focus-visible` with a 2 px outline, "
            "checks sanitized bounded JSON, and verifies exactly one `blob:` download whose "
            "bytes match the reviewed preview. Editing Clean Boost makes the previous review "
            "stale; Enter on Download is rejected with `preset.share.status.edited`, clears "
            "consent and preview, and creates no file. Re-preparing and re-reviewing the 11 dB "
            "copy succeeds. The neighboring keyboard import/Apply flow retains same source "
            "and Worklet, with 16 finite non-silent 256-frame blocks. General browser sharing "
            "reports zero network calls, device requests, AudioContexts, audio-buffer memory, "
            "and DSP callback work; native portable-share tests pass."
        ),
        "visual_review": (
            "Inspected a fresh 390x844 production screenshot after the reviewed local download. "
            "The JSON stays inside its bounded scroll region; the consent label and Download "
            "button remain readable, with the focused button showing a clear 2 px outline. The "
            "status says the file was downloaded locally and not sent. The adjacent f21 Apply "
            "regression screenshot was also reviewed. Both captures were marked `-revied` and "
            "removed through exact reviewed-scratch plan/apply; their empty task directories "
            "were removed. No screenshot or video is tracked."
        ),
        "behavior_and_scope": (
            "The flow uses the production browser share controls and local preset data. The stale "
            "guard is checked when Download is activated: it prevents the stale blob, clears "
            "consent and preview, and tells the user to prepare and review again. The replacement "
            "preview is rebuilt and the exact reviewed bytes are downloaded from a browser-local "
            "blob. No network or device access is used."
        ),
        "resources": (
            "This adds browser test coverage only. No DSP algorithm, processor state, audio buffer, "
            "callback work, endpoint conversion, or fixed latency changed."
        ),
        "qualification": (
            "HeadlessChrome mobile emulation does not establish native handset file-picker or "
            "screen-reader behavior, physical endpoint output, human listening, or sustained "
            "Android/Linux/Windows timing."
        ),
        "repository_checks": (
            "`make -s test-localization web-test-preset-share test-preset-share "
            "web-test-preset-share-keyboard-mobile-review "
            "web-test-preset-share-keyboard-export-mobile-review test-ui-review-artifact` "
            "passes; `make -s web-js-check` is a prerequisite of both browser review targets. "
            "`make -s test-docs`, `make -s research-verify`, and `git diff --check` pass."
        ),
        "publication": f"Implementation commit {BASE_COMMIT} is published on upstream main.",
    },
    "remaining": [
        NEXT_FEATURE,
        "Keep native handset file-picker, screen-reader, human-listening, endpoint, and device-timing checks open.",
        "Keep physical controller assignment and indicator verification gated on device access.",
        "Keep deferred Pitch Sequence and WASAPI Poly Sustain timing checks pending; do not run them on a busy host.",
        "Active catalog toggles and switch assignments still use fixed effect/scene slots; arbitrary live-chain reorder remains open.",
    ],
    "qualification": (
        "This review covers one production browser/WASM keyboard flow. It does not claim full "
        "flagship UI parity or close native file-picker, assistive-technology, listening, hardware, "
        "quiet-host, or target-device checks."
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


def published_state() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != BASE_COMMIT or head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize the published implementation commit before ledger work")
    base_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
        check=True, capture_output=True, text=True,
    ).stdout
    base = json.loads(base_text)
    if base.get("repository") != "https://github.com/kokizzu/multifx" or base.get("primary_branch") != "main":
        raise ValueError("research ledger repository identity changed")
    if len(base.get("next_research", [])) != 19:
        raise ValueError("independent 19-item research queue changed")
    return base, base_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(base)
    completed = result.get("completed_checkpoints")
    active = result.get("active_goal_checkpoints")
    cursor = result.get("continuation_cursor")
    latest = result.get("latest_audit")
    current = result.get("current_checkpoint")
    if not isinstance(completed, list) or not isinstance(active, list) or not isinstance(cursor, dict):
        raise ValueError("research ledger checkpoint collections changed")
    prior_complete = matching(completed, NAME)
    prior_active = matching(active, NAME)
    if prior_complete or prior_active:
        if prior_complete != [RECORD] or prior_active != [ACTIVE_RECORD]:
            raise ValueError("existing UI-14f22 record differs; inspect before replacing")
        return result
    if not isinstance(latest, dict) or latest.get("name") != PREVIOUS_NAME or not isinstance(current, dict):
        raise ValueError("the latest published checkpoint is no longer UI-14f21")
    previous_commit = latest.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("UI-14f21 has no implementation commit")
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
            prefix=".research-state-preset-share-keyboard-export-ui-", suffix=".tmp", delete=False,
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
            if git("rev-parse", "--abbrev-ref", "HEAD") != "main" or \
                    head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
                raise ValueError("fetch and synchronize main before published-ledger verification")
            states = [json.loads(subprocess.run(
                ["git", "show", f"{head}:research-state.json"], cwd=ROOT,
                check=True, capture_output=True, text=True,
            ).stdout), json.loads(STATE_PATH.read_text(encoding="utf-8"))]
            for state in states:
                if matching(state.get("completed_checkpoints", []), NAME) != [RECORD] or \
                        matching(state.get("active_goal_checkpoints", []), NAME) != [ACTIVE_RECORD] or \
                        state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE or \
                        len(state.get("next_research", [])) != 19:
                    raise ValueError("published UI-14f22 ledger or independent research queue differs")
            print(f"Verified published {NAME}; {len(states[0]['completed_checkpoints'])} completed checkpoints, 19 independent research items retained.")
            return 0

        base, base_text = published_state()
        proposed = updated_state(base)
        if action == "plan":
            print(json.dumps({
                "action": action, "base_commit": BASE_COMMIT, "previous": PREVIOUS_NAME,
                "checkpoint": NAME, "next_feature": NEXT_FEATURE,
                "completed_before": len(base["completed_checkpoints"]),
                "pending_research_items": len(base["next_research"]),
            }, indent=2))
            return 0
        if action == "test":
            render_state_text(base_text, proposed)
            print("UI-14f22 record and format-preserving research-state update passed.")
            return 0
        if STATE_PATH.read_text(encoding="utf-8") != base_text:
            raise ValueError("local research-state.json differs from the fetched published base")
        write_atomic(render_state_text(base_text, proposed))
        print(f"Recorded {NAME} from {BASE_COMMIT}; next: {NEXT_FEATURE}")
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"preset-share keyboard export checkpoint {action} failed: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
