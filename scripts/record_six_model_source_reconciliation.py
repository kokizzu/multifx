#!/usr/bin/env python3
"""Record the selected six-model source reconciliation and next task."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
EXPECTED_HEAD = "174635e9fc86eca3fc6b4705a6be9a80e46a3324"
EXPECTED_CURRENT = (
    "Fractal FM9-family Multiband Compressor per-band External Right detector — "
    "project-authored"
)
EXPECTED_NEXT_FEATURE = (
    "Reconcile the six-model flagship comparison and EFFECTS_MATRIX.md by effect "
    "category against exact-model manufacturer documentation; choose the next "
    "source-backed, non-manual control or effect gap for implementation. Preserve "
    "current model membership and independent expression-volume, footswitch-display, "
    "general-research, and manual-check queues."
)
AUDIT_NAME = "Six-model flagship comparison source reconciliation"
AUDIT_DATE = "2026-12-12"
NEXT_CURSOR = {
    "task": "Flagship effects implementation and capability audit",
    "next_device": "Fractal FM9 Mark II Turbo",
    "next_feature": (
        "Implement a project-authored maximum delay of 16,000 ms on existing "
        "Standard Delay ID 21, retaining its 350 ms default and picker membership. "
        "Measure ring memory, callback-budget CPU share, latency, and allocations "
        "at the current and extended capacities; verify native, prerecorded-guitar "
        "browser/WASM, and Windows paths."
    ),
    "qualification": (
        "The November 2026 Blocks Guide gives a general FM9-family Delay-block "
        "maximum of 16 seconds; exact Mark II Turbo applicability and installed "
        "firmware remain unknown, and the limit is not established for every Delay "
        "algorithm. Treat the project extension as project-authored, not vendor "
        "settings, DSP, or sound parity. Preserve the independent expression-volume, "
        "footswitch-display, general-research, and manual-check queues."
    ),
}
SOURCE_URLS = [
    "https://cdn.rockboard.de/nos/data/erp/Artikell_PDF/Manual_PDF/Melofty/EN/MEL_AXOM_MAX_Manual_EN.pdf",
    "https://apps.apple.com/de/app/melofty/id6762972347?platform=ipad",
    "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates",
    "https://www.fender.com/articles/parts-and-accessories/tone-master-pros-latest-firmware-update-is-one",
    "https://line6.com/helix-stadium-models/",
    "https://manuals.line6.com/en/helix-stadium/live/effect-blocks",
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
    "https://www.fractalaudio.com/fm9-downloads/",
    "https://cdn.inmusicbrands.com/Software/SGEE/5/HeadRush%20Prime%20-%20User%20Guide%20-%20v5.0.0.pdf",
    "https://cdn.inmusicbrands.com/Software/SGEE/52/READ%20ME%20-%20HeadRush%20Prime%20Firmware%20Update%20Instructions%20v5.2.0.pdf",
    "https://wiki.xrecer.com/docs/looper/index.html",
    "https://www.xrecer.com/pages/faq",
]
CHECKPOINT = {
    "name": AUDIT_NAME,
    "date": AUDIT_DATE,
    "device": "Selected AXOM MAX, Tone Master Pro, Helix Stadium XL, FM9 Mark II Turbo, HeadRush Prime, and XR1 source gaps.",
    "feature": "Reconcile documented model-level evidence with existing project roles; record the next implementation candidate without changing effect membership.",
    "category": "Research",
    "picker_index": None,
    "display_number": None,
    "documented_controls": (
        "AXOM V1.7.4 documents 2x9 chains and a CPU display but no model-level "
        "control tables; Fender's current listed v1.8.87 notes only correct Virtual "
        "Capo while its v1.7 article names three polyphonic guitar synths without "
        "tracking or parameter details; Stadium's current catalogue lists Hard Gate "
        "Mono/Stereo and its v1.4 Rev D manual has category-level Sidechain except "
        "Feedbacker but no gate-specific table; the November 2026 Fractal Blocks "
        "Guide's product comparison lists a general FM9 Delay ceiling of 16 seconds "
        "while exact Mark II Turbo applicability conflicts with Downloads metadata; "
        "Prime v5.0.0 C-Verb docs list WAV/AIF/OPUS, first-two-channel multichannel "
        "handling, and a 10-second maximum with no numeric filter settings; XR1 "
        "V1.1.0/FAQ document eight saved Loop Files and up to four minutes per loop, "
        "but not the file format or channel configuration."
    ),
    "project_controls": (
        "Select a project-authored 16,000 ms maximum for existing Standard Delay ID "
        "21, keeping its 350 ms default and picker membership. At 48 kHz stereo the "
        "estimated ring grows from 768,008 B to 6,144,008 B (+5,376,000 B) before "
        "object overhead. This estimate requires automated measurement."
    ),
    "qualification": (
        "This is a selected-gap comparison update, not a fresh complete catalogue "
        "audit of the six brands. Current listed firmware and installed hardware "
        "firmware are distinct; vendor behavior is not inferred from related project "
        "processors. Fractal's general Delay-block limit does not establish every "
        "algorithm's range or exact Mark II Turbo applicability."
    ),
    "status": (
        "Selected source reconciliation is complete and published with the "
        "comparison, canonical Fractal record, effects matrix, and implementation "
        "checklist. The Standard Delay extension is pending implementation and "
        "automated validation."
    ),
    "verification": {
        "documentation": "make -s test-docs, make -s research-verify, jq empty research-state.json, and git diff --check pass.",
        "scope": "Existing effect membership and the 19-item next_research queue are preserved; no GitHub workflow files are changed.",
    },
    "remaining": [
        "Implement and automate the project-authored 16,000 ms Standard Delay ceiling with measured CPU, memory, latency, and allocation results.",
        "Verify browser/WASM Play on the existing local prerecorded Guitar-TECHS DI and the Windows path.",
        "Manual listening, exact FM9 Mark II Turbo/installed-firmware applicability, physical Windows playback, and sustained Android/Linux/Windows device timing remain open.",
        "Other manufacturer-specific unknowns, including XR1 Loop File storage and Prime C-Verb formats, remain separate work items.",
    ],
    "official_source": {"urls": SOURCE_URLS},
    "official_sources": [
        {"title": "AXOM MAX User Manual", "revision": "V1.7.4, dated 2026-08-31; exact model inventory/control tables are absent."},
        {"title": "Tone Master Pro firmware and Pro Control updates", "revision": "v1.8.87 dated 2026-11-23; checked 2026-12-12; installed firmware unknown."},
        {"title": "Helix Stadium model catalogue and Effects manual", "revision": "Catalogue checked 2026-12-12; manual selector v1.4 Rev D; device firmware v1.4.2 dated 2026-10-27; installed firmware unknown."},
        {"title": "Fractal Audio Blocks Guide and FM9 Downloads", "revision": "Guide cover November 2026, printed p. 3 Delay comparison; firmware v12.0 dated 2026-07-07 for FM9 Original/Turbo; exact Mark II Turbo applicability unknown."},
        {"title": "HeadRush Prime User Guide and v5.2.0 notes", "revision": "C-Verb parameters from v5.0.0 §4.4.2 printed p. 25; current listed update v5.2.0 (October 2026); installed firmware unknown."},
        {"title": "XRecer XR1 Looper manual and FAQ", "revision": "User Manual V1.1.0 (November 2026); FAQ states up to four minutes and eight Loop Files; installed firmware unknown."},
    ],
    "source_urls": SOURCE_URLS,
}


def git_text(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, check=True, text=True, capture_output=True
    )
    return result.stdout.strip()


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (
            isinstance(record, dict)
            and record.get("name") == value.get("name")
            and record.get("date") == value.get("date")
        ):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def updated_state(state: dict, head: str) -> dict:
    if state.get("repository") != "https://github.com/kokizzu/multifx":
        raise ValueError("unexpected repository identity")
    if state.get("primary_branch") != "main":
        raise ValueError("expected primary branch main")
    current = state.get("current_checkpoint")
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError("current checkpoint changed since the source audit started")
    if head != EXPECTED_HEAD:
        raise ValueError(f"expected verified pre-audit HEAD {EXPECTED_HEAD}, found {head}")
    for cursor_name in ("continuation_cursor", "capability_audit_cursor"):
        cursor = state.get(cursor_name)
        if not isinstance(cursor, dict) or cursor.get("next_feature") != EXPECTED_NEXT_FEATURE:
            raise ValueError(f"{cursor_name} changed since the source audit started")
    if len(state.get("completed_checkpoints", [])) != 210:
        raise ValueError("completed checkpoint count changed")
    if len(state.get("active_goal_checkpoints", [])) != 93:
        raise ValueError("active checkpoint count changed")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("independent research queue changed")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    if not any(
        isinstance(item, dict)
        and item.get("name") == previous.get("name")
        and item.get("date") == previous.get("date")
        for item in result["completed_checkpoints"]
    ):
        result["completed_checkpoints"].append(copy.deepcopy(previous))
    insert_or_replace(result["completed_checkpoints"], CHECKPOINT)
    insert_or_replace(result["active_goal_checkpoints"], CHECKPOINT)
    result["updated"] = AUDIT_DATE
    result["previous_checkpoint_commit"] = head
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: CHECKPOINT[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(CHECKPOINT)
    result["continuation_cursor"] = copy.deepcopy(NEXT_CURSOR)
    result["capability_audit_cursor"] = copy.deepcopy(NEXT_CURSOR)
    if len(result["next_research"]) != 19:
        raise ValueError("source reconciliation changed the independent queue")
    return result


def write_atomic(payload: str) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".research-state-six-model-", suffix=".tmp", dir=STATE_PATH.parent
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, STATE_PATH)
        directory_fd = os.open(STATE_PATH.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in {"plan", "apply"}:
        raise SystemExit("usage: record_six_model_source_reconciliation.py plan|apply")
    mode = sys.argv[1]
    original = STATE_PATH.read_text(encoding="utf-8")
    state = json.loads(original)
    head = git_text("rev-parse", "HEAD")
    result = updated_state(state, head)
    if result == state:
        print("Selected source reconciliation already recorded")
        return 0
    print(f"Mode: {mode}")
    print(f"Checkpoint: {AUDIT_NAME} ({AUDIT_DATE})")
    print(f"Current checkpoint preserved as previous: {state['current_checkpoint']['name']}")
    print("Independent research queue: preserved (19 items)")
    print(f"Next implementation: {NEXT_CURSOR['next_feature']}")
    if mode == "apply":
        if git_text("status", "--porcelain", "--", "research-state.json"):
            raise SystemExit("research-state.json already has local changes")
        serialized = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        write_atomic(serialized)
        print("Updated research-state.json atomically")
    else:
        print("Plan only; research-state.json unchanged")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
