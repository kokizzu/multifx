#!/usr/bin/env python3
"""Append the verified Zoom B1on/B1Xon project-role crosswalk checkpoint."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import textwrap


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-25"
NAME = "Zoom B1on/B1Xon TabletFX role crosswalk"
DOC_COMMIT = "d72d452b06993f9c1afb6f1ce20cec74434bbc1a"
SOURCE_URL = "https://zoomcorp.com/media/documents/E_B1on_B1Xon_FX-list_100.pdf"

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "source-to-project role crosswalk",
    "source_revision": {
        "document": "Zoom Effect Types and Parameters, 25-page PDF, © 2014; checked 2026-12-25.",
        "firmware": "The PDF has no firmware-release identifier; its page 2 legend marks starred entries as Ver. 1.2 additions.",
        "url": SOURCE_URL,
        "printed_pages": [3, 6, 7, 13, 16, 17, 24],
    },
    "feature": "Map selected B1on/B1Xon effect roles to current TabletFX processors and identify role gaps without asserting algorithm or setting parity.",
    "project_crosswalk": "The source's tracked synths map only by role to Mono Guitar Synth ID 52; SynTlk to Formant Filter ID 43; 4VoiceSyn to Three-Voice Tracked Synth ID 78; Z-Organ, Defret, and Bomber have no matching organ, fretless, or pick-triggered processor. Other filter, slicer, ring-modulation, bit-crushing, octave, and pitch entries have qualified role neighbors in brand/ZOOM.md.",
    "verification": {
        "source": "The manufacturer PDF was checked directly, including the B1Xon-only monophonic BaPDLMnP entry on printed p. 24. Project IDs and category roles were checked against the current catalogue and canonical records.",
        "docs": "make -s test-docs passes (325 source requirements / 354 tracked rows); git diff --check passes.",
        "publication": f"The role crosswalk is published in {DOC_COMMIT} on main.",
    },
    "remaining": [
        "Do not treat role neighbors as equivalent sound algorithms, numeric controls, firmware applicability, DSP, latency, or tracking quality.",
        "Any later organ, fretless, or pick-triggered processor needs an independent project-authored sound specification and automated audio/performance checks.",
        "Keep HPS and other unstated input-note handling, Ba Synth tracking range and PWM rate/duty/default, firmware installed on any unit, and combination limits unknown.",
    ],
    "qualification": "This is a selected source-to-project role map, not a full B1on/B1Xon or TabletFX catalogue audit and not a sound-parity claim.",
    "implementation_commit": DOC_COMMIT,
    "status": "Published role-level crosswalk; no equivalent algorithm or control behavior is claimed, and unmatched sound behaviors remain separate implementation candidates.",
}

ACTIVE_RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "source-to-project role crosswalk",
    "implementation_commit": DOC_COMMIT,
    "status": "Selected source roles mapped to current TabletFX effects; unmatched behaviors and exact-source uncertainties remain explicit.",
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Zoom B1on/B1Xon source-to-project role crosswalk",
    "status": "Role neighbors are documented with stable picker IDs; no algorithm, control, tracking, firmware, DSP, latency, or sound parity is inferred.",
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_docs() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", DOC_COMMIT, head],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )


def validate_state(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("research state belongs to a different repository")
    if state.get("primary_branch") != "main":
        raise ValueError("research state no longer records main as the primary branch")
    queue = state.get("next_research")
    if not isinstance(queue, list) or len(queue) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("continuation_cursor", "capability_audit_cursor"):
        if not isinstance(state.get(key), dict):
            raise ValueError(f"{key} must remain an object")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")


def matching(records: list[object]) -> list[dict[str, object]]:
    return [
        item for item in records
        if isinstance(item, dict) and item.get("name") == NAME and item.get("date") == DATE
    ]


def updated_state(state: dict[str, object]) -> dict[str, object]:
    validate_state(state)
    result = copy.deepcopy(state)
    completed = result["completed_checkpoints"]
    active = result["active_goal_checkpoints"]
    assert isinstance(completed, list) and isinstance(active, list)
    existing = matching(completed)
    active_existing = matching(active)
    if existing or active_existing:
        if existing != [RECORD] or active_existing != [ACTIVE_RECORD]:
            raise ValueError("existing role-crosswalk checkpoint differs; inspect before replacing")
        return result

    previous = copy.deepcopy(result.get("current_checkpoint"))
    previous_audit = result.get("latest_audit")
    if not isinstance(previous, dict) or not isinstance(previous_audit, dict):
        raise ValueError("current checkpoint/latest audit must remain objects")
    previous_commit = previous_audit.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("previous audit has no implementation commit")
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = previous_commit
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    completed.insert(0, copy.deepcopy(RECORD))
    active.insert(0, copy.deepcopy(ACTIVE_RECORD))
    result["updated"] = DATE
    validate_state(result)
    return result


def array_bounds(text: str, key: str) -> tuple[int, int]:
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


def insert_record(text: str, key: str, record: dict[str, object]) -> str:
    opening, closing = array_bounds(text, key)
    interior = text[opening + 1:closing]
    rendered = textwrap.indent(json.dumps(record, ensure_ascii=False, indent=2), "    ")
    insertion = "\n" + rendered
    if interior.strip():
        insertion += ","
    return text[:opening + 1] + insertion + text[opening + 1:]


def replace_top_level_value(text: str, key: str, value: object) -> str:
    match = re.search(rf'(?m)^  "{re.escape(key)}"\s*:\s*', text)
    if match is None:
        raise ValueError(f"top-level {key} field was not found")
    start = match.end()
    while start < len(text) and text[start].isspace():
        start += 1
    if start >= len(text):
        raise ValueError(f"top-level {key} value is missing")
    if text[start] in "{[":
        opening = text[start]
        closing = "}" if opening == "{" else "]"
        depth = 0
        in_string = False
        escaped = False
        for index in range(start, len(text)):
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
            elif char == opening:
                depth += 1
            elif char == closing:
                depth -= 1
                if depth == 0:
                    end = index + 1
                    break
        else:
            raise ValueError(f"unterminated top-level {key} value")
    elif text[start] == '"':
        escaped = False
        end = start + 1
        while end < len(text):
            char = text[end]
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                end += 1
                break
            end += 1
        else:
            raise ValueError(f"unterminated top-level {key} string")
    else:
        end = text.find(",", start)
        if end < 0:
            end = text.find("\n", start)
        if end < 0:
            raise ValueError(f"unterminated top-level {key} scalar")
    rendered = json.dumps(value, ensure_ascii=False, indent=2)
    if isinstance(value, dict):
        lines = rendered.splitlines()
        rendered = lines[0] + "\n" + "\n".join(
            "  " + line for line in lines[1:]
        )
    return text[:start] + rendered + text[end:]


def build_updated_text(base_text: str, updated: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", ACTIVE_RECORD)
    for key in (
        "previous_checkpoint_commit",
        "latest_audit",
        "previous_checkpoint",
        "current_checkpoint",
        "updated",
    ):
        text = replace_top_level_value(text, key, updated[key])
    if json.loads(text) != updated:
        raise ValueError("format-preserving ledger update differs from planned JSON")
    return text


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-zoom-crosswalk-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main(action: str) -> None:
    require_published_docs()
    base_text = subprocess.run(
        ["git", "show", f"{DOC_COMMIT}:research-state.json"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout
    base = json.loads(base_text)
    validate_state(base)
    updated = updated_state(base)
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if action == "plan":
        print(
            f"Zoom role crosswalk: completed {len(base['completed_checkpoints'])} "
            f"-> {len(updated['completed_checkpoints'])}; active "
            f"{len(base['active_goal_checkpoints'])} "
            f"-> {len(updated['active_goal_checkpoints'])}; independent queue remains "
            f"{len(updated['next_research'])}; both research cursors preserved."
        )
        return
    if action == "apply":
        if current != base and current != updated:
            raise ValueError("research-state.json has unrelated changes; inspect before applying")
        rendered = build_updated_text(base_text, updated)
        if STATE_PATH.read_text(encoding="utf-8") != rendered:
            write_atomic(rendered)
        print(
            f"Recorded {NAME}: completed={len(updated['completed_checkpoints'])}, "
            f"active={len(updated['active_goal_checkpoints'])}, "
            f"queued={len(updated['next_research'])}."
        )
        return
    if action == "verify":
        validate_state(current)
        if matching(current["completed_checkpoints"]) != [RECORD]:
            raise ValueError("completed role-crosswalk checkpoint is missing or differs")
        if matching(current["active_goal_checkpoints"]) != [ACTIVE_RECORD]:
            raise ValueError("active role-crosswalk checkpoint is missing or differs")
        if current.get("latest_audit") != RECORD or current.get("current_checkpoint") != CURRENT:
            raise ValueError("current checkpoint/latest audit are inconsistent")
        print(
            f"Verified Zoom role crosswalk: completed={len(current['completed_checkpoints'])}, "
            f"active={len(current['active_goal_checkpoints'])}, "
            f"queued={len(current['next_research'])}."
        )
        return
    raise ValueError("usage: plan | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_zoom_b1on_role_crosswalk_checkpoint.py plan|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
