#!/usr/bin/env python3
"""Append browser NAM input-compensation checkpoints to research-state.json."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_browser_preset_v2_checkpoint as preset_v2


ROOT = preset_v2.ROOT
STATE_PATH = preset_v2.STATE_PATH
DATE = "2026-12-18"
TONEGRID_REVISION = preset_v2.TONEGRID_REVISION
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
SOURCE_BASE = preset_v2.SOURCE_BASE
ROADMAP_NAME = preset_v2.ROADMAP_NAME
IMPLEMENTATION_COMMITS = (
    "f8a1e98ace912c9c4707c9a3e6611e61f8c4a2f3",
    "35dc8984fdc874b3781c1f2077653b6048d61e6c",
)

COMPENSATION_NAME = "ToneGrid source adoption — browser NAM input compensation"
LIBRARY_NAME = "ToneGrid source adoption — browser NAM compensation library persistence"

COMPENSATION_STATUS = (
    f"Implementation/docs commit {IMPLEMENTATION_COMMITS[0]} is published and "
    "verified on upstream main. The HeadlessChrome local-DI test validates the "
    "0 dB default, −24…+24 dB bound, +6 dB preset base, −6 dB scene override, "
    "inherited scene value, and live +9 dB update through the same Float32 NAM "
    "stage. Live changes use a 256-input-sample ramp, add no chain-sized buffer, "
    "and preserve the existing Worklet. A coarse 1 ms timer reports the whole "
    "NAM callback, not incremental compensation CPU or target-device deadlines."
)

LIBRARY_STATUS = (
    f"Implementation/docs commit {IMPLEMENTATION_COMMITS[1]} is published and "
    "verified on upstream main. HeadlessChrome verifies exact-hash NAM preset "
    "save/reload/open, +6/−6 dB compensation round-trip, explicit review/apply "
    "and restore, existing storage bounds, and rejection of a mismatched model "
    "before any write. Model bytes remain an opt-in, hash-verified sidecar; "
    "library persistence adds no DSP callback work, audio buffers, or sample "
    "conversions."
)

COMPENSATION_RECORD: dict[str, object] = {
    "name": COMPENSATION_NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; browser behavior "
        "is independently implemented in Multifx."
    ),
    "feature": (
        "Add bounded, real-time-safe per-model NAM input compensation to the "
        "browser/WASM NAM path and read validated preset base/scene values."
    ),
    "category": "browser/WASM NAM input compensation",
    "documented_controls": (
        "The pinned ToneGrid NamInputCompensation source describes an optional "
        "per-model pre-inference listening trim. It is distinct from electrical "
        "interface calibration and post-model loudness normalization."
    ),
    "project_controls": (
        "The browser control defaults to 0 dB and accepts −24…+24 dB. Validated "
        "native v2/v3 NAM preset base values and scene overrides use the same "
        "control. A changed target ramps over 256 mono NAM input samples using "
        "the existing scratch path and lock-free 32-bit atomics; it allocates "
        "nothing, does not reset the model, and adds no sample buffer or fixed "
        "latency. Stable 0 dB retains the copy-only path. This does not calibrate "
        "the audio interface."
    ),
    "verification": {
        "browser_audio": (
            "`make -s web-test-nam-model-worklet-current` passes in HeadlessChrome "
            "151 on local prerecorded 48 kHz stereo Guitar-TECHS DI with the "
            "repository A2.nam model. It covers +6 dB base compensation, −6 dB "
            "scene compensation, inherited +6 dB, live +9 dB update, audible "
            "output change, neutral reset, zero silent transition blocks, and no "
            "AudioWorklet restart. The observed active model lower bound, chain, "
            "and WASM memory are 57,908 B / 103,727,024 B / 120,848,384 B; no "
            "additional chain-sized buffer is allocated."
        ),
        "cpu_memory_boundary": (
            "The browser's 1 ms fallback clock reports 37.5% for the whole NAM "
            "callback in the recorded run; this is quantized and cannot isolate "
            "the compensation multiply or establish target-device deadline "
            "safety. No new DSP stage, model reset, audio buffer, or endpoint "
            "sample-format conversion is added. Endpoint PCM is decoded once "
            "before the shared Float32 chain and encoded once after it."
        ),
        "build_and_docs": (
            "`make -s web-build`, `make -s web-test-diagnostics`, `make -s "
            "test-docs` (326 source requirements / 354 tracked rows), and "
            "`make -s windows-cross-build` pass. The build emits existing "
            "third-party NAM/Eigen warnings; no new browser build failure is "
            "reported."
        ),
    },
    "remaining": [
        "Persist hash-bound browser NAM preset compensation through the local library; this was completed separately in the following checkpoint.",
        "Measure isolated incremental compensation CPU on a suitable clock and verify sustained target-device deadlines and physical playback.",
        "Implement electrical input/interface calibration separately from per-model compensation.",
    ],
    "official_sources": {
        "urls": [
            f"{SOURCE_BASE}/Source/NamInputCompensation.h",
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        ],
        "revision": f"Pinned public main snapshot {TONEGRID_REVISION}; source tree {TONEGRID_TREE}.",
    },
    "source_urls": [
        f"{SOURCE_BASE}/Source/NamInputCompensation.h",
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
    ],
    "qualification": (
        "This is independently authored browser behavior based on the documented "
        "per-model listening-trim role, not ToneGrid code or DSP parity. The "
        "coarse browser timer measures the entire NAM callback. Electrical "
        "calibration, incremental multiply cost, device deadlines, and physical "
        "audio behavior are not established."
    ),
    "implementation_commit": IMPLEMENTATION_COMMITS[0],
    "status": COMPENSATION_STATUS,
}

LIBRARY_RECORD: dict[str, object] = {
    "name": LIBRARY_NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; this is an "
        "independent browser-local extension over the existing NAM preset path."
    ),
    "feature": (
        "Persist a supported exact-hash final NAM preset and its bounded input "
        "compensation base/scene values through the browser-local library."
    ),
    "category": "browser-local NAM preset/library persistence",
    "documented_controls": (
        "The pinned ToneGrid sources describe local preset state and a separate "
        "NAM model library. They do not prescribe this browser IndexedDB schema "
        "or its explicit restore flow."
    ),
    "project_controls": (
        "The browser library accepts only the existing importer subset with one "
        "final NAM stage, one safe relative-path model reference, exact lowercase "
        "SHA-256, and bounded provenance. It round-trips the stage's input "
        "compensation base and scene override. The optional model bytes are "
        "stored separately under the exact hash and may be restored only after "
        "integrity verification, with playback stopped; restore starts bypassed. "
        "A mismatched attachment is rejected before writing. Opening only stages "
        "the preset for review; Apply is separate. Other assets and controllers "
        "remain unsupported."
    ),
    "verification": {
        "browser_library": (
            "`make -s web-test-preset-library` passes in HeadlessChrome 151. "
            "It verifies a +6 dB base and −6 dB scene compensation round-trip "
            "through IndexedDB reload/open, exact model-hash binding, mismatched "
            "attachment rejection without writes, explicit Apply/restore, the "
            "existing 16-preset and 1 MiB document bounds, shared-model storage, "
            "and zero network/device/AudioContext activity. The eight-byte test "
            "model fixture measured 10.400/10.380/10.385 ms save/open/restore; "
            "these are UI/storage wall times, not NAM DSP or production model "
            "load cost."
        ),
        "production_nam_and_audio_boundary": (
            "`make -s web-test-nam-model-worklet-current` passes on local "
            "prerecorded 48 kHz stereo Guitar-TECHS DI and the repository A2.nam "
            "model (665,758 B; exact-file SHA-256 "
            "2d2d744516dc0197737a2c5001010429692d4cb20d72b08264781de626fcf4ca). "
            "The production path retains the same Worklet, uses its existing "
            "256-frame enable/bypass transitions with zero silent blocks, and "
            "reports 57,908 B model lower bound / 103,727,024 B chain / "
            "120,848,384 B WASM memory with zero added chain-sized buffer bytes. "
            "Input/output remain one shared Float32 stream between the endpoint "
            "PCM decode and final PCM encode."
        ),
        "resource_boundary": (
            "Preset/library persistence adds 0% DSP callback work, 0 audio "
            "buffers, no effect state, and no sample-format conversion. The "
            "coarse 1 ms Worklet timer measures the full NAM callback and does "
            "not prove device deadlines. `make -s web-build`, `make -s "
            "test-docs` (326/354), and `git diff --check` pass."
        ),
    },
    "remaining": [
        "Implement live NAM model replacement only after off-thread preparation/retirement, peak memory, tail policy, rollback, and deadline behavior are demonstrated.",
        "Complete arbitrary graph editing, all supported stage parameters, asset packaging, controllers, and Windows/Android/Linux library parity.",
        "Verify physical endpoint playback, sustained target-device timing, screen-reader behavior, and human listening manually.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"{SOURCE_BASE}/README.md",
            f"{SOURCE_BASE}/Source/Content/Presets/RigState.h",
            f"{SOURCE_BASE}/Source/Content/Presets/RigCodec.h",
            f"{SOURCE_BASE}/Source/Content/Amps/NamLibraryService.h",
            f"{SOURCE_BASE}/LICENSING.md",
            f"{SOURCE_BASE}/CONTENT.md",
        ],
        "revision": f"Pinned public main snapshot {TONEGRID_REVISION}; source tree {TONEGRID_TREE}.",
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"{SOURCE_BASE}/README.md",
        f"{SOURCE_BASE}/Source/Content/Presets/RigState.h",
        f"{SOURCE_BASE}/Source/Content/Presets/RigCodec.h",
        f"{SOURCE_BASE}/Source/Content/Amps/NamLibraryService.h",
        f"{SOURCE_BASE}/LICENSING.md",
        f"{SOURCE_BASE}/CONTENT.md",
    ],
    "qualification": (
        "This is an independently authored local browser library path, not "
        "ToneGrid code, preset-format, DSP, or product parity. No ToneGrid "
        "models, captures, presets, IRs, artwork, or lessons are copied or "
        "bundled. The single final NAM stage, library bounds, stopped-playback "
        "restore, and current importer subset are project limitations."
    ),
    "implementation_commit": IMPLEMENTATION_COMMITS[1],
    "status": LIBRARY_STATUS,
}

RECORDS = (COMPENSATION_RECORD, LIBRARY_RECORD)

ROADMAP_CONTROLS_APPENDIX = (
    " Browser/WASM per-model NAM input compensation is available with a 0 dB "
    "default, −24…+24 dB range, and 256-sample control ramp on the existing "
    "Float32 NAM input path. Validated native preset base/scene values are "
    "applied and persisted by the browser-local library. One final exact-hash "
    "NAM stage is supported; its bytes are an opt-in, separately verified "
    "sidecar and restore is explicit while playback is stopped."
)
ROADMAP_STATUS_APPENDIX = (
    f" Browser NAM input compensation is published in {IMPLEMENTATION_COMMITS[0]} "
    f"and its hash-bound preset-library persistence in {IMPLEMENTATION_COMMITS[1]}. "
    "The local browser path preserves base/scene values, rejects a mismatched "
    "attached model, and keeps model bytes separate from preset JSON. Full "
    "graph, controller, cross-platform library, live-swap, and physical-device "
    "work remains open."
)
ROADMAP_DOCUMENTATION_APPENDIX = (
    " The browser compensation range, neutral default, 256-sample ramp, "
    "same-Float32-chain behavior, and local preset/library round-trip are "
    "documented. HeadlessChrome local-guitar checks pass for base and scene "
    "compensation, exact-hash attachment, mismatch rejection without storage "
    "mutation, explicit review/apply/restore, and existing no-silent 256-frame "
    "NAM enable/bypass transitions. The browser storage change adds no DSP "
    "callback work, audio buffers, or endpoint format conversions; the 1 ms "
    "timing fallback is not a deadline guarantee."
)


def records(state: dict[str, object]) -> list[dict[str, object]]:
    return preset_v2.records(state)


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [
        item for item in records(state)
        if item.get("name") == ROADMAP_NAME
    ]
    if len(matches) != 1:
        raise ValueError("expected one ToneGrid full-source adoption roadmap")
    return matches[0]


def matching_record(state: dict[str, object], expected: dict[str, object]) -> dict[str, object] | None:
    matches = [
        item for item in records(state)
        if item.get("name") == expected["name"]
    ]
    if len(matches) > 1:
        raise ValueError(f"duplicate checkpoint records found: {expected['name']}")
    if not matches:
        return None
    if matches[0] != expected:
        raise ValueError(f"existing checkpoint differs: {expected['name']}")
    return matches[0]


def append_once(target: dict[str, object], key: str, appendix: str) -> None:
    value = target.get(key)
    if not isinstance(value, str):
        raise ValueError(f"roadmap {key} must remain a string")
    if appendix not in value:
        if appendix.strip() in value:
            raise ValueError(f"partial roadmap note found in {key}")
        target[key] = value.rstrip() + appendix


def require_published_implementations() -> None:
    if preset_v2.v3.v2.git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = preset_v2.v3.v2.git("rev-parse", "HEAD")
    fetched = preset_v2.v3.v2.git("rev-parse", "FETCH_HEAD")
    upstream = preset_v2.v3.v2.git("rev-parse", "origin/main")
    if head != fetched or head != upstream:
        raise ValueError("fetch and synchronize origin/main before ledger changes")
    for commit in IMPLEMENTATION_COMMITS:
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", commit, "FETCH_HEAD"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    state_records = records(source)
    target = roadmap(source)
    inventory = target.get("source_inventory")
    if not isinstance(inventory, dict) or \
            inventory.get("revision") != TONEGRID_REVISION or \
            inventory.get("tree") != TONEGRID_TREE:
        raise ValueError("the pinned ToneGrid source revision/tree changed")
    if len(source.get("next_research", [])) != 19:
        raise ValueError("the independent research queue changed; inspect before applying")
    for expected in RECORDS:
        matching_record(source, expected)

    result = copy.deepcopy(source)
    updated_roadmap = roadmap(result)
    previous_status = updated_roadmap.get("status")
    if not isinstance(previous_status, str):
        raise ValueError("roadmap status must remain text")
    append_once(updated_roadmap, "project_controls", ROADMAP_CONTROLS_APPENDIX)
    append_once(updated_roadmap, "status", ROADMAP_STATUS_APPENDIX)

    verification = updated_roadmap.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("roadmap verification must remain an object")
    for key, expected in (
        ("browser_nam_input_compensation", COMPENSATION_STATUS),
        ("browser_nam_compensation_library", LIBRARY_STATUS),
    ):
        existing = verification.get(key)
        if existing is not None and existing != expected:
            raise ValueError(f"existing roadmap verification differs: {key}")
        verification[key] = expected
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("roadmap documentation verification must remain a string")
    if ROADMAP_DOCUMENTATION_APPENDIX not in documentation:
        if ROADMAP_DOCUMENTATION_APPENDIX.strip() in documentation:
            raise ValueError("partial browser NAM compensation documentation note found")
        verification["documentation"] = documentation.rstrip() + ROADMAP_DOCUMENTATION_APPENDIX

    history = updated_roadmap.get("status_history")
    if not isinstance(history, list):
        raise ValueError("roadmap status_history must remain a list")
    if not previous_status.endswith(ROADMAP_STATUS_APPENDIX):
        previous_status_entry = {
            "date": updated_roadmap.get("status_checked_at", "unknown"),
            "status": previous_status,
        }
        if previous_status_entry not in history:
            history.append(previous_status_entry)
    history_note = (
        f"Refreshed {DATE} after published browser NAM compensation commits "
        f"{IMPLEMENTATION_COMMITS[0]} and {IMPLEMENTATION_COMMITS[1]}. The "
        "browser library now round-trips one exact-hash NAM model reference and "
        "its bounded input-compensation base/scene values; model bytes remain "
        "an opt-in sidecar. Broader graph and host work remains open."
    )
    history_note_entry = {"date": DATE, "status": history_note}
    note_count = history.count(history_note_entry)
    if note_count > 1:
        raise ValueError("duplicate browser NAM compensation history entries found")
    if note_count == 1:
        history.remove(history_note_entry)
    history.append(history_note_entry)
    updated_roadmap["status_checked_at"] = DATE

    updated_records = records(result)
    for expected in RECORDS:
        if matching_record(result, expected) is None:
            updated_records.insert(0, copy.deepcopy(expected))
    result["updated"] = DATE
    return result


def verify_state() -> None:
    require_published_implementations()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published browser NAM compensation checkpoints are not recorded")
    print(
        "Verified browser NAM compensation checkpoints; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_implementations()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if args.action == "verify":
        verify_state()
        return 0
    if updated == state:
        print("Browser NAM compensation checkpoints already recorded; no state changed.")
        return 0
    if args.action == "plan":
        missing = sum(matching_record(state, item) is None for item in RECORDS)
        print(f"published implementation commits: {', '.join(IMPLEMENTATION_COMMITS)}")
        print(
            f"will prepend {missing} checkpoint record(s) and update the ToneGrid "
            "roadmap only"
        )
        print(
            "will preserve the source pin/tree, prior records, both research cursors, "
            "the current checkpoint, and all 19 queued items"
        )
    elif args.action == "apply":
        preset_v2.v3.v2.write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print("Recorded browser NAM compensation and library checkpoints")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
