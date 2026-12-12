#!/usr/bin/env python3
"""Reconcile the completed Standard Delay implementation cursor."""

from __future__ import annotations

import copy
import json
import os
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = Path("research-state.json")
CHECKLIST_PATH = Path("IMPLEMENTATION_CHECKLIST.md")
IMPLEMENTATION_COMMIT = "ecf6ae77ef9f3c63ad38b3cdb2d0461e270447f3"
CHECKPOINT_NAME = "Fractal FM9-family Delay block 16-second ceiling — project-authored Standard Delay ID 21"
OLD_CURSOR = {
    "task": "Flagship effects implementation and capability audit",
    "next_device": "Fractal FM9 Mark II Turbo",
    "next_feature": (
        "Implement a project-authored maximum delay of 16,000 ms on existing Standard Delay ID 21, retaining its 350 ms "
        "default and picker membership. Measure ring memory, callback-budget CPU share, latency, and allocations at the "
        "current and extended capacities; verify native, prerecorded-guitar browser/WASM, and Windows paths."
    ),
    "qualification": (
        "The November 2026 Blocks Guide gives a general FM9-family Delay-block maximum of 16 seconds; exact Mark II Turbo "
        "applicability and installed firmware remain unknown, and the limit is not established for every Delay algorithm. "
        "Treat the project extension as project-authored, not vendor settings, DSP, or sound parity. Preserve the independent "
        "expression-volume, footswitch-display, general-research, and manual-check queues."
    ),
}
NEW_CURSOR = {
    "task": "Fractal FM9 Standard Delay 16-second ceiling — manual follow-up only",
    "next_device": "Fractal FM9 Mark II Turbo",
    "next_feature": (
        "Manual-only follow-up for the already published project-authored Standard Delay ID 21 extension: verify exact Mark II "
        "Turbo and installed-firmware applicability, human listening/physical Fractal comparison, physical Windows output, "
        "and sustained Android/Linux/Windows target-device timing. Do not repeat the 16,000 ms implementation."
    ),
    "qualification": (
        f"Implementation commit {IMPLEMENTATION_COMMIT} is published and verified. The November 2026 Blocks Guide documents a "
        "general FM9-family Delay-block ceiling of 16 seconds, not exact Mark II Turbo applicability or installed firmware. "
        "Native, browser/WASM, Windows processor, and MinGW automated checks are complete; only listening and hardware/firmware "
        "validation remains in this capability cursor. Continue the separate XR1 continuation cursor and preserve all 19 "
        "general research items plus the independent expression-volume and footswitch-display queues."
    ),
}
CHECKLIST_MARKER = (
    "- [ ] Human listening, physical Fractal comparison, exact Mark II Turbo/installed-firmware applicability, "
    "physical Windows playback, and sustained Android/Linux/Windows target-device timing remain manual."
)
CHECKLIST_ADDITION = (
    "- [x] 2026-12-13 Reconcile the capability cursor after confirming Standard Delay ID 21's 16,000 ms project-authored "
    f"extension is already published as `{IMPLEMENTATION_COMMIT}`. The Fractal cursor now records only its remaining "
    "manual/firmware checks; the separate XR1 cursor and 19-item general queue remain unchanged."
)


def update_state(source: dict[str, object]) -> dict[str, object]:
    result = copy.deepcopy(source)
    cursor = result.get("capability_audit_cursor")
    records = result.get("completed_checkpoints", [])
    matching = [record for record in records if record.get("name") == CHECKPOINT_NAME]
    if len(matching) != 1:
        raise SystemExit("expected one completed Standard Delay 16-second checkpoint")
    record = matching[0]
    if IMPLEMENTATION_COMMIT not in str(record.get("status", "")):
        raise SystemExit("Standard Delay implementation commit is not recorded in the completed checkpoint")
    remaining = record.get("remaining", [])
    if not any("Mark II Turbo" in item for item in remaining if isinstance(item, str)):
        raise SystemExit("completed Standard Delay checkpoint no longer records the exact-model uncertainty")
    if cursor == NEW_CURSOR:
        verify_state(result)
        return result
    if cursor != OLD_CURSOR:
        raise SystemExit("capability cursor changed; inspect it before advancing")
    if len(result.get("next_research", [])) != 19:
        raise SystemExit("expected all 19 general research items to remain queued")
    result["capability_audit_cursor"] = copy.deepcopy(NEW_CURSOR)
    result["updated"] = "2026-12-13"
    verify_state(result)
    return result


def update_checklist(text: str) -> str:
    if CHECKLIST_ADDITION in text:
        if text.count(CHECKLIST_ADDITION) != 1:
            raise SystemExit("capability cursor checklist note occurs more than once")
        return text
    if text.count(CHECKLIST_MARKER) != 1:
        raise SystemExit("Fractal Standard Delay manual-check marker changed")
    return text.replace(CHECKLIST_MARKER, CHECKLIST_ADDITION + "\n" + CHECKLIST_MARKER, 1)


def verify_state(state: dict[str, object]) -> None:
    if state.get("capability_audit_cursor") != NEW_CURSOR:
        raise SystemExit("capability cursor is not in the manual-only follow-up state")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("general research queue changed; expected 19 items")
    continuation = state.get("continuation_cursor", {})
    if continuation.get("next_device") != "XRecer XR1":
        raise SystemExit("the independent XR1 continuation cursor changed")
    if len(state.get("completed_checkpoints", [])) < 220:
        raise SystemExit("completed research history is unexpectedly short")


def render(root: Path) -> dict[Path, str]:
    state_path = root / STATE_PATH
    checklist_path = root / CHECKLIST_PATH
    state = json.loads(state_path.read_text(encoding="utf-8"))
    updated_state = update_state(state)
    return {
        state_path: json.dumps(updated_state, ensure_ascii=False, indent=2) + "\n",
        checklist_path: update_checklist(checklist_path.read_text(encoding="utf-8")),
    }


def write_atomically(path: Path, content: str) -> None:
    temporary_path: str | None = None
    try:
        descriptor, temporary_path = tempfile.mkstemp(
            prefix=f".{path.name}.standard-delay-cursor.", suffix=".tmp", dir=path.parent
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        os.chmod(temporary_path, path.stat().st_mode)
        if path == ROOT / STATE_PATH:
            json.loads(Path(temporary_path).read_text(encoding="utf-8"))
        os.replace(temporary_path, path)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in {"plan", "apply", "verify"}:
        raise SystemExit("usage: make plan-standard-delay-cursor-checkpoint | apply-standard-delay-cursor-checkpoint | verify-standard-delay-cursor-checkpoint")
    mode = sys.argv[1]
    outputs = render(ROOT)
    changed = [path for path, content in outputs.items() if path.read_text(encoding="utf-8") != content]
    if mode == "plan":
        print(f"Standard Delay implementation: {IMPLEMENTATION_COMMIT}")
        print("Capability cursor change: 16,000 ms implementation -> manual-only Fractal model/firmware/device checks")
        print("Independent XR1 cursor and all 19 general research items remain unchanged")
        for path in changed:
            print(f"  {path.relative_to(ROOT)}")
        if not changed:
            print("Capability cursor and checklist are already reconciled.")
        return
    if mode == "verify":
        verify_state(json.loads((ROOT / STATE_PATH).read_text(encoding="utf-8")))
        if changed:
            raise SystemExit("cursor checkpoint differs from the reviewed plan")
        if CHECKLIST_ADDITION not in (ROOT / CHECKLIST_PATH).read_text(encoding="utf-8"):
            raise SystemExit("Fractal cursor checklist note is missing")
        print("Standard Delay capability cursor and manual-only checklist verified.")
        return
    for path, content in outputs.items():
        if path.read_text(encoding="utf-8") != content:
            write_atomically(path, content)
    verify_state(json.loads((ROOT / STATE_PATH).read_text(encoding="utf-8")))
    print("Reconciled the completed Standard Delay capability cursor; independent queues are preserved.")


if __name__ == "__main__":
    main()
