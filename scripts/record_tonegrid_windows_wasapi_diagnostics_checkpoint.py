#!/usr/bin/env python3
"""Record the validated Windows WASAPI diagnostics checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import subprocess
import sys

from record_tonegrid_diagnostics_checkpoint import (
    CURRENT_CHECKPOINT,
    ROADMAP_NAME,
    SOURCE_REVISION,
    SOURCE_TREE,
)
from record_tonegrid_linux_jack_diagnostics import (
    NEW_REMAINING as OLD_REMAINING,
)
from record_tonegrid_preset_diagnostic_checkpoint import (
    append_exact,
    records,
    validate_independent_state,
    write_atomic,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-17"
NAME = "ToneGrid Windows WASAPI local diagnostics"
IMPLEMENTATION_COMMIT = "50768baf55a75b067fc40cbaf1334823df82f935"
NEW_REMAINING = (
    "Android app integration remains open because Multifx has no Android app, "
    "SDK/NDK configuration, or device UI. Linux JACK and Windows WASAPI "
    "diagnostics are automated-tested but not exercised on live hardware/server "
    "routes. Preserve local consent/redaction and exclude recordings and model bytes."
)
ROADMAP_STATUS = (
    "Windows WASAPI local diagnostics are published in "
    f"{IMPLEMENTATION_COMMIT}. The user-triggered F12 snapshot emits bounded "
    "numeric/status JSON from the host control loop, samples only existing "
    "runtime fields and atomic capture counters, and omits endpoint/device names "
    "and IDs, effect/preset identifiers, and paths. Its report is capped at 512 "
    "bytes; formatting allocates only on the control thread and adds no audio "
    "callback work, state, or audio buffers. The portable formatter tests pass "
    "2/2 and the MinGW Windows live host cross-build passes. Physical Windows "
    "endpoint use remains manual. Linux JACK live-server use is also unverified."
)
PROJECT_NOTE = (
    "Windows WASAPI local diagnostics are available from the live host through "
    "an explicit F12 keypress. The versioned JSON snapshot is capped at 512 "
    "bytes and includes sample rate, callback frame capacity, channel counts, "
    "atomic capture underrun/overrun counters, and running/callback-failed "
    "flags. It omits endpoint/device names and IDs, effect/preset identifiers, "
    "and paths. Formatting runs only on the host control thread, adds no audio "
    "callback work, persistent state, or audio buffers, and does not claim a "
    "per-effect CPU measurement. The formatter passes 2/2 portable tests and "
    "the live host cross-builds with MinGW; a physical Windows endpoint remains "
    "unverified."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Audio host / local diagnostics",
    "feature": (
        "Add an explicit privacy-safe diagnostics snapshot to the Windows "
        "WASAPI live host."
    ),
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}/Source/DiagnosticReport.h",
        f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}/Source/DiagnosticView.h",
        f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}/LICENSING.md",
    ],
    "verification": {
        "automated_tests": (
            "make -s test-windows-wasapi-diagnostics passes 2/2 formatter cases; "
            "make -s windows-cross-build compiles and links "
            "tabletfx_windows_live_host.exe. Native preset-graph, WASAPI effect "
            "switch, and portable WASAPI preset-graph tests also pass with zero "
            "callback allocations and no silent switch blocks."
        ),
        "report_scope": (
            "F12 is edge-triggered in the Windows host's control loop. The JSON "
            "contains only version, host label, runtime rate/frame/channel "
            "numbers, atomic capture counters, and boolean status fields. It is "
            "under 512 bytes, contains no endpoint/device names or IDs, "
            "effect/preset identifiers, or paths, and is never formatted in the "
            "audio callback. No audio buffers or persistent state are added."
        ),
        "performance": (
            "0% DSP callback load and 0 audio-buffer bytes; report formatting is "
            "performed only after explicit user input on the host control thread. "
            "No per-effect CPU claim is made."
        ),
        "manual_limitations": (
            "This Linux environment cannot exercise F12 against a physical "
            "Windows WASAPI endpoint; live counter behavior and physical audio "
            "remain manual checks."
        ),
    },
    "qualification": (
        "This is a local diagnostic snapshot, not a ToneGrid code, UI, or "
        "report-format port. ToneGrid code and third-party content were not copied."
    ),
}


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state)
               if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source adoption roadmap")
    return matches[0]


def existing_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate Windows WASAPI diagnostic checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing Windows WASAPI diagnostic checkpoint differs")
    return matches[0]


def update_remaining(items: list[object]) -> list[str]:
    if any(not isinstance(item, str) for item in items):
        raise ValueError("ToneGrid roadmap remaining work must remain string values")
    values = list(items)
    old_count = values.count(OLD_REMAINING)
    new_count = values.count(NEW_REMAINING)
    if old_count == 1 and new_count == 0:
        values[values.index(OLD_REMAINING)] = NEW_REMAINING
    elif old_count == 0 and new_count == 1:
        pass
    else:
        raise ValueError("expected one exact Windows diagnostics item or its updated form")
    return values


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    previous_record = existing_record(source)
    result = copy.deepcopy(source)
    target = roadmap(result)

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    prior = verification.get("local_diagnostic_export_windows_wasapi")
    if prior is not None and prior != ROADMAP_STATUS:
        raise ValueError("existing Windows WASAPI verification differs")
    verification["local_diagnostic_export_windows_wasapi"] = ROADMAP_STATUS

    remaining = target.get("remaining")
    if not isinstance(remaining, list):
        raise ValueError("ToneGrid roadmap remaining work must remain a list")
    target["remaining"] = update_remaining(remaining)

    for key in ("project_controls", "status"):
        value = target.get(key)
        if not isinstance(value, str):
            raise ValueError(f"ToneGrid roadmap {key} must remain a string")
        addition = PROJECT_NOTE if key == "project_controls" else ROADMAP_STATUS
        target[key] = append_exact(value, addition)

    if previous_record is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()

    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    updated = build_updated_state(state)
    if args.action == "verify":
        if updated != state:
            raise ValueError("Windows WASAPI diagnostic checkpoint is not fully recorded")
        print(
            f"Verified Windows WASAPI diagnostic checkpoint; completed={len(records(state))}, "
            f"queue={len(state['next_research'])}, independent cursors preserved."
        )
        return 0
    if updated == state:
        print("Windows WASAPI diagnostic checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"will add one checkpoint ({len(records(state))} -> {len(records(updated))})")
        print("will close only the native Windows WASAPI diagnostics gate")
        print("will preserve the Fractal cursor and all queued research items")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print("Applied the validated Windows WASAPI diagnostics research checkpoint.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError, json.JSONDecodeError) as error:
        print(f"Windows WASAPI diagnostics checkpoint rejected: {error}", file=sys.stderr)
        raise SystemExit(1)
