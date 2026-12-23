#!/usr/bin/env python3
"""Record the published project-authored Reel Distorted checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-12-24"
NAME = "Project-authored Reel Distorted role coverage"
PREVIOUS_NAME = "Line 6 Helix Stadium v1.5 Reel Distorted and Brit Viceroy source audit"
NEXT_FEATURE = (
    "Review Brit Viceroy separately for a useful source-supported, "
    "project-authored role implementation. Preserve its Guv'nor distinction, "
    "all independent research queues, and manual/device limitations."
)
SOURCE_URLS = [
    "https://line6.jp/news/1300/",
    "https://manuals.line6.com/en/helix-stadium/v1.5/the-blocks",
    "https://manuals.line6.com/en/helix-stadium/v1.5/effect-blocks",
]


def checkpoint(implementation_commit: str) -> dict[str, object]:
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "Project-authored role coverage for the Line 6 Helix Stadium v1.5 "
            "Reel Distorted control names. No Line 6 or Cartographer hardware "
            "was used; installed firmware remains unknown."
        ),
        "feature": (
            "Add a separate low-latency tape-colour drive role with project-owned "
            "defaults and ranges. Do not reproduce or claim vendor DSP, circuit, "
            "parameter transfer, latency, or sound parity."
        ),
        "category": "Drive & fuzz / project-authored tape-colour drive",
        "target_effect": {
            "stable_id": "reel-distorted-project-authored",
            "picker_id": 164,
            "display_number": 165,
            "category": "Drive & fuzz",
        },
        "source_revision": {
            "release_notes": "Helix Stadium v1.5; released 2026-12-15, notes published 2026-12-18",
            "blocks_manual": "Helix Stadium Blocks manual v1.5",
            "effects_manual": "Helix Stadium Effects manual v1.5",
            "installed_firmware": "Unknown",
            "numeric_vendor_ranges_and_defaults": "Not published in the checked sources",
        },
        "documented_controls": (
            "The v1.5 source audit records Saturation, Tape Speed, Texture, "
            "Low Cut, High Cut, and Level. It does not publish their numeric "
            "ranges/defaults, exact transfer curves/topology, DSP cost, or latency."
        ),
        "project_controls": (
            "Project defaults: Saturation 0.24, Tape Speed 0.55, Texture 0.40, "
            "Low Cut 0 Hz, High Cut 0%, Level 0 dB; picker row is disabled by "
            "default. Project ranges: first three and High Cut 0–100%, Low Cut "
            "0–300 Hz, Level −24…+12 dB. The rational soft clipper and fixed "
            "one-pole filters are separate project-authored role coverage, not "
            "Helix Stadium or Cartographer parity."
        ),
        "verification": {
            "native_and_portable_windows": (
                "make -s test-reel-distorted test-windows-reel-distorted passes "
                "1/1 each on local Guitar-TECHS stereo DI; finite audible output, "
                "parameter bounds/defaults, fixed memory, and zero processing "
                "allocations are covered."
            ),
            "browser_and_switching": (
                "HeadlessChrome 151 local 48 kHz stereo DI capture verifies the "
                "disabled default, six controls, parameter response, scheduled "
                "on/off boundaries, continuing audio, stable Worklet, and stable "
                "144 B effect state. Focused boundary max step is 0.0178723 "
                "against 0.0255900 allowed; cached generic switch continuity also passes."
            ),
            "windows_build": (
                "MinGW cross-build succeeds for all 169 targets, including Reel "
                "Distorted, the portable WASAPI test, benchmark, and live host. "
                "Physical Windows audio-device audition remains manual."
            ),
            "memory_latency_and_cpu": (
                "Native state is 152 B; active WASM state 144 B; fixed latency "
                "0 frames; no callback allocations. Three serial Ryzen 9 5950X "
                "Release runs at 48 kHz stereo/128 frames (2,000 warm-up and "
                "20,000 measured callbacks each) report median p95 CPU of "
                "0.084750% default, 0.055875% neutral, and 0.109500% maximum "
                "project controls, with zero deadline misses in all profiles."
            ),
            "repository": (
                "make -s test-effect-descriptor-manifest passes 6/6; "
                "make -s test-docs effect-descriptor-manifest-verify passes "
                "(325 source requirements / 354 tracked rows; 13 native "
                "descriptors match the browser manifest); git diff --check passes."
            ),
        },
        "official_sources": [
            {
                "title": "Helix Stadium v1.5 release notes",
                "url": SOURCE_URLS[0],
                "revision": "Published 2026-12-18; states v1.5 was released 2026-12-15.",
            },
            {
                "title": "Helix Stadium Blocks manual v1.5",
                "url": SOURCE_URLS[1],
                "revision": "Live v1.5 page; documents Stadium XL/Stadium block identity.",
            },
            {
                "title": "Helix Stadium Effects manual v1.5",
                "url": SOURCE_URLS[2],
                "revision": "Live v1.5 page; control-role source context only.",
            },
        ],
        "source_urls": SOURCE_URLS,
        "remaining": [
            "Brit Viceroy still needs a separate decision on whether distinct project-authored coverage is useful.",
            "Human listening, physical processor comparison, installed-firmware applicability, and sustained target-device timing remain manual or unknown.",
            "The desktop callback benchmark is not browser/device CPU or vendor DSP utilization.",
        ],
        "qualification": (
            "Project-owned ranges, defaults, DSP, state size, CPU, latency, "
            "circuit behavior, and sound are not Line 6 or Cartographer claims. "
            "This effect is distinct from Tape Echo and does not establish "
            "Reel Distorted emulation."
        ),
        "implementation_commit": implementation_commit,
        "status": (
            f"Project-authored Reel Distorted is published as {implementation_commit} "
            "on upstream main. Native, browser/WASM, portable WASAPI, MinGW, "
            "switch-continuity, docs, manifest, memory, and desktop callback "
            "checks pass. Brit Viceroy and human/device validation remain open."
        ),
    }


def build_updated_state(
    state: dict[str, object], implementation_commit: str
) -> dict[str, object]:
    current = state.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed; inspect research-state.json")
    latest = state.get("latest_audit")
    if not isinstance(latest, dict) or latest.get("name") != PREVIOUS_NAME:
        raise ValueError("latest audit changed; inspect research-state.json")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        items = state.get(key)
        if not isinstance(items, list):
            raise ValueError(f"{key} is missing or not an array")
        if any(isinstance(item, dict) and item.get("name") == NAME for item in items):
            raise ValueError(f"the Reel Distorted checkpoint already exists in {key}")
    next_research = state.get("next_research")
    if not isinstance(next_research, list) or len(next_research) != 19:
        raise ValueError("the independent 19-item research queue changed")

    result = copy.deepcopy(state)
    record = checkpoint(implementation_commit)
    result["updated"] = DATE
    result["previous_checkpoint"] = copy.deepcopy(current)
    result["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": record["category"],
        "status": record["status"],
    }
    result["previous_checkpoint_commit"] = implementation_commit
    result["latest_audit"] = copy.deepcopy(record)
    result["completed_checkpoints"].insert(0, copy.deepcopy(record))
    result["active_goal_checkpoints"].insert(0, copy.deepcopy(record))
    cursor = copy.deepcopy(result.get("continuation_cursor", {}))
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] = (
        "Reel Distorted role coverage is published and automated-verified. "
        "Review Brit Viceroy separately, then continue all independent "
        "research and capability queues; only human/device checks remain "
        "for this effect."
    )
    result["continuation_cursor"] = cursor
    return result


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


def plan() -> None:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    build_updated_state(state, "IMPLEMENTATION_COMMIT_PENDING")
    print(
        "PASS plan: source-audit checkpoint matches; "
        f"completed={len(state['completed_checkpoints'])}; "
        f"active={len(state['active_goal_checkpoints'])}; "
        f"independent_queue={len(state['next_research'])}; no files changed"
    )


def apply(implementation_commit: str) -> None:
    require_published(implementation_commit)
    path = ROOT / "research-state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    updated = build_updated_state(state, implementation_commit)
    write_atomic(path, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
    print(
        f"APPLIED: {NAME}; implementation_commit={implementation_commit}; "
        f"completed={len(updated['completed_checkpoints'])}; "
        f"active={len(updated['active_goal_checkpoints'])}; "
        f"independent_queue={len(updated['next_research'])}"
    )


def verify(implementation_commit: str) -> None:
    require_published(implementation_commit)
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    expected = checkpoint(implementation_commit)
    if state.get("latest_audit") != expected:
        raise ValueError("latest_audit does not match the published Reel Distorted checkpoint")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not state.get(key) or state[key][0] != expected:
            raise ValueError(f"{key} head does not match the Reel Distorted checkpoint")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to Reel Distorted")
    if state.get("previous_checkpoint_commit") != implementation_commit:
        raise ValueError("previous_checkpoint_commit does not match the implementation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("the Brit Viceroy continuation cursor changed")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    print(
        "PASS verify: Reel Distorted checkpoint is published; "
        f"completed={len(state['completed_checkpoints'])}; "
        f"active={len(state['active_goal_checkpoints'])}; "
        "19 independent research items preserved"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    parser.add_argument("--implementation-commit")
    arguments = parser.parse_args()
    if arguments.mode == "plan":
        plan()
        return
    if not arguments.implementation_commit:
        parser.error("--implementation-commit is required for apply and verify")
    if arguments.mode == "apply":
        apply(arguments.implementation_commit)
    else:
        verify(arguments.implementation_commit)


if __name__ == "__main__":
    main()
