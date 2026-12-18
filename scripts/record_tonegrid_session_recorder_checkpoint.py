#!/usr/bin/env python3
"""Record the published bounded browser recorder in the ToneGrid roadmap."""

from __future__ import annotations

import argparse
import copy
import json
import re
import subprocess

import record_tonegrid_browser_scene_v3_checkpoint as v3


ROOT = v3.ROOT
STATE_PATH = v3.STATE_PATH
DATE = "2026-12-16"
NAME = "ToneGrid source adoption — bounded browser processed-take recorder"
IMPLEMENTATION_COMMIT = "070f346e02a2f7ee3786cbce521c8cadccf67192"
TONEGRID_REVISION = v3.TONEGRID_REVISION
SOURCE_BASE = v3.SOURCE_BASE
ROADMAP_NAME = v3.ROADMAP_NAME
OLD_COMPLETED_COUNT = (
    "after this record, make -s research-verify should report "
    "282 completed checkpoints / 19 queued."
)
NEW_COMPLETED_COUNT = (
    "after this record, make -s research-verify should report "
    "283 completed checkpoints / 19 queued."
)

PROJECT_CONTROLS_APPENDIX = (
    " Browser processed-take recording captures only the final mono/stereo "
    "float32 AudioWorklet output into a bounded 65,536-frame shared ring; a "
    "worker writes chunked PCM16 WAV, up to five minutes, to a local download. "
    "The audio callback copies samples and updates atomics without waiting, "
    "allocating a status object, or posting seal/overflow messages; the worker "
    "observes sealed state. Overflow preserves only the contiguous prefix and "
    "reports dropped frames. At 48 kHz stereo the ring is 524,320 B and the "
    "maximum WAV is 57,600,044 B. The tap adds no effect DSP or in-chain "
    "format conversion."
)
DOCUMENTATION_APPENDIX = (
    " The bounded browser recorder passes HeadlessChrome 151 on the local "
    "48 kHz stereo Guitar-TECHS DI: Play, record, stop, worker WAV export and "
    "decode produce 48,640 frames / 1.01333 s, 194,604 B PCM16 WAV, and zero "
    "dropped frames. Exported samples match the final worklet output within "
    "PCM16 quantization (maximum error 1.52587890625e-5); worklet identity and "
    "102,694,180 B chain / 120,848,384 B WASM memory remain unchanged. Codec "
    "tests pass 7/7; effect/scene continuity tests remain gapless. The Linux "
    "Node V8 ring-copy microbenchmark at 48 kHz stereo/128 frames reports "
    "0.927 microseconds per block or 0.034758% of the 2.667 ms block budget; "
    "this is not an AudioWorklet or device callback measurement. No new DSP "
    "stage or per-effect conversion is added. This remains one processed take, "
    "not full RECORD parity: dry/editable tracks, session/tone snapshots, "
    "multitrack guitar/backing, punch-in/range editing, broader formats, and "
    "Windows/Android/Linux recording remain open."
)
STATUS_APPENDIX = (
    f" The bounded browser processed-take recorder is published in "
    f"{IMPLEMENTATION_COMMIT}; it is one output-only recording slice, not a "
    "complete general session recorder."
)
PAIRED_RECORD_NAME = (
    "ToneGrid source adoption — paired browser DI and processed recording"
)

CHECKPOINT_STATUS = (
    f"Implementation/docs commits a0fb2bd7336c48ea7aaf56f85b261573324f6e68 "
    f"and {IMPLEMENTATION_COMMIT} are published and verified on upstream main. "
    "`make -s test-session-recorder-codec` passes 7/7. The HeadlessChrome 151 "
    "local-Guitar-TECHS recorder test verifies Play, start/stop, PCM16 WAV "
    "decode and frame count, final-worklet output within quantization, zero "
    "drops, stable worklet identity, and unchanged chain/WASM memory. The "
    "48 kHz stereo result is 48,640 frames / 1.01333 s and 194,604 B. The "
    "effect/scene continuity smoke passes without silent switch blocks or "
    "worklet restart. `make -s test-docs` passes 326 requirements / 354 rows. "
    "The 65,536-frame ring is 524,320 B and the five-minute 48 kHz stereo "
    "PCM16 WAV maximum is 57,600,044 B. A Node V8 copy microbenchmark is "
    "0.034758% of the 2.667 ms block budget, not a browser/device callback "
    "measurement. The callback copies final float32 output and updates "
    "atomics; only the worker creates/reporting objects after seal. No DSP "
    "stage or in-chain conversion is added. Full session editing, tracks, "
    "snapshots, formats, and non-browser hosts remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; this browser "
        "workflow is an independent partial implementation, not source parity."
    ),
    "feature": (
        "Record one bounded processed guitar take from browser playback to a "
        "local PCM16 WAV without restarting or rebuilding the effect chain."
    ),
    "category": "browser session recording",
    "documented_controls": (
        "ToneGrid's pinned README describes PLAY, JAM, LEARN, and RECORD, "
        "local presets, guitar calibration, and recording/export tools. It "
        "does not prescribe this browser-only output-take format, ring size, "
        "worker implementation, or session schema."
    ),
    "project_controls": (
        "The browser provides Record processed take, Stop recording, and a "
        "local WAV download for mono/stereo output. Capture begins when Record "
        "is armed and includes any samples before Play. The final float32 "
        "AudioWorklet output is copied to a 65,536-frame SharedArrayBuffer "
        "ring, then a background worker drains chunks and encodes PCM16 WAV. "
        "The limit is five minutes; at 48 kHz stereo the ring is 524,320 B "
        "and the file limit is 57,600,044 B. On overflow, the ring seals at "
        "the first missing frame and the result describes the contiguous "
        "prefix. Recordings remain in the browser for local download; there "
        "is no upload."
    ),
    "verification": {
        "browser_wasm": (
            "`make -s web-test-session-recorder-cached` passes HeadlessChrome "
            "151 with local prerecorded 48 kHz stereo Guitar-TECHS DI. It "
            "runs the app's Play path, arms/stops recording through the UI, "
            "decodes the resulting PCM16 WAV, verifies declared channels/rate/"
            "frames, and compares every exported sample to the final "
            "AudioWorklet output within PCM16 quantization. It captures "
            "48,640 frames / 1.01333 s (including 640 pre-Play frames), "
            "writes 194,604 B, drops no frames, restarts no worklet, and "
            "leaves chain/WASM memory at 102,694,180 B / 120,848,384 B."
        ),
        "codec_memory_and_cpu": (
            "`make -s test-session-recorder-codec` passes 7/7 tests for ring "
            "allocation, wrap, overflow sealing, maximum duration, PCM16 "
            "quantization, chunked RIFF/WAV, and invalid bounds. On Linux "
            "Node v24.18.0, the shared ring-copy helper at 48 kHz stereo/128 "
            "frames measured 0.927 microseconds/block over 20,000 blocks, "
            "0.034758% of the 2.666667 ms callback budget, with zero drops. "
            "This helper microbenchmark does not measure full browser "
            "AudioWorklet or hardware callback CPU. The ring is 524,320 B; "
            "the five-minute 48 kHz stereo PCM16 WAV maximum is 57,600,044 B."
        ),
        "continuity": (
            "`make -s web-test-effect-switch-continuity-cached` passes "
            "HeadlessChrome 151 on local Guitar-TECHS DI after recorder "
            "integration. Effect and scene switches contain no silent blocks "
            "or worklet restart; the existing chain/WASM memory is unchanged."
        ),
        "audio_boundary": (
            "The recorder taps the existing final float32 worklet output. "
            "Audio effects stay float32 through the chain; PCM16 encoding "
            "occurs in the background export worker after the chain. The "
            "worklet callback copies samples and updates atomics, while "
            "completion/seal reporting occurs outside the process callback. "
            "No ADC/DAC or PCM conversion is inserted between effects and no "
            "DSP stage is added."
        ),
        "documentation": (
            "README.md, PROJECT_REQUIREMENTS.md, and "
            "IMPLEMENTATION_CHECKLIST.md record the five-minute bound, memory "
            "limits, callback/worker split, float32 path, local-only output, "
            "measured helper CPU, and full-session limitations. `make -s "
            "test-docs` passes 326 source requirements / 354 tracked rows; "
            "research/JSON/diff checks pass after ledger application."
        ),
    },
    "remaining": [
        "Implement full session/tone snapshots, editable dry takes, multiple guitar and backing tracks, punch-in/range edits, broader import/export formats, and bounded persistence.",
        "Add equivalent recording flows to Windows, Android, and Linux hosts without callback stalls or per-effect sample-format conversions.",
        "Finish the broader saved 13-slot preset/scene and NAM browser/host integration; retain calibration/provenance, optional VST3/TONE3000 review, and JAM/LEARN scope decisions.",
        "Manual listening, target-device timing, and physical endpoint playback remain for final verification after automated work is complete.",
    ],
    "official_source": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"{SOURCE_BASE}/README.md",
            f"{SOURCE_BASE}/CONTENT.md",
            f"{SOURCE_BASE}/LICENSING.md",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"{SOURCE_BASE}/README.md",
        f"{SOURCE_BASE}/CONTENT.md",
        f"{SOURCE_BASE}/LICENSING.md",
    ],
    "qualification": (
        "This is an independently implemented browser output-only take, not "
        "ToneGrid source, DSP, file-format, or full RECORD parity. No ToneGrid "
        "AGPL application code, NAM captures, models, presets, IRs, "
        "illustrations, or lesson assets are copied or bundled. Session "
        "editing, snapshots, multitrack workflows, broader formats, Windows/"
        "Android/Linux recording, and manual device checks remain separate work."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
}


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    checkpoints = state.get("completed_checkpoints")
    if not isinstance(checkpoints, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [item for item in checkpoints if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid recorder checkpoints found")
    if not matches:
        return None
    record = matches[0]
    if (record.get("date") != DATE or
            record.get("implementation_commit") != IMPLEMENTATION_COMMIT or
            not any(TONEGRID_REVISION in url for url in record.get("source_urls", []))):
        raise ValueError("existing ToneGrid recorder identity differs; inspect it")
    return matches[0]


def require_prior_scene_record(state: dict[str, object]) -> None:
    matches = [
        item for item in state.get("completed_checkpoints", [])
        if item.get("name") == v3.NAME
    ]
    if len(matches) != 1 or matches[0] != v3.RECORD:
        raise ValueError("published browser-scene-v3 checkpoint is missing or changed")


def append_once(target: dict[str, object], key: str, appendix: str, label: str) -> None:
    value = target.get(key)
    if not isinstance(value, str):
        raise ValueError(f"ToneGrid roadmap {key} must remain a string")
    if appendix in value:
        return
    if appendix.strip() in value:
        raise ValueError(f"partial recorder {label} appendix found")
    target[key] = value.rstrip() + appendix


def update_completed_count(documentation: str) -> str:
    old = documentation.count(OLD_COMPLETED_COUNT)
    new = documentation.count(NEW_COMPLETED_COUNT)
    if old == 1 and new == 0:
        return documentation.replace(OLD_COMPLETED_COUNT, NEW_COMPLETED_COUNT)
    if old == 0 and new == 1:
        return documentation
    later = re.search(
        r"after this record, make -s research-verify should report "
        r"(\d+) completed checkpoints / 19 queued\.",
        documentation,
    )
    if old == 0 and new == 0 and later is not None and int(later.group(1)) >= 283:
        return documentation
    raise ValueError("research-verification count changed; inspect before applying")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    require_prior_scene_record(source)
    existing = matching_record(source)
    result = copy.deepcopy(source)
    target = v3.roadmap(result)
    later_paired_record = any(
        item.get("name") == PAIRED_RECORD_NAME
        for item in source.get("completed_checkpoints", [])
    )
    if not later_paired_record:
        append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX, "controls")
        append_once(target, "status", STATUS_APPENDIX, "status")
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    previous = verification.get("browser_session_recorder")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing browser-session-recorder verification differs")
    verification["browser_session_recorder"] = CHECKPOINT_STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("ToneGrid roadmap documentation verification must remain a string")
    if not later_paired_record:
        documentation = update_completed_count(documentation)
        if DOCUMENTATION_APPENDIX not in documentation:
            if DOCUMENTATION_APPENDIX.strip() in documentation:
                raise ValueError("partial browser-session-recorder documentation note found")
            documentation = documentation.rstrip() + DOCUMENTATION_APPENDIX
    verification["documentation"] = documentation
    if existing is None:
        result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    if result != source:
        result["updated"] = DATE
    return result


def require_published_implementation() -> None:
    v3.require_published_implementation()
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
        raise ValueError("published ToneGrid session-recorder checkpoint is not recorded")
    print(
        "Verified published ToneGrid session-recorder checkpoint; "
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
        print("ToneGrid session-recorder checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one checkpoint ({len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}) and update only the ToneGrid roadmap"
        )
        print("will preserve active goals, current/previous checkpoints, both cursors, and all research queue items")
    elif args.action == "apply":
        v3.v2.write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded bounded browser processed-take implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
