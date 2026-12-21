#!/usr/bin/env python3
"""Record the published browser pedal-skin slice and Audio Insert deferral."""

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
DATE = "2026-12-22"
NAME = "ToneGrid source adoption — bounded browser pedal skins and Audio Insert gate"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
IMPLEMENTATION_COMMIT = "f616c5e5a7329b15f9d748a070474a7fe120837f"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
SKIN_PATHS = ["Source/Modules/Play/UI/PedalAssetSkin.h", "Source/Modules/Play/UI/PedalSkinFiles.h"]
SKIN_BLOBS = ["3b5d5f667d3951e10d692b4a75624bc53573c623", "4216d41149a7137cc423fc4c14803f051845c531"]
INSERT_PATH = "Source/Core/AudioInsert.h"
INSERT_BLOB = "7d7150066c3b88ab67a78f19396e315a54077f06"
SKIN_TASK = (
    "Add user-created pedal skins only if the existing UI can consume them cleanly; require bounded decode, "
    "safe local selection, deterministic fallback, and original/properly licensed artwork."
)
INSERT_TASK = (
    "Keep Audio Insert/VST3 host work behind documented trust, supported compiler, crash recovery, realtime "
    "safety, and resource gates; do not adopt the interface by copying source."
)
EXPAND_LOCALIZATION_TASK = (
    "Extend project-authored locale bindings from the setup guide to browser processor, preset, tooltip, "
    "placeholder, and menu surfaces; keep unbound strings in English until project-authored translations are verified."
)
OLD_SKIN_STATUS = "Multifx does not load user pedal-skin files."
NEW_SKIN_STATUS = (
    "Published browser-local user skins in f616c5e5a7329b15f9d748a070474a7fe120837f. PNG input is checked "
    "before decode and capped at 1 MiB / 512 × 512; IndexedDB is capped at 16 skins / 8 MiB. A skin only "
    "backgrounds its stable-ID categorized effect row; it is not ToneGrid control/LED geometry or preset state. "
    "Invalid replacement retains the last good skin; clear restores CSS fallback. Node and HeadlessChrome tests "
    "cover persistence, limits, fallback, and zero AudioContext creation. Adds 0% callback DSP, 0 B callback "
    "audio memory, no endpoint conversion, and no effect latency. Native UI and human visual/accessibility checks remain manual."
)
OLD_INSERT_STATUS = (
    "No equivalent live insert host exists. VST3 hosting is optional and disabled behind existing platform, "
    "license, trust, realtime, and resource gates."
)
NEW_INSERT_STATUS = (
    "Explicitly deferred. Multifx has no VST3 SDK, host bridge/build target, process isolation, or plugin crash recovery. "
    "Keep the shared Float32 route and endpoint-only conversion. Reconsider only after supported compiler/license checks, "
    "explicit trust/consent, bounded CPU/memory, crash isolation, callback/no-gap tests, and measured IPC latency/jitter. "
    "No ToneGrid interface implementation is copied."
)
SOURCE_URL = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}"
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "ToneGrid source adoption / browser UI and audio-host boundary",
    "source_revision": {
        "branch": "main", "commit": TONEGRID_MAIN, "tree": TONEGRID_TREE,
        "skin_paths": SKIN_PATHS, "skin_blob_shas": SKIN_BLOBS,
        "audio_insert_path": INSERT_PATH, "audio_insert_blob_sha": INSERT_BLOB,
        "verified_at": DATE,
    },
    "feature": "Publish bounded browser-local skins and record the gated Audio Insert deferral.",
    "controls": {
        "skins": "Stable effect IDs; PNG header, dimension and decoder checks; 1 MiB/file; 512 × 512; 16 files/8 MiB IndexedDB; last-good retention; explicit CSS fallback.",
        "audio": "Skin UI stays outside the audio graph. No inter-effect ADC/DAC conversion is added; native, browser, Android, and Linux paths retain shared Float32 processing with endpoint conversion.",
        "cost": "0% callback DSP, 0 B callback audio memory, and no effect latency; decoded image payload is bounded to 16 MiB before browser overhead.",
    },
    "verification": {
        "automated": "`make -s web-test-pedal-skins` passes five Node tests plus HeadlessChrome real-IndexedDB import/reload/reject/clear/audio-isolation checks. `make -s test-docs` verifies 325 source requirements / 354 rows; `git diff --check` passes.",
        "publication": f"Implementation {IMPLEMENTATION_COMMIT} is published on origin/main.",
        "manual": "Human browser layout, keyboard/screen-reader, and OS-picker checks remain manual. Audio Insert is deferred, not implemented.",
    },
    "remaining": ["Human visual, keyboard/screen-reader, and OS-picker checks remain manual.", EXPAND_LOCALIZATION_TASK],
    "official_sources": {"urls": [
        f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
        *[f"{SOURCE_URL}/{path}" for path in SKIN_PATHS], f"{SOURCE_URL}/{INSERT_PATH}",
    ]},
    "qualification": "Independent UI subset and host-risk deferral, not ToneGrid source, artwork, UI, DSP, or sound parity. ToneGrid code is AGPL-3.0-only; artwork and other content have separate terms. No ToneGrid code/assets/interface implementation is copied.",
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": "Bounded browser skins are published and tested. The audio route is unchanged. Native UI/human appearance checks remain manual; Audio Insert stays gated.",
}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def unique_record(records: list[dict[str, object]], name: str) -> dict[str, object]:
    found = [record for record in records if record.get("name") == name]
    if len(found) != 1:
        raise ValueError(f"expected exactly one {name} record")
    return found[0]


def validate_shape(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        item = state.get(key)
        if not isinstance(item, dict) or item.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before recording this checkpoint")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("active research base changed; inspect before recording")
    if not isinstance(state.get("next_research"), list) or len(state["next_research"]) != 19:
        raise ValueError("independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list) or any(not isinstance(x, dict) for x in state[key]):
            raise ValueError(f"{key} must remain a list of checkpoint objects")


def add_record(records: list[dict[str, object]]) -> None:
    found = [item for item in records if item.get("name") == NAME]
    if len(found) > 1 or (found and found[0] != RECORD):
        raise ValueError(f"existing {NAME} record differs or is duplicated")
    if not found:
        records.insert(0, copy.deepcopy(RECORD))


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_shape(source)
    result = copy.deepcopy(source)
    completed, active = result["completed_checkpoints"], result["active_goal_checkpoints"]
    roadmap = unique_record(completed, ROADMAP_NAME)
    inventory = roadmap.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != TONEGRID_MAIN or inventory.get("tree") != TONEGRID_TREE:
        raise ValueError("pinned ToneGrid source changed; re-audit before updating")
    extensions = inventory.get("source_extensions")
    if not isinstance(extensions, dict):
        raise ValueError("ToneGrid source extensions are missing")
    skins, insert = extensions.get("pedal_skins"), extensions.get("audio_insert")
    if not isinstance(skins, dict) or skins.get("paths") != SKIN_PATHS or skins.get("blob_shas") != SKIN_BLOBS:
        raise ValueError("pinned pedal-skin source finding changed")
    if not isinstance(insert, dict) or insert.get("path") != INSERT_PATH or insert.get("blob_sha") != INSERT_BLOB:
        raise ValueError("pinned Audio Insert source finding changed")
    if skins.get("project_status") not in (OLD_SKIN_STATUS, NEW_SKIN_STATUS):
        raise ValueError("pedal-skin project status changed; inspect before updating")
    if insert.get("project_status") not in (OLD_INSERT_STATUS, NEW_INSERT_STATUS):
        raise ValueError("Audio Insert project status changed; inspect before updating")
    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(x, str) for x in remaining):
        raise ValueError("ToneGrid roadmap remaining tasks must be strings")
    if any(remaining.count(task) > 1 for task in (SKIN_TASK, INSERT_TASK)):
        raise ValueError("duplicate skin or Audio Insert task")
    prior = [item for item in completed if item.get("name") == NAME]
    if len(prior) > 1 or (prior and any(task in remaining for task in (SKIN_TASK, INSERT_TASK))):
        raise ValueError("skin/Audio Insert checkpoint conflicts with roadmap state")
    if not prior and any(task not in remaining for task in (SKIN_TASK, INSERT_TASK)):
        raise ValueError("expected both skin and Audio Insert tasks to remain open")

    skins["project_status"] = NEW_SKIN_STATUS
    insert["project_status"] = NEW_INSERT_STATUS
    roadmap["remaining"] = [task for task in remaining if task not in (SKIN_TASK, INSERT_TASK)]
    add_record(completed)
    add_record(active)
    result["updated"] = DATE
    return result


def require_published_implementation() -> None:
    if git("symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"], cwd=ROOT, check=True, capture_output=True, text=True)


def write_state_atomically(state: dict[str, object]) -> None:
    fd, name = tempfile.mkstemp(prefix=f".{STATE_PATH.name}.", suffix=".tmp", dir=STATE_PATH.parent)
    temp = Path(name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
            json.dump(state, output, ensure_ascii=False, indent=2)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(temp, STATE_PATH)
        directory = os.open(STATE_PATH.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    except BaseException:
        try:
            temp.unlink()
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("plan", "apply", "verify"))
    stage = parser.parse_args().stage
    require_published_implementation()
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(current)
    if stage == "plan":
        roadmap = unique_record(current["completed_checkpoints"], ROADMAP_NAME)
        print(f"Record: {NAME}")
        print(f"Implementation: {IMPLEMENTATION_COMMIT}")
        print(f"Completed records: {len(current['completed_checkpoints'])} -> {len(updated['completed_checkpoints'])}")
        print(f"Active records: {len(current['active_goal_checkpoints'])} -> {len(updated['active_goal_checkpoints'])}")
        print(f"Roadmap tasks closed: {sum(task in roadmap['remaining'] for task in (SKIN_TASK, INSERT_TASK))}")
        print("Independent research queue and both research cursors are preserved.")
        return 0
    if stage == "verify":
        if updated != current:
            raise ValueError("ToneGrid skin/Audio Insert checkpoint is not recorded")
        print(f"Verified {NAME}; independent research queues and cursors remain preserved.")
        return 0
    if updated != current:
        write_state_atomically(updated)
    print(f"Recorded {NAME} from implementation {IMPLEMENTATION_COMMIT}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
