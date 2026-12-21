#!/usr/bin/env python3
"""Record the bounded multi-active native NAM graph checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-21"
NAME = "ToneGrid source adoption — bounded multi-active NAM graph"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
IMPLEMENTATION_COMMIT = "2b2829caf5edf7c13c17296648c2c3ef97de238a"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_BASE = (
    f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}"
)
INDEPENDENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"

OLD_NAM_REMAINING = (
    "The native nine-slot library and exact-hash saved-stage assignment are published. "
    "Browser IndexedDB supports local multi-model pack import and loading; native "
    "Windows/Linux CLIs import, list, and assign exact-hash pack members into a new "
    "saved preset. Native graphical per-slot/pack selection, durable calibration/"
    "provenance editing, Android app support, and broader cross-host library parity "
    "remain open. Preserve separate content rights, exact-hash checks, and one-active-"
    "NAM runtime policy until representative combinations are measured."
)
NEW_NAM_REMAINING = (
    "The native nine-slot library and exact-hash saved-stage assignment are published. "
    "Browser IndexedDB supports local multi-model pack import and loading; native "
    "Windows/Linux CLIs import, list, and assign exact-hash pack members into a new "
    "saved preset. Native scenes now allow up to four active NAM engines; the "
    "repeated local-A2 runs had no misses at four, while a nine-active diagnostic "
    "exceeded the callback budget. Graphical per-slot/pack selection, durable "
    "calibration/provenance editing, Android app support, distinct-capture and "
    "lower-power-device validation, and broader cross-host library parity remain "
    "open. Preserve separate content rights and exact-hash checks."
)

PROJECT_CONTROLS_APPENDIX = (
    " The native NAM slot graph now permits up to four active engines in a resolved "
    "base preset or scene while retaining nine assignable slots. Five or more active "
    "engines reject during off-callback graph preparation before active playback is "
    "changed. Inference runs serially in one shared Float32 chain. A 256-frame graph "
    "transition processes old and new graphs concurrently, so the four-engine cap "
    "means up to eight NAM instances during that transition. The local full A2 model "
    "was repeated in each enabled slot for measurement; nine active engines exceeded "
    "the callback budget in the diagnostic run. Browser/WASM multi-NAM and Android "
    "application routes remain open. Endpoint PCM is decoded once at capture and "
    "encoded once after the final effect; there is no per-effect ADC/DAC or PCM "
    "conversion."
)
STATUS_APPENDIX = (
    f" Bounded multi-active NAM scenes are published in {IMPLEMENTATION_COMMIT}. "
    "The native graph permits four active models and rejects five without changing "
    "the current graph. Linux/JACK, portable WASAPI, Windows MinGW/Wine, and native "
    "graph regressions pass; physical Windows audio, browser multi-model routing, "
    "Android app integration, and target-device listening remain open."
)
DOCUMENTATION_APPENDIX = (
    " Multi-active NAM performance was measured twice on Ryzen 9 5950X Linux Release "
    "at 48 kHz stereo/128 frames with local prerecorded Guitar-TECHS DI and the same "
    "A2 model in every enabled slot. Each steady profile used 5,000 warm-up and "
    "20,000 measured callbacks. Four active models used 25.0867% p95, 36.8042% "
    "p99.9, and 46.9989% maximum callback budget with 0/20,000 misses on the repeat; "
    "the first run also had 0/20,000 misses. Four-model scene crossfades used "
    "48.8691% p95 and 56.9888% maximum with 0/24 misses on the repeat, and "
    "49.4522% p95 / 55.0376% maximum with 0/24 misses on the first run. Two active "
    "models had 26 misses in one 20,000-callback run and none in the repeat, so the "
    "measurements are preliminary and host-load sensitive. A pre-cap nine-active "
    "diagnostic measured 77.5922% p95 and 800.846% maximum with 212/20,000 steady "
    "misses; its crossfade measured 112.417% p95 with 21/24 misses. Four is the "
    "highest active count with no observed misses in both runs, not a guarantee for "
    "slower devices. Four-active known steady/transition graph memory lower bounds "
    "are 249,319 B / 495,196 B, excluding allocator metadata and NAM Core activation "
    "and history."
)
CHECKPOINT_STATUS = (
    f"Implementation commit {IMPLEMENTATION_COMMIT} is published and freshly verified "
    "on upstream main. `make -s test-preset-graph-runtime` verifies two- and "
    "four-active scenes, audible finite blocks, 256-frame no-gap handoffs, increased "
    "prepared-memory accounting, zero callback allocations, off-callback retirement, "
    "and fail-closed five-active rejection. `make -s bench-preset-graph-runtime` "
    "measures 1/2/4 active NAM engines and graph overlap on the local guitar/A2 files. "
    "`make -s test-wasapi-preset-graph-processor test-linux-jack-preset-graph "
    "test-windows-preset-host` passes; the Windows target cross-builds 126 targets "
    "and completes its Wine CLI smoke. `test-docs`, `research-verify`, the guarded "
    "ledger test, and `git diff --check` pass after this record is applied."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "AMD Ryzen 9 5950X Linux Release benchmark host; local Guitar-TECHS DI and "
        "repository-local NeuralAmpModelerCore A2 example. Host load was nonzero; "
        "no physical audio device was used."
    ),
    "source_revision": {
        "pinned_main": TONEGRID_REVISION,
        "source_paths": [
            "Source/Effects/Pedalboard/PedalDefinitions.h",
            "Source/Effects/Pedalboard/PedalBoard.h",
            "LICENSING.md",
        ],
    },
    "feature": (
        "Allow independent serial NAM pedal positions to be active in one native "
        "preset scene, bounded to four active engines by repeated callback and "
        "crossfade measurements."
    ),
    "project_controls": (
        "The native graph retains up to nine NAM slots and four ordinary pedal slots "
        "within 13 stages. Each resolved base preset or scene may enable up to four "
        "NAM engines; five or more reject before changing current playback. During a "
        "256-frame graph handoff, old and new graphs both process audio, briefly "
        "running up to eight inference instances at the four-engine limit."
    ),
    "verification": {
        "native_graph": (
            "make -s test-preset-graph-runtime passes two- and four-active local-A2 "
            "scenes through the shared Float32 chain, checks finite audible output "
            "through every 256-frame handoff, checks increased lower-bound memory, "
            "observes zero callback allocations and off-callback old-graph retirement, "
            "and rejects a five-active scene without changing the active graph."
        ),
        "performance": (
            "Linux Release, AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks, "
            "2.66667 ms budget, local Guitar-TECHS DI, and repeated full A2 models. "
            "Two runs each used 5,000 warm-up plus 20,000 steady callbacks and 12 "
            "crossfades (24 callback samples). Four active models measured steady "
            "p95/p99.9/max 26.0535/40.6125/59.1325% with 0/20,000 misses, then "
            "25.0867/36.8042/46.9989% with 0/20,000 misses. Four-model crossfade "
            "p95/max was 49.4522/55.0376% and 48.8691/56.9888%, both 0/24 misses. "
            "A pre-cap nine-active diagnostic measured 77.5922% steady p95 and "
            "800.846% max with 212/20,000 misses; its crossfade p95 was 112.417% "
            "with 21/24 misses. Two-active had 26 misses on the first run and none "
            "on the repeat, documenting host-load variability."
        ),
        "memory_and_preparation": (
            "Four-active graph memory is a 249,319 B steady and 495,196 B peak "
            "old/new-pair lower bound. Control-thread graph preparation p95 is "
            "65.0574 ms on the repeat. Counters exclude allocator metadata and "
            "NeuralAmpModelerCore activation/history storage; physical-device RSS "
            "and target-device timing remain unmeasured."
        ),
        "audio_boundary": (
            "Inference stays inside the existing serial Float32 chain. No ADC/DAC or "
            "PCM conversion is inserted between effects; host endpoint decode and "
            "final render encode remain at the existing outer boundaries. The "
            "existing 256-frame switch adds no extra fixed algorithmic latency and "
            "the regression observes no silent transition blocks."
        ),
        "platforms": (
            "Native graph, portable WASAPI processor, Linux JACK graph, and Windows "
            "MinGW/Wine host paths pass. The benchmark/test fixture uses the same A2 "
            "capture for every active position, so distinct-model combinations are "
            "not validated. Browser/WASM remains limited to one NAM stage; Android "
            "has no application shell."
        ),
    },
    "remaining": [
        "Browser/WASM multi-active model selection, storage bounds, and no-gap routing remain open.",
        "Distinct capture combinations, lower-powered hardware, quiet-host repeats, physical endpoint playback, and human listening remain unverified.",
        "The nine active-engine diagnostic exceeded callback time; the current native limit is four active engines per scene while nine slots remain available.",
        "Windows Wine/MinGW and portable host tests do not prove physical Windows WASAPI behavior; Android still lacks an integrated preset application route.",
    ],
    "source_urls": [
        f"{SOURCE_BASE}/Source/Effects/Pedalboard/PedalDefinitions.h",
        f"{SOURCE_BASE}/Source/Effects/Pedalboard/PedalBoard.h",
        f"{SOURCE_BASE}/LICENSING.md",
    ],
    "qualification": (
        "This is an independently implemented, measured project limit, not copied "
        "ToneGrid code, capture content, or a sound/DSP parity claim. ToneGrid's "
        "source confirms multiple serial NAM pedal positions but cannot prove that "
        "nine engines meet Multifx's callback deadline. Repeated local A2 is not "
        "evidence for every distinct user capture or slower hardware."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    fetched = git("rev-parse", "FETCH_HEAD")
    if head != git("rev-parse", "origin/main") or head != fetched:
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid source-adoption roadmap")
    return matches[0]


def validate_independent_state(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = state.get(key)
        if not isinstance(value, dict) or value.get("name") != INDEPENDENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before applying")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate multi-active NAM records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing multi-active NAM record differs")
    return matches[0]


def append_once(target: dict[str, object], key: str, appendix: str) -> None:
    value = target.get(key)
    if not isinstance(value, str):
        raise ValueError(f"ToneGrid roadmap {key} must remain a string")
    if appendix not in value:
        if appendix.strip() in value:
            raise ValueError(f"partial multi-active NAM update in {key}")
        target[key] = value.rstrip() + appendix


def update_nam_remaining(target: dict[str, object]) -> None:
    remaining = target.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining must remain a list of strings")
    old_count = remaining.count(OLD_NAM_REMAINING)
    new_count = remaining.count(NEW_NAM_REMAINING)
    if old_count == 1 and new_count == 0:
        target["remaining"] = [
            NEW_NAM_REMAINING if item == OLD_NAM_REMAINING else item
            for item in remaining
        ]
    elif old_count != 0 or new_count != 1:
        raise ValueError("ToneGrid NAM remaining item changed; inspect before applying")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    existing = matching_record(source)
    result = copy.deepcopy(source)
    target = roadmap(result)
    update_nam_remaining(target)
    append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX)
    append_once(target, "status", STATUS_APPENDIX)
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    previous = verification.get("native_multi_active_nam")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing multi-active NAM verification differs")
    verification["native_multi_active_nam"] = CHECKPOINT_STATUS
    append_once(verification, "documentation", DOCUMENTATION_APPENDIX)
    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def write_atomic(path: Path, content: str) -> None:
    temporary_path: Path | None = None
    file_mode = stat.S_IMODE(path.stat().st_mode)
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}-",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(content)
        os.chmod(temporary_path, file_mode)
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if build_updated_state(state) != state:
        raise ValueError("published multi-active NAM checkpoint is not recorded")
    print(
        "Verified published multi-active NAM checkpoint; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if args.action == "verify":
        verify_state()
        return 0
    updated = build_updated_state(state)
    if updated == state:
        print("Multi-active NAM checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one checkpoint ({len(records(state))} -> "
            f"{len(records(updated))}) and update only the ToneGrid NAM roadmap"
        )
        print(
            "will preserve the current independent checkpoint, both research cursors, "
            "all previous records, and all 19 queued independent models"
        )
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded bounded multi-active NAM implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
