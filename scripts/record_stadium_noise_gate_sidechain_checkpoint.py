#!/usr/bin/env python3
"""Record the published Stadium Noise Gate detector-route checkpoint."""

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
NAME = "Line 6 Helix Stadium XL Noise Gate synchronized detector route — project-authored Noise Gate sidechain"
PREVIOUS_NAME = "Line 6 Helix Stadium XL Hard Gate synchronized detector route — project-authored Fast Hard Gate sidechain"
MODEL_LIST = "https://line6.com/helix-stadium-models/"
EFFECTS_MANUAL = "https://manuals.line6.com/en/helix-stadium/live/effect-blocks"
FIRMWARE_NOTES = "https://kb.line6.com/helix-stadium-1-4-release-notes"
NEXT_FEATURE = (
    "Review remaining Line 6 Helix Stadium XL Dynamics blocks covered by the "
    "shared Sidechain control. Implement the project-authored synchronized "
    "stereo detector route only for existing effects where detector behavior "
    "is explicit; keep Block Input as default and do not infer Stadium bus "
    "mapping, model-specific settings, DSP, or sound parity."
)


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def checkpoint(commit: str) -> dict[str, object]:
    status = (
        f"Implementation and documentation commit {commit} is verified on "
        "origin/main at zero ahead/behind. Focused native, browser/WASM local-DI, "
        "portable Windows processor, MinGW, documentation, and research checks "
        "pass. The full suite reached 172/173; an existing Poly Sustain deadline "
        "benchmark failed under heavy shared-host load. Physical and listening "
        "checks remain open."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": "Line 6 Helix Stadium XL comparison; installed hardware firmware unknown.",
        "feature": "Optional project-authored synchronized external detector route on existing Noise Gate at Dynamics picker ID 4/display 5. Block Input remains default; no new picker row or active-model count change.",
        "category": "Dynamics",
        "picker_index": 4,
        "display_number": 5,
        "documented_controls": "The current Stadium model catalogue lists Noise Gate Mono and Noise Gate Stereo as Line 6 Original models first appearing in firmware 1.0. The current Effects manual selector shows v1.4 Rev D / v1.3 Rev B / v1.2 and documents a common Sidechain control for all Dynamics except Feedbacker; Off/default uses block input, with Instrument, Mic, Return, USB, and S/PDIF given as examples. The complete source list, Noise Gate-specific settings, numeric ranges, detector semantics, and routing are not published. Hardware v1.4.2 release notes dated 2026-10-27 contain no Noise Gate-specific sidechain entry; installed firmware is unknown.",
        "project_controls": "Block Input is the default. The optional synchronized stereo route treats Left as mono program and Right as the mono detector, then duplicates the processed program to stereo output. Windows rejects mono capture for this route. Browser and Windows selectors expose only Block Input and this project route; it does not select Stadium hardware buses or claim Line 6 controls, routing, DSP, or sound parity.",
        "verification": {
            "native": "`make -s test-noise-gate` passes the focused CTest 1/1. Tests cover existing Block Input behavior, external-detector opening/closing, malformed frame layout leaving audio and gate state unchanged, and zero processing allocations.",
            "full_suite": "`make -s test` ran all 173 CTests plus fixture-safety, descriptor, Chrome startup, and documentation checks; 172 CTests passed. Only existing `tabletfx_wasapi_live_effect_processor_tests` failed its active Poly Sustain deadline benchmark (3/20,000 misses; p95 23.2131%, versus its recorded 10.9814%). At the run, the shared host had load average 28.14 on 32 logical CPUs, with Ollama at about 1,585% CPU and music-analyzer at 64.5%; the new Noise Gate sidechain CTest passed. This remains an environment-limited full-suite check, not evidence that the existing benchmark passes on this run.",
            "browser": "`make -s web-test-noise-gate-sidechain` passes the WASM build and HeadlessChrome 151 Play/capture on the existing local Guitar-TECHS stereo DI. Dynamics ID 4 routes Left mono program / Right detector and duplicates the output exactly (L/R error 0); active-detector RMS is 0.00210254 versus 0.000000547 with a silent detector. The browser reports 52 B Noise Gate effect state and 89,516,604 B for the full active chain, with no added audio buffers.",
            "windows": "`make -s test-windows-noise-gate-sidechain` passes the focused parser/callback test on Linux using the portable WASAPI processor; it verifies exact shared-DSP output, stereo-only external routing, mono rejection, and zero callback allocations. `make -s windows-cross-build` compiles the MinGW Windows core and live-host path; physical Windows endpoint/UI playback was not run.",
            "performance": "AMD Ryzen 9 5950X, Linux Release, portable WASAPI processor, 48 kHz stereo, 128 frames (2,666.667 µs deadline), 100 warm-up and 16,000 individually timed callbacks per route. CPU is measured processor-call time divided by one callback deadline; individual timing tails include host scheduling noise. Block Input p50/p95/p99/p99.9/max is 0.03450/0.03450/0.06750/0.24225/2.02729%; synchronized Right detector is 0.03563/0.03563/0.06488/0.24900/0.92329%. Both routes report 0/16,000 calls over deadline and zero callback allocations. These paired desktop calls do not establish device performance or a stable marginal CPU delta.",
            "memory_latency": "Native Noise Gate state is 64 B and browser/WASM effect state is 52 B. The selected Windows NoiseGateState wrapper (gate and retained settings) is 104 B; the whole portable WASAPI processor object is 6,912 B. Its existing 512 B detector scratch is reused; browser/WASM reuses the existing 32,768 B detector scratch. The route adds no audio buffer, fixed sample latency, or processing allocation.",
            "documentation": "`brand/LINE6.md`, `FLAGSHIP_EFFECT_COMPARISON.md`, `EFFECTS_MATRIX.md`, `LATENCY_AND_QUALITY.md`, `IMPLEMENTATION_CHECKLIST.md`, and `research-state.json` record the source revisions, project route, resource measurements, qualifications, and remaining manual checks. `make -s test-docs`, `make -s research-verify`, JSON parsing, and `git diff --check` pass.",
        },
        "remaining": [
            "The complete Stadium Sidechain source selector, numeric ranges, Noise Gate-specific detector behavior, and hardware-bus mapping are unpublished; installed firmware is unknown.",
            "Human listening and comparison with a physical Stadium XL remain manual. No Line 6 settings, algorithm, routing, DSP, or sound parity is claimed.",
            "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain manual.",
        ],
        "official_sources": [
            {
                "title": "Helix Stadium model list",
                "url": MODEL_LIST,
                "revision": "Current model catalogue checked 2026-12-12; Noise Gate Mono/Stereo are Line 6 Original and first appear in v1.0.",
            },
            {
                "title": "Helix Stadium Effects manual",
                "url": EFFECTS_MANUAL,
                "revision": "Live selector shows v1.4 Rev D / v1.3 Rev B / v1.2; checked 2026-12-12. Common Dynamics Sidechain entry excludes Feedbacker; full source list, ranges, and Noise Gate-specific routing are not published.",
            },
            {
                "title": "Helix Stadium 1.4 release notes",
                "url": FIRMWARE_NOTES,
                "revision": "Hardware v1.4.2 dated 2026-10-27; no Noise Gate sidechain-specific note. Installed unit firmware is unknown.",
            },
        ],
        "official_source": {"urls": [MODEL_LIST, EFFECTS_MANUAL, FIRMWARE_NOTES]},
        "source_urls": [MODEL_LIST, EFFECTS_MANUAL, FIRMWARE_NOTES],
        "qualification": "Only the common Sidechain concept and Dynamics applicability are attributed to Line 6. The project mapping is a synchronized stereo-channel convention, not Stadium's hardware input selector or verified Noise Gate behavior. Do not infer undisclosed sources, bounds, settings, firmware, DSP, or sound parity. Existing effect membership and active-model counts are unchanged.",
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
        "picker_index": 4,
        "display_number": 5,
        "status": record["status"],
    }
    cursor = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "Line 6 Helix Stadium XL",
        "next_feature": NEXT_FEATURE,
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
    if state.get("capability_audit_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("capability cursor did not advance beyond the Noise Gate route")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the 19-item independent research queue was not preserved")
    print(
        "Verified published Noise Gate sidechain record; "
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
