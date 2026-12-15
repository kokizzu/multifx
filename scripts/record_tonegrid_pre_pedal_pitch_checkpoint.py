#!/usr/bin/env python3
"""Record the published pre-pedal PitchEngine in research-state.json."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-16"
NAME = "ToneGrid source adoption — pre-pedal PitchEngine"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
IMPLEMENTATION_COMMIT = "0f0e06800b04057c20490fb593be50027411c5cf"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_BASE = (
    "https://github.com/gbenselum/tonegrid-source/blob/"
    f"{TONEGRID_REVISION}"
)
SOURCES = [
    f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
    f"{SOURCE_BASE}/Source/Effects/Pitch/PitchEngine.h",
    f"{SOURCE_BASE}/Source/Effects/Pitch/PitchEngine.cpp",
    f"{SOURCE_BASE}/LICENSING.md",
    f"{SOURCE_BASE}/CONTENT.md",
]
PENDING_PITCH = (
    "Complete pre-pedal mono PitchEngine wiring and tests in browser/WASM, "
    "offline CLI, and Windows."
)
QUIET_BENCH = (
    "Repeat the PitchEngine callback benchmark during a controlled quiet-host "
    "window; the post-optimization desktop run had one down-only deadline miss "
    "with a 184.165% outlier at host load 6.49."
)
ROADMAP_PROJECT_CONTROLS = (
    "Multifx keeps the existing 162-row categorized picker. The separate "
    "pre-pedal Off/Transpose/Octaver stage is published after input gating and "
    "before the pedal slots; it uses the existing EcoV1 shifter and does not "
    "claim ToneGrid tracking or sound parity. Existing generic boost/drive/fuzz "
    "and wah/compression/EQ/reverb/pitch roles do not reproduce ToneGrid's "
    "capture identities. Audio remains float32 between effects; device format "
    "conversion stays at the input/output boundaries."
)
ROADMAP_STATUS = (
    f"The pre-pedal PitchEngine is implemented and published in {IMPLEMENTATION_COMMIT}; "
    "its tests and desktop resource measurements are recorded in the completed "
    "checkpoint. The wider ToneGrid adoption roadmap remains in progress; see "
    "remaining for preset graphs, rate adaptation, NAM, calibration, output "
    "processing, recording, optional integrations, and app workflows."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid pinned public source snapshot {TONEGRID_REVISION}; "
        "no device firmware or ToneGrid sound parity is claimed."
    ),
    "feature": (
        "Add the separate mono Off/Transpose/Octaver PitchEngine before the "
        "pedal slots, after input gating, without adding a picker row."
    ),
    "category": "pre-pedal pitch stage",
    "documented_controls": (
        "ToneGrid's source separates its mono PitchEngine from the 13-slot "
        "pedal graph and exposes Off, Transpose, and Octaver roles. The project "
        "range, defaults, crossfade, latency, and DSP are independently authored."
    ),
    "project_controls": (
        "Off is the default and remains immediate. Transpose is −24…+24 "
        "semitones. Octaver defaults to dry 100%, down 50%, and up 0%. The "
        "stage runs after the selected input gate and before remaining pedals; "
        "stereo input folds to a mono pitch path and becomes dual-mono while wet."
    ),
    "verification": {
        "native": (
            "make -s test-pre-pedal-pitch-engine passes 1/1. It verifies bounded "
            "parameters, Off passthrough, transpose/octave voices, no silent "
            "blocks, bounded sample steps, and zero processing allocations."
        ),
        "offline_cli": (
            "make -s test-multi-delay-cli passes the offline render CLI suite, "
            "including pre-pedal Off/Transpose/Octaver, validation errors, and "
            "the linked local Guitar-TECHS DI fixture."
        ),
        "browser_wasm": (
            "make -s web-test-pre-pedal-pitch-engine passes on HeadlessChrome "
            "151 using 48 kHz stereo prerecorded Guitar-TECHS DI. Off→Transpose "
            "+12→Off stays audible with bounded adjacent-sample changes, no "
            "silent blocks, no worklet restart, and stable state. PitchEngine "
            "state is 504,316 B; chain memory is 102,694,180 B and WASM memory "
            "120,848,384 B across switching."
        ),
        "windows": (
            "make -s test-windows-pre-pedal-pitch-engine and "
            "make -s test-windows-switch-continuity pass 1/1 each; callbacks "
            "allocate zero times and preserve audible output. "
            "make -s windows-cross-build compiles all 132 MinGW targets. "
            "Physical Windows endpoint playback remains manual."
        ),
        "audio_boundary": (
            "The WASAPI input PCM is decoded once into the float capture ring; "
            "the new stage and all pedals process float32; output PCM is encoded "
            "once after the final stage. Browser AudioWorklet uses Float32."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Release, 48 kHz mono, 128-frame callback "
            "(2.6667 ms budget), 2,048 warm-up and 20,000 measured callbacks "
            "per profile. State is 315,728 B, 1,072 B below the initial layout. "
            "p95 callback-budget shares: 5.7189% transpose, 6.0981% down-only, "
            "10.4673% with both Octaver voices, and 5.3754% mode cycling. One "
            "down-only callback missed its budget, with a 184.165% maximum "
            "outlier while desktop load was 6.49; repeat in a quiet window. "
            "These are whole-stage desktop measurements, not target-device or "
            "ToneGrid DSP figures."
        ),
        "documentation": (
            "make -s test-docs passes (326 source requirements / 354 tracked "
            "rows); after ledger application, make -s research-verify passes "
            "with 272 completed checkpoints / 19 queued. jq JSON validation "
            "and git diff --check pass."
        ),
    },
    "remaining": [
        QUIET_BENCH,
        "Human listening, physical Windows endpoint playback, and sustained target-device timing remain manual.",
        "Full 13-slot preset graph persistence and gapless preset switching remain separate implementation work.",
        "Android/Linux live audio adapters and tested device-rate adaptation remain open.",
    ],
    "official_source": {"urls": SOURCES},
    "source_urls": SOURCES,
    "qualification": (
        "This is an independently authored role implementation. No ToneGrid "
        "source, NAM captures, IRs, presets, graphics, or lesson content is "
        "copied or bundled. The source project's AGPL-3.0-only code and its "
        "separately licensed content are not redistributed here. No tracking, "
        "latency, DSP, or sound parity is claimed."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        f"Implementation commit {IMPLEMENTATION_COMMIT} is published and "
        "verified on origin/main. Native, offline CLI, browser/WASM, portable "
        "WASAPI, continuity, MinGW, documentation, and research checks pass; "
        "the measured host-load outlier, human listening, physical endpoint, "
        "and target-device checks remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    origin_main = git("rev-parse", "origin/main")
    fetched = git("rev-parse", "FETCH_HEAD")
    if head != origin_main or head != fetched:
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def _records(state: dict[str, object]) -> list[dict[str, object]]:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return records


def _roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in _records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid adoption roadmap record")
    return matches[0]


def has_matching_record(state: dict[str, object]) -> bool:
    matches = [item for item in _records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid PitchEngine checkpoint records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("an existing ToneGrid PitchEngine record differs; inspect it")
    roadmap = _roadmap(state)
    remaining = roadmap.get("remaining")
    if (not isinstance(remaining, list) or PENDING_PITCH in remaining or
            QUIET_BENCH not in remaining or
            roadmap.get("project_controls") != ROADMAP_PROJECT_CONTROLS or
            roadmap.get("status") != ROADMAP_STATUS):
        raise ValueError("the ToneGrid roadmap update is incomplete or changed")
    return True


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    current = source.get("current_checkpoint")
    latest = source.get("latest_audit")
    if not isinstance(current, dict) or current.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("current flagship checkpoint changed; inspect before applying")
    if not isinstance(latest, dict) or latest.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("latest audit no longer matches the independent checkpoint")
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    records = _records(source)
    if has_matching_record(source):
        return copy.deepcopy(source)

    roadmap = _roadmap(source)
    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list) or remaining.count(PENDING_PITCH) != 1:
        raise ValueError("the roadmap pre-pedal PitchEngine item changed")

    result = copy.deepcopy(source)
    updated_roadmap = _roadmap(result)
    updated_remaining = [item for item in updated_roadmap["remaining"] if item != PENDING_PITCH]
    if QUIET_BENCH not in updated_remaining:
        updated_remaining.insert(0, QUIET_BENCH)
    updated_roadmap["remaining"] = updated_remaining
    updated_roadmap["project_controls"] = ROADMAP_PROJECT_CONTROLS
    updated_roadmap["status"] = ROADMAP_STATUS
    verification = updated_roadmap.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    verification["pre_pedal_pitch_engine"] = (
        "Implementation and full local validation are recorded in the separate "
        f"completed checkpoint {NAME!r} at {IMPLEMENTATION_COMMIT}."
    )
    verification["documentation"] = (
        "README.md and IMPLEMENTATION_CHECKLIST.md distinguish existing generic "
        "roles, implemented Tone Tilt/ADT/PitchEngine, and remaining application "
        "features. make -s test-docs passes with 326 source requirements / 354 "
        "tracked rows; after this update make -s research-verify should report "
        "272 completed checkpoints / 19 queued."
    )
    verification["source_audit"] = (
        "The pinned source snapshot, source files, build flags, licensing/content "
        "notices, and local requirements were compared. A 2026-12-16 refresh of "
        "the public README and LICENSING page reconfirmed AGPL-3.0-only for the "
        "original application code and separate terms for third-party content; "
        "the README also cautions that the public source snapshot is not a claim "
        "of complete correspondence to distributed binaries. The immutable "
        f"source audit remains pinned at {TONEGRID_REVISION}."
    )
    result["updated"] = DATE
    _records(result).insert(0, copy.deepcopy(RECORD))
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        newline="\n",
        dir=path.parent,
        prefix=f".{path.name}-",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if not has_matching_record(state):
        raise ValueError("published PitchEngine research record has not been applied")
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or not isinstance(latest, dict):
        raise ValueError("current checkpoint/latest audit are malformed")
    if current.get("name") != latest.get("name"):
        raise ValueError("current checkpoint and latest audit are inconsistent")
    print(
        "Verified published ToneGrid PitchEngine record; "
        f"completed={len(_records(state))}, queue={len(state['next_research'])}, "
        f"current={current['name']} remains consistent."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()

    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    already_recorded = has_matching_record(state)
    if args.action == "verify":
        verify_state()
        return 0
    if already_recorded:
        print("ToneGrid PitchEngine research record is already applied; no state changed.")
        return 0
    updated = build_updated_state(state)
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will add one PitchEngine checkpoint "
            f"({len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])})"
        )
        print("will mark the roadmap PitchEngine item complete and preserve its remaining work")
        print("will preserve the current flagship, both cursors, and all 19 queued items")
    else:
        write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded ToneGrid PitchEngine commit {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
