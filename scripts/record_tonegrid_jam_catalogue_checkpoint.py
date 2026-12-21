#!/usr/bin/env python3
"""Record the published project-authored JAM metadata catalogue checkpoint."""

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
DATE = "2026-12-21"
NAME = "ToneGrid JAM user-authored metadata catalogue"
IMPLEMENTATION_COMMIT = "db789a19df509cd9fc2b12685ef618a9e86b6ad0"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
EXPECTED_QUEUE_SIZE = 19
SOURCE_URLS = [
    f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Modules/Jam/Model/JamCatalogue.h",
    f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
    "https://www.tonegrid.net/documentation/",
]

VERIFICATION = {
    "parser_storage": (
        "make -s test-jam-catalogue passes 9/9 tests for strict v1 JSON, key/scale compatibility, "
        "field/type/URL/filename bounds, unique IDs, 2,000-entry and UTF-8 byte limits, and "
        "preservation of the old storage value on invalid or failed writes."
    ),
    "browser": (
        "make -s web-test-jam-tracks passes in HeadlessChrome with generated local WAVs, "
        "metadata-only import/export, invalid-import preservation, explicit file attachment, "
        "XSS-safe text, persistence across remount, local search, 100-row pagination, playback, "
        "loops, and object-URL cleanup."
    ),
    "resource_boundary": (
        "The JSON document is limited to 512 KiB and 2,000 entries; at most 100 catalogue rows "
        "are rendered at once. Browser automation observes zero fetches, zero AudioContext "
        "creation, zero added effect buffers/state, and 0% guitar DSP callback load. Browser heap "
        "use and phone/tablet UI latency are not measured."
    ),
    "audio_boundary": (
        "Audio bytes remain in explicitly selected local files and are not copied to catalogue "
        "storage or export. The media element is outside the guitar effect graph; the graph keeps "
        "one endpoint decode to Float32 and one final endpoint encode with no per-effect ADC/DAC "
        "or PCM conversion."
    ),
}

ROADMAP_SUMMARY = {
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Published project-authored browser-local metadata catalogue; audio attachment remains "
        "an explicit local file choice. Phone/tablet and screen-reader checks remain open."
    ),
    "verification": VERIFICATION,
    "remaining": [
        "Physical phone/tablet layout and screen-reader checks remain open.",
        "No remote audio/catalogue, automatic key analysis, or native/Android catalogue parity is implemented.",
    ],
}

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": "Node.js v24.18.0 and HeadlessChrome 151 with generated local WAV files.",
    "feature": "A bounded, project-authored local JSON catalogue for backing-track metadata.",
    "category": "Application workflow / JAM",
    "source_revision": {"commit": TONEGRID_REVISION},
    "documented_controls": (
        "The pinned ToneGrid JAM catalogue source and Manual v1.1.62 section 12 describe a "
        "backing-track workflow with metadata and filtering. This project record is independently "
        "authored and does not adopt ToneGrid's schema or catalogue content."
    ),
    "project_controls": (
        "Version-1 JSON stores at most 2,000 user-authored entries and 512 KiB. Required IDs, "
        "titles, and styles are bounded; canonical keys and supported suggested scales match the "
        "project fretboard. Optional HTTPS references are inert text. Imports merge by stable ID, "
        "exports contain metadata only, and each local audio file must be selected explicitly. "
        "Filename hints never reopen files. Search filters metadata and the interface initially "
        "renders at most 100 catalogue rows."
    ),
    "verification": VERIFICATION,
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "No ToneGrid source code, schema, catalogue entries, audio, preset, or media is copied or "
        "bundled. This is a project-authored metadata workflow, not full JAM or content parity."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Implementation commit {IMPLEMENTATION_COMMIT} is published and freshly verified on "
        "origin/main. Parser/storage tests pass 9/9; the HeadlessChrome player test covers import, "
        "export, explicit audio attachment, search, pagination, zero network activity, and 0% "
        "guitar DSP callback load. Phone/tablet, screen-reader, and target-device UI performance "
        "checks remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def validate_state(source: dict[str, object]) -> tuple[list[dict[str, object]], dict[str, object], dict[str, object]]:
    if not isinstance(source.get("current_checkpoint"), dict):
        raise ValueError("current_checkpoint must remain an object")
    if not isinstance(source.get("latest_audit"), dict):
        raise ValueError("latest_audit must remain an object")
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != EXPECTED_QUEUE_SIZE:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    records = source.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must be a list of objects")
    roadmaps = [item for item in records if item.get("name") == ROADMAP_NAME]
    if len(roadmaps) != 1:
        raise ValueError("expected exactly one full-source ToneGrid roadmap record")
    roadmap = roadmaps[0]
    if not isinstance(roadmap.get("remaining"), list) or not all(
        isinstance(item, str) for item in roadmap["remaining"]
    ):
        raise ValueError("ToneGrid roadmap remaining items must remain a list of text")
    audit = roadmap.get("jam_learn_audit")
    if not isinstance(audit, dict) or not isinstance(audit.get("jam_guide"), dict):
        raise ValueError("ToneGrid JAM guide audit changed; inspect before applying")
    return records, roadmap, audit["jam_guide"]


def matching_record(source: dict[str, object]) -> dict[str, object] | None:
    records = source.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in records if isinstance(item, dict) and item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate JAM metadata catalogue records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("an existing JAM catalogue record differs; inspect before replacing")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    records, _, guide = validate_state(source)
    existing = matching_record(source)
    existing_summary = guide.get("backing_track_catalogue")
    if existing is not None:
        if existing_summary != ROADMAP_SUMMARY:
            raise ValueError("published JAM catalogue record exists but roadmap details differ")
        return copy.deepcopy(source)
    if existing_summary is not None:
        raise ValueError("JAM catalogue roadmap details exist without the matching history record")

    result = copy.deepcopy(source)
    updated_records, _, updated_guide = validate_state(result)
    updated_records.insert(0, copy.deepcopy(RECORD))
    updated_guide["backing_track_catalogue"] = copy.deepcopy(ROADMAP_SUMMARY)
    result["updated"] = DATE
    return result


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


def write_atomic(path: Path, value: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(value)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state(source: dict[str, object]) -> None:
    if matching_record(source) is None:
        raise ValueError("JAM metadata catalogue research record has not been added")
    _, _, guide = validate_state(source)
    if guide.get("backing_track_catalogue") != ROADMAP_SUMMARY:
        raise ValueError("ToneGrid JAM catalogue roadmap summary is incomplete")
    if len(source["next_research"]) != EXPECTED_QUEUE_SIZE:
        raise ValueError("the independent 19-item research queue changed")
    print(
        "Verified published JAM metadata catalogue record; "
        f"completed={len(source['completed_checkpoints'])}, "
        f"queue={len(source['next_research'])}, independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_implementation()
    source = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(source)
    if args.action == "verify":
        verify_state(source)
    elif updated == source:
        print("ToneGrid JAM metadata catalogue record is already applied; no state changed.")
    elif args.action == "plan":
        print(f"implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will append one JAM metadata-catalogue record and preserve the independent "
            f"{EXPECTED_QUEUE_SIZE}-item queue/cursors"
        )
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded published ToneGrid JAM metadata catalogue commit {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
