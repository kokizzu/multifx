#!/usr/bin/env python3
"""Synchronize the verified Tone Master Pro Large Hall EQ research views."""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GUIDE = "https://www.fmicassets.com/Damroot/Original/10018/OM_2274900000_TONE-MASTER-PRO-Model-Guide_English.pdf#page=55"
FIRMWARE = "https://support.fender.com/hc/en-us/articles/46768129660315-Fender-Tone-Master-Pro-Firmware-and-Pro-Control-App-Updates"

HALL_EQ = """### Large Hall High/Low EQ — project-authored Hall Reverb controls (2026-12-14)

The exact-model [Tone Master Pro Model Guide v1.1.100 / Rev. A](""" + GUIDE + """),
printed p. 53, lists HIGH EQ and LOW EQ for Large Hall and says they adjust the
high and low frequencies of the reverb reflections. The guide does not publish
numeric ranges, defaults, filter curves, pivots, internal placement, DSP cost,
or latency. The [current Fender firmware/app history](""" + FIRMWARE + """) lists
firmware v1.8.87 (2026-11-23) and Pro Control v1.8.11.10280 for Windows /
v1.8.11.10267 for macOS; its current release notes do not identify a Large
Hall EQ change. That is not proof of unchanged behavior or installed firmware.
The newer Model Guide H PDF could not be inspected, so its revision and control
applicability remain unknown.

TabletFX adds project-authored Low EQ and High EQ controls to the existing
categorized Hall Reverb at Reverb ID 29 / display 30. Both default to 0 dB and
range from −12 to +12 dB. They are one-pole complementary shelves on the wet
reflections, using project coefficient frequencies of 250 Hz (Low) and 5 kHz
(High) at 48 kHz; the High coefficient is clamped to 0.4×sample rate. They
reuse the existing 20 ms ramp. They run after the diffuser and before wet
ducking/mix; the direct path is untouched, and 0 dB bypasses the added filters
exactly. These ranges, frequencies, filter shape, placement, and defaults are
project choices, not Fender specifications or sound parity. No picker row,
fixed latency, or processing allocation is added. The two stereo filter states
increase complete effect state by 56 B: 267,564 B native and 267,260 B active
browser/WASM state at 48 kHz stereo. Automated evidence and callback-budget
measurements are in `IMPLEMENTATION_CHECKLIST.md` and `LATENCY_AND_QUALITY.md`.

"""

FLAGSHIP_EQ = """The guide also lists HIGH EQ and LOW EQ for Large Hall, describing them as
adjusting the high and low frequencies of the reverb reflections. It publishes
no ranges, defaults, filter curves, pivots, placement, DSP, or latency. The
official firmware/app page currently lists firmware v1.8.87 (2026-11-23) and
Pro Control v1.8.11.10280 (Windows) / v1.8.11.10267 (macOS); the current notes
do not identify a Large Hall EQ change. The newer Model Guide H PDF remains
unreadable here, and installed firmware is unknown. [Model Guide](""" + GUIDE + """) · [firmware/app history](""" + FIRMWARE + """)

TabletFX adds project-authored wet-reflection Low/High shelves to existing
Reverb ID 29 / display 30: ±12 dB, 0 dB defaults, 250 Hz / 5 kHz project
coefficient frequencies at 48 kHz (High clamped to 0.4×sample rate), one-pole
complementary filters, and the existing
20 ms ramp. Neutral output is exact and the direct path is unchanged. At
48 kHz stereo, complete effect state is 267,564 B native / 267,260 B active
WASM (+56 B each), with no new delay buffer, fixed latency, or process
allocation. The whole Hall processor measured 0.491–0.722% p95 of a
2.667 ms Linux callback budget across three Release runs with each EQ at an
endpoint and both at +12 dB; all tested profiles had zero deadline misses and
allocations. Run variability prevents claiming a stable incremental CPU cost.
This is not Fender settings, topology, DSP, or sound parity. Test and remaining
manual evidence are in `IMPLEMENTATION_CHECKLIST.md` and
`LATENCY_AND_QUALITY.md`.

"""

CHECKLIST_EQ = """## Fender Tone Master Pro Large Hall High/Low EQ — project-authored Hall Reverb controls (2026-12-14)

- [x] Recheck the exact-model Model Guide v1.1.100 / Rev. A, printed p. 53: Large Hall lists HIGH EQ and LOW EQ, adjusting high/low frequencies of reverb reflections. It publishes no numeric bounds/defaults, curve, pivots, placement, DSP, or latency. Current official page lists firmware v1.8.87 (2026-11-23) and Pro Control v1.8.11.10280 (Windows) / v1.8.11.10267 (macOS); its current notes do not identify a Large Hall EQ change. Current Guide H revision/applicability and installed firmware remain unknown.
- [x] Add project-authored wet-reflection one-pole complementary Low/High shelves to existing Reverb ID 29 / display 30: ±12 dB, neutral 0 dB defaults, 250 Hz / 5 kHz project coefficient frequencies at 48 kHz (High clamped to 0.4×sample rate), smoothed by the existing 20 ms ramp. Exact neutral output and dry path are preserved. No picker change, delay storage, fixed latency, or callback allocation; complete 48 kHz stereo state grows by 56 B to 267,564 B native / 267,260 B active WASM.
- [x] `make -s test-hall-reverb` passes default identity, bounds/non-finite fallback, wet-only output, frequency-selective shelves, smoothing/partitioning, mid-tail stereo reseeding, finite output, reset, fixed memory, and zero process-allocation checks.
- [x] `make -s web-test-hall-reverb-eq` passes HeadlessChrome browser/WASM Play/capture using the existing local prerecorded stereo Guitar-TECHS DI at Hall Reverb ID 29. The UI serializes ±12 dB endpoints; +6 dB Low / −6 dB High differs from neutral capture by RMS 0.0099975 across 33,792 compared samples. Active WASM state is 267,260 B. This proves routing and output change, not listening quality or Fender parity.
- [x] `make -s test-windows-host` passes 7/7 selected tests, including Hall EQ CLI bounds/wrong-effect rejection, changed wet response, finite samples, and zero callback allocations. `make -s windows-cross-build` compiles the MinGW core, Windows live host, offline renderer, processor tests, and Hall benchmark. Physical Windows endpoint playback remains untested.
- [x] Three Release benchmark runs on AMD Ryzen 9 5950X at 48 kHz stereo / 128 frames (2.666667 ms deadline), 2,000 warm-up and 20,000 measured callbacks/profile. Across Low/High EQ endpoints and both at +12 dB, whole-Hall p95 is 0.491–0.722% of the callback budget; every tested profile has 0/20,000 deadline misses and 0 processing allocations. The maximum measured call was 17.652% of the deadline. Native/active-WASM state is 267,564/267,260 B; added fixed dry latency is 0 samples. Host timing variation prevents a stable incremental CPU-cost claim; this is not Fender DSP or target-device timing.
- [x] Synchronize brand/comparison/effects-matrix/latency/checklist documentation; `make -s test-docs` and `git diff --check` pass.
- [ ] Apply and verify the guarded `research-state.json` checkpoint after the implementation commit reaches upstream `main`; preserve prior records and queue counts.
- [ ] Commit/push the validated implementation and published-source ledger separately to verified `main`; confirm zero ahead/behind and record commit IDs.
- [ ] Human listening, physical Tone Master Pro comparison, current Guide H applicability, installed firmware, physical Windows output, and sustained Android/Linux/Windows target timing remain manual or unknown. Do not claim Fender settings, DSP, topology, or sound parity.

"""

LATENCY_EQ = """## Fender Tone Master Pro Large Hall High/Low EQ — CPU and memory (2026-12-14)

The EQ controls are project-authored one-pole complementary shelves applied to
wet reflections after the diffuser. At 48 kHz, Low and High use project
coefficient frequencies of 250 Hz and 5 kHz; the High coefficient is clamped
to 0.4×sample rate. Both range ±12 dB, default to
neutral, and reuse the existing 20 ms parameter ramp. The dry path and exact
neutral output are unchanged. At 48 kHz stereo, complete effect state is
267,564 B native / 267,260 B active WASM, +56 B on each path; no extra delay
buffer, fixed latency, or processing allocation is introduced.

`make -s bench-hall-reverb-eq` measures the complete Hall processor on an AMD
Ryzen 9 5950X Linux Release build at 48 kHz stereo / 128-frame callbacks
(2.666667 ms deadline), with 2,000 warm-up and 20,000 measured callbacks per
profile. Each of three runs covered neutral, both independent EQ endpoints,
and both shelves at +12 dB. Values below are medians across the three runs, as
percentages of one callback deadline. All ten profiles in every run produced
finite output, zero counted process allocations, and zero missed deadlines.

| Profile | p50 | p95 | p99 | p99.9 | Median of run maxima | Misses / allocations per run |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Neutral, 0 / 0 dB | 0.414% | 0.419% | 0.689% | 0.882% | 1.467% | 0 / 0 |
| Low EQ −12 dB | 0.485% | 0.491% | 0.713% | 0.797% | 1.418% | 0 / 0 |
| Low EQ +12 dB | 0.485% | 0.603% | 0.768% | 1.028% | 1.847% | 0 / 0 |
| High EQ −12 dB | 0.485% | 0.601% | 0.797% | 1.019% | 2.756% | 0 / 0 |
| High EQ +12 dB | 0.485% | 0.609% | 0.763% | 0.985% | 1.777% | 0 / 0 |
| Low/High EQ both +12 dB | 0.485% | 0.667% | 0.814% | 1.073% | 2.265% | 0 / 0 |

Per-run p95 ranged 0.416–0.524% for neutral and 0.491–0.722% among the EQ
endpoint/combined profiles. These overlapping ranges and occasional long
single-call scheduler outliers mean the profile differences do not establish
a stable marginal DSP cost. The largest observed single call across all ten
profiles used 17.652% of the budget and still did not miss its deadline. These
are desktop processor calls, not full-chain, Windows/Android/Linux device, or
Fender DSP estimates.

"""


def write_atomic(path: Path, text: str) -> None:
    mode = path.stat().st_mode
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as temporary:
        temporary.write(text)
        temporary_path = Path(temporary.name)
    os.chmod(temporary_path, mode)
    os.replace(temporary_path, path)


def insert_before(path: Path, marker: str, addition: str) -> None:
    text = path.read_text(encoding="utf-8")
    if addition.strip() in text:
        print(f"Already updated: {path.relative_to(ROOT)}")
        return
    if text.count(marker) != 1:
        raise ValueError(f"Expected one insertion marker in {path.relative_to(ROOT)}")
    write_atomic(path, text.replace(marker, addition + marker, 1))
    print(f"Updated: {path.relative_to(ROOT)}")


def sync_section(path: Path, heading: str, insertion_marker: str,
                 addition: str) -> None:
    text = path.read_text(encoding="utf-8")
    matches = [index for index in range(len(text))
               if text.startswith(heading, index)]
    if len(matches) > 1:
        raise ValueError(f"Expected at most one section in {path.relative_to(ROOT)}")
    if not matches:
        insert_before(path, insertion_marker, addition)
        return
    start = matches[0]
    next_heading = "\n### " if heading.startswith("### ") else "\n## "
    end = text.find(next_heading, start + len(heading))
    if end < 0:
        end = len(text)
    updated = text[:start] + addition + text[end:]
    if updated != text:
        write_atomic(path, updated)
        print(f"Synchronized: {path.relative_to(ROOT)}")
    else:
        print(f"Already synchronized: {path.relative_to(ROOT)}")


def sync_block(path: Path, start_marker: str, end_marker: str,
               replacement: str) -> None:
    text = path.read_text(encoding="utf-8")
    if text.count(start_marker) != 1 or text.count(end_marker) != 1:
        raise ValueError(f"Expected unique block markers in {path.relative_to(ROOT)}")
    start = text.index(start_marker)
    end = text.index(end_marker, start + len(start_marker))
    updated = text[:start] + replacement + text[end:]
    if updated != text:
        write_atomic(path, updated)
        print(f"Synchronized: {path.relative_to(ROOT)}")
    else:
        print(f"Already synchronized: {path.relative_to(ROOT)}")


def replace_once(path: Path, before: str, after: str) -> None:
    text = path.read_text(encoding="utf-8")
    if after in text and before not in text:
        print(f"Already updated: {path.relative_to(ROOT)}")
        return
    if text.count(before) != 1:
        raise ValueError(f"Expected one text fragment in {path.relative_to(ROOT)}")
    updated = text.replace(before, after, 1)
    if updated != text:
        write_atomic(path, updated)
        print(f"Updated: {path.relative_to(ROOT)}")


def update_matrix(path: Path) -> None:
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    matches = [index for index, line in enumerate(lines)
               if line.startswith("| `hall-reverb` |")]
    if len(matches) != 1:
        raise ValueError("Expected exactly one Hall Reverb matrix row")
    index = matches[0]
    needle = "Existing project Diffuse remains 0…90%, default 72%."
    eq_text = (
        " Project-authored wet-reflection Low/High EQ adds −12…+12 dB, "
        "0 dB defaults, one-pole complementary shelves at 250 Hz / 5 kHz project "
        "coefficient frequencies at 48 kHz (High clamped to 0.4×sample rate), and "
        "the existing 20 ms ramp; the exact-neutral "
        "setting bypasses the added filters. These are project choices, not Fender "
        "ranges, filter details, or settings."
    )
    pattern = re.compile(
        r" Project-authored wet-reflection Low/High EQ adds .*? "
        r"These are project choices, not Fender ranges, filter details, or settings\."
    )
    normalized = pattern.sub("", lines[index])
    if normalized.count(needle) != 1:
        raise ValueError("Hall Reverb row no longer has its expected Diffuse sentence")
    updated = normalized.replace(needle, needle + eq_text, 1)
    if updated == lines[index]:
        print(f"Already updated: {path.relative_to(ROOT)}")
        return
    lines[index] = updated
    write_atomic(path, "".join(lines))
    print(f"Updated: {path.relative_to(ROOT)}")


def main() -> int:
    sync_section(ROOT / "brand/FENDER.md",
                 "### Large Hall High/Low EQ — project-authored Hall Reverb controls (2026-12-14)",
                 "### Large Plate High/Low Tone shelves", HALL_EQ)
    sync_block(ROOT / "FLAGSHIP_EFFECT_COMPARISON.md",
               "The guide also lists HIGH EQ and LOW EQ for Large Hall",
               "\n## Line 6 Helix Stadium XL — Euclidean Delay", FLAGSHIP_EQ)
    replace_once(
        ROOT / "web/index.html",
        "Their 250 Hz / 5 kHz coefficient frequencies apply at 48 kHz; both are clamped for lower sample rates.",
        "Their 250 Hz / 5 kHz coefficient frequencies apply at 48 kHz; the High coefficient is clamped to 0.4×sample rate at lower rates.",
    )
    update_matrix(ROOT / "EFFECTS_MATRIX.md")
    sync_section(ROOT / "LATENCY_AND_QUALITY.md",
                 "## Fender Tone Master Pro Large Hall High/Low EQ — CPU and memory (2026-12-14)",
                 "## XRecer XR1 Wow Flutter Windows WASAPI route", LATENCY_EQ)
    sync_section(ROOT / "IMPLEMENTATION_CHECKLIST.md",
                 "## Fender Tone Master Pro Large Hall High/Low EQ — project-authored Hall Reverb controls (2026-12-14)",
                 "## Fractal FM9-family Rhythm Tap Delay Bypass Mode", CHECKLIST_EQ)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
