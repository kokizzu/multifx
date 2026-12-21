#!/usr/bin/env python3
"""Record the published bounded session timeline-edit core."""

from __future__ import annotations

import argparse
import copy
import json
import re

from record_tonegrid_nam_cli_provenance_checkpoint import (
    STATE_PATH,
    TONEGRID_MAIN,
    TONEGRID_TREE,
    require_published,
    validate_state,
    write_atomic,
)


DATE = "2026-12-21"
NAME = "ToneGrid source adoption — bounded session timeline editing core"
COMMIT = "2ee6dd0fc59316744f6c41b1817ee90c184f83c5"


def checkpoint(commit: str) -> dict[str, object]:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    if commit != COMMIT:
        raise ValueError("implementation commit does not match the reviewed session edit")
    return {
        "name": NAME,
        "date": DATE,
        "category": "browser RECORD timeline editing core",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_MAIN,
            "tree": TONEGRID_TREE,
            "verified_at": DATE,
        },
        "feature": (
            "Add pure bounded integer-frame delete and punch-replace operations "
            "for validated local browser session documents."
        ),
        "project_controls": {
            "tonegrid_source_behavior": (
                "The pinned AudioTimeline Segment stores file, timeline start, "
                "length, and source offset. eraseInterval retains unaffected "
                "left/right ranges and advances a surviving right range's source "
                "offset; punch replaces overlapped ranges and sorts the result. "
                "RecordSession represents two guitar tracks, an active/editable "
                "track, backing, and cursor/reference offsets."
            ),
            "delete_and_punch": (
                "eraseSessionProjectInterval removes one half-open [start,end) "
                "range on the selected guitar track without rippling other "
                "timeline content. punchSessionProjectTake replaces only "
                "overlaps on its selected track and can fill a gap. Both retain "
                "left/right split source offsets and return a new immutable "
                "validated document."
            ),
            "document_validation": (
                "Edits reserialize and reparse through the existing v1/v2 session "
                "document builders with the verified take and backing indexes. "
                "Integer frame, source-take, duration, overlap, maximum 48 segment, "
                "and 16 KiB document limits are rechecked before a result is "
                "returned. Invalid input leaves the original document unchanged. "
                "The v2 backing lane and its settings are preserved."
            ),
            "audio_boundary": (
                "The edit helpers operate only on bounded document metadata; they "
                "are not connected to live capture or playback. They add 0% "
                "callback DSP, no audio buffer or PCM conversion, and no audio "
                "latency."
            ),
        },
        "verification": {
            "tests": (
                "make -s test-session-project-edit test-session-project-document "
                "passes 7 edit tests, 7 document tests, and 11 v2 backing tests. "
                "Coverage includes left/right split source offsets, full removal, "
                "gap punch, track isolation, v2 backing preservation, unknown take "
                "and source-range rejection, original-input preservation, and "
                "segment/take bounds."
            ),
            "publication": (
                "Implementation commit is published and verified on origin/main at "
                "zero ahead/behind; git diff --check passes."
            ),
            "resources": (
                "The operation is bounded by the existing 48-segment / 16 KiB "
                "document limits, runs outside the audio callback, and adds 0% "
                "callback DSP or audio memory. CPU and RSS are not measured because "
                "this is document-only work."
            ),
        },
        "remaining": [
            "User-facing RECORD edit controls and automatic persistence of edits remain open; this is a pure document API.",
            "Full tone-graph snapshots/reconstruction, multitrack recording UX, and Windows/Linux/Android session routes remain open.",
            "Full-duration browser memory/throughput and manual picker/device checks remain open.",
        ],
        "official_sources": [
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Core/AudioTimeline.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/Source/Modules/Record/Model/RecordSession.h",
        ],
        "qualification": (
            "This is an independently authored bounded document-edit core, not a "
            "ToneGrid session editor or workflow-parity claim. No ToneGrid code, "
            "recordings, or assets are copied. ToneGrid application source is "
            "AGPL-3.0-only; third-party content has separate terms."
        ),
        "implementation_commit": commit,
        "status": (
            f"Published and verified on origin/main in {commit}. Focused timeline "
            "edit and existing session-document/backing regressions pass. The core "
            "is deterministic and off callback; user-facing editing, automatic "
            "persistence, and native recording routes remain open."
        ),
    }


def build_updated_state(source: dict[str, object], commit: str) -> dict[str, object]:
    validate_state(source)
    expected = checkpoint(commit)
    result = copy.deepcopy(source)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = result[key]
        matches = [item for item in records if item.get("name") == NAME]
        if len(matches) > 1 or (matches and matches[0] != expected):
            raise ValueError(f"an inconsistent {NAME} record already exists in {key}")
        if not matches:
            records.insert(0, copy.deepcopy(expected))
    result["updated"] = DATE
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("plan", "apply", "verify"))
    parser.add_argument("commit", nargs="?")
    arguments = parser.parse_args()

    source = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    commit = arguments.commit or COMMIT
    updated = build_updated_state(source, commit)
    if arguments.stage == "plan":
        print(f"checkpoint={NAME}")
        print(f"implementation_commit={commit}")
        print(f"completed={len(updated['completed_checkpoints'])}")
        print(f"queued={len(updated['next_research'])}")
        print("both independent source cursors and all previous checkpoint records are preserved")
        return 0

    require_published(commit)
    if arguments.stage == "apply":
        write_atomic(updated)
        print(f"recorded={NAME}")
        print(f"implementation_commit={commit}")
        return 0
    if updated != source:
        raise ValueError(f"{NAME} is not present exactly once in both research lists")
    print(f"verified={NAME}")
    print(f"completed={len(source['completed_checkpoints'])}")
    print(f"queued={len(source['next_research'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
