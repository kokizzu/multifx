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
DATE = "2026-12-18"
BASE_COMMIT = "c146e5dc40dca00cc640393707465b6648c223e2"
SOURCE_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
RECORD_NAME = "ToneGrid per-NAM Tone Tilt implementation and source status reconciliation"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)

SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"

README_REPLACEMENTS = (
    (
        "Multifx's Tone Tilt and ADT selector effects are independently authored, but their serial picker placement does not implement ToneGrid's per-NAM Tone Tilt setting or separate Stereo Spread output node; adding Dattorro in Reverb brings the picker to 163 rows.",
        "Multifx now exposes per-NAM Tone Tilt through native preset v7, the supported browser native-v2–v7 importer, and Windows saved-preset editing; native v1–v6 migrate that value to neutral. The serial Tone Tilt remains a separate effect. The project-authored Stereo Spread is likewise a separate output route from the serial ADT picker; adding Dattorro in Reverb brings the picker to 163 rows.",
    ),
    (
        "Per-NAM Tone Tilt and Android full-graph integration remain open.",
        "Per-NAM Tone Tilt is implemented as a NAM postprocessor, with a 20 ms ramp and no extra graph stage or audio buffer; Android full-graph integration remains open.",
    ),
    (
        "That serial effect does not implement a separate Tone Tilt value on each NAM pedal.",
        "Native preset v7 stores the per-NAM `tone_tilt_gain_db` value (0 dB default, ±6 dB); v1–v6 migrate it to 0 dB. The supported browser native-v2–v7 importer resolves base and scene overrides for the live NAM AudioWorklet, and the Windows saved-preset host exposes the same value. The shared postprocessor reports 648 B total state, adds no fixed latency or processing allocation, and leaves the existing serial Tone Tilt separate; physical playback remains unverified.",
    ),
    (
        "while Multifx's serial Tone Tilt row does not yet expose that per-NAM setting.",
        "while Multifx now applies the per-NAM setting in the existing NAM postprocessor; its serial Tone Tilt row remains separate. Full NAM Amp EQ/normalization placement and Android full-graph integration remain tracked.",
    ),
    (
        "Those serial Tone Tilt/ADT stages do not match ToneGrid placement: its Tone Tilt is per NAM pedal, while Stereo Spread is a separate output node.",
        "Per-NAM Tone Tilt is now implemented and persisted on native NAM stages (preset v7); the browser's supported native-v2–v7 importer resolves its preset/scene values live, while the serial Tone Tilt remains a separate effect. Stereo Spread remains a separate output node and route from the serial ADT effect.",
    ),
    (
        "Browser/WASM controls and native-v2 through v6 import apply live to the existing worklet",
        "Browser/WASM controls and native-v2 through v7 import apply live to the existing worklet",
    ),
    (
        "Multifx native preset v6 and browser scene schema v13 persist separate modulation, delay, Dattorro Room/Plate/Large, Spring, and Stereo Spread routes.",
        "Multifx native preset v7 (retaining the output routes introduced in v6) and browser scene schema v13 persist separate modulation, delay, Dattorro Room/Plate/Large, Spring, and Stereo Spread routes.",
    ),
    (
        "Native preset v6 stores output modulation/delay/Dattorro/Spring/Stereo Spread settings at preset and scene level; v1–v5 migrate with newly introduced routes disabled.",
        "Native preset v7 stores per-NAM Tone Tilt on NAM stages and retains the v6 output modulation/delay/Dattorro/Spring/Stereo Spread settings at preset and scene level; v1–v6 migrate per-NAM Tone Tilt to 0 dB.",
    ),
    (
        "The strict native-v2–v6 importer applies its supported subset live",
        "The strict native-v2–v7 importer applies its supported subset live",
    ),
    (
        "native preset graphs and the supported browser native-v2–v6 importer persist `gain_db`",
        "native preset graphs and the supported browser native-v2–v7 importer persist `gain_db`",
    ),
    (
        "native preset v6/browser scene v13 modulation",
        "native preset v7 (retaining output routes introduced in v6) and browser scene v13 both persist modulation",
    ),
    (
        "The supported native-v2–v6 importer applies its subset live",
        "The supported native-v2–v7 importer applies its subset live",
    ),
    (
        "Full NAM Amp EQ/normalization placement and Android full-graph integration remain tracked. NAM Amp EQ/normalization placement and Android full-graph integration remain tracked.",
        "Full NAM Amp EQ/normalization placement and Android full-graph integration remain tracked.",
    ),
    (
        ", and browser scene/share schema v13 persists it in scenes.",
        "; browser scene/share schema v13 persists the serial effect value in scenes.",
    ),
    (
        "The processor reports 128 B native state and zero fixed latency; physical playback is unverified.",
        "The separate serial processor reports 128 B native state and zero fixed latency; physical audio playback remains unverified.",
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
    "Complete NAM preset/library integration across native, browser/WASM, Windows, Linux, and Android: the current implementation supports user-supplied A2 models, but browser-local library persistence, full graph editing, portable assets, broader model-shape coverage, and safe live replacement remain incomplete. Keep exact-hash provenance, preparation/retirement off the callback, rollback, peak memory/CPU, and gapless transitions measured.",
    "Complete the 13-slot preset graph and supported stage/parameter coverage across native, browser/WASM, Windows, Linux, and Android. Keep strict validation/migration, off-callback preparation, bounded tails, rejection-without-mutation, and measured no-gap transitions; the current 13-stage capacity and partial seven-stage runtime are not full graph support.",
    "Complete controller assignments and cross-platform NAM library/asset lifecycle only after safe loading, strict persistence, review, and each host's library path are implemented; keep canonical path confinement, exact-file hashes, and creator provenance.",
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
    "native and browser A2 NAM runtime, model-attached Amp EQ/static normalization, "
    "per-model input compensation, and per-NAM Tone Tilt in native preset v7, "
    "browser native-v2–v7 preset/scene import, and Windows saved-preset editing; "
    "separate post-chain modulation/delay; Dattorro "
    "browser controls with schema-v4/native-v2 persistence; JAM and LEARN local "
    "workflows; onboarding, diagnostics, reviewed browser preset sharing, and a "
    "bounded IndexedDB preset library. This is not ToneGrid code, asset, DSP, or "
    "application parity. Complete graph/preset coverage, "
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
            "Implement the distinct per-NAM Tone Tilt setting and reconcile the "
            "ToneGrid source crosswalk, removing stale status while preserving the "
            "source/license boundary and distinguishing release operations from "
            "guitar-audio product features."
        ),
        "verification": {
            "documentation": (
                "README.md records native preset v7 per-NAM Tone Tilt, neutral v1-v6 "
                "migration, browser native-v2-v7 base/scene import, Windows saved-preset "
                "editing, and the existing 20 ms NAM postprocessor path. Automated "
                "native, browser/WASM local-guitar, Windows host, Linux graph, and Android "
                "Float32-boundary tests pass; CPU/memory/latency limits are recorded in "
                "LATENCY_AND_QUALITY.md. The ToneGrid source crosswalk inventories "
                "build/installer/signing/security and publication materials as out-of-scope "
                "repo operations; no workflows or third-party release configuration are imported."
            ),
            "roadmap": (
                "research-state.json preserves the old status in status_history, records "
                "only current open implementation/manual gates in remaining, and keeps "
                "the pinned source inventory, license qualifications, Fractal checkpoint, "
                "both cursors, and all 19 queued items unchanged."
            ),
        },
        "qualification": (
            "The processor and settings are independently authored from the pinned "
            "behavioral reference. No ToneGrid code, licensed content, assets, signing "
            "configuration, or GitHub workflows are copied or imported, and no DSP or "
            "sound parity is claimed."
        ),
        "source_urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{SOURCE_REVISION}",
            f"{SOURCE_BASE}/README.md",
            f"{SOURCE_BASE}/Source/Effects/Pedalboard/ToneTilt.h",
            f"{SOURCE_BASE}/Source/Effects/Pedalboard/PedalBoard.h",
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
    if not isinstance(prior_status_history, list):
        raise ValueError("ToneGrid status_history must remain a list")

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
        print("README changes: publish per-NAM Tone Tilt status, preserve current schema/import scope, inventory repo operations")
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
