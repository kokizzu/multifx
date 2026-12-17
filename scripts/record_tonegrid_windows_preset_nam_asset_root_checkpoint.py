#!/usr/bin/env python3
"""Append the verified Windows saved-preset NAM route to research state."""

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
NAME = "ToneGrid source adoption — Windows saved-preset NAM asset-root route"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_SOURCE = (
    f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"
)
OLD_CONTROLS = (
    "The Windows host has a user-supplied launch-time NAM route with startup float "
    "passthrough and 256-frame startup/on-off transitions; NAM is not yet a "
    "persisted production picker slot or full preset flow. Browser/WASM and "
    "Android/Linux live routes remain open."
)
NEW_CONTROLS = (
    "The Windows host has a user-supplied launch-time NAM route with startup float "
    "passthrough and 256-frame startup/on-off transitions. Linux JACK and Windows "
    "versioned-preset hosts now load a supported NAM stage using the canonical "
    "parent directory of each selected preset file as its asset root; the shared "
    "runtime confines model paths and verifies exact-file SHA-256. Windows "
    "asset-bearing Save As remains within the current root until an asset-copy "
    "flow exists. Browser/WASM asset/controller loading and Android app integration "
    "remain open."
)
OLD_REMAINING = (
    "Integrate the native A2 NAM runtime and output processor into the saved 13-slot "
    "production graph and browser/WASM; the Windows launch-time host route is "
    "available but does not provide a saved model slot. Complete prepared preset "
    "switching and old-state/tail policy; add model provenance and calibration; "
    "and measure CPU, memory, latency, and allocations per host. Native standalone "
    "playback, metadata Amp EQ/normalization, the prepared 256-frame graph-handoff "
    "regression, and the Windows launch-time route are published."
)
NEW_REMAINING = (
    "Integrate the native A2 NAM runtime into browser/WASM and complete the "
    "user-facing saved 13-slot preset/library flows. The native runtime and the "
    "Linux JACK and Windows console hosts load one supported NAM stage from each "
    "selected preset's canonical asset root; Windows asset-bearing Save As remains "
    "same-root-only until an asset-copy flow exists. Browser/WASM external assets "
    "and controllers, complete preset editing/library management, model provenance "
    "and calibration, and measured per-host CPU/memory/latency/allocation evidence "
    "remain open."
)
DOCS_SUFFIX = (
    " The Windows versioned-preset host resolves each preset's canonical parent as "
    "its NAM asset root for startup and graph transitions; asset-bearing Save As "
    "is same-root-only until asset copying is implemented. Browser/WASM asset "
    "loading and physical Windows playback remain open."
)
STATUS_APPENDIX = " Windows saved-preset NAM asset-root routing is published."


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            f"ToneGrid source snapshot {TONEGRID_REVISION}; local NeuralAmpModelerCore "
            "A2 example model and prerecorded Guitar-TECHS DI are test fixtures, "
            "not ToneGrid captures or product assets."
        ),
        "feature": (
            "Connect a saved native NAM stage to the Windows versioned-preset host "
            "by passing each selected preset's canonical parent directory as its "
            "external asset root."
        ),
        "category": "Windows saved-preset NAM asset route",
        "documented_controls": (
            "The pinned ToneGrid source describes a flexible pedal graph and "
            "external NAM captures. It does not prescribe the Multifx Windows "
            "console, relative asset-root policy, Save As restriction, or transition."
        ),
        "project_controls": (
            "The Windows host resolves one canonical parent directory per loaded "
            "preset and passes the matching root to initial graph preparation and "
            "every preset/scene request. The shared runtime confines relative model "
            "paths to that root and verifies the exact-file SHA-256. Asset-bearing "
            "Save As may remain in the same root; moving it elsewhere is rejected "
            "until the host can copy/package assets. Path resolution and metadata "
            "selection happen on the control thread."
        ),
        "verification": {
            "native_prerecorded_audio": (
                "`make -s test-windows-preset-host-support` passes 3/3 root and "
                "Save As cases. `make -s test-wasapi-preset-graph-processor` passes "
                "with the repository-local A2 model and prerecorded Guitar-TECHS "
                "stereo DI: rootless load is rejected without replacing the active "
                "preset; initial load and a prepared root-backed graph switch work; "
                "both 128-frame transition blocks remain audible and finite; the "
                "256-frame handoff allocates nothing on callbacks; and the retired "
                "graph is reclaimed off callback."
            ),
            "windows_build": (
                "`make -s windows-cross-build` compiles and links the Windows preset "
                "host with MinGW. Physical WASAPI endpoint playback was not tested."
            ),
            "performance_and_memory": (
                "This route change adds no DSP operation to the callback: 0% "
                "incremental callback budget and 0 audio-buffer bytes. It stores "
                "one filesystem path per loaded preset on the control side. NAM "
                "inference CPU and model memory are unchanged from the separately "
                "recorded NAM runtime measurements; this adapter test does not claim "
                "a new Windows-device performance profile."
            ),
            "audio_boundaries": (
                "WASAPI decodes endpoint PCM once at capture, uses the existing "
                "Float32 graph for every stage, and encodes once at final render. "
                "Asset-root resolution and model preparation stay off callback. "
                "Graph replacement uses the existing prepared 256-frame handoff; "
                "no per-effect ADC/DAC, PCM conversion, or audio buffer is added."
            ),
            "save_as_and_scope": (
                "Asset-free Save As can still target another directory. "
                "Asset-bearing Save As is restricted to the current root because "
                "the host does not package/copy models. Browser/WASM external asset "
                "loading and controller persistence remain fail-closed; this record "
                "does not complete the shared picker/library or product parity."
            ),
            "documentation": (
                "README.md and IMPLEMENTATION_CHECKLIST.md describe root derivation, "
                "path/hash validation, Save As limits, automated coverage, and the "
                "single-decoding/Float32/single-encoding audio path."
            ),
        },
        "remaining": [
            "Add browser/WASM NAM loading and persistence only with a bounded user-selected asset path, integrity/provenance checks, prepared no-gap graph swaps, and automated prerecorded-guitar coverage.",
            "Implement explicit model asset copy/package behavior before allowing cross-root Save As; keep controllers unsupported until a real mapping and persistence path exists.",
            "Manually verify physical Windows endpoint playback and listening; the MinGW build and portable callback tests do not exercise a real WASAPI device.",
        ],
        "official_sources": {"urls": [TONEGRID_SOURCE]},
        "source_urls": [TONEGRID_SOURCE],
        "qualification": (
            "The Windows host integration is project-authored and does not copy "
            "ToneGrid AGPL-3.0-only code, presets, captures, or other assets. The "
            "A2 example model is a repository-local test fixture with separate "
            "terms. The change wires the existing user-supplied NAM runtime into "
            "one saved-preset host path; it is not ToneGrid DSP, sound, GUI, or "
            "library parity."
        ),
        "implementation_commit": commit,
        "status": (
            f"Implementation commit {commit} is published on upstream main. "
            "Portable root/Save As and WASAPI graph tests pass, including local-DI "
            "startup and 256-frame preset switching with zero callback allocations; "
            "the MinGW host build passes. Browser/WASM assets, cross-root asset "
            "packaging, and physical Windows playback remain open."
        ),
    }


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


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
    required = {
        "apps/windows_preset_host.cpp",
        "apps/windows_preset_host_support.hpp",
        "tests/test_wasapi_preset_graph_processor.cpp",
        "tests/test_windows_preset_host_support.cpp",
        "cmake/WindowsPresetHostSupport.cmake",
        "make/windows_preset_host.mk",
    }
    if not required.issubset(changed):
        raise ValueError("published implementation commit is missing preset-route paths")
    if any(path.startswith(".github/workflows/") for path in changed):
        raise ValueError("implementation commit unexpectedly changes a GitHub workflow")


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


def has_record(state: dict[str, object], commit: str) -> bool:
    expected = checkpoint(commit)
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate Windows saved-preset NAM checkpoints found")
    if not matches:
        return False
    if matches[0] != expected:
        raise ValueError("existing Windows saved-preset NAM record differs; inspect it")
    board = roadmap(state)
    remaining = board.get("remaining")
    verification = board.get("verification")
    controls = board.get("project_controls")
    status = board.get("status")
    docs = verification.get("documentation") if isinstance(verification, dict) else None
    if (
        not isinstance(remaining, list)
        or remaining.count(NEW_REMAINING) != 1
        or OLD_REMAINING in remaining
        or not isinstance(controls, str)
        or controls.count(NEW_CONTROLS) != 1
        or OLD_CONTROLS in controls
        or not isinstance(verification, dict)
        or verification.get("windows_saved_preset_nam_asset_root") != expected["status"]
        or not isinstance(docs, str)
        or docs.count(DOCS_SUFFIX) != 1
        or not isinstance(status, str)
        or not status.endswith(STATUS_APPENDIX)
    ):
        raise ValueError("ToneGrid Windows preset NAM roadmap update is incomplete")
    return True


def build_updated_state(source: dict[str, object], commit: str) -> dict[str, object]:
    checkpoint(commit)
    validate_independent_state(source)
    if has_record(source, commit):
        return copy.deepcopy(source)

    board = roadmap(source)
    controls = board.get("project_controls")
    remaining = board.get("remaining")
    verification = board.get("verification")
    docs = verification.get("documentation") if isinstance(verification, dict) else None
    if (
        not isinstance(controls, str)
        or controls.count(OLD_CONTROLS) != 1
        or NEW_CONTROLS in controls
        or not isinstance(remaining, list)
        or remaining.count(OLD_REMAINING) != 1
        or NEW_REMAINING in remaining
        or not isinstance(verification, dict)
        or "windows_saved_preset_nam_asset_root" in verification
        or not isinstance(docs, str)
        or DOCS_SUFFIX in docs
        or STATUS_APPENDIX in str(board.get("status", ""))
    ):
        raise ValueError("the ToneGrid roadmap changed; inspect before applying")

    result = copy.deepcopy(source)
    updated_board = roadmap(result)
    updated_board["project_controls"] = controls.replace(OLD_CONTROLS, NEW_CONTROLS, 1)
    updated_verification = updated_board["verification"]
    updated_verification["windows_saved_preset_nam_asset_root"] = checkpoint(commit)["status"]
    updated_verification["documentation"] = docs + DOCS_SUFFIX
    updated_board["remaining"] = [
        NEW_REMAINING if item == OLD_REMAINING else item
        for item in remaining
    ]
    updated_board["status"] = str(updated_board.get("status", "")) + STATUS_APPENDIX
    result["updated"] = DATE
    records(result).insert(0, checkpoint(commit))
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state(commit: str) -> None:
    require_published_implementation(commit)
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if not has_record(state, commit):
        raise ValueError("published Windows preset NAM checkpoint has not been applied")
    print(
        "Verified published Windows preset NAM asset-root checkpoint; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    parser.add_argument("implementation_commit")
    args = parser.parse_args()

    require_published_implementation(args.implementation_commit)
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if args.action == "verify":
        verify_state(args.implementation_commit)
        return 0
    updated = build_updated_state(state, args.implementation_commit)
    if updated == state:
        print("Windows preset NAM asset-root checkpoint already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {args.implementation_commit}")
        print(f"will append one research record ({len(records(state))} -> {len(records(updated))})")
        print("will update only the matching ToneGrid roadmap route and verification")
        print("the 19-item queue and independent research cursors will be preserved")
        return 0
    write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
    print("Applied the guarded Windows saved-preset NAM checkpoint; run verify before commit.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Windows saved-preset NAM checkpoint failed: {error}")
        raise SystemExit(1)
