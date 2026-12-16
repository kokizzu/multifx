#!/usr/bin/env python3
"""Record the published browser effect-scene slice in the ToneGrid roadmap."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-16"
NAME = "ToneGrid source adoption — browser parameterized effect scene v2"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
CURRENT_CHECKPOINT = (
    "Fractal FM9-family Multi-Delay Kill Dry — project-authored direct-path control"
)
IMPLEMENTATION_COMMIT = "94fb8b3b9755c194dac754bc343c8715904bac97"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}"

PROJECT_CONTROLS_APPENDIX = (
    " Browser effect-scene schema v2 persists the existing 162-slot chain's "
    "enabled/bypassed mask and Clean Boost gain in eight browser-local slots; "
    "v1 mask-only scenes remain readable. One AudioWorklet message validates "
    "the whole supported state before mutation and applies it to the same chain. "
    "Effect switches reuse their 256-frame fades; Clean Boost uses its existing "
    "10 ms gain ramp. This adds no effect stage, chain copy, sample buffer, or "
    "per-effect sample-format conversion. The browser path remains float32; "
    "incremental message-path CPU is not separately measured. Other parameters, "
    "routing, NAM, assets, full presets, and native Windows/Android/Linux scene "
    "persistence remain open."
)
DOCUMENTATION_APPENDIX = (
    " Browser scene v2 saves the enabled mask and Clean Boost only; the focused "
    "HeadlessChrome local-DI test verifies v1 compatibility, invalid-state "
    "rejection, audible +6 dB restore, no silent transition blocks, stable "
    "worklet and unchanged 102,694,180 B chain / 120,848,384 B WASM memory. "
    "It adds no DSP stage or sample buffer; incremental message-path CPU and "
    "arbitrary tails are not measured. Full browser preset loading and "
    "cross-platform scene persistence remain open."
)
OLD_COMPLETED_COUNT = (
    "after this record, make -s research-verify should report "
    "279 completed checkpoints / 19 queued."
)
NEW_COMPLETED_COUNT = (
    "after this record, make -s research-verify should report "
    "281 completed checkpoints / 19 queued."
)
STATUS_APPENDIX = (
    f" Browser effect-scene schema v2 is published in {IMPLEMENTATION_COMMIT}; "
    "it is a partial mask/Clean Boost scene feature, not complete preset loading."
)

CHECKPOINT_STATUS = (
    f"Implementation/docs commit {IMPLEMENTATION_COMMIT} is published on "
    "upstream main. `make -s web-test-effect-switch-continuity-cached` passes "
    "HeadlessChrome 151 with local prerecorded 48 kHz stereo Guitar-TECHS DI: "
    "it saves/loads the enabled mask and Clean Boost +6 dB, preserves legacy v1 "
    "mask scenes, rejects 24.5 dB without changing the UI or active mask, and "
    "verifies audible output change with no silent transition blocks or worklet "
    "restart. Clean Boost effect state remains 36 B, chain memory 102,694,180 B, "
    "and WASM memory 120,848,384 B. `make -s test-docs` passes 326 source "
    "requirements / 354 tracked rows. The feature adds no DSP stage or sample "
    "buffer; incremental message-path CPU and arbitrary effect-tail coverage "
    "remain unmeasured. Full browser presets, other parameters, routing, NAM, "
    "and native cross-platform scene persistence remain open."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "device": (
        f"ToneGrid public source snapshot {TONEGRID_REVISION}; this browser "
        "workflow is an independent partial implementation, not source parity."
    ),
    "feature": (
        "Persist one parameterized effect scene in the browser/WASM chain "
        "without rebuilding or duplicating the large prepared chain."
    ),
    "category": "browser/WASM scene persistence",
    "documented_controls": (
        "The pinned ToneGrid README and source crosswalk identify local preset "
        "and scene workflows. They do not prescribe Multifx's browser schema, "
        "storage format, or audio transition behavior."
    ),
    "project_controls": (
        "Eight browser-local schema-v2 scenes store an enabled/bypassed mask "
        "and Clean Boost gain (0–24 dB in 0.5 dB steps). Existing schema-v1 "
        "mask-only data remains readable without inventing values. A single "
        "AudioWorklet message validates supported state before applying it to "
        "the existing 162-slot WASM chain. Effect toggles retain 256-frame "
        "fades; the existing Clean Boost Gain uses a 10 ms ramp. No replacement "
        "chain, audio buffer, or per-effect conversion is added."
    ),
    "verification": {
        "browser_wasm": (
            "`make -s web-test-effect-switch-continuity-cached` passes "
            "HeadlessChrome 151 using the repository's local prerecorded "
            "Guitar-TECHS stereo DI at 48 kHz for 48,000 frames. It saves and "
            "loads three scenes, reads a v1 mask-only scene, rejects a malformed "
            "24.5 dB request without changing UI or the enabled mask, and restores "
            "Clean Boost +6 dB during playback. The loaded signal has RMS "
            "difference 0.1304084513 against the unboosted reference. Effect and "
            "parameter transitions have no silent blocks and remain within the "
            "measured adjacent-sample limit; the AudioWorklet is unchanged."
        ),
        "memory_and_dsp": (
            "Clean Boost reported 36 B state before and after scene loading; "
            "chain memory remains 102,694,180 B and WASM memory remains "
            "120,848,384 B. This persistence feature adds no effect stage or "
            "sample buffer and no new per-sample DSP work. Incremental "
            "control-message CPU was not isolated or measured; no new-effect "
            "DSP percentage applies."
        ),
        "audio_boundary": (
            "The browser AudioWorklet uses Float32 samples through the existing "
            "effect chain. The scene message changes effect state and a gain "
            "target; it does not introduce PCM or ADC/DAC conversion between "
            "effects. Physical conversion remains at the audio-device endpoints."
        ),
        "documentation": (
            "README.md, PROJECT_REQUIREMENTS.md, PRESET_FORMAT.md, "
            "IMPLEMENTATION_CHECKLIST.md, and the scene UI explain the limited "
            "v2 fields, v1 migration, same-chain behavior, memory result, and "
            "unmeasured CPU/tail limits. `make -s test-docs` passes with 326 "
            "source requirements / 354 tracked rows; JSON, research, and "
            "whitespace checks are run after this ledger update."
        ),
    },
    "remaining": [
        "Persist all supported effect parameters and connect browser scenes to the native v2 preset document without duplicating the fixed WASM chain.",
        "Integrate NAM models/assets, routing, tempo, provenance, and prepared preset graph switching; keep unsupported features fail-closed.",
        "Add equivalent saved preset/scene flows to native Windows, Android, and Linux hosts and test no-gap transitions and old-state reclamation.",
        "Measure incremental CPU for scene control messaging and each newly added DSP effect on representative supported hosts; perform manual listening and physical-device checks at the end.",
    ],
    "official_source": {
        "urls": [
            f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
            f"{SOURCE_BASE}/README.md",
            f"{SOURCE_BASE}/LICENSING.md",
        ]
    },
    "source_urls": [
        f"https://github.com/gbenselum/tonegrid-source/tree/{TONEGRID_REVISION}",
        f"{SOURCE_BASE}/README.md",
        f"{SOURCE_BASE}/LICENSING.md",
    ],
    "qualification": (
        "This is a browser-only partial scene implementation, not full preset "
        "support or ToneGrid DSP/application parity. No ToneGrid AGPL application "
        "code, capture models, presets, IRs, illustrations, or lesson assets are "
        "copied or bundled. The published Windows console host is a separate "
        "partial native path; Android/Linux live adapters and equivalent "
        "persistence remain open."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": CHECKPOINT_STATUS,
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    fetched = git("rev-parse", "FETCH_HEAD")
    if head != git("rev-parse", "origin/main") or head != fetched:
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", IMPLEMENTATION_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def records(state: dict[str, object]) -> list[dict[str, object]]:
    value = state.get("completed_checkpoints")
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return value


def roadmap(state: dict[str, object]) -> dict[str, object]:
    matches = [item for item in records(state) if item.get("name") == ROADMAP_NAME]
    if len(matches) != 1:
        raise ValueError("expected exactly one ToneGrid source-adoption roadmap")
    return matches[0]


def validate_independent_state(state: dict[str, object]) -> None:
    for key in ("current_checkpoint", "latest_audit"):
        value = state.get(key)
        if not isinstance(value, dict) or value.get("name") != CURRENT_CHECKPOINT:
            raise ValueError(f"{key} changed; inspect before applying")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")


def matching_record(state: dict[str, object]) -> dict[str, object] | None:
    matches = [item for item in records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser-scene checkpoints found")
    if not matches:
        return None
    if matches[0] != RECORD:
        raise ValueError("existing browser-scene record differs; inspect it")
    return matches[0]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    validate_independent_state(source)
    existing = matching_record(source)
    result = copy.deepcopy(source)
    target = roadmap(result)

    controls = target.get("project_controls")
    if not isinstance(controls, str):
        raise ValueError("roadmap project_controls must remain a string")
    if PROJECT_CONTROLS_APPENDIX not in controls:
        if PROJECT_CONTROLS_APPENDIX.strip() in controls:
            raise ValueError("partial browser-scene controls note found")
        target["project_controls"] = controls.rstrip() + PROJECT_CONTROLS_APPENDIX

    verification = target.get("verification")
    if not isinstance(verification, dict):
        raise ValueError("roadmap verification must remain an object")
    previous = verification.get("browser_effect_scene_v2")
    if previous is not None and previous != CHECKPOINT_STATUS:
        raise ValueError("existing browser-scene verification differs")
    verification["browser_effect_scene_v2"] = CHECKPOINT_STATUS

    documentation = verification.get("documentation")
    if not isinstance(documentation, str):
        raise ValueError("roadmap documentation verification must remain a string")
    old_count = documentation.count(OLD_COMPLETED_COUNT)
    new_count = documentation.count(NEW_COMPLETED_COUNT)
    later_count = re.search(
        r"after this record, make -s research-verify should report "
        r"(\d+) completed checkpoints / 19 queued\.",
        documentation,
    )
    if old_count == 1 and new_count == 0:
        documentation = documentation.replace(OLD_COMPLETED_COUNT, NEW_COMPLETED_COUNT)
    elif old_count == 0 and new_count == 1:
        pass
    elif old_count == 0 and new_count == 0 and later_count is not None and int(
        later_count.group(1)
    ) >= 281:
        pass
    else:
        raise ValueError("research-verification count changed; inspect before applying")
    if DOCUMENTATION_APPENDIX not in documentation:
        if DOCUMENTATION_APPENDIX.strip() in documentation:
            raise ValueError("partial browser-scene documentation note found")
        documentation = documentation.rstrip() + DOCUMENTATION_APPENDIX
    verification["documentation"] = documentation

    status = target.get("status")
    if not isinstance(status, str):
        raise ValueError("roadmap status must remain a string")
    if STATUS_APPENDIX not in status:
        if STATUS_APPENDIX.strip() in status:
            raise ValueError("partial browser-scene status note found")
        target["status"] = status.rstrip() + STATUS_APPENDIX

    if existing is None:
        records(result).insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    return result


def write_atomic(path: Path, content: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}-",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(content)
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def verify_state() -> None:
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if build_updated_state(state) != state:
        raise ValueError("published browser-scene checkpoint is not recorded")
    print(
        "Verified published browser-scene checkpoint; "
        f"completed={len(records(state))}, queue={len(state['next_research'])}, "
        "independent cursors preserved."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()

    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_independent_state(state)
    if args.action == "verify":
        verify_state()
        return 0
    updated = build_updated_state(state)
    if updated == state:
        print("Browser-scene research record is already applied; no state changed.")
        return 0
    if args.action == "plan":
        print(f"published implementation commit: {IMPLEMENTATION_COMMIT}")
        exists = matching_record(state) is not None
        print(
            ("will validate the existing checkpoint" if exists else
             f"will prepend one checkpoint ({len(records(state))} -> "
             f"{len(records(updated))})")
            + " and update only the ToneGrid roadmap"
        )
        print(
            "will preserve the flagship checkpoint, both cursors, prior records, "
            "and all 19 queued research items"
        )
    elif args.action == "apply":
        write_atomic(
            STATE_PATH,
            json.dumps(updated, ensure_ascii=False, indent=2) + "\n",
        )
        print(f"Recorded browser-scene implementation {IMPLEMENTATION_COMMIT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
