#!/usr/bin/env python3
"""Record portable asset-bearing Cabinet IR host regression results."""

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
NAME = "Cabinet IR asset-bearing portable host processing verification"
DATE = "2026-12-24"
DOCS_COMMIT = "a02600306195cbe1e9ba336b7b7794a3ef9b748c"
TESTED_SOURCE_COMMIT = "dd931560728379115c836be7e5cbe20ec4db02d6"
BASE_CHECKPOINT = "ThreeBandDrive FIR phase-alignment limits evaluation"
BASE_PREVIOUS_COMMIT = "68b0406cce0231cd08b881ab548c7d2ed9ee29c8"

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Cabinet IR host regression / callback budget and memory",
    "source_revision": {
        "tested_source_commit": TESTED_SOURCE_COMMIT,
        "windows_test": "make -s test-wasapi-preset-graph-processor",
        "linux_test": "make -s test-linux-jack-preset-graph",
        "local_input": "prerecorded Guitar-TECHS DI and generated exact-hash Cabinet IR fixture",
    },
    "feature": (
        "Verify asset-bearing Cabinet IR graph processing in portable Windows/WASAPI "
        "and Linux/JACK processor tests with prerecorded local guitar input."
    ),
    "documented_controls": (
        "No effect implementation, endpoint conversion, or default setting changed. "
        "The tests exercise bypassed, active, and (on Linux) prepared-overlap graph "
        "states at 48 kHz stereo / 128 frames. The processor tests do not open "
        "physical audio endpoints."
    ),
    "verification": {
        "windows_wasapi": (
            "make -s test-wasapi-preset-graph-processor passed CTest 1/1. Generated "
            "hash-bound IR with local prerecorded Guitar-TECHS DI: bypass "
            "p50/p95/p99/max 470/560/950/8,090 ns; active "
            "61,371/67,692/77,392/328,039 ns. p95 is 0.02100% bypassed and 2.53845% "
            "active of the 2.667 ms block budget. Known graph memory is 6,421 B "
            "bypassed, 474,070 B active, and 476,387 B prepared overlap. Zero callback "
            "allocations and deadline misses. Portable processor harness only; no "
            "physical Windows endpoint."
        ),
        "linux_jack": (
            "make -s test-linux-jack-preset-graph passed CTest 1/1. Generated hash-bound "
            "IR with local prerecorded Guitar-TECHS DI: bypass p50/p95/p99/max "
            "660/680/1,350/9,001 ns; active 51,112/60,091/72,322/240,727 ns; "
            "prepared-overlap p95/max 113,503/130,683 ns. p95 callback budget is "
            "0.02550% bypassed, 2.25341% active, and 4.25636% prepared overlap. Known "
            "graph memory is 492,264 B settled, 963,116 B prepared overlap, and "
            "492,716 B after reclaim. Zero callback allocations and deadline misses. "
            "Processor bridge only; no live JACK server or physical endpoint."
        ),
        "performance_and_audio_path": (
            "These are one-run host callback wall-time observations, scheduler-sensitive "
            "and not general CPU counters or target-device guarantees. The existing "
            "prepared graph handoff is used; this verification adds no DSP stage or "
            "endpoint conversion and does not alter algorithmic latency."
        ),
        "documentation": (
            "README.md records the measurements and qualifications. "
            "IMPLEMENTATION_CHECKLIST.md marks portable asset-bearing processor "
            "verification complete while retaining physical playback/listening, "
            "graphical picker, and Android work as open. make -s test-docs passes with "
            "325 source requirements and 354 tracked rows; git diff --check passes."
        ),
        "repository": (
            f"Documentation commit {DOCS_COMMIT} is published on upstream main. "
            "The independent general research queue remains 19 items."
        ),
    },
    "remaining": [
        "Physical Windows/WASAPI and Linux/JACK playback, listening, and device timing remain manual.",
        "Native/desktop graphical Cabinet IR picker and state flows and Android app integration remain open.",
    ],
    "qualification": (
        "Portable processor tests validate asset-bearing graph behavior and report host "
        "callback wall time; they do not establish physical endpoint playback or "
        "portable DSP CPU use. Prepared-overlap timing was measured on Linux only; the "
        "Windows test reports overlap graph memory, not overlap callback timing."
    ),
    "implementation_commit": DOCS_COMMIT,
    "status": (
        f"Portable asset-bearing Windows/WASAPI and Linux/JACK processor regressions "
        f"pass and are documented in {DOCS_COMMIT}. Both report zero callback "
        "allocations and deadline misses. This is not physical endpoint verification."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def validate_base(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = state.get(key)
        if not isinstance(value, dict) or value.get("name") != BASE_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before recording this checkpoint")
    if state.get("previous_checkpoint_commit") != BASE_PREVIOUS_COMMIT:
        raise ValueError("the expected research checkpoint base changed")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = state.get(key)
        if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
            raise ValueError(f"{key} must remain a list of checkpoint objects")
        matches = [item for item in records if item.get("name") == NAME]
        if len(matches) > 1:
            raise ValueError(f"duplicate {NAME} records found in {key}")


def build_updated_state(state: dict[str, object]) -> dict[str, object]:
    counts: list[int] = []
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = state.get(key)
        if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
            raise ValueError(f"{key} must remain a list of checkpoint objects")
        matches = [item for item in records if item.get("name") == NAME]
        if len(matches) > 1:
            raise ValueError(f"duplicate {NAME} records found in {key}")
        counts.append(len(matches))
    if any(counts):
        if counts != [1, 1]:
            raise ValueError(f"incomplete {NAME} record across checkpoint arrays")
        for key in ("completed_checkpoints", "active_goal_checkpoints"):
            record = next(item for item in state[key] if item.get("name") == NAME)
            if record != RECORD:
                raise ValueError(f"existing {NAME} record differs from the verified result")
        return copy.deepcopy(state)
    validate_base(state)

    result = copy.deepcopy(state)
    result["previous_checkpoint"] = copy.deepcopy(result["current_checkpoint"])
    result["previous_checkpoint_commit"] = "5ae414a04c3ac9543b45605761c560fa836afb88"
    result["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": RECORD["category"],
        "status": RECORD["status"],
    }
    result["latest_audit"] = copy.deepcopy(RECORD)
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        result[key].insert(0, copy.deepcopy(RECORD))
    cursor = result.get("continuation_cursor")
    if not isinstance(cursor, dict):
        raise ValueError("continuation_cursor must remain an object")
    cursor["next_feature"] = (
        "Cabinet IR asset-bearing portable Windows/WASAPI and Linux/JACK processor "
        "tests are verified; continue the next eligible source-backed effect "
        "regression and preserve the broader effects work. Keep native/desktop picker "
        "flows, Android integration, physical endpoint playback/listening, and device "
        "timing as open or manual checks; preserve independent queues."
    )
    result["updated"] = DATE
    return result


def require_published_documentation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and verify the documentation commit on upstream main")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", DOCS_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    changed = set(git("show", "--format=", "--name-only", DOCS_COMMIT).splitlines())
    if not {"README.md", "IMPLEMENTATION_CHECKLIST.md"}.issubset(changed):
        raise ValueError("published documentation commit is missing required paths")
    if any(path.startswith(".github/workflows/") for path in changed):
        raise ValueError("documentation commit unexpectedly changes a workflow")


def write_atomic(state: dict[str, object]) -> None:
    payload = json.dumps(state, ensure_ascii=False, indent=2) + "\n"
    descriptor, name = tempfile.mkstemp(prefix=".research-state.json.", suffix=".tmp", dir=ROOT)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, STATE_PATH)
        directory_fd = os.open(ROOT, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except BaseException:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_documentation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if action == "plan":
        planned = build_updated_state(state)
        print(f"Record: {NAME}")
        print(f"Documentation commit: {DOCS_COMMIT}")
        print(f"Completed checkpoints: {len(planned['completed_checkpoints'])}")
        print(f"Active goal checkpoints: {len(planned['active_goal_checkpoints'])}")
        print("Independent research queue and capability cursor are preserved.")
        return 0
    if action == "verify":
        if not any(item.get("name") == NAME for item in state["completed_checkpoints"]):
            raise ValueError("Cabinet IR portable-host checkpoint is not applied")
        if not any(item.get("name") == NAME for item in state["active_goal_checkpoints"]):
            raise ValueError("active goal checkpoint is missing")
        print("Verified portable Cabinet IR host results in research-state.json.")
        print(f"Completed checkpoints: {len(state['completed_checkpoints'])}; queued research: 19.")
        return 0
    updated = build_updated_state(state)
    if updated == state:
        print("Cabinet IR portable-host checkpoint is already applied; no state changed.")
        return 0
    write_atomic(updated)
    print("Applied portable Cabinet IR host verification checkpoint.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Cabinet IR portable-host checkpoint failed: {error}")
        raise SystemExit(1)
