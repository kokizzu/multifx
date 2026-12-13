#!/usr/bin/env python3
"""Plan, apply, and verify the published All-Pass Feedback research checkpoint."""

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
NAME = "Fractal FM9-family All-Pass Feedback — Stereo Filter ID 96"
EXPECTED_CURRENT = "HeadRush Prime Looper 2× Playback Speed — Phrase Looper ID 60"
NEXT_DEVICE = "Remaining source-supported flagship effects queue"
NEXT_FEATURE = (
    "Continue the independent source-supported flagship effects queue after the All-Pass "
    "Feedback checkpoint. Select independently useful manufacturer-documented controls, keep "
    "the categorized picker and existing model membership, and verify native, browser/WASM "
    "prerecorded-guitar Play, Windows, CPU, memory, latency, and allocation behavior. Preserve "
    "exact model/firmware qualifications and all separate research queues."
)
CHECKLIST_PENDING = (
    "- [ ] Publish the validated All-Pass Feedback implementation/docs and research "
    "ledger on verified `main`, then confirm zero ahead/behind."
)

CHECKPOINT = {
    "name": NAME,
    "date": DATE,
    "device": (
        "Fractal FM9-family comparison candidate; exact Mark II Turbo applicability and "
        "installed firmware are unknown."
    ),
    "feature": (
        "Implement the Blocks Guide-named All-Pass Feedback role on the existing project "
        "All-Pass Cascade within Stereo Filter picker ID 96, without adding an effect row or "
        "changing existing delay-All-Pass/FeedbackComb controls."
    ),
    "category": "Filters & wah",
    "picker_index": 96,
    "display_number": 97,
    "documented_controls": (
        "The November 2026 Fractal Audio Systems Blocks Guide, printed p. 45 / PDF p. 46, "
        "lists All-Pass Order 1–12 and says Gain is replaced by Feedback. It does not provide "
        "the Feedback law, topology, numeric range/default, DSP meter usage, or latency. The "
        "guide cover names FM9; the FM9 Downloads page describes the linked guide as Axe-Fx "
        "III/FM3 material and lists v12.0 for Original/Turbo without naming Mark II Turbo "
        "separately. Exact applicability and installed firmware remain unknown."
    ),
    "project_controls": (
        "Separate project-authored coefficient −0.95…+0.95, zero default, feeding the previous "
        "cascade output into the cascade input. This chosen one-sample recursive topology is not "
        "a Fractal implementation claim. FeedbackComb and the legacy delay-based All-Pass "
        "continue using the existing `feedback` parameter. The feedback history is two fixed "
        "float values for stereo; its coefficient is bounded and finite-recovered. No new picker "
        "membership is added."
    ),
    "verification": {
        "native": (
            "make -s test-stereo-filter passes. Focused tests verify zero-default neutrality, "
            "legacy feedback isolation, positive and negative output changes, ±0.95 bounds, "
            "12-stage maximum-feedback finite output, deterministic reset, unchanged memory "
            "across stage count, and zero process allocations."
        ),
        "browser_wasm": (
            "make -s web-test-stereo-filter passes in HeadlessChrome 151 with the existing local "
            "48 kHz stereo Guitar-TECHS direct-input recording. The 38-value API carries the "
            "separate feedback control; Play/capture verifies the visible default-zero control "
            "and a distinct nonzero-feedback output."
        ),
        "windows": (
            "make -s test-windows-stereo-filter passes the bounded CLI parser and portable "
            "WASAPI processor callback. Nonzero feedback versus zero feedback produces "
            "difference RMS 0.07910909, each callback matches the shared StereoFilter core with "
            "0.00000000 RMS error, fixed reported state is 39,264 B, and callback allocations "
            "are zero. The MinGW cross-build completes all 115/115 targets."
        ),
        "performance": (
            "AMD Ryzen 9 5950X Release; 48 kHz stereo/128 frames, 2.666667 ms callback budget, "
            "3,000 warm-up and 20,000 measured calls per profile. All eight All-Pass profiles "
            "have 0/20,000 deadline misses and 39,264 B state. At matched 250 Hz–5 kHz controls, "
            "feedback 0.65 p95 is 0.1830% / 0.4271% at one/twelve stages; zero-feedback controls "
            "are 0.1860% / 0.4313%. These one-run percentile deltas vary with host scheduling and "
            "do not establish a stable incremental CPU cost. Feedback adds 8 B to the earlier "
            "39,256 B All-Pass state, no per-stage memory, buffer, process allocation, or fixed "
            "signal-path latency. This is processor-call timing, not Fractal DSP or a device guarantee."
        ),
        "documentation": (
            "make -s verify-stereo-filter-allpass-docs, make -s test-docs, make -s "
            "research-verify, jq empty research-state.json, and git diff --check pass. Source "
            "scope and exact Mark II Turbo/installed-firmware limits remain explicit."
        ),
    },
    "remaining": [
        "Human listening and physical FM9 comparison remain manual.",
        "Exact FM9 Mark II Turbo guide/firmware applicability and installed firmware remain unknown.",
        "Physical Windows endpoint playback and sustained Android/Linux/Windows device timing remain manual.",
        "The project-authored recurrence/range/default do not claim Fractal topology, settings, DSP, or sound parity.",
    ],
    "official_sources": [
        {
            "title": "Fractal Audio Systems Blocks Guide",
            "url": "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf#page=46",
            "revision": (
                "November 2026; All-Pass, printed p. 45 / PDF p. 46; Order 1–12, Feedback "
                "control named, no law/range/default/DSP/latency supplied; exact Mark II Turbo applicability unknown."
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
        "Fractal documents the Feedback control name only. Coefficient, recurrence, defaults, "
        "DSP, latency, and output are project-authored. Preserve model and firmware uncertainty; "
        "do not infer Fractal topology, DSP use, settings, or sound parity."
    ),
}


def git_value(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def published_checklist_line(commit: str) -> str:
    return (
        f"- [x] Published validated All-Pass Feedback implementation/docs `{commit}` "
        "on verified `main`; the source/performance ledger and cursor are recorded, and "
        "fresh fetch confirms zero ahead/behind."
    )


def insert_record(records: list, record: dict) -> None:
    for index, existing in enumerate(records):
        if (isinstance(existing, dict) and existing.get("name") == NAME
                and existing.get("date") == DATE):
            records[index] = copy.deepcopy(record)
            return
    records.append(copy.deepcopy(record))


def updated_state(state: dict, implementation_commit: str) -> dict:
    current = state.get("current_checkpoint")
    if isinstance(current, dict) and current.get("name") == NAME:
        verify_state(state, implementation_commit)
        return copy.deepcopy(state)
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    if not isinstance(state.get("continuation_cursor"), dict):
        raise ValueError("continuation_cursor must remain an object")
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
        "origin/main. Native, local-guitar browser/WASM Play, portable Windows parser/callback, "
        "MinGW, performance, documentation, and research checks pass; only recorded manual "
        "checks and exact model/firmware qualifications remain for this checkpoint."
    )
    insert_record(result["completed_checkpoints"], checkpoint)
    insert_record(result["active_goal_checkpoints"], checkpoint)
    result["updated"] = DATE
    result["previous_checkpoint_commit"] = implementation_commit
    result["previous_checkpoint"] = previous
    result["current_checkpoint"] = {
        key: checkpoint[key]
        for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    result["latest_audit"] = copy.deepcopy(checkpoint)
    result["continuation_cursor"]["next_device"] = NEXT_DEVICE
    result["continuation_cursor"]["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"]["qualification"] = (
        f"All-Pass Feedback implementation/docs {implementation_commit} are published and "
        "verified on origin/main. Continue the independent source-supported flagship queue; "
        "preserve exact model/firmware gaps and separate expression-volume, footswitch-display, "
        "capability-audit, XR1, and 19-item general-research queues."
    )
    return result


def verify_state(state: dict, implementation_commit: str) -> None:
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent general-research queue was not preserved")
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise ValueError("current_checkpoint does not identify All-Pass Feedback")
    latest = state.get("latest_audit", {})
    if latest.get("name") != NAME or latest.get("implementation_commit") != implementation_commit:
        raise ValueError("latest_audit does not identify the published All-Pass Feedback commit")
    if state.get("continuation_cursor", {}).get("next_device") != NEXT_DEVICE:
        raise ValueError("continuation cursor does not identify the next flagship queue")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("continuation cursor does not preserve the next flagship requirements")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not any(
            isinstance(item, dict) and item.get("name") == NAME
            and item.get("implementation_commit") == implementation_commit
            for item in state.get(key, [])
        ):
            raise ValueError(f"{key} is missing the All-Pass Feedback checkpoint")


def write_atomic(path: Path, contents: str) -> None:
    mode = stat.S_IMODE(path.stat().st_mode)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(contents)
        temporary_path = Path(temporary.name)
    os.chmod(temporary_path, mode)
    os.replace(temporary_path, path)


def updated_checklist(text: str, commit: str) -> str:
    published = published_checklist_line(commit)
    if CHECKLIST_PENDING in text:
        if text.count(CHECKLIST_PENDING) != 1:
            raise ValueError("expected exactly one pending All-Pass Feedback checklist item")
        return text.replace(CHECKLIST_PENDING, published, 1)
    if text.count(published) == 1:
        return text
    raise ValueError("implementation checklist lacks the pending/published Feedback item")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    checklist = CHECKLIST_PATH.read_text(encoding="utf-8")
    if mode == "verify" or state.get("current_checkpoint", {}).get("name") == NAME:
        commit = state.get("latest_audit", {}).get("implementation_commit")
        if not isinstance(commit, str) or not commit:
            raise ValueError("published All-Pass Feedback commit is missing from research-state.json")
    else:
        commit = git_value("rev-parse", "HEAD")
    if mode == "verify":
        verify_state(state, commit)
        if published_checklist_line(commit) not in checklist:
            raise ValueError("IMPLEMENTATION_CHECKLIST.md does not record the Feedback commit")
        print(f"Verified All-Pass Feedback checkpoint {commit}")
        return 0

    planned_state = updated_state(state, commit)
    planned_checklist = updated_checklist(checklist, commit)
    print(f"Checkpoint: {NAME}")
    print(f"Implementation/docs commit: {commit}")
    print(f"Completed checkpoints after apply: {len(planned_state['completed_checkpoints'])}")
    print(f"Active-goal checkpoints after apply: {len(planned_state['active_goal_checkpoints'])}")
    print(f"Independent general-research items preserved: {len(planned_state['next_research'])}")
    print(f"Next device: {NEXT_DEVICE}")
    if mode == "plan":
        print("Plan only; research-state.json and IMPLEMENTATION_CHECKLIST.md are unchanged")
        return 0

    if git_value("branch", "--show-current") != "main":
        raise ValueError("apply requires verified primary branch main")
    if git_value("rev-parse", "HEAD") != git_value("rev-parse", "origin/main"):
        raise ValueError("HEAD must equal freshly fetched origin/main before applying the checkpoint")
    if "github.com/kokizzu/multifx" not in git_value("remote", "get-url", "origin"):
        raise ValueError("origin is not kokizzu/multifx")

    if state == planned_state and checklist == planned_checklist:
        print("Already current; research-state.json and IMPLEMENTATION_CHECKLIST.md unchanged")
        return 0
    write_atomic(STATE_PATH, json.dumps(planned_state, ensure_ascii=False, indent=2) + "\n")
    write_atomic(CHECKLIST_PATH, planned_checklist)
    written = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    verify_state(written, commit)
    if published_checklist_line(commit) not in CHECKLIST_PATH.read_text(encoding="utf-8"):
        raise ValueError("Feedback publication marker did not persist")
    print("Updated All-Pass Feedback checkpoint, cursor, and checklist; other queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
