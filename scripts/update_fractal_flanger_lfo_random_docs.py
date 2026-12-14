#!/usr/bin/env python3
"""Plan, apply, and verify source-qualified Flanger Random LFO documentation."""

from __future__ import annotations

import argparse
import difflib
import os
from pathlib import Path
import tempfile


ROOT = Path(__file__).resolve().parents[1]
GUIDE = "https://www.fractalaudio.com/downloads/manuals/fas-guides/Fractal-Audio-Blocks-Guide.pdf"
DOWNLOADS = "https://www.fractalaudio.com/fm9-downloads/"

BRAND_SECTION = f"""\
### FM9-family generic Flanger Random LFO — project-authored (2026-12-14)

The November 2026 [Blocks Guide]({GUIDE}#page=111) lists Random in the shared waveform reference (printed p. 111). The Flanger section says LFO Type selects the waveform (p. 49), warns that Random can click or pop without damping, and describes LFO High Cut as rounding sharp transitions; 50 Hz is basically unfiltered (p. 50). The guide does not define the Random distribution, update cadence, reseeding, exact current Flanger menu, DSP use, or latency. Its cover names FM9, while the current [FM9 Downloads page]({DOWNLOADS}) describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo without separately naming Mark II Turbo. Exact applicability to the FM9 Mark II Turbo candidate and installed firmware remain unknown.

TabletFX adds opt-in, project-authored deterministic bipolar sample-and-hold Random modulation to existing generic Modulation Flanger ID 17; Sine remains the default and picker membership is unchanged. A fixed-seed xorshift32 generator advances once per complete normalized LFO cycle, holding one value across the cycle and sharing it across stereo channels; stereo phase is ignored. Reset repeats the same sequence. The existing High Cut smoother rounds cycle transitions; phase-bin Quantize is bypassed and disabled for Random. The 8-byte PRNG/value state raises measured effect memory by 8 B to 4,904 B native and 4,872 B focused WASM. No delay buffer, additional fixed latency, or processing allocation is added. Generator, mapping, seed, cadence, controls, and defaults are project-authored; no Fractal settings, DSP, or sound parity is claimed.

`make -s test-fractal-flanger-lfo-random` passes the focused native and offline CLI tests, including default Sine, deterministic reset, one held value per cycle, next-cycle change, stereo sharing, ignored phase/Quantize, High Cut response, finite output, and zero processing allocations. `make -s web-test-fractal-flanger-lfo-random` passes five HeadlessChrome 151 Play/capture checks on the existing local prerecorded Guitar-TECHS stereo DI at 48 kHz/48,000 frames: Sine/Random RMS difference 0.00750764; 50/2 Hz Random High Cut difference 0.00210306; ignored Quantize and ignored stereo phase differences are both zero. Focused Windows parser/processor tests and all 107 MinGW targets pass; this does not verify physical Windows endpoint playback.

Three AMD Ryzen 9 5950X Release runs used 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 3,000 warm-ups, and 20,000 measured calls/profile/run. Whole-Flanger p95 callback shares and ranges are in `LATENCY_AND_QUALITY.md`; all Random profiles had zero callback allocations and zero deadline misses. The run-to-run ranges overlap and do not isolate an incremental waveform CPU cost or predict device load. Human listening, physical Fractal comparison, exact Mark II Turbo applicability, installed firmware, physical Windows playback, and sustained target-device timing remain open.

Sources checked 2026-12-14: [November 2026 Blocks Guide, printed Flanger pp. 49–50 and shared waveform reference p. 111]({GUIDE}) · [FM9 Downloads and firmware]({DOWNLOADS}).
"""

LATENCY_SECTION = f"""\
## Fractal FM9-family generic Flanger Random LFO — 2026-12-14

The November 2026 Blocks Guide lists Random in its shared waveform reference (printed p. 111), and the Flanger section says LFO Type selects the waveform (p. 49). It warns that abrupt Random, Square, or saw changes can click/pop without damping and describes LFO High Cut as rounding sharp transitions; 50 Hz is basically unfiltered (p. 50). It publishes no Random distribution, update/reseed rule, numeric DSP, or latency. The current FM9 Downloads page describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo without a separate Mark II Turbo entry; exact applicability and installed firmware remain unknown.

The project-authored Random option uses one fixed-seed xorshift32-generated bipolar value per full LFO cycle, shared by both channels; stereo phase is ignored and reset repeats the sequence. Existing High Cut smooths transitions; Quantize is bypassed. Sine stays default. The 8-byte state raises memory from 4,896/4,864 B to 4,904 B native / 4,872 B focused WASM. It adds no audio buffer, fixed latency, or processing allocation. The generator and behavior do not claim Fractal settings, DSP, or sound parity.

HeadlessChrome 151 Play/capture on local prerecorded Guitar-TECHS stereo DI (48 kHz, 48,000 frames) reports RMS 0.00750764 (Sine vs. Random), 0.00210306 (Random at 50 vs. 2 Hz High Cut), and exactly 0 for both ignored Quantize and ignored stereo-phase comparisons. Five captures pass. The native, offline, portable Windows processor, and 107-target MinGW checks pass.

Three Ryzen 9 5950X Release runs used 48 kHz stereo, 128-frame callbacks (2.666667 ms deadline), 3,000 warm-up calls, and 20,000 measured calls/profile/run. The percentages below cover the complete Flanger, not isolated Random cost:

| Random profile | Median p95 | Observed p95 range | State | Added fixed latency | Allocations / deadline misses per run |
|---|---:|---:|---:|---:|---:|
| 50 Hz High Cut (unfiltered) | 0.067% | 0.054–0.076% | 4,904 B native; 4,872 B focused WASM | 0 frames | 0 / 0 |
| 2 Hz High Cut | 0.081% | 0.056–0.113% | 4,904 B native; 4,872 B focused WASM | 0 frames | 0 / 0 |
| 8-step Quantize requested (ignored), 2 Hz High Cut | 0.060% | 0.056–0.110% | 4,904 B native; 4,872 B focused WASM | 0 frames | 0 / 0 |

The overlapping, variable p95 ranges do not establish an incremental waveform CPU cost. These are isolated desktop processor-call measurements, not a Fractal DSP-meter reading or device guarantee. Physical Windows endpoint playback, human listening, exact model/firmware applicability, and sustained Android/Linux/Windows target-device timing remain open.

Sources: [November 2026 Blocks Guide, printed Flanger pp. 49–50 and shared waveform reference p. 111]({GUIDE}) · [FM9 Downloads and firmware]({DOWNLOADS}).
"""

CHECKLIST_SECTION = """\
## Fractal FM9-family generic Flanger Random LFO — Modulation ID 17 (2026-12-14)

- [x] Checked the November 2026 Blocks Guide (printed Flanger pp. 49–50 and shared waveform reference p. 111): Random is listed as a shared LFO waveform; abrupt Random changes may click/pop without High Cut damping, while 50 Hz is basically unfiltered. The guide does not establish its Random law, cadence, seed, exact current Flanger menu, DSP, or latency. FM9 Downloads describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo, not Mark II Turbo separately; installed firmware and exact applicability remain unknown.
- [x] Added opt-in project-authored deterministic bipolar sample-and-hold Random to generic Modulation Flanger ID 17; Sine remains default and picker membership is unchanged. A fixed-seed xorshift32 value is held for a full LFO cycle and shared across stereo channels; phase offset is ignored and reset repeats the sequence. Existing High Cut smooths transitions; Quantize is disabled/bypassed. The added state is 8 B; total measured memory is 4,904 B native / 4,872 B focused WASM, with no extra delay buffer, fixed latency, or callback allocation. No Fractal settings, DSP, or sound parity is claimed.
- [x] `make -s test-fractal-flanger-lfo-random` passes focused native Flanger tests and offline CLI coverage for Sine default, deterministic reset, cycle hold/change, stereo sharing, ignored phase/Quantize, High Cut, finite output, and zero allocations.
- [x] `make -s web-test-fractal-flanger-lfo-random` passes HeadlessChrome 151 on local Guitar-TECHS stereo DI at 48 kHz/48,000 frames with five actual Play captures. Sine/Random RMS difference is 0.00750764; Random 50/2 Hz High Cut difference is 0.00210306; ignored Quantize/phase differences are zero. Focused portable Windows processor/parser tests pass; `make -s windows-cross-build` builds all 107 MinGW targets. Physical endpoint playback remains untested.
- [x] Three AMD Ryzen 9 5950X Release runs (48 kHz stereo/128 frames, 2.666667 ms budget, 3,000 warm-ups and 20,000 measured calls/profile/run) show whole-Flanger p95 shares/ranges in `LATENCY_AND_QUALITY.md`; every profile has zero process allocations and deadline misses. Timing ranges overlap and do not establish incremental Random cost or device load.
- [x] Synchronized the canonical Fractal record, flagship comparison, effect matrix, latency report, and implementation checklist without changing picker membership.
- [ ] Publish the validated implementation/docs commit to verified upstream `main`, fetch it, and confirm zero ahead/behind.
- [ ] Record this checkpoint in `research-state.json`, advance only the flagship cursor, and preserve all independent queues.
- [ ] Human listening, physical Fractal comparison, exact Mark II Turbo applicability/installed firmware, physical Windows endpoint playback, and sustained Android/Linux/Windows device timing remain manual. Do not claim vendor settings, DSP, or sound parity.

"""

MATRIX_SUMMARY = """\
**Fractal FM9-family generic Flanger Random LFO (2026-12-14):** The November 2026 Blocks Guide lists Random in the shared waveform reference (printed p. 111) and warns undamped Random transitions can click/pop (pp. 49–50). Existing generic Modulation Flanger ID 17 now offers project-authored fixed-seed, bipolar sample-and-hold Random, held for one full LFO cycle and shared across stereo; Sine stays default, phase and Quantize are ignored, and existing High Cut smooths transitions. The new state adds 8 B (4,904 B native / 4,872 B focused WASM); no new delay buffer, fixed latency, or process allocation. Five local Guitar-TECHS DI browser/WASM Play captures, native/offline, portable Windows, and 107-target MinGW checks pass. Three desktop benchmark runs show overlapping whole-Flanger p95 ranges with zero allocations/misses; incremental CPU cost is unresolved. Exact Mark II Turbo/firmware, listening, physical output, and device timing remain open; no Fractal DSP or sound parity is claimed.

"""

FLAGSHIP_SECTION = f"""\

## Fractal FM9-family generic Flanger Random LFO — project-authored (2026-12-14)

The November 2026 Blocks Guide lists Random in the shared LFO waveform reference (printed p. 111), says Flanger LFO Type selects a waveform (p. 49), and warns that Random can click or pop without damping; LFO High Cut rounds sharp transitions and is basically unfiltered at 50 Hz (p. 50). It does not specify the Random distribution, cadence, reseeding, exact current Flanger menu, DSP, or latency. The current FM9 Downloads page describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for Original/Turbo without naming Mark II Turbo separately. Exact applicability and installed firmware remain unknown.

TabletFX adds opt-in, project-authored deterministic bipolar sample-and-hold Random to generic Modulation Flanger ID 17. A fixed-seed xorshift32 value is held for a full LFO cycle, shared across stereo channels, and repeated after reset; stereo phase is ignored. The existing High Cut smoother rounds transitions. Phase-bin Quantize is disabled and bypassed for Random; Sine remains default and picker membership is unchanged. Eight bytes of state raises current effect memory to 4,904 B native / 4,872 B focused WASM. No new audio/delay buffer, fixed latency, or process allocation is added. These are project behaviors, not Fractal settings, DSP, or sound parity.

Native/offline tests, HeadlessChrome 151 local prerecorded Guitar-TECHS stereo-DI Play/capture, portable Windows parser/processor checks, and all 107 MinGW targets pass. Five browser captures report RMS 0.00750764 for Sine vs. Random, 0.00210306 for Random at 50 vs. 2 Hz High Cut, and zero difference when requesting ignored Quantize or stereo phase.

Three Ryzen 9 5950X Release runs at 48 kHz stereo/128 frames (2.666667 ms budget), with 3,000 warm-ups and 20,000 measured calls/profile/run, measure the complete Flanger at 0.067% median p95 (0.054–0.076%) for 50 Hz, 0.081% (0.056–0.113%) for 2 Hz High Cut, and 0.060% (0.056–0.110%) with 8-step Quantize requested but ignored. Each profile has zero allocations and deadline misses. The host ranges vary and overlap, so they do not isolate an incremental waveform cost or predict device load. Human listening, physical comparison, exact Mark II Turbo applicability/installed firmware, physical Windows playback, and sustained target-device timing remain open.

Sources: [November 2026 Blocks Guide, printed Flanger pp. 49–50 and shared waveform reference p. 111]({GUIDE}) · [FM9 Downloads and firmware]({DOWNLOADS}).
"""


def insert_before_once(text: str, marker: str, addition: str, label: str) -> str:
    if addition.strip() in text:
        return text
    if text.count(marker) != 1:
        raise ValueError(f"expected one {label} anchor, found {text.count(marker)}")
    return text.replace(marker, addition + marker, 1)


def transform(relative: str, text: str) -> str:
    if relative == "brand/FRACTAL.md":
        high_cut_old = (
            "It filters the Sine or opt-in Square waveform; phase-bin Quantize applies only to Sine, "
            "and saw/random shapes remain unavailable."
        )
        high_cut_new = (
            "It filters Sine and the opt-in Square, Triangle, Saw Up/Down, and Random shapes; "
            "phase-bin Quantize applies to Sine, Triangle, and both saws, and is bypassed for Square and Random."
        )
        if high_cut_old in text:
            text = text.replace(high_cut_old, high_cut_new, 1)
        elif high_cut_new not in text:
            raise ValueError("brand High Cut shape statement changed")
        return insert_before_once(
            text, "### FM9-family Rhythm Tap Delay — project-authored (2026-12-11)",
            BRAND_SECTION, "brand Rhythm Tap heading",
        )

    if relative == "FLAGSHIP_EFFECT_COMPARISON.md":
        lines = text.splitlines()
        matches = [i for i, line in enumerate(lines) if line.startswith("| Flanger | 31 | 2 |")]
        if len(matches) != 1:
            raise ValueError(f"expected one current flagship Flanger row, found {len(matches)}")
        i = matches[0]
        old = lines[i]
        new = old.replace(
            "opt-in project-authored Square, Triangle, Saw Up, and Saw Down",
            "opt-in project-authored Square, Triangle, Saw Up/Down, and Random",
        )
        new = new.replace(
            "phase-bin Quantize is disabled for Square and is available for the other listed shapes",
            "phase-bin Quantize is disabled for Square and Random and is available for the other listed shapes",
        )
        new = new.replace(
            "Tempo, tone controls, Random and other LFO shapes, and remaining Fractal Flanger types stay open.",
            "Tempo, tone controls, other LFO shapes, and remaining Fractal Flanger types stay open.",
        )
        if new == old and "Saw Up/Down, and Random" not in old:
            raise ValueError("current flagship Flanger row did not match expected wording")
        lines[i] = new
        text = "\n".join(lines) + "\n"
        if FLAGSHIP_SECTION.strip() in text:
            return text
        return text.rstrip() + "\n" + FLAGSHIP_SECTION

    if relative == "EFFECTS_MATRIX.md":
        text = insert_before_once(
            text, "**Fractal FM9-family Filter LFO Quantize bridge (2026-12-14):**",
            MATRIX_SUMMARY, "matrix Filter LFO bridge summary",
        )
        text = text.replace(
            "applied to Sine, Square, or Triangle; phase-bin Quantize applies to Sine and Triangle and is bypassed for Square",
            "applied to Sine, Square, Triangle, Saw Up/Down, and Random; phase-bin Quantize applies to Sine, Triangle, and Saw Up/Down and is bypassed for Square and Random",
            1,
        )
        lines = text.splitlines()
        matches = [i for i, line in enumerate(lines) if line.startswith("| `flanger` |")]
        if len(matches) != 1:
            raise ValueError(f"expected one Flanger registry row, found {len(matches)}")
        i = matches[0]
        old = lines[i]
        new = old.replace(
            "opt-in 50%-duty Square, symmetrical linear Triangle, and rising/falling linear Saw Up/Down LFOs",
            "opt-in 50%-duty Square, symmetrical linear Triangle, rising/falling linear Saw Up/Down, and deterministic bipolar sample-and-hold Random LFOs",
        )
        new = new.replace(
            "and rising/falling linear Saw Up/Down plus deterministic bipolar sample-and-hold Random LFOs",
            "rising/falling linear Saw Up/Down, and deterministic bipolar sample-and-hold Random LFOs",
        )
        new = new.replace(
            "Saw Up, and Saw Down; Square bypasses Quantize.",
            "Saw Up, and Saw Down; Square and Random bypass Quantize. Random holds a fixed-seed shared bipolar value per LFO cycle and ignores stereo phase.",
        )
        new = new.replace(
            "4,896 B native stereo state and 4,864 B focused browser effect state at 48 kHz",
            "4,904 B native stereo state and 4,872 B focused browser effect state at 48 kHz",
        )
        new = new.replace(
            "Quantize adds 32 B native/WASM over the preceding unquantized stage; current Triangle-capable state is 4,896 B native and 4,864 B focused WASM, with no new state from Triangle or Saw Up/Down, no added buffer, fixed latency, or processing allocation.",
            "Quantize adds 32 B native/WASM over the preceding unquantized stage; Random adds 8 B of state. Current memory is 4,904 B native and 4,872 B focused WASM, with no added buffer, fixed latency, or processing allocation.",
        )
        new = new.replace(
            "Triangle and Saw Up/Down High Cut and phase-bin behavior, stereo phase, reset determinism, phase-preserving Sine/Triangle/Square/Saw transitions, and zero allocations",
            "Triangle, Saw Up/Down, and Random High Cut/phase-bin behavior, stereo phase, reset determinism, phase-preserving transitions, deterministic per-cycle Random state, and zero allocations",
        )
        new = new.replace(
            "phase-preserving transitions, and deterministic per-cycle Random state, and zero allocations",
            "phase-preserving transitions, deterministic per-cycle Random state, and zero allocations",
        )
        if new == old and "deterministic bipolar sample-and-hold Random" not in old:
            raise ValueError("Flanger registry row did not match expected fragments")
        lines[i] = new
        return "\n".join(lines) + "\n"

    if relative == "LATENCY_AND_QUALITY.md":
        return insert_before_once(
            text, "## Fractal FM9-family generic Flanger LFO Square — 2026-12-14\n",
            LATENCY_SECTION + "\n", "generic Flanger Square latency heading",
        )

    if relative == "IMPLEMENTATION_CHECKLIST.md":
        return insert_before_once(
            text, "## HeadRush Prime Drum Machine — categorized project-authored generator (2026-11-28)",
            CHECKLIST_SECTION, "Prime Drum Machine checklist heading",
        )

    raise ValueError(f"unexpected documentation path: {relative}")


def write_atomic(path: Path, content: str) -> None:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as handle:
        handle.write(content)
        staged = Path(handle.name)
    os.replace(staged, path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "apply", "verify"))
    mode = parser.parse_args().mode
    paths = (
        "brand/FRACTAL.md",
        "FLAGSHIP_EFFECT_COMPARISON.md",
        "EFFECTS_MATRIX.md",
        "LATENCY_AND_QUALITY.md",
        "IMPLEMENTATION_CHECKLIST.md",
    )
    updates: dict[str, tuple[str, str]] = {}
    for relative in paths:
        before = (ROOT / relative).read_text(encoding="utf-8")
        updates[relative] = (before, transform(relative, before))

    if mode == "verify":
        changed = [relative for relative, (before, after) in updates.items() if before != after]
        if changed:
            raise SystemExit("Random LFO documentation is not synchronized: " + ", ".join(changed))
        print("Verified Random LFO canonical, comparison, matrix, performance, and checklist docs")
        return 0

    if mode == "plan":
        for relative, (before, after) in updates.items():
            if before == after:
                print(f"UNCHANGED {relative}")
                continue
            print(f"UPDATE {relative}")
            print("".join(difflib.unified_diff(
                before.splitlines(keepends=True), after.splitlines(keepends=True),
                fromfile=relative, tofile=relative + " (planned)",
            )), end="")
        return 0

    for relative, (before, after) in updates.items():
        if before != after:
            write_atomic(ROOT / relative, after)
            print(f"UPDATED {relative}")
        else:
            print(f"UNCHANGED {relative}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
