#!/usr/bin/env python3
"""Record the published bounded browser session-mix checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_session_manifest_checkpoint as manifest


ROOT = manifest.ROOT
STATE_PATH = manifest.STATE_PATH
DATE = "2026-12-21"
NAME = "ToneGrid source adoption — bounded browser session timeline mixer"
IMPLEMENTATION_COMMIT = "03d6574d6739505e9aaf3583df9cbbabc681c2c0"
TONEGRID_REVISION = manifest.TONEGRID_REVISION
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}"
SOURCES = [
    f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
    f"{SOURCE_BASE}/Source/Modules/Record/Model/RecordSession.h",
    f"{SOURCE_BASE}/Source/Modules/Record/Audio/OfflineGuitarRenderer.h",
]

PROJECT_CONTROLS_APPENDIX = (
    " The browser also has a bounded offline session-timeline mixer for up to "
    "two existing guitar tracks. It validates selected processed PCM16 WAV "
    "metadata, mixes integer-frame source/timeline ranges, applies per-track "
    "gain, and exports an explicit half-open range. Fixed 4096-frame work "
    "uses at most 65536 bytes of source, Int32 accumulation, and output sample "
    "workspace; exports are limited to five minutes. This API has no live "
    "callback DSP or conversion work and is not a user-facing editor, "
    "dedicated backing-track type, or full-session persistence path."
)
DOCUMENTATION_APPENDIX = (
    " The separately recorded browser session mix API processes at most two "
    "validated timeline tracks using 4096-frame chunks and at most 65536 bytes "
    "of sample workspace. Its default per-track gain is unity for one track or "
    "0.5 for two, with explicit range export and counted saturation. The six "
    "focused Node tests include a local 512-frame Guitar-TECHS slice and a "
    "generated mono take. UI wiring, a dedicated backing-track type, full "
    "session persistence, full-duration throughput/Blob-heap measurement, and "
    "Windows/Linux/Android session parity remain open."
)
STATUS = (
    f"The bounded offline browser session mixer is published in "
    f"{IMPLEMENTATION_COMMIT}. Its six focused Node tests pass, alongside the "
    "existing timeline renderer and session codec/manifest/document/snapshot "
    "checks. It mixes up to two existing guitar timeline tracks in 4096-frame "
    "chunks with at most 65536 bytes of sample workspace and a five-minute "
    "export limit. User-facing editor wiring, a dedicated backing-track type, "
    "full-session persistence, native Windows/Linux/Android session parity, "
    "and full-duration browser heap/throughput measurements remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": "Node test runtime; local prerecorded Guitar-TECHS guitar DI plus generated mono PCM16 test data.",
    "feature": (
        "Mix up to two validated browser session timeline tracks at integer "
        "frame offsets and export one explicitly selected half-open range."
    ),
    "category": "browser RECORD session timeline mix",
    "source_revision": {"main": TONEGRID_REVISION, "checked_at": DATE},
    "documented_controls": (
        "The pinned ToneGrid source has a RECORD module and offline render "
        "code. This project checkpoint records only an independently "
        "implemented browser API and does not assert ToneGrid session-file, "
        "mixer, effect, or sound parity."
    ),
    "project_controls": (
        "`renderSessionMixWav` accepts a validated session document, verified "
        "take metadata, local processed PCM16 WAV blobs, optional per-track "
        "gain from 0 to 2, and an explicit half-open frame range. It supports "
        "the current two guitar track IDs, preserves stereo or duplicates "
        "mono, outputs silence in timeline gaps, saturates output safely, and "
        "reports clipped samples. Defaults are unity for one active track and "
        "0.5 for each of two tracks. No limiter or normalization is applied."
    ),
    "verification": {
        "tests": (
            "`make -s test-session-project-mix` passes 6/6, covering source "
            "offsets, gaps, half-open ranges, single/two-track defaults, "
            "gain bounds, clipping, metadata rejection, the 4096-frame chunk "
            "boundary, and a local 512-frame Guitar-TECHS DI slice. "
            "`make -s test-session-project-render` passes 5/5. "
            "`make -s test-session-recorder-codec` passes recorder codec 13, "
            "manifest 7, session document 7, tone snapshot 3, and renderer 5 "
            "tests plus the existing recorder ring-copy benchmark."
        ),
        "resources_and_audio_boundary": (
            "The mixer processes after capture in 4096-frame blocks with at "
            "most 65536 bytes of source, Int32 accumulator, and destination "
            "sample workspace. Exports are limited to 300 seconds: "
            "57600044 bytes at 48 kHz stereo and 230400044 bytes at 192 kHz "
            "stereo. Full-duration throughput and browser Blob heap peak are "
            "unmeasured. The API adds 0% live callback DSP, callback audio "
            "memory, endpoint conversion, or live-path latency. It does not "
            "run the effect chain or convert each effect."
        ),
        "documentation": (
            "`make -s test-docs` verifies 326 source requirements and 354 "
            "tracked rows; `make -s research-verify`, the guarded checkpoint "
            "tests, JSON parsing, and `git diff --check` pass."
        ),
    },
    "remaining": [
        "Wire the mix API into a user-facing browser session editor and export controls.",
        "Add a dedicated backing-track timeline identity and test mixed guitar/backing sessions.",
        "Add full-session persistence and saved tone-graph reconstruction.",
        "Measure full-duration mix throughput and browser Blob/heap peak; add native Windows/Linux/Android session workflows.",
        "Human listening and physical endpoint/device behavior remain manual.",
    ],
    "official_sources": {"urls": SOURCES},
    "source_urls": SOURCES,
    "qualification": (
        "This offline PCM16 timeline mixer is independently authored and is "
        "not ToneGrid code, mixer, session format, DSP, or sound parity. "
        "ToneGrid's original application code is AGPL-3.0-only and third-party "
        "content has separate terms; no ToneGrid code, capture, backing audio, "
        "or other asset was copied or bundled."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def roadmap(state: dict[str, object]) -> dict[str, object]:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [record for record in records if isinstance(record, dict) and
               record.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("the full-source roadmap record is missing or duplicated")
    return matches[0]


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [record for record in records if isinstance(record, dict) and
               record.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate session-mix records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing session-mix record differs; inspect it")
    return matches[0]


def append_once(value: object, appendix: str, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"roadmap {label} must remain a string")
    count = value.count(appendix)
    if count == 0:
        return value + appendix
    if count == 1:
        return value
    raise ValueError(f"duplicate session-mix appendix in roadmap {label}")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    records = source.get("completed_checkpoints")
    queue = source.get("next_research")
    if not isinstance(records, list) or not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("research records or independent 19-item queue are malformed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    roadmap_record = roadmap(source)
    inventory = roadmap_record.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != TONEGRID_REVISION:
        raise ValueError("pinned ToneGrid source revision changed; re-audit first")
    existing = matching_record(source)
    verification = roadmap_record.get("verification")
    history = roadmap_record.get("status_history")
    current_status = roadmap_record.get("status")
    if not isinstance(verification, dict) or not isinstance(history, list) or \
            not isinstance(current_status, str):
        raise ValueError("roadmap status, history, or verification is malformed")

    if existing is not None:
        if PROJECT_CONTROLS_APPENDIX not in str(roadmap_record.get("project_controls")) or \
                DOCUMENTATION_APPENDIX not in str(verification.get("documentation")) or \
                verification.get("browser_session_mix") != STATUS or current_status != STATUS:
            raise ValueError("session-mix record exists without its roadmap update")
        return copy.deepcopy(source)

    result = copy.deepcopy(source)
    updated_roadmap = roadmap(result)
    updated_roadmap["project_controls"] = append_once(
        updated_roadmap.get("project_controls"), PROJECT_CONTROLS_APPENDIX,
        "project_controls",
    )
    updated_verification = updated_roadmap["verification"]
    updated_verification["browser_session_mix"] = STATUS
    updated_verification["documentation"] = append_once(
        updated_verification.get("documentation"), DOCUMENTATION_APPENDIX,
        "documentation",
    )
    if updated_roadmap["status"] != STATUS:
        updated_roadmap["status_history"].append({
            "date": DATE, "status": updated_roadmap["status"],
        })
        updated_roadmap["status"] = STATUS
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
        raise ValueError("published session-mix research checkpoint is not recorded")
    print(
        "Verified published ToneGrid session-mix checkpoint; "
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
        print("Session-mix checkpoint already recorded; no state changed.")
        return 0
    if action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one checkpoint ({len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}) and append its roadmap summary"
        )
        print("will preserve the source pin, both cursors, and the 19-item research queue")
    else:
        manifest.paired.processed_only.v3.v2.write_atomic(
            STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded browser session mix {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
