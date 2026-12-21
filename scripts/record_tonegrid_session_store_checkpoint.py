#!/usr/bin/env python3
"""Record the published bounded browser session-project persistence checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_session_backing_checkpoint as backing
import record_tonegrid_session_manifest_checkpoint as manifest


ROOT = manifest.ROOT
STATE_PATH = manifest.STATE_PATH
DATE = "2026-12-21"
NAME = "ToneGrid source adoption — bounded browser session-project persistence"
IMPLEMENTATION_COMMIT = "24251e9358dcc2fe70284b92844a4f3dc4ddedd5"
TONEGRID_REVISION = manifest.TONEGRID_REVISION
ROADMAP_NAME = backing.ROADMAP_NAME
EXPECTED_QUEUE_SIZE = 19
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}"
SOURCES = [
    f"{SOURCE_BASE}/Source/Modules/Record/Model/RecordSession.h",
    f"{SOURCE_BASE}/Source/Modules/Record/RecordController.h",
    f"{SOURCE_BASE}/Source/Modules/Record/Audio/OfflineGuitarRenderer.h",
]

PROJECT_CONTROLS_APPENDIX = (
    " Browser IndexedDB now has a bounded session-project store for validated "
    "v1/v2 session documents, take manifests, dry/processed WAV attachments, "
    "per-take tone snapshots, and referenced backing WAVs. Project and summary "
    "records update in one transaction; invalid or over-quota saves leave the "
    "previous record intact. The store allows 16 projects and caps aggregate "
    "and per-project bytes at 1 GiB. It is a storage API, not an editor, "
    "automatic-save flow, complete tone-graph reconstruction, or native-host "
    "session route."
)
DOCUMENTATION_APPENDIX = (
    " Bounded browser session-project persistence is published in "
    f"{IMPLEMENTATION_COMMIT}. Five Node store tests and 12 real-IndexedDB "
    "HeadlessChrome checks pass, alongside session document, backing, mix, "
    "render, recorder codec, and documentation checks. The store retains "
    "validated documents, manifests, paired WAVs, take snapshots, and backing "
    "WAV attachments in one transaction with 16-project and 1-GiB bounds. "
    "It adds 0% callback DSP and no callback buffers or endpoint conversions. "
    "User-facing editing/automatic save, full graph reconstruction, full-"
    "duration browser memory/throughput, and Windows/Linux/Android session "
    "routes remain open."
)
STATUS = (
    f"Bounded browser session-project persistence is published in {IMPLEMENTATION_COMMIT}. "
    "Five Node store tests and 12 real-IndexedDB HeadlessChrome checks pass, "
    "with the existing document, backing, mix, render, recorder, and docs "
    "regressions. The store atomically saves validated session documents, "
    "take manifests and WAV attachments, per-take tone snapshots, and backing "
    "WAVs, capped at 16 projects and 1 GiB aggregate/per project. It adds 0% "
    "callback DSP, no callback buffers, and no live endpoint conversion. "
    "User-facing session editing and automatic save, complete tone-graph "
    "reconstruction, full-duration browser memory/throughput, and native "
    "Windows/Linux/Android session routes remain open."
)
RECORDING_REMAINING = (
    "Continue RECORD expansion beyond the published paired browser WAVs, "
    "bounded offline v1/v2 session documents, single-track timeline "
    "reconstruction, two-guitar/backing offline mix, explicit range export, "
    "recording-start tone snapshot, and bounded browser project-storage API. "
    "User-facing editing and automatic save, complete tone-graph reconstruction, "
    "multi-track recording UX, full-duration browser heap/throughput measurement, "
    "native Windows/Linux/Android session routes, and manual picker/device checks "
    "remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": "HeadlessChrome 151 with real IndexedDB; local browser test fixtures.",
    "feature": (
        "Persist and reopen a bounded browser session project with validated "
        "timeline metadata, take manifests, WAV attachments, tone snapshots, "
        "and referenced backing WAVs."
    ),
    "category": "browser RECORD session-project persistence",
    "source_revision": {"commit": TONEGRID_REVISION},
    "documented_controls": (
        "Pinned ToneGrid source documents a session model, recording controller, "
        "and offline renderer. This independent browser store persists the "
        "project's bounded v1/v2 document and attachments; it does not claim "
        "ToneGrid file-format or workflow parity."
    ),
    "project_controls": (
        "A separate IndexedDB database stores a project record and summary "
        "index in one transaction. Save/open validates the v1/v2 document, "
        "exact attachment/reference sets, take-manifest and tone-snapshot "
        "metadata, PCM16 WAV headers, and backing-WAV metadata. Limits are "
        "16 projects and 1 GiB aggregate and per project; the existing backing "
        "limits remain eight files, 128 MiB each, 512 MiB aggregate, and five "
        "minutes per source. Invalid, missing, mismatched, or over-quota saves "
        "do not replace an existing project. This API is not wired to a "
        "user-facing editor or automatic-save flow and does not reconstruct "
        "the complete tone graph."
    ),
    "verification": {
        "tests": (
            "make -s test-session-project-store passes 5/5 Node tests; "
            "make -s web-test-session-project-store passes 12/12 checks in "
            "HeadlessChrome 151 against real IndexedDB. Coverage includes "
            "create/list/reopen, v1/v2 project retention, dry/processed WAVs, "
            "tone snapshots, backing attachments, invalid references and "
            "metadata, quota rejection, and preserving the prior record after "
            "a failed save. Existing session document/backing/mix/render and "
            "recorder codec regression targets also pass."
        ),
        "documentation": (
            "make -s test-docs verifies 326 requirements / 354 tracked rows; "
            "make -s research-verify, jq empty research-state.json, and "
            "git diff --check pass."
        ),
        "resources_and_audio_boundary": (
            "The browser store is off the audio callback and adds 0% callback "
            "DSP, 0 callback audio-buffer bytes, and 0 endpoint conversions. "
            "The existing WAV-header validation workspace is at most 2,816 B "
            "for 32 paired take headers; this excludes retained IndexedDB/Blob "
            "storage and is not a full-duration heap or throughput measurement. "
            "Storage is bounded to 16 projects and 1 GiB aggregate/per project; "
            "browser quota can be lower and transaction failure preserves the "
            "previous project."
        ),
    },
    "remaining": [
        "Add user-facing session editing and automatic save/reopen controls.",
        "Reconstruct and persist the complete supported tone graph, not only per-take snapshots.",
        "Measure full-duration browser storage/load throughput and retained Blob/heap peak.",
        "Add Windows/Linux/Android session routes and multi-track recording UX.",
        "Manually verify browser file picking, physical endpoints, and listening.",
    ],
    "source_urls": SOURCES,
    "qualification": (
        "No ToneGrid source code, assets, recordings, lesson/media, or session "
        "data was copied. This is a project-authored bounded browser storage "
        "API, not ToneGrid session-format, editor, audio-graph, or application "
        "parity."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def roadmap(source: dict[str, object]) -> dict[str, object]:
    records = source.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in records if isinstance(item, dict) and
               item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one full-source ToneGrid roadmap record")
    return matches[0]


def matching_record(source: dict[str, object]) -> dict[str, object] | None:
    records = source.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in records if isinstance(item, dict) and
               item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate session-project persistence records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing session-project persistence record differs")
    return matches[0]


def append_once(value: object, appendix: str, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"roadmap {label} must remain a string")
    count = value.count(appendix)
    if count > 1:
        raise ValueError(f"duplicate session-project appendix in roadmap {label}")
    return value if count == 1 else value + appendix


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    records = source.get("completed_checkpoints")
    queue = source.get("next_research")
    if not isinstance(records, list) or not isinstance(queue, list) or \
            len(queue) != EXPECTED_QUEUE_SIZE:
        raise ValueError("research records or independent 19-item queue are malformed")
    for key in ("current_checkpoint", "latest_audit", "continuation_cursor",
                "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    roadmap_record = roadmap(source)
    inventory = roadmap_record.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != TONEGRID_REVISION:
        raise ValueError("pinned ToneGrid source revision changed; re-audit first")
    verification = roadmap_record.get("verification")
    history = roadmap_record.get("status_history")
    if not isinstance(verification, dict) or not isinstance(history, list):
        raise ValueError("roadmap verification or status history is malformed")

    existing = matching_record(source)
    if existing is not None:
        workflow = roadmap_record.get("recording_workflow")
        if roadmap_record.get("status") != STATUS or \
                verification.get("browser_session_persistence") != STATUS or \
                verification.get("documentation", "").count(DOCUMENTATION_APPENDIX) != 1 or \
                PROJECT_CONTROLS_APPENDIX not in str(roadmap_record.get("project_controls")) or \
                not isinstance(workflow, dict) or \
                workflow.get("browser_session_persistence") != STATUS or \
                RECORDING_REMAINING not in roadmap_record.get("remaining", []):
            raise ValueError("session-project record exists without complete roadmap update")
        return copy.deepcopy(source)

    if roadmap_record.get("status") != backing.ROADMAP_STATUS:
        raise ValueError("ToneGrid roadmap status changed; inspect before applying")
    remaining = roadmap_record.get("remaining")
    if not isinstance(remaining, list) or remaining.count(backing.NEW_RECORDING_REMAINING) != 1:
        raise ValueError("expected the current open RECORD roadmap item exactly once")
    workflow = roadmap_record.get("recording_workflow")
    if not isinstance(workflow, dict):
        raise ValueError("recording_workflow must remain an object")

    result = copy.deepcopy(source)
    updated_roadmap = roadmap(result)
    updated_roadmap["project_controls"] = append_once(
        updated_roadmap.get("project_controls"), PROJECT_CONTROLS_APPENDIX,
        "project_controls",
    )
    updated_verification = updated_roadmap["verification"]
    updated_verification["browser_session_persistence"] = STATUS
    updated_verification["documentation"] = append_once(
        updated_verification.get("documentation"), DOCUMENTATION_APPENDIX,
        "documentation",
    )
    updated_workflow = updated_roadmap["recording_workflow"]
    updated_workflow["browser_session_persistence"] = STATUS
    updated_workflow["status"] = STATUS
    updated_roadmap["remaining"] = [
        RECORDING_REMAINING if item == backing.NEW_RECORDING_REMAINING else item
        for item in remaining
    ]
    updated_roadmap["status_history"].append({
        "date": DATE, "status": updated_roadmap["status"],
    })
    updated_roadmap["status"] = STATUS
    updated_roadmap["status_checked_at"] = DATE
    result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def require_published_implementation() -> None:
    if git_text("symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    if git_text("remote", "get-url", "origin") not in {
        "ssh://git@github.com/kokizzu/multifx.git",
        "git@github.com:kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx",
    }:
        raise ValueError("origin is not kokizzu/multifx")
    if git_text("rev-parse", "HEAD") != git_text("rev-parse", "FETCH_HEAD") or \
            git_text("rev-parse", "origin/main") != git_text("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published session-project persistence checkpoint is not recorded")
    print(
        "Verified published ToneGrid session-project persistence; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"queue={len(state['next_research'])}, independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if action == "verify":
        verify_state()
        return 0
    if updated == state:
        print("Session-project persistence checkpoint already recorded; no state changed.")
        return 0
    if action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one checkpoint ({len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}) and update the RECORD roadmap"
        )
        print("will preserve the pinned source, independent cursors, and 19-item queue")
    else:
        backing.write_atomic(
            STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded browser session-project persistence {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
