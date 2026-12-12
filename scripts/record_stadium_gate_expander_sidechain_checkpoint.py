#!/usr/bin/env python3
"""Record the published Stadium Sidechain comparison for Gate/Expander."""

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
    "Line 6 Helix Stadium XL Gate/Expander synchronized detector route — "
    "project-authored Gate/Expander sidechain"
)
PREVIOUS_NAME = (
    "Line 6 Helix Stadium XL Noise Gate synchronized detector route — "
    "project-authored Noise Gate sidechain"
)
MODEL_LIST = "https://line6.com/helix-stadium-models/"
EFFECTS_MANUAL = "https://manuals.line6.com/en/helix-stadium/live/effect-blocks"
FIRMWARE_NOTES = "https://kb.line6.com/helix-stadium-1-4-release-notes"
FRACTAL_GUIDE = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf"
)
NEXT_FEATURE = (
    "Audit the remaining project Dynamics compressors and limiter for safe "
    "external-detector support. Start with Pedal Compressor ID 5; preserve its "
    "existing detector behavior and Block Input default, and add a synchronized "
    "stereo route only where the effect's detector semantics are explicit. "
    "Do not infer Stadium hardware-bus mapping, settings, DSP, or sound parity."
)


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def checkpoint(commit: str) -> dict[str, object]:
    status = (
        f"Implementation commit {commit} is verified on origin/main at zero "
        "ahead/behind. The full 173-CTest suite, focused local Guitar-TECHS DI "
        "browser/WASM Play/capture, portable Windows host tests, MinGW build, "
        "documentation checks, and research verification pass. Physical device, "
        "firmware, and listening checks remain open."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": "Line 6 Helix Stadium XL category-level comparison; TabletFX Gate/Expander remains a project-authored Fractal-informed effect; installed Stadium firmware is unknown.",
        "feature": "Optional project-authored synchronized external detector route for the existing Gate/Expander at Dynamics picker ID 158/display 159. Block Input remains default; no picker row or active model count change.",
        "category": "Dynamics",
        "picker_index": 158,
        "display_number": 159,
        "documented_controls": "The live Stadium Effects manual selector identifies v1.4 Rev D / v1.3 Rev B / v1.2 and describes a shared Sidechain control for all Dynamics models except Feedbacker. Off/default uses the block input; Instrument, Mic, Return, USB, and S/PDIF are examples, not a complete source list. The manual does not publish Gate/Expander-specific ranges or routing. The November 2026 Fractal Blocks Guide, printed p. 52, documents Classic/Modern Gate/Expander control roles, including detector type and cuts, but no numeric bounds/defaults, DSP, or latency. Neither source establishes the exact project effect's settings or hardware-bus mapping.",
        "project_controls": "Block Input remains the default and preserves the existing Left + Right/Left/Right in-block selector. Optional External Right requires one synchronized stereo stream: Left is mono program audio, Right is the mono detector, and processed program is duplicated to stereo. The external detector uses the same project-selected Peak/RMS mode, detector cuts, envelope, and gain path with separate low/high-cut state. Browser and Windows use existing preallocated detector scratch; Windows rejects mono capture. This does not select Stadium hardware inputs or claim Line 6/Fractal settings, routing, algorithms, DSP, or sound parity.",
        "verification": {
            "native": "`make -s test-gate-expander` passes the focused native CTest. Coverage includes external-detector opening/closing, linked stereo program output, frame-layout rejection without audio/state mutation, and zero process allocations.",
            "full_suite": "`make -s test` passes all 173 CTests, 13 fixture-safety checks, six descriptor-manifest checks, the Chrome startup check, and documentation validation. The full suite completed with 173/173 CTests passing.",
            "browser": "`make -s web-test-gate-expander` passes the WASM build and HeadlessChrome 151 Play/capture on the existing local stereo Guitar-TECHS DI. RMS was 5.62e-9 for Block Input, 3.55e-4 for active External Right, and 2.40e-5 for a silent external detector; maximum left/right error was 0. Active WASM effect state is 140 B, the whole active chain reported 89,516,744 B (not incremental feature memory), and no audio buffer was added.",
            "windows": "`make -s test-windows-host` passes the focused portable WASAPI tests for parser, selected effect, stereo-only routing, block-input equivalence, external detector response, and zero callback allocations. Gate/Expander state is 160 B, the whole processor object is 6,928 B, and the existing 512 B detector scratch is reused. External Right p95 is 1.540 microseconds / 2,666.667 microseconds = 0.05775% of the deadline, with 0/16,000 deadline misses. Physical Windows playback was not run.",
            "windows_cross_build": "`make -s windows-cross-build` passes the MinGW Windows core, offline app, and WASAPI live-host build.",
            "performance": "Two native Release runs used an AMD Ryzen 9 5950X at 48 kHz stereo/128 frames (2.6667 ms deadline), with 3,000 warm-up and 20,000 measured calls per profile. Block Input p50/p95/p99/p99.9/max was 0.1350/0.1373/0.1407/0.5667/1.5282% and 0.0611/0.0612/0.1054/0.2561/1.0635%. External Right, including its preallocated L/R split, was 0.1061/0.1088/0.1140/0.5002/1.1963% and 0.0521/0.0529/0.0866/0.2779/0.6806%. Both profiles had 0/20,000 deadline misses and zero processing allocations. Host scheduling varied between runs; detector channel counts differ, so the difference is not a stable marginal-cost estimate. These are callback-budget shares, not device or manufacturer DSP percentages.",
            "memory_latency": "Native effect state is 160 B (+16 B separate external filter state versus the prior 144 B); active WASM effect state is 140 B (+16 B versus 124 B). The route adds no fixed latency, callback allocation, or audio buffer. Browser reuses 32,768 B detector scratch; Windows reuses 512 B scratch. The entire browser chain size is reported separately and is not incremental effect memory.",
            "documentation": "`brand/FRACTAL.md`, `brand/LINE6.md`, `FLAGSHIP_EFFECT_COMPARISON.md`, `EFFECTS_MATRIX.md`, `LATENCY_AND_QUALITY.md`, `IMPLEMENTATION_CHECKLIST.md`, and `research-state.json` record source revisions, the route, resource measurements, qualifications, and remaining manual checks. `make -s test-docs`, `make -s research-verify`, descriptor verification, and `git diff --check` pass.",
        },
        "remaining": [
            "The full Stadium Sidechain source list, numeric ranges, model-specific detector semantics, and mapping to separate hardware inputs are unpublished; installed firmware is unknown.",
            "The route is a TabletFX synchronized stereo convention, not a Stadium hardware selector or an exact Fractal Sidechain Source implementation.",
            "Human listening, physical Stadium comparison, Windows endpoint playback, and sustained Android/Linux/Windows device timing remain manual.",
            "Other project Dynamics compressors and limiter have not yet received this external detector route; audit them individually before implementation.",
        ],
        "official_source": {"urls": [EFFECTS_MANUAL, MODEL_LIST, FRACTAL_GUIDE, FIRMWARE_NOTES]},
        "source_urls": [EFFECTS_MANUAL, MODEL_LIST, FRACTAL_GUIDE, FIRMWARE_NOTES],
        "qualification": "Line 6 documents only a category-level Sidechain concept and example sources. The project route is a synchronized stereo-channel convention, not Stadium hardware routing or verified per-model behavior. The Fractal Guide supplies family-level control roles, not exact FM9 Mark II Turbo firmware behavior. Keep all project controls and measurements separate from vendor settings, algorithms, DSP, latency, and sound parity. Existing effect membership and active model counts are unchanged.",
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
        "picker_index": 158,
        "display_number": 159,
        "status": record["status"],
    }
    cursor = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "Line 6 Helix Stadium XL",
        "next_feature": NEXT_FEATURE,
        "qualification": "Audit exact model/source evidence and detector behavior individually. Preserve the Block Input default and existing controls, keep project routes distinct from hardware source selection, measure CPU/memory/latency/allocations, and retain the independent expression-volume, footswitch-display, and general research queues plus manual checks.",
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
        raise ValueError("capability cursor did not advance beyond Gate/Expander")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the 19-item independent research queue was not preserved")
    print(
        "Verified published Gate/Expander sidechain record; "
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
        print(f"Updated research-state.json for published implementation {commit}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
