#!/usr/bin/env python3
"""Record the published ToneGrid-sized real-time graph capacity checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-16"
NAME = "ToneGrid source adoption — 13-stage real-time graph capacity"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
IMPLEMENTATION_COMMIT = "4ea4a8f7a99521ad2d5c80f6f7d942b2aa952b63"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_SOURCE = f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"
OLD_PRESET_ITEM = "Implement full 13-slot preset graphs and production preset/scene persistence."
NEW_PRESET_ITEM = (
    "The fixed native chain now holds 13 stages; complete 13-slot preset graphs and "
    "native/browser/WASM/Windows preset and scene persistence remain open."
)
CONTROLS_SUFFIX = (
    " The fixed native real-time chain supports 13 stages. This capacity does not "
    "provide complete preset persistence, production NAM slot routing, or vendor "
    "DSP parity."
)
DOCS_SUFFIX = (
    " The 13-stage chain-capacity implementation, 256-frame transition tests, "
    "Windows checks, and preliminary graph benchmark are recorded in the project "
    "documentation; full preset loading and NAM slot routing remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; no device firmware "
        "or ToneGrid sound parity is claimed."
    ),
    "feature": (
        "Raise the fixed real-time chain capacity from eight to thirteen stages "
        "so it can hold a ToneGrid-sized pedal graph."
    ),
    "category": "real-time graph capacity",
    "documented_controls": (
        "The pinned ToneGrid source describes a 13-slot board with nine NAM "
        "capture identities and four ordinary pedal roles. A slot count does not "
        "specify Multifx preset persistence, NAM model routing, or DSP behavior."
    ),
    "project_controls": (
        "RealtimeEffectChain uses a fixed 13-stage capacity and rejects a 14th "
        "stage. Construction and ownership remain outside the audio callback; "
        "the change adds no per-effect format conversion or DSP."
    ),
    "verification": {
        "native": (
            "make -s test-block-mix passes the focused 13-stage regression: all "
            "stages process, a 14th is rejected, processing allocates nothing, "
            "and 256-frame enable/bypass fades have no silent samples or abrupt "
            "adjacent-sample step."
        ),
        "windows": (
            "make -s windows-cross-build compiles all 39 MinGW targets; "
            "make -s test-windows-switch-continuity passes 1/1. These are build "
            "and portable processor checks, not physical Windows endpoint tests."
        ),
        "performance_and_memory": (
            "AMD Ryzen 9 5950X Release, 48 kHz stereo/128 frames, 2,000 warm-up "
            "and 20,000 measured callbacks per profile. Thirteen simple-gain "
            "stages use p50/p95/p99/p99.9/max 0.0195/0.0431/0.0473/0.3439/"
            "1.7843% of the 2.6667 ms budget at steady state, 0.0431/0.0836/"
            "0.0979/0.2786/0.8483% during graph crossfade, and 0.0469/0.0983/"
            "0.1118/0.3360/0.9128% during tail drain; there were 0/20,000 misses "
            "per profile. Chain object size is 1,064 B (+400 B from eight stages), "
            "workspace 3,072 B. Host load was about 10 before and after; timings "
            "are preliminary and need a quieter repeat."
        ),
        "audio_boundary_and_continuity": (
            "The shared chain remains float32 between effects. The 13-stage "
            "enable/bypass regression checks 256-frame transitions; Windows "
            "continuity checks pass. This change does not implement complete "
            "preset/scene loading or NAM model-slot routing."
        ),
        "documentation": (
            "make -s test-docs passes with 326 source requirements / 354 tracked "
            "rows; git diff --check passes."
        ),
    },
    "remaining": [
        "Implement complete 13-slot preset load/save and native, browser/WASM, and Windows graph switching with old-tail policy and callback-safe retirement.",
        "Route supported NAM models through production slots and measure memory, CPU, latency, and allocations on each live host.",
        "Repeat graph and effect timing under a controlled quiet-host window; physical endpoint and target-device checks remain manual.",
    ],
    "official_source": {"urls": [TONEGRID_SOURCE]},
    "source_urls": [TONEGRID_SOURCE],
    "qualification": (
        "This is an independently authored fixed-capacity change, not ToneGrid "
        "application code, a preset implementation, or sound/DSP parity. No "
        "ToneGrid code, model captures, presets, IRs, artwork, or lesson content "
        "is copied or bundled. The benchmark uses simple gain stages and a loaded "
        "desktop host; it is not a device DSP meter or sustained real-time guarantee."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Implementation and validation are published as {IMPLEMENTATION_COMMIT} "
        "on upstream main. Thirteen-stage DSP and switching tests, MinGW build, "
        "docs, and a preliminary graph benchmark pass; complete presets, NAM "
        "slot routing, and manual device checks remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    fetched = git("rev-parse", "FETCH_HEAD")
    if head != git("rev-parse", "origin/main") or head != fetched:
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def _records(state: dict[str, object]) -> list[dict[str, object]]:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return records


def _roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in _records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source roadmap record")
    return matches[0]


def _validate_independent_state(state: dict[str, object]) -> None:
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


def has_matching_record(state: dict[str, object]) -> bool:
    matches = [item for item in _records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid graph-capacity records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing ToneGrid graph-capacity record differs; inspect it")
    roadmap = _roadmap(state)
    remaining = roadmap.get("remaining")
    verification = roadmap.get("verification")
    controls = roadmap.get("project_controls")
    docs = verification.get("documentation") if isinstance(verification, dict) else None
    if (
        not isinstance(remaining, list)
        or remaining.count(NEW_PRESET_ITEM) != 1
        or OLD_PRESET_ITEM in remaining
        or not isinstance(controls, str)
        or controls.count(CONTROLS_SUFFIX) != 1
        or not isinstance(verification, dict)
        or verification.get("thirteen_stage_graph_capacity") != RECORD["status"]
        or not isinstance(docs, str)
        or docs.count(DOCS_SUFFIX) != 1
    ):
        raise ValueError("ToneGrid graph-capacity roadmap update is incomplete or changed")
    return True


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    _validate_independent_state(source)
    if has_matching_record(source):
        return copy.deepcopy(source)

    roadmap = _roadmap(source)
    remaining = roadmap.get("remaining")
    controls = roadmap.get("project_controls")
    verification = roadmap.get("verification")
    if (
        not isinstance(remaining, list)
        or remaining.count(OLD_PRESET_ITEM) != 1
        or not isinstance(controls, str)
        or CONTROLS_SUFFIX.strip() in controls
        or not isinstance(verification, dict)
        or "thirteen_stage_graph_capacity" in verification
        or not isinstance(verification.get("documentation"), str)
        or DOCS_SUFFIX.strip() in verification["documentation"]
    ):
        raise ValueError("the ToneGrid roadmap changed; inspect before applying")

    result = copy.deepcopy(source)
    updated_roadmap = _roadmap(result)
    updated_roadmap["remaining"] = [
        NEW_PRESET_ITEM if item == OLD_PRESET_ITEM else item
        for item in updated_roadmap["remaining"]
    ]
    updated_roadmap["project_controls"] += CONTROLS_SUFFIX
    updated_verification = updated_roadmap["verification"]
    updated_verification["thirteen_stage_graph_capacity"] = RECORD["status"]
    updated_verification["documentation"] += DOCS_SUFFIX
    result["updated"] = DATE
    _records(result).insert(0, copy.deepcopy(RECORD))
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


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    _validate_independent_state(state)
    if not has_matching_record(state):
        raise ValueError("published ToneGrid graph-capacity record has not been applied")
    print(
        "Verified published ToneGrid 13-stage graph-capacity record; "
        f"completed={len(_records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()

    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    _validate_independent_state(state)
    if args.action == "verify":
        verify_state()
        return 0
    updated = build_updated_state(state)
    if updated == state:
        print("ToneGrid graph-capacity record and roadmap are already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"will append one research record ({len(_records(state))} -> {len(_records(updated))})")
        print("will update only the 13-slot roadmap item, controls, and matching verification")
        print("all other records, cursors, and the independent 19-item queue remain unchanged")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded ToneGrid 13-stage graph-capacity commit {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
