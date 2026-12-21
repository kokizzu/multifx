#!/usr/bin/env python3
"""Record published Windows offline typed preset parameter editing."""

from __future__ import annotations

import argparse
import copy
import json
import re
import subprocess

from record_tonegrid_linux_parameter_edit_checkpoint import (
    STATE_PATH,
    TONEGRID_MAIN,
    TONEGRID_TREE,
    validate_state,
)
from record_tonegrid_nam_cli_provenance_checkpoint import (
    require_published,
    write_atomic,
)


DATE = "2026-12-22"
NAME = "ToneGrid source adoption — Windows typed preset parameter Save As"
COMMIT = "9971669204e0552ebc29781b124eff86146c56cc"
DOC_COMMIT = "904a784f72f3696e03550c02fddc6dced3f278ec"


def checkpoint(commit: str = COMMIT) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or commit != COMMIT:
        raise ValueError("implementation commit does not match the reviewed Windows editor")
    return {
        "name": NAME,
        "date": DATE,
        "category": "Windows offline typed preset parameter editing",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "verified_at": DATE,
        },
        "feature": (
            "Add an offline Windows preset-host control path for editing existing "
            "typed base-stage values and scene-local parameter overrides."
        ),
        "project_controls": {
            "base_and_scene": (
                "--set-stage-parameter STAGE-ID PARAMETER-ID VALUE edits an existing "
                "base parameter; --set-scene-parameter SCENE-ID STAGE-ID PARAMETER-ID "
                "VALUE edits an existing scene override. The stored parameter type "
                "selects numeric, boolean, or choice parsing. Asset, integer, and "
                "string values are not editable through this route."
            ),
            "validation_and_save": (
                "Exactly one source preset and an explicit --save-as destination are "
                "required. The candidate is validated by preparing each affected "
                "base/scene graph at 48 kHz with a 512-frame maximum before writing. "
                "The destination must be beside the source so relative assets remain "
                "valid; invalid edits and existing destinations are rejected without "
                "overwriting the source."
            ),
            "audio_boundary": (
                "The command runs offline before WASAPI starts and never calls an "
                "audio callback. It adds 0% callback DSP, no audio-buffer state, no "
                "endpoint or inter-effect conversion, and no live switch latency. "
                "The existing prepared sample-counted graph transition is unchanged."
            ),
            "resources": (
                "A temporary prepared graph is created off callback for each affected "
                "base/scene validation and released before the next graph. Temporary "
                "graph memory and control-path CPU/RSS were not measured."
            ),
        },
        "verification": {
            "windows_cross_build": (
                "make -s windows-cross-build passes for the updated Windows preset "
                "host and shared graph runtime."
            ),
            "windows_wine": (
                "make -s test-windows-preset-host passes the full MinGW/Wine CLI "
                "smoke suite. New cases cover numeric base and scene edits, a choice "
                "base edit, a boolean scene edit, exact source-byte preservation, "
                "mandatory explicit Save As, and out-of-range rejection without "
                "creating a destination."
            ),
            "documentation": (
                f"README.md and IMPLEMENTATION_CHECKLIST.md are updated in {DOC_COMMIT}; "
                "make -s test-docs verifies 325 source requirements / 354 tracked rows, "
                "and git diff --check passes."
            ),
            "publication": (
                f"Implementation {commit} and documentation {DOC_COMMIT} are on "
                "origin/main; fresh fetches confirm zero ahead and zero behind."
            ),
        },
        "remaining": [
            "Provide graphical Windows and browser/WASM parameter editing; this is a CLI route, not a graphical preset editor.",
            "Complete supported cross-host 13-stage graph, parameter, asset, routing, and controller persistence.",
            "Measure temporary graph-validation CPU/RSS and perform physical Windows endpoint and listening checks.",
        ],
        "official_sources": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Effects/Pedalboard/PedalBoard.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Content/Presets/RigState.h",
        ],
        "qualification": (
            "This is a project-authored Windows command-line control path informed "
            "by the pinned preset workflow, not ToneGrid UI, source, file-format, "
            "DSP, or sound parity. ToneGrid application code is AGPL-3.0-only and "
            "content has separate terms; no source code or assets were copied."
        ),
        "implementation_commit": commit,
        "documentation_commit": DOC_COMMIT,
        "status": (
            f"Published in {commit}, with documentation in {DOC_COMMIT}. The Windows "
            "MinGW/Wine checks pass and offline numeric, boolean, and choice base/scene "
            "edits validate before same-directory Save As. Graphical Windows/browser "
            "editing, full preset parity, resource measurements, and physical checks "
            "remain open."
        ),
    }


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_state(source)
    expected = checkpoint()
    result = copy.deepcopy(source)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = result[key]
        matches = [item for item in records if item.get("name") == NAME]
        if len(matches) > 1 or (matches and matches[0] != expected):
            raise ValueError(f"an inconsistent {NAME} record already exists in {key}")
        if not matches:
            records.insert(0, copy.deepcopy(expected))
    result["updated"] = DATE
    return result


def prepare_apply_state(
    source: dict[str, object], base: dict[str, object]
) -> dict[str, object]:
    validate_state(source)
    validate_state(base)
    result = copy.deepcopy(source)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if any(item.get("name") == NAME for item in base[key]):
            raise ValueError(f"{NAME} is already present in committed research history")
        matches = [item for item in source[key] if item.get("name") == NAME]
        if matches and (
            len(matches) != 1
            or matches[0].get("implementation_commit") != COMMIT
            or matches[0].get("source_revision", {}).get("commit") != TONEGRID_MAIN
        ):
            raise ValueError(f"cannot refresh unrelated or inconsistent {NAME} record")
        result[key] = [item for item in source[key] if item.get("name") != NAME]
    result["updated"] = base["updated"]
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("plan", "apply", "verify", "test"))
    arguments = parser.parse_args()
    if arguments.stage == "test":
        from test_tonegrid_windows_parameter_edit_checkpoint import run_tests

        run_tests()
        return 0

    source = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if arguments.stage in ("plan", "apply"):
        base_text = subprocess.run(
            ["git", "show", "HEAD:research-state.json"],
            cwd=STATE_PATH.parent,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        source = prepare_apply_state(source, json.loads(base_text))
    updated = build_updated_state(source)
    if arguments.stage == "plan":
        print(f"checkpoint={NAME}")
        print(f"implementation_commit={COMMIT}")
        print(f"documentation_commit={DOC_COMMIT}")
        print(f"completed={len(source['completed_checkpoints'])} -> {len(updated['completed_checkpoints'])}")
        print(f"active_goal={len(source['active_goal_checkpoints'])} -> {len(updated['active_goal_checkpoints'])}")
        print(f"queued={len(source['next_research'])}")
        print("both independent cursors, prior history, and the queue are preserved")
        return 0

    require_published(COMMIT)
    require_published(DOC_COMMIT)
    if arguments.stage == "apply":
        write_atomic(updated)
        print(f"recorded={NAME}")
        print(f"implementation_commit={COMMIT}")
        print(f"documentation_commit={DOC_COMMIT}")
        return 0
    if updated != source:
        raise ValueError(f"{NAME} is not present exactly once in both research lists")
    print(f"verified={NAME}")
    print(f"completed={len(source['completed_checkpoints'])}")
    print(f"active_goal={len(source['active_goal_checkpoints'])}")
    print(f"queued={len(source['next_research'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
