#!/usr/bin/env python3
"""Record the verified Helix Stadium synth/reverb/looper source recheck."""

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
NAME = "Line 6 Helix Stadium XL synth, reverb, and looper source recheck"
PREVIOUS_NAME = "Line 6 Helix Stadium TAP-to-Phaser live browser regression"
EFFECTS_MANUAL = "https://manuals.line6.com/en/helix-stadium/live/effect-blocks"
LOOPER_MANUAL = "https://manuals.line6.com/en/helix-stadium/live/looper-block"
MODEL_CATALOGUE = "https://line6.com/helix-stadium-models/"
RELEASE_NOTES = "https://kb.line6.com/helix-stadium-1-4-release-notes"
DRONE_TUTORIAL = (
    "https://blog.line6.com/2026/08/17/"
    "perfect-practice-with-helix-stadium-part-2-creating-drones-and-harmony-beds/"
)
NEXT_FEATURE = (
    "Continue with the next independent, source-supported effect or control in "
    "the existing flagship checklist. Keep the Stadium 3 OSC Synth blocked on "
    "an exact parameter view or official per-model table; do not infer its "
    "behavior from FltPreset, the generators, or other Helix synths. Preserve "
    "the XR1, Fractal, expression-volume, footswitch-display, capability-audit, "
    "and 19-item general research queues."
)


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def checkpoint(documentation_commit: str) -> dict[str, object]:
    status = (
        f"Source-audit documentation commit {documentation_commit} is verified "
        "on upstream main. Current Line 6 manuals and release notes were "
        "rechecked, and `make -s test-docs` passes. No processor code, picker "
        "membership, or active model count changed. The exact 3 OSC Synth "
        "controls and behavior, installed firmware, physical Looper playback, "
        "and human listening remain unverified."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "Line 6 Helix Stadium Family and full Stadium Native model list; "
            "current device firmware is unknown."
        ),
        "feature": (
            "Recheck exact-source synth, reverb, and looper behavior and identify "
            "only source-backed gaps. No DSP or picker change."
        ),
        "category": "source audit",
        "documented_controls": (
            "The live Effects manual selector shows v1.4 Rev D / v1.3 Rev B / "
            "v1.2 and says a common-parameter table is used because individual "
            "effect parameters would require numerous pages. The v1.4 release "
            "notes name 3 OSC Synth FltPreset only in a bug note saying it could "
            "lock to value 4. The manual does not define that parameter. The "
            "current Looper page lists the three looper models, control roles, "
            "capacities, and preset-continuity rule."
        ),
        "project_controls": (
            "Existing categorized generators and reverb/looper controls remain "
            "project-authored role coverage. No new processor, picker row, or "
            "active model membership is justified by the checked sources."
        ),
        "verification": {
            "sources": (
                "On 2026-12-13, checked the live Effects manual selector, current "
                "model catalogue, v1.4 release notes, August 17, 2026 3 Note "
                "Generator tutorial, and live Looper manual. Manual revisions, "
                "release versions, and installed hardware firmware are kept "
                "separate."
            ),
            "synth": (
                "The catalogue lists 3 OSC Synth as Stereo, a Line 6 Original "
                "first appearing in v1.0. Only 3 Note Generator and 4 OSC "
                "Generator are footnoted as free-running without an instrument "
                "and off by default. The tutorial demonstrates 3 Note Generator "
                "only. FltPreset's meaning, options, range, default, input-note "
                "behavior, DSP, and latency remain unknown."
            ),
            "reverb_and_looper": (
                "The Effects manual provides shared reverb roles, not per-model "
                "control tables. The Looper manual documents one block per "
                "preset, capacities, volatility, cross-preset continuity, and "
                "control names; the catalogue says Looper models function only "
                "on Stadium Family hardware. Existing project documentation "
                "already records the control-role coverage and project choices."
            ),
            "documentation": (
                "brand/LINE6.md, FLAGSHIP_EFFECT_COMPARISON.md, and "
                "IMPLEMENTATION_CHECKLIST.md record the recheck and preserve "
                "the unresolved source and device questions. `make -s test-docs` "
                "validates the Markdown source references and checklist."
            ),
        },
        "remaining": [
            "Exact 3 OSC Synth controls, valid FltPreset choices/default, tracking, polyphony, DSP, and latency require an exact parameter view or a new official per-model table.",
            "Installed Stadium hardware/Native firmware, physical Looper behavior, human listening, and target-device timing remain unverified or manual.",
            "No Stadium settings, algorithm, DSP, latency, or sound parity is claimed for project-authored effects.",
        ],
        "official_sources": [
            {
                "title": "Helix Stadium Effects manual",
                "url": EFFECTS_MANUAL,
                "revision": (
                    "Live selector shows v1.4 Rev D / v1.3 Rev B / v1.2; "
                    "checked 2026-12-13. The common table is not a model-specific "
                    "parameter table and directs parameter inspection to Home > Edit."
                ),
            },
            {
                "title": "Helix Stadium model catalogue",
                "url": MODEL_CATALOGUE,
                "revision": (
                    "Current catalogue checked 2026-12-13. Lists 3 OSC Synth, "
                    "3 Note Generator, 4 OSC Generator, and says Loopers function "
                    "only on Stadium Family devices."
                ),
            },
            {
                "title": "Helix Stadium 1.4 Release Notes",
                "url": RELEASE_NOTES,
                "revision": (
                    "Checked 2026-12-13. Lists hardware v1.4.2 (2026-10-27), "
                    "hardware v1.4.1 (2026-10-20), and Native v1.4.1 "
                    "(2026-10-29); its v1.4 bug notes mention 3 OSC Synth "
                    "FltPreset could lock to value 4. This is not a parameter "
                    "specification or installed-firmware evidence."
                ),
            },
            {
                "title": "Helix Stadium Looper manual",
                "url": LOOPER_MANUAL,
                "revision": (
                    "Live selector shows v1.4 Rev D / v1.3 Rev B / v1.2; "
                    "checked 2026-12-13. Documents model capacities, control "
                    "roles, volatile loops, and same-type/mode/path continuity."
                ),
            },
            {
                "title": "Perfect Practice with Helix Stadium Part 2",
                "url": DRONE_TUTORIAL,
                "revision": (
                    "Official Line 6 tutorial dated 2026-08-17; demonstrates "
                    "3 Note Generator, not 3 OSC Synth, and is not a complete "
                    "parameter table."
                ),
            },
        ],
        "official_source": {
            "urls": [
                EFFECTS_MANUAL,
                LOOPER_MANUAL,
                MODEL_CATALOGUE,
                RELEASE_NOTES,
                DRONE_TUTORIAL,
            ]
        },
        "source_urls": [
            EFFECTS_MANUAL,
            LOOPER_MANUAL,
            MODEL_CATALOGUE,
            RELEASE_NOTES,
            DRONE_TUTORIAL,
        ],
        "qualification": (
            "The source recheck found no new processor behavior that can be "
            "implemented without guessing. FltPreset is only a parameter name "
            "and value-4 lock bug. Generator roles do not establish 3 OSC Synth "
            "input behavior. Common reverb controls and Looper capacities do "
            "not establish exact algorithm settings or parity. Manual revision "
            "does not establish firmware installed on any device."
        ),
        "status": status,
    }


def build_updated_state(state: dict[str, object], documentation_commit: str) -> dict[str, object]:
    current = state.get("current_checkpoint", {})
    if not isinstance(current, dict) or current.get("name") != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed; inspect research-state.json")
    if any(item.get("name") == NAME for item in state.get("completed_checkpoints", [])):
        raise ValueError("the source-audit checkpoint already exists in completed_checkpoints")
    if any(item.get("name") == NAME for item in state.get("active_goal_checkpoints", [])):
        raise ValueError("the source-audit checkpoint already exists in active_goal_checkpoints")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")

    result = copy.deepcopy(state)
    record = checkpoint(documentation_commit)
    previous = copy.deepcopy(result["current_checkpoint"])
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": "source audit",
        "status": record["status"],
    }
    result["previous_checkpoint_commit"] = documentation_commit
    result["latest_audit"] = record
    result["completed_checkpoints"].insert(0, copy.deepcopy(record))
    result["active_goal_checkpoints"].insert(0, copy.deepcopy(record))
    cursor = result.get("continuation_cursor", {})
    cursor["next_device"] = "Independent flagship effects queue"
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] = (
        "The current Stadium synth/reverb/looper source recheck is complete. "
        "No new source-backed processor change was identified. Exact 3 OSC "
        "Synth controls and device behavior remain unknown; resume with the "
        "next independent source-supported flagship gap, preserving all "
        "separate research and capability cursors."
    )
    result["continuation_cursor"] = cursor
    return result


def require_published(commit: str) -> None:
    for reference in ("HEAD", "origin/main"):
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", commit, reference], cwd=ROOT
        )
        if result.returncode != 0:
            raise ValueError(f"documentation commit is not an ancestor of {reference}")


def require_documentation_committed() -> None:
    paths = [
        "brand/LINE6.md",
        "FLAGSHIP_EFFECT_COMPARISON.md",
        "IMPLEMENTATION_CHECKLIST.md",
    ]
    result = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", *paths], cwd=ROOT)
    if result.returncode == 1:
        raise ValueError("source-audit documentation has uncommitted changes")
    if result.returncode != 0:
        raise RuntimeError("could not verify source-audit documentation status")


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify(documentation_commit: str) -> None:
    require_published(documentation_commit)
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    expected = checkpoint(documentation_commit)
    if state.get("latest_audit") != expected:
        raise ValueError("latest_audit does not match the published Stadium source audit")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not state.get(key) or state[key][0] != expected:
            raise ValueError(f"{key} head does not match the Stadium source audit")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to the Stadium source audit")
    if state.get("previous_checkpoint_commit") != documentation_commit:
        raise ValueError("previous_checkpoint_commit does not match the docs commit")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("the independent flagship continuation cursor changed")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    if len(state.get("completed_checkpoints", [])) != 227:
        raise ValueError("completed checkpoint count changed unexpectedly")
    if len(state.get("active_goal_checkpoints", [])) != 106:
        raise ValueError("active goal checkpoint count changed unexpectedly")
    print(
        "Verified published Stadium source audit; "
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
    if already_recorded:
        documentation_commit = current.get("previous_checkpoint_commit")
        if not isinstance(documentation_commit, str):
            raise ValueError("published documentation commit is missing from the ledger")
        if args.action == "verify":
            verify(documentation_commit)
        else:
            verify(documentation_commit)
            print("Research ledger was already up to date.")
        return 0

    if args.action == "verify":
        raise ValueError("source-audit checkpoint has not been applied")
    require_documentation_committed()
    documentation_commit = git_text("rev-parse", "HEAD")
    require_published(documentation_commit)
    updated = build_updated_state(current, documentation_commit)
    if args.action == "plan":
        print(f"documentation commit: {documentation_commit}")
        print(
            "will update research-state.json "
            f"({len(current['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])} completed; "
            f"{len(current['active_goal_checkpoints'])} -> "
            f"{len(updated['active_goal_checkpoints'])} active)"
        )
        print(f"will preserve independent research queue: {len(updated['next_research'])} items")
        print(f"next feature: {updated['continuation_cursor']['next_feature']}")
    else:
        write_atomic(path, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Updated research-state.json for published docs commit {documentation_commit}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
