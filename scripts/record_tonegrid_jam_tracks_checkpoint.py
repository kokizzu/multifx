#!/usr/bin/env python3
"""Record the published local-only ToneGrid-inspired JAM player slice."""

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
DATE = "2026-12-17"
NAME = "ToneGrid JAM local backing-track player"
IMPLEMENTATION_COMMIT = "9b7337934ed78774373cb79525c0afa45262e076"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_TREE = f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"
SOURCE_README = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/README.md"
MANUAL_URL = "https://www.tonegrid.net/documentation/"
CURRENT_CHECKPOINT = "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
PENDING_TEXT = (
    "Complete JAM beyond the published scale/key guide: determine an allowed backing-track source or "
    "user-supplied track flow, then implement and verify track filtering/playback and any track-derived "
    "key/scale suggestions. Do not copy ToneGrid catalog or media."
)
OLD_ROADMAP_STATUS = (
    "full JAM backing-track cataloguing, filtering, playback, and track-suggested key/scale workflows remain open."
)
NEW_ROADMAP_STATUS = (
    f"The browser-local user-supplied JAM player is published in {IMPLEMENTATION_COMMIT}; it supports "
    "metadata filtering, separate backing volume, whole-track/A-B loops, and explicit suggestions from "
    "user-entered key/scale metadata. No catalog, automatic key analysis, upload, or cross-session track "
    "storage is included. Physical device and assistive-technology checks remain open."
)
OLD_GUIDE_STATUS = (
    "Project-authored browser scale/key fretboard guide implemented; broader JAM backing-track catalogue, "
    "filtering, playback, and track-suggested key/scale workflows remain open."
)
NEW_GUIDE_STATUS = (
    "Project-authored browser scale/key fretboard guide and local user-supplied backing-track player are "
    "implemented. The player supports metadata filtering, separate volume, whole-track/A-B loops, and "
    "explicit user-entered key/scale suggestions; it does not analyze audio or access a remote catalog. "
    "Physical device, phone/tablet, and screen-reader checks remain open."
)
EXPECTED_QUEUE_SIZE = 19
MANUAL_CHECKS_TEXT = "Manual phone, tablet, and screen-reader checks remain open."
SOURCES = [SOURCE_TREE, SOURCE_README, MANUAL_URL]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": "HeadlessChrome 151 isolated page with generated local WAV files.",
    "feature": "A project-authored, browser-local backing-track player using files selected by the user.",
    "category": "Application workflow / JAM",
    "source_revision": {"commit": TONEGRID_REVISION},
    "documented_controls": (
        "ToneGrid Manual v1.1.62 section 12 describes JAM scale/key and backing-track workflows, "
        "including key/scale guidance and separate playback volume. The pinned source README identifies "
        "JAM as a practice workflow."
    ),
    "project_controls": (
        "Accepts up to 50 local audio files per page session, each at most 512 MiB; metadata fields are "
        "user-entered style, key, scale, and 20–300 BPM. Filters use that metadata without changing "
        "playback. The player has independent 0–100% volume (80% default), whole-track loop, validated "
        "A/B section repeat, and an explicit action to apply a track's user-entered key/scale to the "
        "existing fretboard. Metadata and file references are session-local."
    ),
    "verification": {
        "browser": (
            "make -s web-test-jam-tracks passes: generated local WAV playback, three-track metadata "
            "filtering, explicit key/scale suggestion, independent volume, whole-track loop, valid A/B "
            "wrap and invalid-range rejection, 512 MiB and file-type checks, safe filename text, and "
            "object-URL cleanup on removal/clear."
        ),
        "resource_boundary": (
            "The isolated browser test observes zero network calls, zero AudioContext creations, zero new "
            "guitar-effect buffers/state, and 0% guitar DSP callback load. Browser media decoder/system "
            "mixer CPU, device buffering, physical playback latency, and file-handle memory are not measured."
        ),
        "documentation": (
            "README.md, IMPLEMENTATION_CHECKLIST.md, and LATENCY_AND_QUALITY.md record the browser-only "
            "scope, source reference, limitations, and manual checks. make -s test-docs and "
            "make -s research-verify pass; the independent 19-item queue and cursors are preserved."
        ),
        "audio_boundary": (
            "The backing player uses the browser media element outside the guitar effect graph. The guitar "
            "chain remains one endpoint PCM decode to Float32, Float32 across effects, and one final "
            "endpoint encode; no per-effect ADC/DAC or PCM conversion was added."
        ),
    },
    "remaining": [
        "Physical listening, phone/tablet behavior, and screen-reader operation remain open.",
        "No remote catalog, audio-based key detection, persistent cross-session track library, or native-host parity is implemented.",
    ],
    "official_sources": {"urls": SOURCES},
    "source_urls": SOURCES,
    "qualification": (
        "The local JAM workflow was independently implemented from documented behavior. No ToneGrid source "
        "code, catalog, music, or media is copied or bundled; this does not claim full product or content parity."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published and verified on origin/main. "
        "Focused HeadlessChrome player and fretboard tests, documentation validation, research validation, "
        "JSON parsing, and whitespace checks pass; physical device and assistive-technology checks remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def validate_state(source: dict[str, object]) -> tuple[list[dict[str, object]], dict[str, object]]:
    for key in ("current_checkpoint", "latest_audit"):
        value = source.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; preserve the current flagship checkpoint")
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != EXPECTED_QUEUE_SIZE:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    records = source.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must remain a list of objects")
    matches = [item for item in records if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one full-source ToneGrid roadmap record")
    roadmap = matches[0]
    if not isinstance(roadmap.get("remaining"), list) or not all(
        isinstance(item, str) for item in roadmap["remaining"]
    ):
        raise ValueError("ToneGrid roadmap remaining items must remain a list of text")
    jam_audit = roadmap.get("jam_learn_audit")
    if not isinstance(jam_audit, dict) or not isinstance(jam_audit.get("jam_guide"), dict):
        raise ValueError("ToneGrid JAM audit changed; inspect before applying")
    if not isinstance(roadmap.get("status"), str):
        raise ValueError("ToneGrid roadmap status must remain text")
    return records, roadmap


def matching_record(source: dict[str, object]) -> dict[str, object] | None:
    records = source.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in records if isinstance(item, dict) and item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate JAM backing-track research records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("an existing JAM backing-track record differs; inspect before replacing")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    records, roadmap = validate_state(source)
    existing = matching_record(source)
    pending_count = roadmap["remaining"].count(PENDING_TEXT)
    if pending_count > 1:
        raise ValueError("duplicate pending JAM backing-track items found")
    old_count = roadmap["status"].count(OLD_ROADMAP_STATUS)
    new_count = roadmap["status"].count(NEW_ROADMAP_STATUS)
    jam_guide = roadmap["jam_learn_audit"]["jam_guide"]
    guide_old = jam_guide.get("status")
    guide_backing = jam_guide.get("backing_track_player")

    if existing is None:
        if pending_count != 1 or old_count != 1 or guide_old != OLD_GUIDE_STATUS:
            raise ValueError("JAM roadmap markers changed; inspect before applying")
    else:
        if pending_count != 0 or new_count != 1 or guide_old != NEW_GUIDE_STATUS:
            raise ValueError("published JAM record exists but the roadmap is not fully updated")
        if guide_backing != RECORD["verification"]:
            raise ValueError("published JAM verification details differ; inspect before replacing")
        return copy.deepcopy(source)

    result = copy.deepcopy(source)
    updated_records, updated_roadmap = validate_state(result)
    updated_roadmap["remaining"] = [item for item in updated_roadmap["remaining"] if item != PENDING_TEXT]
    updated_roadmap["status"] = updated_roadmap["status"].replace(
        OLD_ROADMAP_STATUS, NEW_ROADMAP_STATUS, 1
    )
    updated_guide = updated_roadmap["jam_learn_audit"]["jam_guide"]
    updated_guide["status"] = NEW_GUIDE_STATUS
    updated_guide["backing_track_player"] = copy.deepcopy(RECORD["verification"])
    updated_records.insert(0, copy.deepcopy(RECORD))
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
    validate_state(source)
    if matching_record(source) is None:
        raise ValueError("JAM backing-track research record has not been added")
    _, roadmap = validate_state(source)
    jam_guide = roadmap["jam_learn_audit"]["jam_guide"]
    if PENDING_TEXT in roadmap["remaining"] or roadmap["status"].count(NEW_ROADMAP_STATUS) != 1:
        raise ValueError("ToneGrid roadmap still marks the JAM player as pending")
    if jam_guide.get("status") != NEW_GUIDE_STATUS or jam_guide.get("backing_track_player") != RECORD["verification"]:
        raise ValueError("ToneGrid JAM audit summary is incomplete")
    if roadmap["status"].count(MANUAL_CHECKS_TEXT) != 1:
        raise ValueError("manual phone/tablet/screen-reader checks must remain listed once")
    print(
        "Verified published ToneGrid JAM player record; "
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
        print("ToneGrid JAM backing-track record is already applied; no state changed.")
    elif args.action == "plan":
        print(f"implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will append one JAM history record, close the local-player roadmap item, "
            f"and preserve the independent {EXPECTED_QUEUE_SIZE}-item queue/cursors"
        )
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded published ToneGrid JAM player commit {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
