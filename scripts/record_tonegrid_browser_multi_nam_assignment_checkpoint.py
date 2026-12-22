#!/usr/bin/env python3
"""Record published target-stage assignment for two-slot browser NAM presets."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile

import record_tonegrid_browser_multi_nam_preset_library_checkpoint as library

ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-22"
NAME = "ToneGrid source adoption — selected-stage browser NAM library assignment"
IMPLEMENTATION_COMMIT = "c93273ebf091cb18a148d1628aaa946d8c1d7396"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"

STATUS = (
    f"Browser target-stage assignment is published in {IMPLEMENTATION_COMMIT}. "
    "HeadlessChrome 151 verifies exact-hash assignment to slot two after reload, "
    "preflight of every existing attachment and the selected model, rejection of "
    "corrupted stored bytes before mutation, unchanged slot-one hash/provenance, "
    "and preservation of the source record. The new copy reuses stored model "
    "bytes and still requires explicit stopped-only restore. Only one supported "
    "local A2 capture is available; distinct-model playback is not established."
)
PROJECT_APPENDIX = (
    " The browser library now assigns a verified local model to one explicitly "
    "selected stage in a saved one- or two-stage NAM preset copy. Before writing, "
    "it verifies the selected model and every existing source attachment by exact "
    "hash; the untouched stage, its provenance and bytes, and the source preset "
    "remain unchanged. Shared asset IDs split only in the new copy. Model-specific "
    "settings reset only on the selected stage."
)
DOC_APPENDIX = (
    " Browser assignment offers stable target-stage choices for one- and "
    "two-stage presets. The reloaded HeadlessChrome route verifies slot-two "
    "assignment, stale-asset rejection before mutation, the unchanged slot-one "
    "hash/provenance and source record, and removal of the independent copy."
)
OLD_REMAINING_SUFFIX = library.NEW_REMAINING_SUFFIX
NEW_REMAINING_SUFFIX = (
    " The browser saves/restores up to two exact-hash NAM stage references and "
    "assigns a verified local model to one chosen stage in a new one- or "
    "two-stage preset copy, preserving the unselected stage and source record. "
    "Only one supported local A2 capture is available; distinct-model playback "
    "and lower-power-device callback deadlines remain unverified. Full graph "
    "editing, cross-host library parity, and Android app integration remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": f"ToneGrid source revision {TONEGRID_REVISION}; HeadlessChrome 151 with the local browser NAM library.",
    "feature": "Assign another exact-hash local model to a chosen NAM stage in a new one- or two-stage browser preset copy.",
    "category": "browser NAM preset/model library target-stage assignment",
    "documented_controls": "The library presents a stable target choice for every attached NAM stage and keeps assignment separate from active playback.",
    "project_controls": {
        "target_and_copy": "Assignment re-reads the source record and resolves the requested stable stage ID. It creates a separate copy bound to the selected local model and preserves the original record.",
        "exact_hash_and_untouched_stage": "Before mutation, every source attachment and the selected model are read and hashed. The unselected stage keeps its hash, provenance, byte reference, and controls. If two stages shared one asset ID, only the copy receives a new asset ID for its selected stage.",
        "defaults_and_restore": "Model-specific settings reset only on the assigned stage. Creating a copy does not change active audio; later restore retains the stopped-playback requirement and bypassed startup.",
        "audio_boundary": "Assignment and hashing stay on the control path. This adds 0% callback DSP, 0 B callback audio memory, no effect stage, no endpoint conversion, and no inter-effect PCM conversion.",
    },
    "verification": {
        "browser": "`make -s web-check-preset-library-syntax web-test-preset-library` passes. HeadlessChrome verifies slot-two assignment after reload, exact-hash source/model preflight, corrupt-byte rejection before mutation, preservation of slot-one hash/provenance and source preset, and independent copy deletion.",
        "regressions": "`make -s web-test-preset-share web-test-nam-model-worklet-current web-test-effect-switch-continuity-cached web-test-onboarding` passes; existing restore and effect/scene handoffs retain the shared Worklet and 256-frame no-silent-block transitions.",
        "resources": "Assignment is storage/control work with no callback DSP or added audio memory. No new effect DSP is introduced, so no marginal effect CPU percentage applies. Distinct-model playback is not claimed because only the local A2 capture is available.",
        "documentation": "`make -s test-docs` verifies 325 source requirements / 354 tracked rows; both browser locale JSON files parse and `git diff --check` passes.",
    },
    "remaining": [
        "Validate playback and memory using two distinct supported local NAM captures; only one A2 capture is currently available.",
        "Complete full browser graph authoring and native/browser/Windows library parity.",
        "Integrate the saved-stage library into an Android application path and validate target devices.",
        "Perform physical listening and sustained callback timing on target devices.",
    ],
    "official_sources": {"urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/UserPedalLibrary.h",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Content/Presets/PresetTransaction.h",
    ]},
    "source_urls": [f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}"],
    "qualification": "This is an independently authored browser library extension based on pinned source behavior. No ToneGrid code, app assets, models, presets, or content were copied. Storage fixtures do not establish distinct-model audio playback.",
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def require_synced_main() -> None:
    if git("symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    if git("remote", "get-url", "origin") not in {
        "ssh://git@github.com/kokizzu/multifx.git",
        "git@github.com:kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx",
    }:
        raise ValueError("origin is not kokizzu/multifx")
    refs = [git("rev-parse", ref) for ref in ("HEAD", "origin/main", "FETCH_HEAD")]
    if len(set(refs)) != 1:
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def append_once(target: dict[str, object], key: str, appendix: str) -> None:
    value = target.get(key)
    if not isinstance(value, str):
        raise ValueError(f"ToneGrid roadmap {key} must remain a string")
    if appendix not in value:
        if appendix.strip() in value:
            raise ValueError(f"partial target-stage assignment update in {key}")
        target[key] = value.rstrip() + appendix


def update_remaining(target: dict[str, object]) -> None:
    items = target.get("remaining")
    if not isinstance(items, list) or any(not isinstance(item, str) for item in items):
        raise ValueError("ToneGrid roadmap remaining must remain a string list")
    prefix = library.ui.worklet.previous.NAM_REMAINING_PREFIX
    matches = [item for item in items if item.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError("expected one cross-host NAM/library remaining item")
    current = matches[0]
    if current.endswith(NEW_REMAINING_SUFFIX):
        return
    if not current.endswith(OLD_REMAINING_SUFFIX):
        raise ValueError("ToneGrid target-stage NAM remaining item changed unexpectedly")
    items[items.index(current)] = current[:-len(OLD_REMAINING_SUFFIX)].rstrip() + NEW_REMAINING_SUFFIX


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    library.ui.worklet.validate_independent_state(source)
    result = copy.deepcopy(source)
    target = library.ui.roadmap(result)
    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("ToneGrid roadmap verification must remain an object")
    if verification.get("browser_nam_two_slot_preset_library") != library.STATUS:
        raise ValueError("published two-slot browser NAM preset/library evidence is missing")
    matches = [item for item in library.ui.records(result) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser target-stage assignment records found")
    if matches and matches[0] != RECORD:
        raise ValueError("existing browser target-stage assignment record differs")
    append_once(target, "project_controls", PROJECT_APPENDIX)
    append_once(verification, "documentation", DOC_APPENDIX)
    append_once(target, "status", " " + STATUS)
    existing = verification.get("browser_nam_two_slot_assignment")
    if existing is None:
        verification["browser_nam_two_slot_assignment"] = STATUS
    elif existing != STATUS:
        raise ValueError("conflicting browser target-stage assignment evidence exists")
    update_remaining(target)
    if not matches:
        library.ui.records(result).insert(0, copy.deepcopy(RECORD))
        result["updated"] = DATE
    elif result != source:
        raise ValueError("browser target-stage assignment checkpoint is only partly recorded")
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(content)
        temporary.flush()
        os.fsync(temporary.fileno())
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_synced_main()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if action == "plan":
        print(f"published implementation: {IMPLEMENTATION_COMMIT}")
        print(f"checkpoint records: {len(library.ui.records(state))} -> {len(library.ui.records(updated))}")
        print("preserves both independent cursors and the current research queue")
        print("closes selected-stage assignment; distinct-model playback remains unverified")
    elif action == "apply":
        if updated == state:
            print("target-stage assignment checkpoint already recorded")
        else:
            write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
            print(f"recorded two-slot browser NAM target assignment {IMPLEMENTATION_COMMIT}")
    else:
        if updated != state:
            raise ValueError("browser target-stage assignment checkpoint is not recorded")
        print(
            "verified browser target-stage assignment; "
            f"records={len(library.ui.records(state))}, queue={len(state['next_research'])}, "
            "independent cursors preserved"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
