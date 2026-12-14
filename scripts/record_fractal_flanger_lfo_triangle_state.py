#!/usr/bin/env python3
"""Plan, record, and verify the generic Flanger Triangle LFO checkpoint."""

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
NAME = "Fractal FM9-family generic Flanger LFO Triangle — Modulation ID 17"
EXPECTED_CURRENT = "Fractal FM9-family generic Flanger LFO Square — Modulation ID 17"
EXPECTED_NEXT_FEATURE = (
    "Audit the shared-LFO Triangle waveform as a project-authored option for "
    "generic Modulation Flanger ID 17. The November 2026 Blocks Guide lists "
    "Triangle in its shared LFO waveform reference and says Flanger LFO Type "
    "selects a modulation waveform, but does not establish the exact current "
    "Flanger menu or Triangle-specific controls. Verify source wording and "
    "firmware applicability before implementation; preserve Sine default, "
    "picker membership, the 19-item general queue, and all separate cursors."
)
NEXT_FEATURE = (
    "Select the next source-supported flagship effect from documented model "
    "coverage gaps; verify exact-model evidence before implementation, and "
    "preserve the independent 19-item general research queue and all other "
    "cursors."
)
GUIDE_URL = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf"
)
DOWNLOADS_URL = "https://www.fractalaudio.com/fm9-downloads/"
PUBLISH_PENDING = (
    "- [ ] Run final documentation/research validation and publish the "
    "validated implementation/docs on verified upstream `main`; fetch and "
    "confirm zero ahead/behind."
)
STATE_PENDING = (
    "- [ ] Record this checkpoint in `research-state.json`, advance only the "
    "flagship cursor, and preserve the 19-item general queue plus all "
    "independent cursors."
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


def require_state(state: dict, *, allow_recorded: bool = False) -> None:
    allowed = (EXPECTED_CURRENT, NAME) if allow_recorded else (EXPECTED_CURRENT,)
    if state.get("current_checkpoint", {}).get("name") not in allowed:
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
        i for i, item in enumerate(records)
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
            "printed Flanger LFO Type p. 49 and shared waveform reference p. 111. "
            "Exact FM9 Mark II Turbo applicability and installed firmware are unknown."
        ),
        "feature": (
            "Add an opt-in, project-authored symmetrical linear Triangle LFO to "
            "existing generic Modulation Flanger ID 17; retain Sine as default and "
            "preserve picker membership."
        ),
        "category": "Modulation",
        "picker_index": 17,
        "display_number": 18,
        "documented_controls": (
            "The November 2026 Blocks Guide, printed p. 49, says Flanger LFO Type "
            "selects a waveform. Its shared waveform table, p. 111, lists Triangle "
            "as a symmetrical linear rise/fall at normal 50% duty and notes that its "
            "constant slopes can sound square-like when modulating delay time. The "
            "guide does not establish the exact current Flanger menu, Triangle-specific "
            "Quantize/High Cut interactions, DSP, or latency. The FM9 Downloads page "
            "describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for "
            "Original/Turbo, not Mark II Turbo separately."
        ),
        "project_controls": (
            "Existing generic Modulation Flanger ID 17 adds an opt-in project-authored "
            "Triangle; Sine remains the default. It reuses the existing normalized "
            "phase-cycle accumulator, stereo phase offset, one-pole High Cut smoother, "
            "and phase-bin Quantize cache. Quantize support and waveform mapping are "
            "project choices. No picker row, processor state, delay storage, audio "
            "buffer, fixed latency, or processing allocation is added. State remains "
            "4,896 B native and 4,864 B focused WASM. No Fractal settings, DSP, or "
            "sound parity is claimed."
        ),
        "verification": {
            "native": (
                "make -s test-fractal-flanger-lfo-triangle passes the focused native "
                "Flanger test and offline CLI suite. Coverage includes High Cut, "
                "2/8/16 phase bins, stereo phase, Sine-to-Triangle and "
                "Triangle-to-Sine/Square phase continuity, reset determinism, finite "
                "output, and zero process allocations."
            ),
            "browser_wasm": (
                "make -s web-test-fractal-flanger-lfo-triangle passes HeadlessChrome "
                "151 Play/capture on existing local prerecorded Guitar-TECHS stereo "
                "DI at 48 kHz/48,000 frames. Triangle 2 Hz High Cut differs from the "
                "50 Hz unfiltered shape by RMS 0.005986459929892478; 8-step Quantize "
                "differs from unquantized Triangle by RMS 0.0011449448083471509. "
                "Focused effect state is 4,864 B."
            ),
            "windows": (
                "make -s test-windows-fractal-flanger-lfo-triangle passes the portable "
                "Windows option/parser and callback-processor tests with finite output "
                "and zero callback allocations. Physical Windows endpoint playback is "
                "untested."
            ),
            "mingw": (
                "make -s windows-cross-build passes all 107 MinGW targets, including "
                "the Windows live host and benchmark."
            ),
            "resources": (
                "Four post-build AMD Ryzen 9 5950X GCC Release runs at 48 kHz stereo/128 "
                "frames (2.666667 ms budget), 3,000 warm-up and 20,000 measured calls "
                "per profile/run. The first sample overlapped a 264-target link rebuild "
                "and is excluded; the four post-build runs include one host-loaded "
                "outlier. Whole-Flanger p95 callback-budget shares: Triangle/50 Hz "
                "median 0.073% (0.071–0.171%), Triangle/2 Hz 0.079% (0.076–0.194%), "
                "and Triangle/8-step/2 Hz 0.085% (0.082–0.229%). All profiles have "
                "zero allocations and 0/20,000 deadline misses. Timing spread does not "
                "establish an incremental CPU estimate or device load. Added fixed "
                "latency is zero; native/WASM state is unchanged from Square."
            ),
            "documentation": (
                "Canonical Fractal notes, flagship comparison, effects matrix, latency "
                "report, and implementation checklist were updated. Final make test-docs, "
                "make research-verify, JSON parsing, and git diff --check results are "
                "recorded in the commit/checklist."
            ),
        },
        "remaining": [
            "Exact current Flanger type-menu availability and Triangle-specific vendor controls remain undocumented.",
            "Exact FM9 Mark II Turbo source applicability and installed firmware remain unknown.",
            "Human listening, physical comparison, Windows endpoint playback, and sustained Android/Linux/Windows device timing remain manual.",
            "Project waveform, Quantize interaction, controls, and measurements do not claim Fractal settings, DSP, latency, or sound parity.",
        ],
        "official_sources": [
            {
                "title": "Fractal Audio Systems Blocks Guide",
                "url": f"{GUIDE_URL}#page=111",
                "revision": (
                    "November 2026; printed Flanger LFO Type p. 49 and shared LFO "
                    "waveform reference p. 111. Triangle duty/shape description is "
                    "shared; exact Flanger menu, interaction details, DSP, and latency "
                    "are not published."
                ),
            },
            {
                "title": "Fractal FM9 Downloads and firmware compatibility",
                "url": DOWNLOADS_URL,
                "revision": (
                    "Checked 2026-12-14; linked guide described as Axe-Fx III/FM3 "
                    "material; firmware v12.0 lists Original/Turbo, not Mark II Turbo "
                    "separately. Installed firmware is unknown."
                ),
            },
        ],
        "source_urls": [f"{GUIDE_URL}#page=111", DOWNLOADS_URL],
        "qualification": (
            "Project-authored linear Triangle LFO on existing generic Flanger ID 17. "
            "Preserve exact model/firmware uncertainty; do not claim Fractal algorithm, "
            "settings, DSP, latency, or sound parity."
        ),
        "implementation_commit": commit,
        "status": (
            f"Implementation/docs commit {commit} is published and verified on "
            "origin/main. Native/offline, local-guitar browser/WASM, focused Windows, "
            "MinGW, resource, and documentation checks pass; listening, physical "
            "playback, and model/firmware qualifications remain."
        ),
    }


def plan() -> None:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    require_state(state)
    print(f"branch={git('branch', '--show-current')} origin={git('remote', 'get-url', 'origin')}")
    print(
        f"HEAD={git('rev-parse', 'HEAD')} FETCH_HEAD={git('rev-parse', 'FETCH_HEAD')} "
        f"origin/main={git('rev-parse', 'origin/main')}"
    )
    print(
        f"completed={len(state['completed_checkpoints'])} "
        f"active={len(state['active_goal_checkpoints'])} independent_queue=19"
    )
    print(f"record={NAME}; planned next={NEXT_FEATURE}")
    print("Apply only after implementation/docs is pushed and fetched on main.")


def apply() -> None:
    state_path = ROOT / "research-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    require_state(state, allow_recorded=True)
    if git("branch", "--show-current") != "main":
        raise SystemExit("Refusing to record a checkpoint outside main")
    if git("remote", "get-url", "origin") != "ssh://git@github.com/kokizzu/multifx.git":
        raise SystemExit("Refusing to record against an unverified origin")
    commit = git("rev-parse", "HEAD")
    for ref in ("FETCH_HEAD", "origin/main"):
        if git("rev-parse", ref) != commit:
            raise SystemExit(f"Implementation commit is not fetched at {ref}")

    already_recorded = state.get("current_checkpoint", {}).get("name") == NAME
    if already_recorded:
        records = [
            item for item in state["completed_checkpoints"]
            if item.get("name") == NAME and item.get("date") == DATE
        ]
        if len(records) != 1 or records[0].get("implementation_commit") != commit:
            raise SystemExit("Triangle checkpoint exists but differs from fetched HEAD")
    else:
        previous = copy.deepcopy(state.get("latest_audit", state["current_checkpoint"]))
        record = make_record(commit)
        upsert(state["completed_checkpoints"], previous)
        upsert(state["completed_checkpoints"], record)
        upsert(state["active_goal_checkpoints"], record)
        state["previous_checkpoint"] = previous
        state["previous_checkpoint_commit"] = previous.get("implementation_commit", "")
        state["current_checkpoint"] = {
            key: record[key]
            for key in ("name", "date", "category", "picker_index", "display_number", "status")
        }
        state["latest_audit"] = copy.deepcopy(record)
        state["updated"] = DATE
        state["continuation_cursor"]["next_device"] = "Select next source-supported flagship effect"
        state["continuation_cursor"]["next_feature"] = NEXT_FEATURE
        state["continuation_cursor"]["qualification"] = (
            f"{NAME} implementation/docs commit {commit} is published and verified "
            "on origin/main. Select the next source-supported flagship effect from "
            "documented coverage gaps; preserve the independent 19-item general "
            "research queue and all other cursors."
        )

    checklist_path = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    checklist = checklist_path.read_text(encoding="utf-8")
    publication = (
        f"- [x] Published implementation/docs commit {commit} on verified "
        "upstream `main`; a fresh fetch confirms zero ahead/behind."
    )
    recorded = (
        f"- [x] Recorded this checkpoint in `research-state.json` with "
        f"{len(state['completed_checkpoints'])} completed checkpoints; advanced "
        "only the flagship cursor and preserved the 19-item general queue plus "
        "all independent cursors."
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
    require_state(state, allow_recorded=True)
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise SystemExit("Current checkpoint does not match generic Flanger Triangle")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise SystemExit("Flagship continuation cursor differs from planned next item")
    matches = [
        item for item in state["completed_checkpoints"]
        if item.get("name") == NAME and item.get("date") == DATE
    ]
    if len(matches) != 1:
        raise SystemExit(f"Expected one Triangle record, found {len(matches)}")
    commit = matches[0].get("implementation_commit")
    if not commit:
        raise SystemExit("Triangle record lacks the implementation commit")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, git("rev-parse", "FETCH_HEAD")],
        cwd=ROOT, check=True,
    )
    checklist = (ROOT / "IMPLEMENTATION_CHECKLIST.md").read_text(encoding="utf-8")
    if PUBLISH_PENDING in checklist or STATE_PENDING in checklist or commit not in checklist:
        raise SystemExit("Checklist publication/ledger state is incomplete")
    print(
        f"Verified Triangle checkpoint {commit}; completed={len(state['completed_checkpoints'])}, "
        "independent_queue=19"
    )


def main() -> None:
    commands = {"plan": plan, "apply": apply, "verify": verify}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        raise SystemExit(f"usage: {Path(__file__).name} plan|apply|verify")
    commands[sys.argv[1]]()


if __name__ == "__main__":
    main()
