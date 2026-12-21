#!/usr/bin/env python3
"""Record the published bounded browser localization checkpoint."""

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
DATE = "2026-12-22"
NAME = "ToneGrid source adoption — bounded browser localization packs"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
IMPLEMENTATION_COMMIT = "983543b66c5958ebc07910bee4c3b307e7d3b853"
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
OLD_STATUS = "Multifx has no localization pack loader and remains English-only."
NEW_STATUS = (
    "Published project-authored English and Indonesian JSON packs, bounded user "
    "pack import, saved locale choice, system-language fallback, and safe UI-only "
    "bindings for the setup guide, top-bar entry, file chooser, and processed-play "
    f"button in {IMPLEMENTATION_COMMIT}. Most processor/preset text remains English."
)
LOCALIZATION_TASK = (
    "Add bounded project-authored localization packs with persisted choice, safe "
    "fallback, and UI-thread-only updates; do not reuse ToneGrid translation strings."
)
EXPAND_LOCALIZATION_TASK = (
    "Extend project-authored locale bindings from the setup guide to browser "
    "processor, preset, tooltip, placeholder, and menu surfaces; keep unbound "
    "strings in English until project-authored translations are verified."
)

SOURCE_URL = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_MAIN}"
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
        "Add bounded project-authored JSON locale packs, safe fallback, persistent "
        "choice, and UI-only bindings for the first-run audio setup path."
    ),
    "project_controls": {
        "built_in_packs": "web/locales/en.json and web/locales/id.json are project-authored; no ToneGrid translation strings are copied.",
        "user_import": "Up to eight custom packs; each input is capped at 16 KiB and aggregate localStorage data at 64 KiB. Schema, locale IDs, names, exact message keys, and message lengths are checked before selection.",
        "fallback": "Use a valid saved locale first, otherwise negotiate navigator.languages and fall back to English. Missing custom messages use English; malformed imports preserve the last valid pack.",
        "rendering": "The top-bar entry, file chooser, processed-playback button, setup guide, labels, ARIA names, titles, and placeholders use text/attribute bindings on the browser UI thread.",
        "surface_limit": "Processor and preset strings outside the setup guide and two audio controls remain English; broader binding is a follow-up.",
        "audio_callback": "0% callback DSP, 0 B callback audio memory, no endpoint/inter-effect conversion, and no effect latency.",
    },
    "verification": {
        "automated": (
            "`make -s web-test-onboarding` passes 10 Node tests plus the isolated "
            "HeadlessChrome flow for system/saved language, user JSON import, size "
            "and count bounds, partial fallback, malformed-pack retention, safe text, "
            "keyboard dismissal, reload persistence, and zero AudioContext creation."
        ),
        "docs": "`make -s test-docs` verifies 325 source requirements and 354 tracked rows; `git diff --check` passes.",
        "publication": f"Implementation {IMPLEMENTATION_COMMIT} is published on origin/main.",
        "manual": "A human visual, screen-reader, and custom-pack check in the production browser page remains outstanding.",
    },
    "remaining": [EXPAND_LOCALIZATION_TASK],
    "official_sources": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_MAIN}",
            *[f"{SOURCE_URL}/{path}" for path in LOCALIZATION_PATHS],
        ]
    },
    "qualification": (
        "This is an independently authored subset, not ToneGrid UI or translation "
        "parity. ToneGrid application source is AGPL-3.0-only; no source code, "
        "translation strings, or assets were copied. Browser storage may be disabled; "
        "the current page still changes locale and reports that it cannot persist."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "The browser setup localization slice is published and automated checks pass. "
        "Most processor/preset strings remain English, and human browser/accessibility "
        "checks remain outstanding."
    ),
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


def validate_shape(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        record = state.get(key)
        if not isinstance(record, dict) or record.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before recording localization")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("the active research base changed; inspect before recording")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        records = state.get(key)
        if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
            raise ValueError(f"{key} must remain a list of checkpoint objects")


def update_record_list(records: list[dict[str, object]]) -> None:
    matches = [item for item in records if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError(f"duplicate {NAME} records found")
    if matches:
        if matches[0] != RECORD:
            raise ValueError(f"existing {NAME} record differs; inspect it")
        return
    records.insert(0, copy.deepcopy(RECORD))


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_shape(source)
    result = copy.deepcopy(source)
    completed = result["completed_checkpoints"]
    active = result["active_goal_checkpoints"]
    roadmap = unique_record(completed, ROADMAP_NAME)
    inventory = roadmap.get("source_inventory")
    if not isinstance(inventory, dict):
        raise ValueError("ToneGrid source inventory is missing")
    if inventory.get("revision") != TONEGRID_MAIN or inventory.get("tree") != TONEGRID_TREE:
        raise ValueError("pinned ToneGrid source changed; re-audit before updating")
    extensions = inventory.get("source_extensions")
    if not isinstance(extensions, dict):
        raise ValueError("ToneGrid source extensions are missing")
    localization = extensions.get("localization")
    if not isinstance(localization, dict):
        raise ValueError("pinned localization source finding is missing")
    if localization.get("paths") != LOCALIZATION_PATHS or localization.get("blob_shas") != LOCALIZATION_BLOBS:
        raise ValueError("pinned ToneGrid localization source changed; re-audit before updating")
    if localization.get("project_status") not in (OLD_STATUS, NEW_STATUS):
        raise ValueError("existing localization project status differs; inspect before updating")

    remaining = roadmap.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining tasks must remain a string list")
    task_matches = [item for item in remaining if item == LOCALIZATION_TASK]
    if len(task_matches) > 1:
        raise ValueError("duplicate localization roadmap task found")
    checkpoint_matches = [item for item in completed if item.get("name") == NAME]
    if len(checkpoint_matches) > 1:
        raise ValueError("duplicate localization checkpoint found")
    if checkpoint_matches and task_matches:
        raise ValueError("localization checkpoint exists while its task remains open")
    if not checkpoint_matches and len(task_matches) != 1:
        raise ValueError("expected exactly one open localization roadmap task")
    followup_matches = [item for item in remaining if item == EXPAND_LOCALIZATION_TASK]
    if len(followup_matches) > 1:
        raise ValueError("duplicate broader localization task found")

    localization["project_status"] = NEW_STATUS
    roadmap["remaining"] = [item for item in remaining if item != LOCALIZATION_TASK]
    if not followup_matches:
        roadmap["remaining"].append(EXPAND_LOCALIZATION_TASK)
    update_record_list(completed)
    update_record_list(active)
    result["updated"] = DATE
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
    parser.add_argument("stage", choices=("plan", "apply", "verify"))
    stage = parser.parse_args().stage
    require_published_implementation()
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(current)
    if stage == "plan":
        print(f"Record: {NAME}")
        print(f"Published implementation: {IMPLEMENTATION_COMMIT}")
        print(f"Completed records: {len(current['completed_checkpoints'])} -> {len(updated['completed_checkpoints'])}")
        print(f"Active records: {len(current['active_goal_checkpoints'])} -> {len(updated['active_goal_checkpoints'])}")
        print("Close only the completed setup-localization gap; preserve broader UI work and both independent cursors.")
        return 0
    if stage == "verify":
        if updated != current:
            raise ValueError("ToneGrid browser localization checkpoint is not recorded")
        print(f"Verified {NAME}; independent research queues and cursors remain preserved.")
        return 0
    if updated != current:
        write_state_atomically(updated)
    print(f"Recorded {NAME} from implementation {IMPLEMENTATION_COMMIT}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
