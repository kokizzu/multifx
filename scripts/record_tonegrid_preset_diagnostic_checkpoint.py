#!/usr/bin/env python3
"""Record the validated browser-native preset summary diagnostics checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

from record_tonegrid_diagnostics_checkpoint import (
    CURRENT_CHECKPOINT,
    ROADMAP_NAME,
    SOURCE_REVISION,
    SOURCE_TREE,
    UPDATED_REMAINING as OLD_REMAINING,
    STATUS as OLD_BROWSER_STATUS,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-17"
NAME = "ToneGrid validated browser-native preset diagnostic summary"
IMPLEMENTATION_COMMIT = "84972a40ee07e405e7d1373867827e648764ed71"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
NEW_REMAINING = (
    "Add native Windows/Linux host-specific diagnostic snapshots; Android app integration "
    "remains open because Multifx has no Android app, SDK/NDK configuration, or device UI. "
    "Preserve local consent/redaction and exclude recordings and model bytes."
)
PROJECT_NOTE = (
    "The browser diagnostics now optionally include a sanitized summary from an already "
    "validated native preset v2/v3 document in "
    f"{IMPLEMENTATION_COMMIT}. The 32 KiB summary retains only supported effect IDs, "
    "bounded numeric/choice settings, routing, tempo, quality, enabled state, and slot-mapped "
    "scene overrides; it excludes raw names/IDs, asset/controller references, paths, arbitrary "
    "text, and model bytes. The reviewed report remains local, capped at 64 KiB, and adds 0% "
    "DSP callback work. Native Windows/Linux snapshots and an Android app surface remain open."
)
ROADMAP_STATUS = (
    "The browser report now includes an explicit opt-in sanitized summary of a validated, "
    "browser-supported native v2/v3 preset in "
    f"{IMPLEMENTATION_COMMIT}; its report preview/download, privacy exclusions, and "
    "zero-network/device/DSP behavior pass HeadlessChrome checks. Native Windows/Linux "
    "snapshots and Android app diagnostics remain open."
)
SOURCE_URLS = [
    f"{SOURCE_BASE}/Source/DiagnosticReport.h",
    f"{SOURCE_BASE}/Source/DiagnosticView.h",
    f"{SOURCE_BASE}/LICENSING.md",
]

VERIFICATION = {
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "browser_test": (
        "make -s web-test-diagnostics passes the fixture and production-page integration. "
        "It validates an imported native v2 preset through the real file path, checks the "
        "sanitized report projection, rejects invalid ranges and asset-bearing input, and "
        "requires explicit preview before download. The fixture also verifies privacy "
        "redaction, report limits, no AudioContext, no network requests, and no device access."
    ),
    "measurements": {
        "base_report_bytes": 4572,
        "preset_summary_bytes": 482,
        "reviewed_preset_report_bytes": 1209,
        "preview_duration_ms": 1.09,
        "maximum_report_bytes": 65536,
        "maximum_preset_summary_bytes": 32768,
        "maximum_effect_controls": 128,
        "dsp_callback_load_percent": 0,
        "network_requests": 0,
        "audio_device_requests": 0,
    },
    "privacy_scope": (
        "Preset data is included only after the user opts in to preview and download. The "
        "summary is built only after the production browser parser accepts schema v2/v3, then "
        "is normalized through a strict effect/parameter/range allowlist. It omits preset, "
        "stage, and scene names/IDs; external asset/controller references; paths; arbitrary "
        "text; and model bytes. Unsupported assets and parameter values fail closed. No report "
        "is uploaded and the feature requests no device permission."
    ),
    "audio_and_performance": (
        "This is report/UI work outside the realtime audio path. DSP callback load, added DSP "
        "state, latency, sample-format conversion, and per-effect CPU/memory are unchanged at "
        "0%."
    ),
    "documentation": (
        "GOAL.md, IMPLEMENTATION_CHECKLIST.md, and README.md distinguish this browser summary "
        "from full native-host diagnostics. make -s test-docs verifies 326 source requirements "
        "and 354 tracked rows."
    ),
    "license_boundary": (
        "ToneGrid application code is AGPL-3.0-only. This is an independently authored, "
        "local-only projection of Multifx's own validated preset data; no ToneGrid code, UI "
        "assets, report template, email flow, or third-party content is copied."
    ),
}

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Application workflow / local diagnostics",
    "feature": (
        "Extend the reviewed local browser diagnostic export with an optional sanitized "
        "summary of a validated native Multifx preset document."
    ),
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "supersedes": "Adds the browser-native preset summary to the reviewed report; the original browser export record remains historical.",
    "official_sources": {"urls": SOURCE_URLS},
    "source_urls": SOURCE_URLS,
    "verification": VERIFICATION,
    "remaining": [NEW_REMAINING],
    "qualification": (
        "Only the supported browser subset of native preset schemas v2/v3 can be summarized. "
        "This is not attachment of the raw preset document, full graph/controller/asset support, "
        "native Windows/Linux report export, or Android app diagnostics. It makes no claim of "
        "ToneGrid report schema or UI parity."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def records(state: dict[str, object]) -> list[dict[str, object]]:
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


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source adoption roadmap")
    return matches[0]


def existing_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate preset-diagnostic records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing preset-diagnostic record differs")
    return matches[0]


def append_exact(value: str, addition: str) -> str:
    if value.endswith(addition):
        return value
    if addition in value:
        raise ValueError("partial preset-diagnostic status note found")
    return value.rstrip() + " " + addition


def update_remaining(items: list[object]) -> list[str]:
    if any(not isinstance(item, str) for item in items):
        raise ValueError("ToneGrid roadmap remaining work must remain a string list")
    values = list(items)
    old_count = values.count(OLD_REMAINING)
    new_count = values.count(NEW_REMAINING)
    if old_count == 1 and new_count == 0:
        values[values.index(OLD_REMAINING)] = NEW_REMAINING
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
    old_status = verification.get("local_diagnostic_export_browser")
    if old_status != OLD_BROWSER_STATUS:
        raise ValueError("the original browser diagnostics checkpoint changed")
    prior = verification.get("local_diagnostic_export_preset_summary_browser")
    if prior is not None and prior != ROADMAP_STATUS:
        raise ValueError("existing preset-summary verification differs")
    verification["local_diagnostic_export_preset_summary_browser"] = ROADMAP_STATUS

    remaining = target.get("remaining")
    if not isinstance(remaining, list):
        raise ValueError("ToneGrid roadmap remaining work must remain a list")
    target["remaining"] = update_remaining(remaining)

    project_controls = target.get("project_controls")
    if not isinstance(project_controls, str):
        raise ValueError("ToneGrid roadmap project_controls must remain a string")
    target["project_controls"] = append_exact(project_controls, PROJECT_NOTE)

    target_status = target.get("status")
    if not isinstance(target_status, str):
        raise ValueError("ToneGrid roadmap status must remain a string")
    target["status"] = append_exact(target_status, ROADMAP_STATUS)

    if previous_record is None:
        records(result).insert(0, copy.deepcopy(RECORD))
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
    if args.action == "verify":
        if build_updated_state(state) != state:
            raise ValueError("preset-summary checkpoint is not fully recorded")
        print(
            f"Verified preset-summary checkpoint; completed={len(records(state))}, "
            f"queue={len(state['next_research'])}, independent cursors preserved."
        )
        return 0

    updated = build_updated_state(state)
    if updated == state:
        print("Preset-summary checkpoint is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"will add one checkpoint ({len(records(state))} -> {len(records(updated))})")
        print("will update only the browser preset-summary diagnostics scope and host follow-up")
        print("will preserve the prior report record, current audit, cursors, and 19 queued items")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print("Applied the validated browser preset-summary research checkpoint.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
