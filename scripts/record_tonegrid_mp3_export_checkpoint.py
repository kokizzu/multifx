#!/usr/bin/env python3
"""Record the published optional MP3 session-export checkpoint."""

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
NAME = "ToneGrid source adoption — optional native MP3 session export"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
IMPLEMENTATION_COMMIT = "40a0232a3afffcb3ddd3f3146351ba6129464f08"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
MP3_SOURCE_BLOB = "c477b12d31d8e40c554aa96e3df9e1b06bfa4f03"
SOURCE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}"

OLD_STATUS = (
    "Multifx exports PCM16 WAV; MP3 input decoding in browser JAM is not MP3 "
    "encoding. Optional native encoding remains unimplemented."
)
NEW_STATUS = (
    "Published optional native offline export via `make export-mp3` with an "
    "explicit absolute user-installed LAME executable. It accepts bounded mono "
    "or stereo PCM16 WAV, requests CBR 256 kbit/s, validates a complete MPEG "
    "Layer III frame stream, stages output beside the destination, supports "
    "cancellation, preserves the WAV, and never replaces an existing target. "
    "Linux automated tests pass; native Windows execution with a user-provided "
    "LAME .exe remains a manual smoke check. No encoder is downloaded or bundled."
)
MP3_REMAINING_TASK = (
    "Add optional native MP3 export only with an explicit user-installed encoder "
    "path; validate staged output and preserve the WAV/destination on failure, "
    "cancellation, invalid output, and overwrite conflicts. Do not download or "
    "bundle an encoder."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "ToneGrid source adoption / offline session export",
    "source_revision": {
        "branch": "main",
        "commit": TONEGRID_MAIN,
        "tree": TONEGRID_TREE,
        "source_path": "Source/Core/Mp3Encoder.h",
        "blob_sha": MP3_SOURCE_BLOB,
        "verified_at": DATE,
    },
    "feature": (
        "Add optional native offline PCM16 WAV-to-MP3 export through an explicitly "
        "selected user-installed LAME executable. Encoding happens after rendering, "
        "outside the audio callback and outside the shared Float32 effect chain."
    ),
    "project_controls": {
        "command": "make export-mp3 MP3_INPUT=<wav> MP3_OUTPUT=<new.mp3> MP3_ENCODER=<absolute executable path>",
        "defaults": "Requests CBR 256 kbit/s; no encoder is bundled, installed, or downloaded.",
        "input_bounds": "Existing mono/stereo PCM16 WAV, five minutes maximum, 64 MiB maximum, supported common sample rates.",
        "publication": "Encode to a hidden same-directory temporary; validate bounded MPEG Layer III frames; publish without replacing an existing destination.",
        "platforms": "Linux requires an absolute executable path with execute permission. Windows requires an absolute .exe path and has an atomic no-replace rename fallback if hard-link publication is unavailable.",
        "audio_callback": "0% callback DSP, 0 B callback audio storage, and no endpoint conversion. External encoder process CPU is not measured.",
    },
    "verification": {
        "focused": (
            "`make -s test-mp3-export` passes eight automated tests for CBR arguments, "
            "paths with spaces, WAV preservation, existing-target protection, "
            "encoder failure, malformed/truncated output, cancellation, temporary "
            "cleanup, rejected input, and the Windows no-hardlink fallback route."
        ),
        "docs": "`make -s test-docs` verifies 325 source requirements and 354 tracked rows.",
        "publication": f"Implementation {IMPLEMENTATION_COMMIT} is published on origin/main.",
        "windows": "The platform-neutral route and Windows fallback selection are automated; native Windows execution with a real user-provided LAME executable was not run.",
    },
    "remaining": [
        "Run the native Windows MP3 export smoke check with an explicitly user-provided LAME .exe and verify no-replace behavior on a Windows filesystem.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            f"{SOURCE}/Source/Core/Mp3Encoder.h",
        ]
    },
    "qualification": (
        "The exporter and its tests are project-authored. This does not copy ToneGrid "
        "code or assets and makes no ToneGrid encoder/DSP parity claim. The encoder "
        "must be obtained and selected by the user under its applicable terms. Native "
        "Windows execution and encoder process CPU are unverified/unmeasured."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Optional native MP3 session export is published in {IMPLEMENTATION_COMMIT}. "
        "All eight focused Linux tests and the repository documentation check pass. "
        "No audio callback or shared Float32 route work is added; native Windows "
        "execution with a user-provided LAME .exe remains manual."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def unique_record(records: list[dict[str, object]], name: str) -> dict[str, object]:
    matches = [item for item in records if item.get("name") == name]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one {name} record")
    return matches[0]


def validate_shape(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        record = state.get(key)
        if not isinstance(record, dict) or record.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before recording this checkpoint")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("the active research base changed; inspect before recording")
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


def update_record_list(records: list[dict[str, object]]) -> None:
    matches = [item for item in records if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError(f"duplicate {NAME} records found")
    if matches:
        if matches[0] != RECORD:
            raise ValueError(f"existing {NAME} record differs; inspect it")
        return
    records.insert(0, copy.deepcopy(RECORD))


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_shape(source)
    result = copy.deepcopy(source)
    completed = result["completed_checkpoints"]
    active = result["active_goal_checkpoints"]
    roadmap = unique_record(completed, ROADMAP_NAME)
    inventory = roadmap.get("source_inventory")
    if not isinstance(inventory, dict):
        raise ValueError("ToneGrid source inventory is missing")
    if inventory.get("revision") != TONEGRID_MAIN or inventory.get("tree") != TONEGRID_TREE:
        raise ValueError("pinned ToneGrid source changed; re-audit before updating")
    extensions = inventory.get("source_extensions")
    if not isinstance(extensions, dict):
        raise ValueError("ToneGrid source extensions are missing")
    mp3_source = extensions.get("mp3_export")
    if not isinstance(mp3_source, dict):
        raise ValueError("pinned MP3 source finding is missing")
    if mp3_source.get("path") != "Source/Core/Mp3Encoder.h" or mp3_source.get("blob_sha") != MP3_SOURCE_BLOB:
        raise ValueError("pinned MP3 source file changed; re-audit before updating")
    status = mp3_source.get("project_status")
    if status not in (OLD_STATUS, NEW_STATUS):
        raise ValueError("existing MP3 project status differs; inspect before updating")

    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining tasks must remain a string list")
    matches = [item for item in remaining if item == MP3_REMAINING_TASK]
    if len(matches) > 1:
        raise ValueError("duplicate MP3 export roadmap task found")
    existing = [item for item in completed if item.get("name") == NAME]
    if existing and len(matches) != 0:
        raise ValueError("MP3 checkpoint exists while its roadmap task is still open")
    if not existing and len(matches) != 1:
        raise ValueError("expected exactly one open MP3 export roadmap task")

    mp3_source["project_status"] = NEW_STATUS
    if matches:
        roadmap["remaining"] = [item for item in remaining if item != MP3_REMAINING_TASK]
    update_record_list(completed)
    update_record_list(active)
    result["updated"] = DATE
    return result


def require_published_implementation() -> None:
    if git("symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and verify the pushed main branch before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def write_state_atomically(state: dict[str, object]) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{STATE_PATH.name}.", suffix=".tmp", dir=STATE_PATH.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as output:
            json.dump(state, output, ensure_ascii=False, indent=2)
            output.write("\n")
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
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(current)
    if stage == "plan":
        print(f"Record: {NAME}")
        print(f"Published implementation: {IMPLEMENTATION_COMMIT}")
        print(f"Completed records: {len(current['completed_checkpoints'])} -> {len(updated['completed_checkpoints'])}")
        print(f"Active records: {len(current['active_goal_checkpoints'])} -> {len(updated['active_goal_checkpoints'])}")
        print("Remove one completed MP3 task; keep the other ToneGrid tasks and independent queues.")
        return 0
    if stage == "verify":
        if updated != current:
            raise ValueError("MP3 export checkpoint is not recorded")
        print(f"Verified {NAME}; independent queues and cursors preserved.")
        return 0
    if updated != current:
        write_state_atomically(updated)
    print(f"Recorded {NAME} from implementation {IMPLEMENTATION_COMMIT}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
