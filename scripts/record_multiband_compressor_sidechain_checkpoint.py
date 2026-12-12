#!/usr/bin/env python3
"""Record the published Multiband Compressor External Right checkpoint."""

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
    "Fractal FM9-family Multiband Compressor per-band External Right detector "
    "— project-authored"
)
PREVIOUS_NAME = (
    "Line 6 Helix Stadium XL FET Compressor synchronized detector route — "
    "project-authored FET Compressor sidechain"
)
FRACTAL_GUIDE = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf"
)
FM9_DOWNLOADS = "https://www.fractalaudio.com/fm9-downloads/"
STADIUM_EFFECTS = "https://manuals.line6.com/en/helix-stadium/live/effect-blocks"
NEXT_FEATURE = (
    "Reconcile the six-model flagship comparison and EFFECTS_MATRIX.md by "
    "effect category against exact-model manufacturer documentation; choose "
    "the next source-backed, non-manual control or effect gap for implementation. "
    "Preserve current model membership and independent expression-volume, "
    "footswitch-display, general-research, and manual-check queues."
)


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def checkpoint(commit: str) -> dict[str, object]:
    status = (
        f"Implementation/docs commit {commit} is verified on upstream main. "
        "Focused native and Windows processor tests, local prerecorded-guitar "
        "HeadlessChrome Play/capture, the MinGW Windows cross-build, isolated "
        "benchmark, and full `make -s test` pass (177/177 CTests, 13 fixture "
        "checks, 6 effect-descriptor checks, Chrome startup, and docs). The route remains project-authored and does "
        "not claim hardware bus, Fractal, or Line 6 algorithm/control/sound parity. "
        "Manual listening, physical Windows playback, installed hardware firmware, "
        "and sustained Android/Linux/Windows timing remain open."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": "Fractal FM9 family MBC control reference; exact Mark II Turbo applicability and installed firmware are unknown. Line 6 Stadium documentation is category-level Dynamics Sidechain context only; no hardware routing is inferred.",
        "feature": "Optional project-authored per-band synchronized External Right detector for existing Dynamics Multiband Compressor ID 45/display 46. Block Input remains default; effect membership and active model count are unchanged. Peak Limiter ID 95 remains program-driven.",
        "category": "Dynamics",
        "picker_index": 45,
        "display_number": 46,
        "documented_controls": "The November 2026 Fractal Audio Blocks Guide, printed p. 60, documents a three-band MBC, per-band Peak/RMS detector choices, and crossover/slope controls but no external detector source or hardware routing for this model. Fractal's common Dynamics sidechain-source examples are not published in the MBC section. The live Line 6 Stadium Effects manual lists a category-level Dynamics Sidechain concept, defaults it Off, and provides source examples, but does not establish a route for this project MBC. Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
        "project_controls": "A synchronized stereo input uses Left as program and Right only as the external key. The Right signal is split using the same low/mid/high crossover settings and slope, and each matching key band drives that band’s existing Peak or RMS detector. The key never enters the output. Block Input remains default; mono browser capture disables/falls back from External Right. The detector crossover states add 512 B of fixed native state per MBC instance even when Block Input is selected; no new audio buffer, callback allocation, or fixed algorithmic latency is added. This route does not select a manufacturer hardware bus or claim Line 6/Fractal parity.",
        "verification": {
            "native": "`make -s test-multiband-compressor` passes low/mid/high frequency-key selection, nonmatching-band isolation, stereo-linked output gain, key non-leakage, malformed-layout state preservation, finite-output, and zero-process-allocation tests.",
            "browser": "`make -s web-test-multiband-compressor` passes in HeadlessChrome 151 using the existing local Guitar-TECHS stereo DI through the categorized Dynamics picker and normal Play/capture path. ID 45/display 46 reports active-key Left RMS 0.0005861 and silent-key 0.0045797; mono disables External Right, no audio buffer is added, and chain memory is 89,517,116 B for both captures. Active effect state is 2,244 B.",
            "windows": "The focused portable WASAPI processor test passes CLI source parsing and rejection, stereo-only route selection, mono-capture rejection, shared-DSP parity, and zero callback allocations. It reports 2,248 B effect state, 7,048 B processor object, and reuses 512 B detector scratch. Physical Windows endpoint playback remains untested.",
            "windows_cross_build": "`make -s windows-cross-build` passes the configured MinGW build, including the live WASAPI host, portable processor, offline renderer, and MBC benchmark.",
            "performance": "AMD Ryzen 9 5950X Linux Release, 48 kHz stereo/128 frames (2.666667 ms deadline), 3,000 warm-up and 20,000 measured callbacks/profile. The later of two paired runs measured Block Input/External Right p50/p95/p99/p99.9/max at 0.3312/0.5606/0.6435/0.9109/15.2682% and 0.6045/0.9510/1.1246/1.5188/4.1420% in Manual mode; 0.6563/0.9611/1.1532/1.7614/6.2934% and 0.9968/1.4959/1.9936/3.4711/12.3648% in Auto transient mode. All four profiles had zero deadline misses and process allocations. A first same-day paired run measured manual Block/External p95 1.0969/1.3905% and Auto Block/External 1.3369/2.0003%; the spread and maxima include shared-host scheduling variation. These are not target-device CPU estimates.",
            "memory_latency": "Native effect state is 2,248 B (+512 B versus the prior 1,736 B MBC implementation); active browser/WASM effect state is 2,244 B (+512 B versus prior). The extra crossover states are fixed per instance, not route-allocated. No extra audio buffers, process allocations, or fixed algorithmic latency are added. Browser whole-chain memory is 89,517,116 B; Windows reuses its existing 512 B detector scratch. These host/whole-chain values are not additional per-effect state.",
            "documentation": "`EFFECTS_MATRIX.md`, `FLAGSHIP_EFFECT_COMPARISON.md`, `LATENCY_AND_QUALITY.md`, and `IMPLEMENTATION_CHECKLIST.md` record the project-only route, source limits, resource use, and manual checks. `make -s test-docs` passes with 330 source requirements/353 tracked rows; full `make -s test` passes docs, 13 fixture checks, 6 descriptor checks, Chrome startup, and 177/177 CTests. `make -s research-verify`, JSON validation, and `git diff --check` are run with the ledger follow-up.",
        },
        "remaining": [
            "The checked Fractal MBC guide does not specify an external detector source or routing; no vendor route is claimed.",
            "Exact FM9 Mark II Turbo applicability and installed hardware firmware remain unknown.",
            "Human listening, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain manual.",
        ],
        "official_sources": [
            {
                "title": "Fractal Audio Systems Blocks Guide",
                "url": FRACTAL_GUIDE,
                "revision": "November 2026, printed p. 60; MBC control roles and spans only, without model-specific external detector source/routing or separate Mark II Turbo firmware applicability.",
            },
            {
                "title": "FM9 downloads",
                "url": FM9_DOWNLOADS,
                "revision": "v12.0 notes list FM9 Original/Turbo; separate Mark II Turbo applicability and installed device firmware remain unknown.",
            },
            {
                "title": "Helix Stadium Effects manual",
                "url": STADIUM_EFFECTS,
                "revision": "Live selector checked 2026-12-12; category-level Dynamics Sidechain context only, not an MBC-specific route or manufacturer bus mapping.",
            },
        ],
        "official_source": {"urls": [FRACTAL_GUIDE, FM9_DOWNLOADS, STADIUM_EFFECTS]},
        "source_urls": [FRACTAL_GUIDE, FM9_DOWNLOADS, STADIUM_EFFECTS],
        "qualification": "The project-added synchronized stereo External Right input is not a manufacturer hardware-bus mapping. The source manuals do not establish this route, its project parameter values, its DSP, or sound. Fractal MBC settings and Line 6 Sidechain are not copied; active model count and effect membership are unchanged.",
        "status": status,
    }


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
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed; preserve and reconcile it")

    record = checkpoint(commit)
    previous = copy.deepcopy(state["current_checkpoint"])
    summary = {
        "name": NAME,
        "date": DATE,
        "category": "Dynamics",
        "picker_index": 45,
        "display_number": 46,
        "status": record["status"],
    }
    cursor = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "Six-model flagship effect coverage",
        "next_feature": NEXT_FEATURE,
        "qualification": "Do not infer vendor settings, DSP, source routing, latency, or sound parity. Preserve exact model/firmware unknowns and independent expression-volume, footswitch-display, general-research, and manual-check queues.",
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


def verify(commit: str) -> None:
    require_published(commit)
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    expected = checkpoint(commit)
    if state.get("latest_audit") != expected:
        raise ValueError("latest_audit does not match the published MBC checkpoint")
    if not state.get("completed_checkpoints") or state["completed_checkpoints"][0] != expected:
        raise ValueError("completed_checkpoints head does not match the MBC checkpoint")
    if not state.get("active_goal_checkpoints") or state["active_goal_checkpoints"][0] != expected:
        raise ValueError("active_goal_checkpoints head does not match the MBC checkpoint")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to Multiband Compressor")
    if state.get("previous_checkpoint_commit") != commit:
        raise ValueError("previous_checkpoint_commit does not match implementation commit")
    if state.get("capability_audit_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("capability cursor did not advance to flagship inventory")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    print(
        "Verified published Multiband Compressor External Right record; "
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
    commit = git_text("rev-parse", args.implementation_commit or (
        current.get("previous_checkpoint_commit", "HEAD") if already_recorded else "HEAD"
    ))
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
