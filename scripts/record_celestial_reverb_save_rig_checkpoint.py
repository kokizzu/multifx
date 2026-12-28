#!/usr/bin/env python3
"""Record the published Celestial Reverb Save Rig checkpoint."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import textwrap

from record_zoom_b1on_role_crosswalk_checkpoint import (
    replace_top_level_value,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-29"
NAME = "Celestial Reverb Save Rig persistence"
IMPLEMENTATION_COMMIT = "805edf09a27185c987b7f79e50fc8357046af99c"
LEDGER_BASE_COMMIT = "08ed209bda8d553ddba858d37d0477867937cf1c"
PREVIOUS_NAME = "Flagship browser Celestial Reverb Save Rig review — UI-14d89"
NEXT_FEATURE = (
    "UI-14d89 Note Generator (catalogue index 53) remains the next unreviewed "
    "browser Save Rig, scene, and local Play flow after Mono Guitar Synth. The "
    "Celestial Reverb persistence work is a separate useful checkpoint and does "
    "not close or reorder that flow. Continue UI-14d one browser flow at a time; "
    "preserve the independent research, expression-volume, footswitch-display, "
    "and gated quiet-host/device queues."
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
    "scope_resolution": (
        "This is a separate per-effect Save Rig persistence checkpoint, not the "
        "sequential UI-14d89 browser-flow review. UI-14d89 remains the Note "
        "Generator (catalogue index 53) flow."
    ),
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
        "UI-14d89 Note Generator (catalogue index 53) remains the next browser Save Rig, scene, and local Play flow review.",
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
        "pass. Save current rig now covers 80/168 effect types; UI-14d89 Note "
        "Generator remains the next sequential flow."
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
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", LEDGER_BASE_COMMIT, head],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    base_text = git_text("show", f"{LEDGER_BASE_COMMIT}:research-state.json")
    return json.loads(base_text), base_text


def validate_base(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("research state belongs to a different repository")
    if state.get("primary_branch") != "main":
        raise ValueError("research state no longer records main as primary")
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("published Celestial label differs; inspect before correction")
    if len(state.get("completed_checkpoints", [])) != 477:
        raise ValueError("completed checkpoint count changed; inspect before correction")
    if len(state.get("active_goal_checkpoints", [])) != 245:
        raise ValueError("active goal checkpoint count changed; inspect before correction")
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
            raise ValueError("existing corrected Celestial record differs; inspect before replacing")
        return copy.deepcopy(base)
    validate_base(base)
    updated = copy.deepcopy(base)
    completed = [
        index for index, item in enumerate(updated["completed_checkpoints"])
        if isinstance(item, dict) and item.get("name") == PREVIOUS_NAME
    ]
    active = [
        index for index, item in enumerate(updated["active_goal_checkpoints"])
        if isinstance(item, dict) and item.get("name") == PREVIOUS_NAME
    ]
    if len(completed) != 1 or len(active) != 1:
        raise ValueError("expected one previous Celestial record in each research list")
    updated["completed_checkpoints"][completed[0]] = copy.deepcopy(RECORD)
    updated["active_goal_checkpoints"][active[0]] = copy.deepcopy(ACTIVE_RECORD)
    updated["latest_audit"] = copy.deepcopy(RECORD)
    updated["current_checkpoint"] = copy.deepcopy(CURRENT)
    cursor = copy.deepcopy(updated["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    updated["continuation_cursor"] = cursor
    updated["updated"] = DATE
    return updated


def render_state_text(base_text: str, expected: dict[str, object]) -> str:
    base = json.loads(base_text)
    old_records = (
        next(item for item in base["completed_checkpoints"] if item.get("name") == PREVIOUS_NAME),
        next(item for item in base["active_goal_checkpoints"] if item.get("name") == PREVIOUS_NAME),
    )
    replacements = (RECORD, ACTIVE_RECORD)
    text = base_text
    for old, replacement in zip(old_records, replacements):
        rendered_old = textwrap.indent(json.dumps(old, ensure_ascii=False, indent=2), "    ")
        rendered_new = textwrap.indent(json.dumps(replacement, ensure_ascii=False, indent=2), "    ")
        if text.count(rendered_old) != 1:
            raise ValueError("could not uniquely locate prior record for safe correction")
        text = text.replace(rendered_old, rendered_new, 1)
    for key in (
        "latest_audit", "current_checkpoint", "continuation_cursor", "updated",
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
            f"Celestial Save Rig label correction: completed remains "
            f"{len(expected['completed_checkpoints'])}; active remains "
            f"{len(expected['active_goal_checkpoints'])}; UI-14d89 Note Generator "
            f"stays next; independent research queue remains {len(expected['next_research'])}."
        )
        return
    if action == "test":
        if len(expected["completed_checkpoints"]) != 477:
            raise ValueError("test: relabel changed completed checkpoint count")
        if len(expected["active_goal_checkpoints"]) != 245:
            raise ValueError("test: relabel changed active checkpoint count")
        if any(item.get("name") == PREVIOUS_NAME for item in expected["completed_checkpoints"]):
            raise ValueError("test: stale Celestial UI-14d89 label remains")
        if "UI-14d89 Note Generator" not in expected["continuation_cursor"]["next_feature"]:
            raise ValueError("test: Note Generator is no longer the next UI-14d89 flow")
        if expected["next_research"] != base["next_research"]:
            raise ValueError("test: independent research queue changed")
        if expected["capability_audit_cursor"] != base["capability_audit_cursor"]:
            raise ValueError("test: capability audit cursor changed")
        if json.loads(expected_text) != expected:
            raise ValueError("test: JSON round-trip differs from expected state")
        if updated_state(expected) != expected:
            raise ValueError("test: recording the checkpoint twice is not idempotent")
        print("Verified Celestial label correction, UI-14d89 ordering, queues, round-trip, and idempotency (7 checks).")
        return
    if action == "apply":
        if current == expected:
            print("Celestial Save Rig label correction is already applied.")
            return
        if current != base:
            raise ValueError("research-state.json has unrelated changes; inspect before applying")
        write_atomic(expected_text)
        print("Applied the Celestial Save Rig checkpoint label correction atomically.")
        return
    if action == "verify":
        if current != expected or current_text != expected_text:
            raise ValueError("research-state.json does not match the reviewed Celestial correction")
        print("Verified Celestial checkpoint correction against published implementation commit.")
        return
    raise ValueError(f"unknown action: {action}")


if __name__ == "__main__":
    try:
        main(__import__("sys").argv[1])
    except Exception as error:
        print(f"record-celestial-reverb-save-rig-checkpoint: {error}", file=__import__("sys").stderr)
        raise SystemExit(1) from error
