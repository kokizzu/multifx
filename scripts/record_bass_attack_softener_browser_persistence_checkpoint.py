#!/usr/bin/env python3
"""Record the published Bass Attack Softener browser persistence checkpoint."""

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
DATE = "2026-12-25"
NAME = "Zoom B1on Defret role neighbor — Bass Attack Softener browser persistence"
PREVIOUS_NAME = "Zoom B1on Defret role neighbor — Bass Attack Softener native preset and graph"
IMPLEMENTATION_COMMIT = "6f462e067db3ccecb642972d099fa9ca4a1ebb68"
NEXT_FEATURE = (
    "Add Bass Attack Softener offline CLI controls and the Windows WASAPI live-host "
    "route with native/browser-compatible migration and rejection, no-gap switching, "
    "memory/latency/CPU checks, MinGW cross-build, and effect-specific Wine validation. "
    "Then continue the independent Bomber role candidate and other eligible source-backed "
    "gaps; keep bass suitability, physical endpoint playback, and human listening manual."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "browser scene, local preset, and portable share persistence",
    "source_revision": {
        "implementation": f"kokizzu/multifx commit {IMPLEMENTATION_COMMIT}",
        "native_preset": "Schema v11, Bass Attack Softener stage effect-version 1.",
        "browser_scene": "Schema v22; schema-v21 scenes remain readable, and Bass Attack Softener fields are rejected in schema v21.",
        "related_manufacturer_source": (
            "Zoom B1on/B1Xon Effect Types and Parameters, ©2014, printed p. 18; "
            "Defret is only a role label and its DSP or sound is not established."
        ),
    },
    "feature": (
        "Persist all six project-authored Bass Attack Softener controls and enabled "
        "state in browser scenes, native preset v11 local copies, portable shares, "
        "preset diagnostics, and the active audio Worklet without changing the shared "
        "Float32 chain or active instrument membership."
    ),
    "project_controls": (
        "Sensitivity 1.5x (0.25–4), Attack Softening 45% (0–100%), Tone 4,500 Hz "
        "(800–18,000 Hz subject to sample-rate cap), Mix 50%, Level 0 dB (−24…+12 dB), "
        "and Smoothing 10 ms (0–100 ms). The stage defaults disabled."
    ),
    "verification": {
        "active_worklet_and_audio": (
            "make -s web-smoke-bass-attack-softener passes in HeadlessChrome 151 with "
            "the repository-local 48 kHz stereo Guitar-TECHS DI. The production Play "
            "route applies six distinct native v11 base values and six scene overrides "
            "through the active Worklet, verifies both echoed states, then restores the "
            "captured browser scene. Zero-Mix and bypass max error are 0; reset repeat "
            "error is 0; the enabled signal changes the guitar output; enable/bypass at "
            "frame 16,384 have zero silent audible blocks and retain the same Worklet."
        ),
        "browser_persistence": (
            "make -s web-test-scene-share web-test-preset-share "
            "web-test-preset-stage-editor web-test-diagnostics passes. Scene schema-v22 "
            "validation preserves schema-v21 compatibility and rejects Bass fields "
            "under v21; native preset v11 local copy save/reopen, portable share round "
            "trip and invalid-range/missing-control rejection, and diagnostics pass."
        ),
        "resources_and_scope": (
            "Active browser effect state remains 120 B, total chain memory in the smoke "
            "is 103,907,816 B, added fixed latency is 0 frames, and processing "
            "allocations are 0. Preset/scene persistence adds no callback DSP, audio "
            "buffer, or endpoint/inter-effect conversion. Browser callback CPU is not "
            "measured by this browser test; the previously published native benchmark "
            "remains contended-host diagnostic evidence only."
        ),
        "prior_wine_evidence": (
            "Previously recorded Windows preset/FIR Wine results were reviewed before "
            "this checkpoint and do not exercise Bass Attack Softener. No effect-specific "
            "Wine result is recorded."
        ),
        "documentation": (
            "make -s test-docs verifies 325 source requirements / 354 tracked rows; "
            "make -s research-verify and git diff --check pass after the ledger update."
        ),
        "publication": f"Browser scene, local preset, and share persistence are published in {IMPLEMENTATION_COMMIT} on main.",
        "retry_note": (
            "The first focused browser smoke attempt ended at the Chrome DevTools socket "
            "read timeout without an assertion result; the subsequent run passed with "
            "the same test and inputs."
        ),
    },
    "remaining": [
        "Offline CLI controls and Windows WASAPI live-host integration remain open; they need migration/rejection, no-gap switching, memory/latency/CPU checks, a MinGW build, and effect-specific Wine validation.",
        "A suitable recorded-bass fixture and human listening are unavailable; the guitar DI confirms routing but not bass suitability or correspondence to Zoom Defret.",
        "Physical Windows, Android, and Linux endpoint playback and sustained target-device timing remain manual.",
    ],
    "qualification": (
        "This is an independently authored limited tone-role neighbor, not Zoom Defret "
        "algorithm, settings, sound, pitch-slide, or DSP parity. Browser persistence and "
        "Worklet route tests use local guitar DI, not recorded bass."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Native and browser preset/scene/share persistence are published and "
        "automated-tested, including active-Worklet base/scene application and "
        "restoration. Offline CLI, Windows live hosting, and bass-specific evidence "
        "remain open."
    ),
}

ACTIVE_RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "browser scene, local preset, and portable share persistence",
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Native preset and browser scene/local-copy/share persistence are published; "
        "the active Worklet applies the base and scene values and restores the captured "
        "scene. Offline CLI, Windows live hosting, and bass-specific evidence remain open."
    ),
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Bass Attack Softener browser persistence and active Worklet",
    "status": (
        "Browser scene v22, native preset v11 local copy, portable share, diagnostics, "
        "and active Worklet base/scene application pass focused tests; CLI and Windows "
        "live hosting remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def validate_state(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("research state belongs to a different repository")
    if state.get("primary_branch") != "main":
        raise ValueError("research state no longer records main as the primary branch")
    if not isinstance(state.get("completed_checkpoints"), list):
        raise ValueError("completed_checkpoints must remain a list")
    if not isinstance(state.get("active_goal_checkpoints"), list):
        raise ValueError("active_goal_checkpoints must remain a list")
    if not isinstance(state.get("next_research"), list) or len(state["next_research"]) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def matching(records: list[object]) -> list[dict[str, object]]:
    return [
        item for item in records
        if isinstance(item, dict) and item.get("name") == NAME and item.get("date") == DATE
    ]


def updated_state(base: dict[str, object]) -> dict[str, object]:
    validate_state(base)
    result = copy.deepcopy(base)
    completed = result["completed_checkpoints"]
    active = result["active_goal_checkpoints"]
    assert isinstance(completed, list) and isinstance(active, list)
    existing = matching(completed)
    active_existing = matching(active)
    if existing or active_existing:
        if existing != [RECORD] or active_existing != [ACTIVE_RECORD]:
            raise ValueError("existing browser-persistence checkpoint differs; inspect before replacing")
        return result

    previous = copy.deepcopy(result.get("current_checkpoint"))
    previous_audit = result.get("latest_audit")
    if not isinstance(previous, dict) or previous.get("name") != PREVIOUS_NAME:
        raise ValueError("expected the published Bass Attack Softener native preset checkpoint")
    if not isinstance(previous_audit, dict) or previous_audit.get("name") != PREVIOUS_NAME:
        raise ValueError("latest_audit no longer matches the expected native preset checkpoint")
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


def published_base() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, head],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    base_text = subprocess.run(
        ["git", "show", f"{IMPLEMENTATION_COMMIT}:research-state.json"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(base_text), base_text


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
            prefix=".research-state-bass-attack-browser-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def run_tests(base: dict[str, object], base_text: str) -> None:
    updated = updated_state(base)
    if len(updated["completed_checkpoints"]) != len(base["completed_checkpoints"]) + 1:
        raise ValueError("checkpoint test: completed count did not increment once")
    if len(updated["active_goal_checkpoints"]) != len(base["active_goal_checkpoints"]) + 1:
        raise ValueError("checkpoint test: active count did not increment once")
    if updated["next_research"] != base["next_research"]:
        raise ValueError("checkpoint test: independent queue changed")
    if updated["capability_audit_cursor"] != base["capability_audit_cursor"]:
        raise ValueError("checkpoint test: independent capability cursor changed")
    expected_cursor = copy.deepcopy(base["continuation_cursor"])
    expected_cursor["next_feature"] = NEXT_FEATURE
    if updated["continuation_cursor"] != expected_cursor:
        raise ValueError("checkpoint test: continuation cursor changed outside next_feature")
    if json.loads(render_state_text(base_text, updated)) != updated:
        raise ValueError("checkpoint test: rendered ledger differs from planned state")
    if updated_state(updated) != updated:
        raise ValueError("checkpoint test: replay is not idempotent")
    print("Verified browser persistence checkpoint, independent cursors, and JSON round-trip (7 checks).")


def main(action: str) -> None:
    base, base_text = published_base()
    expected = updated_state(base)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current = json.loads(current_text)
    if action == "plan":
        print(
            f"Bass Attack Softener browser-persistence checkpoint: completed "
            f"{len(base['completed_checkpoints'])} -> {len(expected['completed_checkpoints'])}; "
            f"active {len(base['active_goal_checkpoints'])} -> "
            f"{len(expected['active_goal_checkpoints'])}; independent queue remains 19."
        )
        return
    if action == "test":
        run_tests(base, base_text)
        return
    if action == "apply":
        if current != base and current != expected:
            raise ValueError("research-state.json has unrelated changes; inspect before applying")
        rendered = render_state_text(base_text, expected)
        if current_text != rendered:
            write_atomic(rendered)
        print(
            f"Recorded browser persistence checkpoint: "
            f"completed={len(expected['completed_checkpoints'])}, "
            f"active={len(expected['active_goal_checkpoints'])}, queued=19."
        )
        return
    if action == "verify":
        validate_state(current)
        if current != expected:
            raise ValueError("browser persistence checkpoint or continuation cursor is missing/inconsistent")
        print(
            f"Verified Bass Attack Softener browser persistence checkpoint: "
            f"completed={len(current['completed_checkpoints'])}, "
            f"active={len(current['active_goal_checkpoints'])}, queued=19."
        )
        return
    raise ValueError("usage: plan | test | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_bass_attack_softener_browser_persistence_checkpoint.py plan|test|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
