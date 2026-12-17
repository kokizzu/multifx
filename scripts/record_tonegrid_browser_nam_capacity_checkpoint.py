#!/usr/bin/env python3
"""Record the nine-model browser NAM sidecar limit in research-state.json."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess

import record_tonegrid_browser_nam_assets_checkpoint as nam_assets


ROOT = nam_assets.ROOT
STATE_PATH = nam_assets.STATE_PATH
DATE = "2026-12-18"
NAME = "ToneGrid source adoption — nine-model browser NAM sidecar capacity"
IMPLEMENTATION_COMMIT = "54b8f58290725af74667396f7ff8a7167552b54c"
TONEGRID_REVISION = nam_assets.TONEGRID_REVISION
SOURCE_BASE = nam_assets.SOURCE_BASE
ROADMAP_NAME = nam_assets.ROADMAP_NAME

PROJECT_CONTROLS_APPENDIX = (
    " The browser-local NAM attachment sidecar now accepts up to nine unique "
    "user-supplied models, while retaining the 16 MiB per-file and 64 MiB "
    "aggregate bounds. Each attachment is keyed by exact SHA-256 and remains "
    "separate from portable preset/share JSON. This is a storage limit only; "
    "it does not run nine NAM engines at once or bundle ToneGrid captures."
)
STATUS_APPENDIX = (
    f" The nine-model local NAM attachment limit is published in {IMPLEMENTATION_COMMIT}; "
    "the independent sidecar stores user files and does not add a DSP stage, "
    "audio buffer, or endpoint conversion."
)
DOCUMENTATION_APPENDIX = (
    " The browser-local NAM sidecar supports up to nine unique user files, "
    "16 MiB each / 64 MiB aggregate; a ninth file is accepted, a tenth is "
    "rejected without partial preset or model writes, and the exact cumulative "
    "quota is tested without allocating a 64 MiB fixture. This changes only "
    "IndexedDB storage limits, not the DSP callback, audio-chain memory, audio "
    "buffers, or endpoint PCM conversion."
)
CHECKPOINT_STATUS = (
    f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published and freshly "
    "verified on upstream main at zero ahead/behind. `make -s "
    "web-test-preset-library` passes HeadlessChrome 151: nine distinct user "
    "models are accepted, a tenth is rejected without partial writes, duplicate "
    "model hashes share storage, last-reference deletion prunes only that model, "
    "and the aggregate 64 MiB boundary rejects an additional 8-byte model when "
    "the indexed usage is exactly at the limit. The quota fixture uses metadata "
    "only rather than allocating 64 MiB. v1-to-v2 migration, reload persistence, "
    "16-preset/1 MiB limits, corrupt-hash rejection, explicit stopped-playback "
    "restore, and zero network/device/AudioContext calls also pass. One run's "
    "8-byte save/open/restore wall times were 10.795/10.285/10.375 ms; these are "
    "browser/UI/storage times, not DSP callback cost. Raising the count limit "
    "adds 0% callback DSP, 0 audio-chain bytes, no audio buffers, and no PCM "
    "conversions; browser-specific storage quotas and temporary peak storage/RSS "
    "remain unmeasured. `make -s test-docs` verifies 326 source requirements / "
    "354 tracked rows, and `git diff --check` passes. No ToneGrid models or "
    "captures are bundled."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; this checkpoint "
        "changes only Multifx's local browser-storage bound for user files."
    ),
    "feature": (
        "Raise the unique browser-local NAM attachment limit to nine while "
        "preserving the 16 MiB per-file and 64 MiB aggregate bounds."
    ),
    "category": "bounded browser NAM asset storage",
    "documented_controls": (
        "The pinned source has nine named NAM capture identities. Their files "
        "remain separately licensed content; this checkpoint neither identifies "
        "user files with those captures nor copies or bundles them."
    ),
    "project_controls": (
        "The browser sidecar accepts up to nine unique user-supplied model files, "
        "16 MiB per file and 64 MiB total, keyed by exact SHA-256. Hash deduplication, "
        "preset references, explicit restore, and last-reference cleanup remain. "
        "This does not mean nine simultaneous NAM engines or portable preset assets."
    ),
    "verification": {
        "browser_library": CHECKPOINT_STATUS,
        "audio_resources": (
            "Only the IndexedDB asset-count bound changes. There is no DSP callback "
            "work, added audio-chain memory, audio buffer, or endpoint conversion. "
            "Model restore and temporary browser memory are measured separately."
        ),
        "documentation": (
            "README.md and IMPLEMENTATION_CHECKLIST.md record the nine-user-model "
            "bound and preserve the original four-model checkpoint as historical "
            "evidence. `make -s test-docs` verifies 326 requirements / 354 rows."
        ),
    },
    "remaining": [
        "Apply saved preset-to-model references through a validated preset graph transaction; live replacement remains blocked on shared-WASM ownership and off-thread prepare/retire support.",
        "Complete supported 13-slot graph and parameter coverage across native, browser/WASM, Windows, Linux, and Android.",
        "Add native cross-platform NAM libraries and controller assignments with path confinement, exact hashes, and explicit review.",
        "Manual listening, physical audio-device, accessibility, and target-device performance checks remain open.",
    ],
    "official_sources": {
        "urls": [
            f"{SOURCE_BASE}/Source/Content/Presets/RigState.h",
            f"{SOURCE_BASE}/Source/Content/Amps/NamLibraryService.h",
            f"{SOURCE_BASE}/LICENSING.md",
            f"{SOURCE_BASE}/CONTENT.md",
        ]
    },
    "source_urls": [
        f"{SOURCE_BASE}/tree/{TONEGRID_REVISION}",
        f"{SOURCE_BASE}/Source/Content/Presets/RigState.h",
        f"{SOURCE_BASE}/Source/Content/Amps/NamLibraryService.h",
        f"{SOURCE_BASE}/LICENSING.md",
        f"{SOURCE_BASE}/CONTENT.md",
    ],
    "qualification": (
        "This independently authored storage limit does not copy ToneGrid source, "
        "preset formats, NAM captures, presets, IRs, artwork, or lessons. It "
        "supports user-supplied local files only. It does not implement nine-model "
        "DSP, live model swapping, portable external assets, or full library parity."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
}


def records(state: dict[str, object]) -> list[dict[str, object]]:
    return nam_assets.records(state)


def roadmap(state: dict[str, object]) -> dict[str, object]:
    return nam_assets.roadmap(state)


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate nine-model NAM-capacity records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing nine-model NAM-capacity record differs")
    return matches[0]


def require_published_implementation() -> None:
    nam_assets.require_published_implementation()
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def append_once(target: dict[str, object], key: str, appendix: str) -> None:
    value = target.get(key)
    if not isinstance(value, str):
        raise ValueError(f"ToneGrid roadmap {key} must remain a string")
    if appendix not in value:
        if appendix.strip() in value:
            raise ValueError(f"partial NAM-capacity update in roadmap {key}")
        target[key] = value.rstrip() + appendix


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    result = nam_assets.build_updated_state(source)
    existing = matching_record(result)
    result = copy.deepcopy(result)
    target = roadmap(result)
    append_once(target, "project_controls", PROJECT_CONTROLS_APPENDIX)
    append_once(target, "status", STATUS_APPENDIX)
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    previous = verification.get("browser_nam_capacity_nine")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing nine-model NAM-capacity verification differs")
    verification["browser_nam_capacity_nine"] = CHECKPOINT_STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("ToneGrid roadmap documentation must remain a string")
    append_once(verification, "documentation", DOCUMENTATION_APPENDIX)
    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if build_updated_state(state) != state:
        raise ValueError("published nine-model NAM-capacity checkpoint is not recorded")
    print(
        "Verified published nine-model NAM-capacity checkpoint; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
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
        print("Nine-model NAM-capacity checkpoint already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            f"will prepend one checkpoint ({len(records(state))} -> "
            f"{len(records(updated))}) and append only the browser NAM capacity "
            "verification"
        )
        print(
            "will preserve the original four-model evidence, all prior records, "
            "the current Fractal checkpoint, both research cursors, and all 19 "
            "queued independent models"
        )
    elif args.action == "apply":
        nam_assets.preset_library.preset_v2.v3.v2.write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded nine-model NAM capacity implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
