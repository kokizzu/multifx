#!/usr/bin/env python3
"""Record the published ToneGrid-inspired Spring output route safely."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap

from record_tonegrid_source_crosswalk_checkpoint import (
    SOURCE_REVISION,
    SOURCE_TREE,
    find_array_bounds,
    validate_guard_state,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-18"
NAME = "ToneGrid separate Spring output route"
IMPLEMENTATION_COMMIT = "82e6c7970eb7219dcda5cf03554b644ed20e3069"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
SOURCE_URLS = [
    f"{SOURCE_BASE}/Source/Effects/Reverb/ReverbParameters.h",
    f"{SOURCE_BASE}/Source/Effects/Reverb/SpringReverbProcessor.h",
    f"{SOURCE_BASE}/Source/OutputDspParameters.h",
    f"{SOURCE_BASE}/Source/OutputDspNodes.h",
    f"{SOURCE_BASE}/LICENSING.md",
]

VERIFICATION: dict[str, str] = {
    "native_and_schema": (
        "make -s test-spring-reverb, test-preset-document, and "
        "test-preset-graph-runtime pass. Native v5 round-trips Spring, v1-v4 "
        "migrate prior state, and v4 rejects Spring before mutation. Spring "
        "prepares off callback, processes finite audible shared-Float32 blocks, "
        "and keeps memory fixed with zero callback allocations."
    ),
    "browser_and_sharing": (
        "make -s web-test-effect-switch-continuity-cached passes in HeadlessChrome "
        "151 with local prerecorded 48 kHz Guitar-TECHS stereo DI. Native-v5 "
        "Spring import applies to the existing AudioWorklet; a live Spring-to-"
        "Plate route change uses the same worklet and prepared memory, produces "
        "audible output, and has no silent transition blocks. Browser scene v12 "
        "persists Spring; v11 rejects it. Scene sharing, preset sharing, and "
        "diagnostics tests pass. Memory stays stable while switching."
    ),
    "portable_hosts": (
        "make -s test-wasapi-preset-graph-processor, test-linux-jack-preset-graph, "
        "and test-windows-preset-host pass; the Windows preset host uses the "
        "MinGW/Wine smoke path. These are portable automated paths, not physical "
        "device playback."
    ),
    "performance_and_memory": (
        "AMD Ryzen 9 5950X, GCC 13.3.0 Release, 48 kHz stereo, 128 frames "
        "(2.6667 ms budget), 2,000 warm-up and 20,000 measured callbacks. "
        "Spring state is 59,652 B; processor-only average/p50/p95/p99/p99.9/max "
        "uses 0.72131/0.70650/0.73725/1.12613/1.31291/2.14770% of the budget. "
        "There were zero processing allocations and 0/20,000 deadline misses. "
        "A prepared transition with Spring adds 119,016 B over disabled two-graph "
        "memory: 125,538 B total versus 6,522 B disabled. These are desktop "
        "processor-call and graph-memory measurements, not device guarantees."
    ),
    "audio_boundary": (
        "One physical input ADC and endpoint decode/capture feed the shared "
        "Float32 graph; effects and output DSP retain that stream, and only the "
        "final render path encodes output for the single physical output DAC. "
        "There is no per-effect ADC/DAC or integer/float conversion."
    ),
    "scope_and_limits": (
        "The route reuses the project's independently authored SpringReverb; "
        "no ToneGrid/AELAPSE source or assets were copied or linked. This does "
        "not claim algorithm, topology, control-mapping, or audio parity. Browser "
        "callback CPU is unmeasured; Android full-graph integration, Tone Tilt/"
        "ADT output placement, human listening, physical endpoints, and sustained "
        "target-device timing remain open."
    ),
}

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "ToneGrid public source snapshot d1c6c58d9d4c36f3e6686228d0570c43df66004e, "
        "tree 805ded65b61b76758a352598e5baf7a9a2d0cf5f; native benchmark on AMD "
        "Ryzen 9 5950X. Local Guitar-TECHS stereo DI used for automated browser "
        "playback; no physical endpoint tested."
    ),
    "feature": (
        "Add the independently authored Spring reverb as a separate default-off "
        "post-chain output route, persisted by native preset v5 and browser scene "
        "schema v12, outside the serial effect-picker stages."
    ),
    "category": "source-inspired post-chain DSP / Spring output route",
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "source_controls": {
        "modes": ["Room", "Plate", "Large", "Spring"],
        "time_seconds": [0.2, 10.0],
        "predelay_ms": [0, 100],
        "color_percent": [0, 100],
        "mix_percent": [0, 100],
        "defaults": {
            "enabled": False,
            "mode": "Room",
            "time_seconds": 1.5,
            "predelay_ms": 12,
            "color_percent": 40,
            "mix_percent": 15,
        },
        "algorithm_boundary": (
            "The pinned source uses a separate Spring tank from its shared "
            "Dattorro Room/Plate/Large core."
        ),
    },
    "project_controls": {
        "native_schema": 5,
        "browser_scene_schema": 12,
        "native_legacy_versions": [1, 2, 3, 4],
        "browser_legacy_scene_versions": list(range(1, 12)),
        "spring_enabled_by_default": False,
        "spring_time_seconds": [0.2, 10.0],
        "spring_predelay_ms": [0, 100],
        "color_mapping_hz": "1000 + 170 * color_percent",
        "transition_frames": 256,
        "qualification": (
            "The route reuses the project's existing independently authored "
            "SpringReverb; source-informed controls do not establish source "
            "algorithm, topology, control mapping, or sound parity."
        ),
    },
    "verification": VERIFICATION,
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "remaining": [
        "Separate Tone Tilt and ADT output placement, plus Android full-graph integration, remain open.",
        "Browser callback CPU, physical-device playback, listening quality, and sustained target-device CPU remain unmeasured.",
        "No ToneGrid/AELAPSE source or assets were copied; DSP and sound parity are not claimed.",
    ],
    "qualification": (
        "ToneGrid original application code is AGPL-3.0-only and its Spring "
        "adapter uses separately licensed vendor code. This project reuses its "
        "own existing SpringReverb and copies no ToneGrid/AELAPSE implementation "
        "or assets."
    ),
    "status": (
        f"Native-v5 and browser-scene-v12 Spring routing is published in "
        f"{IMPLEMENTATION_COMMIT} on upstream main. Automated local-guitar, "
        "schema, native, Windows, and Linux checks pass; the remaining output "
        "route and device questions are explicitly listed."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [
        row for row in records(state)
        if row.get("name") == "ToneGrid full-source feature adoption roadmap"
    ]
    if len(matches) != 1:
        raise ValueError("expected exactly one existing ToneGrid roadmap")
    row = matches[0]
    inventory = row.get("source_inventory")
    gap = row.get("separate_postchain_output_gap")
    if not isinstance(inventory, dict) or inventory.get("tree") != SOURCE_TREE:
        raise ValueError("pinned ToneGrid source tree changed; inspect before recording")
    if not isinstance(gap, dict):
        raise ValueError("separate post-chain output gap record is missing")
    if not isinstance(gap.get("native_dattorro_checkpoint"), dict):
        raise ValueError("published native Dattorro checkpoint is missing")
    return row


def matching_record(state: dict[str, object]) -> bool:
    matches = [row for row in records(state) if row.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate Spring output route checkpoints found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing Spring output checkpoint differs")
    return True


def validate_updated(state: dict[str, object]) -> None:
    validate_guard_state(state)
    row = roadmap(state)
    gap = row["separate_postchain_output_gap"]
    if not isinstance(gap, dict):
        raise ValueError("separate post-chain output gap record is malformed")
    if gap.get("status") != "tracked_open":
        raise ValueError("remaining Tone Tilt/ADT/Android gap must stay open")
    if not isinstance(gap.get("spring_checkpoint"), dict):
        raise ValueError("Spring evidence was not recorded in the roadmap gap")
    if gap["spring_checkpoint"].get("implementation_commit") != IMPLEMENTATION_COMMIT:
        raise ValueError("roadmap Spring commit does not match the published implementation")
    if not matching_record(state):
        raise ValueError("Spring output route history record is missing")


def object_bounds(text: str, key: str) -> tuple[int, int, str]:
    match = re.search(rf'(?m)^(\s*)"{re.escape(key)}"\s*:\s*\{{', text)
    if match is None:
        raise ValueError(f"object field {key} was not found")
    opening = text.index("{", match.start())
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
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return opening, index + 1, match.group(1)
    raise ValueError(f"unterminated {key} object")


def updated_gap(old: dict[str, object]) -> dict[str, object]:
    gap = dict(old)
    gap["current_multifx"] = (
        "Native preset v5 and browser scene schema v12 now persist the separate "
        "default-off Room/Plate/Large/Spring output-reverb route alongside "
        "modulation and delay. Native v1-v4 and browser scenes v1-v11 preserve "
        "earlier settings and reject Spring. Native and WASM Spring-to-Plate "
        "switches retain prepared memory and have no silent blocks; portable "
        "WASAPI and Linux JACK graph checks pass. The graph remains one endpoint "
        "decode, shared Float32 processing, and one final output encode."
    )
    gap["gap"] = (
        "Add separate Tone Tilt and ADT output placement where graph contracts "
        "permit, and integrate the full output graph on Android. Browser CPU, "
        "physical endpoint behavior, listening, and target-device timing remain "
        "unmeasured."
    )
    checkpoint = {
        "date": DATE,
        "implementation_commit": IMPLEMENTATION_COMMIT,
        "schema": "Native preset v5; browser scene schema v12; Spring disabled by default.",
        "mode_and_bounds": "Spring is a separate mode; 0.2-10 s decay and 0-100 ms wet predelay; 0-100% color and mix.",
        "validation": VERIFICATION["native_and_schema"] + " " + VERIFICATION["browser_and_sharing"] + " " + VERIFICATION["portable_hosts"],
        "performance": VERIFICATION["performance_and_memory"],
        "audio_boundary": VERIFICATION["audio_boundary"],
        "remaining": VERIFICATION["scope_and_limits"],
    }
    previous = gap.get("spring_checkpoint")
    if previous is not None and previous != checkpoint:
        raise ValueError("existing roadmap Spring checkpoint differs")
    gap["spring_checkpoint"] = checkpoint
    return gap


def build_updated_text(original: str) -> str:
    state = json.loads(original)
    validate_guard_state(state)
    row = roadmap(state)
    gap_before = row["separate_postchain_output_gap"]
    if not isinstance(gap_before, dict):
        raise ValueError("separate post-chain output gap record is malformed")
    gap_after = updated_gap(gap_before)
    if matching_record(state) and gap_before == gap_after:
        validate_updated(state)
        return original

    opening, closing, key_indent = object_bounds(
        original, "separate_postchain_output_gap"
    )
    replacement_lines = json.dumps(
        gap_after, ensure_ascii=False, indent=2
    ).splitlines()
    replacement = replacement_lines[0] + "\n" + "\n".join(
        key_indent + line for line in replacement_lines[1:]
    )
    updated = original[:opening] + replacement + original[closing:]

    parsed_gap_update = json.loads(updated)
    validate_guard_state(parsed_gap_update)
    if not matching_record(parsed_gap_update):
        array_opening, array_closing = find_array_bounds(
            updated, "completed_checkpoints"
        )
        inner = updated[array_opening + 1:array_closing]
        record_json = textwrap.indent(
            json.dumps(RECORD, ensure_ascii=False, indent=2), "    "
        )
        insertion = "\n" + record_json
        if inner.strip():
            insertion += ","
        updated = (
            updated[:array_opening + 1]
            + insertion
            + updated[array_opening + 1:]
        )

    updated, date_count = re.subn(
        r'(?m)^(  "updated"\s*:\s*)"[^"]*"',
        rf'\g<1>"{DATE}"',
        updated,
        count=1,
    )
    if date_count != 1:
        raise ValueError("top-level updated date was not found exactly once")
    parsed = json.loads(updated)
    validate_updated(parsed)
    return updated


def require_published_implementation() -> None:
    if git("branch", "--show-current") != "main":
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


def write_atomic(path: Path, content: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(content)
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_implementation()
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    validate_guard_state(state)
    roadmap(state)
    if args.action == "verify":
        validate_updated(state)
        print(
            "Verified ToneGrid Spring output checkpoint; "
            f"completed={len(records(state))}, queue={len(state['next_research'])}, "
            "independent cursors preserved."
        )
        return 0
    updated = build_updated_text(original)
    if updated == original:
        print("ToneGrid Spring output checkpoint is already recorded.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will update the separate output-route gap and prepend one checkpoint "
            f"({len(records(state))} -> {len(records(json.loads(updated)))} completed)"
        )
        print("will preserve the source pin, Dattorro history, independent cursors, and all queued research")
    else:
        write_atomic(STATE_PATH, updated)
        print(f"Recorded ToneGrid Spring output checkpoint {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
