#!/usr/bin/env python3
"""Record the published Zoom B1on/B1Xon source inventory checkpoint."""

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
NAME = "Zoom B1on/B1Xon selected-effect source inventory"
SOURCE_COMMIT = "55c485f9fd233b2ae34dee7a9a179c552434191f"
SOURCE_URL = "https://zoomcorp.com/media/documents/E_B1on_B1Xon_FX-list_100.pdf"

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "source inventory audit",
    "source_revision": {
        "document": "Zoom Effect Types and Parameters, 25 pages, © 2014",
        "firmware": "No firmware release identifier in the PDF; page 2 marks starred entries as Ver. 1.2 additions.",
        "url": SOURCE_URL,
        "printed_pages": [3, 6, 7, 13, 16, 17],
    },
    "feature": "Record the selected B1on/B1Xon synth, single-note pitch, octave, instrument-like, rhythmic-filter, and special effects with their listed controls, while preserving exact note-handling and firmware qualifications.",
    "verification": {
        "source": "The manufacturer PDF was checked directly. The contents distinguish a B1Xon-only pedal section; selected shared-list entries are documented in brand/ZOOM.md.",
        "docs": "make -s test-docs passes (325 source requirements / 354 tracked rows); git diff --check passes.",
        "publication": f"Source inventory and supplementary comparison note are published in {SOURCE_COMMIT} on main.",
    },
    "project_crosswalk": "Source inventory only. No TabletFX processor or control parity is asserted; the source-to-project map remains open.",
    "remaining": [
        "Map each source-listed role to actual project processors and control behavior before implementing any gap.",
        "Keep unstated HPS and other input-note handling, exact Ba Synth tracking range, PWM duty/rate/default, latency, DSP, current installed firmware, and combination limits unknown.",
    ],
    "qualification": "This is not a complete B1on effect inventory, a DSP measurement, or a sound-parity claim. Several generated voices or polyphonic audio output do not prove polyphonic input-note tracking.",
    "implementation_commit": SOURCE_COMMIT,
    "status": "Published and verified on kokizzu/multifx main as a source-qualified inventory; project implementation mapping remains open.",
}

ACTIVE_RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "source inventory audit",
    "implementation_commit": SOURCE_COMMIT,
    "status": "Published source-qualified B1on/B1Xon selected-effect inventory; source-to-project mapping remains open.",
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Zoom B1on/B1Xon manufacturer source inventory",
    "status": "The selected manufacturer entries and ranges are recorded and documented. Exact installed firmware and project mappings are not inferred.",
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def require_published_source() -> None:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before ledger work")
    try:
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", SOURCE_COMMIT, head],
            cwd=ROOT, check=True, capture_output=True, text=True,
        )
    except subprocess.CalledProcessError as error:
        raise ValueError("the published source checkpoint is not on synchronized main") from error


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
    if len(existing) > 1:
        raise ValueError("duplicate completed source-inventory records found")
    if existing:
        if existing[0] != RECORD:
            raise ValueError("existing source-inventory record differs; inspect before replacing")
        active_existing = matching(active)
        if active_existing != [ACTIVE_RECORD]:
            raise ValueError("existing active-goal record differs; inspect before replacing")
        return result

    previous = copy.deepcopy(result.get("current_checkpoint"))
    previous_audit = result.get("latest_audit")
    if not isinstance(previous, dict) or not isinstance(previous_audit, dict):
        raise ValueError("current checkpoint/latest audit must remain objects")
    result["previous_checkpoint"] = previous
    previous_commit = previous_audit.get("implementation_commit")
    if isinstance(previous_commit, str):
        result["previous_checkpoint_commit"] = previous_commit
    result["current_checkpoint"] = copy.deepcopy(CURRENT)
    result["latest_audit"] = copy.deepcopy(RECORD)
    completed.insert(0, copy.deepcopy(RECORD))
    active.insert(0, copy.deepcopy(ACTIVE_RECORD))
    result["updated"] = DATE
    validate_state(result)
    return result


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


def insert_newest_record(text: str, key: str, record: dict[str, object]) -> str:
    opening, closing = find_array_bounds(text, key)
    interior = text[opening + 1:closing]
    if interior.lstrip().startswith("{"):
        matches = [item for item in json.loads(text)[key] if item.get("name") == record["name"] and item.get("date") == record["date"]]
        if matches:
            raise ValueError(f"{key} already contains this checkpoint")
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
    if text[start] == "{":
        depth = 0
        in_string = False
        escaped = False
        end = start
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
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    end = index + 1
                    break
        else:
            raise ValueError(f"unterminated top-level {key} object")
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
        rendered = lines[0] + "\n" + "\n".join(f"  {line}" for line in lines[1:])
    return text[:start] + rendered + text[end:]


def build_updated_text(base_text: str, updated: dict[str, object]) -> str:
    text = base_text
    text = insert_newest_record(text, "completed_checkpoints", RECORD)
    text = insert_newest_record(text, "active_goal_checkpoints", ACTIVE_RECORD)
    for key in (
        "previous_checkpoint_commit",
        "latest_audit",
        "previous_checkpoint",
        "current_checkpoint",
        "updated",
    ):
        text = replace_top_level_value(text, key, updated[key])
    if json.loads(text) != updated:
        raise ValueError("format-preserving ledger update differs from the planned JSON")
    return text


def is_prior_apply(current: dict[str, object], base: dict[str, object]) -> bool:
    normalized = copy.deepcopy(current)
    for key, expected in (("completed_checkpoints", RECORD), ("active_goal_checkpoints", ACTIVE_RECORD)):
        records = normalized.get(key)
        if not isinstance(records, list):
            return False
        found = matching(records)
        if found != [expected]:
            return False
        records.remove(found[0])
    for key in (
        "previous_checkpoint_commit",
        "latest_audit",
        "previous_checkpoint",
        "current_checkpoint",
        "updated",
    ):
        normalized[key] = copy.deepcopy(base[key])
    return normalized == base


def write_atomic(text: str) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=STATE_PATH.parent,
            prefix=".research-state-zoom-b1on-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def main(action: str) -> None:
    require_published_source()
    base_text = subprocess.run(
        ["git", "show", f"{SOURCE_COMMIT}:research-state.json"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout
    base = json.loads(base_text)
    validate_state(base)
    updated = updated_state(base)
    current = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if action == "plan":
        print(
            f"Zoom source checkpoint: completed {len(base['completed_checkpoints'])} "
            f"-> {len(updated['completed_checkpoints'])}; active "
            f"{len(base['active_goal_checkpoints'])} "
            f"-> {len(updated['active_goal_checkpoints'])}; independent queue remains "
            f"{len(updated['next_research'])}; both research cursors preserved."
        )
        return
    if action == "apply":
        if current != base and current != updated and not is_prior_apply(current, base):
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
        completed = matching(current["completed_checkpoints"])
        active = matching(current["active_goal_checkpoints"])
        if completed != [RECORD] or active != [ACTIVE_RECORD]:
            raise ValueError("source checkpoint is missing or differs")
        if current.get("latest_audit") != RECORD or current.get("current_checkpoint") != CURRENT:
            raise ValueError("current checkpoint/latest audit are inconsistent")
        print(
            f"Verified Zoom source checkpoint: completed={len(current['completed_checkpoints'])}, "
            f"active={len(current['active_goal_checkpoints'])}, "
            f"queued={len(current['next_research'])}."
        )
        return
    raise ValueError("usage: plan | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_zoom_b1on_source_checkpoint.py plan|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
