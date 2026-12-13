#!/usr/bin/env python3
"""Plan, apply, and verify the published Stereo Filter All-Pass LFO checkpoint."""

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
NAME = "Fractal FM9-family All-Pass LFO — Stereo Filter ID 96"
EXPECTED_CURRENT = "Fractal FM9-family All-Pass Order — Stereo Filter ID 96"
EXPECTED_FEATURE = (
    "Enable the documented available LFO control on the project-authored All-Pass Cascade "
    "in existing Stereo Filter ID 96 using the shared project LFO path. Keep numeric mapping "
    "project-authored, add native/browser/WASM/Windows regression coverage, and measure CPU "
    "percentage and state/latency; preserve Fractal model/firmware uncertainty."
)
NEXT_DEVICE = "Remaining source-supported flagship effects queue"
NEXT_FEATURE = (
    "Continue the independent source-supported flagship effects queue from current canonical "
    "manufacturer evidence and implementation records. Select the next independently useful "
    "control with specific source support, categorized picker placement, sensible defaults, "
    "native/browser-WASM prerecorded-guitar/Windows coverage, and CPU/memory/latency/allocation "
    "measurements. Keep exact model/firmware gaps, Stadium 3 OSC parameter gaps, XR1 gaps, and "
    "the separate research queues explicit."
)
CHECKLIST_PENDING = (
    "- [ ] Publish the validated LFO update, research ledger, and continuation cursor "
    "on `main`, then verify zero ahead/behind."
)

CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Fractal FM9-family comparison candidate; exact Mark II Turbo applicability and "
        "installed firmware are unknown."
    ),
    "feature": (
        "Enable the documented LFO availability on the project-authored All-Pass Cascade in "
        "the existing Stereo Filter at picker ID 96, with an Off default, shared project LFO "
        "controls, and no new picker membership."
    ),
    "category": "Filters & wah",
    "picker_index": 96,
    "display_number": 97,
    "documented_controls": (
        "The November 2026 Fractal Audio Systems Blocks Guide, printed p. 45 / PDF p. 46, "
        "states LFO is available for All-Pass. It provides no LFO target, rate, waveform, "
        "depth, sweep law, numeric bounds/defaults, DSP cost, or latency. The guide cover "
        "names FM9; the FM9 Downloads page describes the linked guide as Axe-Fx III/FM3 "
        "material and lists v12.0 for Original/Turbo without naming Mark II Turbo separately. "
        "Exact applicability and installed firmware remain unknown."
    ),
    "project_controls": (
        "The existing All-Pass Cascade reuses the project's optional shared LFO, Off by default. "
        "Free rate is 0.05–20 Hz (0.5 Hz default); project Sine, Triangle, Square, Saw Up, Saw "
        "Down, and Random shapes plus existing duty and step quantization remain available. "
        "Cutoff sweeps logarithmically from Frequency (1,000 Hz default) to Modulation Frequency "
        "(4,000 Hz default), refreshing coefficients every 16 frames. These mappings, ranges, "
        "and defaults do not claim Fractal settings or sound parity. Enabling LFO adds 0 B state, "
        "no buffer, no fixed latency, and no processing allocations."
    ),
    "verification": {
        "native": (
            "make -s test-stereo-filter passes. The All-Pass LFO regression proves bounded finite "
            "signal changes against static operation, equal fixed state, and zero process-time "
            "allocation."
        ),
        "browser_wasm": (
            "make -s web-test-stereo-filter passes with HeadlessChrome 151, rebuilt WASM, and the "
            "existing local Guitar-TECHS stereo DI. The test verifies the All-Pass stage control, "
            "disabled-by-default LFO UI, UI-to-Worklet configuration, stage-dependent output, "
            "and LFO-on/off output difference during Play/capture."
        ),
        "windows": (
            "make -s test-windows-stereo-filter passes. It verifies bounded All-Pass LFO options, "
            "static/LFO callback output difference RMS 0.22266204, exact shared-core parity "
            "(both RMS errors 0.00000000), equal 39,256 B state, and zero callback allocations. "
            "make -s windows-cross-build passes all 101 configured MinGW targets, including the "
            "Windows live host and processor test executable. No physical Windows endpoint was run."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Release, 48 kHz stereo/128 frames (2.666667 ms budget), 3,000 "
            "warm-up and 20,000 measured processor calls per profile. One stage static/LFO p95 "
            "is 0.3053% / 0.3206% of budget; twelve stages static/LFO is 0.7414% / 0.8190%. "
            "All four profiles have 0/20,000 deadline misses. Native state is 39,256 B for all "
            "stage counts and LFO states; fixed latency and processing allocation are zero. These "
            "are isolated desktop processor-call measurements, not device or vendor DSP figures."
        ),
        "documentation": (
            "make -s verify-stereo-filter-allpass-docs, make -s test-docs, "
            "make -s research-verify, jq empty research-state.json, and git diff --check pass. "
            "All-Pass manufacturer scope, exact Mark II Turbo applicability, and installed "
            "firmware remain qualified."
        ),
    },
    "remaining": [
        "Human listening and exact FM9 Mark II Turbo comparison remain manual.",
        "Exact Mark II Turbo documentation/firmware applicability and installed firmware remain unverified.",
        "Physical Windows endpoint playback and sustained Android/Linux/Windows device timing remain manual.",
        "The project LFO mapping does not claim Fractal control law, DSP, settings, or sound parity.",
    ],
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46",
            "revision": (
                "November 2026; All-Pass, printed p. 45 / PDF p. 46; states LFO is available "
                "but gives no mapping or values. Exact Mark II Turbo applicability unknown."
            ),
        },
        {
            "title": "Fractal FM9 Downloads and firmware compatibility",
            "url": "https://www.fractalaudio.com/fm9-downloads/",
            "revision": (
                "Checked 2026-12-14; linked guide scope says Axe-Fx III/FM3 and firmware v12.0 "
                "lists Original/Turbo without a separate Mark II Turbo entry."
            ),
        },
        {
            "title": "Fractal FM9 Mark II Turbo product page",
            "url": "https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit",
            "revision": "Model identity reference only; guide/firmware applicability remains unresolved.",
        },
    ],
    "source_urls": [
        "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46",
        "https://www.fractalaudio.com/fm9-downloads/",
        "https://shop.fractalaudio.com/products/fm9-mark-ii-turbo-amp-modeler-multi-fx-floor-unit",
    ],
    "qualification": (
        "Fractal documents LFO availability only; all project LFO routing, sweep law, controls, "
        "ranges, defaults, DSP, latency, and output are project-authored. Preserve the model and "
        "firmware uncertainty."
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


def published_checklist_line(implementation_commit: str) -> str:
    return (
        f"- [x] Published validated All-Pass LFO implementation/docs `{implementation_commit}` "
        "on verified `main`; research ledger and continuation cursor are recorded, and fresh "
        "fetch confirms zero ahead/behind."
    )


def updated_checklist(text: str, implementation_commit: str) -> str:
    published = published_checklist_line(implementation_commit)
    if CHECKLIST_PENDING in text:
        if text.count(CHECKLIST_PENDING) != 1:
            raise ValueError("expected exactly one pending All-Pass LFO publication item")
        return text.replace(CHECKLIST_PENDING, published, 1)
    if text.count(published) == 1:
        return text
    raise ValueError("implementation checklist lacks the pending or published LFO item")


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
        "origin/main at zero ahead/behind. Focused native, browser/WASM local-guitar, portable "
        "Windows, MinGW, documentation, and performance checks pass; only the recorded manual "
        "and exact model/firmware scope qualifications remain for this checkpoint."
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
        f"All-Pass LFO implementation/docs {implementation_commit} are published and verified "
        "on origin/main. Continue with the next independent source-supported flagship effect; "
        "preserve exact model/firmware gaps and separate expression-volume, footswitch-display, "
        "capability-audit, XR1, and 19-item general-research queues."
    )
    return result


def verify_state(state: dict, implementation_commit: str) -> None:
    current = state.get("current_checkpoint", {})
    latest = state.get("latest_audit", {})
    if current.get("name") != NAME or latest.get("name") != NAME:
        raise ValueError("current_checkpoint/latest_audit do not identify Stereo Filter All-Pass LFO")
    if latest.get("implementation_commit") != implementation_commit:
        raise ValueError("research ledger does not contain the published All-Pass LFO commit")
    for list_name in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(
            isinstance(item, dict) and item.get("name") == NAME
            and item.get("implementation_commit") == implementation_commit
            for item in state.get(list_name, [])
        ):
            raise ValueError(f"{list_name} is missing the All-Pass LFO checkpoint")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    cursor = state.get("continuation_cursor", {})
    if cursor.get("next_device") != NEXT_DEVICE or cursor.get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor does not identify the next source-supported flagship task")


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
            raise ValueError("published All-Pass LFO implementation commit is missing from the ledger")
    else:
        implementation_commit = git_value("rev-parse", "HEAD")

    if mode == "verify":
        verify_state(state, implementation_commit)
        if published_checklist_line(implementation_commit) not in checklist:
            raise ValueError("IMPLEMENTATION_CHECKLIST.md does not record the published LFO checkpoint")
        print(f"Verified All-Pass LFO checkpoint {implementation_commit} and next flagship cursor")
        return 0

    planned_state = updated_state(state, implementation_commit)
    planned_checklist = updated_checklist(checklist, implementation_commit)
    print(f"Checkpoint: {NAME}")
    print(f"Implementation/docs commit: {implementation_commit}")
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
    if published_checklist_line(implementation_commit) not in CHECKLIST_PATH.read_text(encoding="utf-8"):
        raise ValueError("checklist publication marker did not persist")
    print("Updated published checkpoint, continuation cursor, and project checklist; other queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
