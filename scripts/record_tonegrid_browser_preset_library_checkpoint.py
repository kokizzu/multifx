#!/usr/bin/env python3
"""Record the browser-local preset library in the ToneGrid research ledger."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_browser_preset_v2_checkpoint as preset_v2


ROOT = preset_v2.ROOT
STATE_PATH = preset_v2.STATE_PATH
DATE = "2026-12-17"
NAME = "ToneGrid source adoption — browser local preset library"
IMPLEMENTATION_COMMIT = "bc2d6981b90c8d461ab38aabd62e35488eefb7bc"
TONEGRID_REVISION = preset_v2.TONEGRID_REVISION
SOURCE_BASE = preset_v2.SOURCE_BASE
ROADMAP_NAME = preset_v2.ROADMAP_NAME

PROJECT_CONTROLS_APPENDIX = (
    " A browser-local IndexedDB library now saves the validated, browser-"
    "supported asset-free native-v2/v3 preset subset. It caps the library at "
    "16 records and 1 MiB of serialized record data each, reads only small "
    "metadata rows at startup, loads one record when opened, reuses the strict "
    "preset importer for review, and keeps Apply a separate explicit action. "
    "It does not store model files, external assets, controllers, or remote "
    "data, and it does not persist arbitrary edits made after import. Native "
    "Windows/Android/Linux library parity, complete graph editing, and browser "
    "NAM asset loading remain open."
)
DOCUMENTATION_APPENDIX = (
    " The browser-local preset library stores at most 16 validated browser-"
    "supported native v2/v3 presets, each bounded to 1 MiB; startup reads "
    "metadata only and opening fetches one payload through the existing strict "
    "importer. HeadlessChrome verifies reload persistence, the entry and byte "
    "limits, blank-name and asset rejection, local deletion, explicit Apply, "
    "and zero network/device/AudioContext calls. Observed save timings are "
    "about 10.65–10.80 ms and reopen-through-importer timings about 10.29–"
    "10.52 ms; these are browser storage/UI wall times, not DSP CPU. The "
    "library adds 0% callback DSP, no audio buffers, and no PCM conversions. "
    "The existing local-guitar HeadlessChrome continuity regression passes "
    "256-frame effect/scene/preset changes without silent transitions or a "
    "worklet restart; the chain remains 103,668,788 B and WASM memory remains "
    "120,848,384 B. Browser preset Apply remains explicit and uses the "
    "existing Float32 chain. The implementation is published in "
    f"{IMPLEMENTATION_COMMIT}; native platform library parity and browser NAM "
    "assets remain open."
)
STATUS_APPENDIX = (
    f" Browser-local IndexedDB persistence for the validated browser-supported "
    f"native v2/v3 asset-free preset subset is published in {IMPLEMENTATION_COMMIT}; "
    "it is not complete graph editing, external-asset/controller persistence, "
    "or native Windows/Android/Linux library parity."
)
CHECKPOINT_STATUS = (
    f"Implementation commit {IMPLEMENTATION_COMMIT} is published on upstream "
    "main and verified at zero ahead/behind. `make -s web-test-preset-library` "
    "passes in HeadlessChrome 151: IndexedDB survives a reload; 16 records "
    "are accepted and the seventeenth is rejected; a 1 MiB wrapped record is "
    "rejected; blank names and model assets are rejected; one selected record "
    "is deleted; open stages the preset for review without applying audio; "
    "network calls, device requests, and AudioContexts remain zero. The last "
    "run measured 10.730 ms save and 10.520 ms open, with observed successful "
    "runs around 10.65–10.80 ms / 10.29–10.52 ms. The feature adds 0% DSP "
    "callback load and 0 audio-buffer bytes. `make -s "
    "web-test-effect-switch-continuity-cached` passes on local prerecorded "
    "48 kHz stereo Guitar-TECHS DI (48,000 frames): the 256-frame high-pass "
    "switch stays below its adjacent-sample bound, the first lazy Spectral "
    "Reverb switch, scene enable/bypass, and saved parameter restoration pass, "
    "and the AudioWorklet does not restart. Chain memory is 103,668,788 B and "
    "WASM memory 120,848,384 B with no growth across those switches. "
    "`make -s web-test-preset-share` passes; `make -s test-docs` verifies "
    "326 requirements / 354 rows; `make -s research-verify` verifies 307 "
    "completed / 19 queued before this record; JSON and whitespace checks pass. "
    "A separate full arbitrary graph replacement remains unverified."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; the library is "
        "an independent implementation for Multifx's existing browser preset subset."
    ),
    "feature": (
        "Persist supported browser presets locally and reopen them through the "
        "existing validation/review path without automatically changing audio."
    ),
    "category": "browser-local preset library",
    "documented_controls": (
        "The pinned ToneGrid README documents local preset workflows. It does "
        "not prescribe Multifx's IndexedDB schema, size limits, or apply flow."
    ),
    "project_controls": (
        "The browser uses separate IndexedDB stores for at most 16 small "
        "metadata entries and their bounded preset payloads. It stores only "
        "the validated native-v2/v3 browser-supported subset, with empty assets "
        "and controllers, at no more than 1 MiB per serialized record. Startup "
        "reads metadata only; opening reads one preset and routes it back through "
        "the existing importer for review. Save/open/delete do not touch the "
        "active audio graph. Apply remains a separate explicit action."
    ),
    "verification": {
        "browser_library": (
            "`make -s web-test-preset-library` passes in HeadlessChrome 151. "
            "It verifies IndexedDB persistence across full reload, the 16-entry "
            "cap, rejection of a record over 1 MiB, blank-name and external "
            "NAM-asset rejection, local delete, open-through-importer review "
            "without automatic Apply, and zero network, device, or AudioContext "
            "calls. The last run measured 10.730 ms to save and 10.520 ms to "
            "open/import; prior successful fixture runs observed about "
            "10.65–10.80 ms save and 10.29–10.52 ms open. These are wall-clock "
            "storage/UI measurements, not DSP CPU."
        ),
        "audio_switch_and_boundary": (
            "The user must explicitly Apply after review. `make -s "
            "web-test-effect-switch-continuity-cached` passes on local "
            "prerecorded 48 kHz stereo Guitar-TECHS DI for 48,000 frames: "
            "high-pass on/off, first lazy Spectral Reverb activation, scene "
            "enable/bypass, and preset-parameter restore use the existing "
            "256-frame path, remain within adjacent-sample bounds, and do not "
            "restart the AudioWorklet. Chain memory is 103,668,788 B and WASM "
            "memory is 120,848,384 B, stable across transitions. The library "
            "adds 0% DSP callback load, no audio buffers, and no PCM conversions; "
            "the Float32 audio path and its endpoint conversion boundaries are "
            "unchanged."
        ),
        "documentation": (
            "README.md and IMPLEMENTATION_CHECKLIST.md document the browser "
            "subset, limits, explicit review/apply separation, performance "
            "observations, and open platform parity. `make -s web-test-preset-share`, "
            "`make -s test-docs` (326 requirements / 354 rows), `make -s "
            "research-verify` (307 completed / 19 queued before this entry), "
            "`jq empty research-state.json`, and `git diff --check` pass."
        ),
    },
    "remaining": [
        "Persist arbitrary supported parameter edits made after a preset is imported, and implement full browser graph editing and asset/controller workflows.",
        "Add equivalent library and preset workflows to native Windows, Android, and Linux host applications; physical platform checks remain manual.",
        "Solve the browser/WASM NAM memory and safe off-audio-thread model handoff before enabling external model loading or claiming gapless NAM swaps.",
        "Manual phone/tablet layout, screen-reader, physical-device audio, and human listening checks remain open.",
    ],
    "official_sources": {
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
        "This is a browser-local library for the existing validated browser "
        "subset, not ToneGrid source, preset format, DSP, or application parity. "
        "No ToneGrid code, models, presets, IRs, artwork, or lesson content is "
        "copied or bundled. IndexedDB quota behavior, cross-browser portability, "
        "native library parity, arbitrary graph editing, external assets, and "
        "manual device/audio checks remain separate work."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
}


def records(state: dict[str, object]) -> list[dict[str, object]]:
    return preset_v2.records(state)


def roadmap(state: dict[str, object]) -> dict[str, object]:
    return preset_v2.roadmap(state)


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser-local-preset-library records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing browser-local-preset-library record differs")
    return matches[0]


def require_published_implementation() -> None:
    preset_v2.require_published_implementation()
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
            raise ValueError(f"partial browser-local-preset-library note in {key}")
        target[key] = value.rstrip() + appendix


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    result = preset_v2.build_updated_state(source)
    existing = matching_record(result)
    result = copy.deepcopy(result)
    target = roadmap(result)
    append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX)
    append_once(target, "status", STATUS_APPENDIX)
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("roadmap verification must remain an object")
    previous = verification.get("browser_local_preset_library")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing browser-local-preset-library verification differs")
    verification["browser_local_preset_library"] = CHECKPOINT_STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("roadmap documentation verification must remain a string")
    if DOCUMENTATION_APPENDIX not in documentation:
        if DOCUMENTATION_APPENDIX.strip() in documentation:
            raise ValueError("partial browser-local-preset-library documentation note found")
        verification["documentation"] = documentation.rstrip() + DOCUMENTATION_APPENDIX

    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published browser-local preset-library checkpoint is not recorded")
    print(
        "Verified published browser-local preset-library checkpoint; "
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
        print("Browser-local preset-library record already applied; no state changed.")
        return 0
    if args.action == "plan":
        exists = matching_record(state) is not None
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            ("will validate the existing checkpoint" if exists else
             f"will prepend one checkpoint ({len(records(state))} -> "
             f"{len(records(updated))})")
            + " and update the ToneGrid roadmap only"
        )
        print(
            "will preserve prior records, the current Fractal checkpoint, "
            "all independent cursors, and all 19 queued research items"
        )
    elif args.action == "apply":
        preset_v2.v3.v2.write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded browser-local preset-library implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
