#!/usr/bin/env python3
"""Record the published FET Compressor sidechain checkpoint."""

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
    "Line 6 Helix Stadium XL FET Compressor synchronized detector route — "
    "project-authored FET Compressor sidechain"
)
PREVIOUS_NAME = (
    "Line 6 Helix Stadium XL Optical Compressor synchronized detector route — "
    "project-authored Optical Compressor sidechain"
)
EFFECTS_MANUAL = "https://manuals.line6.com/en/helix-stadium/live/effect-blocks"
MODEL_LIST = "https://line6.com/helix-stadium-models/"
FIRMWARE_NOTES = "https://kb.line6.com/helix-stadium-1-4-release-notes"
NEXT_FEATURE = (
    "Audit whether Multiband Compressor ID 45 can safely accept a synchronized "
    "external detector per band. Preserve its existing band/crossover signal "
    "semantics and measure state, buffers, CPU, allocations, and latency before "
    "adding any route. Keep Peak Limiter ID 95 program-driven so external "
    "silence cannot bypass output protection. Do not claim Line 6 model, "
    "routing, DSP, settings, or sound parity."
)


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def checkpoint(commit: str) -> dict[str, object]:
    status = (
        f"Implementation and documentation commit {commit} is verified on "
        "origin/main at zero ahead/behind. Focused native and portable Windows "
        "tests, HeadlessChrome local Guitar-TECHS DI Play/capture, MinGW "
        "cross-build, CPU/memory checks, and the full `make -s test` pass. The "
        "full suite passes documentation validation, 13 fixture checks, 6 "
        "descriptor checks, Chrome startup, and all 176 CTests. The browser "
        "verifies the active/silent-key response and exact stereo identity; no "
        "new DSP buffer, route-dependent memory, or fixed latency is added. "
        "Human listening, physical Windows playback, installed Stadium "
        "firmware, and sustained target-device timing remain open."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": "Line 6 Helix Stadium XL category-level Dynamics Sidechain comparison only; generic FET-style Compressor ID 24 is project-authored and is not a Stadium model; installed hardware firmware is unknown.",
        "feature": "Optional project-authored synchronized External Right detector route for the existing FET-style Compressor at Dynamics picker ID 24/display 25. Block Input remains default; effect membership and active model count are unchanged.",
        "category": "Dynamics",
        "picker_index": 24,
        "display_number": 25,
        "documented_controls": "The live Stadium Effects manual selector shows v1.4 Rev D / v1.3 Rev B / v1.2. Its common Dynamics Sidechain description excludes Feedbacker, defaults Off to the block input, and gives Instrument, Mic, Return, USB, and S/PDIF as examples. It does not publish a complete source selector, numeric ranges, or a per-model route for this project's generic FET-style compressor. The current Stadium model list does not name a FET Compressor. Hardware v1.4.2 release notes dated 2026-10-27 contain no Sidechain-specific entry; installed device firmware is unknown.",
        "project_controls": "The existing project-authored fast peak compressor keeps its −24 dB threshold, 8:1 ratio, 2 dB knee, 0.1 ms attack, 50 ms release, and 0 dB makeup defaults. External Right replaces only the linked peak detector; Block Input remains default. One synchronized stereo stream uses Left for mono program and Right for the mono detector, then duplicates processed program to stereo output. Invalid layouts/unequal complete-frame counts are rejected before audio or state mutation; non-finite/extreme key samples are sanitized. The route does not select Stadium hardware buses or claim product/model parity.",
        "verification": {
            "native": "`make -s test-fet-compressor` passes active/silent external-key response, linked stereo gain, key non-leakage, exact Block Input equivalence, malformed-layout audio/state nonmutation, finite recovery, variable blocks, and zero process allocations.",
            "browser": "`make -s web-test-fet-compressor-sidechain` passes HeadlessChrome 151 with 48,000 frames of local prerecorded Guitar-TECHS stereo DI through the categorized Dynamics picker and normal Play/capture path. It verifies ID 24, Block Input default, External Right key response, mono disable/fallback, exact L/R identity, 68 B effect state, unchanged 89,516,604 B chain memory, no new DSP buffer, and zero added frames. Active/silent-key Left RMS is 0.0009960311/0.0058059869; two fixture buffers are created off the realtime path.",
            "windows": "`make -s test-windows-fet-compressor-sidechain` passes CLI defaults/values/rejections, stereo-only runtime, shared-DSP equivalence, and zero callback allocations. The Linux-hosted portable WASAPI processor is 6,928 B, reuses 512 B detector scratch, and reports 72 B effect state. At 48 kHz stereo/128 frames, the focused test measured Block Input p50/p95/p99/p99.9/max 3.340/4.510/5.170/10.930/28.321 µs and External Right 3.590/5.580/5.770/11.480/24.711 µs; both had zero misses in 16,000 callbacks. Physical Windows endpoint playback is untested.",
            "windows_cross_build": "`make -s windows-cross-build` passes all 101 MinGW targets, including the Windows live host, WASAPI processor, offline renderer, and compressor benchmark.",
            "full_suite": "`make -s test` passes documentation validation (330 source requirements and 353 tracked rows), all 13 audio-fixture safety tests, 6 descriptor-manifest tests, Chrome startup, and all 176/176 CTests.",
            "performance": "AMD Ryzen 9 5950X Release, 48 kHz stereo/128 frames (2.666667 ms deadline), 3,000 warm-up and 20,000 measured callbacks/profile. Isolated Block Input p50/p95/p99/p99.9/max is 0.147000/0.214500/0.372000/0.739913/0.982163% of one callback budget; External Right is 0.158663/0.234750/0.396000/0.755288/2.223075%. Both had 0/20,000 misses. The paired difference includes shared-host scheduling variation and is not vendor DSP or target-device CPU.",
            "memory_latency": "Native effect state is 72 B; active browser/WASM effect state is 68 B. External routing adds 0 effect state, audio buffers, processing allocations, or fixed latency. The browser chain remains 89,516,604 B and reuses existing 32,768 B detector scratch; Windows reuses 512 B scratch. The WASAPI processor's 6,928 B and the full browser-chain memory are host/whole-chain values, not incremental effect memory.",
            "documentation": "`brand/LINE6.md`, `FLAGSHIP_EFFECT_COMPARISON.md`, `EFFECTS_MATRIX.md`, `LATENCY_AND_QUALITY.md`, and `IMPLEMENTATION_CHECKLIST.md` record the project-only route, source qualifications, measured resource use, and remaining manual checks. `make -s test-docs`, full `make -s test`, research validation, and `git diff --check` pass.",
        },
        "remaining": [
            "The complete Stadium Sidechain selector, numeric ranges, model-specific behavior, source synchronization, and hardware bus mapping remain unpublished; installed firmware is unknown.",
            "The project-authored synchronized stereo convention does not claim Stadium FET model identity, hardware routing, settings, DSP, or sound parity.",
            "Multiband Compressor ID 45 needs a separate per-band detector feasibility audit. Peak Limiter ID 95 stays program-driven for output safety.",
            "Human listening, physical Windows playback, and sustained Android/Linux/Windows target-device timing remain manual.",
        ],
        "official_sources": [
            {
                "title": "Helix Stadium Effects manual",
                "url": EFFECTS_MANUAL,
                "revision": "Live selector shows v1.4 Rev D / v1.3 Rev B / v1.2; checked 2026-12-12. Shared Dynamics Sidechain defaults Off and excludes Feedbacker; listed sources are examples rather than a complete selector or per-model mapping.",
            },
            {
                "title": "Helix Stadium model list",
                "url": MODEL_LIST,
                "revision": "Checked 2026-12-12; does not name a FET Compressor model. This is not an exhaustive statement about undocumented hardware behavior.",
            },
            {
                "title": "Helix Stadium 1.4 release notes",
                "url": FIRMWARE_NOTES,
                "revision": "Hardware v1.4.2 dated 2026-10-27; no Sidechain-specific entry. Installed device firmware is unknown.",
            },
        ],
        "official_source": {"urls": [EFFECTS_MANUAL, MODEL_LIST, FIRMWARE_NOTES]},
        "source_urls": [EFFECTS_MANUAL, MODEL_LIST, FIRMWARE_NOTES],
        "qualification": "Line 6 documentation supports only a category-level Stadium Dynamics Sidechain concept, default, exclusions, and example sources. It does not identify this generic project-authored FET-style compressor as a Line 6 model or specify its source convention, settings, hardware routing, DSP, latency, or sound. Block Input remains the project default; picker membership and model counts are unchanged.",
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
        "picker_index": 24,
        "display_number": 25,
        "status": record["status"],
    }
    cursor = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "Line 6 Helix Stadium XL",
        "next_feature": NEXT_FEATURE,
        "qualification": "Audit each detector's signal semantics separately. Keep Block Input default; separate synchronized project stereo from manufacturer hardware buses; measure CPU, memory, latency, and allocations. Preserve independent expression-volume, footswitch-display, general-research, and manual-check queues.",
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
        raise ValueError("latest_audit does not match the published FET checkpoint")
    if not state.get("completed_checkpoints") or state["completed_checkpoints"][0] != expected:
        raise ValueError("completed_checkpoints head does not match the FET checkpoint")
    if not state.get("active_goal_checkpoints") or state["active_goal_checkpoints"][0] != expected:
        raise ValueError("active_goal_checkpoints head does not match the FET checkpoint")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to FET Compressor")
    if state.get("previous_checkpoint_commit") != commit:
        raise ValueError("previous_checkpoint_commit does not match implementation commit")
    if state.get("capability_audit_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("capability cursor did not advance to Multiband audit")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    print(
        "Verified published FET Compressor sidechain record; "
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
