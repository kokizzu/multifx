#!/usr/bin/env python3
"""Record the published ThreeBandDrive FIR phase-alignment evaluation."""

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
NAME = "ThreeBandDrive FIR phase-alignment limits evaluation"
PREVIOUS_NAME = "ThreeBandDrive browser FIR WAV-to-preset authoring"
PREVIOUS_COMMIT = "68b0406cce0231cd08b881ab548c7d2ed9ee29c8"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
ROADMAP_REMAINING_BEFORE = (
    "ThreeBandDrive's 23 ordinary base controls persist through native preset v1 "
    "and browser scene v18. Native stage effect version 2 persists up to 512 "
    "rate-bound Float32 FIR taps and scene-level enable/disable. Browser "
    "schema-v11 preset copies and portable preset shares preserve this FIR after "
    "explicit local WAV attachment and saving; browser scene shares remain a "
    "separate format. Android app integration, frequency-dependent and "
    "fractional-sample phase alignment, Bass mode, and Bass Rack macros remain "
    "open; no ToneGrid code/assets or DSP/sound parity is claimed."
)
ROADMAP_REMAINING_AFTER = (
    "ThreeBandDrive custom-FIR alignment is a rounded integer group-delay "
    "estimate at 180 Hz, not full-band phase correction. Synthetic native tests "
    "quantify frequency-varying delay for an asymmetric four-tap FIR and the "
    "half-sample rounding error of a symmetric four-tap FIR; no DSP correction "
    "was added without a declared passband/error bound and real-IR validation. "
    "Preserve this limit and keep physical playback/listening manual. Browser "
    "schema-v11 preset copies and portable shares retain explicitly attached "
    "FIR state. Android app integration, Bass mode, and Bass Rack macros remain "
    "open; no ToneGrid code/assets or DSP/sound parity is claimed."
)
NEXT_FEATURE = (
    "The ThreeBandDrive FIR alignment evaluation is complete: retain the 180 Hz "
    "rounded-reference qualification and do not claim full-band or "
    "fractional-sample correction. Continue the remaining eligible "
    "source-backed ToneGrid comparisons/gaps and Android app-side work only "
    "when a real app project and toolchain exist. Keep physical playback, "
    "human listening, and device timing as manual checks; preserve independent "
    "device and source-research cursors."
)


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published(commit: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("audit commit must be a full lowercase SHA-1")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if any(git("rev-parse", ref) != head for ref in ("FETCH_HEAD", "origin/main")):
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
        "category": "ThreeBandDrive FIR phase alignment / frequency response",
        "source_revision": {
            "reference_alignment_implementation": "ab20a28d7f48958d993b1126ee99cd38b74a8d29",
            "browser_FIR_authoring": PREVIOUS_COMMIT,
            "evaluation_commit": commit,
        },
        "feature": (
            "Measure the frequency-dependent phase and fractional-sample limits "
            "of the current 180 Hz reference-delay alignment before making any "
            "full-band alignment claim."
        ),
        "documented_controls": (
            "The current native FIR estimator computes group delay at the fixed "
            "180 Hz reference and rounds to an integer frame. A synthetic "
            "asymmetric four-tap response has 0.799649 samples at 180 Hz and "
            "0.473325 at 5 kHz; after the one-frame reference delay, residual "
            "phase is 0.270158 degrees and 11.300078 degrees. A synthetic "
            "symmetric four-tap response has a 1.5-sample constant delay, rounds "
            "to two frames, and leaves 18.75 degrees at 5 kHz. These fixtures are "
            "not measurements of a user's IR. No general correction is added."
        ),
        "verification": {
            "native": (
                "make -s test-three-band-drive passes the new "
                "test_custom_cabinet_ir_reference_alignment_is_not_full_band "
                "regression and the existing ThreeBandDrive suite (CTest 1/1). "
                "The test computes double-precision FIR phase/group delay from "
                "the tap response and verifies the current integer latency result."
            ),
            "documentation": (
                "make -s test-docs passes with 325 source requirements and 354 "
                "tracked rows. README, PROJECT_REQUIREMENTS.md, and "
                "LATENCY_AND_QUALITY.md preserve the 180 Hz-only qualification "
                "and distinguish synthetic numerical examples from user IRs and "
                "manual listening."
            ),
            "performance_and_audio_path": (
                "This audit changes tests and documentation only; realtime DSP "
                "state, coefficient count, callback work, and latency are unchanged. "
                "No new CPU or memory benchmark is applicable. Actual cabinet-IR "
                "response and physical playback remain unmeasured."
            ),
            "repository": (
                f"Evaluation commit {commit} is published on upstream main. "
                "JSON, research, and whitespace checks pass; the independent "
                "19-item research queue is preserved."
            ),
        },
        "remaining": [
            "Do not claim full-band correction for arbitrary FIRs; there is no declared passband or phase-error target for a correction filter.",
            "Actual user IR measurements, physical playback, and human listening remain manual; synthetic fixtures do not predict them.",
            "Android app integration and the remaining exact-source-supported ToneGrid gaps remain tracked independently.",
        ],
        "qualification": (
            "The test confirms a mathematical limitation of the current rounded "
            "180 Hz reference alignment, not a measured audible defect. No "
            "fractional-delay or frequency-dependent phase-correction algorithm "
            "was added. Real-IR/physical results are unknown; no vendor DSP or "
            "sound-parity claim is made."
        ),
        "implementation_commit": commit,
        "status": (
            f"Evaluation published in {commit}. Current alignment remains "
            "rounded integer group delay at 180 Hz; full-band and fractional-"
            "sample correction are not implemented or claimed."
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
        raise ValueError("previous browser authoring checkpoint changed; reconcile first")
    if any(item.get("name") == NAME for item in records + active):
        raise ValueError("phase-alignment audit already exists away from ledger head")

    result = copy.deepcopy(source)
    roadmap = unique_roadmap(result["completed_checkpoints"])
    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list) or not all(isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining items changed shape")
    matches = [item for item in remaining if item == ROADMAP_REMAINING_BEFORE]
    if len(matches) != 1:
        raise ValueError("expected exactly one pre-evaluation roadmap item")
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
        raise ValueError("phase-alignment audit is missing from ledger heads")
    if state.get("latest_audit") != record:
        raise ValueError("latest_audit does not match phase-alignment audit")
    current = state.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") != NAME:
        raise ValueError("current_checkpoint does not point to phase-alignment audit")
    if state.get("previous_checkpoint_commit") != PREVIOUS_COMMIT:
        raise ValueError("previous browser authoring checkpoint was not preserved")
    previous = state.get("previous_checkpoint")
    if not isinstance(previous, dict) or previous.get("name") != PREVIOUS_NAME:
        raise ValueError("previous browser authoring record was not preserved")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    roadmap = unique_roadmap(records)
    if ROADMAP_REMAINING_AFTER not in roadmap.get("remaining", []):
        raise ValueError("ToneGrid roadmap did not record the alignment evaluation")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor did not advance beyond phase evaluation")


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
    parser.add_argument("--audit-commit", required=True)
    arguments = parser.parse_args()
    require_published(arguments.audit_commit)
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state, arguments.audit_commit)
    if arguments.action == "verify":
        if state != updated:
            raise ValueError("phase-alignment audit is not fully recorded")
        verify_state(state, arguments.audit_commit)
        print(f"Verified {NAME}; completed={len(state['completed_checkpoints'])}, queue=19.")
    elif updated == state:
        print(f"{NAME} is already applied.")
    elif arguments.action == "plan":
        print(f"will record {NAME} for {arguments.audit_commit}")
        print(
            f"completed checkpoints: {len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}"
        )
        print("the independent 19-item research queue is preserved")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded {NAME} for {arguments.audit_commit}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
