#!/usr/bin/env python3
"""Record the verified Pedal Compressor detector-route checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-12-12"
NAME = (
    "Line 6 Helix Stadium XL Pedal Compressor synchronized detector route — "
    "project-authored Pedal Compressor sidechain"
)
PREVIOUS_NAME = (
    "Line 6 Helix Stadium XL Gate/Expander synchronized detector route — "
    "project-authored Gate/Expander sidechain"
)
EFFECTS_MANUAL = "https://manuals.line6.com/en/helix-stadium/live/effect-blocks"
FIRMWARE_NOTES = "https://kb.line6.com/helix-stadium-1-4-release-notes"
NEXT_FEATURE = (
    "Continue the existing Dynamics detector-route audit. Implement Optical "
    "Compressor ID 23 next, then FET Compressor ID 24 and Multiband Compressor "
    "ID 45 only after their source and detector semantics are checked; keep "
    "Block Input default on each. The source audit supports reusing Optical's "
    "existing RMS envelope and FET's linked-peak envelope. Multiband requires "
    "a per-band key split using the same crossover and separate filter state. "
    "Keep Peak Limiter ID 95 program-driven so external silence cannot bypass "
    "its output safety ceiling. Do not claim Line 6 model, routing, DSP, "
    "settings, or sound parity."
)


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def checkpoint(commit: str) -> dict[str, object]:
    status = (
        f"Implementation and documentation commit {commit} is verified on "
        "origin/main at zero ahead/behind. The focused native and browser/WASM "
        "Guitar-TECHS DI Play tests, Windows processor/host tests, MinGW build, "
        "documentation checks, and research verification pass. The full suite "
        "ran 173/174 CTests: its only failure was the existing Poly Sustain "
        "deadline benchmark under heavy shared-host load (5/20,000 misses); "
        "the feature-specific and isolated Windows-host tests pass. Manual "
        "listening, hardware, firmware, and device-timing checks remain open."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": "Line 6 Helix Stadium XL category-level Dynamics Sidechain comparison; Pedal Compressor is generic and project-authored; installed Stadium firmware is unknown.",
        "feature": "Optional project-authored synchronized External Right detector route for existing Pedal Compressor at Dynamics picker ID 5/display 6. Block Input remains the default; no new picker row or active-model count change.",
        "category": "Dynamics",
        "picker_index": 5,
        "display_number": 6,
        "documented_controls": "The current live Stadium Effects manual selector shows v1.4 Rev D / v1.3 Rev B / v1.2. Its shared Dynamics Sidechain description excludes Feedbacker, defaults Off to the block input, and gives Instrument, Mic, Return, USB, and S/PDIF as examples. The manual does not publish a complete source selector, numeric ranges, or a model-specific mapping for this project's generic Pedal Compressor. Hardware v1.4.2 release notes dated 2026-10-27 contain no Sidechain-specific entry; installed device firmware is unknown.",
        "project_controls": "The existing project-authored generic compressor retains Sensitivity 0.45, Sustain 0.45, Attack 0.25, Level 0 dB, linked peak detection, and Block Input default. Optional External Right consumes one synchronized stereo stream: Left is mono program audio, Right is the mono detector, and processed program is copied to both output channels. The external detector replaces only the existing detector source. Frames/layout are validated before audio or envelope state changes; non-finite/extreme values are sanitized. Browser/WASM and Windows use preallocated detector scratch; Windows rejects mono capture. This does not select Stadium hardware buses or claim product/model parity.",
        "verification": {
            "native": "`make -s test-pedal-compressor` passes. Tests cover active versus silent key response, linked stereo gain, unchanged Block Input behavior, invalid-frame rejection without state/audio mutation, and zero process allocations.",
            "full_suite": "`make -s test` ran 13 fixture-safety tests, six descriptor tests, Chrome startup, documentation validation, and 174 CTests. 173/174 CTests passed; only the existing `tabletfx_wasapi_live_effect_processor_tests` Poly Sustain callback benchmark failed, with 5/20,000 deadline misses. At the post-run inspection the 32-logical-CPU host load average was 30.64; Ollama was using about 1,581% CPU and FFmpeg about 206%. The Pedal Compressor CTest passed. A separate `make -s test-windows-host` run passed 5/5 tests.",
            "browser": "`make -s web-test-pedal-compressor-sidechain` passes after rebuilding WASM. HeadlessChrome 151.0.0.0 played/captured 48,000 stereo frames at 48 kHz from the existing local Guitar-TECHS DI fixture. It verified Dynamics ID 5, Block Input default, mono UI disable/fallback, active-versus-silent Right detector response (Left RMS 0.0018877865 / 0.0058059869), exact External L/R identity, 68 B active effect state, 89,516,604 B active chain memory in both detector modes (0 B route delta), no DSP audio buffer addition, and zero added latency frames. Two WebAudio fixture buffers are not DSP route buffers. The report disclaims Line 6 routing, controls, DSP, and sound parity.",
            "windows": "`make -s test-windows-pedal-compressor-sidechain` and `make -s test-windows-host` pass. The parser/runtime test checks Block Input default, external response, silent detector, linked stereo output, mono rejection, and zero callback allocations. The Linux-hosted portable Windows processor uses 72 B effect state, a 6,928 B processor object, and reuses the existing 512 B detector scratch. Three runs measured External Right p95 3.900–8.430 microseconds / 2,666.667 microseconds = 0.14625–0.31613% of the callback budget; all had 0/16,000 deadline misses and zero allocations. Scheduling variance was substantial. No physical Windows endpoint was used.",
            "windows_cross_build": "`make -s windows-cross-build` passes and builds the MinGW Windows core, offline renderer, WASAPI processor, and live host.",
            "performance": "Two Linux Release benchmark pairs used an AMD Ryzen 9 5950X at 48 kHz stereo/128 frames (2.666667 ms deadline), 3,000 warm-up and 20,000 measured callbacks per profile. Block Input p50/p95/p99/p99.9/max was 0.095625/0.138750/0.147000/0.435413/0.681000% and 0.099375/0.141375/0.153000/0.466913/1.597538%. External Right, including preallocated stereo splitting, was 0.105750/0.261038/0.303375/0.564413/2.660700% and 0.186375/0.273413/0.312413/0.601538/9.289388%. All four profiles had zero callback-deadline misses. The p95 values are scheduling-sensitive callback-budget shares, not stable marginal CPU, hardware DSP, or device guarantees.",
            "memory_latency": "Pedal Compressor state is 72 B native / 68 B active WASM. The route adds no effect-owned state, audio buffer, process allocation, or fixed sample latency. Browser active-chain total is 89,516,604 B, including all processors and the existing 32,768 B detector scratch; the route-specific delta between active and silent External Right was 0 B. Windows reuses its existing 512 B detector scratch; the processor object remains 6,928 B.",
            "documentation": "`README.md`, `brand/LINE6.md`, `FLAGSHIP_EFFECT_COMPARISON.md`, `EFFECTS_MATRIX.md`, `LATENCY_AND_QUALITY.md`, and `IMPLEMENTATION_CHECKLIST.md` record the source revision, project-only route, measurements, limitations, and open manual checks. `make -s test-docs` verifies 330 source requirements / 353 tracked rows; `make -s research-verify` passes before ledger application. `make -s brand-sort-test` and `make -s comparison-verify` were checked and do not exist in the Makefiles.",
        },
        "remaining": [
            "The complete Stadium Sidechain selector, numeric ranges, model-specific behavior, external-source synchronization details, and hardware-bus mapping remain unpublished; installed firmware is unknown.",
            "This project's synchronized stereo channel convention does not claim Stadium hardware routing, a named Line 6 algorithm, DSP, settings, or sound parity.",
            "Optical Compressor ID 23 and FET Compressor ID 24 remain to implement; Multiband Compressor ID 45 needs a separately measured per-band detector route. Peak Limiter ID 95 remains program-driven to preserve output safety.",
            "Human listening, physical Windows playback, Stadium comparison, and sustained Android/Linux/Windows-device timing remain manual.",
        ],
        "official_sources": [
            {
                "title": "Helix Stadium Effects manual",
                "url": EFFECTS_MANUAL,
                "revision": "Live selector shows v1.4 Rev D / v1.3 Rev B / v1.2; checked 2026-12-12. Shared Dynamics Sidechain defaults Off and excludes Feedbacker; source examples are not a complete selector or model-specific routing table.",
            },
            {
                "title": "Helix Stadium 1.4 release notes",
                "url": FIRMWARE_NOTES,
                "revision": "Hardware v1.4.2 dated 2026-10-27; no Sidechain-specific entry. Installed device firmware is unknown.",
            },
        ],
        "official_source": {"urls": [EFFECTS_MANUAL, FIRMWARE_NOTES]},
        "source_urls": [EFFECTS_MANUAL, FIRMWARE_NOTES],
        "qualification": "Line 6's manual supports only a category-level Dynamics Sidechain concept, default, exclusions, and example sources. It does not identify TabletFX's generic Pedal Compressor as a Stadium model or specify this route's control values, selector mappings, DSP, latency, or sound. The project feature keeps its existing detector behavior and default, uses one synchronized stereo stream, and changes no effect membership or active-model count.",
        "status": status,
    }


def update_state(commit: str) -> dict[str, object]:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    if state.get("latest_audit", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("latest audit changed; reconcile current main before recording")
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed; reconcile current main before recording")
    if any(item.get("name") == NAME for item in state.get("completed_checkpoints", [])):
        raise ValueError("checkpoint already exists in completed_checkpoints")
    if any(item.get("name") == NAME for item in state.get("active_goal_checkpoints", [])):
        raise ValueError("checkpoint already exists in active_goal_checkpoints")

    record = checkpoint(commit)
    previous = copy.deepcopy(state["current_checkpoint"])
    summary = {
        "name": NAME,
        "date": DATE,
        "category": "Dynamics",
        "picker_index": 5,
        "display_number": 6,
        "status": record["status"],
    }
    cursor = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "Line 6 Helix Stadium XL",
        "next_feature": NEXT_FEATURE,
        "qualification": "Audit detector signal semantics and exact source evidence per existing effect. Preserve Block Input default, separate the synchronized project stereo convention from manufacturer hardware buses, measure CPU/memory/latency/allocations, and preserve independent expression-volume, footswitch-display, general-research, and manual-check queues.",
    }
    state["updated"] = DATE
    state["previous_checkpoint"] = previous
    state["current_checkpoint"] = summary
    state["previous_checkpoint_commit"] = commit
    state["latest_audit"] = record
    state["completed_checkpoints"].insert(0, copy.deepcopy(record))
    state["active_goal_checkpoints"].insert(0, copy.deepcopy(record))
    state["continuation_cursor"] = copy.deepcopy(cursor)
    state["capability_audit_cursor"] = copy.deepcopy(cursor)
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
        raise ValueError("latest_audit does not match the published Pedal Compressor checkpoint")
    if not state.get("completed_checkpoints") or state["completed_checkpoints"][0] != expected:
        raise ValueError("completed_checkpoints head does not match the published checkpoint")
    if not state.get("active_goal_checkpoints") or state["active_goal_checkpoints"][0] != expected:
        raise ValueError("active_goal_checkpoints head does not match the published checkpoint")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to Pedal Compressor")
    if state.get("previous_checkpoint_commit") != commit:
        raise ValueError("previous_checkpoint_commit does not match implementation commit")
    if state.get("capability_audit_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("capability cursor did not advance to the remaining Dynamics audit")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the 19-item independent research queue was not preserved")
    print(
        "Verified published Pedal Compressor sidechain record; "
        f"completed={len(state['completed_checkpoints'])} "
        f"active={len(state['active_goal_checkpoints'])} "
        f"independent_queue={len(state['next_research'])}."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    parser.add_argument("--implementation-commit")
    args = parser.parse_args()
    path = ROOT / "research-state.json"
    current = json.loads(path.read_text(encoding="utf-8"))
    already_recorded = (
        current.get("latest_audit", {}).get("name") == NAME
        and any(item.get("name") == NAME for item in current.get("completed_checkpoints", []))
    )
    if args.implementation_commit:
        implementation = args.implementation_commit
    elif already_recorded:
        implementation = current.get("previous_checkpoint_commit", "HEAD")
    else:
        implementation = "HEAD"
    commit = git_text("rev-parse", implementation)
    if args.action == "verify":
        verify(commit)
        return 0
    require_published(commit)
    if already_recorded:
        if current.get("previous_checkpoint_commit") != commit:
            raise ValueError("checkpoint is recorded against a different implementation commit")
        if args.action == "plan":
            print(f"already recorded: {NAME}")
            print(f"implementation commit: {commit}")
            print(f"independent research queue preserved: {len(current['next_research'])} items")
        else:
            verify(commit)
            print("Research ledger was already up to date.")
        return 0

    updated = update_state(commit)
    if args.action == "plan":
        print(f"implementation commit: {commit}")
        print(
            "will update research-state.json "
            f"({len(current['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])} completed)"
        )
        print(f"will preserve independent research queue: {len(updated['next_research'])} items")
        print(f"next feature: {updated['capability_audit_cursor']['next_feature']}")
    else:
        write_atomic(path, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Updated research-state.json for published implementation {commit}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
