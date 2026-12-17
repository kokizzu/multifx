#!/usr/bin/env python3
"""Record the published ToneGrid browser diagnostics implementation."""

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
DATE = "2026-12-17"
NAME = "ToneGrid local diagnostic export — reviewed browser JSON"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
SOURCE_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
IMPLEMENTATION_COMMIT = "177ad56d4a967907e57622944c71ebf4b3da0a5d"
CURRENT_CHECKPOINT = "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
ORIGINAL_REMAINING = (
    "Implement previewable local diagnostics with explicit inclusion choices, secret/private-path "
    "redaction, and recordings/model bytes excluded by default."
)
UPDATED_REMAINING = (
    "Extend the published local browser diagnostic export with validated native preset-document "
    "attachment and host-specific Windows/Android/Linux paths where those app runtimes exist; "
    "preserve local consent/redaction and keep recordings and model bytes excluded."
)
STATUS = (
    "The browser has a user-reviewed local diagnostic JSON preview/export in "
    f"{IMPLEMENTATION_COMMIT}. Optional coarse browser/audio-runtime and current effect controls "
    "are off by default; path/credential redaction, bounded controls/report size, and no network, "
    "device-access, or DSP-callback work are tested. Native preset attachment and host-specific "
    "Windows/Android/Linux paths remain open."
)
SOURCE_URLS = [
    f"{SOURCE_BASE}/Source/DiagnosticReport.h",
    f"{SOURCE_BASE}/Source/DiagnosticView.h",
]

VERIFICATION = {
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "browser_test": (
        "make -s web-test-diagnostics passes in HeadlessChrome. It verifies the production-page "
        "mount, default-off choices, accessible labels/status, explicit preview invalidation, "
        "credential and POSIX/Windows/relative-path/email redaction, sensitive field exclusions, "
        "128-control and 64 KiB limits, exact preview-to-download bytes, no AudioContext, no "
        "network requests, and no device-permission requests."
    ),
    "measurements": {
        "fixture_report_bytes": 4572,
        "max_report_bytes": 65536,
        "max_effect_controls": 128,
        "included_controls_in_capped_test": 128,
        "capped_preview_ms": 1.175,
        "dsp_callback_load_percent": 0,
        "network_requests": 0,
        "audio_device_requests": 0,
    },
    "privacy_scope": (
        "No report is generated until the user asks for a preview; Download stays disabled until "
        "that review and is invalidated by option/effect changes. Raw user-agent, device IDs, file "
        "and text fields, file names, calibration, recording data, model bytes, path/credential "
        "fields, and network upload are excluded. The downloaded JSON is created locally with a "
        "generic filename."
    ),
    "documentation": (
        "GOAL.md, IMPLEMENTATION_CHECKLIST.md, and README.md record that this is the browser slice; "
        "the broader DAT-06 requirement remains partial until native preset attachment and "
        "host-specific paths are implemented. make -s test-docs verifies 326 source requirements "
        "and 354 tracked rows."
    ),
    "license_boundary": (
        "ToneGrid application code is AGPL-3.0-only. No ToneGrid code, branding, report template, "
        "recipient address, or asset was copied; the browser export is independently authored and "
        "local-only."
    ),
}

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Application workflow / local diagnostics",
    "feature": (
        "Implement a user-reviewed local diagnostic JSON workflow for the browser app, mapped to "
        "ToneGrid's pinned diagnostic report/view modules without copying their implementation or "
        "email flow."
    ),
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "verification": VERIFICATION,
    "remaining": [UPDATED_REMAINING],
    "qualification": (
        "This completes the reviewed local browser export slice only. It does not claim native "
        "preset-document attachment or native Windows/Android/Linux host integration; the broader "
        "DAT-06 and ToneGrid app-workflow goals remain partial."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def state_records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def validate_independent_state(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = state.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before applying")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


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


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in state_records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source adoption roadmap")
    return matches[0]


def existing_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in state_records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid local-diagnostics records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing ToneGrid local-diagnostics record differs")
    return matches[0]


def append_exact(value: str, addition: str) -> str:
    if value.endswith(addition):
        return value
    if addition in value:
        raise ValueError("partial local-diagnostics status note found")
    return value.rstrip() + " " + addition


def update_remaining(items: list[object]) -> list[str]:
    if any(not isinstance(item, str) for item in items):
        raise ValueError("ToneGrid roadmap remaining work must remain a string list")
    values = list(items)
    old_count = values.count(ORIGINAL_REMAINING)
    new_count = values.count(UPDATED_REMAINING)
    if old_count == 1 and new_count == 0:
        values[values.index(ORIGINAL_REMAINING)] = UPDATED_REMAINING
    elif old_count == 0 and new_count == 1:
        pass
    else:
        raise ValueError("expected one diagnostics work item or its exact updated form")
    return values


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    previous_record = existing_record(source)
    result = copy.deepcopy(source)
    target = roadmap(result)

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    prior = verification.get("local_diagnostic_export_browser")
    if prior is not None and prior != STATUS:
        raise ValueError("existing local diagnostics verification differs")
    verification["local_diagnostic_export_browser"] = STATUS

    remaining = target.get("remaining")
    if not isinstance(remaining, list):
        raise ValueError("ToneGrid roadmap remaining work must remain a list")
    target["remaining"] = update_remaining(remaining)
    target_status = target.get("status")
    if not isinstance(target_status, str):
        raise ValueError("ToneGrid roadmap status must remain a string")
    target["status"] = append_exact(target_status, STATUS)

    if previous_record is None:
        state_records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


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

    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if args.action == "verify":
        if build_updated_state(state) != state:
            raise ValueError("local diagnostics checkpoint is not fully recorded")
        print(
            f"Verified browser diagnostics checkpoint; completed={len(state_records(state))}, "
            f"queue={len(state['next_research'])}, independent cursors preserved."
        )
        return 0

    updated = build_updated_state(state)
    if updated == state:
        print("Browser diagnostics checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"will add one checkpoint ({len(state_records(state))} -> {len(state_records(updated))})")
        print("will retain a specific native-preset/host diagnostics follow-up")
        print("will preserve prior/current/latest state, both cursors, and all 19 queued items")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded browser diagnostics implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
