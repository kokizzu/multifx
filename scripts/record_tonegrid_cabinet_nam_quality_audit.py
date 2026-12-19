#!/usr/bin/env python3
"""Append a guarded, pinned-source Cabinet IR / NAM quality audit record."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-19"
NAME = "ToneGrid Cabinet IR library and NAM A2 quality source-gap audit"
SOURCE_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
SOURCE_TREE = "805ded65b61b76758a352598e5baf7a9a2d0cf5f"
DOC_BASE_COMMIT = "ea0bbd6244f9c725b71a812bc0113e2547c0ef42"
CURRENT_CHECKPOINT = "ToneGrid TRI-DRIVE-inspired seven-band post-EQ"
PREVIOUS_CHECKPOINT_COMMIT = "39bb5fc6907b1f3f40512536245b3be86ab57462"
ROADMAP_NAME = "ToneGrid full-source feature adoption roadmap"
SOURCE_BASE = f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}"

SOURCES = [
    f"https://github.com/gbenselum/tonegrid-source/commit/{SOURCE_REVISION}",
    f"{SOURCE_BASE}/Source/CabinetProcessor.h",
    f"{SOURCE_BASE}/Source/CabinetState.h",
    f"{SOURCE_BASE}/Source/Content/Cabinets/CabinetFolders.h",
    f"{SOURCE_BASE}/Source/Content/Cabinets/CabinetBrowser.h",
    f"{SOURCE_BASE}/Source/App/CabinetHost.inl",
    f"{SOURCE_BASE}/Source/NamQuality.h",
    f"{SOURCE_BASE}/Source/NamAmp.h",
    f"{SOURCE_BASE}/Source/App/PresetLoadingHost.inl",
]

CABINET_GAP = (
    "Implement a bounded, off-callback, content-hash-bound Cabinet IR library "
    "flow with safe relative paths/no symlinks, refresh, selection and rollback; "
    "distinguish it from existing Cabinet IR picker ID 100, preserve the shared "
    "Float32 path, and measure CPU, memory, and latency."
)
NAM_QUALITY_GAP = (
    "Add an optional Full/Lite preference for supported NAM SlimmableModel A2 "
    "files, default Full, applied before prewarm/publication and persisted for "
    "the exact model identity. Leave A1/non-slimmable models unchanged and "
    "measure each model before claiming CPU or memory savings."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "source adoption audit",
    "source_revision": {
        "branch": "main",
        "commit": SOURCE_REVISION,
        "tree": SOURCE_TREE,
        "verified_at": DATE,
    },
    "feature": (
        "Read-only recheck of the pinned Cabinet IR library/host workflow and "
        "NAM A2 Lite/Full model-quality selection against the current Multifx "
        "implementation. This records source gaps; it does not claim either "
        "feature is implemented."
    ),
    "cabinet_library": {
        "source_behavior": (
            "Preparation and WAV decode happen off callback. Files are confined "
            "to a canonical library root, reject unsafe relative paths and "
            "symlinks, and are limited to 16 MiB, mono/stereo, 8–192 kHz, and "
            "two seconds. The processor rejects invalid/non-finite or silent "
            "responses, normalizes mean response energy from 80–8000 Hz, and "
            "binds state to relative path plus SHA-256. Library/browser behavior "
            "includes user/factory roots, refresh, provenance metadata, capture "
            "recommendations, lock/bypass, and changed/missing-file rejection. "
            "Head-only capture output bypass is a separate preference."
        ),
        "multifx_status": (
            "Cabinet IR picker ID 100 accepts a single local mono integer-PCM "
            "WAV at 24-bit/48 kHz/2048 frames and prepares a 64-frame partitioned "
            "convolution. It does not implement the separate content-hash-bound "
            "user/factory library, capture association, lock, or recommendation "
            "workflow."
        ),
        "remaining": CABINET_GAP,
    },
    "nam_a2_quality": {
        "source_behavior": (
            "Version-1 NamQuality preference defaults to Full. On the control "
            "thread before publication/prewarm, Lite calls "
            "nam::SlimmableModel::SetSlimmableSize(0.0) and Full calls it with "
            "1.0. A1 and any non-slimmable model are unchanged."
        ),
        "multifx_status": (
            "The current NAM runtime recognizes supported A2-shaped WaveNet "
            "and SlimmableContainer models with at most two submodels. It "
            "constructs, resets, and prewarms the Core model without exposing "
            "a Lite/Full selection; the Core full-size default remains active."
        ),
        "remaining": NAM_QUALITY_GAP,
        "performance_claim": (
            "Any CPU or memory reduction is unknown until representative "
            "per-model Lite/Full benchmarks are run with equivalent audio, "
            "block size, sample rate, and build settings."
        ),
    },
    "remaining": [CABINET_GAP, NAM_QUALITY_GAP],
    "verification": {
        "source_method": (
            "GitHub repository metadata confirms default branch main; the most "
            "recent commit and each cited file were checked against this exact "
            "commit. No ToneGrid repository clone, code, or assets were copied."
        ),
        "project_method": (
            "Reviewed src/effects/cabinet_ir.cpp, "
            "include/tabletfx/effects/cabinet_ir.hpp, "
            "src/nam/model_runtime.cpp, and the vendored NAM Core "
            "SlimmableModel interface."
        ),
        "documentation": (
            "README.md and IMPLEMENTATION_CHECKLIST.md state the exact source "
            "behavior, current project boundary, two open features, and "
            "per-model benchmark requirement."
        ),
        "ledger_integrity": (
            "Append exactly one source-audit record newest-first while keeping "
            "the active/current checkpoint, latest implementation audit, "
            "source roadmap, both cursors, and all 19 queued research items "
            "unchanged."
        ),
    },
    "official_sources": {"urls": SOURCES},
    "source_urls": SOURCES,
    "qualification": (
        "This is source behavior and a project gap audit, not DSP, sound, "
        "preset, binary, or firmware parity. ToneGrid application code is "
        "AGPL-3.0-only and its third-party captures, IRs, presets, and media "
        "retain separate terms. Do not copy code or bundle ToneGrid assets. "
        "Do not claim Lite performance savings before measuring each supported "
        "model."
    ),
    "status": (
        "Source audit complete; Cabinet IR library workflow and NAM A2 Lite/Full "
        "selection remain implementation work. Existing Cabinet IR picker ID "
        "100 and NAM A2 loading are narrower project features, not proof these "
        "gaps are complete."
    ),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_synchronized_main() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != DOC_BASE_COMMIT:
        raise ValueError("the documentation base changed; fetch and re-audit before applying")
    if git("rev-parse", "origin/main") != head or git("rev-parse", "FETCH_HEAD") != head:
        raise ValueError("fetch and synchronize origin/main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", DOC_BASE_COMMIT, "FETCH_HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )


def validate_guard_state(state: dict[str, object]) -> None:
    current = state.get("current_checkpoint")
    latest = state.get("latest_audit")
    if not isinstance(current, dict) or current.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("the current implementation checkpoint changed; inspect before applying")
    if not isinstance(latest, dict) or latest.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("the latest audit no longer matches the post-EQ checkpoint")
    if state.get("previous_checkpoint_commit") != PREVIOUS_CHECKPOINT_COMMIT:
        raise ValueError("the prior published implementation changed; inspect before applying")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    records = state.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    roadmaps = [
        record for record in records
        if isinstance(record, dict) and record.get("name") == ROADMAP_NAME
    ]
    if len(roadmaps) != 1:
        raise ValueError("expected exactly one existing ToneGrid adoption roadmap")
    inventory = roadmaps[0].get("source_inventory")
    if not isinstance(inventory, dict) or inventory.get("revision") != SOURCE_REVISION:
        raise ValueError("the pinned ToneGrid source inventory changed; re-audit before applying")
    if inventory.get("tree") != SOURCE_TREE:
        raise ValueError("the pinned ToneGrid source tree changed; re-audit before applying")


def has_matching_record(state: dict[str, object]) -> bool:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    matches = [
        record for record in records
        if isinstance(record, dict) and record.get("name") == NAME
    ]
    if len(matches) > 1:
        raise ValueError("duplicate Cabinet/NAM quality source audits found")
    if not matches:
        return False
    if matches[0] != RECORD:
        raise ValueError("the existing Cabinet/NAM source audit differs; inspect before replacing")
    return True


def find_array_bounds(text: str, key: str) -> tuple[int, int]:
    match = re.search(rf'(?m)^  "{re.escape(key)}"\s*:\s*\[', text)
    if match is None:
        raise ValueError(f"top-level {key} array was not found")
    opening = text.index("[", match.start())
    depth = 0
    in_string = False
    escaped = False
    for index in range(opening, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                return opening, index
    raise ValueError(f"unterminated top-level {key} array")


def build_updated_text(text: str) -> str:
    state = json.loads(text)
    validate_guard_state(state)
    if has_matching_record(state):
        return text

    opening, closing = find_array_bounds(text, "completed_checkpoints")
    inner = text[opening + 1:closing]
    serialized = textwrap.indent(json.dumps(RECORD, ensure_ascii=False, indent=2), "    ")
    insertion = "\n" + serialized
    if inner.strip():
        insertion += ","
    updated = text[:opening + 1] + insertion + text[opening + 1:]
    updated, count = re.subn(
        r'(?m)^(  "updated"\s*:\s*)"[^"]*"',
        rf'\g<1>"{DATE}"',
        updated,
        count=1,
    )
    if count != 1:
        raise ValueError("top-level updated field was not found exactly once")
    parsed = json.loads(updated)
    validate_guard_state(parsed)
    if not has_matching_record(parsed):
        raise ValueError("the new source-audit record was not inserted")
    return updated


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state() -> None:
    require_synchronized_main()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    validate_guard_state(state)
    if not has_matching_record(state):
        raise ValueError("Cabinet/NAM quality audit has not been recorded")
    print(
        "Verified pinned ToneGrid Cabinet/NAM quality source-gap audit; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"queue={len(state['next_research'])}; implementation gaps remain open."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_synchronized_main()
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    validate_guard_state(state)
    if args.action == "verify":
        if not has_matching_record(state):
            raise ValueError("Cabinet/NAM quality audit has not been recorded")
        print(
            "Verified pinned ToneGrid Cabinet/NAM quality source-gap audit; "
            f"completed={len(state['completed_checkpoints'])}, "
            f"queue={len(state['next_research'])}; implementation gaps remain open."
        )
        return 0
    if has_matching_record(state):
        print("Cabinet/NAM quality source audit is already recorded; no state changed.")
        return 0
    updated = build_updated_text(original)
    if args.action == "plan":
        print(f"source revision: {SOURCE_REVISION} (tree {SOURCE_TREE})")
        print(
            "will append one newest-first source-audit record "
            f"({len(state['completed_checkpoints'])} -> "
            f"{len(state['completed_checkpoints']) + 1})"
        )
        print(
            "will preserve the current implementation checkpoint, both research "
            "cursors, source roadmap, and all 19 queued items"
        )
    else:
        write_atomic(STATE_PATH, updated)
        print("Recorded the Cabinet IR library and NAM A2 quality source gaps.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
