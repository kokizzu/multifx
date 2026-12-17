#!/usr/bin/env python3
"""Record the published Windows preset choice-editor checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-17"
NAME = "ToneGrid source adoption — Windows preset choice editing"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_BASE = (
    "https://github.com/gbenselum/tonegrid-source/blob/" f"{TONEGRID_REVISION}"
)
SOURCE_URLS = [
    f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
    f"{SOURCE_BASE}/README.md",
    f"{SOURCE_BASE}/LICENSING.md",
    f"{SOURCE_BASE}/Source/Effects/AutoWah/AutoWahProcessor.h",
]
IMPLEMENTATION_PATHS = {
    "apps/windows_preset_host.cpp",
    "apps/windows_preset_host_support.hpp",
    "scripts/test_windows_preset_host.py",
    "tests/test_windows_preset_host_support.cpp",
}


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    status = (
        f"Implementation commit {commit} is published and verified on upstream main. "
        "Windows preset-host support tests pass 7/7 for all Envelope Wah numeric "
        "ranges, its nine project voice choices and direction/filter choices, plus "
        "Dattorro and Graphic EQ choices; invalid values are rejected. The native "
        "preset graph runtime passes on local prerecorded Guitar-TECHS DI, and the "
        "MinGW build and Wine CLI smoke pass. This control change adds 0% DSP callback "
        "work, 0 B processor/audio-buffer state, and zero algorithmic latency; edits "
        "use the existing 256-frame graph transition. Physical Windows playback and "
        "human listening remain manual."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            f"ToneGrid public source snapshot {TONEGRID_REVISION}; local prerecorded "
            "Guitar-TECHS stereo DI is the native graph test fixture."
        ),
        "feature": (
            "Expose supported versioned-preset choice parameters and the existing "
            "Envelope Wah numeric controls in the Windows preset host."
        ),
        "category": "preset editing and host integration",
        "documented_controls": (
            "The pinned ToneGrid source includes the Auto Wah and its eight named "
            "voicings. This change exposes the independently implemented native "
            "graph runtime's typed choices and numeric ranges; it does not copy "
            "ToneGrid DSP or claim sound parity."
        ),
        "project_controls": (
            "The Windows host edits eight existing Envelope Wah numeric fields, "
            "its nine project choices including Custom, direction and filter mode, "
            "Dattorro mode, and Graphic EQ layout/bandwidth/outer-band modes. The "
            "editor lists only values accepted by the native graph runtime, rejects "
            "invalid inputs before mutation, and prepares accepted edits through "
            "the existing 256-frame graph handoff."
        ),
        "verification": {
            "host_support": (
                "`make -s test-windows-preset-host-support` passes 7/7. Tests verify "
                "all eight Envelope Wah ranges, every supported Dattorro/Wah/Graphic "
                "EQ choice list, inclusive numeric bounds, non-finite rejection, "
                "unsupported choices, and effect scoping."
            ),
            "local_guitar_graph": (
                "`make -s test-preset-graph-runtime` passes on the local prerecorded "
                "Guitar-TECHS stereo DI, including the prepared 256-frame Envelope "
                "Wah scene transition, audible finite output, zero callback "
                "allocations, and deferred graph reclamation."
            ),
            "windows": (
                "`make -s test-windows-preset-host` passes the MinGW host build and "
                "Wine CLI smoke. Wine validates help text and guarded input paths; "
                "it does not exercise physical WASAPI playback or an interactive "
                "audio session."
            ),
            "performance_and_audio_path": (
                "No effect algorithm or callback code changes. The editor adds 0% "
                "DSP callback work, 0 B processor or audio-buffer state, no fixed "
                "latency, and no PCM/device-format conversion. It uses the existing "
                "off-callback graph preparation and 256-frame handoff. The existing "
                "640 B Envelope Wah processor benchmark reports named-voice p95 "
                "0.12716–0.15338% and Custom p95 0.15675% of the 2.667 ms budget; "
                "those are processor-only desktop measurements, not Windows or "
                "target-device guarantees."
            ),
            "documentation": (
                "README.md and LATENCY_AND_QUALITY.md describe the supported "
                "Windows choice editor and its unchanged DSP/memory/latency costs. "
                "`make -s test-docs` passes 326/354 and `git diff --check` passes."
            ),
        },
        "remaining": [
            "Manually test physical Windows WASAPI playback and listen to edited Wah, Dattorro, and Graphic EQ presets.",
            "Complete general native/browser/Android/Linux preset graph editing, persistence, and host parity; this Windows editor remains constrained to graph-runtime supported stages and values.",
        ],
        "official_sources": {"urls": SOURCE_URLS},
        "source_urls": SOURCE_URLS,
        "qualification": (
            "ToneGrid original application source is AGPL-3.0-only and third-party "
            "content keeps its separate terms. No ToneGrid code, captures, IRs, or "
            "assets are copied. The named Wah voice bank is an independent project "
            "implementation; this editor change adds no DSP algorithm or vendor parity claim."
        ),
        "implementation_commit": commit,
        "status": status,
    }


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source roadmap")
    return matches[0]


def validate_independent_state(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = state.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before applying")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    if not isinstance(roadmap(state).get("verification"), dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")


def require_published_implementation(commit: str) -> None:
    checkpoint(commit)
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    changed = set(git("show", "--format=", "--name-only", commit).splitlines())
    if not IMPLEMENTATION_PATHS.issubset(changed):
        raise ValueError("published implementation commit is missing required paths")
    if any(path.startswith(".github/workflows/") for path in changed):
        raise ValueError("implementation commit unexpectedly changes a workflow")


def has_record(state: dict[str, object], commit: str) -> bool:
    expected = checkpoint(commit)
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate Windows preset-choice checkpoints found")
    if not matches:
        return False
    verification = roadmap(state)["verification"]
    if (
        matches[0] != expected
        or verification.get("windows_preset_choice_editing") != expected["status"]
    ):
        raise ValueError("Windows preset-choice research checkpoint is incomplete")
    return True


def build_updated_state(
    source: dict[str, object], commit: str
) -> dict[str, object]:
    validate_independent_state(source)
    if has_record(source, commit):
        return copy.deepcopy(source)
    result = copy.deepcopy(source)
    updated_roadmap = roadmap(result)
    verification = updated_roadmap["verification"]
    if "windows_preset_choice_editing" in verification:
        raise ValueError("Windows preset-choice verification already exists")
    record = checkpoint(commit)
    verification["windows_preset_choice_editing"] = record["status"]
    records(result).insert(0, record)
    result["updated"] = DATE
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="\n",
        dir=path.parent,
        prefix=f".{path.name}-",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    parser.add_argument("implementation_commit")
    args = parser.parse_args()
    require_published_implementation(args.implementation_commit)
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if args.action == "verify":
        if not has_record(state, args.implementation_commit):
            raise ValueError("published Windows preset-choice checkpoint is not applied")
        print(
            "Verified published Windows preset-choice checkpoint; "
            f"completed={len(records(state))}, queue={len(state['next_research'])}, "
            "independent cursors preserved."
        )
        return 0
    updated = build_updated_state(state, args.implementation_commit)
    if updated == state:
        print("Windows preset-choice checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {args.implementation_commit}")
        print(f"will append one record ({len(records(state))} -> {len(records(updated))})")
        print("will update only the Windows preset-choice verification")
        print("will preserve the Fractal checkpoint, both cursors, and the 19-item queue")
        return 0
    write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
    print("Applied guarded Windows preset-choice ledger; run verify before commit.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Windows preset-choice checkpoint failed: {error}")
        raise SystemExit(1)
