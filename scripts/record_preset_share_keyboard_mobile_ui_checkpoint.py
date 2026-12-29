#!/usr/bin/env python3
"""Record the phone-width portable-share keyboard review."""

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
BASE_COMMIT = "5e61739e9a637b2ec49a06db78722f8af78b9489"
PREVIOUS_NAME = "Flagship browser phone-width portable share import and Apply — UI-14f20"
NAME = "Flagship browser phone-width portable-share keyboard handoff — UI-14f21"
NEXT_FEATURE = (
    "UI-14f22: review keyboard-only focus and activation for the phone-width portable-share "
    "export preview, consent and Download flow; verify local-only output and stale-preview "
    "recovery; keep UI-14 open."
)
STATUS = (
    "At 390x844, keyboard-only navigation opens portable-share details, reaches Import, "
    "activates its local file input, then reaches and activates Apply with visible focus. "
    "The live rig stays unchanged until explicit Apply."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser phone-width portable-share keyboard review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "ui": "Production portable-share disclosure, import control, in-panel Apply action, and English/Indonesian empty-preview status.",
        "runtime": "HeadlessChrome 151, 390x844 mobile emulation, local 48 kHz stereo Guitar-TECHS DI.",
    },
    "feature": (
        "Review the production portable-share import and explicit Apply handoff with real "
        "browser Tab and Enter events while preserving live audio until Apply."
    ),
    "verification": {
        "automated": (
            "`make -s test-localization web-test-preset-share-keyboard-mobile-review` passes "
            "(18/18 locale tests). HeadlessChrome sends real Tab/Enter events through the share "
            "disclosures, Prepare preview, Import, and the newly revealed Apply action. Import "
            "keeps live Clean Boost at 12 dB while the staged copy is 8 dB; Enter on Apply "
            "changes it to 8 dB on the same source and Worklet. Sixteen adjacent 256-frame "
            "blocks are finite and non-silent. Focus assertions require `:focus-visible` and "
            "a 2 px outline."
        ),
        "visual_review": (
            "Inspected a fresh production 390x844 screenshot after keyboard Apply. The focused "
            "Apply preset button has a clear 2 px outline without clipping. The adjacent blank "
            "preview now reads `No export preview is ready.` Both it and the f20 loaded/applied "
            "screenshots were marked `-revied` and removed through exact reviewed-scratch "
            "plan/apply. No screenshot or video is tracked."
        ),
        "behavior_and_scope": (
            "The browser test uses the normal Play path with prerecorded Guitar-TECHS DI. Enter "
            "on Import activates the hidden file input; the headless test intercepts the native "
            "picker event and injects a local File fixture. Tab reaches Apply and Enter invokes "
            "the production click handler. No network or device access is used."
        ),
        "resources": (
            "This is a browser UI/accessibility change only. No DSP algorithm, processor state, "
            "audio buffer, callback work, or fixed latency changed. The focused 16-block check "
            "does not establish sustained device timing."
        ),
        "qualification": (
            "HeadlessChrome verifies keyboard event and focus behavior, not native handset file "
            "picker selection, screen-reader acceptance, physical endpoint output, human listening, "
            "or sustained Android/Linux/Windows timing."
        ),
        "repository_checks": (
            "`make -s test-localization web-test-preset-share-keyboard-mobile-review` passes; "
            "`make -s web-test-preset-share-import-mobile-review test-ui-review-artifact "
            "web-test-preset-share test-preset-share` passes; `make -s test-docs` reports 325 "
            "source requirements and 358 tracked rows; `git diff --check` passes."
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
    prior_complete = matching(completed, NAME)
    prior_active = matching(active, NAME)
    if prior_complete or prior_active:
        if prior_complete != [RECORD] or prior_active != [ACTIVE_RECORD]:
            raise ValueError("existing UI-14f21 record differs; inspect before replacing")
        return result
    if not isinstance(latest, dict) or latest.get("name") != PREVIOUS_NAME or not isinstance(current, dict):
        raise ValueError("the latest published checkpoint is no longer UI-14f20")
    previous_commit = latest.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("UI-14f20 has no implementation commit")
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
            prefix=".research-state-preset-share-keyboard-ui-", suffix=".tmp", delete=False,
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
            local = json.loads(STATE_PATH.read_text(encoding="utf-8"))
            for state in (published, local):
                if matching(state.get("completed_checkpoints", []), NAME) != [RECORD] or \
                        matching(state.get("active_goal_checkpoints", []), NAME) != [ACTIVE_RECORD] or \
                        state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE or \
                        len(state.get("next_research", [])) != 19:
                    raise ValueError("published UI-14f21 ledger or independent research queue differs")
            print(f"Verified published {NAME}; {len(published['completed_checkpoints'])} completed checkpoints, 19 independent research items retained.")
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
            rendered = render_state_text(base_text, proposed)
            if json.loads(rendered) != proposed:
                raise ValueError("test render differs from the planned checkpoint")
            print("UI-14f21 record and format-preserving research-state update passed.")
            return 0
        if action == "apply":
            current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
            if matching(current.get("completed_checkpoints", []), NAME):
                raise ValueError("UI-14f21 already exists locally; use verify")
            if STATE_PATH.read_text(encoding="utf-8") != base_text:
                raise ValueError("local research-state.json differs from the fetched published base")
            write_atomic(render_state_text(base_text, proposed))
            print(f"Recorded {NAME} from {BASE_COMMIT}; next: {NEXT_FEATURE}")
            return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"preset-share keyboard checkpoint {action} failed: {error}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
