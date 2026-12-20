#!/usr/bin/env python3
"""Append a guarded, formatting-preserving ToneGrid DSP crosswalk record."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-17"
NAME = "ToneGrid 13-slot and output-DSP source crosswalk"
SOURCE_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
DOC_BASE_COMMIT = "c44f25644cf46910d78384ecec5edeb9fe3fbc94"
CURRENT_CHECKPOINT = "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"

SOURCES = [
    f"https://github.com/gbenselum/tonegrid-source/tree/{SOURCE_REVISION}",
    f"{SOURCE_BASE}/Source/Effects/Pedalboard/PedalDefinitions.h",
    f"{SOURCE_BASE}/Source/Effects/Pedalboard/PedalBoard.h",
    f"{SOURCE_BASE}/Source/Effects/Pedalboard/PedalPresets.h",
    f"{SOURCE_BASE}/Source/Effects/AutoWah/AutoWahProcessor.h",
    f"{SOURCE_BASE}/Source/Effects/Compressor/CompressorProcessor.h",
    f"{SOURCE_BASE}/Source/Effects/GraphicEq/GraphicEqProcessor.h",
    f"{SOURCE_BASE}/Source/Effects/Pitch/PitchEngine.h",
    f"{SOURCE_BASE}/Source/Effects/Reverb/ReverbParameters.h",
    f"{SOURCE_BASE}/Source/Effects/Reverb/DattorroReverbCore.h",
    f"{SOURCE_BASE}/Source/Effects/Reverb/ReverbProcessor.cpp",
    f"{SOURCE_BASE}/Source/Effects/Reverb/SpringReverbProcessor.h",
    f"{SOURCE_BASE}/Source/Effects/Modulation/ModProcessor.h",
    f"{SOURCE_BASE}/Source/Effects/Delay/DigitalDelay.h",
    f"{SOURCE_BASE}/Source/EffectsParameters.h",
    f"{SOURCE_BASE}/Source/OutputDspParameters.h",
    f"{SOURCE_BASE}/Source/OutputDspState.h",
    f"{SOURCE_BASE}/Source/OutputDspNodes.h",
    f"{SOURCE_BASE}/Source/Effects/AmpEq/AmpEqParameters.h",
    f"{SOURCE_BASE}/Source/Effects/StereoSpread/StereoSpreadProcessor.h",
    f"{SOURCE_BASE}/Source/AmpNormalizationProcessor.h",
    f"{SOURCE_BASE}/Resources/Models/catalog.xml",
    f"{SOURCE_BASE}/Resources/Models/CREDITS.txt",
    "https://aes.org/publications/elibrary/elibrary-page/?id=10160",
    f"{SOURCE_BASE}/LICENSING.md",
    f"{SOURCE_BASE}/CONTENT.md",
]

PEDAL_SLOTS = [
    {"audio_order": 1, "persistent_id": 7, "slot": "Classic Fuzz", "family": "NAM capture", "project_crosswalk": "Generic Drive & fuzz role only; capture remains a separately licensed, unbundled asset."},
    {"audio_order": 2, "persistent_id": 8, "slot": "Treble Boost", "family": "NAM capture", "project_crosswalk": "Treble Booster ID 161 covers a broad role; it is not this capture."},
    {"audio_order": 3, "persistent_id": 9, "slot": "Auto Wah", "family": "algorithm", "project_crosswalk": "Envelope Wah ID 8 is broad-role coverage; its exact eight-voice bank and voice-specific controls remain open."},
    {"audio_order": 4, "persistent_id": 0, "slot": "Studio Comp (COMP)", "family": "algorithm", "project_crosswalk": "Studio Compressor DYN-06 is broad-role coverage; exact preset/behavior parity is unverified."},
    {"audio_order": 5, "persistent_id": 4, "slot": "Transparent OD (TIMMY)", "family": "NAM capture", "project_crosswalk": "Generic overdrive roles only; named capture remains a separate asset."},
    {"audio_order": 6, "persistent_id": 2, "slot": "Horse OD (CENTURA)", "family": "NAM capture", "project_crosswalk": "Generic overdrive roles only; named capture remains a separate asset."},
    {"audio_order": 7, "persistent_id": 1, "slot": "808 OD (TS9)", "family": "NAM capture", "project_crosswalk": "Generic overdrive roles only; named capture remains a separate asset."},
    {"audio_order": 8, "persistent_id": 10, "slot": "Blues OD", "family": "NAM capture", "project_crosswalk": "Generic overdrive roles only; named capture remains a separate asset."},
    {"audio_order": 9, "persistent_id": 11, "slot": "Filter Dist", "family": "NAM capture", "project_crosswalk": "Generic distortion/filter roles only; named capture remains a separate asset."},
    {"audio_order": 10, "persistent_id": 3, "slot": "Orange Dist (DS-1)", "family": "NAM capture", "project_crosswalk": "Generic distortion roles only; named capture remains a separate asset."},
    {"audio_order": 11, "persistent_id": 5, "slot": "Vintage Fuzz (BIG MUFF)", "family": "NAM capture", "project_crosswalk": "Generic Drive & fuzz role only; named capture remains a separate asset."},
    {"audio_order": 12, "persistent_id": 12, "slot": "Graphic EQ", "family": "algorithm", "project_crosswalk": "Graphic EQ broad role exists; exact curve and behavior parity is unverified."},
    {"audio_order": 13, "persistent_id": 6, "slot": "Clean Boost (BOOST)", "family": "algorithm", "project_crosswalk": "Clean Boost broad role exists; source bank is +1…+12 dB while the project control is 0…+24 dB."},
]

OUTPUT_DSP = [
    {"family": "Mono PitchEngine", "source_behavior": "Off / Transpose / Octaver; separate pre-pedal path after input gating; distinct from the 13 slots.", "project_status": "Published as a separate pre-pedal float stage; no ToneGrid tracking or sound parity."},
    {"family": "Modulation", "source_behavior": "Chorus / Tremolo / Phaser / Flanger; 0.05–10 Hz rate, 0–100% depth and level.", "project_status": "Broad Modulation family exists; exact source settings/preset parity unverified."},
    {"family": "Delay", "source_behavior": "1–2,000 ms, feedback 0–95%, mix 0–100%; defaults 320 ms / 25% / 18%.", "project_status": "Broad Delay family exists; exact output-delay parameter/preset parity unverified."},
    {"family": "Reverb", "source_behavior": "Room / Plate / Large share a Dattorro core; Spring uses a separate spring tank.", "project_status": "Broad Room/Hall/Plate/Spring roles exist; the Dattorro Room/Plate/Large topology is absent and remains an implementation gap."},
    {"family": "Model-attached Amp EQ", "source_behavior": "Bass/mid/treble, cuts, low-mid/presence bands, and optional depth shelf in model-attached output processing.", "project_status": "Published as an independent NAM model-attached stage; separate from general effect-picker EQ."},
    {"family": "Tone Tilt", "source_behavior": "Project-independent source effect with a 1 kHz tilt pivot.", "project_status": "Published in the existing Equalizer row as a project-authored mode; no source code or DSP parity."},
    {"family": "ADT Stereo Spread", "source_behavior": "Offset, wobble, crossover, and diffusion settings for stereo output.", "project_status": "Published in existing Stereo & image Enhancer row as an independent mode; no source code or DSP parity."},
    {"family": "Amp Normalization", "source_behavior": "Static metadata-based output gain with optional trim; not a compressor/limiter.", "project_status": "Published as static metadata-based gain; not a compressor or limiter."},
]

AUTO_WAH_PRESETS = [
    {"name": "Classic funk", "sensitivity": 55, "range": 75, "decay_ms": 160},
    {"name": "Soft soul", "sensitivity": 48, "range": 55, "decay_ms": 300},
    {"name": "Fast quack", "sensitivity": 65, "range": 65, "decay_ms": 70},
    {"name": "Wide sweep", "sensitivity": 65, "range": 100, "decay_ms": 220},
    {"name": "Dark vowel", "sensitivity": 60, "range": 30, "decay_ms": 280},
    {"name": "Reverse funk", "sensitivity": 55, "range": 80, "decay_ms": 240},
    {"name": "Single coils", "sensitivity": 75, "range": 70, "decay_ms": 180},
    {"name": "Humbuckers", "sensitivity": 35, "range": 65, "decay_ms": 180},
]

STUDIO_COMP_PRESETS = [
    {"name": "Gentle", "threshold_db": -18, "ratio": 2, "attack_ms": 25, "release_ms": 150, "mix": 1, "makeup_db": 2},
    {"name": "Picking", "threshold_db": -24, "ratio": 3, "attack_ms": 15, "release_ms": 120, "mix": 0.7, "makeup_db": 3},
    {"name": "Funk", "threshold_db": -28, "ratio": 4, "attack_ms": 8, "release_ms": 80, "mix": 0.8, "makeup_db": 4},
    {"name": "Country", "threshold_db": -30, "ratio": 6, "attack_ms": 3, "release_ms": 100, "mix": 1, "makeup_db": 5},
    {"name": "Sustain", "threshold_db": -32, "ratio": 5, "attack_ms": 10, "release_ms": 240, "mix": 0.9, "makeup_db": 6},
    {"name": "Parallel", "threshold_db": -32, "ratio": 8, "attack_ms": 5, "release_ms": 160, "mix": 0.4, "makeup_db": 3},
    {"name": "Humbuckers", "threshold_db": -14, "ratio": 3, "attack_ms": 20, "release_ms": 120, "mix": 0.75, "makeup_db": 2},
    {"name": "Fast control", "threshold_db": -20, "ratio": 8, "attack_ms": 1, "release_ms": 70, "mix": 1, "makeup_db": 2},
]

GRAPHIC_EQ_PRESETS = [
    {"name": "Flat", "bands_db": [0, 0, 0, 0, 0, 0, 0]},
    {"name": "Mid push", "bands_db": [-2, -1, 1, 4, 2, 0, -1]},
    {"name": "Tight rhythm", "bands_db": [-6, -3, 0, 1, 2, 1, -2]},
    {"name": "Warm lead", "bands_db": [0, 1, 2, 3, 1, -2, -4]},
    {"name": "Scoop", "bands_db": [2, 1, -2, -4, -2, 1, 2]},
    {"name": "Bright clean", "bands_db": [-2, -1, 0, 0, 1, 2, 3]},
    {"name": "Tame bite", "bands_db": [0, 0, 1, 1, 0, -3, -5]},
    {"name": "Hollowbody", "bands_db": [-5, -3, -1, 1, 2, 1, -1]},
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": f"ToneGrid public source snapshot {SOURCE_REVISION}, tree {SOURCE_TREE}; its displayed source revision is 4854b2a1ed3cca8059a95b9cf6120ca00f5ca0e5. No firmware, binary, or sound parity is claimed.",
    "feature": "Read-only, source-revision-pinned crosswalk of all 13 pedal slots and eight output DSP families, distinguishing broad project roles, exact bank gaps, separate NAM assets, and the Dattorro topology gap.",
    "category": "source adoption audit",
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE, "displayed_source_revision": "4854b2a1ed3cca8059a95b9cf6120ca00f5ca0e5"},
    "pedal_slots": PEDAL_SLOTS,
    "preset_banks": {
        "source_library_revision": "tonegrid-library-1.1.38-r2",
        "audio_order_differs_from_persistent_ids": True,
        "algorithmic_bank_counts": {"Auto Wah": 8, "Studio Comp": 8, "Graphic EQ": 8, "Clean Boost": 8},
        "auto_wah_parameter_columns": "sensitivity / range / decay_ms",
        "auto_wah_voices": AUTO_WAH_PRESETS,
        "auto_wah_voice_specific_controls": "Q, blend, bottom frequency, attack time, and reverse direction vary by voice; the source also smooths voice changes. Multifx Envelope Wah ID 8 has a generic role but does not have this eight-voice source bank. These source values do not establish tracking or sound parity.",
        "studio_comp_parameter_columns": "threshold_db / ratio / attack_ms / release_ms / mix / makeup_db",
        "studio_comp_voices": STUDIO_COMP_PRESETS,
        "studio_comp_project_status": "Studio Compressor DYN-06 is broad-role coverage; exact preset and behavior parity has not been verified.",
        "graphic_eq_frequencies_hz": [100, 200, 400, 800, 1600, 3200, 6400],
        "graphic_eq_parameter_units": "dB per band",
        "graphic_eq_voices": GRAPHIC_EQ_PRESETS,
        "graphic_eq_q_correction": "The pinned RBJ Audio EQ Cookbook constant-Q peaking formula implies Q approximately 1.414, not 0.707. The earlier 0.707 statement is incorrect.",
        "clean_boost_gain_db": [1, 2, 3, 4, 6, 8, 10, 12],
        "clean_boost_recommendation": "Preset index 0 / +1 dB is recommended; pedal slots are disabled by default. The source does not specify names for these eight Clean Boost entries.",
        "project_status": "Existing broad Studio Compressor, Graphic EQ, and Clean Boost roles do not establish source preset-bank or behavior parity. Compare and choose any project-authored additions independently; preserve current product defaults unless an explicit product decision changes them.",
    },
    "named_nam_assets": {
        "models": ["Classic Fuzz", "Treble Boost", "Transparent OD (TIMMY)", "Horse OD (CENTURA)", "808 OD (TS9)", "Blues OD", "Filter Dist", "Orange Dist (DS-1)", "Vintage Fuzz (BIG MUFF)"],
        "classification": "Nine model/capture identities in the pinned pedal board/catalog. They are separately licensed NAM capture assets, not ordinary DSP algorithm gaps. Do not bundle, redistribute, or describe generic project drive/fuzz effects as these captures.",
        "catalog_sources": [f"{SOURCE_BASE}/Resources/Models/catalog.xml", f"{SOURCE_BASE}/Resources/Models/CREDITS.txt", f"{SOURCE_BASE}/LICENSING.md", f"{SOURCE_BASE}/CONTENT.md"],
    },
    "output_dsp_families": OUTPUT_DSP,
    "reverb_mode_crosswalk": {
        "tonegrid_types": ["Room", "Plate", "Large", "Spring"],
        "shared_dattorro_types": ["Room", "Plate", "Large"],
        "spring_topology": "Separate spring-tank processor.",
        "shared_controls": {"time_seconds": [0.2, 10.0], "predelay_ms": [0, 100], "color_percent": [0, 100], "mix_percent": [0, 100]},
        "defaults": {"enabled": False, "type": "Room", "time_seconds": 1.5, "predelay_ms": 12, "color_percent": 40, "mix_percent": 15},
        "large_mode": "Large is a voicing of the shared core with 1.2x decay scaling plus type-specific damping/cutoff and diffusion changes. Time is an approximate musical target, not measured RT60.",
        "multifx_broad_roles": "Broad Room/Hall/Plate/Spring roles already exist. Room ID 28 uses different comb-delay geometry and Hall ID 29 is a separate large-space algorithm; neither is the Dattorro topology. No duplicate generic picker row is needed.",
        "implementation_gap": "Independently implement and validate the Dattorro Room/Plate/Large topology; do not copy ToneGrid source or claim parity. Use Jon Dattorro's 1997 AES paper as primary topology evidence and separately verify licensing/notices before any implementation reuse.",
        "primary_design_source": "https://aes.org/publications/elibrary/elibrary-page/?id=10160",
    },
    "application_scope": "PLAY/JAM/LEARN/RECORD, preset/library management, calibration, device-rate adaptation, and optional VST3/TONE3000 are separate workflow records in the existing ToneGrid roadmap; this DSP crosswalk does not mark those workflows complete.",
    "official_sources": SOURCES,
    "remaining": [
        "Implement an independently authored Dattorro Room/Plate/Large core using the primary AES topology reference and pinned source parameters as distinct evidence; preserve broad role taxonomy and keep Spring's separate topology distinct. Add rate/block stability, latency, CPU, memory, and allocation measurements.",
        "Extend existing Envelope Wah ID 8 with an independently authored eight-voice comparison bank: documented sensitivity/range/decay values plus per-voice Q, blend, bottom, attack, and reverse behavior. Test voice transitions, guitar-input response, CPU, memory, and zero process allocations.",
        "Compare the eight source Studio Comp rows against Dynamics Studio Compressor DYN-06, then decide whether a project-authored bank is useful; exact source preset/behavior parity is unverified.",
        "Compare the eight source Graphic EQ curves and seven center frequencies against the current Graphic EQ; correct the Q claim to approximately 1.414 and verify project behavior before any bank addition.",
        "Compare the source Clean Boost +1/+2/+3/+4/+6/+8/+10/+12 dB entries with the current project 0…+24 dB control; source recommends +1 dB and defaults the pedal disabled, with no names specified. Preserve project neutral defaults absent an explicit product decision.",
        "Keep all nine NAM capture identities as separate asset/provenance/license work; do not bundle captures or treat the names as missing generic DSP algorithms.",
        "Continue the independent ToneGrid application workflow queue; this record does not complete PLAY graph editing, JAM backing tracks, LEARN notebook, RECORD parity, optional VST3/TONE3000, or calibration/device integration.",
    ],
    "verification": {
        "source_method": "Read-only inspection of pinned ToneGrid source files at d1c6c58d9d4c36f3e6686228d0570c43df66004e; no source/assets were copied into the project.",
        "project_crosswalk": "README.md and IMPLEMENTATION_CHECKLIST.md map each ordered pedal slot and each output-DSP family to broad project roles or explicit open gaps.",
        "ledger_integrity": "The guarded recorder inserts one record into newest-first completed history and updates only the top-level updated date; it leaves prior records, active/current checkpoint, both cursors, and all queued items unchanged.",
        "automated_checks": "Focused formatting-preserving recorder regression, make -s test-docs, make -s research-verify, jq empty research-state.json, and git diff --check pass.",
    },
    "qualification": "ToneGrid application code is AGPL-3.0-only. Its nine named NAM captures and other third-party content have separate terms and are not copied, bundled, or redistributed. The exact algorithmic preset values in this audit are behavior-reference facts, not copied implementation or a parity claim. All future DSP is project-authored. The source crosswalk is separate from the application workflow checklist and from the independent flagship/general research cursors.",
    "status": "Pinned-source pedal-slot/output-DSP audit recorded; implementation work remains open for the Dattorro topology and Auto Wah voices, while Studio Comp/Graphic EQ/Clean Boost preset parity remains unverified. No DSP implementation was changed in this documentation checkpoint.",
}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def require_synchronized_main() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    origin_main = git("rev-parse", "origin/main")
    fetched = git("rev-parse", "FETCH_HEAD")
    if head != origin_main or head != fetched:
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", DOC_BASE_COMMIT, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def validate_guard_state(state: dict[str, object]) -> None:
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or not isinstance(latest, dict):
        raise ValueError("current checkpoint and latest audit must remain objects")
    current_name = current.get("name")
    if not isinstance(current_name, str) or not current_name or current_name != latest.get("name"):
        raise ValueError("current checkpoint and latest audit no longer match")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent general-research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    records = state.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    inventory = next((r for r in records if r.get("name") == "ToneGrid full-source feature adoption roadmap"), None)
    if not isinstance(inventory, dict):
        raise ValueError("the existing ToneGrid roadmap record is missing")
    source_inventory = inventory.get("source_inventory")
    if not isinstance(source_inventory, dict) or source_inventory.get("revision") != SOURCE_REVISION:
        raise ValueError("the pinned ToneGrid source snapshot changed; inspect before applying")


def has_matching_record(state: dict[str, object]) -> bool:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [r for r in records if isinstance(r, dict) and r.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid DSP crosswalk records found")
    if not matches:
        return False
    if not record_contains_expected(RECORD, matches[0]):
        raise ValueError("existing ToneGrid DSP crosswalk record differs; inspect before replacing")
    return True


def record_contains_expected(expected: object, actual: object) -> bool:
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(
            key in actual and record_contains_expected(value, actual[key])
            for key, value in expected.items()
        )
    if isinstance(expected, list):
        return expected == actual
    return expected == actual


def find_array_bounds(text: str, key: str) -> tuple[int, int]:
    match = re.search(rf'(?m)^  "{re.escape(key)}"\s*:\s*\[', text)
    if match is None:
        raise ValueError(f"top-level {key} array was not found")
    opening = text.index("[", match.start())
    depth = 0
    in_string = False
    escaped = False
    for index in range(opening, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                return opening, index
    raise ValueError(f"unterminated top-level {key} array")


def build_updated_text(text: str) -> str:
    state = json.loads(text)
    validate_guard_state(state)
    if has_matching_record(state):
        return text

    opening, closing = find_array_bounds(text, "completed_checkpoints")
    inner = text[opening + 1:closing]
    compact_record = json.dumps(RECORD, ensure_ascii=False, indent=2)
    compact_record = textwrap.indent(compact_record, "    ")
    has_existing = bool(inner.strip())
    insertion = "\n" + compact_record
    if has_existing:
        insertion += ","
    updated = text[:opening + 1] + insertion + text[opening + 1:]
    updated_date, count = re.subn(
        r'(?m)^(  "updated"\s*:\s*)"[^"]*"',
        rf'\g<1>"{DATE}"',
        updated,
        count=1,
    )
    if count != 1:
        raise ValueError("top-level updated field was not found exactly once")
    parsed = json.loads(updated_date)
    validate_guard_state(parsed)
    if not has_matching_record(parsed):
        raise ValueError("the new ToneGrid record did not survive JSON validation")
    return updated_date


def write_atomic(path: Path, text: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(text)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state() -> None:
    require_synchronized_main()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_guard_state(state)
    if not has_matching_record(state):
        raise ValueError("ToneGrid DSP crosswalk history record has not been applied")
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or not isinstance(latest, dict) or current.get("name") != latest.get("name"):
        raise ValueError("independent current checkpoint/latest audit are inconsistent")
    print(
        "Verified append-only ToneGrid DSP crosswalk; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"queue={len(state['next_research'])}, current={current['name']} preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_synchronized_main()
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    validate_guard_state(state)
    if args.action == "verify":
        verify_state()
        return 0
    if has_matching_record(state):
        print("ToneGrid DSP crosswalk is already recorded; no state changed.")
        return 0
    updated = build_updated_text(original)
    if args.action == "plan":
        print(f"verified main base: {DOC_BASE_COMMIT}")
        print("will add one newest-first ToneGrid crosswalk record and update only the top-level date")
        print("prior history, current/latest checkpoint, both cursors, and all queued items are preserved")
    else:
        write_atomic(STATE_PATH, updated)
        print(f"Added {NAME} to research history without reserializing unrelated JSON.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
