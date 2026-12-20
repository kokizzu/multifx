#!/usr/bin/env python3
"""Record a guarded extension to the pinned ToneGrid whole-tree inventory."""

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
NAME = "ToneGrid whole-tree inventory extension: tuner, TONEX, and app support"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
SOURCE_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
DOC_COMMIT = "22f85e16272e4c85a13858c2181540572880ea9b"
CURRENT_CHECKPOINT = "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"

SOURCES = [
    f"https://github.com/gbenselum/tonegrid-source/tree/{SOURCE_REVISION}",
    f"{SOURCE_BASE}/Source/TunerEngine.h",
    f"{SOURCE_BASE}/Source/TunerControls.h",
    f"{SOURCE_BASE}/Source/TunerDisplay.h",
    f"{SOURCE_BASE}/Source/TonexAmpSource.h",
    f"{SOURCE_BASE}/Source/AmpReplacement.h",
    f"{SOURCE_BASE}/Source/Vst3AmpHost.h",
    f"{SOURCE_BASE}/Source/OnlineUpdates.h",
    f"{SOURCE_BASE}/Source/DiagnosticReport.h",
    f"{SOURCE_BASE}/Source/DiagnosticView.h",
    f"{SOURCE_BASE}/Source/BetaWelcome.h",
    f"{SOURCE_BASE}/Source/BetaWelcomeState.h",
    f"{SOURCE_BASE}/Source/Content/Presets/PresetShare.h",
    f"{SOURCE_BASE}/Source/App/PresetShareHost.inl",
    f"{SOURCE_BASE}/Source/App/PopupOnboardingHost.inl",
]

REMAINING = [
    "Compare ToneGrid's worker-thread YIN tuner with UTL-09 for pitch bounds, chord/noise behavior, mute scope, end-to-end latency, storage, and callback/worker CPU; implement only demonstrated gaps.",
    "Keep TONEX VST3 source/replacement optional until license, native Windows, plugin trust, crash recovery, and resource-limit gates pass; require explicit user selection and preserve the prior amp on every failed replacement path.",
    "Implement first-run audio/setup onboarding with a dismissible local preference; verify accessibility, persistence, and no change to active audio state or DSP callback load.",
    "Implement previewable local diagnostics with explicit inclusion choices, secret/private-path redaction, and recordings/model bytes excluded by default.",
    "Implement user-controlled local preset share/export with versioned musical settings and dependency references; exclude paths, calibration, credentials, recordings, and model bytes, and never auto-send email.",
    "Review a user-controlled update-notice flow with bounded and integrity-checked metadata, compatibility checks, cancellation/offline behavior, and no automatic install or ToneBank/catalog mirroring.",
]

CHECKPOINT_STATUS = (
    "Verified the complete public ToneGrid tree at the pinned commit/tree and confirmed "
    "that public main still points to that revision. The tree has all 11 Source/Effects "
    "families plus separate tuner, TONEX source/replacement, online-update, diagnostic, "
    "onboarding, and preset-share modules. GitHub metadata plus exact pinned file reads "
    "establish the module paths and behavior; no source repository was cloned, no code "
    "was executed, and no source file, plugin, model, preset, capture, or asset was saved. "
    "Multifx already has UTL-09 but lacks this source-specific comparison; VST3 stays "
    "disabled behind existing gates, while update, diagnostic, onboarding, and share "
    "workflows remain separately scoped. The independent Fractal checkpoint, both "
    "cursors, and all 19 queued research items are preserved."
)

STATUS_APPENDIX = (
    " The whole-tree ToneGrid inventory extension is published in README.md and "
    "IMPLEMENTATION_CHECKLIST.md. It adds exact pinned references for the tuner, "
    "TONEX amp source/replacement, updates, diagnostics, onboarding, and preset sharing. "
    "These capabilities remain open or gated; source code/assets, plugins, models, and "
    "content are not copied or bundled."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": "Read-only GitHub tree/file inspection through the connected GitHub reader; no checkout, source download, or source execution.",
    "feature": "Extend the published ToneGrid crosswalk from its 11 DSP families and app workflows to tuner, TONEX source/replacement, online updates, diagnostics, onboarding, and preset sharing.",
    "category": "Source inventory / application workflow comparison",
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE},
    "verified_inventory": {
        "effect_families": [
            "AmpEq", "AutoWah", "Compressor", "Delay", "GraphicEq", "Modulation",
            "NamCapture", "Pedalboard", "Pitch", "Reverb", "StereoSpread",
        ],
        "additional_modules": [
            "TunerEngine/TunerControls/TunerDisplay",
            "TONEX VST3 amp source and guarded replacement",
            "online version and ToneBank update flow",
            "sanitized diagnostic report/view",
            "first-run beta welcome/onboarding",
            "user-confirmed preset suggestion email draft/copy",
        ],
        "module_behavior": CHECKPOINT_STATUS,
    },
    "verification": {
        "source_inventory": CHECKPOINT_STATUS,
        "project_mapping": "Multifx UTL-09 is an existing independent chromatic tuner; its exact comparison remains open. The project VST3/TONE3000 integrations remain disabled. DAT-06 already tracks local diagnostics; first-run onboarding, local preset sharing, and update notices remain open.",
        "documentation": f"README.md and IMPLEMENTATION_CHECKLIST.md additions are published in {DOC_COMMIT}; make -s test-docs verifies 326 source requirements / 354 rows.",
        "license_boundary": "ToneGrid application code is AGPL-3.0-only. NAM captures, IRs, lessons, logos, presets, plugins, and other third-party content keep their own terms. No source code or assets were copied or saved.",
    },
    "remaining": copy.deepcopy(REMAINING),
    "official_sources": {"urls": SOURCES},
    "source_urls": SOURCES,
    "qualification": "Directory/tree metadata proves module existence; exact pinned text was read for the tuner, TONEX, replacement, update, diagnostics, onboarding, and preset sharing. This is a feature inventory, not a parity, security certification, audio-quality, or implementation claim.",
    "documentation_commit": DOC_COMMIT,
    "status": CHECKPOINT_STATUS,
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
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or not isinstance(latest, dict):
        raise ValueError("current checkpoint and latest audit must remain objects")
    current_name = current.get("name")
    if not isinstance(current_name, str) or not current_name or current_name != latest.get("name"):
        raise ValueError("current checkpoint and latest audit no longer match")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def require_published_docs() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", DOC_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source adoption roadmap")
    return matches[0]


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate extended ToneGrid inventory records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing extended ToneGrid inventory record differs")
    return matches[0]


def append_exact(value: str, addition: str, description: str) -> str:
    if addition in value:
        return value
    return value.rstrip() + addition


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    existing = matching_record(source)
    result = copy.deepcopy(source)
    target = roadmap(result)

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    previous = verification.get("extended_whole_tree_inventory")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing extended inventory verification differs")
    verification["extended_whole_tree_inventory"] = CHECKPOINT_STATUS

    remaining = target.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining work must remain a string list")
    if existing is None:
        for task in REMAINING:
            if task not in remaining:
                remaining.append(task)

    status = target.get("status")
    if not isinstance(status, str):
        raise ValueError("ToneGrid roadmap status must remain a string")

    if existing is None:
        target["status"] = append_exact(status, STATUS_APPENDIX, "extended inventory status")
        records(result).insert(0, copy.deepcopy(RECORD))
    if result != source:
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

    require_published_docs()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if args.action == "verify":
        if build_updated_state(state) != state:
            raise ValueError("extended ToneGrid inventory is not fully recorded")
        print(
            f"Verified extended ToneGrid inventory; completed={len(records(state))}, "
            f"queue={len(state['next_research'])}, independent cursors preserved."
        )
        return 0

    updated = build_updated_state(state)
    if updated == state:
        print("Extended ToneGrid inventory is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published documentation commit: {DOC_COMMIT}")
        print(f"will add one checkpoint ({len(records(state))} -> {len(records(updated))})")
        print(f"will add {len(REMAINING)} scoped follow-up items to the ToneGrid roadmap")
        print("will preserve previous/current/latest state, both cursors, and all 19 queued items")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded extended ToneGrid whole-tree inventory from {SOURCE_REVISION}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
