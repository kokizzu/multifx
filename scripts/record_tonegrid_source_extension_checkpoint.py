#!/usr/bin/env python3
"""Record the pinned ToneGrid export/media/UI extension audit safely."""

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
SOURCE_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
NAME = "ToneGrid pinned-source export, media, localization, skin, and insert audit"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
SKIN_INSERT_CHECKPOINT_NAME = (
    "ToneGrid source adoption — bounded browser pedal skins and Audio Insert gate"
)
SKIN_INSERT_IMPLEMENTATION_COMMIT = "f616c5e5a7329b15f9d748a070474a7fe120837f"
PROCESSOR_LOCALIZATION_NAME = (
    "ToneGrid source adoption — browser processor and preset localization"
)
PREVIOUS_PROCESSOR_LOCALIZATION_STATUS = (
    "Published project-authored English and Indonesian translations for processor "
    "category/search controls, signal and tempo/modulation controls, scene controls, "
    "pedal-skin setup, local preset/NAM library controls, and static MIDI controls "
    "in 091dfcf5f09839731432bdd9c1806b2b452fffb7. Production bindings are checked "
    "against both built-in packs. Effect parameters, dynamic statuses/options, "
    "session/editor screens, remaining preset/help text, and native/platform "
    "localization remain open."
)
CURRENT_PROCESSOR_LOCALIZATION_STATUS = (
    "Project-authored English and Indonesian browser localization now covers "
    "processor and signal controls, 64 descriptor effect-parameter labels and "
    "choices, scene/recording statuses, the standalone session editor, post-chain "
    "output controls, Prime Rig Width, and the static Advanced Block Edit panel. "
    "Commits 091dfcf5f09839731432bdd9c1806b2b452fffb7, "
    "789dc28677a5e3caece861369e77fda9a06e4715, "
    "e00c993f5e3b56fcd8244b16e84aaa3add8afb0b, "
    "adbbbe9fc9f4576893b83a0037dbd832a8eb6ca0, and "
    "7c5df05d062a02a1e7e537721bdcdfc2329ba6fd are published on main. "
    "Remaining browser gaps are Prime Global EQ dynamic controls, Advanced Block "
    "Edit target options, source/NAM controls, and preset/share/help text; native "
    "and Android localization remain open."
)
PREVIOUS_EXPAND_LOCALIZATION_TASK = (
    "Extend project-authored locale bindings from the setup guide to browser "
    "processor, preset, tooltip, placeholder, and menu surfaces; keep unbound "
    "strings in English until project-authored translations are verified."
)
CURRENT_EXPAND_LOCALIZATION_TASK = (
    "Finish project-authored browser localization for the remaining Prime Global "
    "EQ dynamic controls, Advanced Block Edit target options, source/NAM controls, "
    "and preset/share/help text. Keep native and Android localization open."
)

SOURCE_FILES = {
    "mp3_export": {
        "path": "Source/Core/Mp3Encoder.h",
        "blob_sha": "c477b12d31d8e40c554aa96e3df9e1b06bfa4f03",
        "finding": (
            "Runs an externally supplied LAME executable at constant 256 kbit/s "
            "from an existing WAV. It stages the target, supports cancellation, "
            "opens the result for validation, and atomically commits only a valid "
            "MP3. The encoder binary is not bundled."
        ),
        "project_status": (
            "Multifx exports PCM16 WAV; MP3 input decoding in browser JAM is not "
            "MP3 encoding. Optional native encoding remains unimplemented."
        ),
    },
    "video_reference": {
        "paths": [
            "Source/Shared/Media/VideoContent.h",
            "Source/Shared/Media/VideoPlayer.h",
            "Source/Modules/Record/YouTube/YouTubeReference.h",
            "Source/Modules/Record/YouTube/YouTubeBridgeScript.h",
        ],
        "blob_shas": [
            "3aa7c768422b62c26487b24ca744afca82496a4f",
            "01e3afd6158c3a1a3dbff465ae08879031dce569",
            "eaeb8b878279334b0bb66ed05b2fe7bf0917aafd",
            "3677df093870aa353b47b271d34b23fdbb385cf5",
        ],
        "finding": (
            "Accepts HTTPS YouTube hosts, embeds a user URL, and bridges position, "
            "play/pause, seek, fullscreen, readiness, and error state. Its drift "
            "guard requests correction after three observations over 150 ms, with "
            "a 2,000 ms correction cooldown. This uses remote playback; it is not "
            "a video download or catalog."
        ),
        "project_status": (
            "Multifx supports local backing audio and an offline session backing "
            "lane/mixer but has no video player or backing-video synchronization."
        ),
    },
    "localization": {
        "paths": [
            "Source/Shared/Localization/Language.h",
            "Source/Shared/Localization/Language.cpp",
            "Source/Shared/Localization/LanguageUI.h",
        ],
        "blob_shas": [
            "ce23eace0cb7b1850b64c73f85800af62d22ec02",
            "6ebaf68f3535e1babd764667f987dc3d6a3208da",
            "65fc70f2665856122bc0ff7cd3533c7faad686d1",
        ],
        "finding": (
            "Loads shipped JSON packs and user-editable overrides, persists the "
            "locale, falls back through the system language, validates locale IDs "
            "and names, and retains the previous valid pack on malformed reload. "
            "UI bindings update labels, buttons, tooltips, placeholders, and menu "
            "items without notifying edit/audio callbacks."
        ),
        "project_status": "Multifx has no localization pack loader and remains English-only.",
    },
    "pedal_skins": {
        "paths": [
            "Source/Modules/Play/UI/PedalAssetSkin.h",
            "Source/Modules/Play/UI/PedalSkinFiles.h",
        ],
        "blob_shas": [
            "3b5d5f667d3951e10d692b4a75624bc53573c623",
            "4216d41149a7137cc423fc4c14803f051845c531",
        ],
        "finding": (
            "Maps skin metadata and control/LED geometry to a resizable face. "
            "Searches configured user and bundled directories, verifies expected "
            "PNG dimensions, and uses a fallback when files are unavailable or "
            "invalid. Artwork remains separately licensed."
        ),
        "project_status": "Multifx does not load user pedal-skin files.",
    },
    "audio_insert": {
        "path": "Source/Core/AudioInsert.h",
        "blob_sha": "7d7150066c3b88ab67a78f19396e315a54077f06",
        "finding": (
            "Defines enabled state, device-start/device-stop notifications, and "
            "input/output buffer callbacks. The comment locates the insert at the "
            "device boundary before input trim and after guitar DSP; this header "
            "does not itself supply a complete plugin host or trust boundary."
        ),
        "project_status": (
            "No equivalent live insert host exists. VST3 hosting is optional and "
            "disabled behind existing platform, license, trust, realtime, and "
            "resource gates."
        ),
    },
}

AUDIT_REMAINING = [
    "Add optional native MP3 export only with an explicit user-installed encoder path; validate staged output and preserve the WAV/destination on failure, cancellation, invalid output, and overwrite conflicts. Do not download or bundle an encoder.",
    "Evaluate an explicit user-URL backing-video reference for the local session backing lane; retain audio-only operation and require safe host validation, user initiation, synchronization tests, and content/provider policy review before enabling network playback.",
    "Add bounded project-authored localization packs with persisted choice, safe fallback, and UI-thread-only updates; do not reuse ToneGrid translation strings.",
    "Add user-created pedal skins only if the existing UI can consume them cleanly; require bounded decode, safe local selection, deterministic fallback, and original/properly licensed artwork.",
    "Keep Audio Insert/VST3 host work behind documented trust, supported compiler, crash recovery, realtime safety, and resource gates; do not adopt the interface by copying source.",
]
EXPAND_LOCALIZATION_TASK = CURRENT_EXPAND_LOCALIZATION_TASK
REMAINING = [*AUDIT_REMAINING[3:], EXPAND_LOCALIZATION_TASK]

SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"
SOURCE_URLS = [
    f"https://github.com/gbenselum/tonegrid-source/tree/{SOURCE_REVISION}",
]
for _entry in SOURCE_FILES.values():
    for _path in _entry.get("paths", [_entry.get("path")]):
        if isinstance(_path, str):
            SOURCE_URLS.append(f"{SOURCE_BASE}/{_path}")

RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "ToneGrid pinned full-source extension audit",
    "source_revision": {"commit": SOURCE_REVISION, "tree": SOURCE_TREE, "checked_at": DATE},
    "verified_source_files": copy.deepcopy(SOURCE_FILES),
    "feature": (
        "Recheck pinned source modules for external MP3 encoding, user-selected "
        "YouTube backing-video reference playback, localization packs, pedal "
        "skins, and the device-boundary Audio Insert seam."
    ),
    "project_controls": (
        "The README and implementation checklist record the current Multifx "
        "mapping and bounded next steps. No ToneGrid source, translations, "
        "artwork, executable, plugin, model, or media content is copied."
    ),
    "verification": {
        "source_review": (
            "Exact pinned file contents were read through the connected GitHub "
            "reader and matched to the blob IDs recorded above. The public main "
            "commit and tree remain the repository's pinned reference."
        ),
        "project_review": (
            "README.md maps each additional source capability to existing "
            "Multifx behavior or an explicit gap. `make -s test-docs` and "
            "`git diff --check` passed for the documentation checkpoint."
        ),
        "audio_boundary": (
            "These are export/control/UI/plugin-boundary findings; none changes "
            "audio callback work, shared Float32 routing, endpoint conversions, "
            "or effect latency. No implementation or performance claim is made."
        ),
    },
    "official_sources": {"urls": SOURCE_URLS},
    "remaining": copy.deepcopy(AUDIT_REMAINING),
    "qualification": (
        "ToneGrid application source is AGPL-3.0-only. Its translations, skin "
        "artwork, video/media, and third-party dependencies retain separate "
        "terms. This is behavioral evidence only; it does not grant source or "
        "asset reuse rights, prove parity, or claim security/performance parity."
    ),
    "status": (
        "The pinned source modules are mapped, but MP3 export, video sync, "
        "localization, user skins, and a live insert host are not thereby "
        "implemented. Their next steps remain separate from completed DSP and "
        "NAM workflows."
    ),
}


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid full-source adoption roadmap")
    return matches[0]


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate ToneGrid source extension records found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing ToneGrid source extension record differs")
    return matches[0]


def validate_independent_state(state: dict[str, object]) -> None:
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or not isinstance(latest, dict):
        raise ValueError("current checkpoint and latest audit must remain objects")
    if not current.get("name") or current.get("name") != latest.get("name"):
        raise ValueError("current checkpoint and latest audit no longer match")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    existing = matching_record(source)
    result = copy.deepcopy(source)
    target = roadmap(result)
    inventory = target.get("source_inventory")
    if not isinstance(inventory, dict):
        raise ValueError("ToneGrid source inventory must remain an object")
    if inventory.get("revision") != SOURCE_REVISION or inventory.get("tree") != SOURCE_TREE:
        raise ValueError("pinned ToneGrid source revision/tree changed; re-audit before applying")
    old_extensions = inventory.get("source_extensions")
    if old_extensions is None:
        current_extensions = copy.deepcopy(SOURCE_FILES)
    elif not isinstance(old_extensions, dict):
        raise ValueError("existing ToneGrid source extensions must remain an object")
    else:
        if not set(SOURCE_FILES).issubset(old_extensions):
            raise ValueError("existing ToneGrid source extension rows are incomplete")
        current_extensions = copy.deepcopy(old_extensions)
        for key, expected in SOURCE_FILES.items():
            current = current_extensions[key]
            if not isinstance(current, dict):
                raise ValueError(f"existing ToneGrid source extension {key} is invalid")
            expected_identity = {name: value for name, value in expected.items()
                                 if name != "project_status"}
            current_identity = {name: value for name, value in current.items()
                                if name != "project_status"}
            if current_identity != expected_identity:
                raise ValueError(f"pinned ToneGrid source extension {key} differs")
            if not isinstance(current.get("project_status"), str):
                raise ValueError(f"ToneGrid source extension {key} status is invalid")
    inventory["verified_at"] = DATE
    current_extensions["localization"]["project_status"] = (
        CURRENT_PROCESSOR_LOCALIZATION_STATUS
    )
    inventory["source_extensions"] = current_extensions

    later_skin_insert = [
        item for item in records(result)
        if item.get("name") == SKIN_INSERT_CHECKPOINT_NAME
    ]
    if len(later_skin_insert) > 1:
        raise ValueError("duplicate later ToneGrid skin/insert checkpoint")
    closed_later_tasks: set[str] = set()
    if later_skin_insert:
        if later_skin_insert[0].get("implementation_commit") != SKIN_INSERT_IMPLEMENTATION_COMMIT:
            raise ValueError("later skin/insert implementation commit differs")
        closed_later_tasks = set(AUDIT_REMAINING[3:])

    remaining = target.get("remaining")
    if not isinstance(remaining, list) or any(not isinstance(item, str) for item in remaining):
        raise ValueError("ToneGrid roadmap remaining work must remain a string list")
    for task in REMAINING:
        if task not in closed_later_tasks and task not in remaining:
            remaining.append(task)
    if PREVIOUS_EXPAND_LOCALIZATION_TASK in remaining:
        remaining.remove(PREVIOUS_EXPAND_LOCALIZATION_TASK)

    active = result.get("active_goal_checkpoints")
    if not isinstance(active, list) or any(not isinstance(item, dict) for item in active):
        raise ValueError("active goal checkpoints must remain a list of objects")
    active_matches = [item for item in active
                      if item.get("name") == PROCESSOR_LOCALIZATION_NAME]
    if len(active_matches) != 1:
        raise ValueError("expected exactly one browser processor localization goal")
    active_localization = active_matches[0]
    if active_localization.get("status") not in (
        PREVIOUS_PROCESSOR_LOCALIZATION_STATUS,
        CURRENT_PROCESSOR_LOCALIZATION_STATUS,
    ):
        raise ValueError("browser processor localization status changed; inspect before updating")
    active_localization["status"] = CURRENT_PROCESSOR_LOCALIZATION_STATUS
    active_localization["remaining"] = [CURRENT_EXPAND_LOCALIZATION_TASK]

    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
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


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_main() -> None:
    if git_text("symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    if not (git_text("rev-parse", "HEAD") == git_text("rev-parse", "origin/main") == git_text("rev-parse", "FETCH_HEAD")):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    checklist = (ROOT / "IMPLEMENTATION_CHECKLIST.md").read_text(encoding="utf-8")
    for required in ("| MP3 session export |", "| Backing-video reference and sync |", "| Localization packs |", "| User pedal skins |", "| Audio Insert seam |"):
        if required not in readme:
            raise ValueError(f"published README crosswalk missing {required}")
    if "## ToneGrid full-source extension audit (2026-12-22)" not in checklist:
        raise ValueError("published implementation checklist lacks source extension audit")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_published_main()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if args.action == "verify":
        if updated != state:
            raise ValueError("ToneGrid source extension checkpoint is not recorded")
        print(
            f"Verified ToneGrid source extension audit; completed={len(records(state))}, "
            f"queue={len(state['next_research'])}, independent cursors preserved."
        )
        return 0
    if updated == state:
        print("ToneGrid source extension audit is already recorded.")
        return 0
    if args.action == "plan":
        print(f"pinned source: {SOURCE_REVISION} / tree {SOURCE_TREE}")
        print("will refresh current browser localization status and exact remaining UI gaps")
        print(f"will add one audit record if absent ({len(records(state))} -> {len(records(updated))})")
        print(f"will reconcile {len(REMAINING)} scoped follow-up tasks in the existing roadmap")
        print("current/latest audit, both independent cursors, and all 19 queued items are preserved")
        return 0
    write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
    print(f"Recorded ToneGrid source extension audit from {SOURCE_REVISION}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
