#!/usr/bin/env python3
"""Record the published, local-only ToneGrid LEARN notebook slice."""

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
NAME = "ToneGrid LEARN local user-entered notebook"
IMPLEMENTATION_COMMIT = "568bab98365532de08771b7fa0f2ff5cc9413830"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_TREE = f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"
SOURCE_README = (
    f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/README.md"
)
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
PENDING_TEXT = (
    "Implement the bounded local LEARN notebook using only user-entered song/artist labels, "
    "personal notes, and self-reported progress. Keep catalog search, video, lesson media, "
    "ToneBank, accounts, and network sync out of scope."
)
PLANNED_TEXT = (
    "The Manual v1.1.62 LEARN audit is complete; a bounded local user-entered notebook is "
    "planned and no licensed catalog, video, lesson, or ToneBank content is in scope."
)
COMPLETED_TEXT = (
    "The Manual v1.1.62 LEARN audit is complete; the bounded user-entered local notebook is "
    f"published in {IMPLEMENTATION_COMMIT}. No licensed catalog, video, lesson, ToneBank, "
    "account, or network-sync content is included."
)
LEGACY_COMPLETED_TEXT = (
    COMPLETED_TEXT + " Manual phone, tablet, and screen-reader checks remain open."
)
EXPECTED_QUEUE_SIZE = 19
MANUAL_CHECKS_TEXT = "Manual phone, tablet, and screen-reader checks remain open."

SOURCES = [SOURCE_TREE, SOURCE_README]
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": "HeadlessChrome 151 isolated browser page with the production notebook module and local storage.",
    "feature": "A project-authored, bounded, browser-local lesson notebook containing only labels, links, parts, notes, favorites, and progress entered or imported by the user.",
    "category": "Application workflow / LEARN",
    "source_revision": {"commit": TONEGRID_REVISION},
    "documented_controls": "The audited ToneGrid Manual v1.1.62 LEARN and ToneBank workflows describe a lesson catalog, video, and matching presets. Those services and content are outside this local notebook.",
    "project_controls": "The notebook supports user-entered song/artist, optional external lesson URL, progress, preset label, personal notes, and up to 32 timestamped parts per entry. Search includes song, artist, personal notes, part labels/notes, and preset label. A user can edit, favorite, delete, export, and preview/confirm a validated replacement import.",
    "verification": {
        "browser": "make -s web-test-learn-notebook passes in HeadlessChrome 151: add/edit/search/favorite, mm:ss and hh:mm:ss, labels/status region, keyboard navigation, XSS-safe text rendering, strict schema and size bounds, explicit safe-link click, validated import/export, cancel/confirm replacement and deletion.",
        "privacy_and_resources": "The isolated browser test observes zero fetch calls, zero AudioContext creations, no automatic URL opens, and 0% DSP callback load. Data stays in localStorage or a user-selected JSON file; URLs must be credential-free HTTP(S) and open only after explicit action.",
        "documentation": "README.md and IMPLEMENTATION_CHECKLIST.md record the user-entered-only scope, the pinned source context, exclusions, test result, and manual checks. make -s test-docs verifies 326 requirements / 354 rows; make -s research-verify verifies the independent research queue.",
        "audio_boundary": "The feature does not change the audio graph. PROJECT_REQUIREMENTS.md continues to require one endpoint PCM decode to Float32, Float32 throughout every effect, and one final endpoint encode; preset/effect transitions must stay audible and callback-safe.",
    },
    "remaining": [
        "Manual phone and tablet layout checks and screen-reader operation remain open.",
        "This does not implement the ToneGrid catalog, videos, lesson media, ToneBank, accounts, or synchronization.",
    ],
    "official_source": {"urls": SOURCES},
    "source_urls": SOURCES,
    "qualification": "This notebook implements only a local project-authored note-taking workflow inspired by the audited module. It contains no ToneGrid code, catalog, lesson/video media, ToneBank content, account, or network sync and does not claim full product parity.",
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published and verified on origin/main. The focused HeadlessChrome notebook test, documentation validation, research validation, JSON parsing, and whitespace check pass; manual device and assistive-technology checks remain open.",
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
    roadmap_matches = [item for item in records if item.get("name") == ROADMAP_NAME]
    if len(roadmap_matches) != 1:
        raise ValueError("expected exactly one full-source ToneGrid roadmap record")
    roadmap = roadmap_matches[0]
    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining items must remain a list of text")
    return records, roadmap


def matching_record(source: dict[str, object]) -> dict[str, object] | None:
    records = source.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in records if isinstance(item, dict) and item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate LEARN notebook research records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("an existing LEARN notebook record differs; inspect before replacing")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    records, roadmap = validate_state(source)
    existing = matching_record(source)
    remaining = roadmap["remaining"]
    pending_count = remaining.count(PENDING_TEXT)
    if pending_count > 1:
        raise ValueError("duplicate pending LEARN notebook items found in the roadmap")
    status = roadmap.get("status")
    if not isinstance(status, str):
        raise ValueError("ToneGrid roadmap status must remain text")
    planned_count = status.count(PLANNED_TEXT)
    completed_count = status.count(COMPLETED_TEXT)
    legacy_completed_count = status.count(LEGACY_COMPLETED_TEXT)
    if planned_count > 1 or completed_count > 1 or legacy_completed_count > 1:
        raise ValueError("duplicate LEARN notebook status marker found")
    if existing is None and (pending_count != 1 or planned_count != 1):
        raise ValueError("roadmap pending/status markers changed; inspect before applying")
    if existing is not None and pending_count != 0:
        raise ValueError("published record exists but the roadmap is not fully updated")
    if existing is not None and completed_count == 0 and legacy_completed_count != 1:
        raise ValueError("published record exists but the roadmap status is unexpected")

    result = copy.deepcopy(source)
    if existing is not None:
        if legacy_completed_count == 1:
            _, updated_roadmap = validate_state(result)
            updated_roadmap["status"] = updated_roadmap["status"].replace(
                LEGACY_COMPLETED_TEXT, COMPLETED_TEXT, 1
            )
        return result

    updated_records, updated_roadmap = validate_state(result)
    updated_roadmap["remaining"] = [item for item in updated_roadmap["remaining"] if item != PENDING_TEXT]
    updated_roadmap["status"] = updated_roadmap["status"].replace(PLANNED_TEXT, COMPLETED_TEXT, 1)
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
        raise ValueError("LEARN notebook record has not been added to research history")
    _, roadmap = validate_state(source)
    if PENDING_TEXT in roadmap["remaining"] or roadmap["status"].count(COMPLETED_TEXT) != 1:
        raise ValueError("ToneGrid roadmap still marks the LEARN notebook as planned")
    if roadmap["status"].count(MANUAL_CHECKS_TEXT) != 1:
        raise ValueError("manual phone/tablet/screen-reader checks must remain listed once")
    print(
        "Verified published ToneGrid LEARN notebook record; "
        f"completed={len(source['completed_checkpoints'])}, "
        f"queue={len(source['next_research'])}, "
        "independent checkpoint and cursors preserved."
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
        print("ToneGrid LEARN notebook record is already applied; no state changed.")
    elif args.action == "plan":
        print(f"implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will append one history record, clear the completed local LEARN item, "
            f"and preserve the independent {EXPECTED_QUEUE_SIZE}-item queue/cursors"
        )
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded published ToneGrid LEARN notebook commit {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
