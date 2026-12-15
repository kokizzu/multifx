#!/usr/bin/env python3
"""Guarded recorder for Stadium-inspired Windows phase-reset coverage."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-15"
NAME = "Line 6 Stadium global LFO phase reset — Windows WASAPI route coverage"
EXPECTED_CURRENT = (
    "Fractal FM9-family Chorus Right Delay Width — "
    "project-authored right-channel base-delay scaling"
)
EXPECTED_IMPLEMENTATION = "ba0721229d831e2573485d4fee4b4e4a826578f1"
MANUAL = "https://manuals.line6.com/en/helix-stadium/live/effect-blocks"
RELEASE_NOTES = "https://kb.line6.com/helix-stadium-1-4-release-notes"
ROUTES = (
    "Chorus, Flanger, Manual Through-Zero Flanger, Step Tremolo, Stereo "
    "Harmonic Tremolo, Tone Master Tube Bias Tremolo, Barber Pole Phaser, "
    "and XR1 Wow Flutter"
)


def checkpoint(commit: str) -> dict[str, object]:
    status = (
        f"Implementation/docs commit {commit} is verified on upstream main. "
        "The focused reset test, WASAPI host group, switch-continuity checks, "
        "MinGW cross-build, and documentation/research checks pass. Physical "
        "Windows playback and Stadium hardware response remain manual."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "Line 6 Helix Stadium XL common TAP/LFO behavior; live Effects "
            "selector reads v1.4 Rev D / v1.3 Rev B / v1.2. Installed device "
            "firmware is unknown."
        ),
        "feature": (
            "Extend the existing Windows WASAPI M-key phase-reset command to "
            "supported project LFO effect routes; no picker or inventory change."
        ),
        "category": "Windows live-host control",
        "documented_controls": (
            "The Stadium Effects manual's common Speed/Rate text says one TAP "
            "press resets modulation in LFO-based effects and gives tremolos "
            "and rotary speakers as examples. It does not name these project "
            "routes as Stadium TAP targets or specify a reset angle, numeric "
            "setting, per-model behavior, or timing. The live page cover says "
            "Firmware 1.4 and its footer says Rev E / Firmware v1.4.1, while "
            "the Effects selector reads v1.4 Rev D / v1.3 Rev B / v1.2. "
            "Hardware v1.4.2 notes are dated 2026-10-27; installed firmware "
            "remains unknown."
        ),
        "project_controls": (
            f"The Windows single-effect host maps M to phase-only reset for {ROUTES}. "
            "Supported routes perform one lock-free atomic request load per "
            "callback and exchange the flag only when a request is pending; "
            "unsupported routes skip the flag. The request reuses the prior "
            "Chorus atomic field. No effect state, audio buffer, allocation, or "
            "per-sample work is added. Flanger delay history is retained. Step "
            "Tremolo keeps its gain and uses its existing ramp if the reset "
            "selects a different step. M is separate from T tap-tempo. Rotary "
            "is a manual example but is not a supported WASAPI route."
        ),
        "implementation_commit": commit,
        "status": status,
        "verification": {
            "focused": (
                "make -s test-windows-stadium-tap-modulation-reset passes the "
                "portable WASAPI regression for all eight supported routes, "
                "unsupported/pre-runtime rejection, callback consumption, "
                "finite/non-silent output, Flanger tail retention, Step Tremolo "
                "smoothing, and zero callback allocations."
            ),
            "continuity": (
                "make -s test-windows-switch-continuity, make -s "
                "web-test-effect-switch-continuity-cached, and make -s "
                "test-realtime-graph-switcher verify the existing effect-toggle "
                "and prepared-graph handoffs. Browser coverage uses the existing "
                "local prerecorded Guitar-TECHS DI and HeadlessChrome."
            ),
            "host_and_windows": (
                "The WASAPI host test group passes and make -s "
                "windows-cross-build compiles the M-key route for Windows. "
                "This is portable processor/cross-compile coverage, not physical "
                "Windows endpoint playback."
            ),
            "audio_io_boundary": (
                "WASAPI decodes endpoint PCM once into the capture float ring; "
                "the serial Effect::process(float span) chain stays float32; "
                "render encodes once after the final stage. Channel-layout "
                "mapping is only at chain entry/exit and is not ADC/DAC or "
                "sample-format conversion. Browser AudioWorklet uses Float32. "
                "Android/Linux live adapters remain unimplemented and must "
                "follow the same single-boundary conversion rule."
            ),
            "resources": (
                "The phase reset adds no DSP stage, audio storage, processor "
                "field, fixed latency, or per-sample work. Supported WASAPI "
                "routes perform one lock-free request load per callback and "
                "exchange only for a pending event. Incremental callback-budget "
                "percentage for this host-side atomic check was not separately "
                "benchmarked; no new effect DSP percentage applies."
            ),
            "documentation": (
                "brand/LINE6.md, FLAGSHIP_EFFECT_COMPARISON.md, "
                "LATENCY_AND_QUALITY.md, IMPLEMENTATION_CHECKLIST.md, and "
                "research-state.json record the source limits, route scope, "
                "single-float-stream boundary, tests, and manual checks."
            ),
        },
        "remaining": [
            "Human listening and comparison against Stadium hardware/current installed firmware.",
            "Physical Windows WASAPI endpoint playback and sustained Android/Linux/Windows target-device timing.",
            "The manual does not specify reset angle or per-model applicability; Rotary has no project WASAPI route.",
            "Incremental callback-budget percentage for the atomic flag check is not separately measured.",
        ],
        "official_sources": [
            {
                "title": "Helix Stadium Effects manual, Common Effect Parameters",
                "url": MANUAL,
                "revision": (
                    "Checked 2026-12-15. Live Effects selector reads v1.4 Rev D / "
                    "v1.3 Rev B / v1.2; cover/footer show different revision labels. "
                    "Common Speed/Rate text documents generic LFO-based TAP reset "
                    "with tremolos and rotary speakers as examples, without a reset "
                    "angle or project-route-specific behavior."
                ),
            },
            {
                "title": "Helix Stadium 1.4 release notes",
                "url": RELEASE_NOTES,
                "revision": (
                    "Hardware v1.4.2 notes dated 2026-10-27; they do not identify "
                    "firmware installed on a device."
                ),
            },
        ],
        "official_source": {"urls": [MANUAL, RELEASE_NOTES]},
        "source_urls": [MANUAL, RELEASE_NOTES],
        "qualification": (
            "This is a project-authored Windows host command and phase-only "
            "processor behavior. It does not establish Line 6's per-model TAP "
            "coverage, reset phase, settings, DSP use, or sound parity. The "
            "conversion path remains one endpoint decode to float32 before the "
            "chain and one final encode after it."
        ),
    }


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def published_main() -> str:
    if git_text("remote", "get-url", "origin") not in {
        "ssh://git@github.com/kokizzu/multifx.git",
        "git@github.com:kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx.git",
    }:
        raise ValueError("origin is not kokizzu/multifx")
    if git_text("branch", "--show-current") != "main":
        raise ValueError("checkpoint must be recorded on main")
    if git_text("config", "branch.main.remote") != "origin" or \
            git_text("config", "branch.main.merge") != "refs/heads/main":
        raise ValueError("main must track origin/main")
    head = git_text("rev-parse", "HEAD")
    if head != git_text("rev-parse", "origin/main"):
        raise ValueError("HEAD must equal freshly fetched origin/main")
    return head


def same_record(left: object, right: dict[str, object]) -> bool:
    return isinstance(left, dict) and left.get("name") == right.get("name") and \
        left.get("date") == right.get("date")


def updated_state(state: dict[str, object], implementation: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", implementation):
        raise ValueError("implementation SHA must be a full Git SHA")
    current = state.get("current_checkpoint")
    if not isinstance(current, dict):
        raise ValueError("current_checkpoint must remain an object")
    if current.get("name") == NAME:
        if not isinstance(state.get("latest_audit"), dict) or \
                state["latest_audit"].get("name") != NAME:
            raise ValueError("current checkpoint and latest audit disagree")
        return copy.deepcopy(state)
    if current.get("name") != EXPECTED_CURRENT:
        raise ValueError("current research checkpoint changed; inspect before advancing")
    if state.get("previous_checkpoint_commit") != EXPECTED_IMPLEMENTATION:
        raise ValueError("source checkpoint commit changed; reconcile before advancing")
    latest = state.get("latest_audit")
    if not isinstance(latest, dict) or latest.get("name") != EXPECTED_CURRENT or \
            latest.get("implementation_commit") != EXPECTED_IMPLEMENTATION:
        raise ValueError("latest audit changed; reconcile before advancing")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    if not isinstance(state.get("next_research"), list):
        raise ValueError("next_research must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    record = checkpoint(implementation)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = result[key]
        if not any(same_record(item, previous) for item in records):
            records.append(copy.deepcopy(previous))
        if not any(same_record(item, record) for item in records):
            records.append(copy.deepcopy(record))
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = implementation
    result["current_checkpoint"] = {
        "name": record["name"], "date": record["date"],
        "category": record["category"], "status": record["status"],
    }
    result["latest_audit"] = copy.deepcopy(record)
    for key in ("continuation_cursor", "capability_audit_cursor", "next_research"):
        if result[key] != state[key]:
            raise ValueError(f"independent research state changed: {key}")
    return result


def write_atomic(content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(content)
        path = Path(temporary.name)
    os.replace(path, STATE_PATH)


def verify() -> None:
    head = published_main()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    latest = state.get("latest_audit")
    current = state.get("current_checkpoint")
    if not isinstance(latest, dict) or latest.get("name") != NAME or \
            not isinstance(current, dict) or current.get("name") != NAME:
        raise ValueError("research state does not point to this checkpoint")
    commit = latest.get("implementation_commit")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("checkpoint implementation SHA is invalid")
    result = subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, head], cwd=ROOT,
        check=False, capture_output=True,
    )
    if result.returncode != 0:
        raise ValueError("implementation commit is not published on origin/main")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(same_record(item, latest) for item in state.get(key, [])):
            raise ValueError(f"{key} does not contain the new checkpoint")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue must remain at 19 items")
    print(f"Verified {NAME}: {commit} is published; both cursors and 19 queued items remain.")


def fixture_state() -> dict[str, object]:
    current = {"name": EXPECTED_CURRENT, "date": DATE, "category": "Modulation"}
    old = {"name": "older", "date": "2026-12-01"}
    return {
        "updated": DATE, "current_checkpoint": current,
        "latest_audit": {
            "name": EXPECTED_CURRENT,
            "implementation_commit": EXPECTED_IMPLEMENTATION,
        },
        "previous_checkpoint": old,
        "previous_checkpoint_commit": EXPECTED_IMPLEMENTATION,
        "completed_checkpoints": [old, current],
        "active_goal_checkpoints": [old, current],
        "continuation_cursor": {"next_device": "Line 6 Helix Stadium XL", "next_feature": "preserve"},
        "capability_audit_cursor": {"next": "unchanged"},
        "next_research": [{"id": index} for index in range(19)],
        "constraints": ["preserve all"],
    }


def test_update() -> None:
    state = fixture_state()
    original = copy.deepcopy(state)
    preserved = {
        key: copy.deepcopy(state[key])
        for key in ("continuation_cursor", "capability_audit_cursor", "next_research")
    }
    updated = updated_state(state, "a" * 40)
    assert state == original
    assert updated["latest_audit"]["name"] == NAME
    assert updated["latest_audit"]["implementation_commit"] == "a" * 40
    assert updated["current_checkpoint"]["name"] == NAME
    assert updated["previous_checkpoint"] == original["current_checkpoint"]
    assert updated["previous_checkpoint_commit"] == "a" * 40
    for key, value in preserved.items():
        assert updated[key] == value
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        assert updated[key][-1]["name"] == NAME
        assert len(updated[key]) == len(original[key]) + 1
    assert updated_state(updated, "a" * 40) == updated
    for bad in ("short", "g" * 40):
        try:
            updated_state(state, bad)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid Git SHA must be rejected")
    stale = copy.deepcopy(state)
    stale["current_checkpoint"]["name"] = "concurrent checkpoint"
    try:
        updated_state(stale, "b" * 40)
    except ValueError as error:
        assert "changed" in str(error)
    else:
        raise AssertionError("changed source checkpoint must fail closed")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify", "test"))
    mode = parser.parse_args().mode
    if mode == "test":
        test_update()
        print("Stadium Windows phase-reset checkpoint tests passed.")
        return 0
    if mode == "verify":
        verify()
        return 0
    head = published_main()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    result = updated_state(state, head)
    print(f"Checkpoint: {NAME}")
    print(f"Published implementation/docs head: {head}")
    print(f"Completed checkpoints: {len(result['completed_checkpoints'])}")
    print(f"Queued research items preserved: {len(result['next_research'])}")
    if result == state:
        print("Already recorded; research-state.json unchanged")
    elif mode == "plan":
        print("Plan only; research-state.json unchanged")
    else:
        write_atomic(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        print("Updated research-state.json without moving independent cursors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
