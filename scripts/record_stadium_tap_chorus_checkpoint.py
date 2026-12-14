#!/usr/bin/env python3
"""Record the verified Stadium TAP-to-Chorus project checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-12-15"
NAME = "Line 6 Helix Stadium TAP-to-Chorus project phase reset"
PREVIOUS_NAME = "Line 6 Helix Stadium Shuffling Looper — Windows WASAPI live-host route"
MANUAL = "https://manuals.line6.com/en/helix-stadium/live/effect-blocks"
NEXT_FEATURE = (
    "Continue the exact-source Helix Stadium XL audit one control at a time. "
    "The 3 OSC Synth parameter table remains unverified; do not infer it from "
    "the model name or generator blocks. Select the next useful feature from "
    "the current official manual and model list, and preserve the independent "
    "XR1, Fractal, expression-volume, footswitch-display, capability, and "
    "general-research queues."
)


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def validate_source_state(state: dict[str, object]) -> None:
    if state.get("latest_audit", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("latest research audit changed; reconcile current main")
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed; reconcile current main")
    if state.get("previous_checkpoint_commit") != "5bb772629424ded3d3fe634a7091f895dfeedf49":
        raise ValueError("published Shuffling Looper implementation checkpoint changed")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if any(item.get("name") == NAME for item in state.get(key, [])):
            raise ValueError(f"checkpoint already exists in {key}")


def checkpoint(commit: str) -> dict[str, object]:
    status = (
        f"Implementation/docs commit {commit} is verified on upstream main. "
        "Focused native Chorus tests, the HeadlessChrome local-guitar Play "
        "test, portable WASAPI callback test, MinGW cross-build, documentation "
        "checks, and research checks "
        "pass. The live manual documents generic LFO-based TAP reset but does "
        "not explicitly name Chorus or specify phase. Human listening and "
        "physical target-device checks remain manual."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "Line 6 Helix Stadium XL common Speed/Rate TAP behavior; the manual "
            "does not explicitly identify Chorus as a TAP target, and installed "
            "firmware is unknown."
        ),
        "feature": (
            "Apply the existing global project TAP action to the categorized "
            "Chorus processor at Modulation picker ID 16. This is project "
            "behavior and not a vendor-specific control or phase claim."
        ),
        "category": "global performance control",
        "picker_index": 16,
        "documented_controls": (
            "The live Effects page selector reads v1.4 Rev D / v1.3 Rev B / "
            "v1.2. Common Speed/Rate text says one TAP press resets modulation "
            "for LFO-based effects, with tremolos and rotary speakers as "
            "examples. The Modulation category lists Chorus, but the manual "
            "does not explicitly name Chorus as a TAP target or specify a reset "
            "phase or numeric setting. Checked 2026-12-15; installed device "
            "firmware remains unknown."
        ),
        "project_controls": (
            "The global TAP event calls the existing phase-reset hook on the "
            "project Chorus at Modulation ID 16. Chorus restarts its local sine "
            "LFO at project-selected 0 degrees while retaining delay/filter "
            "history, parameters, and active smoothing ramps. This is distinct "
            "from shared LFO1 synchronization and does not measure tempo or "
            "change rate. The Windows single-effect host maps M to a lock-free "
            "request applied at the next callback, separate from T tap-tempo. "
            "The hook adds no effect state or per-sample work; no Line 6 phase, "
            "settings, DSP, or sound parity is claimed."
        ),
        "verification": {
            "native": (
                "`make -s test-stadium-tap-chorus` passes the focused "
                "`tabletfx_chorus_tests`, including deterministic phase restart, "
                "history/ramp retention, stable memory, and no-allocation checks."
            ),
            "browser": (
                "`make -s web-test-stadium-tap-chorus` passes in HeadlessChrome "
                "151 with 48 kHz and 48,000 frames of local prerecorded "
                "Guitar-TECHS stereo DI. Chorus ID 16 remains in Modulation "
                "with its 0.8 Hz free-rate default. During normal Play, visible "
                "TAP is acknowledged by the WASM worklet at interleaved sample "
                "24,576. Baseline RMS is 0.0357091252, TAP-versus-no-TAP "
                "difference RMS is 0.0443138749, relative difference RMS is "
                "1.24096781, and active Chorus state is 34,836 B. The hook adds "
                "0 processor-state bytes and 0 fixed-latency frames."
            ),
            "windows_cross_build": (
                "`make -s test-windows-stadium-tap-chorus` passes the portable "
                "WASAPI callback regression: the queued reset changes the next "
                "Chorus block and allocates no memory. `make -s "
                "windows-cross-build` compiles the shared Chorus DSP and "
                "Windows M-key route. Physical endpoint playback remains "
                "unverified."
            ),
            "performance": (
                "Whole default `chorus_free_0_8_hz` effect measured on AMD Ryzen "
                "9 5950X Release at 48 kHz stereo, 128-frame / 2.667 ms "
                "callbacks, 3,000 warm-up and 20,000 measured callbacks: "
                "p50/p95/p99/p99.9/max = 0.084/0.089/0.132/0.324/1.493% of one "
                "callback deadline. Native state is 34,864 B; algorithmic "
                "latency is 0 frames. This does not isolate TAP-event CPU cost."
            ),
            "documentation": (
                "`make -s test-docs`, `make -s research-verify`, "
                "`jq empty research-state.json`, and `git diff --check` pass."
            ),
        },
        "remaining": [
            "The manual does not explicitly name Chorus as a TAP target or specify the reset phase; installed Stadium firmware is unknown.",
            "Human listening, physical Stadium comparison, physical Windows endpoint playback, and sustained Android/Linux/Windows device timing remain manual.",
            "Broader TAP reset coverage for other project LFO processors remains open.",
        ],
        "official_sources": [
            {
                "title": "Helix Stadium Effects manual, Common Effect Parameters",
                "url": MANUAL,
                "revision": (
                    "Live Effects selector reads v1.4 Rev D / v1.3 Rev B / v1.2; "
                    "checked 2026-12-15. Common Speed/Rate text says TAP resets "
                    "LFO-based effects, with tremolos and rotary speakers as "
                    "examples. Chorus is not explicitly named as a TAP target; "
                    "the exact reset phase is unspecified."
                ),
            }
        ],
        "official_source": {"urls": [MANUAL]},
        "source_urls": [MANUAL],
        "qualification": (
            "This checkpoint verifies TabletFX's own global TAP response on "
            "its Chorus implementation. Line 6's common manual note does not "
            "explicitly name Chorus or prescribe a phase; the project's 0-degree "
            "restart is not evidence of Line 6 settings, DSP, or sound parity."
        ),
        "status": status,
    }


def update_state(state: dict[str, object], commit: str) -> dict[str, object]:
    validate_source_state(state)
    updated = copy.deepcopy(state)
    record = checkpoint(commit)
    previous = copy.deepcopy(updated["current_checkpoint"])
    updated["updated"] = DATE
    updated["previous_checkpoint"] = previous
    updated["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": "global performance control",
        "picker_index": 16,
        "status": record["status"],
    }
    updated["previous_checkpoint_commit"] = commit
    updated["latest_audit"] = record
    updated["completed_checkpoints"].insert(0, copy.deepcopy(record))
    updated["active_goal_checkpoints"].insert(0, copy.deepcopy(record))
    cursor = updated.get("continuation_cursor", {})
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] = (
        "The project Chorus phase reset is covered across native and browser/WASM "
        "with retained state; the official manual documents generic LFO-based "
        "TAP reset but does not explicitly name Chorus or its phase. Continue "
        "the exact-source Stadium audit while preserving the blocked 3 OSC Synth "
        "question and all independent research queues."
    )
    updated["continuation_cursor"] = cursor
    return updated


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
        raise ValueError("latest_audit does not match the published TAP-to-Chorus checkpoint")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not state.get(key) or state[key][0] != expected:
            raise ValueError(f"{key} head does not match the published checkpoint")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to the TAP-to-Chorus checkpoint")
    if state.get("previous_checkpoint_commit") != commit:
        raise ValueError("previous_checkpoint_commit does not match the implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("the exact-source Stadium continuation cursor changed")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    print(
        "Verified published Stadium TAP-to-Chorus record; "
        f"completed={len(state['completed_checkpoints'])} "
        f"active={len(state['active_goal_checkpoints'])} "
        f"independent_queue={len(state['next_research'])}."
    )


def self_test(state: dict[str, object]) -> None:
    original = json.dumps(state, ensure_ascii=False, sort_keys=True)
    source = copy.deepcopy(state)
    if source.get("latest_audit", {}).get("name") == NAME:
        source["current_checkpoint"] = copy.deepcopy(source["previous_checkpoint"])
        source["latest_audit"] = {"name": PREVIOUS_NAME}
        source["previous_checkpoint_commit"] = (
            "5bb772629424ded3d3fe634a7091f895dfeedf49"
        )
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            source[key] = [item for item in source[key] if item.get("name") != NAME]
    baseline = copy.deepcopy(source)
    updated = update_state(source, "test-only-implementation-commit")
    assert json.dumps(state, ensure_ascii=False, sort_keys=True) == original
    assert updated["latest_audit"]["name"] == NAME
    assert updated["completed_checkpoints"][0]["name"] == NAME
    assert updated["active_goal_checkpoints"][0]["name"] == NAME
    assert updated["current_checkpoint"]["picker_index"] == 16
    assert updated["previous_checkpoint"] == baseline["current_checkpoint"]
    assert updated["previous_checkpoint_commit"] == "test-only-implementation-commit"
    assert updated["next_research"] == baseline["next_research"]
    assert len(updated["completed_checkpoints"]) == len(baseline["completed_checkpoints"]) + 1
    assert len(updated["active_goal_checkpoints"]) == len(baseline["active_goal_checkpoints"]) + 1
    assert updated["continuation_cursor"]["next_feature"] == NEXT_FEATURE


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify", "test"))
    args = parser.parse_args()
    path = ROOT / "research-state.json"
    current = json.loads(path.read_text(encoding="utf-8"))
    if args.action == "test":
        self_test(current)
        print("Stadium TAP-to-Chorus research-state update tests passed.")
        return 0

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

    updated = update_state(current, implementation)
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
