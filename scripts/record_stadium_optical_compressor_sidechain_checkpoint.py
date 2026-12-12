#!/usr/bin/env python3
"""Record the published Optical Compressor detector-route checkpoint."""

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
    "Line 6 Helix Stadium XL Optical Compressor synchronized detector route — "
    "project-authored Optical Compressor sidechain"
)
PREVIOUS_NAME = (
    "Line 6 Helix Stadium XL Pedal Compressor synchronized detector route — "
    "project-authored Pedal Compressor sidechain"
)
EFFECTS_MANUAL = "https://manuals.line6.com/en/helix-stadium/live/effect-blocks"
FIRMWARE_NOTES = "https://kb.line6.com/helix-stadium-1-4-release-notes"
NEXT_FEATURE = (
    "Audit and implement the project-authored FET Compressor External Right "
    "detector route at Dynamics ID 24 next, reusing its linked fast-peak "
    "detector and preserving Block Input as default. Then measure whether a "
    "separate per-band Multiband Compressor ID 45 key path is supported by its "
    "crossover/detector semantics and memory budget. Keep Peak Limiter ID 95 "
    "program-driven so external silence cannot bypass output protection. Do "
    "not claim Line 6 model, routing, DSP, settings, or sound parity."
)


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def checkpoint(commit: str) -> dict[str, object]:
    status = (
        f"Implementation and documentation commit {commit} is verified on "
        "origin/main at zero ahead/behind. Focused native, local Guitar-TECHS "
        "DI browser/WASM Play/capture, portable Windows processor/parser, "
        "MinGW build, CPU/memory checks, documentation, and research validation "
        "pass. The full `make -s test` run was 174/175 CTests; its only failure "
        "was the existing Poly Sustain deadline guard (8/20,000 misses). The "
        "follow-up Windows-host group had the same one CTest fail with 1/20,000 "
        "Poly Sustain misses while host load averaged 26.86; all five other "
        "host tests, including Optical Compressor, passed. Human listening, "
        "physical Windows playback, installed firmware, and sustained "
        "target-device timing remain open."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": "Line 6 Helix Stadium XL category-level Dynamics Sidechain comparison only; Optical-style Compressor ID 23 is generic and project-authored; installed Stadium firmware is unknown.",
        "feature": "Optional project-authored synchronized External Right detector route for existing Optical-style Compressor at Dynamics picker ID 23/display 24. Block Input remains the default; picker membership and active model count are unchanged.",
        "category": "Dynamics",
        "picker_index": 23,
        "display_number": 24,
        "documented_controls": "The current live Stadium Effects manual selector shows v1.4 Rev D / v1.3 Rev B / v1.2. Its common Dynamics Sidechain description excludes Feedbacker, defaults Off to the block input, and gives Instrument, Mic, Return, USB, and S/PDIF as examples. It does not publish a complete source selector, numeric ranges, or a model-specific mapping for this project's generic Optical-style Compressor. Hardware v1.4.2 release notes dated 2026-10-27 contain no Sidechain-specific entry; installed device firmware is unknown.",
        "project_controls": "The existing project-authored compressor retains linked RMS detection, −24 dB threshold, 3:1 ratio, 6 dB knee, 10/80/600 ms attack/release/program release, 10 ms RMS window, 0 dB makeup, and Block Input default. External Right consumes one synchronized stereo stream: Left is mono program audio, Right is the mono detector, and processed program is duplicated to both output channels. The route replaces only the detector; it validates layout/complete frames before mutating audio or state and sanitizes non-finite/extreme key samples. It does not select Stadium hardware buses or claim product/model parity.",
        "verification": {
            "native": "`make -s test-optical-compressor` passes RMS detector response, active/silent external-key comparison, linked stereo gain, unchanged Block Input behavior, malformed-layout audio/state nonmutation, finite recovery, variable blocks, and zero process allocations.",
            "browser": "`make -s web-test-optical-compressor-sidechain` passes HeadlessChrome 151 with 48,000 frames of local prerecorded Guitar-TECHS stereo DI through the Dynamics picker and normal Play/capture path. It verifies ID 23, Block Input default, mono disable/fallback, exact L/R identity, active/silent Right-key Left RMS 0.0034890595/0.0057990099, 224 B effect state, unchanged 89,516,604 B full-chain memory in both modes, no new DSP buffer, and zero added frames. The two fixture buffers are created off the realtime path.",
            "windows": "`make -s test-windows-optical-compressor-sidechain` passes CLI parser defaults/values/rejections, shared Optical Compressor output, stereo-only runtime, and zero callback allocations. In the Linux-hosted portable WASAPI processor at 48 kHz stereo/128 frames, effect state is 232 B, processor size 6,928 B, and existing 512 B detector scratch is reused. Block Input/External Right p95 is 4.620/6.410 µs, or 0.17325/0.24038% of a 2.666667 ms budget; each has 0/16,000 deadline misses and callback allocations are zero.",
            "windows_cross_build": "`make -s windows-cross-build` passes the MinGW Windows core, WASAPI processor, live host, offline renderer, and configured benchmark build.",
            "full_suite": "`make -s test` runs 13 audio-fixture safety tests, six descriptor-manifest tests, browser startup, docs validation, and 175 CTests. 174/175 CTests passed; the only failure was the pre-existing portable WASAPI Poly Sustain callback deadline test (8/20,000 misses). A follow-up `make -s test-windows-host` had the same single CTest fail with 1/20,000 misses while host load averaged 26.86; the other five CTests passed. The focused Optical Compressor CTest passed in both runs.",
            "performance": "AMD Ryzen 9 5950X Release, 48 kHz stereo/128 frames (2.666667 ms deadline), 3,000 warm-up and 20,000 measured calls/profile. Block Input p50/p95/p99/p99.9/max is 0.149625/0.150375/0.150750/0.347625/1.071787%; External Right is 0.156000/0.156375/0.202913/0.367125/0.721875%. Both have 0/20,000 misses. These are processor callback-budget shares, not hardware DSP percentages or target-device guarantees.",
            "memory_latency": "Native effect state is 232 B and WASM effect state is 224 B. External routing adds no effect-owned state, DSP audio buffer, process allocation, or fixed latency. The browser chain is 89,516,604 B total in either mode and includes the already shared 32,768 B detector scratch; Windows reuses its already allocated 512 B scratch and its processor object is 6,928 B.",
            "documentation": "`brand/LINE6.md`, `FLAGSHIP_EFFECT_COMPARISON.md`, `EFFECTS_MATRIX.md`, `LATENCY_AND_QUALITY.md`, and `IMPLEMENTATION_CHECKLIST.md` record category scope, project-only routing, benchmark results, and remaining manual checks. `make -s test-docs`, `make -s research-verify`, JSON validation, and `git diff --check` pass.",
        },
        "remaining": [
            "The complete Stadium Sidechain selector, numeric ranges, model-specific behavior, external-source synchronization details, and hardware-bus mapping remain unpublished; installed firmware is unknown.",
            "The synchronized project stereo convention does not claim Stadium hardware routing, an Optical Compressor model, settings, DSP, or sound parity.",
            "FET Compressor ID 24 remains the next detector-route audit; Multiband Compressor ID 45 needs a separately validated per-band detector path. Peak Limiter ID 95 stays program-driven for output safety.",
            "Human listening, physical Windows playback, and sustained Android/Linux/Windows target-device timing remain manual.",
        ],
        "official_sources": [
            {
                "title": "Helix Stadium Effects manual",
                "url": EFFECTS_MANUAL,
                "revision": "Live selector shows v1.4 Rev D / v1.3 Rev B / v1.2; checked 2026-12-12. Shared Dynamics Sidechain defaults Off and excludes Feedbacker; examples are not a complete selector or model-specific routing table.",
            },
            {
                "title": "Helix Stadium 1.4 release notes",
                "url": FIRMWARE_NOTES,
                "revision": "Hardware v1.4.2 dated 2026-10-27; no Sidechain-specific entry. Installed device firmware is unknown.",
            },
        ],
        "official_source": {"urls": [EFFECTS_MANUAL, FIRMWARE_NOTES]},
        "source_urls": [EFFECTS_MANUAL, FIRMWARE_NOTES],
        "qualification": "Line 6 documentation supports only a category-level Dynamics Sidechain concept, default, exclusions, and example sources. It does not identify TabletFX's generic Optical-style Compressor as a Stadium model or specify this route's source mapping, detector parameters, DSP, latency, or sound. Block Input remains the project default; membership and active model counts are unchanged.",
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
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed; preserve and reconcile it")

    record = checkpoint(commit)
    previous = copy.deepcopy(state["current_checkpoint"])
    summary = {
        "name": NAME,
        "date": DATE,
        "category": "Dynamics",
        "picker_index": 23,
        "display_number": 24,
        "status": record["status"],
    }
    cursor = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "Line 6 Helix Stadium XL",
        "next_feature": NEXT_FEATURE,
        "qualification": "Verify detector signal semantics and source limits per effect. Preserve Block Input default, separate the synchronized project stereo convention from manufacturer hardware buses, measure CPU/memory/latency/allocations, and preserve independent expression-volume, footswitch-display, general-research, and manual-check queues.",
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
        raise ValueError("latest_audit does not match the published Optical checkpoint")
    if not state.get("completed_checkpoints") or state["completed_checkpoints"][0] != expected:
        raise ValueError("completed_checkpoints head does not match the published checkpoint")
    if not state.get("active_goal_checkpoints") or state["active_goal_checkpoints"][0] != expected:
        raise ValueError("active_goal_checkpoints head does not match the published checkpoint")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to Optical Compressor")
    if state.get("previous_checkpoint_commit") != commit:
        raise ValueError("previous_checkpoint_commit does not match implementation commit")
    if state.get("capability_audit_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("capability cursor did not advance to the FET audit")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    print(
        "Verified published Optical Compressor sidechain record; "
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
