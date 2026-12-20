#!/usr/bin/env python3
"""Append the published browser-local NAM saved-stage assignment checkpoint."""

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
DATE = "2026-12-20"
NAME = "ToneGrid source adoption — browser saved-stage NAM assignment"
IMPLEMENTATION_COMMIT = "ae5f7216a45eca1bf6fb100f44859871b0f96199"
TONEGRID_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
TONEGRID_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "browser-local NAM saved-stage assignment",
    "source_revision": {
        "branch": "main",
        "commit": TONEGRID_REVISION,
        "tree": TONEGRID_TREE,
        "verified_at": DATE,
    },
    "feature": (
        "Create a new browser-local preset copy whose single supported NAM stage "
        "is assigned to another already-stored, exact-hash local model."
    ),
    "project_controls": {
        "eligibility": "Assignment requires one supported saved NAM stage, an available model already in the local IndexedDB library, and nonempty bounded origin, license, and attribution fields.",
        "copy_and_binding": "The original preset is preserved. The copy points its stage, asset path, library reference, and v2 quality hash at the selected model's exact SHA-256; model bytes are reused rather than copied.",
        "calibration": "Model-specific input compensation, normalization, tone tilt, Amp EQ, and NAM v2 Full/Lite identity are reset to the new model's safe default. Scene overrides for those model-specific values are removed; other preset and scene data is retained.",
        "transaction_and_audio": "The IndexedDB transaction validates the existing exact-hash asset/index and byte length while writing the new preset. Creating the copy does not load a model or apply audio. Explicit restore rechecks the exact byte hash while playback is stopped and starts the model bypassed.",
    },
    "verification": {
        "browser": "`make -s web-test-preset-library` passes in HeadlessChrome 151. It verifies reload persistence, bounds of 16 presets / 9 models / 1 MiB per preset, exact selected model and Full-quality hash binding, origin/license/attribution persistence, model-specific base and scene calibration reset, original-preset preservation, asset-byte reuse without rewriting, explicit hash-verified restore bypassed, reference cleanup, and zero network/device/AudioContext calls.",
        "observed_control_path": "The passing run reports 10.395 ms save, 10.300 ms open, 10.300 ms restore, and 36.520 ms import for small browser fixtures. These are control/storage wall times, not DSP CPU. The test uses an 8-byte NAM fixture; large-model throughput and browser heap/RSS are unmeasured.",
        "dsp_and_conversion": "Assignment adds 0% audio-callback DSP, no effect stage, audio buffer, per-sample work, or PCM conversion. The browser audio graph remains untouched during copy creation; endpoint ADC/DAC and inter-effect conversion are not performed by this library operation.",
    },
    "remaining": [
        "Provide equivalent user-facing saved-stage assignment and provenance flows in Windows and Linux applications; Android has no saved-preset application shell yet.",
        "Expand browser graph editing beyond one final supported NAM stage and the existing supported preset subset.",
        "Measure production-sized storage behavior and complete physical endpoint, listening, and platform-specific manual checks.",
    ],
    "official_sources": [
        f"https://github.com/gbenselum/tonegrid-source/commit/{TONEGRID_REVISION}",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/UserPedalLibrary.h",
        f"https://github.com/gbenselum/tonegrid-source/blob/{TONEGRID_REVISION}/Source/Content/Presets/PresetTransaction.h",
    ],
    "qualification": (
        "This is a project-authored extension of Multifx's browser NAM library, "
        "not ToneGrid format, source, DSP, UI, or product parity. ToneGrid app "
        "source is AGPL-3.0-only; captures, presets, IRs, artwork, and other "
        "content have separate terms. No ToneGrid code or content assets were copied."
    ),
    "implementation_commit": IMPLEMENTATION_COMMIT,
    "status": (
        "Published on origin/main in ae5f7216a45eca1bf6fb100f44859871b0f96199; "
        "fresh fetch confirms zero ahead/behind. The focused browser preset-library "
        "test passes, including exact-hash assignment and safe restore. Cross-host "
        "assignment, full browser graph editing, and manual device/listening checks remain open."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_implementation() -> None:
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


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    completed = records(source)
    matches = [item for item in completed if item.get("name") == NAME]
    if len(matches) > 1:
        raise ValueError("duplicate browser NAM assignment records found")
    if matches and matches[0] != RECORD:
        raise ValueError("an existing browser NAM assignment record differs")
    if not isinstance(source.get("next_research"), list):
        raise ValueError("next_research must remain a list")
    for key in ("current_checkpoint", "latest_audit", "continuation_cursor", "capability_audit_cursor"):
        if not isinstance(source.get(key), dict):
            raise ValueError(f"{key} must remain an object")

    result = copy.deepcopy(source)
    if not matches:
        records(result).insert(0, copy.deepcopy(RECORD))
        result["updated"] = DATE
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    action = parser.parse_args().action
    require_published_implementation()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if action == "plan":
        print(f"published implementation: {IMPLEMENTATION_COMMIT}")
        if updated == state:
            print("record is already present; no ledger changes")
        else:
            print(
                "will prepend one completed checkpoint "
                f"({len(records(state))} -> {len(records(updated))})"
            )
            print("all prior records, active goal, current checkpoint, research cursors, and queue are preserved")
    elif action == "apply":
        if updated == state:
            print("record is already present; no ledger changes")
        else:
            write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
            print(f"recorded browser NAM assignment {IMPLEMENTATION_COMMIT}")
    else:
        if updated != state:
            raise ValueError("browser NAM assignment record is not present")
        print(
            "verified browser NAM assignment; "
            f"completed={len(records(state))}, queue={len(state['next_research'])}, "
            "independent cursors preserved"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
