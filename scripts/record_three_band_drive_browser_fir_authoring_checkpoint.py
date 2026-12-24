#!/usr/bin/env python3
"""Record the published browser ThreeBandDrive FIR authoring checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-24"
NAME = "ThreeBandDrive browser FIR WAV-to-preset authoring"
PREVIOUS_NAME = "ThreeBandDrive browser FIR v2 preset and scene/share persistence"
PREVIOUS_COMMIT = "30e1317dcec8f53275c5cc29026a687fb72ae5ae"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
ROADMAP_REMAINING_BEFORE = (
    "ThreeBandDrive's 23 ordinary base controls persist through native preset v1, "
    "browser scene v17, and browser native-v10 preset/share flows. Native stage "
    "effect version 2 persists up to 512 rate-bound Float32 FIR taps and "
    "scene-level enable/disable. Windows/Linux preset-host CLIs author this "
    "state from mono 48 kHz WAV with 1–512 taps using explicit on/off and Save As. "
    "Browser schema-v11 preset and portable-share round-trip is published in "
    "30e1317dcec8f53275c5cc29026a687fb72ae5ae; the browser WAV importer remains "
    "session-only. Android app integration, frequency-dependent and "
    "fractional-sample phase alignment, Bass mode, and Bass Rack macros remain "
    "open; no ToneGrid code/assets or DSP/sound parity is claimed."
)
ROADMAP_REMAINING_AFTER = (
    "ThreeBandDrive's 23 ordinary base controls persist through native preset v1 "
    "and browser scene v18. Native stage effect version 2 persists up to 512 "
    "rate-bound Float32 FIR taps and scene-level enable/disable. Browser "
    "schema-v11 preset copies and portable preset shares preserve this FIR after "
    "explicit local WAV attachment and saving; browser scene shares remain a "
    "separate format. Android app integration, frequency-dependent and "
    "fractional-sample phase alignment, Bass mode, and Bass Rack macros remain "
    "open; no ToneGrid code/assets or DSP/sound parity is claimed."
)
NEXT_FEATURE = (
    "Browser local WAV attachment, preset-copy save, and portable preset-share "
    "round-trip are published. Next evaluate frequency-dependent and "
    "fractional-sample phase alignment before making a full-band alignment "
    "claim; preserve the 180 Hz reference qualification and keep physical "
    "playback/listening manual. Then continue the remaining eligible "
    "source-backed ToneGrid gaps and Android app integration when an app project "
    "and toolchain exist. Preserve independent device and source-research cursors."
)


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published(commit: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    for ref in ("FETCH_HEAD", "origin/main"):
        if git("rev-parse", ref) != head:
            raise ValueError("fetch and synchronize main with origin/main first")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def unique_roadmap(records: list[dict[str, object]]) -> dict[str, object]:
    matches = [record for record in records if record.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source roadmap")
    return matches[0]


def checkpoint_record(commit: str) -> dict[str, object]:
    return {
        "name": NAME,
        "date": DATE,
        "category": "ThreeBandDrive browser preset authoring",
        "source_revision": {
            "previous_browser_preset_checkpoint": PREVIOUS_COMMIT,
            "preset_format": "browser-supported native preset schema v11",
            "stage_format": "ThreeBandDrive effect version 2",
            "implementation_commit": commit,
        },
        "feature": (
            "Attach a locally imported exact-rate WAV FIR to one supported loaded "
            "ThreeBandDrive v2 stage, save it as a new browser-local preset copy, "
            "and round-trip that copy through the existing portable preset-share API."
        ),
        "documented_controls": (
            "The file picker remains session-only. Attach is enabled only after a "
            "validated local WAV is staged and the loaded schema-v11 preset has "
            "exactly one ThreeBandDrive effect-v2 stage. The existing 1 MiB, "
            "1–512 finite-tap, and exact AudioContext-rate bounds apply. Attach "
            "updates a cloned edit; it does not mutate the loaded source or active "
            "Worklet. Clear removes the unsaved attachment and restores the source "
            "stage's stored taps, base bypass, and scene override. The existing "
            "local library Save action creates a copy; portable preset shares "
            "preserve the saved FIR state."
        ),
        "verification": {
            "browser_wasm": (
                "make -s web-test-three-band-drive-cabinet-ir passes the focused "
                "native CTest (1/1), fresh Emscripten build, and HeadlessChrome 151 "
                "production-page path on local prerecorded Guitar-TECHS DI. It "
                "checks no attach before WAV import, exact-rate 512-tap attachment, "
                "source immutability, unchanged active playback, Clear rollback to "
                "different stored taps/base bypass/scene state, re-import, save to "
                "the local library, reopen and delete the copy, and portable-share "
                "round-trip."
            ),
            "preset_helpers": (
                "make -s web-test-preset-edit-snapshot web-test-preset-share "
                "web-test-preset-library passes: 19/19 snapshot tests, schema v2–v11 "
                "portable-share checks, and IndexedDB reload/save/open/delete "
                "coverage. The browser preset-share test creates no AudioContext, "
                "network request, or device request."
            ),
            "performance_and_audio_path": (
                "The saved FIR is capped at 512 Float32 taps (2,048 B coefficient "
                "payload before document overhead). Effect-state measurements are "
                "8,420 B without and 8,636 B with the test FIR; these are not total "
                "browser/WASM heap measurements. Attachment/save/share add 0% "
                "callback DSP and 0 fixed playback frames. Browser callback CPU is "
                "unmeasured at 0 ms timer resolution."
            ),
            "documentation_and_repository": (
                "make -s test-docs passes with 325 source requirements and 354 "
                "tracked rows; JSON and git diff checks pass. Implementation commit "
                f"{commit} is published on upstream main. The independent "
                "19-item research queue is preserved."
            ),
        },
        "remaining": [
            "Frequency-dependent/fractional-sample phase alignment remains unimplemented; the existing integer alignment reference is 180 Hz.",
            "Android has no app/Gradle UI project for app-side FIR import or saved-state integration.",
            "Physical endpoint playback and human listening remain manual checks.",
        ],
        "qualification": (
            "Import remains session-only until explicit attachment and local-copy "
            "save. The browser scene-share format is separate and does not carry "
            "this FIR. This adds no realtime DSP algorithm; it does not provide "
            "active-chain FIR replacement or full-band/fractional phase correction. "
            "No ToneGrid DSP or sound-parity claim is made."
        ),
        "implementation_commit": commit,
        "status": (
            f"Published in {commit} and verified on upstream main. Browser "
            "HeadlessChrome tests cover local WAV attachment, immutable loaded "
            "source, unchanged active playback, Clear rollback, local-copy "
            "save/reopen/delete, and portable preset-share round-trip."
        ),
    }


def build_updated_state(source: dict[str, object], commit: str) -> dict[str, object]:
    records = source.get("completed_checkpoints")
    active = source.get("active_goal_checkpoints")
    queue = source.get("next_research")
    current = source.get("current_checkpoint")
    latest = source.get("latest_audit")
    continuation = source.get("continuation_cursor")
    if (not isinstance(records, list) or not isinstance(active, list) or
            not isinstance(queue, list) or not isinstance(current, dict) or
            not isinstance(latest, dict) or not isinstance(continuation, dict)):
        raise ValueError("research checkpoint ledger shape changed")
    if len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")

    record = checkpoint_record(commit)
    if latest.get("name") == NAME:
        verify_state(source, commit)
        return copy.deepcopy(source)
    if current.get("name") != PREVIOUS_NAME or latest.get("name") != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed; reconcile before recording")
    if latest.get("implementation_commit") != PREVIOUS_COMMIT:
        raise ValueError("previous browser preset checkpoint changed; reconcile first")
    if any(item.get("name") == NAME for item in records + active):
        raise ValueError("browser FIR authoring checkpoint already exists away from ledger head")

    result = copy.deepcopy(source)
    roadmap = unique_roadmap(result["completed_checkpoints"])
    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list) or not all(isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining items changed shape")
    matches = [item for item in remaining if item == ROADMAP_REMAINING_BEFORE]
    if len(matches) != 1:
        raise ValueError("expected exactly one pre-authoring roadmap item")
    remaining[remaining.index(ROADMAP_REMAINING_BEFORE)] = ROADMAP_REMAINING_AFTER

    result["previous_checkpoint"] = copy.deepcopy(current)
    result["previous_checkpoint_commit"] = PREVIOUS_COMMIT
    result["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": record["category"],
        "status": record["status"],
    }
    result["latest_audit"] = copy.deepcopy(record)
    result["completed_checkpoints"].insert(0, copy.deepcopy(record))
    result["active_goal_checkpoints"].insert(0, copy.deepcopy(record))
    result["continuation_cursor"]["next_feature"] = NEXT_FEATURE
    result["updated"] = DATE
    verify_state(result, commit)
    return result


def verify_state(state: dict[str, object], commit: str) -> None:
    record = checkpoint_record(commit)
    records = state.get("completed_checkpoints")
    active = state.get("active_goal_checkpoints")
    if (not isinstance(records, list) or not records or records[0] != record or
            not isinstance(active, list) or not active or active[0] != record):
        raise ValueError("browser FIR authoring checkpoint is missing from ledger heads")
    if state.get("latest_audit") != record:
        raise ValueError("latest_audit does not match browser FIR authoring checkpoint")
    current = state.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") != NAME:
        raise ValueError("current_checkpoint does not point to browser FIR authoring")
    if state.get("previous_checkpoint_commit") != PREVIOUS_COMMIT:
        raise ValueError("previous browser FIR preset checkpoint was not preserved")
    previous = state.get("previous_checkpoint")
    if not isinstance(previous, dict) or previous.get("name") != PREVIOUS_NAME:
        raise ValueError("previous browser FIR preset checkpoint record was not preserved")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    roadmap = unique_roadmap(records)
    if ROADMAP_REMAINING_AFTER not in roadmap.get("remaining", []):
        raise ValueError("ToneGrid roadmap did not record browser FIR authoring")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor does not point to next alignment work")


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
    parser.add_argument("--implementation-commit", required=True)
    arguments = parser.parse_args()
    require_published(arguments.implementation_commit)
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state, arguments.implementation_commit)
    if arguments.action == "verify":
        if state != updated:
            raise ValueError("browser FIR authoring checkpoint is not fully recorded")
        verify_state(state, arguments.implementation_commit)
        print(f"Verified {NAME}; completed={len(state['completed_checkpoints'])}, queue=19.")
    elif updated == state:
        print(f"{NAME} is already applied.")
    elif arguments.action == "plan":
        print(f"will record {NAME} for {arguments.implementation_commit}")
        print(
            f"completed checkpoints: {len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}"
        )
        print("the independent 19-item research queue is preserved")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded {NAME} for {arguments.implementation_commit}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
