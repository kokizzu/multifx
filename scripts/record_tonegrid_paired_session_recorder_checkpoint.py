#!/usr/bin/env python3
"""Record the published paired browser DI/output recorder in the roadmap."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_session_recorder_checkpoint as processed_only


ROOT = processed_only.ROOT
STATE_PATH = processed_only.STATE_PATH
DATE = "2026-12-19"
NAME = "ToneGrid source adoption — paired browser DI and processed recording"
IMPLEMENTATION_COMMIT = "6beac12a5c9ca03dc56decdffffb6c4541f41b9f"
TONEGRID_REVISION = processed_only.TONEGRID_REVISION
ROADMAP_NAME = processed_only.ROADMAP_NAME

PROJECT_CONTROLS_APPENDIX = (
    " Browser session recording now captures raw Float32 AudioWorklet input and "
    "the final processed output into one 65,536-frame ring with shared frame "
    "counters and one overflow boundary. Dry and processed streams may have "
    "separate channel metadata but retain the same frame count; the worker "
    "drains chunks and produces two local PCM16 WAVs. At 48 kHz stereo the ring "
    "is 1,048,612 B and the five-minute pair is bounded to 115,200,088 B. The "
    "worker reports chunk-copy/PCM encoding and final Blob assembly CPU time; "
    "these are outside the live callback. The callback copies Float32 samples "
    "and updates atomics without adding DSP, fixed latency, chain memory, or "
    "per-effect conversion. This remains a recorder slice, not full session "
    "editing or ToneGrid RECORD parity."
)
DOCUMENTATION_APPENDIX = (
    " The paired browser recorder is published in "
    f"{IMPLEMENTATION_COMMIT}. `make -s test-session-recorder-codec` passes "
    "9/9 alignment, ring-wrap, overflow, bounds, and PCM16 tests. The "
    "HeadlessChrome 151 local-Guitar-TECHS test decodes matching 48 kHz stereo "
    "WAVs from 48,128 AudioWorklet frames with zero drops, 1,048,612 B ring, "
    "stable chain/WASM memory, and no worklet restart. In that run, worker "
    "chunk-copy/PCM encoding used 6.32 ms and final WAV Blob assembly used "
    "3.63 ms; these worker CPU timings do not consume the audio callback. The "
    "paired Node V8 ring-copy helper measured 0.077441% of a 2.667 ms block "
    "budget versus 0.039159% processed-only, with zero drops; this is not "
    "browser/device callback CPU or effect DSP. `make -s "
    "web-test-effect-switch-continuity-cached` separately verifies audible "
    "256-frame effect/preset switching without silent blocks or a worklet "
    "restart. Full RECORD parity and browser callback/heap measurements remain "
    "open."
)
STATUS = (
    f"The paired browser dry-DI and processed-output recorder is published in "
    f"{IMPLEMENTATION_COMMIT}. It keeps the same AudioWorklet frame clock and "
    "overflow prefix for both tracks, writes both WAVs in a background worker, "
    "and reports worker encode/finalization CPU separately from the callback. "
    "The source audit remains pinned and complete as a crosswalk; remaining "
    "implementation work includes editable session/tone snapshots, multitrack "
    "recording, native host capture workflows, cross-host graph/library parity, "
    "Android app/device integration, and manual endpoint/listening checks."
)

OLD_CONTROLS_APPENDIX = processed_only.PROJECT_CONTROLS_APPENDIX
OLD_DOCUMENTATION_APPENDIX = processed_only.DOCUMENTATION_APPENDIX

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; the reference "
        "workflow is independently implemented in TabletFX's browser app."
    ),
    "feature": (
        "Capture raw dry guitar DI and final processed output as frame-aligned "
        "browser WAVs while preserving the live effect chain."
    ),
    "category": "browser session recording",
    "documented_controls": (
        "The pinned ToneGrid source documents a general RECORD module with "
        "recording and offline-render workflows. This implementation is a "
        "bounded browser subset and does not claim ToneGrid file-format, "
        "editing, project/session, or full workflow parity."
    ),
    "project_controls": (
        "A single 65,536-frame SharedArrayBuffer ring stores raw Float32 "
        "AudioWorklet input channels followed by final processed output "
        "channels. Shared producer/consumer/capture counters make both exports "
        "frame-aligned; overflow seals the same contiguous prefix and reports "
        "the dropped suffix. A dedicated worker copies bounded 4,096-frame "
        "chunks, encodes PCM16, constructs WAV Blobs, and reports chunk "
        "copy/encoding and finalization CPU time. At 48 kHz stereo the ring is "
        "1,048,612 B; a five-minute stereo pair is at most 115,200,088 B. Both "
        "tracks remain local. This adds no effect DSP, fixed latency, "
        "AudioWorklet restart, chain/WASM memory, or in-chain PCM conversion. "
        "The browser route does not establish physical ADC/DAC behavior."
    ),
    "verification": {
        "browser_worklet": (
            "`make -s web-test-session-recorder` passes HeadlessChrome 151 on "
            "the local 48 kHz stereo Guitar-TECHS prerecorded DI. It captures "
            "48,128 frames, exports and decodes two 192,556 B WAVs at the same "
            "sample rate/frame count, compares the dry track with Worklet input "
            "and processed track with final output within PCM16 quantization, "
            "and reports zero drops, unchanged chain/WASM memory, and no "
            "Worklet restart. One run measured 6.32 ms cumulative worker "
            "chunk-copy/encoding time plus 3.63 ms WAV Blob assembly; these "
            "timings are outside the audio callback and are not a per-sample "
            "DSP percentage."
        ),
        "codec_overflow_and_memory": (
            "`make -s test-session-recorder-codec` passes 9/9 tests, including "
            "mono/stereo ring bounds, frame alignment, wrap, shared overflow "
            "truncation, maximum duration, PCM16 quantization, and bounded WAV "
            "encoding. The current matched Node v24.18 Linux V8 helper run "
            "measures 1.044 us/block processed-only (0.039159% of a 2.667 ms "
            "budget) and 2.065 us/block paired (0.077441%, +0.038282 points), "
            "with zero drops. It is not an actual browser/device callback "
            "measurement. At five minutes, the stereo WAV pair is bounded to "
            "115,200,088 B; peak browser Blob heap is unmeasured."
        ),
        "switching_and_boundaries": (
            "`make -s web-test-effect-switch-continuity-cached` separately "
            "passes with prerecorded local guitar: effect and preset changes "
            "retain audible 256-frame transitions, produce no silent blocks, "
            "and do not restart the Worklet. Native paths retain one endpoint "
            "input decode, Float32 through each effect, and one final output "
            "encode; no per-effect ADC/DAC or PCM conversions are introduced. "
            "The recorder test does not claim a physical converter test."
        ),
        "documentation": (
            "README.md, PROJECT_REQUIREMENTS.md, LATENCY_AND_QUALITY.md, and "
            "IMPLEMENTATION_CHECKLIST.md describe the paired streams, shared "
            "overflow boundary, memory/file limits, worker timing, measured "
            "copy budget, source/license boundary, and remaining full-session "
            "work. `make -s test-docs`, `make -s research-verify`, the guarded "
            "checkpoint tests, JSON parsing, and `git diff --check` pass."
        ),
    },
    "remaining": [
        "Full session/tone snapshots, editable takes, backing tracks, clip and range editing, persistence, and broader formats remain open.",
        "Native Windows, Android, and Linux recording workflows and physical endpoint behavior remain open.",
        "Browser AudioWorklet callback CPU and peak Blob/JavaScript heap remain unmeasured; actual device timing is manual follow-up.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/README.md",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Modules/Record/RecordController.cpp",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Core/RecordAudioEngine.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Modules/Record/Model/RecordSession.h",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Modules/Record/Audio/OfflineGuitarRenderer.h",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/README.md",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Modules/Record/RecordController.cpp",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Core/RecordAudioEngine.h",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Modules/Record/Model/RecordSession.h",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Modules/Record/Audio/OfflineGuitarRenderer.h",
    ],
    "qualification": (
        "This is independently authored browser recording support, not copied "
        "ToneGrid code, assets, project schema, or full RECORD parity. The "
        "ToneGrid application is AGPL-3.0-only; NAM captures, IRs, lesson/media "
        "content, and other third-party materials retain separate rights and "
        "are not copied, redistributed, or bundled."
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
        raise ValueError("duplicate paired ToneGrid recorder checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing paired recorder record differs; inspect it")
    return matches[0]


def require_prior_record(state: dict[str, object]) -> dict[str, object]:
    checkpoints = state.get("completed_checkpoints")
    if not isinstance(checkpoints, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in checkpoints if item.get("name") == processed_only.NAME]
    if len(matches) != 1:
        raise ValueError("the prior processed-only recorder checkpoint is missing or duplicated")
    prior = matches[0]
    source_urls = prior.get("source_urls")
    if (prior.get("date") != processed_only.DATE or
            prior.get("implementation_commit") != processed_only.IMPLEMENTATION_COMMIT or
            not isinstance(source_urls, list) or
            not any(TONEGRID_REVISION in url for url in source_urls)):
        raise ValueError("the prior recorder checkpoint identity or source pin changed")
    return prior


def replace_exact(value: object, old: str, new: str, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"ToneGrid roadmap {field} must remain a string")
    old_count = value.count(old)
    new_count = value.count(new)
    if old_count == 1 and new_count == 0:
        return value.replace(old, new, 1)
    if old_count == 0 and new_count == 1:
        return value
    raise ValueError(f"expected exactly one previous/new {field} appendix")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    require_prior_record(source)
    existing = matching_record(source)
    if existing is not None:
        # Historical checkpoint verification must not rewrite roadmap summaries
        # refreshed by later, independently published ToneGrid work.
        return copy.deepcopy(source)
    result = copy.deepcopy(source)
    target = processed_only.v3.roadmap(result)
    inventory = target.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != TONEGRID_REVISION:
        raise ValueError("pinned ToneGrid source revision changed; re-audit before recording")
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("independent research queue changed; inspect before applying")

    target["project_controls"] = replace_exact(
        target.get("project_controls"), OLD_CONTROLS_APPENDIX,
        PROJECT_CONTROLS_APPENDIX, "project_controls",
    )
    previous_status = target.get("status")
    if not isinstance(previous_status, str):
        raise ValueError("ToneGrid roadmap status must remain a string")
    history = target.get("status_history")
    if not isinstance(history, list):
        raise ValueError("ToneGrid roadmap status_history must remain a list")
    if previous_status != STATUS:
        previous_entry = {"date": DATE, "status": previous_status}
        if not history or history[-1] != previous_entry:
            history.append(previous_entry)
        target["status"] = STATUS

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    if verification.get("browser_session_recorder") != processed_only.CHECKPOINT_STATUS:
        raise ValueError("prior processed-only recorder verification differs")
    prior_paired = verification.get("browser_session_recorder_paired")
    if prior_paired is not None and prior_paired != STATUS:
        raise ValueError("existing paired-session verification differs")
    verification["browser_session_recorder_paired"] = STATUS
    verification["documentation"] = replace_exact(
        verification.get("documentation"), OLD_DOCUMENTATION_APPENDIX,
        DOCUMENTATION_APPENDIX, "documentation",
    )

    if existing is None:
        result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    if result != source:
        result["updated"] = DATE
    return result


def require_published_implementation() -> None:
    processed_only.require_published_implementation()
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published paired recorder checkpoint is not recorded")
    print(
        "Verified published paired ToneGrid recorder checkpoint; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"queue={len(state['next_research'])}, independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if args.action == "verify":
        verify_state()
        return 0
    if updated == state:
        print("Paired ToneGrid recorder checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one checkpoint ({len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}) and update only the ToneGrid roadmap"
        )
        print("will preserve all prior records, both cursors, and the 19-item independent queue")
    elif args.action == "apply":
        processed_only.v3.v2.write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded paired browser recorder implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
