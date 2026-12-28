#!/usr/bin/env python3
"""Record the Mono Guitar Synth v3 browser Save rig review checkpoint."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from record_zoom_b1on_role_crosswalk_checkpoint import (
    insert_record,
    replace_top_level_value,
)

ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-29"
NAME = "Flagship browser Mono Guitar Synth v3 Save rig review — UI-14d88"
FEATURE_COMMIT = "851d5bde0130d6ece4d9b24ee0f7ae02e27d64d4"
PREVIOUS = "Flagship browser Poly Pitch preset and scene recall — UI-14d87"
NEXT_FEATURE = (
    "Continue UI-14d with the next supported catalogue-order Save rig effect after "
    "Mono Guitar Synth. Keep the UI-14d parent open and continue one browser/WASM "
    "flow at a time. Preserve the independent research, expression-volume, "
    "footswitch-display, and quiet-host/device queues."
)

STATUS = (
    "Mono Guitar Synth v3 Four-op FM browser capture and portable-share round-trip "
    "pass, while the Worklet accepts legacy 30-value and current 44-value state. "
    "The existing Save current rig regression passes with 79 supported types of "
    "168. The selected editor was reviewed at 320x780, 800x900, and 1280x900: "
    "the phone view stacks and scrolls, wider views use two and three columns, "
    "and the single-note/no-chord-tracking qualification stays visible. This is "
    "browser UI and state-adapter work, not a new DSP algorithm or device timing run."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "flagship browser preset and scene review",
    "source_revision": {
        "implementation": f"kokizzu/multifx commit {FEATURE_COMMIT}",
        "format": (
            "Mono Guitar Synth effect ID 52, v3 with 44 state values; legacy "
            "30-value Worklet messages are padded with the v3 defaults. Existing "
            "effect and Synth category membership are unchanged."
        ),
        "runtime": "HeadlessChrome 151, 48 kHz stereo, 128-frame browser callbacks.",
    },
    "feature": (
        "Keep the Four-op FM waveform and controls through browser rig capture and "
        "portable sharing, preserve the older Mono Guitar Synth state shape, and "
        "review the tested editor at phone, tablet, and desktop widths."
    ),
    "verification": {
        "browser": (
            "`make -s web-js-check web-test-rig-monosynth` passes with the default "
            "voice. `SYNTH_VOICE=fm-four-operator make -s web-test-rig-monosynth` "
            "passes with Four-op FM; the test verifies 40 range controls, the 14 "
            "FM labels and touch heights, selected edits, the 44-value Worklet "
            "state, and portable capture/share/restore of routing, index, ratio, "
            "level, and feedback."
        ),
        "save_rig": (
            "`make -s web-test-rig-capture` passes the existing Save current rig "
            "flow and reports 79 supported effect types of 168. The FM-specific "
            "portable capture round-trip is checked separately by the Mono Synth "
            "fixture; this does not claim a physical-device test."
        ),
        "visual_review": (
            "`web-test-rig-monosynth-review` passes at 320x780, 800x900, and "
            "1280x900. The 320 px view stacks controls and scrolls vertically; "
            "800 px uses two columns and 1280 px uses three. No horizontal overflow; "
            "the one-tracked-note/no-chord-tracking qualification is visible. "
            "Screenshots were visually inspected, renamed with `-revied`, and "
            "removed through reviewed-scratch plan/apply; none is tracked."
        ),
        "resources": (
            "Browser-reported stage state is 1,022,628 B. This follow-up changes "
            "the Worklet control-state adapter and tests only; it adds no processor "
            "algorithm, callback allocation, PCM conversion, or fixed latency. "
            "The published native FM timing remains in the preceding SYN-FM record; "
            "short HeadlessChrome percentages are noisy and not device guarantees."
        ),
        "repository_checks": (
            "`make -s web-js-check`, `make -s test-ui-review-artifact`, `make -s "
            "test-docs`, `make -s research-verify`, `jq empty research-state.json`, "
            "and `git diff --check` pass."
        ),
        "publication": (
            f"Browser implementation commit {FEATURE_COMMIT} is published on "
            "upstream main and verified at zero ahead/behind."
        ),
    },
    "remaining": [
        "Continue the next supported catalogue-order Save rig browser flow and keep the UI-14d parent open.",
        "Human listening, physical processor/firmware comparison, and sustained Android/Linux/Windows device timing remain manual.",
        "Physical Windows WASAPI and Linux JACK/PipeWire endpoint acceptance and Android app/device integration remain unverified.",
    ],
    "qualification": (
        "The browser state-adapter change does not alter the FM DSP core or establish "
        "polyphonic guitar tracking, ASD.4OP parity, or target-device performance."
    ),
    "implementation_commit": FEATURE_COMMIT,
    "status": STATUS,
}

ACTIVE_RECORD = {
    key: RECORD[key]
    for key in ("name", "date", "category", "implementation_commit", "status")
}
CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Browser Mono Guitar Synth v3 Save rig review",
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def validate_state(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("research state belongs to a different repository")
    if state.get("primary_branch") != "main":
        raise ValueError("research state no longer records main as primary")
    for key in ("completed_checkpoints", "active_goal_checkpoints", "next_research"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")
    if len(state["next_research"]) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def matching(records: list[object]) -> list[dict[str, object]]:
    return [
        item for item in records
        if isinstance(item, dict) and item.get("name") == NAME and item.get("date") == DATE
    ]


def published_base() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", FEATURE_COMMIT, head],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    base_text = subprocess.run(
        ["git", "show", f"{head}:research-state.json"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(base_text), base_text


def updated_state(base: dict[str, object]) -> dict[str, object]:
    validate_state(base)
    result = copy.deepcopy(base)
    completed = result["completed_checkpoints"]
    active = result["active_goal_checkpoints"]
    assert isinstance(completed, list) and isinstance(active, list)
    if matching(completed) or matching(active):
        if matching(completed) != [RECORD] or matching(active) != [ACTIVE_RECORD]:
            raise ValueError("existing UI-14d88 checkpoint differs; inspect before replacing")
        return result

    previous = copy.deepcopy(result.get("current_checkpoint"))
    previous_audit = result.get("latest_audit")
    if not isinstance(previous, dict) or previous.get("name") != PREVIOUS:
        raise ValueError("previous checkpoint changed; inspect research-state.json")
    if not isinstance(previous_audit, dict) or previous_audit.get("name") != PREVIOUS:
        raise ValueError("previous latest audit changed; inspect research-state.json")
    previous_commit = previous_audit.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("previous audit has no implementation commit")

    result["previous_checkpoint"] = previous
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


def render_state_text(base_text: str, updated: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", ACTIVE_RECORD)
    for key in (
        "previous_checkpoint_commit", "latest_audit", "previous_checkpoint",
        "current_checkpoint", "continuation_cursor", "updated",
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
            prefix=".research-state-monosynth-save-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
        temporary_path = None
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main(action: str) -> None:
    base, base_text = published_base()
    expected = updated_state(base)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current = json.loads(current_text)
    if action == "plan":
        print(
            f"UI-14d88 Mono Guitar Synth Save rig checkpoint: completed "
            f"{len(base['completed_checkpoints'])} -> {len(expected['completed_checkpoints'])}; "
            f"active {len(base['active_goal_checkpoints'])} -> "
            f"{len(expected['active_goal_checkpoints'])}; independent queue remains 19."
        )
    elif action == "test":
        if expected["next_research"] != base["next_research"]:
            raise ValueError("independent research queue changed")
        render_state_text(base_text, expected)
        print("Verified UI-14d88 checkpoint, queue preservation, and JSON round trip.")
    elif action == "apply":
        if current != base and current != expected:
            raise ValueError("research-state.json has unrelated changes; refusing to overwrite")
        output = render_state_text(base_text, expected)
        if current_text != output:
            write_atomic(output)
        print(
            f"Recorded UI-14d88 checkpoint: completed={len(expected['completed_checkpoints'])}, "
            f"active={len(expected['active_goal_checkpoints'])}, queued=19."
        )
    elif action == "verify":
        if current != expected:
            raise ValueError("UI-14d88 checkpoint or continuation cursor is missing/inconsistent")
        print(
            f"Verified UI-14d88 checkpoint: completed={len(current['completed_checkpoints'])}, "
            f"active={len(current['active_goal_checkpoints'])}, queued=19."
        )
    else:
        raise ValueError("usage: plan | test | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_monosynth_save_rig_checkpoint.py plan|test|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
