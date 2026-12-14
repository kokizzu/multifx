#!/usr/bin/env python3
"""Record the published project-authored Fractal Pitch Block Level checkpoint."""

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
NAME = "Fractal FM9-family Chromatic Pitch Block Level — Pitch ID 112"
EXPECTED_CURRENT = "HeadRush Prime Rig Width — project-authored global output control"
EXPECTED_CURSOR_FEATURE = (
    "Continue the existing source-backed flagship queue after HeadRush Prime Rig Width. "
    "Select an eligible exact-model feature with usable manufacturer evidence; preserve "
    "picker membership and record native/browser/WASM local-guitar playback, Windows "
    "checks, DSP percentage, memory, latency, and allocations. Keep the independent "
    "19-item research queue and all other cursors unchanged."
)
NEXT_FEATURE = (
    "Continue the source-backed Fractal Pitch Mix audit after Block Level: check the "
    "Pitch-specific Bypass Mode options and Global Mix scope/law in official documents, "
    "then implement an eligible documented control on existing Pitch ID 112. Preserve "
    "picker membership, exact Mark II Turbo/firmware uncertainty, the independent "
    "19-item research queue, and all other cursors."
)
BLOCKS_GUIDE_LEVEL = (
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
            "Fractal FM9-family Pitch block; the November 2026 Blocks Guide names FM9, "
            "but the FM9 Downloads page describes the linked guide as Axe-Fx III/FM3 "
            "material and lists v12.0 only for Original/Turbo. Exact Mark II Turbo "
            "applicability and installed firmware are unknown."
        ),
        "feature": (
            "Add a project-authored overall output Level to existing Pitch ID 112, "
            "preserving picker membership and prior neutral 0 dB behavior."
        ),
        "category": "Pitch",
        "picker_index": 112,
        "display_number": 113,
        "documented_controls": (
            "The November 2026 Blocks Guide's Common Mix/Level Parameters section "
            "(printed p. 4 / PDF p. 5) defines Level as the block's overall output "
            "level. The Pitch Mix page (printed p. 86 / PDF p. 87) lists Level. No "
            "Pitch-specific numeric range or default is published. The guide cover "
            "names FM9, while the live FM9 Downloads page (checked 2026-12-14) "
            "describes the linked guide as Axe-Fx III/FM3 material and lists firmware "
            "v12.0 for FM9 Original/Turbo without naming Mark II Turbo separately."
        ),
        "project_controls": (
            "Project-authored Block Level is −24…+12 dB, neutral 0 dB default, applied "
            "after the wet/dry sum and Balance to mono and stereo output. Changes use "
            "a 5 ms linear gain ramp. Unity skips the multiply; active processing adds "
            "one multiply per mono sample or two per stereo frame. It adds no buffer, "
            "fixed latency, delay storage, or process-time allocation. Browser/WASM "
            "appends the control at parameter index 52 and preserves earlier payload "
            "lengths. These values and the ramp are project choices, not Fractal settings."
        ),
        "verification": {
            "native": (
                "make -s test-fractal-chromatic-pitch passes (1/1 CTest), covering "
                "0 dB default, finite fallback, −24/+12 dB clamps, exact neutral "
                "identity, mono/stereo gain, 5 ms ramp, real-time parameter updates, "
                "memory, and no process allocations."
            ),
            "browser_wasm": (
                "make -s web-smoke-fractal-chromatic-pitch passes HeadlessChrome 151 "
                "at 48 kHz on the existing local prerecorded Guitar-TECHS stereo DI "
                "through normal Play/capture (16 captures). The WASM payload carries "
                "−6 dB; measured output gain is 0.501187205 versus expected "
                "0.501187234 (absolute error 2.82e-8), with 2,759,784 B prepared "
                "effect state. Whole-Pitch browser mean callback-budget shares in "
                "that run are 58.53%/59.90%/80.97% for Eco/Balanced/High Quality and "
                "peaks 150%/187.5%/300%; these short host readings include scheduling "
                "noise and do not isolate Block Level cost."
            ),
            "windows": (
                "make -s test-windows-fractal-chromatic-pitch-balance passes the "
                "focused Windows option-parser and WASAPI processor test (1/1), "
                "including bounds and −6 dB stereo gain with zero callback allocations."
            ),
            "mingw": (
                "make -s windows-cross-build passes for the live Windows host; all "
                "117 MinGW targets had been compiled for this feature, and the "
                "publication recheck reported no work. This is cross-compilation, "
                "not physical Windows playback."
            ),
            "resources": (
                "Three paired AMD Ryzen 9 5950X GCC Release runs use four-voice "
                "Balanced Pitch at 48 kHz stereo/128 frames, a 2.666667 ms callback "
                "budget, 2,000 warm-ups and 20,000 measured callbacks/profile. "
                "Whole-effect unity/−6 dB p95 shares are 30.04/29.96%, 27.90/28.09%, "
                "and 27.94/27.86%; absolute p95 differences are −0.08/+0.19/−0.08 "
                "points, while p95 of paired callback deltas is +2.59/+1.35/+1.09 "
                "points. Deadline misses are 17/9, 0/0, and 0/0 per 20,000. "
                "Whole-effect p95 ranges overlap; timing noise prevents an isolated "
                "incremental CPU or deadline-safe claim. State is 2,777,784 B native "
                "and 2,759,784 B active WASM (+24/+16 B over Balance); no added fixed "
                "latency or processing allocations. Existing Balanced wet latency is "
                "5.333 ms at 48 kHz; dry remains immediate. These are host callback "
                "shares, not Fractal DSP-meter percentages or device guarantees."
            ),
            "documentation": (
                "brand/FRACTAL.md, FLAGSHIP_EFFECT_COMPARISON.md, EFFECTS_MATRIX.md, "
                "LATENCY_AND_QUALITY.md, and IMPLEMENTATION_CHECKLIST.md record the "
                "source qualification, project control, CPU/memory/latency, browser "
                "observations, and manual checks. make -s test-docs verifies 328 source "
                "requirements / 353 tracked rows; research verification passed at "
                "249 completed / 19 queued before the record and 250 completed / "
                "19 queued after applying it."
            ),
        },
        "remaining": [
            "Human listening, physical FM9 comparison, and physical Windows endpoint playback remain manual.",
            "Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
            "Sustained Android/Linux/Windows target-device timing remains manual; desktop callback shares do not establish hardware DSP use or real-time guarantees.",
            "Pitch Mix Bypass Mode and Global Mix remain separate source-backed controls; general preset save/load persistence is not implemented.",
        ],
        "official_sources": [
            {
                "title": "Fractal Audio Systems Blocks Guide",
                "url": "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf",
                "revision": (
                    "November 2026; cover names FM9. Common Level definition is "
                    "printed p. 4 / PDF p. 5; Pitch Mix lists Level at printed "
                    "p. 86 / PDF p. 87; checked 2026-12-14."
                ),
            },
            {
                "title": "Fractal FM9 Downloads and firmware compatibility",
                "url": FM9_DOWNLOADS,
                "revision": (
                    "Checked 2026-12-14; the page describes the linked Blocks Guide "
                    "as Axe-Fx III/FM3 material and firmware v12.0 as compatible with "
                    "FM9 Original/Turbo, without a separate Mark II Turbo entry."
                ),
            },
        ],
        "source_urls": [BLOCKS_GUIDE_LEVEL, BLOCKS_GUIDE_PITCH, FM9_DOWNLOADS],
        "qualification": (
            "The guide documents the Level role and its presence on Pitch Mix but "
            "does not publish a Pitch-specific range/default or a feature-introduction "
            "firmware. The −24…+12 dB range, 0 dB default, 5 ms ramp, placement, "
            "multiply count, and resource measurements describe TabletFX only. Do not "
            "infer Mark II Turbo applicability, Fractal settings, DSP percentage, or "
            "sound parity."
        ),
        "implementation_commit": implementation_commit,
        "status": (
            f"Implementation/docs commit {implementation_commit} is published and "
            "verified on origin/main. Native, local-guitar browser/WASM Play, focused "
            "Windows processor/parser, MinGW, docs, research, and performance checks "
            "pass; the listed manual, firmware, and exact-model qualifications remain."
        ),
    }


def updated_state(state: dict[str, object], implementation_commit: str) -> dict[str, object]:
    current = state.get("current_checkpoint")
    cursor = state.get("continuation_cursor")
    if not isinstance(current, dict) or current.get("name") != EXPECTED_CURRENT:
        raise ValueError(f"expected current checkpoint {EXPECTED_CURRENT!r}; state changed")
    if not isinstance(cursor, dict) or cursor.get("next_feature") != EXPECTED_CURSOR_FEATURE:
        raise ValueError("flagship continuation cursor changed; preserve and review it first")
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
        "recorded. Continue by checking exact-model Pitch Mix Bypass Mode and Global "
        "Mix documentation; preserve the Mark II Turbo/firmware uncertainty, all "
        "manual hardware checks, picker membership, and the independent 19-item "
        "research, expression-volume, footswitch-display, capability-audit, and XR1 "
        "cursors."
    )
    return result


def write_state(state: dict[str, object]) -> None:
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", newline="\n", dir=ROOT,
        prefix=".research-state-", suffix=".tmp", delete=False,
    ) as temporary:
        json.dump(state, temporary, ensure_ascii=False, indent=2)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, STATE_PATH)


def verify_state(state: dict[str, object]) -> None:
    current = state.get("current_checkpoint", {})
    latest = state.get("latest_audit", {})
    if current.get("name") != NAME or latest.get("name") != NAME:
        raise ValueError("current_checkpoint/latest_audit do not identify Block Level")
    if len(state.get("next_research", [])) != 19:
        raise ValueError("the independent 19-item research queue was not preserved")
    for list_name in ("completed_checkpoints", "active_goal_checkpoints"):
        matches = [
            item for item in state.get(list_name, [])
            if isinstance(item, dict) and item.get("name") == NAME and item.get("date") == DATE
        ]
        if len(matches) != 1:
            raise ValueError(f"{list_name} must contain one Block Level checkpoint")
    record = latest
    implementation = record.get("implementation_commit")
    if not isinstance(implementation, str) or not re.fullmatch(r"[0-9a-f]{40}", implementation):
        raise ValueError("the checkpoint is missing its full implementation SHA")
    if state.get("continuation_cursor", {}).get("next_feature") != NEXT_FEATURE:
        raise ValueError("the flagship continuation cursor was not advanced")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", implementation, "origin/main"],
        cwd=ROOT, check=True,
    )
    if git("branch", "--show-current") != "main" or git("rev-parse", "HEAD") != git("rev-parse", "origin/main"):
        raise ValueError("local main must match the freshly fetched origin/main")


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
            raise ValueError("apply requires published implementation on synchronized main")
    planned = updated_state(state, implementation_commit)
    print(f"Checkpoint: {NAME}")
    print(f"Implementation commit: {implementation_commit}")
    print(f"Completed checkpoints after apply: {len(planned['completed_checkpoints'])}")
    print(f"Active-goal checkpoints after apply: {len(planned['active_goal_checkpoints'])}")
    print(f"Independent research items preserved: {len(planned['next_research'])}")
    if mode == "plan":
        print("Plan only; research-state.json unchanged")
        return 0
    write_state(planned)
    verify_state(json.loads(STATE_PATH.read_text(encoding="utf-8")))
    print("Updated research record and flagship cursor; other queues preserved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
