#!/usr/bin/env python3
"""Record the published per-slot browser NAM normalization checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_browser_scene_v3_checkpoint as v3


ROOT = v3.ROOT
STATE_PATH = v3.STATE_PATH
DATE = "2026-12-22"
NAME = "ToneGrid source adoption — per-slot browser NAM normalization and trim metadata"
IMPLEMENTATION_COMMIT = "119f006d91b2f00d028c1603badf92fc7ccb31ad"
TONEGRID_REVISION = v3.TONEGRID_REVISION
ROADMAP_NAME = v3.ROADMAP_NAME

PROJECT_CONTROLS_APPENDIX = (
    " The browser NAM panel now has an independent fixed-gain normalizer for "
    "each of its two slots: Off and 0 dB by default, a -24…+24 dB trim with "
    "0.1 dB slider steps, and saved base/scene state keyed by stable stage ID. "
    "The normal browser preset import and restore path validates and applies "
    "both values. A separate local model inspector reports only a finite "
    "version-1 `metadata.Tonegrid_Normalization.trim_db` in the inclusive "
    "range; the metadata is read-only and never auto-applied."
)
DOCUMENTATION_APPENDIX = (
    " README.md and IMPLEMENTATION_CHECKLIST.md record per-slot normalization "
    "and the separate read-only model metadata view. Native inspector, NAM "
    "runtime and post-processor tests pass, along with browser diagnostics, "
    "preset library/import, local-file metadata inspection, and the production "
    "two-slot Worklet test on prerecorded 48 kHz stereo Guitar-TECHS DI. The "
    "test verifies independent base/scene values, 25 ms gain ramps, no silent "
    "audible transition blocks, no Worklet restart, and unchanged chain/WASM/"
    "model memory of 104,024,740 / 120,848,384 / 117,560 B before/after "
    "normalization changes. The browser's 1 ms timer is too coarse to isolate "
    "normalizer DSP cost or establish a device deadline."
)
STATUS_APPENDIX = (
    f" Per-slot browser NAM normalization and read-only version-1 model trim "
    f"metadata are published in {IMPLEMENTATION_COMMIT}; distinct-model "
    "playback and precise browser callback timing remain unverified."
)

CHECKPOINT_STATUS = (
    f"Implementation commit {IMPLEMENTATION_COMMIT} is published and verified "
    "on upstream main. `make -s test-nam-model-inspector "
    "test-nam-model-runtime test-nam-post-processor web-test-diagnostics "
    "web-test-preset-library web-test-nam-inspector "
    "web-test-nam-model-worklet-current` passes. HeadlessChrome 151 on local "
    "prerecorded Guitar-TECHS DI verifies independent settings for two NAM "
    "slots, normal native-preset import and scene restore, 25 ms normalization "
    "ramps, zero silent audible transition blocks, and no Worklet restart. "
    "Chain/WASM/model memory remains 104,024,740 / 120,848,384 / 117,560 B "
    "across normalization changes. The shared chain remains float32 with one "
    "conversion at each device endpoint and none between effects. The browser "
    "timer uses a 1 ms fallback; 37.5–75% whole-callback readings are not a "
    "precise marginal DSP measurement. Distinct-model playback and physical "
    "device timing remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Pinned ToneGrid public main and HeadlessChrome 151 on local "
        "prerecorded 48 kHz stereo Guitar-TECHS DI; no physical endpoint or "
        "human listening comparison was performed."
    ),
    "source_revision": {"pinned_main": TONEGRID_REVISION},
    "feature": (
        "Expose the documented model normalization trim as read-only metadata "
        "and add independently controlled, persistable fixed-gain normalization "
        "to each supported browser NAM slot."
    ),
    "category": "browser/WASM NAM model metadata and per-slot post-processing",
    "documented_controls": (
        "The pinned source file Source/Content/Amps/NamAmpLibrary.h defines "
        "the optional metadata.Tonegrid_Normalization object, version 1, and "
        "its trim_db field. Only exact numeric version 1 with a finite trim "
        "inside -24…+24 dB is treated as supported metadata."
    ),
    "project_controls": (
        "Each of the two browser NAM slots exposes normalization enable and "
        "trim independently. Both default to disabled and 0 dB; trim is "
        "bounded to -24…+24 dB in 0.1 dB UI steps. Stable stage IDs bind values "
        "to native preset base and scene data. The normal browser import and "
        "restore path validates supported schema-v7–v11 values before applying "
        "them. The local model inspector shows valid ToneGrid trim separately "
        "and never applies metadata to model or preset controls. Disabled trim "
        "updates store settings without changing samples or adding a fade."
    ),
    "verification": {
        "native": (
            "`make -s test-nam-model-inspector test-nam-model-runtime "
            "test-nam-post-processor` passes. The inspector covers valid and "
            "boundary trims, missing/unsupported/non-numeric/out-of-range "
            "metadata, malformed JSON, and duplicate keys."
        ),
        "browser": (
            "`make -s web-test-diagnostics web-test-preset-library "
            "web-test-nam-inspector web-test-nam-model-worklet-current` passes "
            "in HeadlessChrome 151. Local prerecorded Guitar-TECHS DI verifies "
            "both slot controls, base and scene persistence through normal "
            "import/restore, read-only model metadata display, 25 ms active "
            "normalization ramps, no silent blocks, and no Worklet restart."
        ),
        "memory_and_dsp": (
            "Chain/WASM/model memory remains 104,024,740 / 120,848,384 / "
            "117,560 B across normalization controls, base restore, and scene "
            "restore; no additional chain-sized audio buffer is allocated. The "
            "browser's 1 ms timing fallback reports quantized 37.5–75% "
            "whole-callback use and cannot isolate the marginal normalizer cost "
            "or prove a callback deadline."
        ),
        "audio_boundary": (
            "The browser AudioWorklet uses the existing shared Float32 effect "
            "chain. Device samples convert once at the input endpoint and the "
            "final result converts once at output; normalization and preset "
            "changes add no ADC/DAC or PCM conversion between effect stages."
        ),
        "documentation": (
            "README.md and IMPLEMENTATION_CHECKLIST.md describe the source "
            "field, supported bounds, no-auto-apply behavior, memory, timing "
            "limits, and remaining distinct-model/device checks. `make -s "
            "test-docs` verifies 325 source requirements and 354 tracked rows; "
            "the guarded research record and `research-verify` are run after "
            "ledger application."
        ),
    },
    "remaining": [
        "Verify playback with two different supported NAM model files; only the same local A2 capture is available in the test fixture.",
        "Obtain precise target-device CPU and memory measurements; HeadlessChrome's millisecond timer cannot isolate the normalizer cost.",
        "Complete physical audio routing and human listening checks after the broader ToneGrid application work is finished.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Content/Amps/NamAmpLibrary.h",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Content/Amps/NamAmpLibrary.h",
    ],
    "qualification": (
        "This is an independent implementation of a supported metadata field "
        "and browser control flow, not ToneGrid source or DSP parity. No "
        "ToneGrid AGPL application code, model weights, presets, IRs, artwork, "
        "or lesson content are copied or bundled. The metadata inspector is "
        "read-only; displayed trim is not treated as a recommendation or "
        "automatically applied correction."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
}


def records(state: dict[str, object]) -> list[dict[str, object]]:
    return v3.records(state)


def roadmap(state: dict[str, object]) -> dict[str, object]:
    return v3.roadmap(state)


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser NAM normalization checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing browser NAM normalization record differs; inspect it")
    return matches[0]


def require_published_implementation() -> None:
    v3.require_published_implementation()
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def validate_state(state: dict[str, object]) -> None:
    if not isinstance(state.get("current_checkpoint"), dict):
        raise ValueError("current_checkpoint must remain an object")
    if not isinstance(state.get("latest_audit"), dict):
        raise ValueError("latest_audit must remain an object")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("expected the independent 19-item research queue")
    target = roadmap(state)
    if not isinstance(target.get("remaining"), list):
        raise ValueError("ToneGrid roadmap remaining items must remain a list")
    if not isinstance(target.get("project_controls"), str):
        raise ValueError("ToneGrid project_controls must remain text")
    if not isinstance(target.get("status"), str):
        raise ValueError("ToneGrid roadmap status must remain text")
    if not isinstance(target.get("verification"), dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")


def append_once(target: dict[str, object], key: str, appendix: str, label: str) -> None:
    value = target.get(key)
    if not isinstance(value, str):
        raise ValueError(f"roadmap {key} must remain text")
    if appendix not in value:
        if appendix.strip() in value:
            raise ValueError(f"partial browser NAM normalization {label} note found")
        target[key] = value.rstrip() + appendix


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_state(source)
    existing = matching_record(source)
    result = copy.deepcopy(source)
    target = roadmap(result)
    append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX, "controls")
    append_once(target, "status", STATUS_APPENDIX, "status")

    verification = target["verification"]
    previous = verification.get("browser_nam_normalization_metadata")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing browser NAM normalization verification differs")
    verification["browser_nam_normalization_metadata"] = CHECKPOINT_STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("ToneGrid roadmap documentation verification must remain text")
    append_once(verification, "documentation", DOCUMENTATION_APPENDIX, "documentation")

    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    if result != source:
        result["updated"] = DATE
    return result


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published browser NAM normalization checkpoint is not recorded")
    print(
        "Verified published browser NAM normalization checkpoint; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "active checkpoint, both cursors, and independent queue preserved."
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
        print("Browser NAM normalization research record is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"will prepend one checkpoint ({len(records(state))} -> {len(records(updated))})")
        print("will update only the ToneGrid roadmap controls, status, and verification")
        print("will preserve current_checkpoint, latest_audit, both cursors, and all 19 queued items")
    else:
        v3.v2.write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded browser NAM normalization implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
