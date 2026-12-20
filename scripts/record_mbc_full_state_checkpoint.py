#!/usr/bin/env python3
"""Record publication of complete MBC preset and browser-scene persistence."""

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
DATE = "2026-12-20"
NAME = "ToneGrid bassv1 — complete MBC preset and scene persistence"
IMPLEMENTATION_COMMIT = "158295d6bfe238fb453636eb229bfea8135be49c"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_BASSV1 = "a148f8d77df108d98e5be14ebc354c0a29e05820"
SOURCES = [
    f"https://github.com/gbenselum/tonegrid-source/compare/{TONEGRID_MAIN}...{TONEGRID_BASSV1}",
    f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_BASSV1}/Source/Modules/Play/UI/BassRackView.h",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "ToneGrid main is pinned at "
        f"{TONEGRID_MAIN}; feature/bassv1 remains unmerged at "
        f"{TONEGRID_BASSV1}. Multifx validation used local native, browser, "
        "Linux/JACK, and Windows-host test paths."
    ),
    "feature": (
        "Persist every existing Multiband Compressor control through versioned "
        "native presets and browser scenes/share without changing the DSP graph."
    ),
    "category": "Dynamics / MBC full preset and scene persistence",
    "source_revision": {
        "tonegrid_main": TONEGRID_MAIN,
        "unmerged_feature_bassv1": TONEGRID_BASSV1,
    },
    "project_controls": (
        "Native preset schema v11 and MBC stage effect_version 2 retain all "
        "38 typed and range-checked fields. Browser scene schema v18 retains "
        "the same materialized parameters, portable scene share validates them, "
        "and older formats preserve their documented defaults without inventing "
        "unsupported controls. Browser detector choices map explicitly to the "
        "native ABI."
    ),
    "verification": {
        "automated_targets": (
            "`make -s test-multiband-compressor test-preset-document "
            "test-preset-graph-runtime test-wasapi-preset-graph-processor "
            "test-linux-jack-preset-graph web-test-scene-share web-test-preset-share "
            "web-test-multiband-compressor-cached "
            "web-test-mbc-peak-maximize-scene-cached "
            "web-test-effect-switch-continuity-cached` passes. `make -s web-build "
            "web-test-preset-library web-test-diagnostics` also passes, with "
            "conversion/sign warnings in the vendored NeuralAmpModelerCore build. "
            "`make -s test-docs research-verify`, JSON parsing, and `git diff --check` pass."
        ),
        "continuity": (
            "HeadlessChrome 151 restores the complete state during local "
            "Guitar-TECHS stereo-DI playback with no silent blocks and no "
            "AudioWorklet restart. Native and browser paths keep the existing "
            "prepared graph and 256-frame switch handoff."
        ),
        "dsp_and_memory": (
            "Complete MBC effect state is 2,528 B native and 2,496 B WASM. "
            "Persistence adds no per-sample DSP, buffer, or fixed latency; "
            "incremental CPU for nondefault parameter combinations is not isolated."
        ),
        "audio_boundary": (
            "The existing endpoint path decodes once, processes shared Float32 "
            "through effects, and encodes once at output; no per-effect ADC/DAC "
            "or PCM conversions are introduced."
        ),
    },
    "remaining": [
        "Connect the eight project-authored MBC profile snapshots to browser controls and save/share/local preset flows.",
        "Decide separately whether Multifx needs Bass-mode or rack-order state; evidence is from an unmerged source branch.",
        "Measure nondefault-profile CPU and complete audible/physical endpoint checks manually after automated wiring is complete.",
    ],
    "source_urls": SOURCES,
    "qualification": (
        "The unmerged ToneGrid branch is behavioral evidence only. No source "
        "code, preset tuples, media, or assets were copied; this checkpoint "
        "makes no DSP or sound-parity claim."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Complete MBC persistence is published in {IMPLEMENTATION_COMMIT} "
        "on upstream main. Automated native, browser, Linux/JACK, Windows, "
        "migration, share, and continuity checks pass; browser profile UI and "
        "manual/device checks remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_main() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def validate_guard_state(state: dict[str, object]) -> None:
    if not isinstance(state.get("current_checkpoint"), dict):
        raise ValueError("current_checkpoint must remain an object")
    if not isinstance(state.get("latest_audit"), dict):
        raise ValueError("latest_audit must remain an object")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("preserve the independent 19-item research queue")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(row, dict) for row in records):
        raise ValueError("completed_checkpoints must remain a list of objects")
    roadmap = next(
        (row for row in records if row.get("name") == "ToneGrid full-source feature adoption roadmap"),
        None,
    )
    if not isinstance(roadmap, dict):
        raise ValueError("existing ToneGrid source roadmap is missing")
    inventory = roadmap.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != TONEGRID_MAIN:
        raise ValueError("the pinned ToneGrid main revision changed")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_guard_state(source)
    records = source["completed_checkpoints"]
    matches = [row for row in records if row.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate full-MBC research records found")
    if matches:
        if matches[0] != RECORD:
            raise ValueError("existing full-MBC record differs; inspect it")
        return copy.deepcopy(source)
    result = copy.deepcopy(source)
    result["updated"] = DATE
    result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    return result


def completed_array_bounds(text: str) -> tuple[int, int]:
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
    opening, _ = completed_array_bounds(original)
    serialized = textwrap.indent(json.dumps(RECORD, ensure_ascii=False, indent=2), "    ")
    updated = original[: opening + 1] + "\n" + serialized + "," + original[opening + 1 :]
    updated, count = re.subn(
        r'(?m)^(  "updated"\s*:\s*)"[^"]*"',
        rf'\g<1>"{DATE}"',
        updated,
        count=1,
    )
    if count != 1 or json.loads(updated) != expected:
        raise ValueError("format-preserving research-state update failed validation")
    return updated


def write_atomic(path: Path, content: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(content)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, path)
        temporary_path = None
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def verify_state() -> None:
    require_published_main()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_guard_state(state)
    expected = build_updated_state(state)
    if expected == state:
        print(
            "Verified MBC full-persistence ledger; "
            f"completed={len(state['completed_checkpoints'])}, "
            f"queue={len(state['next_research'])}, independent cursors preserved."
        )
        return
    raise ValueError("MBC full-persistence checkpoint has not been applied")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_main()
    original = STATE_PATH.read_text(encoding="utf-8")
    updated = build_updated_text(original)
    if action == "verify":
        verify_state()
    elif action == "plan":
        print(f"verified published implementation: {IMPLEMENTATION_COMMIT}")
        if updated == original:
            print("full-MBC checkpoint is already recorded")
        else:
            print("will prepend one checkpoint and preserve all independent cursors and queues")
    elif updated == original:
        print("MBC full-persistence checkpoint is already recorded; no state changed")
    else:
        write_atomic(STATE_PATH, updated)
        print(f"Recorded {NAME}; prior history and independent queues are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
