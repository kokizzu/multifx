#!/usr/bin/env python3
"""Record the validated Linux JACK preset-host diagnostics checkpoint."""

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
from record_tonegrid_preset_diagnostic_checkpoint import (
    append_exact,
    records,
    validate_independent_state,
    write_atomic,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-17"
NAME = "ToneGrid Linux JACK preset-host diagnostics"
IMPLEMENTATION_COMMIT = "1d13cb9fed585d83dc934ee127e55b03ad37f4df"
OLD_REMAINING = (
    "Add native Windows/Linux host-specific diagnostic snapshots; Android app integration "
    "remains open because Multifx has no Android app, SDK/NDK configuration, or device UI. "
    "Preserve local consent/redaction and exclude recordings and model bytes."
)
NEW_REMAINING = (
    "Add native Windows WASAPI host-specific diagnostic snapshots; Android app integration "
    "remains open because Multifx has no Android app, SDK/NDK configuration, or device UI. "
    "The Linux report command is automated-tested but not exercised against a live JACK "
    "server. Preserve local consent/redaction and exclude recordings and model bytes."
)
ROADMAP_STATUS = (
    "Linux JACK preset-host diagnostics are published in "
    f"{IMPLEMENTATION_COMMIT}. The explicit control-thread command prints bounded numeric "
    "JSON, omits client/port/preset/scene/stage names and IDs and paths, and does no audio "
    "callback work. JACK CPU load is server-wide across all JACK clients, not a per-graph "
    "measurement. Automated tests pass; live JACK-server use remains unverified. Native "
    "Windows diagnostics and Android app integration remain open."
)
PROJECT_NOTE = (
    "The Linux JACK saved-preset CLI has a local `diagnostics` command in "
    f"{IMPLEMENTATION_COMMIT}. It emits only bounded numeric/status JSON on the control "
    "thread, omitting client/port/preset/scene/stage names and IDs and paths. The report "
    "includes JACK CPU load for all server clients, not graph-only load; missing or "
    "non-finite readings are null. The formatter is capped at 512 bytes and adds no DSP "
    "callback work. A live JACK server has not been used to exercise it."
)
RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Audio host / local diagnostics",
    "feature": (
        "Add an explicit privacy-safe diagnostic summary command to the Linux JACK "
        "saved-preset host."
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
            "make -s test-linux-jack-host passes 7/7. Control tests check command parsing, "
            "the exact versioned JSON schema, the 512-byte report cap, omitted identifiers "
            "and paths, and null serialization for non-finite CPU values. Host tests include "
            "the local prerecorded-DI callback path, with zero allocations and no silent "
            "transition blocks."
        ),
        "report_scope": (
            "The command samples session counters and graph/workspace memory on the CLI "
            "control thread. It does not access audio in the report formatter. JACK's "
            "jack_cpu_load() is documented in the installed JACK API header as a running "
            "average across all server clients; it is not per-Multifx or per-effect CPU. "
            "The field is null when the weak API is unavailable or returns a non-finite value."
        ),
        "measurements": {
            "maximum_report_bytes": 512,
            "report_control_callback_load_percent": 0,
            "audio_workspace_change_bytes": 0,
            "live_jack_server_session_tested": False,
        },
        "privacy_scope": (
            "The serializer accepts numeric/status fields only. It omits JACK client/port "
            "names, preset/scene/stage names and IDs, file paths, and arbitrary text. Report "
            "output remains local stdout; it is not uploaded or written automatically."
        ),
        "qualification": (
            "Linux JACK preset mode only. This is not a reviewed file-export workflow, a "
            "Windows WASAPI report, Android app diagnostics, or a graph-only CPU estimate."
        ),
    },
    "remaining": [
        "Exercise the command with a running JACK server; add native Windows WASAPI reporting; "
        "Android diagnostics require an app UI, which this repository does not have."
    ],
    "license_boundary": (
        "ToneGrid application code is AGPL-3.0-only. The implementation is independently "
        "authored and copies no ToneGrid code, report UI/assets, or third-party content."
    ),
}


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source adoption roadmap")
    return matches[0]


def existing_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate Linux JACK diagnostic checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing Linux JACK diagnostic checkpoint differs")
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
        raise ValueError("expected one exact host-diagnostics item or its updated form")
    return values


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    previous_record = existing_record(source)
    result = copy.deepcopy(source)
    target = roadmap(result)

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    prior = verification.get("local_diagnostic_export_linux_jack")
    if prior is not None and prior != ROADMAP_STATUS:
        raise ValueError("existing Linux diagnostic verification differs")
    verification["local_diagnostic_export_linux_jack"] = ROADMAP_STATUS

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
            raise ValueError("Linux JACK diagnostic checkpoint is not fully recorded")
        print(
            f"Verified Linux JACK diagnostic checkpoint; completed={len(records(state))}, "
            f"queue={len(state['next_research'])}, independent cursors preserved."
        )
        return 0
    if updated == state:
        print("Linux JACK diagnostic checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"will add one checkpoint ({len(records(state))} -> {len(records(updated))})")
        print("will record only the Linux JACK diagnostic command and host follow-up")
        print("will preserve the Fractal checkpoint, cursors, and 19 queued research items")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print("Applied the validated Linux JACK diagnostic research checkpoint.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError, json.JSONDecodeError) as error:
        print(f"Linux JACK diagnostics checkpoint rejected: {error}", file=sys.stderr)
        raise SystemExit(1)
