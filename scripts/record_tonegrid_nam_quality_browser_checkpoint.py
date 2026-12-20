#!/usr/bin/env python3
"""Record the published browser NAM A2 Full/Lite route and preset support."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

from record_tonegrid_nam_quality_implementation import (
    CURRENT_CHECKPOINT,
    PREVIOUS_CHECKPOINT_COMMIT,
    RECORD as NATIVE_RECORD,
    ROADMAP_NEW_NAM_ITEM,
    ROADMAP_NAME,
    TONEGRID_COMMIT as TONEGRID_MAIN,
    TONEGRID_TREE,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-20"
NAME = "ToneGrid NAM A2 Full/Lite browser selector and preset round-trip"
IMPLEMENTATION_COMMIT = "df247e01f39c421391d9fab49912b81110a2665f"
ROADMAP_NATIVE_NAM_ITEM = ROADMAP_NEW_NAM_ITEM
ROADMAP_BROWSER_NAM_ITEM = ROADMAP_NATIVE_NAM_ITEM.replace(
    "supported native-v2–v8 subset",
    "supported native-v2–v10 subset",
).replace(
    "the browser/WASM selector and preset round-trip remain open.",
    f"the browser/WASM selector and preset round-trip are published in {IMPLEMENTATION_COMMIT}.",
)
SOURCE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}"

BROWSER_RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "NAM A2 quality selection and preset persistence",
    "source_revision": {
        "branch": "main",
        "commit": TONEGRID_MAIN,
        "tree": TONEGRID_TREE,
        "verified_at": DATE,
    },
    "feature": (
        "Expose the project-authored Full/Lite option for supported slimmable NAM A2 "
        "models in the browser and persist the choice in the supported native preset subset."
    ),
    "project_controls": {
        "eligibility": (
            "Full is the default. Lite is accepted only when the loaded A2 model "
            "implements the supported SlimmableModel interface; A1 and non-slimmable A2 "
            "models retain their existing behavior."
        ),
        "loading": (
            "Changing quality reloads the selected local model only while playback is "
            "stopped. A successfully replaced model starts bypassed; an active-playback "
            "request is rejected without changing the current model or audio route."
        ),
        "persistence": (
            "Browser native preset NAM stage v2 stores model_quality and its exact model "
            "file SHA-256. Stage v1 remains Full by default. A loaded-model or hash mismatch "
            "is rejected before preset mutation. Portable shares remain NAM-free."
        ),
    },
    "verification": {
        "browser": (
            "make -s web-test-nam-model-worklet-current web-test-preset-library passes "
            "HeadlessChrome 151 with the repository-local A2 model and prerecorded "
            "Guitar-TECHS stereo DI. Full/Lite playback is finite and audible; quality "
            "changes during playback reject; an exact-hash Lite preset applies through "
            "the existing 256-frame NAM transition without silent blocks or Worklet replacement."
        ),
        "native": (
            "make -s test-nam-model-runtime test-preset-document test-preset-graph-runtime "
            "passes runtime eligibility, Full default, Lite selection, exact-hash persistence, "
            "mismatch rejection, and graph application regressions."
        ),
        "memory": (
            "The browser test reports unchanged chain/WASM/model lower-bound memory of "
            "103,965,664 / 120,848,384 / 58,780 B across Full and Lite playback. No new "
            "chain-sized audio buffer or effect stage is added."
        ),
        "audio_boundary": (
            "Model loading and quality selection stay off callback. Audio uses the existing "
            "endpoint input conversion, shared Float32 graph, and final output conversion; "
            "no per-effect ADC/DAC or PCM conversion, fixed latency, or new DSP stage is added."
        ),
        "performance_limit": (
            "The HeadlessChrome timer is too coarse for a browser Full/Lite callback CPU "
            "comparison. Use the native benchmark as the available compute comparison; "
            "browser/device performance is not inferred."
        ),
    },
    "remaining": [
        "Complete full graph editing, broader NAM model-shape coverage, asset-copy or portable packaging, and cross-host per-slot library parity.",
        "Integrate safe live model replacement and Android app/device routing, then measure prepared overlap resources and device timing.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"{SOURCE}/Source/NamQuality.h",
            f"{SOURCE}/Source/NamAmp.h",
            f"{SOURCE}/Source/App/PresetLoadingHost.inl",
        ]
    },
    "qualification": (
        "This is independent Multifx UI and persistence around the supported NAM Core "
        "SlimmableModel interface, not copied ToneGrid code or DSP/sound parity. ToneGrid "
        "application code is AGPL-3.0-only, and bundled captures and other third-party "
        "content keep separate terms. No ToneGrid code or assets were copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Published in {IMPLEMENTATION_COMMIT}. Browser Full-default/Lite selection, "
        "stopped-playback model replacement, exact-hash native preset stage-v2 round-trip, "
        "legacy Full behavior, and local-guitar no-gap switching pass automated tests. "
        "Browser callback CPU comparison, full graph editing, per-slot library parity, "
        "Android app integration, and physical-device timing remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def roadmap(state: dict[str, object]) -> dict[str, object]:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must remain a list of checkpoint objects")
    matches = [item for item in records if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one pinned ToneGrid source roadmap")
    return matches[0]


def validate_state(state: dict[str, object]) -> bool:
    for key in ("current_checkpoint", "latest_audit"):
        item = state.get(key)
        if not isinstance(item, dict) or item.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"independent {key} changed; inspect before updating the NAM record")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("independent previous checkpoint changed")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")

    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = state.get(key)
        if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
            raise ValueError(f"{key} must remain a list of checkpoint objects")
    completed = state["completed_checkpoints"]
    native = [item for item in completed if item.get("name") == NATIVE_RECORD["name"]]
    if native != [NATIVE_RECORD]:
        raise ValueError("the prior native NAM Full/Lite record changed or is duplicated")

    current_roadmap = roadmap(state)
    inventory = current_roadmap.get("source_inventory")
    if (
        not isinstance(inventory, dict)
        or inventory.get("revision") != TONEGRID_MAIN
        or inventory.get("tree") != TONEGRID_TREE
    ):
        raise ValueError("the pinned ToneGrid source revision or tree changed")
    remaining = current_roadmap.get("remaining")
    verification = current_roadmap.get("verification")
    if not isinstance(remaining, list) or not isinstance(verification, dict):
        raise ValueError("the NAM roadmap remaining/verification fields changed")
    old_count = remaining.count(ROADMAP_NATIVE_NAM_ITEM)
    new_count = remaining.count(ROADMAP_BROWSER_NAM_ITEM)
    if old_count + new_count != 1:
        raise ValueError("the exact NAM roadmap item changed or is duplicated")

    browser_completed = [item for item in completed if item.get("name") == NAME]
    browser_active = [
        item for item in state["active_goal_checkpoints"] if item.get("name") == NAME
    ]
    if old_count == 1:
        if browser_completed or browser_active or "nam_a2_full_lite_browser" in verification:
            raise ValueError("browser NAM record and roadmap state disagree")
        return False

    if (
        browser_completed != [BROWSER_RECORD]
        or browser_active != [BROWSER_RECORD]
        or verification.get("nam_a2_full_lite_browser") != BROWSER_RECORD["status"]
    ):
        raise ValueError("browser NAM record is incomplete, changed, or duplicated")
    return True


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    if validate_state(source):
        return copy.deepcopy(source)

    updated = copy.deepcopy(source)
    current_roadmap = roadmap(updated)
    current_roadmap["remaining"] = [
        ROADMAP_BROWSER_NAM_ITEM if item == ROADMAP_NATIVE_NAM_ITEM else item
        for item in current_roadmap["remaining"]
    ]
    current_roadmap["verification"]["nam_a2_full_lite_browser"] = BROWSER_RECORD["status"]
    updated["completed_checkpoints"].insert(0, copy.deepcopy(BROWSER_RECORD))
    updated["active_goal_checkpoints"].insert(0, copy.deepcopy(BROWSER_RECORD))
    updated["updated"] = DATE
    validate_state(updated)
    return updated


def require_published_implementation() -> None:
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


def write_state_atomically(updated: dict[str, object]) -> None:
    payload = json.dumps(updated, ensure_ascii=False, indent=2) + "\n"
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{STATE_PATH.name}.", suffix=".tmp", dir=STATE_PATH.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as output:
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, STATE_PATH)
        directory_fd = os.open(STATE_PATH.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except BaseException:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("plan", "apply", "verify"))
    stage = parser.parse_args().stage
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))

    if stage == "verify":
        validate_state(state)
        print(f"Verified {NAME} and the updated NAM roadmap item.")
        print("The native record, independent cursors, and all 19 queued items are preserved.")
        return 0

    updated = build_updated_state(state)
    if stage == "plan":
        print(f"Record: {NAME}")
        print(f"Implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"Completed checkpoints: {len(updated['completed_checkpoints'])}")
        print(f"Active goal checkpoints: {len(updated['active_goal_checkpoints'])}")
        print("Only the NAM Full/Lite roadmap item and its verification record will change.")
        print("The current independent checkpoint, cursors, and 19-item queue will be preserved.")
        return 0

    write_state_atomically(updated)
    print(f"Recorded browser NAM Full/Lite checkpoint for {IMPLEMENTATION_COMMIT}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
