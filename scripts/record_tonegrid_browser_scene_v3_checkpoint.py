#!/usr/bin/env python3
"""Record browser effect-scene schema v3 in the ToneGrid research ledger."""

from __future__ import annotations

import argparse
import copy
import json
import re
import subprocess

import record_tonegrid_browser_scene_checkpoint as v2


ROOT = v2.ROOT
STATE_PATH = v2.STATE_PATH
DATE = "2026-12-16"
NAME = "ToneGrid source adoption — browser parameterized effect scene v3"
IMPLEMENTATION_COMMIT = "75218e18c96060e70e22abbc505ad994c9cbc88e"
TONEGRID_REVISION = v2.TONEGRID_REVISION
SOURCE_BASE = v2.SOURCE_BASE
ROADMAP_NAME = v2.ROADMAP_NAME
OLD_COMPLETED_COUNT = (
    "after this record, make -s research-verify should report "
    "281 completed checkpoints / 19 queued."
)
NEW_COMPLETED_COUNT = (
    "after this record, make -s research-verify should report "
    "282 completed checkpoints / 19 queued."
)

PROJECT_CONTROLS_APPENDIX = (
    " Browser effect-scene schema v3 adds Grunt Boost `gain_db` keyed by "
    "stable effect ID `grunt-boost-project-authored` (0–20 dB in 0.1 dB "
    "steps), alongside the enabled/bypassed mask and optional Clean Boost "
    "gain. Legacy v1 mask-only and v2 Clean Boost scenes remain readable. "
    "The worklet validates the full supported parameter map and mask before "
    "mutation, then updates the same prepared chain through one message. "
    "Existing fades and 10 ms boost ramps are reused; no DSP stage, chain "
    "copy, sample buffer, or per-effect format conversion is added. The path "
    "remains float32. Incremental message-path CPU remains unmeasured; other "
    "effect parameters, routing, NAM, assets, full presets, and equivalent "
    "native Windows/Android/Linux scene flows remain open."
)
DOCUMENTATION_APPENDIX = (
    " Browser scene v3 now saves Grunt Boost `gain_db` as well as the mask "
    "and Clean Boost value. HeadlessChrome local-DI coverage verifies v1/v2 "
    "compatibility, invalid stored and worklet parameter rejection without "
    "mutation, audible +12 dB Grunt Boost restore, no-silent 256-frame scene "
    "switching, unchanged worklet, and stable 56 B Grunt / 36 B Clean Boost "
    "state with 102,694,180 B chain and 120,848,384 B WASM memory. It adds no "
    "DSP stage or sample buffer; incremental control-message CPU and "
    "arbitrary effect tails remain unmeasured. Full preset and "
    "cross-platform scene support remain open."
)
STATUS_APPENDIX = (
    f" Browser effect-scene schema v3 is published in {IMPLEMENTATION_COMMIT}; "
    "it adds one validated Grunt Boost parameter to partial browser scenes, "
    "not complete preset loading."
)

CHECKPOINT_STATUS = (
    f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published and "
    "verified on upstream main. `make -s web-test-effect-switch-continuity-cached` "
    "passes HeadlessChrome 151 using local prerecorded 48 kHz stereo "
    "Guitar-TECHS DI (48,000 frames). Four scenes save; +6 dB Clean Boost and "
    "+12 dB Grunt Boost restore during playback. The browser accepts legacy "
    "v1 mask-only and v2 Clean Boost data, rejects malformed stored and live "
    "Grunt Boost values without mutation, and verifies audible output change, "
    "non-silent bounded 256-frame effect-mask switching, and no AudioWorklet "
    "restart. Grunt Boost state remains 56 B, Clean Boost 36 B, chain memory "
    "102,694,180 B, and WASM memory 120,848,384 B. `make -s test-docs` passes "
    "326 source requirements / 354 tracked rows. No DSP stage or sample "
    "buffer was added; incremental control-message CPU and arbitrary effect "
    "tails remain unmeasured. Full presets, other parameters, routing, NAM, "
    "and native cross-platform scene persistence remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; this browser "
        "workflow is an independent partial implementation, not source parity."
    ),
    "feature": (
        "Persist Grunt Boost gain in browser/WASM effect scenes without "
        "rebuilding or duplicating the prepared effect chain."
    ),
    "category": "browser/WASM scene persistence",
    "documented_controls": (
        "The pinned ToneGrid README and source crosswalk identify local "
        "preset and scene workflows. They do not prescribe Multifx's schema, "
        "parameter IDs, storage format, or transition behavior."
    ),
    "project_controls": (
        "Eight browser-local schema-v3 scenes store the effect "
        "enabled/bypassed mask, optional Clean Boost gain (0–24 dB in 0.5 dB "
        "steps), and Grunt Boost `gain_db` (0–20 dB in 0.1 dB steps), keyed "
        "by stable effect ID `grunt-boost-project-authored`. Existing v2 "
        "Clean Boost and v1 mask-only scenes remain readable without "
        "inventing Grunt Boost values. The worklet validates supported "
        "parameters and the whole mask before one-message application to the "
        "same prepared 162-slot chain. Existing 256-frame effect fades and "
        "10 ms boost ramps are reused; no replacement chain, DSP stage, "
        "sample buffer, or per-effect format conversion is added."
    ),
    "verification": {
        "browser_wasm": (
            "`make -s web-test-effect-switch-continuity-cached` passes "
            "HeadlessChrome 151 using the repository's local prerecorded "
            "Guitar-TECHS stereo DI at 48 kHz for 48,000 frames. It saves four "
            "scenes, restores Clean Boost +6 dB and Grunt Boost +12 dB during "
            "playback, accepts v1/v2 data, rejects a malformed 20.05 dB "
            "worklet request without UI/mask mutation, rejects malformed "
            "stored parameters, and confirms one-mask-effect transitions have "
            "no silent blocks or AudioWorklet restart. Grunt Boost output "
            "difference RMS is 0.1336706339 versus the clean reference."
        ),
        "memory_and_dsp": (
            "Grunt Boost effect state remains 56 B and Clean Boost remains "
            "36 B before/after scene loading; chain memory remains "
            "102,694,180 B and WASM memory 120,848,384 B. This persistence "
            "change adds no effect stage, sample buffer, or new per-sample DSP "
            "work. Incremental control-message CPU is not measured; no new "
            "effect DSP percentage applies."
        ),
        "audio_boundary": (
            "The browser AudioWorklet keeps the existing chain float32. Scene "
            "messages do not introduce PCM or ADC/DAC conversion between "
            "effects; conversion remains at device endpoints."
        ),
        "documentation": (
            "README.md, PROJECT_REQUIREMENTS.md, PRESET_FORMAT.md, "
            "IMPLEMENTATION_CHECKLIST.md, and the scene UI document schema "
            "v3, stable parameter identity, legacy compatibility, same-chain "
            "application, measured memory, and unmeasured CPU/tail limits. "
            "`make -s test-docs` passes with 326 source requirements / 354 "
            "tracked rows; research and JSON checks pass after ledger apply."
        ),
    },
    "remaining": [
        "Persist the remaining supported effect parameters and connect browser scenes to the native preset document without duplicating the fixed WASM chain.",
        "Integrate NAM models/assets, routing, tempo, provenance, and prepared preset graph switching; keep unsupported features fail-closed.",
        "Add equivalent complete saved preset/scene flows to Windows, Android, and Linux hosts, with no-gap transitions and old-state reclamation.",
        "Measure incremental scene-message CPU and newly added DSP effects on representative supported hosts; retain manual listening and physical-device checks for the final stage.",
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
        "This is an independent browser partial-scene implementation, not "
        "ToneGrid source, settings, DSP, or application parity. No ToneGrid "
        "AGPL application code, captures, models, presets, IRs, illustrations, "
        "or lesson assets are copied or bundled. Full preset loading, other "
        "parameters, routing, NAM, host integration, CPU measurement, and "
        "manual playback remain separate work."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
}


def records(state: dict[str, object]) -> list[dict[str, object]]:
    return v2.records(state)


def roadmap(state: dict[str, object]) -> dict[str, object]:
    return v2.roadmap(state)


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser-scene-v3 checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing browser-scene-v3 record differs; inspect it")
    return matches[0]


def require_published_implementation() -> None:
    v2.require_published_implementation()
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
            raise ValueError(f"partial browser-scene-v3 {label} note found")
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
    ) >= 282:
        return documentation
    raise ValueError("research-verification count changed; inspect before applying")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    # Keep the earlier checkpoint's guarded migration and append v3 after it.
    result = v2.build_updated_state(source)
    existing = matching_record(result)
    result = copy.deepcopy(result)
    target = roadmap(result)

    append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX, "controls")
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("roadmap verification must remain an object")
    previous = verification.get("browser_effect_scene_v3")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing browser-scene-v3 verification differs")
    verification["browser_effect_scene_v3"] = CHECKPOINT_STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("roadmap documentation verification must remain a string")
    documentation = update_completed_count(documentation)
    if DOCUMENTATION_APPENDIX not in documentation:
        if DOCUMENTATION_APPENDIX.strip() in documentation:
            raise ValueError("partial browser-scene-v3 documentation note found")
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
        raise ValueError("published browser-scene-v3 checkpoint is not recorded")
    print(
        "Verified published browser-scene-v3 checkpoint; "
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
        print("Browser-scene-v3 research record is already applied; no state changed.")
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
            "will preserve prior source records, flagship checkpoint, both "
            "cursors, and all 19 queued research items"
        )
    elif args.action == "apply":
        v2.write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded browser-scene-v3 implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
