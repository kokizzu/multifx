#!/usr/bin/env python3
"""Record the source-checked Zoom B1on/B1Xon unmatched-role scope."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from record_zoom_b1on_role_crosswalk_checkpoint import (
    insert_record,
    replace_top_level_value,
)


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-25"
NAME = "Zoom B1on unmatched-role project scope"
DOCUMENT_COMMIT = "0d2bd485607476bab5981ab7b26236767584fe12"
PREVIOUS_CHECKPOINT = "Mono Guitar Synth preset persistence and transition continuity"
EXPECTED_NEXT_FEATURE = (
    "Review the unmatched Zoom B1on/B1Xon Z-Organ, Defret, and Bomber roles for "
    "useful project-authored processors; define and test their audio behavior "
    "before implementation without claiming manufacturer sound or setting parity."
)
NEXT_FEATURE = (
    "Implement P1 SYN-05 as an opt-in additive organ-style partial mode on existing "
    "Mono Guitar Synth ID 52, with project-authored harmonics, guarded schema "
    "migration, focused native/browser/Windows tests, and measured CPU/memory; "
    "then revisit the separate Defret and Bomber candidates."
)

RECORD: dict[str, object] = {
    "name": NAME,
    "date": DATE,
    "category": "Zoom source-to-project role scope",
    "source_revision": {
        "effect_list": (
            "Zoom B1on/B1Xon Effect Types and Parameters, 25-page PDF, © 2014; "
            "printed pages 16–18; checked 2026-12-25."
        ),
        "firmware_page": (
            "The B1on support page lists System Version 1.30; installed firmware "
            "on any unit is unknown. The PDF marks starred effects as Ver. 1.2 additions."
        ),
        "effect_list_url": "https://zoomcorp.com/media/documents/E_B1on_B1Xon_FX-list_100.pdf",
        "support_url": "https://zoomcorp.com/en/us/multi-effects/bass-effects/b1on/b1on-support/",
    },
    "feature": (
        "Separate the documented Z-Organ, Defret, and Bomber roles from current "
        "project behavior and decide which project-authored effects have an "
        "implementable, testable scope."
    ),
    "project_scope": {
        "z_organ": (
            "Prioritize existing P1 SYN-05 as an opt-in additive organ-style mode "
            "on Mono Guitar Synth ID 52. Preserve Saw and effect-disabled defaults; "
            "remain monophonic and do not claim a sample engine, Zoom control mapping, "
            "or Zoom DSP/sound parity."
        ),
        "defret": (
            "Keep a separate bass-oriented Instrument simulation candidate. A "
            "project-authored transient-softening/midrange tone treatment would not "
            "emulate fretless pitch slides; require a bass fixture and listening "
            "before claiming instrument-simulation value."
        ),
        "bomber": (
            "Keep a lower-priority project-authored Special effects candidate. "
            "The source establishes pick triggering and four labels but not burst "
            "waveforms, trigger envelope, or timing."
        ),
    },
    "verification": {
        "source": (
            "Manufacturer PDF p. 18 lists Z-Organ Upper/Lower/Dry/HPF/LPF/Level "
            "and Defret Sense/Color/Level/Tone; p. 16 lists Bomber PTTRN/Decay/"
            "Balance/Threshold/Power/Tone/Level. None is a DSP algorithm or default."
        ),
        "project": (
            "brand/ZOOM.md, FLAGSHIP_EFFECT_COMPARISON.md, and IMPLEMENTATION_CHECKLIST.md "
            "record the role boundaries and SYN-05 design target."
        ),
        "docs": "make -s test-docs passes: 325 source requirements / 354 tracked rows; git diff --check passes.",
        "publication": f"The source scope is published in {DOCUMENT_COMMIT} on main.",
    },
    "remaining": [
        "Implement and validate SYN-05 before treating the organ role as covered.",
        "Defret and Bomber remain separate, unimplemented candidates; do not mark either as covered by unrelated processors.",
    ],
    "qualification": (
        "This is a source-to-project scope decision, not a fresh complete B1on/B1Xon "
        "inventory or a sound, control, tracking, firmware-install, DSP, or latency parity claim."
    ),
    "implementation_commit": DOCUMENT_COMMIT,
    "status": (
        "Z-Organ is assigned to existing SYN-05; Defret and Bomber remain explicit "
        "project-authored candidates with separate behavior requirements."
    ),
}

ACTIVE_RECORD = {
    "name": NAME,
    "date": DATE,
    "category": "Zoom source-to-project role scope",
    "implementation_commit": DOCUMENT_COMMIT,
    "status": "SYN-05 organ mode is next; Defret and Bomber remain unimplemented candidates.",
}

CURRENT = {
    "name": NAME,
    "date": DATE,
    "category": "Zoom B1on/B1Xon unmatched source-role scope",
    "status": "Z-Organ maps to P1 SYN-05; Defret and Bomber need distinct project-authored behavior.",
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout


def published_base() -> tuple[dict[str, object], str]:
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise ValueError("expected verified primary branch main")
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "FETCH_HEAD") or head != git("rev-parse", "origin/main"):
        raise ValueError("fetch and synchronize main before ledger work")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", DOCUMENT_COMMIT, head],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    base_text = git_text("show", f"{DOCUMENT_COMMIT}:research-state.json")
    return json.loads(base_text), base_text


def validate_base(state: dict[str, object]) -> None:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("research state belongs to a different repository")
    if state.get("primary_branch") != "main":
        raise ValueError("research state no longer records main as the primary branch")
    if state.get("current_checkpoint", {}).get("name") != PREVIOUS_CHECKPOINT:
        raise ValueError("the expected prior checkpoint is no longer current")
    if len(state.get("completed_checkpoints", [])) != 454:
        raise ValueError("completed checkpoint count changed; inspect before applying")
    if len(state.get("active_goal_checkpoints", [])) != 214:
        raise ValueError("active checkpoint count changed; inspect before applying")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    cursor = state.get("continuation_cursor")
    if not isinstance(cursor, dict) or cursor.get("next_feature") != EXPECTED_NEXT_FEATURE:
        raise ValueError("continuation cursor changed; inspect before applying")
    if not isinstance(state.get("capability_audit_cursor"), dict):
        raise ValueError("capability_audit_cursor must remain an object")


def updated_state(base: dict[str, object]) -> dict[str, object]:
    validate_base(base)
    updated = copy.deepcopy(base)
    previous = copy.deepcopy(updated["current_checkpoint"])
    previous_audit = updated["latest_audit"]
    if not isinstance(previous, dict) or not isinstance(previous_audit, dict):
        raise ValueError("previous checkpoint/latest audit must remain objects")
    previous_commit = previous_audit.get("implementation_commit")
    if not isinstance(previous_commit, str):
        raise ValueError("previous audit has no implementation commit")
    updated["previous_checkpoint"] = previous
    updated["previous_checkpoint_commit"] = previous_commit
    updated["current_checkpoint"] = copy.deepcopy(CURRENT)
    updated["latest_audit"] = copy.deepcopy(RECORD)
    cursor = copy.deepcopy(updated["continuation_cursor"])
    cursor["next_feature"] = NEXT_FEATURE
    updated["continuation_cursor"] = cursor
    updated["completed_checkpoints"].insert(0, copy.deepcopy(RECORD))
    updated["active_goal_checkpoints"].insert(0, copy.deepcopy(ACTIVE_RECORD))
    updated["updated"] = DATE
    return updated


def render_state_text(base_text: str, updated: dict[str, object]) -> str:
    text = insert_record(base_text, "completed_checkpoints", RECORD)
    text = insert_record(text, "active_goal_checkpoints", ACTIVE_RECORD)
    for key in (
        "previous_checkpoint_commit", "latest_audit", "previous_checkpoint",
        "current_checkpoint", "continuation_cursor", "updated",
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
            prefix=".research-state-zoom-role-scope-", suffix=".tmp", delete=False,
        ) as temporary:
            temporary.write(text)
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, STATE_PATH)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def run_tests(base: dict[str, object], base_text: str) -> None:
    updated = updated_state(base)
    if len(updated["completed_checkpoints"]) != 455:
        raise ValueError("checkpoint test: completed count did not increment once")
    if len(updated["active_goal_checkpoints"]) != 215:
        raise ValueError("checkpoint test: active count did not increment once")
    if updated["next_research"] != base["next_research"]:
        raise ValueError("checkpoint test: independent research queue changed")
    if updated["capability_audit_cursor"] != base["capability_audit_cursor"]:
        raise ValueError("checkpoint test: capability cursor changed")
    expected_cursor = copy.deepcopy(base["continuation_cursor"])
    expected_cursor["next_feature"] = NEXT_FEATURE
    if updated["continuation_cursor"] != expected_cursor:
        raise ValueError("checkpoint test: continuation cursor changed outside next_feature")
    if any(item.get("name") == NAME for item in base["completed_checkpoints"]):
        raise ValueError("checkpoint test: baseline unexpectedly has this checkpoint")
    if json.loads(render_state_text(base_text, updated)) != updated:
        raise ValueError("checkpoint test: serialized state differs from expected state")
    print("Verified Zoom role-scope transform, queue/cursor preservation, and JSON round-trip (7 checks).")


def main(action: str) -> None:
    base, base_text = published_base()
    validate_base(base)
    expected = updated_state(base)
    current_text = STATE_PATH.read_text(encoding="utf-8")
    current = json.loads(current_text)
    if action == "plan":
        print(
            "Zoom role-scope checkpoint: completed 454 -> 455; active 214 -> 215; "
            "queued research remains 19; capability cursor is preserved; next feature is SYN-05 organ layering."
        )
        return
    if action == "test":
        run_tests(base, base_text)
        return
    if action == "apply":
        if current != base and current != expected:
            raise ValueError("research-state.json has unrelated changes; inspect before applying")
        rendered = render_state_text(base_text, expected)
        if current_text != rendered:
            write_atomic(rendered)
        print("Recorded Zoom unmatched-role scope: completed=455, active=215, queued=19.")
        return
    if action == "verify":
        if current != expected:
            raise ValueError("Zoom role-scope checkpoint or continuation cursor is missing/inconsistent")
        print("Verified Zoom role-scope checkpoint: completed=455, active=215, queued=19.")
        return
    raise ValueError("usage: plan | test | apply | verify")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            raise ValueError("usage: record_zoom_special_roles_scope_checkpoint.py plan|test|apply|verify")
        main(sys.argv[1])
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
