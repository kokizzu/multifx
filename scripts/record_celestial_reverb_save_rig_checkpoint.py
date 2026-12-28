#!/usr/bin/env python3
"""Record the published Celestial Reverb Save Rig checkpoint."""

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
NAME = "Flagship browser Celestial Reverb Save Rig review — UI-14d89"
IMPLEMENTATION_COMMIT = "805edf09a27185c987b7f79e50fc8357046af99c"
PREVIOUS_NAME = "Flagship browser Mono Guitar Synth v3 Save rig review — UI-14d88"
NEXT_FEATURE = (
    "Continue UI-14d Save current rig coverage with the next catalogue-order gap, "
    "Three-Voice Tracked Synth ID 78: verify schema and bounds, local Save/Open/"
    "Apply, scene recall and portable sharing; preserve the existing synth defaults "
    "and project-authored qualification. Keep UI-14d open and preserve the "
    "independent research, expression-volume, footswitch-display, and gated "
    "quiet-host/device queues."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "flagship browser preset persistence and local-audio review",
    "source_revision": {
        "implementation_commit": IMPLEMENTATION_COMMIT,
        "effect": (
            "Existing project-authored Celestial Reverb ID 77. This checkpoint adds "
            "saved-rig persistence and does not import vendor DSP or add an effect."
        ),
        "runtime": "HeadlessChrome 151; local prerecorded stereo Guitar-TECHS DI; 48 kHz stereo, 128-frame callbacks.",
    },
    "feature": (
        "Save Celestial Reverb's eight controls in browser and native preset graphs, "
        "retain scene overrides and portable sharing, and restore values only on "
        "explicit Apply after opening a local copy for review."
    ),
    "verification": {
        "native": (
            "`make -s test-preset-document test-preset-graph-runtime "
            "test-preset-share` passes all three CTests. Coverage checks exact "
            "eight-value schema and step/range rejection, native graph creation "
            "and scene parameter restoration, and portable share round-trip."
        ),
        "browser": (
            "`make -s web-test-preset-process-order web-test-preset-share "
            "web-test-rig-celestial` passes. The rig test saves all eight values, "
            "opens the IndexedDB copy without changing the live chain, requires "
            "explicit Apply, and verifies subsequent Play has finite audible output. "
            "The process-order suite passes 57/57; share tests make zero audio-context, "
            "network, or device requests."
        ),
        "catalogue_and_visual": (
            "`make -s web-test-rig-capture web-test-rig-catalog` passes with 80 of "
            "168 effect types supported by Save current rig; active model membership "
            "is unchanged. Fresh 1280x900 desktop and 390x844 mobile-emulated "
            "captures were inspected, marked `-revied`, and removed by exact reviewed "
            "scratch selection. No screenshot or video is tracked."
        ),
        "windows": (
            "`make -s windows-cross-build` passes all 136 MinGW targets. Previously "
            "recorded Windows preset-host MinGW/Wine smoke results were reused; no "
            "Wine test was rerun and no physical Windows endpoint was tested."
        ),
        "resources": (
            "The existing effect reports 1,136,808 B browser state; this persistence "
            "change adds no DSP, processor state, callback work, buffer, endpoint "
            "conversion, or fixed latency. Short HeadlessChrome captures varied from "
            "36.0% to 44.2% average callback budget and 75% to 112.5% peak. These "
            "noisy host observations include a sample above deadline and do not "
            "establish sustained or target-device timing."
        ),
        "publication": (
            f"Implementation and focused regression tests are published on main in "
            f"{IMPLEMENTATION_COMMIT}; this ledger update records that verified commit."
        ),
    },
    "remaining": [
        "Continue the UI-14d Save current rig catalogue in order; the next unsupported entry is Three-Voice Tracked Synth ID 78.",
        "Human listening, physical processor/firmware comparison, and sustained Android/Linux/Windows device timing remain manual.",
        "Physical Windows WASAPI and Linux JACK/PipeWire endpoint acceptance and Android app/device integration remain unverified.",
    ],
    "qualification": (
        "The saved-rig pipeline is now compatible with Celestial Reverb. Short browser "
        "callback measurements are host-specific and noisy; no effect DSP, latency, "
        "sound, or device-performance claim is made by this persistence change."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Celestial Reverb's eight values save, reopen for review, and restore on "
        "explicit Apply through browser and native preset paths. Local-guitar Play, "
        "portable sharing, all 136 MinGW targets, and visual desktop/mobile review "
        "pass. Save current rig now covers 80/168 effect types; UI-14d remains open."
    ),
}

ACTIVE_RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "flagship browser preset persistence and local-audio review",
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": RECORD["status"],
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Celestial Reverb saved-rig persistence and browser review",
    "status": RECORD["status"],
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout


def published_base() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, head],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    base_text = git_text("show", f"{IMPLEMENTATION_COMMIT}:research-state.json")
    return json.loads(base_text), base_text


def validate_base(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("research state belongs to a different repository")
    if state.get("primary_branch") != "main":
        raise ValueError("research state no longer records main as primary")
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("prior UI-14d88 state changed; inspect before recording")
    if len(state.get("completed_checkpoints", [])) != 476:
        raise ValueError("completed checkpoint count changed; inspect before recording")
    if len(state.get("active_goal_checkpoints", [])) != 244:
        raise ValueError("active goal checkpoint count changed; inspect before recording")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed; inspect before recording")
    if not isinstance(state.get("capability_audit_cursor"), dict):
        raise ValueError("capability audit cursor must remain an object")
    cursor = state.get("continuation_cursor")
    if not isinstance(cursor, dict) or not isinstance(cursor.get("next_feature"), str):
        raise ValueError("continuation cursor is missing next_feature")


def updated_state(base: dict[str, object]) -> dict[str, object]:
    if base.get("current_checkpoint", {}).get("name") == NAME:
        completed = [
            item for item in base.get("completed_checkpoints", [])
            if isinstance(item, dict) and item.get("name") == NAME
        ]
        active = [
            item for item in base.get("active_goal_checkpoints", [])
            if isinstance(item, dict) and item.get("name") == NAME
        ]
        if completed != [RECORD] or active != [ACTIVE_RECORD]:
            raise ValueError("existing UI-14d89 record differs; inspect before replacing")
        return copy.deepcopy(base)
    validate_base(base)
    updated = copy.deepcopy(base)
    prior = copy.deepcopy(updated["current_checkpoint"])
    prior_audit = updated["latest_audit"]
    if not isinstance(prior, dict) or not isinstance(prior_audit, dict):
        raise ValueError("prior checkpoint/audit must remain objects")
    prior_commit = prior_audit.get("implementation_commit")
    if not isinstance(prior_commit, str):
        raise ValueError("prior audit has no implementation commit")
    updated["previous_checkpoint"] = prior
    updated["previous_checkpoint_commit"] = prior_commit
    updated["latest_audit"] = copy.deepcopy(RECORD)
    updated["current_checkpoint"] = copy.deepcopy(CURRENT)
    cursor = copy.deepcopy(updated["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    updated["continuation_cursor"] = cursor
    updated["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    updated["active_goal_checkpoints"].insert(0, copy.deepcopy(ACTIVE_RECORD))
    updated["updated"] = DATE
    return updated


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", ACTIVE_RECORD)
    for key in (
        "previous_checkpoint_commit", "latest_audit", "previous_checkpoint",
        "current_checkpoint", "continuation_cursor", "updated",
    ):
        text = replace_top_level_value(text, key, expected[key])
    if json.loads(text) != expected:
        raise ValueError("format-preserving state update differs from expected JSON")
    return text


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-celestial-save-rig-", suffix=".tmp", delete=False,
        ) as stream:
            stream.write(text)
            temporary_path = Path(stream.name)
        os.replace(temporary_path, STATE_PATH)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main(action: str) -> None:
    base, base_text = published_base()
    expected = updated_state(base)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current = json.loads(current_text)
    expected_text = render_state_text(base_text, expected)
    if action == "plan":
        print(
            f"UI-14d89 ledger: completed 476 -> {len(expected['completed_checkpoints'])}; "
            f"active 244 -> {len(expected['active_goal_checkpoints'])}; "
            f"independent research queue remains {len(expected['next_research'])}."
        )
        return
    if action == "test":
        if len(expected["completed_checkpoints"]) != 477:
            raise ValueError("test: completed checkpoint count did not increment once")
        if len(expected["active_goal_checkpoints"]) != 245:
            raise ValueError("test: active checkpoint count did not increment once")
        if expected["next_research"] != base["next_research"]:
            raise ValueError("test: independent research queue changed")
        if expected["capability_audit_cursor"] != base["capability_audit_cursor"]:
            raise ValueError("test: capability audit cursor changed")
        if json.loads(expected_text) != expected:
            raise ValueError("test: JSON round-trip differs from expected state")
        if updated_state(expected) != expected:
            raise ValueError("test: recording the checkpoint twice is not idempotent")
        print("Verified UI-14d89 append-only state, independent queues, round-trip, and idempotency (6 checks).")
        return
    if action == "apply":
        if current == expected:
            print("UI-14d89 ledger is already applied.")
            return
        if current != base:
            raise ValueError("research-state.json has unrelated changes; inspect before applying")
        write_atomic(expected_text)
        print("Applied the UI-14d89 ledger update atomically.")
        return
    if action == "verify":
        if current != expected or current_text != expected_text:
            raise ValueError("research-state.json does not match the reviewed UI-14d89 update")
        print("Verified UI-14d89 ledger against published implementation commit.")
        return
    raise ValueError(f"unknown action: {action}")


if __name__ == "__main__":
    try:
        main(__import__("sys").argv[1])
    except Exception as error:
        print(f"record-celestial-reverb-save-rig-checkpoint: {error}", file=__import__("sys").stderr)
        raise SystemExit(1) from error
