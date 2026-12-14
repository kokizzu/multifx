#!/usr/bin/env python3
"""Plan, record, and verify the published generic Flanger High Cut checkpoint."""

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
NAME = "Fractal FM9-family generic Flanger LFO High Cut — Modulation ID 17"
EXPECTED_CURRENT = "Fractal FM9-family generic Flanger LFO Quantize — Modulation ID 17"
GUIDE_URL = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=50"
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
    "Add an opt-in, project-authored 50%-duty Square LFO to the existing generic "
    "Modulation Flanger ID 17, keeping Sine as the default. The November 2026 "
    "Blocks Guide documents Flanger LFO Type on printed p. 50 and lists Square "
    "on p. 111; it warns that a square LFO can click without slope or damping. "
    "Exact type choices/settings, FM9 Mark II Turbo applicability, and installed "
    "firmware remain unknown. Use the existing project High Cut control to soften "
    "transitions, preserve picker membership, and make no Fractal parity claim. "
    "Keep the independent 19-item general research queue and all other cursors."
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


def require_ledger_shape(state: dict) -> None:
    if state.get("current_checkpoint", {}).get("name") not in (
        EXPECTED_CURRENT, NAME,
    ):
        raise SystemExit("Research-state current checkpoint changed")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("Independent 19-item research queue changed")
    if not isinstance(state.get("continuation_cursor"), dict):
        raise SystemExit("continuation_cursor is not an object")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise SystemExit(f"{key} is not a list")


def upsert(records: list[dict], record: dict) -> None:
    matches = [
        index for index, existing in enumerate(records)
        if existing.get("name") == record["name"]
        and existing.get("date") == record["date"]
    ]
    if len(matches) > 1:
        raise ValueError(f"duplicate research records for {record['name']}")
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
            "printed Flanger p. 50. Exact FM9 Mark II Turbo applicability and "
            "installed firmware are unknown."
        ),
        "feature": (
            "Add project-authored LFO High Cut to existing generic Modulation "
            "Flanger ID 17 without changing picker membership or claiming Fractal "
            "settings, DSP, or sound parity."
        ),
        "category": "Modulation",
        "picker_index": 17,
        "display_number": 18,
        "documented_controls": (
            "The November 2026 Blocks Guide says lowering Flanger LFO High Cut "
            "filters the waveform and rounds sharp turns; 50 Hz is basically "
            "unfiltered; abrupt saw, square, or random shapes can click or pop "
            "without damping; and slower rates may need a lower cutoff. The guide "
            "publishes no minimum, default, filter law, numeric DSP use, or "
            "latency. Its cover names FM9, while the current Downloads page "
            "describes the linked guide as Axe-Fx III/FM3 material and lists "
            "firmware v12.0 for Original/Turbo without separately naming Mark II Turbo."
        ),
        "project_controls": (
            "The existing generic Modulation Flanger ID 17 has a project-authored "
            "1–50 Hz one-pole smoother. The 50 Hz value is an exact bypass/default; "
            "the coefficient is precomputed on parameter changes, with two channel "
            "state floats. It smooths the existing sine/quantized LFO value; this "
            "row does not add saw/square/random LFO shapes and its control is disabled "
            "in static Filter mode. No picker row, audio buffer, processing "
            "allocation, or fixed latency is added. Range, default, cutoff law, and "
            "bypass behavior are project choices, not Fractal settings or parity. "
            "Native effect state grows by 8 B (4,888 B total from 4,880 B); focused "
            "browser/WASM state grows by 16 B (4,860 B from 4,844 B)."
        ),
        "verification": {
            "native": (
                "make -s test-fractal-flanger-lfo-high-cut passes the focused native "
                "Flanger tests for the 50 Hz default/identity, bounds and NaN fallback, "
                "distinct 2 Hz stereo guitar-like output, Filter-mode isolation, finite "
                "output, and zero process allocations."
            ),
            "browser_wasm": (
                "make -s web-test-fractal-flanger-lfo-high-cut passes HeadlessChrome "
                "151 Play/capture on the existing local Guitar-TECHS stereo DI at "
                "48 kHz/48,000 frames. The 2 Hz capture differs from 50 Hz by RMS "
                "0.0067600831; focused effect memory is 4,860 B and no audio buffer "
                "is added."
            ),
            "windows": (
                "make -s test-windows-fractal-flanger-lfo-high-cut passes the "
                "portable WASAPI parser/processor test for 2 Hz, bounds, wrong-effect "
                "rejection, finite audio, and zero callback allocations. Physical "
                "Windows endpoint playback remains untested."
            ),
            "mingw": (
                "make -s windows-cross-build completes all 107 MinGW targets, "
                "including the shared core, live host, and processor tests."
            ),
            "resources": (
                "AMD Ryzen 9 5950X GCC Release, 48 kHz stereo/128 frames "
                "(2.666667 ms budget), 3,000 warm-up and 20,000 measured callbacks "
                "per profile, repeated three times. Median p95 callback time/range "
                "is 2.080 us (1.600–2.481 us) / 0.078% (0.060–0.093%) at 50 Hz and "
                "1.830 us (1.740–1.830 us) / 0.069% (0.065–0.069%) at 2 Hz. Each "
                "profile has 4,888 B native state, zero process allocations, and "
                "0/20,000 deadline misses/run. The overlapping ranges do not establish "
                "incremental CPU cost or a device estimate; added fixed latency is zero."
            ),
            "documentation": (
                "make -s test-docs verifies 328 source requirements / 353 tracked "
                "rows; make -s research-verify verifies the pre-record state "
                "(241 completed / 19 queued); jq empty research-state.json and "
                "git diff --check pass."
            ),
        },
        "remaining": [
            "Human listening and physical FM9 comparison remain manual.",
            "Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
            "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain manual.",
            "The project range, default, one-pole law, and behavior do not claim Fractal settings, DSP, or sound parity.",
        ],
        "official_sources": [
            {
                "title": "Fractal Audio Systems Blocks Guide",
                "url": GUIDE_URL,
                "revision": (
                    "November 2026; printed Flanger p. 50; qualitative LFO High Cut "
                    "role and 50 Hz unfiltered description. No minimum, default, filter "
                    "law, DSP percentage, or latency is published."
                ),
            },
            {
                "title": "Fractal FM9 Downloads and firmware compatibility",
                "url": DOWNLOADS_URL,
                "revision": (
                    "Checked 2026-12-14; describes the linked guide as covering "
                    "Axe-Fx III/FM3 and lists firmware v12.0 for FM9 Original/Turbo, "
                    "not Mark II Turbo separately."
                ),
            },
        ],
        "source_urls": [GUIDE_URL, DOWNLOADS_URL],
        "qualification": (
            "Project-authored LFO smoothing on existing generic Flanger ID 17. "
            "Preserve exact model/firmware uncertainty; do not claim Fractal "
            "algorithm, settings, DSP, latency, or sound parity."
        ),
        "implementation_commit": commit,
        "status": (
            f"Implementation/docs commit {commit} is published and verified on "
            "origin/main. Native, local-guitar browser/WASM, focused Windows, "
            "MinGW, resource, documentation, and research checks pass; manual "
            "listening, physical playback, and exact model/firmware qualifications remain."
        ),
    }


def plan() -> None:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    require_ledger_shape(state)
    print(f"branch={git('branch', '--show-current')} remote={git('remote', 'get-url', 'origin')}")
    print(
        f"HEAD={git('rev-parse', 'HEAD')} FETCH_HEAD={git('rev-parse', 'FETCH_HEAD')} "
        f"origin/main={git('rev-parse', 'origin/main')}"
    )
    print(f"current={state['current_checkpoint'].get('name')}")
    print(
        f"completed={len(state['completed_checkpoints'])} "
        f"active={len(state['active_goal_checkpoints'])} "
        f"independent_queue={len(state['next_research'])} (preserved)"
    )
    print(f"record={NAME}; next={NEXT_FEATURE}")
    print("NOTE: apply is allowed only after the implementation/docs commit is pushed and fetched.")


def apply() -> None:
    state_path = ROOT / "research-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    require_ledger_shape(state)
    if git("branch", "--show-current") != "main":
        raise SystemExit("Refusing to record a checkpoint outside main")
    if git("remote", "get-url", "origin") != "ssh://git@github.com/kokizzu/multifx.git":
        raise SystemExit("Refusing to record against an unverified origin")
    commit = git("rev-parse", "HEAD")
    for reference in ("FETCH_HEAD", "origin/main"):
        if git("rev-parse", reference) != commit:
            raise SystemExit(f"Implementation commit is not fetched at {reference}")

    existing = state.get("latest_audit", {}).get("implementation_commit")
    if state.get("current_checkpoint", {}).get("name") == NAME and existing != commit:
        raise SystemExit("Checkpoint is already recorded with a different commit")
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
            "on origin/main. Continue with the generic Flanger Square LFO source audit; "
            "preserve the independent 19-item general queue and all separate cursors."
        )
    elif state.get("current_checkpoint", {}).get("name") != NAME:
        raise SystemExit("Research-state current checkpoint changed")

    checklist_path = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    checklist = checklist_path.read_text(encoding="utf-8")
    publication = (
        f"- [x] Published implementation/docs commit {commit} on verified "
        "upstream `main`; a fresh fetch confirms zero ahead/behind."
    )
    state_recorded = (
        f"- [x] Recorded this checkpoint in `research-state.json` with "
        f"{len(state['completed_checkpoints'])} completed checkpoints; advanced "
        "only the flagship cursor and preserved the 19-item general queue."
    )
    if PUBLISH_PENDING in checklist:
        checklist = checklist.replace(PUBLISH_PENDING, publication, 1)
    elif publication not in checklist:
        raise SystemExit("Expected publication checklist item is missing")
    if STATE_PENDING in checklist:
        checklist = checklist.replace(STATE_PENDING, state_recorded, 1)
    elif state_recorded not in checklist:
        raise SystemExit("Expected research-state checklist item is missing")

    write_atomic(state_path, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    write_atomic(checklist_path, checklist)
    print(
        f"Recorded {NAME} at {commit}; completed="
        f"{len(state['completed_checkpoints'])}, "
        f"active={len(state['active_goal_checkpoints'])}, queued=19"
    )


def verify() -> None:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise SystemExit("Current checkpoint does not match generic Flanger High Cut")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("Independent 19-item general research queue changed")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise SystemExit("Flagship continuation cursor does not match the next task")
    matches = [
        item for item in state.get("completed_checkpoints", [])
        if item.get("name") == NAME and item.get("date") == DATE
    ]
    if len(matches) != 1:
        raise SystemExit(f"Expected one completed checkpoint record, found {len(matches)}")
    commit = matches[0].get("implementation_commit")
    if not commit:
        raise SystemExit("Research record lacks implementation commit")
    fetched = git("rev-parse", "FETCH_HEAD")
    subprocess.run(["git", "merge-base", "--is-ancestor", commit, fetched], cwd=ROOT, check=True)
    checklist = (ROOT / "IMPLEMENTATION_CHECKLIST.md").read_text(encoding="utf-8")
    if PUBLISH_PENDING in checklist or STATE_PENDING in checklist:
        raise SystemExit("Publication or ledger item remains pending in the checklist")
    if commit not in checklist:
        raise SystemExit("Published implementation commit is absent from the checklist")
    print(
        f"Verified {NAME}: implementation {commit} is on fetched main; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"active={len(state['active_goal_checkpoints'])}, queued=19"
    )


def main() -> None:
    commands = {"plan": plan, "apply": apply, "verify": verify}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        raise SystemExit(f"usage: {Path(__file__).name} plan|apply|verify")
    commands[sys.argv[1]]()


if __name__ == "__main__":
    main()
