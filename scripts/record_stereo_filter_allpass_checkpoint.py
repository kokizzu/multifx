#!/usr/bin/env python3
"""Plan, apply, and verify the published Stereo Filter All-Pass checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
CHECKLIST_PATH = ROOT / "IMPLEMENTATION_CHECKLIST.md"
DATE = "2026-12-14"
NAME = "Fractal FM9-family All-Pass Order — Stereo Filter ID 96"
EXPECTED_CURRENT = "Fender Tone Master Pro Grunt Boost — project-authored processor"
EXPECTED_FEATURE = (
    "Fractal FM9 Mark II Turbo comparison candidate: audit the documented All-Pass filter "
    "Order/stage count on existing Stereo Filter ID 96, confirm exact model and installed-firmware "
    "applicability, then implement the source-supported project control with native, browser/WASM, "
    "and Windows coverage if the current sources support it. Preserve the remaining Fractal "
    "source-scope and device/firmware qualifications."
)
NEXT_DEVICE = "Fractal FM9-family Stereo Filter All-Pass LFO control"
NEXT_FEATURE = (
    "Enable the documented available LFO control on the project-authored All-Pass Cascade in "
    "existing Stereo Filter ID 96 using the shared project LFO path. Keep numeric mapping "
    "project-authored, add native/browser/WASM/Windows regression coverage, and measure CPU "
    "percentage and state/latency; preserve Fractal model/firmware uncertainty."
)
CHECKLIST_PENDING = (
    "- [ ] Publish the validated feature on verified `main`, update the research ledger/cursor, "
    "and confirm zero ahead/behind."
)

CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": "Fractal FM9-family comparison candidate; exact Mark II Turbo applicability and installed firmware are unknown.",
    "feature": (
        "Map the documented 1–12 All-Pass Order stage count to a separate project-authored "
        "All-Pass Cascade in the existing Stereo Filter at picker ID 96; preserve the legacy "
        "delay-based All-Pass and active picker membership."
    ),
    "category": "Filters & wah",
    "picker_index": 96,
    "display_number": 97,
    "documented_controls": (
        "The November 2026 Fractal Audio Systems Blocks Guide, printed p. 45 / PDF p. 46, "
        "documents All-Pass Order 1–12, says All-Pass replaces Gain with Feedback, and notes "
        "LFO availability. It gives no all-pass equation, topology, numeric default, DSP, or "
        "latency. The guide cover names FM9; the FM9 Downloads page describes the linked guide "
        "as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo without naming Mark II "
        "Turbo separately. Exact applicability and installed firmware remain unknown."
    ),
    "project_controls": (
        "Project-authored 1–12 repeated second-order digital biquad all-pass sections, default "
        "one stage, separate from the existing delay-based All-Pass. Only stage count is mapped. "
        "The guide's Feedback control, internal topology, settings, DSP, and sound parity are not "
        "implemented or claimed. Fixed Stereo Filter state is 39,256 B at 48 kHz stereo (+288 B "
        "for fixed array capacity); selecting stages adds no memory, fixed latency, or process "
        "allocation."
    ),
    "verification": {
        "native": (
            "make -s test-stereo-filter passes the focused native test. It verifies the one-stage "
            "default, 1..12 bounds, magnitude preservation, phase change by stage count, fixed "
            "memory, and zero process allocations."
        ),
        "browser_wasm": (
            "make -s web-test-stereo-filter rebuilds WASM and passes HeadlessChrome 151 local "
            "Guitar-TECHS DI Play/capture. One- and twelve-stage controls reach WASM and produce "
            "distinct bounded output."
        ),
        "windows": (
            "make -s test-windows-stereo-filter passes the portable WASAPI parser/callback test; "
            "it verifies 1..12 bounds, shared-core output, equal fixed memory, and zero callback "
            "allocations. make -s windows-cross-build passes all 115 configured MinGW targets, "
            "including the Windows host and test executable. No physical Windows endpoint was run."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Release, 48 kHz stereo/128 frames, 3,000 warm-up and 20,000 "
            "measured calls per profile. One stage: p50/p95/p99/p99.9/max 0.1568/0.1613/"
            "0.2798/0.4890/1.7265% of a 2.666667 ms callback budget, 0/20,000 misses. Twelve "
            "stages: 0.3788/0.3829/0.7155/0.9690/1.3695%, 0/20,000 misses. These are isolated "
            "processor-call measurements, not vendor DSP or target-device guarantees."
        ),
        "documentation": (
            "make -s verify-stereo-filter-allpass-docs verifies the Fractal brand page, flagship "
            "comparison, latency report, implementation checklist, and effect matrix. make -s "
            "test-docs and make -s research-verify pass; JSON parsing and git diff --check pass."
        ),
    },
    "remaining": [
        "Human listening and exact FM9 Mark II Turbo comparison remain manual.",
        "Confirm exact model applicability and installed firmware; the available Fractal sources do not establish either.",
        "Physical Windows endpoint playback and sustained Android/Linux/Windows device timing remain manual.",
        "The independent project-authored cascade does not claim Fractal Feedback behavior, topology, DSP, settings, or sound parity.",
    ],
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46",
            "revision": "November 2026; All-Pass, printed p. 45 / PDF p. 46; Order 1–12, Gain replaced by Feedback, LFO available. Exact Mark II Turbo applicability unknown.",
        },
        {
            "title": "Fractal FM9 Downloads and firmware compatibility",
            "url": "https://www.fractalaudio.com/fm9-downloads/",
            "revision": "Checked 2026-12-14; linked guide scope says Axe-Fx III/FM3 and firmware v12.0 lists Original/Turbo, without a separate Mark II Turbo entry.",
        },
        {
            "title": "Fractal FM9 Mark II Turbo product page",
            "url": "https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit",
            "revision": "Model identity reference only; does not resolve the guide/firmware applicability gap.",
        },
    ],
    "source_urls": [
        "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46",
        "https://www.fractalaudio.com/fm9-downloads/",
        "https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit",
    ],
    "qualification": (
        "The guide documents stage count and LFO availability, not the cascade equation, "
        "Feedback control law, control defaults, DSP, latency, or sound. Keep this as a "
        "project-authored effect and preserve the exact model/firmware uncertainty."
    ),
}


def git_value(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def insert_or_replace(records: list, value: dict) -> None:
    for index, record in enumerate(records):
        if (isinstance(record, dict) and record.get("name") == value["name"]
                and record.get("date") == value["date"]):
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def expected_checklist_line(implementation_commit: str) -> str:
    return (
        f"- [x] Published implementation/docs `{implementation_commit}` on verified `main`; "
        "this checkpoint records the research state and next LFO task, with a fresh fetch at "
        "zero ahead/behind."
    )


def updated_checklist(text: str, implementation_commit: str) -> str:
    if CHECKLIST_PENDING not in text:
        completed = expected_checklist_line(implementation_commit)
        if text.count(completed) == 1:
            return text
        raise ValueError("expected the All-Pass publication item in IMPLEMENTATION_CHECKLIST.md")
    if text.count(CHECKLIST_PENDING) != 1:
        raise ValueError("expected exactly one pending All-Pass publication item")
    return text.replace(CHECKLIST_PENDING, expected_checklist_line(implementation_commit), 1)


def updated_state(state: dict, implementation_commit: str) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == NAME:
        verify_state(state, implementation_commit)
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if state.get("continuation_cursor", {}).get("next_feature") != EXPECTED_FEATURE:
        raise ValueError("the flagship continuation cursor changed")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    if not any(
        isinstance(item, dict) and item.get("name") == previous.get("name")
        and item.get("date") == previous.get("date")
        for item in result["completed_checkpoints"]
    ):
        result["completed_checkpoints"].append(copy.deepcopy(previous))

    checkpoint = copy.deepcopy(CHECKPOINT)
    checkpoint["implementation_commit"] = implementation_commit
    checkpoint["status"] = (
        f"Implementation/docs commit {implementation_commit} is published and verified on "
        "origin/main at zero ahead/behind. Focused native, browser/WASM, portable Windows, "
        "MinGW, documentation, and benchmark checks pass; only the recorded manual/source "
        "scope and device qualifications remain for this checkpoint."
    )
    insert_or_replace(result["completed_checkpoints"], checkpoint)
    insert_or_replace(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = DATE
    result["previous_checkpoint_commit"] = implementation_commit
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = checkpoint
    result["continuation_cursor"]["next_device"] = NEXT_DEVICE
    result["continuation_cursor"]["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"]["qualification"] = (
        f"All-Pass stage-count implementation/docs {implementation_commit} are published and "
        "verified on origin/main. The documented LFO-available control is the next bounded "
        "project-authored extension; Fractal numeric mapping and exact Mark II Turbo/firmware "
        "applicability remain unknown. Preserve the independent expression-volume, "
        "footswitch-display, capability-audit, XR1, source-scope, and 19-item general-research "
        "queues."
    )
    return result


def verify_state(state: dict, implementation_commit: str) -> None:
    current = state.get("current_checkpoint", {})
    latest = state.get("latest_audit", {})
    if current.get("name") != NAME or latest.get("name") != NAME:
        raise ValueError("current_checkpoint/latest_audit do not identify Stereo Filter All-Pass")
    if latest.get("implementation_commit") != implementation_commit:
        raise ValueError("research ledger does not contain the published implementation commit")
    for list_name in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(
            isinstance(item, dict) and item.get("name") == NAME
            and item.get("implementation_commit") == implementation_commit
            for item in state.get(list_name, [])
        ):
            raise ValueError(f"{list_name} is missing the All-Pass checkpoint")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    cursor = state.get("continuation_cursor", {})
    if cursor.get("next_device") != NEXT_DEVICE or cursor.get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor does not identify the next All-Pass LFO item")


def write_atomic(path: Path, contents: str) -> None:
    original_mode = stat.S_IMODE(path.stat().st_mode)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(contents)
        temporary_path = Path(temporary.name)
    os.chmod(temporary_path, original_mode)
    os.replace(temporary_path, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    checklist = CHECKLIST_PATH.read_text(encoding="utf-8")
    current_name = state.get("current_checkpoint", {}).get("name")
    if mode == "verify" or current_name == NAME:
        implementation_commit = state.get("latest_audit", {}).get("implementation_commit")
        if not isinstance(implementation_commit, str) or not implementation_commit:
            raise ValueError("the published All-Pass implementation commit is missing from the ledger")
    else:
        implementation_commit = git_value("rev-parse", "HEAD")

    if mode == "verify":
        verify_state(state, implementation_commit)
        if expected_checklist_line(implementation_commit) not in checklist:
            raise ValueError("IMPLEMENTATION_CHECKLIST.md does not record the published All-Pass checkpoint")
        print(f"Verified All-Pass checkpoint {implementation_commit} and next LFO cursor")
        return 0

    planned_state = updated_state(state, implementation_commit)
    planned_checklist = updated_checklist(checklist, implementation_commit)
    print(f"Checkpoint: {NAME}")
    print(f"Implementation commit: {implementation_commit}")
    print(f"Completed checkpoints after apply: {len(planned_state['completed_checkpoints'])}")
    print(f"Active-goal checkpoints after apply: {len(planned_state['active_goal_checkpoints'])}")
    print(f"Independent general-research items preserved: {len(planned_state['next_research'])}")
    print(f"Next device: {NEXT_DEVICE}")
    if mode == "plan":
        print("Plan only; research-state.json and IMPLEMENTATION_CHECKLIST.md are unchanged")
        return 0

    if git_value("branch", "--show-current") != "main":
        raise ValueError("apply requires the verified primary branch main")
    if git_value("rev-parse", "HEAD") != git_value("rev-parse", "origin/main"):
        raise ValueError("HEAD must equal freshly fetched origin/main before applying the checkpoint")
    remote = git_value("remote", "get-url", "origin")
    if "github.com/kokizzu/multifx" not in remote:
        raise ValueError("origin is not kokizzu/multifx")

    if state == planned_state and checklist == planned_checklist:
        print("Already current; research-state.json and checklist unchanged")
        return 0
    write_atomic(STATE_PATH, json.dumps(planned_state, ensure_ascii=False, indent=2) + "\n")
    write_atomic(CHECKLIST_PATH, planned_checklist)
    written_state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    verify_state(written_state, implementation_commit)
    if expected_checklist_line(implementation_commit) not in CHECKLIST_PATH.read_text(encoding="utf-8"):
        raise ValueError("checklist publication marker did not persist")
    print("Updated published checkpoint, continuation cursor, and project checklist; other queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
