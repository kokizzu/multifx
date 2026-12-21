#!/usr/bin/env python3
"""Record the policy-based deferral of YouTube backing-video synchronization."""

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
NAME = "ToneGrid source adoption — YouTube backing-video sync policy deferral"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
VIDEO_SOURCE_PATHS = [
    "Source/Shared/Media/VideoContent.h",
    "Source/Shared/Media/VideoPlayer.h",
    "Source/Modules/Record/YouTube/YouTubeReference.h",
    "Source/Modules/Record/YouTube/YouTubeBridgeScript.h",
]
VIDEO_SOURCE_BLOBS = [
    "3aa7c768422b62c26487b24ca744afca82496a4f",
    "01e3afd6158c3a1a3dbff465ae08879031dce569",
    "eaeb8b878279334b0bb66ed05b2fe7bf0917aafd",
    "3677df093870aa353b47b271d34b23fdbb385cf5",
]
SOURCE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}"
POLICY_URL = "https://developers.google.com/youtube/terms/developer-policies"
MFK_URL = "https://developers.google.com/youtube/data/guides/made_for_kids_status"
VIDEOS_LIST_URL = "https://developers.google.com/youtube/data/reference/rest/v3/videos/list"

OLD_STATUS = (
    "Multifx supports local backing audio and an offline session backing "
    "lane/mixer but has no video player or backing-video synchronization."
)
NEW_STATUS = (
    "Embedded YouTube reference/sync is deferred: current Developer Policies "
    "require checking each video's Made-for-Kids status before embedding and "
    "applying required child-privacy behavior. Public `videos.list` status "
    "lookup requires an API Project credential; this repository has no "
    "Multifx-owned YouTube API Project/credential or privacy/terms acceptance "
    "flow. No iframe, API request, URL persistence, or remote media path is "
    "added. Existing local backing WAV storage and offline mixing remain "
    "audio-only. Reconsider after project-owned credentials, user-facing "
    "privacy/terms and consent, and Made-for-Kids handling are established."
)
VIDEO_REMAINING_TASK = (
    "Evaluate an explicit user-URL backing-video reference for the local session "
    "backing lane; retain audio-only operation and require safe host validation, "
    "user initiation, synchronization tests, and content/provider policy review "
    "before enabling network playback."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "ToneGrid source adoption / remote backing-video sync deferral",
    "source_revision": {
        "branch": "main",
        "commit": TONEGRID_MAIN,
        "tree": TONEGRID_TREE,
        "paths": VIDEO_SOURCE_PATHS,
        "blob_shas": VIDEO_SOURCE_BLOBS,
        "verified_at": DATE,
    },
    "feature": (
        "Record a concrete no-embed/no-sync decision for the pinned ToneGrid "
        "YouTube backing-video workflow until Multifx can satisfy current "
        "YouTube API identity, Made-for-Kids, privacy, and consent requirements."
    ),
    "project_controls": {
        "decision": "Deferred; this checkpoint adds no video feature or network request.",
        "reason": (
            "YouTube Developer Policies require an API client to look up the "
            "Made-for-Kids status of each video before embedding and apply the "
            "required child-privacy behavior. The documented status lookup uses "
            "the YouTube Data API `videos.list` method and requires an API key "
            "for a public video-ID query. API credentials must belong to the "
            "API client/project and must not be embedded in this open-source repository."
        ),
        "absent_project_requirements": (
            "No Multifx-owned YouTube API Project/credential, product privacy/terms "
            "acceptance flow, or Made-for-Kids-specific privacy handling is present."
        ),
        "audio_only_fallback": (
            "Keep existing local backing WAV attachments, browser storage, and "
            "offline session mixing usable without loading an iframe or sending a "
            "video URL to a remote service."
        ),
    },
    "verification": {
        "official_policy": (
            "The current YouTube Developer Policies require Made-for-Kids status "
            "lookup for every embedded video and child-privacy treatment for MFK "
            "videos. The official guide calls `videos.list` with the id and status "
            "parts; public ID queries require an API key."
        ),
        "project_review": (
            "README records the specific credential/privacy blocker and audio-only "
            "fallback. No app code, iframe, API call, URL storage, or credentials "
            "were added. Existing local backing persistence and offline rendering "
            "remain unchanged."
        ),
        "audio_boundary": (
            "0% callback DSP, 0 B callback audio storage, no ADC/DAC or endpoint "
            "conversion, and no effect-switch behavior changes."
        ),
    },
    "remaining": [
        "Reopen only after an app-specific API Project and credentials, a user-facing privacy/terms and consent flow, and compliant Made-for-Kids lookup/handling are established; then validate YouTube play/pause/seek, drift, stale callbacks, errors, and audio-only fallback before enabling any embed.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            *[f"{SOURCE}/{path}" for path in VIDEO_SOURCE_PATHS],
            POLICY_URL,
            MFK_URL,
            VIDEOS_LIST_URL,
        ]
    },
    "qualification": (
        "This is a compliance-based project deferral, not a claim that local audio "
        "or the ToneGrid video behavior was tested in Multifx. ToneGrid source is "
        "AGPL-3.0-only and its video/media assets retain separate terms; no source "
        "code, video, or assets were copied or loaded."
    ),
    "implementation_commit": None,
    "status": (
        "Remote YouTube embed/sync is explicitly deferred. No YouTube player or API "
        "request is present; the existing session backing lane and local audio-only "
        "workflow remain available. Reconsider after project-owned API credentials, "
        "privacy/terms consent, and Made-for-Kids handling are established."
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
            raise ValueError(f"{key} changed; inspect before recording this deferral")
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
    video = extensions.get("video_reference")
    if not isinstance(video, dict):
        raise ValueError("pinned video source finding is missing")
    if video.get("paths") != VIDEO_SOURCE_PATHS or video.get("blob_shas") != VIDEO_SOURCE_BLOBS:
        raise ValueError("pinned ToneGrid video source changed; re-audit before updating")
    status = video.get("project_status")
    if status not in (OLD_STATUS, NEW_STATUS):
        raise ValueError("existing video project status differs; inspect before updating")

    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining tasks must remain a string list")
    task_matches = [item for item in remaining if item == VIDEO_REMAINING_TASK]
    if len(task_matches) > 1:
        raise ValueError("duplicate YouTube video roadmap task found")
    completed_matches = [item for item in completed if item.get("name") == NAME]
    if completed_matches and task_matches:
        raise ValueError("video deferral checkpoint exists while roadmap task is open")
    if not completed_matches and len(task_matches) != 1:
        raise ValueError("expected exactly one open YouTube video roadmap task")

    video["project_status"] = NEW_STATUS
    if task_matches:
        roadmap["remaining"] = [item for item in remaining if item != VIDEO_REMAINING_TASK]
    update_record_list(completed)
    update_record_list(active)
    result["updated"] = DATE
    return result


def require_published_main() -> None:
    if git("symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    if git("rev-parse", "HEAD") != git("rev-parse", "origin/main") or \
            git("rev-parse", "HEAD") != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize origin/main before ledger work")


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
    require_published_main()
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(current)
    if stage == "plan":
        print(f"Record: {NAME}")
        print(f"Completed records: {len(current['completed_checkpoints'])} -> {len(updated['completed_checkpoints'])}")
        print(f"Active records: {len(current['active_goal_checkpoints'])} -> {len(updated['active_goal_checkpoints'])}")
        print("Remove one blocked video task; keep the other roadmap gaps and research cursors.")
        return 0
    if stage == "verify":
        if updated != current:
            raise ValueError("YouTube video deferral checkpoint is not recorded")
        print(f"Verified {NAME}; audio-only fallback and independent cursors remain recorded.")
        return 0
    if updated != current:
        write_state_atomically(updated)
    print(f"Recorded {NAME}; no YouTube request or playback feature was added.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
