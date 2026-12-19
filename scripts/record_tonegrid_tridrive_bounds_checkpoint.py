#!/usr/bin/env python3
"""Record the exact UI-safe TRI-DRIVE bounds from the unmerged source branch."""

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
DATE = "2026-12-19"
SOURCE_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_BRANCH = "a148f8d77df108d98e5be14ebc354c0a29e05820"
SOURCE_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
AUDIT_NAME = "ToneGrid feature/bassv1 TRI-COMP and TRI-DRIVE exact source audit"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
NAME = "ToneGrid feature/bassv1 TRI-DRIVE parameter bounds audit"
OLD_REMAINING = (
    "Resolve effective TRI-DRIVE parameter bounds from source runtime validation and "
    "implement useful mode/oversampling work only after measuring latency, CPU, memory, "
    "and gain/phase alignment across all bands."
)
NEXT_REMAINING = (
    "Implement project-authored TRI-DRIVE mode and oversampling work only after measuring "
    "latency, CPU, memory, and gain/phase alignment across all bands."
)
CONTROL_SUMMARY = (
    "At feature/bassv1 a148f8d77df108d98e5be14ebc354c0a29e05820, input/output are ±24 dB, "
    "blend 0..1, lowMid default 150 Hz and midHigh default 1800 Hz. Comments say crossovers "
    "60..500 / 600..6000 Hz; the UI enforces lowMid 60..min(500, 0.78*midHigh) and midHigh "
    "max(600, 1.28*lowMid)..6000. valid() accepts 40..600 / 400..7000 Hz with only "
    "midHigh>lowMid; ThreeBandSplitter then clamps lowMid to 30..min(800, 0.45*sample-rate) "
    "and midHigh to max(1.25*lowMid,300)..min(8000,0.45*sample-rate). Low LPF UI/comment "
    "80..500 Hz versus validator 60..600; High HPF UI/comment 500..5000 versus validator "
    "400..6000. Input/output and band levels are ±24 dB; Low compression and Mid/High drive "
    "are 0..10; Mid presence is ±6 dB; seven post-EQ bands are ±12 dB at "
    "80/180/400/800/1600/3000/5000 Hz. Mid UI offers Tube/Grind/Fuzz/Fizz/NAM; High UI "
    "offers Tube/Grind/Fizz/NAM although valid() accepts Fuzz. presetDefaults clamps index "
    "to 0..7."
)
SAFE_PROJECT_CONTROLS = (
    "Use the narrower visible UI bounds as project-control candidates: input/output ±24 dB; "
    "blend 0..1; Low compression and Mid/High drive 0..10; levels ±24 dB; Mid presence ±6 dB; "
    "Low LPF 80..500 Hz; High HPF 500..5000 Hz; post-EQ ±12 dB. For crossovers, enforce "
    "lowMid 60..min(500,0.78*midHigh), midHigh max(600,1.28*lowMid)..6000, plus finite and "
    "sample-rate checks. Expose only Tube/Grind/Fuzz/Fizz/NAM for Mid and Tube/Grind/Fizz/NAM "
    "for High. Keep Multifx disabled-by-default neutral passthrough; source drive=0 is not a "
    "clean bypass. These are project design bounds, not copied ToneGrid defaults or sound parity."
)
STATUS = (
    "Read exact feature/bassv1 source files at the pinned commit and live-verified main and "
    "feature branch refs. Resolved TRI-DRIVE comment, validator, runtime clamp, and UI "
    "differences; README records the exact ranges and independent project-control candidates. "
    "This is source-only research; no ToneGrid code or assets were copied, and the branch is "
    "not shipped main behavior."
)
PRECOMMIT_TEST_STATUS = (
    "Docs-only checkpoint; automated publisher regression, test-docs, research-verify, "
    "JSON parsing, and git diff --check are required before commit."
)
SOURCES = [
    f"https://github.com/gbenselum/tonegrid-source/tree/{SOURCE_BRANCH}",
    f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_BRANCH}/Source/Effects/TriDrive/TriDriveProcessor.h",
    f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_BRANCH}/Source/Effects/Pedalboard/PedalBoard.h",
    f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_BRANCH}/Source/Effects/Multiband/ThreeBandSplitter.h",
    f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_BRANCH}/Source/Modules/Play/UI/BassRackView.h",
]
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": "Unmerged ToneGrid feature/bassv1 source; current main remains a separate pinned revision.",
    "feature": "Trace TRI-DRIVE parameter comments, API validation, runtime crossover clamps, visible UI bounds, and preset-index clamping before implementing project-authored modes.",
    "category": "Source adoption / parameter bounds",
    "source_revision": {"main": SOURCE_MAIN, "feature_bassv1": SOURCE_BRANCH, "main_tree": SOURCE_TREE},
    "verified_source_controls": CONTROL_SUMMARY,
    "safe_project_control_candidates": SAFE_PROJECT_CONTROLS,
    "verification": {
        "ref_check": "Standalone git ls-remote verified main d1c6c58d9d4c36f3e6686228d0570c43df66004e and feature/bassv1 a148f8d77df108d98e5be14ebc354c0a29e05820 on 2026-12-19.",
        "source_files": "Read TriDriveProcessor.h valid()/defaults, PedalBoard.h setTriDrive() rejection, ThreeBandSplitter.h runtime clamps, and BassRackView.h control ranges/selector options at the exact feature commit.",
        "project_tests": "Passed: make -s test-tonegrid-tridrive-bounds-checkpoint (3/3), make -s test-docs (326/354), make -s research-verify (348/19), make -s test-tonegrid-source-crosswalk-checkpoint (3/3), jq empty research-state.json, and git diff --check.",
    },
    "official_sources": SOURCES,
    "remaining": [],
    "qualification": "feature/bassv1 is unmerged and is not ToneGrid main behavior. This is an exact-source range audit and an independent project-bound suggestion, not a DSP or sound-parity claim.",
    "status": STATUS,
}


def exact_record(records: list[dict[str, object]], name: str) -> dict[str, object]:
    matches = [item for item in records if item.get("name") == name]
    if len(matches) != 1:
        raise ValueError(f"expected one {name!r} record, found {len(matches)}")
    return matches[0]


def validate_state(state: dict[str, object]) -> None:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must remain a list of objects")
    if len([item for item in records if item.get("name") == NAME]) > 1:
        raise ValueError("duplicate TRI-DRIVE bounds records found")
    audit = exact_record(records, AUDIT_NAME)
    roadmap = exact_record(records, ROADMAP_NAME)
    if not isinstance(audit.get("tridrive"), dict) or not isinstance(audit.get("remaining"), list):
        raise ValueError("existing TRI-DRIVE source audit has an unexpected shape")
    if not isinstance(roadmap.get("verification"), dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    if not isinstance(state.get("next_research"), list) or len(state["next_research"]) != 19:
        raise ValueError("independent 19-item research queue changed")
    for key in ("current_checkpoint", "latest_audit", "continuation_cursor", "capability_audit_cursor"):
        if key not in state:
            raise ValueError(f"independent state field {key!r} is missing")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_state(source)
    result = copy.deepcopy(source)
    records = result["completed_checkpoints"]
    existing_matches = [item for item in records if item.get("name") == NAME]
    if existing_matches and existing_matches[0] != RECORD:
        previous_record = copy.deepcopy(RECORD)
        previous_record["verification"]["project_tests"] = PRECOMMIT_TEST_STATUS
        if existing_matches[0] != previous_record:
            raise ValueError("existing TRI-DRIVE bounds checkpoint differs")

    audit = exact_record(records, AUDIT_NAME)
    drive = audit["tridrive"]
    drive["controls"] = CONTROL_SUMMARY
    qualification = audit.get("bass_rack")
    if isinstance(qualification, dict):
        qualification["range_qualification"] = (
            "TRI-DRIVE's UI-safe parameter subset was traced separately; the remaining Bass Rack and TRI-COMP controls still need their own per-control comparison."
        )
    remaining = audit["remaining"]
    if OLD_REMAINING in remaining:
        remaining[remaining.index(OLD_REMAINING)] = NEXT_REMAINING
    elif NEXT_REMAINING not in remaining:
        raise ValueError("expected the exact unresolved bounds/mode task in the source audit")

    roadmap = exact_record(records, ROADMAP_NAME)
    verification = roadmap["verification"]
    previous = verification.get("tridrive_parameter_bounds")
    if previous is not None and previous != STATUS:
        raise ValueError("existing roadmap TRI-DRIVE bounds note differs")
    verification["tridrive_parameter_bounds"] = STATUS

    if existing_matches:
        record_index = records.index(existing_matches[0])
        records[record_index] = copy.deepcopy(RECORD)
    else:
        records.insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def require_synced_primary() -> None:
    if git("branch", "--show-current") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before applying the research ledger")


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
    require_synced_primary()
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    updated = build_updated_state(state)

    if args.action == "verify":
        if updated != state:
            raise ValueError("TRI-DRIVE bounds audit is not fully recorded")
        print(f"Verified TRI-DRIVE source bounds record; completed={len(state['completed_checkpoints'])}, queue=19.")
        return 0
    if updated == state:
        print("Already up to date; no file changed.")
        return 0
    print(f"Would update the source audit, ToneGrid roadmap verification, and completed checkpoint.")
    print(f"Source refs: main={SOURCE_MAIN}, feature/bassv1={SOURCE_BRANCH}")
    print(f"Independent research queue preserved: {len(state['next_research'])} items.")
    if args.action == "apply":
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print("Applied atomically to research-state.json.")
    else:
        print("Plan only; no file changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
