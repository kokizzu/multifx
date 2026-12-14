#!/usr/bin/env python3
"""Plan, record, and verify the generic Flanger Square LFO checkpoint."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-12-14"
NAME = "Fractal FM9-family generic Flanger LFO Square — Modulation ID 17"
EXPECTED_CURRENT = "Fractal FM9-family generic Flanger LFO High Cut — Modulation ID 17"
GUIDE_URL = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=49"
)
DOWNLOADS_URL = "https://www.fractalaudio.com/fm9-downloads/"
PUBLISH_PENDING = (
    "- [ ] Publish the validated implementation/docs on verified upstream "
    "`main`, then fetch and confirm zero ahead/behind."
)
STATE_PENDING = (
    "- [ ] Record this completed checkpoint in `research-state.json` and "
    "advance only the flagship cursor; preserve the 19-item general queue and "
    "all independent cursors."
)
NEXT_FEATURE = (
    "Audit the shared-LFO Triangle waveform as a project-authored option for "
    "generic Modulation Flanger ID 17. The November 2026 Blocks Guide lists "
    "Triangle in its shared LFO waveform reference and says Flanger LFO Type "
    "selects a modulation waveform, but does not establish the exact current "
    "Flanger menu or Triangle-specific controls. Verify source wording and "
    "firmware applicability before implementation; preserve Sine default, "
    "picker membership, the 19-item general queue, and all separate cursors."
)


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(content)
        staged = Path(temporary.name)
    os.replace(staged, path)


def require_shape(state: dict) -> None:
    if state.get("current_checkpoint", {}).get("name") not in (
        EXPECTED_CURRENT, NAME,
    ):
        raise SystemExit("Research-state current checkpoint changed")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("Independent 19-item general research queue changed")
    if not isinstance(state.get("continuation_cursor"), dict):
        raise SystemExit("continuation_cursor is not an object")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise SystemExit(f"{key} is not an array")


def upsert(records: list[dict], record: dict) -> None:
    matches = [
        index for index, item in enumerate(records)
        if item.get("name") == record["name"] and item.get("date") == record["date"]
    ]
    if len(matches) > 1:
        raise ValueError(f"duplicate records for {record['name']}")
    if matches:
        records[matches[0]] = copy.deepcopy(record)
    else:
        records.append(copy.deepcopy(record))


def make_record(commit: str) -> dict:
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "Fractal FM9-family comparison candidate; November 2026 Blocks Guide, "
            "printed Flanger pp. 49–50 and shared waveform reference p. 111. Exact "
            "FM9 Mark II Turbo applicability and installed firmware are unknown."
        ),
        "feature": (
            "Add an opt-in, project-authored fixed-50%-duty Square LFO to existing "
            "generic Modulation Flanger ID 17; retain Sine as default and preserve "
            "picker membership."
        ),
        "category": "Modulation",
        "picker_index": 17,
        "display_number": 18,
        "documented_controls": (
            "The November 2026 Blocks Guide says Flanger LFO Type selects a "
            "waveform (printed p. 49), describes LFO High Cut rounding sharp "
            "transitions and warns square modulation can click or pop when it "
            "changes delay time (p. 50), and lists Square in its shared waveform "
            "reference at normal 50% duty (p. 111). It does not establish the exact "
            "current Flanger type menu, a model-specific Square implementation, "
            "numeric DSP cost, or latency. The FM9 Downloads page describes the "
            "linked guide as Axe-Fx III/FM3 material and lists v12.0 for Original/"
            "Turbo without separately naming Mark II Turbo."
        ),
        "project_controls": (
            "The existing generic Modulation Flanger ID 17 adds an opt-in "
            "fixed-50%-duty Square LFO; Sine remains default. Existing project "
            "1–50 Hz one-pole High Cut smooths Square transitions; phase-bin "
            "Quantize is disabled and bypassed for Square. No picker row, delay "
            "storage, audio buffer, fixed latency, or processing allocation is "
            "added. Native state is 4,896 B (+8 B from the previous checkpoint) "
            "and focused WASM effect memory is 4,864 B (+4 B). Waveform mapping, "
            "duty, damping, values, and defaults are project choices, not Fractal "
            "settings, DSP, or sound parity."
        ),
        "verification": {
            "native": (
                "make -s test-fractal-flanger-lfo-square passes the focused native "
                "Flanger tests and offline CLI regression. Tests cover the Sine "
                "default, Square distinction, High Cut damping, stereo phase, finite "
                "audio, invalid-value fallback, and zero process allocations."
            ),
            "browser_wasm": (
                "make -s web-test-fractal-flanger-lfo-square passes HeadlessChrome "
                "151 Play/capture on existing local Guitar-TECHS stereo DI at "
                "48 kHz/48,000 frames. Square/2 Hz High Cut differs from Sine by "
                "RMS 0.003933700377188348; focused WASM effect memory is 4,864 B."
            ),
            "windows": (
                "make -s test-windows-fractal-flanger-lfo-square passes the portable "
                "Windows option/parser and callback-processor tests, including "
                "guitar-like signal response, finite output, and zero allocations. "
                "Physical Windows endpoint playback remains untested."
            ),
            "mingw": (
                "make -s windows-cross-build passes: the final code change rebuilt "
                "96 MinGW targets, following a full 107/107-target build before "
                "the final small C++ optimization."
            ),
            "resources": (
                "Three AMD Ryzen 9 5950X GCC Release runs at 48 kHz stereo/128 frames "
                "(2.666667 ms budget), 3,000 warm-up and 20,000 measured calls per "
                "profile/run. Median p95 and run range for the whole Flanger: "
                "Sine/50 Hz 2.070 us (1.581–2.241 us), 0.078% (0.059–0.084%); "
                "Square/50 Hz 2.380 us (1.530–2.600 us), 0.089% (0.057–0.098%); "
                "Sine/2 Hz 2.471 us (1.731–3.130 us), 0.093% (0.065–0.117%); "
                "Square/2 Hz 1.760 us (1.750–2.500 us), 0.066% (0.066–0.094%). "
                "Every profile has zero allocations and 0/20,000 deadline misses. "
                "The host was contended (load near 11, four FFmpeg jobs plus "
                "OBS/ClickHouse); overlapping ranges do not establish incremental "
                "CPU cost. These are desktop whole-processor shares, not a vendor "
                "DSP reading or target-device estimate. Added fixed latency is zero."
            ),
            "documentation": (
                "Source citations, exact model/firmware qualifications, canonical "
                "brand notes, flagship comparison, effects matrix, latency report, "
                "and implementation checklist were updated. make -s test-docs, "
                "make -s research-verify, jq empty research-state.json, and git diff "
                "--check pass before recording. The requested comparison-verify and "
                "brand-sort-test targets are absent from the Makefiles; no comparison "
                "inventory or brand filename ordering changed in this checkpoint."
            ),
        },
        "remaining": [
            "Human listening and physical FM9 comparison remain manual.",
            "Exact FM9 Mark II Turbo guide applicability and installed firmware remain unknown.",
            "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain manual.",
            "Project waveform mapping, duty, controls, and measurements do not claim Fractal settings, DSP, or sound parity.",
        ],
        "official_sources": [
            {
                "title": "Fractal Audio Systems Blocks Guide",
                "url": GUIDE_URL,
                "revision": (
                    "November 2026; printed Flanger LFO Type p. 49, LFO High Cut "
                    "p. 50, shared LFO waveform reference p. 111. Exact current "
                    "Flanger choices, Square-specific settings, DSP, and latency "
                    "are not published."
                ),
            },
            {
                "title": "Fractal FM9 Downloads and firmware compatibility",
                "url": DOWNLOADS_URL,
                "revision": (
                    "Checked 2026-12-14; linked guide described as Axe-Fx III/FM3 "
                    "material; firmware v12.0 lists Original/Turbo, not Mark II "
                    "Turbo separately."
                ),
            },
        ],
        "source_urls": [GUIDE_URL, DOWNLOADS_URL],
        "qualification": (
            "Project-authored fixed-duty Square waveform on existing generic "
            "Flanger ID 17. Preserve exact model/firmware uncertainty; do not claim "
            "Fractal algorithm, settings, DSP, latency, or sound parity."
        ),
        "implementation_commit": commit,
        "status": (
            f"Implementation/docs commit {commit} is published and verified on "
            "origin/main. Native/offline, local-guitar browser/WASM, focused "
            "Windows, MinGW, resource, and documentation checks pass; manual "
            "listening, physical playback, and model/firmware qualifications remain."
        ),
    }


def plan() -> None:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    require_shape(state)
    print(f"branch={git('branch', '--show-current')} origin={git('remote', 'get-url', 'origin')}")
    print(
        f"HEAD={git('rev-parse', 'HEAD')} FETCH_HEAD={git('rev-parse', 'FETCH_HEAD')} "
        f"origin/main={git('rev-parse', 'origin/main')}"
    )
    print(f"current={state['current_checkpoint'].get('name')}")
    print(
        f"completed={len(state['completed_checkpoints'])} "
        f"active={len(state['active_goal_checkpoints'])} independent_queue=19 (preserved)"
    )
    print(f"record={NAME}; next={NEXT_FEATURE}")
    print("NOTE: record only after the implementation/docs commit is pushed and fetched.")


def apply() -> None:
    state_path = ROOT / "research-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    require_shape(state)
    if git("branch", "--show-current") != "main":
        raise SystemExit("Refusing to record a checkpoint outside main")
    if git("remote", "get-url", "origin") != "ssh://git@github.com/kokizzu/multifx.git":
        raise SystemExit("Refusing to record against an unverified origin")
    commit = git("rev-parse", "HEAD")
    for ref in ("FETCH_HEAD", "origin/main"):
        if git("rev-parse", ref) != commit:
            raise SystemExit(f"Implementation commit is not fetched at {ref}")

    if state.get("current_checkpoint", {}).get("name") == EXPECTED_CURRENT:
        previous = copy.deepcopy(state.get("latest_audit", state["current_checkpoint"]))
        previous_commit = previous.get("implementation_commit", "")
        record = make_record(commit)
        upsert(state["completed_checkpoints"], previous)
        upsert(state["completed_checkpoints"], record)
        upsert(state["active_goal_checkpoints"], record)
        state["previous_checkpoint"] = previous
        state["previous_checkpoint_commit"] = previous_commit
        state["current_checkpoint"] = {
            key: record[key]
            for key in ("name", "date", "category", "picker_index", "display_number", "status")
        }
        state["latest_audit"] = copy.deepcopy(record)
        state["updated"] = DATE
        state["continuation_cursor"]["next_device"] = "Fractal FM9-family generic Flanger"
        state["continuation_cursor"]["next_feature"] = NEXT_FEATURE
        state["continuation_cursor"]["qualification"] = (
            f"{NAME} implementation/docs commit {commit} is published and verified "
            "on origin/main. Audit the shared-LFO Triangle waveform as the next "
            "generic Flanger feature; preserve the independent 19-item general queue "
            "and all separate cursors."
        )
    elif state.get("current_checkpoint", {}).get("name") != NAME:
        raise SystemExit("Research-state current checkpoint changed")

    checklist_path = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    checklist = checklist_path.read_text(encoding="utf-8")
    publication = (
        f"- [x] Published implementation/docs commit {commit} on verified "
        "upstream `main`; a fresh fetch confirms zero ahead/behind."
    )
    recorded = (
        f"- [x] Recorded this checkpoint in `research-state.json` with "
        f"{len(state['completed_checkpoints'])} completed checkpoints; advanced "
        "only the flagship cursor and preserved the 19-item general queue."
    )
    if PUBLISH_PENDING in checklist:
        checklist = checklist.replace(PUBLISH_PENDING, publication, 1)
    elif publication not in checklist:
        raise SystemExit("Publication checklist item is missing")
    if STATE_PENDING in checklist:
        checklist = checklist.replace(STATE_PENDING, recorded, 1)
    elif recorded not in checklist:
        raise SystemExit("Research-state checklist item is missing")
    write_atomic(state_path, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    write_atomic(checklist_path, checklist)
    print(
        f"Recorded {NAME} at {commit}; completed={len(state['completed_checkpoints'])}, "
        "independent_queue=19"
    )


def verify() -> None:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    require_shape(state)
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise SystemExit("Current checkpoint does not match generic Flanger Square")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise SystemExit("Flagship continuation cursor differs from planned next item")
    matches = [
        item for item in state["completed_checkpoints"]
        if item.get("name") == NAME and item.get("date") == DATE
    ]
    if len(matches) != 1:
        raise SystemExit(f"Expected one Square record, found {len(matches)}")
    commit = matches[0].get("implementation_commit")
    if not commit:
        raise SystemExit("Square record lacks the implementation commit")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, git("rev-parse", "FETCH_HEAD")],
        cwd=ROOT, check=True,
    )
    checklist = (ROOT / "IMPLEMENTATION_CHECKLIST.md").read_text(encoding="utf-8")
    if PUBLISH_PENDING in checklist or STATE_PENDING in checklist or commit not in checklist:
        raise SystemExit("Checklist publication/ledger state is incomplete")
    print(
        f"Verified Square checkpoint {commit}; completed={len(state['completed_checkpoints'])}, "
        "independent_queue=19"
    )


def main() -> None:
    commands = {"plan": plan, "apply": apply, "verify": verify}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        raise SystemExit(f"usage: {Path(__file__).name} plan|apply|verify")
    commands[sys.argv[1]]()


if __name__ == "__main__":
    main()
