#!/usr/bin/env python3
"""Record the verified Stadium TAP-to-Phaser browser regression."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-12-13"
NAME = "Line 6 Helix Stadium TAP-to-Phaser live browser regression"
PREVIOUS_NAME = (
    "Line 6 Helix Stadium XL Auto Swell detector route — "
    "project-authored External Right key"
)
EFFECTS_MANUAL = "https://manuals.line6.com/en/helix-stadium/live/effect-blocks"
NEXT_FEATURE = (
    "Continue the exact-source Line 6 Helix Stadium XL audit at the remaining "
    "synth, reverb, looper, and block-behavior gaps. Recheck the live manuals "
    "and model list before selecting another control. The current Effects "
    "manual only supplies common parameters for many models; do not infer "
    "model-specific controls or synth behavior from category names. Preserve "
    "the XR1 source follow-up and independent Fractal, expression-volume, "
    "footswitch-display, and general research cursors."
)


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def checkpoint(commit: str) -> dict[str, object]:
    status = (
        f"Browser regression and documentation commit {commit} is verified on "
        "upstream main. The focused native Phaser test, HeadlessChrome 151 "
        "local Guitar-TECHS stereo-DI Play/capture test, MinGW cross-build, "
        "documentation validator, research validator, and whitespace checks "
        "pass. The project reset phase is verified; the manufacturer's exact "
        "phase remains unspecified. Listening and target-device checks remain "
        "manual."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "Line 6 Helix Stadium global Speed/Rate TAP behavior; manufacturer "
            "firmware applicability and installed firmware are unknown."
        ),
        "feature": (
            "Verify the existing project-authored global TAP event against the "
            "categorized Phaser at Modulation picker ID 18 using local guitar "
            "audio through the browser/WASM Play path. No effect row or "
            "processor behavior is added by this regression."
        ),
        "category": "global performance control",
        "picker_index": 18,
        "documented_controls": (
            "The live Helix Stadium Effects manual selector lists v1.4 Rev D, "
            "v1.3 Rev B, and v1.2. Its common Speed/Rate entry says one TAP "
            "press resets modulation for LFO-based effects, including tremolos "
            "and rotary speakers. It publishes no exact reset phase or numeric "
            "setting; installed firmware is unknown."
        ),
        "project_controls": (
            "The global TAP event calls phase-only hooks on the current chain. "
            "The Phaser starts at the project-authored 0-degree sine phase "
            "while preserving its all-pass/feedback history. This is not a "
            "Line 6 phase, settings, DSP, or sound-parity claim. The event adds "
            "no processor state, per-sample work, audio buffer, or fixed "
            "latency. Other LFO processors remain outside the current reset "
            "hook coverage."
        ),
        "verification": {
            "native": (
                "`make -s test-stadium-tap-phaser` passes the focused CTest "
                "`tabletfx_phaser_tests`, including the previously verified "
                "phase-restart and retained-history cases."
            ),
            "browser": (
                "`make -s web-test-stadium-tap-phaser` passes in HeadlessChrome "
                "151 with 48 kHz, 48,000-frame local prerecorded Guitar-TECHS "
                "stereo DI. Phaser ID 18 remains in Modulation with the 0.5 Hz "
                "free-rate default. During normal Play, the visible TAP command "
                "is acknowledged by the WASM worklet at interleaved sample "
                "24,576. Over 57,600 post-TAP interleaved samples, the baseline "
                "RMS is 0.0347478, TAP-versus-no-TAP difference RMS is "
                "0.0474826, and relative difference RMS is 1.36649. Active "
                "Phaser state is 348 B; this reset adds 0 state and 0 fixed "
                "latency frames."
            ),
            "windows_cross_build": (
                "`make -s windows-cross-build` passes the MinGW core and "
                "offline-renderer build. This is compile coverage, not physical "
                "Windows audio playback."
            ),
            "documentation": (
                "`make -s test-docs` verifies 330 source requirements / 353 "
                "tracked rows. `make -s research-verify`, `jq empty "
                "research-state.json`, and `git diff --check` pass."
            ),
            "performance": (
                "No standalone CPU benchmark was run for the one-shot TAP "
                "event. The existing reset uses no new processor state, "
                "per-sample work, allocation, or latency."
            ),
        },
        "remaining": [
            "Manufacturer reset phase, settings, and sound behavior are unspecified; no Line 6 parity is claimed.",
            "Human listening, physical hardware comparison, and sustained Android/Linux/Windows target-device timing remain manual.",
            "Broader TAP reset coverage for other project LFO processors remains open.",
        ],
        "official_sources": [
            {
                "title": "Helix Stadium Effects manual",
                "url": EFFECTS_MANUAL,
                "revision": (
                    "Live Effects selector shows v1.4 Rev D / v1.3 Rev B / v1.2; "
                    "checked 2026-12-13. Common Speed/Rate text documents a TAP "
                    "reset for LFO-based effects without specifying exact phase."
                ),
            }
        ],
        "official_source": {"urls": [EFFECTS_MANUAL]},
        "source_urls": [EFFECTS_MANUAL],
        "qualification": (
            "This checkpoint verifies TabletFX's own Phaser response to its "
            "global TAP action. The manual does not specify the reset phase; "
            "the project's 0-degree phase is not evidence of Line 6 settings "
            "or algorithm parity."
        ),
        "status": status,
    }


def update_state(commit: str) -> dict[str, object]:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    if state.get("latest_audit", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("latest audit changed; reconcile the current main branch")
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed; reconcile the current main branch")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if any(item.get("name") == NAME for item in state.get(key, [])):
            raise ValueError(f"checkpoint already exists in {key}")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")

    record = checkpoint(commit)
    previous = copy.deepcopy(state["current_checkpoint"])
    state["updated"] = DATE
    state["previous_checkpoint"] = previous
    state["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": "global performance control",
        "picker_index": 18,
        "status": record["status"],
    }
    state["previous_checkpoint_commit"] = commit
    state["latest_audit"] = record
    state["completed_checkpoints"].insert(0, copy.deepcopy(record))
    state["active_goal_checkpoints"].insert(0, copy.deepcopy(record))
    cursor = state.get("continuation_cursor", {})
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] = (
        "TAP-to-Phaser is verified as project behavior: the live browser "
        "acknowledges the visible command and produces a distinct Phaser "
        "capture. The Line 6 manual leaves reset phase unspecified. Continue "
        "the remaining Stadium exact-source audit; preserve capability and "
        "independent research queues plus manual/device checks."
    )
    state["continuation_cursor"] = cursor
    return state


def require_published(commit: str) -> None:
    for reference in ("HEAD", "origin/main"):
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", commit, reference], cwd=ROOT
        )
        if result.returncode != 0:
            raise ValueError(f"implementation commit is not an ancestor of {reference}")


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify(commit: str) -> None:
    require_published(commit)
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    expected = checkpoint(commit)
    if state.get("latest_audit") != expected:
        raise ValueError("latest_audit does not match the published TAP-to-Phaser checkpoint")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not state.get(key) or state[key][0] != expected:
            raise ValueError(f"{key} head does not match the published checkpoint")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to the TAP-to-Phaser checkpoint")
    if state.get("previous_checkpoint_commit") != commit:
        raise ValueError("previous_checkpoint_commit does not match the implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("the exact-source Stadium continuation cursor changed")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    print(
        "Verified published Stadium TAP-to-Phaser record; "
        f"completed={len(state['completed_checkpoints'])} "
        f"active={len(state['active_goal_checkpoints'])} "
        f"independent_queue={len(state['next_research'])}."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    path = ROOT / "research-state.json"
    current = json.loads(path.read_text(encoding="utf-8"))
    already_recorded = (
        current.get("latest_audit", {}).get("name") == NAME
        and any(item.get("name") == NAME for item in current.get("completed_checkpoints", []))
    )
    implementation = (
        current.get("previous_checkpoint_commit", "HEAD")
        if already_recorded else git_text("rev-parse", "HEAD")
    )
    if args.action == "verify":
        verify(implementation)
        return 0
    require_published(implementation)
    if already_recorded:
        if args.action == "plan":
            print(f"already recorded: {NAME}")
            print(f"implementation commit: {implementation}")
            print(f"independent research queue preserved: {len(current['next_research'])} items")
        else:
            verify(implementation)
            print("Research ledger was already up to date.")
        return 0

    updated = update_state(implementation)
    if args.action == "plan":
        print(f"implementation commit: {implementation}")
        print(
            "will update research-state.json "
            f"({len(current['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])} completed)"
        )
        print(f"will preserve independent research queue: {len(updated['next_research'])} items")
        print(f"next feature: {updated['continuation_cursor']['next_feature']}")
    else:
        write_atomic(path, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Updated research-state.json for published implementation {implementation}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
