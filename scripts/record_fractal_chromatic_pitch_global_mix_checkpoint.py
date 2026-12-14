#!/usr/bin/env python3
"""Record the published Fractal Pitch Global Mix checkpoint."""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "research-state.json"
DATE = "2026-12-14"
NAME = "Fractal FM9-family Chromatic Pitch Global Mix — Pitch ID 112"
EXPECTED_CURRENT = "Fractal FM9-family Chromatic Pitch Block Level — Pitch ID 112"
EXPECTED_CURSOR = (
    "Continue the source-backed Fractal Pitch Mix audit after Block Level: check the "
    "Pitch-specific Bypass Mode options and Global Mix scope/law in official documents, "
    "then implement an eligible documented control on existing Pitch ID 112. Preserve "
    "picker membership, exact Mark II Turbo/firmware uncertainty, the independent "
    "19-item research queue, and all other cursors."
)
NEXT_FEATURE = (
    "Continue the Fractal Pitch Mix audit after Global Mix: verify which Bypass Mode "
    "choices the exact Pitch block documents and whether their behavior is specified; "
    "implement only source-supported choices on existing Pitch ID 112. If Pitch-specific "
    "choices remain unpublished, retain the gap and move to another eligible source-backed "
    "flagship feature. Preserve picker membership, exact Mark II Turbo/firmware uncertainty, "
    "the independent 19-item research queue, and all other cursors."
)
BLOCKS_GUIDE_COMMON = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=5"
)
BLOCKS_GUIDE_PITCH = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=87"
)
FM9_DOWNLOADS = "https://www.fractalaudio.com/fm9-downloads/"


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def upsert(records: list[dict[str, object]], value: dict[str, object]) -> None:
    for index, record in enumerate(records):
        if record.get("name") == value["name"]:
            records[index] = copy.deepcopy(value)
            return
    records.append(copy.deepcopy(value))


def make_record(implementation_commit: str) -> dict[str, object]:
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "Fractal FM9-family Pitch block. The November 2026 Blocks Guide cover names "
            "FM9, while the live FM9 Downloads page describes the linked guide as "
            "Axe-Fx III/FM3 material and lists firmware v12.0 for Original/Turbo. Exact "
            "Mark II Turbo applicability and installed firmware are unknown."
        ),
        "feature": (
            "Add an opt-in, project-authored effect-local Global Mix offset to existing "
            "Chromatic Pitch ID 112 without changing picker membership."
        ),
        "category": "Pitch",
        "picker_index": 112,
        "display_number": 113,
        "documented_controls": (
            "The November 2026 Blocks Guide Common Mix/Level page (printed p. 4 / PDF "
            "p. 5) defines Global Mix as a switch applying a ±50% offset from the shared "
            "Effects Mix parameter in SETUP: Global. Pitch is listed among the supported "
            "blocks; the Pitch Mix page is printed p. 86 / PDF p. 87. The Pitch-specific "
            "combination equation is not stated. The live FM9 Downloads page, checked "
            "2026-12-14, describes the linked guide as Axe-Fx III/FM3 material and lists "
            "v12.0 for FM9 Original/Turbo without naming Mark II Turbo separately."
        ),
        "project_controls": (
            "Project-authored switch defaults Off; offset range is −50…+50 percentage "
            "points with default 0. When enabled, the project adds offset/100 to the "
            "stored base Mix and clamps the effective result to [0, 1]. Base Mix is "
            "unchanged. The setting is effect-local, not the shared Effects Mix control, "
            "a cross-preset assignment, or general preset persistence. Browser/WASM "
            "indices 53/54 carry enable and offset while shorter legacy payloads remain "
            "accepted. This is not Fractal settings, DSP, or sound parity."
        ),
        "verification": {
            "native": (
                "make -s test-fractal-chromatic-pitch passes; tests cover Off/0 defaults, "
                "±50 bounds, nonfinite fallback, base-Mix preservation, effective output, "
                "clamping, realtime parameter updates, fixed memory, and zero processing "
                "allocations. The same target also verifies initial Block Level is applied "
                "when the effect is constructed."
            ),
            "browser_wasm": (
                "make -s web-test-fractal-chromatic-pitch passes HeadlessChrome 151 with "
                "the existing local prerecorded Guitar-TECHS stereo DI at 48 kHz through "
                "normal Play/capture. UI bounds/default and payload mapping for base Mix "
                "35%, enabled, and +20 points pass; output is finite and nonzero with RMS "
                "0.016339376766096037. Active WASM effect state is 2,759,792 B. The test "
                "does not claim repeat-capture equivalence because pitch-shifter captures "
                "vary between runs."
            ),
            "windows": (
                "make -s test-windows-fractal-chromatic-pitch-global-mix passes 2/2 "
                "focused parser and WASAPI route CTests. Base 35% plus 20 points matches "
                "direct Mix 55%, remains finite, and makes zero callback allocations. "
                "make -s test-windows-fractal-chromatic-pitch-balance also passes the "
                "existing Balance/Block Level path after its target was corrected to "
                "rebuild the test executable."
            ),
            "mingw": (
                "make -s windows-cross-build compiles all 117 MinGW targets, including "
                "the Windows host, benchmark, and WASAPI processor test. Cross-compilation "
                "does not verify physical Windows endpoint playback."
            ),
            "resources": (
                "Three paired AMD Ryzen 9 5950X Release runs used four-voice Balanced "
                "Pitch at 48 kHz stereo/128 frames (2.666667 ms budget), 2,000 warmups, "
                "and 20,000 measured callbacks/setting. Whole-effect Off/On p50/p95/p99/"
                "p99.9/max shares were 25.88/37.31/64.88/136.12/150.64% and "
                "25.88/37.05/63.19/130.95/159.23% (run 1); "
                "25.35/36.11/57.49/125.44/157.76% and "
                "25.39/36.15/59.59/124.35/141.94% (run 2); "
                "25.39/36.26/74.40/132.56/158.66% and "
                "25.43/36.23/78.60/132.71/159.90% (run 3). Paired p95 deltas were "
                "+6.22/+5.93/+6.15 points; wall misses were 135/125, 90/94, and "
                "141/154 per 20,000. Host load averages were 24.87/20.07/13.31 over "
                "1/5/15 minutes. Timing does not establish a stable incremental cost or "
                "deadline safety. Native state is 2,777,792 B and active WASM state "
                "2,759,792 B (+8 B from Block Level); no additional fixed latency, buffer, "
                "or process allocation. Existing Balanced wet latency remains 5.333 ms; "
                "dry remains immediate. These callback shares are not Fractal DSP-meter "
                "percentages or device guarantees."
            ),
            "documentation": (
                "brand/FRACTAL.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, "
                "LATENCY_AND_QUALITY.md, and IMPLEMENTATION_CHECKLIST.md record the "
                "source qualification, local mapping, payload indices, performance, "
                "and remaining manual checks. make -s test-docs, make -s research-verify, "
                "jq empty research-state.json, and git diff --check pass after ledger "
                "publication. The full make -s test passes 193/193 CTests."
            ),
        },
        "remaining": [
            "The Pitch-specific Global Mix combination equation remains unpublished; the project mapping is additive percentage points and does not recreate shared global assignment or preset persistence.",
            "Exact FM9 Mark II Turbo guide/firmware applicability and installed firmware remain unknown.",
            "Human listening, physical FM9/Windows playback, and sustained Android/Linux/Windows target-device measurements remain manual.",
            "Pitch Mix Bypass Mode choices are the next source-audit item.",
        ],
        "official_sources": [
            {
                "title": "Fractal Audio Systems Blocks Guide",
                "url": "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
                "revision": (
                    "November 2026; cover names FM9. Common Mix/Level and Global Mix "
                    "definition printed p. 4 / PDF p. 5; Pitch Mix page printed p. 86 / "
                    "PDF p. 87; checked 2026-12-14."
                ),
            },
            {
                "title": "Fractal FM9 Downloads and firmware compatibility",
                "url": FM9_DOWNLOADS,
                "revision": (
                    "Checked 2026-12-14; page describes the linked Blocks Guide as "
                    "Axe-Fx III/FM3 material and firmware v12.0 as compatible with FM9 "
                    "Original/Turbo, without a separate Mark II Turbo listing."
                ),
            },
        ],
        "source_urls": [BLOCKS_GUIDE_COMMON, BLOCKS_GUIDE_PITCH, FM9_DOWNLOADS],
        "qualification": (
            "Fractal documents the Global Mix role, shared setting, approximate ±50% "
            "offset range, and inclusion on Pitch, but not Pitch's combination equation. "
            "The additive percentage-point mapping and local switch are project choices. "
            "Do not infer exact Mark II Turbo applicability, installed firmware, Fractal "
            "DSP use, or hardware behavior from this implementation."
        ),
        "implementation_commit": implementation_commit,
        "status": (
            f"Implementation/docs commit {implementation_commit} is published and "
            "verified on origin/main. Native, local-guitar browser/WASM Play, focused "
            "Windows parser/processor, MinGW, full native tests, docs, and research "
            "checks pass; source, model, firmware, and manual qualifications remain."
        ),
    }


def updated_state(state: dict[str, object], implementation_commit: str) -> dict[str, object]:
    current = state.get("current_checkpoint")
    cursor = state.get("continuation_cursor")
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if not isinstance(cursor, dict) or cursor.get("next_feature") != EXPECTED_CURSOR:
        raise ValueError("flagship continuation cursor changed; preserve and review it")
    if not re.fullmatch(r"[0-9a-f]{40}", implementation_commit):
        raise ValueError("implementation commit must be a full 40-character SHA")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue changed")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise ValueError(f"{key} must remain a list")

    result = copy.deepcopy(state)
    previous = copy.deepcopy(current)
    record = make_record(implementation_commit)
    upsert(result["completed_checkpoints"], record)
    upsert(result["active_goal_checkpoints"], record)
    result["updated"] = DATE
    result["previous_checkpoint"] = previous
    result["previous_checkpoint_commit"] = implementation_commit
    result["current_checkpoint"] = {
        "name": NAME,
        "date": DATE,
        "category": "Pitch",
        "picker_index": 112,
        "display_number": 113,
        "status": record["status"],
    }
    result["latest_audit"] = copy.deepcopy(record)
    result["continuation_cursor"]["next_device"] = "Fractal FM9 family — Pitch Mix controls"
    result["continuation_cursor"]["next_feature"] = NEXT_FEATURE
    result["continuation_cursor"]["qualification"] = (
        f"{NAME} implementation/docs commit {implementation_commit} is published and "
        "recorded. Continue with exact Pitch Mix Bypass Mode choices; preserve the "
        "Mark II Turbo/firmware uncertainty, manual hardware checks, picker membership, "
        "and the independent 19-item research, expression-volume, footswitch-display, "
        "capability-audit, and XR1 cursors."
    )
    return result


def write_state(state: dict[str, object]) -> None:
    mode = STATE_PATH.stat().st_mode & 0o777
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(state, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.chmod(temporary_path, mode)
    os.replace(temporary_path, STATE_PATH)


def verify_state(state: dict[str, object]) -> None:
    current = state.get("current_checkpoint", {})
    latest = state.get("latest_audit", {})
    if current.get("name") != NAME or latest.get("name") != NAME:
        raise ValueError("current_checkpoint/latest_audit do not identify Global Mix")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    for list_name in ("completed_checkpoints", "active_goal_checkpoints"):
        matches = [
            item for item in state.get(list_name, [])
            if isinstance(item, dict) and item.get("name") == NAME and item.get("date") == DATE
        ]
        if len(matches) != 1:
            raise ValueError(f"{list_name} must contain one Global Mix checkpoint")
    implementation = latest.get("implementation_commit")
    if not isinstance(implementation, str) or not re.fullmatch(r"[0-9a-f]{40}", implementation):
        raise ValueError("the checkpoint is missing its full implementation SHA")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("the flagship continuation cursor was not advanced")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", implementation, "origin/main"],
        cwd=ROOT, check=True,
    )
    if git("branch", "--show-current") != "main" or git("rev-parse", "HEAD") != git("rev-parse", "origin/main"):
        raise ValueError("local main must match freshly fetched origin/main")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    if mode == "verify":
        verify_state(state)
        print(f"Verified published {NAME}: {state['latest_audit']['implementation_commit']}")
        print(f"Completed checkpoints: {len(state['completed_checkpoints'])}; queued: 19")
        return 0

    implementation_commit = git("rev-parse", "HEAD")
    if mode == "apply":
        if git("branch", "--show-current") != "main" or implementation_commit != git("rev-parse", "origin/main"):
            raise ValueError("apply requires the published implementation on synchronized main")
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", implementation_commit, "origin/main"],
            cwd=ROOT, check=True,
        )
    planned = updated_state(state, implementation_commit)
    print(f"Checkpoint: {NAME}")
    print(f"Implementation commit: {implementation_commit}")
    print(f"Completed checkpoints after apply: {len(planned['completed_checkpoints'])}")
    print(f"Active-goal checkpoints after apply: {len(planned['active_goal_checkpoints'])}")
    print(f"Independent research items preserved: {len(planned['next_research'])}")
    print(f"Next flagship feature: {NEXT_FEATURE}")
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0
    write_state(planned)
    verify_state(json.loads(STATE_PATH.read_text(encoding="utf-8")))
    print("Updated research record and Bypass Mode cursor; other queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
