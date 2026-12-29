#!/usr/bin/env python3
"""Record the filtered-catalog to current-rig selection checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-29"
IMPLEMENTATION_COMMIT = "9d8657658d7b373e2a526be853f945477b3aa531"
PREVIOUS_NAME = "Flagship browser 780 px Mono Guitar Synth preset review — UI-14f30"
NAME = "Flagship browser current-rig selection beside filtered catalog — UI-14f31"
NEXT_FEATURE = (
    "UI-14f32: verify keyboard activation and visible focus for sticky current-rig "
    "summary items while filtered discovery and local Guitar-TECHS playback remain active."
)
STATUS = (
    "The numbered Current rig summary is selectable beside filtered discovery. Activating "
    "an editable item opens its existing control panel while preserving category/search; "
    "closing the editor restores focus to the same summary item and keeps the filters. The "
    "local Guitar-TECHS source and Worklet remain active with finite non-silent captured "
    "stereo frames through enable, bypass, editor open, and return."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Browser/WASM current-rig selection and filtered discovery",
    "source_revision": {
        "implementation_commit": IMPLEMENTATION_COMMIT,
        "ui": "Sticky numbered current-rig summary, category/search catalog, existing active-rig editor and focus return.",
        "runtime": (
            "HeadlessChrome 151 at 320x844, 390x844, 800x900, and 1280x900; "
            "prerecorded stereo Guitar-TECHS DI; browser output muted."
        ),
    },
    "feature": (
        "Select a loaded current-rig item from filtered discovery, edit its existing mapped "
        "controls, then return to the same summary item without changing the filters or "
        "restarting local guitar playback."
    ),
    "verification": {
        "automated": (
            "`make -s web-test-rig-handoff` and `make -s web-test-rig-handoff-review` pass. "
            "The review confirms all six live-rig entries have 44 px accessible buttons; a "
            "mapped item opens its current control panel; category `drive` and search `treble "
            "booster` survive open/close; focus returns to the same item; the source and "
            "Worklet identities stay fixed; and 32 captured 128-frame stereo blocks remain "
            "finite and non-silent around each action."
        ),
        "responsive_review": (
            "Fresh views at 320x844, 390x844, 800x900, and 1280x900 were visually inspected. "
            "The summary uses one column at 320, two at 390, four at 800, and six at 1280; "
            "there is no horizontal overflow. The 320 px check exposed sticky navigation "
            "overlap; the summary now sticks at 68 px and clears the 63 px navigation bottom."
        ),
        "neighboring_regressions": (
            "`make -s web-test-rig-catalog web-test-rig-inline test-localization "
            "test-ui-review-artifact` passes. The catalog reports 168 rows and 80 Save "
            "rig-supported blocks; all 168 mapped editors pass; localization passes 18/18; "
            "review-artifact tests pass 3/3."
        ),
        "visual_artifacts": (
            "Every reviewed PNG was renamed with the exact `-revied` suffix, then removed "
            "using exact reviewed-scratch plan/apply. No screenshot or video is tracked."
        ),
        "resources": (
            "No DSP algorithm, effect state, callback work, audio buffer, endpoint conversion, "
            "or fixed latency changed; added DSP CPU and processor state are 0% and +0 B. "
            "Browser UI CPU and DOM memory were not measured."
        ),
        "repository_checks": (
            "Browser/WASM and neighboring regressions pass. `make -s test-docs "
            "research-verify`, `jq empty research-state.json`, and `git diff --check` are "
            "run before the research ledger is published."
        ),
        "publication": (
            "Implementation commit `9d8657658d7b373e2a526be853f945477b3aa531` is pushed "
            "to upstream main. This checkpoint records its flow and responsive review."
        ),
    },
    "remaining": [
        NEXT_FEATURE,
        "Native handset file-picker and screen-reader announcement behavior remain device/assistive-technology gated.",
        "Human listening, physical output, sustained target-device timing, and physical switch feedback remain manual.",
        "Legacy/non-descriptor numeric entry, unified chain-first presentation, other browser flows, and full flagship UI fidelity remain open.",
    ],
    "qualification": (
        "HeadlessChrome output is muted; finite non-silent capture verifies flow continuity, "
        "not human listening or physical output. This is not complete flagship UI parity and "
        "does not cover keyboard-only activation or physical-device behavior."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}


def load_state() -> dict[str, object]:
    with STATE_PATH.open("r", encoding="utf-8") as source:
        state = json.load(source)
    if not isinstance(state, dict):
        raise ValueError("research-state.json must contain a JSON object")
    return state


def proposed_state(state: dict[str, object]) -> dict[str, object]:
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or current.get("name") != PREVIOUS_NAME:
        raise ValueError("current_checkpoint changed; reconcile before recording")
    if not isinstance(latest, dict) or latest.get("name") != PREVIOUS_NAME:
        raise ValueError("latest_audit changed; reconcile before recording")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(result["current_checkpoint"])
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = result.get(key)
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError(f"{key} must remain a list of objects")
        if any(row.get("name") == NAME for row in rows):
            raise ValueError(f"{NAME} already exists in {key}")
        rows.insert(0, copy.deepcopy(RECORD))

    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = IMPLEMENTATION_COMMIT
    result["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": "Browser/WASM current-rig selection and filtered discovery",
        "status": STATUS,
    }
    result["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(result["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] = (
        cursor["qualification"] + " UI-14f31 is published and verified on main. "
        "The next browser check is keyboard activation and visible focus for the sticky "
        "current-rig summary; native screen-reader, physical-device, and quiet-host gates "
        "remain unchanged."
    )
    result["continuation_cursor"] = cursor
    return result


def verify_state(state: dict[str, object]) -> None:
    if state.get("latest_audit") != RECORD:
        raise ValueError("latest_audit does not match UI-14f31")
    current = state.get("current_checkpoint", {})
    if current.get("name") != NAME or current.get("status") != STATUS:
        raise ValueError("current_checkpoint does not identify UI-14f31")
    if state.get("previous_checkpoint_commit") != IMPLEMENTATION_COMMIT:
        raise ValueError("previous_checkpoint_commit does not match the implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance to UI-14f32")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent research queue was changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        rows = state.get(key)
        matches = [row for row in rows if isinstance(row, dict) and row.get("name") == NAME]
        if matches != [RECORD] or not rows or rows[0] != RECORD:
            raise ValueError(f"{key} does not have exactly one UI-14f31 head record")


def build_updated_text(original: str, state: dict[str, object]) -> str:
    if json.loads(original).get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("format-preserving update needs the UI-14f30 base")
    operations: list[tuple[int, int, str]] = []
    decoder = json.JSONDecoder()

    for key in (
        "updated", "previous_checkpoint", "previous_checkpoint_commit",
        "current_checkpoint", "latest_audit", "continuation_cursor",
    ):
        match = re.search(rf'(?m)^  "{re.escape(key)}"\s*:\s*', original)
        if match is None:
            raise ValueError(f"top-level {key} field is missing")
        start = match.end()
        _, end = decoder.raw_decode(original, start)
        serialized = json.dumps(state[key], ensure_ascii=False, indent=2)
        serialized = serialized.replace("\n", "\n  ")
        operations.append((start, end, serialized))

    serialized_record = textwrap.indent(
        json.dumps(RECORD, ensure_ascii=False, indent=2), "    ",
    )
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        match = re.search(rf'(?m)^  "{re.escape(key)}"\s*:\s*\[', original)
        if match is None:
            raise ValueError(f"top-level {key} array is missing")
        opening = original.index("[", match.start())
        operations.append((opening + 1, opening + 1, "\n" + serialized_record + ","))

    updated = original
    for start, end, replacement in sorted(operations, key=lambda item: item[0], reverse=True):
        updated = updated[:start] + replacement + updated[end:]
    if json.loads(updated) != state:
        raise ValueError("format-preserving state update did not match the planned object")
    return updated


def write_state(content: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", newline="\n", dir=ROOT,
            prefix=".research-state-ui14f31-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(content)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    state = load_state()
    if mode == "verify":
        verify_state(state)
        print("Verified UI-14f31 checkpoint; 19 independent research items preserved.")
        return 0
    if mode == "plan":
        updated = proposed_state(state)
        print(
            f"Plan UI-14f31: completed {len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}; active goal "
            f"{len(state['active_goal_checkpoints'])} -> {len(updated['active_goal_checkpoints'])}; "
            "preserve all 19 independent research items."
        )
        return 0

    original = STATE_PATH.read_text(encoding="utf-8")
    if state.get("current_checkpoint", {}).get("name") == PREVIOUS_NAME:
        updated = proposed_state(state)
        content = build_updated_text(original, updated)
    elif state.get("current_checkpoint", {}).get("name") == NAME:
        head_text = subprocess.run(
            ["git", "show", "HEAD:research-state.json"], cwd=ROOT,
            check=True, capture_output=True, text=True,
        ).stdout
        head_state = json.loads(head_text)
        if head_state.get("current_checkpoint", {}).get("name") == NAME:
            if state != head_state:
                raise ValueError("research-state has local changes beyond the published checkpoint")
            verify_state(state)
            print("UI-14f31 research-state checkpoint is already current.")
            return 0
        updated = proposed_state(head_state)
        if state != updated:
            raise ValueError("research-state changed beyond the planned UI-14f31 update")
        content = build_updated_text(head_text, updated)
    else:
        raise ValueError("current checkpoint changed; reconcile before recording")
    write_state(content)
    updated = load_state()
    verify_state(load_state())
    print(
        f"Recorded {NAME}; completed={len(updated['completed_checkpoints'])}, "
        f"active_goal={len(updated['active_goal_checkpoints'])}, independent_research=19."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
