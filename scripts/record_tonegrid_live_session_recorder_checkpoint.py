#!/usr/bin/env python3
"""Record the published live-microphone recorder checkpoint in the roadmap."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_paired_session_recorder_checkpoint as paired


ROOT = paired.ROOT
STATE_PATH = paired.STATE_PATH
DATE = "2026-12-22"
NAME = "ToneGrid source adoption — live microphone and pre-armed browser project recording"
IMPLEMENTATION_COMMIT = "e40018bce8cb17cb522bd67db9bb990d9343c95c"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
QUEUE_LENGTH = 19

STATUS = (
    f"The live-microphone and pre-armed project/lane browser recorder is "
    f"published in {IMPLEMENTATION_COMMIT}. A capture can target a newly "
    "created or existing local same-rate project and Guitar 1/Guitar 2 lane; "
    "file and microphone inputs use the same paired dry/processed capture. "
    "Saving or attaching the take remains an explicit post-stop action. The "
    "fake-Chrome WAV acceptance passes, while physical microphone/device "
    "behavior and longer-duration capture remain manual."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "HeadlessChrome 151 using the existing repository-local prerecorded "
        "48 kHz stereo Guitar-TECHS DI as a fake microphone input; no physical "
        "microphone or endpoint was used."
    ),
    "feature": (
        "Pre-arm a local browser session project and Guitar 1/Guitar 2 lane, "
        "then capture file or microphone input as paired dry and processed "
        "tracks; save or attach the completed take explicitly after stop."
    ),
    "category": "browser session recording",
    "source_revision": {
        "main": TONEGRID_REVISION,
        "checked_at": DATE,
    },
    "documented_controls": (
        "The pinned ToneGrid main source crosswalk documents its RECORD "
        "workflow. The project-authored browser route adds pre-armed local "
        "project/lane selection and file or microphone capture; this does not "
        "claim ToneGrid UI, schema, or full RECORD workflow parity."
    ),
    "project_controls": (
        "The main browser recorder lets the user select a new or existing "
        "same-rate local project and Guitar 1/Guitar 2 lane before capture. "
        "File and microphone input enter the existing paired dry/processed "
        "AudioWorklet path and bounded 65,536-frame ring. The frozen project "
        "and lane target is retained while recording; after stop, creating or "
        "attaching the take and its manifest, dry WAV, processed WAV, and tone "
        "snapshot is explicit. At 48 kHz stereo the ring is 1,048,612 B. This "
        "adds no effect stage, fixed latency, Worklet restart, chain/WASM "
        "memory growth, or per-effect PCM conversion."
    ),
    "verification": {
        "browser_live_capture": (
            "`make -s web-test-session-recorder-cached` passes HeadlessChrome "
            "151 using the local Guitar-TECHS 48 kHz stereo WAV at RMS "
            "0.047027 as fake microphone input. The live take contains 13,312 "
            "frames at 48 kHz, two dry plus two processed channels, a "
            "1,048,612 B ring, and zero dropped frames. Across 89 aligned "
            "blocks with dry RMS > 0.01, processed RMS is > 0.0001; no clear "
            "input block produces silent processed output. Four of four "
            "effect-toggle windows remain audible. Worklet, WASM, and chain "
            "memory remain stable; the microphone track ends after stop."
        ),
        "project_and_permission_controls": (
            "The same browser acceptance verifies project/lane pre-arm and "
            "post-stop create/attach behavior. Permission denial preserves "
            "the selected project; a double-click issues exactly one "
            "permission request. `globalPlaybackStopDisabledDuringCapture` "
            "is true. These checks use the fake Chrome WAV route, not a "
            "physical microphone."
        ),
        "globalPlaybackStopDisabledDuringCapture": True,
        "helper_benchmark": (
            "Node v24.18 Linux V8, 20,000 128-frame blocks: processed-only "
            "1.463 us/block (0.054854% of a 2.666667 ms block budget); paired "
            "dry+processed 2.901 us/block (0.108797%); incremental paired "
            "copy work is 0.107877%; 1,048,612 B ring; zero drops. This is "
            "a helper benchmark, not browser/device callback CPU or DSP "
            "measurement."
        ),
        "switching_and_boundaries": (
            "`make -s "
            "web-test-effect-switch-continuity-cached "
            "test-preset-graph-runtime test-wasapi-preset-graph-processor "
            "test-android-audio-boundary test-linux-jack-preset-graph` passes "
            "the automated no-gap and host-boundary regression set. Existing "
            "Float32 processing and endpoint-only conversion boundaries are "
            "preserved; no ADC/DAC or PCM conversion is inserted per effect."
        ),
        "source_and_scope": (
            "The source crosswalk in README.md now states that the main "
            "recorder pre-arms a project/lane and supports file or microphone "
            "input, with explicit post-stop save/attach. The recorder remains "
            "a bounded browser slice, not full ToneGrid RECORD parity."
        ),
    },
    "remaining": [
        "Test with a physical microphone and real browser permission/device selection on supported operating systems.",
        "Exercise longer live captures and measure peak browser Blob/JavaScript heap and actual device callback timing.",
        "Native Windows, Android, and Linux session-recording workflows and full tone-graph reconstruction remain open.",
    ],
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/README.md",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Modules/Record/RecordController.cpp",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Core/RecordAudioEngine.h",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Modules/Record/Model/RecordSession.h",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Modules/Record/Audio/OfflineGuitarRenderer.h",
    ],
    "qualification": (
        "The main recorder route is an independent project implementation. "
        "The automated microphone test injects an existing local prerecorded "
        "guitar WAV through fake Chrome; it does not verify an electrical "
        "input, physical microphone, OS permission UI, or target-device timing. "
        "No ToneGrid source, assets, captures, or effect code were copied."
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
        raise ValueError("duplicate live ToneGrid recorder checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing live recorder record differs; inspect it")
    return matches[0]


def require_state_guards(state: dict[str, object]) -> None:
    checkpoints = state.get("completed_checkpoints")
    if not isinstance(checkpoints, list):
        raise ValueError("completed_checkpoints must remain a list")
    prior = paired.matching_record(state)
    if prior is None:
        raise ValueError("the historical paired browser-recorder record is missing")
    if prior.get("implementation_commit") != paired.IMPLEMENTATION_COMMIT:
        raise ValueError("the historical paired-recorder implementation changed")
    if prior.get("source_urls") is None or not any(
        TONEGRID_REVISION in url
        for url in prior.get("source_urls", [])
        if isinstance(url, str)
    ):
        raise ValueError("the historical paired-recorder source pin changed")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != QUEUE_LENGTH:
        raise ValueError("the 19-item independent research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"independent cursor {key} must remain an object")
    if not isinstance(state.get("current_checkpoint"), dict):
        raise ValueError("current_checkpoint must remain an object")
    if not isinstance(state.get("latest_audit"), dict):
        raise ValueError("latest_audit must remain an object")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    require_state_guards(source)
    existing = matching_record(source)
    if existing is not None:
        return copy.deepcopy(source)
    result = copy.deepcopy(source)
    result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def require_published_implementation() -> None:
    paired.require_published_implementation()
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
        raise ValueError("published live recorder checkpoint is not recorded")
    print(
        "Verified published live ToneGrid recorder checkpoint; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"queue={len(state['next_research'])}, both independent cursors and "
        "current_checkpoint/latest_audit preserved."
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
        print("Live ToneGrid recorder checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one checkpoint ({len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}); historical paired record stays unchanged"
        )
        print(
            "will preserve source pin, the 19-item queue, both independent cursors, "
            "current_checkpoint, and latest_audit"
        )
    elif args.action == "apply":
        paired.processed_only.v3.v2.write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded live browser recorder implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
