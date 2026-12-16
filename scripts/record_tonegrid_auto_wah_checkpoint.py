#!/usr/bin/env python3
"""Record the published ToneGrid-inspired Envelope Wah checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap

from record_tonegrid_source_crosswalk_checkpoint import (
    CURRENT_CHECKPOINT,
    RECORD as CROSSWALK_SEED,
    SOURCE_REVISION,
    SOURCE_TREE,
    find_array_bounds,
    validate_guard_state,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-17"
NAME = "ToneGrid Auto Wah eight-voice bank implementation"
CROSSWALK_NAME = "ToneGrid 13-slot and output-DSP source crosswalk"
IMPLEMENTATION_COMMIT = "80bf1d2d5667813381e80a63aa4f4f6343a50a41"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"

SOURCE_URLS = [
    f"https://github.com/gbenselum/tonegrid-source/tree/{SOURCE_REVISION}",
    f"{SOURCE_BASE}/Source/Effects/AutoWah/AutoWahProcessor.h",
    f"{SOURCE_BASE}/Source/Effects/Pedalboard/PedalPresets.h",
    f"{SOURCE_BASE}/Source/Effects/Pedalboard/PedalDefinitions.h",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Native Release benchmark on AMD Ryzen 9 5950X/GCC 13.3.0; browser "
        "coverage on HeadlessChrome 151 with local prerecorded Guitar-TECHS "
        "stereo DI. No physical audio device was tested."
    ),
    "feature": (
        "Add eight independently authored Auto Wah comparison voicings to "
        "existing Envelope Wah ID 8, including typed native/browser saved "
        "state and Windows preset-graph support without adding a picker row."
    ),
    "category": "source-inspired effect / Envelope Wah",
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "supersedes": (
        "Completes the Auto Wah implementation item in the historical "
        "ToneGrid 13-slot and output-DSP crosswalk; that source-audit record "
        "is retained unchanged."
    ),
    "documented_controls": (
        "The pinned source preset bank publishes sensitivity, range, and decay "
        "for Classic funk, Soft soul, Fast quack, Wide sweep, Dark vowel, "
        "Reverse funk, Single coils, and Humbuckers. Source control names and "
        "values do not establish matching DSP, filter topology, sound, or "
        "tracking quality."
    ),
    "project_controls": (
        "The existing Custom voicing and defaults remain unchanged. The eight "
        "named project settings use the pinned sensitivity/range/decay values; "
        "Q, bandpass blend, bottom frequency, attack, log-frequency mapping, "
        "and filter coefficients are project choices. Reverse funk descends. "
        "Parameter changes preserve envelope/filter history and smooth "
        "frequency, coefficients, level, blend, and filter-mode mix. Native "
        "graphs and browser native-v2 presets carry typed voicing values. "
        "Browser scene schema v5 stores Wah controls; schema-v4 scenes migrate "
        "without inventing Wah values."
    ),
    "verification": {
        "native": (
            "make -s test-envelope-wah passes 1/1; make -s "
            "test-preset-graph-runtime passes 1/1 using local prerecorded "
            "Guitar-TECHS DI, checking an audible 256-frame Custom-to-Reverse "
            "Funk scene transition, rejected invalid voices, zero callback "
            "allocations, and deferred old-graph reclamation."
        ),
        "windows": (
            "make -s test-wasapi-preset-graph-processor passes 1/1, including "
            "Fast Quack scene enable and Reverse Funk bypass with finite audible "
            "output, bounded transitions, and zero callback allocations. "
            "make -s windows-cross-build completes all 152 MinGW targets; no "
            "physical Windows playback is claimed."
        ),
        "browser_wasm": (
            "make -s web-test-effect-switch-continuity-cached passes "
            "HeadlessChrome 151 Play/capture with local Guitar-TECHS stereo DI. "
            "It covers schema-v5 scene save/export/import, schema-v4 migration, "
            "invalid scene/preset rejection before mutation, native-v2 preset "
            "loading, audible 256-frame transitions, no silent blocks, no "
            "AudioWorklet restart, and unchanged effect/chain/WASM memory."
        ),
        "performance_and_memory": (
            "make -s bench-envelope-wah on Ryzen 9 5950X Release, 48 kHz "
            "stereo/128 frames (2.667 ms), 2,000 warm-up and 20,000 measured "
            "calls per profile reports 640 B state, zero process allocations, "
            "and 0/20,000 callback-budget misses for Custom and all eight "
            "voices. Custom p50/p95/p99/p99.9/max is "
            "0.12713/0.15675/0.16387/0.52050/3.28286% of one callback budget. "
            "Named-voice p95 spans 0.12716% (Humbuckers) to 0.15338% (Classic "
            "funk). These are isolated processor-call results, not whole-chain "
            "or target-device CPU measurements; fixed algorithmic latency is 0."
        ),
        "audio_boundary": (
            "The WASAPI host decodes endpoint PCM once at capture and encodes "
            "once at render. Effects use the existing shared Float32 stream; "
            "the browser AudioWorklet is Float32. Wah adds no per-effect "
            "ADC/DAC, PCM conversion, or sample buffer."
        ),
        "documentation": (
            "make -s test-docs verifies 326 source requirements / 354 tracked "
            "rows. make -s research-verify passes with the independent 19-item "
            "queue and current Fractal checkpoint preserved; jq JSON parsing "
            "and git diff --check pass."
        ),
    },
    "remaining": [
        "Compare the eight Studio Comp source rows against DYN-06 and decide whether a project-authored bank is useful.",
        "Compare the eight Graphic EQ curves/frequencies against the existing project effect and verify Q before any bank addition.",
        "Compare the eight Clean Boost gains against the existing project control while preserving neutral defaults.",
        "Keep the nine named NAM captures separately licensed and unbundled; continue the scoped ToneGrid application workflow queue.",
        "Human listening, physical-device playback/timing, and target-device measurements remain manual.",
    ],
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "qualification": (
        "All filter DSP and settings outside the pinned source comparison tuples "
        "are project-authored. ToneGrid code/assets were not copied. This bank "
        "does not claim ToneGrid DSP, sound, or tracking parity. Its separate "
        "NAM capture identities retain their own licensing/provenance and are "
        "not bundled."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Implementation and documentation are published in {IMPLEMENTATION_COMMIT} "
        "on upstream main. Focused native, browser/WASM, portable WASAPI, MinGW, "
        "benchmark, docs, and research-ledger checks pass; human listening and "
        "physical-device checks remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_main() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def completed_records(state: dict[str, object]) -> list[dict[str, object]]:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must be a list of objects")
    return records


def crosswalk_record(state: dict[str, object]) -> dict[str, object]:
    matches = [r for r in completed_records(state) if r.get("name") == CROSSWALK_NAME]
    if len(matches) != 1:
        raise ValueError("expected one pinned ToneGrid source crosswalk")
    return matches[0]


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [r for r in completed_records(state) if r.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid Auto Wah records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing ToneGrid Auto Wah record differs; inspect it")
    return matches[0]


def validate_crosswalk_unchanged(state: dict[str, object]) -> None:
    if crosswalk_record(state) != CROSSWALK_SEED:
        raise ValueError("historical ToneGrid crosswalk changed; preserve it and inspect")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_guard_state(source)
    validate_crosswalk_unchanged(source)
    if matching_record(source) is not None:
        validate_crosswalk_after(source)
        return copy.deepcopy(source)
    result = copy.deepcopy(source)
    result["updated"] = DATE
    result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    return result


def validate_crosswalk_after(state: dict[str, object]) -> None:
    validate_crosswalk_unchanged(state)
    if not any(
        r.get("name") == NAME and r.get("supersedes") == RECORD["supersedes"]
        for r in completed_records(state)
    ):
        raise ValueError("the new checkpoint does not supersede the historical Auto Wah gap")


def build_updated_text(text: str) -> str:
    source = json.loads(text)
    updated_state = build_updated_state(source)
    if updated_state == source:
        return text

    updated = text
    opening, closing = find_array_bounds(updated, "completed_checkpoints")
    inner = updated[opening + 1:closing]
    serialized = textwrap.indent(json.dumps(RECORD, ensure_ascii=False, indent=2), "    ")
    insertion = "\n" + serialized
    if inner.strip():
        insertion += ","
    updated = updated[:opening + 1] + insertion + updated[opening + 1:]
    updated, count = re.subn(
        r'(?m)^(  "updated"\s*:\s*)"[^"]*"',
        rf'\g<1>"{DATE}"',
        updated,
        count=1,
    )
    if count != 1:
        raise ValueError("top-level updated date was not found exactly once")
    if json.loads(updated) != updated_state:
        raise ValueError("format-preserving research update differs from expected state")
    return updated


def write_atomic(path: Path, text: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(text)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state() -> None:
    require_published_main()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_guard_state(state)
    if matching_record(state) is None:
        raise ValueError("ToneGrid Auto Wah checkpoint has not been applied")
    validate_crosswalk_after(state)
    print(
        "Verified ToneGrid Auto Wah research checkpoint; "
        f"completed={len(completed_records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_main()
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    validate_guard_state(state)
    if args.action == "verify":
        verify_state()
        return 0
    if matching_record(state) is not None:
        validate_crosswalk_after(state)
        print("ToneGrid Auto Wah is already recorded; no state changed.")
        return 0
    updated = build_updated_text(original)
    if args.action == "plan":
        print(f"verified published implementation: {IMPLEMENTATION_COMMIT}")
        print("will append one newest-first Auto Wah implementation record and keep the original source crosswalk unchanged")
        print("all existing sources, qualifications, prior history, independent cursors, and queue items are preserved")
    else:
        write_atomic(STATE_PATH, updated)
        print(f"Recorded {NAME}; unrelated research history and independent queues are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
