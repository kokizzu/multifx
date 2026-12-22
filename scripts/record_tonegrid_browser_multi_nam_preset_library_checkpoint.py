#!/usr/bin/env python3
"""Record published two-slot browser NAM preset and library support."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

import record_tonegrid_browser_multi_nam_ui_checkpoint as ui

ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-22"
NAME = "ToneGrid source adoption — saved two-slot browser NAM preset/library state"
IMPLEMENTATION_COMMIT = "7a29725eaf732269fbb17e47eb138c2ee59892db"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"

STATUS = (
    f"Saved two-slot browser NAM preset/library support is published in {IMPLEMENTATION_COMMIT}. "
    "`make -s web-test-preset-library` passes HeadlessChrome checks for IndexedDB "
    "schema v4, migration of legacy single references, up to two stable stage-ID "
    "and exact-SHA-256 references, byte deduplication, and stopped-only restore. "
    "Restore hashes every referenced asset before loading either slot; a corrupt "
    "shared hash leaves both slots unchanged. `make -s web-test-nam-model-worklet-current` "
    "passes production preset/scene application with local A2 Full/Lite variants "
    "in both slots, eight 256-frame enable/bypass windows with zero silent blocks, "
    "and no Worklet restart. The audio test uses the same supported A2 capture in "
    "both slots; distinct-model playback is not verified."
)
PROJECT_APPENDIX = (
    " The browser IndexedDB library schema v4 saves up to two NAM references per "
    "preset as stable stage IDs plus exact SHA-256 and byte length. Model bytes "
    "live in a separate hash-keyed store, and duplicate hashes share one stored "
    "object. The upgrade migrates legacy single-asset records. Restore is an "
    "explicit stopped-playback action: it verifies every saved byte before either "
    "slot loads, routes each model by stable stage ID, and leaves restored models "
    "bypassed. Per-slot Full/Lite settings and scene values remain attached to "
    "their stage IDs. Assigning a new model-library entry into a selected stage "
    "of an existing two-stage preset is still single-target and remains open. "
    "Portable shares exclude NAM stages and model bytes. This storage work adds "
    "no callback DSP, audio buffer, or endpoint sample conversion."
)
DOC_APPENDIX = (
    " Saved browser presets now preserve up to two stage-specific exact-hash NAM "
    "references. IndexedDB v4 migrates legacy single references and deduplicates "
    "bytes by hash; restore validates all assets before either slot changes. "
    "Assigning a model-library entry to one chosen stage in a two-stage preset "
    "remains single-target. Production playback uses the same local A2 capture "
    "in both slots; distinct-model playback and physical target timing are open."
)
OLD_REMAINING_SUFFIX = ui.NEW_REMAINING_SUFFIX
NEW_REMAINING_SUFFIX = (
    " The browser now saves and restores up to two exact-hash NAM stage references "
    "through IndexedDB, with all-assets preflight before either slot loads. "
    "Assigning a new model-library entry into a selected stage of an existing "
    "two-stage preset remains single-target. Only one supported local A2 capture "
    "is available; distinct-model playback and lower-power-device callback "
    "deadlines remain unverified."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": f"ToneGrid source revision {TONEGRID_REVISION}; HeadlessChrome 151 and local prerecorded 48 kHz stereo Guitar-TECHS DI.",
    "feature": "Persist and restore up to two stage-bound NAM models in browser-local presets.",
    "category": "browser NAM preset and model library",
    "documented_controls": "The browser library stores at most two trailing NAM stage references. Portable preset shares remain model-free and asset-free.",
    "project_controls": (
        "IndexedDB schema v4 stores `{stageId, sha256, byteLength}` references "
        "in `namAssets` and model bytes separately in a hash-keyed store. Legacy "
        "single-reference records migrate to the plural form. Restore requires "
        "stopped playback and explicit user action; every asset is hashed before "
        "either slot loads, each model is routed by stable stage ID, and restored "
        "slots remain bypassed. The existing shared Float32 graph and endpoint-only "
        "sample conversion are unchanged."
    ),
    "verification": {
        "library_storage": (
            "`make -s web-test-preset-library` passes legacy migration, two "
            "references sharing one hash, distinct asset IDs sharing a hash, "
            "stage-specific restore, corrupt-byte rejection before partial "
            "mutation, and reference-aware deletion. Small synthetic model bytes "
            "exercise storage behavior; they are not distinct playable models."
        ),
        "production_playback": STATUS,
        "portable_share": (
            "`make -s web-test-preset-share` passes and keeps NAM stages, model "
            "references, model bytes, and controllers outside portable shares."
        ),
        "audio_boundary_and_resources": (
            "Storage and hashing run on the control path. NAM slots reuse the "
            "shared Float32 chain and add no per-effect ADC/DAC or PCM conversion. "
            "The local A2 Full/Lite pair reports 117,560 B as two 58,780 B model-"
            "memory lower bounds; the 1 ms browser timer fallback does not establish "
            "precise callback deadlines."
        ),
    },
    "remaining": [
        "Allow assignment of a verified local model-library entry to a chosen stage in an existing two-stage browser preset while preserving the other stage.",
        "Test playback and memory with two distinct supported local NAM captures; only A2 is currently available.",
        "Measure browser callback deadlines and physical playback on lower-power target devices.",
        "Complete non-browser graph/library parity and Android app integration in their separate cross-host work items.",
    ],
    "official_sources": {"urls": [f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"]},
    "source_urls": [f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"],
    "qualification": (
        "This is independently authored browser library/runtime integration; no "
        "ToneGrid code or content assets were copied. Library tests use small "
        "synthetic model bytes for storage semantics, and production playback uses "
        "the same local A2 capture in both slots. No distinct-model or physical-"
        "device result is claimed."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def require_synced_main() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected primary branch main")
    refs = [git("rev-parse", ref) for ref in ("HEAD", "origin/main", "FETCH_HEAD")]
    if len(set(refs)) != 1:
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"], cwd=ROOT, check=True, capture_output=True, text=True)


def append_once(target: dict[str, object], key: str, appendix: str) -> None:
    value = target.get(key)
    if not isinstance(value, str):
        raise ValueError(f"ToneGrid roadmap {key} must remain a string")
    if appendix not in value:
        if appendix.strip() in value:
            raise ValueError(f"partial browser two-slot library update in {key}")
        target[key] = value.rstrip() + appendix


def update_remaining(target: dict[str, object]) -> None:
    items = target.get("remaining")
    if not isinstance(items, list) or any(not isinstance(item, str) for item in items):
        raise ValueError("ToneGrid roadmap remaining must remain a string list")
    prefix = ui.worklet.previous.NAM_REMAINING_PREFIX
    matches = [item for item in items if item.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError("expected one cross-host NAM/library remaining item")
    current = matches[0]
    if current.endswith(NEW_REMAINING_SUFFIX):
        return
    if not current.endswith(OLD_REMAINING_SUFFIX):
        raise ValueError("ToneGrid two-slot NAM remaining item changed unexpectedly")
    items[items.index(current)] = current[:-len(OLD_REMAINING_SUFFIX)].rstrip() + NEW_REMAINING_SUFFIX


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    ui.worklet.validate_independent_state(source)
    result = copy.deepcopy(source)
    target = ui.roadmap(result)
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    if verification.get("browser_nam_two_slot_ui") != ui.STATUS:
        raise ValueError("published two-slot NAM UI evidence is missing or changed")
    matches = [item for item in ui.records(result) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate saved two-slot NAM library records found")
    if matches and matches[0] != RECORD:
        raise ValueError("existing saved two-slot NAM library record differs")
    append_once(target, "project_controls", PROJECT_APPENDIX)
    append_once(verification, "documentation", DOC_APPENDIX)
    append_once(target, "status", " " + STATUS)
    existing = verification.get("browser_nam_two_slot_preset_library")
    if existing is None:
        verification["browser_nam_two_slot_preset_library"] = STATUS
    elif existing != STATUS:
        raise ValueError("conflicting two-slot browser library evidence exists")
    update_remaining(target)
    if not matches:
        ui.records(result).insert(0, copy.deepcopy(RECORD))
        result["updated"] = DATE
    elif result != source:
        raise ValueError("saved two-slot NAM library checkpoint is only partly recorded")
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_synced_main()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if action == "verify":
        if updated != state:
            raise ValueError("saved two-slot NAM library checkpoint is not recorded")
        print(f"Verified saved two-slot NAM library checkpoint; records={len(ui.records(state))}; queue={len(state['next_research'])}.")
    elif updated == state:
        print("Saved two-slot NAM library checkpoint already recorded.")
    elif action == "plan":
        print(f"Implementation commit: {IMPLEMENTATION_COMMIT}")
        print(f"Will prepend one record ({len(ui.records(state))} -> {len(ui.records(updated))}).")
        print("Will preserve both research cursors and the 19-item source queue.")
        print("Will record single-target model assignment as open.")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded saved two-slot browser NAM preset/library implementation {IMPLEMENTATION_COMMIT}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
