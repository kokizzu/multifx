#!/usr/bin/env python3
"""Record the passing Plex bypass browser regression revalidation."""

from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CHECKPOINT_NAME = (
    "Fractal FM9-family Plex Delay time-LFO — project-authored Delay mapping"
)
CHECKPOINT_DATE = "2026-12-11"
FAILURE = (
    "The combined Plex Detune browser target still fails its separate MUTE FX IN "
    "dry-path Mix scaling assertion; cause is undetermined."
)
BROWSER_EVIDENCE = (
    "After browser-test commit 6fe94e79e2b009c225cbd69c4cf89eb2b1efabb3, "
    "make -s web-test-fractal-plex-detune passes the full 167/167 CTests, 13 "
    "fixture checks, 6 descriptor checks, and HeadlessChrome 151 Play for Plex "
    "Delay ID 76. The dry-Mix assertion now compares RMS levels across separate "
    "Play captures, avoiding sample-index sensitivity to capture alignment, and "
    "requires 50% Mix RMS to be within 2% of half the 0% Mix RMS. Captured full/"
    "50%-Mix RMS is 0.0588512184/0.0296016502, relative level error 0.0059825791. "
    "The MUTE FX IN tail peak is 0.0394417942; early/late RMS is "
    "0.0071143123/0.0001861604. The combined capture also verifies free-rate and "
    "quarter-note/120-BPM LFO output differences of 0.0003531082 and 0.0004110054 "
    "RMS and active WASM effect memory of 1,312,392 B. Native tests continue to "
    "check the exact Mix law."
)
STATUS = (
    "Feature commit ae3e79dba9340a906e38595bfcfb5f2a98ae2073 and browser-test "
    "commit 6fe94e79e2b009c225cbd69c4cf89eb2b1efabb3 are verified on "
    "origin/main at zero ahead/behind. Native, CLI, browser/WASM, Windows, and "
    "desktop performance checks pass; human/device checks remain."
)


def published_head() -> str:
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    upstream = subprocess.run(
        ["git", "rev-parse", "origin/main"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    if head != upstream:
        raise ValueError("HEAD must equal freshly fetched origin/main before applying the published revalidation")
    return head


def update_checkpoint(record: dict, head: str) -> None:
    if record.get("name") != CHECKPOINT_NAME or record.get("date") != CHECKPOINT_DATE:
        return
    verification = record.setdefault("verification", {})
    if not isinstance(verification, dict):
        raise ValueError("checkpoint verification must remain an object")
    verification["browser_bypass"] = BROWSER_EVIDENCE
    record["remaining"] = [
        item for item in record.get("remaining", []) if item != FAILURE
    ]
    record["status"] = STATUS + f" Revalidation recorded at published HEAD {head}."


def updated_state(state: dict, head: str) -> dict:
    result = copy.deepcopy(state)
    audit = result.get("latest_audit")
    if not isinstance(audit, dict) or audit.get("name") != CHECKPOINT_NAME:
        raise ValueError("latest_audit is no longer the expected Plex Delay checkpoint")

    matches = 0
    update_checkpoint(audit, head)
    matches += 1
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = result.get(key)
        if not isinstance(records, list):
            raise ValueError(f"{key} must remain a list")
        found = False
        for record in records:
            if (isinstance(record, dict) and record.get("name") == CHECKPOINT_NAME
                    and record.get("date") == CHECKPOINT_DATE):
                update_checkpoint(record, head)
                found = True
                matches += 1
        if not found:
            raise ValueError(f"{key} does not contain the current Plex Delay checkpoint")

    current = result.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") != CHECKPOINT_NAME:
        raise ValueError("current_checkpoint is no longer the expected Plex Delay checkpoint")
    current["status"] = STATUS + f" Revalidation recorded at published HEAD {head}."
    result["updated"] = CHECKPOINT_DATE
    if matches < 3:
        raise ValueError("expected latest, completed, and active checkpoint copies")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "apply":
        head = published_head()
    else:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()
    result = updated_state(state, head)
    print(f"Checkpoint: {CHECKPOINT_NAME}")
    print(f"Revalidation commit: 6fe94e79e2b009c225cbd69c4cf89eb2b1efabb3")
    print(f"Recorded HEAD: {head}")
    print("Removed the resolved browser failure and retained all other qualifications and queues.")
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(result, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)
    print("Updated the latest, completed, active, and current checkpoint copies.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
