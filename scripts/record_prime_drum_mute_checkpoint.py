#!/usr/bin/env python3
"""Plan, apply, and verify the published Prime Drum Machine mute checkpoint."""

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
DATE = "2026-12-15"
NAME = "HeadRush Prime Drum Machine hold-to-mute — project-authored control"
EXPECTED_CURRENT = "Fractal FM9-family Filter LFO waveform families — Stereo Filter ID 96"
IMPLEMENTATION_COMMIT = "22875e8f80c272c42d1159ecb84a3ae70c54888c"

NEXT_CURSOR = {
    "task": "Flagship effects implementation and capability audit",
    "next_device": "Fender Tone Master Pro",
    "next_feature": (
        "Continue with the documented Fender gaps, prioritizing independent "
        "left/right timing and tap divisions for the existing Memory Delay; "
        "preserve linked timing as its default and do not copy Studio Delay "
        "bounds. Then continue source-backed Line 6 Stadium, Fractal, Melofty, "
        "and XRecer gaps one tested feature checkpoint at a time."
    ),
    "qualification": (
        "Prime Drum Machine Mute implementation/docs 22875e8f80c272c42d1159ecb84a3ae70c54888c "
        "are published on upstream main. The v5.0 guide and current support "
        "article support hold-to-mute; exact release/interactions and v5.2 "
        "guide-body behavior remain unverified. Preserve the independent 19-item "
        "research queue and every other cursor."
    ),
}

CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": "HeadRush Prime; accessible User Guide v5.0.0 and current support article checked 2026-12-15; installed firmware unknown.",
    "feature": "Project-authored momentary generated-voice mute on existing Drum Machine picker ID 127 / display 128 in Loop & performance; no picker row or active-model-count change.",
    "category": "Loop & performance",
    "picker_index": 127,
    "display_number": 128,
    "documented_controls": (
        "Prime User Guide v5.0.0 §4.11.2 (printed p. 45) says to hold MUTE to "
        "temporarily mute Drum Machine output; Stop is separate. The current "
        "HeadRush support article maps MIDI CC #46 to Drum Machine - Mute. The "
        "official Downloads page lists a v5.2 guide, but its relevant body was "
        "not text-verifiable here; v5.2 release notes do not establish the exact "
        "mute release edge or interactions with Count-In, Fill, or Next Pattern. "
        "Installed Prime firmware is unknown."
    ),
    "project_controls": (
        "A project-authored hold control suppresses generated drum voices while "
        "preserving guitar input and pattern progression. Browser pointer/key, "
        "pointer cancellation/lost capture, focus-loss, and assistive-click "
        "release paths are tested. Windows WASAPI live host uses hold M; Space "
        "continues to trigger Accent. The effect is disabled by default; no new "
        "picker row, effect buffer, or generator algorithm is added. No HeadRush "
        "settings, DSP, or sound parity is claimed."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Implementation/docs commit 22875e8f80c272c42d1159ecb84a3ae70c54888c "
        "is verified on upstream main at zero ahead/behind. Native, browser/WASM, "
        "Windows WASAPI, MinGW, full test suite, docs, and benchmark checks pass; "
        "physical listening/device checks and exact v5.2 behavior remain open."
    ),
    "verification": {
        "native": "make -s test-prime-drum-machine passes the focused CTest. Held mute preserves nonzero stereo guitar input exactly, then generated drum energy returns after release; non-finite input recovery remains covered.",
        "browser_wasm": "make -s web-test-prime-drum-machine passes HeadlessChrome 151 at 48 kHz with local prerecorded stereo Guitar-TECHS DI. Muted-vs-dry RMS is 0; resumed-vs-dry RMS is 0.0242131491 after a 0.213333 s hold. Browser regressions verify pointer cancellation, Space key release, focus-loss release, assistive-click release, categorized picker ID 127, disabled default, memory, and zero fixed latency.",
        "windows": "make -s test-windows-prime-drum-machine passes the WASAPI processor regression: 1,050 muted callbacks preserve stereo guitar input, drum pattern resumes after unmute, and callback allocations remain zero. The Windows live host exposes hold M; Space remains Accent.",
        "mingw": "make -s windows-cross-build passes and compiles the Windows live host and WASAPI test with the mute route. Physical Windows endpoint playback remains manual.",
        "resources": "Ryzen 9 5950X Release, 48 kHz stereo/128 frames, 2.666667 ms callback budget, 10,000 calls/profile: Drum Machine native state 49,576 B; browser active state 49,560 B and disabled state 0 B; zero processing allocations and zero deadline misses in every profile. Default whole-generator p50/p95/p99/p99.9/max is 0.195/0.198/0.260/0.479/1.928% of budget. This is not a matched muted/unmuted test and does not isolate the mute branch or Windows atomic overhead; no incremental CPU percentage is claimed.",
        "full_suite": "make -s test passes 199/199 CTests, 13 fixture-safety tests, 6 effect-descriptor checks, docs validation, and browser startup. make -s test-docs verifies 326 source requirements / 353 tracked rows; make -s research-verify, jq empty research-state.json, and git diff --check pass.",
        "picker": "make -s inspect-effect-picker reports 162 categorized rows; existing Drum Machine ID 127 remains in Loop & performance and inventory is unchanged.",
    },
    "remaining": [
        "Human listening and comparison with a physical Prime.",
        "Physical Windows endpoint playback and sustained Android/Linux/Windows device timing.",
        "Exact Prime v5.2 mute release timing and Count-In/Fill/Next Pattern interactions; installed firmware is unknown.",
        "The mute-specific incremental CPU cost is not isolated by the whole-generator benchmark.",
    ],
    "official_sources": [
        {
            "title": "HeadRush Prime User Guide v5.0.0, §4.11.2",
            "url": "https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf",
            "revision": "Printed p. 45; checked 2026-12-15. Hold MUTE to temporarily mute Drum Machine output; Stop is separate.",
        },
        {
            "title": "HeadRush Drum Machine setup and troubleshooting",
            "url": "https://support.headrushfx.com/en/support/solutions/articles/69000875010-headrush-fx-drum-machine-setup-and-troubleshooting",
            "revision": "Current official support article checked 2026-12-15; maps MIDI CC #46 to Drum Machine - Mute.",
        },
        {
            "title": "HeadRush Downloads",
            "url": "https://www.headrushfx.com/downloads.html",
            "revision": "Checked 2026-12-15; lists v5.2 guide/firmware materials. The relevant v5.2 guide body was not text-verifiable in this audit.",
        },
    ],
    "source_urls": [
        "https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf",
        "https://support.headrushfx.com/en/support/solutions/articles/69000875010-headrush-fx-drum-machine-setup-and-troubleshooting",
        "https://www.headrushfx.com/downloads.html",
    ],
    "qualification": (
        "Project-authored momentary control on the existing Drum Machine ID 127; "
        "guitar input and pattern progression continue under mute. No picker or "
        "active-model-count change. Prime v5.2 mute timing/interactions, installed "
        "firmware, physical output behavior, hardware DSP, settings, and sound "
        "parity are not established."
    ),
}


def git_value(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def upsert(records: list, record: dict) -> None:
    matches = [
        i for i, item in enumerate(records)
        if isinstance(item, dict) and item.get("name") == record["name"]
        and item.get("date") == record["date"]
    ]
    if len(matches) > 1:
        raise ValueError(f"duplicate checkpoint record: {record['name']}")
    if matches:
        records[matches[0]] = copy.deepcopy(record)
    else:
        records.append(copy.deepcopy(record))


def build_state(original: dict, implementation_commit: str) -> dict:
    if len(original.get("next_research", [])) != 19:
        raise ValueError("the independent general research queue is not the expected 19 items")
    for key in ("current_checkpoint", "latest_audit", "continuation_cursor", "capability_audit_cursor"):
        if not isinstance(original.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(original.get(key), list):
            raise ValueError(f"{key} must remain a list")

    current = original["current_checkpoint"]
    if current.get("name") == NAME:
        existing = original["latest_audit"]
        if existing.get("implementation_commit") != implementation_commit:
            raise ValueError("the recorded implementation commit differs from the verified HEAD")
        return copy.deepcopy(original)
    if current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if original["latest_audit"].get("name") != EXPECTED_CURRENT:
        raise ValueError("latest_audit does not match the current Fractal checkpoint")
    cursor = original["continuation_cursor"]
    cursor_feature = cursor.get("next_feature", "").casefold()
    if (
        cursor.get("next_device") != "HeadRush Prime"
        or "hold-to-mute" not in cursor_feature
        or "127" not in cursor_feature
    ):
        raise ValueError("continuation cursor no longer points to the audited Prime mute item")

    result = copy.deepcopy(original)
    previous = copy.deepcopy(original["latest_audit"])
    upsert(result["completed_checkpoints"], previous)
    record = copy.deepcopy(CHECKPOINT)
    record["implementation_commit"] = implementation_commit
    record["status"] = (
        f"Implementation/docs commit {implementation_commit} is published and "
        "verified on upstream main. Automated checks pass; physical listening, "
        "device playback, and exact v5.2 behavior remain open."
    )
    upsert(result["completed_checkpoints"], record)
    upsert(result["active_goal_checkpoints"], record)
    result["updated"] = DATE
    result["previous_checkpoint_commit"] = implementation_commit
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: record[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = record
    result["continuation_cursor"] = copy.deepcopy(NEXT_CURSOR)
    return result


def verify_state(state: dict) -> None:
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not identify Prime Drum Machine mute")
    latest = state.get("latest_audit", {})
    if latest.get("name") != NAME or latest.get("implementation_commit") != IMPLEMENTATION_COMMIT:
        raise ValueError("latest_audit does not identify the published implementation commit")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(
            isinstance(item, dict) and item.get("name") == NAME
            and item.get("date") == DATE
            and item.get("implementation_commit") == IMPLEMENTATION_COMMIT
            for item in state.get(key, [])
        ):
            raise ValueError(f"{key} is missing the published Prime mute checkpoint")
    if state.get("continuation_cursor") != NEXT_CURSOR:
        raise ValueError("continuation cursor was not advanced to Fender Memory Delay")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item general research queue changed")
    if not isinstance(state.get("capability_audit_cursor"), dict):
        raise ValueError("the independent capability cursor is missing")


def write_state(state: dict) -> None:
    mode = stat.S_IMODE(STATE_PATH.stat().st_mode)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as handle:
        temporary = Path(handle.name)
        json.dump(state, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(temporary, mode)
    os.replace(temporary, STATE_PATH)


def run_self_test() -> None:
    old = {
        "name": EXPECTED_CURRENT,
        "date": "2026-12-15",
        "category": "Filters & wah",
        "status": "published Fractal checkpoint",
    }
    fixture = {
        "updated": "2026-12-15",
        "current_checkpoint": copy.deepcopy(old),
        "latest_audit": {**old, "implementation_commit": "a" * 40},
        "previous_checkpoint": {"name": "older record"},
        "previous_checkpoint_commit": "b" * 40,
        "continuation_cursor": {
            "task": "Flagship effects implementation and capability audit",
            "next_device": "HeadRush Prime",
            "next_feature": "Audit and implement project-authored hold-to-mute for Drum Machine picker ID 127.",
        },
        "capability_audit_cursor": {"task": "keep this unchanged"},
        "next_research": [{"id": f"R{i:02d}"} for i in range(19)],
        "completed_checkpoints": [{"name": "older", "date": "2026-01-01"}],
        "active_goal_checkpoints": [{"name": "older active", "date": "2026-01-02"}],
    }
    source = copy.deepcopy(fixture)
    planned = build_state(fixture, IMPLEMENTATION_COMMIT)
    if fixture != source:
        raise AssertionError("planning mutated the input state")
    if planned["next_research"] != source["next_research"]:
        raise AssertionError("planning changed the independent general research queue")
    if planned["capability_audit_cursor"] != source["capability_audit_cursor"]:
        raise AssertionError("planning changed the independent capability cursor")
    if planned["previous_checkpoint"] != source["latest_audit"]:
        raise AssertionError("planning did not preserve the previous published audit")
    verify_state(planned)
    if build_state(planned, IMPLEMENTATION_COMMIT) != planned:
        raise AssertionError("reapplying the same published checkpoint is not idempotent")
    print("Prime Drum Machine mute checkpoint tests passed; cursors and queues are preserved.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify", "test"))
    mode = parser.parse_args().mode
    if mode == "test":
        run_self_test()
        return 0

    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "verify":
        verify_state(state)
        print(f"Verified Prime Drum Machine mute checkpoint in {STATE_PATH}")
        return 0

    if state.get("current_checkpoint", {}).get("name") == NAME:
        verify_state(state)
        print(f"Checkpoint: {NAME} is already current")
        print(f"Implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"Completed checkpoints: {len(state['completed_checkpoints'])}")
        print("Independent research queue: 19 items preserved")
        print("Capability-audit cursor: preserved")
        print("Already current; research-state.json unchanged")
        return 0

    head = git_value("rev-parse", "HEAD")
    if head != IMPLEMENTATION_COMMIT:
        raise ValueError(f"expected published implementation {IMPLEMENTATION_COMMIT}; got {head}")
    planned = build_state(state, head)
    print(f"Checkpoint: {NAME} at picker ID 127 / display 128")
    print(f"Implementation commit: {head}")
    print(f"Completed checkpoints after apply: {len(planned['completed_checkpoints'])}")
    print(f"Active-goal checkpoints after apply: {len(planned['active_goal_checkpoints'])}")
    print("Independent research queue: 19 items preserved")
    print("Capability-audit cursor: preserved")
    print(f"Next feature: {NEXT_CURSOR['next_device']} — independent Memory Delay L/R timing and tap divisions")
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0

    if git_value("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("research-state apply is restricted to the verified main branch")
    if git_value("rev-parse", "origin/main") != head or git_value("rev-parse", "FETCH_HEAD") != head:
        raise ValueError("fetch origin main and verify HEAD equals upstream before applying")
    status = subprocess.run(
        ["git", "status", "--porcelain", "--", "research-state.json"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()
    if status:
        raise ValueError("research-state.json has local changes; inspect before applying")
    write_state(planned)
    verify_state(json.loads(STATE_PATH.read_text(encoding="utf-8")))
    print("Applied and verified the ledger update; independent research items and other cursors are preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
