#!/usr/bin/env python3
"""Record the published local paired-session manifest checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import subprocess

import record_tonegrid_paired_session_recorder_checkpoint as paired


ROOT = paired.ROOT
STATE_PATH = paired.STATE_PATH
DATE = "2026-12-20"
NAME = "ToneGrid source adoption — portable local paired-session take manifest"
IMPLEMENTATION_COMMIT = "61b94843236c08a8faea89911389c3ebcaab72f5"
TONEGRID_REVISION = paired.TONEGRID_REVISION
ROADMAP_NAME = paired.ROADMAP_NAME
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}"
SOURCES = [
    f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
    f"{SOURCE_BASE}/Source/Modules/Record/RecordController.cpp",
    f"{SOURCE_BASE}/Source/Modules/Record/Model/RecordSession.h",
    f"{SOURCE_BASE}/Source/Modules/Record/Audio/OfflineGuitarRenderer.h",
]

PROJECT_CONTROLS_APPENDIX = (
    " A browser-local take bundle exports a bounded JSON manifest for the "
    "aligned dry and processed PCM16 WAVs plus the recording-start tone "
    "snapshot. Import accepts exactly those four local files, checks safe "
    "basenames, take UUID/timestamp, sample metadata, dropped-frame state, "
    "snapshot fields, and canonical 44-byte WAV headers before changing the "
    "visible take. It retains the original File/Blob references and restores "
    "paired range export; it does not upload, decode/copy sample data, "
    "resample, recreate the full graph, or guarantee arbitrary offline "
    "rendering. This is a project-authored local restore slice, not ToneGrid "
    "session-schema or RECORD parity."
)
DOCUMENTATION_APPENDIX = (
    " The portable browser take manifest is published in "
    f"{IMPLEMENTATION_COMMIT}. `make -s test-session-recorder-codec` passes "
    "13 codec, 7 manifest, and 3 tone-snapshot tests. HeadlessChrome 151 "
    "with local Guitar-TECHS stereo DI captures 48,640 frames at 48 kHz "
    "with zero drops and a 1,048,612 B ring; the 655-character manifest "
    "restores the same local WAV references and `[9728,38912)` range (29,184 "
    "frames). Invalid import preserves the current visible take. The same "
    "AudioWorklet, chain/WASM memory, and audio path remain active; no DSP "
    "stage, WASM bytes, callback buffer, PCM conversion, or effect-chain work "
    "is added. Node v24.18 Linux ring-helper timing is 0.038526% "
    "processed-only and 0.079918% paired of a 2.667 ms block budget; this is "
    "a V8 helper microbenchmark, not browser/device callback CPU. `make -s "
    "test-docs` verifies 326 requirements / 354 rows. OS file-picker behavior, "
    "full-session auto-persistence, graph reconstruction, and physical-device "
    "behavior remain open/manual."
)
STATUS = (
    f"The local paired-session manifest is published in {IMPLEMENTATION_COMMIT}. "
    "It restores a selected dry/processed WAV pair, descriptive start-tone "
    "snapshot, and paired range controls after explicit local four-file "
    "selection. It does not automatically persist sessions or reconstruct "
    "the audio graph. Full RECORD parity, cross-host session support, and "
    "manual OS file-picker/device checks remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public main snapshot {TONEGRID_REVISION}; browser behavior "
        "is independently implemented and not full session parity."
    ),
    "feature": (
        "Restore the current aligned dry/processed browser take and descriptive "
        "recording-start tone snapshot after reopening the browser."
    ),
    "category": "browser session recording",
    "documented_controls": (
        "The pinned ToneGrid source documents RECORD session and offline-render "
        "workflows. This manifest only binds Multifx's local paired WAV files "
        "and tone sidecar; it does not establish ToneGrid's session format, "
        "timeline, renderer, or project portability."
    ),
    "project_controls": (
        "A strict 16 KiB-bounded manifest binds exactly two canonical PCM16 "
        "RIFF/WAV files and a bounded descriptive tone snapshot to one take "
        "UUID/timestamp and matching sample rate, frame count, channel counts, "
        "and overflow metadata. Import rejects extra/missing/duplicate files, "
        "unsafe names, malformed or mismatched metadata, and invalid WAV "
        "headers before replacing the visible take. It reads WAV headers only, "
        "retains file-backed Blob objects, and restores paired half-open range "
        "export. It does not decode or copy audio samples, upload, resample, "
        "re-render, automatically persist, or rebuild the full tone graph."
    ),
    "verification": {
        "unit": (
            "`make -s test-session-recorder-codec` passes 13 recorder codec, "
            "7 manifest, and 3 tone snapshot tests, including path/identity/"
            "metadata/header mismatch, duplicate/extra-file, size-bound, and "
            "reject-before-mutation cases."
        ),
        "browser_local_guitar": (
            "`make -s web-test-session-recorder-cached` passes HeadlessChrome "
            "151 with the local Guitar-TECHS stereo DI: 48,640 aligned frames "
            "at 48 kHz, zero drops, 1,048,612 B ring, 655-character manifest, "
            "restored range [9728,38912) (29,184 frames), exact original local "
            "file references, and invalid-import preservation. The same "
            "Worklet remains active and chain/WASM memory is stable."
        ),
        "performance_and_audio_boundary": (
            "The recorder benchmark runs on Node v24.18 Linux at 48 kHz, "
            "stereo, 128-frame blocks, 20,000 blocks: 0.038526% of the "
            "2.667 ms budget processed-only and 0.079918% paired, with zero "
            "drops. This times the JavaScript ring helper, not browser/device "
            "callback or DSP CPU. Manifest import runs off the audio callback. "
            "No DSP stage, WASM bytes, audio buffer, fixed latency, endpoint "
            "conversion, or per-effect ADC/DAC conversion is added; effects "
            "continue to share Float32 between the single input/output "
            "conversion boundaries."
        ),
        "documentation": (
            "`make -s test-docs` verifies 326 source requirements / 354 "
            "tracked rows; research verification and guarded ledger tests "
            "validate the source pin and preserve the 19-item queue and "
            "independent cursors. `git diff --check` passes."
        ),
    },
    "remaining": [
        "Full session auto-persistence, tone-graph reconstruction, multi-track recording, editing, and arbitrary offline rendering remain open.",
        "Native Windows/Linux/Android session workflows and cross-host session-library parity remain open.",
        "The operating-system file picker, human listening, physical endpoint behavior, and sustained device timing remain manual.",
    ],
    "official_sources": {"urls": SOURCES},
    "source_urls": SOURCES,
    "qualification": (
        "This project-authored manifest is a local restore mechanism for the "
        "existing paired browser take; it is not ToneGrid code, a copied "
        "session schema, full RECORD parity, graph reconstruction, or an "
        "arbitrary offline renderer. ToneGrid's application is AGPL-3.0-only; "
        "no source code, NAM capture, IR, lesson media, or other third-party "
        "asset was copied or bundled."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    checkpoints = state.get("completed_checkpoints")
    if not isinstance(checkpoints, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in checkpoints if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate session-manifest checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing session-manifest record differs; inspect it")
    return matches[0]


def append_once(value: object, appendix: str, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"ToneGrid roadmap {label} must remain a string")
    count = value.count(appendix)
    if count == 0:
        return value + appendix
    if count == 1:
        return value
    raise ValueError(f"duplicate session-manifest appendix in {label}")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    checkpoints = source.get("completed_checkpoints")
    if not isinstance(checkpoints, list):
        raise ValueError("completed_checkpoints must remain a list")
    previous = paired.matching_record(source)
    if previous is None:
        raise ValueError("the published paired-session recorder checkpoint is missing")
    existing = matching_record(source)
    if existing is not None:
        return copy.deepcopy(source)

    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")

    result = copy.deepcopy(source)
    roadmap = paired.processed_only.v3.roadmap(result)
    inventory = roadmap.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != TONEGRID_REVISION:
        raise ValueError("pinned ToneGrid source revision changed; re-audit before recording")

    roadmap["project_controls"] = append_once(
        roadmap.get("project_controls"), PROJECT_CONTROLS_APPENDIX, "project_controls",
    )
    prior_status = roadmap.get("status")
    history = roadmap.get("status_history")
    if not isinstance(prior_status, str) or not isinstance(history, list):
        raise ValueError("ToneGrid roadmap status and status_history must remain valid")
    if prior_status != STATUS:
        history.append({"date": DATE, "status": prior_status})
        roadmap["status"] = STATUS

    verification = roadmap.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    verification["browser_session_recorder_manifest"] = STATUS
    verification["documentation"] = append_once(
        verification.get("documentation"), DOCUMENTATION_APPENDIX, "documentation",
    )
    result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def require_published_implementation() -> None:
    paired.require_published_implementation()
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published session-manifest checkpoint is not recorded")
    print(
        "Verified published ToneGrid session-manifest checkpoint; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"queue={len(state['next_research'])}, independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_implementation()
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    updated = build_updated_state(state)
    if action == "verify":
        verify_state()
        return 0
    if updated == state:
        print("Session-manifest checkpoint is already applied; no state changed.")
        return 0
    if action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one checkpoint ({len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}) and append only its roadmap summary"
        )
        print("will preserve prior records, both independent cursors, and the 19-item queue")
    else:
        paired.processed_only.v3.v2.write_atomic(
            STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded session-manifest implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
