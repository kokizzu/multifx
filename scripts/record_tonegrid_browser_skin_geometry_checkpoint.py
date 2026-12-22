#!/usr/bin/env python3
"""Record the published browser pedal-skin geometry checkpoint safely."""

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
NAME = "ToneGrid source adoption — browser pedal-skin faceplate geometry"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}"
EXPECTED_IMPLEMENTATION_PATHS = {
    "web/pedal_skins.mjs",
    "web/pedal_skins_ui.mjs",
    "web/pedal_skins_test.mjs",
    "web/pedal_skins_browser_test.mjs",
    "web/pedal_skins_test.html",
    "web/style.css",
    "README.md",
    "IMPLEMENTATION_CHECKLIST.md",
}


def build_record(implementation_commit: str) -> dict[str, object]:
    return {
        "name": NAME,
        "date": DATE,
        "category": "ToneGrid source adoption / browser visual skin geometry",
        "source_revision": {
            "branch": "main",
            "commit": TONEGRID_REVISION,
            "tree": TONEGRID_TREE,
            "paths": [
                "Source/Modules/Play/UI/PedalAssetSkin.h",
                "Source/Modules/Play/UI/PedalSkinFiles.h",
            ],
            "verified_at": DATE,
        },
        "feature": (
            "Persist and preview independently authored user-PNG faceplate, control, "
            "and LED layout geometry in the browser-only pedal-skin library."
        ),
        "project_controls": {
            "schema": (
                "Geometry v1 stores a normalized faceplate rectangle, zero to twelve "
                "control circles, and one LED circle. Every position, width, height, "
                "and diameter is a finite percentage in range; all circles must fit "
                "inside the faceplate and unknown fields or schema versions are rejected."
            ),
            "defaults_and_persistence": (
                "The safe default is a full-image faceplate, three controls at "
                "(24,48), (50,48), and (76,48) with 14% diameters, and an LED at "
                "(82,17) with 7% diameter. New geometry is stored with the image "
                "in the existing local IndexedDB record. Legacy records without "
                "geometry use the default. Existing artwork can save a layout edit "
                "without re-uploading the PNG."
            ),
            "failure_and_scope": (
                "Invalid geometry or image data cannot replace the last-good record; "
                "explicit clear restores the standard CSS row. Geometry markers are "
                "decorative and are not connected to effect parameters, presets, or DSP."
            ),
            "storage_bounds": (
                "Existing limits are unchanged: 1 MiB per PNG, 512 × 512 pixels, "
                "16 skins and 8 MiB aggregate encoded storage. Geometry is a small "
                "bounded JSON record; at most 12 controls are accepted."
            ),
            "audio_boundary": (
                "The skin editor remains outside the audio graph: 0% callback DSP, "
                "0 B callback audio memory, no added effect latency, and no endpoint "
                "or inter-effect conversion."
            ),
        },
        "verification": {
            "automated": (
                "make -s test-pedal-skins web-test-pedal-skins passes six Node tests "
                "and HeadlessChrome real-IndexedDB coverage for default/custom normalized "
                "faceplate/control/LED placement, range rejection, preservation of the "
                "last-good skin, geometry persistence after reload, layout-only save, "
                "PNG limits, explicit clear/fallback, and zero AudioContext or audio-node "
                "construction."
            ),
            "source_and_licensing": (
                "Read-only source comparison used the pinned ToneGrid main files listed "
                "above. No ToneGrid code, artwork, or other content was copied."
            ),
        },
        "official_sources": [
            f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_REVISION}",
            f"{SOURCE_BASE}/Source/Modules/Play/UI/PedalAssetSkin.h",
            f"{SOURCE_BASE}/Source/Modules/Play/UI/PedalSkinFiles.h",
        ],
        "qualification": (
            "This is a project-authored browser visual layout feature, not ToneGrid "
            "source, artwork, UI, DSP, parameter mapping, or sound parity. ToneGrid "
            "application source is AGPL-3.0-only; source and separately licensed "
            "content were inspected as evidence only and were not copied."
        ),
        "implementation_commit": implementation_commit,
        "status": (
            f"Published on origin/main in {implementation_commit}; browser-local "
            "geometry is tested. Native host skin UI and human visual, keyboard, "
            "screen-reader, and physical-device review remain outside this slice."
        ),
    }


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def completed_records(state: dict[str, object]) -> list[dict[str, object]]:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list) or any(not isinstance(item, dict) for item in records):
        raise ValueError("completed_checkpoints must remain a list of objects")
    return records


def build_updated_state(
    source: dict[str, object], implementation_commit: str
) -> dict[str, object]:
    if len(implementation_commit) != 40 or any(
        character not in "0123456789abcdef" for character in implementation_commit
    ):
        raise ValueError("implementation commit must be a full lowercase SHA-1")
    records = completed_records(source)
    matches = [item for item in records if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser pedal-skin geometry records found")
    expected_record = build_record(implementation_commit)
    if matches and matches[0] != expected_record:
        raise ValueError("existing browser pedal-skin geometry record differs")
    if not isinstance(source.get("next_research"), list):
        raise ValueError("next_research must remain a list")
    for key in (
        "current_checkpoint",
        "latest_audit",
        "continuation_cursor",
        "capability_audit_cursor",
    ):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")

    result = copy.deepcopy(source)
    if not matches:
        completed_records(result).insert(0, expected_record)
        result["updated"] = DATE
    return result


def require_published_main(implementation_commit: str | None) -> str:
    if git("symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    if git("remote", "get-url", "origin") not in {
        "ssh://git@github.com/kokizzu/multifx.git",
        "git@github.com:kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx.git",
        "https://github.com/kokizzu/multifx",
    }:
        raise ValueError("origin is not kokizzu/multifx")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize origin/main before ledger work")
    if implementation_commit is None:
        paths = set(git("show", "--format=", "--name-only", head).splitlines())
        if not EXPECTED_IMPLEMENTATION_PATHS.issubset(paths):
            missing = sorted(EXPECTED_IMPLEMENTATION_PATHS - paths)
            raise ValueError("HEAD is not the complete skin geometry implementation commit: " + ", ".join(missing))
        implementation_commit = head
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", implementation_commit, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return implementation_commit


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
            temporary.write(content)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    matches = [item for item in completed_records(state) if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser pedal-skin geometry records found")
    existing_commit = matches[0].get("implementation_commit") if matches else None
    if existing_commit is not None and not isinstance(existing_commit, str):
        raise ValueError("existing implementation_commit must be a string")
    implementation_commit = require_published_main(existing_commit)
    updated = build_updated_state(state, implementation_commit)
    if action == "plan":
        print(f"published implementation: {implementation_commit}")
        if updated == state:
            print("record is already current; research-state.json unchanged")
        else:
            print(
                "will prepend one completed browser skin geometry record "
                f"({len(completed_records(state))} -> {len(completed_records(updated))})"
            )
            print("all earlier records, active goal, cursors, and research queue are preserved")
    elif action == "apply":
        if updated == state:
            print("record is already current; research-state.json unchanged")
        else:
            write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
            print(f"recorded published browser skin geometry {implementation_commit}")
    else:
        if updated != state:
            raise ValueError("browser pedal-skin geometry record is not current")
        print(
            "verified browser skin geometry record; "
            f"completed={len(completed_records(state))}, "
            f"queue={len(state['next_research'])}, implementation={implementation_commit}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
