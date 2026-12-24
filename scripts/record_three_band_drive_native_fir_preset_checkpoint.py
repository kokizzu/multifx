#!/usr/bin/env python3
"""Record the published native ThreeBandDrive FIR preset v2 checkpoint."""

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
DATE = "2026-12-24"
IMPLEMENTATION_COMMIT = "e6c834cce62c55134b6abf7e0a2b11ecf8c3fdc7"
NAME = "ThreeBandDrive native custom cabinet FIR preset v2"
PREVIOUS_NAME = "ThreeBandDrive session-only browser custom cabinet FIR import"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
ROADMAP_REMAINING_PREVIOUS = (
    "ThreeBandDrive's 23 ordinary base controls now persist through native preset v1, "
    "browser scene v17, and browser native-v10 preset/share flows. User-facing "
    "custom-FIR import and prepared replacement, measured FIR phase alignment, "
    "Linux/Android live routes, Bass mode, and Bass Rack macros remain open; no "
    "ToneGrid code/assets or DSP/sound parity is claimed."
)
ROADMAP_REMAINING_CURRENT = (
    "ThreeBandDrive's 23 ordinary base controls persist through native preset v1, "
    "browser scene v17, and browser native-v10 preset/share flows. Native stage "
    "effect version 2 now persists up to 512 rate-bound Float32 FIR taps and "
    "scene-level enable/disable; the Windows preset Save As path preserves this "
    "state. Browser scenes and shares still omit the FIR. Windows/Linux "
    "WAV-to-preset authoring controls, Android app integration, frequency-dependent "
    "and fractional-sample phase alignment, Bass mode, and Bass Rack macros remain "
    "open; no ToneGrid code/assets or DSP/sound parity is claimed."
)
CONTINUATION_NEXT_FEATURE = (
    f"Native ThreeBandDrive FIR preset v2 is published in {IMPLEMENTATION_COMMIT}: "
    "up to 512 Float32 taps are stored with their exact integer sample rate, and "
    "scenes can toggle a stored FIR. The custom processor remains Off by default; "
    "version-1 stages are unchanged. Continue with Windows/Linux WAV-to-preset "
    "authoring controls and Android app integration when a supported app boundary "
    "exists. Separately evaluate frequency-dependent and fractional-sample phase "
    "alignment; the current rounded delay aligns only at the 180 Hz reference. "
    "Browser FIR import remains session-only and browser scenes/shares do not carry "
    "the native v2 coefficient record. Keep all other device and research cursors "
    "independent."
)
STATUS = (
    f"Native ThreeBandDrive stage effect version 2 is published in "
    f"{IMPLEMENTATION_COMMIT} and verified on upstream main. It stores at most "
    "512 finite Float32 coefficients in [-16, 16] with the exact integer sample "
    "rate; the maximum tap payload is 2,048 B per stage, excluding JSON/vector "
    "metadata. The custom FIR defaults Off, scene overrides can only enable or "
    "disable stored taps, and v1 stages remain unchanged. Native graph preparation "
    "rejects mismatched or fractional sample rates and unsupported alignment before "
    "playback. Local Guitar-TECHS graph coverage verifies audible bounded scene "
    "switching and zero callback allocations. Full native CTest passes 265/265; "
    "document, graph, and share tests pass; Windows MinGW/Wine preset-host tests "
    "pass with coefficient and scene-state Save As coverage; the Linux JACK bridge "
    "suite passes 1/1 but does not claim a live endpoint or a v2-specific JACK test. "
    "Persistence adds no callback DSP. Existing 512-tap native FIR profiles report "
    "4.6599% p95 callback budget active and 6.2676% for 4x/Fuzz/Fizz/FIR/seven-band "
    "EQ, with zero allocations and deadline misses. The persisted graph memory "
    "delta is not measured. Browser scenes/shares, Windows/Linux WAV import controls, "
    "Android app integration, physical playback, and frequency-dependent/fractional "
    "phase alignment remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "ThreeBandDrive native preset persistence and scene state",
    "feature": (
        "Persist bounded custom cabinet FIR Float32 taps and their exact sample "
        "rate in ThreeBandDrive stage effect v2; allow scene-level enable/disable."
    ),
    "verification": {
        "native": (
            "make -s test passes 265/265 CTests in 102.89 s. Focused native "
            "preset-document, graph-runtime, and share tests pass. The local "
            "Guitar-TECHS DI graph case verifies stored-tap loading, scene enable, "
            "finite audible output, bounded sample steps, exact-rate rejection "
            "including a fractional rate that would round to the saved rate, and "
            "zero callback allocations."
        ),
        "windows": (
            "make -s test-windows-preset-fir-persistence and the full "
            "make -s test-windows-preset-host pass under Wine after the MinGW "
            "cross-build. The Windows Save As fixture preserves v2 coefficients "
            "and rate through Float32 serialization and persists a scene override "
            "that enables the stored FIR."
        ),
        "linux": (
            "make -s test-linux-jack-preset-graph passes 1/1 with local prerecorded "
            "guitar and zero callback allocations in its graph transition checks. "
            "This is not claimed as a v2-specific live JACK endpoint test."
        ),
        "docs_and_repository": (
            "make -s test-docs research-verify passes (325 source requirements, "
            "354 tracked rows, 445 completed checkpoints, 19 queued items); JSON "
            "and git diff --check pass. The implementation commit is verified on "
            "upstream main at zero ahead/behind."
        ),
    },
    "remaining": [
        "Windows/Linux WAV-to-preset authoring controls and Android app-side FIR integration are not implemented.",
        "Browser custom-FIR import is session-only; browser scene and portable share schemas omit native FIR v2 data.",
        "Frequency-dependent and fractional-sample phase alignment, physical endpoint playback, and human listening remain open.",
        "Bass mode/rack-order and independent source-backed effect queues remain separate work.",
    ],
    "qualification": (
        "The version number is the ThreeBandDrive stage effect version, not a bump "
        "to the outer native preset schema. Stored tap coefficients are Float32; "
        "the source sample rate is required to match the prepared graph exactly. "
        "No new DSP algorithm or callback work is introduced by persistence."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    for ref in ("FETCH_HEAD", "origin/main"):
        if git("rev-parse", ref) != head:
            raise ValueError("fetch and synchronize main with origin/main first")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def unique_roadmap(records: list[dict[str, object]]) -> dict[str, object]:
    matches = [record for record in records if record.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source roadmap")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    records = source.get("completed_checkpoints")
    active = source.get("active_goal_checkpoints")
    queue = source.get("next_research")
    current = source.get("current_checkpoint")
    latest = source.get("latest_audit")
    continuation = source.get("continuation_cursor")
    capability = source.get("capability_audit_cursor")
    if (not isinstance(records, list) or not isinstance(active, list) or
            not isinstance(queue, list) or
            not isinstance(current, dict) or not isinstance(latest, dict) or
            not isinstance(continuation, dict) or not isinstance(capability, dict)):
        raise ValueError("research checkpoint ledger shape changed")
    if len(queue) != 19:
        raise ValueError("the 19-item research queue changed")

    if latest.get("name") == NAME:
        verify_state(source)
        return copy.deepcopy(source)
    if current.get("name") != PREVIOUS_NAME or latest.get("name") != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed; reconcile before recording")
    if any(record.get("name") == NAME for record in records + active):
        raise ValueError("native FIR preset checkpoint already exists away from the head")

    result = copy.deepcopy(source)
    roadmap = unique_roadmap(result["completed_checkpoints"])
    remaining = roadmap.get("remaining")
    verification = roadmap.get("verification")
    roadmap_status = roadmap.get("status")
    if (not isinstance(remaining, list) or
            not all(isinstance(item, str) for item in remaining) or
            not isinstance(verification, dict) or not isinstance(roadmap_status, str)):
        raise ValueError("ToneGrid roadmap shape changed")
    previous_items = [item for item in remaining if item == ROADMAP_REMAINING_PREVIOUS]
    if len(previous_items) != 1:
        if ROADMAP_REMAINING_CURRENT not in remaining:
            raise ValueError("expected ThreeBandDrive roadmap status is missing")
    else:
        remaining[remaining.index(ROADMAP_REMAINING_PREVIOUS)] = ROADMAP_REMAINING_CURRENT
    verification["three_band_drive_native_fir_preset_v2"] = STATUS
    if STATUS not in roadmap_status:
        roadmap["status"] = roadmap_status.rstrip() + " " + STATUS

    record = copy.deepcopy(RECORD)
    result["previous_checkpoint"] = copy.deepcopy(current)
    result["previous_checkpoint_commit"] = IMPLEMENTATION_COMMIT
    result["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": record["category"],
        "status": STATUS,
    }
    result["latest_audit"] = copy.deepcopy(record)
    result["completed_checkpoints"].insert(0, copy.deepcopy(record))
    result["active_goal_checkpoints"].insert(0, copy.deepcopy(record))
    result["continuation_cursor"]["next_feature"] = CONTINUATION_NEXT_FEATURE
    result["updated"] = DATE
    return result


def verify_state(state: dict[str, object]) -> None:
    records = state.get("completed_checkpoints")
    active = state.get("active_goal_checkpoints")
    if (not isinstance(records, list) or not records or records[0] != RECORD or
            not isinstance(active, list) or not active or active[0] != RECORD):
        raise ValueError("native FIR preset checkpoint is missing from ledger heads")
    if state.get("latest_audit") != RECORD:
        raise ValueError("latest_audit does not match native FIR preset v2")
    current = state.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") != NAME:
        raise ValueError("current_checkpoint does not point to native FIR preset v2")
    if (state.get("previous_checkpoint_commit") != IMPLEMENTATION_COMMIT or
            state.get("previous_checkpoint", {}).get("name") != PREVIOUS_NAME):
        raise ValueError("previous browser FIR checkpoint was not preserved")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    roadmap = unique_roadmap(records)
    if ROADMAP_REMAINING_CURRENT not in roadmap.get("remaining", []):
        raise ValueError("ToneGrid roadmap did not record native FIR persistence")
    if (roadmap.get("verification", {}).get("three_band_drive_native_fir_preset_v2")
            != STATUS):
        raise ValueError("ToneGrid roadmap verification is missing native FIR v2")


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
    action = parser.parse_args().action
    require_published()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if action == "verify":
        if state != updated:
            raise ValueError("native ThreeBandDrive FIR preset v2 is not fully recorded")
        verify_state(state)
        print(f"Verified {NAME}; completed={len(state['completed_checkpoints'])}, queue=19.")
    elif updated == state:
        print(f"{NAME} is already applied.")
    elif action == "plan":
        print(f"will record {NAME} for {IMPLEMENTATION_COMMIT}")
        print(
            f"completed checkpoints: {len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}"
        )
        print("the 19-item research queue and independent capability cursor are preserved")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded {NAME} for {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
