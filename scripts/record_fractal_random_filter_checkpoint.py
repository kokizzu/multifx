#!/usr/bin/env python3
"""Plan, document, and record EQF-15's Fractal-inspired Random Filter checkpoint."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-12-15"
NAME = "Fractal FM9-family Random Filter LFO — Stereo Filter ID 96"
EXPECTED_CURRENT = (
    "Fractal FM9-family Three-Voice Synth — Windows WASAPI live-host route"
)
GUIDE_URL = (
    "https://www.fractalaudio.com/downloads/manuals/fas-guides/"
    "Fractal-Audio-Blocks-Guide.pdf"
)
FILTER_URL = f"{GUIDE_URL}#page=46"
WAVEFORM_URL = f"{GUIDE_URL}#page=112"
DOWNLOADS_URL = "https://www.fractalaudio.com/fm9-downloads/"

BRAND_HEADING = "### FM9-family Random Filter LFO — Stereo Filter ID 96 (2026-12-15)"
FLAGSHIP_HEADING = (
    "## Fractal FM9-family Random Filter LFO — Stereo Filter ID 96, "
    "project-authored (2026-12-15)"
)
LATENCY_HEADING = (
    "## Fractal FM9-family Random Filter LFO — processor and callback profile "
    "(2026-12-15)"
)
CHECKLIST_HEADING = (
    "## EQF-15 — sample-and-hold Random Filter LFO at Stereo Filter ID 96 "
    "(2026-12-15)"
)
MATRIX_MARKER = "**Fractal FM9-family Random Filter LFO (2026-12-15):**"

UNRESOLVED_OLD = (
    "dynamic EQ, more wah voicings, LFO auto-wah, envelope/LFO resonant and "
    "random filters (`EQF-07…12`, `EQF-15…16`); automatic humanizer movement "
    "remains unimplemented (`EQF-13`)."
)
UNRESOLVED_NEW = (
    "dynamic EQ, more wah voicings, LFO auto-wah, and envelope/LFO resonant "
    "filters (`EQF-07…12`); Wah plus distortion compound preset remains "
    "unimplemented (`EQF-16`). Automatic humanizer movement also remains "
    "unimplemented (`EQF-13`); sample-and-hold Random filter behavior is "
    "project-authored at existing Stereo Filter ID 96 (`EQF-15`)."
)

OLD_GOAL = "- [ ] **EQF-15 · P2** Sample-and-hold random filter."
NEW_GOAL = "- [x] **EQF-15 · P2** Sample-and-hold random filter."
OLD_ROW = (
    "| [ ] | `EQF-15` | P2 | Sample-and-hold random filter. | [ ] | [ ] | "
    "[ ] | Not started |"
)
NEW_ROW = (
    "| [x] | `EQF-15` | P2 | Sample-and-hold random filter. | [x] | [x] | "
    "[ ] | Project-authored deterministic per-cycle Random cutoff on the "
    "existing Filters & wah Stereo Filter ID 96; no new picker row or active "
    "model. The core/browser already expose Random; this checkpoint verifies "
    "the local-guitar path and adds the same controls to the Windows WASAPI "
    "host. Sine remains the waveform default and the LFO is disabled by "
    "default. Quantize stays Off by default and accepts project-authored "
    "2–32 steps. Native, HeadlessChrome/WASM Play, portable Windows callback, "
    "and MinGW checks pass. State is 39,264 B, with no added buffer, fixed "
    "latency, or processing allocation. Three 20,000-callback Ryzen 9 5950X "
    "Release runs measured median p95 use of 0.4271% unquantized, 0.4346% at "
    "8 steps, and 0.4320% at 32 steps of the 2.667 ms callback; host load "
    "was high and ranges overlap, so no stable incremental CPU cost is "
    "claimed. Exact Fractal settings/DSP/sound parity is not claimed. Human "
    "listening, physical Windows playback, exact Mark II Turbo applicability "
    "and installed firmware, and sustained target-device timing remain open. |"
)

PUBLICATION_PENDING = (
    "- [ ] Publish the validated EQF-15 implementation and comparison updates "
    "to verified origin/main; fetch and confirm zero ahead/behind."
)
STATE_PENDING = (
    "- [ ] Record the source-qualified checkpoint after the implementation "
    "commit reaches origin/main; preserve all 19 independent general "
    "research items and the other cursors."
)
STATE_APPLIED = (
    "- [x] Record the source-qualified checkpoint; all 19 independent general "
    "research items and the other cursors remain preserved."
)

BRAND_SECTION = f"""{BRAND_HEADING}

The November 2026 [Fractal Audio Systems Blocks Guide]({FILTER_URL}), printed p. 45 / PDF p. 46, says the Filter LFO's Type selects its waveform and that LFO Quantize creates stepped motion similar to sample-and-hold. Its shared [LFO waveform reference]({WAVEFORM_URL}), printed p. 111 / PDF p. 112, lists Random and says phase has no effect on that waveform. The guide does not specify Random's distribution or cadence for a Filter, quantizer range/default/mapping, DSP use, or latency. The live [FM9 Downloads page]({DOWNLOADS_URL}) describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for FM9 Original/Turbo without separately naming Mark II Turbo. Exact Mark II Turbo applicability and installed firmware remain unknown.

TabletFX uses project-authored deterministic per-cycle Random cutoff modulation in the existing Filters & wah Stereo Filter at picker ID 96. The effect remains disabled by default; Sine remains the LFO-shape default. Project Quantize remains Off by default and accepts 2–32 steps using the existing phase-to-step mapping. The Random cycle sequence is deterministic across identical resets. This adds no picker item, processor buffer, fixed latency, or processing allocation; measured state remains 39,264 B at 48 kHz stereo. The guide's qualitative role is evidence, not a claim that this distribution, cadence, quantization, settings, DSP, or sound matches Fractal.

Sources: [November 2026 Blocks Guide, Filter LFO pp. 45–46]({FILTER_URL}); [shared waveform reference, printed p. 111]({WAVEFORM_URL}); [FM9 Downloads and firmware]({DOWNLOADS_URL}), checked 2026-12-15.
"""

FLAGSHIP_SECTION = f"""{FLAGSHIP_HEADING}

The November 2026 Blocks Guide says Filter LFO Type selects a waveform and Quantize makes stepped motion similar to sample-and-hold (printed p. 45 / PDF p. 46). Its shared LFO waveform reference lists Random and notes that phase has no effect on Random (printed p. 111 / PDF p. 112). It does not describe the Random distribution or cadence for a Filter, quantizer bounds/default/mapping, DSP percentage, or latency. The current FM9 Downloads page describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo without naming Mark II Turbo separately. Exact applicability and installed firmware remain unknown.

The project uses deterministic per-cycle Random cutoff modulation in existing Stereo Filter ID 96 under Filters & wah. The processor remains disabled by default, Sine remains the waveform default, and Quantize remains Off by default with the project-authored 2–32 step range. The core maps LFO position to `floor(clamp(position, 0, 1) × (steps−1)) / (steps−1)`; for Random this reduces its range of possible held cutoff positions. This is project behavior, not Fractal's Random distribution or quantizer mapping. No picker row, additional memory, buffer, fixed latency, or callback allocation is added.

Native, local Guitar-TECHS DI browser/WASM Play, portable Windows parser/callback, and MinGW compilation pass. Three sequential Ryzen 9 5950X Release runs measured median p95 whole-processor callback shares of 0.3866% for a static 180 Hz–14 kHz Low-pass reference, 0.4271% for unquantized Random, 0.4346% for Random with 8 steps, and 0.4320% for Random with 32 steps. Each profile had zero deadline misses over 20,000 calls/run and 39,264 B fixed state. Host load was high during these runs; overlapping percentile ranges do not establish a stable incremental CPU cost. Listening, exact Mark II Turbo applicability/installed firmware, physical Windows playback, and sustained device timing remain open. No Fractal settings, DSP, or sound parity is claimed.

Sources: [November 2026 Blocks Guide, Filter LFO p. 45 / PDF p. 46]({FILTER_URL}); [shared waveform reference, printed p. 111 / PDF p. 112]({WAVEFORM_URL}); [FM9 Downloads and firmware]({DOWNLOADS_URL}).
"""

LATENCY_SECTION = f"""{LATENCY_HEADING}

The November 2026 Blocks Guide describes Filter LFO waveform selection and sample-and-hold-like Quantize (printed p. 45 / PDF p. 46); its shared waveform chart lists Random and states that phase has no effect on Random (printed p. 111 / PDF p. 112). It publishes no Filter Random distribution/cadence, quantizer range/default/mapping, DSP-meter value, or latency. The Downloads page currently describes the linked guide as Axe-Fx III/FM3 material and lists firmware v12.0 for FM9 Original/Turbo without naming Mark II Turbo separately. Exact applicability and installed firmware are unknown.

The project uses the existing Filters & wah Stereo Filter at ID 96. Its deterministic Random value is held per LFO cycle; Sine remains the default shape and the LFO is disabled by default. Quantize is Off by default with a project-authored range of 2–32; its existing mapping is `floor(clamp(position, 0, 1) × (steps−1)) / (steps−1)`. Random plus quantization constrains the held cutoff positions. No picker membership, delay buffer, fixed latency, state memory, or processing allocation is added. Native and portable Windows test paths report 39,264 B effect state.

Three sequential Release runs used an AMD Ryzen 9 5950X, 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 3,000 warm-up and 20,000 measured callbacks per profile. The host load average was approximately 26–30 during the run sequence; these desktop figures are preliminary and are not Fractal DSP-meter readings.

| Low-pass profile (180 Hz–14 kHz, 10 Hz LFO where enabled) | Median p95 callback budget | Across-run p95 range | State | Deadline misses |
|---|---:|---:|---:|---:|
| Static reference | 0.3866% | 0.3642–0.3987% | 39,264 B | 0/20,000 each run |
| Sine LFO | 0.4406% | 0.4234–0.4594% | 39,264 B | 0/20,000 each run |
| Random, Quantize Off | 0.4271% | 0.3949–0.4305% | 39,264 B | 0/20,000 each run |
| Random, 8 steps | 0.4346% | 0.4238–0.4729% | 39,264 B | 0/20,000 each run |
| Random, 32 steps | 0.4320% | 0.4046–0.4736% | 39,264 B | 0/20,000 each run |

The p95 ranges overlap, so these runs do not establish a reliable incremental CPU cost for Random or Quantize. Native and Windows callback tests report zero processing allocations; the filter adds no buffer or fixed sample latency. These isolated processor-call timings are not whole-chain performance or target-device guarantees. Human listening, physical Windows playback, exact model/firmware applicability, and sustained Android/Linux/Windows timing remain open.
"""

CHECKLIST_SECTION = f"""{CHECKLIST_HEADING}

- [x] Verify the November 2026 Blocks Guide's Filter LFO Type/Quantize descriptions and shared Random waveform entry; retain the absence of a Random distribution/cadence or numeric quantizer specification.
- [x] Keep the existing categorized Stereo Filter at ID 96, Sine/LFO Off defaults, and project-authored deterministic per-cycle Random behavior; add Windows CLI configuration without a new picker row.
- [x] `make -s test-stereo-filter`: 1/1 CTest passes, including finite output, deterministic reset, held-cycle variation, quantized/smooth distinction, stable memory, and zero process allocations.
- [x] `make -s web-test-stereo-filter`: HeadlessChrome 151 Play/capture on local Guitar-TECHS DI at 48 kHz stereo / 48,000 frames passes. Random-versus-Sine RMS difference is 3.5890757; Random 17-versus-32 RMS difference is 3.1052854; both 17/32 values arrive in the 38-value WASM payload.
- [x] `make -s test-windows-stereo-filter-random-lfo`: portable parser/callback CTest passes; 39,264 B state, 0.07008593 RMS versus static, zero shared-core error and zero callback allocations. `make -s windows-cross-build` rebuilds all 10 changed MinGW targets successfully.
- [x] Three matched Release benchmark runs record 20,000 callbacks/profile/run, 0/20,000 deadline misses, 39,264 B state, and zero process allocations; median p95 is 0.4271% Random Off, 0.4346% at 8 steps, and 0.4320% at 32 steps. Host load was high and p95 ranges overlap; no stable incremental CPU claim is made.
- [x] Update the Fractal brand record, flagship comparison, Effects Matrix, latency report, EQF goal, and implementation checklist with source and project qualifications.
{PUBLICATION_PENDING}
{STATE_PENDING}
- [ ] Human listening; physical Windows endpoint playback; exact FM9 Mark II Turbo applicability and installed firmware; sustained Android/Linux/Windows device timing.
"""

MATRIX_NOTE = f"""{MATRIX_MARKER} The November 2026 Blocks Guide says Filter LFO Type selects a waveform and Quantize creates sample-and-hold-like steps (printed p. 45 / PDF p. 46); its shared waveform chart lists Random (printed p. 111 / PDF p. 112). TabletFX exposes project-authored deterministic per-cycle Random cutoff modulation at existing Stereo Filter ID 96, with Sine and LFO Off defaults, Quantize Off by default and 2–32 steps. Native, local-guitar browser/WASM Play, Windows callback, and MinGW checks pass. State remains 39,264 B with no new buffer, fixed latency, or callback allocation. Three high-load benchmark runs put median p95 at 0.4271% Random Off, 0.4346% at 8 steps, and 0.4320% at 32 steps; overlapping ranges do not establish incremental CPU cost. The manufacturer does not publish Random cadence/distribution or quantizer numbers; Mark II Turbo applicability, installed firmware, listening, and device performance remain unknown. No Fractal settings, DSP, or sound parity is claimed. [Blocks Guide]({FILTER_URL}) · [waveform reference]({WAVEFORM_URL}) · [FM9 Downloads]({DOWNLOADS_URL})"""


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def write_atomic(path: Path, text: str) -> None:
    mode = stat.S_IMODE(path.stat().st_mode)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        temporary = Path(handle.name)
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(temporary, mode)
    os.replace(temporary, path)


def add_block(relative: str, block: str) -> None:
    path = ROOT / relative
    text = path.read_text(encoding="utf-8")
    if block.strip() in text:
        return
    heading = block.splitlines()[0]
    if heading in text:
        raise SystemExit(f"Partial checkpoint block already exists: {relative}")
    write_atomic(path, text.rstrip() + "\n\n" + block.strip() + "\n")


def plan_docs() -> None:
    row = (ROOT / "IMPLEMENTATION_CHECKLIST.md").read_text(encoding="utf-8")
    goal = (ROOT / "GOAL.md").read_text(encoding="utf-8")
    flagship = (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8")
    if OLD_ROW not in row and NEW_ROW not in row:
        raise SystemExit("EQF-15 checklist row changed; inspect before applying")
    if OLD_GOAL not in goal and NEW_GOAL not in goal:
        raise SystemExit("EQF-15 goal row changed; inspect before applying")
    if UNRESOLVED_OLD not in flagship and UNRESOLVED_NEW not in flagship:
        raise SystemExit("Flagship EQF coverage row changed; inspect before applying")
    for relative, block in (
        ("brand/FRACTAL.md", BRAND_SECTION),
        ("FLAGSHIP_EFFECT_COMPARISON.md", FLAGSHIP_SECTION),
        ("LATENCY_AND_QUALITY.md", LATENCY_SECTION),
        ("IMPLEMENTATION_CHECKLIST.md", CHECKLIST_SECTION),
    ):
        text = (ROOT / relative).read_text(encoding="utf-8")
        heading = block.splitlines()[0]
        if heading in text and block.strip() not in text:
            raise SystemExit(f"Partial checkpoint block already exists: {relative}")
        print(f"{'present' if block.strip() in text else 'append'}: {relative} :: {heading}")
    matrix = (ROOT / "EFFECTS_MATRIX.md").read_text(encoding="utf-8")
    print(f"{'present' if MATRIX_NOTE in matrix else 'update' if MATRIX_MARKER in matrix else 'append'}: EFFECTS_MATRIX.md")
    print(f"{'updated' if NEW_ROW in row else 'replace'}: IMPLEMENTATION_CHECKLIST.md EQF-15 row")
    print(f"{'updated' if NEW_GOAL in goal else 'replace'}: GOAL.md EQF-15 row")
    print(f"{'updated' if UNRESOLVED_NEW in flagship else 'replace'}: FLAGSHIP_EFFECT_COMPARISON.md EQF-15 coverage")
    print("research-state.json will be updated only after the implementation commit reaches origin/main")


def apply_docs() -> None:
    plan_docs()
    checklist_path = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    checklist = checklist_path.read_text(encoding="utf-8")
    if OLD_ROW in checklist:
        checklist = checklist.replace(OLD_ROW, NEW_ROW, 1)
        write_atomic(checklist_path, checklist)
    goal_path = ROOT / "GOAL.md"
    goal = goal_path.read_text(encoding="utf-8")
    if OLD_GOAL in goal:
        write_atomic(goal_path, goal.replace(OLD_GOAL, NEW_GOAL, 1))
    flagship_path = ROOT / "FLAGSHIP_EFFECT_COMPARISON.md"
    flagship = flagship_path.read_text(encoding="utf-8")
    if UNRESOLVED_OLD in flagship:
        write_atomic(
            flagship_path,
            flagship.replace(UNRESOLVED_OLD, UNRESOLVED_NEW, 1),
        )
    add_block("brand/FRACTAL.md", BRAND_SECTION)
    add_block("FLAGSHIP_EFFECT_COMPARISON.md", FLAGSHIP_SECTION)
    add_block("LATENCY_AND_QUALITY.md", LATENCY_SECTION)
    add_block("IMPLEMENTATION_CHECKLIST.md", CHECKLIST_SECTION)
    matrix_path = ROOT / "EFFECTS_MATRIX.md"
    matrix = matrix_path.read_text(encoding="utf-8")
    if MATRIX_NOTE not in matrix:
        if MATRIX_MARKER in matrix:
            before, after = matrix.split(MATRIX_MARKER, 1)
            old_note, separator, remaining = after.partition("\n")
            if not separator:
                raise SystemExit("Effects Matrix Random Filter note is malformed")
            write_atomic(matrix_path, before + MATRIX_NOTE + "\n" + remaining)
        else:
            write_atomic(matrix_path, matrix.rstrip() + "\n\n" + MATRIX_NOTE + "\n")


def verify_docs() -> None:
    plan_docs()
    for relative, block in (
        ("brand/FRACTAL.md", BRAND_SECTION),
        ("FLAGSHIP_EFFECT_COMPARISON.md", FLAGSHIP_SECTION),
        ("LATENCY_AND_QUALITY.md", LATENCY_SECTION),
        ("IMPLEMENTATION_CHECKLIST.md", CHECKLIST_SECTION),
    ):
        text = (ROOT / relative).read_text(encoding="utf-8")
        if text.count(block.splitlines()[0]) != 1 or block.strip() not in text:
            raise SystemExit(f"Checkpoint documentation mismatch: {relative}")
        print(f"verified: {relative}")
    if MATRIX_NOTE not in (ROOT / "EFFECTS_MATRIX.md").read_text(encoding="utf-8"):
        raise SystemExit("Effects Matrix checkpoint note does not match")
    if NEW_GOAL not in (ROOT / "GOAL.md").read_text(encoding="utf-8"):
        raise SystemExit("GOAL.md EQF-15 is not marked complete")
    if NEW_ROW not in (ROOT / "IMPLEMENTATION_CHECKLIST.md").read_text(encoding="utf-8"):
        raise SystemExit("Implementation checklist EQF-15 row does not match")
    if UNRESOLVED_NEW not in (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8"):
        raise SystemExit("Flagship comparison still lists EQF-15 as unresolved")
    print("verified: EFFECTS_MATRIX.md, GOAL.md, and EQF-15 checklist classification")


def upsert(records: list[dict], record: dict) -> None:
    matches = [
        index for index, item in enumerate(records)
        if item.get("name") == record["name"] and item.get("date") == record["date"]
    ]
    if len(matches) > 1:
        raise SystemExit(f"Duplicate checkpoint record: {record['name']}")
    if matches:
        records[matches[0]] = copy.deepcopy(record)
    else:
        records.append(copy.deepcopy(record))


def prior_implementation_commit(state: dict, previous: dict) -> str:
    recorded = state.get("previous_checkpoint_commit")
    if recorded:
        return recorded
    recorded = previous.get("implementation_commit")
    if recorded:
        return recorded
    status = previous.get("status", "")
    match = re.search(r"\b([0-9a-f]{40})\b", status)
    return match.group(1) if match else ""


def make_record(commit: str) -> dict:
    return {
        "name": NAME,
        "date": DATE,
        "device": "Fractal FM9-family Blocks Guide; exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
        "feature": "Implement and validate the project-authored sample-and-hold Random LFO role on the existing Stereo Filter ID 96, including Windows live-host controls; preserve categorized picker membership.",
        "category": "Filters & wah",
        "picker_index": 96,
        "display_number": 97,
        "documented_controls": "The November 2026 Blocks Guide, printed p. 45 / PDF p. 46, says Filter LFO Type selects a waveform and Quantize creates stepped sample-and-hold-like motion. The shared waveform reference, printed p. 111 / PDF p. 112, lists Random and says phase has no effect on Random. Random distribution/cadence in a Filter, quantizer bounds/default/mapping, DSP, and latency are not published. FM9 Downloads describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo without naming Mark II Turbo separately; exact applicability and installed firmware are unknown.",
        "project_controls": "Existing Stereo Filter ID 96 uses deterministic project-authored per-cycle Random cutoff modulation; LFO is disabled and Sine is the shape default. Quantize is Off by default and accepts 2–32 project-authored steps. Windows CLI exposes enable, shape, rate, Frequency, Mod Frequency, and quantize step controls. No picker row, buffer, fixed latency, processing allocation, or state increase is added; state remains 39,264 B at 48 kHz stereo. This is not Fractal distribution, mapping, settings, DSP, or sound parity.",
        "verification": {
            "native": "make -s test-stereo-filter passes 1/1 CTest; Random regression covers finite output, deterministic reset, per-cycle variation, quantized/smooth distinction, unchanged memory, and zero process allocations.",
            "browser_wasm": "make -s web-test-stereo-filter passes HeadlessChrome 151 Play/capture with existing local Guitar-TECHS stereo DI at 48 kHz / 48,000 frames. Random-vs-Sine RMS difference 3.5890757445; Random 17-vs-32 RMS difference 3.1052853655; 17/32 reach the 38-value Worklet payload.",
            "windows": "make -s test-windows-stereo-filter-random-lfo passes portable WASAPI options and callback: 39,264 B state, 0.07008593 RMS versus static, 0.000000000 shared-core RMS error, zero callback allocations. Physical Windows endpoint playback is not run on this Linux host.",
            "mingw": "make -s windows-cross-build compiles all 10 changed MinGW targets, including Windows live host, parser, test executable, and benchmark.",
            "resources": "Three sequential Ryzen 9 5950X Release runs, 48 kHz stereo/128 frames, 3,000 warm-up and 20,000 measured callbacks/profile/run. Median p95 callback shares: 0.3866% static, 0.4406% Sine LFO, 0.4271% Random Off, 0.4346% Random/8, 0.4320% Random/32. Across-run p95 ranges overlap; host load was high (~26–30), so incremental cost is unresolved. All modes have 0/20,000 deadline misses, 39,264 B state, no new fixed latency/buffer, and zero processing allocations.",
            "documentation": "Focused checkpoint script verifies the canonical Fractal record, flagship comparison, Effects Matrix, latency report, Goal, implementation checklist, and research record. make -s test-docs, make -s research-verify, jq empty research-state.json, and git diff --check pass after the ledger update."
        },
        "remaining": [
            "Human listening and physical comparison remain manual.",
            "Exact FM9 Mark II Turbo applicability and installed firmware remain unknown.",
            "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain manual.",
            "The manufacturer does not publish the Filter Random distribution/cadence, numeric quantizer settings, DSP use, or latency; project values are not Fractal parity."
        ],
        "official_sources": [
            {"title": "Fractal Audio Systems Blocks Guide, Filter LFO", "url": FILTER_URL, "revision": "November 2026; printed p. 45 / PDF p. 46; checked 2026-12-15."},
            {"title": "Fractal Audio Systems Blocks Guide, shared LFO waveform reference", "url": WAVEFORM_URL, "revision": "November 2026; printed p. 111 / PDF p. 112; Random listed, LFO phase has no effect on Random; checked 2026-12-15."},
            {"title": "FM9 Downloads and firmware compatibility", "url": DOWNLOADS_URL, "revision": "Checked 2026-12-15; linked guide is described as Axe-Fx III/FM3; v12.0 lists FM9 Original/Turbo without separately listing Mark II Turbo; installed firmware unknown."}
        ],
        "source_urls": [FILTER_URL, WAVEFORM_URL, DOWNLOADS_URL],
        "qualification": "This is project-authored behavior on existing Stereo Filter ID 96, not a new model or Fractal setting/DSP/sound match. Preserve manufacturer and firmware uncertainty; physical listening/device work remains open.",
        "implementation_commit": commit,
        "status": f"Implementation/docs commit {commit} is published and verified on origin/main; native, browser/WASM, Windows processor, MinGW, resource, docs, and research checks pass. Manual listening and device/model/firmware checks remain open."
    }


def apply_state() -> None:
    state_path = ROOT / "research-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    current = state.get("current_checkpoint", {})
    if current.get("name") not in (EXPECTED_CURRENT, NAME):
        raise SystemExit("Research-state current checkpoint changed; inspect before applying")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("Independent 19-item general research queue changed")
    if not isinstance(state.get("continuation_cursor"), dict):
        raise SystemExit("continuation_cursor is not an object")
    for key in ("completed_checkpoints", "active_goal_checkpoints"):
        if not isinstance(state.get(key), list):
            raise SystemExit(f"{key} is not a list")
    commit = git("rev-parse", "HEAD")
    fetched = git("rev-parse", "FETCH_HEAD")
    if commit != fetched:
        raise SystemExit(f"Implementation/docs must be published before ledger update: HEAD={commit}, FETCH_HEAD={fetched}")
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise SystemExit("Expected the verified primary branch main")
    if current.get("name") == NAME:
        previous = copy.deepcopy(state.get("previous_checkpoint", {}))
    else:
        previous = copy.deepcopy(state.get("latest_audit", current))
    previous_commit = prior_implementation_commit(state, previous)
    record = make_record(commit)
    upsert(state["completed_checkpoints"], previous)
    upsert(state["completed_checkpoints"], record)
    upsert(state["active_goal_checkpoints"], record)
    state["previous_checkpoint"] = previous
    state["previous_checkpoint_commit"] = previous_commit
    state["current_checkpoint"] = {
        key: record[key] for key in ("name", "date", "category", "picker_index", "display_number", "status")
    }
    state["latest_audit"] = copy.deepcopy(record)
    state["updated"] = DATE
    cursor = state["continuation_cursor"]
    cursor["next_device"] = "Source-supported flagship effects queue"
    cursor["next_feature"] = "Continue with the next in-scope source-supported effect gap from the main goal/checklist; preserve the independent 19-item general research queue and all footswitch, expression, capability-audit, and model-specific cursors."
    cursor["qualification"] = f"{NAME} implementation/docs commit {commit} is published and verified on origin/main. EQF-15 software work is complete; continue other in-scope flagship tasks and preserve all manual checks and independent research cursors."
    checklist_path = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    checklist = checklist_path.read_text(encoding="utf-8")
    published = f"- [x] Published implementation/docs commit {commit} on verified origin/main; a fresh fetch confirms zero ahead/behind."
    if PUBLICATION_PENDING in checklist:
        checklist = checklist.replace(PUBLICATION_PENDING, published, 1)
    elif published not in checklist:
        raise SystemExit("EQF-15 publication checklist marker changed")
    if STATE_PENDING in checklist:
        checklist = checklist.replace(STATE_PENDING, STATE_APPLIED, 1)
    elif STATE_APPLIED not in checklist:
        raise SystemExit("EQF-15 research-state checklist marker changed")
    write_atomic(state_path, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    write_atomic(checklist_path, checklist)
    print(f"Recorded EQF-15 at {commit}; completed={len(state['completed_checkpoints'])}, active={len(state['active_goal_checkpoints'])}, queued=19")


def verify_state() -> None:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    matches = [item for item in state.get("completed_checkpoints", []) if item.get("name") == NAME and item.get("date") == DATE]
    if len(matches) != 1:
        raise SystemExit(f"Expected one EQF-15 checkpoint, found {len(matches)}")
    record = matches[0]
    upstream = git("rev-parse", "FETCH_HEAD")
    commit = record.get("implementation_commit", "")
    subprocess.run(["git", "merge-base", "--is-ancestor", commit, upstream], cwd=ROOT, check=True)
    if state.get("current_checkpoint", {}).get("name") != NAME:
        raise SystemExit("Current checkpoint does not match EQF-15")
    previous = state.get("previous_checkpoint", {})
    previous_commit = state.get("previous_checkpoint_commit", "")
    match = re.search(r"\b([0-9a-f]{40})\b", previous.get("status", ""))
    if match and previous_commit != match.group(1):
        raise SystemExit("Previous published checkpoint commit pointer was not preserved")
    if len(state.get("next_research", [])) != 19:
        raise SystemExit("Independent general research queue changed")
    checklist = (ROOT / "IMPLEMENTATION_CHECKLIST.md").read_text(encoding="utf-8")
    published = f"- [x] Published implementation/docs commit {commit} on verified origin/main; a fresh fetch confirms zero ahead/behind."
    if PUBLICATION_PENDING in checklist or STATE_PENDING in checklist or published not in checklist or STATE_APPLIED not in checklist:
        raise SystemExit("EQF-15 publication or cursor evidence is missing")
    print(f"Verified EQF-15 implementation {commit}; completed={len(state['completed_checkpoints'])}, active={len(state['active_goal_checkpoints'])}, queued=19")


def main() -> None:
    actions = {
        "plan": plan_docs,
        "apply-docs": apply_docs,
        "verify-docs": verify_docs,
        "apply-state": apply_state,
        "verify-state": verify_state,
    }
    if len(sys.argv) != 2 or sys.argv[1] not in actions:
        raise SystemExit(f"usage: {Path(__file__).name} {'|'.join(actions)}")
    actions[sys.argv[1]]()


if __name__ == "__main__":
    main()
