#!/usr/bin/env python3
"""Record native-v7 browser library/share support in the ToneGrid ledger."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_browser_preset_library_checkpoint as library_checkpoint


ROOT = library_checkpoint.ROOT
STATE_PATH = library_checkpoint.STATE_PATH
DATE = "2026-12-19"
NAME = "ToneGrid source adoption — browser native-v7 preset library and sharing"
IMPLEMENTATION_COMMIT = "44f3433d961754178775e39ff3add21f31f5b5c8"
TONEGRID_REVISION = library_checkpoint.TONEGRID_REVISION
SOURCE_BASE = library_checkpoint.SOURCE_BASE
ROADMAP_NAME = library_checkpoint.ROADMAP_NAME

PROJECT_CONTROLS_APPENDIX = (
    " The browser's strict native-v2–v7 importer, IndexedDB library, and "
    "portable-share validator now accept the same schema-version range. The "
    "library preserves the exact-hash reference and native-v7 base/scene "
    "per-NAM Tone Tilt values through save, reload, and review; model bytes "
    "remain in the separate opt-in local sidecar. Asset-free v7 shares retain "
    "the supported non-NAM graph, while NAM stages, per-NAM values, external "
    "assets, and controllers remain local-only. Apply remains an explicit "
    "operation after review. Full graph editing and cross-host library parity "
    "remain open."
)
DOCUMENTATION_APPENDIX = (
    " The native-v7 browser library regression passes exact-hash save/reopen "
    "with base and scene Tone Tilt values; the v7 share regression round-trips "
    "supported asset-free settings and rejects both NAM stages and model "
    "assets. `make -s web-test-preset-library`, `make -s "
    "web-test-preset-share`, and `make -s test-docs` pass. The last browser "
    "library run measured 10.835 ms save, 10.410 ms reopen, and 10.400 ms "
    "explicit restore; the share run measured 1.160 ms generation, 0.325 ms "
    "preview, and 7.500 ms import validation. These are UI/storage wall-clock "
    "measurements, not callback timing. The change adds 0% DSP callback work, "
    "0 audio-buffer bytes, and no sample-format conversion."
)
STATUS_APPENDIX = (
    f" Native-v7 browser preset-library and asset-free sharing support is "
    f"published in {IMPLEMENTATION_COMMIT}; local NAM references/settings "
    "remain separate from portable shares, and full graph/library parity is "
    "still open."
)
CHECKPOINT_STATUS = (
    f"Implementation commit {IMPLEMENTATION_COMMIT} is published on upstream "
    "main and verified at zero ahead/behind. `make -s web-test-preset-library` "
    "passes HeadlessChrome 151: the browser library saves and reopens native "
    "schema v7 with an exact NAM SHA-256 reference, base input compensation "
    "and Tone Tilt, plus scene overrides for both values. Open remains review "
    "only until explicit Apply. The last 8-byte-fixture save/reopen/restore "
    "times were 10.835/10.410/10.400 ms; these are browser storage/UI "
    "measurements, not DSP. `make -s web-test-preset-share` passes supported "
    "asset-free v7 round-trip and confirms NAM stages, model assets, and "
    "controllers stay excluded. Share generation/preview/import validation "
    "measured 1.160/0.325/7.500 ms in the last run, outside the audio callback. "
    "Both tests report zero DSP callback load, audio buffers, network calls, "
    "device requests, and AudioContext creation. `make -s test-docs` verifies "
    "326 source requirements / 354 tracked rows; the focused changes pass "
    "`git diff --check`. The effect chain, Worklet, and Float32 endpoint "
    "conversion path are unchanged."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; this checkpoint "
        "extends Multifx's existing independently authored browser preset subset."
    ),
    "feature": (
        "Keep native-v7 NAM-aware local preset persistence aligned with the "
        "browser importer and extend safe portable sharing to supported "
        "asset-free native-v7 graphs."
    ),
    "category": "browser-local preset library and portable sharing",
    "documented_controls": (
        "The pinned ToneGrid source documents its own local preset workflows "
        "and model-attached processing. This record covers Multifx's native-v7 "
        "schema support; it does not claim ToneGrid format or workflow parity."
    ),
    "project_controls": (
        "The browser importer, IndexedDB library, and share validator support "
        "native schemas v2–v7. The library preserves one final exact-hash NAM "
        "reference and per-model base/scene Tone Tilt values; model bytes stay "
        "in a separately reviewed, opt-in local attachment. Opening stages the "
        "preset for review and does not apply audio. Portable sharing accepts "
        "the supported non-NAM asset/controller-free v7 subset and rejects NAM "
        "stages, external assets, and controllers."
    ),
    "verification": {
        "browser_library": (
            "`make -s web-test-preset-library` passes in HeadlessChrome 151. "
            "It verifies IndexedDB reload persistence of native schema v7, an "
            "exact-hash NAM reference, base input compensation/Tone Tilt, "
            "scene overrides for both settings, explicit review before Apply, "
            "existing record/model bounds, and zero network/device/AudioContext "
            "calls. The last 8-byte fixture run measured 10.835 ms save, "
            "10.410 ms reopen, and 10.400 ms explicit restore; these are "
            "storage/UI wall times, not DSP callback timing."
        ),
        "portable_share": (
            "`make -s web-test-preset-share` passes a supported native-v7 "
            "asset-free round-trip and rejects a NAM stage without attached "
            "assets as well as a NAM model asset. Controllers and the "
            "pre-existing share-size/privacy/review checks remain covered. "
            "The last run measured 1.160 ms generation, 0.325 ms preview, and "
            "7.500 ms import validation. The path reports 0 audio-buffer bytes, "
            "0% DSP callback load, and no network/device/AudioContext access."
        ),
        "documentation": (
            "README.md, web/index.html, PROJECT_REQUIREMENTS.md, and "
            "IMPLEMENTATION_CHECKLIST.md record the schema bounds, exact-hash "
            "local-model rule, asset-free share boundary, and remaining graph "
            "and platform gaps. `make -s test-docs` verifies 326 source "
            "requirements / 354 tracked rows; `git diff --check` passes."
        ),
    },
    "remaining": [
        "Persist arbitrary supported parameter edits made after import and implement full browser graph editing.",
        "Complete native Windows, Android, and Linux preset-library parity and Android app/device graph integration.",
        "Keep NAM stages and per-model values local-only in portable shares until a safe, licensed asset-transfer design exists.",
        "Measure browser memory peaks and validate real-device playback, timing, layout, and listening manually.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"{SOURCE_BASE}/README.md",
            f"{SOURCE_BASE}/LICENSING.md",
            "https://github.com/kokizzu/multifx/blob/main/README.md",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"{SOURCE_BASE}/README.md",
        f"{SOURCE_BASE}/LICENSING.md",
    ],
    "qualification": (
        "This is an independently authored browser subset and storage/share "
        "boundary, not ToneGrid source, preset-format, DSP, sound, or full "
        "application parity. No ToneGrid code, NAM captures, IRs, presets, "
        "artwork, or lesson media is copied or bundled. Browser library quotas, "
        "full graph editing, cross-host parity, peak browser memory, and manual "
        "device/audio checks remain separate work."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
}


def records(state: dict[str, object]) -> list[dict[str, object]]:
    return library_checkpoint.records(state)


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate native-v7 browser preset checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing native-v7 browser preset checkpoint differs")
    return matches[0]


def require_published_implementation() -> None:
    library_checkpoint.require_published_implementation()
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
            raise ValueError(f"partial native-v7 checkpoint note in {key}")
        target[key] = value.rstrip() + appendix


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    # The earlier guarded updater verifies and preserves the browser-library base.
    result = library_checkpoint.build_updated_state(source)
    existing = matching_record(result)
    result = copy.deepcopy(result)
    roadmap = library_checkpoint.roadmap(result)
    append_once(roadmap, "project_controls", PROJECT_CONTROLS_APPENDIX)
    append_once(roadmap, "status", STATUS_APPENDIX)

    verification = roadmap.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    previous = verification.get("browser_local_preset_library_native_v7")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("native-v7 browser preset verification differs")
    verification["browser_local_preset_library_native_v7"] = CHECKPOINT_STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("ToneGrid roadmap documentation verification must remain a string")
    if DOCUMENTATION_APPENDIX not in documentation:
        if DOCUMENTATION_APPENDIX.strip() in documentation:
            raise ValueError("partial native-v7 documentation note found")
        verification["documentation"] = documentation.rstrip() + DOCUMENTATION_APPENDIX

    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published native-v7 browser preset checkpoint is not recorded")
    print(
        "Verified published native-v7 browser preset checkpoint; "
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
        print("Native-v7 browser preset checkpoint already applied; no state changed.")
        return 0
    if args.action == "plan":
        exists = matching_record(state) is not None
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            ("will validate the existing checkpoint" if exists else
             f"will prepend one checkpoint ({len(records(state))} -> "
             f"{len(records(updated))})")
            + " and update only the ToneGrid source-adoption roadmap"
        )
        print(
            "will preserve the earlier browser library record, all research "
            "cursors, and all queued items"
        )
    elif args.action == "apply":
        library_checkpoint.preset_v2.v3.v2.write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded native-v7 browser preset implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
