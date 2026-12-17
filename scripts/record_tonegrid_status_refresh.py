#!/usr/bin/env python3
"""Reconcile the ToneGrid crosswalk and roadmap with published Multifx work."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
README_PATH = ROOT / "README.md"
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-17"
BASE_COMMIT = "c146e5dc40dca00cc640393707465b6648c223e2"
SOURCE_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
RECORD_NAME = "ToneGrid full-source adoption status reconciliation"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)

SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"

README_REPLACEMENTS = (
    (
        "Browser scene/native-v2 parameter persistence remains unfinished.",
        "Browser scene schema v4 and strict native-v2 presets now persist the supported Dattorro modes and parameters; full graph editing and external asset/controller routes remain open.",
    ),
    (
        "browser/WASM picker/control route is published; mode and parameter persistence remain open.",
        "browser/WASM picker/control route and supported mode/parameter persistence are published in browser scene schema v4 and strict native-v2 presets; full graph editing and external asset/controller routes remain open.",
    ),
    (
        "Browser/WASM selection and controls are published; mode and parameter persistence remain open.",
        "Browser/WASM selection/controls and supported mode/parameter persistence are published in browser scene schema v4 and strict native-v2 presets; full graph editing and external asset/controller support remain open.",
    ),
    (
        "It includes no external assets and adds 0% DSP callback load. Full browser graph editing, general effect parameters, arbitrary stage order, NAM/assets, controller assignments, shared library management, and cross-platform parity remain open.",
        "It includes no external assets and adds 0% DSP callback load. The browser-local IndexedDB library stores up to 16 validated browser-supported native v2/v3 presets, capped at 1 MiB each, with explicit review and Apply and no DSP callback or audio-buffer cost. Post-import edit persistence, full graph editing, arbitrary stage order/parameters, NAM/assets, controller assignments, and native Windows/Android/Linux library parity remain open.",
    ),
)

OPERATIONS_ROW = (
    "| Build, installer, signing and publication operations | The pinned source repository includes [BUILDING.md]("
    f"{SOURCE_BASE}/BUILDING.md), [Windows installer notes](https://github.com/gbenselum/tonegrid-source/tree/{SOURCE_REVISION}/installer/windows), "
    f"[PREPARATION-VALIDATION.md]({SOURCE_BASE}/PREPARATION-VALIDATION.md), [CODE_SIGNING_POLICY.md]({SOURCE_BASE}/CODE_SIGNING_POLICY.md), "
    f"[SECURITY.md]({SOURCE_BASE}/SECURITY.md), and third-party license/source manifests ([index]({SOURCE_BASE}/THIRD-PARTY-LICENSE-INDEX.json), "
    f"[preparation]({SOURCE_BASE}/SOURCE-PREPARATION.json), [publication status]({SOURCE_BASE}/PUBLICATION-STATUS.json)). | "
    "These are repository release practices, not pedalboard features. Multifx retains its own build, license, security, and release policies; "
    "do not import ToneGrid installer/signing configuration, release metadata, or `.github` workflows. GitHub Actions changes remain out of scope. |"
)

OPERATIONS_ROW_LEGACY = (
    "| Build, installer, signing and publication operations | The pinned source repository includes CMake build instructions, Windows installer notes, preparation/validation records, signing/security guidance, and third-party license/source manifests. | These are repository release practices, not pedalboard features. Multifx retains its own build, license, security, and release policies; do not import ToneGrid installer/signing configuration, release metadata, or `.github` workflows. GitHub Actions changes remain out of scope. |"
)

OPERATIONS_ROW_BEFORE = "| VST3 and TONE3000 |"

REMAINING = [
    "Integrate user-supplied NAM into browser/WASM, including bounded in-memory inspection and any playback route only after a measured A2 prototype. Keep parsing, model setup, prewarm, and graph retirement off the render callback; prove no-gap switching, allocations, latency, CPU, memory, and safe model provenance within the browser memory cap.",
    "Complete the 13-slot preset graph and supported stage/parameter coverage across native, browser/WASM, Windows, Linux, and Android. Keep strict validation/migration, off-callback preparation, bounded tails, rejection-without-mutation, and measured no-gap transitions; the current 13-stage capacity and partial seven-stage runtime are not full graph support.",
    "Add browser/native external NAM assets and controller assignments only after safe loading, strict persistence, review, and cross-platform library paths are implemented; keep canonical path confinement, exact-file hashes, and creator provenance.",
    "Implement per-interface electrical input calibration and local profile persistence. Keep it distinct from the already-persisted per-model NAM input compensation, static normalization, and Amp EQ.",
    "Implement MIDI Learn end to end: control discovery, explicit learn/assignment, bounded parameter routing, and preset/scene save/restore without callback allocation or control-thread stalls.",
    "Expand RECORD beyond one processed browser take to session/tone snapshots, editable dry takes, multiple guitar/backing tracks, punch/range edits, broader formats, and native host paths.",
    "Build an Android application around the published Oboe callback adapter, with SDK/NDK configuration, permissions, foreground lifecycle, route selection, diagnostics, full graph support, and real-device verification.",
    "Verify Linux JACK/PipeWire live-server routing, physical Windows endpoint playback, device-clock drift, physical round-trip latency, and sustained target-device callback budgets; portable tests do not replace these device checks.",
    "Repeat the PitchEngine callback benchmark during a controlled quiet-host window; the previous desktop run recorded one down-only deadline outlier under shared-host load.",
    "Audit and, if useful, implement a user-triggered update notice with bounded and integrity-checked metadata, compatibility, cancellation, stale/offline behavior, privacy, and no automatic install or ToneBank/catalog mirroring.",
    "Keep VST3 hosting disabled until SDK licensing/notices, native supported Windows builds, plugin trust/isolation, crash recovery, and bounded CPU/memory gates are satisfied; never load a plugin without explicit user selection.",
    "Keep TONE3000 disabled until developer credentials, user-authorized OAuth PKCE, per-user download limits, creator attribution, upload consent, privacy/retention, and written terms are satisfied; never scrape, mirror, preload, rehost, or bundle its catalog.",
    "Keep the nine ToneGrid NAM identities, captures, IRs, lesson media, partner logos, presets, and other third-party content under their separate rights. Do not bundle them or claim generic effects reproduce capture identities; review AGPL compatibility before any direct source-code reuse.",
    "Complete manual phone/tablet layout, screen-reader, live guitar/tuner, physical audio-route, and human listening checks after the automated work is complete.",
]

STATUS = (
    f"Refreshed {DATE} against the public ToneGrid main revision {SOURCE_REVISION} "
    f"(tree {SOURCE_TREE}) and the published Multifx crosswalk. The existing "
    "implementation now includes project-authored comparison banks for Auto Wah, "
    "Studio Compressor, Graphic EQ, and Clean Boost; the pre-pedal PitchEngine; "
    "native A2 NAM runtime, model-attached Amp EQ/static normalization, and "
    "per-model input compensation; separate post-chain modulation/delay; Dattorro "
    "browser controls with schema-v4/native-v2 persistence; JAM and LEARN local "
    "workflows; onboarding, diagnostics, reviewed browser preset sharing, and a "
    "bounded IndexedDB preset library. This is not ToneGrid code, asset, DSP, or "
    "application parity. Browser NAM execution, complete graph/preset coverage, "
    "electrical calibration, MIDI Learn, general session recording, Android/live "
    "device integration, update notices, and optional VST3/TONE3000 remain as listed "
    "below. The prior status text is retained in status_history; source citations, "
    "licensing qualifications, current independent checkpoint, cursors, and queued "
    "research are preserved."
)

OPERATIONS = {
    "source_files": [
        f"{SOURCE_BASE}/BUILDING.md",
        f"{SOURCE_BASE}/installer/windows",
        f"{SOURCE_BASE}/PREPARATION-VALIDATION.md",
        f"{SOURCE_BASE}/CODE_SIGNING_POLICY.md",
        f"{SOURCE_BASE}/SECURITY.md",
        f"{SOURCE_BASE}/THIRD-PARTY-LICENSE-INDEX.json",
        f"{SOURCE_BASE}/PUBLICATION-STATUS.json",
    ],
    "status": (
        "Build, installer, signing, security, and publication records are "
        "repository-maintenance practices rather than guitar-audio features. "
        "They are inventoried in README.md but not imported; Multifx keeps its "
        "own build/release policy and does not adopt ToneGrid .github workflows."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_base() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before status reconciliation")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", BASE_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def require_clean_targets() -> None:
    for path in ("README.md", "research-state.json"):
        subprocess.run(
            ["git", "diff", "--quiet", "--", path],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        subprocess.run(
            ["git", "diff", "--cached", "--quiet", "--", path],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )


def replace_once_or_verify(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count == 1:
        return text.replace(old, new, 1)
    if count == 0 and new in text:
        return text
    raise ValueError(f"expected exactly one old or current {label} fragment; found {count}")


def build_updated_readme(source: str) -> str:
    if SOURCE_REVISION not in source or SOURCE_TREE not in source:
        raise ValueError("README source pin/tree changed; inspect before reconciliation")
    result = source
    for index, (old, new) in enumerate(README_REPLACEMENTS, start=1):
        result = replace_once_or_verify(result, old, new, f"README replacement {index}")

    if OPERATIONS_ROW in result:
        return result
    if OPERATIONS_ROW_LEGACY in result:
        return result.replace(OPERATIONS_ROW_LEGACY, OPERATIONS_ROW, 1)
    if result.count(OPERATIONS_ROW_BEFORE) != 1:
        raise ValueError("expected one VST3/TONE3000 row for the repository-operations entry")
    return result.replace(OPERATIONS_ROW_BEFORE, OPERATIONS_ROW + "\n" + OPERATIONS_ROW_BEFORE, 1)


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one full-source ToneGrid roadmap")
    return matches[0]


def validate_independent_state(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = state.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; preserve and inspect the independent research stream")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def checkpoint_record() -> dict[str, object]:
    return {
        "name": RECORD_NAME,
        "date": DATE,
        "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
        "feature": (
            "Reconcile published ToneGrid implementation status, remove stale "
            "completed roadmap items, and distinguish repository release operations "
            "from guitar-audio product features."
        ),
        "verification": {
            "documentation": (
                "README.md now records browser schema-v4/native-v2 Dattorro persistence "
                "and the 16-entry/1 MiB browser-local IndexedDB preset library. The "
                "ToneGrid source crosswalk inventories build/installer/signing/security "
                "and publication materials as out-of-scope repo operations; no workflows "
                "or third-party build/release configuration are imported."
            ),
            "roadmap": (
                "research-state.json preserves the old status in status_history, records "
                "only current open implementation/manual gates in remaining, and keeps "
                "the pinned source inventory, license qualifications, Fractal checkpoint, "
                "both cursors, and all 19 queued items unchanged."
            ),
        },
        "qualification": (
            "This is status/documentation reconciliation only. It does not copy ToneGrid "
            "code, licensed content, assets, signing configuration, or GitHub workflows; "
            "no DSP or audio behavior changes."
        ),
        "source_urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{SOURCE_REVISION}",
            f"{SOURCE_BASE}/README.md",
            *OPERATIONS["source_files"],
        ],
    }


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    old_roadmap = roadmap(source)
    inventory = old_roadmap.get("source_inventory")
    if not isinstance(inventory, dict):
        raise ValueError("ToneGrid source_inventory must remain an object")
    if inventory.get("revision") != SOURCE_REVISION or inventory.get("tree") != SOURCE_TREE:
        raise ValueError("pinned ToneGrid source revision/tree changed")

    old_remaining = old_roadmap.get("remaining")
    if not isinstance(old_remaining, list) or any(not isinstance(item, str) for item in old_remaining):
        raise ValueError("ToneGrid roadmap remaining items must remain strings")
    old_status = old_roadmap.get("status")
    if not isinstance(old_status, str):
        raise ValueError("ToneGrid roadmap status must remain text")

    prior_status_history = old_roadmap.get("status_history", [])
    if not isinstance(prior_status_history, list) or any(
        not isinstance(item, dict) for item in prior_status_history
    ):
        raise ValueError("ToneGrid status_history must remain a list of objects")

    result = copy.deepcopy(source)
    target = roadmap(result)
    history = target.setdefault("status_history", [])
    if not isinstance(history, list):
        raise ValueError("ToneGrid status_history must remain a list")
    if old_status != STATUS:
        archived = {"date": target.get("date", "unknown"), "status": old_status}
        if archived not in history:
            history.append(archived)

    inventory_target = target.get("source_inventory")
    if not isinstance(inventory_target, dict):
        raise ValueError("ToneGrid source_inventory changed during reconciliation")
    inventory_target["repository_operations"] = copy.deepcopy(OPERATIONS)

    verification = target.setdefault("verification", {})
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    verification["full_source_status_reconciliation"] = (
        "Crosswalk and implementation status reconciled on "
        f"{DATE}; source revision {SOURCE_REVISION} is unchanged."
    )
    target["status"] = STATUS
    target["status_checked_at"] = DATE
    target["remaining"] = copy.deepcopy(REMAINING)

    record = checkpoint_record()
    matches = [item for item in records(result) if item.get("name") == RECORD_NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid status reconciliation records")
    if matches and matches[0] != record:
        raise ValueError("an existing status reconciliation record differs")
    if not matches:
        records(result).insert(0, copy.deepcopy(record))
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

    require_published_base()
    if args.action == "apply":
        require_clean_targets()

    readme_text = README_PATH.read_text(encoding="utf-8")
    state_text = STATE_PATH.read_text(encoding="utf-8")
    updated_readme = build_updated_readme(readme_text)
    state = json.loads(state_text)
    updated_state = build_updated_state(state)

    if args.action == "verify":
        if updated_readme != readme_text or updated_state != state:
            raise ValueError("ToneGrid source status crosswalk is not fully reconciled")
        print(
            f"Verified ToneGrid status reconciliation; remaining={len(REMAINING)}, "
            f"queued research={len(state['next_research'])}, cursors preserved."
        )
        return 0

    if updated_readme == readme_text and updated_state == state:
        print("ToneGrid status reconciliation is already applied.")
        return 0

    if args.action == "plan":
        print(f"base source commit: {BASE_COMMIT}")
        print(f"ToneGrid source pin: {SOURCE_REVISION} / {SOURCE_TREE}")
        print("README changes: correct Dattorro persistence, add IndexedDB library, inventory repo operations")
        print(f"research record count: {len(records(state))} -> {len(records(updated_state))}")
        print(f"roadmap remaining items: {len(roadmap(state)['remaining'])} -> {len(REMAINING)}")
        print("older roadmap status is archived; source citations, qualifications, cursors, and 19 queued items are preserved")
        return 0

    write_atomic(README_PATH, updated_readme)
    write_atomic(STATE_PATH, json.dumps(updated_state, ensure_ascii=False, indent=2) + "\n")
    print("Applied ToneGrid README and research-state reconciliation")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
