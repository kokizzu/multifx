#!/usr/bin/env python3
"""Append the guarded Windows/Linux native preset-share checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_full_source_checkpoint as full_source


ROOT = full_source.ROOT
STATE_PATH = full_source.STATE_PATH
DATE = "2026-12-21"
NAME = "ToneGrid source adoption — native Windows/Linux portable preset sharing"
IMPLEMENTATION_COMMIT = "0287b87ec87f94071a8181901091072478c594b9"
SOURCE_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "ToneGrid source adoption — native preset sharing",
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "feature": (
        "Expose the existing Multifx browser preset-share v1 format through "
        "offline Windows and Linux host import/export commands."
    ),
    "source_behavior": (
        "At the pinned ToneGrid revision, PresetShare.h builds a complete "
        "ToneGrid XML preset-suggestion email draft with capture references. "
        "PresetShareHost.inl requires explicit confirmation, opens the user's "
        "mail application, and leaves sending to the user; capture files are "
        "not attached. The native Multifx extension does not use the ToneGrid "
        "recipient, branding, XML, mail code, or assets."
    ),
    "project_controls": (
        "Windows and Linux hosts accept --preset-share-export SOURCE SHARE and "
        "--preset-share-import SHARE DESTINATION before initializing any audio "
        "or MIDI endpoint. They use the project's browser-compatible "
        "multifx.preset-share v1 envelope and native preset validator. Shares "
        "are capped at 1 MiB; preset, stage, and scene names and IDs are "
        "normalized; dependency order/version must match; and unsupported "
        "effects, external assets, controllers, integer/string/asset parameter "
        "types, duplicate JSON keys, and malformed versions are rejected. "
        "Import writes a separate current-schema preset and leaves the source "
        "share intact."
    ),
    "verification": {
        "native_codec": (
            "`make -s test-preset-share test-preset-document` passes. Coverage "
            "includes sanitization, scene reference remapping, v2-to-v11 "
            "migration, dependency mismatch, duplicate keys, the 1 MiB bound, "
            "unsupported effect/parameter/asset/controller rejection, atomic "
            "file round trip, and source protection."
        ),
        "host_cli": (
            "`make -s test-linux-jack-preset-share` passes its offline host CLI "
            "round trip and rejection checks without opening JACK. "
            "`make -s test-windows-preset-share` builds the MinGW host and passes "
            "the corresponding focused Wine import/export and no-overwrite smoke."
        ),
        "browser_compatibility": (
            "`make -s web-test-preset-share` passes the existing HeadlessChrome "
            "browser v2-v11 share matrix, review gate, privacy, dependency, and "
            "audio/network isolation checks."
        ),
        "audio_boundary_and_resources": (
            "Share import/export is an offline control-path operation: 0% audio "
            "callback DSP, 0 B callback audio memory, zero endpoint/inter-effect "
            "conversions, no audio latency, and no automatic preset apply. "
            "Control-path CPU and process memory are not separately measured."
        ),
        "publication": (
            f"Native codec and Windows/Linux CLI implementation {IMPLEMENTATION_COMMIT} "
            "is published on kokizzu/multifx main."
        ),
    },
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{SOURCE_REVISION}",
            f"{SOURCE_BASE}/Source/Content/Presets/PresetShare.h",
            f"{SOURCE_BASE}/Source/App/PresetShareHost.inl",
            f"{SOURCE_BASE}/Source/Content/Presets/RigCodec.h",
        ]
    },
    "qualification": (
        "This extends Multifx's independently authored browser share format; it "
        "does not implement ToneGrid's email-draft workflow or full preset "
        "parity. NAM stages, calibration, external assets, controllers, Android "
        "app-side UI, and graphical native preset libraries remain outside this "
        "checkpoint. No ToneGrid code or content was copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Windows/Linux local portable share files are published and tested. "
        "Android UI and broader native/browser library parity remain open."
    ),
}


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate native preset-share records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing native preset-share record differs")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    if full_source.build_updated_state(source) != source:
        raise ValueError("publish/record the pinned full-source checkpoint first")
    queue = source.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("all 19 independent research queue items must be preserved")
    for key in ("current_checkpoint", "latest_audit", "continuation_cursor",
                "capability_audit_cursor"):
        if key not in source:
            raise ValueError(f"independent research state is missing {key}")

    result = copy.deepcopy(source)
    existing = matching_record(result)
    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
    if git_text("symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    if git_text("remote", "get-url", "origin") not in {
        "ssh://git@github.com/kokizzu/multifx.git",
        "git@github.com:kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx",
    }:
        raise ValueError("origin is not kokizzu/multifx")
    if git_text("rev-parse", "origin/main") != git_text("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch origin main before applying this checkpoint")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("native preset-share checkpoint is not recorded")
    print(
        "Verified native Windows/Linux preset sharing; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "both research cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if action == "verify":
        verify_state()
        return 0
    if updated == state:
        print("Native preset-share checkpoint already recorded; no state changed.")
        return 0
    if action == "plan":
        print(f"published native implementation: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one record ({len(records(state))} -> "
            f"{len(records(updated))}); all 19 queued items and both cursors stay unchanged"
        )
    else:
        full_source.preset_library.preset_v2.v3.v2.write_atomic(
            STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n"
        )
        print(f"Recorded native preset-share implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
