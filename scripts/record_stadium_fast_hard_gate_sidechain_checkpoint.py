#!/usr/bin/env python3
"""Record the published Stadium Fast Hard Gate detector-route checkpoint."""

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
NAME = "Line 6 Helix Stadium XL Hard Gate synchronized detector route — project-authored Fast Hard Gate sidechain"
PREVIOUS_NAME = "Fender Tone Master Pro Spring Reverb Wet Tone — project-authored wet-only shelf"
MODEL_LIST = "https://line6.com/helix-stadium-models/"
EFFECTS_MANUAL = "https://manuals.line6.com/en/helix-stadium/live/effect-blocks"
INPUTS_MANUAL = "https://manuals.line6.com/en/helix-stadium/live/input-output-and-mix-blocks"
FIRMWARE_NOTES = "https://kb.line6.com/helix-stadium-1-4-release-notes"


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def checkpoint(commit: str) -> dict[str, object]:
    status = (
        f"Implementation and documentation commit {commit} is verified on "
        "origin/main at zero ahead/behind. Native, browser/WASM local-DI, "
        "focused portable Windows processor, MinGW, documentation, and research "
        "checks pass; physical and listening checks remain open."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": "Line 6 Helix Stadium XL comparison; installed hardware firmware unknown.",
        "feature": "Optional project-authored synchronized external detector route on existing Fast Hard Gate at Dynamics picker ID 128/display 129. Block Input remains default; no new picker row or active-model count change.",
        "category": "Dynamics",
        "picker_index": 128,
        "display_number": 129,
        "documented_controls": "The current model list identifies Hard Gate as Mono/Stereo, Line 6 Original, first appearing in v1.0. The live Effects manual selector shows v1.4 Rev D / v1.3 Rev B / v1.2 and documents a common Sidechain control for all Dynamics models except Feedbacker; Off/default uses the block input, with Instrument, Mic, Return, USB, and S/PDIF given as examples. The full source list, ranges, Hard Gate-specific settings, detector semantics, and synchronization behavior are not published. The Inputs/Outputs manual documents separate Stadium XL Instrument 1/2 inputs, Mic, S/PDIF, and Returns, but does not map these buses to the sidechain selector. Hardware v1.4.2 release notes dated 2026-10-27 contain no Sidechain-specific entry; installed firmware is unknown.",
        "project_controls": "Block Input is the default. The optional synchronized stereo route treats Left as mono program and Right as the mono detector, then duplicates the Left program to stereo output. The Windows host rejects mono capture for this route. Browser and Windows selectors expose only Block Input and this project route; it does not select Stadium hardware buses, synchronize independent devices, or claim Line 6 controls, routing, DSP, or sound parity.",
        "verification": {
            "native": "`make -s test-fast-hard-gate` passes the focused CTest 1/1. Gate tests cover default preservation, external detector opening/closing, linked detector equivalence, invalid layout leaving program/state unchanged, reset/bounds, and zero process allocations.",
            "browser": "`make -s web-test-fast-hard-gate` passes the WASM build (1,380,685 B) and HeadlessChrome 151 Play/capture on the existing local Guitar-TECHS stereo DI, with a test detector on Right. Dynamics ID 128 routes Left program / Right detector and duplicates output exactly (L/R error 0). The browser reports 68 B Fast Hard Gate state, 89,516,596 B for the full active chain, and zero additional audio buffers. This is a route check, not a listening-quality or Line 6 parity result.",
            "windows": "`make -s test-windows-fast-hard-gate-sidechain` passes the focused parser/callback CTest. On the Linux host it verifies the portable WASAPI processor path, synchronized detector output, mono rejection, and zero callback allocations. `make -s windows-cross-build` passes the MinGW Windows core/live-host build; physical Windows endpoint/UI playback was not run.",
            "performance": "AMD Ryzen 9 5950X, Linux Release, portable WASAPI processor, 48 kHz stereo, 128 frames (2,666.667 µs deadline), 100 warm-up and 16,000 individually timed callbacks per route. CPU is the measured processor-call time divided by one callback deadline; single-call tail values include host scheduling noise. Block Input p50/p95/p99/p99.9/max is 0.03787/0.03787/0.06713/0.26775/21.10744%; synchronized Right detector is 0.03862/0.03862/0.06338/0.20625/1.00991%. Both routes report 0/16,000 calls over deadline and zero callback allocations. The max values remain below one deadline but are scheduling outliers; paired p95 differences changed direction in earlier runs, so this does not establish a stable marginal CPU cost or device performance.",
            "memory_latency": "Native Fast Hard Gate state is 88 B and browser/WASM effect state is 68 B. The portable WASAPI processor object is 6,896 B including all members; its 512 B detector scratch is reused, not added for the gate. Browser processing reuses the existing 32,768 B compressor sidechain scratch. No new browser audio buffer, fixed sample latency, or processing allocation is added.",
            "documentation": "`brand/LINE6.md`, `FLAGSHIP_EFFECT_COMPARISON.md`, `EFFECTS_MATRIX.md`, `LATENCY_AND_QUALITY.md`, `IMPLEMENTATION_CHECKLIST.md`, and `research-state.json` record source revisions, project route semantics, measurements, limitations, and manual checks. `make -s test-docs`, `make -s research-verify`, JSON parsing, and `git diff --check` pass.",
        },
        "remaining": [
            "The complete Stadium Sidechain source selector, numeric ranges, Hard Gate-specific threshold/detector behavior, and synchronization semantics are unpublished; installed hardware firmware is unknown.",
            "Human listening and comparison with a physical Stadium XL remain manual. No Line 6 settings, algorithm, hardware-bus routing, DSP, or sound parity is claimed.",
            "Physical Windows endpoint playback/UI testing and sustained Android/Linux/Windows target-device timing remain manual.",
        ],
        "official_sources": [
            {
                "title": "Helix Stadium model list",
                "url": MODEL_LIST,
                "revision": "Current model list checked 2026-12-12; Hard Gate is Mono/Stereo, Line 6 Original, first appearance v1.0.",
            },
            {
                "title": "Helix Stadium Effects manual",
                "url": EFFECTS_MANUAL,
                "revision": "Live selector shows v1.4 Rev D / v1.3 Rev B / v1.2; checked 2026-12-12. Common Dynamics Sidechain entry excludes Feedbacker; full source list and numeric settings are not published.",
            },
            {
                "title": "Helix Stadium Inputs, Outputs, FX Loops, Splits, and Merge manual",
                "url": INPUTS_MANUAL,
                "revision": "Live selector shows v1.4 Rev D / v1.3 Rev B / v1.2; checked 2026-12-12. XL input options are documented, but their mapping to Sidechain choices is not.",
            },
            {
                "title": "Helix Stadium 1.4 release notes",
                "url": FIRMWARE_NOTES,
                "revision": "Hardware v1.4.2 dated 2026-10-27; no Sidechain-specific note. Installed unit firmware is unknown.",
            },
        ],
        "official_source": {"urls": [MODEL_LIST, EFFECTS_MANUAL, INPUTS_MANUAL, FIRMWARE_NOTES]},
        "source_urls": [MODEL_LIST, EFFECTS_MANUAL, INPUTS_MANUAL, FIRMWARE_NOTES],
        "qualification": "Only the Sidechain concept and its common Dynamics applicability are attributed to Line 6. The project mapping is a synchronized stereo-channel convention and is not the Stadium XL's hardware input selector or verified gate behavior. Do not infer undisclosed sources, bounds, defaults, settings, firmware, DSP, or sound parity. Existing effect membership and active model counts are unchanged.",
        "status": status,
    }


def updated_state(commit: str) -> dict[str, object]:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    if state.get("latest_audit", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("latest audit changed; reconcile current main before recording")
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed; reconcile current main before recording")
    if any(item.get("name") == NAME for item in state.get("completed_checkpoints", [])):
        raise ValueError("checkpoint is already in completed_checkpoints")
    if any(item.get("name") == NAME for item in state.get("active_goal_checkpoints", [])):
        raise ValueError("checkpoint is already in active_goal_checkpoints")

    record = checkpoint(commit)
    previous = copy.deepcopy(state["current_checkpoint"])
    summary = {
        "name": NAME,
        "date": DATE,
        "category": "Dynamics",
        "picker_index": 128,
        "display_number": 129,
        "status": record["status"],
    }
    cursor = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "Line 6 Helix Stadium XL",
        "next_feature": "Verify and implement the documented common Dynamics Sidechain route for the existing Noise Gate. The current Stadium model list names Noise Gate, and the current Effects manual offers Sidechain for all Dynamics models except Feedbacker, but does not publish the complete source list, ranges, or model-specific behavior. Preserve Block Input by default and reuse the tested synchronized stereo Right-detector mapping only as a project choice.",
        "qualification": "Keep exact model, source revision, firmware applicability, and parity limits explicit. Do not infer Stadium hardware source mapping, detector semantics, DSP, settings, or sound parity. Continue native/browser-WASM local guitar, Windows, CPU/memory/latency/allocation checks. Preserve independent expression-volume, footswitch-display, and general research queues plus manual hardware/listening checks.",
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
    for reference in ("origin/main", "HEAD"):
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", commit, reference], cwd=ROOT
        )
        if result.returncode != 0:
            raise ValueError(f"implementation commit must be an ancestor of {reference}")


def atomic_write(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False
    ) as temp:
        temp.write(content)
        temporary = Path(temp.name)
    os.replace(temporary, path)


def verify(commit: str) -> None:
    require_published(commit)
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    expected = checkpoint(commit)
    if state.get("latest_audit") != expected:
        raise ValueError("latest_audit does not match the published checkpoint")
    if not state.get("completed_checkpoints") or state["completed_checkpoints"][0] != expected:
        raise ValueError("completed_checkpoints head does not match the published checkpoint")
    if not state.get("active_goal_checkpoints") or state["active_goal_checkpoints"][0] != expected:
        raise ValueError("active_goal_checkpoints head does not match the published checkpoint")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to the new checkpoint")
    if state.get("previous_checkpoint_commit") != commit:
        raise ValueError("previous_checkpoint_commit does not match the published implementation")
    cursor = state.get("capability_audit_cursor", {})
    if cursor.get("next_device") != "Line 6 Helix Stadium XL" or "Noise Gate" not in cursor.get("next_feature", ""):
        raise ValueError("capability cursor did not advance to the Noise Gate route")
    print(
        "Verified published Fast Hard Gate sidechain record; "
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
        current.get("latest_audit", {}).get("name") == NAME and
        any(item.get("name") == NAME for item in current.get("completed_checkpoints", []))
    )
    if args.implementation_commit is not None:
        implementation_commit = args.implementation_commit
    elif already_recorded:
        implementation_commit = current.get("previous_checkpoint_commit", "HEAD")
    else:
        implementation_commit = "HEAD"
    commit = git_text("rev-parse", implementation_commit)

    if args.action == "verify":
        verify(commit)
        return 0

    require_published(commit)
    if already_recorded:
        if current.get("previous_checkpoint_commit") != commit:
            raise ValueError("the checkpoint is recorded against a different implementation commit")
        if args.action == "plan":
            print(f"already recorded: {NAME}")
            print(f"implementation commit: {commit}")
            print(f"independent research queue preserved: {len(current['next_research'])} items")
        else:
            verify(commit)
            print("Research ledger was already up to date.")
        return 0

    state = updated_state(commit)
    if args.action == "plan":
        print(f"implementation commit: {commit}")
        print(f"will update: research-state.json ({len(current['completed_checkpoints'])} -> {len(state['completed_checkpoints'])} completed)")
        print(f"will preserve independent research queue: {len(state['next_research'])} items")
        print(f"next capability: {state['capability_audit_cursor']['next_feature']}")
    elif args.action == "apply":
        atomic_write(path, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
        verify(commit)
    else:
        verify(commit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
