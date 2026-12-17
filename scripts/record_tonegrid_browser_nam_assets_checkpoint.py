#!/usr/bin/env python3
"""Record the browser-local NAM attachment checkpoint in research-state.json."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_browser_preset_library_checkpoint as preset_library


ROOT = preset_library.ROOT
STATE_PATH = preset_library.STATE_PATH
DATE = "2026-12-18"
NAME = "ToneGrid source adoption — browser NAM attachment sidecar"
IMPLEMENTATION_COMMIT = "aec9c7756a22cc20bb44318e6aa8c278141a63d3"
TONEGRID_REVISION = preset_library.TONEGRID_REVISION
SOURCE_BASE = preset_library.SOURCE_BASE
ROADMAP_NAME = preset_library.ROADMAP_NAME

PREVIOUS_NAM_GATE = (
    "Persist browser NAM assets in validated presets and the local library, then "
    "support model replacement during playback only with a bounded off-callback "
    "prepare/retire policy and measured overlap CPU, memory, tail handling, and "
    "no-gap transitions. Current file load/replacement requires stopped playback "
    "and is not saved with presets. AudioWorklet scheduling and target-device "
    "deadline safety remain unproven."
)
LIVE_NAM_GATE = (
    "Enable live NAM model replacement only after shared-memory ownership permits "
    "off-audio-thread preparation and retirement; measure overlap CPU/memory, tail "
    "behavior, failure rollback, and gap-free block-boundary transitions. Browser "
    "model load and attachment restore remain stopped-playback-only and start "
    "bypassed. The 1 ms Worklet timing fallback is coarse and does not prove "
    "scheduling or target-device deadline safety."
)
PREVIOUS_ASSET_GATE = (
    "Add browser/native external NAM assets and controller assignments only after "
    "safe loading, strict persistence, review, and cross-platform library paths are "
    "implemented; keep canonical path confinement, exact-file hashes, and creator "
    "provenance."
)
ASSET_GATE = (
    "Extend external NAM asset and controller persistence beyond the bounded "
    "browser-local NAM sidecar, including native Windows/Android/Linux library "
    "paths. Keep canonical-path confinement, exact-file hashes, creator provenance, "
    "and strict review; add controller assignments only after their bounded "
    "cross-platform routing is verified."
)

PROJECT_CONTROLS_APPENDIX = (
    " Browser-local presets can opt in to a separate local NAM attachment. The "
    "IndexedDB sidecar stores at most four unique files, 16 MiB each / 64 MiB "
    "total, keyed by exact SHA-256 and linked to a preset by hash and byte length. "
    "It stores no original filename/path and never puts model bytes in preset or "
    "share JSON. Restore rechecks the bytes and remains an explicit stopped-"
    "playback action; the model starts bypassed and must be enabled separately. "
    "This is a local browser sidecar, not portable external-asset or full preset "
    "graph support."
)
STATUS_APPENDIX = (
    f" The browser-local NAM attachment sidecar is published in {IMPLEMENTATION_COMMIT}; "
    "it does not enable live model replacement, preset-to-model graph switching, "
    "or native Windows/Android/Linux library parity."
)
DOCUMENTATION_APPENDIX = (
    " The browser-local preset library has an opt-in NAM attachment sidecar "
    "bounded to four unique models (16 MiB each / 64 MiB total), verified by "
    "exact SHA-256 and stored apart from preset/share JSON. On one HeadlessChrome "
    "151 run, storing/restoring the 665,758 B local A2 model took 46.915/64.575 ms "
    "wall time including browser control, IndexedDB/hash work and model load; this "
    "is not callback CPU, and temporary peak JavaScript heap/RSS remains "
    "unmeasured. The sidecar adds 0% DSP callback load, no audio buffer, and no "
    "endpoint PCM conversion. It is explicit and stopped-playback-only; loading "
    "starts bypassed."
)
CHECKPOINT_STATUS = (
    f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published on upstream "
    "main and verified at zero ahead/behind. `make -s web-test-preset-library` "
    "passes in HeadlessChrome 151: schema v1 upgrades to v2 with the legacy preset "
    "retained; reload persistence, 16-preset/1 MiB bounds, shared-hash dedupe and "
    "reference cleanup, four-model/64 MiB sidecar limits, corrupt-hash rejection "
    "before model loading, explicit restore, and zero network/device/AudioContext "
    "calls pass. The 8-byte fixture save/open/restore measured 10.745/10.345/10.405 "
    "ms wall time. `make -s web-test-nam-model-worklet-current` passes on local "
    "48 kHz stereo prerecorded Guitar-TECHS DI (48,000 frames) with A2.nam "
    "(665,758 B, exact SHA-256 "
    "2d2d744516dc0197737a2c5001010429692d4cb20d72b08264781de626fcf4ca): the "
    "production path saves/restores in 46.915/64.575 ms wall time, on the same "
    "Worklet, stopped and bypassed; model memory lower bound is 57,892 B, chain "
    "memory 103,727,000 B, WASM memory 120,848,384 B, and extra chain-sized audio "
    "buffers 0 B. NAM enable/bypass remains a 256-frame transition with zero "
    "silent blocks. Its latest coarse 1 ms timer reports 37.5% p95 / 75% maximum "
    "of a 2.667 ms block, while earlier runs reached 112.5%; this does not prove "
    "AudioWorklet deadline safety. Attachment save/restore adds 0% DSP callback "
    "load, no audio buffers, and no PCM conversions; transient restore heap/RSS "
    "is unmeasured. `make -s web-test-effect-switch-continuity-cached`, `make -s "
    "test-preset-graph-runtime`, `make -s test-windows-switch-continuity`, `make "
    "-s test-linux-jack-preset-graph`, and `make -s test-android-audio-boundary` "
    "pass their bounded no-gap / Float32-boundary coverage. The Android check is "
    "host-side contract coverage, not an APK or device test. These paths keep "
    "effects on one Float32 stream, with endpoint PCM decode at capture and final "
    "encode at render; no per-effect ADC/DAC or integer/float conversion is "
    "introduced. `make -s test-docs` verifies 326 source requirements / 354 "
    "tracked rows, `git diff --check` passes, and all research cursors plus the 19 "
    "queued independent models remain unchanged."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; the browser-local "
        "attachment is an independent implementation for user-supplied files."
    ),
    "feature": (
        "Persist an opt-in local NAM sidecar with a supported browser preset and "
        "restore it explicitly after exact-file hash verification."
    ),
    "category": "browser-local NAM asset persistence",
    "documented_controls": (
        "ToneGrid keeps NAM model files in its local library and presets refer to "
        "the model by local identity; model weights are not embedded in portable "
        "preset JSON. The source files are behavioral references, not copied code."
    ),
    "project_controls": (
        "An opt-in IndexedDB sidecar stores the loaded, supported NAM file bytes "
        "under the exact-file SHA-256 and stores only the hash/byte-length link "
        "with the local browser preset. The original name/path is not persisted, "
        "and model bytes are not included in preset or share JSON. Limits are four "
        "unique models, 16 MiB per model, and 64 MiB total. Restore requires "
        "selected guitar audio and stopped playback, revalidates the stored bytes, "
        "and loads bypassed through the production NAM file input on the current "
        "Worklet; enable remains separate. Preset application and NAM restore are "
        "separate explicit actions."
    ),
    "verification": {
        "browser_library": (
            "`make -s web-test-preset-library` passes HeadlessChrome 151 for v1→v2 "
            "migration with the old record retained, reload persistence, 16-record "
            "and 1 MiB preset bounds, unique model/count/total-byte limits, shared "
            "model deduplication and last-reference pruning, tampered-byte SHA-256 "
            "rejection before loading, explicit restore, and zero network, device, "
            "or AudioContext calls. The 8-byte fixture save/open/restore measured "
            "10.745/10.345/10.405 ms wall time; these are browser storage/UI times, "
            "not DSP callback CPU."
        ),
        "production_worklet_restore": (
            "`make -s web-test-nam-model-worklet-current` passes with local "
            "48 kHz stereo Guitar-TECHS DI (48,000 frames) and A2.nam (665,758 B, "
            "SHA-256 "
            "2d2d744516dc0197737a2c5001010429692d4cb20d72b08264781de626fcf4ca). "
            "One HeadlessChrome run measured 46.915 ms save and 64.575 ms explicit "
            "restore wall time, including UI, IndexedDB/hash work, and model load. "
            "The restored model remains on the same Worklet, stopped and bypassed; "
            "steady model lower bound/chain/WASM memory is 57,892/103,727,000/"
            "120,848,384 B and extra chain-sized buffers are 0 B. The coarse 1 ms "
            "timer gave 37.5% p95 / 75% maximum of one 2.667 ms block; earlier "
            "runs reached 112.5%, so scheduling deadlines remain unproven. Peak "
            "temporary JavaScript heap/RSS is unmeasured."
        ),
        "switching_and_conversion": (
            "`make -s web-test-effect-switch-continuity-cached`, `make -s "
            "test-preset-graph-runtime`, `make -s test-windows-switch-continuity`, "
            "`make -s test-linux-jack-preset-graph`, and `make -s "
            "test-android-audio-boundary` pass their supported no-gap and Float32 "
            "boundary coverage. Browser/native/Windows/Linux transitions use "
            "bounded prepared or 256-frame paths, with no silent transition blocks "
            "in the tested cases; Android coverage is a host-side callback "
            "contract, not an APK/device test. Endpoint conversion remains at host "
            "edges around one Float32 stream; there is no per-effect ADC/DAC or "
            "PCM/Float conversion. Physical endpoints and analog converters are "
            "not verified by these automated tests."
        ),
        "documentation": (
            "README.md and IMPLEMENTATION_CHECKLIST.md state the local bounds, "
            "privacy, explicit stopped-only restore, resource measurements, no-gap "
            "acceptance criteria, and the single shared Float32 conversion path. "
            "`make -s test-docs` verifies 326 source requirements / 354 tracked "
            "rows; `git diff --check` passes."
        ),
    },
    "remaining": [
        "Enable live NAM model replacement only after shared-memory ownership permits off-audio-thread preparation/retirement; measure overlap CPU and peak memory, tails, failure rollback, no-gap transitions, and AudioWorklet deadline safety.",
        "Apply saved preset-to-model references as a validated preset graph transaction while preserving explicit review and no-mutation-on-failure behavior; complete broader 13-slot graph/parameter parity separately.",
        "Add native Windows/Android/Linux NAM library and portable external-asset parity; browser NAM controller assignments and complete cross-platform preset/library parity remain open.",
        "Manual listening, physical audio-device checks, screen-reader/layout review, and target-device performance remain open.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"{SOURCE_BASE}/Source/NamAmpState.h",
            f"{SOURCE_BASE}/Source/Content/Presets/RigState.h",
            f"{SOURCE_BASE}/Source/Content/Presets/RigCodec.h",
            f"{SOURCE_BASE}/Source/Content/Presets/PresetTransaction.h",
            f"{SOURCE_BASE}/Source/Content/Amps/NamLibraryService.h",
            f"{SOURCE_BASE}/LICENSING.md",
            f"{SOURCE_BASE}/CONTENT.md",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"{SOURCE_BASE}/Source/NamAmpState.h",
        f"{SOURCE_BASE}/Source/Content/Presets/RigState.h",
        f"{SOURCE_BASE}/Source/Content/Presets/RigCodec.h",
        f"{SOURCE_BASE}/Source/Content/Presets/PresetTransaction.h",
        f"{SOURCE_BASE}/Source/Content/Amps/NamLibraryService.h",
        f"{SOURCE_BASE}/LICENSING.md",
        f"{SOURCE_BASE}/CONTENT.md",
    ],
    "qualification": (
        "This independently authored browser-local sidecar adopts the separate "
        "model-reference pattern, not ToneGrid code, file layout, preset format, "
        "DSP, or application parity. No ToneGrid model, capture, IR, preset, "
        "illustration, lesson media, or third-party content is copied or bundled. "
        "IndexedDB quota/browser variance, temporary restore heap/RSS, preset-to-"
        "model graph application, live replacement, native library parity, and "
        "physical device checks remain separate work. ToneGrid application code "
        "remains AGPL-3.0-only with content and component rights separate."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
}


def records(state: dict[str, object]) -> list[dict[str, object]]:
    return preset_library.records(state)


def roadmap(state: dict[str, object]) -> dict[str, object]:
    return preset_library.roadmap(state)


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser-NAM-attachment records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing browser-NAM-attachment record differs")
    return matches[0]


def require_published_implementation() -> None:
    preset_library.require_published_implementation()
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
            raise ValueError(f"partial browser-NAM-attachment note in {key}")
        target[key] = value.rstrip() + appendix


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    result = preset_library.build_updated_state(source)
    existing = matching_record(result)
    result = copy.deepcopy(result)
    target = roadmap(result)
    remaining = target.get("remaining")
    if not isinstance(remaining, list) or len(remaining) < 3:
        raise ValueError("ToneGrid roadmap remaining gates must remain a list")
    if remaining[0] != PREVIOUS_NAM_GATE:
        if remaining[0] != LIVE_NAM_GATE:
            raise ValueError("browser NAM persistence/live-replacement roadmap gate changed")
    else:
        remaining[0] = LIVE_NAM_GATE
    if remaining[2] != PREVIOUS_ASSET_GATE:
        if remaining[2] != ASSET_GATE:
            raise ValueError("ToneGrid external asset/controller roadmap gate changed")
    else:
        remaining[2] = ASSET_GATE

    append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX)
    append_once(target, "status", STATUS_APPENDIX)
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("roadmap verification must remain an object")
    previous = verification.get("browser_nam_local_assets")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing browser-NAM-attachment verification differs")
    verification["browser_nam_local_assets"] = CHECKPOINT_STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("roadmap documentation verification must remain a string")
    append_once(verification, "documentation", DOCUMENTATION_APPENDIX)

    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published browser NAM attachment checkpoint is not recorded")
    print(
        "Verified published browser NAM attachment checkpoint; "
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
        print("Browser NAM attachment checkpoint already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one checkpoint ({len(records(state))} -> "
            f"{len(records(updated))}) and update only the two resolved ToneGrid gates"
        )
        print(
            "will preserve all prior records, the current Fractal checkpoint, both "
            "research cursors, and all 19 queued independent models"
        )
    elif args.action == "apply":
        preset_library.preset_v2.v3.v2.write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded browser NAM attachment implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
