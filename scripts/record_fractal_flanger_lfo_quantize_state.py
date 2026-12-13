#!/usr/bin/env python3
"""Plan, record, and verify the published generic Flanger checkpoint."""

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
NAME = "Fractal FM9-family generic Flanger LFO Quantize — Modulation ID 17"
EXPECTED_CURRENT = "Fractal FM9-family Filter LFO Quantize delivery — Stereo Filter ID 96"
GUIDE_URL = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=50"
)
DOWNLOADS_URL = "https://www.fractalaudio.com/fm9-downloads/"
PUBLICATION_PENDING = (
    "- [ ] Publish the validated implementation and comparison docs on verified "
    "upstream `main`; fetch and confirm zero ahead/behind."
)
STATE_PENDING = (
    "- [ ] Record the completed checkpoint in `research-state.json` and advance "
    "only the flagship continuation cursor; preserve all independent research queues."
)
NEXT_FEATURE = (
    "Continue with the source-supported LFO High Cut control on the existing "
    "generic Modulation Flanger ID 17. The November 2026 Blocks Guide, printed "
    "p. 50, says it rounds sharp LFO transitions and warns that saw, square, and "
    "random shapes may click without damping. It gives 50 Hz as basically "
    "unfiltered but no lower bound/default or filter law; verify exact details "
    "before implementation. Preserve the 19-item general queue and all separate "
    "expression, footswitch-display, capability-audit, and other research cursors."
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


def plan() -> None:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    require_ledger_shape(state)
    branch = git("branch", "--show-current")
    remote = git("remote", "get-url", "origin")
    head = git("rev-parse", "HEAD")
    fetched = git("rev-parse", "FETCH_HEAD")
    upstream = git("rev-parse", "origin/main")
    print(f"branch={branch} remote={remote}")
    print(f"HEAD={head} FETCH_HEAD={fetched} origin/main={upstream}")
    print(f"current={state['current_checkpoint'].get('name')}")
    print(
        f"completed={len(state['completed_checkpoints'])} "
        f"active={len(state['active_goal_checkpoints'])} "
        f"independent_queue={len(state['next_research'])} (preserved)"
    )
    print(f"record={NAME}; next={NEXT_FEATURE}")
    print("NOTE: apply is allowed only after the implementation commit is pushed and fetched.")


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
            "Add project-authored LFO Quantize to existing generic Modulation "
            "Flanger ID 17 without changing picker membership or claiming Fractal "
            "settings, DSP, or sound parity."
        ),
        "category": "Modulation",
        "picker_index": 17,
        "display_number": 18,
        "documented_controls": (
            "The November 2026 Blocks Guide describes Flanger LFO Quantize as "
            "turning smooth LFO motion into flat stages similar to sample-and-hold. "
            "It publishes no range, step values, default, phase-bin method, DSP "
            "percentage, or latency. The current FM9 Downloads page describes "
            "the linked guide as Axe-Fx III/FM3 material and lists firmware v12.0 "
            "for Original/Turbo, without separately naming Mark II Turbo."
        ),
        "project_controls": (
            "Off is the default; project-authored phase-bin choices are 2–16. Each "
            "channel holds the sine value at its current bin center and recomputes "
            "only when entering another bin. Runtime activation captures the "
            "current oscillator phase. One normalizes to Off and values above 16 "
            "clamp to 16. No picker row, delay buffer, fixed path latency, or "
            "process allocation is added. Native stereo state grows by 32 B "
            "(4,880 B total from 4,848 B); focused browser/WASM effect memory "
            "grows by 32 B (4,844 B total from 4,812 B)."
        ),
        "verification": {
            "native": (
                "make -s test-fractal-flanger-lfo-quantize passes focused native "
                "Flanger tests, including Off/default, bounds, distinct phase-bin "
                "outputs, and runtime activation phase continuity, plus offline CLI checks."
            ),
            "browser_wasm": (
                "make -s web-test-fractal-flanger-lfo-quantize passes HeadlessChrome "
                "151 Play/capture with the existing local Guitar-TECHS stereo DI "
                "at 48 kHz/48,000 frames. RMS differences from Off are "
                "0.0047349/0.0019785/0.0009882 for 2/8/16 bins; focused effect "
                "memory is 4,844 B and no audio buffer is added."
            ),
            "windows": (
                "make -s test-windows-fractal-flanger-lfo-quantize passes the "
                "portable WASAPI option parser and processor test with zero "
                "callback allocations. Physical Windows endpoint playback is untested."
            ),
            "mingw": (
                "make -s windows-cross-build completes all 107 MinGW targets, "
                "including the live host and processor tests."
            ),
            "resources": (
                "AMD Ryzen 9 5950X GCC Release, 48 kHz stereo/128 frames "
                "(2.666667 ms budget), 3,000 warm-up and 20,000 measured "
                "callbacks/profile/run, repeated three times. Median p95 "
                "callback use/range is 0.119% (0.108–0.158%) / 0.146% "
                "(0.120–0.177%) / 0.143% (0.136–0.206%) / 0.121% "
                "(0.095–0.142%) for Off/2/8/16 bins. Each profile has 4,880 B "
                "native state, zero process allocations, and 0/20,000 deadline "
                "misses/run. Overlapping ranges do not establish an incremental "
                "CPU estimate or device guarantee; added fixed path latency is zero."
            ),
            "documentation": (
                "make -s test-docs verifies 328 source requirements / 353 tracked "
                "rows; make -s research-verify verifies the pre-record state "
                "(240 completed / 19 queued); jq empty research-state.json and "
                "git diff --check pass. The requested brand-sort-test target is "
                "not defined in this checkout."
            ),
        },
        "remaining": [
            "Human listening and physical FM9 comparison remain manual.",
            "Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
            "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain manual.",
            "The project range and phase-bin mapping do not claim Fractal settings, DSP, or sound parity.",
        ],
        "official_sources": [
            {
                "title": "Fractal Audio Systems Blocks Guide",
                "url": GUIDE_URL,
                "revision": (
                    "November 2026; printed Flanger p. 50; describes stepped LFO "
                    "motion similar to sample-and-hold, without a step range, "
                    "default, phase-bin mapping, DSP use, or latency."
                ),
            },
            {
                "title": "Fractal FM9 Downloads and firmware compatibility",
                "url": DOWNLOADS_URL,
                "revision": (
                    "Checked 2026-12-14; page describes the linked guide as "
                    "covering Axe-Fx III/FM3 and lists firmware v12.0 for FM9 "
                    "Original/Turbo, not Mark II Turbo separately."
                ),
            },
        ],
        "source_urls": [GUIDE_URL, DOWNLOADS_URL],
        "qualification": (
            "Project-authored phase-bin behavior on existing generic Flanger ID 17. "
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

    if state.get("current_checkpoint", {}).get("name") == NAME:
        existing = state.get("latest_audit", {}).get("implementation_commit")
        if existing != commit:
            raise SystemExit("Checkpoint is already recorded with a different commit")
        print(f"Already recorded {NAME} at {commit}")
        return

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
        "on origin/main. Continue with the documented Flanger LFO High Cut gap; "
        "preserve the independent 19-item general queue and all separate research cursors."
    )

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
    if PUBLICATION_PENDING not in checklist or STATE_PENDING not in checklist:
        raise SystemExit("Expected pending publication and ledger items are missing")
    checklist = checklist.replace(PUBLICATION_PENDING, publication, 1)
    checklist = checklist.replace(STATE_PENDING, state_recorded, 1)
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
        raise SystemExit("Current checkpoint does not match generic Flanger Quantize")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("Independent 19-item general research queue changed")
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
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, fetched],
        cwd=ROOT, check=True,
    )
    checklist = (ROOT / "IMPLEMENTATION_CHECKLIST.md").read_text(encoding="utf-8")
    if PUBLICATION_PENDING in checklist or STATE_PENDING in checklist:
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
