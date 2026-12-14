#!/usr/bin/env python3
"""Plan, apply, and verify source-qualified Saw LFO documentation updates."""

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

### FM9-family generic Flanger Saw Up/Down LFO — project-authored (2026-12-14)

The November 2026 [Blocks Guide]({GUIDE}#page=111), printed p. 111, lists Saw Up and Saw Down in the shared modulation-waveform reference. It says modulation effects share those waveform types and notes that a delay-modulating LFO's slope determines pitch offset. The Flanger pages say LFO Type selects the waveform (printed p. 49), and LFO High Cut rounds sharp transitions, is basically unfiltered at 50 Hz, and can prevent saw, square, or random waveforms from clicking or popping (printed p. 50). Lower rates may need lower High Cut. The source does not publish the exact current Flanger type menu, numeric DSP, or latency. The guide cover names FM9; the current [FM9 Downloads page]({DOWNLOADS}) describes the linked guide as Axe-Fx III/FM3 material and lists firmware v12.0 for FM9 Original/Turbo without separately naming Mark II Turbo. Exact applicability to the Mark II Turbo candidate and installed firmware remain unknown.

TabletFX adds opt-in project-authored rising Saw Up and falling Saw Down ramps to the existing generic Modulation Flanger ID 17; Sine remains the default and picker membership is unchanged. Both reuse the current phase-cycle accumulator, stereo phase offset, one-pole High Cut smoother, and phase-bin Quantize cache. Quantize remains disabled for Square but is available for Triangle and both saws as a project choice. At 50 Hz the project smoother is bypassed, so a sharp saw wrap can click; lower High Cut values smooth it. No processor state, delay storage, audio buffer, processing allocation, or fixed latency is added. State remains 4,896 B native and 4,864 B focused WASM. Waveform mapping, smoothing, Quantize behavior, controls, and defaults are project-authored, not Fractal settings, DSP, or sound parity.

`make -s test-fractal-flanger-lfo-saw` passes the focused native Flanger test and offline CLI suite. `make -s web-test-fractal-flanger-lfo-saw` passes HeadlessChrome 151 Play/capture on the existing local prerecorded Guitar-TECHS stereo DI (48 kHz/48,000 frames): Sine vs. unfiltered Saw Up RMS difference is 0.0096693; Saw Up at 50 vs. 2 Hz High Cut is 0.0057418; Saw Up vs. Saw Down at 2 Hz is 0.0066645; 8-step Quantize vs. unquantized Saw Up at 2 Hz is 0.0005640. The browser reports 4,864 B effect memory. Focused portable Windows option/parser/processor tests and all 107 MinGW targets pass; this does not verify physical Windows endpoint playback.

Three AMD Ryzen 9 5950X Release runs used 48 kHz stereo, 128-frame callbacks (2.666667 ms budget), 3,000 warm-ups, and 20,000 measured calls/profile/run. Whole-Flanger p95 callback shares, run-to-run ranges, zero process allocations, and zero deadline misses are recorded in `LATENCY_AND_QUALITY.md`. The host was heavily contended (1/5/15-minute load averages ranged 11.21–17.76 / 17.20–19.29 / 17.13–17.76); overlapping and variable profiles do not establish a stable incremental CPU cost or device estimate. Human listening, physical Fractal comparison, exact Mark II Turbo applicability, installed firmware, physical Windows playback, and sustained target-device timing remain open.

Sources checked 2026-12-14: [November 2026 Blocks Guide, printed Flanger pp. 49–50 and shared waveform reference p. 111]({GUIDE}) · [FM9 Downloads and firmware]({DOWNLOADS}).
"""

LATENCY_SECTION = f"""\
## Fractal FM9-family generic Flanger Saw Up/Down LFO — 2026-12-14

The November 2026 Fractal Blocks Guide lists Saw Up and Saw Down in the shared modulation-waveform reference (printed p. 111). It says Flanger LFO Type selects the waveform (p. 49), and describes LFO High Cut as rounding sharp transitions, basically unfiltered at 50 Hz, and useful to prevent saw/square/random clicks or pops (p. 50). It gives no numeric DSP-meter use or latency. The FM9 Downloads page describes the linked guide as Axe-Fx III/FM3 material and lists v12.0 for FM9 Original/Turbo without a separate Mark II Turbo entry; exact applicability and installed firmware remain unknown.

The project-authored Saw Up and Saw Down options reuse the existing generic Modulation Flanger ID 17 state, phase offset, High Cut smoother, and Quantize cache. Sine remains default; no extra state, buffer, fixed latency, or process allocation is added. Native state is 4,896 B and focused WASM state is 4,864 B. HeadlessChrome 151 Play/capture on local prerecorded Guitar-TECHS stereo DI (48 kHz, 48,000 frames) measured RMS differences of 0.0096693 (Sine vs. unfiltered Saw Up), 0.0057418 (Saw Up 50 vs. 2 Hz High Cut), 0.0066645 (Saw Up vs. Saw Down at 2 Hz), and 0.0005640 (Saw Up unquantized vs. 8 steps at 2 Hz).

Three AMD Ryzen 9 5950X Release runs used 48 kHz stereo, 128-frame callbacks (2.666667 ms deadline), 3,000 warm-up calls and 20,000 measured calls/profile/run. Values are p95 use of one callback budget for the complete Flanger, not isolated saw cost:

| LFO profile | Median p95 | Observed p95 range | State | Added fixed latency | Allocations / deadline misses per run |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sine, 50 Hz High Cut | 0.065% | 0.065–0.099% | 4,896 B | 0 frames | 0 / 0 |
| Sine, 2 Hz High Cut | 0.071% | 0.070–0.088% | 4,896 B | 0 frames | 0 / 0 |
| Saw Up, 50 Hz High Cut | 0.064% | 0.061–0.108% | 4,896 B | 0 frames | 0 / 0 |
| Saw Up, 2 Hz High Cut | 0.071% | 0.067–0.113% | 4,896 B | 0 frames | 0 / 0 |
| Saw Up, 8 steps, 2 Hz | 0.083% | 0.078–0.125% | 4,896 B | 0 frames | 0 / 0 |
| Saw Down, 50 Hz High Cut | 0.080% | 0.064–0.111% | 4,896 B | 0 frames | 0 / 0 |
| Saw Down, 2 Hz High Cut | 0.108% | 0.086–0.127% | 4,896 B | 0 frames | 0 / 0 |
| Saw Down, 8 steps, 2 Hz | 0.083% | 0.078–0.157% | 4,896 B | 0 frames | 0 / 0 |

The host was heavily contended during these runs (1/5/15-minute load averages ranged 11.21–17.76 / 17.20–19.29 / 17.13–17.76). The profiles' p95 ranges overlap and vary, so they do not establish a stable incremental waveform CPU cost or predict device load. These measurements are not a Fractal DSP-meter reading. Physical Windows endpoint playback, human listening, exact model/firmware applicability, and sustained Android/Linux/Windows target-device timing remain open.

Sources: [November 2026 Blocks Guide, printed Flanger pp. 49–50 and shared waveform reference p. 111]({GUIDE}) · [FM9 Downloads and firmware]({DOWNLOADS}).
"""

CHECKLIST_SECTION = """\
## Fractal FM9-family generic Flanger Saw Up/Down LFO — Modulation ID 17 (2026-12-14)

- [x] Checked the November 2026 Blocks Guide (printed Flanger pp. 49–50 and shared waveform reference p. 111): Saw Up/Down are shared modulation shapes; High Cut rounds sharp transitions, 50 Hz is basically unfiltered, and saws can click/pop without damping. The guide does not publish numeric DSP or latency. The FM9 Downloads page describes Axe-Fx III/FM3 guide scope and lists v12.0 for Original/Turbo without separately naming Mark II Turbo; exact applicability and installed firmware remain unknown.
- [x] Added opt-in project-authored rising Saw Up and falling Saw Down LFOs to generic Modulation Flanger ID 17. Sine remains default, picker membership is unchanged, and the saws reuse existing phase, stereo offset, High Cut, and Quantize state. No additional state, buffer, fixed latency, or callback allocation is added; state remains 4,896 B native / 4,864 B focused WASM. No Fractal settings, DSP, or sound parity is claimed.
- [x] `make -s test-fractal-flanger-lfo-saw` passes the native Flanger test and offline CLI suite, including Sine/Saw distinction, High Cut, saw direction, Quantize, stereo phase, phase-continuous transitions, deterministic reset, finite output, and zero process allocations.
- [x] `make -s web-test-fractal-flanger-lfo-saw` passes HeadlessChrome 151 Play/capture on local prerecorded Guitar-TECHS stereo DI (48 kHz/48,000 frames), checking Modulation category, Sine default, Saw Up/Down, High Cut, and Quantize. `make -s test-windows-fractal-flanger-lfo-saw` passes the portable Windows parser/processor test; `make -s windows-cross-build` builds all 107 MinGW targets. Physical Windows endpoint playback remains untested.
- [x] Three Ryzen 9 5950X Release runs (48 kHz stereo/128 frames, 2.666667 ms budget, 3,000 warm-ups/20,000 callbacks per profile) report zero allocations and deadline misses. Whole-Flanger p95 medians/ranges are documented in `LATENCY_AND_QUALITY.md`; the host load was high, ranges overlap, and incremental CPU cost/device load remain unresolved.
- [x] Synchronized the canonical Fractal record, flagship comparison, effect matrix, latency report, and implementation checklist without changing picker membership.
- [ ] Publish the validated implementation/docs commit to verified upstream `main`, fetch it, and confirm zero ahead/behind.
- [ ] Record this checkpoint in `research-state.json`, advance only the flagship cursor, and preserve all independent queues.
- [ ] Human listening, physical Fractal comparison, exact Mark II Turbo applicability/installed firmware, physical Windows endpoint playback, and sustained Android/Linux/Windows device timing remain manual. Do not claim vendor settings, DSP, or sound parity.

"""


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if new in text:
        return text
    if text.count(old) != 1:
        raise ValueError(f"expected one {label} anchor, found {text.count(old)}")
    return text.replace(old, new, 1)


def transform(relative: str, text: str) -> str:
    if relative == "brand/FRACTAL.md":
        marker = (
            f"Sources checked 2026-12-14: [November 2026 Blocks Guide, printed "
            f"Flanger p. 49 and shared waveform reference p. 111]({GUIDE}) · "
            f"[FM9 Downloads and firmware]({DOWNLOADS})."
        )
        return replace_once(text, marker, BRAND_SECTION.strip() + "\n\n" + marker,
                            "Triangle brand-source")

    if relative == "FLAGSHIP_EFFECT_COMPARISON.md":
        lines = text.splitlines()
        matches = [i for i, line in enumerate(lines) if line.startswith("| Flanger | 31 | 2 |")]
        if len(matches) != 1:
            raise ValueError(f"expected one flagship Flanger row, found {len(matches)}")
        i = matches[0]
        old = lines[i]
        new = old.replace(
            "Generic ID 17 has project-only Off/Low/Medium/High Auto Depth, Off-default 2–16 phase-bin Quantize, and Off-default 1–50 Hz LFO High Cut (50 Hz bypass); the latter smooths the existing sine/quantized LFO and is disabled in static Filter mode.",
            "Generic ID 17 has project-only Off/Low/Medium/High Auto Depth, Off-default 2–16 phase-bin Quantize, and Off-default 1–50 Hz LFO High Cut (50 Hz bypass). Sine remains the default; opt-in project-authored Square, Triangle, Saw Up, and Saw Down reuse the existing High Cut, while phase-bin Quantize is disabled for Square and is available for the other listed shapes. Modulation controls are disabled in static Filter mode.",
        )
        new = new.replace(
            "Tempo, tone controls, other LFO shapes, and remaining Fractal Flanger types stay open.",
            "Tempo, tone controls, Random and other LFO shapes, and remaining Fractal Flanger types stay open.",
        )
        if old != new:
            lines[i] = new
        elif "Saw Up, and Saw Down" not in old:
            raise ValueError("flagship Flanger row did not match its expected text")
        return "\n".join(lines) + "\n"

    if relative == "EFFECTS_MATRIX.md":
        summary = (
            "**Fractal FM9-family generic Flanger Saw Up/Down LFO (2026-12-14):** "
            "The November 2026 Blocks Guide lists both saw directions in the shared "
            "waveform reference (printed p. 111), says Flanger LFO High Cut rounds "
            "sharp transitions, and warns undamped saws can click/pop (pp. 49–50). "
            "Generic Modulation Flanger ID 17 now has opt-in project-authored Saw Up "
            "and Saw Down; Sine stays default, and existing High Cut/Quantize paths "
            "are reused. Native/WASM state remains 4,896/4,864 B, with no new buffer, "
            "fixed latency, or process allocation. Focused native, local Guitar-TECHS "
            "DI browser/WASM, Windows processor, and 107-target MinGW checks pass. "
            "Three high-load desktop runs have overlapping p95 ranges and do not "
            "isolate incremental CPU cost. Exact Mark II Turbo/firmware, listening, "
            "physical playback, and device timing remain open; no Fractal DSP or "
            "sound parity is claimed.\n\n"
        )
        if summary.strip() not in text:
            text = replace_once(text, "# Effects matrix\n\n", "# Effects matrix\n\n" + summary,
                               "effects-matrix header")
        rows = [i for i, line in enumerate(text.splitlines()) if line.startswith("| `flanger` |")]
        if len(rows) != 1:
            raise ValueError(f"expected one flanger registry row, found {len(rows)}")
        lines = text.splitlines()
        i = rows[0]
        old = lines[i]
        new = old.replace(
            "opt-in 50%-duty Square and symmetrical linear Triangle LFOs",
            "opt-in 50%-duty Square, symmetrical linear Triangle, and rising/falling linear Saw Up/Down LFOs",
        )
        new = new.replace(
            "Quantize defaults Off and offers project-authored 2–16 phase bins for Sine and Triangle; Square bypasses Quantize.",
            "Quantize defaults Off and offers project-authored 2–16 phase bins for Sine, Triangle, Saw Up, and Saw Down; Square bypasses Quantize.",
        )
        new = new.replace(
            "with no new state from Triangle, no added buffer",
            "with no new state from Triangle or Saw Up/Down, no added buffer",
        )
        new = new.replace(
            "Triangle High Cut and phase-bin behavior, stereo phase, reset determinism, phase-preserving Sine/Triangle/Square transitions",
            "Triangle and Saw Up/Down High Cut and phase-bin behavior, stereo phase, reset determinism, phase-preserving Sine/Triangle/Square/Saw transitions",
        )
        if new == old and "Saw Up/Down" not in old:
            raise ValueError("flanger registry row did not match expected fragments")
        lines[i] = new
        return "\n".join(lines) + "\n"

    if relative == "LATENCY_AND_QUALITY.md":
        heading = "## Fractal FM9-family generic Flanger Saw Up/Down LFO — 2026-12-14"
        if heading in text:
            return text
        triangle_sources = (
            f"Sources: [November 2026 Blocks Guide, printed Flanger p. 49 and shared "
            f"waveform reference p. 111]({GUIDE}) · [FM9 Downloads and firmware]({DOWNLOADS})."
        )
        return replace_once(text, triangle_sources,
                            triangle_sources + "\n\n" + LATENCY_SECTION.strip(),
                            "Triangle latency-source")

    if relative == "IMPLEMENTATION_CHECKLIST.md":
        heading = "## Fractal FM9-family generic Flanger Saw Up/Down LFO — Modulation ID 17 (2026-12-14)"
        if heading in text:
            return text
        marker = "## HeadRush Prime Drum Machine — categorized project-authored generator (2026-11-28)"
        return replace_once(text, marker, CHECKLIST_SECTION + marker,
                            "checklist insertion")

    raise ValueError(f"unexpected document path: {relative}")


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
        path = ROOT / relative
        before = path.read_text(encoding="utf-8")
        after = transform(relative, before)
        updates[relative] = (before, after)

    if mode == "verify":
        changed = [path for path, (before, after) in updates.items() if before != after]
        if changed:
            raise SystemExit("documentation is not synchronized: " + ", ".join(changed))
        print("Verified Saw LFO source, comparison, matrix, performance, and checklist docs")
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
