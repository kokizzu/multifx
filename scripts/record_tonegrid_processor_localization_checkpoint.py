#!/usr/bin/env python3
"""Record the published browser processor/preset localization slice."""

from __future__ import annotations

import argparse
import copy
from datetime import date
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-22"
NAME = "ToneGrid source adoption — browser processor and preset localization"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
IMPLEMENTATION_COMMIT = "091dfcf5f09839731432bdd9c1806b2b452fffb7"
TONEGRID_MAIN = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
LOCALIZATION_PATHS = [
    "Source/Shared/Localization/Language.h",
    "Source/Shared/Localization/Language.cpp",
    "Source/Shared/Localization/LanguageUI.h",
]
LOCALIZATION_BLOBS = [
    "ce23eace0cb7b1850b64c73f85800af62d22ec02",
    "6ebaf68f3535e1babd764667f987dc3d6a3208da",
    "65fc70f2665856122bc0ff7cd3533c7faad686d1",
]
PREVIOUS_STATUS = (
    "Published project-authored English and Indonesian JSON packs, bounded user "
    "pack import, saved locale choice, system-language fallback, and safe UI-only "
    "bindings for the setup guide, top-bar entry, file chooser, and processed-play "
    f"button in 983543b66c5958ebc07910bee4c3b307e7d3b853. Most processor/preset text remains English."
)
CURRENT_TASK = (
    "Extend project-authored locale bindings from the setup guide to browser "
    "processor, preset, tooltip, placeholder, and menu surfaces; keep unbound "
    "strings in English until project-authored translations are verified."
)
NEXT_TASK = (
    "Finish project-authored browser localization for effect parameter controls, "
    "dynamic status/options, session/editor screens, and remaining preset/share "
    "text. Reapply locale changes without replacing live UI state and verify every "
    "bound production key in both built-in packs; native and Android localization "
    "remain open."
)
CURRENT_STATUS = (
    "Published project-authored English and Indonesian translations for processor "
    "category/search controls, signal and tempo/modulation controls, scene controls, "
    "pedal-skin setup, local preset/NAM library controls, and static MIDI controls "
    f"in {IMPLEMENTATION_COMMIT}. Production bindings are checked against both "
    "built-in packs. Effect parameters, dynamic statuses/options, session/editor "
    "screens, remaining preset/help text, and native/platform localization remain open."
)
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "ToneGrid source adoption / browser localization",
    "source_revision": {
        "branch": "main",
        "commit": TONEGRID_MAIN,
        "tree": TONEGRID_TREE,
        "paths": LOCALIZATION_PATHS,
        "blob_shas": LOCALIZATION_BLOBS,
        "verified_at": DATE,
    },
    "feature": (
        "Extend project-authored localization to browser processor discovery, "
        "signal and scene controls, pedal-skin controls, local preset/NAM library, "
        "and static MIDI controls."
    ),
    "project_controls": {
        "translated_surfaces": [
            "Processor category menu, search label and placeholder, signal controls, and tap controls/tooltips.",
            "Effect-scene actions and pedal-skin controls.",
            "Local preset/NAM library and static MIDI controls.",
        ],
        "built_in_packs": "English and Indonesian are project-authored. Every data-locale key in web/index.html is checked against both packs.",
        "fallback_and_storage": "User packs remain bounded and partial packs fall back to English; malformed packs keep the last valid selection.",
        "callback_boundary": "UI text and attribute updates stay on the browser control thread; 0% callback DSP, 0 B callback audio memory, no endpoint conversion, and no effect latency.",
        "remaining": "Effect parameter controls, dynamic status/options, session/editor screens, remaining preset/help text, and native/platform localization are still open.",
    },
    "verification": {
        "automated": (
            "make -s web-test-onboarding passes 11 Node tests and the HeadlessChrome "
            "binding/import/fallback/accessibility/audio-isolation flow. "
            "make -s web-test-preset-library passes the local IndexedDB library flow; "
            "make -s web-test-pedal-skins passes 5 Node tests and HeadlessChrome; "
            "make -s web-test-midi-controller passes 8 Node tests and HeadlessChrome."
        ),
        "docs": "make -s test-docs verifies 325 source requirements and 354 tracked rows; git diff --check passes.",
        "publication": f"Implementation {IMPLEMENTATION_COMMIT} is published on origin/main.",
        "manual": "Production-page visual layout, screen-reader use, and custom partial locale-pack behavior still need human review.",
    },
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            *[
                f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}/{path}"
                for path in LOCALIZATION_PATHS
            ],
        ]
    },
    "qualification": (
        "This is an independently authored UI subset, not ToneGrid translation, "
        "code, DSP, or platform parity. ToneGrid application code is AGPL-3.0-only; "
        "no source code, translation strings, or assets were copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CURRENT_STATUS,
    "remaining": [NEXT_TASK],
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def unique_record(records: list[dict[str, object]], name: str) -> dict[str, object]:
    matches = [item for item in records if item.get("name") == name]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one {name} record")
    return matches[0]


def add_record_once(records: list[dict[str, object]]) -> None:
    matches = [item for item in records if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError(f"duplicate {NAME} records found")
    if matches and matches[0] != RECORD:
        raise ValueError(f"existing {NAME} record differs; inspect it")
    if not matches:
        records.insert(0, copy.deepcopy(RECORD))


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(source)
    completed = result.get("completed_checkpoints")
    active = result.get("active_goal_checkpoints")
    if not isinstance(completed, list) or any(not isinstance(item, dict) for item in completed):
        raise ValueError("completed_checkpoints must be a list of objects")
    if not isinstance(active, list) or any(not isinstance(item, dict) for item in active):
        raise ValueError("active_goal_checkpoints must be a list of objects")
    queue = result.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(result.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    for key in ("current_checkpoint", "latest_audit"):
        if not isinstance(result.get(key), dict):
            raise ValueError(f"{key} must remain an object")

    roadmap = unique_record(completed, ROADMAP_NAME)
    inventory = roadmap.get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != TONEGRID_MAIN or inventory.get("tree") != TONEGRID_TREE:
        raise ValueError("pinned ToneGrid source changed; re-audit before updating")
    extensions = inventory.get("source_extensions")
    localization = extensions.get("localization") if isinstance(extensions, dict) else None
    if not isinstance(localization, dict):
        raise ValueError("pinned localization source finding is missing")
    if localization.get("paths") != LOCALIZATION_PATHS or localization.get("blob_shas") != LOCALIZATION_BLOBS:
        raise ValueError("pinned ToneGrid localization source changed; re-audit before updating")

    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining tasks must remain a string list")
    task_count = remaining.count(CURRENT_TASK)
    next_count = remaining.count(NEXT_TASK)
    current_status = localization.get("project_status")
    existing_records = [item for item in completed if item.get("name") == NAME]
    if len(existing_records) > 1:
        raise ValueError(f"duplicate {NAME} records found")
    already_recorded = bool(existing_records)
    if already_recorded:
        if existing_records[0] != RECORD or task_count != 0 or current_status != CURRENT_STATUS:
            raise ValueError("existing localization checkpoint state differs; inspect it")
    elif task_count != 1 or current_status != PREVIOUS_STATUS:
        raise ValueError("expected one open localization task with the previous recorded status")
    if next_count > 1:
        raise ValueError("duplicate remaining localization task found")

    if not already_recorded:
        roadmap["remaining"] = [item for item in remaining if item != CURRENT_TASK]
        if not next_count:
            roadmap["remaining"].append(NEXT_TASK)
        localization["project_status"] = CURRENT_STATUS
        history = roadmap.get("status_history")
        if not isinstance(history, list) or any(not isinstance(item, (dict, str)) for item in history):
            raise ValueError("roadmap status_history must remain a list of objects or legacy strings")
        if not any(
            isinstance(item, dict) and item.get("date") == DATE and item.get("status") == CURRENT_STATUS
            for item in history
        ):
            history.append({"date": DATE, "status": CURRENT_STATUS})
        roadmap["status_checked_at"] = DATE

    add_record_once(completed)
    add_record_once(active)
    updated = result.get("updated")
    try:
        current_date = date.fromisoformat(updated) if isinstance(updated, str) else date.fromisoformat(DATE)
    except ValueError as error:
        raise ValueError("research-state updated must be an ISO date") from error
    result["updated"] = max(current_date, date.fromisoformat(DATE)).isoformat()
    return result


def require_published_implementation() -> None:
    if git("symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def write_state_atomically(state: dict[str, object]) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{STATE_PATH.name}.", suffix=".tmp", dir=STATE_PATH.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as output:
            json.dump(state, output, ensure_ascii=False, indent=2)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, STATE_PATH)
        directory_fd = os.open(STATE_PATH.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except BaseException:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("plan", "apply", "verify", "test"))
    stage = parser.parse_args().stage
    if stage == "test":
        subprocess.run(
            ["python3", str(ROOT / "scripts" / "test_tonegrid_processor_localization_checkpoint.py")],
            cwd=ROOT,
            check=True,
        )
        return 0
    require_published_implementation()
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(current)
    if stage == "plan":
        print(f"Record: {NAME}")
        print(f"Published implementation: {IMPLEMENTATION_COMMIT}")
        print(f"Completed records: {len(current['completed_checkpoints'])} -> {len(updated['completed_checkpoints'])}")
        print(f"Active records: {len(current['active_goal_checkpoints'])} -> {len(updated['active_goal_checkpoints'])}")
        print("Close only the published static browser localization slice; preserve remaining localization and all independent research cursors.")
        return 0
    if stage == "verify":
        if updated != current:
            raise ValueError("ToneGrid processor/preset localization checkpoint is not recorded")
        print(f"Verified {NAME}; current audit and both independent cursors are preserved.")
        return 0
    if updated != current:
        write_state_atomically(updated)
    print(f"Recorded {NAME} from implementation {IMPLEMENTATION_COMMIT}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
