#!/usr/bin/env python3
"""Record the published offline Linux/JACK typed parameter editor."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

from record_tonegrid_nam_cli_provenance_checkpoint import (
    STATE_PATH,
    TONEGRID_MAIN,
    TONEGRID_TREE,
    require_published,
    validate_state,
    write_atomic,
)


DATE = "2026-12-21"
NAME = "ToneGrid source adoption — Linux/JACK typed preset parameter Save As"
COMMIT = "1892fcdd0fd68c54164c2184ab39dab202cebb5c"


def checkpoint(commit: str) -> dict[str, object]:
    if commit != COMMIT:
        raise ValueError("implementation commit does not match the reviewed Linux editor")
    return {
        "name": NAME,
        "date": DATE,
        "category": "Linux/JACK offline typed preset parameter editing",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "verified_at": DATE,
        },
        "feature": (
            "Add an offline Linux/JACK control-path route for typed base-stage "
            "and scene parameter edits, using explicit source-preserving Save As."
        ),
        "project_controls": {
            "base_and_scene": (
                "--set-stage-parameter STAGE-ID PARAMETER-ID VALUE changes one "
                "existing base value. --set-scene-parameter SCENE-ID STAGE-ID "
                "PARAMETER-ID VALUE changes one scene-local override. Numeric, "
                "boolean, and choice values retain the type already stored by "
                "the parameter. Asset parameters continue to use dedicated "
                "library commands; this route cannot add new parameters."
            ),
            "validation_and_save": (
                "All edits are applied to a candidate document. The Linux host "
                "builds each affected base/scene graph at 48 kHz with a 512-frame "
                "maximum and at most one temporary prepared graph at a time. "
                "Unsupported values or graphs reject before Save As. The new file "
                "must be beside the input so existing relative assets still resolve; "
                "the input and existing destinations are never overwritten."
            ),
            "audio_boundary": (
                "The command runs before JACK opens and does not call the processor. "
                "It adds 0% callback DSP, no endpoint or inter-effect conversion, "
                "and no live switch latency. The existing sample-counted no-gap "
                "runtime remains unchanged."
            ),
            "resources": (
                "Only one prepared graph is held for validation at a time and it is "
                "destroyed before the saved preset is returned. Temporary graph "
                "memory and control-path CPU/RSS were not measured."
            ),
        },
        "verification": {
            "offline_cli": (
                "make -s test-linux-jack-stage-parameter-save-as passes 1/1 without "
                "opening JACK. The regression covers numeric, boolean, choice, base "
                "and scene edits; source preservation; missing Save As; existing "
                "destination preservation; unknown scenes; and invalid values."
            ),
            "host_and_graph": (
                "make -s test-linux-jack-host passes 13/13; the existing local "
                "Guitar-TECHS prerecorded graph test passes with 0 callback "
                "allocations and 0 deadline misses across its checked transitions. "
                "The generic route p95 is not an isolated effect cost."
            ),
            "regressions": (
                "make -s test-linux-jack-mbc-profile-save-as passes 1/1, "
                "test-linux-jack-preset-share and test-linux-jack-nam-library "
                "remain independent CLI paths, and make -s test-docs verifies "
                "325 source requirements / 354 tracked rows. git diff --check passes."
            ),
            "publication": (
                f"Implementation {commit} is on origin/main; a fresh fetch confirms "
                "zero ahead and zero behind."
            ),
        },
        "remaining": [
            "Provide a graphical parameter editor and equivalent saved base/scene editing across Windows and browser/WASM; Android has no app shell yet.",
            "Complete the supported cross-host 13-stage graph, parameter, asset, routing, and controller persistence rather than treating this CLI as full preset parity.",
            "Measure temporary graph-validation CPU/RSS and perform physical host/listening checks after automated work.",
        ],
        "official_sources": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Effects/Pedalboard/PedalBoard.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Effects/Pedalboard/PedalDefinitions.h",
        ],
        "qualification": (
            "This is a partial project-authored Linux/JACK command-line control "
            "route informed by the pinned pedalboard workflow. It is not ToneGrid "
            "UI, source, DSP, file-format, or sound parity. ToneGrid application "
            "code is AGPL-3.0-only and content has separate terms; no source code "
            "or assets were copied."
        ),
        "implementation_commit": commit,
        "status": (
            f"Published in {commit}; typed Linux/JACK base and scene edits validate "
            "affected graphs and write a separate same-directory preset. Linux CLI, "
            "host, docs, and prerecorded graph checks pass. Graphical cross-host "
            "editing, broader preset parity, resource measurements, and physical "
            "checks remain open."
        ),
    }


def build_updated_state(source: dict[str, object], commit: str = COMMIT) -> dict[str, object]:
    validate_state(source)
    expected = checkpoint(commit)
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


def prepare_apply_state(source: dict[str, object], base: dict[str, object]) -> dict[str, object]:
    validate_state(source)
    validate_state(base)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if any(item.get("name") == NAME for item in base[key]):
            raise ValueError(f"{NAME} is already present in committed research history")
    result = copy.deepcopy(source)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = result[key]
        matches = [item for item in records if item.get("name") == NAME]
        if matches and (
            len(matches) != 1
            or matches[0].get("implementation_commit") != COMMIT
            or matches[0].get("source_revision", {}).get("commit") != TONEGRID_MAIN
        ):
            raise ValueError(f"cannot refresh unrelated or inconsistent {NAME} record")
        result[key] = [item for item in records if item.get("name") != NAME]
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("plan", "apply", "verify", "test"))
    arguments = parser.parse_args()
    if arguments.stage == "test":
        from test_tonegrid_linux_parameter_edit_checkpoint import run_tests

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
        print(f"completed={len(source['completed_checkpoints'])} -> {len(updated['completed_checkpoints'])}")
        print(f"active_goal={len(source['active_goal_checkpoints'])} -> {len(updated['active_goal_checkpoints'])}")
        print(f"queued={len(source['next_research'])}")
        print("both independent cursors, prior history, and queue are preserved")
        return 0

    require_published(COMMIT)
    if arguments.stage == "apply":
        write_atomic(updated)
        print(f"recorded={NAME}")
        print(f"implementation_commit={COMMIT}")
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
