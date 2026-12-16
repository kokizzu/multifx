#!/usr/bin/env python3
"""Record the browser native-preset-v2 subset in the ToneGrid research ledger."""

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
NAME = "ToneGrid source adoption — browser native preset v2 subset importer"
IMPLEMENTATION_COMMIT = "46f891a9a071d165617822b6f0c1ffe5543b447a"
TONEGRID_REVISION = v3.TONEGRID_REVISION
SOURCE_BASE = v3.SOURCE_BASE
ROADMAP_NAME = v3.ROADMAP_NAME
OLD_COMPLETED_COUNT = (
    "after this record, make -s research-verify should report "
    "283 completed checkpoints / 19 queued."
)
NEW_COMPLETED_COUNT = (
    "after this record, make -s research-verify should report "
    "284 completed checkpoints / 19 queued."
)

PROJECT_CONTROLS_APPENDIX = (
    " Browser native-v2 preset import accepts a strict subset: stereo serial "
    "routing, balanced quality, no oversampling, no external assets or "
    "controllers, and version-1 Clean Boost / Standard Delay stages in the "
    "browser chain order. Supported base and scene parameters are validated "
    "before one worklet message updates the existing 162-slot chain. The "
    "existing effect fades and gain/delay ramps are reused; no second chain, "
    "sample buffer, or per-effect PCM conversion is added. Browser-only Delay "
    "modifiers are not represented in native v2. Full browser graph editing, "
    "other effect parameters, arbitrary routing, assets, controllers, and "
    "cross-platform preset parity remain open."
)
DOCUMENTATION_APPENDIX = (
    " The browser's strict native-v2 importer applies only Clean Boost and "
    "Standard Delay, including supported base/scene parameter values, to the "
    "existing WASM chain. HeadlessChrome 151 on local prerecorded 48 kHz "
    "stereo Guitar-TECHS DI verifies a live Delay-only scene, rejected input "
    "without mutation, audible output change, no silent 256-frame transition "
    "blocks, and no worklet restart. Delay state stays 6,144,648 B, chain "
    "memory 102,694,180 B, and WASM memory 120,848,384 B. No DSP stage or "
    "sample buffer was added; message-path CPU remains unmeasured. Full "
    "parameter, graph-edit, library, and native-host parity remain open."
)
STATUS_APPENDIX = (
    f" Browser native-v2 preset import is published in {IMPLEMENTATION_COMMIT}; "
    "it is a strict Clean Boost/Standard Delay subset, not complete browser "
    "preset or graph editing."
)

CHECKPOINT_STATUS = (
    f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published and "
    "verified on upstream main. `make -s web-test-effect-switch-continuity-cached` "
    "passes HeadlessChrome 151 using local prerecorded 48 kHz stereo "
    "Guitar-TECHS DI (48,000 frames). The browser imports native schema v2, "
    "applies a Delay-only scene during playback in one worklet message, "
    "rejects malformed or unsupported preset data before state changes, and "
    "verifies audible output change, a bounded 256-frame transition with no "
    "silent block, and no AudioWorklet restart. Maximum adjacent sample step "
    "is 0.0191438794 against the 0.0391438794 threshold; surrounding RMS is "
    "0.0434339491 and output-difference RMS is 0.1514046876. Delay state "
    "remains 6,144,648 B, chain memory 102,694,180 B, and WASM memory "
    "120,848,384 B. `make -s test-docs` passes 326 source requirements / "
    "354 tracked rows. No DSP stage or sample buffer was added; one-shot "
    "message-validation CPU is unmeasured. Full browser preset and "
    "cross-platform graph parity remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; this browser "
        "workflow is an independent partial implementation, not source parity."
    ),
    "feature": (
        "Import the supported part of a native version-2 preset document into "
        "the browser without replacing or duplicating its prepared audio chain."
    ),
    "category": "browser/WASM preset import",
    "documented_controls": (
        "The pinned ToneGrid README and source crosswalk describe local preset "
        "and scene workflows. They do not prescribe Multifx's document schema, "
        "browser effect mapping, or transition implementation."
    ),
    "project_controls": (
        "The browser imports bounded native v2 JSON for stereo serial routing, "
        "balanced quality, no oversampling, and no external assets or "
        "controllers. It accepts unique version-1 Clean Boost and Standard "
        "Delay stages in the browser's fixed chain order, with supported "
        "parameter overrides in the base preset or selected scene. Unknown "
        "fields/effects, duplicate JSON keys, invalid ranges, unsupported "
        "settings, and files over 1 MiB fail before mutation. The UI sends the "
        "resolved 162-slot mask and supported parameters in one message to the "
        "existing AudioWorklet. Existing 256-frame effect fades and control "
        "ramps are reused. Browser-only Delay modifiers remain unchanged."
    ),
    "verification": {
        "browser_wasm": (
            "`make -s web-test-effect-switch-continuity-cached` passes "
            "HeadlessChrome 151 using local prerecorded Guitar-TECHS stereo "
            "DI at 48 kHz for 48,000 frames. It applies a native-v2 Delay-only "
            "scene during playback, verifies the two supported stage states "
            "and parameter values, rejects malformed/unsupported input without "
            "mutating preset or audio state, and confirms audible output "
            "difference RMS 0.1514046876. The transition uses 256 frames, has "
            "no silent block, stays below the adjacent-sample threshold, and "
            "does not restart the AudioWorklet."
        ),
        "memory_and_dsp": (
            "Delay state remains 6,144,648 B before/after import; chain memory "
            "remains 102,694,180 B and WASM memory 120,848,384 B. This import "
            "adds no DSP stage, chain copy, or sample buffer and no new "
            "per-sample DSP work. Its one-shot message-validation CPU has not "
            "been separately measured, so no incremental DSP percentage is "
            "claimed."
        ),
        "audio_boundary": (
            "The AudioWorklet retains its existing float32 audio path. Applying "
            "a preset changes effect states and parameters in the existing "
            "chain; it introduces no ADC/DAC or PCM conversion between effects."
        ),
        "documentation": (
            "README.md, PRESET_FORMAT.md, IMPLEMENTATION_CHECKLIST.md, and the "
            "browser UI document the subset, fail-closed validation, existing "
            "chain behavior, memory result, and remaining gaps. `make -s "
            "test-docs` passes with 326 source requirements / 354 tracked rows; "
            "research and JSON checks pass after ledger application."
        ),
    },
    "remaining": [
        "Map all supported effects and their complete parameter set to native v2 in the browser while retaining strict validation and no-gap same-chain application.",
        "Add browser preset editing, safe save/export, arbitrary graph ordering/routing, and asset/controller persistence without duplicating the fixed WASM chain.",
        "Add equivalent preset and scene flows to Windows, Android, and Linux hosts; keep PCM conversion at device boundaries and verify gapless switching on each host.",
        "Measure control-message CPU separately; manual listening and physical-device playback remain final checks after automated implementation is complete.",
    ],
    "official_source": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"{SOURCE_BASE}/README.md",
            f"{SOURCE_BASE}/LICENSING.md",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"{SOURCE_BASE}/README.md",
        f"{SOURCE_BASE}/LICENSING.md",
    ],
    "qualification": (
        "This is an independently authored browser import subset, not "
        "ToneGrid source, DSP, preset data, or application parity. No ToneGrid "
        "AGPL application code, models, presets, IRs, artwork, or lesson assets "
        "are copied or bundled. Other native-v2 stages, browser graph editing, "
        "cross-platform host parity, full CPU measurement, and manual playback "
        "remain separate work."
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
        raise ValueError("duplicate browser-native-preset-v2 checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing browser-native-preset-v2 record differs; inspect it")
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


def append_once(target: dict[str, object], key: str, appendix: str, label: str) -> None:
    value = target.get(key)
    if not isinstance(value, str):
        raise ValueError(f"roadmap {key} must remain a string")
    if appendix not in value:
        if appendix.strip() in value:
            raise ValueError(f"partial browser-native-preset-v2 {label} note found")
        target[key] = value.rstrip() + appendix


def update_completed_count(documentation: str) -> str:
    old_count = documentation.count(OLD_COMPLETED_COUNT)
    new_count = documentation.count(NEW_COMPLETED_COUNT)
    later_count = re.search(
        r"after this record, make -s research-verify should report "
        r"(\d+) completed checkpoints / 19 queued\.",
        documentation,
    )
    if old_count == 1 and new_count == 0:
        return documentation.replace(OLD_COMPLETED_COUNT, NEW_COMPLETED_COUNT)
    if old_count == 0 and new_count == 1:
        return documentation
    if old_count == 0 and new_count == 0 and later_count is not None and int(
        later_count.group(1)
    ) >= 284:
        return documentation
    raise ValueError("research-verification count changed; inspect before applying")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    # Reuse the guarded browser-scene migration before adding this later record.
    result = v3.build_updated_state(source)
    existing = matching_record(result)
    result = copy.deepcopy(result)
    target = roadmap(result)
    append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX, "controls")

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("roadmap verification must remain an object")
    previous = verification.get("browser_native_preset_v2")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing browser-native-preset-v2 verification differs")
    verification["browser_native_preset_v2"] = CHECKPOINT_STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("roadmap documentation verification must remain a string")
    documentation = update_completed_count(documentation)
    if DOCUMENTATION_APPENDIX not in documentation:
        if DOCUMENTATION_APPENDIX.strip() in documentation:
            raise ValueError("partial browser-native-preset-v2 documentation note found")
        documentation = documentation.rstrip() + DOCUMENTATION_APPENDIX
    verification["documentation"] = documentation
    append_once(target, "status", STATUS_APPENDIX, "status")

    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published browser-native-preset-v2 checkpoint is not recorded")
    print(
        "Verified published browser-native-preset-v2 checkpoint; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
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
        print("Browser native-preset-v2 research record is already applied; no state changed.")
        return 0
    if args.action == "plan":
        exists = matching_record(state) is not None
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            ("will validate the existing checkpoint" if exists else
             f"will prepend one checkpoint ({len(records(state))} -> "
             f"{len(records(updated))})")
            + " and update only the ToneGrid roadmap"
        )
        print(
            "will preserve all prior source records, the current flagship "
            "checkpoint, both cursors, and all 19 queued research items"
        )
    elif args.action == "apply":
        v3.v2.write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded browser native-preset-v2 implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
