#!/usr/bin/env python3
"""Record the full ToneGrid source recheck and browser NAM pack checkpoint."""

from __future__ import annotations

import argparse
import copy
from datetime import date
import json
import subprocess

import record_tonegrid_browser_preset_library_checkpoint as preset_library


ROOT = preset_library.ROOT
STATE_PATH = preset_library.STATE_PATH
DATE = "2026-12-20"
STATE_UPDATED = "2026-12-21"
NAME = "ToneGrid full-source recheck and browser NAM model packs"
IMPLEMENTATION_COMMIT = "dc1396b0c6348932fc7911c20f171d14e53c5f76"
MAIN_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
BASS_REVISION = "a148f8d77df108d98e5be14ebc354c0a29e05820"
MULTIBAND_REVISION = "d37e80a8acfa8de8151a287241f48f205c21da70"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{MAIN_REVISION}"

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "ToneGrid full-source adoption and browser NAM library",
    "source_revision": {
        "main": MAIN_REVISION,
        "main_tree": "805ded65b61b76758a352598e5baf7a9a2d0cf5f",
        "feature_bassv1": BASS_REVISION,
        "feature_multiband_compressor": MULTIBAND_REVISION,
        "checked_at": DATE,
    },
    "feature": (
        "Recheck the complete ToneGrid application/source inventory and record "
        "the published transactional browser NAM multi-model pack import."
    ),
    "source_inventory": [
        "PLAY: 13-slot pedalboard, effect banks, NAM library/model paths, preset and scene transactions, MIDI, tuner, input calibration, and output DSP.",
        "JAM: scale/key guide, backing-track workflow, and separately scoped catalog/content integrations.",
        "LEARN: lesson search/player, saved lessons, and ToneBank-linked content; licensed catalog/media are not adopted.",
        "RECORD: multi-track/session capture, timeline editing, synchronization, and exports; only Multifx's documented browser RECORD subset is claimed.",
        "Application paths: onboarding, diagnostics, update checks, preset sharing, build/installer/signing, security, and third-party notices.",
        "Optional integrations: VST3 and TONE3000 remain gated by their separate SDK, API, terms, trust, and build requirements.",
        "Branch scope: bassv1 contains unmerged TRI-COMP/TRI-DRIVE and Bass Rack work; multiband_compressor contains a proposal/mockups, not a shipped compressor implementation.",
    ],
    "project_controls": (
        "Browser NAM packs are stored in IndexedDB schema v3. Each import is "
        "bounded to nine files, 16 MiB per file, and 64 MiB total; the local "
        "library holds at most nine unique model blobs, 32 packs, and 64 MiB. "
        "Recognized 48 kHz metadata and exact-file SHA-256 are inspected in a "
        "worker before one transaction stores the model bytes, pack manifest, "
        "and index. Duplicate bytes are deduplicated; failed/quota-limited writes "
        "roll back. Files and names are not embedded in portable preset shares. "
        "Explicit loading remains a separate stopped-playback action and starts "
        "bypassed. No ToneGrid code or content is copied."
    ),
    "verification": {
        "source_review": (
            "Rechecked the public main and both named feature-branch refs; all "
            "three heads match the pinned hashes above. README, build/release, "
            "security, licensing/content, source module, and application workflow "
            "crosswalks were reviewed. Main is the shipped reference; the two "
            "feature branches remain unmerged and separate from main claims."
        ),
        "browser_pack": (
            "`make -s web-test-preset-library` passes HeadlessChrome with three "
            "synthetic selected files (267 B, 178 unique stored bytes), exact "
            "hashes, deduplication, reload, transactional rollback, quota and "
            "count bounds, reference-aware cleanup, and explicit stopped-playback "
            "load. The observed control-path wall time was 62.110 ms; this is not "
            "CPU time or a large-pack throughput measurement. `make -s "
            "web-test-nam-inspector` passes parser bounds, metadata/hash, malformed "
            "input, worker isolation, and no network/audio/device/storage checks."
        ),
        "audio_boundary_and_resources": (
            "Pack import adds 0% audio-callback DSP, no audio buffer, no endpoint "
            "conversion, and no algorithmic audio latency. Browser process peak "
            "memory and large-pack throughput are unmeasured. Loading a model is "
            "a later explicit operation and is not part of the import timing."
        ),
        "publication": (
            f"Browser NAM pack implementation {IMPLEMENTATION_COMMIT} is published "
            "on kokizzu/multifx main. This checkpoint records the full-source "
            "crosswalk and recheck; it does not claim all source workflows or "
            "platforms are implemented."
        ),
    },
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{MAIN_REVISION}",
            f"{SOURCE_BASE}/README.md",
            f"{SOURCE_BASE}/BUILDING.md",
            f"{SOURCE_BASE}/LICENSING.md",
            f"{SOURCE_BASE}/CONTENT.md",
            f"{SOURCE_BASE}/SECURITY.md",
            f"https://github.com/gbenselum/tonegrid-source/compare/{MAIN_REVISION}...{BASS_REVISION}",
            f"https://github.com/gbenselum/tonegrid-source/compare/{MAIN_REVISION}...{MULTIBAND_REVISION}",
            "https://github.com/gbenselum/tonegrid-source/blob/" + MAIN_REVISION + "/Source/UserPedalLibrary.h",
            "https://github.com/gbenselum/tonegrid-source/blob/" + MAIN_REVISION + "/Source/Content/Amps/NamLibraryService.h",
        ]
    },
    "qualification": (
        "ToneGrid application source is AGPL-3.0-only; captures, presets, IRs, "
        "lesson media, and other content have separate rights. The audit is a "
        "behavior/source inventory and does not authorize copying source or "
        "content. No ToneGrid code or assets were copied. Browser NAM pack import "
        "does not complete full graph editing, native Windows/Android/Linux library "
        "parity, full NAM assignment, source catalog/content workflows, or physical "
        "device testing."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "The public source heads were rechecked and the existing README crosswalk "
        "was refreshed. Browser pack transaction and parser tests pass; platform "
        "parity, complete graph workflows, licensed content integrations, and "
        "manual hardware checks remain open."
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
        raise ValueError("duplicate ToneGrid full-source records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing ToneGrid full-source record differs")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(source)
    existing = matching_record(result)
    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
        current_updated = result.get("updated")
        if isinstance(current_updated, str):
            try:
                current_date = date.fromisoformat(current_updated)
            except ValueError as error:
                raise ValueError("research-state updated must be an ISO date") from error
        else:
            current_date = date.fromisoformat(STATE_UPDATED)
        checkpoint_date = date.fromisoformat(STATE_UPDATED)
        result["updated"] = max(current_date, checkpoint_date).isoformat()
    return result


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
    if git_text("symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    remote_url = git_text("remote", "get-url", "origin")
    if remote_url not in {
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
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("ToneGrid full-source checkpoint is not recorded")
    print(
        "Verified ToneGrid full-source checkpoint; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "latest audit and both independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if args.action == "verify":
        verify_state()
        return 0
    if updated == state:
        print("ToneGrid full-source checkpoint already recorded; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published browser pack implementation: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one source checkpoint ({len(records(state))} -> "
            f"{len(records(updated))}); queue, latest audit, and both cursors stay unchanged"
        )
    elif args.action == "apply":
        preset_library.preset_v2.v3.v2.write_atomic(
            STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n"
        )
        print(f"Recorded full-source audit and browser pack {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
