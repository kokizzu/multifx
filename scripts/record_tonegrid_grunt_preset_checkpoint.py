#!/usr/bin/env python3
"""Record Grunt Boost support in native and browser preset-v2 paths."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess
from pathlib import Path

import record_tonegrid_browser_preset_v2_checkpoint as previous


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-16"
NAME = "ToneGrid source adoption — Grunt Boost preset-v2 support"
IMPLEMENTATION_COMMIT = "b7de8764a03c94ce0ac09a9eeb556e123d921421"
TONEGRID_REVISION = previous.TONEGRID_REVISION
SOURCE_BASE = previous.SOURCE_BASE
ROADMAP_NAME = previous.ROADMAP_NAME
OLD_COMPLETED_COUNT = (
    "after this record, make -s research-verify should report "
    "284 completed checkpoints / 19 queued."
)
NEW_COMPLETED_COUNT = (
    "after this record, make -s research-verify should report "
    "285 completed checkpoints / 19 queued."
)

PROJECT_CONTROLS_APPENDIX = (
    " The native version-1 graph runtime and strict browser native-v2 importer "
    "now also accept the existing project-authored Grunt Boost stage, stable ID "
    "`grunt-boost-project-authored`, with only `gain_db` in 0–20 dB and a 0 dB "
    "default. Browser import validates the stage before sending its resolved "
    "mask and parameters in one message to the existing 162-slot float32 chain. "
    "The native prepared graph and browser worklet reuse their existing handoff "
    "and gain-ramp paths; they add no new DSP stage, chain, sample buffer, or "
    "per-effect audio-format conversion. Full preset graphs remain unsupported."
)
DOCUMENTATION_APPENDIX = (
    " The Grunt Boost preset-v2 extension and its 0–20 dB bound are documented "
    "in README.md, PRESET_FORMAT.md, PROJECT_REQUIREMENTS.md, "
    "IMPLEMENTATION_CHECKLIST.md, and the browser preset UI. Native, browser, "
    "Windows continuity, docs, research, JSON, and whitespace checks pass; "
    "Android/Linux live-host integration and complete graph presets remain open."
)
STATUS_APPENDIX = (
    f" Native and browser Grunt Boost preset-v2 support is published in "
    f"{IMPLEMENTATION_COMMIT}; full graph and cross-platform host integration "
    "remain open."
)

CHECKPOINT_STATUS = (
    f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is verified on "
    "upstream main. `make -s test-preset-graph-runtime` passes the native v1 "
    "Grunt scene, bounds, neutral default, memory, gapless handoff, and zero "
    "callback-allocation checks. `make -s web-test-effect-switch-continuity-cached` "
    "passes HeadlessChrome 151 with local 48 kHz stereo Guitar-TECHS DI: the "
    "browser imports and applies a native-v2 Grunt +12 dB scene, rejects "
    "out-of-range data before mutating preset/UI/worklet/effect state, produces "
    "audible output, and preserves the worklet, 56 B Grunt state, 102,694,180 B "
    "chain, and 120,848,384 B WASM memory. The transition is 256 frames, with "
    "maximum adjacent step 0.00734013 below the 0.02734013 limit and output "
    "difference RMS 0.138789. `make -s test-windows-switch-continuity` passes "
    "1/1; `make -s test-docs` verifies 326/354, and research, JSON, and diff "
    "checks pass. Existing isolated Grunt measurements are 410 ns p95 at 0 dB "
    "and 570 ns at +20 dB (0.0154% / 0.0214% of a 2.667 ms callback budget), "
    "with 64 B native / 56 B WASM state, zero fixed latency, and no processing "
    "allocations. These are processor-call desktop figures, not a full-graph "
    "or device guarantee. The effect and preset application remain "
    "project-authored; no Fender DSP or sound parity is claimed."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; Grunt Boost is "
        "an existing project-authored effect, not ToneGrid DSP or a captured preset."
    ),
    "feature": (
        "Extend the bounded native preset graph and browser native-v2 importer "
        "to apply project-authored Grunt Boost base and scene values."
    ),
    "category": "native/browser preset-v2 integration",
    "documented_controls": (
        "The pinned ToneGrid README and source inventory describe local preset "
        "and scene workflows. They do not prescribe Multifx's schema, effect "
        "mapping, audio transition, parameter values, or DSP."
    ),
    "project_controls": (
        "Native graph v1 and strict browser native-v2 import support the stable "
        "stage ID `grunt-boost-project-authored`, version 1, with the sole "
        "numeric `gain_db` value (0–20 dB, default 0 dB). The browser maps it "
        "to existing effect index 160 and applies the complete supported mask "
        "and parameters in one AudioWorklet message. Unsupported fields and "
        "out-of-range values fail before audio/UI mutation. Existing 256-frame "
        "graph/effect handoffs and gain ramps are reused."
    ),
    "verification": {
        "native": (
            "`make -s test-preset-graph-runtime` passes base/scene gain mapping, "
            "0 dB neutral default, 0–20 dB bounds, unknown/wrong-type rejection "
            "without replacing the active graph, fixed-state accounting, finite "
            "256-frame handoff, and zero callback allocations."
        ),
        "browser_wasm": (
            "`make -s web-test-effect-switch-continuity-cached` passes "
            "HeadlessChrome 151 with local prerecorded 48 kHz stereo "
            "Guitar-TECHS DI. A live native-v2 +12 dB Grunt scene has a 256-frame "
            "transition, max adjacent step 0.00734013 (0.02734013 threshold), "
            "and output-difference RMS 0.138789. Invalid 20.1 dB input leaves "
            "preset, saved scene, UI, worklet, and effect mask unchanged. The "
            "same worklet remains active; Grunt state is 56 B, chain is "
            "102,694,180 B, and WASM memory is 120,848,384 B before/after."
        ),
        "windows_continuity": (
            "`make -s test-windows-switch-continuity` passes 1/1; this checks "
            "the existing WASAPI processor handoff, not a physical endpoint."
        ),
        "performance_and_memory": (
            "The existing isolated Grunt Boost processor profile at 48 kHz "
            "stereo/128 frames on Ryzen 9 5950X reports C++ p95 410 ns at 0 dB "
            "and 570 ns at +20 dB, 0.0154% / 0.0214% of the 2.667 ms callback "
            "budget. Native state is 64 B, WASM state 56 B, fixed algorithmic "
            "latency is zero, and processing performs no allocations. These are "
            "processor-call measurements, not full-preset or device performance."
        ),
        "audio_boundary": (
            "WASAPI decodes endpoint PCM once into float32 at capture and encodes "
            "once after the final graph at render; the shared effects use float32. "
            "The browser AudioWorklet/WASM chain stays Float32. This preset "
            "integration adds no per-effect ADC/DAC, PCM, or sample-format conversion."
        ),
        "documentation": (
            "README.md, PRESET_FORMAT.md, PROJECT_REQUIREMENTS.md, "
            "IMPLEMENTATION_CHECKLIST.md, and web/index.html state the supported "
            "stage and limits. `make -s test-docs` verifies 326 source "
            "requirements / 354 tracked rows. The guarded research ledger tests, "
            "`make -s research-verify`, JSON parsing, and `git diff --check` pass."
        ),
    },
    "remaining": [
        "Map additional supported native-v2 effects and parameters without weakening fail-closed validation.",
        "Implement general preset graph editing and complete save/load flows without duplicating the fixed WASM chain.",
        "Add and validate native Android/Linux live hosts while keeping conversion at device boundaries; Android remains unimplemented and Linux JACK work is separate.",
        "Complete NAM preset slots, interface calibration, persistent profiles, and general session workflows.",
        "Leave listening, physical endpoints, owned-device behavior, and sustained target-device performance for manual checks after automated work is complete.",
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
        "This is independent preset integration for an existing "
        "project-authored Grunt Boost, not ToneGrid DSP, presets, or app parity. "
        "No ToneGrid code or assets are copied or bundled. The current accepted "
        "set remains only Clean Boost, Grunt Boost, and Standard Delay; full graph "
        "editing, additional stages, Android/Linux hosts, and device checks remain open."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
}


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError(f"expected one ToneGrid roadmap, found {len(matches)}")
    return matches[0]


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate Grunt Boost preset-v2 checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing Grunt Boost preset-v2 record differs; inspect it")
    return matches[0]


def append_once(target: dict[str, object], key: str, appendix: str, label: str) -> None:
    value = target.get(key)
    if not isinstance(value, str):
        raise ValueError(f"roadmap {key} must remain a string")
    if appendix not in value:
        if appendix.strip() in value:
            raise ValueError(f"partial Grunt Boost preset-v2 {label} note found")
        target[key] = value.rstrip() + appendix


def update_completed_count(documentation: str) -> str:
    old_count = documentation.count(OLD_COMPLETED_COUNT)
    new_count = documentation.count(NEW_COMPLETED_COUNT)
    if old_count == 1 and new_count == 0:
        return documentation.replace(OLD_COMPLETED_COUNT, NEW_COMPLETED_COUNT)
    if old_count == 0 and new_count == 1:
        return documentation
    raise ValueError("research-verification count changed; inspect before applying")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    if previous.matching_record(source) is None:
        raise ValueError("published browser preset-v2 checkpoint is required first")
    existing = matching_record(source)
    result = copy.deepcopy(source)
    target = roadmap(result)
    append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX, "controls")

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("roadmap verification must remain an object")
    old_verification = verification.get("native_browser_grunt_preset_v2")
    if old_verification is not None and old_verification != CHECKPOINT_STATUS:
        raise ValueError("existing Grunt Boost preset-v2 verification differs")
    verification["native_browser_grunt_preset_v2"] = CHECKPOINT_STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("roadmap documentation verification must remain a string")
    documentation = update_completed_count(documentation)
    if not documentation.endswith(DOCUMENTATION_APPENDIX):
        if DOCUMENTATION_APPENDIX.strip() in documentation:
            raise ValueError("partial Grunt Boost preset-v2 documentation note found")
        documentation = documentation.rstrip() + DOCUMENTATION_APPENDIX
    verification["documentation"] = documentation
    append_once(target, "status", STATUS_APPENDIX, "status")

    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def require_published_implementation() -> None:
    previous.require_published_implementation()
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published Grunt Boost preset-v2 checkpoint is not recorded")
    print(
        "Verified Grunt Boost preset-v2 checkpoint; "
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
    elif updated == state:
        print("Grunt Boost preset-v2 research record is already applied; no state changed.")
    elif action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one record ({len(records(state))} -> "
            f"{len(records(updated))}) and update only the ToneGrid roadmap"
        )
        print("will preserve the Fractal checkpoint, both cursors, and all 19 queued items")
    else:
        previous.v3.v2.write_atomic(
            STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded Grunt Boost preset-v2 integration {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
