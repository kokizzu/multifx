#!/usr/bin/env python3
"""Append the published Windows MBC profile-host checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-21"
NAME = "ToneGrid bassv1 — Windows native MBC profile selector"
IMPLEMENTATION_COMMIT = "2c91b0bddc7793ddc627c1fb0c19e72fa4d900e7"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_BASSV1 = "a148f8d77df108d98e5be14ebc354c0a29e05820"
SOURCES = [
    f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_MAIN}",
    f"https://github.com/gbenselum/tonegrid-source/compare/{TONEGRID_MAIN}...{TONEGRID_BASSV1}",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public main is pinned at {TONEGRID_MAIN}; feature/bassv1 "
        f"remains unmerged at {TONEGRID_BASSV1}. Windows validation used "
        "MinGW and Wine on Linux, not a physical Windows endpoint."
    ),
    "feature": (
        "Expose the independently authored eight-profile Multiband Compressor "
        "bank in the Windows saved-preset host without adding an effect stage."
    ),
    "category": "ToneGrid comparison / native Windows MBC profiles",
    "source_revision": {
        "tonegrid_main": TONEGRID_MAIN,
        "unmerged_feature_bassv1": TONEGRID_BASSV1,
    },
    "project_controls": (
        "The `b` command cycles one complete, supported MBC v2 base or active-"
        "scene snapshot: all 38 typed fields are applied together; the stage "
        "enabled/bypass state and other stages/scenes remain unchanged. Numeric "
        "profile matching accepts an absolute 1e-7 float/double round-trip "
        "difference; choices and booleans match exactly. The resulting values "
        "are materialized in the in-memory preset and can be persisted with "
        "the existing Save As command."
    ),
    "verification": {
        "support": (
            "`make -s test-windows-preset-host-support` passes 12/12. It covers "
            "the complete typed 38-field snapshot, scene bypass and unrelated "
            "override preservation, stable profile order, invalid-stage "
            "rejection without mutation, and a decimal JSON round trip."
        ),
        "audio_handoff": (
            "`make -s test-wasapi-preset-graph-processor` passes with local "
            "prerecorded Guitar-TECHS DI through the profile-to-prepared-graph "
            "path. Four callback blocks remain finite and non-silent, the "
            "largest adjacent step is below 0.75, scene enabled state is "
            "preserved, the retired graph is reclaimed off callback, and the "
            "callbacks allocate zero times."
        ),
        "windows_host": (
            "`make -s test-windows-preset-host` builds the MinGW host and passes "
            "the existing Wine CLI smoke, including startup and Save As "
            "regressions. This is not physical endpoint testing."
        ),
        "dsp_memory_and_boundaries": (
            "The selector adds no processing stage, steady-state per-sample "
            "operation, retained MBC state, sample buffer, fixed latency, or "
            "endpoint/inter-effect conversion. Existing whole-MBC state is "
            "2,528 B with 11,472 B processor state. Prior whole-processor p95 "
            "use is 1.04250% without external sidechain and 1.25362% with it; "
            "profile-only CPU and temporary old/new graph overlap memory are "
            "not isolated."
        ),
        "publication": (
            f"Implementation {IMPLEMENTATION_COMMIT} is published on "
            "origin/main at zero ahead/behind. `git diff --check` passes."
        ),
    },
    "remaining": [
        "Linux/JACK project MBC profile listing and base/scene selection remain a separate implementation checkpoint.",
        "The running Windows profile change is materialized in memory; manual endpoint playback and human listening remain open.",
        "Android saved-preset application/scene controls remain open because no application shell is integrated.",
        "Do not describe these project-authored profiles as ToneGrid macro, DSP, sound, preset, or saved-state parity.",
    ],
    "source_urls": SOURCES,
    "qualification": (
        "No ToneGrid source code, assets, names, or parameter tuples were copied. "
        "The compared feature/bassv1 branch is unmerged and is not a statement "
        "about shipped ToneGrid main behavior."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"The Windows native profile selector is published in "
        f"{IMPLEMENTATION_COMMIT} on origin/main. Automated portable graph, "
        "support, MinGW, and Wine checks pass; Linux/JACK, Android UI, physical "
        "endpoint playback, and listening remain separately tracked."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_main() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def validate_state(state: dict[str, object]) -> None:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must remain an array of objects")
    roadmap = next(
        (item for item in records
         if item.get("name") == "ToneGrid full-source feature adoption roadmap"),
        None,
    )
    inventory = roadmap.get("source_inventory") if isinstance(roadmap, dict) else None
    if not isinstance(inventory, dict) or inventory.get("revision") != TONEGRID_MAIN:
        raise ValueError("the pinned ToneGrid main source revision changed")
    if not isinstance(state.get("next_research"), list) or len(state["next_research"]) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or not isinstance(latest, dict):
        raise ValueError("current checkpoint and latest audit must remain objects")


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in records if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate Windows MBC profile records found")
    if matches and matches[0] != RECORD:
        raise ValueError("existing Windows MBC profile record differs; inspect it")
    return matches[0] if matches else None


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_state(source)
    result = copy.deepcopy(source)
    if matching_record(source) is not None:
        return result
    result["updated"] = DATE
    result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    return result


def find_array_bounds(text: str) -> tuple[int, int]:
    match = re.search(r'(?m)^  "completed_checkpoints"\s*:\s*\[', text)
    if match is None:
        raise ValueError("top-level completed_checkpoints array was not found")
    opening = text.index("[", match.start())
    depth = 0
    in_string = False
    escaped = False
    for index in range(opening, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                return opening, index
    raise ValueError("completed_checkpoints array has no closing bracket")


def build_updated_text(original: str) -> str:
    source = json.loads(original)
    expected = build_updated_state(source)
    if expected == source:
        return original
    opening, _ = find_array_bounds(original)
    serialized = textwrap.indent(json.dumps(RECORD, ensure_ascii=False, indent=2), "    ")
    updated = original[:opening + 1] + "\n" + serialized + "," + original[opening + 1:]
    updated, count = re.subn(
        r'(?m)^(  "updated"\s*:\s*)"[^"]*"',
        rf'\g<1>"{DATE}"',
        updated,
        count=1,
    )
    if count != 1 or json.loads(updated) != expected:
        raise ValueError("format-preserving research-state insertion failed validation")
    return updated


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state() -> None:
    require_published_main()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_state(state)
    if matching_record(state) is None:
        raise ValueError("Windows MBC profile research record has not been applied")
    print(
        "Verified Windows MBC profile ledger; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"queue={len(state['next_research'])}, independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_main()
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    validate_state(state)
    if action == "verify":
        verify_state()
        return 0
    if matching_record(state) is not None:
        print("Windows MBC profile result is already recorded; no state changed.")
        return 0
    if action == "plan":
        print(f"published implementation: {IMPLEMENTATION_COMMIT}")
        print(
            "will prepend one Windows MBC profile record while preserving older "
            "history, both research cursors, and all 19 queued items"
        )
    else:
        write_atomic(STATE_PATH, build_updated_text(original))
        print(f"Recorded {NAME}; prior history and independent queues are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
