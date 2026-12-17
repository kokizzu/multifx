#!/usr/bin/env python3
"""Record browser NAM preset binding in the ToneGrid research ledger."""

from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import tempfile
from pathlib import Path

import record_tonegrid_browser_nam_assets_checkpoint as nam_assets


ROOT = nam_assets.ROOT
STATE_PATH = nam_assets.STATE_PATH
DATE = "2026-12-18"
NAME = "ToneGrid source adoption — browser NAM preset binding"
IMPLEMENTATION_COMMIT = "e78fcd370261f4d67debc3e24d0fabb3081be384"
TONEGRID_REVISION = nam_assets.TONEGRID_REVISION
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
SOURCE_BASE = nam_assets.SOURCE_BASE

PREVIOUS_BROWSER_GRAPH_GATE = (
    "Complete the 13-slot preset graph and supported stage/parameter coverage "
    "across native, browser/WASM, Windows, Linux, and Android. The native graph "
    "now supports up to nine NAM slots plus four pedal positions, with at most "
    "one NAM inference engine enabled per resolved base/scene; full browser/WASM "
    "graph editing and cross-platform stage/parameter parity remain open. Keep "
    "strict validation/migration, off-callback preparation, bounded tails, "
    "rejection-without-mutation, and measured no-gap transitions."
)
BROWSER_GRAPH_GATE = (
    "Complete the 13-stage preset graph and supported stage/parameter coverage "
    "across native, browser/WASM, Windows, Linux, and Android. Browser native "
    "v2/v3 import now supports one final NAM stage tied by exact SHA-256 to a "
    "separately loaded local model, but it does not provide the nine-slot browser "
    "graph, arbitrary stage placement, all NAM parameters, or cross-platform "
    "editing. Keep strict validation/migration, off-callback preparation, bounded "
    "tails, rejection-without-mutation, and measured no-gap transitions."
)
PREVIOUS_STATUS_PREFIX = (
    "Refreshed 2026-12-17 after production browser NAM playback commit "
    "e8549bc2d71764e01ece6e58a7f6cb1228415084."
)
STATUS_PREFIX = (
    f"Refreshed 2026-12-18 after browser NAM preset-binding commit "
    f"{IMPLEMENTATION_COMMIT}."
)
PREVIOUS_BROWSER_NAM_CONTROL = (
    "Browser/WASM now supports explicit local NAM file loading and playback; "
    "validated NAM asset persistence in presets/library, controller assignment, "
    "and Android app integration remain open."
)
BROWSER_NAM_CONTROL = (
    "Browser/WASM supports explicit local NAM file loading/playback, a bounded "
    "browser-local attachment sidecar, and one final NAM stage in native v2/v3 "
    "presets when its exact-hash model is already loaded. Playback-time model "
    "replacement, arbitrary graph editing, controller assignment, and Android "
    "app/device integration remain open."
)
PREVIOUS_BROWSER_PRESET_CONTROL = (
    "Browser native-v2 preset import accepts a strict subset: stereo serial "
    "routing, balanced quality, no oversampling, no external assets or "
    "controllers, and version-1 Clean Boost / Standard Delay stages in the "
    "browser chain order. Supported base and scene parameters are validated "
    "before one worklet message updates the existing 162-slot chain. The "
    "existing 256-frame output correction and gain/delay ramps are reused; no "
    "second chain, sample buffer, or per-effect PCM conversion is added. "
    "Browser-only Delay modifiers are not represented in native v2. Full "
    "browser graph editing, other effect parameters, arbitrary routing, assets, "
    "controllers, and cross-platform preset parity remain open."
)
PREVIOUS_BROWSER_PRESET_CONTROL_ALT = (
    "Browser native-v2 preset import accepts a strict subset: stereo serial "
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
BROWSER_PRESET_CONTROL = (
    "Browser native v2/v3 preset import accepts a strict validated subset: "
    "stereo serial routing, balanced quality without oversampling, version-1 "
    "Compressor, Envelope Wah, Clean Boost, Standard Delay, Guitar Graphic EQ, "
    "project-authored Grunt Boost, Dattorro Reverb in fixed order, and one final "
    "NAM stage bound by exact SHA-256 to an already-loaded local model. Other "
    "asset kinds and controller assignments are rejected. Supported base and "
    "scene parameters validate before one worklet message updates the existing "
    "chain and NAM enabled state; existing transitions are reused. Browser-only "
    "Delay modifiers are not represented by native presets. Arbitrary routing, "
    "full graph editing, all NAM parameters, portable asset packaging, and "
    "cross-platform preset/library parity remain open."
)

PROJECT_CONTROLS_APPENDIX = (
    " Browser native v2/v3 preset import accepts one final NAM stage with a "
    "single safe `nam_model` asset reference and lowercase exact-file SHA-256. "
    "Import does not read the supplied path, load model bytes, download, or "
    "execute a file. Before Apply, the user separately selects and loads the "
    "same local file while playback is stopped. Preset Apply changes only the "
    "already-loaded NAM stage's enabled state; a preset without NAM bypasses it. "
    "Scene overrides may toggle that stage but cannot replace its asset. "
    "Non-neutral NAM compensation, normalization, and Amp EQ, other asset kinds, "
    "and controller assignments remain unsupported. This is a constrained final "
    "stage binding, not full browser 13-stage graph or asset/controller parity."
)
STATUS_APPENDIX = (
    f" Browser native-preset NAM binding is published in {IMPLEMENTATION_COMMIT}; "
    "it supports one exact-hash final NAM stage against an explicitly loaded "
    "local model. Live model replacement and full browser graph/parameter, "
    "asset/controller, and native Windows/Android/Linux library parity remain open."
)
DOCUMENTATION_APPENDIX = (
    " Browser native v2/v3 preset import binds one final NAM stage to an "
    "already-loaded local model by exact file SHA-256. Import does not access the "
    "asset path or load bytes; loading is a separate stopped-playback action. "
    "HeadlessChrome local-guitar coverage switches NAM on from a preset, bypasses "
    "and re-enables it from a scene, then replaces the preset with one that has "
    "no NAM stage. All three live 256-frame transitions have zero silent blocks, "
    "zero non-finite samples, and no Worklet restart; chain/WASM/model lower-bound "
    "memory is unchanged and no chain-sized audio buffer is added. A coarse 1 ms "
    "timer run reports 37.5% p95 / 75% p99 / 150% maximum of a 2.667 ms callback "
    "budget; the outlier is not a deadline guarantee. This control path adds no "
    "per-sample DSP beyond the existing NAM stage."
)
CHECKPOINT_STATUS = (
    f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published on "
    "upstream main and freshly verified at zero ahead/behind. `make -s "
    "web-test-nam-model-worklet-current` passes in HeadlessChrome 151 on local "
    "prerecorded 48 kHz stereo Guitar-TECHS DI with the repository A2.nam model "
    "(665,758 B; exact SHA-256 "
    "2d2d744516dc0197737a2c5001010429692d4cb20d72b08264781de626fcf4ca). A "
    "mismatched hash rejects without mutation; the three live preset/scene "
    "transitions (enable, bypass/re-enable, and replace with no-NAM preset) each "
    "use 256 frames and have zero silent blocks, zero non-finite samples, and no "
    "Worklet restart. Chain/WASM/model lower-bound memory remains "
    "103,727,000/120,848,384/57,892 B with 0 additional chain-sized audio-buffer "
    "bytes. The coarse 1 ms timer reports 37.5% p95 / 75% p99 / 150% maximum of "
    "the 2.667 ms block budget; this does not establish callback deadline safety. "
    "`make -s web-test-diagnostics`, `make -s test-docs` (326 source requirements "
    "/ 354 tracked rows), and `git diff --check` pass. Endpoint PCM is decoded "
    "once at capture, the stages share Float32, and output PCM is encoded once at "
    "final render; physical ADC/DAC conversion is at the audio interface, not "
    "between software effects."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source at {TONEGRID_REVISION}; its current default "
        "branch still matches the existing pinned crosswalk."
    ),
    "feature": (
        "Apply a validated browser-native preset NAM reference to a separately "
        "loaded local model using exact-file SHA-256 and the existing live "
        "enable/bypass transition."
    ),
    "category": "browser native-preset NAM binding",
    "documented_controls": (
        "ToneGrid's pinned rig/preset sources describe local NAM identities and "
        "preset-stage references. The source is behavioral evidence only; no "
        "ToneGrid application code, model bytes, or preset data is copied."
    ),
    "project_controls": (
        "The browser strict native v2/v3 importer accepts at most one final "
        "`nam-amp` stage with one safe relative-path `nam_model` asset record, "
        "lowercase exact-file SHA-256, and bounded provenance. The browser never "
        "reads the referenced path, downloads/executes a file, or loads a model "
        "during import. The user separately selects and loads the matching local "
        "model while playback is stopped; Apply binds only when its exact file "
        "hash matches and that model is already loaded in the current AudioWorklet. "
        "Scenes can toggle the loaded stage, and a preset without NAM bypasses it. "
        "The import rejects unsupported NAM post-processing, other assets, "
        "non-final/multiple NAM stages, and all controllers before active state "
        "changes. Diagnostic summaries disclose asset presence only, not hashes, "
        "paths, provenance, or private IDs."
    ),
    "verification": {
        "preset_and_scene_transitions": CHECKPOINT_STATUS,
        "privacy_and_documentation": (
            "`make -s web-test-diagnostics` verifies private-value redaction, a "
            "privacy-limited summary of a validated final NAM stage, and rejection "
            "of unrelated asset-bearing presets. `make -s test-docs` verifies 326 "
            "source requirements / 354 tracked rows."
        ),
        "audio_boundary": (
            "The browser Worklet and all effect stages use Float32; no per-effect "
            "PCM conversion is introduced. Endpoint adapters decode once at "
            "capture and encode once after the final stage. Physical ADC/DAC "
            "conversion remains at the hardware interface and is outside the "
            "software effect graph."
        ),
    },
    "remaining": [
        "Enable live NAM model replacement only after production WASM shared-memory ownership supports bounded off-audio-thread preparation and retirement; measure peak memory, overlap CPU, tails, rollback, and real-time deadlines.",
        "Complete 13-stage browser graph and supported parameter editing; retain exact-hash review and explicit local loading while adding no unsafe automatic path access.",
        "Complete native Windows/Android/Linux external asset and controller persistence and full preset-library parity.",
        "Physical endpoint, device deadline, and human-listening checks remain manual.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"{SOURCE_BASE}/Source/Content/Presets/RigState.h",
            f"{SOURCE_BASE}/Source/Content/Presets/RigCodec.h",
            f"{SOURCE_BASE}/Source/Content/Presets/PresetTransaction.h",
            f"{SOURCE_BASE}/LICENSING.md",
            f"{SOURCE_BASE}/CONTENT.md",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"{SOURCE_BASE}/Source/Content/Presets/RigState.h",
        f"{SOURCE_BASE}/Source/Content/Presets/RigCodec.h",
        f"{SOURCE_BASE}/Source/Content/Presets/PresetTransaction.h",
        f"{SOURCE_BASE}/LICENSING.md",
        f"{SOURCE_BASE}/CONTENT.md",
    ],
    "source_revision": {
        "tonegrid_commit": TONEGRID_REVISION,
        "tonegrid_tree": TONEGRID_TREE,
    },
    "qualification": (
        "This is an independently authored browser extension over Multifx's "
        "existing user-supplied NAM route, not ToneGrid code, data, DSP, or "
        "product parity. ToneGrid's current public main still equals the pinned "
        "source revision; distributed binary and later editorial state are not "
        "proven by that source. ToneGrid app code is AGPL-3.0-only and captures, "
        "IRs, lessons, logos, presets, and third-party content have separate "
        "rights; none are copied or bundled."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
}


def records(state: dict[str, object]) -> list[dict[str, object]]:
    return nam_assets.records(state)


def roadmap(state: dict[str, object]) -> dict[str, object]:
    return nam_assets.roadmap(state)


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser NAM preset-binding records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing browser NAM preset-binding record differs")
    return matches[0]


def require_published_implementation() -> None:
    nam_assets.require_published_implementation()
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def append_once(target: dict[str, object], key: str, appendix: str) -> None:
    value = target.get(key)
    if not isinstance(value, str):
        raise ValueError(f"roadmap {key} must remain a string")
    if appendix not in value:
        if appendix.strip() in value:
            raise ValueError(f"partial browser NAM preset-binding note in {key}")
        target[key] = value.rstrip() + appendix


def replace_once(value: str, previous: str, replacement: str, label: str) -> str:
    count = value.count(previous)
    if count == 1:
        if replacement in value:
            return value.replace(previous, "", 1).rstrip()
        return value.replace(previous, replacement, 1)
    if count == 0 and replacement in value:
        return value
    raise ValueError(f"ToneGrid roadmap {label} text changed")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(nam_assets.build_updated_state(source))
    existing = matching_record(result)
    target = roadmap(result)
    remaining = target.get("remaining")
    if not isinstance(remaining, list) or len(remaining) < 2:
        raise ValueError("ToneGrid roadmap graph-coverage gate is missing")
    if remaining[1] == PREVIOUS_BROWSER_GRAPH_GATE:
        remaining[1] = BROWSER_GRAPH_GATE
    elif remaining[1] != BROWSER_GRAPH_GATE:
        raise ValueError("ToneGrid browser/native graph-coverage gate changed")

    target["project_controls"] = replace_once(
        target.get("project_controls", ""),
        PREVIOUS_BROWSER_NAM_CONTROL,
        BROWSER_NAM_CONTROL,
        "NAM-loading status",
    )
    target["project_controls"] = replace_once(
        target["project_controls"],
        PREVIOUS_BROWSER_PRESET_CONTROL,
        BROWSER_PRESET_CONTROL,
        "preset-import status",
    )
    target["project_controls"] = replace_once(
        target["project_controls"],
        PREVIOUS_BROWSER_PRESET_CONTROL_ALT,
        BROWSER_PRESET_CONTROL,
        "legacy preset-import status",
    )
    append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX)

    status = target.get("status")
    if not isinstance(status, str):
        raise ValueError("ToneGrid roadmap status must remain a string")
    target["status"] = replace_once(
        status,
        PREVIOUS_STATUS_PREFIX,
        STATUS_PREFIX,
        "refresh date",
    )
    append_once(target, "status", STATUS_APPENDIX)
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    previous = verification.get("browser_nam_preset_binding")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing browser NAM preset-binding verification differs")
    verification["browser_nam_preset_binding"] = CHECKPOINT_STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("ToneGrid documentation verification must remain a string")
    append_once(verification, "documentation", DOCUMENTATION_APPENDIX)

    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published browser NAM preset-binding checkpoint is not recorded")
    print(
        "Verified browser NAM preset-binding checkpoint; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if action == "verify":
        verify_state()
        return 0
    if updated == state:
        print("Browser NAM preset-binding checkpoint already applied; no state changed.")
        return 0
    if action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        if matching_record(state) is None:
            print(
                f"will prepend one checkpoint ({len(records(state))} -> "
                f"{len(records(updated))}) and reconcile the browser graph summary"
            )
        else:
            print(
                "checkpoint already exists; will reconcile stale browser NAM and "
                "preset-status summaries without adding a duplicate record"
            )
        print(
            "will preserve the current Fractal checkpoint, both research cursors, "
            "all 19 queued independent models, and every existing source record"
        )
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded browser NAM preset binding for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
