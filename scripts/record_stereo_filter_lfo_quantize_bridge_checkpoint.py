#!/usr/bin/env python3
"""Plan, document, and record the Stereo Filter LFO Quantize bridge fix."""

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
NAME = "Fractal FM9-family Filter LFO Quantize delivery — Stereo Filter ID 96"
EXPECTED_CURRENT = "Fractal FM9-family Diatonic Pitch Quantize — Pitch ID 115"
NEXT_DEVICE = "Fractal FM9-family generic Flanger"
NEXT_FEATURE = (
    "Continue with project-authored LFO Quantize on the existing generic Flanger "
    "at Modulation ID 17. Keep Off as the default and the 2–16 project phase-bin "
    "range, with native, local prerecorded-guitar browser/WASM, Windows, and "
    "resource checks. The November 2026 guide gives no numeric range, default, "
    "or phase-bin algorithm; exact Mark II Turbo applicability and installed "
    "firmware remain unknown."
)
GUIDE_URL = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf#page=46"
)
DOWNLOADS_URL = "https://www.fractalaudio.com/fm9-downloads/"

BRAND_HEADING = "### FM9-family Filter LFO Quantize bridge (2026-12-14)"
FLAGSHIP_HEADING = (
    "## Fractal FM9-family Filter LFO Quantize bridge — "
    "Stereo Filter ID 96 (2026-12-14)"
)
LATENCY_HEADING = (
    "## Fractal FM9-family Stereo Filter LFO Quantize bridge — "
    "processor and callback profile (2026-12-14)"
)
CHECKLIST_HEADING = (
    "## Fractal FM9-family Filter LFO Quantize bridge — "
    "Stereo Filter ID 96 (2026-12-14)"
)
MATRIX_MARKER = (
    "**Fractal FM9-family Filter LFO Quantize bridge "
    "(2026-12-14):**"
)
PUBLICATION_PENDING = (
    "- [ ] Publish the validated bridge implementation and documentation "
    "to verified origin/main; fetch and confirm zero ahead/behind."
)
STATE_PENDING = (
    "- [ ] Record this checkpoint and advance only the flagship cursor after the "
    "implementation/docs commit reaches origin/main; preserve all 19 general "
    "research items."
)
STATE_APPLIED = (
    "- [x] Record this checkpoint and advance only the flagship cursor; all "
    "19 independent general research items remain queued."
)

BRAND_SECTION = f"""{BRAND_HEADING}

The November 2026 [Fractal Audio Systems Blocks Guide]({GUIDE_URL}), printed p. 45 / PDF p. 46, says LFO Quantize creates stepped effects similar to sample-and-hold and that the LFO is available for standard Filter types, All-Pass, and Ladder Filter. It does not specify a quantizer range, default, phase-bin mapping, DSP percentage, or latency. The PDF identifies FM9 in its cover and product table; the current [FM9 Downloads page]({DOWNLOADS_URL}) lists v12.0 for FM9 Original/Turbo but not Mark II Turbo separately, and describes the linked guide as Axe-Fx III/FM3 material. Exact applicability to the Mark II Turbo and installed firmware remain unknown.

TabletFX keeps its existing Stereo Filter at Filters & wah picker ID 96 and its existing project-authored LFO Quantize control: Off by default, with 2–32 steps. The core maps a normalized LFO phase to one of steps−1 intervals; these values and this mapping are project choices, not Fractal settings. The WebAssembly setter had clamped the UI payload at 16 even though the UI and native core accept 32. Its maximum is now 32, so 17–32 are delivered without changing picker membership or the default. This adds no processor state, fixed latency, or callback allocation; no Fractal DSP or sound parity is claimed.

Native tests cover sine-LFO values 2, 8, 17, and 32. HeadlessChrome 151 Play/capture using the existing local Guitar-TECHS stereo DI proves 17 and 32 reach the 38-value Worklet configuration and produce distinct output from 16 steps. The portable Windows option accepts 0 and 2–32, rejects 1 and 33, defaults to Off, and matches the shared core exactly with zero callback allocations. A one-run Ryzen 9 5950X Release benchmark records 0.2910% p95 callback-budget use with smooth modulation and 0.3075–0.3236% for 2–32 steps; every profile had 0/20,000 deadline misses. Percentile variation does not establish a stable incremental CPU cost. See LATENCY_AND_QUALITY.md for details.

Sources: [November 2026 Blocks Guide, printed p. 45 / PDF p. 46]({GUIDE_URL}); [FM9 Downloads and firmware]({DOWNLOADS_URL}), checked 2026-12-14.
"""

FLAGSHIP_SECTION = f"""{FLAGSHIP_HEADING}

The November 2026 Blocks Guide, printed p. 45 / PDF p. 46, says Filter LFO Quantize makes stepped, sample-and-hold-like effects and lists the LFO for standard Filter types, All-Pass, and Ladder Filter. No numeric step range, default, phase-bin algorithm, DSP percentage, or latency is published. The guide cover and product table name FM9; the current Downloads page lists v12.0 for FM9 Original/Turbo but not Mark II Turbo separately and describes the linked guide as Axe-Fx III/FM3 material. Exact Mark II Turbo applicability and installed firmware remain unresolved.

The existing project-authored Stereo Filter remains at Filters & wah ID 96. Its Off-default LFO Quantize control already offers 2–32 steps. The WASM bridge previously clamped its configuration value at 16; it now accepts the UI/core maximum of 32. The project maps normalized LFO phase to steps−1 intervals. This is project-authored behavior and range, not a Fractal phase-bin mapping or settings claim. No picker row, processor state, fixed latency, or callback allocation is added.

Native, local Guitar-TECHS DI browser/WASM Play, portable Windows parser/processor, and MinGW checks pass. The current browser capture measured RMS differences of 2.0484879 and 1.8751233 between 16 and 17/32 steps; the Windows smooth/32-step callback differs by 0.05990577 RMS and has zero shared-core error. One Release benchmark run measured p95 use from 0.2910% smooth to 0.3075–0.3236% at 2–32 steps of a 2.667 ms callback budget, with equal 39,264 B state and 0/20,000 misses. These one-run desktop timings do not establish a reliable incremental CPU cost or device performance. See LATENCY_AND_QUALITY.md. Human listening, physical comparison, exact Mark II Turbo applicability/installed firmware, physical Windows playback, and sustained device timing remain open.

Sources: [November 2026 Blocks Guide, printed p. 45 / PDF p. 46]({GUIDE_URL}) · [FM9 Downloads and firmware]({DOWNLOADS_URL}).
"""

LATENCY_SECTION = f"""{LATENCY_HEADING}

The November 2026 Fractal Blocks Guide, printed p. 45 / PDF p. 46, says Filter LFO Quantize creates stepped effects similar to sample-and-hold and lists the LFO for standard Filter types, All-Pass, and Ladder Filter. It publishes no step range, default, phase-bin mapping, DSP meter value, or latency. FM9 is named in the guide's PDF cover and product table. The current FM9 Downloads page lists v12.0 for Original/Turbo but not Mark II Turbo separately and describes the linked guide as covering Axe-Fx III/FM3. Exact Mark II Turbo applicability and installed firmware remain unknown.

The existing Stereo Filter stays at picker ID 96. TabletFX's project-authored quantizer remains Off by default and accepts 2–32 steps. The core computes floor(clamp(phase, 0, 1) × (steps−1)) / (steps−1); the range and phase mapping are project choices. The WASM configuration value at index 20 was capped at 16 and is now capped at 32. This fixes delivery only: it adds no state, audio buffer, fixed latency, or processing allocation. Native state remains 39,264 B at 48 kHz stereo.

HeadlessChrome 151 Play/capture used the existing local Guitar-TECHS direct-input WAV, 48 kHz stereo, 48,000 frames. It verified that 17 and 32 reached the 38-value Worklet configuration and measured RMS differences of 2.0484879 and 1.8751233 against 16 steps in this run. The portable Windows processor test reports 39,264 B state, zero shared-core RMS error, a 0.05990577 RMS smooth/32-step output difference, and zero callback allocations. The MinGW build completed all 8 configured targets, including the Windows live host and processor tests.

The one-run Ryzen 9 5950X GCC Release benchmark used 48 kHz stereo/128-frame callbacks (2.666667 ms budget), 3,000 warm-up callbacks, and 20,000 measured callbacks/profile. Values are whole Stereo Filter processor time divided by one callback budget; they are not vendor DSP-meter readings.

| One-stage All-Pass profile | p95 | Fixed state | Deadline misses |
|---|---:|---:|---:|
| Smooth LFO, Quantize Off | 0.2910% | 39,264 B | 0/20,000 |
| LFO Quantize 2 | 0.3075% | 39,264 B | 0/20,000 |
| LFO Quantize 8 | 0.3236% | 39,264 B | 0/20,000 |
| LFO Quantize 16 | 0.3083% | 39,264 B | 0/20,000 |
| LFO Quantize 32 | 0.3210% | 39,264 B | 0/20,000 |

This single profile-order run does not isolate a reliable CPU delta for quantization; host scheduling and benchmark variability remain. Quantize adds no memory or fixed latency and the test reports no callback allocations. These are isolated desktop processor-call measurements, not whole-chain, target-device, or Fractal DSP guarantees. Human listening, physical output, exact model/firmware applicability, and sustained device timing remain open.

Sources: [November 2026 Blocks Guide, printed p. 45 / PDF p. 46]({GUIDE_URL}); [FM9 Downloads and firmware]({DOWNLOADS_URL}).
"""

CHECKLIST_SECTION = f"""{CHECKLIST_HEADING}

- [x] Recheck the November 2026 Blocks Guide, printed p. 45 / PDF p. 46: Filter LFO Quantize creates stepped, sample-and-hold-like effects and is available on standard Filter types, All-Pass, and Ladder Filter. The source gives no step range, default, phase-bin mapping, DSP, or latency; exact Mark II Turbo applicability and installed firmware remain unknown.
- [x] Preserve the existing Stereo Filter ID 96, Off default, and project-authored 2–32 step control. Fix the WASM bridge clamp from 16 to 32; leave picker membership and project phase-bin mapping unchanged.
- [x] make -s test-stereo-filter passes native sine-LFO coverage for 2, 8, 17, and 32 steps with finite output and unchanged processor memory.
- [x] make -s web-test-stereo-filter passes HeadlessChrome 151 Play/capture with the existing local Guitar-TECHS DI at 48 kHz stereo/48,000 frames. Values 17 and 32 arrive in the 38-value Worklet payload; this run measured 2.0484879 and 1.8751233 RMS difference versus 16.
- [x] make -s test-windows-stereo-filter passes option bounds/default and shared-core callback parity; 39,264 B state, 0.05990577 RMS mode difference, zero shared-core error, and zero callback allocations. make -s windows-cross-build builds all 8 configured MinGW targets.
- [x] make -s bench-stereo-filter-allpass measured 20,000 callbacks/profile on Ryzen 9 5950X Release. One-stage p95 was 0.2910% smooth and 0.3075–0.3236% at 2–32 steps; state stayed 39,264 B with zero misses. This single run cannot resolve incremental CPU cost; no state, fixed latency, or allocations were added.
- [x] Update the Fractal brand record, flagship comparison, effects matrix, and latency report. Documentation retains project-authored range/mapping and exact model/firmware uncertainty.
{PUBLICATION_PENDING}
- [ ] Record this checkpoint and advance only the flagship cursor after the implementation/docs commit reaches origin/main; preserve all 19 general research items.
- [ ] Human listening, physical comparison, exact Mark II Turbo applicability/installed firmware, physical Windows endpoint playback, and sustained Android/Linux/Windows device timing remain manual.
"""

MATRIX_NOTE = f"""{MATRIX_MARKER} The November 2026 Blocks Guide (printed p. 45 / PDF p. 46) says stepped LFO Quantize is available on standard Filter types, All-Pass, and Ladder Filter, but gives no range, default, phase-bin mapping, DSP, or latency. Existing project Stereo Filter ID 96 keeps Off as its default and uses project-authored 2–32 steps; its WebAssembly bridge now preserves values 17–32 instead of clamping them at 16. Native, local Guitar-TECHS DI browser/WASM Play, portable Windows, and MinGW checks pass. State remains 39,264 B, with no added fixed latency or callback allocation. A single Ryzen 9 5950X run measured 0.2910% smooth and 0.3075–0.3236% quantized one-stage p95 callback use, but does not establish incremental CPU cost. Exact Mark II Turbo applicability, installed firmware, listening, physical output, and device timing remain open; this is not Fractal DSP or sound parity."""

DOCS = {
    Path("brand/FRACTAL.md"): (BRAND_HEADING, BRAND_SECTION),
    Path("FLAGSHIP_EFFECT_COMPARISON.md"): (FLAGSHIP_HEADING, FLAGSHIP_SECTION),
    Path("LATENCY_AND_QUALITY.md"): (LATENCY_HEADING, LATENCY_SECTION),
    Path("IMPLEMENTATION_CHECKLIST.md"): (CHECKLIST_HEADING, CHECKLIST_SECTION),
}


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


def rendered_block(relative: Path, block: str) -> str:
    if relative != Path("IMPLEMENTATION_CHECKLIST.md"):
        return block
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    if state.get("current_checkpoint", {}).get("name") != NAME:
        return block
    commit = state.get("latest_audit", {}).get("implementation_commit")
    if not commit:
        raise SystemExit("Published implementation commit is missing from the ledger")
    published = (
        f"- [x] Published implementation/docs commit {commit} on verified "
        "origin/main; a fresh fetch confirms zero ahead/behind."
    )
    return block.replace(PUBLICATION_PENDING, published, 1).replace(
        STATE_PENDING, STATE_APPLIED, 1
    )


def plan_docs() -> None:
    for relative, (marker, _) in DOCS.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"Required document is missing: {relative}")
        text = path.read_text(encoding="utf-8")
        if text.count(marker) > 1:
            raise SystemExit(f"Conflicting marker in {relative}")
        print(f"{'KEEP' if marker in text else 'ADD '} {relative}: {marker}")
    matrix = ROOT / "EFFECTS_MATRIX.md"
    matrix_text = matrix.read_text(encoding="utf-8")
    if "# Effects matrix" not in matrix_text:
        raise SystemExit("Effects matrix heading is missing")
    if MATRIX_MARKER in matrix_text:
        print("KEEP EFFECTS_MATRIX.md: filter LFO quantize bridge note")
    else:
        print("ADD  EFFECTS_MATRIX.md: filter LFO quantize bridge note")
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    if state.get("current_checkpoint", {}).get("name") not in (
        EXPECTED_CURRENT, NAME,
    ):
        raise SystemExit("Research-state current checkpoint changed")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("Independent 19-item research queue changed")


def append_or_verify(path: Path, marker: str, block: str) -> None:
    text = path.read_text(encoding="utf-8")
    expected = rendered_block(path.relative_to(ROOT), block)
    if marker in text:
        if text.count(marker) != 1 or expected.strip() not in text:
            raise SystemExit(f"Conflicting or duplicate checkpoint section: {path}")
        return
    write_atomic(path, text.rstrip() + "\n\n" + expected.strip() + "\n")


def matrix_or_verify(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if MATRIX_MARKER in text:
        if text.count(MATRIX_MARKER) != 1 or MATRIX_NOTE not in text:
            raise SystemExit("Conflicting or duplicate matrix checkpoint note")
        return
    heading = "# Effects matrix"
    if text.count(heading) != 1:
        raise SystemExit("Expected one Effects matrix heading")
    updated = text.replace(
        heading, heading + "\n\n" + MATRIX_NOTE, 1
    )
    write_atomic(path, updated)


def apply_docs() -> None:
    for relative, (marker, block) in DOCS.items():
        append_or_verify(ROOT / relative, marker, block)
        print(f"verified/wrote {relative}")
    matrix_or_verify(ROOT / "EFFECTS_MATRIX.md")
    print("verified/wrote EFFECTS_MATRIX.md")


def verify_docs() -> None:
    for relative, (marker, block) in DOCS.items():
        text = (ROOT / relative).read_text(encoding="utf-8")
        expected = rendered_block(relative, block)
        if text.count(marker) != 1 or expected.strip() not in text:
            raise SystemExit(f"Checkpoint document does not match: {relative}")
        print(f"verified: {relative}")
    matrix = (ROOT / "EFFECTS_MATRIX.md").read_text(encoding="utf-8")
    if matrix.count(MATRIX_MARKER) != 1 or MATRIX_NOTE not in matrix:
        raise SystemExit("Effects matrix checkpoint note does not match")
    print("verified: EFFECTS_MATRIX.md")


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
    status = (
        f"Implementation/docs commit {commit} is published and verified on "
        "origin/main at zero ahead/behind. Native, local-guitar browser/WASM "
        "Play, portable Windows, MinGW, resource, documentation, and research "
        "checks pass; only the recorded manual and exact model/firmware "
        "qualifications remain."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": (
            "Fractal FM9-family comparison candidate; November 2026 Blocks "
            "Guide, printed p. 45 / PDF p. 46. Exact Mark II Turbo applicability "
            "and installed firmware are unknown."
        ),
        "feature": (
            "Correct the existing Stereo Filter ID 96 WebAssembly LFO Quantize "
            "bridge maximum from 16 to 32 without changing picker membership."
        ),
        "category": "Filters & wah",
        "picker_index": 96,
        "display_number": 97,
        "documented_controls": (
            "The November 2026 Blocks Guide says Filter LFO Quantize creates "
            "stepped effects similar to sample-and-hold and lists the LFO on "
            "standard Filter types, All-Pass, and Ladder Filter. It provides no "
            "step range, default, phase-bin mapping, DSP percentage, or latency. "
            "The PDF identifies FM9; the current Downloads page describes the "
            "linked guide as Axe-Fx III/FM3 and lists v12.0 for Original/Turbo "
            "without a separate Mark II Turbo entry. Exact applicability and "
            "installed firmware remain unknown."
        ),
        "project_controls": (
            "The existing project-authored Stereo Filter control remains Off "
            "by default and offers 2–32 steps. The core maps phase to "
            "floor(clamp(phase, 0, 1) × (steps−1)) / (steps−1). The WASM "
            "configuration at index 20 previously clamped to 16 and now clamps "
            "to 32. No picker row, processor state, fixed latency, or callback "
            "allocation is added; the mapping/range are not Fractal parity."
        ),
        "verification": {
            "native": (
                "make -s test-stereo-filter passes the native sine-LFO 2/8/17/32 "
                "step regression with finite output and unchanged fixed state."
            ),
            "browser_wasm": (
                "make -s web-test-stereo-filter passes in HeadlessChrome 151 "
                "with the existing local Guitar-TECHS stereo DI at 48 kHz and "
                "48,000 frames. Values 17 and 32 reach the 38-value Worklet "
                "configuration; this run measured 2.0484878665 and "
                "1.8751233166 RMS difference versus 16."
            ),
            "windows": (
                "make -s test-windows-stereo-filter passes parser bounds/default "
                "and portable WASAPI callback tests: 39,264 B state, "
                "0.059905770 RMS smooth/32-step difference, zero shared-core "
                "error, and zero callback allocations. Physical Windows "
                "endpoint playback remains untested."
            ),
            "mingw": (
                "make -s windows-cross-build completes all 8 configured MinGW "
                "targets, including the Windows host and processor tests."
            ),
            "resources": (
                "AMD Ryzen 9 5950X GCC Release, 48 kHz stereo/128 frames "
                "(2.666667 ms budget), 3,000 warm-up and 20,000 measured "
                "callbacks/profile. One-stage All-Pass LFO p95 is 0.2910% "
                "smooth; quantized profiles are 0.3075% / 0.3236% / 0.3083% / "
                "0.3210% at 2/8/16/32. All have 0/20,000 misses and 39,264 B "
                "fixed state. The single profile-order run does not isolate a "
                "reliable incremental CPU delta. Added memory, fixed latency, "
                "and process allocations are zero."
            ),
            "documentation": (
                "make -s verify-stereo-filter-lfo-quantize-bridge-docs, "
                "make -s test-docs, make -s research-verify, jq empty "
                "research-state.json, and git diff --check pass."
            ),
        },
        "remaining": [
            "Human listening and physical comparison remain manual.",
            "Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
            "Physical Windows endpoint playback and sustained Android/Linux/Windows device timing remain manual.",
            "Project range and phase-bin mapping do not claim Fractal settings, DSP, or sound parity.",
        ],
        "official_sources": [
            {
                "title": "Fractal Audio Systems Blocks Guide",
                "url": GUIDE_URL,
                "revision": (
                    "November 2026; printed p. 45 / PDF p. 46; describes stepped "
                    "LFO Quantize and identifies standard Filter types, All-Pass, "
                    "and Ladder Filter. No quantizer range/default/mapping. Guide "
                    "PDF names FM9; exact Mark II Turbo applicability unknown."
                ),
            },
            {
                "title": "Fractal FM9 Downloads and firmware compatibility",
                "url": DOWNLOADS_URL,
                "revision": (
                    "Checked 2026-12-14; lists firmware v12.0 for FM9 "
                    "Original/Turbo and describes the linked guide as Axe-Fx "
                    "III/FM3 material; Mark II Turbo is not listed separately."
                ),
            },
        ],
        "source_urls": [GUIDE_URL, DOWNLOADS_URL],
        "qualification": (
            "The source documents qualitative Filter LFO Quantize availability "
            "only. The project-authored 2–32 range and phase-bin mapping are not "
            "Fractal controls, settings, DSP, or sound parity. Preserve exact "
            "model and firmware uncertainty."
        ),
        "implementation_commit": commit,
        "status": status,
    }


def apply_state() -> None:
    state_path = ROOT / "research-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    current = state.get("current_checkpoint", {})
    if current.get("name") not in (EXPECTED_CURRENT, NAME):
        raise SystemExit("Research-state current checkpoint changed")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("Independent 19-item general research queue changed")
    if not isinstance(state.get("continuation_cursor"), dict):
        raise SystemExit("continuation_cursor is not an object")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise SystemExit(f"{key} is not a list")

    commit = git("rev-parse", "HEAD")
    upstream = git("rev-parse", "FETCH_HEAD")
    if commit != upstream:
        raise SystemExit(
            f"implementation must be pushed and fetched before ledger update: "
            f"HEAD={commit}, FETCH_HEAD={upstream}"
        )

    if current.get("name") == NAME:
        previous = copy.deepcopy(state.get("previous_checkpoint", {}))
        previous_commit = state.get("previous_checkpoint_commit", "")
    else:
        previous = copy.deepcopy(state.get("latest_audit", current))
        previous_commit = previous.get("implementation_commit", "")
    checkpoint = make_record(commit)
    upsert(state["completed_checkpoints"], previous)
    upsert(state["completed_checkpoints"], checkpoint)
    upsert(state["active_goal_checkpoints"], checkpoint)

    state["previous_checkpoint"] = previous
    state["previous_checkpoint_commit"] = previous_commit
    state["current_checkpoint"] = {
        key: checkpoint[key]
        for key in (
            "name", "date", "category", "picker_index", "display_number", "status",
        )
    }
    state["latest_audit"] = copy.deepcopy(checkpoint)
    state["updated"] = DATE
    cursor = state["continuation_cursor"]
    cursor["next_device"] = NEXT_DEVICE
    cursor["next_feature"] = NEXT_FEATURE
    cursor["qualification"] = (
        f"{NAME} implementation/docs commit {commit} is published and verified "
        "on origin/main. Continue with the source-supported generic Flanger "
        "LFO Quantize item; preserve exact model/firmware gaps, manual checks, "
        "the independent 19-item general research queue, and all expression, "
        "footswitch-display, capability-audit, and other research cursors."
    )

    checklist_path = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    checklist = checklist_path.read_text(encoding="utf-8")
    published = (
        f"- [x] Published implementation/docs commit {commit} on verified "
        "origin/main; a fresh fetch confirms zero ahead/behind."
    )
    if PUBLICATION_PENDING in checklist:
        checklist = checklist.replace(PUBLICATION_PENDING, published, 1)
    elif published not in checklist:
        raise SystemExit("Expected pending publication item in implementation checklist")
    if STATE_PENDING in checklist:
        checklist = checklist.replace(STATE_PENDING, STATE_APPLIED, 1)
    elif STATE_APPLIED not in checklist:
        raise SystemExit("Expected pending research-state item in implementation checklist")

    write_atomic(
        state_path,
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
    )
    write_atomic(checklist_path, checklist)
    print(
        f"Recorded {NAME} at {commit}; completed="
        f"{len(state['completed_checkpoints'])}, active="
        f"{len(state['active_goal_checkpoints'])}, queued=19"
    )


def verify_state() -> None:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    matches = [
        item for item in state.get("completed_checkpoints", [])
        if item.get("name") == NAME and item.get("date") == DATE
    ]
    if len(matches) != 1:
        raise SystemExit(f"Expected one completed ledger record, found {len(matches)}")
    record = matches[0]
    commit = record.get("implementation_commit")
    upstream = git("rev-parse", "FETCH_HEAD")
    if not commit:
        raise SystemExit("Research record lacks implementation commit")
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, upstream],
        cwd=ROOT, check=True,
    )
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise SystemExit("Current checkpoint does not match bridge fix")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("Independent 19-item general research queue changed")
    checklist = (ROOT / "IMPLEMENTATION_CHECKLIST.md").read_text(encoding="utf-8")
    published = (
        f"- [x] Published implementation/docs commit {commit} on verified "
        "origin/main; a fresh fetch confirms zero ahead/behind."
    )
    if (PUBLICATION_PENDING in checklist or STATE_PENDING in checklist or
            published not in checklist or
            STATE_APPLIED not in checklist or commit not in checklist):
        raise SystemExit("Implementation checklist publication evidence is missing")
    print(
        f"Verified {NAME}: implementation {commit} is published; "
        f"completed={len(state['completed_checkpoints'])}, "
        f"active={len(state['active_goal_checkpoints'])}, queued=19"
    )


def main() -> None:
    commands = {
        "plan": plan_docs,
        "apply-docs": apply_docs,
        "verify-docs": verify_docs,
        "apply-state": apply_state,
        "verify-state": verify_state,
    }
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        choices = "|".join(commands)
        raise SystemExit(f"usage: {Path(__file__).name} {choices}")
    commands[sys.argv[1]]()


if __name__ == "__main__":
    main()
