#!/usr/bin/env python3
"""Record the published Bass Attack Softener native preset/graph checkpoint."""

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
NAME = "Zoom B1on Defret role neighbor — Bass Attack Softener native preset and graph"
PREVIOUS_NAME = "Zoom B1on Defret role neighbor — Bass Attack Softener browser/WASM checkpoint"
IMPLEMENTATION_COMMIT = "319c8fe28ee04a1f1c4799d25e6ff4689dcd4653"
NEXT_FEATURE = (
    "Finish Bass Attack Softener browser scene/local-copy/share persistence, offline CLI, "
    "and Windows WASAPI live-host integration with migration, rejected-request, no-gap, "
    "memory, latency, and CPU checks. Then continue the independent Bomber role candidate "
    "and remaining source-backed gaps. Keep recorded-bass suitability, physical endpoint "
    "playback, and human listening as manual checks."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "project-authored transient-sensitive bass-oriented tone treatment",
    "source_revision": {
        "implementation": f"kokizzu/multifx commit {IMPLEMENTATION_COMMIT}",
        "related_manufacturer_source": (
            "Zoom B1on/B1Xon Effect Types and Parameters, ©2014, printed p. 18; "
            "Defret is only a role label and its DSP or sound is not established."
        ),
    },
    "feature": (
        "Persist the existing six Bass Attack Softener controls and enabled state "
        "in native preset v11 stage effect-version 1, validate the complete finite "
        "project ranges and merged scene values, and build the effect in the prepared "
        "native graph for scene replacement."
    ),
    "project_controls": (
        "Sensitivity 1.5x (0.25–4), Attack Softening 45% (0–100%), Tone 4,500 Hz "
        "(800–18,000 Hz subject to sample-rate cap), Mix 50%, Level 0 dB (−24…+12 dB), "
        "and Smoothing 10 ms (0–100 ms). The stage defaults disabled. The effect stays "
        "on the shared Float32 chain; endpoint conversion remains at the chain boundary."
    ),
    "verification": {
        "native_preset": (
            "make -s test-preset-document passes CTest 1/1. All six numeric parameter "
            "types, finite bounds, complete stage state, enabled flag, scene override "
            "round-trip, merged scene bounds, and supported effect version are checked; "
            "missing, wrong-type, out-of-range, and unsupported-version state is rejected."
        ),
        "native_graph": (
            "make -s test-preset-graph-runtime passes CTest 1/1 using the repository-local "
            "48 kHz stereo Guitar-TECHS DI. The disabled saved default builds, scene graph "
            "preparation/request occurs off callback, every captured transition block is "
            "finite and audible, adjacent samples stay bounded, the changed scene is "
            "audible, and callbacks allocate nothing."
        ),
        "resources_and_scope": (
            "The previously measured native effect state remains 128 B and active WASM "
            "effect state remains 120 B; this preset/graph integration adds no sample-path "
            "buffer, fixed effect latency, or per-effect ADC/DAC/PCM conversion. The core "
            "processing loop is unchanged, so the prior three-run contended-host processor "
            "benchmark is reused rather than presented as a new measurement."
        ),
        "prior_wine_evidence": (
            "Previously recorded Windows preset/FIR authoring Wine smoke results were "
            "reviewed before new checks and passed, but do not exercise this effect. No "
            "Bass Attack Softener-specific Wine result is recorded."
        ),
        "documentation": (
            "make -s test-docs verifies 325 source requirements / 354 tracked rows. "
            "make -s research-verify, JSON validation, and git diff --check pass after "
            "the checkpoint is recorded."
        ),
        "publication": f"Native preset/graph support is published in {IMPLEMENTATION_COMMIT} on main.",
    },
    "remaining": [
        "Browser scene, local preset copy, and share persistence are still open.",
        "Offline CLI controls and the Windows WASAPI live-host route are still open; run relevant MinGW and effect-specific Wine checks when the routes are implemented.",
        "No recorded-bass fixture or human listening is available; guitar DI verifies routing and does not establish bass suitability or Zoom behavior.",
        "Physical Windows, Android, and Linux endpoint playback and sustained device timing remain manual.",
    ],
    "qualification": (
        "This is an independently authored limited tone-role neighbor, not Zoom Defret "
        "algorithm, settings, sound, pitch-slide, or DSP parity. Prepared graph switching "
        "is verified with a guitar DI fixture, not a recorded bass input."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Native preset v11 stage-v1 validation and prepared graph scene switching are "
        "published and automated-tested. Browser saved scenes/shares, offline CLI, Windows "
        "live hosting, and bass-specific evidence remain open."
    ),
}

ACTIVE_RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "project-authored transient-sensitive bass-oriented tone treatment",
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Native preset and prepared graph scene support are published and verified; "
        "browser saved-state, offline CLI, and Windows live-host integration remain open."
    ),
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Bass Attack Softener native preset and prepared graph",
    "status": (
        "Native preset v11 stage-v1 validation and prepared graph scene switching pass; "
        "browser persistence, CLI, Windows live hosting, and bass-specific evidence remain open."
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
            raise ValueError("existing native checkpoint differs; inspect before replacing")
        return result

    previous = copy.deepcopy(result.get("current_checkpoint"))
    previous_audit = result.get("latest_audit")
    if not isinstance(previous, dict) or previous.get("name") != PREVIOUS_NAME:
        raise ValueError("expected the published Bass Attack Softener browser checkpoint")
    if not isinstance(previous_audit, dict) or previous_audit.get("name") != PREVIOUS_NAME:
        raise ValueError("latest_audit no longer matches the expected browser checkpoint")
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
            prefix=".research-state-bass-attack-native-", suffix=".tmp", delete=False,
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
    print("Verified native preset checkpoint, independent cursors, and JSON round-trip (7 checks).")


def main(action: str) -> None:
    base, base_text = published_base()
    expected = updated_state(base)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current = json.loads(current_text)
    if action == "plan":
        print(
            f"Bass Attack Softener native checkpoint: completed "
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
            f"Recorded native Bass Attack Softener checkpoint: "
            f"completed={len(expected['completed_checkpoints'])}, "
            f"active={len(expected['active_goal_checkpoints'])}, queued=19."
        )
        return
    if action == "verify":
        validate_state(current)
        if current != expected:
            raise ValueError("native checkpoint or continuation cursor is missing/inconsistent")
        print(
            f"Verified native Bass Attack Softener checkpoint: "
            f"completed={len(current['completed_checkpoints'])}, "
            f"active={len(current['active_goal_checkpoints'])}, queued=19."
        )
        return
    raise ValueError("usage: plan | test | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_bass_attack_softener_native_checkpoint.py plan|test|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
