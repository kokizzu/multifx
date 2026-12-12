#!/usr/bin/env python3
"""Update and verify the Fender Spring Reverb Wet Tone checkpoint records."""

from __future__ import annotations

import argparse
import copy
import json
import os
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-12-12"
NAME = "Fender Tone Master Pro Spring Reverb Wet Tone — project-authored wet-only shelf"
PREVIOUS_NAME = "HeadRush Prime Looper Quantize Changes — project-authored local bar scheduler"
GUIDE = "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=53"
GUIDE_H = "https://www.fmicassets.com/Damroot/Original/10146/OM_2274900000_Tone-Master-Pro-Model-Guide-H_EN.pdf"
FIRMWARE = "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates"

LATENCY_SECTION = r'''

## Fender Tone Master Pro Spring Reverb Wet Tone — 2026-12-12

The exact-model Tone Master Pro Model Guide v1.1.100 / Rev. A, printed pp.
51–52, describes Tone as the treble heard in the reverb for the regular ’63
and ’65 Spring Reverb models. The ’63 model's Dwell is signal level entering
the circuit and affects decay length. Fender publishes no numeric ranges or
defaults. The convolution-only one-per-preset restriction does not establish a
limit for the regular spring models. Firmware history checked 2026-12-12 lists
v1.8.87 (2026-11-23), with no spring Tone change in its release notes. The
current Model Guide H spring table, installed unit firmware, and exact current
control continuity remain unknown.

TabletFX adds project-authored Wet Tone to existing Reverb ID 31, from −12 to
+12 dB with a neutral 0 dB default. It applies a one-pole 6.5 kHz high shelf to
the wet return only, with 20 ms parameter smoothing. These range, pivot, law,
and default values are project choices, not Fender settings or sound parity.
The active filter reuses existing reverb storage, adds no fixed latency, and
allocates nothing during processing. At neutral 0 dB the added filter work is
skipped. At 48 kHz stereo, native Spring Reverb state is 51,828 B (+32 B from
the prior build); active browser/WASM effect state is 51,652 B (+28 B). The
Windows host reports the same effect-owned native state through its memory
accessor; wrapper size is separate.

`make -s bench-spring-reverb-wet-tone` measured an AMD Ryzen 9 5950X Linux
Release build at 48 kHz stereo and 128-frame callbacks (2.6667 ms budget), with
3,000 warm-up and 20,000 measured calls per setting. The rows show isolated
processor-call wall time as a share of one callback deadline, not total device
CPU or Fender DSP:

| Wet Tone | p50 | p95 | p99 | p99.9 | max | Misses / allocations |
|---|---:|---:|---:|---:|---:|---:|
| 0 dB default | 0.744% | 0.936% | 1.178% | 1.469% | 9.691% | 0 / 0 |
| −12 dB | 0.750% | 0.763% | 0.912% | 1.166% | 5.596% | 0 / 0 |
| +12 dB | 0.942% | 1.078% | 1.476% | 1.789% | 2.633% | 0 / 0 |

The per-setting p95 variation does not establish a stable incremental CPU cost;
all three profiles stayed below the 2.6667 ms deadline in this run. The
HeadlessChrome Play smoke uses the existing local prerecorded Guitar-TECHS DI,
checks Reverb picker ID 31/display 32 and the 0 dB serialized default, and
measures peak 0.0156650 and RMS 0.00412287 between −12 and +12 dB captures
after resetting the reverb state for each capture. Focused native tests,
the Windows WASAPI parser/callback tests, and the 101-target MinGW build pass.
Physical Windows playback, human listening, Android/runtime timing, and
sustained target-device load remain manual. No Fender DSP, settings, or sound
parity is claimed.
'''

CHECKLIST_SECTION = r'''

## Fender Tone Master Pro Spring Reverb Wet Tone — 2026-12-12

- [x] Verify the exact-model Model Guide v1.1.100 / Rev. A, printed pp. 51–52: regular ’63 and ’65 Spring Reverb list Tone; the guide describes Tone as treble heard in the reverb and ’63 Dwell as circuit-input level affecting decay length. Numeric ranges/defaults are absent. The one-per-preset limit is for convolution reverb only. Firmware history checked 2026-12-12 lists v1.8.87; current Model Guide H spring-table continuity and installed firmware remain unknown.
- [x] Add project-authored Wet Tone to existing Reverb ID 31, default 0 dB, range −12…+12 dB, using a wet-only one-pole high shelf at a project-selected 6.5 kHz pivot and 20 ms smoothing. Skip the shelf at neutral; preserve dry samples, spring buffers, fixed latency, picker membership, and active model count.
- [x] `make -s test-spring-reverb` passes default/bounds/invalid-value checks, high/low response, smoothing, exact Mix=0 dry output, spillover with Wet Tone active, and zero process allocation.
- [x] `make -s web-test-spring-reverb` passes native tests, the browser/WASM build, local prerecorded Guitar-TECHS DI Play, Reverb ID 31/display 32, serialized 0 dB default, tone response, and browser/native chain comparison.
- [x] `make -s test-windows-host` passes the Windows live-host parser/callback tests, including tone bounds, matching-effect selection, finite output, memory reporting, response, neutral output, and zero callback allocations. `make -s windows-cross-build` links all 101 MinGW targets including the live host.
- [x] `make -s bench-spring-reverb-wet-tone` measures 0 dB / −12 dB / +12 dB p95 at 0.936% / 0.763% / 1.078% of a 2.6667 ms callback deadline; all profiles have zero deadline misses and process allocations. Native state is 51,828 B (+32 B), active WASM state 51,652 B (+28 B), and fixed latency/storage are unchanged. These are single-run desktop processor timings, not Fender DSP or target-device estimates.
- [x] Run final `make -s test-docs` (330 source requirements / 353 tracked rows), `make -s research-verify` (203 completed / 19 queued), `jq empty research-state.json`, the Fender document verifier, and whitespace checks; inspect the complete scoped diff.
- [x] Publish implementation commit `e244ce7` and the research-ledger checkpoint to verified upstream `main`; a fresh fetch confirmed zero ahead/behind.
- [ ] Human listening, physical Tone Master Pro comparison, current Guide H/control applicability, installed firmware, physical Windows endpoint playback, and sustained Android/Linux/Windows target-device timing remain manual or unknown.
'''

MATRIX_DESCRIPTION = (
    "Project-authored dispersive feedback-delay reverb with four input diffusers and six feedback lines. "
    "Defaults: 2.4 s decay (0.15–8), 0 ms wet-only predelay (0–80), 8 kHz damping "
    "(200…min(18 kHz, 0.45×sample rate)), 35% Dwell, 20% Mix, 0 dB wet level "
    "(−24…+12 dB), 3 lines, Parallel topology, and 35% Scattering. Project controls "
    "are Spring Count 1–3, Parallel/Series-parallel, Scattering 0–100% (only active "
    "in Series-parallel), and Wet Tone −12…+12 dB (0 dB default), a project-selected "
    "6.5 kHz one-pole high shelf on the wet return. Dwell controls tank excitation/nonlinear "
    "drive. Fender describes Tone as treble in the reverb but publishes no range, default, "
    "pivot, or filter law; these are not Fender settings or parity. No named circuit or "
    "device is emulated."
)
MATRIX_MEMORY = (
    "Mono/stereo independent networks; zero fixed dry-path latency, wet-only predelay; "
    "no added ring storage or processing allocation; 20 ms parameter ramp. At 48 kHz "
    "stereo: 51,828 B native state (+32 B) / 51,652 B active browser/WASM effect state "
    "(+28 B). Existing `Tails on bypass` is Off by default; when enabled, existing wet "
    "state spills over."
)
MATRIX_VERIFICATION = (
    "`make -s test-spring-reverb` passes Wet Tone response, bounds, smoothing, exact dry "
    "Mix=0, spillover with tone active, and zero-allocation checks. `make -s "
    "web-test-spring-reverb` builds WASM and passes HeadlessChrome Play on local "
    "prerecorded 48 kHz stereo Guitar-TECHS DI; Reverb ID 31/display 32 serializes the "
    "0 dB default and −12/+12 dB captures differ by peak 0.0156650 / RMS "
    "0.00412287 after resetting the reverb state for each capture. `make -s "
    "test-windows-host` passes parser/callback tests; `make -s windows-cross-build` "
    "links all 101 MinGW targets including the live host. AMD Ryzen 9 5950X Linux "
    "Release, 48 kHz stereo/128 frames, 3,000 warm-up and 20,000 measured callbacks: "
    "neutral p50/p95/p99/p99.9/max = 0.744/0.936/1.178/1.469/9.691%; −12 dB = "
    "0.750/0.763/0.912/1.166/5.596%; +12 dB = 0.942/1.078/1.476/1.789/2.633% of "
    "the 2.6667 ms deadline. All profiles have zero deadline misses and processing "
    "allocations. Single-run isolated processor times do not establish stable incremental "
    "CPU cost, target-device load, or Fender DSP. Fender source comparison and further "
    "limits are in `FLAGSHIP_EFFECT_COMPARISON.md` and `LATENCY_AND_QUALITY.md`; "
    "listening and device timing remain open."
)
FLAGSHIP_PERFORMANCE = (
    "At 48 kHz stereo, native Spring Reverb state is 51,828 B (+32 B) and focused "
    "browser/WASM state is 51,652 B (+28 B). Wet Tone adds no buffer, fixed latency, "
    "or process allocation; the existing `Tails on bypass` remains Off by default. On "
    "an AMD Ryzen 9 5950X Linux Release build at 48 kHz stereo/128 frames, 3,000 "
    "warm-up and 20,000 measured callbacks, p50/p95/p99/p99.9/max budget shares are "
    "0 dB: 0.744/0.936/1.178/1.469/9.691%; −12 dB: "
    "0.750/0.763/0.912/1.166/5.596%; +12 dB: "
    "0.942/1.078/1.476/1.789/2.633%. All settings have zero deadline misses and "
    "allocations. The single-run p95 differences do not establish an incremental CPU "
    "cost and these isolated processor timings are not device performance or a "
    "hardware modeler's DSP meter. The local Guitar-TECHS DI browser/WASM Play test, "
    "Windows callback/parser tests, and MinGW build pass. Human listening, physical "
    "Tone Master Pro comparison, Windows endpoint playback, and target-device timing "
    "remain open."
)


def atomic_write(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}-", suffix=".tmp", delete=False
    ) as temp:
        temp.write(content)
        temporary = Path(temp.name)
    os.replace(temporary, path)


def doc_changes() -> dict[Path, str]:
    brand = (ROOT / "brand/FENDER.md").read_text(encoding="utf-8")
    flagship = (ROOT / "FLAGSHIP_EFFECT_COMPARISON.md").read_text(encoding="utf-8")
    if "project-authored **Wet Tone** to existing Reverb ID 31" not in brand:
        raise ValueError("the canonical Fender Wet Tone section is missing")
    if "## Spring Reverb model source comparison (REV-05, updated 2026-12-12)" not in flagship:
        raise ValueError("the flagship Spring Reverb comparison update is missing")
    old_performance_start = "At 48 kHz stereo, native state is 51,796 B"
    if FLAGSHIP_PERFORMANCE not in flagship:
        start = flagship.find(old_performance_start)
        if start < 0:
            raise ValueError("could not find the previous Spring Reverb performance paragraph")
        end_marker = "Manual listening and native Windows/audio-device testing remain open."
        end = flagship.find(end_marker, start)
        if end < 0:
            raise ValueError("could not find the end of the previous Spring Reverb performance paragraph")
        end += len(end_marker)
        flagship = flagship[:start] + FLAGSHIP_PERFORMANCE + flagship[end:]

    matrix_path = ROOT / "EFFECTS_MATRIX.md"
    matrix_lines = matrix_path.read_text(encoding="utf-8").splitlines()
    row_indexes = [i for i, line in enumerate(matrix_lines) if line.startswith("| spring-reverb |")]
    if len(row_indexes) != 1:
        raise ValueError(f"expected one Spring Reverb matrix row, found {len(row_indexes)}")
    current_row = matrix_lines[row_indexes[0]]
    cells = current_row.split("|")
    if len(cells) != 5:
        raise ValueError("Spring Reverb matrix row must have exactly four data cells")
    matrix_lines[row_indexes[0]] = (
        "| spring-reverb | " + MATRIX_DESCRIPTION + " | " + MATRIX_MEMORY +
        " | " + MATRIX_VERIFICATION
    )
    matrix = "\n".join(matrix_lines) + "\n"

    latency_path = ROOT / "LATENCY_AND_QUALITY.md"
    latency = latency_path.read_text(encoding="utf-8")
    if "## Phrase Looper Prime-inspired Quantize Changes — 2026-12-12" not in latency:
        raise ValueError("the existing Prime latency checkpoint must be preserved")
    latency_marker = "## Fender Tone Master Pro Spring Reverb Wet Tone — 2026-12-12"
    if latency_marker in latency:
        if not latency.endswith(LATENCY_SECTION):
            marker_start = latency.index(latency_marker)
            section_start = latency.rfind("\n\n", 0, marker_start)
            if section_start < 0:
                raise ValueError("could not locate the existing Spring Reverb latency section")
            next_heading = latency.find("\n## ", marker_start + len(latency_marker))
            section_end = next_heading if next_heading >= 0 else len(latency)
            suffix = latency[section_end:] if next_heading >= 0 else ""
            latency = latency[:section_start] + LATENCY_SECTION + suffix
    else:
        latency += LATENCY_SECTION

    checklist_path = ROOT / "IMPLEMENTATION_CHECKLIST.md"
    checklist = checklist_path.read_text(encoding="utf-8")
    checklist_marker = "## Fender Tone Master Pro Spring Reverb Wet Tone — 2026-12-12"
    if checklist.count(checklist_marker) != 1:
        raise ValueError("expected one existing Fender Wet Tone checklist section")
    start = checklist.index(checklist_marker)
    if checklist[:start].rstrip().endswith("#"):
        raise ValueError("unexpected checklist section boundary")
    next_heading = checklist.find("\n## ", start + len(checklist_marker))
    if next_heading >= 0:
        end = next_heading + 1
    else:
        end = len(checklist)
    suffix = checklist[end:] if next_heading >= 0 else ""
    checklist = checklist[:start].rstrip() + CHECKLIST_SECTION + suffix

    return {
        ROOT / "FLAGSHIP_EFFECT_COMPARISON.md": flagship,
        matrix_path: matrix,
        latency_path: latency,
        checklist_path: checklist,
    }


def git_text(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def checkpoint(commit: str) -> dict[str, object]:
    status = (
        f"Implementation/documentation commit {commit} is verified on origin/main at "
        "zero ahead/behind. Focused native, local prerecorded-guitar browser/WASM, "
        "Windows callback, MinGW, and benchmark checks pass; manual and source "
        "qualifications remain recorded."
    )
    return {
        "name": NAME,
        "date": DATE,
        "device": "Fender Tone Master Pro; exact-model Model Guide v1.1.100 / Rev. A checked 2026-12-12. Firmware history lists v1.8.87 dated 2026-11-23. The current Model Guide H spring table and installed unit firmware remain unknown.",
        "feature": "Project-authored Wet Tone control on existing Spring Reverb ID 31; neutral default 0 dB, range −12…+12 dB, wet-only one-pole high shelf with project pivot 6.5 kHz and 20 ms smoothing. No picker row or model membership change.",
        "category": "Reverb",
        "picker_index": 31,
        "display_number": 32,
        "documented_controls": "The exact-model Model Guide v1.1.100 / Rev. A, printed pp. 51–52, lists ’63 Spring Reverb Mixer, Dwell, Tone, Spillover and ’65 Spring Reverb Reverb, Tone, Spillover. It describes ’63 Dwell as input level into the circuit affecting decay length and Tone as the treble heard in the reverb. Numeric bounds/defaults are not published. The one-per-preset limit is stated for convolution reverbs, including amp-built-in convolution, not for regular spring models. The checked firmware history lists v1.8.87 (2026-11-23), whose notes do not mention spring Tone. Guide H continuity and installed firmware are unknown.",
        "project_controls": "Wet Tone is project-authored −12…+12 dB with a neutral 0 dB default, applied to the wet return only by a one-pole high shelf at a project-selected 6.5 kHz pivot with 20 ms smoothing. At neutral the extra filter work is skipped. This does not alter dry samples, picker membership, active-model count, spring buffers, fixed latency, or processing allocations. The numeric range, default, pivot, filter law, and audio response are project design, not Fender settings or parity.",
        "verification": {
            "native": "`make -s test-spring-reverb` passes defaults, finite bounds and fallback, high/low response, smoothing, exact Mix=0 dry samples, spillover while Wet Tone is active, stereo/reset/irregular-block behavior, and zero process allocations.",
            "browser": "`make -s web-test-spring-reverb` passes the WASM build, HeadlessChrome 151 Play on the existing local prerecorded Guitar-TECHS stereo DI, Reverb ID 31/display 32, serialized 0 dB default, ±12 dB tone response, and browser/native chain comparison. Reset dark/bright captures differ by peak 0.0156650 and RMS 0.00412287; active Spring Reverb WASM state is 51,652 B. This verifies routing and response, not listening quality or Fender parity.",
            "windows": "`make -s test-windows-host` passes 2/2 processor/parser tests covering effect selection, finite output, Wet Tone response, neutral default, memory reporting, and zero callback allocations. `make -s windows-cross-build` links all 101 MinGW targets, including the Windows live host. Physical Windows endpoint playback is untested.",
            "performance": "`make -s bench-spring-reverb-wet-tone` on AMD Ryzen 9 5950X Linux Release, 48 kHz stereo/128 frames (2.666667 ms), 3,000 warm-up and 20,000 measured calls/profile: neutral p50/p95/p99/p99.9/max 0.744/0.936/1.178/1.469/9.691%; −12 dB 0.750/0.763/0.912/1.166/5.596%; +12 dB 0.942/1.078/1.476/1.789/2.633% of one callback deadline. All profiles have zero deadline misses and process allocations. Native state is 51,828 B (+32 B); active WASM state is 51,652 B (+28 B). No sample storage or fixed latency was added. A single run does not establish stable incremental CPU cost or predict target-device or Fender DSP.",
            "documentation": "`brand/FENDER.md`, `FLAGSHIP_EFFECT_COMPARISON.md`, `EFFECTS_MATRIX.md`, `LATENCY_AND_QUALITY.md`, and `IMPLEMENTATION_CHECKLIST.md` record source and firmware scope, project mapping, CPU/memory limits, and remaining manual checks. Documentation/research/JSON/whitespace validation and publication are recorded after the ledger update."
        },
        "remaining": [
            "Current Model Guide H spring-table continuity, installed Tone Master Pro firmware, exact control continuity, and any firmware-specific changes remain unknown.",
            "Human listening and comparison with a physical Tone Master Pro remain manual; no Fender settings, DSP, or sound parity is claimed.",
            "Physical Windows endpoint playback and sustained Android/Linux/Windows target-device timing remain untested."
        ],
        "official_sources": [
            {"title": "Tone Master Pro Model Guide v1.1.100 / Rev. A", "url": GUIDE, "revision": "Exact-model English guide, firmware v1.1.100, printed pp. 51–52; checked 2026-12-12. Documents regular ’63/’65 Spring Reverb controls and qualitative Tone/Dwell roles; it does not publish numeric ranges/defaults."},
            {"title": "Tone Master Pro Model Guide H", "url": GUIDE_H, "revision": "Current official guide linked by Fender, but its PDF/effect table was not readable in this source pass; revision and current spring Tone continuity remain unverified."},
            {"title": "Tone Master Pro firmware history", "url": FIRMWARE, "revision": "Checked 2026-12-12; latest listed v1.8.87 dated 2026-11-23. Release notes do not mention a spring Tone change; installed hardware firmware is unknown."}
        ],
        "official_source": {"urls": [GUIDE, GUIDE_H, FIRMWARE]},
        "source_urls": [GUIDE, GUIDE_H, FIRMWARE],
        "qualification": "Project-authored Wet Tone only on existing Spring Reverb ID 31. Do not transfer the project range/default/pivot/filter law to Fender; do not infer sound parity, a convolution limit for regular spring models, Guide H continuity, installed firmware, Fender DSP, or target-device performance. Active model membership is unchanged.",
        "status": status,
    }


def ledger_changes(commit: str) -> dict[Path, str]:
    state_path = ROOT / "research-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    if state["latest_audit"]["name"] != PREVIOUS_NAME:
        raise ValueError("latest audit changed since the checkpoint was prepared")
    if state["current_checkpoint"]["name"] != PREVIOUS_NAME:
        raise ValueError("current checkpoint changed since the checkpoint was prepared")
    if any(item.get("name") == NAME for item in state["completed_checkpoints"]):
        raise ValueError("checkpoint already exists in completed_checkpoints")
    if any(item.get("name") == NAME for item in state["active_goal_checkpoints"]):
        raise ValueError("checkpoint already exists in active_goal_checkpoints")

    record = checkpoint(commit)
    previous = copy.deepcopy(state["current_checkpoint"])
    summary = {
        "name": NAME,
        "date": DATE,
        "category": "Reverb",
        "picker_index": 31,
        "display_number": 32,
        "status": record["status"],
    }
    cursor = {
        "task": "Flagship effects implementation and capability audit",
        "next_device": "Line 6 Helix Stadium XL",
        "next_feature": "Audit and implement the project-authored Sidechain route for existing Fast Hard Gate after the Fender Spring Reverb Wet Tone checkpoint is published. The checked Stadium manual documents Sidechain on Dynamics models except Feedbacker, but the full source list, parameter ranges, and hardware behavior remain unknown. Preserve current gate behavior by default and measure native/browser/WASM/Windows callback cost, state, latency, and allocations.",
        "qualification": "Keep model, source revision, firmware applicability, and parity limits explicit. Do not invent undocumented sources, ranges, defaults, DSP, or sound parity. Continue native, local prerecorded-guitar browser/WASM, Windows, CPU/memory/latency/allocation checks. Preserve the independent expression-volume, footswitch-display, and general-research queues plus manual hardware/listening checks.",
    }
    state["updated"] = DATE
    state["previous_checkpoint"] = previous
    state["current_checkpoint"] = summary
    state["previous_checkpoint_commit"] = commit
    state["latest_audit"] = record
    state["completed_checkpoints"].insert(0, copy.deepcopy(record))
    state["active_goal_checkpoints"].insert(0, copy.deepcopy(record))
    state["continuation_cursor"] = copy.deepcopy(cursor)
    state["capability_audit_cursor"] = copy.deepcopy(cursor)
    return {state_path: json.dumps(state, ensure_ascii=False, indent=2) + "\n"}


def print_plan(changes: dict[Path, str]) -> None:
    for path, replacement in changes.items():
        current = path.read_text(encoding="utf-8")
        state = "unchanged" if replacement == current else "will update"
        print(f"{state}: {path.relative_to(ROOT)} ({len(current)} -> {len(replacement)} bytes)")


def verify_docs() -> None:
    changes = doc_changes()
    for path, replacement in changes.items():
        if path.read_text(encoding="utf-8") != replacement:
            raise ValueError(f"documentation checkpoint is not applied: {path.relative_to(ROOT)}")
    print("Verified Fender Wet Tone canonical notes, flagship comparison, matrix, latency record, and checklist.")


def verify_ledger(commit: str) -> None:
    state = json.loads((ROOT / "research-state.json").read_text(encoding="utf-8"))
    expected = checkpoint(commit)
    if state["latest_audit"] != expected or state["completed_checkpoints"][0] != expected:
        raise ValueError("latest/completed checkpoint does not match the verified record")
    if state["active_goal_checkpoints"][0] != expected:
        raise ValueError("active-goal checkpoint does not match the verified record")
    if state["current_checkpoint"]["name"] != NAME:
        raise ValueError("current checkpoint pointer is stale")
    if state["previous_checkpoint_commit"] != commit:
        raise ValueError("previous_checkpoint_commit is stale")
    print("Verified published Fender Wet Tone research checkpoint and continuation cursor.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=[
        "docs-plan", "docs-apply", "docs-verify",
        "ledger-plan", "ledger-apply", "ledger-verify",
    ])
    parser.add_argument("--implementation-commit", default="HEAD")
    args = parser.parse_args()

    if args.action.startswith("docs-"):
        changes = doc_changes()
        if args.action == "docs-plan":
            print_plan(changes)
        elif args.action == "docs-apply":
            for path, replacement in changes.items():
                if path.read_text(encoding="utf-8") != replacement:
                    atomic_write(path, replacement)
                    print(f"updated: {path.relative_to(ROOT)}")
            verify_docs()
        else:
            verify_docs()
        return 0

    commit = git_text("rev-parse", args.implementation_commit)
    remote_head = git_text("rev-parse", "origin/main")
    if commit != remote_head:
        raise ValueError("implementation commit must be verified on origin/main before ledger update")
    if args.action == "ledger-plan":
        print_plan(ledger_changes(commit))
    elif args.action == "ledger-apply":
        changes = ledger_changes(commit)
        for path, replacement in changes.items():
            atomic_write(path, replacement)
            print(f"updated: {path.relative_to(ROOT)}")
        verify_ledger(commit)
    else:
        verify_ledger(commit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
