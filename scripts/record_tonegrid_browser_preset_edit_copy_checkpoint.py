#!/usr/bin/env python3
"""Record browser saved-preset edit-copy support in the ToneGrid ledger."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

import record_tonegrid_browser_preset_library_checkpoint as preset_library


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-22"
NAME = "ToneGrid source adoption — browser saved-preset edit copies"
IMPLEMENTATION_COMMIT = "2e137c4b85347f1e234e1f7f63e930887988a7cc"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"

OLD_REMAINING = (
    "Complete cross-host NAM preset/library integration: native, Windows, and "
    "Linux saved graphs resolve supported user assets under canonical roots, "
    "and browser IndexedDB can persist exact-hash A2 attachments for its "
    "supported native-v2–v10 subset. Full graph editing, broader model-shape "
    "coverage, post-import edit persistence, asset-copy/portable packaging, "
    "safe live replacement, Android integration, and cross-host library parity "
    "remain incomplete. Keep loading/retirement off callback and measure "
    "overlap memory/CPU and no-gap transitions. Native preset NAM stage v2 now "
    "persists Full/Lite for compatible SlimmableModel A2 files by exact "
    "AssetRef SHA-256 and applies the choice before prewarm; the browser/WASM "
    "selector and preset round-trip are published in "
    "df247e01f39c421391d9fab49912b81110a2665f."
)
NEW_REMAINING = (
    "Complete cross-host NAM preset/library integration: native, Windows, and "
    "Linux saved graphs resolve supported user assets under canonical roots, "
    "and browser IndexedDB can persist exact-hash A2 attachments for its "
    "supported native-v2–v10 subset. Validated edits to supported browser "
    "preset base and scene parameters now save as a separate local copy. Full "
    "graph editing, broader model-shape coverage, asset-copy/portable "
    "packaging, safe live replacement, Android integration, and cross-host "
    "library parity remain incomplete. Keep loading/retirement off callback "
    "and measure overlap memory/CPU and no-gap transitions. Native preset NAM "
    "stage v2 now persists Full/Lite for compatible SlimmableModel A2 files by "
    "exact AssetRef SHA-256 and applies the choice before prewarm; the "
    "browser/WASM selector and preset round-trip are published in "
    "df247e01f39c421391d9fab49912b81110a2665f."
)

STATUS = (
    f"Browser save now captures validated supported base and active-scene "
    f"edits into a distinct local preset copy in {IMPLEMENTATION_COMMIT}. "
    "HeadlessChrome verifies reload persistence, unchanged source data, "
    "exact-hash NAM references and provenance, invalid-state rejection before "
    "IndexedDB mutation, and opt-in model bytes. Production local-guitar NAM "
    "and effect/scene switch tests pass with zero silent audible transition "
    "blocks and no AudioWorklet restart. The Float32 chain uses one PCM decode "
    "at ingress and one PCM encode at egress, with no inter-effect conversions. "
    "The edit-copy path adds no DSP callback work, callback audio memory, or "
    "audio conversions. Temporary JavaScript snapshot/serialization memory and "
    "control-path CPU are unmeasured; full browser graph editing remains open."
)
PROJECT_APPENDIX = (
    " Browser save now requests a synchronous snapshot from the owner of the "
    "currently loaded preset. Supported live base and active-scene parameter "
    "changes are merged into a separate validated document before any "
    "IndexedDB transaction; unsupported schema fields fail closed. The source "
    "record remains unchanged, exact-hash NAM references and provenance are "
    "preserved, and model bytes stay opt-in. This does not provide arbitrary "
    "stage-order, routing, asset, controller, or full graph editing."
)
DOCUMENTATION_APPENDIX = (
    " Browser Save captures supported post-open base and active-scene edits "
    "into a new local copy. HeadlessChrome tests verify reopen after reload, "
    "source preservation, exact-hash NAM provenance, rejection before storage "
    "mutation, and model-byte opt-in. The same Worklet and prepared graph "
    "handoff remain in use; no silent blocks, restart, callback DSP, callback "
    "audio memory, or per-effect PCM conversions are added. Browser callback "
    "CPU and temporary snapshot heap are unmeasured."
)
STATUS_APPENDIX = (
    f" Browser Save now retains supported post-open base/scene edits in a new "
    f"validated local copy ({IMPLEMENTATION_COMMIT}); full graph editing, "
    "controllers, arbitrary assets/routing, and native platform library parity "
    "remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public main revision {TONEGRID_REVISION}; HeadlessChrome 151 "
        "and local prerecorded 48 kHz stereo Guitar-TECHS DI."
    ),
    "feature": (
        "Capture supported edits made after opening a browser preset and save "
        "them as a separate browser-local library copy."
    ),
    "category": "browser preset edit persistence",
    "documented_controls": (
        "The pinned ToneGrid README and UserPedalLibrary source document the "
        "local preset/library workflow; they do not specify this browser "
        "edit-snapshot mechanism or Multifx schema."
    ),
    "project_controls": (
        "The browser snapshots supported effect enable states, typed "
        "parameters, and output-DSP settings from the currently applied base "
        "or scene. It merges those values into a clone of the validated "
        "browser-supported native-v2–v11 preset and validates the complete "
        "candidate before IndexedDB mutation. Saving creates a distinct "
        "library record and preserves exact-hash NAM references/provenance; "
        "NAM file bytes remain a separate opt-in attachment. Unsupported "
        "schema fields reject the copy without changing the source."
    ),
    "verification": {
        "snapshot_merge": (
            "`make -s web-test-preset-edit-snapshot web-check-preset-library-syntax` "
            "passes three Node tests for base plus scene merge, removal of a "
            "scene override equal to the edited base, and unsupported-field "
            "rejection without source mutation."
        ),
        "indexeddb_lifecycle": (
            "`make -s web-test-preset-library` passes in HeadlessChrome 151. "
            "A base MBC Mix edit and an active-scene MBC Mix override save as a "
            "new record, survive a full reload and reopen through the importer, "
            "and leave the original IndexedDB record unchanged. Exact model "
            "hash/provenance are retained, model bytes remain opt-in, and an "
            "invalid capture creates no record. The suite also reports zero "
            "network/device requests and zero AudioContext creations."
        ),
        "audio_switch_and_boundary": (
            "`make -s web-test-nam-model-worklet-current` and `make -s "
            "web-test-effect-switch-continuity-cached` pass on local prerecorded "
            "Guitar-TECHS stereo DI. Effect, scene, saved-parameter, and NAM "
            "switches retain the same Worklet and have zero silent audible "
            "transition blocks. The NAM report explicitly confirms one "
            "PCM-to-Float32 decode at the input, one shared Float32 chain, one "
            "Float32-to-PCM encode at output, and zero conversions between "
            "effects. Native/WASAPI/Linux JACK/Android boundary/Windows switch "
            "regressions also pass through the existing prepared-graph paths."
        ),
        "resource_limits": (
            "This feature adds no effect stage, DSP callback work, callback "
            "audio memory, or PCM conversion. Browser callback CPU is not "
            "measurable with the HeadlessChrome millisecond fallback timer. "
            "Temporary JavaScript clone/serialization heap and control-path "
            "CPU are not measured."
        ),
        "documentation": (
            "README.md and IMPLEMENTATION_CHECKLIST.md describe the supported "
            "copy scope, validation, source preservation, NAM attachment "
            "qualification, and endpoint-only conversion. `make -s test-docs "
            "research-verify` passes before recording this checkpoint."
        ),
    },
    "remaining": [
        "Persist edits for arbitrary stage order, unsupported fields, assets, controllers, and full browser graph editing.",
        "Complete equivalent saved-preset library and edit workflows across native Windows, Linux, and Android.",
        "Measure temporary browser snapshot/serialization heap and run manual browser/device, accessibility, physical-audio, and listening checks.",
    ],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/README.md",
            f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/UserPedalLibrary.h",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/README.md",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/UserPedalLibrary.h",
    ],
    "qualification": (
        "This is a project-authored extension to the validated browser preset "
        "subset, not ToneGrid code or application parity. It saves supported "
        "base and scene edits only; it does not make the browser a complete "
        "graph editor. No ToneGrid presets, models, IRs, artwork, or lesson "
        "content are copied. Temporary control-path memory/CPU and manual "
        "device/audio checks remain open."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}


def update_remaining(target: dict[str, object]) -> None:
    remaining = target.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining must remain a string list")
    matches = [item for item in remaining if item == OLD_REMAINING]
    if len(matches) == 1:
        remaining[remaining.index(OLD_REMAINING)] = NEW_REMAINING
    elif len(matches) == 0 and NEW_REMAINING in remaining:
        return
    else:
        raise ValueError("expected one unchanged cross-host NAM remaining item")


def append_once(target: dict[str, object], key: str, appendix: str) -> None:
    value = target.get(key)
    if not isinstance(value, str):
        raise ValueError(f"ToneGrid roadmap {key} must remain a string")
    if appendix not in value:
        if appendix.strip() in value:
            raise ValueError(f"partial browser edit-copy note in {key}")
        target[key] = value.rstrip() + appendix


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    if preset_library.matching_record(source) is None:
        raise ValueError("published browser-local preset-library checkpoint is missing")
    source_matches = [
        item for item in preset_library.records(source) if item.get("name") == NAME
    ]
    if len(source_matches) > 1:
        raise ValueError("duplicate browser preset edit-copy records found")
    if source_matches and source_matches[0] != RECORD:
        raise ValueError("existing browser preset edit-copy record differs")
    result = copy.deepcopy(source)
    if source_matches:
        if not isinstance(source.get("updated"), str):
            raise ValueError("research-state updated timestamp must remain a string")
        result["updated"] = source["updated"]
    target = preset_library.roadmap(result)
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    previous = verification.get("browser_preset_edit_copy")
    if previous is not None and previous != STATUS:
        raise ValueError("existing browser preset edit-copy verification differs")
    verification["browser_preset_edit_copy"] = STATUS
    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("ToneGrid roadmap documentation verification must be a string")
    append_once(verification, "documentation", DOCUMENTATION_APPENDIX)
    append_once(target, "project_controls", PROJECT_APPENDIX)
    append_once(target, "status", STATUS_APPENDIX)
    update_remaining(target)

    records = preset_library.records(result)
    matches = [item for item in records if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser preset edit-copy records found")
    if matches and matches[0] != RECORD:
        raise ValueError("existing browser preset edit-copy record differs")
    if not matches:
        records.insert(0, copy.deepcopy(RECORD))
        result["updated"] = DATE
    elif result != source:
        raise ValueError("browser preset edit-copy checkpoint is only partly recorded")
    return result


def require_published_implementation() -> None:
    preset_library.require_published_implementation()
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as stream:
        temporary = Path(stream.name)
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if action == "verify":
        if updated != state:
            raise ValueError("published browser preset edit-copy checkpoint is not recorded")
        print(
            "Verified browser preset edit-copy checkpoint; "
            f"completed={len(preset_library.records(state))}, "
            f"queue={len(state['next_research'])}; independent cursors preserved."
        )
    elif updated == state:
        print("Browser preset edit-copy checkpoint is already recorded.")
    elif action == "plan":
        print(f"Implementation commit: {IMPLEMENTATION_COMMIT}")
        print(
            "Will prepend one completed record "
            f"({len(preset_library.records(state))} -> "
            f"{len(preset_library.records(updated))})."
        )
        print("Will update only the ToneGrid full-source roadmap and its browser verification.")
        print("Will preserve both independent cursors and all queued research items.")
    else:
        write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print(f"Recorded browser preset edit-copy implementation {IMPLEMENTATION_COMMIT}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
