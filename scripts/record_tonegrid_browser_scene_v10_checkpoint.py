#!/usr/bin/env python3
"""Record the published Tone Tilt browser-scene-v10 checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_browser_scene_v9_checkpoint as v9


ROOT = v9.ROOT
STATE_PATH = v9.STATE_PATH
DATE = "2026-12-18"
NAME = "ToneGrid source adoption — Tone Tilt preset and browser scene schema v10"
IMPLEMENTATION_COMMIT = "aa32fdb74bf7606233b8e393586df9634fdc31fb"
TONEGRID_REVISION = v9.TONEGRID_REVISION
SOURCE_URL = v9.SOURCE_URL
ROADMAP_NAME = v9.ROADMAP_NAME

PROJECT_CONTROLS_APPENDIX = (
    " Browser scene/share schema v10 persists the existing project-authored "
    "Tone Tilt mode as `tone-tilt.gain_db` (−6…+6 dB, fixed 1 kHz pivot, "
    "neutral 0 dB default). The native preset graph and supported browser "
    "native-v2/v3 importer carry the same stage value; the Windows saved-preset "
    "editor exposes the bounded gain. Scene schemas v1–v9 remain readable "
    "without inventing Tone Tilt settings. This reuses the existing processor "
    "and Float32 chain and is not ToneGrid DSP or sound parity."
)
DOCUMENTATION_APPENDIX = (
    " Browser scene/share schema v10 now persists project-authored Tone Tilt "
    "gain (fixed 1 kHz, neutral 0 dB, −6…+6 dB). HeadlessChrome local "
    "Guitar-TECHS DI checks cover enable/bypass, scene and preset restore, "
    "schema migration, invalid-value rejection before mutation, audible "
    "bounded transitions, stable memory, and no Worklet restart. Native graph, "
    "portable WASAPI, Windows preset-editor, Linux JACK, and Android boundary "
    "tests pass; physical endpoint playback remains manual."
)
STATUS_APPENDIX = (
    f" Tone Tilt preset and scene persistence is published in {IMPLEMENTATION_COMMIT}; "
    "full graph/parameter and cross-platform library parity remains open."
)

CHECKPOINT_STATUS = (
    f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published and "
    "verified on upstream main. `make -s web-test-shelf-tilt-eq`, "
    "`make -s web-test-scene-share`, `make -s test-preset-graph-runtime`, "
    "`make -s test-windows-preset-host-support`, "
    "`make -s test-windows-preset-host`, "
    "`make -s test-wasapi-preset-graph-processor`, "
    "`make -s test-linux-jack-preset-graph`, and "
    "`make -s test-android-audio-boundary` pass. Browser coverage uses "
    "HeadlessChrome 151 and local prerecorded 48 kHz stereo Guitar-TECHS DI; "
    "scene/share schema v10 validates and round-trips Tone Tilt, rejects "
    "invalid values before mutation, and preserves older schemas. The active "
    "chain/WASM memory is unchanged at 103,669,108 / 120,848,384 B through "
    "switches. Physical endpoint playback remains manual."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; this is an "
        "independent Multifx preset/scene extension, not source parity."
    ),
    "feature": (
        "Persist the existing Tone Tilt mode in native preset graphs, the "
        "supported browser native-v2/v3 preset subset, and browser scene/share "
        "schema v10; expose its bounded parameter in the Windows preset editor."
    ),
    "category": "browser/WASM and cross-platform preset parameter persistence",
    "documented_controls": (
        "ToneGrid's pinned source crosswalk records separate output-effect and "
        "preset/scene workflows. The Tone Tilt stage ID, fixed 1 kHz pivot, "
        "gain bounds, and schema are Multifx-defined and are not attributed to "
        "ToneGrid."
    ),
    "project_controls": (
        "The `tone-tilt` stage stores one `gain_db` value from −6 to +6 dB, "
        "with fixed 1 kHz pivot and neutral 0 dB default. Browser scene/share "
        "schema v10 and the supported native-v2/v3 preset subset validate it "
        "before applying to the existing prepared Float32 chain. Windows "
        "saved-preset editing exposes the same bounds."
    ),
    "verification": {
        "tone_tilt_scene_v10": CHECKPOINT_STATUS,
        "performance_and_memory": (
            "Tone Tilt reuses the existing 128 B native processor state, adds "
            "zero fixed latency, and allocates no memory while processing. "
            "The browser keeps the same chain/WASM memory across scene/preset "
            "changes. A Ryzen 9 5950X Release run at 48 kHz stereo/128 frames "
            "reports p50/p95/p99/p99.9/max 0.0375/0.0638/0.0690/0.2243/1.2979% "
            "of a 2.667 ms callback budget; the maximum is an isolated desktop "
            "outlier, not a target-device guarantee."
        ),
        "audio_boundary": (
            "The browser and native graph keep one Float32 stream between "
            "effects. Host PCM conversion remains once at capture and once "
            "after the final stage; no per-effect ADC/DAC or PCM conversion is "
            "introduced."
        ),
        "documentation": (
            "README.md, PROJECT_REQUIREMENTS.md, LATENCY_AND_QUALITY.md, and "
            "IMPLEMENTATION_CHECKLIST.md record schema v10, Windows parameter "
            "support, measured CPU/state, and remaining manual checks. "
            "`make -s test-docs`, `make -s research-verify`, and "
            "`git diff --check` pass."
        ),
    },
    "remaining": [
        "Complete browser/native/Windows/Linux/Android full-graph and preset-library parity; this feature adds only a supported subset.",
        "Verify physical Windows/Linux/Android playback and human Tone Tilt listening; portable tests do not establish endpoint behavior.",
        "Measure sustained target-device timing and compare device deadlines; desktop processor-call benchmarks are not device guarantees.",
    ],
    "official_source": {"urls": [SOURCE_URL]},
    "source_urls": [SOURCE_URL],
    "qualification": (
        "This independently authored integration does not copy ToneGrid code, "
        "presets, models, captures, IRs, illustrations, or lessons. The "
        "project-authored Tone Tilt parameters and DSP are not ToneGrid "
        "settings, DSP, or sound parity. Browser scenes and preset import "
        "remain supported subsets rather than a complete graph/library."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
}


def records(state: dict[str, object]) -> list[dict[str, object]]:
    return v9.records(state)


def roadmap(state: dict[str, object]) -> dict[str, object]:
    return v9.roadmap(state)


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate Tone Tilt scene-v10 checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing Tone Tilt scene-v10 record differs; inspect it")
    return matches[0]


def require_published_implementation() -> None:
    v9.require_published_implementation()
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
            raise ValueError(f"partial Tone Tilt scene-v10 {label} note found")
        target[key] = value.rstrip() + appendix


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    v9.v2.validate_independent_state(source)
    existing = matching_record(source)
    result = copy.deepcopy(source)
    target = roadmap(result)
    append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX, "controls")

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("roadmap verification must remain an object")
    previous = verification.get("tone_tilt_scene_v10")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing Tone Tilt scene-v10 verification differs")
    verification["tone_tilt_scene_v10"] = CHECKPOINT_STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("roadmap documentation verification must remain a string")
    if DOCUMENTATION_APPENDIX not in documentation:
        if DOCUMENTATION_APPENDIX.strip() in documentation:
            raise ValueError("partial Tone Tilt scene-v10 documentation note found")
        verification["documentation"] = documentation.rstrip() + DOCUMENTATION_APPENDIX

    append_once(target, "status", STATUS_APPENDIX, "status")
    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    v9.v2.validate_independent_state(state)
    if build_updated_state(state) != state:
        raise ValueError("published Tone Tilt scene-v10 checkpoint is not recorded")
    print(
        "Verified published Tone Tilt scene-v10 checkpoint; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    v9.v2.validate_independent_state(state)
    updated = build_updated_state(state)
    if args.action == "verify":
        verify_state()
        return 0
    if updated == state:
        print("Tone Tilt scene-v10 research record is already applied; no state changed.")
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
            "all prior source records, and all queued research items"
        )
    elif args.action == "apply":
        v9.v2.write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded Tone Tilt scene-v10 implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
