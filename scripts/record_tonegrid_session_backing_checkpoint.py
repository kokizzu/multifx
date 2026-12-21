#!/usr/bin/env python3
"""Record the published offline session backing-lane checkpoint."""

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
NAME = "ToneGrid source adoption — browser session backing lane"
IMPLEMENTATION_COMMIT = "380c0761c5bcb2633d856627e23e74177ec06b1e"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
EXPECTED_QUEUE_SIZE = 19

OLD_ROADMAP_STATUS = (
    "The bounded offline browser session mixer is published in "
    "03d6574d6739505e9aaf3583df9cbbabc681c2c0. Its six focused Node tests pass, "
    "alongside the existing timeline renderer and session codec/manifest/document/snapshot "
    "checks. It mixes up to two existing guitar timeline tracks in 4096-frame chunks with "
    "at most 65536 bytes of sample workspace and a five-minute export limit. User-facing "
    "editor wiring, a dedicated backing-track type, full-session persistence, native "
    "Windows/Linux/Android session parity, and full-duration browser heap/throughput "
    "measurements remain open."
)
OLD_CONTROLLER_REMAINING = (
    "Complete controller assignments and cross-platform NAM asset lifecycle after safe "
    "loading, strict persistence, review, and each host's library path are implemented; "
    "keep canonical path confinement, exact-file hashes, and creator provenance. The "
    "pinned ToneGrid MIDI behavior itself maps Program Change to a slot and CC rising-edge "
    "bypass only; Multifx MIDI Learn remains separate work."
)
OLD_MIDI_LEARN_REMAINING = (
    "Implement MIDI Learn end to end: control discovery, explicit learn/assignment, bounded "
    "parameter routing, and preset/scene save/restore without callback allocation or "
    "control-thread stalls."
)
OLD_RECORDING_REMAINING = (
    "Continue RECORD expansion beyond the published browser pair of frame-aligned dry-DI/"
    "processed WAVs, sample-accurate shared-range export, and recording-start tone snapshot. "
    "Multi-track guitar/backing, punch/overdub editing, broader formats, and Windows/Android/"
    "Linux session recording remain open."
)

ROADMAP_STATUS = (
    "The bounded browser session-document v2 and offline mixer backing lane are published in "
    f"{IMPLEMENTATION_COMMIT}. Version-one guitar documents remain supported. The v2 lane "
    "references up to eight local WAV sources (128 MiB each, 512 MiB aggregate, five minutes "
    "per source), with sample-rate and attachment metadata checks, gain/mute, and nonoverlapping "
    "backing segments. Focused document/backing/mix/render tests pass 7/11/6/5, including local "
    "Guitar-TECHS DI and zero-gain no-read checks; documentation verifies 326/354. Four-thousand-"
    "ninety-six-frame offline chunks use at most 65,536 B transient sample workspace and add "
    "0% live callback DSP, no callback buffers, and no endpoint conversion. User-facing editing, "
    "full-session persistence, full-duration browser memory/throughput measurements, and "
    "Windows/Linux/Android session routes remain open. No ToneGrid code/assets or application "
    "parity are claimed."
)
RECORD_WORKFLOW = {
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Browser session-document v2 and the offline mixer now support a separate bounded "
        "backing WAV lane. User-facing editing, automatic full-session persistence, graph "
        "reconstruction, full-duration browser memory/throughput measurements, and native "
        "Windows/Linux/Android session routes remain open."
    ),
    "verification": (
        "make -s test-session-project-document test-session-project-mix "
        "test-session-project-render passes 7 document, 11 backing, 6 mix, and 5 render "
        "tests. make -s test-docs verifies 326 source requirements / 354 tracked rows; "
        "jq empty research-state.json and git diff --check pass."
    ),
    "resource_boundary": (
        "Offline mixing uses fixed 4,096-frame chunks with at most 65,536 B transient "
        "sample workspace and an explicit five-minute export limit. Browser peak heap and "
        "full-duration throughput are not measured."
    ),
}

SOURCE_URLS = [
    f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Modules/Record/Model/RecordSession.h",
    f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Modules/Record/RecordController.h",
    f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Core/RecordAudioEngine.h",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Linux local checkout; Node test runner with the repository's prerecorded "
        "Guitar-TECHS stereo DI fixture. No physical endpoint or browser heap benchmark."
    ),
    "feature": (
        "Add a separate local WAV backing lane to the bounded offline browser session "
        "document and mixer without changing live capture or playback."
    ),
    "category": "Application workflow / RECORD",
    "source_revision": {"commit": TONEGRID_REVISION},
    "documented_controls": (
        "The pinned ToneGrid source includes session, recording-controller, and audio-engine "
        "models. This comparison does not claim that the independently authored browser "
        "document or offline mixer reproduces ToneGrid's editor or persistence workflow."
    ),
    "project_controls": (
        "Session-document v2 adds a separate backing lane while preserving v1 guitar-only "
        "documents. The lane references up to eight exact local PCM16 WAV attachments, "
        "128 MiB and five minutes per source, 512 MiB aggregate, matching session sample "
        "rate, pathless basename and checked byte/frame/channel metadata. Gain is 0..2 and "
        "mute is independent. Up to 48 integer-frame segments may overlap guitar segments "
        "but cannot overlap one another. The offline renderer works in 4,096-frame chunks, "
        "does not read muted or zero-gain lanes, and does not invoke the live DSP graph."
    ),
    "verification": {
        "tests": (
            "make -s test-session-project-document test-session-project-mix "
            "test-session-project-render passes 7 document, 11 backing, 6 mix, and 5 render "
            "tests. Cases include v1 compatibility, strict attachment metadata, overlap and "
            "quota rejection, mute/zero-gain no-read behavior, the 4,096-frame boundary, and "
            "local prerecorded Guitar-TECHS DI mixed with a distinct generated backing WAV."
        ),
        "documentation": (
            "make -s test-docs verifies 326 source requirements / 354 tracked rows; "
            "jq empty research-state.json and git diff --check pass."
        ),
        "resources": RECORD_WORKFLOW["resource_boundary"],
        "audio_boundary": (
            "This is an offline post-capture export API. It adds 0% live callback DSP, no "
            "callback audio buffers, and no endpoint or inter-effect sample conversion. "
            "The live route retains one endpoint decode to shared Float32 processing and one "
            "final endpoint encode."
        ),
    },
    "source_urls": SOURCE_URLS,
    "qualification": (
        "ToneGrid source is pinned at the exact commit above. No ToneGrid source code, assets, "
        "lesson/media, or session data is copied. Local attachment bytes are referenced only "
        "at runtime and are not bundled. This is a bounded project-authored RECORD slice, not "
        "ToneGrid application or workflow parity."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": ROADMAP_STATUS,
    "remaining": [
        "User-facing session editor, automatic full-session persistence, and graph reconstruction remain open.",
        "Full-duration browser heap/throughput measurement and native Windows/Linux/Android session routes remain open.",
    ],
}

NEW_CONTROLLER_REMAINING = (
    "Complete cross-platform controller assignments and NAM asset lifecycle after safe "
    "loading, strict persistence, review, and each host's library path are implemented; "
    "keep canonical path confinement, exact-file hashes, and creator provenance. The "
    "pinned ToneGrid MIDI behavior maps Program Change to a slot and CC rising-edge bypass. "
    "Browser CC/Program Change Learn and recall plus Windows WinMM and Linux JACK binding "
    "Learn/dispatch are published. Android app-side MIDI and physical-device verification "
    "remain in the separate Android and manual-check items."
)
NEW_RECORDING_REMAINING = (
    "Continue RECORD expansion beyond the published paired browser WAVs, bounded offline "
    "v1/v2 session documents, single-track timeline reconstruction, two-guitar/backing "
    "offline mix, explicit range export, and recording-start tone snapshot. User-facing "
    "session editing, automatic full-session persistence, full graph reconstruction, "
    "multi-track recording UX, broader formats, full-duration browser heap/throughput "
    "measurements, and Windows/Android/Linux session routes remain open."
)


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def validate_state(
    source: dict[str, object],
) -> tuple[list[dict[str, object]], dict[str, object]]:
    for key in ("current_checkpoint", "latest_audit", "continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != EXPECTED_QUEUE_SIZE:
        raise ValueError("the independent 19-item research queue changed")
    records = source.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must be a list of objects")
    matches = [item for item in records if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one full-source ToneGrid roadmap record")
    roadmap = matches[0]
    if not isinstance(roadmap.get("remaining"), list) or not all(
        isinstance(item, str) for item in roadmap["remaining"]
    ):
        raise ValueError("ToneGrid roadmap remaining items must remain a list of text")
    return records, roadmap


def matching_record(source: dict[str, object]) -> dict[str, object] | None:
    records = source.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in records if isinstance(item, dict) and item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate session backing-lane records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("an existing session backing-lane record differs; inspect before replacing")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    records, roadmap = validate_state(source)
    existing = matching_record(source)
    if existing is not None:
        if roadmap.get("status") != ROADMAP_STATUS or roadmap.get("recording_workflow") != RECORD_WORKFLOW:
            raise ValueError("published session record exists but roadmap details differ")
        return copy.deepcopy(source)
    if roadmap.get("status") != OLD_ROADMAP_STATUS:
        raise ValueError("ToneGrid roadmap status changed; inspect before applying")
    remaining = roadmap["remaining"]
    for expected in (OLD_CONTROLLER_REMAINING, OLD_MIDI_LEARN_REMAINING, OLD_RECORDING_REMAINING):
        if remaining.count(expected) != 1:
            raise ValueError("expected one current controller/MIDI/RECORD roadmap item")

    result = copy.deepcopy(source)
    updated_records, updated_roadmap = validate_state(result)
    updated_records.insert(0, copy.deepcopy(RECORD))
    updated_remaining: list[str] = []
    for item in updated_roadmap["remaining"]:
        if item == OLD_MIDI_LEARN_REMAINING:
            continue
        if item == OLD_CONTROLLER_REMAINING:
            updated_remaining.append(NEW_CONTROLLER_REMAINING)
        elif item == OLD_RECORDING_REMAINING:
            updated_remaining.append(NEW_RECORDING_REMAINING)
        else:
            updated_remaining.append(item)
    updated_roadmap["remaining"] = updated_remaining
    updated_roadmap["status"] = ROADMAP_STATUS
    updated_roadmap["status_checked_at"] = DATE
    updated_roadmap["recording_workflow"] = copy.deepcopy(RECORD_WORKFLOW)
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
        raise ValueError("published session backing-lane record has not been added")
    _, roadmap = validate_state(source)
    if roadmap.get("status") != ROADMAP_STATUS or roadmap.get("recording_workflow") != RECORD_WORKFLOW:
        raise ValueError("ToneGrid RECORD roadmap summary is incomplete")
    if OLD_MIDI_LEARN_REMAINING in roadmap["remaining"]:
        raise ValueError("stale MIDI Learn roadmap entry remains")
    if len(source["next_research"]) != EXPECTED_QUEUE_SIZE:
        raise ValueError("the independent research queue changed")
    print(
        "Verified published session backing lane; independent cursors and "
        f"all {EXPECTED_QUEUE_SIZE} queued research items are preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    with STATE_PATH.open("r", encoding="utf-8") as handle:
        source = json.load(handle)
    updated = build_updated_state(source)
    require_published_implementation()
    if args.action == "verify":
        verify_state(source)
    elif updated == source:
        print("ToneGrid session backing-lane record is already applied; no state changed.")
    elif args.action == "plan":
        print(f"implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will append one RECORD checkpoint, update the backing-lane roadmap, remove the "
            "stale end-to-end MIDI Learn item, and preserve the 19-item independent queue/cursors"
        )
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded published ToneGrid session backing-lane commit {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
