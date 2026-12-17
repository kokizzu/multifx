#!/usr/bin/env python3
"""Record a guarded comparison of ToneGrid's tuner and project UTL-09."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

from record_tonegrid_source_crosswalk_checkpoint import (
    CURRENT_CHECKPOINT,
    SOURCE_REVISION,
    SOURCE_TREE,
    validate_guard_state,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-17"
NAME = "ToneGrid tuner comparison with UTL-09"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
IMPLEMENTATION_COMMIT = "51f177aac29fe336121e304e1d4639ec3680c2c6"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
TUNER_RESEARCH_ITEM = (
    "Compare ToneGrid's worker-thread YIN tuner with UTL-09 for pitch bounds, "
    "chord/noise behavior, mute scope, end-to-end latency, storage, and "
    "callback/worker CPU; implement only demonstrated gaps."
)
MANUAL_REMAINDER = (
    "Manually audition UTL-09 with live single notes, chords, noisy guitar, "
    "and physical audio devices; the prerecorded open-G3 fixture verifies "
    "isolated-note handling only."
)
STATUS = (
    "Compared the pinned worker-thread tuner with UTL-09. The existing tuner "
    "passes the exact synthetic 50 Hz boundary and an EGFxSet open-G3 fixture; "
    "the lower-memory bounded callback design is retained. Chord/noise accuracy "
    "and physical-device behavior remain manual checks."
)

SOURCE_URLS = [
    f"{SOURCE_BASE}/Source/TunerEngine.h",
    f"{SOURCE_BASE}/Source/TunerControls.h",
    f"{SOURCE_BASE}/Source/TunerDisplay.h",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Pinned ToneGrid source snapshot plus Multifx native and browser tuner "
        "checks. No ToneGrid source file, asset, firmware, or binary was copied."
    ),
    "feature": (
        "Compare pitch bounds, analysis cadence, mute scope, UI, memory, and "
        "measured callback cost; retain UTL-09 where it meets the project needs."
    ),
    "category": "source comparison and tuner verification",
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "tonegrid": {
        "analysis": (
            "At 48 kHz, input is decimated to 24 kHz and a 2,048-sample window "
            "covers 85.3 ms. YIN lag search targets roughly 28-1,500 Hz; the "
            "mapping displays note numbers 0-127. The view requires confidence "
            "at least 0.70 and a -55 dBFS level gate."
        ),
        "cadence": (
            "A worker polls the FIFO every 25 ms and the UI timer refreshes at "
            "60 Hz. The source publishes no note-on-to-display latency or CPU "
            "benchmark; the window and polling cadence are not a measured "
            "end-to-end result."
        ),
        "memory": (
            "The 32,768-float FIFO is 131,072 B; a 2,048-float ring plus a "
            "2,048-float window add 16,384 B; two 1,024-double YIN scratch "
            "arrays add 16,384 B on the worker stack. These explicit arrays "
            "total 163,840 B, excluding object, FIFO/thread, and runtime overhead."
        ),
        "behavior": (
            "A4 is fixed at 440 Hz. Opening the tuner mutes this application's "
            "output with a 5 ms ramp and its UI asks for one string. The source "
            "does not establish reliable chord/noise tracking or system-wide mute."
        ),
    },
    "utl_09": {
        "analysis": (
            "A 1,024-sample window at 12 kHz covers 85.3 ms at 48 kHz input. "
            "At most 16,384 YIN difference pairs are processed per audio block; "
            "readout uses lock-free atomics and adds no worker, FIFO, or audio buffer."
        ),
        "bounds_and_gate": (
            "The accepted pitch range is 50-1,500 Hz; A4 is adjustable from "
            "400-480 Hz. The gate is RMS 0.0003 (about -70.5 dBFS) with 0.60 "
            "confidence. Float interpolation produced 49.999866 Hz at the exact "
            "lower boundary, so a 0.01 Hz numeric tolerance now admits 50 Hz."
        ),
        "memory_and_cpu": (
            "Fixed state is 10,400 B. Two historical Linux Release profiles "
            "measure p95 callback use of 0.4358-0.5014% and maxima of "
            "0.8629-0.9405% of a 2.667 ms / 48 kHz / 128-frame callback, with "
            "no processing allocations. ToneGrid publishes no comparable CPU result."
        ),
        "mute_and_ui": (
            "Passthrough is audible by default. Optional mute/unmute ramps over "
            "10 ms after the limiter and covers this application's output only. "
            "The browser view reports note, cents, direction, and frequency with "
            "ARIA-live text; tuner settings do not persist across page sessions."
        ),
        "latency": (
            "The synthetic browser A4 test updated the UI in 122.8 ms. This is "
            "not a real-guitar or noise measurement. No verified chord or noisy-input "
            "accuracy result is available."
        ),
    },
    "decision": (
        "Keep UTL-09. It provides the required bounds and adjustable reference, "
        "has bounded callback work, and uses substantially less explicit state "
        "than the pinned worker/FIFO design. No demonstrated requirement justifies "
        "adding ToneGrid's worker thread or its memory cost. No ToneGrid code or UI assets were copied."
    ),
    "verification": {
        "native_test": (
            "make -s test-tuner passes 1/1 CTest. It checks synthetic 50, 55, "
            "82.4069, 440, and 1,500 Hz tones, reference bounds, silence, stereo, "
            "mute ramps, and zero process/reading allocations. The mounted local "
            "EGFxSet Clean/Bridge/3-0.wav open-G3 note produces 58 distinct valid "
            "estimates; the last is 196.868 Hz at confidence 0.957212, within "
            "30 cents of G3. The fixture check skips when the shared audio mount is absent."
        ),
        "browser": (
            "Existing HeadlessChrome 151 synthetic A4=440 Hz / reference A4=432 Hz "
            "coverage reports +31.8 cents and a 122.8 ms UI update. It does not "
            "measure real-guitar, chord, noise, or physical-device performance."
        ),
        "windows": (
            "make -s windows-cross-build compiles the shared tuner core with MinGW-w64. "
            "It is a compile check, not Windows device playback."
        ),
        "audio_boundary": (
            "Host PCM is decoded once at input, the effect chain stays Float32, and "
            "the endpoint format is encoded once after the chain. The ADC/DAC are "
            "the audio interface; no conversion or ADC/DAC stage exists between effects."
        ),
        "switching": (
            "Existing prepared graph handoffs and effect enable/bypass transitions "
            "use bounded sample-counted crossfades; published automated continuity "
            "checks find no silent blocks in their tested cases. Full graph/preset "
            "coverage and physical-device listening remain separate roadmap items."
        ),
    },
    "remaining": [MANUAL_REMAINDER],
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "qualification": (
        "The input fixture is an isolated prerecorded open-G3 note and does not "
        "validate chords, noisy guitar, or note changes at performance speed. "
        "Prior CPU values come from separate historical Linux runs and are a range, "
        "not a head-to-head benchmark against ToneGrid. No firmware, physical-device, "
        "or sound-parity claim is made."
    ),
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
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


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid adoption roadmap")
    result = matches[0]
    inventory = result.get("source_inventory")
    if not isinstance(inventory, dict):
        raise ValueError("ToneGrid source inventory is missing")
    if inventory.get("revision") != SOURCE_REVISION or inventory.get("tree") != SOURCE_TREE:
        raise ValueError("pinned ToneGrid revision/tree changed; inspect before applying")
    return result


def validate_state(state: dict[str, object]) -> None:
    validate_guard_state(state)
    roadmap(state)


def matching_record(state: dict[str, object]) -> bool:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid tuner comparison records found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("existing tuner comparison record differs; inspect it")
    return True


def validate_applied_state(state: dict[str, object]) -> None:
    if not matching_record(state):
        raise ValueError("ToneGrid tuner comparison record is missing")
    target = roadmap(state)
    verification = target.get("verification")
    if not isinstance(verification, dict) or verification.get("tuner_comparison") != STATUS:
        raise ValueError("ToneGrid roadmap tuner comparison verification is missing")
    remaining = target.get("remaining")
    if not isinstance(remaining, list):
        raise ValueError("ToneGrid roadmap remaining work must remain a list")
    if TUNER_RESEARCH_ITEM in remaining or remaining.count(MANUAL_REMAINDER) != 1:
        raise ValueError("ToneGrid roadmap tuner/manual continuation state differs")
    status = target.get("status")
    if not isinstance(status, str) or not status.endswith(STATUS):
        raise ValueError("ToneGrid roadmap tuner comparison status is missing")


def append_exact(value: str, addition: str, description: str) -> str:
    if value.endswith(addition):
        return value
    if addition in value:
        raise ValueError(f"partial {description} note found")
    return value.rstrip() + " " + addition


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_state(source)
    if matching_record(source):
        validate_applied_state(source)
        return copy.deepcopy(source)

    result = copy.deepcopy(source)
    target = roadmap(result)
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    previous = verification.get("tuner_comparison")
    if previous is not None and previous != STATUS:
        raise ValueError("existing tuner comparison verification differs")
    verification["tuner_comparison"] = STATUS

    remaining = target.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining work must remain a string list")
    if remaining.count(TUNER_RESEARCH_ITEM) != 1:
        raise ValueError("expected exactly one open tuner comparison item in roadmap")
    remaining.remove(TUNER_RESEARCH_ITEM)
    if MANUAL_REMAINDER not in remaining:
        remaining.append(MANUAL_REMAINDER)

    status = target.get("status")
    if not isinstance(status, str):
        raise ValueError("ToneGrid roadmap status must remain a string")
    target["status"] = append_exact(status, STATUS, "tuner comparison status")

    records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def write_atomic(path: Path, content: str) -> None:
    temporary_path: Path | None = None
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
            temporary.write(content)
            temporary_path = Path(temporary.name)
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
    validate_state(state)
    updated_state = build_updated_state(state)

    if args.action == "verify":
        if updated_state != state:
            raise ValueError("ToneGrid tuner comparison is not fully recorded")
        validate_applied_state(state)
        print(
            "Verified ToneGrid tuner comparison; "
            f"completed={len(records(state))}, queue={len(state['next_research'])}, "
            "independent cursors preserved."
        )
        return 0

    if updated_state == state:
        print("ToneGrid tuner comparison is already recorded; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "will append one tuner comparison checkpoint "
            f"({len(records(state))} -> {len(records(updated_state))} completed)"
        )
        print("will close only the tuner comparison and retain manual guitar/device checks")
        print("will preserve prior records, both cursors, and all queued research items")
    else:
        write_atomic(
            STATE_PATH,
            json.dumps(updated_state, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded tuner comparison for pinned ToneGrid {SOURCE_REVISION}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
