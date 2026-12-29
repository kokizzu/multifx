#!/usr/bin/env python3
"""Record the phone-width keyboard preset save/open/Apply review."""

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
BASE_COMMIT = "d9fc47284d4d57d2c77c1c7125f562cf392e76e8"
PREVIOUS_NAME = "Flagship browser phone-width keyboard scene library — UI-14f28"
NAME = "Flagship browser phone-width keyboard preset save/open and Apply — UI-14f29"
NEXT_FEATURE = (
    "UI-14f30: reproduce and fix the previously observed 780 px Mono Guitar Synth preset-review horizontal overflow; "
    "the existing run failed with document scroll width 855 and remains unrerun."
)
STATUS = (
    "At 390x844, real Tab/Enter actions navigate to Presets, save a named local copy, cancel and confirm replacement "
    "of a dirty copy, then explicitly Apply the reviewed preset. The saved Clean Boost value is 8 dB while the edited "
    "live copy is 10 dB; Cancel preserves 10 dB and playback, confirmed Open stages 8 dB without applying it, and "
    "Apply returns live gain to 8 dB on the same source and Worklet. Sixty-four finite, non-silent 128-frame blocks "
    "cover edit/cancel/open and sixteen more cover Apply. The phone layout has no horizontal overflow, all checked "
    "controls are at least 44 px, and focus moves to Open after cancel and Apply after successful Open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser phone-width keyboard preset save/open and Apply review",
    "source_revision": {
        "implementation_commit": BASE_COMMIT,
        "ui": "Local preset save-as-copy, async dirty-copy confirmation, review-only open, explicit Apply, and keyboard focus behavior.",
        "runtime": "HeadlessChrome 151 at 390x844 with prerecorded stereo Guitar-TECHS DI; browser output muted.",
    },
    "feature": (
        "Review the local preset keyboard flow against the flagship preset-library crosswalk while guitar playback "
        "continues; keep Open separate from the explicit audio Apply action."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-preset-save-open-keyboard-mobile-review` passes with `web-js-check` as a prerequisite. "
            "Real Tab/Enter actions navigate to Presets, save `Practice Lead`, open and cancel a dirty-copy replacement, "
            "open it again and confirm, then explicitly Apply. Test-only input/change events set Clean Boost to 8 dB "
            "before saving and 10 dB in the live copy. The browser driver accepts the real asynchronous native "
            "confirmation while the local file import resolves. Open leaves live gain at 10 dB until Apply; afterward "
            "live gain is 8 dB. Source and Worklet identities stay fixed. Sixty-four finite, non-silent 128-frame blocks "
            "are checked around edit/cancel/open and sixteen after Apply."
        ),
        "visual_review": (
            "Inspected the fresh production 390x844 capture after Apply. Sticky navigation remains visible, Apply sits "
            "below it, the page has no horizontal overflow, and the preset-library input, select, and action controls "
            "meet the 44 px minimum. The image was marked with the exact `-revied` suffix and removed using the "
            "reviewed-scratch plan/apply target; the exact empty task directory was also planned and removed. No image "
            "or video is tracked."
        ),
        "regressions": (
            "`make -s web-test-preset-library web-test-preset-share test-localization test-ui-review-artifact "
            "test-docs` passes: 12 preset-library cases, 26 copy/order cases, 57 portable-preset cases, localization "
            "18/18, artifact-helper 3/3, and documentation 325 source requirements / 358 tracked rows. The focused "
            "keyboard/audio test also passes after the final driver change."
        ),
        "resources": (
            "Only browser test orchestration, preset save/open focus recovery, and responsive focus/target-size styling "
            "changed. No DSP algorithm, callback work, processor state, audio buffer, endpoint conversion, or fixed "
            "latency changed; added DSP CPU is 0% and processor state is +0 B. Browser UI-control CPU and JavaScript "
            "heap usage were not measured."
        ),
        "repository_checks": (
            "Focused browser/WASM Play, preset-library, preset-share, localization, artifact, documentation, and "
            "`git diff --check` checks pass. Human listening, native handset file-picker, screen-reader, physical "
            "output, and target-device timing remain unverified."
        ),
        "publication": (
            "Implementation is published on upstream main as `d9fc47284d4d57d2c77c1c7125f562cf392e76e8`; this "
            "checkpoint records its visual and flow review."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Native handset file-picker and screen-reader announcement behavior remain device/assistive-technology gated.",
        "Human listening, physical output, sustained target-device timing, and physical switch feedback remain manual.",
        "Other browser flows and full flagship interaction coverage remain open; this one flow does not establish complete UI/UX parity.",
    ],
    "qualification": (
        "The local library path uses IndexedDB and a synthetic in-page File/DataTransfer to exercise the existing app "
        "importer; it does not exercise a native OS file picker. HeadlessChrome output is muted. Captured finite, "
        "non-silent blocks verify state and continuity, not human listening. The parameter edit itself uses test-only "
        "input/change events; save, open, cancel, confirm, and Apply are driven with keyboard Tab/Enter events."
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
            raise ValueError("existing UI-14f29 record differs; inspect before replacement")
        return result
    latest = result.get("latest_audit")
    current = result.get("current_checkpoint")
    if not isinstance(latest, dict) or latest.get("name") != PREVIOUS_NAME or not isinstance(current, dict):
        raise ValueError("latest published checkpoint is no longer UI-14f28")
    previous_commit = latest.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("UI-14f28 has no implementation commit")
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
            prefix=".research-state-preset-keyboard-ui-", suffix=".tmp", delete=False,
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
                    raise ValueError("published UI-14f29 record or next-flow cursor differs")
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
            print("UI-14f29 checkpoint and format-preserving research-state update passed.")
            return 0
        if STATE_PATH.read_text(encoding="utf-8") != base_text:
            raise ValueError("local research-state.json differs from published base")
        write_atomic(planned)
        print(f"Recorded {NAME}; next: {NEXT_FEATURE}")
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"preset save/open keyboard checkpoint {action} failed: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
