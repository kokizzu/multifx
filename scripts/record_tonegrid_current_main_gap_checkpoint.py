#!/usr/bin/env python3
"""Append a guarded current-main ToneGrid effect-gap recheck."""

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
DATE = "2026-12-25"
NAME = "ToneGrid current-main effect-gap freshness recheck"
SOURCE_REVISION = "d1c6c58d9d4c36f3e6686228d0570c43df66004e"
CURRENT_CHECKPOINT = "Browser effect-switch continuity and scene schema regression revalidation"
CURRENT_NEXT_FEATURE = (
    "Continue the remaining eligible exact-source-supported ToneGrid effect gaps from IMPLEMENTATION_CHECKLIST.md. "
    "Require a checked exact source and an independently defined project-authored sound model before implementation. "
    "Preserve the independent 19-item research queue, expression-volume and footswitch-display queues, and flagship "
    "capability cursor; do not infer Zoom Bomber pattern parity from undocumented labels."
)
NEXT_FEATURE = (
    "The pinned ToneGrid main revision remains current and its existing crosswalk has no newly published standalone "
    "effect gap. Continue the independent Android app/session and full graph/preset/assets/controller host-integration "
    "items in IMPLEMENTATION_CHECKLIST.md; keep historical unmerged feature/bassv1 behavior separate from main claims. "
    "Preserve the independent 19-item research queue, expression-volume and footswitch-display queues, and flagship "
    "capability cursor; do not infer Zoom Bomber pattern parity from undocumented labels."
)
NEXT_DEVICE = (
    "Android app/session integration and remaining cross-platform graph/preset/library work; no Android application "
    "project or Gradle/NDK toolchain is present in this checkout"
)

SOURCES = [
    f"https://github.com/gbenselum/tonegrid-source/commit/{SOURCE_REVISION}",
    f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}/Source/Effects/Pedalboard/PedalDefinitions.h",
    f"https://github.com/gbenselum/tonegrid-source/blob/{SOURCE_REVISION}/Source/Effects/Pedalboard/PedalPresets.h",
]

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "ToneGrid source freshness / effect-gap audit",
    "source_revision": {
        "repository": "gbenselum/tonegrid-source",
        "ref": "refs/heads/main",
        "observed_sha": SOURCE_REVISION,
        "checked_at": "2026-12-25 16:50 Asia/Singapore",
        "previously_audited_tree": "805ded65b61b76758a352598e5baf7a9a2d0cf5f",
    },
    "feature": (
        "Recheck the public main ref against the existing source crosswalk; current main still equals the pinned "
        "revision. This freshness check did not repeat the full-source audit."
    ),
    "result": (
        "No source update requires another standalone DSP effect implementation in the existing crosswalk. The four "
        "source-authored pedalboard comparison banks already have project-authored role coverage; the nine named "
        "drive/fuzz slots are model-capture identities and are not copied or bundled. Broader application, graph, asset, "
        "controller, Android and host/library gaps remain separate."
    ),
    "verification": {
        "source_ref": f"git ls-remote https://github.com/gbenselum/tonegrid-source.git refs/heads/main returned {SOURCE_REVISION}.",
        "repository": "make -s test-docs and make -s research-verify pass; git diff --check passes.",
        "scope": "No DSP, effect membership, defaults, audio memory, callback work, endpoint conversion, or latency changed.",
    },
    "official_source": {"urls": SOURCES},
    "source_urls": SOURCES,
    "qualification": (
        "This is a main-ref freshness check against the already documented crosswalk, not a fresh exhaustive audit. "
        "No ToneGrid source, code, assets, model weights, or preset content were copied. Historical feature/bassv1 "
        "branch evidence is not treated as shipped main behavior."
    ),
    "implementation_commit": None,
    "status": "Published source main remains at the audited pin; no additional standalone effect was added.",
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_preflight() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected the verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/main") or head != git("rev-parse", "FETCH_HEAD"):
        raise ValueError("fetch and synchronize origin/main before ledger work")


def matching_records(state: dict[str, object]) -> list[dict[str, object]]:
    records = state.get("completed_checkpoints")
    if not isinstance(records, list):
        raise ValueError("completed_checkpoints must remain a list")
    return [item for item in records if isinstance(item, dict) and item.get("name") == NAME]


def build_updated_state(source: dict[str, object]) -> dict[str, object]:
    current = source.get("current_checkpoint")
    latest = source.get("latest_audit")
    if not isinstance(current, dict) or current.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("current flagship checkpoint changed; inspect before applying")
    if not isinstance(latest, dict) or latest.get("name") != CURRENT_CHECKPOINT:
        raise ValueError("latest audit no longer matches the independent checkpoint")
    if not isinstance(source.get("next_research"), list) or len(source["next_research"]) != 19:
        raise ValueError("the independent 19-item research queue changed")
    if not isinstance(source.get("capability_audit_cursor"), dict):
        raise ValueError("capability_audit_cursor must remain an object")
    cursor = source.get("continuation_cursor")
    if not isinstance(cursor, dict):
        raise ValueError("continuation_cursor must remain an object")
    records = matching_records(source)
    if len(records) > 1:
        raise ValueError("duplicate ToneGrid current-main audit records found")
    result = copy.deepcopy(source)
    if records:
        if records[0] != RECORD:
            raise ValueError("an existing ToneGrid current-main audit differs; inspect before replacing")
        return result
    if cursor.get("next_feature") != CURRENT_NEXT_FEATURE:
        raise ValueError("ToneGrid continuation cursor changed; inspect before updating")
    completed = source.get("completed_checkpoints")
    if not isinstance(completed, list):
        raise ValueError("completed_checkpoints must remain a list")
    result["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    result["updated"] = DATE
    updated_cursor = copy.deepcopy(cursor)
    updated_cursor["next_feature"] = NEXT_FEATURE
    updated_cursor["next_device"] = NEXT_DEVICE
    result["continuation_cursor"] = updated_cursor
    return result


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def verify_state() -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if matching_records(state) != [RECORD]:
        raise ValueError("ToneGrid current-main freshness record is missing or changed")
    cursor = state.get("continuation_cursor")
    if not isinstance(cursor, dict) or cursor.get("next_feature") != NEXT_FEATURE:
        raise ValueError("ToneGrid continuation cursor is not synchronized")
    if cursor.get("next_device") != NEXT_DEVICE:
        raise ValueError("ToneGrid next-device state is not synchronized")
    print(
        "Verified current-main ToneGrid effect-gap record; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"queue={len(state['next_research'])}, current={state['current_checkpoint']['name']}."
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("plan", "apply", "verify"))
    args = parser.parse_args()
    require_preflight()
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    updated = build_updated_state(state)
    if args.action == "plan":
        print(
            f"ToneGrid source SHA: {SOURCE_REVISION}\n"
            f"Existing record: {'yes' if matching_records(state) else 'no'}\n"
            f"Research history: {len(state['completed_checkpoints'])} -> "
            f"{len(updated['completed_checkpoints'])}\n"
            f"Independent queue: {len(state['next_research'])} (preserved)\n"
            f"Current checkpoint: {state['current_checkpoint']['name']} (preserved)\n"
            f"Next feature: {updated['continuation_cursor']['next_feature']}"
        )
        return 0
    if args.action == "apply":
        if updated != state:
            write_atomic(STATE_PATH, json.dumps(updated, ensure_ascii=False, indent=2) + "\n")
        print("Applied current-main ToneGrid freshness record.")
        return 0
    verify_state()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
