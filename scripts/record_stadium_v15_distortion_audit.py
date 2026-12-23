#!/usr/bin/env python3
"""Record the verified Helix Stadium v1.5 distortion source audit."""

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
NAME = "Line 6 Helix Stadium v1.5 Reel Distorted and Brit Viceroy source audit"
PREVIOUS_NAME = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
NEXT_FEATURE = (
    "Implement and validate a distinct project-authored Reel Distorted role "
    "coverage stage, then decide separately whether Brit Viceroy warrants "
    "another distinct stage. Keep project settings and DSP claims separate "
    "from Line 6, Cartographer, Marshall, and Guv'nor sources. Preserve all "
    "independent research queues."
)
SOURCE_URLS = [
    "https://line6.jp/news/1300/",
    "https://manuals.line6.com/en/helix-stadium/v1.5/the-blocks",
    "https://manuals.line6.com/en/helix-stadium/v1.5/effect-blocks",
]


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def checkpoint(documentation_commit: str) -> dict[str, object]:
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "Helix Stadium XL/Stadium and Stadium Native. v1.5 release notes "
            "were published 2026-12-18 and say v1.5 released 2026-12-15; "
            "installed hardware or Native firmware is unknown."
        ),
        "feature": (
            "Recheck the two Stadium v1.5 Distortion additions, record their "
            "documented control roles and source limits, and reconcile the "
            "categorized picker count. No DSP was added in this audit."
        ),
        "category": "source audit",
        "source_revision": {
            "release_notes": "Helix Stadium v1.5; release 2026-12-15, notes published 2026-12-18",
            "blocks_manual": "Helix Stadium Blocks manual v1.5",
            "effects_manual": "Helix Stadium Effects manual v1.5",
            "installed_firmware": "Unknown",
        },
        "documented_controls": (
            "Reel Distorted is described as Line 6 original tape-machine "
            "saturation/distortion based on the drive circuit of Ben Adrian "
            "Cartographer Retro Reel Modulation. Its controls are Saturation, "
            "Tape Speed, Texture, Low Cut, High Cut, and Level. Brit Viceroy "
            "is based on Marshall The Guv'nor; its controls are Gain, Diodes, "
            "Bass, Mid, Treble, Volume, and Level. Neither model has numeric "
            "bounds/defaults, exact transfer curves or topology, DSP cost, or "
            "latency documented in the checked pages."
        ),
        "project_controls": (
            "No project DSP or picker row was added by this source audit. "
            "The browser picker currently contains 164 contiguous rows, "
            "stable IDs 0-163; Dattorro Reverb is 162 and Three-Band Drive is "
            "163. Reel Distorted and Brit Viceroy are not current entries."
        ),
        "verification": {
            "sources": (
                "Read the official v1.5 release notes and the live v1.5 Blocks "
                "and Effects manuals. The release notes identify the two new "
                "Distortion models and their control descriptions. The Blocks "
                "manual says Stadium XL and Stadium use identical effect blocks."
            ),
            "documentation": (
                "brand/LINE6.md, FLAGSHIP_EFFECT_COMPARISON.md, "
                "EFFECTS_MATRIX.md, and IMPLEMENTATION_CHECKLIST.md record "
                "the source roles, unavailable specifications, and corrected "
                "164-row picker count."
            ),
            "automated_checks": (
                "make -s test-docs, this updater's unit tests, `jq empty "
                "research-state.json`, and `git diff --check` pass."
            ),
        },
        "official_sources": [
            {
                "title": "Helix Stadium v1.5 release notes",
                "url": SOURCE_URLS[0],
                "revision": (
                    "Published 2026-12-18; states v1.5 was released 2026-12-15 "
                    "for Stadium XL, Stadium Floor, and Stadium Native."
                ),
            },
            {
                "title": "Helix Stadium Blocks manual v1.5",
                "url": SOURCE_URLS[1],
                "revision": (
                    "Live v1.5 page; states all Amp, Cab, and Effect blocks "
                    "are identical between Stadium XL and Stadium."
                ),
            },
            {
                "title": "Helix Stadium Effects manual v1.5",
                "url": SOURCE_URLS[2],
                "revision": "Live v1.5 page; provides effect-category context.",
            },
        ],
        "source_urls": SOURCE_URLS,
        "remaining": [
            "No numeric bounds/defaults, exact topology or transfer curve, DSP cost, or latency are published for Reel Distorted or Brit Viceroy.",
            "Implement and measure Reel Distorted project-authored coverage separately; review Brit Viceroy as a distinct gap rather than inferring it from an existing effect name.",
            "Installed device/Native firmware, physical playback, and human listening remain unverified or manual.",
        ],
        "qualification": (
            "This is a source audit, not an implementation or parity claim. "
            "Project-authored control ranges, DSP, circuit behavior, latency, "
            "and sound must not be attributed to Line 6, Ben Adrian/Cartographer, "
            "Marshall, or The Guv'nor. The active picker inventory has 164 rows; "
            "the older 162-row statement was stale."
        ),
        "implementation_commit": documentation_commit,
        "status": (
            f"Source-audit documentation commit {documentation_commit} is "
            "published on upstream main. The exact v1.5 model/control roles, "
            "unknown specifications, and current 164-row picker count are "
            "recorded. No DSP was added; Reel Distorted implementation and "
            "Brit Viceroy review remain open."
        ),
    }


def build_updated_state(
    state: dict[str, object], documentation_commit: str
) -> dict[str, object]:
    current = state.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed; inspect research-state.json")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        items = state.get(key)
        if not isinstance(items, list):
            raise ValueError(f"{key} is missing or not an array")
        if any(isinstance(item, dict) and item.get("name") == NAME for item in items):
            raise ValueError(f"the Stadium v1.5 audit already exists in {key}")
    next_research = state.get("next_research")
    if not isinstance(next_research, list) or len(next_research) != 19:
        raise ValueError("the independent 19-item research queue changed")

    result = copy.deepcopy(state)
    record = checkpoint(documentation_commit)
    result["updated"] = DATE
    result["previous_checkpoint"] = copy.deepcopy(current)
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
    cursor = copy.deepcopy(result.get("continuation_cursor", {}))
    cursor["next_device"] = "Line 6 Helix Stadium XL"
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] = (
        "The v1.5 Reel Distorted and Brit Viceroy source audit is recorded. "
        "Continue with the distinct project-authored Reel Distorted candidate, "
        "then review Brit Viceroy separately. Preserve all independent "
        "research and capability cursors and the 19-item general queue."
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
        "EFFECTS_MATRIX.md",
        "IMPLEMENTATION_CHECKLIST.md",
    ]
    result = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", *paths], cwd=ROOT)
    if result.returncode == 1:
        raise ValueError("Stadium v1.5 source-audit documentation is uncommitted")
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


def plan() -> None:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    build_updated_state(state, "DOCUMENTATION_COMMIT_PENDING")
    require_documentation_committed()
    print(
        "PASS plan: documentation committed; current checkpoint matches; "
        f"completed={len(state['completed_checkpoints'])}; "
        f"active={len(state['active_goal_checkpoints'])}; "
        f"independent_queue={len(state['next_research'])}; no files changed"
    )


def apply(documentation_commit: str) -> None:
    require_published(documentation_commit)
    require_documentation_committed()
    path = ROOT / "research-state.json"
    state = json.loads(path.read_text(encoding="utf-8"))
    updated = build_updated_state(state, documentation_commit)
    write_atomic(path, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
    print(
        "APPLIED: "+NAME+f"; documentation_commit={documentation_commit}; "
        f"completed={len(updated['completed_checkpoints'])}; "
        f"active={len(updated['active_goal_checkpoints'])}; "
        f"independent_queue={len(updated['next_research'])}"
    )


def verify(documentation_commit: str) -> None:
    require_published(documentation_commit)
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    expected = checkpoint(documentation_commit)
    if state.get("latest_audit") != expected:
        raise ValueError("latest_audit does not match the published v1.5 source audit")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not state.get(key) or state[key][0] != expected:
            raise ValueError(f"{key} head does not match the v1.5 source audit")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not point to the v1.5 source audit")
    if state.get("previous_checkpoint_commit") != documentation_commit:
        raise ValueError("previous_checkpoint_commit does not match source docs commit")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("the independent flagship continuation cursor changed")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    print(
        "PASS verify: v1.5 source audit is published; "
        f"completed={len(state['completed_checkpoints'])}; "
        f"active={len(state['active_goal_checkpoints'])}; "
        "19 independent research items preserved"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    parser.add_argument("--documentation-commit")
    arguments = parser.parse_args()
    if arguments.mode == "plan":
        plan()
        return
    if not arguments.documentation_commit:
        parser.error("--documentation-commit is required for apply and verify")
    if arguments.mode == "apply":
        apply(arguments.documentation_commit)
    else:
        verify(arguments.documentation_commit)


if __name__ == "__main__":
    main()
