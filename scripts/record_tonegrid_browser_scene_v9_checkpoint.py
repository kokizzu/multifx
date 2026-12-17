#!/usr/bin/env python3
"""Record the published browser Standard Delay scene-v9 checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_browser_scene_checkpoint as v2
import record_tonegrid_browser_scene_v3_checkpoint as v3


ROOT = v2.ROOT
STATE_PATH = v2.STATE_PATH
DATE = "2026-12-18"
NAME = "ToneGrid source adoption — browser effect scene schema v9 Standard Delay settings"
IMPLEMENTATION_COMMIT = "d44dce5230c91c419f91d874d8a92d9f2e078d3b"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_URL = f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"
ROADMAP_NAME = v2.ROADMAP_NAME

PROJECT_CONTROLS_APPENDIX = (
    " Browser effect-scene schema v9 adds the existing Standard Delay stage's "
    "`time_ms` (1–16000 ms), `feedback` (0–0.95), `mix` (0–1), tempo-sync "
    "flag, BPM (20–300), and division (0–13) to the supported scene subset. "
    "Browser share uses the same strict v9 validator. v1–v8 imports remain "
    "supported, with older scenes not receiving invented Delay settings. "
    "Invalid values reject before replacing saved scenes; accepted values "
    "update the existing prepared Float32 chain. This adds no DSP stage, "
    "audio buffer, or endpoint/per-effect format conversion. The project's "
    "parameter bounds and schema are not claimed as ToneGrid controls or parity."
)
DOCUMENTATION_APPENDIX = (
    " Browser scene/share schema v9 persists Standard Delay time, feedback, "
    "mix, tempo-sync, BPM, and division while preserving v1–v8 imports. "
    "HeadlessChrome local Guitar-TECHS DI coverage verifies legacy migration, "
    "invalid-state rejection before mutation, audible Delay restore, and "
    "bounded enable/bypass with no silent blocks or AudioWorklet restart. "
    "Delay state remains 6,144,648 B, chain memory 103,669,108 B, and WASM "
    "memory 120,848,384 B. No new DSP stage, audio buffer, or PCM/ADC/DAC "
    "conversion was added; incremental control-message CPU is unmeasured."
)
STATUS_APPENDIX = (
    f" Browser scene/share schema v9, including Standard Delay settings, is "
    f"published in {IMPLEMENTATION_COMMIT}; the broader full-graph, asset, "
    "controller, and cross-platform preset work remains open."
)

CHECKPOINT_STATUS = (
    f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published and "
    "verified on upstream main. `make -s web-test-scene-share` and "
    "`make -s web-test-effect-switch-continuity-cached` pass in HeadlessChrome "
    "151 with local prerecorded 48 kHz stereo Guitar-TECHS DI. Schema v9 "
    "round-trips free-time and tempo-synced Standard Delay settings; v8 scenes "
    "migrate without invented Delay settings; malformed scene/share/worklet "
    "values reject before mutation. The existing effect transition has no "
    "silent blocks and does not restart the AudioWorklet. Delay state remains "
    "6,144,648 B, chain memory 103,669,108 B, and WASM memory 120,848,384 B. "
    "This persistence change adds no DSP stage or audio buffer; control-message "
    "CPU is not separately measured."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; this is an "
        "independent browser preset/scene implementation, not source parity."
    ),
    "feature": (
        "Persist the existing Standard Delay parameters in browser effect "
        "scenes and reviewed scene-share schema v9."
    ),
    "category": "browser/WASM scene persistence",
    "documented_controls": (
        "The pinned ToneGrid source crosswalk identifies preset/scene workflows. "
        "The Standard Delay IDs, bounds, migration rules, and schema here are "
        "Multifx-defined and are not attributed to ToneGrid."
    ),
    "project_controls": (
        "Schema v9 stores Standard Delay `time_ms` (integer 1–16000), "
        "`feedback` (0–0.95 in 0.01 steps), `mix` (0–1 in 0.01 steps), "
        "`tempo_sync`, BPM (20–300), and division (0–13). Older v1–v8 "
        "scenes remain importable without manufacturing Delay settings. "
        "The importer validates before changing stored scenes and the "
        "AudioWorklet applies accepted values to the existing prepared chain."
    ),
    "verification": {
        "browser_effect_scene_v9": CHECKPOINT_STATUS,
        "performance_and_memory": (
            "The existing Standard Delay state is 6,144,648 B; chain memory "
            "is 103,669,108 B and WASM memory is 120,848,384 B before/after. "
            "This persistence change adds no effect stage, per-sample DSP, "
            "audio buffer, or endpoint format conversion. No new effect DSP "
            "percentage applies; incremental control-message CPU is unmeasured."
        ),
        "audio_boundary": (
            "The browser worklet keeps one Float32 stream between effects. "
            "Scene serialization introduces no per-effect PCM conversion or "
            "additional ADC/DAC boundary."
        ),
        "documentation": (
            "README.md, PRESET_FORMAT.md, web/index.html, "
            "IMPLEMENTATION_CHECKLIST.md, and research-state.json document "
            "schema v9 and the remaining partial-graph limits. `make -s "
            "test-docs` verifies 326 source requirements / 354 tracked rows; "
            "`make -s research-verify`, JSON parsing, and `git diff --check` "
            "pass after ledger application."
        ),
    },
    "remaining": [
        "Persist browser NAM assets in presets/library and support safe live replacement with measured overlap and tail handling.",
        "Complete 13-slot graph/parameter parity, asset/controller handling, and validated preset flows across browser, native, Windows, Linux, and Android.",
        "Measure the incremental control-message path and verify real-time deadlines on supported physical devices; this change adds no DSP stage.",
        "Manual guitar listening and physical audio-device checks remain separate."
    ],
    "official_source": {"urls": [SOURCE_URL]},
    "source_urls": [SOURCE_URL],
    "qualification": (
        "The schema and delay parameter bounds are project-defined; they are "
        "not ToneGrid controls, DSP, or sound parity. No ToneGrid code, models, "
        "captures, presets, IRs, or other assets are copied or bundled. Browser "
        "scene persistence remains a supported subset rather than a full graph "
        "or cross-platform preset library."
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
        raise ValueError("duplicate browser-scene-v9 checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing browser-scene-v9 record differs; inspect it")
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
            raise ValueError(f"partial browser-scene-v9 {label} note found")
        target[key] = value.rstrip() + appendix


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    v2.validate_independent_state(source)
    existing = matching_record(source)
    result = copy.deepcopy(source)
    target = roadmap(result)
    append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX, "controls")

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("roadmap verification must remain an object")
    previous = verification.get("browser_effect_scene_v9")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing browser-scene-v9 verification differs")
    verification["browser_effect_scene_v9"] = CHECKPOINT_STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("roadmap documentation verification must remain a string")
    if DOCUMENTATION_APPENDIX not in documentation:
        if DOCUMENTATION_APPENDIX.strip() in documentation:
            raise ValueError("partial browser-scene-v9 documentation note found")
        verification["documentation"] = documentation.rstrip() + DOCUMENTATION_APPENDIX

    append_once(target, "status", STATUS_APPENDIX, "status")
    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    v2.validate_independent_state(state)
    if build_updated_state(state) != state:
        raise ValueError("published browser-scene-v9 checkpoint is not recorded")
    print(
        "Verified published browser-scene-v9 checkpoint; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    v2.validate_independent_state(state)
    updated = build_updated_state(state)
    if args.action == "verify":
        verify_state()
        return 0
    if updated == state:
        print("Browser-scene-v9 research record is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            ("will validate the existing checkpoint" if matching_record(state) else
             f"will prepend one checkpoint ({len(records(state))} -> "
             f"{len(records(updated))})")
            + " and update only the ToneGrid roadmap"
        )
        print(
            "will preserve the Fractal checkpoint, both independent cursors, "
            "all prior source records, and all 19 queued research items"
        )
    elif args.action == "apply":
        v2.write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded browser-scene-v9 implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
