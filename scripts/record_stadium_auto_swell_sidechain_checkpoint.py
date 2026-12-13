#!/usr/bin/env python3
"""Record the source-qualified Stadium Auto Swell detector-route checkpoint."""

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
NAME = (
    "Line 6 Helix Stadium XL Auto Swell detector route — "
    "project-authored External Right key"
)
PREVIOUS_NAME = "XRecer XR1 V1.1.0 Effects List refresh and control-scope audit"
EFFECTS_MANUAL = "https://manuals.line6.com/en/helix-stadium/live/effect-blocks"
MODEL_LIST = "https://line6.com/helix-stadium-models/"
FIRMWARE_NOTES = "https://kb.line6.com/helix-stadium-1-4-release-notes"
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
        f"Implementation and documentation commit {commit} is verified on "
        "upstream main. The full `make -s test` suite passes 182/182 CTests, "
        "13 audio-fixture safety checks, 6 descriptor checks, Chrome startup, "
        "and documentation validation. Focused local-Guitar-TECHS browser/WASM "
        "Play/capture, Windows processor tests, the 117-target MinGW build, "
        "isolated CPU benchmark, research validation, and whitespace checks "
        "pass. Physical playback and listening remain manual."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": "Line 6 Helix Stadium XL category-level Dynamics Sidechain comparison; the listed Stadium Autoswell model is not being claimed as an implementation target or parity reference; installed firmware is unknown.",
        "feature": "Optional project-authored synchronized External Right detector route on existing Auto Swell at Dynamics picker ID 32. Block Input remains default; effect membership and active-model count are unchanged.",
        "category": "Dynamics",
        "picker_index": 32,
        "documented_controls": "The current Stadium Effects manual selector lists v1.4 Rev D / v1.3 Rev B / v1.2. Its common parameter description says Sidechain is offered for Dynamics except Feedbacker and defaults Off to block input, with Instrument, Mic, Return, USB, and S/PDIF examples. Its explanation specifically discusses compressor/limiter/gate Threshold response and gives no Autoswell-specific parameter table. The model catalogue lists Mono/Stereo Autoswell first appearing in firmware 1.0. Hardware v1.4.2 notes dated 2026-10-27 have no Sidechain-specific entry. These sources do not establish how the Stadium Autoswell model consumes Sidechain, its full source selector, ranges, or independent-bus synchronization; installed firmware is unknown.",
        "project_controls": "The existing project-authored Auto Swell retains Block Input as its default, threshold −36 dB, attack/release 250 ms, hysteresis 6 dB, S-taper, and 100% volume. Optional External Right uses one synchronized stereo stream: Left is mono program, Right is the swell detector, and processed program is duplicated to stereo. It replaces only the onset detector source; it adds no effect-owned state, audio buffer, process allocation, or fixed latency. This is a project routing convention, not a claim of Stadium model identity, hardware-bus wiring, controls, DSP, settings, or sound parity.",
        "verification": {
            "native": "`make -s test-auto-swell` passes the CMake-registered native Auto Swell tests, including external-key response, unchanged Block Input behavior, malformed-layout/state protection, stereo linking, finite recovery, and zero process allocations.",
            "browser": "`make -s web-test-auto-swell-sidechain` passes HeadlessChrome 151 with 48,000 frames from the local prerecorded Guitar-TECHS stereo DI through the categorized Dynamics picker and normal Play/capture path. Below-threshold Block Input RMS is 0; External Right output RMS is 0.0001351249 from program RMS 0.0004702685; output L/R difference RMS is 0. The active effect is 1,100 B, the whole chain is 94,893,148 B, callback allocations are 0, and the route adds 0 fixed frames. The test verifies the mono UI disable/fallback and keeps the default at Block Input.",
            "windows": "`make -s test-windows-auto-swell-sidechain` passes the portable WASAPI parser/runtime regression for defaults, stereo-only External Right routing, shared Auto Swell DSP, mono rejection, and zero callback allocations.",
            "windows_cross_build": "`make -s windows-cross-build` passes all 117 MinGW targets, including the Windows live host and portable WASAPI processor.",
            "full_suite": "`make -s test` passes 182/182 CTests, 13 audio-fixture safety tests, 6 effect-descriptor tests, Chrome startup, and documentation validation.",
            "performance": "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo/128 frames (2.666667 ms deadline), 3,000 warm-up and 20,000 measured callbacks. Block Input p50/p95/p99/p99.9/max is 0.05288/0.05513/0.05625/0.27938/0.36713% of one callback deadline. External Right, including fixed-scratch R-key extraction and L-program duplication, is 0.05363/0.05588/0.05700/0.29550/0.64613%. Both had zero deadline misses and process allocations. The +0.00075 percentage-point p95 difference is scheduling-sensitive and is not a device or stable marginal-cost estimate.",
            "memory_latency": "Auto Swell state is 1,104 B native / 1,100 B active WASM. The project route adds 0 effect state, audio buffers, callback allocations, or fixed frames. Browser routing reuses the existing 32,768 B shared detector scratch inside the 94,893,148 B whole-chain allocation; Windows reuses its existing 512 B detector scratch. These host values are not incremental device DSP or memory guarantees.",
            "documentation": "`brand/LINE6.md`, `FLAGSHIP_EFFECT_COMPARISON.md`, `EFFECTS_MATRIX.md`, `LATENCY_AND_QUALITY.md`, and `IMPLEMENTATION_CHECKLIST.md` record model-list inclusion, common Sidechain evidence, the Autoswell-specific ambiguity, project-only behavior, measurements, and manual limits. `make -s test-docs` verifies 330 source requirements / 353 tracked rows; `make -s research-verify` and `git diff --check` pass.",
        },
        "remaining": [
            "Line 6 does not explain whether Autoswell uses the shared Sidechain parameter as a retrigger input, publish its model-specific control table or complete source selector, or document source synchronization. The project route must not be treated as proof of Stadium behavior.",
            "The full Stadium hardware bus mapping, installed firmware, physical Windows playback, human listening, and sustained Android/Linux/Windows target-device timing remain unknown or manual.",
            "Other exact-source Stadium synth, reverb, looper, and block-behavior gaps remain queued; no controls should be inferred from the model list alone.",
        ],
        "official_sources": [
            {
                "title": "Helix Stadium Effects manual",
                "url": EFFECTS_MANUAL,
                "revision": "Live selector shows v1.4 Rev D / v1.3 Rev B / v1.2; checked 2026-12-13. Common Sidechain entry excludes Feedbacker and describes compressor/limiter/gate Threshold response; no Autoswell-specific table is provided.",
            },
            {
                "title": "Helix Stadium model list",
                "url": MODEL_LIST,
                "revision": "Live catalogue checked 2026-12-13: Autoswell is Mono/Stereo, Line 6 Original, first appearance firmware 1.0.",
            },
            {
                "title": "Helix Stadium 1.4 release notes",
                "url": FIRMWARE_NOTES,
                "revision": "Hardware v1.4.2 dated 2026-10-27; no Sidechain-specific entry. Installed device firmware is unknown.",
            },
        ],
        "official_source": {"urls": [EFFECTS_MANUAL, MODEL_LIST, FIRMWARE_NOTES]},
        "source_urls": [EFFECTS_MANUAL, MODEL_LIST, FIRMWARE_NOTES],
        "qualification": "Line 6 documents a category-level Dynamics Sidechain choice and lists Autoswell as a Dynamics model, but the explanatory text is specific to compressor/limiter/gate thresholds and does not establish Autoswell behavior. The TabletFX route is therefore project-authored only, preserves Block Input by default, and does not claim Line 6 hardware routing or algorithm/control/DSP/settings/sound parity.",
        "status": status,
    }


def update_state(commit: str) -> dict[str, object]:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    if state.get("latest_audit", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("latest audit changed; reconcile the current main branch")
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed; reconcile the current main branch")
    if any(item.get("name") == NAME for item in state.get("completed_checkpoints", [])):
        raise ValueError("checkpoint already exists in completed_checkpoints")
    if any(item.get("name") == NAME for item in state.get("active_goal_checkpoints", [])):
        raise ValueError("checkpoint already exists in active_goal_checkpoints")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")

    record = checkpoint(commit)
    previous = copy.deepcopy(state["current_checkpoint"])
    summary = {
        "name": NAME,
        "date": DATE,
        "category": "Dynamics",
        "picker_index": 32,
        "status": record["status"],
    }
    state["updated"] = DATE
    state["previous_checkpoint"] = previous
    state["current_checkpoint"] = summary
    state["previous_checkpoint_commit"] = commit
    state["latest_audit"] = record
    state["completed_checkpoints"].insert(0, copy.deepcopy(record))
    state["active_goal_checkpoints"].insert(0, copy.deepcopy(record))
    state["continuation_cursor"] = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "Line 6 Helix Stadium XL",
        "next_feature": NEXT_FEATURE,
        "qualification": "Auto Swell ID 32 External Right is implemented as a project-authored detector route. The common Stadium Sidechain text and Autoswell model-list row do not establish that model's sidechain behavior. Continue source verification for the remaining exact-model gaps; preserve capability_audit_cursor, next_research, XR1 follow-up, and all manual/device checks.",
    }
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
        raise ValueError("latest_audit does not match the published Auto Swell checkpoint")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not state.get(key) or state[key][0] != expected:
            raise ValueError(f"{key} head does not match the published checkpoint")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to Auto Swell")
    if state.get("previous_checkpoint_commit") != commit:
        raise ValueError("previous_checkpoint_commit does not match the implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("the exact-source Stadium continuation cursor did not advance")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    print(
        "Verified published Stadium Auto Swell sidechain record; "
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
